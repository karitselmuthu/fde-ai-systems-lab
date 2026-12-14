# 11 — Handover Runbook: Knowledge Copilot (RAG)

## Service Ownership & Runtime
- **Service:** `knowledge-copilot` (`compose.yaml`, port `8002`)
- **Interfaces:** Web UI (`/`), Swagger UI (`/docs`), Health (`GET /health`)
- **Config:** `projects/02-knowledge-copilot/configs/copilot.yaml`

## Day-2 Operations Checklist
1. **Updating Policies & ACLs:** Add or update policy JSON files in `shared/data/synthetic/policies/` with explicit `tenant_id` and `acl_groups`, then run `eval/evaluate.py` before restarting.
2. **Tuning Retrieval & Refusal Sensitivity:** Adjust `retrieval.min_retrieval_score` (`0.25` default) in `configs/copilot.yaml` and re-run `eval/evaluate.py` to verify `refusal_recall >= 0.95`.
3. **Incident — Local Ollama Down:** Copilot automatically fails closed with `refused_runtime_error`; verify `LLM_BASE_URL` / Ollama container logs (`docker compose logs ollama`).
4. **Security Audit:** Review `GET /v1/audit-events?tenant_id=saint-clare-health` for `REFUSED_ACCESS_DENIED` spikes or prompt-injection attempts.
