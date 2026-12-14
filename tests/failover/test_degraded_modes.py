from __future__ import annotations

import json
import unittest
import urllib.error
from io import BytesIO
from unittest.mock import patch

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import (  # noqa: E402
    ClaimDocumentInput,
    ClaimExtraction,
    RoutingDecision,
)
from src.config import RuntimeConfig  # noqa: E402
from src.extractor import (  # noqa: E402
    BaseClaimExtractor,
    ExtractionError,
    OpenAICompatibleClaimExtractor,
    build_extractor,
)
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402

_mark = suite_marker("failover")
if _mark is not None:
    pytestmark = _mark


class _TimeoutExtractor(BaseClaimExtractor):
    provider_name = "openai_compatible"
    model_name = "llama3.2"

    def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
        raise ExtractionError("Simulated timeout waiting for local Ollama")


class _FakeHTTPResponse:
    def __init__(self, body: bytes) -> None:
        self._buf = BytesIO(body)

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestFailoverAndDegradedModes(unittest.TestCase):
    def test_runtime_failure_routes_safely_to_human_review_and_audits(self) -> None:
        pipeline = DocumentIntelligencePipeline(extractor=_TimeoutExtractor())
        doc = ClaimDocumentInput(
            document_id="FAIL-001",
            tenant_id="northwind-mutual",
            raw_text="Policy Number: NM-AU-482910\nClaimed Amount: $1,200.00",
        )
        result = pipeline.process(doc, correlation_id="corr-fail-001")

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)
        self.assertIsNotNone(result.review_item_id)

        events = pipeline.audit_log.list_events(tenant_id="northwind-mutual")
        failed_events = [e for e in events if e.event_type == "EXTRACTION_FAILED"]
        self.assertEqual(len(failed_events), 1)
        self.assertEqual(failed_events[0].correlation_id, "corr-fail-001")

    def test_openai_compatible_unreachable_raises_extraction_error(self) -> None:
        extractor = OpenAICompatibleClaimExtractor(
            RuntimeConfig(provider="openai_compatible", base_url="http://localhost:11434/v1")
        )
        doc = ClaimDocumentInput(document_id="FAIL-NET", raw_text="Sample claim text")
        with (
            patch(
                "urllib.request.urlopen",
                side_effect=urllib.error.URLError("connection refused"),
            ),
            self.assertRaises(ExtractionError),
        ):
            extractor.extract(doc)

    def test_openai_compatible_malformed_json_triggers_fail_safe_review(self) -> None:
        bad_payload = json.dumps({"choices": [{"message": {"content": "{not-valid-json"}}]}).encode(
            "utf-8"
        )
        extractor = OpenAICompatibleClaimExtractor(
            RuntimeConfig(provider="openai_compatible", base_url="http://localhost:11434/v1")
        )
        pipeline = DocumentIntelligencePipeline(extractor=extractor)
        doc = ClaimDocumentInput(
            document_id="FAIL-JSON",
            tenant_id="northwind-mutual",
            raw_text="Policy Number: NM-AU-482910\nClaimed Amount: $950.00",
        )
        with patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(bad_payload)):
            result = pipeline.process(doc)

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)

    def test_unknown_provider_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_extractor(RuntimeConfig(provider="unsupported-cloud-llm"))
