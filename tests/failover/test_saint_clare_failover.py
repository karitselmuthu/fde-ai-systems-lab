from __future__ import annotations

import json
import unittest
import urllib.error
from typing import Any
from unittest.mock import patch

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from shared.contracts.knowledge import CopilotDecision, KnowledgeQueryRequest  # noqa: E402
from src.config import RuntimeConfig  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402
from src.generator import OpenAICompatibleAnswerGenerator, build_generator  # noqa: E402

_mark = suite_marker("failover")
if _mark is not None:
    pytestmark = _mark


class _FakeHTTPResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestSaintClareFailover(unittest.TestCase):
    def _live_service(self) -> KnowledgeCopilotService:
        generator = OpenAICompatibleAnswerGenerator(
            RuntimeConfig(
                provider="openai_compatible",
                base_url="http://localhost:11434/v1",
                model="llama3.2",
            )
        )
        return KnowledgeCopilotService(generator=generator)

    def _hipaa_request(self) -> KnowledgeQueryRequest:
        return KnowledgeQueryRequest(
            user_id="desk.alex",
            tenant_id="saint-clare-health",
            query="Within how many hours must an unauthorized PHI disclosure be reported?",
        )

    def test_unreachable_ollama_fails_closed_and_emits_audit(self) -> None:
        service = self._live_service()
        with patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("connection refused"),
        ):
            resp = service.answer_query(self._hipaa_request(), correlation_id="corr-rag-fail-1")

        self.assertEqual(resp.decision, CopilotDecision.REFUSED_RUNTIME_ERROR)
        self.assertEqual(resp.citations, [])
        event_types = {
            e.event_type for e in service.audit_log.list_events(tenant_id="saint-clare-health")
        }
        self.assertIn("GENERATION_FAILED", event_types)
        self.assertIn("QUERY_REFUSED", event_types)

    def test_malformed_llm_json_fails_closed(self) -> None:
        service = self._live_service()
        bad_resp = _FakeHTTPResponse({"choices": [{"message": {"content": "NOT_JSON"}}]})
        with patch("urllib.request.urlopen", return_value=bad_resp):
            resp = service.answer_query(self._hipaa_request())
        self.assertEqual(resp.decision, CopilotDecision.REFUSED_RUNTIME_ERROR)
        self.assertEqual(resp.citations, [])

    def test_hallucinated_citation_id_rejected_and_fails_closed(self) -> None:
        service = self._live_service()
        hallucinated = _FakeHTTPResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "answer": "Report within 1 hour.",
                                    "cited_chunk_ids": ["SCH-POL-999-C9"],
                                }
                            )
                        }
                    }
                ]
            }
        )
        with patch("urllib.request.urlopen", return_value=hallucinated):
            resp = service.answer_query(self._hipaa_request())
        self.assertEqual(resp.decision, CopilotDecision.REFUSED_RUNTIME_ERROR)
        self.assertEqual(resp.citations, [])

    def test_uncited_llm_output_rejected_and_fails_closed(self) -> None:
        service = self._live_service()
        uncited = _FakeHTTPResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"answer": "Report within 1 hour.", "cited_chunk_ids": []}
                            )
                        }
                    }
                ]
            }
        )
        with patch("urllib.request.urlopen", return_value=uncited):
            resp = service.answer_query(self._hipaa_request())
        self.assertEqual(resp.decision, CopilotDecision.REFUSED_RUNTIME_ERROR)
        self.assertEqual(resp.citations, [])

    def test_unknown_provider_and_non_http_url_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_generator(RuntimeConfig(provider="unsupported"))

        with self.assertRaises(ValueError):
            OpenAICompatibleAnswerGenerator(
                RuntimeConfig(provider="openai_compatible", base_url="file:///etc/passwd")
            )

    def test_openai_compatible_sends_max_tokens_and_records_usage(self) -> None:
        generator = OpenAICompatibleAnswerGenerator(
            RuntimeConfig(
                provider="openai_compatible",
                base_url="http://localhost:11434/v1",
                model="llama3.2",
                max_tokens=512,
            )
        )
        service = KnowledgeCopilotService(generator=generator)
        captured_bodies: list[dict[str, Any]] = []

        def _fake_urlopen(req: object, timeout: float = 0.0) -> _FakeHTTPResponse:
            raw_body = req.data.decode("utf-8")  # type: ignore[attr-defined]
            captured_bodies.append(json.loads(raw_body))
            content = {
                "answer": "Report unauthorized PHI disclosures within 1 hour. [SCH-POL-001-C1]",
                "cited_chunk_ids": ["SCH-POL-001-C1"],
            }
            return _FakeHTTPResponse(
                {
                    "choices": [{"message": {"content": json.dumps(content)}}],
                    "usage": {"prompt_tokens": 420, "completion_tokens": 48, "total_tokens": 468},
                }
            )

        with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            resp = service.answer_query(self._hipaa_request())

        self.assertEqual(captured_bodies[0]["max_tokens"], 512)
        self.assertEqual(
            resp.token_usage,
            {"prompt_tokens": 420, "completion_tokens": 48, "total_tokens": 468},
        )
        answered_evts = [
            e
            for e in service.audit_log.list_events(tenant_id="saint-clare-health")
            if e.event_type == "QUERY_ANSWERED"
        ]
        self.assertEqual(answered_evts[0].payload["token_usage"]["total_tokens"], 468)
