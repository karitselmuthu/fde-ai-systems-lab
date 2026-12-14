# 01 — Discovery Workshop Notes: Northwind Mutual

**Date:** Week 1, Day 2  
**Participants:** Dana Mercer (VP Claims Ops), Elena Cho (Lead Intake Coordinator), Rajiv Nair (Enterprise Integration), FDE Lead

## Key Findings from Live Claims Shadowing
1. **Not all fields are equal:** Coordinators treat 5 fields as *critical* (`policy_number`, `claimant_name`, `incident_date`, `loss_type`, `claimed_amount`). A typo in `adjuster_notes` or `vehicle_make` is annoying; an error in `policy_number` or `claimed_amount` triggers misrouting or reserve errors.
2. **Scanned and handwritten docs drive most uncertainty:** Typed portal PDFs are clean, whereas faxed/photographed repair estimates and multi-party police reports frequently omit policy numbers or contain multiple dollar totals (subtotal vs. deductible vs. total estimate).
3. **Coordinators distrust black-box scores:** During shadowing, reviewers ignored raw "82% confidence" badges unless the UI showed *which field* was uncertain and *where in the source text* the value came from.
4. **High-value & injury claims always need eyes:** Regardless of OCR/LLM confidence, Northwind Mutual requires human sign-off on claims above `$15,000` or any claim mentioning bodily injury.

## Discovery Decisions
- Agreed to classify fields into **Tier 1 (Critical)** and **Tier 2 (Standard)** with distinct accuracy targets.
- Agreed that every extracted value must include a source snippet (`evidence_span`) and per-field confidence.
- Defined three explicit routing outcomes: `auto_accept`, `human_review`, and `reject`.
