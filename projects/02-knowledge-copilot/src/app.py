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

from shared.contracts.knowledge import (
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    PolicyDocument,
    UserIdentity,
)
from shared.mock_customer.identity.iap import (
    UnauthenticatedIdentityError,
    authorize_iap_request,
    get_auth_mode,
)
from src.copilot import KnowledgeCopilotService

_service = KnowledgeCopilotService()
_UI_PATH = Path(__file__).resolve().parent / "static" / "index.html"


def get_ui_html() -> str:
    """Read the Saint Clare Health Knowledge Copilot Workbench HTML."""
    return _UI_PATH.read_text(encoding="utf-8")


def list_identities(tenant_id: str = "saint-clare-health") -> list[UserIdentity]:
    """Return configured caller identities for the requested tenant."""
    return _service.identity_directory.list_users(tenant_id=tenant_id)


def _resolve_caller_id(
    *,
    request: Any,
    service: KnowledgeCopilotService,
    tenant_id: str,
    claimed_user_id: str | None = None,
) -> UserIdentity | None:
    try:
        return authorize_iap_request(
            headers=request.headers,
            tenant_id=tenant_id,
            directory=service.identity_directory,
            claimed_user_id=claimed_user_id,
        )
    except UnauthenticatedIdentityError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


def create_app(service: KnowledgeCopilotService | None = None) -> Any:
    """Build the FastAPI application when fastapi is installed."""
    if FastAPI is Any:
        raise ImportError("fastapi is required to create the HTTP application")

    active_service = service or _service
    app = FastAPI(
        title="Saint Clare Health Knowledge Copilot (RAG)",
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
            "tenant_id": active_service.config.client.tenant_id,
            "provider": active_service.generator.provider_name,
            "model": active_service.generator.model_name,
            "auth_mode": get_auth_mode(),
            "persistence_backend": active_service.audit_log.backend_name,
            "min_retrieval_score": active_service.config.retrieval.min_retrieval_score,
            "top_k": active_service.config.retrieval.top_k,
        }

    @app.get("/v1/copilot/identities", response_model=list[UserIdentity])
    def get_identities(
        raw_request: Request,
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[UserIdentity]:
        _resolve_caller_id(request=raw_request, service=active_service, tenant_id=tenant_id)
        return active_service.identity_directory.list_users(tenant_id=tenant_id)

    @app.get("/v1/copilot/documents", response_model=list[PolicyDocument])
    def get_permitted_documents(
        raw_request: Request,
        user_id: str = Query(default=""),
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[PolicyDocument]:
        verified = _resolve_caller_id(
            request=raw_request,
            service=active_service,
            tenant_id=tenant_id,
            claimed_user_id=user_id or None,
        )
        effective_user_id = verified.user_id if verified is not None else user_id
        if not effective_user_id:
            raise HTTPException(status_code=422, detail="user_id is required when AUTH_MODE=mock")
        try:
            return active_service.list_permitted_documents(
                user_id=effective_user_id, tenant_id=tenant_id
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/v1/copilot/query", response_model=KnowledgeQueryResponse)
    def query_copilot(
        raw_request: Request, request: KnowledgeQueryRequest
    ) -> KnowledgeQueryResponse:
        verified = _resolve_caller_id(
            request=raw_request,
            service=active_service,
            tenant_id=request.tenant_id,
            claimed_user_id=request.user_id,
        )
        effective_req = (
            request.model_copy(update={"user_id": verified.user_id})
            if verified is not None
            else request
        )
        try:
            return active_service.answer_query(effective_req)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.get("/v1/audit-events")
    def list_audit_events(
        raw_request: Request,
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[dict[str, Any]]:
        _resolve_caller_id(request=raw_request, service=active_service, tenant_id=tenant_id)
        return [
            event.model_dump()
            for event in active_service.audit_log.list_events(tenant_id=tenant_id)
        ]

    return app


try:
    app = create_app()
except ImportError:
    app = None
