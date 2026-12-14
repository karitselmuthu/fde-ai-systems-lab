# 10 — ROI & Cost Readout: Northwind Mutual

## Baseline Manual Cost
- Weekly intake volume: `1,400` claims packets (`~72,800 / year`)
- Manual handle time: `11.4 min` / packet (`~13,832 hrs / year`)
- Fully loaded coordinator cost (`$42/hr`): **`~$580,944 / year`**

## Projected Phase 1 Impact (55% STP + 45% Assisted Review)
- **Auto-Accepted (55%):** `0.5 min` spot-audit / exception sampling -> saves `~10.9 min` per packet.
- **Human Review with Pre-Filled Fields & Evidence Spans (45%):** `3.8 min` / packet (down from `11.4 min`).
- **Blended Handle Time:** `~2.0 min` / packet (~82% reduction in manual keying time).
- **Estimated Annual Labor Capacity Freed:** `~11,400 hours / year` (`~$478k` equivalent capacity redirected to complex adjuster support and storm surge handling).

## Infrastructure Cost Boundary (Local-First)
- **Cloud LLM API spend:** `$0` (runs locally on Northwind Mutual host / Ollama or deterministic mock in CI).
- **Local compute:** Single GPU/Apple Silicon or CPU inference node + Postgres container already budgeted under existing ops footprint.
