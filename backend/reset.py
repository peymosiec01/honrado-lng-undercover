"""Reset local operational state and restart the development app."""

import argparse
import os
import shutil
import sqlite3
import subprocess
from collections.abc import Sequence
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DATABASE = REPOSITORY_ROOT / "undercover.db"
POWERSHELL = (
    Path(os.environ.get("SYSTEMROOT", r"C:\Windows"))
    / "System32"
    / "WindowsPowerShell"
    / "v1.0"
    / "powershell.exe"
)
STOP_APP_SCRIPT = r"""
$expected = @{
    8000 = @('uvicorn', 'backend.main:app')
    5173 = @('vite', 'dashboard')
}
$connections = @(
    Get-NetTCPConnection -State Listen -LocalPort 5173,8000 `
        -ErrorAction SilentlyContinue
)
$targetIds = @()
foreach ($connection in $connections) {
    $filter = "ProcessId = $($connection.OwningProcess)"
    $process = Get-CimInstance Win32_Process -Filter $filter
    if ($null -eq $process) { continue }
    $commandLine = [string]$process.CommandLine
    foreach ($token in $expected[[int]$connection.LocalPort]) {
        if ($commandLine -notlike "*$token*") {
            $message = "Port $($connection.LocalPort) is owned by an " +
                "unexpected process; reset stopped without terminating it."
            throw $message
        }
    }
    $targetIds += [int]$connection.OwningProcess
}
$targetIds = @($targetIds | Sort-Object -Unique)
foreach ($targetId in $targetIds) {
    Stop-Process -Id $targetId -Force -ErrorAction SilentlyContinue
}
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    $remaining = @(
        Get-NetTCPConnection -State Listen -LocalPort 5173,8000 `
            -ErrorAction SilentlyContinue
    )
    if ($remaining.Count -eq 0) { break }
    Start-Sleep -Milliseconds 100
}
if ($remaining.Count -gt 0) {
    throw "The local app did not release ports 5173 and 8000."
}
Write-Output "Stopped $($targetIds.Count) local app process(es)."
"""


def stop_local_app() -> None:
    """Stop only expected Uvicorn and Vite listeners on the pilot ports."""
    if os.name != "nt":
        raise RuntimeError("The local reset command currently supports Windows only")
    result = subprocess.run(  # noqa: S603
        [str(POWERSHELL), "-NoProfile", "-Command", STOP_APP_SCRIPT],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "Could not stop the local app"
        raise RuntimeError(message)
    if result.stdout.strip():
        print(result.stdout.strip())


def truncate_operational_state(database: Path = DATABASE) -> None:
    """Remove decisions and audit events while preserving the SQLite schema."""
    if not database.exists():
        print("No local operational database exists; nothing to truncate.")
        return
    with sqlite3.connect(database) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if "audit_events" in tables:
            connection.execute("DELETE FROM audit_events")
        if "claim_state" in tables:
            connection.execute("DELETE FROM claim_state")
        if "sqlite_sequence" in tables:
            connection.execute(
                "DELETE FROM sqlite_sequence WHERE name = 'audit_events'"
            )
    print("Truncated local claim state, decisions, audit events and sign-offs.")


def start_local_app() -> int:
    """Start the backend and dashboard in the current terminal."""
    npm = shutil.which("npm.cmd")
    if npm is None:
        raise RuntimeError("npm.cmd was not found on PATH")
    print("Starting the backend and dashboard. Press Ctrl+C to stop them.")
    try:
        return subprocess.call(  # noqa: S603
            [npm, "run", "dev"], cwd=REPOSITORY_ROOT
        )
    except KeyboardInterrupt:
        return 130


def main(arguments: Sequence[str] | None = None) -> int:
    """Stop the app, truncate local operational state and start it again."""
    parser = argparse.ArgumentParser(
        description=(
            "Stop the local pilot, truncate operational state and restart the app."
        )
    )
    parser.parse_args(arguments)
    stop_local_app()
    truncate_operational_state()
    return start_local_app()


if __name__ == "__main__":
    raise SystemExit(main())
