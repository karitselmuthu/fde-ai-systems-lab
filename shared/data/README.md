# Shared Synthetic Data & Golden Sets

All records in `shared/data/` are **100% synthetic** and contain no real customer PII or PHI.

## Data Lifecycle

![Shared Synthetic Data and Golden Set Loop](../../docs/diagrams/shared-data-flow.svg)

*Interactive version: [shared-data-flow.html](../../docs/diagrams/shared-data-flow.html)*

## Directories

| Directory | Status | Purpose | Consumers |
|---|---|---|---|
| `synthetic/claims/` | **Active (6 files)** | Northwind Mutual auto & property claim packets (clean FNOL, smudged estimate, high-value hail, injury + missing date, corrupted scan) | `01-document-intelligence` |
| `synthetic/policies/` | **Active (6 files)** | 5 Saint Clare Health policies (`SCH-POL-001`–`SCH-POL-005`) with RBAC ACL groups + 1 Northwind Mutual cross-tenant control policy (`NWM-POL-999`) | `02-knowledge-copilot` |
| `synthetic/returns/` | Planned | Customer return/refund cases for workflow agent tools | `03-workflow-agent` |
| `synthetic/freight-operations/` | Planned | Freight/logistics operational records | `03-workflow-agent`, `04-ops-insights-and-ship` |
| `golden-sets/` | **Active (`northwind-claims-golden.json`, `saint-clare-copilot-golden.json`)** | Labeled golden evaluation sets for Northwind Mutual claims routing (10 cases) and Saint Clare Health RAG accuracy, ACLs, and refusals (10 cases) | `eval/evaluate.py`, `04-ops-insights-and-ship` |

## Tenant Scoping & Interactive Web UI Inspection

Documents are loaded via [shared/mock_customer/document_portal/loader.py](../mock_customer/document_portal/loader.py), which filters records by `tenant_id` (`northwind-mutual` for `ClaimDocumentInput`, `saint-clare-health` for `PolicyDocument`).

- **Project 01 (`http://localhost:8001/`):** The **Claims Intake & Uncertain-Case Review Workbench** fetches synthetic claims from `GET /v1/claims/samples`, highlights extracted `evidence_span` quotes against raw claim text, and lets reviewers resolve items in the Human Review Queue.
- **Project 02 (`http://localhost:8002/`):** The **Knowledge Copilot Workbench** filters permitted Saint Clare Health policies via `GET /v1/copilot/documents`, renders grounded answers with clickable `[CHUNK_ID]` citation cards, and exercises `refused_access_denied` / `refused_out_of_scope` / `refused_no_evidence` boundaries. See [docs/local-setup.md](../../docs/local-setup.md) for setup and Web UI testing steps.
