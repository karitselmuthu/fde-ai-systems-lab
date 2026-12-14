from __future__ import annotations

import json
from pathlib import Path

from shared.contracts.claims import ClaimDocumentInput

DEFAULT_CLAIMS_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "claims"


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
