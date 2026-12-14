# Testing Strategy

`fde-ai-systems-lab` splits verification across five test suites under `tests/` so fast local checks run offline in deterministic mock mode (`LLM_PROVIDER=mock`), while live local LLM (Ollama) and containerized runs remain opt-in.

## Suite Split

| Suite | Directory | Pytest Marker | Purpose |
|---|---|---|---|
| **Unit** | `tests/unit/` | `unit` | Pydantic contracts, correlation IDs, config loading, deterministic validation rules, routing thresholds |
| **Integration** | `tests/integration/` | `integration` | End-to-end portal -> pipeline -> human approval queue -> audit log flows and FastAPI `TestClient` routes |
| **Security** | `tests/security/` | `security` | Cross-tenant isolation (`PermissionError`), tenant-scoped loaders, recursive PII redaction, prompt-injection resilience |
| **Failover** | `tests/failover/` | `failover` | LLM timeouts, unreachable local Ollama endpoints, malformed JSON fallback to `human_review`, invalid provider handling |
| **Acceptance** | `tests/acceptance/` | `acceptance` | Golden-set accuracy, uncertain-case recall, STP rate, and evidence-span gates per client engagement |

## Running Tests Locally

### Standard Python (No external install required for core suites)
```bash
# Run all five suites
python3 -m unittest discover -s tests -p "test_*.py" -v

# Run individual suites
python3 -m unittest discover -s tests/unit -p "test_*.py" -v
python3 -m unittest discover -s tests/integration -p "test_*.py" -v
python3 -m unittest discover -s tests/security -p "test_*.py" -v
python3 -m unittest discover -s tests/failover -p "test_*.py" -v
python3 -m unittest discover -s tests/acceptance -p "test_*.py" -v
```

### Pytest / `uv` Workflow (Includes FastAPI `TestClient` checks)
```bash
make test
make test-unit
make test-integration
make test-security
make test-failover
make test-acceptance
```
