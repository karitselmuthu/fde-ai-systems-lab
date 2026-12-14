from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "configs" / "pipeline.yaml"


class ClientConfig(BaseModel):
    tenant_id: str = "northwind-mutual"
    name: str = "Northwind Mutual"


class RuntimeConfig(BaseModel):
    provider: str = "mock"
    base_url: str = "http://localhost:11434/v1"
    model: str = "llama3.2"
    api_key: str = ""
    timeout_seconds: float = 15.0
    max_tokens: int = 800


class RoutingConfig(BaseModel):
    tier1_min_confidence: float = 0.90
    tier2_min_confidence: float = 0.75
    high_value_threshold_usd: float = 15000.0
    require_review_on_bodily_injury: bool = True


class AcceptanceTargets(BaseModel):
    auto_accepted_tier1_accuracy: float = 0.98
    overall_tier1_accuracy: float = 0.93
    overall_tier2_accuracy: float = 0.88
    uncertain_case_recall: float = 0.95
    min_stp_rate: float = 0.50


class PipelineConfig(BaseModel):
    client: ClientConfig = Field(default_factory=ClientConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)
    acceptance_targets: AcceptanceTargets = Field(default_factory=AcceptanceTargets)


def _coerce_scalar(raw: str) -> Any:
    val = raw.strip()
    if val.lower() == "true":
        return True
    if val.lower() == "false":
        return False
    try:
        if "." in val:
            return float(val)
        return int(val)
    except ValueError:
        return val.strip("\"'")


def _parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parse two-level YAML key/value mappings without requiring PyYAML."""
    root: dict[str, Any] = {}
    current_section: dict[str, Any] | None = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        key, _, rest = line.strip().partition(":")
        if indent == 0:
            if rest.strip():
                root[key] = _coerce_scalar(rest)
                current_section = None
            else:
                section: dict[str, Any] = {}
                root[key] = section
                current_section = section
        elif current_section is not None:
            current_section[key] = _coerce_scalar(rest)
    return root


def load_pipeline_config(config_path: Path | None = None) -> PipelineConfig:
    """Load pipeline.yaml and apply runtime environment variable overrides."""
    path = config_path or DEFAULT_CONFIG_PATH
    data: dict[str, Any] = {}
    if path.exists():
        raw_text = path.read_text(encoding="utf-8")
        try:
            import yaml  # type: ignore

            data = yaml.safe_load(raw_text) or {}
        except ImportError:
            data = _parse_simple_yaml(raw_text)

    cfg = PipelineConfig.model_validate(data)
    if env_provider := os.getenv("LLM_PROVIDER"):
        cfg.runtime.provider = env_provider
    if env_base_url := os.getenv("LLM_BASE_URL"):
        cfg.runtime.base_url = env_base_url
    if env_model := os.getenv("LLM_MODEL"):
        cfg.runtime.model = env_model
    if env_api_key := os.getenv("LLM_API_KEY"):
        cfg.runtime.api_key = env_api_key
    if (env_max_tokens := os.getenv("LLM_MAX_TOKENS")) and env_max_tokens.isdigit():
        cfg.runtime.max_tokens = max(1, int(env_max_tokens))
    return cfg
