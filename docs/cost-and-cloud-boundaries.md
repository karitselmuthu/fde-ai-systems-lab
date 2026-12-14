# Cost and Cloud Boundaries

## Default Local-First Principle

- **Zero Cloud Spend by Default:** All projects run locally via Python (`uv`), FastAPI, Docker Compose (`Postgres + pgvector`), and local `Ollama` (`LLM_PROVIDER=openai_compatible`) or deterministic `LLM_PROVIDER=mock`.
- **No Unintended External API Calls:** `LLM_PROVIDER=mock` performs zero network calls. `LLM_PROVIDER=openai_compatible` defaults to `http://localhost:11434/v1` so policyholder or customer PII never leaves the local host.
- **Opt-In Cloud Isolation:** Cloud manifests belong strictly in `deploy/cloud-optional/` (see [GCP Cloud Run opt-in guide](../deploy/cloud-optional/gcp/README.md) for Cloud SQL, IAP, and private VPC LLM hosting) and are never triggered by `Makefile`, `.github/workflows/ci.yml`, or `compose.yaml`.

## Cost & ROI Modeling (Northwind Mutual Reference)

For Project 01 (`01-document-intelligence`), the Phase 1 ROI readout ([projects/01-document-intelligence/engagement/10-roi-and-cost-readout.md](../projects/01-document-intelligence/engagement/10-roi-and-cost-readout.md)) benchmarks local compute against manual coordinator handle time:
- Baseline: `1,400` packets/week at `11.4 min`/packet (`~$580.9k/year` fully loaded labor).
- Projected Phase 1 impact (`55%` STP + `45%` evidence-assisted review): blended `~2.0 min`/packet with `$0` cloud LLM API spend.
