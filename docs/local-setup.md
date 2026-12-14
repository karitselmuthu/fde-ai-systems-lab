# Local Setup & Two-Tier Local Testing Workflow

This lab separates fast deterministic verification from live local LLM and container testing so you can iterate in milliseconds and validate against real models before customer UAT.

## Tier 1 — Fast Deterministic Loop (No Docker / No GPU / CI-Ready)

### Stdlib + Pydantic Only (Zero Network Install Needed for Project 01)

Works immediately in Python `>= 3.11` with `pydantic` installed:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v
python3 projects/01-document-intelligence/eval/evaluate.py
python3 projects/01-document-intelligence/demo/run_demo.py
```

### Full `pytest` + FastAPI + Lint (`uv` Environment)

Once `uv sync --all-extras` can install dependencies:

```bash
cp .env.example .env
make setup
make lint
make test
```

Individual test tiers:

```bash
make test-unit
make test-integration
make test-security
make test-failover
make test-acceptance
```

## Tier 2 — Live Local LLM + Containers (Pre-Demo / UAT)

### Option A: Local Ollama + Python Service / Demo

1. Start Ollama and pull the default model:

```bash
ollama serve
ollama pull llama3.2
```

2. Point Project 01 at your local OpenAI-compatible Ollama endpoint without changing code:

```bash
LLM_PROVIDER=openai_compatible LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
  python3 projects/01-document-intelligence/demo/run_demo.py
```

Or run the FastAPI service + Web UI directly (`http://localhost:8001/` for the Claims Intake & Review Workbench, `http://localhost:8001/docs` for Swagger UI):

```bash
# Deterministic mock mode (no Ollama required)
LLM_PROVIDER=mock uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001

# Or live local Ollama mode
LLM_PROVIDER=openai_compatible LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
  uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001
```

### Web UI Local Testing Checklist (`http://localhost:8001/`)

1. **Runtime & Threshold Check:** Open `http://localhost:8001/` and verify the header pills show `provider=mock` (or `openai_compatible`), `Tier1 >= 0.90`, `Cap $15,000`, plus working links to **Swagger UI (`/docs`)** and **ReDoc (`/redoc`)**.
2. **Sample Claim Intake & Routing:** Click **Process All 6 Samples** (or select individual sample chips `CLM-1001`–`CLM-1006` and click **Extract & Route Claim**):
   - `CLM-1001` / `CLM-1006` -> `auto_accept`
   - `CLM-1002` / `CLM-1003` / `CLM-1004` -> `human_review` with explicit `review_reasons`
   - `CLM-1005` -> `reject` (`UNREADABLE_DOCUMENT`)
3. **Evidence Span Highlighting:** Click any row in the **Extraction & Routing** field table and verify the verbatim `evidence_span` highlights inside the **Source Evidence Preview** box.
4. **Human Review Queue Resolution:** Switch to the **Human Review Queue (3)** tab, edit fields on `CLM-1002` (e.g., verify `NM-AU-771204`) and click **Save Corrections**, or approve `CLM-1003` via **Approve As-Is**.
5. **PII Redaction in Audit Events:** Switch to the **Audit Events** tab and confirm emails, phone numbers, and SSNs appear as `[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, and `[REDACTED_SSN]`.

### Option B: Docker Compose (`Postgres + pgvector + Ollama`)

`compose.yaml` mounts `./deploy/local/postgres-init.sql`, builds with `./deploy/local/Dockerfile.service`, and starts each project service using `--app-dir projects/<project>` and `src.app:app`.

Start infrastructure and local LLM services:

```bash
docker compose --profile local-llm up -d postgres ollama
docker exec -it fde-lab-ollama ollama pull llama3.2
```

Start the active Project 01 service (`doc-intel` on port `8001`):

```bash
LLM_PROVIDER=openai_compatible docker compose --profile local-llm up -d --build doc-intel
curl -s http://localhost:8001/health
```
