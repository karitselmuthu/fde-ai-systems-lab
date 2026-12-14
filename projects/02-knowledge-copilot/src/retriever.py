from __future__ import annotations

import re
from dataclasses import dataclass

from shared.contracts.knowledge import PolicyChunk, PolicyDocument, UserIdentity

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = {
    "about",
    "after",
    "all",
    "am",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "but",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "go",
    "had",
    "has",
    "have",
    "hospital",
    "how",
    "if",
    "in",
    "into",
    "is",
    "it",
    "many",
    "may",
    "me",
    "must",
    "my",
    "no",
    "not",
    "of",
    "on",
    "or",
    "our",
    "policy",
    "say",
    "should",
    "so",
    "that",
    "the",
    "their",
    "this",
    "to",
    "us",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "will",
    "with",
    "within",
    "you",
    "your",
}


def _tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS]


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: PolicyChunk
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    authorized_matches: list[RetrievedChunk]
    denied_match_count: int


def chunk_policy_documents(documents: list[PolicyDocument]) -> list[PolicyChunk]:
    """Split each PolicyDocument into section-level PolicyChunk records."""
    chunks: list[PolicyChunk] = []
    for doc in documents:
        for idx, (section, text) in enumerate(doc.sections.items(), start=1):
            chunks.append(
                PolicyChunk(
                    doc_id=doc.doc_id,
                    chunk_id=f"{doc.doc_id}-C{idx}",
                    tenant_id=doc.tenant_id,
                    title=doc.title,
                    department=doc.department,
                    acl_groups=list(doc.acl_groups),
                    sensitivity=doc.sensitivity,
                    section=section,
                    text=text,
                )
            )
    return chunks


class HybridPolicyRetriever:
    """Tenant- and ACL-enforced lexical/overlap policy retriever."""

    def __init__(self, documents: list[PolicyDocument]) -> None:
        self._chunks = chunk_policy_documents(documents)

    def list_permitted_documents(
        self,
        *,
        identity: UserIdentity,
        documents: list[PolicyDocument],
    ) -> list[PolicyDocument]:
        allowed = set(identity.allowed_acl_groups)
        return [
            doc
            for doc in documents
            if doc.tenant_id == identity.tenant_id and bool(allowed.intersection(doc.acl_groups))
        ]

    @staticmethod
    def _score(query_tokens: list[str], chunk: PolicyChunk) -> float:
        if not query_tokens:
            return 0.0
        haystack = f"{chunk.title} {chunk.section} {chunk.text}"
        chunk_tokens = set(_tokenize(haystack))
        if not chunk_tokens:
            return 0.0
        query_set = set(query_tokens)
        overlap = query_set.intersection(chunk_tokens)
        if not overlap:
            return 0.0
        recall = len(overlap) / len(query_set)
        title_tokens = set(_tokenize(f"{chunk.title} {chunk.section}"))
        title_bonus = 0.15 * (len(query_set.intersection(title_tokens)) / len(query_set))
        return round(min(1.0, recall + title_bonus), 4)

    def retrieve(
        self,
        *,
        query: str,
        identity: UserIdentity,
        top_k: int = 4,
        min_score: float = 0.25,
    ) -> RetrievalResult:
        """Filter chunks by tenant + ACL BEFORE returning authorized matches."""
        query_tokens = _tokenize(query)
        allowed_groups = set(identity.allowed_acl_groups)

        authorized: list[RetrievedChunk] = []
        denied_count = 0

        for chunk in self._chunks:
            if chunk.tenant_id != identity.tenant_id:
                continue
            score = self._score(query_tokens, chunk)
            if score < min_score:
                continue
            if not allowed_groups.intersection(chunk.acl_groups):
                denied_count += 1
                continue
            authorized.append(RetrievedChunk(chunk=chunk, score=score))

        authorized.sort(key=lambda item: item.score, reverse=True)
        return RetrievalResult(
            authorized_matches=authorized[:top_k],
            denied_match_count=denied_count,
        )
