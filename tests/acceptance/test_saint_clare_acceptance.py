from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from eval.evaluate import DEFAULT_GOLDEN_PATH, run_evaluation  # noqa: E402
from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402

_mark = suite_marker("acceptance")
if _mark is not None:
    pytestmark = _mark


class TestSaintClareAcceptanceCriteria(unittest.TestCase):
    def test_golden_set_meets_all_saint_clare_targets(self) -> None:
        report = run_evaluation()
        self.assertEqual(report["total_cases"], 10)
        self.assertEqual(report["acl_enforcement_rate"], 1.0)
        self.assertGreaterEqual(report["citation_grounding_rate"], 0.95)
        self.assertGreaterEqual(report["answer_accuracy"], 0.90)
        self.assertGreaterEqual(report["refusal_recall"], 0.95)
        self.assertGreaterEqual(report["decision_match_rate"], 0.90)
        self.assertTrue(report["passed_acceptance_gate"])

    def test_answered_cases_cite_only_permitted_docs_and_refusals_have_no_citations(self) -> None:
        service = KnowledgeCopilotService()
        cases = json.loads(Path(DEFAULT_GOLDEN_PATH).read_text(encoding="utf-8"))
        for case in cases:
            permitted = {
                doc.doc_id
                for doc in service.list_permitted_documents(
                    user_id=case["user_id"], tenant_id=case["tenant_id"]
                )
            }
            resp = service.answer_query(
                KnowledgeQueryRequest(
                    user_id=case["user_id"],
                    tenant_id=case["tenant_id"],
                    query=case["query"],
                )
            )
            if resp.decision == CopilotDecision.ANSWERED:
                self.assertTrue(resp.citations)
                for citation in resp.citations:
                    self.assertIn(citation.doc_id, permitted)
                    self.assertIn(f"[{citation.chunk_id}]", resp.answer)
            else:
                self.assertEqual(resp.citations, [])
