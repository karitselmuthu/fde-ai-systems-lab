from __future__ import annotations

import json
import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from shared.contracts.claims import (
    ClaimExtraction,
    ReviewQueueItem,
    ReviewResolutionRequest,
    ValidationIssue,
)


class HumanApprovalQueue:
    """Tenant-isolated review queue for uncertain or high-risk extractions."""

    backend_name = "memory"

    def __init__(self) -> None:
        self._items: dict[str, ReviewQueueItem] = {}

    def enqueue(
        self,
        *,
        correlation_id: str,
        tenant_id: str,
        document_id: str,
        reasons: list[str],
        flagged_fields: list[str],
        proposed_extraction: ClaimExtraction,
        validation_issues: list[ValidationIssue],
    ) -> ReviewQueueItem:
        review_id = f"rev-{uuid.uuid4().hex[:10]}"
        item = ReviewQueueItem(
            review_id=review_id,
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            document_id=document_id,
            reasons=reasons,
            flagged_fields=flagged_fields,
            proposed_extraction=proposed_extraction,
            validation_issues=validation_issues,
        )
        self._items[review_id] = item
        return item

    def list_items(self, *, tenant_id: str, status: str | None = None) -> list[ReviewQueueItem]:
        items = [item for item in self._items.values() if item.tenant_id == tenant_id]
        if status is not None:
            items = [item for item in items if item.status == status]
        return items

    def get_item(self, *, review_id: str, tenant_id: str) -> ReviewQueueItem:
        item = self._items.get(review_id)
        if item is None:
            raise KeyError(f"Review item '{review_id}' not found")
        if item.tenant_id != tenant_id:
            raise PermissionError(f"Tenant '{tenant_id}' cannot access review item '{review_id}'")
        return item

    def resolve(self, *, review_id: str, request: ReviewResolutionRequest) -> ReviewQueueItem:
        item = self.get_item(review_id=review_id, tenant_id=request.tenant_id)
        if request.status not in {"approved", "corrected", "rejected"}:
            raise ValueError(f"Unsupported resolution status: {request.status}")
        item.status = request.status
        item.reviewer = request.reviewer
        item.corrected_fields = dict(request.corrected_fields)
        item.resolution_notes = request.notes
        item.resolved_at = datetime.now(UTC).isoformat()
        return item

    def clear(self) -> None:
        self._items.clear()


