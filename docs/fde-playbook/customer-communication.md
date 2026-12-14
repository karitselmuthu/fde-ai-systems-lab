# Customer Communication

FDEs operate embedded with client sponsors, domain leads, and enterprise integration teams. Clear cadence and transparent failure planning build durable trust.

## Weekly Cadence (`status-update-and-escalation.md`)

- **3-Part Weekly Status:** (1) Completed against milestone, (2) Live evaluation/golden-set metrics vs. signed targets, (3) Blockers & escalation owners.
- **Trigger-Based Escalation:** Pre-agree objective stop-ship triggers during scoping (e.g., auto-accepted Tier 1 accuracy `< 98%` or uncertain-case recall `< 95%`).

## Demo & Failure Discipline (`demo-and-failure-plan.md`)

1. **Demo Both Happy Paths and Intentional Failures:**
   - Show clean auto-acceptance (`CLM-1001`), OCR/amount ambiguity (`CLM-1002`), business-policy escalation (`CLM-1003` high value, `CLM-1004` injury + missing date), and corrupted payload rejection (`CLM-1005`).
2. **Prove Degraded-Mode Behavior Live:**
   - Demonstrate that an LLM timeout or malformed JSON response safely enqueues the item to `human_review` (`EXTRACTION_FAILED`) with zero dropped records.
3. **Show the Operator UI, Not Only Raw JSON:**
   - Walk intake coordinators through the Web UI (`http://localhost:8001/`), clicking fields to highlight `evidence_span` quotes and resolving items in the Human Review Queue.
