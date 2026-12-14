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
LLM_PROVIDER=openai_compatible LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
  uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001
```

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
