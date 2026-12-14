from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class CopilotDecision(StrEnum):
    ANSWERED = "answered"
    REFUSED_NO_EVIDENCE = "refused_no_evidence"
    REFUSED_ACCESS_DENIED = "refused_access_denied"
    REFUSED_OUT_OF_SCOPE = "refused_out_of_scope"
    REFUSED_RUNTIME_ERROR = "refused_runtime_error"


class UserIdentity(BaseModel):
    user_id: str
    email: str = ""
    display_name: str
    tenant_id: str
    role: str
    department: str
    allowed_acl_groups: list[str] = Field(default_factory=list)


class PolicyDocument(BaseModel):
    doc_id: str
    tenant_id: str
    title: str
    department: str
    acl_groups: list[str] = Field(default_factory=list)
    sensitivity: str = "internal_sop"
    effective_date: str
    sections: dict[str, str] = Field(default_factory=dict)


class PolicyChunk(BaseModel):
    doc_id: str
    chunk_id: str
    tenant_id: str
    title: str
    department: str
    acl_groups: list[str] = Field(default_factory=list)
    sensitivity: str
    section: str
    text: str


class Citation(BaseModel):
    doc_id: str
    chunk_id: str
    title: str
    section: str
    quote: str
    score: float = Field(ge=0.0, le=1.0)


class KnowledgeQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    user_id: str
    tenant_id: str = "saint-clare-health"
    top_k: int | None = Field(default=None, ge=1, le=10)


class KnowledgeQueryResponse(BaseModel):
    correlation_id: str
    tenant_id: str
    user_id: str
    role: str
    provider: str
    model: str
    decision: CopilotDecision
    answer: str
    refusal_reason: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    retrieved_chunk_count: int = 0
    denied_match_count: int = 0
    latency_ms: float = 0.0
    token_usage: dict[str, int] = Field(default_factory=dict)
