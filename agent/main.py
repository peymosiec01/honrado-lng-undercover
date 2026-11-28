"""The H-LNG Insurance Claims Agent and command-line entry point."""

import json
import os
import sys
from collections.abc import Sequence
from typing import Any

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
HTTP_NOT_FOUND = 404


class BackendRequestError(RuntimeError):
    """Report a rejected backend request without exposing transport details."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(f"Backend returned {status_code}: {detail}")
        self.status_code = status_code


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=20)


def _request(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    with backend() as client:
        response = client.request(method, path, json=payload)
    if not response.is_success:
        raise BackendRequestError(response.status_code, response.text)
    return response.json()


def _tool_request(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    try:
        return _request(method, path, payload)
    except BackendRequestError as error:
        return {"error": str(error), "status_code": error.status_code}


@tool
def read_claim(claim_id: str) -> str:
    """Read the complete policy and evidence context for one claim."""
    return json.dumps(_tool_request("GET", f"/api/claims/{claim_id}"))


@tool
def read_agent_instructions() -> str:
    """Read the authoritative instructions for the claims agent."""
    return str(_request("GET", "/api/agent/instructions")["instructions"])


@tool
def start_claim(claim_id: str) -> str:
    """Move one waiting claim into processing."""
    return json.dumps(_tool_request("POST", f"/api/claims/{claim_id}/start"))


@tool
def record_event(
    claim_id: str, event_type: str, message: str, details: dict[str, str]
) -> str:
    """Record an observable status, evidence check or tool action."""
    payload = {"event_type": event_type, "message": message, "details": details}
    return json.dumps(_tool_request("POST", f"/api/claims/{claim_id}/events", payload))


@tool
def calculate_settlement(  # noqa: PLR0913, PLR0917
    claim_id: str,
    eligible_loss: float,
    waiting_period_adjustment: float,
    deductible: float,
    limit: float,
    sublimit: float,
    prior_payments: float,
) -> str:
    """Calculate settlement deterministically from eligible loss and policy terms."""
    inputs = {
        "eligible_loss": eligible_loss,
        "waiting_period_adjustment": waiting_period_adjustment,
        "deductible": deductible,
        "limit": limit,
        "sublimit": sublimit,
        "prior_payments": prior_payments,
    }
    return json.dumps(
        _tool_request("POST", f"/api/claims/{claim_id}/calculate", inputs)
    )


@tool
def record_decision(  # noqa: PLR0913, PLR0917
    claim_id: str,
    decision: str,
    recommended_settlement: float,
    explanation: str,
    policy_citations: list[str],
    evidence: list[str],
    referral_requirements: list[str],
) -> str:
    """Record one approve, decline or refer decision with evidence and citations."""
    payload = {
        "decision": decision,
        "recommended_settlement": recommended_settlement,
        "explanation": explanation,
        "policy_citations": policy_citations,
        "evidence": evidence,
        "referral_requirements": referral_requirements,
    }
    return json.dumps(
        _tool_request("POST", f"/api/claims/{claim_id}/decision", payload)
    )


@tool
def request_payment(claim_id: str, amount: float) -> str:
    """Request a backend-controlled simulated payment for an approved claim."""
    return json.dumps(
        _tool_request("POST", f"/api/claims/{claim_id}/payment", {"amount": amount})
    )


TOOLS = [
    read_claim,
    start_claim,
    record_event,
    calculate_settlement,
    record_decision,
    request_payment,
]


def model() -> ChatOpenAI:
    """Return the configured OpenRouter model."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    instructions = read_agent_instructions.invoke({})
    claims_agent = create_agent(llm or model(), tools=TOOLS, system_prompt=instructions)
    result = claims_agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        f"Process claim {claim_id}. Use only backend tools. Record "
                        "public events and complete the decision workflow."
                    ),
                }
            ]
        },
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].text


def waiting_claims() -> list[str]:
    """Return waiting claim identifiers in backend queue order."""
    claims = _request("GET", "/api/claims")
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def claim_exists(claim_id: str) -> bool:
    """Return whether the backend has the requested claim."""
    try:
        _request("GET", f"/api/claims/{claim_id}")
    except BackendRequestError as error:
        if error.status_code == HTTP_NOT_FOUND:
            return False
        raise
    return True


def cli(arguments: Sequence[str] | None = None) -> int:
    """Process one requested claim or every waiting claim in queue order."""
    args = list(sys.argv[1:] if arguments is None else arguments)
    if len(args) > 1:
        print("Usage: uv run -m agent [CLAIM_ID]", file=sys.stderr)
        return 2
    if args:
        claim_id = args[0]
        if not claim_exists(claim_id):
            print(f"Claim not found: {claim_id}", file=sys.stderr)
            return 1
        print(run(claim_id, f"cli-{claim_id}"))
        return 0
    for claim_id in waiting_claims():
        print(run(claim_id, f"queue-{claim_id}"))
    return 0
