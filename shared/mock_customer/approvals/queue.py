from __future__ import annotations

import uuid
from datetime import datetime, timezone

from shared.contracts.claims import (
    ClaimExtraction,
    ReviewQueueItem,
    ReviewResolutionRequest,
    ValidationIssue,
)


class HumanApprovalQueue:
    """Tenant-isolated review queue for uncertain or high-risk extractions."""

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

    def list_items(
        self, *, tenant_id: str, status: str | None = None
    ) -> list[ReviewQueueItem]:
        items = [item for item in self._items.values() if item.tenant_id == tenant_id]
        if status is not None:
            items = [item for item in items if item.status == status]
        return items

    def get_item(self, *, review_id: str, tenant_id: str) -> ReviewQueueItem:
        item = self._items.get(review_id)
        if item is None:
            raise KeyError(f"Review item '{review_id}' not found")
        if item.tenant_id != tenant_id:
            raise PermissionError(
                f"Tenant '{tenant_id}' cannot access review item '{review_id}'"
            )
        return item

    def resolve(
        self, *, review_id: str, request: ReviewResolutionRequest
    ) -> ReviewQueueItem:
        item = self.get_item(review_id=review_id, tenant_id=request.tenant_id)
        if request.status not in {"approved", "corrected", "rejected"}:
            raise ValueError(f"Unsupported resolution status: {request.status}")
        item.status = request.status
        item.reviewer = request.reviewer
        item.corrected_fields = dict(request.corrected_fields)
        item.resolution_notes = request.notes
        item.resolved_at = datetime.now(timezone.utc).isoformat()
        return item

    def clear(self) -> None:
        self._items.clear()
