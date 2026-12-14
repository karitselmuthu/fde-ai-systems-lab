from __future__ import annotations

import re
from datetime import date

from shared.contracts.claims import ClaimDocumentInput, ClaimExtraction, ValidationIssue

_POLICY_RE = re.compile(r"^NM-(?:AU|HO|CA)-\d{6}$")
_ALLOWED_LOSS_TYPES = {
    "auto_collision",
    "auto_glass",
    "auto_theft_vandalism",
    "property_hail",
    "property_water",
    "property_wind",
    "other",
}


def is_precheck_unreadable(document: ClaimDocumentInput) -> bool:
    """Detect empty or corrupted claim text before invoking any LLM extractor."""
    text = document.raw_text.strip()
    return not text or len(text) < 20 or "CORRUPTED_SCAN" in text


def is_unreadable_document(document: ClaimDocumentInput, extraction: ClaimExtraction) -> bool:
    """Detect corrupted, empty, or zero-extraction claim documents."""
    if is_precheck_unreadable(document):
        return True
    tier1_values = [
        extraction.policy_number.value,
        extraction.claimant_name.value,
        extraction.incident_date.value,
        extraction.loss_type.value,
        extraction.claimed_amount.value,
    ]
    return all(val is None for val in tier1_values)


def validate_extraction(
    document: ClaimDocumentInput,
    extraction: ClaimExtraction,
    *,
    reference_date: date | None = None,
) -> list[ValidationIssue]:
    """Run deterministic Northwind Mutual claims validation rules."""
    issues: list[ValidationIssue] = []
    today = reference_date or date(2026, 12, 14)

    if is_unreadable_document(document, extraction):
        issues.append(
            ValidationIssue(
                field="raw_text",
                severity="error",
                code="UNREADABLE_DOCUMENT",
                message="Document text is empty, corrupted, or yielded zero Tier 1 fields.",
            )
        )
        return issues

    policy_val = extraction.policy_number.value
    if policy_val is not None and not _POLICY_RE.match(str(policy_val).strip()):
        issues.append(
            ValidationIssue(
                field="policy_number",
                severity="error",
                code="INVALID_POLICY_FORMAT",
                message=(
                    f"Policy '{policy_val}' does not match Northwind Mutual format NM-XX-000000."
                ),
            )
        )

    date_val = extraction.incident_date.value
    if date_val is not None:
        try:
            parsed_date = date.fromisoformat(str(date_val).strip())
            if parsed_date > today:
                issues.append(
                    ValidationIssue(
                        field="incident_date",
                        severity="error",
                        code="FUTURE_INCIDENT_DATE",
                        message=f"Incident date {parsed_date.isoformat()} is in the future.",
                    )
                )
        except ValueError:
            issues.append(
                ValidationIssue(
                    field="incident_date",
                    severity="error",
                    code="INVALID_DATE_FORMAT",
                    message=f"Incident date '{date_val}' is not valid ISO YYYY-MM-DD.",
                )
            )

    loss_val = extraction.loss_type.value
    if loss_val is not None and str(loss_val).strip() not in _ALLOWED_LOSS_TYPES:
        issues.append(
            ValidationIssue(
                field="loss_type",
                severity="warning",
                code="UNKNOWN_LOSS_TYPE",
                message=f"Loss type '{loss_val}' is outside the standard taxonomy.",
            )
        )

    amount_val = extraction.claimed_amount.value
    if amount_val is not None:
        try:
            numeric_amount = float(amount_val)
            if numeric_amount <= 0:
                issues.append(
                    ValidationIssue(
                        field="claimed_amount",
                        severity="error",
                        code="NON_POSITIVE_AMOUNT",
                        message="Claimed amount must be greater than zero.",
                    )
                )
        except (TypeError, ValueError):
            issues.append(
                ValidationIssue(
                    field="claimed_amount",
                    severity="error",
                    code="INVALID_AMOUNT",
                    message=f"Claimed amount '{amount_val}' is not numeric.",
                )
            )

    if len(extraction.detected_monetary_amounts) > 1:
        issues.append(
            ValidationIssue(
                field="claimed_amount",
                severity="warning",
                code="CONFLICTING_AMOUNTS",
                message=(
                    f"Multiple dollar figures detected ({extraction.detected_monetary_amounts}); "
                    "verify total estimate vs. deductible."
                ),
            )
        )

    return issues
