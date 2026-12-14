# Success Metrics

FDE engagements succeed when technical evaluation metrics map directly to operational trust, safety, and unit economics.

## Metric Design Principles

1. **Tier Accuracy by Business Consequence:**
   - Never use a single blended accuracy number across critical and optional fields.
   - Example from [Project 01 Acceptance Criteria](../../projects/01-document-intelligence/engagement/06-success-metrics-and-acceptance.md):
     - Auto-accepted Tier 1 accuracy: `>= 98.0%`
     - Overall Tier 1 accuracy: `>= 93.0%`
     - Overall Tier 2 accuracy: `>= 88.0%`
2. **Pair Automation Rate (STP) with Safety Catch Rate (Uncertain-Case Recall):**
   - Straight-through processing (`stp_rate >= 50%`) is only valid if **uncertain-case recall** (`>= 95%`) catches defective, ambiguous, high-value (`>$15,000`), or bodily-injury cases before auto-acceptance.
3. **Measure Latency & Failover Separately from Accuracy:**
   - Track P95 latency (`< 2.5s` local LLM, `< 100ms` mock CI) and verify `100%` fail-safe routing to `human_review` when the LLM runtime is unreachable or returns malformed JSON.
4. **Automate Every Gate in `eval/` and `tests/`:**
   - Encode agreed targets in `configs/pipeline.yaml` and enforce them via `eval/evaluate.py` and `tests/acceptance/`.
