from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
for path in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.claims import ReviewResolutionRequest  # noqa: E402
from shared.mock_customer.document_portal.loader import load_synthetic_claims  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402


def main() -> None:
    pipeline = DocumentIntelligencePipeline()
    claims = load_synthetic_claims(tenant_id="northwind-mutual")

    print("=== Northwind Mutual Document Intelligence Demo ===")
    print(
        f"Provider: {pipeline.extractor.provider_name} | "
        f"Model: {pipeline.extractor.model_name} | "
        f"Loaded {len(claims)} synthetic claims\n"
    )

    for doc in claims:
        result = pipeline.process(doc)
        print(
            f"[{result.document_id}] decision={result.decision.value} "
            f"policy={result.extraction.policy_number.value} "
            f"amount={result.extraction.claimed_amount.value} "
            f"reasons={result.review_reasons}"
        )

    pending = pipeline.approval_queue.list_items(
        tenant_id="northwind-mutual", status="pending"
    )
    print(f"\nHuman Review Queue: {len(pending)} pending item(s)")
    if pending:
        first = pending[0]
        resolved = pipeline.approval_queue.resolve(
            review_id=first.review_id,
            request=ReviewResolutionRequest(
                tenant_id="northwind-mutual",
                reviewer="elena.cho",
                status="corrected",
                corrected_fields={"policy_number": "NM-AU-771204"},
                notes="Verified policy suffix in ClaimCore.",
            ),
        )
        print(
            f"Resolved sample review {resolved.review_id} ({resolved.document_id}) -> "
            f"status={resolved.status}, corrected={json.dumps(resolved.corrected_fields)}"
        )

    events = pipeline.audit_log.list_events(tenant_id="northwind-mutual")
    print(f"Audit events emitted (PII redacted): {len(events)}")


if __name__ == "__main__":
    main()
