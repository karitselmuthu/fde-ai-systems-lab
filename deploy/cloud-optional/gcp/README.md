# Opt-In GCP Cloud Run Deployment Guide

These manifests and instructions are **strictly opt-in** (`deploy/cloud-optional/gcp/`) and are never invoked by local `Makefile`, `compose.yaml`, or default CI workflows. Local development runs at `$0` cloud spend using `LLM_PROVIDER=mock` / local Ollama (`http://localhost:11434/v1`) and `PERSISTENCE_BACKEND=memory`.

## 1. What Can Be Shared vs What Must Stay Isolated

`01-document-intelligence` (Northwind Mutual) and `02-knowledge-copilot` (Saint Clare Health) share underlying build and platform infrastructure while running as **separate service processes with IAM- and tenant-isolated data**:

| Resource | Local Lab (Current) | On GCP (Shared vs Isolated) |
|---|---|---|
| **Container Image & Registry** | Single build from [Dockerfile.service](../../local/Dockerfile.service) (`shared/` + `projects/`) | **Shared:** One image in Artifact Registry deployed with per-project `--app-dir` and `PYTHONPATH` |
| **LLM Runtime** | One `ollama` container (`ollama:11434/v1`) | **Shared:** One internal Cloud Run GPU / GKE vLLM service (or LiteLLM proxy over Vertex AI) via `LLM_BASE_URL` |
| **Postgres + `pgvector`** | One `postgres` container (`fde_lab`) | **Shared engine / isolated data:** One Cloud SQL Postgres instance partitioned by `tenant_id` / schema (or separate DBs + KMS keys for HIPAA production) |
| **VPC / LB / IAP** | Same Docker Compose network | **Shared:** Same GCP project, VPC, GKE Autopilot cluster (`fde-lab-*`), HTTPS Load Balancer + IAP (`AUTH_MODE=iap`) |
| **App Processes & Routing** | Separate Uvicorn processes (`:8001`, `:8002`) | **Separate services:** Must run as 2 Cloud Run services / GKE Deployments because both define top-level `src` (`src.app:app`); route via subdomains or single-LB path prefixes (`ROOT_PATH=/claims`, `ROOT_PATH=/copilot`) |
| **IAM Service Accounts & Secrets** | Local dev identities | **Isolated:** Separate `serviceAccountName` (`fde-doc-intel-sa` vs `fde-knowledge-copilot-sa`) and distinct Secret Manager entries (`northwind-doc-intel-*` vs `saint-clare-copilot-*`) |

## 2. Packaging & Container Build Context

Because [pyproject.toml](../../../pyproject.toml) declares `packages = ["shared", "projects"]` and Uvicorn launches each project with `--app-dir projects/<project>`, **build from the repository root**:

```bash
docker build -f deploy/local/Dockerfile.service \
  -t us-central1-docker.pkg.dev/$PROJECT_ID/fde-lab/service:v0.1.0 .
```

[Dockerfile.service](../../local/Dockerfile.service) sets `PYTHONPATH=/app`, and each Cloud Run manifest explicitly passes `PYTHONPATH=/app:/app/projects/<project>`.

## 3. Persistence: Demo/UAT vs Cloud SQL Production

- **Demo / Single-Instance UAT:** Deploy with `--max-instances=1` (and `--min-instances=1` so in-memory queue/audit state does not reset on scale-to-zero).
- **Production / Multi-Replica:** Provision **Cloud SQL for PostgreSQL** (initialized with [postgres-init.sql](../../local/postgres-init.sql)), store distinct per-service credentials (`northwind-doc-intel-database-url`, `saint-clare-copilot-database-url`) in **Secret Manager**, and set `PERSISTENCE_BACKEND=postgres`. For regulated healthcare (`saint-clare-health`) production, use separate databases/schemas and customer-managed KMS keys (CMEK) for HIPAA isolation.

## 4. Live LLM Hosting (`LLM_PROVIDER=openai_compatible`)

- **Option A — Cloud Run GPU / GKE GPU (Ollama or vLLM):** Serve over internal VPC ingress (`LLM_BASE_URL=https://<internal-llm-service>/v1`) so claims/PHI never leave your VPC.
- **Option B — Vertex AI behind LiteLLM Proxy:** Deploy an internal LiteLLM proxy in front of Vertex AI because [extractor.py](../../../projects/01-document-intelligence/src/extractor.py) and [generator.py](../../../projects/02-knowledge-copilot/src/generator.py) send a static `Authorization: Bearer <LLM_API_KEY>` header from Secret Manager rather than refreshing short-lived GCP OAuth tokens directly.

## 5. Identity, IAP & Single-LB Path Prefix Routing

- Keep `--no-allow-unauthenticated` and `--ingress=internal-and-cloud-load-balancing` (`gcloud run services proxy` for dev, or **IAP** behind an HTTPS Load Balancer for browser users).
- Set `AUTH_MODE=iap` so `/v1/*` routes verify `X-Goog-Authenticated-User-Email` via [iap.py](../../../shared/mock_customer/identity/iap.py), returning HTTP `401` if missing and `403` on unknown, cross-tenant, or spoofed `user_id` claims.
- Set `ROOT_PATH=/claims` (`01-document-intelligence`) and `ROOT_PATH=/copilot` (`02-knowledge-copilot`) when routing both Cloud Run backends behind a single HTTPS Load Balancer URL — both Workbench UIs resolve `fetch()` and Swagger links relative to their mounted prefix (`API_BASE`).

## Opt-In Manifests

- [cloud-run-doc-intel.yaml](cloud-run-doc-intel.yaml) — Project 01 (`01-document-intelligence`)
- [cloud-run-knowledge-copilot.yaml](cloud-run-knowledge-copilot.yaml) — Project 02 (`02-knowledge-copilot`)
