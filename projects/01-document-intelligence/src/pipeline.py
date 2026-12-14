from __future__ import annotations

import time
from datetime import date

from shared.contracts.claims import (
    ClaimDocumentInput,
    ClaimExtraction,
    ClaimProcessingResult,
    RoutingDecision,
    ValidationIssue,
)
from shared.mock_customer.approvals.queue import (
    HumanApprovalQueue,
    PostgresApprovalQueue,
    build_approval_queue,
)
from shared.telemetry.audit_events import InMemoryAuditLog, PostgresAuditLog, build_audit_log
from shared.telemetry.correlation import new_correlation_id
from src.config import PipelineConfig, load_pipeline_config
from src.extractor import BaseClaimExtractor, ExtractionError, build_extractor
from src.router import route_claim
from src.validator import is_precheck_unreadable, validate_extraction


class DocumentIntelligencePipeline:
    """End-to-end claims extraction, validation, and uncertain-case routing pipeline."""

    def __init__(
        self,
        *,
        config: PipelineConfig | None = None,
        extractor: BaseClaimExtractor | None = None,
        approval_queue: HumanApprovalQueue | PostgresApprovalQueue | None = None,
        audit_log: InMemoryAuditLog | PostgresAuditLog | None = None,
    ) -> None:
        self.config = config or load_pipeline_config()
        self.extractor = extractor or build_extractor(self.config.runtime)
        self.approval_queue = approval_queue or build_approval_queue()
        self.audit_log = audit_log or build_audit_log()

    def process(
        self,
        document: ClaimDocumentInput,
        *,
        correlation_id: str | None = None,
        reference_date: date | None = None,
    ) -> ClaimProcessingResult:
        corr_id = correlation_id or new_correlation_id("clm")
        start = time.perf_counter()

        self.audit_log.emit(
            tenant_id=document.tenant_id,
            component="doc_intel_pipeline",
            event_type="EXTRACTION_STARTED",
            correlation_id=corr_id,
            payload={
                "document_id": document.document_id,
                "document_type": document.document_type,
                "provider": self.extractor.provider_name,
            },
        )

        validation_issues: list[ValidationIssue] = []
        review_reasons: list[str] = []
        flagged_fields: list[str] = []
        token_usage: dict[str, int] = {}
        skipped_llm = False

        if is_precheck_unreadable(document):
            # Cost & latency guard: avoid spending LLM tokens on empty or corrupted scans.
            skipped_llm = True
            extraction = ClaimExtraction()
            validation_issues = validate_extraction(
                document, extraction, reference_date=reference_date
            )
            decision, review_reasons, flagged_fields = route_claim(
                extraction, validation_issues, self.config.routing
            )
        else:
            try:
                extraction, token_usage = self.extractor.extract_with_usage(document)
            except ExtractionError as exc:
                # Fail safe: never silently drop a claim when the LLM runtime fails.
                extraction = ClaimExtraction()
                decision = RoutingDecision.HUMAN_REVIEW
                review_reasons = ["EXTRACTION_FAILED"]
                flagged_fields = ["raw_text"]
                validation_issues = [
                    ValidationIssue(
                        field="raw_text",
                        severity="error",
                        code="EXTRACTION_FAILED",
                        message=str(exc),
                    )
                ]
                self.audit_log.emit(
                    tenant_id=document.tenant_id,
                    component="doc_intel_pipeline",
                    event_type="EXTRACTION_FAILED",
                    correlation_id=corr_id,
                    payload={"document_id": document.document_id, "error": str(exc)},
                )
            else:
                validation_issues = validate_extraction(
                    document, extraction, reference_date=reference_date
                )
                decision, review_reasons, flagged_fields = route_claim(
                    extraction, validation_issues, self.config.routing
                )

        review_item_id: str | None = None
        if decision == RoutingDecision.HUMAN_REVIEW:
            review_item = self.approval_queue.enqueue(
                correlation_id=corr_id,
                tenant_id=document.tenant_id,
                document_id=document.document_id,
                reasons=review_reasons,
                flagged_fields=flagged_fields,
                proposed_extraction=extraction,
                validation_issues=validation_issues,
            )
            review_item_id = review_item.review_id

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        self.audit_log.emit(
            tenant_id=document.tenant_id,
            component="doc_intel_pipeline",
            event_type="ROUTING_DECISION",
            correlation_id=corr_id,
            payload={
                "document_id": document.document_id,
                "decision": decision.value,
                "review_reasons": review_reasons,
                "review_item_id": review_item_id,
                "latency_ms": latency_ms,
                "skipped_llm": skipped_llm,
                "token_usage": token_usage,
                "claimant_name": extraction.claimant_name.value,
            },
        )

        return ClaimProcessingResult(
            correlation_id=corr_id,
            document_id=document.document_id,
            tenant_id=document.tenant_id,
            provider=self.extractor.provider_name,
            model=self.extractor.model_name,
            extraction=extraction,
            validation_issues=validation_issues,
            decision=decision,
            review_reasons=review_reasons,
            review_item_id=review_item_id,
            latency_ms=latency_ms,
            token_usage=token_usage,
        )
