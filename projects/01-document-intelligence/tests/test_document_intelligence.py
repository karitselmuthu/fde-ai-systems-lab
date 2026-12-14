from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
for path in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from eval.evaluate import run_evaluation  # noqa: E402
from shared.contracts.claims import (  # noqa: E402
    ClaimDocumentInput,
    ClaimExtraction,
    ReviewResolutionRequest,
    RoutingDecision,
)
from shared.mock_customer.document_portal.loader import load_synthetic_claims  # noqa: E402
from src.app import create_app, get_ui_html, list_sample_claims  # noqa: E402
from src.extractor import BaseClaimExtractor, ExtractionError  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402


class _FailingExtractor(BaseClaimExtractor):
    provider_name = "mock-failing"
    model_name = "broken-runtime"

    def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
        raise ExtractionError("Simulated local Ollama timeout")


class TestNorthwindDocumentIntelligence(unittest.TestCase):
    def test_clean_fnol_auto_accepts_and_redacts_audit_pii(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1001"], reference_date=date(2026, 12, 14))

        self.assertEqual(result.decision, RoutingDecision.AUTO_ACCEPT)
        self.assertEqual(result.extraction.policy_number.value, "NM-AU-482910")
        self.assertEqual(result.extraction.claimed_amount.value, 2450.0)
        self.assertIsNone(result.review_item_id)
        self.assertTrue(result.extraction.policy_number.evidence_span)

        evt = pipeline.audit_log.emit(
            tenant_id="northwind-mutual",
            component="test",
            event_type="PII_CHECK",
            payload={"contact": "jordan.alvarez@example.com | 555-234-8910 | 123-45-6789"},
        )
        self.assertEqual(
            evt.payload["contact"],
            "[REDACTED_EMAIL] | [REDACTED_PHONE] | [REDACTED_SSN]",
        )

    def test_ambiguous_repair_estimate_routes_to_human_review(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1002"], reference_date=date(2026, 12, 14))

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIsNotNone(result.review_item_id)
        self.assertTrue(
            any("LOW_TIER1_CONFIDENCE" in reason for reason in result.review_reasons)
        )
        self.assertTrue(
            any("CONFLICTING_AMOUNTS" in reason for reason in result.review_reasons)
        )

    def test_high_value_claim_routes_to_human_review(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1003"], reference_date=date(2026, 12, 14))

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("HIGH_VALUE_CLAIM", result.review_reasons)

    def test_injury_and_missing_date_routes_to_human_review(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1004"], reference_date=date(2026, 12, 14))

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("MISSING_CRITICAL_FIELD:incident_date", result.review_reasons)
        self.assertIn("BODILY_INJURY_FLAG", result.review_reasons)

    def test_corrupted_document_is_rejected(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1005"], reference_date=date(2026, 12, 14))

        self.assertEqual(result.decision, RoutingDecision.REJECT)
        self.assertIn("UNREADABLE_DOCUMENT", result.review_reasons)

    def test_extractor_timeout_fails_safe_to_human_review(self) -> None:
        pipeline = DocumentIntelligencePipeline(extractor=_FailingExtractor())
        doc = ClaimDocumentInput(
            document_id="CLM-FAIL-1",
            tenant_id="northwind-mutual",
            raw_text=(
                "Policy Number: NM-AU-123456\n"
                "Claimant Name: Test User\n"
                "Claimed Amount: $500.00"
            ),
        )
        result = pipeline.process(doc)

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)
        self.assertIsNotNone(result.review_item_id)

    def test_review_queue_enforces_tenant_isolation(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        claims = {c.document_id: c for c in load_synthetic_claims(tenant_id="northwind-mutual")}
        result = pipeline.process(claims["CLM-1003"], reference_date=date(2026, 12, 14))
        assert result.review_item_id is not None

        with self.assertRaises(PermissionError):
            pipeline.approval_queue.resolve(
                review_id=result.review_item_id,
                request=ReviewResolutionRequest(
                    tenant_id="other-carrier",
                    reviewer="mallory",
                    status="approved",
                ),
            )

        resolved = pipeline.approval_queue.resolve(
            review_id=result.review_item_id,
            request=ReviewResolutionRequest(
                tenant_id="northwind-mutual",
                reviewer="elena.cho",
                status="approved",
                notes="High-value roof estimate verified.",
            ),
        )
        self.assertEqual(resolved.status, "approved")

    def test_golden_set_meets_northwind_acceptance_targets(self) -> None:
        report = run_evaluation(reference_date=date(2026, 12, 14))
        self.assertTrue(report["passed_acceptance_gate"], msg=f"Eval report failed: {report}")
        self.assertGreaterEqual(report["auto_accepted_tier1_accuracy"], 0.98)
        self.assertGreaterEqual(report["uncertain_case_recall"], 0.95)
        self.assertGreaterEqual(report["stp_rate"], 0.50)

    def test_web_ui_html_and_sample_claims_loader(self) -> None:
        html = get_ui_html()
        self.assertIn("Claims Intake &amp; Uncertain-Case Review Workbench", html)
        self.assertIn("/v1/claims/extract", html)
        self.assertIn("/v1/claims/samples", html)
        self.assertIn("/v1/reviews", html)
        self.assertIn('role="tablist"', html)

        samples = list_sample_claims("northwind-mutual")
        self.assertEqual(len(samples), 6)
        self.assertEqual(list_sample_claims("other-tenant"), [])

        try:
            from fastapi.testclient import TestClient  # type: ignore
        except ImportError:
            return

        client = TestClient(create_app())
        home = client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Northwind Mutual", home.text)
        self.assertEqual(len(client.get("/v1/claims/samples").json()), 6)


if __name__ == "__main__":
    unittest.main()
