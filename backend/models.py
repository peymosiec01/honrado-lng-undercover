"""Validated write contracts for claim processing."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class EventRequest(BaseModel):
    event_type: Literal["status", "evidence_check", "tool_action"]
    message: str = Field(min_length=1)
    details: dict[str, str]


class CalculationRequest(BaseModel):
    eligible_loss: Decimal = Field(ge=0)
    waiting_period_adjustment: Decimal = Field(ge=0)
    deductible: Decimal = Field(ge=0)
    limit: Decimal = Field(ge=0)
    sublimit: Decimal = Field(ge=0)
    prior_payments: Decimal = Field(ge=0)


class DecisionRequest(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    recommended_settlement: Decimal = Field(ge=0)
    explanation: str = Field(min_length=1)
    policy_citations: list[str] = Field(min_length=1)
    evidence: list[str] = Field(min_length=1)
    referral_requirements: list[str]


class SignOffRequest(BaseModel):
    handler_id: str = Field(min_length=1)
    note: str = Field(min_length=1)


class PaymentRequest(BaseModel):
    amount: Decimal = Field(gt=0)
