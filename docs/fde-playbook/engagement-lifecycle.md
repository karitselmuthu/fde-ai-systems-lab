# Engagement Lifecycle

Every FDE engagement in `fde-ai-systems-lab` progresses through five disciplined phases, backed by 13 numbered engagement artifacts (`00`–`12`) inside each project's `engagement/` folder.

## Five-Phase Lifecycle

| Phase | Gate & Focus | Templates Used | Project 01 Reference (Northwind Mutual) |
|---|---|---|---|
| **1. Frame & Discover** | Shadow operators, map current vs. future workflow, identify stakeholders and risks | `client-brief.md`, `discovery-workshop.md`, `workflow-map.md`, `stakeholder-map.md` | [00](../../projects/01-document-intelligence/engagement/00-client-brief.md)–[03](../../projects/01-document-intelligence/engagement/03-stakeholders-and-raci.md) |
| **2. Scope & Govern** | Lock Phase 1 scope, PII/security boundaries, and tiered acceptance metrics | `scope-and-sow.md`, `data-access-and-privacy-review.md`, `success-metrics-and-acceptance.md` | [04](../../projects/01-document-intelligence/engagement/04-scope-and-sow.md)–[06](../../projects/01-document-intelligence/engagement/06-success-metrics-and-acceptance.md) |
| **3. Build & Validate** | Implement thin vertical slice, dual-mode runtime (`mock` + `ollama`), and golden-set eval | `decision-and-risk-log.md`, `demo-and-failure-plan.md` | [07](../../projects/01-document-intelligence/engagement/07-decisions-risks-and-change-log.md)–[08](../../projects/01-document-intelligence/engagement/08-demo-and-failure-plan.md) |
| **4. Demo & UAT** | Run live demo, review UI/API with operators, track status & ROI readout | `status-update-and-escalation.md`, `roi-and-cost-model.md` | [09](../../projects/01-document-intelligence/engagement/09-status-updates-and-escalations.md)–[10](../../projects/01-document-intelligence/engagement/10-roi-and-cost-readout.md) |
| **5. Handover & Learn** | Deliver Day-2 runbook, regression gates, and product feedback backlog | `handover-runbook.md`, `retrospective-and-product-feedback.md` | [11](../../projects/01-document-intelligence/engagement/11-handover-runbook.md)–[12](../../projects/01-document-intelligence/engagement/12-retrospective-and-product-feedback.md) |

## Non-Negotiable FDE Rules

1. **No coding before metric & routing sign-off:** Agree field/task accuracy tiers and uncertain-case escalation rules before tuning prompts or thresholds.
2. **Fail safe, never fail silent:** Any runtime timeout, malformed LLM output, or low-confidence result routes to `human_review` rather than silently dropping or auto-accepting work.
3. **Every release needs reproducible evidence:** Persist golden-set evaluation and test-run outputs under `evidence/`.
