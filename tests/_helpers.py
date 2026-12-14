from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECTS_ROOT = REPO_ROOT / "projects"
PROJECT_01_ROOT = PROJECTS_ROOT / "01-document-intelligence"
PROJECT_02_ROOT = PROJECTS_ROOT / "02-knowledge-copilot"


def _evict_mismatched_project_modules(target_root: Path) -> None:
    """Clear cached `src` or `eval` modules when switching between projects in one test run."""
    target_resolved = target_root.resolve()
    for top_pkg in ("src", "eval"):
        loaded = sys.modules.get(top_pkg)
        if loaded is None:
            continue
        mod_file = getattr(loaded, "__file__", None)
        mod_paths = [Path(p).resolve() for p in getattr(loaded, "__path__", [])]
        belongs_to_target = False
        if mod_file is not None:
            belongs_to_target = target_resolved in Path(mod_file).resolve().parents
        elif mod_paths:
            belongs_to_target = any(
                target_resolved in p.parents or p == target_resolved for p in mod_paths
            )
        if not belongs_to_target:
            stale = [
                name
                for name in list(sys.modules)
                if name == top_pkg or name.startswith(f"{top_pkg}.")
            ]
            for name in stale:
                del sys.modules[name]


def ensure_project_on_path(project_dir_name: str) -> None:
    """Ensure repo root and the requested project directory are active on sys.path."""
    target_root = PROJECTS_ROOT / project_dir_name
    _evict_mismatched_project_modules(target_root)

    # Remove other project roots so `src` / `eval` resolve unambiguously to `target_root`.
    sys.path[:] = [
        p
        for p in sys.path
        if Path(p).resolve() not in {PROJECT_01_ROOT.resolve(), PROJECT_02_ROOT.resolve()}
    ]
    for path in (str(target_root), str(REPO_ROOT)):
        if path in sys.path:
            sys.path.remove(path)
        sys.path.insert(0, path)


def ensure_project_01_on_path() -> None:
    """Ensure repo root and Project 01 root are importable."""
    ensure_project_on_path("01-document-intelligence")


def ensure_project_02_on_path() -> None:
    """Ensure repo root and Project 02 root are importable."""
    ensure_project_on_path("02-knowledge-copilot")


def suite_marker(name: str) -> Any:
    """Return pytest.mark.<name> when pytest is installed, else a no-op."""
    try:
        import pytest  # type: ignore

        return getattr(pytest.mark, name)
    except ImportError:
        return None
