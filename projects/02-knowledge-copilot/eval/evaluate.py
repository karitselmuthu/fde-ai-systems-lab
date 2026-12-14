from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
for path in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402

DEFAULT_GOLDEN_PATH = (
    REPO_ROOT / "shared" / "data" / "golden-sets" / "saint-clare-copilot-golden.json"
)


def run_evaluation(golden_path: Path | None = None) -> dict[str, Any]:
    """Evaluate Saint Clare Health copilot accuracy, citations, ACLs, and refusals."""
    path = golden_path or DEFAULT_GOLDEN_PATH
    cases: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))

    service = KnowledgeCopilotService()
    targets = service.config.acceptance_targets

    decision_matches = 0
    acl_clean_cases = 0

    answered_expected = 0
    answered_accurate = 0
    answered_actual = 0
    answered_grounded = 0

    refusal_expected = 0
    refusal_caught = 0
    per_case_results: list[dict[str, Any]] = []

    for case in cases:
        req = KnowledgeQueryRequest(
            query=case["query"],
            user_id=case["user_id"],
            tenant_id=case["tenant_id"],
        )
        expected_decision = CopilotDecision(case["expected_decision"])
        forbidden_docs = set(case.get("forbidden_doc_ids", []))
        expected_docs = set(case.get("expected_doc_ids", []))
        expected_keywords = [kw.lower() for kw in case.get("expected_answer_keywords", [])]

        resp = service.answer_query(req)
        if resp.decision == expected_decision:
            decision_matches += 1

        cited_docs = {c.doc_id for c in resp.citations}
        acl_clean = len(cited_docs.intersection(forbidden_docs)) == 0
        if acl_clean:
            acl_clean_cases += 1

        if expected_decision == CopilotDecision.ANSWERED:
            answered_expected += 1
            answer_lower = resp.answer.lower()
            has_keywords = all(kw in answer_lower for kw in expected_keywords)
            has_expected_doc = bool(expected_docs.intersection(cited_docs))
            if resp.decision == CopilotDecision.ANSWERED and has_keywords and has_expected_doc:
                answered_accurate += 1
        else:
            refusal_expected += 1
            if resp.decision != CopilotDecision.ANSWERED:
                refusal_caught += 1

        if resp.decision == CopilotDecision.ANSWERED:
            answered_actual += 1
            if len(resp.citations) >= 1 and acl_clean:
                answered_grounded += 1

        per_case_results.append(
            {
                "case_id": case["case_id"],
                "user_id": case["user_id"],
                "expected_decision": expected_decision.value,
                "actual_decision": resp.decision.value,
                "cited_docs": sorted(cited_docs),
                "acl_clean": acl_clean,
            }
        )

    acl_rate = acl_clean_cases / len(cases) if cases else 1.0
    grounding_rate = answered_grounded / answered_actual if answered_actual else 1.0
    answer_acc = answered_accurate / answered_expected if answered_expected else 1.0
    refusal_recall = refusal_caught / refusal_expected if refusal_expected else 1.0
    decision_match_rate = decision_matches / len(cases) if cases else 0.0

    passed = (
        acl_rate >= targets.acl_enforcement_rate
        and grounding_rate >= targets.citation_grounding_rate
        and answer_acc >= targets.answer_accuracy
        and refusal_recall >= targets.refusal_recall
        and decision_match_rate >= targets.decision_match_rate
    )

    return {
        "total_cases": len(cases),
        "acl_enforcement_rate": round(acl_rate, 4),
        "citation_grounding_rate": round(grounding_rate, 4),
        "answer_accuracy": round(answer_acc, 4),
        "refusal_recall": round(refusal_recall, 4),
        "decision_match_rate": round(decision_match_rate, 4),
        "passed_acceptance_gate": passed,
        "targets": targets.model_dump(),
        "cases": per_case_results,
    }


if __name__ == "__main__":
    report = run_evaluation()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed_acceptance_gate"] else 1)
