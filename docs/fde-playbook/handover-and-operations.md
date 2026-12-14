# Handover and Operations

An FDE pilot is only complete when the customer's operations and platform teams can tune thresholds, expand golden sets, and respond to incidents without FDE intervention.

## Day-2 Handover Package

1. **Runnable Service & Config Boundaries (`handover-runbook.md`):**
   - Document service ports (`8001`–`8004`), health endpoints (`GET /health`), and externalized policy config (`configs/pipeline.yaml`).
   - Document exact commands to switch runtimes (`LLM_PROVIDER=mock` vs `openai_compatible` local Ollama).
2. **Threshold Tuning & Golden-Set Feedback Loop:**
   - Require every threshold edit (`tier1_min_confidence`, `high_value_threshold_usd`) to pass `eval/evaluate.py` and `tests/acceptance/` before deployment.
   - Establish a weekly cadence to promote resolved `human_review` corrections into `shared/data/golden-sets/`.
3. **Incident Playbooks:**
   - *LLM Runtime Down:* Confirm fail-safe `human_review` queueing (`EXTRACTION_FAILED`), inspect Ollama container/endpoint health, and replay queued items once restored.
   - *Accuracy Drift:* Raise confidence thresholds in `configs/pipeline.yaml` to widen human review coverage while diagnosing new document formats.
4. **Product Feedback Loop (`retrospective-and-product-feedback.md`):**
   - Capture reusable platform gaps (e.g., table extraction, one-click golden-set promotion, cross-project handoff contracts) for the core product engineering roadmap.
