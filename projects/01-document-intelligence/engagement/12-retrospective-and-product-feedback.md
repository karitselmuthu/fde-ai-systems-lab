# 12 — Retrospective & Product Feedback

## What Worked Well
- Separating fields into **Tier 1 (Critical)** vs. **Tier 2 (Standard)** unlocked stakeholder alignment in Day 2 instead of stalling on arbitrary 99% global accuracy demands.
- Showing verbatim `evidence_span` quotes alongside field confidence built immediate trust with intake coordinators.
- Deterministic `LLM_PROVIDER=mock` mode allowed unit, security, and failover tests to run in milliseconds without GPU dependencies.

## Product & Platform Feedback (Backlog for Core Product Team)
1. **Multi-Page Table Extraction:** Repair shop PDFs with multi-column labor/parts line items benefit from table-aware pre-chunking before LLM extraction.
2. **Active Learning Hook:** `approvals` resolutions should include a one-click "Promote to Golden Set" button for Operations Leads.
3. **Cross-Project Handoff:** High-confidence claim packets are ready to feed Project 02 (`02-knowledge-copilot` for policy coverage lookup) and Project 03 (`03-workflow-agent` for `ClaimCore` triage actions).
