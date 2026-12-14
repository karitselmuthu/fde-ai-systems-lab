# Template: Data Access, Privacy & Security Review (`05-data-access-privacy-and-security.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [05-data-access-privacy-and-security.md](../../projects/01-document-intelligence/engagement/05-data-access-privacy-and-security.md)

## Data Classification
- **Data Processed:** `<Document types, case payloads, policy corpora>`
- **Sensitive Elements:** `<PII/PHI fields: names, emails, phones, SSNs, policy/account IDs>`

## Required Controls
1. **Local-First Processing:** Zero external SaaS LLM calls by default (`LLM_PROVIDER=mock` or local `Ollama`).
2. **Tenant Isolation:** Every request, queue item, and audit query enforces `tenant_id`; cross-tenant access fails with `PermissionError` / HTTP `403`.
3. **Audit Redaction:** Telemetry uses `shared/telemetry/audit_events.py` (`redact_pii`) so emails, phones, and SSNs are masked before logging.
4. **Least Privilege:** Service cannot mutate system-of-record master tables directly during Phase 1.
