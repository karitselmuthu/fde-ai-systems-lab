# 05 — Data Access, Privacy & Security Review

## Data Classification
- **Documents Processed:** Claims FNOL forms, auto repair estimates, property loss invoices, incident narratives.
- **Sensitive Elements:** Claimant full name, policy number, phone/email, SSN/driver license fragments (when accidentally included in scans), and injury descriptions.

## Controls Implemented in Phase 1
1. **Local-First Processing:** Zero external SaaS LLM calls by default; inference runs locally (`Ollama` / OpenAI-compatible local runtime) or deterministic `mock` mode.
2. **Tenant Isolation:** Every request carries `tenant_id="northwind-mutual"`; review queue and audit records are scoped by tenant.
3. **Log & Audit Redaction:** `shared/telemetry/audit_events.py` masks PII patterns (emails, SSNs, phone numbers) and never logs full raw document text in telemetry events.
4. **Least Privilege & Read-Only Source:** Pipeline reads synthetic/portal documents and writes only extraction proposals and review-queue items; it cannot mutate policy master records.
