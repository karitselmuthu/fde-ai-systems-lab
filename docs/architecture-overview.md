# Architecture Overview

![FDE AI Systems Lab Architecture](diagrams/lab-architecture.svg)

*Interactive source: [lab-architecture.html](diagrams/lab-architecture.html)*

## Core Architectural Boundaries

1. **Shared Contracts & Telemetry (`shared/`)**:
   - [shared/contracts/claims.py](../shared/contracts/claims.py) defines typed Pydantic boundaries (`ClaimDocumentInput`, `ClaimExtraction`, `ClaimProcessingResult`, `ReviewQueueItem`, `AuditEventRecord`).
   - [shared/telemetry/correlation.py](../shared/telemetry/correlation.py) and [shared/telemetry/audit_events.py](../shared/telemetry/audit_events.py) bind per-request correlation IDs and recursively redact PII (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_SSN]`).
2. **Simulated Customer Environment (`shared/mock_customer/`)**:
   - `document_portal/` provides tenant-scoped synthetic claim intake.
   - `approvals/` provides the tenant-isolated `HumanApprovalQueue` for uncertain or high-risk cases.
   - `identity/`, `ticketing/`, and `operations_api/` support Projects 02–04.
3. **Dual-Mode AI Runtime (`LLM_PROVIDER`)**:
   - `mock`: deterministic offline extraction for fast CI (`make test`, `unittest`, `eval/evaluate.py`).
   - `openai_compatible`: local OpenAI-compatible inference (e.g., `Ollama` on `http://localhost:11434/v1`) with bounded timeouts and fail-safe escalation to `human_review` on provider failure.
4. **Service Isolation & Web UI Surfaces (`projects/*/src/app.py`)**:
   - Projects `01-document-intelligence` (`:8001`) and `02-knowledge-copilot` (`:8002`) share the same container image (`deploy/local/Dockerfile.service`), LLM runtime (`LLM_BASE_URL`), `shared/` packages, and Postgres + `pgvector` schema ([postgres-init.sql](../deploy/local/postgres-init.sql)), while running as **separate Uvicorn processes** (because each project owns a top-level `src` package), separate IAM identities, and strict `tenant_id` isolation.
   - Each service mounts its Workbench Web UI at `/` (relative `API_BASE` supporting optional `ROOT_PATH` prefixes such as `/claims` and `/copilot` behind one HTTPS Load Balancer), Swagger UI at `/docs`, ReDoc at `/redoc`, and JSON endpoints under `/v1/`.
