# Shared Synthetic Data & Golden Sets

All records in `shared/data/` are **100% synthetic** and contain no real customer PII or PHI.

## Data Lifecycle

![Shared Synthetic Data and Golden Set Loop](../../docs/diagrams/shared-data-flow.svg)

*Interactive version: [shared-data-flow.html](../../docs/diagrams/shared-data-flow.html)*

## Directories

| Directory | Status | Purpose | Consumers |
|---|---|---|---|
| `synthetic/claims/` | **Active (6 files)** | Northwind Mutual auto & property claim packets (clean FNOL, smudged estimate, high-value hail, injury + missing date, corrupted scan) | `01-document-intelligence` |
| `synthetic/policies/` | Planned | Policy wording & coverage documents for grounded retrieval | `02-knowledge-copilot` |
| `synthetic/returns/` | Planned | Customer return/refund cases for workflow agent tools | `03-workflow-agent` |
| `synthetic/freight-operations/` | Planned | Freight/logistics operational records | `03-workflow-agent`, `04-ops-insights-and-ship` |
| `golden-sets/` | **Active (`northwind-claims-golden.json`)** | 10 labeled Northwind Mutual claims with expected fields and expected routing decisions (`auto_accept`, `human_review`, `reject`) | `eval/evaluate.py`, `04-ops-insights-and-ship` |

## Tenant Scoping & Interactive Web UI Inspection

Documents are loaded via [shared/mock_customer/document_portal/loader.py](../mock_customer/document_portal/loader.py), which filters records by `tenant_id` (e.g., `northwind-mutual`) before returning `ClaimDocumentInput` payloads.

When running Project 01 locally (`http://localhost:8001/`), the **Claims Intake & Uncertain-Case Review Workbench** fetches these synthetic claims from `GET /v1/claims/samples`, highlights extracted `evidence_span` quotes against the raw text, and lets reviewers approve or correct uncertain cases in the Human Review Queue. See [docs/local-setup.md](../../docs/local-setup.md) for setup and Web UI testing steps.
