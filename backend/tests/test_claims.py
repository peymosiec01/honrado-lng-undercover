import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from backend.repository import ClaimRepository


def test_queue_is_in_stable_order(client: TestClient):
    response = client.get("/api/claims")
    assert response.status_code == 200
    claims = response.json()
    assert [claim["claim_id"] for claim in claims] == [
        "CLM-1001",
        "CLM-1002",
        "CLM-1003",
        "CLM-1004",
        "CLM-1005",
        "CLM-1006",
    ]
    assert claims[0]["currency"] == "USD"
    assert claims[0]["decision"] is None


def test_claim_context_joins_business_records(client: TestClient):
    response = client.get("/api/claims/CLM-1001")
    assert response.status_code == 200
    claim = response.json()
    assert claim["asset"]["asset_id"] == "AST-002"
    assert claim["policy"]["policy_id"] == "POL-PM-2026"
    assert claim["incident"]["incident_id"] == "INC-1001"
    assert len(claim["supporting_documents"]) == 2
    assert "Property Damage" in claim["coverage_class"]["name"]
    assert claim["decision"] is None


def test_unknown_claim_returns_not_found(client: TestClient):
    assert client.get("/api/claims/CLM-9999").status_code == 404
    assert client.get("/api/claims/CLM-9999/audit").status_code == 404


def test_audit_starts_empty(client: TestClient):
    response = client.get("/api/claims/CLM-1001/audit")
    assert response.status_code == 200
    assert response.json() == []


def test_instructions_exclude_manual_and_evaluations(client: TestClient):
    response = client.get("/api/agent/instructions")
    instructions = response.json()["instructions"].lower()
    assert "invent" in instructions
    assert "data/evals" not in instructions
    assert "claims manual" not in instructions


def test_seed_is_idempotent_and_state_persists(tmp_path: Path):
    path = tmp_path / "persistent.db"
    first = ClaimRepository(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE claim_state SET status = 'in_progress' WHERE claim_id = 'CLM-1001'"
        )
        connection.commit()
    second = ClaimRepository(path)
    claim = second.claim_context("CLM-1001")
    assert claim is not None
    assert claim["status"] == "in_progress"
    with sqlite3.connect(path) as connection:
        count = connection.execute("SELECT COUNT(*) FROM claim_state").fetchone()[0]
    assert count == len(first.claims)


def test_openapi_operations_are_explicit_and_required(client: TestClient):
    schema = client.get("/openapi.json").json()
    operation_ids: list[str] = []
    for path in schema["paths"].values():
        for operation in path.values():
            operation_ids.append(operation["operationId"])
            assert operation["description"].count("\n") == 0
            for parameter in operation.get("parameters", []):
                assert parameter["required"] is True
    assert len(operation_ids) == len(set(operation_ids))
