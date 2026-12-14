from __future__ import annotations

from pathlib import Path
from typing import Any

from shared.contracts.knowledge import (
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    PolicyDocument,
    UserIdentity,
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


def create_app(service: KnowledgeCopilotService | None = None) -> Any:
    """Build the FastAPI application when fastapi is installed."""
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.responses import HTMLResponse

    active_service = service or _service
    app = FastAPI(
        title="Saint Clare Health Knowledge Copilot (RAG)",
        version="0.1.0",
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
            "min_retrieval_score": active_service.config.retrieval.min_retrieval_score,
            "top_k": active_service.config.retrieval.top_k,
        }

    @app.get("/v1/copilot/identities", response_model=list[UserIdentity])
    def get_identities(
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[UserIdentity]:
        return active_service.identity_directory.list_users(tenant_id=tenant_id)

    @app.get("/v1/copilot/documents", response_model=list[PolicyDocument])
    def get_permitted_documents(
        user_id: str = Query(...),
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[PolicyDocument]:
        try:
            return active_service.list_permitted_documents(user_id=user_id, tenant_id=tenant_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/v1/copilot/query", response_model=KnowledgeQueryResponse)
    def query_copilot(request: KnowledgeQueryRequest) -> KnowledgeQueryResponse:
        try:
            return active_service.answer_query(request)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.get("/v1/audit-events")
    def list_audit_events(
        tenant_id: str = Query(default="saint-clare-health"),
    ) -> list[dict[str, Any]]:
        return [
            event.model_dump()
            for event in active_service.audit_log.list_events(tenant_id=tenant_id)
        ]

    return app


try:
    app = create_app()
except ImportError:
    app = None
