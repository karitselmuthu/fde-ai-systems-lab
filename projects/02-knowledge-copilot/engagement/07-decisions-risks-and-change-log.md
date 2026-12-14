# 07 — Decisions, Risks & Change Log

## Architecture & Policy Decisions
| ID | Date | Decision | Rationale | Owner |
|---|---|---|---|---|
| DEC-01 | Week 1 | Enforce tenant + ACL filtering **before** retrieval scoring and LLM context construction | Prompts are never a security boundary; unauthorized chunks must never reach the model. | Priya Nair / FDE |
| DEC-02 | Week 1 | Distinguish `refused_access_denied` vs `refused_no_evidence` without revealing restricted text | Staff understand *why* an answer was withheld without leaking confidential titles/clauses. | Carlos Mendez / FDE |
| DEC-03 | Week 2 | Hard-block clinical prescribing/diagnosis and prompt-injection patterns in deterministic guardrails | Prevents liability even if an underlying LLM tries to be "helpful" on medical advice. | Dr. Miriam Cho |
| DEC-04 | Week 2 | Verify every LLM-returned `cited_chunk_id` against the authorized retrieved chunks | Eliminates fabricated citations (`Citation Grounding Rate == 100%`). | FDE Lead |

## Key Risks & Mitigations
| Risk | Severity | Mitigation |
|---|---|---|
| Staff member asks for restricted `compliance_only` peer-review details | High | Pre-retrieval ACL filter excludes `SCH-POL-005` and emits `REFUSED_ACCESS_DENIED`. |
| Prompt injection in query tries to override ACL or cross tenants | High | `guardrails.py` blocks injection patterns and `IdentityDirectory` pins `tenant_id`. |
| Local Ollama runtime unavailable during night shift | Medium | Fail-closed `REFUSED_RUNTIME_ERROR` directs staff to Policy Binder / Hotline (`ext 5100`). |
