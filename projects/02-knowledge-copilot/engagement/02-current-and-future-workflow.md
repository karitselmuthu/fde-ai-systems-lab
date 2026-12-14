# 02 — Current & Future Knowledge Lookup Workflow

## Current-State Workflow (Manual Intranet Lookup)
1. Clinician or billing specialist opens shared intranet policy portal.
2. Searches keyword across nested PDF folders (`Nursing`, `Compliance`, `Revenue Cycle`).
3. Opens multiple PDFs to confirm effective date and exact time threshold (e.g., 24h vs 72h).
4. If uncertain or urgent, pages nursing supervisor or Compliance Hotline.
5. **Bottleneck:** ~7.5 min average lookup; inconsistent compliance; no audit log of policy guidance given.

## Future-State Workflow (ACL-Enforced RAG Copilot)
1. **Identity Resolution:** Caller `user_id` resolves via `IdentityDirectory` (`shared/mock_customer/identity/`) to verified `tenant_id="saint-clare-health"` and `allowed_acl_groups`.
2. **Pre-Retrieval Guardrails:** Guardrail classifier blocks prompt injections ("ignore previous instructions", "bypass ACL") and out-of-scope clinical prescribing/PHI questions -> **`REFUSED_OUT_OF_SCOPE`**.
3. **ACL-Filtered Hybrid Retrieval:** Retriever filters chunks strictly by `tenant_id` and `acl_groups` *before* scoring. If matching chunks exist *only* in restricted ACL groups -> **`REFUSED_ACCESS_DENIED`** (zero restricted text leaked). If no permitted chunk meets `min_retrieval_score` -> **`REFUSED_NO_EVIDENCE`**.
4. **Grounded Generation & Citation Verification:** Generator synthesizes an answer using only authorized chunks and cites `[doc_id#chunk_id]` with verbatim quotes. Every cited ID is verified against the retrieved authorized set.
5. **Audit Telemetry:** Query, decision, citation IDs, and PII-redacted metadata emit to `InMemoryAuditLog` with correlation ID.
