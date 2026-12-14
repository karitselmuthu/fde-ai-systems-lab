# Program Map

`fde-ai-systems-lab` models a four-stage Forward Deployed Engineer (FDE) delivery arc against simulated enterprise clients, sharing a common contract, telemetry, synthetic corpus, and local-first runtime.

## Project Progression

| Stage | Project | Simulated Client | Primary Artifact / Deliverable | Status |
|---|---|---|---|---|
| **01** | [01-document-intelligence](../projects/01-document-intelligence/README.md) | Northwind Mutual | Claims extraction, deterministic validation, uncertain-case review queue, Web UI (`/`) | **Implemented** |
| **02** | [02-knowledge-copilot](../projects/02-knowledge-copilot/README.md) | Saint Clare Health | Tenant-ACL hybrid retrieval, inline citations, safe refusal, Web UI (`/`) | **Implemented** |
| **03** | [03-workflow-agent](../projects/03-workflow-agent/README.md) | *TBD* | Policy-guarded tool calling with human approval queue checkpoints | Planned |
| **04** | [04-ops-insights-and-ship](../projects/04-ops-insights-and-ship/README.md) | *TBD* | Telemetry aggregation, golden-set regression gates, Day-2 handover | Planned |

## Engagement-to-Engineering Mapping

Every project follows the 13-artifact FDE lifecycle defined in [docs/fde-playbook/engagement-lifecycle.md](fde-playbook/engagement-lifecycle.md) using the templates in [docs/templates/](templates/) and verified with the two-tier workflow in [docs/local-setup.md](local-setup.md).
