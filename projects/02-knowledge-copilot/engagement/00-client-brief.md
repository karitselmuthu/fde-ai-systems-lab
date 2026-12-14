# 00 — Client Brief: Saint Clare Health

## Account Snapshot
- **Client:** Saint Clare Health (3-hospital nonprofit regional health network & 18 outpatient clinics)
- **Business Unit:** Clinical Operations, Patient Access, Revenue Cycle, and Risk Compliance
- **Engagement Window:** 6-week Phase 1 Pilot (local-first sandbox -> UAT shadow mode)
- **Primary Sponsor:** Chief Nursing Informatics Officer (Dr. Miriam Cho)
- **Technical & Privacy Leads:** Director of Health Information Governance (Carlos Mendez), Security & Compliance Lead (Priya Nair)

## Business Problem
Frontline nurses, physicians, billing specialists, and patient-access staff search across 400+ policy PDFs and SOP binders during live shifts for HIPAA breach timelines, medication reconciliation rules, prior authorization lead times, and EHR downtime procedures.

Current pain points:
- **Search latency during care/intake:** Staff spend ~6–9 minutes hunting through shared intranet folders or calling on-call supervisors for basic policy rules.
- **Role-based sensitivity risk:** Peer-review and sentinel-event committee charters (`compliance_only`) sit near general staff SOPs—naive enterprise search risks leaking privileged legal/compliance documents to unauthorized staff.
- **Hallucination & clinical liability:** A generic chatbot guessing an antibiotic dosage or inventing a prior-auth lead time creates immediate clinical and regulatory risk.

## Phase 1 Objective
Deploy a **tenant- and ACL-enforced Knowledge Copilot (RAG)** that answers staff policy questions **only** from permitted Saint Clare Health documents, cites verbatim section quotes, and explicitly refuses out-of-scope clinical advice, unauthorized ACL queries, or unsupported questions.

## Non-Goals (Out of Scope for Phase 1)
- Patient-specific clinical diagnosis, prescribing, or live EHR chart lookup
- Unredacted PHI ingestion into vector stores or telemetry
- External cloud LLM hosting of Saint Clare Health internal policies
