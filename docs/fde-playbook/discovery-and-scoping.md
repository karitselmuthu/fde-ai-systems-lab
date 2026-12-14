# Discovery and Scoping

Effective FDE discovery replaces vague AI requirements ("automate document intake") with observable operator bottlenecks, tiered field/action risk, and explicit non-goals.

## Discovery Checklist

1. **Shadow Real Work (`discovery-workshop.md`):**
   - Watch operators handle 5–10 real packets/tickets end to end.
   - Ask *which errors cause rework or compliance risk* vs. which fields are cosmetic.
   - *Project 01 lesson (Northwind Mutual):* Splitting fields into **Tier 1 Critical** (`policy_number`, `claimant_name`, `incident_date`, `loss_type`, `claimed_amount`) and **Tier 2 Standard** prevented low-priority fields from blocking straight-through processing.
2. **Map Current vs. Future State (`workflow-map.md`):**
   - Document intake channels, manual handle time, hold/exception queues, and target routing outcomes (`auto_accept`, `human_review`, `reject`).
   - Require verbatim `evidence_span` quotes alongside confidence scores so human reviewers do not have to trust opaque numbers.
3. **Lock Scope & Non-Goals (`scope-and-sow.md`):**
   - Separate Phase 1 shadow/triage from Phase 2 write-back or payout automation.
   - Define the exact golden-set acceptance gate required to exit Phase 1.
4. **Clear Data & Privacy Early (`data-access-and-privacy-review.md`):**
   - Default to local-first processing (`Ollama` / `mock`), strict `tenant_id` scoping, and PII redaction (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_SSN]`) in all audit events.
