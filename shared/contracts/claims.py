from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class RoutingDecision(StrEnum):
    AUTO_ACCEPT = "auto_accept"
    HUMAN_REVIEW = "human_review"
    REJECT = "reject"


class ExtractedField(BaseModel):
    value: Any = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_span: str | None = None


class ValidationIssue(BaseModel):
    field: str
    severity: str  # "warning" or "error"
    code: str
    message: str


class ClaimDocumentInput(BaseModel):
    document_id: str
    tenant_id: str = "northwind-mutual"
    source_channel: str = "document_portal"
    document_type: str = "fnol"  # fnol, repair_estimate, police_report, invoice
    raw_text: str
    received_at: str | None = None


class ClaimExtraction(BaseModel):
    # Tier 1 (Critical)
    policy_number: ExtractedField = Field(default_factory=ExtractedField)
    claimant_name: ExtractedField = Field(default_factory=ExtractedField)
    incident_date: ExtractedField = Field(default_factory=ExtractedField)
    loss_type: ExtractedField = Field(default_factory=ExtractedField)
    claimed_amount: ExtractedField = Field(default_factory=ExtractedField)

    # Tier 2 (Standard)
    vehicle_or_property_id: ExtractedField = Field(default_factory=ExtractedField)
    location: ExtractedField = Field(default_factory=ExtractedField)
    repair_vendor: ExtractedField = Field(default_factory=ExtractedField)
    summary: ExtractedField = Field(default_factory=ExtractedField)

    # Risk flags
    bodily_injury_flag: bool = False
    detected_monetary_amounts: list[float] = Field(default_factory=list)


class ClaimProcessingResult(BaseModel):
    correlation_id: str
    document_id: str
    tenant_id: str
    provider: str
    model: str
    extraction: ClaimExtraction
    validation_issues: list[ValidationIssue] = Field(default_factory=list)
    decision: RoutingDecision
    review_reasons: list[str] = Field(default_factory=list)
    review_item_id: str | None = None
    latency_ms: float = 0.0
    token_usage: dict[str, int] = Field(default_factory=dict)


class ReviewQueueItem(BaseModel):
    review_id: str
    correlation_id: str
    tenant_id: str
    document_id: str
    status: str = "pending"  # pending, approved, corrected, rejected
    reasons: list[str] = Field(default_factory=list)
    flagged_fields: list[str] = Field(default_factory=list)
    proposed_extraction: ClaimExtraction
    validation_issues: list[ValidationIssue] = Field(default_factory=list)
    reviewer: str | None = None
    corrected_fields: dict[str, Any] = Field(default_factory=dict)
    resolution_notes: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    resolved_at: str | None = None


class ReviewResolutionRequest(BaseModel):
    tenant_id: str
    reviewer: str
    status: str  # approved, corrected, rejected
    corrected_fields: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None


class AuditEventRecord(BaseModel):
    event_id: str
    correlation_id: str
    tenant_id: str
    component: str
    event_type: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    payload: dict[str, Any] = Field(default_factory=dict)
