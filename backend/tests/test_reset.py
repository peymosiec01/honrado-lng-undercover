import os
import sqlite3
from pathlib import Path
from subprocess import CompletedProcess

import pytest

from backend import reset


def test_truncate_operational_state_removes_rows(tmp_path: Path):
    database = tmp_path / "state.db"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            """
            CREATE TABLE claim_state (claim_id TEXT);
            CREATE TABLE audit_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT
            );
            INSERT INTO claim_state VALUES ('CLM-1001');
            INSERT INTO audit_events (message) VALUES ('Started');
            """
        )
    reset.truncate_operational_state(database)
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM claim_state").fetchone()[0] == 0
        assert (
            connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 0
        )


def test_truncate_operational_state_accepts_missing_database(tmp_path: Path):
    reset.truncate_operational_state(tmp_path / "missing.db")


def test_stop_local_app_uses_validated_powershell(monkeypatch: pytest.MonkeyPatch):
    calls: list[list[str]] = []

    def run(command: list[str], **kwargs: object) -> CompletedProcess[str]:
        calls.append(command)
        return CompletedProcess(command, 0, "Stopped 2 local app process(es).", "")

    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(reset.subprocess, "run", run)
    reset.stop_local_app()
    assert calls[0][0].endswith("powershell.exe")
    assert "Get-NetTCPConnection" in calls[0][-1]
    assert "unexpected process" in calls[0][-1]


def test_stop_local_app_reports_powershell_failure(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(
        reset.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(args, 1, "", "unsafe listener"),
    )
    with pytest.raises(RuntimeError, match="unsafe listener"):
        reset.stop_local_app()


def test_reset_runs_stop_truncate_and_start_in_order(monkeypatch: pytest.MonkeyPatch):
    calls: list[str] = []
    monkeypatch.setattr(reset, "stop_local_app", lambda: calls.append("stop"))
    monkeypatch.setattr(
        reset, "truncate_operational_state", lambda: calls.append("truncate")
    )
    monkeypatch.setattr(reset, "start_local_app", lambda: calls.append("start") or 0)
    assert reset.main([]) == 0
    assert calls == ["stop", "truncate", "start"]
