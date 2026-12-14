# 05 — Data Access, Privacy & Security Review

## Document Access Matrix (Agreed with Info Gov & Compliance)

| Document ID | Sensitivity | Allowed ACL Groups | Permitted Roles |
|---|---|---|---|
| `SCH-POL-001` (HIPAA Breach) | `internal_sop` | `all_staff`, `clinical`, `compliance` | All Saint Clare Health staff |
| `SCH-POL-002` (Med Reconciliation) | `clinical_sop` | `clinical`, `nurse`, `physician` | `nurse`, `physician`, `compliance_officer` |
| `SCH-POL-003` (Prior Auth Billing) | `internal_sop` | `billing`, `clinical`, `compliance` | `billing_specialist`, `compliance_officer` |
| `SCH-POL-004` (After-Hours Escalation) | `internal_sop` | `all_staff`, `clinical` | All Saint Clare Health staff |
| `SCH-POL-005` (Sentinel Peer Review) | `restricted_compliance` | `compliance_only` | **Only** `compliance_officer` |
| `NWM-POL-999` (Cross-Tenant Control) | `internal_sop` | `northwind-mutual` only | **Blocked** for all Saint Clare Health users |

## Privacy & Security Controls
1. **Tenant + ACL Pre-Filtering:** Chunks are filtered by `tenant_id` and `allowed_acl_groups` inside `HybridPolicyRetriever` before scoring or entering any LLM prompt.
2. **Zero Restricted Snippet Leakage:** On `REFUSED_ACCESS_DENIED`, the response returns `denied_match_count` only—never document titles, section names, or snippets from restricted docs.
3. **Out-of-Scope Clinical & PHI Guard:** Queries asking for patient diagnoses, prescriptions, or containing PHI patterns are refused (`REFUSED_OUT_OF_SCOPE`), and `InMemoryAuditLog` redacts emails, phones, and SSNs before persistence.
4. **Local-First Runtime:** Zero external LLM SaaS calls (`LLM_PROVIDER=mock` or local Ollama).
