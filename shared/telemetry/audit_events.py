from __future__ import annotations

import json
import os
import re
import uuid
from collections.abc import Callable
from typing import Any

from shared.contracts.claims import AuditEventRecord
from shared.telemetry.correlation import get_correlation_id

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")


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


def extract_token_usage(raw_payload: dict[str, Any]) -> dict[str, int]:
    """Normalize integer token usage counters from OpenAI-compatible responses."""
    usage = raw_payload.get("usage")
    if not isinstance(usage, dict):
        return {}
    normalized: dict[str, int] = {}
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        val = usage.get(key)
        if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
            normalized[key] = val
    return normalized


class InMemoryAuditLog:
    """Simple append-only audit sink with PII redaction for local runs and CI."""

    backend_name = "memory"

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


class PostgresAuditLog:
    """PostgreSQL / Cloud SQL persistent append-only audit sink with PII redaction."""

    backend_name = "postgres"

    def __init__(
        self,
        database_url: str,
        *,
        connect_fn: Callable[[str], Any] | None = None,
    ) -> None:
        if not database_url:
            raise ValueError("DATABASE_URL is required for PostgresAuditLog.")
        self._database_url = database_url
        self._connect_fn = connect_fn

    def _connect(self) -> Any:
        if self._connect_fn is not None:
            return self._connect_fn(self._database_url)
        import psycopg

        return psycopg.connect(self._database_url)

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
        sql = (
            "INSERT INTO audit_events "
            "(event_id, correlation_id, tenant_id, component, event_type, created_at, payload) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)"
        )
        params = (
            record.event_id,
            record.correlation_id,
            record.tenant_id,
            record.component,
            record.event_type,
            record.timestamp,
            json.dumps(record.payload),
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
        return record

    def list_events(self, *, tenant_id: str) -> list[AuditEventRecord]:
        sql = (
            "SELECT event_id, correlation_id, tenant_id, component, event_type, "
            "created_at, payload "
            "FROM audit_events WHERE tenant_id = %s ORDER BY created_at ASC"
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql, (tenant_id,))
            rows = cur.fetchall()
        records: list[AuditEventRecord] = []
        for event_id, corr_id, row_tenant, component, event_type, created_at, payload in rows:
            parsed_payload = json.loads(payload) if isinstance(payload, str) else (payload or {})
            created_str = (
                created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at)
            )
            records.append(
                AuditEventRecord(
                    event_id=event_id,
                    correlation_id=corr_id,
                    tenant_id=row_tenant,
                    component=component,
                    event_type=event_type,
                    timestamp=created_str,
                    payload=parsed_payload,
                )
            )
        return records


def build_audit_log(
    database_url: str | None = None,
    *,
    backend: str | None = None,
) -> InMemoryAuditLog | PostgresAuditLog:
    """Select in-memory (default) or Postgres audit storage via PERSISTENCE_BACKEND."""
    mode = (backend or os.getenv("PERSISTENCE_BACKEND", "memory")).strip().lower()
    url = (database_url if database_url is not None else os.getenv("DATABASE_URL", "")).strip()
    if mode == "memory":
        return InMemoryAuditLog()
    if mode in {"postgres", "auto"}:
        if mode == "postgres" and not url:
            raise ValueError("PERSISTENCE_BACKEND=postgres requires DATABASE_URL.")
        return PostgresAuditLog(url) if url else InMemoryAuditLog()
    raise ValueError(f"Unsupported PERSISTENCE_BACKEND: {mode}")
