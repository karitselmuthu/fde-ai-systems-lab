from __future__ import annotations

from shared.contracts.claims import (
    ClaimExtraction,
    ExtractedField,
    RoutingDecision,
    ValidationIssue,
)
from src.config import RoutingConfig

TIER1_FIELDS = (
    "policy_number",
    "claimant_name",
    "incident_date",
    "loss_type",
    "claimed_amount",
)

TIER2_FIELDS = (
    "vehicle_or_property_id",
    "location",
    "repair_vendor",
    "summary",
)


def route_claim(
    extraction: ClaimExtraction,
    validation_issues: list[ValidationIssue],
    config: RoutingConfig,
) -> tuple[RoutingDecision, list[str], list[str]]:
    """Apply Northwind Mutual's uncertain-case review and routing rules."""
    issue_codes = {issue.code for issue in validation_issues}
    if "UNREADABLE_DOCUMENT" in issue_codes:
        return RoutingDecision.REJECT, ["UNREADABLE_DOCUMENT"], ["raw_text"]

    reasons: list[str] = []
    flagged_fields: list[str] = []

    for field_name in TIER1_FIELDS:
        field: ExtractedField = getattr(extraction, field_name)
        if field.value is None or str(field.value).strip() == "":
            reasons.append(f"MISSING_CRITICAL_FIELD:{field_name}")
            flagged_fields.append(field_name)
        elif field.confidence < config.tier1_min_confidence:
            reasons.append(f"LOW_TIER1_CONFIDENCE:{field_name}")
            flagged_fields.append(field_name)

    for field_name in TIER2_FIELDS:
        field = getattr(extraction, field_name)
        if field.value is not None and field.confidence < config.tier2_min_confidence:
            reasons.append(f"LOW_TIER2_CONFIDENCE:{field_name}")
            flagged_fields.append(field_name)

    for issue in validation_issues:
        reasons.append(f"VALIDATION_{issue.severity.upper()}:{issue.code}")
        if issue.field not in flagged_fields:
            flagged_fields.append(issue.field)

    if extraction.claimed_amount.value is not None:
        try:
            if float(extraction.claimed_amount.value) > config.high_value_threshold_usd:
                reasons.append("HIGH_VALUE_CLAIM")
                if "claimed_amount" not in flagged_fields:
                    flagged_fields.append("claimed_amount")
        except (TypeError, ValueError):
            pass

    if config.require_review_on_bodily_injury and extraction.bodily_injury_flag:
        reasons.append("BODILY_INJURY_FLAG")
        if "summary" not in flagged_fields:
            flagged_fields.append("summary")

    if reasons:
        return RoutingDecision.HUMAN_REVIEW, reasons, flagged_fields
    return RoutingDecision.AUTO_ACCEPT, [], []
