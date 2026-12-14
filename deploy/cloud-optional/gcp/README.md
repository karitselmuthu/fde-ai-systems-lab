# Opt-In GCP Cloud Run Deployment Guide

These manifests and instructions are **strictly opt-in** (`deploy/cloud-optional/gcp/`) and are never invoked by local `Makefile`, `compose.yaml`, or default CI workflows. Local development runs at `$0` cloud spend using `LLM_PROVIDER=mock` / local Ollama (`http://localhost:11434/v1`) and `PERSISTENCE_BACKEND=memory`.

## 1. Packaging & Container Build Context

Because [pyproject.toml](../../../pyproject.toml) declares `packages = ["shared", "projects"]` and Uvicorn launches each project with `--app-dir projects/<project>`, **build from the repository root** so `shared/` and all `projects/` packages are included:

```bash
docker build -f deploy/local/Dockerfile.service \
  -t us-central1-docker.pkg.dev/$PROJECT_ID/fde-lab/service:v0.1.0 .
```

[Dockerfile.service](../../local/Dockerfile.service) sets `PYTHONPATH=/app`, and each Cloud Run manifest explicitly preserves `PYTHONPATH=/app:/app/projects/<project>`.

## 2. Persistence: Demo/UAT vs Cloud SQL Production

Although [postgres-init.sql](../../local/postgres-init.sql) provisions `audit_events`, `review_items`, and `policy_chunks` (`vector`), default local runs use `PERSISTENCE_BACKEND=memory` (`InMemoryAuditLog` and `HumanApprovalQueue`):

- **Demo / Single-Instance UAT:** Deploy with `--max-instances=1` (and `--min-instances=1` if in-memory review queue / audit state should not reset on scale-to-zero).
- **Production / Multi-Replica:** Provision **Cloud SQL for PostgreSQL** (initialized with [postgres-init.sql](../../local/postgres-init.sql)), store `DATABASE_URL` in **Secret Manager**, and set `PERSISTENCE_BACKEND=postgres`. Both `build_audit_log()` and `build_approval_queue()` automatically persist across scaling events and container restarts.

## 3. Live LLM Hosting (`LLM_PROVIDER=openai_compatible`)

- **Option A — Cloud Run GPU / GKE GPU (Ollama or vLLM):** Serve over internal VPC ingress (`LLM_BASE_URL=https://<internal-llm-service>/v1`) so PHI/claims data never leaves your VPC.
- **Option B — Vertex AI behind LiteLLM Proxy:** Deploy a lightweight internal LiteLLM proxy in front of Vertex AI because [extractor.py](../../../projects/01-document-intelligence/src/extractor.py) and [generator.py](../../../projects/02-knowledge-copilot/src/generator.py) send a static `Authorization: Bearer <LLM_API_KEY>` header from Secret Manager rather than refreshing short-lived GCP OAuth tokens directly.

## 4. Identity & Access Control (`--no-allow-unauthenticated` + IAP)

Never expose either Workbench Web UI publicly for real PHI/claims traffic:

- Keep `--no-allow-unauthenticated` and `--ingress=internal-and-cloud-load-balancing` (`gcloud run services proxy` for developer UAT, or **Identity-Aware Proxy (IAP)** behind an HTTPS Load Balancer for browser users).
- Set `AUTH_MODE=iap`. Both Project 01 ([projects/01-document-intelligence/src/app.py](../../../projects/01-document-intelligence/src/app.py)) and Project 02 ([projects/02-knowledge-copilot/src/app.py](../../../projects/02-knowledge-copilot/src/app.py)) enforce the verified `X-Goog-Authenticated-User-Email` header via [iap.py](../../../shared/mock_customer/identity/iap.py), returning HTTP `401` when unauthenticated and HTTP `403` on unknown, cross-tenant, or spoofed `user_id` claims.

## Opt-In Manifests

- [cloud-run-doc-intel.yaml](cloud-run-doc-intel.yaml) — Project 01 (`01-document-intelligence`, port `8001`)
- [cloud-run-knowledge-copilot.yaml](cloud-run-knowledge-copilot.yaml) — Project 02 (`02-knowledge-copilot`, port `8002`)
