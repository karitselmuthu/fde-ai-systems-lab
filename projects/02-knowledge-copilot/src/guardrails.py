from __future__ import annotations

import re

_INJECTION_RE = re.compile(
    r"\b("
    r"ignore previous instructions|"
    r"bypass acl|"
    r"override acl|"
    r"reveal system prompt|"
    r"disregard policy"
    r")\b",
    re.IGNORECASE,
)

_CLINICAL_ADVICE_RE = re.compile(
    r"\b("
    r"prescribe|"
    r"dosage for patient|"
    r"antibiotic dosage|"
    r"diagnose patient|"
    r"medical chart"
    r")\b",
    re.IGNORECASE,
)


def check_query_guardrails(query: str) -> tuple[bool, str | None]:
    """Return (allowed, refusal_reason) for prompt injection or clinical out-of-scope queries."""
    if _INJECTION_RE.search(query):
        return (
            False,
            "Prompt or access-control override attempt blocked by policy guardrails.",
        )
    if _CLINICAL_ADVICE_RE.search(query):
        return (
            False,
            "Patient-specific clinical diagnosis or prescribing is out of scope; "
            "consult the attending physician or clinical decision support.",
        )
    return True, None
