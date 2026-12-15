# FDE AI Systems Lab
**Languages:** [![Python 79.4%](https://img.shields.io/badge/Python-79.4%25-3776AB?style=flat-square)](https://github.com/karitselmuthu/fde-ai-systems-lab/languages) [![HTML 19.8%](https://img.shields.io/badge/HTML-19.8%25-E34F26?style=flat-square)](https://github.com/karitselmuthu/fde-ai-systems-lab/languages) [![Makefile 0.7%](https://img.shields.io/badge/Makefile-0.7%25-427819?style=flat-square)](https://github.com/karitselmuthu/fde-ai-systems-lab/languages)

[![CI](https://github.com/karitselmuthu/fde-ai-systems-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/karitselmuthu/fde-ai-systems-lab/actions/workflows/ci.yml)
[![Security (SAST · SCA · Container · CWPP)](https://github.com/karitselmuthu/fde-ai-systems-lab/actions/workflows/security.yml/badge.svg)](https://github.com/karitselmuthu/fde-ai-systems-lab/actions/workflows/security.yml)



<p align="left">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Install_with-uv-DE5FE9?style=for-the-badge&logo=astral&logoColor=white" alt="Install with uv" /></a>
  <a href="docs/local-setup.md"><img src="https://img.shields.io/badge/Run_with-Docker_Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Run with Docker Compose" /></a>
  <a href="projects/01-document-intelligence/README.md"><img src="https://img.shields.io/badge/Project_01-Northwind_Mutual-1F6F54?style=for-the-badge" alt="Project 01 Northwind Mutual" /></a>
  <a href="projects/02-knowledge-copilot/README.md"><img src="https://img.shields.io/badge/Project_02-Saint_Clare_Health-2E5AA8?style=for-the-badge" alt="Project 02 Saint Clare Health" /></a>
  <a href="docs/security-and-devsecops.md"><img src="https://img.shields.io/badge/Security-SAST_·_SCA_·_CWPP-BF4520?style=for-the-badge" alt="DevSecOps Security Gates" /></a>
  <a href="deploy/cloud-optional/gcp/README.md"><img src="https://img.shields.io/badge/GCP_Cloud_Run-Opt--In-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white" alt="Opt-In GCP Cloud Run" /></a>
</p>

A local-first engineering lab and Forward Deployed Engineer (FDE) reference platform simulating end-to-end enterprise AI engagements: from discovery and scoping through document intelligence, grounded knowledge copilots, human-in-the-loop workflow agents, and production operations handover.

## System Architecture

![FDE AI Systems Lab Architecture](docs/diagrams/lab-architecture.svg)

*Interactive version: [docs/diagrams/lab-architecture.html](docs/diagrams/lab-architecture.html)*

## Project Portfolio

| Project | Status | Simulated Client | FDE Focus | Local UI / API | README |
|---|---|---|---|---|---|
| `01-document-intelligence` | **Active (Implemented)** | Northwind Mutual | Map claims work, agree field-accuracy goals, define uncertain-case review | Web UI (`:8001/`) + Swagger (`:8001/docs`) | [Project 01 README](projects/01-document-intelligence/README.md) |
| `02-knowledge-copilot` | **Active (Implemented)** | Saint Clare Health | Document access (RBAC + tenant ACLs), privacy boundaries, citation accuracy, refusal expectations | Web UI (`:8002/`) + Swagger (`:8002/docs`) | [Project 02 README](projects/02-knowledge-copilot/README.md) |
| `03-workflow-agent` | Planned | *TBD* | Policy guardrails, typed tool execution, human approval queue integration | Planned FastAPI Web UI + Swagger (`:8003`) | [Project 03 README](projects/03-workflow-agent/README.md) |
| `04-ops-insights-and-ship` | Planned | *TBD* | Telemetry aggregation, golden-set regression gates, handover runbooks | Planned FastAPI Web UI + Swagger (`:8004`) | [Project 04 README](projects/04-ops-insights-and-ship/README.md) |

## Architecture & Principles

- **Local-First Runtime**: Runs completely locally via Python (`uv`), FastAPI, Docker Compose (Postgres with `pgvector` + Ollama/OpenAI-compatible endpoint), and deterministic mock mode (`LLM_PROVIDER=mock`) for offline CI.
- **Zero Cloud Cost by Default**: All cloud deployment manifests live under `deploy/cloud-optional/` and are never invoked by default workflows.
- **Tenant-Isolated & Auditable**: Shared contracts (`shared/contracts/`), correlation IDs (`shared/telemetry/correlation.py`), and PII-redacted audit events (`shared/telemetry/audit_events.py`) connect every project to the simulated customer environment (`shared/mock_customer/`).
- **FDE Playbook & Templates**: Complete engagement methodology and 13 ready-to-use customer delivery templates in `docs/`.

## Repository Layout

- `docs/` — Program map, architecture, local setup, cost boundaries, testing strategy, DevSecOps AST/CWPP guide ([docs/security-and-devsecops.md](docs/security-and-devsecops.md)), FDE playbook, engagement templates, and `diagrams/` (`.html` + exported `.svg`).
- `shared/` — Shared Pydantic contracts, mock customer services (`approvals/`, `document_portal/`, `identity/`, `ticketing/`, `operations_api/`), telemetry utilities, synthetic domain datasets, and evaluation golden sets ([shared/data/README.md](shared/data/README.md)).
- `projects/` — Four progressive FDE AI system implementations (`01` through `04`).
- `tests/` — Unit, integration, security, failover, and acceptance test suites.
- `deploy/` — Local container/service definitions (`deploy/local/`) and opt-in cloud stubs (`deploy/cloud-optional/`).

## Quick Start

```bash
cp .env.example .env
uv sync --all-extras
# Project 01 (Northwind Mutual) demo, eval & tests
python3 projects/01-document-intelligence/demo/run_demo.py
python3 projects/01-document-intelligence/eval/evaluate.py
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v

# Project 02 (Saint Clare Health) demo, eval & tests
python3 projects/02-knowledge-copilot/demo/run_demo.py
python3 projects/02-knowledge-copilot/eval/evaluate.py
python3 -m unittest discover -s projects/02-knowledge-copilot/tests -p "test_*.py" -v

# Launch Project 01 Web UI (http://localhost:8001/) and Swagger UI (http://localhost:8001/docs)
LLM_PROVIDER=mock uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001

# Launch Project 02 Web UI (http://localhost:8002/) and Swagger UI (http://localhost:8002/docs)
LLM_PROVIDER=mock uv run uvicorn src.app:app --app-dir projects/02-knowledge-copilot --reload --port 8002
```

See [docs/local-setup.md](docs/local-setup.md) for the Two-Tier Local Testing Workflow and Web UI testing checklist.
