import inspect
import json

from fastapi.testclient import TestClient

from agent import main as agent_main
from agent.main import TOOLS
from backend.data import RUNTIME_JSON_FILES, RUNTIME_TEXT_FILES


def test_evaluation_data_is_absent_from_runtime_surfaces(client: TestClient):
    assert all("eval" not in name.lower() for name in RUNTIME_JSON_FILES)
    assert all("eval" not in name.lower() for name in RUNTIME_TEXT_FILES)
    surfaces = [
        client.get("/api/claims").json(),
        client.get("/api/claims/CLM-1001").json(),
        client.get("/api/agent/instructions").json(),
    ]
    assert "data/evals" not in json.dumps(surfaces).lower()
    assert {runtime_tool.name for runtime_tool in TOOLS} == {
        "read_claim",
        "start_claim",
        "record_event",
        "calculate_settlement",
        "record_decision",
        "request_payment",
    }
    source = inspect.getsource(agent_main).lower()
    assert "data/evals" not in source
    assert "pathlib" not in source
