from __future__ import annotations

import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

try:
    import pytest

    pytestmark = pytest.mark.failover
except ImportError:
    pass

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_01_ROOT = REPO_ROOT / "projects" / "01-document-intelligence"
for path in (str(REPO_ROOT), str(PROJECT_01_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from shared.contracts.claims import ClaimDocumentInput, RoutingDecision  # noqa: E402
from src.config import RuntimeConfig  # noqa: E402
from src.extractor import OpenAICompatibleClaimExtractor, build_extractor  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestRuntimeFailover(unittest.TestCase):
    def test_unreachable_ollama_fails_safe_to_human_review(self) -> None:
        extractor = OpenAICompatibleClaimExtractor(
            RuntimeConfig(provider="openai_compatible", base_url="http://localhost:11434/v1")
        )
        pipeline = DocumentIntelligencePipeline(extractor=extractor)
        doc = ClaimDocumentInput(
            document_id="FAIL-001",
            tenant_id="northwind-mutual",
            raw_text="Policy Number: NM-AU-482910\nClaimant Name: Jordan Alvarez",
        )

        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            result = pipeline.process(doc)

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)
        self.assertIsNotNone(result.review_item_id)
        event_types = [
            e.event_type for e in pipeline.audit_log.list_events(tenant_id="northwind-mutual")
        ]
        self.assertIn("EXTRACTION_FAILED", event_types)

    def test_malformed_llm_json_fails_safe_to_human_review(self) -> None:
        extractor = OpenAICompatibleClaimExtractor(
            RuntimeConfig(provider="openai_compatible", base_url="http://localhost:11434/v1")
        )
        pipeline = DocumentIntelligencePipeline(extractor=extractor)
        doc = ClaimDocumentInput(
            document_id="FAIL-002",
            tenant_id="northwind-mutual",
            raw_text="Policy Number: NM-AU-482910\nClaimant Name: Jordan Alvarez",
        )

        bad_response = _FakeHTTPResponse(
            {"choices": [{"message": {"content": "NOT_VALID_JSON"}}]}
        )
        with patch("urllib.request.urlopen", return_value=bad_response):
            result = pipeline.process(doc)

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)
        self.assertIsNotNone(result.review_item_id)

    def test_unsupported_provider_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_extractor(RuntimeConfig(provider="unknown_provider"))


if __name__ == "__main__":
    unittest.main()
