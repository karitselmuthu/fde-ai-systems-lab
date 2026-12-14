# 01 — Discovery Workshop Notes: Saint Clare Health

**Date:** Week 1, Day 2  
**Participants:** Dr. Miriam Cho (CNIO), Carlos Mendez (Health Info Gov), Priya Nair (Compliance), Charge Nurse & Billing Leads, FDE Lead

## Key Findings from Live Staff Shadowing
1. **Access boundaries must be enforced before generation:** Front-desk staff (`all_staff`) should read HIPAA breach reporting (`SCH-POL-001`) and downtime escalation (`SCH-POL-004`), billing staff (`billing`) need prior-auth rules (`SCH-POL-003`), clinicians (`clinical`) need medication reconciliation (`SCH-POL-002`), and **only** `compliance_officer` may access sentinel-event peer review (`SCH-POL-005`).
2. **"No answer" is vastly safer than a plausible guess:** Clinicians and compliance officers explicitly preferred a crisp refusal (`REFUSED_NO_EVIDENCE` / `REFUSED_ACCESS_DENIED`) over ungrounded synthesis.
3. **Clinical advice & PHI queries must be blocked up front:** Nurses occasionally type patient-specific questions ("What antibiotic dosage for patient X?"). The copilot must refuse (`REFUSED_OUT_OF_SCOPE`) and direct them to clinical decision support / attending physician.
4. **Citations must show exact policy ID, section, and verbatim quote:** Staff validate answers by glancing at the cited clause.

## Discovery Decisions
- Agreed on a 5-role ACL matrix (`nurse`, `physician`, `compliance_officer`, `billing_specialist`, `front_desk`) resolved via `shared/mock_customer/identity/`.
- Agreed on four explicit refusal states (`refused_access_denied`, `refused_out_of_scope`, `refused_no_evidence`, `refused_runtime_error`).
- Agreed to block prompt-injection attempts in code before retrieval and generation.
