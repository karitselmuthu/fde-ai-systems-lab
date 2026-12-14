# 09 — Status Updates & Escalations

## Weekly Status Cadence (Template / Current Pilot State)
- **Week 1 (Completed):** Shadowed 3 claims coordinators, mapped current FNOL workflow (`02-current-and-future-workflow.md`), signed Tier 1 / Tier 2 accuracy targets (`06-success-metrics-and-acceptance.md`).
- **Week 2 (Completed):** Built `01-document-intelligence` extractor, deterministic validator, uncertain-case router, and 10-case golden set.
- **Week 3 (In Progress):** Running golden-set accuracy evaluation, failure-mode tests, and coordinator UAT on `human_review` reason codes.

## Escalation Triggers
- Auto-accepted Tier 1 accuracy drops below `98.0%` on golden set -> **Block cutover**, tighten confidence floor or add validator rule.
- Uncertain-case recall drops below `95.0%` -> **Immediate escalation** to FDE Lead and Elena Cho.
- Local runtime P95 latency exceeds `2.5s` -> Profile model quantization / batching before UAT.
