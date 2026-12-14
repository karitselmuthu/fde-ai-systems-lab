# 11 — Handover Runbook: Document Intelligence Pipeline

## Service Ownership & Runtime
- **Service:** `doc-intel` (Port `8001` in `compose.yaml`)
- **Config:** `projects/01-document-intelligence/configs/pipeline.yaml`
- **Health Check:** `GET /health` returns runtime provider (`mock` or `openai_compatible`), model name, and configured thresholds.

## Day-2 Operations Checklist
1. **Adjusting Confidence Thresholds:** Edit `routing.tier1_min_confidence` or `routing.high_value_threshold_usd` in `configs/pipeline.yaml` and re-run `eval/evaluate.py` before restarting service.
2. **Adding New Edge Cases to Golden Set:** Export resolved `human_review` corrections weekly into `shared/data/golden-sets/northwind-claims-golden.json` and run `eval/evaluate.py`.
3. **Incident Response — LLM Runtime Down:** Pipeline automatically fails safe into `human_review` (`EXTRACTION_FAILED`). Verify `LLM_BASE_URL` / Ollama container health (`docker compose logs ollama`).
4. **Incident Response — Accuracy Regression:** Compare failing fields in `eval/evaluate.py` output; raise `tier1_min_confidence` temporarily to increase human review coverage while investigating prompt/schema drift.
