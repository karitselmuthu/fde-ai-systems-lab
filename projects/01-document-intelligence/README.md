# 01 — Document Intelligence Pipeline (Northwind Mutual)

**Simulated Client:** Northwind Mutual (Regional Auto & Property Mutual Carrier)  
**FDE Focus:** Map claims intake work, agree field-level accuracy goals, and define uncertain-case human review routing.

## Problem Statement

Northwind Mutual receives ~1,400 claims packets per week across email attachments, broker portals, and scanned PDFs (First Notice of Loss forms, repair estimates, police reports, and property loss invoices). Claims intake coordinators spend ~11 minutes per packet manually re-keying fields into the core claims system (`ClaimCore`), creating intake backlogs and downstream rework when policy numbers, loss dates, or claimed amounts are mistyped.

## Architecture Overview

1. **Ingestion & Normalization (`src/pipeline.py`)**: Accepts synthetic claim documents (`shared/data/synthetic/claims/`), attaches a correlation ID (`shared/telemetry/correlation.py`), and masks sensitive PII in logs.
2. **Structured Extraction (`src/extractor.py`)**: Extracts typed `ClaimExtraction` fields with per-field confidence scores and evidence spans. Supports `LLM_PROVIDER=mock` (deterministic offline CI) and `LLM_PROVIDER=openai_compatible` (local Ollama / vLLM).
3. **Deterministic Validation (`src/validator.py`)**: Enforces business rules (`NM-XXXX-YYYY` policy format, non-future incident dates, currency bounds, cross-field consistency).
4. **Uncertain-Case Router (`src/router.py`)**: Routes packets to `auto_accept`, `human_review`, or `reject` based on agreed critical-field confidence floors, missing required fields, validation flags, and claim amount thresholds (`configs/pipeline.yaml`).
5. **Review Queue & Audit (`shared/mock_customer/approvals/`, `shared/telemetry/audit_events.py`)**: Sends uncertain cases with explicit reason codes and highlighted evidence spans to the claims coordinator queue.

## Engagement Artifacts

See `engagement/` for the full FDE delivery record (`00-client-brief.md` through `12-retrospective-and-product-feedback.md`).

## Running Locally

```bash
# Run deterministic demo across Northwind Mutual synthetic claims
python3 projects/01-document-intelligence/demo/run_demo.py

# Run golden-set evaluation against agreed field-accuracy targets
python3 projects/01-document-intelligence/eval/evaluate.py

# Run Project 01 tests
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v
```
