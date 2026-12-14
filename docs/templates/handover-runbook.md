# Template: Handover Runbook (`11-handover-runbook.md`)

> **Worked Example (Project 01 — Northwind Mutual):** [11-handover-runbook.md](../../projects/01-document-intelligence/engagement/11-handover-runbook.md)

## Service Ownership & Runtime
- **Service & Port:** `<service-name>` (`compose.yaml`, port `<8001..8004>`)
- **Interfaces:** Web UI (`/`), Swagger UI (`/docs`), Health (`GET /health`)
- **Config:** `projects/<project>/configs/`

## Day-2 Operations Checklist
1. **Tuning Thresholds:** Edit `configs/` and pass `eval/evaluate.py` + `tests/acceptance/` before restarting.
2. **Expanding Golden Sets:** Promote resolved `human_review` corrections weekly into `shared/data/golden-sets/`.
3. **Incident — LLM Runtime Unreachable:** Confirm fail-safe queueing (`human_review`), inspect Ollama health (`docker compose logs ollama`), and replay queued items.
4. **Incident — Accuracy Regression:** Compare failing fields in `eval/evaluate.py` and raise confidence floors temporarily while investigating drift.
