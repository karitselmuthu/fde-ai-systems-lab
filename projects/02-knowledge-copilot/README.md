# 02 — Knowledge Copilot (Planned)

**Status:** Planned (Directory & Engagement Structure Scaffolded)  
**FDE Focus:** Grounded policy & operations retrieval with strict tenant ACL enforcement, mandatory source citations, and safe refusal when evidence is insufficient.

## Planned Architecture

![02 Knowledge Copilot Architecture](../../docs/diagrams/02-knowledge-copilot.svg)

*Interactive version: [02-knowledge-copilot.html](../../docs/diagrams/02-knowledge-copilot.html)*

## Planned Capabilities

| Stage | Planned Scope | Shared Dependencies |
|---|---|---|
| Identity & ACL | Resolve caller tenant and role permissions before any document chunk is retrieved | `shared/mock_customer/identity/` |
| Hybrid Retrieval | Combine lexical BM25 + dense vector similarity over `pgvector` policy chunks | `shared/data/synthetic/policies/`, Postgres `pgvector` |
| Citation & Refusal Gate | Reject unsupported claims, enforce inline source spans, and abstain when top-k evidence falls below threshold | `shared/contracts/` |
| Telemetry & Eval | Emit correlation-linked retrieval/grounding events and measure citation precision & refusal accuracy | `shared/telemetry/`, `shared/data/golden-sets/` |

## Local Interface & Project Structure

- **Planned Service Interfaces (`:8002`):** Lightweight FastAPI Web UI (`/`) for interactive tenant-scoped query testing, citation span inspection, and refusal verification, alongside Swagger UI (`/docs`) — following the same pattern as [01-document-intelligence](../01-document-intelligence/README.md).
- `engagement/` — FDE discovery, workflow, RACI, privacy review, metrics, and handover templates (`00`–`12`).
- `src/`, `configs/`, `eval/`, `tests/`, `demo/`, `evidence/` — Ready for Project 02 implementation.
