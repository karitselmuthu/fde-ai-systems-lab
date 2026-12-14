from __future__ import annotations

import unittest
from datetime import date

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import ClaimDocumentInput, ReviewResolutionRequest  # noqa: E402
from shared.mock_customer.document_portal.loader import load_synthetic_claims  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402

_mark = suite_marker("security")
if _mark is not None:
    pytestmark = _mark


class TestTenantIsolationAndPII(unittest.TestCase):
    def test_cross_tenant_queue_access_and_resolution_denied(self) -> None:
        pipeline = DocumentIntelligencePipeline()
        doc = ClaimDocumentInput(
            document_id="SEC-001",
            tenant_id="northwind-mutual",
            raw_text=(
                "Policy Number: NM-HO-339104\n"
                "Claimant Name: Marcus Holloway\n"
                "Incident Date: 2026-11-30\n"
                "Loss Type: property_hail\n"
                "Claimed Amount: $24,500.00"
            ),
        )
        result = pipeline.process(doc, reference_date=date(2026, 12, 14))
        self.assertIsNotNone(result.review_item_id)
        assert result.review_item_id is not None

        self.assertEqual(pipeline.approval_queue.list_items(tenant_id="other-tenant"), [])
        self.assertEqual(pipeline.audit_log.list_events(tenant_id="other-tenant"), [])

        with self.assertRaises(PermissionError):
            pipeline.approval_queue.get_item(
                review_id=result.review_item_id, tenant_id="other-tenant"
            )

        with self.assertRaises(PermissionError):
            pipeline.approval_queue.resolve(
                review_id=result.review_item_id,
                request=ReviewResolutionRequest(
                    tenant_id="other-tenant",
                    reviewer="attacker",
                    status="approved",
                ),
            )

    def test_loader_filters_by_tenant(self) -> None:
        self.assertEqual(load_synthetic_claims(tenant_id="unknown-tenant"), [])


if __name__ == "__main__":
    unittest.main()
