"""Unit tests for SQLite Projects (1 Project = 1 DB) -> Multi-Threads store."""

from __future__ import annotations

import os
import pathlib
import tempfile
import unittest

from server.database.project_store import (
    create_project_thread,
    delete_project,
    get_project,
    list_project_threads,
    list_projects,
    slugify_project_id,
    upsert_project,
)
from server.database.session_store import append_turn


class TestProjectStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp.name, "agent_memory.db")
        self.uploads_root = os.path.join(self._tmp.name, "uploaded_workspaces")
        pathlib.Path(self.uploads_root).mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_slugify_and_upsert_strips_secrets(self) -> None:
        self.assertEqual(slugify_project_id("My Business (2026)!"), "my_business_2026")
        rec = upsert_project(
            project_id="My Shop",
            name="My Shop",
            source_type="mysql",
            db_name="shop_db",
            dialect="MySQL",
            table_count=4,
            meta={
                "db_host": "127.0.0.1",
                "db_pass": "super-secret-pw",
                "api_key": "sk-12345",
                "token": "tok-abc",
            },
            db_path=self.db_path,
        )
        self.assertEqual(rec["project_id"], "my_shop")
        self.assertEqual(rec["meta"], {"db_host": "127.0.0.1"})
        fetched = get_project("my_shop", db_path=self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["table_count"], 4)
        self.assertNotIn("db_pass", fetched["meta"])
        self.assertNotIn("api_key", fetched["meta"])

    def test_list_projects_discovers_valid_uploads_and_skips_internal_dirs(self) -> None:
        valid_dir = pathlib.Path(self.uploads_root) / "alpha_shop"
        valid_dir.mkdir()
        (valid_dir / "sales.xlsx").write_bytes(b"xlsx")

        empty_dir = pathlib.Path(self.uploads_root) / "empty_folder"
        empty_dir.mkdir()

        cache_dir = pathlib.Path(self.uploads_root) / "_sqlite_cache"
        cache_dir.mkdir()
        (cache_dir / "cached.db").write_bytes(b"db")

        test_dir = pathlib.Path(self.uploads_root) / "test_step1_tmp"
        test_dir.mkdir()
        (test_dir / "sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")

        projs = list_projects(db_path=self.db_path, uploads_root=self.uploads_root)
        ids = [p["project_id"] for p in projs]
        self.assertEqual(ids, ["alpha_shop"])

    def test_multithread_isolation_per_project_and_delete(self) -> None:
        upsert_project("proj_a", "Project A", db_path=self.db_path)
        upsert_project("proj_b", "Project B", db_path=self.db_path)

        th_a1 = create_project_thread("proj_a", title="A thread 1", db_path=self.db_path)
        th_a2 = create_project_thread("proj_a", title="A thread 2", db_path=self.db_path)
        th_b1 = create_project_thread("proj_b", title="B thread 1", db_path=self.db_path)

        append_turn(th_a1["session_id"], {"query": "Top 5 A", "sql": "SELECT 1"}, source="proj_a", db_path=self.db_path)
        append_turn(th_b1["session_id"], {"query": "Top 5 B", "sql": "SELECT 2"}, source="proj_b", db_path=self.db_path)

        a_threads = [t["session_id"] for t in list_project_threads("proj_a", db_path=self.db_path)]
        b_threads = [t["session_id"] for t in list_project_threads("proj_b", db_path=self.db_path)]
        self.assertEqual(set(a_threads), {th_a1["session_id"], th_a2["session_id"]})
        self.assertEqual(b_threads, [th_b1["session_id"]])

        self.assertTrue(delete_project("proj_a", db_path=self.db_path))
        self.assertIsNone(get_project("proj_a", db_path=self.db_path))
        self.assertEqual(list_project_threads("proj_a", db_path=self.db_path), [])
        self.assertEqual(len(list_project_threads("proj_b", db_path=self.db_path)), 1)

    def test_create_project_modal_and_sidebar_wire_up(self) -> None:
        from apps.web.ui import create_project_modal

        self.assertTrue(callable(getattr(create_project_modal, "show_create_project_dialog", None)))
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        sidebar_src = (repo_root / "apps/web/ui/projects_sidebar.py").read_text(encoding="utf-8")
        workspace_src = (repo_root / "apps/web/ui/app_workspace_view.py").read_text(encoding="utf-8")

        self.assertIn("show_create_project_dialog", sidebar_src)
        self.assertIn("vx_active_th_", sidebar_src)
        # Ensure '+ Project mới' opens the popup dialog instead of redirecting to settings page.
        btn_idx = sidebar_src.index('key="sidebar_btn_new_project"')
        btn_slice = sidebar_src[btn_idx : btn_idx + 180]
        self.assertIn("show_create_project_dialog", btn_slice)
        self.assertNotIn('view_mode"] = "settings"', btn_slice)

        self.assertIn("ws_btn_new_thread", workspace_src)
        self.assertIn('key_suffix="sidebar_lang_switch"', sidebar_src)
        self.assertNotIn("key_prefix=", sidebar_src)

    def test_app_has_self_healing_crm_queries_import_guard(self) -> None:
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        app_src = (repo_root / "apps/web/app.py").read_text(encoding="utf-8")
        self.assertIn("def _ensure_pkg_symbol(", app_src)
        guard_pos = app_src.index('_ensure_pkg_symbol("server.database.crm_queries", "detect_dashboard_domain")')
        dash_pos = app_src.index("import apps.web.ui.crm_dashboard")
        self.assertLess(guard_pos, dash_pos)


if __name__ == "__main__":
    unittest.main()
