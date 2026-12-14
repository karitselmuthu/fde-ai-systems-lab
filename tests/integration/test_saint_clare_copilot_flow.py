from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.app import create_app  # noqa: E402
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

    def test_fastapi_endpoints_when_installed(self) -> None:
        try:
            from fastapi.testclient import TestClient  # type: ignore
        except ImportError:
            self.skipTest("fastapi not installed in current Python environment")

        service = KnowledgeCopilotService()
        app = create_app(service=service)
        client = TestClient(app)

        home = client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Saint Clare Health", home.text)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["tenant_id"], "saint-clare-health")

        docs = client.get("/v1/copilot/documents?user_id=desk.alex&tenant_id=saint-clare-health")
        self.assertEqual(docs.status_code, 200)
        self.assertEqual({d["doc_id"] for d in docs.json()}, {"SCH-POL-001", "SCH-POL-004"})

        cross_tenant = client.post(
            "/v1/copilot/query",
            json={
                "user_id": "adjuster.jordan",
                "tenant_id": "saint-clare-health",
                "query": "HIPAA breach reporting deadline",
            },
        )
        self.assertEqual(cross_tenant.status_code, 403)

        answered = client.post(
            "/v1/copilot/query",
            json={
                "user_id": "nurse.maya",
                "tenant_id": "saint-clare-health",
                "query": "Within how many hours must inpatient medication reconciliation happen?",
            },
        )
        self.assertEqual(answered.status_code, 200)
        self.assertEqual(answered.json()["decision"], "answered")

        denied = client.post(
            "/v1/copilot/query",
            json={
                "user_id": "desk.alex",
                "tenant_id": "saint-clare-health",
                "query": "What is the formal RCA window for sentinel-event peer review committee?",
            },
        )
        self.assertEqual(denied.status_code, 200)
        self.assertEqual(denied.json()["decision"], "refused_access_denied")
        self.assertEqual(denied.json()["citations"], [])

        audits = client.get("/v1/audit-events?tenant_id=saint-clare-health")
        self.assertEqual(audits.status_code, 200)
        self.assertGreaterEqual(len(audits.json()), 4)

        with patch.dict(os.environ, {"ROOT_PATH": "/copilot"}):
            prefixed_app = create_app(service=service)
            self.assertEqual(prefixed_app.root_path, "/copilot")
