# Template: Success Metrics & Acceptance Criteria (`06-success-metrics-and-acceptance.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [06-success-metrics-and-acceptance.md](../../projects/01-document-intelligence/engagement/06-success-metrics-and-acceptance.md)

## Tiered Accuracy / Quality Targets

| Tier | Scope | Auto-Accept Floor | Target (Auto-Accepted) | Overall Golden-Set Target |
|---|---|---|---|---|
| **Tier 1 (Critical)** | `<Critical fields or high-impact actions>` | `>= 0.90` | `>= 98.0%` | `>= 93.0%` |
| **Tier 2 (Standard)** | `<Secondary fields or informational outputs>` | `>= 0.75` | `>= 92.0%` | `>= 88.0%` |

## Uncertain-Case / Escalation Policy
Route to `human_review` whenever any condition holds:
1. Missing or low-confidence Tier 1 output (`< 0.90`).
2. Low-confidence Tier 2 output (`< 0.75`).
3. Deterministic validation or guardrail warning/error.
4. Business risk trigger (e.g., high dollar value or compliance/safety flag).

## Operational KPIs
- **Uncertain-Case Recall (Safety Catch Rate):** `>= 95%`
- **Straight-Through Processing (STP) Rate:** `>= 50%`
- **P95 Latency:** `< 2.5s` (local LLM) / `< 100ms` (deterministic mock CI)
