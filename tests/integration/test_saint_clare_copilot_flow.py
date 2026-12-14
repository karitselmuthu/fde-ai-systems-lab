from __future__ import annotations

import unittest

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402

_mark = suite_marker("integration")
if _mark is not None:
    pytestmark = _mark


class TestSaintClareCopilotFlowIntegration(unittest.TestCase):
    def test_identity_to_acl_retrieval_to_grounded_answer_and_audit(self) -> None:
        service = KnowledgeCopilotService()
        permitted_desk = service.list_permitted_documents(
            user_id="desk.alex", tenant_id="saint-clare-health"
        )
        permitted_ids = {doc.doc_id for doc in permitted_desk}
        self.assertEqual(permitted_ids, {"SCH-POL-001", "SCH-POL-004"})

        resp = service.answer_query(
            KnowledgeQueryRequest(
                user_id="billing.sam",
                tenant_id="saint-clare-health",
                query=(
                    "How many hours before a non-emergent outpatient MRI or CT scan "
                    "is prior authorization required?"
                ),
            )
        )
        self.assertEqual(resp.decision, CopilotDecision.ANSWERED)
        self.assertIn("72 hours", resp.answer)
        self.assertTrue(any(c.doc_id == "SCH-POL-003" for c in resp.citations))

        events = service.audit_log.list_events(tenant_id="saint-clare-health")
        self.assertEqual(len(events), 2)
        self.assertEqual({e.event_type for e in events}, {"QUERY_RECEIVED", "QUERY_ANSWERED"})
