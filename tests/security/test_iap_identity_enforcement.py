from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from tests._helpers import ensure_project_02_on_path, suite_marker

ensure_project_02_on_path()

from shared.mock_customer.identity.iap import (  # noqa: E402
    UnauthenticatedIdentityError,
    authorize_iap_request,
    extract_iap_email,
)
from src.app import create_app  # noqa: E402
from src.copilot import KnowledgeCopilotService  # noqa: E402

_mark = suite_marker("security")
if _mark is not None:
    pytestmark = _mark


class TestIAPIdentityEnforcement(unittest.TestCase):
    def test_iap_mode_blocks_missing_header_cross_tenant_and_spoofing(self) -> None:
        with self.assertRaises(UnauthenticatedIdentityError):
            authorize_iap_request(headers={}, tenant_id="saint-clare-health", auth_mode="iap")

        alex_hdr = "accounts.google.com:alex.rivera@saintclare.org"
        identity = authorize_iap_request(
            headers={"X-Goog-Authenticated-User-Email": alex_hdr},
            tenant_id="saint-clare-health",
            claimed_user_id="desk.alex",
            auth_mode="iap",
        )
        self.assertIsNotNone(identity)
        self.assertEqual(identity.user_id, "desk.alex")

        with self.assertRaises(PermissionError):
            authorize_iap_request(
                headers={"X-Goog-Authenticated-User-Email": alex_hdr},
                tenant_id="saint-clare-health",
                claimed_user_id="compliance.elena",
                auth_mode="iap",
            )

        with self.assertRaises(PermissionError):
            authorize_iap_request(
                headers={"X-Goog-Authenticated-User-Email": "jordan.alvarez@northwindmutual.com"},
                tenant_id="saint-clare-health",
                auth_mode="iap",
            )

        self.assertEqual(
            extract_iap_email({"X-Verified-User-Email": "maya.chen@saintclare.org"}),
            "maya.chen@saintclare.org",
        )

    def test_fastapi_iap_mode_enforces_401_and_403_when_installed(self) -> None:
        try:
            from fastapi.testclient import TestClient  # type: ignore
        except ImportError:
            self.skipTest("fastapi not installed in current Python environment")

        app = create_app(service=KnowledgeCopilotService())
        client = TestClient(app)

        with patch.dict(os.environ, {"AUTH_MODE": "iap"}):
            unauth = client.post(
                "/v1/copilot/query",
                json={
                    "user_id": "desk.alex",
                    "tenant_id": "saint-clare-health",
                    "query": "HIPAA breach reporting deadline",
                },
            )
            self.assertEqual(unauth.status_code, 401)

            spoof = client.post(
                "/v1/copilot/query",
                headers={"X-Goog-Authenticated-User-Email": "alex.rivera@saintclare.org"},
                json={
                    "user_id": "compliance.elena",
                    "tenant_id": "saint-clare-health",
                    "query": "sentinel-event RCA",
                },
            )
            self.assertEqual(spoof.status_code, 403)

            maya_hdr = "accounts.google.com:maya.chen@saintclare.org"
            valid = client.post(
                "/v1/copilot/query",
                headers={"X-Goog-Authenticated-User-Email": maya_hdr},
                json={
                    "user_id": "nurse.maya",
                    "tenant_id": "saint-clare-health",
                    "query": (
                        "Within how many hours must inpatient medication reconciliation happen?"
                    ),
                },
            )
            self.assertEqual(valid.status_code, 200)
            self.assertEqual(valid.json()["decision"], "answered")
