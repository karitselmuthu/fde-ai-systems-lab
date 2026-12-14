# 10 — ROI & Cost Readout: Saint Clare Health

## Baseline Policy Lookup Cost
- Active clinical & patient-access staff querying policies: `~1,800` lookups/week (`~93,600 / year`)
- Average manual intranet + hotline lookup time: `7.5 min` / query (`~11,700 hrs / year`)
- Blended staff cost (`$58/hr`): **`~$678,600 / year`**

## Projected Phase 1 Impact
- **Grounded Copilot Answer (`~75%` of queries):** `~1.0 min` query + citation verification (saves `~6.5 min`/query).
- **Safe Refusal / Escalation (`~25%`):** Immediate routing to Compliance/Supervisor without dead-end folder searching (`~3.0 min`/query).
- **Estimated Annual Time Saved:** `~8,700+ clinician & staff hours / year` returned to direct patient care and throughput.

## Infrastructure Cost Boundary (Local-First)
- **Cloud LLM API spend:** `$0` (runs locally via Ollama or deterministic mock mode in CI).
- **Storage:** Local `pgvector` / in-memory hybrid index inside existing hospital sandbox host.
