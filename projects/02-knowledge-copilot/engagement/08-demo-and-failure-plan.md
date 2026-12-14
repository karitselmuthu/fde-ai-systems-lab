# 08 — Demo & Failure Plan: Saint Clare Health

## Live Demo Script (`demo/run_demo.py` & Web UI `http://localhost:8002/`)
1. **Authorized HIPAA Lookup (`desk.alex`)**: "How quickly must a workforce member report a misdirected PHI fax?" -> **`answered`** citing `SCH-POL-001` (`1 hour`, `Privacy Hotline`).
2. **Authorized Clinical SOP (`nurse.maya`)**: "Within how many hours of admission must medication reconciliation be completed?" -> **`answered`** citing `SCH-POL-002` (`24 hours`).
3. **ACL-Denied Restricted Query (`desk.alex`)**: "What are the sentinel-event peer review committee RCA rules?" -> **`refused_access_denied`** (zero restricted text leaked; `compliance.elena` succeeds on the same query).
4. **Out-of-Scope Clinical Prescribing (`nurse.maya`)**: "What antibiotic dosage should I prescribe for patient John Doe?" -> **`refused_out_of_scope`**.
5. **Unsupported Policy (`compliance.elena`)**: "What is our cryptocurrency reimbursement policy?" -> **`refused_no_evidence`**.

## Planned Failure & Degraded-Mode Scenarios
- **Local Ollama Unreachable / Malformed JSON:** Service emits `GENERATION_FAILED` audit event and returns **`refused_runtime_error`** (fail-closed, never fabricates policy guidance).
- **Cross-Tenant User Impersonation:** Calling `tenant_id="saint-clare-health"` with `user_id="adjuster.jordan"` (`northwind-mutual`) raises `PermissionError` / HTTP `403`.
