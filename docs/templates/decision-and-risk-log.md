# Template: Decisions, Risks & Change Log (`07-decisions-risks-and-change-log.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [07-decisions-risks-and-change-log.md](../../projects/01-document-intelligence/engagement/07-decisions-risks-and-change-log.md)

## Architecture & Product Decisions
| ID | Date | Decision | Rationale | Owner |
|---|---|---|---|---|
| DEC-01 | `<Week X>` | `<Decision summary>` | `<Operational or technical reason>` | `<Owner>` |

## Key Risks & Mitigations
| Risk | Severity | Mitigation |
|---|---|---|
| `<Ambiguity or format drift>` | High | `<Validator rule + confidence floor forcing human_review>` |
| `<Local LLM timeout during peak load>` | Medium | `<Bounded timeout + fail-safe human_review queue fallback>` |
