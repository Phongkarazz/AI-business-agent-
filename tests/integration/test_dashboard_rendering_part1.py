"""Split test suite for test_dashboard_rendering (part 1)."""

import unittest
from tests.integration._test_dashboard_rendering_shared import *  # noqa: F401,F403
from tests.integration._test_dashboard_rendering_shared import _TestDashboardRenderingBase


class TestDashboardRenderingPart1(_TestDashboardRenderingBase, unittest.TestCase):
    def test_classic_northwind_dashboard_renders_nonzero_metrics(self) -> None:
        eng = _build_minimal_classic_northwind()
        try:
            self.assertEqual(detect_dashboard_domain(eng), "northwind_erp")
            at = AppTest.from_function(_render_dashboard_fn)
            at.session_state["test_dash_engine"] = eng
            at.session_state["test_dash_domain"] = "northwind_erp"
            at.session_state["northwind_dashboard_layer"] = "overview"
            at.run(timeout=20)
            self.assertFalse(at.exception)
            rendered_html = " ".join(getattr(m, "value", "") for m in at.markdown)
            self.assertIn("$2,716.00", rendered_html)
            self.assertNotIn("$0.00", rendered_html)
            self.assertEqual(len(at.get("plotly_chart")), 4)
        finally:
            eng.dispose()

    def test_imported_cafe_excel_dashboard_renders_rich_kpis_and_charts(self) -> None:
        cafe_dir = ROOT_DIR / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet"
        eng, _ = build_datamate_workspace_engine(cafe_dir)
        try:
            self.assertEqual(detect_dashboard_domain(eng), "generic")
            at = AppTest.from_function(_render_dashboard_fn)
            at.session_state["test_dash_engine"] = eng
            at.session_state["test_dash_domain"] = "generic"
            at.session_state["generic_dashboard_layer"] = "overview"
            at.run(timeout=20)
            self.assertFalse(at.exception)
            rendered_html = " ".join(getattr(m, "value", "") for m in at.markdown)
            self.assertIn("1,262,000 đ", rendered_html)
            self.assertNotIn("1,427,000 đ", rendered_html)
            self.assertIn("Cà phê sữa đá", rendered_html)
            self.assertGreaterEqual(len(at.get("plotly_chart")), 3)
        finally:
            eng.dispose()

    def test_imported_vlxd_excel_dashboard_renders_receivables_and_charts(self) -> None:
        vlxd_dir = ROOT_DIR / "data" / "seeds" / "demo_businesses" / "vlxd_minh_phat"
        eng, _ = build_datamate_workspace_engine(vlxd_dir)
        try:
            self.assertEqual(detect_dashboard_domain(eng), "generic")
            at = AppTest.from_function(_render_dashboard_fn)
            at.session_state["test_dash_engine"] = eng
            at.session_state["test_dash_domain"] = "generic"
            at.session_state["generic_dashboard_layer"] = "overview"
            at.run(timeout=20)
            self.assertFalse(at.exception)
            rendered_html = " ".join(getattr(m, "value", "") for m in at.markdown)
            self.assertIn("50,500,000 đ", rendered_html)
            self.assertIn("16,000,000 đ", rendered_html)
            self.assertNotIn("54,700,000 đ", rendered_html)
            self.assertGreaterEqual(len(at.get("plotly_chart")), 3)
        finally:
            eng.dispose()

    def test_nha_thuoc_dashboard_clean_alert_strip_and_humanized_labels(self) -> None:
        nt_dir = ROOT_DIR / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam"
        eng, _ = build_datamate_workspace_engine(nt_dir)
        try:
            self.assertEqual(detect_dashboard_domain(eng), "generic")
            sm = discover_generic_database_schema(eng)
            ov = fetch_generic_overview_data(eng, sm)
            cat_map = {
                str(r["Category"]): float(r["MetricSum"])
                for _, r in ov["cat_dist_df"].iterrows()
            }
            self.assertEqual(ov["sum_val"], 1780000.0)
            self.assertEqual(ov["excluded_status_count"], 1)
            self.assertEqual(cat_map.get("Panadol Extra"), 540000.0)
            self.assertEqual(cat_map.get("Nước muối sinh lý"), 120000.0)
            self.assertAlmostEqual(
                cat_map["Panadol Extra"] / cat_map["Nước muối sinh lý"],
                4.5,
                places=4,
            )

            at = AppTest.from_function(_render_dashboard_fn)
            at.session_state["test_dash_engine"] = eng
            at.session_state["test_dash_domain"] = "generic"
            at.session_state["generic_dashboard_layer"] = "overview"
            at.run(timeout=20)
            self.assertFalse(at.exception)

            rendered_html = " ".join(getattr(m, "value", "") for m in at.markdown)
            btn_labels = [str(getattr(b, "label", "") or "") for b in at.button]
            all_btn_text = " ".join(btn_labels)

            # Redundant multi-layer panel, Resolution, Copilot dialog, leaked HR/count/cancelled bugs must be gone
            for forbidden in (
                "Phân Tích Dữ Liệu & Chiến Lược Quản Trị",
                "Ban Hành Nghị Quyết Chiến Lược",
                "Hỏi Trợ Lý Copilot Về Điểm Này",
                "Đứt gãy tuyển dụng",
                "Xu Hướng doanh_thu",
                "Xếp Hạng ten_thuoc",
                "Cơ Cấu Theo kenh_ban",
                "1,840,000 đ",
                "3.0x",
                "37.5%",
                "Nhóm hàng",
            ):
                self.assertNotIn(forbidden, rendered_html)
                self.assertNotIn(forbidden, all_btn_text)

            # Parity numbers (1,780,000 đ / 4.5x / 30.3%) & humanized Vietnamese labels must be present
            self.assertIn("1,780,000 đ", rendered_html)
            self.assertIn("4.5x", rendered_html)
            self.assertIn("30.3%", rendered_html)
            self.assertIn("Doanh thu", rendered_html)
            self.assertIn("Tên thuốc", rendered_html)
            self.assertIn("Kênh bán", rendered_html)
            self.assertIn("Điểm cần chú ý", rendered_html)

            chat_btn = next((b for b in at.button if "Phân tích trong Chat" in str(getattr(b, "label", ""))), None)
            self.assertIsNotNone(chat_btn, f"Missing 'Phân tích trong Chat' button in {btn_labels}")
            chat_btn.click().run(timeout=20)
            self.assertFalse(at.exception)
            self.assertEqual(at.session_state["view_mode"], "chat")
            self.assertTrue(str(at.session_state["pending_prompt"]).strip())
        finally:
            eng.dispose()

    def test_goi2_visual_cleanliness_and_minimal_chat_banners(self) -> None:
        import pandas as pd
        from unittest.mock import patch
        from apps.web.ui.components import (
            _build_query_scope_summary,
            render_multi_agent_pipeline_ribbon,
            render_veraxus_loading_html,
        )

        # 1. Loading indicator must be minimalist 3 orbiting dots with calm jargon-free copy
        loading_html_vi = render_veraxus_loading_html(
            "⚡ [Agent 2/5 • Data Engineer] Kích hoạt In-Context Learning & Sinh truy vấn SQL..."
        )
        self.assertIn("vx-loading-bar", loading_html_vi)
        self.assertIn("vx-orbit-dots", loading_html_vi)
        self.assertIn("Đang tính toán số liệu...", loading_html_vi)

        loading_html_en = render_veraxus_loading_html("Calculating revenue metrics via SQL...")
        self.assertIn("vx-loading-bar", loading_html_en)
        self.assertIn("vx-orbit-dots", loading_html_en)
        self.assertIn("Calculating metrics...", loading_html_en)

        for combined_html in (loading_html_vi, loading_html_en):
            for forbidden_load in (
                "Bước 2/5",
                "Agent",
                "SQL",
                "In-Context Learning",
                "Maker-Checker",
                "VERAXUS LIVE MATRIX",
                "#00F0FF",
                "COMPILING",
                "SUPERVISING",
                "STANDBY AUDIT",
            ):
                self.assertNotIn(forbidden_load, combined_html)

        # 2. Multi-agent ribbon must stay silent on 100/100 PASS and show calm notice when degraded
        captured_md: list[str] = []
        sample_result_pass = {
            "agent_trace": {
                "plan": {"complexity": "DIRECT_SQL", "subtasks": ["t1", "t2"]},
                "schema_linking": {"selected_tables": ["hoa_don_ban", "phieu_nhap_thuoc"]},
            },
            "evaluator": {"score": 100, "verdict": "PASS"},
            "anomalies_info": {"findings": [{"title": "Outlier"}]},
            "attempts": 1,
            "execution_time_ms": 240.0,
        }
        with patch("apps.web.ui.components.st.markdown", side_effect=lambda body, **kw: captured_md.append(str(body))):
            render_multi_agent_pipeline_ribbon(sample_result_pass, is_en=False)
        self.assertEqual(captured_md, [])

        degraded_result = {
            "evaluator": {"score": 78, "verdict": "NEEDS_IMPROVEMENT"},
        }
        with patch("apps.web.ui.components.st.markdown", side_effect=lambda body, **kw: captured_md.append(str(body))):
            render_multi_agent_pipeline_ribbon(degraded_result, is_en=False)
        self.assertEqual(len(captured_md), 1)
        ribbon_warn_html = captured_md[0]
        self.assertIn("78/100", ribbon_warn_html)
        for forbidden_ribbon in (
            "Hội đồng 5 Agent",
            "100% minh bạch",
            "MULTI-AGENT MATRIX",
            "100% MINH BẠCH TƯ DUY",
            "#00F0FF",
        ):
            self.assertNotIn(forbidden_ribbon, ribbon_warn_html)

        # 2b. Scope summary helper accurately extracts base tables (ignoring CTE aliases), filters, rows & timing
        sample_df = pd.DataFrame([{"ten_thuoc": "Panadol Extra", "doanh_thu": 540000}])
        cte_sql = (
            "WITH agg AS ("
            "SELECT h.ten_thuoc, SUM(h.doanh_thu) AS doanh_thu "
            "FROM hoa_don_ban h "
            "JOIN danh_muc_thuoc d ON h.ten_thuoc = d.ten_thuoc "
            "WHERE h.trang_thai != 'Đã hủy' AND h.ngay_ban >= '2026-10-01' "
            "GROUP BY h.ten_thuoc"
            ") SELECT ten_thuoc, doanh_thu FROM agg;"
        )
        scope = _build_query_scope_summary(
            {"execution_time_ms": 1840.0, "evaluator": {"score": 100, "verdict": "PASS"}},
            sample_df,
            cte_sql,
            is_en=False,
        )
        self.assertEqual(scope["tables"], ["hoa_don_ban", "danh_muc_thuoc"])
        self.assertNotIn("agg", scope["tables"])
        self.assertIn("Đã loại đơn hủy/trả", scope["filters"])
        self.assertIn("Có lọc khoảng thời gian", scope["filters"])
        self.assertEqual(scope["row_count"], 1)
        self.assertEqual(scope["time_str"], "1.8s")
        self.assertEqual(scope["audit_warning"], "")

        # Grouping by month without WHERE date filter must not claim a date filter
        no_where_date_scope = _build_query_scope_summary(
            {},
            sample_df,
            "SELECT STRFTIME('%Y-%m', ngay_ban) AS thang, SUM(doanh_thu) FROM hoa_don_ban WHERE trang_thai = 'Hoàn tất' GROUP BY thang;",
            is_en=False,
        )
        self.assertNotIn("Có lọc khoảng thời gian", no_where_date_scope["filters"])
        self.assertNotIn("Đã loại đơn hủy/trả", no_where_date_scope["filters"])

        # 2c. Multi-turn chat render_result must have 3 business tabs, zero 5-Agent tab/badges, and zero exceptions
        def _render_multi_turn_chat_fn():
            import pandas as pd
            import streamlit as st
            from apps.web.ui.components import render_result

            for idx, r in enumerate(st.session_state["chat_results"]):
                with st.chat_message("assistant"):
                    render_result(r, turn_id=f"t{idx}")

        at_chat = AppTest.from_function(_render_multi_turn_chat_fn)
        turn_df = pd.DataFrame(
            [
                {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000.0},
                {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000.0},
            ]
        )
        at_chat.session_state["chat_results"] = [
            {
                "query": "Top 2 loại thuốc theo doanh thu",
                "sql": "SELECT ten_thuoc, SUM(doanh_thu) AS doanh_thu FROM hoa_don_ban WHERE trang_thai != 'Đã hủy' GROUP BY ten_thuoc;",
                "df": turn_df,
                "evaluator": {"score": 100, "verdict": "PASS"},
                "execution_time_ms": 420.0,
                "lang": "vi",
                "insights": "",
                "followups": ["So sánh doanh thu theo kênh bán?"],
            },
            {
                "query": "Doanh thu theo kênh bán",
                "sql": "SELECT kenh_ban, SUM(doanh_thu) AS doanh_thu FROM hoa_don_ban WHERE trang_thai != 'Đã hủy' GROUP BY kenh_ban;",
                "df": pd.DataFrame(
                    [
                        {"kenh_ban": "Tại quầy", "doanh_thu": 1290000.0},
                        {"kenh_ban": "Zalo", "doanh_thu": 490000.0},
                    ]
                ),
                "evaluator": {"score": 100, "verdict": "PASS"},
                "execution_time_ms": 310.0,
                "lang": "vi",
                "insights": "",
                "followups": ["So sánh doanh thu theo ngày?"],
            },
        ]
        at_chat.run(timeout=20)
        self.assertFalse(at_chat.exception)
        # 2 turns x 3 main business tabs (excluding the 2 inner Share-Report sub-tabs per turn)
        tab_labels = [t.label for t in at_chat.tabs]
        main_tab_labels = [
            lbl for lbl in tab_labels
            if lbl not in ("🚀 Telegram Bot", "📧 Gửi Email (Gmail / SMTP)", "📧 Email (Gmail / SMTP)")
        ]
        self.assertEqual(len(main_tab_labels), 6)
        for forbidden_tab in ("Hội đồng 5 Agent", "5-Agent Matrix"):
            self.assertFalse(any(forbidden_tab in lbl for lbl in tab_labels))

        chat_all_text = " ".join(
            [getattr(m, "value", "") for m in at_chat.markdown]
            + [getattr(e, "label", "") for e in at_chat.expander]
            + [getattr(c, "value", "") for c in at_chat.caption]
        )
        for forbidden_chat in (
            "Độ tin cậy 100%",
            "100% minh bạch",
            "Fine-Tune Memory",
            "Hội đồng 5 Agent",
            "Ngân hàng Tri thức Động",
            "Dynamic Few-Shot Bank",
        ):
            self.assertNotIn(forbidden_chat, chat_all_text)

        # 3. Dashboard rendered HTML must have zero #00F0FF neon glows, no decorative chart badge pills, and no vibe-coding buzzwords
        nt_dir = ROOT_DIR / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam"
        eng, _ = build_datamate_workspace_engine(nt_dir)
        try:
            at = AppTest.from_function(_render_dashboard_fn)
            at.session_state["test_dash_engine"] = eng
            at.session_state["test_dash_domain"] = "generic"
            at.session_state["generic_dashboard_layer"] = "overview"
            at.run(timeout=20)
            self.assertFalse(at.exception)
            rendered_html = " ".join(getattr(m, "value", "") for m in at.markdown)
            self.assertNotIn("#00F0FF", rendered_html.upper())
            self.assertNotIn(">Daily Series<", rendered_html)
            self.assertNotIn(">Top Ranking<", rendered_html)
            for forbidden_buzzword in (
                "CSDL TỰ ĐỘNG THÍCH ỨNG",
                "ADAPTIVE SCHEMA • LIVE SQL",
                "kpi-top-row",
                ">TỔNG HỢP<",
                ">XÁC THỰC<",
                ">ĐỒNG BỘ<",
            ):
                self.assertNotIn(forbidden_buzzword, rendered_html)
        finally:
            eng.dispose()


if __name__ == "__main__":
    unittest.main()
