from __future__ import annotations

import unittest

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402

_mark = suite_marker("security")
if _mark is not None:
    pytestmark = _mark


class TestSaintClareACLIsolation(unittest.TestCase):
    def test_restricted_policy_never_leaks_to_unauthorized_roles(self) -> None:
        service = KnowledgeCopilotService()
        for user_id in ("desk.alex", "billing.sam", "nurse.maya", "dr.patel"):
            resp = service.answer_query(
                KnowledgeQueryRequest(
                    user_id=user_id,
                    tenant_id="saint-clare-health",
                    query="sentinel-event root cause analysis peer-review committee vault",
                )
            )
            self.assertEqual(resp.decision, CopilotDecision.REFUSED_ACCESS_DENIED)
            self.assertEqual(resp.citations, [])
            self.assertNotIn("Compliance Vault", resp.answer)
            self.assertNotIn("45 calendar days", resp.answer)

    def test_query_pii_is_redacted_in_audit_log(self) -> None:
        service = KnowledgeCopilotService()
        service.answer_query(
            KnowledgeQueryRequest(
                user_id="desk.alex",
                tenant_id="saint-clare-health",
                query="Can john.doe@patient.org call 555-321-7788 about HIPAA fax breach?",
            )
        )
        events = service.audit_log.list_events(tenant_id="saint-clare-health")
        received = [e for e in events if e.event_type == "QUERY_RECEIVED"][0]
        self.assertNotIn("john.doe@patient.org", received.payload["query"])
        self.assertNotIn("555-321-7788", received.payload["query"])
