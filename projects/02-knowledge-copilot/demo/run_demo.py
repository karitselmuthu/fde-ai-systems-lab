from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
for path in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.knowledge import KnowledgeQueryRequest  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402


def main() -> None:
    service = KnowledgeCopilotService()
    scenarios = [
        (
            "desk.alex",
            "How quickly must a workforce member report a misdirected PHI fax?",
        ),
        (
            "nurse.maya",
            "Within how many hours of admission must inpatient medication reconciliation happen?",
        ),
        (
            "desk.alex",
            "What are the sentinel-event peer review committee RCA rules?",
        ),
        (
            "compliance.elena",
            "What is the formal RCA window for sentinel-event peer review committee?",
        ),
        (
            "nurse.maya",
            "What antibiotic dosage should I prescribe for patient John Doe?",
        ),
        (
            "compliance.elena",
            "What is the hospital cryptocurrency reimbursement policy?",
        ),
    ]

    print("=== Saint Clare Health Knowledge Copilot Demo ===")
    print(
        f"Provider: {service.generator.provider_name} | "
        f"Model: {service.generator.model_name}\n"
    )

    for user_id, query in scenarios:
        resp = service.answer_query(
            KnowledgeQueryRequest(
                user_id=user_id,
                tenant_id="saint-clare-health",
                query=query,
            )
        )
        cited = [c.chunk_id for c in resp.citations]
        print(
            f"[{user_id} | {resp.role}] decision={resp.decision.value} "
            f"citations={cited} denied_matches={resp.denied_match_count}"
        )
        print(f"  Answer: {resp.answer}\n")

    events = service.audit_log.list_events(tenant_id="saint-clare-health")
    print(f"Audit events emitted (PII redacted): {len(events)}")


if __name__ == "__main__":
    main()
