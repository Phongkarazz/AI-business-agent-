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
        self.assertIn("def _purge_pkg_tree(", app_src)
        self.assertIn("except ImportError:", app_src)
        self.assertIn('_purge_pkg_tree("server.database.crm_queries", "apps.web.ui.crm_dashboard", "apps.web.visualization")', app_src)

    def test_lossless_turn_persistence_and_settings_modal(self) -> None:
        from apps.web.ui import settings_modal
        from server.analytics.heuristics import humanize_name_vi
        from server.database.session_store import get_session
        from server.shared.column_labels import format_col_title

        self.assertTrue(callable(getattr(settings_modal, "show_settings_dialog", None)))
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        sidebar_src = (repo_root / "apps/web/ui/projects_sidebar.py").read_text(encoding="utf-8")
        self.assertIn("show_settings_dialog", sidebar_src)

        long_sql = "SELECT col_a, col_b, " + ", ".join(f"SUM(m{i}) AS metric_{i}" for i in range(40)) + " FROM sales GROUP BY col_a, col_b ORDER BY col_a"
        self.assertGreater(len(long_sql), 500)
        long_md = "### Phân tích chi tiết\n\n" + "\n".join(f"- Dòng nhận xét số {i}: doanh thu tăng đều." for i in range(35))
        self.assertGreater(len(long_md), 1000)

        upsert_project("proj_full", "Project Full", db_path=self.db_path)
        th = create_project_thread("proj_full", title="Long Turn", db_path=self.db_path)
        append_turn(
            th["session_id"],
            {
                "query": "Kiểm tra lưu đầy đủ",
                "sql": long_sql,
                "explanation": long_md,
                "insights": long_md,
                "followups": ["Gợi ý 1", "Gợi ý 2"],
                "columns": ["col_a", "col_b"],
                "row_count": 12,
            },
            source="proj_full",
            db_path=self.db_path,
        )
        loaded = get_session(th["session_id"], db_path=self.db_path)
        self.assertIsNotNone(loaded)
        turn = loaded["turns"][0]
        self.assertEqual(turn["sql"], long_sql)
        self.assertEqual(turn["explanation"], long_md)
        self.assertEqual(turn["insights"], long_md)
        self.assertEqual(turn["followups"], ["Gợi ý 1", "Gợi ý 2"])

        for raw_col, expected in (
            ("g_moi", "Giá mới"),
            ("ng_ap_dung", "Ngày áp dụng"),
            ("tong_t_tien", "Tổng tiền"),
            ("sl_huy", "Số lượng hủy"),
            ("ng_pn", "Ngày phiếu nhập"),
            ("ten_mh", "Tên mặt hàng"),
            ("c_lai", "Còn lại"),
            ("T Tiền", "Tổng tiền"),
            ("t tiền", "Tổng tiền"),
            ("g Nhập", "Giá nhập"),
            ("Ng Ap Dung", "Ngày áp dụng"),
        ):
            self.assertEqual(format_col_title(raw_col), expected)
            self.assertEqual(humanize_name_vi(raw_col), expected)

        from server.shared.column_labels import clean_vn_display_text

        self.assertEqual(
            clean_vn_display_text("Tỷ lệ đóng góp t tiền của từng ng ap dung"),
            "Tỷ lệ đóng góp tổng tiền của từng ngày áp dụng",
        )
        self.assertEqual(
            clean_vn_display_text("Top 5 ng pn theo tổng g Nhập"),
            "Top 5 ngày phiếu nhập theo tổng giá nhập",
        )

    def test_antigravity_thread_actions_and_single_screen_guards(self) -> None:
        from apps.web.ui import thread_actions
        from server.database.project_store import (
            archive_project_thread,
            delete_project_thread,
            fork_project_thread,
            rename_project_thread,
            toggle_pin_project,
            toggle_pin_thread,
        )

        self.assertTrue(callable(getattr(thread_actions, "render_sidebar_thread_row", None)))
        upsert_project("p1", "P1", db_path=self.db_path)
        upsert_project("p2", "P2", db_path=self.db_path)
        t1 = create_project_thread("p1", title="Original", db_path=self.db_path)
        t2 = create_project_thread("p1", title="Second", db_path=self.db_path)
        append_turn(t1["session_id"], {"query": "Q1", "sql": "SELECT 1", "explanation": "Full answer"}, source="p1", db_path=self.db_path)

        # Rename
        self.assertTrue(rename_project_thread(t1["session_id"], "Renamed Thread", db_path=self.db_path))
        # Pin thread sorts t1 before newer t2
        self.assertTrue(toggle_pin_thread(t1["session_id"], db_path=self.db_path))
        ordered = list_project_threads("p1", db_path=self.db_path)
        self.assertEqual(ordered[0]["session_id"], t1["session_id"])
        self.assertEqual(ordered[0]["title"], "Renamed Thread")

        # Pin project sorts p1 before newer p2
        self.assertTrue(toggle_pin_project("p1", db_path=self.db_path))
        projs = list_projects(db_path=self.db_path, discover_uploads=False)
        self.assertEqual(projs[0]["project_id"], "p1")

        # Fork duplicates turns cleanly
        forked = fork_project_thread(t1["session_id"], db_path=self.db_path)
        self.assertIsNotNone(forked)
        self.assertIn("(Fork)", forked["title"])
        self.assertEqual(len(forked["turns"]), 1)
        self.assertEqual(forked["turns"][0]["explanation"], "Full answer")

        # Archive hides thread from active list
        self.assertTrue(archive_project_thread(t2["session_id"], db_path=self.db_path))
        active_ids = [t["session_id"] for t in list_project_threads("p1", db_path=self.db_path)]
        self.assertNotIn(t2["session_id"], active_ids)

        # Delete removes thread completely
        self.assertTrue(delete_project_thread(forked["session_id"], db_path=self.db_path))
        active_ids2 = [t["session_id"] for t in list_project_threads("p1", db_path=self.db_path)]
        self.assertNotIn(forked["session_id"], active_ids2)

        # Verify single-screen guard & auto-deploy reload in apps/web
        repo_root = pathlib.Path(__file__).resolve().parents[2]
        app_src = (repo_root / "apps/web/app.py").read_text(encoding="utf-8")
        self.assertIn("_DEPLOY_SIG", app_src)
        for py_path in (repo_root / "apps/web").rglob("*.py"):
            src = py_path.read_text(encoding="utf-8")
            self.assertNotIn('st.session_state["view_mode"] = "settings"', src, f"2nd-screen route found in {py_path}")


if __name__ == "__main__":
    unittest.main()
