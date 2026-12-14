# 08 — Demo & Failure Plan: Northwind Mutual

## Live Demo Script (`demo/run_demo.py`)
1. **Clean Auto FNOL (`CLM-1001`)**: Typed portal submission -> all Tier 1 fields `>= 0.93`, zero validation issues, `$2,450` claim -> **`auto_accept`**.
2. **Ambiguous Repair Estimate (`CLM-1002`)**: Contains both `$1,000` deductible and `$4,820` total + OCR noise on policy number -> **`human_review`** with `LOW_FIELD_CONFIDENCE` and `CONFLICTING_AMOUNTS`.
3. **High-Value Property Hail Claim (`CLM-1003`)**: Clean extraction (`0.96` confidence), but `$24,500` exceeds `$15,000` cap -> **`human_review`** (`HIGH_VALUE_CLAIM`).
4. **Injury & Missing Date Claim (`CLM-1004`)**: Mentions neck/back injury and omits `incident_date` -> **`human_review`** (`MISSING_CRITICAL_FIELD`, `BODILY_INJURY_FLAG`).
5. **Corrupted/Empty Payload (`CLM-1005`)**: Unreadable payload -> **`reject`** (`UNREADABLE_DOCUMENT`).

## Planned Failure & Degraded-Mode Scenarios
- **LLM Timeout / Unreachable Local Ollama**: Pipeline catches provider error, emits `EXTRACTION_FAILED` audit event, and safely routes the document to `human_review` so zero claims are lost.
- **Malformed LLM JSON Output**: Schema parser catches invalid output, retries once (in live mode), and falls back to `human_review` (`SCHEMA_PARSE_ERROR`).
- **Cross-Tenant Request Mismatch**: Request with mismatched `tenant_id` is rejected with `403` / `PermissionError` before accessing review items.
