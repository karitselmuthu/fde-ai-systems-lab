# Template: Demo & Failure Plan (`08-demo-and-failure-plan.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [08-demo-and-failure-plan.md](../../projects/01-document-intelligence/engagement/08-demo-and-failure-plan.md)

## Live Demo Script (`demo/run_demo.py` & Web UI `http://localhost:8001/`)
1. **Clean Happy Path:** `<Routine input -> high confidence -> auto_accept>`
2. **Ambiguity / OCR Noise:** `<Low confidence or conflicting values -> human_review>`
3. **Business Cap / Policy Trigger:** `<Clean extraction exceeding risk threshold -> human_review>`
4. **Missing Critical Input / Safety Flag:** `<Omitted field or compliance keyword -> human_review>`
5. **Corrupted / Unsupported Input:** `<Unreadable payload -> reject>`

## Planned Failure & Degraded-Mode Scenarios
- **LLM Timeout / Unreachable Endpoint:** Verify `EXTRACTION_FAILED` audit event and fail-safe routing to `human_review`.
- **Malformed LLM Output:** Verify schema validation catches bad JSON and routes to `human_review`.
- **Cross-Tenant Request Mismatch:** Verify `PermissionError` / HTTP `403` before exposing queue or audit data.
