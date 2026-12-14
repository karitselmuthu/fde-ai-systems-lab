from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests._helpers import PROJECT_01_ROOT, ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

import sys  # noqa: E402

_p01_tests = str(PROJECT_01_ROOT / "tests")
if _p01_tests not in sys.path:
    sys.path.insert(0, _p01_tests)

from run_tracked import execute_tracked_run  # noqa: E402

_mark = suite_marker("unit")
if _mark is not None:
    pytestmark = _mark


class TestCatalogueAndRunTracking(unittest.TestCase):
    def test_catalogue_contains_required_metadata_and_planned_distinction(self) -> None:
        cat_path = PROJECT_01_ROOT / "tests" / "catalogue.json"
        cases = json.loads(cat_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cases), 10)

        required_keys = {
            "test_id",
            "requirement",
            "component_and_scenario",
            "input_fixture",
            "expected_result",
            "test_type",
            "lifecycle_state",
        }
        ids: set[str] = set()
        states: set[str] = set()
        for case in cases:
            self.assertTrue(required_keys.issubset(case.keys()), msg=f"Missing keys in {case}")
            self.assertNotIn(case["test_id"], ids)
            ids.add(case["test_id"])
            states.add(case["lifecycle_state"])

        self.assertIn("implemented", states)
        self.assertIn("planned", states)

    def test_tracked_run_records_history_without_mutating_catalogue(self) -> None:
        cat_path = PROJECT_01_ROOT / "tests" / "catalogue.json"
        before_text = cat_path.read_text(encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmpdir:
            payload = execute_tracked_run(
                catalogue_path=cat_path,
                runs_dir=Path(tmpdir),
                runner_name="unit-test-runner",
            )
            self.assertEqual(cat_path.read_text(encoding="utf-8"), before_text)
            self.assertIn("run_details", payload)
            self.assertEqual(payload["run_details"]["runner"], "unit-test-runner")
            self.assertEqual(payload["summary"]["fail"], 0)
            self.assertGreaterEqual(payload["summary"]["pass"], 9)
            self.assertGreaterEqual(payload["summary"]["not_run"], 1)
            self.assertTrue((Path(tmpdir) / f"{payload['run_id']}.json").exists())
            self.assertTrue((Path(tmpdir) / "latest-run.md").exists())
