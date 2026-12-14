from __future__ import annotations

import os
import unittest
from datetime import date
from unittest.mock import patch

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from pydantic import ValidationError  # noqa: E402

from shared.contracts.claims import (  # noqa: E402
    ClaimDocumentInput,
    ClaimExtraction,
    ExtractedField,
    RoutingDecision,
)
from shared.telemetry.correlation import (  # noqa: E402
    get_correlation_id,
    new_correlation_id,
    set_correlation_id,
)
from src.config import RoutingConfig, load_pipeline_config  # noqa: E402
from src.router import route_claim  # noqa: E402
from src.validator import validate_extraction  # noqa: E402

_mark = suite_marker("unit")
if _mark is not None:
    pytestmark = _mark


def _valid_extraction() -> ClaimExtraction:
    return ClaimExtraction(
        policy_number=ExtractedField(
            value="NM-AU-123456", confidence=0.97, evidence_span="NM-AU-123456"
        ),
        claimant_name=ExtractedField(
            value="Jordan Alvarez", confidence=0.96, evidence_span="Jordan Alvarez"
        ),
        incident_date=ExtractedField(
            value="2026-11-28", confidence=0.96, evidence_span="2026-11-28"
        ),
        loss_type=ExtractedField(
            value="auto_collision", confidence=0.95, evidence_span="auto_collision"
        ),
        claimed_amount=ExtractedField(
            value=2450.0, confidence=0.96, evidence_span="$2,450.00"
        ),
        vehicle_or_property_id=ExtractedField(
            value="VIN-123", confidence=0.92, evidence_span="VIN-123"
        ),
        location=ExtractedField(
            value="Columbus, OH", confidence=0.91, evidence_span="Columbus, OH"
        ),
        repair_vendor=ExtractedField(
            value="Buckeye Auto", confidence=0.90, evidence_span="Buckeye Auto"
        ),
        summary=ExtractedField(
            value="Minor fender damage",
            confidence=0.89,
            evidence_span="Minor fender damage",
        ),
    )


class TestContractsAndTelemetry(unittest.TestCase):
    def test_extracted_field_confidence_bounds(self) -> None:
        with self.assertRaises(ValidationError):
            ExtractedField(value="x", confidence=1.2)
        with self.assertRaises(ValidationError):
            ExtractedField(value="x", confidence=-0.1)

    def test_correlation_id_lifecycle(self) -> None:
        cid = new_correlation_id("test")
        self.assertTrue(cid.startswith("test-"))
        self.assertEqual(get_correlation_id(), cid)
        set_correlation_id("explicit-corr-123")
        self.assertEqual(get_correlation_id(), "explicit-corr-123")

    def test_config_loads_yaml_and_env_overrides(self) -> None:
        with patch.dict(os.environ, {"LLM_PROVIDER": "openai_compatible", "LLM_MODEL": "qwen2.5"}):
            cfg = load_pipeline_config()
            self.assertEqual(cfg.runtime.provider, "openai_compatible")
            self.assertEqual(cfg.runtime.model, "qwen2.5")
            self.assertEqual(cfg.client.tenant_id, "northwind-mutual")


class TestNorthwindValidatorAndRouter(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = ClaimDocumentInput(
            document_id="UNIT-1",
            tenant_id="northwind-mutual",
            raw_text=(
                "Policy Number: NM-AU-123456\n"
                "Claimant Name: Jordan Alvarez\n"
                "Incident Date: 2026-11-28"
            ),
        )
        self.routing_cfg = RoutingConfig()

    def test_valid_claim_passes_validation_and_auto_accepts(self) -> None:
        ext = _valid_extraction()
        issues = validate_extraction(self.doc, ext, reference_date=date(2026, 12, 14))
        self.assertEqual(issues, [])
        decision, reasons, flagged = route_claim(ext, issues, self.routing_cfg)
        self.assertEqual(decision, RoutingDecision.AUTO_ACCEPT)
        self.assertEqual(reasons, [])
        self.assertEqual(flagged, [])

    def test_invalid_policy_and_future_date_emit_validation_errors(self) -> None:
        ext = _valid_extraction()
        ext.policy_number = ExtractedField(value="BAD-99", confidence=0.99)
        ext.incident_date = ExtractedField(value="2028-01-01", confidence=0.99)
        issues = validate_extraction(self.doc, ext, reference_date=date(2026, 12, 14))
        codes = {i.code for i in issues}
        self.assertIn("INVALID_POLICY_FORMAT", codes)
        self.assertIn("FUTURE_INCIDENT_DATE", codes)

    def test_non_positive_amount_and_unknown_loss_type(self) -> None:
        ext = _valid_extraction()
        ext.claimed_amount = ExtractedField(value=-50.0, confidence=0.99)
        ext.loss_type = ExtractedField(value="space_meteor", confidence=0.99)
        issues = validate_extraction(self.doc, ext, reference_date=date(2026, 12, 14))
        codes = {i.code for i in issues}
        self.assertIn("NON_POSITIVE_AMOUNT", codes)
        self.assertIn("UNKNOWN_LOSS_TYPE", codes)

    def test_low_tier2_confidence_triggers_human_review(self) -> None:
        ext = _valid_extraction()
        ext.repair_vendor = ExtractedField(value="Uncertain Shop", confidence=0.55)
        decision, reasons, flagged = route_claim(ext, [], self.routing_cfg)
        self.assertEqual(decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("LOW_TIER2_CONFIDENCE:repair_vendor", reasons)
        self.assertIn("repair_vendor", flagged)

    def test_high_value_and_injury_trigger_human_review(self) -> None:
        ext = _valid_extraction()
        ext.claimed_amount = ExtractedField(value=15001.0, confidence=0.99)
        ext.bodily_injury_flag = True
        decision, reasons, _ = route_claim(ext, [], self.routing_cfg)
        self.assertEqual(decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("HIGH_VALUE_CLAIM", reasons)
        self.assertIn("BODILY_INJURY_FLAG", reasons)
