# 12 — Retrospective & Product Feedback

## What Worked Well
- Enforcing `tenant_id` and `acl_groups` *before* vector/lexical scoring eliminated prompt-leakage risk by design.
- Distinguishing `refused_access_denied`, `refused_out_of_scope`, and `refused_no_evidence` gave Compliance clear audit visibility and frontline staff clear next steps.
- Displaying verbatim section quotes in the Web UI (`http://localhost:8002/`) built immediate clinical trust.

## Product & Platform Feedback (Core Engineering Backlog)
1. **Effective-Date Versioning:** Policies updated mid-quarter should preserve historical effective ranges so retrospective compliance audits can query point-in-time SOP versions.
2. **pgvector Embedding Sync:** Add a background indexer job to sync `shared/data/synthetic/policies/` into `Postgres pgvector` on container startup.
3. **Cross-Project Integration:** High-confidence policy citations from Project 02 are ready to inform Project 03 (`03-workflow-agent`) guardrail decisions.
