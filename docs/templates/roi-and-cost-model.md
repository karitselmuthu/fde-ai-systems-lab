# Template: ROI & Cost Model (`10-roi-and-cost-readout.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [10-roi-and-cost-readout.md](../../projects/01-document-intelligence/engagement/10-roi-and-cost-readout.md)

## Baseline Manual Cost
- Weekly volume: `<N cases/week>` (`<Annual volume>`)
- Manual handle time: `<M min/case>` (`<Annual hours>`)
- Fully loaded hourly cost (`$<Rate>/hr`): **`~$<Annual baseline cost> / year`**

## Projected Phase 1 Impact (`<STP%>` STP + `<Review%>` Assisted Review)
- **Auto-Accepted (`<STP%>`):** `<Audit/spot-check min>` -> `<Minutes saved>`
- **Human Review with Pre-Filled Fields & Evidence Spans (`<Review%>`):** `<Assisted min/case>`
- **Blended Handle Time:** `<Blended min/case>` (`<Percent reduction>`)
- **Estimated Annual Capacity Freed:** `<Hours freed / equivalent annual savings>`

## Infrastructure Cost Boundary (Local-First)
- **Cloud LLM API spend:** `$0` (runs locally on Ollama or deterministic mock in CI).
- **Local compute:** `<Host / Docker Compose Postgres + Ollama footprint>`
