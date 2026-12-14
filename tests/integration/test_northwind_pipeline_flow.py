from __future__ import annotations

import unittest
from datetime import date

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import ReviewResolutionRequest, RoutingDecision  # noqa: E402
from shared.mock_customer.document_portal.loader import load_synthetic_claims  # noqa: E402
from src.app import create_app  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402

_mark = suite_marker("integration")
if _mark is not None:
    pytestmark = _mark


class TestNorthwindIntegrationFlow(unittest.TestCase):
    def test_portal_to_pipeline_to_review_queue_and_audit(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = load_synthetic_claims(tenant_id="northwind-mutual")
        self.assertEqual(len(claims), 6)

        results = [
            pipeline.process(doc, reference_date=date(2026, 12, 14))
            for doc in claims
        ]
        decisions = {r.document_id: r.decision for r in results}
        self.assertEqual(decisions["CLM-1001"], RoutingDecision.AUTO_ACCEPT)
        self.assertEqual(decisions["CLM-1002"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1003"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1004"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1005"], RoutingDecision.REJECT)
        self.assertEqual(decisions["CLM-1006"], RoutingDecision.AUTO_ACCEPT)

        pending = pipeline.approval_queue.list_items(
            tenant_id="northwind-mutual", status="pending"
        )
        self.assertEqual(len(pending), 3)

        target = next(item for item in pending if item.document_id == "CLM-1002")
        resolved = pipeline.approval_queue.resolve(
            review_id=target.review_id,
            request=ReviewResolutionRequest(
                tenant_id="northwind-mutual",
                reviewer="elena.cho",
                status="corrected",
                corrected_fields={"policy_number": "NM-AU-771204", "claimed_amount": 4820.0},
                notes="Confirmed total estimate over deductible.",
            ),
        )
        self.assertEqual(resolved.status, "corrected")
        self.assertEqual(resolved.corrected_fields["policy_number"], "NM-AU-771204")

        events = pipeline.audit_log.list_events(tenant_id="northwind-mutual")
        self.assertEqual(len(events), 12)  # 2 events (STARTED + DECISION) per document
        corr_ids_for_clm_1002 = {
            e.correlation_id for e in events if e.payload.get("document_id") == "CLM-1002"
        }
        self.assertEqual(corr_ids_for_clm_1002, {target.correlation_id})

    def test_fastapi_endpoints_when_installed(self) -> None:
        try:
            from fastapi.testclient import TestClient  # type: ignore
        except ImportError:
            self.skipTest("fastapi not installed in current Python environment")

        pipeline = DocumentIntelligencePipeline()
        app = create_app(pipeline=pipeline)
        client = TestClient(app)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["tenant_id"], "northwind-mutual")

        resp = client.post(
            "/v1/claims/extract",
            json={
                "document_id": "HTTP-001",
                "tenant_id": "northwind-mutual",
                "raw_text": (
                    "Policy Number: NM-AU-555111\nClaimant Name: Taylor Reed\n"
                    "Incident Date: 2026-12-01\nLoss Type: auto_collision\n"
                    "Claimed Amount: $1,950.00"
                ),
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["decision"], "auto_accept")
