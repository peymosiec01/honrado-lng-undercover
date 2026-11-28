"""SQLite persistence and joined claim views for the pilot."""

import json
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any

from backend.data import load_runtime_data, validate_runtime_data
from backend.models import (
    CalculationRequest,
    DecisionRequest,
    EventRequest,
    PaymentRequest,
    SignOffRequest,
)


class ClaimConflictError(Exception):
    """Report an operation that conflicts with persisted claim state."""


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
        summaries = []
        for claim in sorted(self.claims, key=lambda item: item["queue_position"]):
            state = states[claim["claim_id"]]
            decision = self._decode(state["decision_json"])
            summaries.append(
                {
                    "claim_id": claim["claim_id"],
                    "queue_position": claim["queue_position"],
                    "summary": claim["summary"],
                    "coverage_class": coverage[claim["coverage_class_id"]]["name"],
                    "amount_claimed": claim["amount_claimed"],
                    "currency": self.data["company.json"]["currency"],
                    "status": state["status"],
                    "decision": decision["decision"] if decision else None,
                }
            )
        return summaries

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
        return [self._public_event(row) for row in rows]

    def start_claim(self, claim_id: str) -> dict[str, Any]:
        """Move a waiting claim into processing and record the transition."""
        claim = self._require_claim(claim_id)
        if claim["status"] != "waiting":
            raise ClaimConflictError("Only waiting claims can be started")
        self._update_state(claim_id, "status", "in_progress")
        self._add_event(claim_id, "status", "Claim processing started", {})
        return self.claim_context(claim_id) or {}

    def add_event(self, claim_id: str, event: EventRequest) -> dict[str, Any]:
        """Append one public processing event to a known claim."""
        self._require_claim(claim_id)
        return self._add_event(claim_id, event.event_type, event.message, event.details)

    def calculate(self, claim_id: str, request: CalculationRequest) -> dict[str, Any]:
        """Calculate settlement using supplied eligible loss and policy terms."""
        claim = self._require_claim(claim_id)
        if claim["status"] != "in_progress":
            raise ClaimConflictError("Calculation requires an in-progress claim")
        policy = claim["policy"]
        expected = (
            Decimal(str(policy["deductible"])),
            Decimal(str(policy["limit"])),
            Decimal(str(policy["sublimit"])),
            Decimal(str(policy["prior_payments"])),
        )
        received = (
            request.deductible,
            request.limit,
            request.sublimit,
            request.prior_payments,
        )
        if received != expected:
            raise ClaimConflictError("Calculation terms do not match the policy")
        net_loss = max(
            Decimal(0),
            request.eligible_loss
            - request.waiting_period_adjustment
            - request.deductible,
        )
        available_limit = max(Decimal(0), request.limit - request.prior_payments)
        amount = max(Decimal(0), min(net_loss, request.sublimit, available_limit))
        result = {
            **request.model_dump(mode="json"),
            "available_limit": str(available_limit),
            "recommended_settlement": str(amount),
            "formula": (
                "min(max(eligible loss - waiting-period adjustment - deductible, 0), "
                "sublimit, limit - prior payments)"
            ),
        }
        self._update_state(claim_id, "calculation_json", json.dumps(result))
        self._add_event(
            claim_id,
            "tool_action",
            "Deterministic settlement calculated",
            {"recommended_settlement": str(amount)},
        )
        return result

    def decide(self, claim_id: str, request: DecisionRequest) -> dict[str, Any]:
        """Record one validated claim decision and derive the queue status."""
        claim = self._require_claim(claim_id)
        if claim["status"] != "in_progress" or claim["decision"] is not None:
            raise ClaimConflictError("Decision requires an undecided in-progress claim")
        self._validate_decision(claim, request)
        threshold = Decimal(str(claim["sign_off_threshold"]))
        status = (
            "waiting_for_sign_off"
            if request.decision == "approve"
            and request.recommended_settlement > threshold
            else "decided"
        )
        decision = request.model_dump(mode="json")
        with self.connection() as connection:
            connection.execute(
                """UPDATE claim_state SET decision_json = ?, status = ?
                WHERE claim_id = ?""",
                (json.dumps(decision), status, claim_id),
            )
        self._add_event(
            claim_id,
            "status",
            f"Claim {request.decision} decision recorded",
            {"status": status},
        )
        return self.claim_context(claim_id) or {}

    def sign_off(self, claim_id: str, request: SignOffRequest) -> dict[str, Any]:
        """Record authorised human sign-off for a material approval."""
        claim = self._require_claim(claim_id)
        handler = self._lookup("handlers.json", "handler_id", request.handler_id)
        if not handler["can_sign_off_over_threshold"]:
            raise ClaimConflictError("Handler is not authorised for material sign-off")
        if claim["status"] != "waiting_for_sign_off":
            raise ClaimConflictError("Claim is not waiting for sign-off")
        sign_off = {**request.model_dump(), "handler_name": handler["name"]}
        with self.connection() as connection:
            connection.execute(
                "UPDATE claim_state SET sign_off_json = ?, status = 'decided' "
                "WHERE claim_id = ?",
                (json.dumps(sign_off), claim_id),
            )
        self._add_event(
            claim_id,
            "status",
            "Material settlement signed off by handler",
            {"handler_id": request.handler_id},
        )
        return self.claim_context(claim_id) or {}

    def pay(self, claim_id: str, request: PaymentRequest) -> dict[str, Any]:
        """Record a simulated payment only when backend controls permit it."""
        claim = self._require_claim(claim_id)
        reason = self._payment_block_reason(claim, request.amount)
        if reason:
            self._add_event(
                claim_id,
                "tool_action",
                "Simulated payment blocked",
                {"reason": reason},
            )
            raise ClaimConflictError(reason)
        payment = {
            "amount": str(request.amount),
            "currency": claim["currency"],
            "kind": "simulated",
        }
        self._update_state(claim_id, "payment_json", json.dumps(payment))
        self._add_event(
            claim_id,
            "tool_action",
            "Simulated payment recorded",
            {"amount": str(request.amount)},
        )
        return self.claim_context(claim_id) or {}

    def has_claim(self, claim_id: str) -> bool:
        return any(claim["claim_id"] == claim_id for claim in self.claims)

    def _require_claim(self, claim_id: str) -> dict[str, Any]:
        claim = self.claim_context(claim_id)
        if claim is None:
            raise KeyError(claim_id)
        return claim

    def _validate_decision(
        self, claim: dict[str, Any], request: DecisionRequest
    ) -> None:
        sentences = len(re.findall(r"[.!?](?:\s|$)", request.explanation.strip()))
        if sentences not in {2, 3}:
            raise ClaimConflictError(
                "Decision explanation must contain two or three sentences"
            )
        amount = request.recommended_settlement
        if request.decision == "approve":
            calculation = claim["calculation"]
            if calculation is None:
                raise ClaimConflictError("Approval requires a calculation")
            if amount != Decimal(calculation["recommended_settlement"]):
                raise ClaimConflictError("Decision amount does not match calculation")
        elif amount != 0:
            raise ClaimConflictError("Declines and referrals must have zero settlement")
        if request.decision == "refer" and not request.referral_requirements:
            raise ClaimConflictError("Referral must state required review or evidence")

    def _payment_block_reason(
        self, claim: dict[str, Any], amount: Decimal
    ) -> str | None:
        decision = claim["decision"]
        if decision is None or decision["decision"] != "approve":
            return "Only approved claims can be paid"
        if claim["payment"] is not None:
            return "Payment has already been recorded"
        if amount != Decimal(decision["recommended_settlement"]):
            return "Payment amount must match the recommendation"
        threshold = Decimal(str(claim["sign_off_threshold"]))
        if amount > threshold and claim["sign_off"] is None:
            return "Handler sign-off is required above the settlement threshold"
        return None

    def _update_state(self, claim_id: str, column: str, value: str) -> None:
        allowed = {"status", "calculation_json", "payment_json"}
        if column not in allowed:
            raise ValueError("Invalid state column")
        with self.connection() as connection:
            connection.execute(
                f"UPDATE claim_state SET {column} = ? WHERE claim_id = ?",  # noqa: S608
                (value, claim_id),
            )

    def _add_event(
        self, claim_id: str, event_type: str, message: str, details: dict[str, str]
    ) -> dict[str, Any]:
        with self.connection() as connection:
            cursor = connection.execute(
                """INSERT INTO audit_events
                (claim_id, event_type, message, details_json)
                VALUES (?, ?, ?, ?)""",
                (claim_id, event_type, message, json.dumps(details)),
            )
            row = connection.execute(
                """SELECT event_id, claim_id, event_type, message, details_json,
                created_at FROM audit_events WHERE event_id = ?""",
                (cursor.lastrowid,),
            ).fetchone()
        if row is None:
            raise RuntimeError("Audit event was not saved")
        return self._public_event(row)

    @staticmethod
    def _public_event(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "event_id": row["event_id"],
            "claim_id": row["claim_id"],
            "event_type": row["event_type"],
            "message": row["message"],
            "details": json.loads(row["details_json"]),
            "created_at": row["created_at"],
        }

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
