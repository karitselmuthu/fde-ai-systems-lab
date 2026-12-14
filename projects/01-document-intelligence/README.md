# 01 — Document Intelligence Pipeline (Northwind Mutual)

**Status:** Active (Implemented & Verified in Mock Mode)  
**Simulated Client:** Northwind Mutual (Regional Auto & Property Mutual Carrier)  
**FDE Focus:** Map claims intake work, agree field-level accuracy goals, and define uncertain-case human review routing.

## Pipeline & Uncertain-Case Routing

![Northwind Mutual Claims Triage Flowchart](../../docs/diagrams/01-document-intelligence.svg)

*Interactive version: [01-document-intelligence.html](../../docs/diagrams/01-document-intelligence.html)*

## Problem Statement

Northwind Mutual receives ~1,400 claims packets per week across email attachments, broker portals, and scanned PDFs (First Notice of Loss forms, repair estimates, police reports, and property loss invoices). Claims intake coordinators spend ~11.4 minutes per packet manually re-keying fields into `ClaimCore`, causing backlogs and rework on critical fields.

## Component Breakdown

| Stage | Module | Responsibility |
|---|---|---|
| Config | [src/config.py](src/config.py), [configs/pipeline.yaml](configs/pipeline.yaml) | Confidence floors (`tier1 >= 0.90`, `tier2 >= 0.75`), `$15,000` high-value cap, runtime provider (`mock` / `openai_compatible`) |
| Extraction | [src/extractor.py](src/extractor.py) | Typed `ClaimExtraction` with per-field confidence and verbatim `evidence_span` quotes |
| Validation | [src/validator.py](src/validator.py) | Policy regex (`NM-AU/HO/CA-XXXXXX`), non-future ISO dates, amount bounds, conflicting dollar totals, unreadable payload detection |
| Routing | [src/router.py](src/router.py) | Routes packets to `auto_accept`, `human_review` (with explicit reason codes), or `reject` |
| Orchestration & API | [src/pipeline.py](src/pipeline.py), [src/app.py](src/app.py), [src/static/index.html](src/static/index.html) | Correlation IDs, PII-redacted audit events, fail-safe `human_review`, FastAPI endpoints, and Claims Intake & Review Web UI (`/`) |
| Evaluation | [eval/evaluate.py](eval/evaluate.py) | Scores accuracy and uncertain-case recall against `shared/data/golden-sets/northwind-claims-golden.json` |

## Agreed Field-Accuracy & Routing Targets

- **Tier 1 Critical (`policy_number`, `claimant_name`, `incident_date`, `loss_type`, `claimed_amount`)**: `>= 0.90` confidence floor, `>= 98%` auto-accepted accuracy, `>= 93%` overall accuracy.
- **Tier 2 Standard (`vehicle_or_property_id`, `location`, `repair_vendor`, `summary`)**: `>= 0.75` confidence floor, `>= 88%` overall accuracy.
- **Uncertain-Case Recall**: `>= 95%` catch rate on missing, low-confidence, rule-flagged, `>$15,000`, or bodily-injury claims.

## Engagement Artifacts

See `engagement/` for the complete FDE delivery record ([00-client-brief.md](engagement/00-client-brief.md) through [12-retrospective-and-product-feedback.md](engagement/12-retrospective-and-product-feedback.md)) and [evidence/baseline-eval-report.json](evidence/baseline-eval-report.json).

## Running & Testing Locally

See [docs/local-setup.md](../../docs/local-setup.md) for the full Two-Tier Local Testing Workflow and [docs/testing-strategy.md](../../docs/testing-strategy.md) for the five-tier test pyramid.

### Tier 1 — Deterministic Mode (`LLM_PROVIDER=mock`)

```bash
# Run deterministic demo across Northwind Mutual synthetic claims
python3 projects/01-document-intelligence/demo/run_demo.py

# Run golden-set evaluation against agreed field-accuracy targets
python3 projects/01-document-intelligence/eval/evaluate.py

# Run Project 01 tests
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v
```

### Tier 2 — Web UI, FastAPI Service & `curl` Walkthrough

Start the service (either in deterministic `mock` mode or pointed at local Ollama), then open:
- **Web UI Workbench (`http://localhost:8001/`)**: Pick or edit claims (`GET /v1/claims/samples`), click **Process All 6 Samples**, inspect Tier 1/Tier 2 field confidences, click any field row to highlight its verbatim `evidence_span` in the source text, approve/correct items in **Human Review Queue**, and verify PII redaction in **Audit Events**.
- **Swagger UI / ReDoc**: `http://localhost:8001/docs` and `http://localhost:8001/redoc`

```bash
# Mock mode
LLM_PROVIDER=mock uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001

# Or live local Ollama (requires `ollama serve` + `ollama pull llama3.2`)
LLM_PROVIDER=openai_compatible LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=llama3.2 \
  uv run uvicorn src.app:app --app-dir projects/01-document-intelligence --reload --port 8001
```

Test the HTTP endpoints end-to-end:

1. **Check service health and active thresholds:**

```bash
curl -s http://localhost:8001/health | python3 -m json.tool
```

2. **Submit a clean claim (`auto_accept`):**

```bash
curl -s -X POST http://localhost:8001/v1/claims/extract \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "API-1001",
    "tenant_id": "northwind-mutual",
    "document_type": "fnol",
    "raw_text": "Policy Number: NM-AU-482910\nClaimant Name: Jordan Alvarez\nIncident Date: 2026-11-28\nLoss Type: auto_collision\nClaimed Amount: $2,450.00\nLocation: Columbus, OH"
  }' | python3 -m json.tool
```

3. **Submit a high-value / uncertain claim (`human_review`):**

```bash
curl -s -X POST http://localhost:8001/v1/claims/extract \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "API-1002",
    "tenant_id": "northwind-mutual",
    "document_type": "fnol",
    "raw_text": "Policy Number: NM-HO-339104\nClaimant Name: Marcus Holloway\nIncident Date: 2026-11-30\nLoss Type: property_hail\nClaimed Amount: $24,500.00\nLocation: Des Moines, IA"
  }' | python3 -m json.tool
```

4. **List pending human reviews and resolve a review item (`<review_id>` from step 3):**

```bash
curl -s "http://localhost:8001/v1/reviews?tenant_id=northwind-mutual&status=pending" | python3 -m json.tool

curl -s -X POST "http://localhost:8001/v1/reviews/<review_id>/resolve" \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "northwind-mutual",
    "reviewer": "elena.cho",
    "status": "approved",
    "notes": "Verified roof tear-off estimate."
  }' | python3 -m json.tool
```

5. **Inspect PII-redacted audit events:**

```bash
curl -s "http://localhost:8001/v1/audit-events?tenant_id=northwind-mutual" | python3 -m json.tool
```
