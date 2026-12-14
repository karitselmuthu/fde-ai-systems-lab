# Template: Scope & Statement of Work (`04-scope-and-sow.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [04-scope-and-sow.md](../../projects/01-document-intelligence/engagement/04-scope-and-sow.md)

## In-Scope Deliverables
1. **Workflow Map & Metric Agreement:** Signed current/future workflow and tiered accuracy/safety targets.
2. **Core Service, Web UI & CLI (`src/`, `demo/`):**
   - Local-first FastAPI service (`/` Web UI + `/docs` Swagger + `/v1/` API) supporting `mock` and `openai_compatible` runtimes.
   - Deterministic validators/guardrails and configurable routing (`configs/`).
3. **Human Review / Approval Integration:** Tenant-scoped queue with reason codes and resolution endpoints.
4. **Golden-Set Evaluation Harness (`eval/`):** Automated verification against labeled ground-truth data.

## Out of Scope
- `<Direct write-back to production database before shadow-mode sign-off>`
- `<Unsupported languages, channels, or autonomous financial disbursements>`

## Acceptance Gate
`<Phase concludes when golden-set evaluation and unit/integration/security/failover/acceptance suites pass.>`
