from __future__ import annotations

import os
from pathlib import Path
from typing import Any

try:
    from fastapi import FastAPI, HTTPException, Query, Request
    from fastapi.responses import HTMLResponse
except ImportError:
    FastAPI = HTTPException = Query = Any  # type: ignore[assignment,misc]
    Request = HTMLResponse = Any  # type: ignore[assignment,misc]

from shared.contracts.claims import (
    ClaimDocumentInput,
    ClaimProcessingResult,
    ReviewQueueItem,
    ReviewResolutionRequest,
)
from shared.mock_customer.document_portal.loader import load_synthetic_claims
from shared.mock_customer.identity.iap import (
    UnauthenticatedIdentityError,
    authorize_iap_request,
    get_auth_mode,
)
from src.pipeline import DocumentIntelligencePipeline

_pipeline = DocumentIntelligencePipeline()
_UI_PATH = Path(__file__).resolve().parent / "static" / "index.html"


def get_ui_html() -> str:
    """Read the Northwind Mutual Claims Intake & Review Workbench HTML."""
    return _UI_PATH.read_text(encoding="utf-8")


def list_sample_claims(tenant_id: str = "northwind-mutual") -> list[ClaimDocumentInput]:
    """Return synthetic claims scoped to the requested tenant."""
    return load_synthetic_claims(tenant_id=tenant_id)


def _enforce_iap(request: Any, *, tenant_id: str) -> None:
    try:
        authorize_iap_request(headers=request.headers, tenant_id=tenant_id)
    except UnauthenticatedIdentityError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


def create_app(pipeline: DocumentIntelligencePipeline | None = None) -> Any:
    """Build the FastAPI application when fastapi is installed."""
    if FastAPI is Any:
        raise ImportError("fastapi is required to create the HTTP application")

    active_pipeline = pipeline or _pipeline
    app = FastAPI(
        title="Northwind Mutual Document Intelligence Service",
        version="0.1.0",
        root_path=os.getenv("ROOT_PATH", "").rstrip("/"),
    )

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def workbench_ui() -> HTMLResponse:
        return HTMLResponse(content=get_ui_html())

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "tenant_id": active_pipeline.config.client.tenant_id,
            "provider": active_pipeline.extractor.provider_name,
            "model": active_pipeline.extractor.model_name,
            "auth_mode": get_auth_mode(),
            "persistence_backend": active_pipeline.audit_log.backend_name,
            "tier1_min_confidence": active_pipeline.config.routing.tier1_min_confidence,
            "high_value_threshold_usd": active_pipeline.config.routing.high_value_threshold_usd,
        }

    @app.get("/v1/claims/samples", response_model=list[ClaimDocumentInput])
    def get_sample_claims(
        raw_request: Request,
        tenant_id: str = Query(default="northwind-mutual"),
    ) -> list[ClaimDocumentInput]:
        _enforce_iap(raw_request, tenant_id=tenant_id)
        return list_sample_claims(tenant_id=tenant_id)

    @app.post("/v1/claims/extract", response_model=ClaimProcessingResult)
    def extract_claim(raw_request: Request, document: ClaimDocumentInput) -> ClaimProcessingResult:
        _enforce_iap(raw_request, tenant_id=document.tenant_id)
        return active_pipeline.process(document)

    @app.get("/v1/reviews", response_model=list[ReviewQueueItem])
    def list_reviews(
        raw_request: Request,
        tenant_id: str = Query(default="northwind-mutual"),
        status: str | None = Query(default=None),
    ) -> list[ReviewQueueItem]:
        _enforce_iap(raw_request, tenant_id=tenant_id)
        return active_pipeline.approval_queue.list_items(tenant_id=tenant_id, status=status)

    @app.post("/v1/reviews/{review_id}/resolve", response_model=ReviewQueueItem)
    def resolve_review(
        raw_request: Request, review_id: str, request: ReviewResolutionRequest
    ) -> ReviewQueueItem:
        _enforce_iap(raw_request, tenant_id=request.tenant_id)
        try:
            return active_pipeline.approval_queue.resolve(review_id=review_id, request=request)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/v1/audit-events")
    def list_audit_events(
        raw_request: Request,
        tenant_id: str = Query(default="northwind-mutual"),
    ) -> list[dict[str, Any]]:
        _enforce_iap(raw_request, tenant_id=tenant_id)
        return [
            event.model_dump()
            for event in active_pipeline.audit_log.list_events(tenant_id=tenant_id)
        ]

    return app


try:
    app = create_app()
except ImportError:
    app = None
