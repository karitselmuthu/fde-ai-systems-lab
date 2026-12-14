from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

try:
    import pytest

    pytestmark = pytest.mark.unit
except ImportError:
    pass

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_01_ROOT = REPO_ROOT / "projects" / "01-document-intelligence"
for path in (str(REPO_ROOT), str(PROJECT_01_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.claims import (  # noqa: E402
    ClaimDocumentInput,
    ClaimExtraction,
    ExtractedField,
    RoutingDecision,
)
from shared.telemetry.audit_events import redact_pii  # noqa: E402
from src.config import RoutingConfig  # noqa: E402
from src.router import route_claim  # noqa: E402
from src.validator import validate_extraction  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
