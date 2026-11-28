import json
from pathlib import Path

import pytest

from backend.data import (
    DATA_DIR,
    RUNTIME_JSON_FILES,
    load_runtime_data,
    validate_runtime_data,
)


def test_runtime_data_is_consistent():
    data = load_runtime_data()
    validate_runtime_data(data)
    claims = data["claims.json"]
    assert {claim["coverage_class_id"] for claim in claims} == {
        "PROPERTY_MACHINERY",
        "BUSINESS_INTERRUPTION",
        "THIRD_PARTY_ENVIRONMENTAL",
    }
    assert data["company.json"]["currency"] == "USD"
    assert data["company.json"]["settlement_sign_off_threshold"] == 100_000


def test_runtime_allowlist_excludes_evaluations():
    assert all("eval" not in name for name in RUNTIME_JSON_FILES)
    with pytest.raises(ValueError, match="Evaluation data"):
        load_runtime_data(DATA_DIR / "evals")


def test_runtime_records_are_not_travel_insurance():
    terms = ("baggage", "airline", "hotel", "trip delay", "travel insurance")
    for name in (*RUNTIME_JSON_FILES, "policy_wording.md"):
        text = (DATA_DIR / name).read_text(encoding="utf-8").lower()
        assert not any(term in text for term in terms)


def test_duplicate_identifier_is_rejected(tmp_path: Path):
    for name in RUNTIME_JSON_FILES:
        source = DATA_DIR / name
        (tmp_path / name).write_bytes(source.read_bytes())
    (tmp_path / "policy_wording.md").write_bytes(
        (DATA_DIR / "policy_wording.md").read_bytes()
    )
    claims_path = tmp_path / "claims.json"
    claims = json.loads(claims_path.read_text(encoding="utf-8"))
    claims.append(claims[0])
    claims_path.write_text(json.dumps(claims), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate claim_id"):
        validate_runtime_data(load_runtime_data(tmp_path))
