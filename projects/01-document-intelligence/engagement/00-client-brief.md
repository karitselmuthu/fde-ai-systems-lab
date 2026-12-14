# 00 — Client Brief: Northwind Mutual

## Account Snapshot
- **Client:** Northwind Mutual Insurance Company (Midwest regional auto & homeowners mutual, ~320k active policies)
- **Business Unit:** Personal Lines & Commercial Auto Claims Operations
- **Engagement Window:** 6-week Phase 1 Pilot (local-first sandbox -> UAT shadow mode)
- **Primary Sponsor:** VP of Claims Operations (Dana Mercer)
- **Technical Lead:** Director of Enterprise Integration (Rajiv Nair)

## Business Problem
Claims intake coordinators manually triage and key ~1,400 incoming claim packets/week from four channels:
1. Direct policyholder FNOL emails & uploaded PDFs
2. Body-shop and contractor repair estimates
3. Police / incident reports (often multi-page scans)
4. Supplemental invoices and receipts

Current pain points:
- **Median intake cycle time:** 11.4 minutes per packet (2.8 FTEs dedicated solely to data entry).
- **Re-keying defect rate:** ~6.2% of claims have at least one critical field error (`policy_number`, `incident_date`, or `claimed_amount`) caught later by adjusters.
- **Peak storm backlog:** Hail/wind events spike volume 4x, delaying first customer contact beyond the 24-hour SLA.

## Phase 1 Objective
Deploy a **Document Intelligence Pipeline** that extracts structured claim fields with per-field confidence and evidence spans, automatically passes high-confidence routine claims, and routes uncertain or high-risk cases to a structured human review queue—without lowering data accuracy or losing auditability.

## Non-Goals (Out of Scope for Phase 1)
- Automated claim payout or coverage determination (handled in later workflow phases)
- Direct write-back to legacy mainframe without shadow-mode sign-off
- External cloud LLM hosting of unredacted policyholder PII
