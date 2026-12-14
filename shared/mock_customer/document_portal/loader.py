from __future__ import annotations

import json
from pathlib import Path

from shared.contracts.claims import ClaimDocumentInput
from shared.contracts.knowledge import PolicyDocument

DEFAULT_CLAIMS_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "claims"
DEFAULT_POLICIES_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "policies"


def load_synthetic_claims(
    claims_dir: Path | None = None, *, tenant_id: str = "northwind-mutual"
) -> list[ClaimDocumentInput]:
    """Load synthetic claim documents scoped to the requested tenant."""
    directory = claims_dir or DEFAULT_CLAIMS_DIR
    if not directory.exists():
        return []
    documents: list[ClaimDocumentInput] = []
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        doc = ClaimDocumentInput.model_validate(payload)
        if doc.tenant_id == tenant_id:
            documents.append(doc)
    return documents


def load_policy_documents(
    policies_dir: Path | None = None, *, tenant_id: str | None = "saint-clare-health"
) -> list[PolicyDocument]:
    """Load synthetic policy documents, optionally scoped to a single tenant."""
    directory = policies_dir or DEFAULT_POLICIES_DIR
    if not directory.exists():
        return []
    documents: list[PolicyDocument] = []
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        doc = PolicyDocument.model_validate(payload)
        if tenant_id is None or doc.tenant_id == tenant_id:
            documents.append(doc)
    return documents
