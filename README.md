# FDE AI Systems Lab

A local-first engineering lab and Forward Deployed Engineer (FDE) reference platform simulating end-to-end enterprise AI engagements: from discovery and scoping through document intelligence, grounded knowledge copilots, human-in-the-loop workflow agents, and production operations handover.

## Architecture & Principles

- **Local-First Runtime**: Runs completely locally via Python (`uv`), FastAPI, Docker Compose (Postgres with `pgvector` + Ollama/OpenAI-compatible endpoint), and deterministic mock mode (`LLM_PROVIDER=mock`) for offline CI.
- **Zero Cloud Cost by Default**: All cloud deployment manifests live under `deploy/cloud-optional/` and are never invoked by default workflows.
- **Tenant-Isolated & Auditable**: Shared contracts, correlation IDs, and structured audit events connect every project to the simulated customer environment (`shared/mock_customer/`).
- **FDE Playbook & Templates**: Complete engagement methodology and 13 ready-to-use customer delivery templates in `docs/`.

## Repository Layout

- `docs/` — Program map, architecture, local setup, cost boundaries, testing strategy, FDE playbook, and engagement templates.
- `shared/` — Shared Pydantic contracts, mock customer FastAPI services, telemetry utilities, synthetic domain datasets, and evaluation golden sets.
- `projects/` — Four progressive AI system implementations:
  1. `01-document-intelligence` — Ingestion, classification, structured extraction, and schema validation.
  2. `02-knowledge-copilot` — Grounded retrieval, citation enforcement, tenant ACL filtering, and refusal behavior.
  3. `03-workflow-agent` — Tool-calling operational agent with policy guardrails and human approval queue integration.
  4. `04-ops-insights-and-ship` — Telemetry aggregation, evaluation harness, failure-mode dashboards, and release readiness gates.
- `tests/` — Unit, integration, security, failover, and acceptance test suites.
- `deploy/` — Local container/service definitions (`deploy/local/`) and opt-in cloud stubs (`deploy/cloud-optional/`).

## Quick Start

```bash
cp .env.example .env
uv sync --all-extras
make test
```

See [docs/local-setup.md](docs/local-setup.md) and [docs/program-map.md](docs/program-map.md) for full details.
