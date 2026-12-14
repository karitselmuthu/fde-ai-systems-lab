from __future__ import annotations

import os
from collections.abc import Mapping

from shared.contracts.knowledge import UserIdentity
from shared.mock_customer.identity.directory import IdentityDirectory


class UnauthenticatedIdentityError(PermissionError):
    """Raised when AUTH_MODE=iap is active and no verified identity header is present."""


def get_auth_mode(mode: str | None = None) -> str:
    """Return 'mock' (local dev) or 'iap' (Cloud Run IAP / verified identity proxy)."""
    resolved = (mode if mode is not None else os.getenv("AUTH_MODE", "mock")).strip().lower()
    if resolved not in {"mock", "iap"}:
        raise ValueError(f"Unsupported AUTH_MODE: {resolved}")
    return resolved


def extract_iap_email(headers: Mapping[str, str]) -> str:
    """Extract verified user email from IAP or verified proxy headers."""
    lowered = {k.lower(): v for k, v in headers.items()}
    raw = (
        lowered.get("x-goog-authenticated-user-email") or lowered.get("x-verified-user-email") or ""
    ).strip()
    if not raw:
        raise UnauthenticatedIdentityError(
            "Missing verified identity header (X-Goog-Authenticated-User-Email)."
        )
    return raw


def authorize_iap_request(
    *,
    headers: Mapping[str, str],
    tenant_id: str,
    directory: IdentityDirectory | None = None,
    claimed_user_id: str | None = None,
    auth_mode: str | None = None,
) -> UserIdentity | None:
    """Enforce verified identity when AUTH_MODE=iap; no-op returning None in mock mode."""
    if get_auth_mode(auth_mode) == "mock":
        return None
    verified_email = extract_iap_email(headers)
    active_dir = directory or IdentityDirectory()
    return active_dir.resolve_verified_principal(
        verified_email=verified_email,
        tenant_id=tenant_id,
        claimed_user_id=claimed_user_id,
    )
