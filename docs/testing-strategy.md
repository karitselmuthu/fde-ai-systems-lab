# Testing Strategy

This lab uses a **two-tier local testing workflow** ([docs/local-setup.md](local-setup.md)) backed by a five-tier test pyramid:

- **Tier 1 (Fast Deterministic Loop):** Runs offline in `LLM_PROVIDER=mock` mode with zero Docker or GPU dependencies (`make lint`, `make test`, `unittest`, and `eval/evaluate.py`).
- **Tier 2 (Live Local LLM, Web UI & Containers):** Runs against local `Ollama` (`LLM_PROVIDER=openai_compatible`), the Project 01 Web UI (`http://localhost:8001/`), Project 02 Web UI (`http://localhost:8002/`), Swagger UI (`/docs`), and `Postgres + pgvector` via `docker compose --profile local-llm up -d` prior to customer demos and UAT.

## Test Tiers & Locations

| Tier | Directory / Marker | Scope | Default Runtime |
|---|---|---|---|
| **Unit** | `tests/unit/` (`@pytest.mark.unit`) | Schemas, deterministic validators, routing rules, PII redaction | `LLM_PROVIDER=mock` |
| **Integration** | `tests/integration/` (`@pytest.mark.integration`) | Synthetic portal loader -> pipeline -> human approval queue -> audit log | `LLM_PROVIDER=mock` |
| **Security** | `tests/security/` (`@pytest.mark.security`) | Tenant isolation (`PermissionError` on cross-tenant access), tenant-scoped queries, PII masking | `LLM_PROVIDER=mock` |
| **Failover** | `tests/failover/` (`@pytest.mark.failover`) | Local LLM timeouts, unreachable endpoints, malformed JSON fallback to `human_review` | `LLM_PROVIDER=mock` |
| **Acceptance** | `tests/acceptance/` (`@pytest.mark.acceptance`) | Golden-set accuracy, uncertain-case recall, and STP targets per engagement | `LLM_PROVIDER=mock` |

Project-specific tests also live inside each project under `projects/<project>/tests/` and are included in `pyproject.toml` `testpaths`.

## Running Tests

With `uv` dependencies installed (`make setup`):

```bash
make test              # All suites (root tests/ + projects/*/tests)
make test-unit
make test-integration
make test-security
make test-failover
make test-acceptance
```

Without external packages installed (pure Python stdlib + Pydantic):

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 -m unittest discover -s projects/01-document-intelligence/tests -p "test_*.py" -v
python3 -m unittest discover -s projects/02-knowledge-copilot/tests -p "test_*.py" -v
```

## Release Gate Rules

1. **Zero silent claim drops:** Any runtime extraction failure must route to `human_review` (`failover` tier).
2. **Strict tenant boundary:** Cross-tenant reads or resolutions must raise `PermissionError` / HTTP `403` (`security` tier).
3. **Golden-set threshold enforcement:** Changes to prompts, thresholds, or validators must pass `acceptance` targets before merging.
4. **DevSecOps AST & CWPP gates:** All changes must pass SAST (`Ruff S`, `Bandit`, `Semgrep`), SCA (`pip-audit`, `Trivy`), Container Security (`Hadolint`, `Trivy`), and CWPP posture checks ([docs/security-and-devsecops.md](security-and-devsecops.md)).

