"""Unit tests for the decoupled FastAPI backend (server/api/) and server boundary isolation."""

from __future__ import annotations

import pathlib
import unittest
from fastapi.testclient import TestClient

from server.api.app import create_app

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


class TestServerAPIAndBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(create_app())

    def test_healthz_returns_ok_and_timing_header(self) -> None:
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["service"], "veraxus-server")
        self.assertIn("X-Process-Time-Ms", resp.headers)

    def test_schema_endpoint_returns_demo_tables(self) -> None:
        resp = self.client.get("/api/v1/schema", params={"source": "demo_chocolate"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["source"], "demo_chocolate")
        self.assertGreaterEqual(len(data["tables"]), 1)
        self.assertIn("elapsed_ms", data)

    def test_dashboard_overview_endpoint_returns_domain_and_records(self) -> None:
        resp = self.client.get("/api/v1/dashboard/overview", params={"source": "demo_chocolate"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreater(data["total_tables"], 0)
        self.assertGreater(data["total_records"], 0)
        self.assertIn("domain", data)

    def test_missing_workspace_returns_rfc9457_problem_detail(self) -> None:
        resp = self.client.get("/api/v1/schema", params={"source": "workspace:nonexistent_ws_xyz"})
        self.assertEqual(resp.status_code, 404)
        self.assertIn("application/problem+json", resp.headers.get("content-type", ""))
        body = resp.json()
        self.assertEqual(body["status"], 404)
        self.assertIn("detail", body)

    def test_server_package_has_zero_streamlit_or_web_imports(self) -> None:
        server_dir = REPO_ROOT / "server"
        offenders = []
        for py_file in sorted(server_dir.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            txt = py_file.read_text(encoding="utf-8")
            for line in txt.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import streamlit", "from streamlit", "import apps.web", "from apps.web")):
                    offenders.append(f"{py_file.relative_to(REPO_ROOT)}: {stripped}")
        self.assertEqual(offenders, [], f"Forbidden UI imports in server/: {offenders}")


if __name__ == "__main__":
    unittest.main()
