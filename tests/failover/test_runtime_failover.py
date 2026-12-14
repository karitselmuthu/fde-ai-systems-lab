from __future__ import annotations

import json
import unittest
import urllib.error
from unittest.mock import patch

from tests._helpers import ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from shared.contracts.claims import ClaimDocumentInput, RoutingDecision  # noqa: E402
from src.config import RuntimeConfig  # noqa: E402
from src.extractor import OpenAICompatibleClaimExtractor, build_extractor  # noqa: E402
from src.pipeline import DocumentIntelligencePipeline  # noqa: E402

_mark = suite_marker("failover")
if _mark is not None:
    pytestmark = _mark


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

        bad_response = _FakeHTTPResponse({"choices": [{"message": {"content": "NOT_VALID_JSON"}}]})
        with patch("urllib.request.urlopen", return_value=bad_response):
            result = pipeline.process(doc)

        self.assertEqual(result.decision, RoutingDecision.HUMAN_REVIEW)
        self.assertIn("EXTRACTION_FAILED", result.review_reasons)
        self.assertIsNotNone(result.review_item_id)

    def test_unsupported_provider_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_extractor(RuntimeConfig(provider="unknown_provider"))

    def test_openai_compatible_sends_max_tokens_and_logs_usage(self) -> None:
        extractor = OpenAICompatibleClaimExtractor(
            RuntimeConfig(
                provider="openai_compatible",
                base_url="http://localhost:11434/v1",
                max_tokens=800,
            )
        )
        pipeline = DocumentIntelligencePipeline(extractor=extractor)
        doc = ClaimDocumentInput(
            document_id="COST-001",
            tenant_id="northwind-mutual",
            raw_text="Policy Number: NM-AU-482910\nClaimant Name: Jordan Alvarez",
        )
        captured_bodies: list[dict] = []

        def _fake_urlopen(req: object, timeout: float = 0.0) -> _FakeHTTPResponse:
            raw_body = req.data.decode("utf-8")  # type: ignore[attr-defined]
            captured_bodies.append(json.loads(raw_body))
            content = {
                "policy_number": {"value": "NM-AU-482910", "confidence": 0.97},
                "claimant_name": {"value": "Jordan Alvarez", "confidence": 0.96},
                "incident_date": {"value": "2026-11-28", "confidence": 0.96},
                "loss_type": {"value": "auto_collision", "confidence": 0.96},
                "claimed_amount": {"value": 1500.0, "confidence": 0.97},
            }
            return _FakeHTTPResponse(
                {
                    "choices": [{"message": {"content": json.dumps(content)}}],
                    "usage": {"prompt_tokens": 310, "completion_tokens": 90, "total_tokens": 400},
                }
            )

        with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            res = pipeline.process(doc)

        self.assertEqual(captured_bodies[0]["max_tokens"], 800)
        self.assertEqual(
            res.token_usage,
            {"prompt_tokens": 310, "completion_tokens": 90, "total_tokens": 400},
        )
        routed = [
            e
            for e in pipeline.audit_log.list_events(tenant_id="northwind-mutual")
            if e.event_type == "ROUTING_DECISION"
        ]
        self.assertEqual(routed[0].payload["token_usage"]["total_tokens"], 400)


if __name__ == "__main__":
    unittest.main()
