from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from shared.contracts.knowledge import Citation, PolicyChunk
from shared.telemetry.audit_events import extract_token_usage
from src.config import RuntimeConfig
from src.retriever import RetrievedChunk


class GenerationError(RuntimeError):
    """Raised when the local LLM generation runtime fails or returns invalid output."""


@dataclass(frozen=True)
class GroundedAnswer:
    answer: str
    citations: list[Citation]
    usage: dict[str, int] = field(default_factory=dict)


class BaseAnswerGenerator(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def generate(self, *, query: str, matches: list[RetrievedChunk]) -> GroundedAnswer:
        """Synthesize a grounded answer citing only the provided authorized chunks."""


class MockGroundedGenerator(BaseAnswerGenerator):
    """Deterministic extractive synthesis for offline CI and baseline benchmarking."""

    provider_name = "mock"
    model_name = "saint-clare-grounded-v1"

    def generate(self, *, query: str, matches: list[RetrievedChunk]) -> GroundedAnswer:
        if not matches:
            raise GenerationError("Cannot synthesize answer without retrieved chunks.")

        top_matches = matches[:2]
        snippets: list[str] = []
        citations: list[Citation] = []
        for item in top_matches:
            chunk = item.chunk
            snippets.append(f"{chunk.text} [{chunk.chunk_id}]")
            citations.append(
                Citation(
                    doc_id=chunk.doc_id,
                    chunk_id=chunk.chunk_id,
                    title=chunk.title,
                    section=chunk.section,
                    quote=chunk.text,
                    score=item.score,
                )
            )
        answer = " ".join(snippets)
        return GroundedAnswer(answer=answer, citations=citations)


class OpenAICompatibleAnswerGenerator(BaseAnswerGenerator):
    """Calls a local Ollama or OpenAI-compatible /v1/chat/completions endpoint."""

    def __init__(self, runtime: RuntimeConfig) -> None:
        self.provider_name = "openai_compatible"
        self.model_name = runtime.model
        base_url = runtime.base_url.rstrip("/")
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"Unsupported LLM_BASE_URL scheme or host: {base_url}")
        self._base_url = base_url
        self._api_key = runtime.api_key
        self._timeout = runtime.timeout_seconds
        self._max_tokens = runtime.max_tokens

    def generate(self, *, query: str, matches: list[RetrievedChunk]) -> GroundedAnswer:
        chunk_map: dict[str, tuple[PolicyChunk, float]] = {
            item.chunk.chunk_id: (item.chunk, item.score) for item in matches
        }
        context_lines = [
            f"[{item.chunk.chunk_id}] ({item.chunk.title} - {item.chunk.section}): "
            f"{item.chunk.text}"
            for item in matches
        ]
        system_prompt = (
            "Answer the Saint Clare Health staff policy question using ONLY the provided "
            "context chunks. Return strict JSON: "
            '{"answer": "<concise answer>", "cited_chunk_ids": ["<chunk_id>"]}. '
            "Only cite chunk IDs present in the context."
        )
        body = {
            "model": self.model_name,
            "temperature": 0.0,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Question: {query}\n\nContext:\n" + "\n".join(context_lines),
                },
            ],
        }
        req = urllib.request.Request(  # noqa: S310
            f"{self._base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(  # nosec B310 # noqa: S310
                req, timeout=self._timeout
            ) as resp:
                raw_payload = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GenerationError(f"LLM runtime unreachable: {exc}") from exc

        try:
            content = raw_payload["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            answer_text = str(parsed["answer"]).strip()
            cited_ids = [str(cid) for cid in parsed.get("cited_chunk_ids", [])]
        except Exception as exc:
            raise GenerationError(f"Invalid LLM JSON output: {exc}") from exc

        citations: list[Citation] = []
        for cid in cited_ids:
            if cid not in chunk_map:
                raise GenerationError(f"Hallucinated citation ID outside context: {cid}")
            chunk, score = chunk_map[cid]
            citations.append(
                Citation(
                    doc_id=chunk.doc_id,
                    chunk_id=chunk.chunk_id,
                    title=chunk.title,
                    section=chunk.section,
                    quote=chunk.text,
                    score=score,
                )
            )
        if not answer_text or not citations:
            raise GenerationError("Grounded answer must be non-empty and cite >= 1 chunk.")
        return GroundedAnswer(
            answer=answer_text,
            citations=citations,
            usage=extract_token_usage(raw_payload),
        )


def build_generator(runtime: RuntimeConfig) -> BaseAnswerGenerator:
    """Instantiate the configured grounded answer generator."""
    if runtime.provider == "mock":
        return MockGroundedGenerator()
    if runtime.provider == "openai_compatible":
        return OpenAICompatibleAnswerGenerator(runtime)
    raise ValueError(f"Unsupported LLM_PROVIDER: {runtime.provider}")
