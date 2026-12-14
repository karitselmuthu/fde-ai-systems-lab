.PHONY: help setup lint typecheck security test test-unit test-integration test-security test-failover test-acceptance up down logs clean

PYTHON ?= uv run python
PYTEST ?= uv run pytest
RUFF ?= uv run ruff

help:
	@echo "FDE AI Systems Lab targets:"
	@echo "  make setup            Install Python dependencies via uv"
	@echo "  make lint             Run ruff lint and format checks"
	@echo "  make security         Run SAST (bandit) and SCA (pip-audit) scans"
	@echo "  make test             Run all test suites (mock LLM mode)"
	@echo "  make test-unit        Run unit tests"
	@echo "  make test-integration Run integration tests"
	@echo "  make test-security    Run security and tenant-isolation tests"
	@echo "  make test-failover    Run failover and degraded-mode tests"
	@echo "  make test-acceptance  Run end-to-end acceptance tests"
	@echo "  make up               Start local Docker Compose stack"
	@echo "  make down             Stop local Docker Compose stack"
	@echo "  make logs             Tail Docker Compose logs"

setup:
	uv sync --all-extras

lint:
	$(RUFF) check .
	$(RUFF) format --check .

typecheck:
	uv run mypy shared projects

security:
	uv run bandit -c pyproject.toml -r shared projects -ll -ii
	uv run pip-audit --skip-editable

test:
	LLM_PROVIDER=mock $(PYTEST) -q

test-unit:
	LLM_PROVIDER=mock $(PYTEST) tests/unit -q

test-integration:
	LLM_PROVIDER=mock $(PYTEST) tests/integration -q

test-security:
	LLM_PROVIDER=mock $(PYTEST) tests/security -q

test-failover:
	LLM_PROVIDER=mock $(PYTEST) tests/failover -q

test-acceptance:
	LLM_PROVIDER=mock $(PYTEST) tests/acceptance -q

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache .mypy_cache
