# Template: Current & Future Workflow Map (`02-current-and-future-workflow.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [02-current-and-future-workflow.md](../../projects/01-document-intelligence/engagement/02-current-and-future-workflow.md)

## Current-State Workflow (Manual)
1. `<Source arrival channel>`
2. `<Manual triage and lookup steps>`
3. `<Manual entry / execution into target system>`
4. `<Exception handling / unstructured hold queue>`
5. **Bottleneck:** `<Cycle time, defect rate, lack of audit trail>`

## Future-State Workflow (AI + Guardrails + Human Review)
1. **Intake Trigger:** `<Payload enters with tenant_id and correlation_id>`
2. **AI Execution & Grounding:** `<Structured output + confidence + evidence spans>`
3. **Deterministic Guardrails / Validation:** `<Regex, date bounds, numeric/policy checks>`
4. **Routing Outcomes:**
   - **Auto-Accept (`auto_accept`):** `<Exact conditions for straight-through processing>`
   - **Human Review (`human_review`):** `<Triggers, queue destination, and reason codes>`
   - **Reject (`reject`):** `<Corrupted, unauthorized, or unrecoverable payloads>`
5. **Feedback Loop:** `<Operator resolutions in Web UI / approvals queue promote new cases to golden-sets/>`
