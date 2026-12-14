from __future__ import annotations

import uuid
from contextvars import ContextVar

_correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)


def new_correlation_id(prefix: str = "corr") -> str:
    """Generate a new correlation ID and bind it to the current context."""
    value = f"{prefix}-{uuid.uuid4().hex[:12]}"
    _correlation_id_var.set(value)
    return value


def get_correlation_id() -> str:
    """Return the active correlation ID or generate one if unset."""
    current = _correlation_id_var.get()
    if current is None:
        return new_correlation_id()
    return current


def set_correlation_id(correlation_id: str) -> None:
    """Bind an explicit incoming correlation ID."""
    _correlation_id_var.set(correlation_id)
