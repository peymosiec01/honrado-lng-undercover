"""SQLite persistence and joined claim views for the pilot."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from backend.data import load_runtime_data, validate_runtime_data


class ClaimRepository:
    """Persist operational state while keeping source records immutable."""

    def __init__(self, database: Path, data: dict[str, Any] | None = None) -> None:
        self.database = database
        self.data = data or load_runtime_data()
        validate_runtime_data(self.data)
        self._create_schema()
        self._seed_claim_state()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _create_schema(self) -> None:
        with self.connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS claim_state (
                    claim_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    decision_json TEXT,
                    calculation_json TEXT,
                    sign_off_json TEXT,
                    payment_json TEXT
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    claim_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def _seed_claim_state(self) -> None:
        rows = [(claim["claim_id"], claim["status"]) for claim in self.claims]
        with self.connection() as connection:
            connection.executemany(
                "INSERT OR IGNORE INTO claim_state (claim_id, status) VALUES (?, ?)",
                rows,
            )

    @property
    def claims(self) -> list[dict[str, Any]]:
        return self.data["claims.json"]

    def list_claims(self) -> list[dict[str, Any]]:
        """Return queue summaries in stable processing order."""
        states = self._states()
        coverage = self._index("coverage_classes.json", "coverage_class_id")
        return [
            {
                "claim_id": claim["claim_id"],
                "queue_position": claim["queue_position"],
                "summary": claim["summary"],
                "coverage_class": coverage[claim["coverage_class_id"]]["name"],
                "amount_claimed": claim["amount_claimed"],
                "currency": self.data["company.json"]["currency"],
                "status": states[claim["claim_id"]]["status"],
            }
            for claim in sorted(self.claims, key=lambda item: item["queue_position"])
        ]

    def claim_context(self, claim_id: str) -> dict[str, Any] | None:
        """Return all policy and evidence context for one claim."""
        claim = next(
            (item for item in self.claims if item["claim_id"] == claim_id), None
        )
        if claim is None:
            return None
        state = self._states()[claim_id]
        documents = self._index("supporting_documents.json", "document_id")
        return {
            **claim,
            "status": state["status"],
            "currency": self.data["company.json"]["currency"],
            "sign_off_threshold": self.data["company.json"][
                "settlement_sign_off_threshold"
            ],
            "coverage_class": self._lookup(
                "coverage_classes.json",
                "coverage_class_id",
                claim["coverage_class_id"],
            ),
            "entity": self._lookup(
                "insured_entities.json", "entity_id", claim["entity_id"]
            ),
            "asset": self._lookup("insured_assets.json", "asset_id", claim["asset_id"]),
            "policy": self._lookup("policies.json", "policy_id", claim["policy_id"]),
            "incident": self._lookup(
                "incident_reports.json", "incident_id", claim["incident_id"]
            ),
            "supporting_documents": [documents[item] for item in claim["document_ids"]],
            "policy_wording": self.data["policy_wording.md"],
            "decision": self._decode(state["decision_json"]),
            "calculation": self._decode(state["calculation_json"]),
            "sign_off": self._decode(state["sign_off_json"]),
            "payment": self._decode(state["payment_json"]),
        }

    def audit(self, claim_id: str) -> list[dict[str, Any]] | None:
        """Return chronological public audit events for a known claim."""
        if not self.has_claim(claim_id):
            return None
        with self.connection() as connection:
            rows = connection.execute(
                """SELECT event_id, claim_id, event_type, message, details_json,
                created_at FROM audit_events WHERE claim_id = ? ORDER BY event_id""",
                (claim_id,),
            ).fetchall()
        return [
            {**dict(row), "details": json.loads(row["details_json"])} for row in rows
        ]

    def has_claim(self, claim_id: str) -> bool:
        return any(claim["claim_id"] == claim_id for claim in self.claims)

    def _states(self) -> dict[str, sqlite3.Row]:
        with self.connection() as connection:
            rows = connection.execute("SELECT * FROM claim_state").fetchall()
        return {row["claim_id"]: row for row in rows}

    def _index(self, filename: str, key: str) -> dict[str, dict[str, Any]]:
        return {item[key]: item for item in self.data[filename]}

    def _lookup(self, filename: str, key: str, value: str) -> dict[str, Any]:
        return self._index(filename, key)[value]

    @staticmethod
    def _decode(value: str | None) -> dict[str, Any] | None:
        return json.loads(value) if value else None
