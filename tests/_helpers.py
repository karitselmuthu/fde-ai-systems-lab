from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECT_01_ROOT = REPO_ROOT / "projects" / "01-document-intelligence"


def ensure_project_01_on_path() -> None:
    """Ensure repo root and Project 01 root are importable."""
    for path in (str(REPO_ROOT), str(PROJECT_01_ROOT)):
        if path not in sys.path:
            sys.path.insert(0, path)


def suite_marker(name: str) -> Any:
    """Return pytest.mark.<name> when pytest is installed, else a no-op."""
    try:
        import pytest  # type: ignore

        return getattr(pytest.mark, name)
    except ImportError:
        return None
