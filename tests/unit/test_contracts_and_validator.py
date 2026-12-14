from __future__ import annotations

import unittest
from datetime import date

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import (  # noqa: E402
    ClaimDocumentInput,
    ClaimExtraction,
    ExtractedField,
    RoutingDecision,
)
from shared.telemetry.audit_events import extract_token_usage, redact_pii  # noqa: E402
from src.config import RoutingConfig  # noqa: E402
from src.extractor import BaseClaimExtractor  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402
from src.router import route_claim  # noqa: E402
from src.validator import is_precheck_unreadable, validate_extraction  # noqa: E402

_mark = suite_marker("unit")
if _mark is not None:
    pytestmark = _mark


class TestContractsAndValidatorUnit(unittest.TestCase):
    def test_validate_rejects_bad_policy_and_future_date(self) -> None:
        doc = ClaimDocumentInput(
            document_id="UNIT-001",
            raw_text="Policy Number: BAD-123\nIncident Date: 2028-01-01\nClaimed Amount: $500",
        )
        extraction = ClaimExtraction(
            policy_number=ExtractedField(value="BAD-123", confidence=0.95),
            claimant_name=ExtractedField(value="Alex Rivera", confidence=0.95),
            incident_date=ExtractedField(value="2028-01-01", confidence=0.95),
            loss_type=ExtractedField(value="auto_collision", confidence=0.95),
            claimed_amount=ExtractedField(value=500.0, confidence=0.95),
        )
        issues = validate_extraction(doc, extraction, reference_date=date(2026, 12, 14))
        codes = {issue.code for issue in issues}
        self.assertIn("INVALID_POLICY_FORMAT", codes)
        self.assertIn("FUTURE_INCIDENT_DATE", codes)

    def test_router_escalates_tier1_below_floor(self) -> None:
        extraction = ClaimExtraction(
            policy_number=ExtractedField(value="NM-AU-123456", confidence=0.82),
            claimant_name=ExtractedField(value="Alex Rivera", confidence=0.96),
            incident_date=ExtractedField(value="2026-12-01", confidence=0.96),
            loss_type=ExtractedField(value="auto_collision", confidence=0.96),
            claimed_amount=ExtractedField(value=1200.0, confidence=0.96),
        )
        decision, reasons, flagged = route_claim(extraction, [], RoutingConfig())
        self.assertEqual(decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("LOW_TIER1_CONFIDENCE:policy_number", reasons)
        self.assertIn("policy_number", flagged)

    def test_redact_pii_masks_nested_payloads(self) -> None:
        payload = {
            "email": "claimant@northwind.example",
            "meta": ["555-234-8910", {"ssn": "123-45-6789"}],
        }
        redacted = redact_pii(payload)
        self.assertEqual(redacted["email"], "[REDACTED_EMAIL]")
        self.assertEqual(redacted["meta"][0], "[REDACTED_PHONE]")
        self.assertEqual(redacted["meta"][1]["ssn"], "[REDACTED_SSN]")

    def test_unreadable_scan_short_circuits_before_llm_extractor(self) -> None:
        class _CountingExtractor(BaseClaimExtractor):
            provider_name = "mock-counting"
            model_name = "counting-v1"

            def __init__(self) -> None:
                self.calls = 0

            def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
                self.calls += 1
                raise AssertionError("Extractor must not be called on corrupted/empty scans")

        extractor = _CountingExtractor()
        pipeline = DocumentIntelligencePipeline(extractor=extractor)
        corrupted = ClaimDocumentInput(
            document_id="BAD-SCAN-1",
            tenant_id="northwind-mutual",
            raw_text="CORRUPTED_SCAN_IMAGE_NO_OCR_TEXT",
        )
        self.assertTrue(is_precheck_unreadable(corrupted))
        result = pipeline.process(corrupted)
        self.assertEqual(extractor.calls, 0)
        self.assertEqual(result.decision, RoutingDecision.REJECT)
        self.assertIn("UNREADABLE_DOCUMENT", result.review_reasons)
        self.assertEqual(result.token_usage, {})
        events = pipeline.audit_log.list_events(tenant_id="northwind-mutual")
        self.assertTrue(any(e.payload.get("skipped_llm") is True for e in events))

    def test_extract_token_usage_normalizes_valid_counters(self) -> None:
        usage = extract_token_usage(
            {
                "usage": {
                    "prompt_tokens": 210,
                    "completion_tokens": 85,
                    "total_tokens": 295,
                    "ignored_bool": True,
                }
            }
        )
        expected = {"prompt_tokens": 210, "completion_tokens": 85, "total_tokens": 295}
        self.assertEqual(usage, expected)
        self.assertEqual(extract_token_usage({"usage": {"prompt_tokens": -5}}), {})
        self.assertEqual(extract_token_usage({}), {})


if __name__ == "__main__":
    unittest.main()
