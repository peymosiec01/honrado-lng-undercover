from copy import deepcopy
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from backend.data import load_runtime_data
from backend.models import CalculationRequest, DecisionRequest
from backend.repository import ClaimRepository


def calculation(**overrides: int) -> dict[str, int]:
    values = {
        "eligible_loss": 125_000,
        "waiting_period_adjustment": 0,
        "deductible": 50_000,
        "limit": 10_000_000,
        "sublimit": 2_000_000,
        "prior_payments": 0,
    }
    values.update(overrides)
    return values


def approval(amount: int) -> dict[str, object]:
    return {
        "decision": "approve",
        "recommended_settlement": amount,
        "explanation": (
            "The sudden damage is covered under Section 2 and END-PM-01. "
            "The settlement follows the calculation required by Section 6."
        ),
        "policy_citations": ["Section 2", "Section 6", "END-PM-01"],
        "evidence": ["Engineering inspection report", "Repair quotation"],
        "referral_requirements": [],
    }


def start_and_calculate(
    client: TestClient, claim_id: str, request: dict[str, int]
) -> dict[str, object]:
    assert client.post(f"/api/claims/{claim_id}/start").status_code == 200
    response = client.post(f"/api/claims/{claim_id}/calculate", json=request)
    assert response.status_code == 200
    return response.json()


def test_calculator_applies_deductible_and_zero_floor(client: TestClient):
    result = start_and_calculate(client, "CLM-1001", calculation())
    assert Decimal(str(result["recommended_settlement"])) == Decimal("75000")
    result = client.post(
        "/api/claims/CLM-1001/calculate", json=calculation(eligible_loss=20_000)
    ).json()
    assert Decimal(str(result["recommended_settlement"])) == 0


def test_calculator_applies_waiting_period_limit_sublimit_and_prior_payments(
    client: TestClient,
):
    result = start_and_calculate(
        client,
        "CLM-1003",
        calculation(
            eligible_loss=900_000,
            waiting_period_adjustment=300_000,
            deductible=0,
            limit=5_000_000,
            sublimit=5_000_000,
            prior_payments=250_000,
        ),
    )
    assert Decimal(str(result["recommended_settlement"])) == Decimal("600000")
    result = client.post(
        "/api/claims/CLM-1003/calculate",
        json=calculation(
            eligible_loss=9_000_000,
            deductible=0,
            limit=5_000_000,
            sublimit=5_000_000,
            prior_payments=250_000,
        ),
    ).json()
    assert Decimal(str(result["recommended_settlement"])) == Decimal("4750000")
    result = start_and_calculate(
        client, "CLM-1002", calculation(eligible_loss=3_000_000)
    )
    assert Decimal(str(result["recommended_settlement"])) == Decimal("2000000")


def test_calculator_rejects_terms_that_do_not_match_policy(client: TestClient):
    client.post("/api/claims/CLM-1001/start")
    response = client.post(
        "/api/claims/CLM-1001/calculate", json=calculation(deductible=0)
    )
    assert response.status_code == 409


def test_under_threshold_approval_can_be_paid(client: TestClient):
    start_and_calculate(client, "CLM-1001", calculation())
    decision = client.post("/api/claims/CLM-1001/decision", json=approval(75_000))
    assert decision.status_code == 200
    assert decision.json()["status"] == "decided"
    queue_claim = client.get("/api/claims").json()[0]
    assert queue_claim["decision"] == "approve"
    paid = client.post("/api/claims/CLM-1001/payment", json={"amount": 75_000})
    assert paid.status_code == 200
    assert paid.json()["payment"]["kind"] == "simulated"


