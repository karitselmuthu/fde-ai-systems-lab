# 03 — Workflow Agent (Planned)

**Status:** Planned (Directory & Engagement Structure Scaffolded)  
**FDE Focus:** Policy-guarded operational tool calling with deterministic pre-checks, idempotent actions, and mandatory human-in-the-loop approval for high-risk mutations.

## Planned Execution Flow

![03 Workflow Agent Flowchart](../../docs/diagrams/03-workflow-agent.svg)

*Interactive version: [03-workflow-agent.html](../../docs/diagrams/03-workflow-agent.html)*

## Planned Capabilities

| Stage | Planned Scope | Shared Dependencies |
|---|---|---|
| Case Intake | Subscribe to simulated customer support tickets and operational cases | `shared/mock_customer/ticketing/` |
| Policy Guardrails | Enforce role permissions, spend/refund thresholds, and injection checks before tool invocation | `shared/mock_customer/identity/`, `shared/contracts/` |
| Human Approval Gate | Pause high-risk or over-limit actions in the approval queue until an operator signs off | `shared/mock_customer/approvals/` |
| Execution & Audit | Dispatch approved tool calls to operational APIs and record immutable audit events | `shared/mock_customer/operations_api/`, `shared/telemetry/` |

## Project Structure

- `engagement/` — FDE discovery, workflow, RACI, privacy review, metrics, and handover templates (`00`–`12`).
- `src/`, `configs/`, `eval/`, `tests/`, `demo/`, `evidence/` — Ready for Project 03 implementation.
