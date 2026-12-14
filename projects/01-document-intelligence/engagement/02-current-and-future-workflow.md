# 02 — Current & Future Claims Intake Workflow

## Current-State Workflow (Manual Intake)
1. Claim packet lands in shared inbox or broker document portal (`document_portal`).
2. Intake coordinator opens PDF/email, visually scans for policy number, claimant, date of loss, and claimed total.
3. Coordinator looks up policy in `ClaimCore`, manually types fields into intake screen, and flags missing info via email.
4. If ambiguous (multiple totals, unreadable scan, missing policy ID), packet sits in a generic "Hold" folder with no structured reason code.
5. **Bottleneck:** ~11.4 min/packet; 100% manual touch; no audit trail of extraction errors vs. source ambiguity.

## Future-State Workflow (Document Intelligence + Uncertain-Case Review)
1. **Intake Trigger:** Document arrives via `document_portal` with `tenant_id=northwind-mutual` and a `correlation_id`.
2. **Extraction & Grounding:** Pipeline extracts `ClaimExtraction` JSON with per-field confidence (`0.0–1.0`) and verbatim `evidence_span` quotes.
3. **Deterministic Validation:** Validator checks format (`NM-[A-Z]{2}-\d{6}` or `NM-\d{4}-\d{4}`), date bounds (`incident_date <= today`), amount sanity (`> 0`), and cross-field rules (e.g., injury keywords require review).
4. **Routing Gate:**
   - **Auto-Accept (`auto_accept`)**: All Tier 1 fields present, confidence >= `0.90` (Tier 1) and >= `0.75` (Tier 2), zero blocking validation errors, `claimed_amount <= $15,000`, no injury/fraud flags.
   - **Uncertain-Case Review (`human_review`)**: Any Tier 1 field `< 0.90`, missing critical field, conflicting totals, validation warning, `claimed_amount > $15,000`, or bodily-injury indicator. Enqueued to `approvals` with structured `review_reasons`.
   - **Reject (`reject`)**: Unreadable/corrupted payload, unsupported document type, or severe validation failure (e.g., negative/impossible claim data with zero recoverable fields).
5. **Feedback Loop:** Reviewer corrections in `approvals` emit audit events and feed weekly additions to `shared/data/golden-sets/`.
