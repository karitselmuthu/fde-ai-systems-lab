# 04 — Ops Insights & Ship (Planned)

**Status:** Planned (Directory & Engagement Structure Scaffolded)  
**FDE Focus:** Aggregate cross-project telemetry and golden-set evaluations into failure-mode triage, release readiness gates, and Day-2 customer handover runbooks.

## Planned Architecture

![04 Ops Insights and Ship Architecture](../../docs/diagrams/04-ops-insights-and-ship.svg)

*Interactive version: [04-ops-insights-and-ship.html](../../docs/diagrams/04-ops-insights-and-ship.html)*

## Planned Capabilities

| Stage | Planned Scope | Shared Dependencies |
|---|---|---|
| Signal Aggregation | Collect correlation-linked latency, error, STP, and cost signals across Projects 01–03 | `shared/telemetry/` |
| Golden-Set Regression | Run automated accuracy, grounding, and safety checks before any config or model promotion | `shared/data/golden-sets/` |
| Failure-Mode Triage | Cluster low-confidence, refusal, and approval-escalation patterns for weekly review | `shared/mock_customer/approvals/` |
| Release Gate & Handover | Enforce SLO, security, and failover checks prior to customer operations sign-off | `tests/`, `docs/fde-playbook/handover-and-operations.md` |

## Local Interface & Project Structure

- **Planned Service Interfaces (`:8004`):** Lightweight FastAPI Web UI (`/`) for reviewing aggregated telemetry, failure-mode clusters, golden-set regression results, and release-gate status, alongside Swagger UI (`/docs`) — following the same pattern as [01-document-intelligence](../01-document-intelligence/README.md).
- `engagement/` — FDE discovery, workflow, RACI, privacy review, metrics, and handover templates (`00`–`12`).
- `src/`, `configs/`, `eval/`, `tests/`, `demo/`, `evidence/` — Ready for Project 04 implementation.