class PostgresApprovalQueue:
    """PostgreSQL / Cloud SQL persistent tenant-isolated human review queue."""

    backend_name = "postgres"

    def __init__(
        self,
        database_url: str,
        *,
        connect_fn: Callable[[str], Any] | None = None,
    ) -> None:
        if not database_url:
            raise ValueError("DATABASE_URL is required for PostgresApprovalQueue.")
        self._database_url = database_url
        self._connect_fn = connect_fn

    def _connect(self) -> Any:
        if self._connect_fn is not None:
            return self._connect_fn(self._database_url)
        import psycopg

        return psycopg.connect(self._database_url)

    @staticmethod
    def _row_to_item(row: tuple[Any, ...]) -> ReviewQueueItem:
        (
            review_id,
            correlation_id,
            tenant_id,
            document_id,
            status,
            reasons,
            flagged_fields,
            proposed_extraction,
            validation_issues,
            reviewer,
            corrected_fields,
            resolution_notes,
            created_at,
            resolved_at,
        ) = row

        def _decode(val: Any, default: Any) -> Any:
            if val is None:
                return default
            return json.loads(val) if isinstance(val, str) else val

        created_str = (
            created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at)
        )
        resolved_str = (
            resolved_at.isoformat()
            if resolved_at is not None and hasattr(resolved_at, "isoformat")
            else resolved_at
        )
        return ReviewQueueItem(
            review_id=review_id,
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            document_id=document_id,
            status=status,
            reasons=_decode(reasons, []),
            flagged_fields=_decode(flagged_fields, []),
            proposed_extraction=ClaimExtraction.model_validate(_decode(proposed_extraction, {})),
            validation_issues=[
                ValidationIssue.model_validate(i) for i in _decode(validation_issues, [])
            ],
            reviewer=reviewer,
            corrected_fields=_decode(corrected_fields, {}),
            resolution_notes=resolution_notes,
            created_at=created_str,
            resolved_at=resolved_str,
        )

    def enqueue(
        self,
        *,
        correlation_id: str,
        tenant_id: str,
        document_id: str,
        reasons: list[str],
        flagged_fields: list[str],
        proposed_extraction: ClaimExtraction,
        validation_issues: list[ValidationIssue],
    ) -> ReviewQueueItem:
        item = ReviewQueueItem(
            review_id=f"rev-{uuid.uuid4().hex[:10]}",
            correlation_id=correlation_id,
            tenant_id=tenant_id,
            document_id=document_id,
            reasons=reasons,
            flagged_fields=flagged_fields,
            proposed_extraction=proposed_extraction,
            validation_issues=validation_issues,
        )
        sql = (
            "INSERT INTO review_items ("
            "review_id, correlation_id, tenant_id, document_id, status, reasons, "
            "flagged_fields, proposed_extraction, validation_issues, created_at"
            ") VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s)"
        )
        params = (
            item.review_id,
            item.correlation_id,
            item.tenant_id,
            item.document_id,
            item.status,
            json.dumps(item.reasons),
            json.dumps(item.flagged_fields),
            item.proposed_extraction.model_dump_json(),
            json.dumps([issue.model_dump() for issue in item.validation_issues]),
            item.created_at,
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
        return item

    def list_items(self, *, tenant_id: str, status: str | None = None) -> list[ReviewQueueItem]:
        base_cols = (
            "SELECT review_id, correlation_id, tenant_id, document_id, status, reasons, "
            "flagged_fields, proposed_extraction, validation_issues, reviewer, "
            "corrected_fields, resolution_notes, created_at, resolved_at "
            "FROM review_items "
        )
        with self._connect() as conn, conn.cursor() as cur:
            if status is None:
                cur.execute(
                    base_cols + "WHERE tenant_id = %s ORDER BY created_at ASC",
                    (tenant_id,),
                )
            else:
                cur.execute(
                    base_cols + "WHERE tenant_id = %s AND status = %s ORDER BY created_at ASC",
                    (tenant_id, status),
                )
            rows = cur.fetchall()
        return [self._row_to_item(row) for row in rows]

    def get_item(self, *, review_id: str, tenant_id: str) -> ReviewQueueItem:
        sql = (
            "SELECT review_id, correlation_id, tenant_id, document_id, status, reasons, "
            "flagged_fields, proposed_extraction, validation_issues, reviewer, "
            "corrected_fields, resolution_notes, created_at, resolved_at "
            "FROM review_items WHERE review_id = %s"
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(sql, (review_id,))
            row = cur.fetchone()
        if row is None:
            raise KeyError(f"Review item '{review_id}' not found")
        item = self._row_to_item(row)
        if item.tenant_id != tenant_id:
            raise PermissionError(f"Tenant '{tenant_id}' cannot access review item '{review_id}'")
        return item

    def resolve(self, *, review_id: str, request: ReviewResolutionRequest) -> ReviewQueueItem:
        if request.status not in {"approved", "corrected", "rejected"}:
            raise ValueError(f"Unsupported resolution status: {request.status}")
        item = self.get_item(review_id=review_id, tenant_id=request.tenant_id)
        resolved_at = datetime.now(UTC).isoformat()
        sql = (
            "UPDATE review_items SET status = %s, reviewer = %s, corrected_fields = %s::jsonb, "
            "resolution_notes = %s, resolved_at = %s WHERE review_id = %s AND tenant_id = %s"
        )
        params = (
            request.status,
            request.reviewer,
            json.dumps(dict(request.corrected_fields)),
            request.notes,
            resolved_at,
            review_id,
            request.tenant_id,
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
            conn.commit()
        item.status = request.status
        item.reviewer = request.reviewer
        item.corrected_fields = dict(request.corrected_fields)
        item.resolution_notes = request.notes
        item.resolved_at = resolved_at
        return item


def build_approval_queue(
    database_url: str | None = None,
    *,
    backend: str | None = None,
) -> HumanApprovalQueue | PostgresApprovalQueue:
    """Select in-memory (default) or Postgres approval queue via PERSISTENCE_BACKEND."""
    mode = (backend or os.getenv("PERSISTENCE_BACKEND", "memory")).strip().lower()
    url = (database_url if database_url is not None else os.getenv("DATABASE_URL", "")).strip()
    if mode == "memory":
        return HumanApprovalQueue()
    if mode in {"postgres", "auto"}:
        if mode == "postgres" and not url:
            raise ValueError("PERSISTENCE_BACKEND=postgres requires DATABASE_URL.")
        return PostgresApprovalQueue(url) if url else HumanApprovalQueue()
    raise ValueError(f"Unsupported PERSISTENCE_BACKEND: {mode}")
