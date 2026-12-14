# 04 — Scope & Statement of Work (Phase 1)

## In-Scope Deliverables
1. **Access Control & Privacy Agreement:** Signed 5-role ACL matrix (`01`, `05`) and zero-PHI boundary.
2. **Knowledge Copilot Service (`src/`, `configs/`):**
   - Local-first FastAPI service (`/` Workbench Web UI + `/docs` Swagger + `/v1/copilot/query`) supporting `mock` and `openai_compatible` (Ollama) runtimes.
   - Pre-retrieval tenant + ACL filtering (`HybridPolicyRetriever`), prompt-injection and clinical-scope guardrails (`guardrails.py`), and verified citation synthesis (`generator.py`).
3. **Synthetic Policy Corpus & Golden Set:** 5 Saint Clare Health policies + 1 cross-tenant control policy (`shared/data/synthetic/policies/`) and 10 labeled evaluation cases (`shared/data/golden-sets/saint-clare-copilot-golden.json`).
4. **Evaluation Harness (`eval/evaluate.py`):** Automated measurement of answer accuracy, citation grounding, ACL enforcement, and refusal recall.

## Out of Scope
- Live EHR patient chart integration or clinical decision support / prescribing
- Automated policy authoring or editing without Compliance approval
- External cloud LLM API transmission of hospital policy or staff query data

## Acceptance Gate
Phase 1 concludes when `eval/evaluate.py` passes all targets in `06-success-metrics-and-acceptance.md` and security/failover suites pass with `0` ACL leaks.
