# 07 — Decisions, Risks & Change Log

## Architecture & Product Decisions
| ID | Date | Decision | Rationale | Owner |
|---|---|---|---|---|
| DEC-01 | Week 1 | Split extracted fields into Tier 1 (Critical) and Tier 2 (Standard) | Adjusters only require `>=98%` precision on Tier 1; applying 0.90 cutoff to optional notes kills STP. | Dana Mercer / FDE |
| DEC-02 | Week 1 | Require verbatim `evidence_span` per extracted field | Coordinators refused opaque scores during shadowing; source quotes cut review time by ~40%. | Elena Cho / FDE |
| DEC-03 | Week 2 | Dual-mode extractor (`mock` + local `openai_compatible` Ollama) | Keeps PII off external clouds and makes CI 100% deterministic. | Rajiv Nair / FDE |
| DEC-04 | Week 2 | Route `claimed_amount > $15,000` or bodily-injury claims to `human_review` regardless of LLM confidence | Business risk policy from Northwind Mutual Claims Governance. | Dana Mercer |

## Key Risks & Mitigations
| Risk | Severity | Mitigation |
|---|---|---|
| Conflicting dollar amounts on repair invoices (deductible vs. total) | High | Validator detects multiple monetary candidates and lowers `claimed_amount` confidence below `0.90`, forcing human review. |
| Local Ollama timeout during storm volume spike | Medium | Bounded request timeout + automatic fallback to `human_review` with `EXTRACTION_UNAVAILABLE` reason code (fail-safe, never drop claims). |
| Silent drift in document formats from regional body shops | Medium | Weekly golden-set expansion from resolved `human_review` tickets. |
