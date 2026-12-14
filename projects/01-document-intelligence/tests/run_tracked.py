from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import unittest
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
CATALOGUE_PATH = Path(__file__).resolve().with_name("catalogue.json")
RUNS_DIR = PROJECT_ROOT / "evidence" / "test-runs"

for path in (
    str(REPO_ROOT),
    str(PROJECT_ROOT),
    str(REPO_ROOT / "tests"),
    str(Path(__file__).resolve().parent),
):
    if path not in sys.path:
        sys.path.insert(0, path)


def _git_short_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip() or "unknown"
    except Exception:
        return "unknown"


def _execute_single_unittest(target: str) -> tuple[str, str, str | None]:
    """Run one dotted unittest target and return (status, actual_result, defect)."""
    loader = unittest.TestLoader()
    stream = StringIO()
    try:
        suite = loader.loadTestsFromName(target)
    except Exception as exc:
        return (
            "blocked",
            f"Could not load target '{target}': {exc}",
            f"LOAD_ERROR:{type(exc).__name__}",
        )

    runner = unittest.TextTestRunner(stream=stream, verbosity=1)
    result = runner.run(suite)

    if result.skipped:
        _, reason = result.skipped[0]
        return "blocked", f"Skipped: {reason}", f"ENV_BLOCKED:{reason}"
    if result.failures:
        _, tb = result.failures[0]
        last_line = tb.strip().splitlines()[-1]
        return "fail", last_line, f"ASSERTION_FAILED:{target}"
    if result.errors:
        _, tb = result.errors[0]
        last_line = tb.strip().splitlines()[-1]
        return "fail", last_line, f"RUNTIME_ERROR:{target}"
    return "pass", f"Ran {result.testsRun} test(s); all assertions passed.", None


def execute_tracked_run(
    *,
    catalogue_path: Path | None = None,
    runs_dir: Path | None = None,
    runner_name: str = "local-cli",
) -> dict[str, Any]:
    """Execute catalogue cases and persist an immutable test-run record."""
    cat_path = catalogue_path or CATALOGUE_PATH
    out_dir = runs_dir or RUNS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    catalogue: list[dict[str, Any]] = json.loads(cat_path.read_text(encoding="utf-8"))
    now = datetime.now(UTC)
    code_version = _git_short_sha()
    run_id = f"run-{now.strftime('%Y%m%dT%H%M%SZ')}-{code_version}"

    run_details = {
        "date": now.isoformat(),
        "code_version": code_version,
        "environment": {
            "llm_provider": os.getenv("LLM_PROVIDER", "mock"),
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        },
        "runner": runner_name,
    }

    records: list[dict[str, Any]] = []
    counts = {"pass": 0, "fail": 0, "blocked": 0, "not_run": 0}

    for case in catalogue:
        test_id = case["test_id"]
        lifecycle = case.get("lifecycle_state", "implemented")
        target = case.get("unittest_target")

        if lifecycle == "planned" or not target:
            status = "not_run"
            actual = "Planned test case not yet automated or awaiting UAT environment."
            defect = None
        else:
            status, actual, defect = _execute_single_unittest(target)

        counts[status] += 1
        records.append(
            {
                "test_id": test_id,
                "test_type": case["test_type"],
                "lifecycle_state": lifecycle,
                "status": status,
                "actual_result": actual,
                "evidence": f"evidence/test-runs/{run_id}.json#{test_id}",
                "defect": defect,
            }
        )

    run_payload = {
        "run_id": run_id,
        "catalogue_ref": str(cat_path.relative_to(REPO_ROOT)),
        "run_details": run_details,
        "summary": counts,
        "results": records,
    }

    run_json_path = out_dir / f"{run_id}.json"
    run_json_path.write_text(json.dumps(run_payload, indent=2) + "\n", encoding="utf-8")

    # Write a concise human-readable latest-run summary alongside the immutable run JSON.
    env_info = run_details["environment"]
    lines = [
        f"# Test Run Summary: `{run_id}`",
        "",
        f"- **Date:** {run_details['date']}",
        f"- **Code Version:** `{code_version}`",
        (
            f"- **Environment:** `LLM_PROVIDER={env_info['llm_provider']}`, "
            f"Python `{env_info['python_version']}`"
        ),
        f"- **Runner:** `{runner_name}`",
        (
            f"- **Summary:** {counts['pass']} pass · {counts['fail']} fail · "
            f"{counts['blocked']} blocked · {counts['not_run']} not_run"
        ),
        "",
        "| Test ID | Type | Lifecycle | Status | Actual Result | Defect |",
        "|---|---|---|---|---|---|",
    ]
    for rec in records:
        lines.append(
            f"| {rec['test_id']} | {rec['test_type']} | {rec['lifecycle_state']} | "
            f"**{rec['status']}** | {rec['actual_result']} | {rec['defect'] or '—'} |"
        )
    (out_dir / "latest-run.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return run_payload


if __name__ == "__main__":
    summary = execute_tracked_run()
    print(json.dumps({"run_id": summary["run_id"], "summary": summary["summary"]}, indent=2))
    raise SystemExit(0 if summary["summary"]["fail"] == 0 else 1)
