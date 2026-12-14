from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
for path in (str(REPO_ROOT), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.claims import ClaimDocumentInput, RoutingDecision  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402
from src.router import TIER1_FIELDS, TIER2_FIELDS  # noqa: E402

DEFAULT_GOLDEN_PATH = (
    REPO_ROOT / "shared" / "data" / "golden-sets" / "northwind-claims-golden.json"
)


def _values_match(predicted: Any, expected: Any) -> bool:
    if expected is None:
        return predicted is None
    if isinstance(expected, float):
        try:
            return abs(float(predicted) - expected) < 0.01
        except (TypeError, ValueError):
            return False
    return str(predicted).strip() == str(expected).strip()


def run_evaluation(
    golden_path: Path | None = None,
    *,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Evaluate pipeline accuracy and uncertain-case routing against Northwind targets."""
    path = golden_path or DEFAULT_GOLDEN_PATH
    cases = json.loads(path.read_text(encoding="utf-8"))

    pipeline = DocumentIntelligencePipeline()
    targets = pipeline.config.acceptance_targets

    tier1_correct = 0
    tier1_total = 0
    tier1_auto_correct = 0
    tier1_auto_total = 0
    tier2_correct = 0
    tier2_total = 0

    uncertain_expected = 0
    uncertain_caught = 0
    auto_accepted_cases = 0
    decision_matches = 0
    per_case_results: list[dict[str, Any]] = []

    for case in cases:
        doc = ClaimDocumentInput.model_validate(case["document"])
        expected_fields: dict[str, Any] = case["expected_fields"]
        expected_decision = RoutingDecision(case["expected_decision"])
        requires_review = bool(case["requires_human_review"])

        result = pipeline.process(doc, reference_date=reference_date or date(2026, 12, 14))
        if result.decision == expected_decision:
            decision_matches += 1
        if result.decision == RoutingDecision.AUTO_ACCEPT:
            auto_accepted_cases += 1

        if requires_review:
            uncertain_expected += 1
            if result.decision in {RoutingDecision.HUMAN_REVIEW, RoutingDecision.REJECT}:
                uncertain_caught += 1

        # Score non-rejected documents on field accuracy
        if expected_decision != RoutingDecision.REJECT:
            for field_name in TIER1_FIELDS:
                pred = getattr(result.extraction, field_name).value
                exp = expected_fields.get(field_name)
                matched = _values_match(pred, exp)
                tier1_total += 1
                if matched:
                    tier1_correct += 1
                if result.decision == RoutingDecision.AUTO_ACCEPT:
                    tier1_auto_total += 1
                    if matched:
                        tier1_auto_correct += 1

            for field_name in ("vehicle_or_property_id", "location", "repair_vendor"):
                pred = getattr(result.extraction, field_name).value
                exp = expected_fields.get(field_name)
                matched = _values_match(pred, exp)
                tier2_total += 1
                if matched:
                    tier2_correct += 1

        per_case_results.append(
            {
                "document_id": doc.document_id,
                "expected_decision": expected_decision.value,
                "actual_decision": result.decision.value,
                "reasons": result.review_reasons,
            }
        )

    auto_t1_acc = tier1_auto_correct / tier1_auto_total if tier1_auto_total else 0.0
    overall_t1_acc = tier1_correct / tier1_total if tier1_total else 0.0
    overall_t2_acc = tier2_correct / tier2_total if tier2_total else 0.0
    uncertain_recall = uncertain_caught / uncertain_expected if uncertain_expected else 1.0
    stp_rate = auto_accepted_cases / len(cases) if cases else 0.0

    passed = (
        auto_t1_acc >= targets.auto_accepted_tier1_accuracy
        and overall_t1_acc >= targets.overall_tier1_accuracy
        and overall_t2_acc >= targets.overall_tier2_accuracy
        and uncertain_recall >= targets.uncertain_case_recall
        and stp_rate >= targets.min_stp_rate
    )

    return {
        "total_cases": len(cases),
        "decision_match_rate": round(decision_matches / len(cases), 4) if cases else 0.0,
        "auto_accepted_tier1_accuracy": round(auto_t1_acc, 4),
        "overall_tier1_accuracy": round(overall_t1_acc, 4),
        "overall_tier2_accuracy": round(overall_t2_acc, 4),
        "uncertain_case_recall": round(uncertain_recall, 4),
        "stp_rate": round(stp_rate, 4),
        "passed_acceptance_gate": passed,
        "targets": targets.model_dump(),
        "cases": per_case_results,
    }


if __name__ == "__main__":
    report = run_evaluation()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed_acceptance_gate"] else 1)
