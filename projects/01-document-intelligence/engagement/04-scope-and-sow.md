# 04 — Scope & Statement of Work (Phase 1)

## In-Scope Deliverables
1. **Claims Workflow Map & Accuracy Agreement:** Documented current/future state and signed field-accuracy thresholds (`02` and `06`).
2. **Document Intelligence Pipeline (`src/`):**
   - Local-first FastAPI service + CLI pipeline supporting `mock` (CI) and `openai_compatible` (Ollama) runtimes.
   - Extraction schema covering auto and property FNOL, repair estimates, and loss invoices.
   - Deterministic business-rule validator and configurable uncertain-case router (`configs/pipeline.yaml`).
3. **Human Review Queue Integration:** Structured review payloads with reason codes, highlighted low-confidence fields, and resolution endpoints.
4. **Golden-Set Evaluation Harness (`eval/`):** Automated accuracy, STP rate, and uncertain-case recall measurement against labeled Northwind Mutual claims.

## Out of Scope
- Live write-back to `ClaimCore` production database (Phase 1 outputs reviewed JSON & audit events in shadow mode).
- Multi-language OCR beyond English claims packets.
- Automated coverage adjudication or claims payment disbursement.

## Acceptance Gate
Phase 1 concludes when the pipeline meets every target in `06-success-metrics-and-acceptance.md` across the 10-document golden set and passes security/failover test suites.
