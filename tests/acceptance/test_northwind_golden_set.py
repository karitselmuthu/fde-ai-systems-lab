from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

try:
    import pytest

    pytestmark = pytest.mark.acceptance
except ImportError:
    pass

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_01_ROOT = REPO_ROOT / "projects" / "01-document-intelligence"
for path in (str(REPO_ROOT), str(PROJECT_01_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from eval.evaluate import run_evaluation  # noqa: E402


class TestNorthwindAcceptance(unittest.TestCase):
    def test_northwind_golden_set_acceptance_gate(self) -> None:
        report = run_evaluation(reference_date=date(2026, 12, 14))
        self.assertEqual(report["total_cases"], 10)
        self.assertEqual(report["decision_match_rate"], 1.0)
        self.assertGreaterEqual(report["auto_accepted_tier1_accuracy"], 0.98)
        self.assertGreaterEqual(report["overall_tier1_accuracy"], 0.93)
        self.assertGreaterEqual(report["overall_tier2_accuracy"], 0.88)
        self.assertGreaterEqual(report["uncertain_case_recall"], 0.95)
        self.assertGreaterEqual(report["stp_rate"], 0.50)
        self.assertTrue(report["passed_acceptance_gate"])


if __name__ == "__main__":
    unittest.main()
