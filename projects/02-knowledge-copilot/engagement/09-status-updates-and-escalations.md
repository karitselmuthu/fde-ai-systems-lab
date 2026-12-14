# 09 — Status Updates & Escalations

## Weekly Status Cadence
- **Week 1 (Completed):** Mapped 5-role ACL matrix, privacy boundaries, and refusal taxonomy with Info Gov and Compliance (`01`, `05`, `06`).
- **Week 2 (Completed):** Built `02-knowledge-copilot` hybrid retriever, pre-retrieval ACL filter, clinical/injection guardrails, grounded generator, Web UI (`/`), and 10-case golden set.
- **Week 3 (In Progress):** Running golden-set acceptance evaluation, security/failover suites, and shift-lead UAT.

## Escalation Triggers
- Any single ACL or cross-tenant leak (`acl_enforcement_rate < 100%`) -> **Immediate stop-ship escalation** to Priya Nair and Carlos Mendez.
- Refusal recall `< 95%` -> **Block UAT** and tighten `min_retrieval_score` or guardrail patterns.
- Citation grounding `< 95%` -> **Block UAT** and enforce strict chunk-ID verification.
