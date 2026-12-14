from __future__ import annotations

import json
import unittest
from datetime import date

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from eval.evaluate import DEFAULT_GOLDEN_PATH, run_evaluation  # noqa: E402
from shared.contracts.claims import ClaimDocumentInput, RoutingDecision  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402
from src.router import TIER1_FIELDS  # noqa: E402

_mark = suite_marker("acceptance")
if _mark is not None:
    pytestmark = _mark


class TestNorthwindAcceptanceCriteria(unittest.TestCase):
    def test_golden_set_passes_all_northwind_targets(self) -> None:
        report = run_evaluation(reference_date=date(2026, 12, 14))
        self.assertEqual(report["total_cases"], 10)
        self.assertTrue(report["passed_acceptance_gate"], msg=f"Report: {report}")
        self.assertEqual(report["decision_match_rate"], 1.0)
        self.assertGreaterEqual(report["auto_accepted_tier1_accuracy"], 0.98)
        self.assertGreaterEqual(report["overall_tier1_accuracy"], 0.93)
        self.assertGreaterEqual(report["overall_tier2_accuracy"], 0.88)
        self.assertGreaterEqual(report["uncertain_case_recall"], 0.95)
        self.assertGreaterEqual(report["stp_rate"], 0.50)

    def test_auto_accepted_claims_always_include_tier1_evidence_spans(self) -> None:
        cases = json.loads(DEFAULT_GOLDEN_PATH.read_text(encoding="utf-8"))
        pipeline = DocumentIntelligencePipeline()

        for case in cases:
            doc = ClaimDocumentInput.model_validate(case["document"])
            result = pipeline.process(doc, reference_date=date(2026, 12, 14))
            if result.decision == RoutingDecision.AUTO_ACCEPT:
                for field_name in TIER1_FIELDS:
                    field = getattr(result.extraction, field_name)
                    self.assertTrue(
                        bool(field.evidence_span),
                        msg=f"{doc.document_id} missing evidence_span for {field_name}",
                    )