def test_material_payment_requires_authorised_sign_off(client: TestClient):
    start_and_calculate(client, "CLM-1002", calculation(eligible_loss=1_250_000))
    decision = client.post("/api/claims/CLM-1002/decision", json=approval(1_200_000))
    assert decision.json()["status"] == "waiting_for_sign_off"
    blocked = client.post("/api/claims/CLM-1002/payment", json={"amount": 1_200_000})
    assert blocked.status_code == 409
    assert client.get("/api/claims/CLM-1002").json()["payment"] is None
    audit = client.get("/api/claims/CLM-1002/audit").json()
    assert audit[-1]["message"] == "Simulated payment blocked"
    unauthorised = client.post(
        "/api/claims/CLM-1002/sign-off",
        json={"handler_id": "HND-02", "note": "Reviewed."},
    )
    assert unauthorised.status_code == 409
    signed = client.post(
        "/api/claims/CLM-1002/sign-off",
        json={"handler_id": "HND-01", "note": "Evidence and amount reviewed."},
    )
    assert signed.status_code == 200
    assert signed.json()["status"] == "decided"
    paid = client.post("/api/claims/CLM-1002/payment", json={"amount": 1_200_000})
    assert paid.status_code == 200
    assert (
        client.post(
            "/api/claims/CLM-1002/payment", json={"amount": 1_200_000}
        ).status_code
        == 409
    )


def test_decline_and_referral_are_not_payable(client: TestClient):
    client.post("/api/claims/CLM-1004/start")
    decline = {
        "decision": "decline",
        "recommended_settlement": 0,
        "explanation": (
            "Gradual corrosion is excluded by Sections 2 and 7. "
            "The metallurgy report establishes the gradual cause."
        ),
        "policy_citations": ["Section 2", "Section 7"],
        "evidence": ["Metallurgy report"],
        "referral_requirements": [],
    }
    assert client.post("/api/claims/CLM-1004/decision", json=decline).status_code == 200
    assert (
        client.post("/api/claims/CLM-1004/payment", json={"amount": 1}).status_code
        == 409
    )
    client.post("/api/claims/CLM-1005/start")
    referral = {
        "decision": "refer",
        "recommended_settlement": 0,
        "explanation": (
            "Sections 4 and 5 require established liability and specialist review. "
            "The ecological impact and third-party liability remain unresolved."
        ),
        "policy_citations": ["Section 4", "Section 5"],
        "evidence": ["Emergency containment invoice"],
        "referral_requirements": ["Environmental specialist assessment"],
    }
    response = client.post("/api/claims/CLM-1005/decision", json=referral)
    assert response.status_code == 200
    assert response.json()["decision"]["decision"] == "refer"
    assert (
        client.post("/api/claims/CLM-1005/payment", json={"amount": 1}).status_code
        == 409
    )


def test_invalid_decisions_are_rejected(client: TestClient):
    client.post("/api/claims/CLM-1006/start")
    invalid = {
        "decision": "refer",
        "recommended_settlement": 10,
        "explanation": "Material evidence is absent. Specialist review is required.",
        "policy_citations": ["Section 6"],
        "evidence": ["Production estimate"],
        "referral_requirements": [],
    }
    assert client.post("/api/claims/CLM-1006/decision", json=invalid).status_code == 409
    invalid["recommended_settlement"] = 0
    assert client.post("/api/claims/CLM-1006/decision", json=invalid).status_code == 409


def test_threshold_is_loaded_from_company_data(tmp_path: Path):
    data = deepcopy(load_runtime_data())
    data["company.json"]["settlement_sign_off_threshold"] = 50_000
    repository = ClaimRepository(tmp_path / "threshold.db", data)
    repository.start_claim("CLM-1001")
    repository.calculate("CLM-1001", CalculationRequest.model_validate(calculation()))
    result = repository.decide(
        "CLM-1001", DecisionRequest.model_validate(approval(75_000))
    )
    assert result["status"] == "waiting_for_sign_off"


def test_event_and_unknown_claim_errors(client: TestClient):
    event = {
        "event_type": "evidence_check",
        "message": "Engineering report checked",
        "details": {"document_id": "DOC-1001-A"},
    }
    response = client.post("/api/claims/CLM-1001/events", json=event)
    assert response.status_code == 200
    assert response.json()["details"]["document_id"] == "DOC-1001-A"
    assert client.post("/api/claims/UNKNOWN/start").status_code == 404
