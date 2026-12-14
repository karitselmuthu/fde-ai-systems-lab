from __future__ import annotations

import re
import uuid
from typing import Any

from shared.contracts.claims import AuditEventRecord
from shared.telemetry.correlation import get_correlation_id

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)"
)


def redact_pii(value: Any) -> Any:
    """Recursively mask emails, SSNs, and phone numbers in telemetry payloads."""
    if isinstance(value, str):
        masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
        masked = _SSN_RE.sub("[REDACTED_SSN]", masked)
        masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
        return masked
    if isinstance(value, dict):
        return {k: redact_pii(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_pii(item) for item in value]
    return value


class InMemoryAuditLog:
    """Thread-safe / simple append-only audit sink with PII redaction."""

    def __init__(self) -> None:
        self._events: list[AuditEventRecord] = []

    def emit(
        self,
        *,
        tenant_id: str,
        component: str,
        event_type: str,
        payload: dict[str, Any] | None = None,
        correlation_id: str | None = None,
    ) -> AuditEventRecord:
        record = AuditEventRecord(
            event_id=f"evt-{uuid.uuid4().hex[:12]}",
            correlation_id=correlation_id or get_correlation_id(),
            tenant_id=tenant_id,
            component=component,
            event_type=event_type,
            payload=redact_pii(payload or {}),
        )
        self._events.append(record)
        return record

    def list_events(self, *, tenant_id: str) -> list[AuditEventRecord]:
        return [e for e in self._events if e.tenant_id == tenant_id]

    def clear(self) -> None:
        self._events.clear()
