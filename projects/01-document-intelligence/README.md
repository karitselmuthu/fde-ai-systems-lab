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
| Orchestration & API | [src/pipeline.py](src/pipeline.py), [src/app.py](src/app.py) | Correlation IDs, PII-redacted audit events, fail-safe `human_review` on runtime errors, FastAPI endpoints |
| Evaluation | [eval/evaluate.py](eval/evaluate.py) | Scores accuracy and uncertain-case recall against `shared/data/golden-sets/northwind-claims-golden.json` |

## Agreed Field-Accuracy & Routing Targets

- **Tier 1 Critical (`policy_number`, `claimant_name`, `incident_date`, `loss_type`, `claimed_amount`)**: `>= 0.90` confidence floor, `>= 98%` auto-accepted accuracy, `>= 93%` overall accuracy.
- **Tier 2 Standard (`vehicle_or_property_id`, `location`, `repair_vendor`, `summary`)**: `>= 0.75` confidence floor, `>= 88%` overall accuracy.
- **Uncertain-Case Recall**: `>= 95%` catch rate on missing, low-confidence, rule-flagged, `>$15,000`, or bodily-injury claims.

## Engagement Artifacts

See `engagement/` for the complete FDE delivery record ([00-client-brief.md](engagement/00-client-brief.md) through [12-retrospective-and-product-feedback.md](engagement/12-retrospective-and-product-feedback.md)) and [evidence/baseline-eval-report.json](evidence/baseline-eval-report.json).

## Running Locally

```bash
# Run deterministic demo across Northwind Mutual synthetic claims
python3 projects/01-document-intelligence/demo/run_demo.py

# Run golden-set evaluation against agreed field-accuracy targets
python3 projects/01-document-intelligence/eval/evaluate.py

# Run Project 01 tests
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v
```
