from __future__ import annotations

import unittest

from tests._helpers import REPO_ROOT, ensure_project_01_on_path, suite_marker

ensure_project_01_on_path()

from src.config import RuntimeConfig  # noqa: E402
from src.extractor import OpenAICompatibleClaimExtractor  # noqa: E402

_mark = suite_marker("security")
if _mark is not None:
    pytestmark = _mark


class TestCWPPAndSchemeHardening(unittest.TestCase):
    def test_extractor_rejects_non_http_url_schemes(self) -> None:
        with self.assertRaises(ValueError):
            OpenAICompatibleClaimExtractor(
                RuntimeConfig(provider="openai_compatible", base_url="file:///etc/passwd")
            )

    def test_dockerfile_enforces_non_root_user_and_healthcheck(self) -> None:
        dockerfile = (REPO_ROOT / "deploy" / "local" / "Dockerfile.service").read_text(
            encoding="utf-8"
        )
        self.assertIn("\nUSER 10001:10001\n", dockerfile)
        self.assertIn("HEALTHCHECK ", dockerfile)

    def test_compose_services_enforce_cwpp_least_privilege(self) -> None:
        compose_text = (REPO_ROOT / "compose.yaml").read_text(encoding="utf-8")
        self.assertEqual(compose_text.count("read_only: true"), 5)
        self.assertEqual(compose_text.count("no-new-privileges:true"), 5)
        self.assertEqual(compose_text.count("- ALL"), 5)
        self.assertTrue((REPO_ROOT / "deploy" / "local" / "cwpp" / "falco-rules.yaml").exists())
        self.assertTrue(
            (REPO_ROOT / "deploy" / "cloud-optional" / "cwpp" / "workload-policy.yaml").exists()
        )

    def test_gcp_opt_in_manifests_and_dockerfile_pythonpath(self) -> None:
        dockerfile = (REPO_ROOT / "deploy" / "local" / "Dockerfile.service").read_text(
            encoding="utf-8"
        )
        self.assertIn("PYTHONPATH=/app", dockerfile)

        gcp_dir = REPO_ROOT / "deploy" / "cloud-optional" / "gcp"
        self.assertTrue((gcp_dir / "README.md").exists())
        for filename in ("cloud-run-doc-intel.yaml", "cloud-run-knowledge-copilot.yaml"):
            manifest = (gcp_dir / filename).read_text(encoding="utf-8")
            self.assertIn("internal-and-cloud-load-balancing", manifest)
            self.assertIn("runAsNonRoot: true", manifest)
            self.assertIn("allowPrivilegeEscalation: false", manifest)
            self.assertIn("readOnlyRootFilesystem: true", manifest)
            self.assertIn("AUTH_MODE", manifest)
            self.assertIn("PERSISTENCE_BACKEND", manifest)
