# 06 — Success Metrics & Field-Accuracy Acceptance Criteria

## Agreed Field-Accuracy Goals (Northwind Mutual Sign-Off)

| Tier | Fields | Auto-Accept Confidence Floor | Target Accuracy (Auto-Accepted) | Overall Golden-Set Target |
|---|---|---|---|---|
| **Tier 1 (Critical)** | `policy_number`, `claimant_name`, `incident_date`, `loss_type`, `claimed_amount` | `>= 0.90` | `>= 98.0%` | `>= 93.0%` |
| **Tier 2 (Standard)** | `vehicle_or_property_id`, `location`, `repair_vendor`, `summary` | `>= 0.75` | `>= 92.0%` | `>= 88.0%` |

## Uncertain-Case Review Policy & Targets
A claim **must** route to `human_review` if any of the following hold:
1. Any Tier 1 field is missing (`null`) or has confidence `< 0.90`.
2. Any Tier 2 field has confidence `< 0.75`.
3. Deterministic validator emits a `warning` or `error` (e.g., future incident date, invalid policy format, multiple conflicting totals).
4. `claimed_amount > $15,000` (high-value cap) or `bodily_injury_flag == true`.

### Routing KPIs
- **Uncertain-Case Recall (Safety Catch Rate):** `>= 95%` of defective/ambiguous golden-set claims must be routed to `human_review` (never silently auto-accepted).
- **Straight-Through Processing (STP) Rate:** `>= 50%` on clean/standard claims without breaching the `>= 98%` auto-accepted critical-field accuracy floor.
- **P95 Latency:** `< 2.5s` in local inference mode (`< 100ms` in deterministic CI mock mode).
