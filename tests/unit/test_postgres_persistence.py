from __future__ import annotations

import json
import os
import unittest
from typing import Any
from unittest.mock import patch

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import ClaimExtraction, ReviewResolutionRequest  # noqa: E402
from shared.mock_customer.approvals.queue import (  # noqa: E402
    HumanApprovalQueue,
    PostgresApprovalQueue,
    build_approval_queue,
)
from shared.telemetry.audit_events import (  # noqa: E402
    InMemoryAuditLog,
    PostgresAuditLog,
    build_audit_log,
)

_mark = suite_marker("unit")
if _mark is not None:
    pytestmark = _mark


class _FakeDB:
    def __init__(self) -> None:
        self.audit_rows: list[tuple[Any, ...]] = []
        self.review_rows: dict[str, tuple[Any, ...]] = {}

    def connect(self, _dsn: str) -> _FakeConn:
        return _FakeConn(self)


class _FakeConn:
    def __init__(self, db: _FakeDB) -> None:
        self._db = db

    def __enter__(self) -> _FakeConn:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._db)

    def commit(self) -> None:
        return None


class _FakeCursor:
    def __init__(self, db: _FakeDB) -> None:
        self._db = db
        self._results: list[tuple[Any, ...]] = []

    def __enter__(self) -> _FakeCursor:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def execute(self, sql: str, params: tuple[Any, ...]) -> None:
        if sql.startswith("INSERT INTO audit_events"):
            event_id, corr_id, tenant_id, comp, etype, created_at, payload = params
            self._db.audit_rows.append(
                (event_id, corr_id, tenant_id, comp, etype, created_at, json.loads(payload))
            )
        elif sql.startswith("SELECT event_id"):
            tenant_id = params[0]
            self._results = [row for row in self._db.audit_rows if row[2] == tenant_id]
        elif sql.startswith("INSERT INTO review_items"):
            (
                review_id,
                corr_id,
                tenant_id,
                doc_id,
                status,
                reasons,
                flagged_fields,
                proposed_extraction,
                validation_issues,
                created_at,
            ) = params
            self._db.review_rows[review_id] = (
                review_id,
                corr_id,
                tenant_id,
                doc_id,
                status,
                json.loads(reasons),
                json.loads(flagged_fields),
                json.loads(proposed_extraction),
                json.loads(validation_issues),
                None,
                {},
                None,
                created_at,
                None,
            )
        elif "WHERE tenant_id = %s AND status = %s" in sql:
            tenant_id, status = params
            self._results = [
                row
                for row in self._db.review_rows.values()
                if row[2] == tenant_id and row[4] == status
            ]
        elif "WHERE tenant_id = %s ORDER BY created_at" in sql:
            tenant_id = params[0]
            self._results = [row for row in self._db.review_rows.values() if row[2] == tenant_id]
        elif "FROM review_items WHERE review_id = %s" in sql:
            row = self._db.review_rows.get(params[0])
            self._results = [row] if row is not None else []
        elif sql.startswith("UPDATE review_items"):
            status, reviewer, corrected, notes, resolved_at, review_id, tenant_id = params
            existing = self._db.review_rows[review_id]
            if existing[2] == tenant_id:
                updated = (
                    existing[0],
                    existing[1],
                    existing[2],
                    existing[3],
                    status,
                    existing[5],
                    existing[6],
                    existing[7],
                    existing[8],
                    reviewer,
                    json.loads(corrected),
                    notes,
                    existing[12],
                    resolved_at,
                )
                self._db.review_rows[review_id] = updated

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._results)

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._results[0] if self._results else None


class TestPostgresPersistence(unittest.TestCase):
    def test_factory_defaults_to_memory_and_selects_postgres_when_configured(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PERSISTENCE_BACKEND", None)
            self.assertIsInstance(build_audit_log(), InMemoryAuditLog)
            self.assertIsInstance(build_approval_queue(), HumanApprovalQueue)

        pg_audit = build_audit_log("postgresql://localhost/fde_lab", backend="postgres")
        pg_queue = build_approval_queue("postgresql://localhost/fde_lab", backend="postgres")
        self.assertIsInstance(pg_audit, PostgresAuditLog)
        self.assertIsInstance(pg_queue, PostgresApprovalQueue)

        with self.assertRaises(ValueError):
            build_audit_log("", backend="postgres")

    def test_postgres_audit_log_persists_redacted_records_per_tenant(self) -> None:
        db = _FakeDB()
        log = PostgresAuditLog("postgresql://localhost/fde_lab", connect_fn=db.connect)
        log.emit(
            tenant_id="saint-clare-health",
            component="knowledge_copilot",
            event_type="QUERY_RECEIVED",
            correlation_id="corr-pg-1",
            payload={"query": "Email jane@hospital.org or call 555-123-4567"},
        )
        events = log.list_events(tenant_id="saint-clare-health")
        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0].payload["query"],
            "Email [REDACTED_EMAIL] or call [REDACTED_PHONE]",
        )
        self.assertEqual(log.list_events(tenant_id="northwind-mutual"), [])

    def test_postgres_approval_queue_enforces_tenant_isolation_and_resolution(self) -> None:
        db = _FakeDB()
        queue = PostgresApprovalQueue("postgresql://localhost/fde_lab", connect_fn=db.connect)
        item = queue.enqueue(
            correlation_id="corr-pg-2",
            tenant_id="northwind-mutual",
            document_id="CLM-PG-1",
            reasons=["HIGH_VALUE_CLAIM"],
            flagged_fields=["claimed_amount"],
            proposed_extraction=ClaimExtraction(),
            validation_issues=[],
        )
        self.assertEqual(len(queue.list_items(tenant_id="northwind-mutual", status="pending")), 1)
        with self.assertRaises(PermissionError):
            queue.get_item(review_id=item.review_id, tenant_id="saint-clare-health")

        resolved = queue.resolve(
            review_id=item.review_id,
            request=ReviewResolutionRequest(
                tenant_id="northwind-mutual",
                reviewer="elena.cho",
                status="approved",
                notes="Verified via Cloud SQL queue.",
            ),
        )
        self.assertEqual(resolved.status, "approved")
        self.assertEqual(len(queue.list_items(tenant_id="northwind-mutual", status="approved")), 1)
