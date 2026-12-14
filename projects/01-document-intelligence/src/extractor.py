from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod

from shared.contracts.claims import ClaimDocumentInput, ClaimExtraction, ExtractedField
from shared.telemetry.audit_events import extract_token_usage
from src.config import RuntimeConfig


class ExtractionError(RuntimeError):
    """Raised when the underlying extraction runtime fails or returns invalid output."""


class BaseClaimExtractor(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
        """Extract typed claim fields with confidence and evidence spans."""

    def extract_with_usage(
        self, document: ClaimDocumentInput
    ) -> tuple[ClaimExtraction, dict[str, int]]:
        """Extract claim fields plus normalized LLM token usage when available."""
        return self.extract(document), {}


_LINE_FIELD_PATTERNS: dict[str, str] = {
    "policy_number": r"Policy Number:\s*(.+)",
    "claimant_name": r"Claimant Name:\s*(.+)",
    "incident_date": r"Incident Date:\s*(.+)",
    "loss_type": r"Loss Type:\s*(.+)",
    "vehicle_or_property_id": r"Vehicle/Property ID:\s*(.+)",
    "location": r"Location:\s*(.+)",
    "repair_vendor": r"Repair Vendor:\s*(.+)",
    "summary": r"Summary:\s*(.+)",
}

_DOLLAR_RE = re.compile(r"\$([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?|[0-9]+(?:\.[0-9]{2})?)")
_INJURY_RE = re.compile(
    r"\b(bodily injury|neck and back|hospital|ambulance|injured|clinic)\b",
    re.IGNORECASE,
)


def _extract_line_field(text: str, pattern: str, base_conf: float) -> ExtractedField:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return ExtractedField(value=None, confidence=0.0, evidence_span=None)
    raw_val = match.group(1).strip()
    conf = base_conf
    if "?" in raw_val or "smudged" in raw_val.lower():
        conf = min(conf, 0.72)
        raw_val = raw_val.replace("?", "").strip()
    return ExtractedField(
        value=raw_val,
        confidence=round(conf, 3),
        evidence_span=match.group(0).strip(),
    )


def _extract_claimed_amount(text: str) -> tuple[ExtractedField, list[float]]:
    all_amounts = [float(m.replace(",", "")) for m in _DOLLAR_RE.findall(text)]
    explicit = re.search(
        r"(?:Claimed Amount|Total Repair Estimate):\s*\$([0-9,]+(?:\.[0-9]{2})?)",
        text,
        re.IGNORECASE,
    )
    if explicit:
        amount = float(explicit.group(1).replace(",", ""))
        conf = 0.84 if len(all_amounts) > 1 else 0.96
        return (
            ExtractedField(
                value=amount,
                confidence=conf,
                evidence_span=explicit.group(0).strip(),
            ),
            all_amounts,
        )
    if all_amounts:
        return (
            ExtractedField(
                value=all_amounts[-1],
                confidence=0.68,
                evidence_span=f"${all_amounts[-1]:,.2f}",
            ),
            all_amounts,
        )
    return ExtractedField(value=None, confidence=0.0, evidence_span=None), []


class MockClaimExtractor(BaseClaimExtractor):
    """Deterministic local extractor for offline CI and baseline benchmarking."""

    provider_name = "mock"
    model_name = "northwind-deterministic-v1"

    def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
        text = document.raw_text.strip()
        if not text or "CORRUPTED_SCAN" in text:
            return ClaimExtraction()

        claimed_amount, all_amounts = _extract_claimed_amount(text)
        bodily_injury = bool(_INJURY_RE.search(text))

        return ClaimExtraction(
            policy_number=_extract_line_field(text, _LINE_FIELD_PATTERNS["policy_number"], 0.97),
            claimant_name=_extract_line_field(text, _LINE_FIELD_PATTERNS["claimant_name"], 0.96),
            incident_date=_extract_line_field(text, _LINE_FIELD_PATTERNS["incident_date"], 0.96),
            loss_type=_extract_line_field(text, _LINE_FIELD_PATTERNS["loss_type"], 0.95),
            claimed_amount=claimed_amount,
            vehicle_or_property_id=_extract_line_field(
                text, _LINE_FIELD_PATTERNS["vehicle_or_property_id"], 0.92
            ),
            location=_extract_line_field(text, _LINE_FIELD_PATTERNS["location"], 0.91),
            repair_vendor=_extract_line_field(text, _LINE_FIELD_PATTERNS["repair_vendor"], 0.90),
            summary=_extract_line_field(text, _LINE_FIELD_PATTERNS["summary"], 0.89),
            bodily_injury_flag=bodily_injury,
            detected_monetary_amounts=all_amounts,
        )


class OpenAICompatibleClaimExtractor(BaseClaimExtractor):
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

    def extract(self, document: ClaimDocumentInput) -> ClaimExtraction:
        extraction, _ = self.extract_with_usage(document)
        return extraction

    def extract_with_usage(
        self, document: ClaimDocumentInput
    ) -> tuple[ClaimExtraction, dict[str, int]]:
        system_prompt = (
            "You extract Northwind Mutual insurance claim fields as strict JSON matching "
            "ClaimExtraction with fields: policy_number, claimant_name, incident_date, "
            "loss_type, claimed_amount, vehicle_or_property_id, location, repair_vendor, "
            "summary (each {value, confidence, evidence_span}), bodily_injury_flag (bool), "
            "and detected_monetary_amounts (list of floats)."
        )
        body = {
            "model": self.model_name,
            "temperature": 0.0,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": document.raw_text},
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
            raise ExtractionError(f"LLM runtime unreachable: {exc}") from exc

        try:
            content = raw_payload["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            return ClaimExtraction.model_validate(parsed), extract_token_usage(raw_payload)
        except Exception as exc:
            raise ExtractionError(f"Invalid LLM JSON extraction output: {exc}") from exc


def build_extractor(runtime: RuntimeConfig) -> BaseClaimExtractor:
    """Instantiate the configured claim extractor."""
    if runtime.provider == "mock":
        return MockClaimExtractor()
    if runtime.provider == "openai_compatible":
        return OpenAICompatibleClaimExtractor(runtime)
    raise ValueError(f"Unsupported LLM_PROVIDER: {runtime.provider}")
