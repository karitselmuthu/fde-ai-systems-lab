from __future__ import annotations

import time

from shared.contracts.knowledge import (
    CopilotDecision,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    PolicyDocument,
    UserIdentity,
)
from shared.mock_customer.document_portal.loader import load_policy_documents
from shared.mock_customer.identity.directory import IdentityDirectory
from shared.telemetry.audit_events import InMemoryAuditLog, PostgresAuditLog, build_audit_log
from shared.telemetry.correlation import new_correlation_id
from src.config import CopilotConfig, load_copilot_config
from src.generator import BaseAnswerGenerator, GenerationError, build_generator
from src.guardrails import check_query_guardrails
from src.retriever import HybridPolicyRetriever


class KnowledgeCopilotService:
    """ACL-enforced RAG copilot for Saint Clare Health with explicit refusal gates."""

    def __init__(
        self,
        *,
        config: CopilotConfig | None = None,
        documents: list[PolicyDocument] | None = None,
        identity_directory: IdentityDirectory | None = None,
        generator: BaseAnswerGenerator | None = None,
        audit_log: InMemoryAuditLog | PostgresAuditLog | None = None,
    ) -> None:
        self.config = config or load_copilot_config()
        # Load all policies into retriever so tenant + ACL isolation is proven at query time.
        self.documents = (
            documents if documents is not None else load_policy_documents(tenant_id=None)
        )
        self.identity_directory = identity_directory or IdentityDirectory()
        self.retriever = HybridPolicyRetriever(self.documents)
        self.generator = generator or build_generator(self.config.runtime)
        self.audit_log = audit_log or build_audit_log()

    def list_permitted_documents(
        self, *, user_id: str, tenant_id: str = "saint-clare-health"
    ) -> list[PolicyDocument]:
        identity = self.identity_directory.resolve(user_id=user_id, tenant_id=tenant_id)
        return self.retriever.list_permitted_documents(identity=identity, documents=self.documents)

    def answer_query(
        self,
        request: KnowledgeQueryRequest,
        *,
        correlation_id: str | None = None,
    ) -> KnowledgeQueryResponse:
        corr_id = correlation_id or new_correlation_id("rag")
        start = time.perf_counter()

        identity: UserIdentity = self.identity_directory.resolve(
            user_id=request.user_id, tenant_id=request.tenant_id
        )

        self.audit_log.emit(
            tenant_id=identity.tenant_id,
            component="knowledge_copilot",
            event_type="QUERY_RECEIVED",
            correlation_id=corr_id,
            payload={
                "user_id": identity.user_id,
                "role": identity.role,
                "query": request.query,
            },
        )

        allowed, guardrail_reason = check_query_guardrails(request.query)
        if not allowed:
            return self._refuse(
                corr_id=corr_id,
                identity=identity,
                decision=CopilotDecision.REFUSED_OUT_OF_SCOPE,
                reason=guardrail_reason or "Out of scope.",
                retrieved_count=0,
                denied_count=0,
                start=start,
            )

        top_k = request.top_k or self.config.retrieval.top_k
        retrieval = self.retriever.retrieve(
            query=request.query,
            identity=identity,
            top_k=top_k,
            min_score=self.config.retrieval.min_retrieval_score,
        )
        matches = retrieval.authorized_matches

        if not matches and retrieval.denied_match_count > 0:
            return self._refuse(
                corr_id=corr_id,
                identity=identity,
                decision=CopilotDecision.REFUSED_ACCESS_DENIED,
                reason=(
                    f"Access denied: role '{identity.role}' lacks permission for the matching "
                    "restricted policy document(s). Contact Privacy & Risk Compliance."
                ),
                retrieved_count=0,
                denied_count=retrieval.denied_match_count,
                start=start,
            )

        if not matches:
            return self._refuse(
                corr_id=corr_id,
                identity=identity,
                decision=CopilotDecision.REFUSED_NO_EVIDENCE,
                reason=(
                    "No permitted Saint Clare Health policy meets the evidence threshold for "
                    "this question."
                ),
                retrieved_count=0,
                denied_count=0,
                start=start,
            )

        try:
            grounded = self.generator.generate(query=request.query, matches=matches)
        except GenerationError as exc:
            self.audit_log.emit(
                tenant_id=identity.tenant_id,
                component="knowledge_copilot",
                event_type="GENERATION_FAILED",
                correlation_id=corr_id,
                payload={"user_id": identity.user_id, "error": str(exc)},
            )
            return self._refuse(
                corr_id=corr_id,
                identity=identity,
                decision=CopilotDecision.REFUSED_RUNTIME_ERROR,
                reason=(
                    "Knowledge Copilot runtime is temporarily unavailable; please consult the "
                    "official intranet Policy Binder or IT Command Desk."
                ),
                retrieved_count=len(matches),
                denied_count=retrieval.denied_match_count,
                start=start,
            )

        if self.config.retrieval.require_citations and not grounded.citations:
            return self._refuse(
                corr_id=corr_id,
                identity=identity,
                decision=CopilotDecision.REFUSED_NO_EVIDENCE,
                reason="Unable to verify supporting policy citations for this response.",
                retrieved_count=len(matches),
                denied_count=retrieval.denied_match_count,
                start=start,
            )

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        self.audit_log.emit(
            tenant_id=identity.tenant_id,
            component="knowledge_copilot",
            event_type="QUERY_ANSWERED",
            correlation_id=corr_id,
            payload={
                "user_id": identity.user_id,
                "role": identity.role,
                "cited_chunks": [c.chunk_id for c in grounded.citations],
                "latency_ms": latency_ms,
                "token_usage": grounded.usage,
            },
        )
        return KnowledgeQueryResponse(
            correlation_id=corr_id,
            tenant_id=identity.tenant_id,
            user_id=identity.user_id,
            role=identity.role,
            provider=self.generator.provider_name,
            model=self.generator.model_name,
            decision=CopilotDecision.ANSWERED,
            answer=grounded.answer,
            citations=grounded.citations,
            retrieved_chunk_count=len(matches),
            denied_match_count=retrieval.denied_match_count,
            latency_ms=latency_ms,
            token_usage=grounded.usage,
        )

    def _refuse(
        self,
        *,
        corr_id: str,
        identity: UserIdentity,
        decision: CopilotDecision,
        reason: str,
        retrieved_count: int,
        denied_count: int,
        start: float,
    ) -> KnowledgeQueryResponse:
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        self.audit_log.emit(
            tenant_id=identity.tenant_id,
            component="knowledge_copilot",
            event_type="QUERY_REFUSED",
            correlation_id=corr_id,
            payload={
                "user_id": identity.user_id,
                "role": identity.role,
                "decision": decision.value,
                "denied_match_count": denied_count,
                "latency_ms": latency_ms,
            },
        )
        return KnowledgeQueryResponse(
            correlation_id=corr_id,
            tenant_id=identity.tenant_id,
            user_id=identity.user_id,
            role=identity.role,
            provider=self.generator.provider_name,
            model=self.generator.model_name,
            decision=decision,
            answer=f"Refused ({decision.value}): {reason}",
            refusal_reason=reason,
            citations=[],
            retrieved_chunk_count=retrieved_count,
            denied_match_count=denied_count,
            latency_ms=latency_ms,
        )
