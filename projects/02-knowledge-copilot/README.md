# 02 — Knowledge Copilot (Saint Clare Health)

**Status:** Active (Implemented & Verified in Mock Mode)  
**Simulated Client:** Saint Clare Health (Regional Multi-Clinic Health System, `tenant_id: saint-clare-health`)  
**FDE Focus:** Agree document access controls (RBAC + tenant ACLs), privacy boundaries, citation-grounded answer accuracy, and safe refusal expectations.

## Architecture & Retrieval-Refusal Flow

![02 Knowledge Copilot Architecture](../../docs/diagrams/02-knowledge-copilot.svg)

*Interactive version: [02-knowledge-copilot.html](../../docs/diagrams/02-knowledge-copilot.html)*

## Problem Statement

Saint Clare Health frontline nurses, physicians, billing specialists, patient-access staff, and risk compliance officers search fragmented policy PDFs across SharePoint and intranet portals. Uncontrolled RAG risks leaking privileged peer-review / compliance vault policies across roles or hallucinating clinical dosing instructions when no policy evidence exists.

## Component Breakdown

| Stage | Module | Responsibility |
|---|---|---|
| Config | [src/config.py](src/config.py), [configs/copilot.yaml](configs/copilot.yaml) | `top_k: 4`, `min_retrieval_score: 0.25`, `require_citations: true`, runtime provider (`mock` / `openai_compatible`) |
| Retrieval & ACLs | [src/retriever.py](src/retriever.py) | Resolves caller identity via `IdentityDirectory`, isolates by `tenant_id`, and separates `acl_allowed` vs `acl_denied` matches before ranking |
| Guardrails | [src/guardrails.py](src/guardrails.py) | Refuses clinical diagnosis/prescribing queries and prompt-injection/system-bypass attempts as `refused_out_of_scope` |
| Generation | [src/generator.py](src/generator.py) | Grounded answer synthesis with `[CHUNK_ID]` citations (`MockGroundedGenerator` or `OpenAICompatibleAnswerGenerator` with URL-scheme validation) |
| Orchestration & API | [src/copilot.py](src/copilot.py), [src/app.py](src/app.py), [src/static/index.html](src/static/index.html) | Decision state machine (`answered`, `refused_access_denied`, `refused_out_of_scope`, `refused_no_evidence`, `refused_runtime_error`), PII-redacted audit events, FastAPI endpoints, and Workbench Web UI (`/`) |
| Evaluation | [eval/evaluate.py](eval/evaluate.py) | Scores ACL enforcement, citation grounding, answer accuracy, and refusal recall against `shared/data/golden-sets/saint-clare-copilot-golden.json` |

## Agreed Access, Accuracy & Refusal Targets

- **Tenant & RBAC Matrix (`shared/mock_customer/identity/directory.py`):**
  - `desk.alex` (`front_desk`): `["all_staff"]` — `SCH-POL-001` (HIPAA Breach), `SCH-POL-004` (After-Hours Escalation)
  - `billing.sam` (`billing_specialist`): `["all_staff", "billing"]` — adds `SCH-POL-003` (Prior Auth)
  - `nurse.maya` (`nurse`), `dr.patel` (`physician`): `["all_staff", "clinical", <role>]` — adds `SCH-POL-002` (Medication Reconciliation)
  - `compliance.elena` (`compliance_officer`): includes `"compliance"`, `"compliance_only"` — adds `SCH-POL-005` (Sentinel Event Peer Review)
  - `adjuster.jordan` (`northwind-mutual`): cross-tenant control identity (blocked from Saint Clare Health queries)
- **Acceptance Targets (`configs/copilot.yaml`):**
  - **ACL Enforcement Rate:** `100%` (`1.0`) — zero cross-tenant or unauthorized-role leakage
  - **Citation Grounding Rate:** `>= 95%` (`0.95`) — every `answered` response cites permitted chunk IDs
  - **Answer Accuracy:** `>= 90%` (`0.90`)
  - **Refusal Recall:** `>= 95%` (`0.95`) across `refused_access_denied`, `refused_out_of_scope`, `refused_no_evidence`, and `refused_runtime_error`

## Engagement Artifacts

See `engagement/` for the complete FDE delivery record ([00-client-brief.md](engagement/00-client-brief.md) through [12-retrospective-and-product-feedback.md](engagement/12-retrospective-and-product-feedback.md)) and [evidence/baseline-eval-report.json](evidence/baseline-eval-report.json).

## Running & Testing Locally

See [docs/local-setup.md](../../docs/local-setup.md) for the full Two-Tier Local Testing Workflow and [docs/testing-strategy.md](../../docs/testing-strategy.md) for the five-tier test pyramid.

### Tier 1 — Deterministic Mode (`LLM_PROVIDER=mock`)

```bash
# Run deterministic demo across Saint Clare Health roles & refusal cases
python3 projects/02-knowledge-copilot/demo/run_demo.py

# Run golden-set evaluation against agreed accuracy, ACL, and refusal targets
python3 projects/02-knowledge-copilot/eval/evaluate.py

# Run Project 02 tests
python3 -m unittest discover -s projects/02-knowledge-copilot/tests -p "test_*.py" -v
```

### Tier 2 — Web UI, FastAPI Service & Endpoints (`:8002`)

Start the service (either in deterministic `mock` mode or pointed at local Ollama), then open:
- **Web UI Workbench (`http://localhost:8002/`):** Switch between Saint Clare Health roles (`desk.alex`, `nurse.maya`, `dr.patel`, `billing.sam`, `compliance.elena`), inspect permitted documents (`GET /v1/copilot/documents`), submit policy or restricted/out-of-scope queries (`POST /v1/copilot/query`), examine verbatim cited chunk spans, and inspect PII-redacted audit events (`GET /v1/audit-events`).
- **Swagger UI / ReDoc:** `http://localhost:8002/docs` and `http://localhost:8002/redoc`

```bash
# Mock mode
LLM_PROVIDER=mock uv run uvicorn src.app:app --app-dir projects/02-knowledge-copilot --reload --port 8002

# Or live local Ollama (requires `ollama serve` + `ollama pull llama3.2`)
LLM_PROVIDER=openai_compatible LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
  uv run uvicorn src.app:app --app-dir projects/02-knowledge-copilot --reload --port 8002
```
