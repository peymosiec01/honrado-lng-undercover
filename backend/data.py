"""Load and validate the pilot's explicitly approved runtime data."""

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RUNTIME_JSON_FILES = (
    "company.json",
    "coverage_classes.json",
    "insured_entities.json",
    "insured_assets.json",
    "policies.json",
    "incident_reports.json",
    "supporting_documents.json",
    "handlers.json",
    "claims.json",
)
RUNTIME_TEXT_FILES = ("policy_wording.md",)


def _read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def load_runtime_data(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """Load only the allowlisted runtime files from the data directory."""
    root = data_dir.resolve()
    if root.name == "evals" or "evals" in root.parts:
        raise ValueError("Evaluation data is not available to the runtime")
    loaded = {name: _read_json(root / name) for name in RUNTIME_JSON_FILES}
    loaded.update(
        {name: (root / name).read_text(encoding="utf-8") for name in RUNTIME_TEXT_FILES}
    )
    return loaded


def _ids(records: list[dict[str, Any]], key: str) -> set[str]:
    values = [str(record[key]) for record in records]
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate {key}")
    return set(values)


def validate_runtime_data(data: dict[str, Any]) -> None:
    """Validate identifiers and references in the runtime dataset."""
    claims = data["claims.json"]
    policies = data["policies.json"]
    entities = data["insured_entities.json"]
    assets = data["insured_assets.json"]
    incidents = data["incident_reports.json"]
    documents = data["supporting_documents.json"]
    coverage = data["coverage_classes.json"]
    claim_ids = _ids(claims, "claim_id")
    policy_ids = _ids(policies, "policy_id")
    entity_ids = _ids(entities, "entity_id")
    asset_ids = _ids(assets, "asset_id")
    incident_ids = _ids(incidents, "incident_id")
    document_ids = _ids(documents, "document_id")
    coverage_ids = _ids(coverage, "coverage_class_id")
    _ids(data["handlers.json"], "handler_id")
    for asset in assets:
        _require(asset["entity_id"] in entity_ids, "Asset has unknown entity")
    for policy in policies:
        _require(policy["entity_id"] in entity_ids, "Policy has unknown entity")
        _require(
            policy["coverage_class_id"] in coverage_ids,
            "Policy has unknown coverage class",
        )
        _require(set(policy["asset_ids"]) <= asset_ids, "Policy has unknown asset")
    for document in documents:
        _require(document["claim_id"] in claim_ids, "Document has unknown claim")
    for claim in claims:
        _require(claim["policy_id"] in policy_ids, "Claim has unknown policy")
        _require(claim["entity_id"] in entity_ids, "Claim has unknown entity")
        _require(claim["asset_id"] in asset_ids, "Claim has unknown asset")
        _require(claim["incident_id"] in incident_ids, "Claim has unknown incident")
        _require(
            claim["coverage_class_id"] in coverage_ids,
            "Claim has unknown coverage class",
        )
        _require(
            set(claim["document_ids"]) <= document_ids,
            "Claim has unknown document",
        )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)
