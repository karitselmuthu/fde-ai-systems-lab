from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

try:
    import pytest

    pytestmark = pytest.mark.integration
except ImportError:
    pass

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_01_ROOT = REPO_ROOT / "projects" / "01-document-intelligence"
for path in (str(REPO_ROOT), str(PROJECT_01_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.claims import ReviewResolutionRequest, RoutingDecision  # noqa: E402
from shared.mock_customer.document_portal.loader import load_synthetic_claims  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402


class TestPortalPipelineQueueIntegration(unittest.TestCase):
    def test_synthetic_claims_flow_into_queue_and_audit_log(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        docs = load_synthetic_claims(tenant_id="northwind-mutual")
        self.assertEqual(len(docs), 6)

        results = [
            pipeline.process(doc, reference_date=date(2026, 12, 14)) for doc in docs
        ]
        decisions = {r.document_id: r.decision for r in results}

        self.assertEqual(decisions["CLM-1001"], RoutingDecision.AUTO_ACCEPT)
        self.assertEqual(decisions["CLM-1002"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1003"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1004"], RoutingDecision.HUMAN_REVIEW)
        self.assertEqual(decisions["CLM-1005"], RoutingDecision.REJECT)
        self.assertEqual(decisions["CLM-1006"], RoutingDecision.AUTO_ACCEPT)

        pending = pipeline.approval_queue.list_items(
            tenant_id="northwind-mutual", status="pending"
        )
        self.assertEqual(len(pending), 3)

        resolved = pipeline.approval_queue.resolve(
            review_id=pending[0].review_id,
            request=ReviewResolutionRequest(
                tenant_id="northwind-mutual",
                reviewer="elena.cho",
                status="approved",
                notes="Verified during integration test.",
            ),
        )
        self.assertEqual(resolved.status, "approved")

        events = pipeline.audit_log.list_events(tenant_id="northwind-mutual")
        self.assertEqual(len(events), 12)
        corr_ids = {r.correlation_id for r in results}
        self.assertTrue(all(e.correlation_id in corr_ids for e in events))


if __name__ == "__main__":
    unittest.main()
