"""Split test suite for test_dashboard_rendering (part 2)."""

import unittest
from tests.integration._test_dashboard_rendering_shared import *  # noqa: F401,F403
from tests.integration._test_dashboard_rendering_shared import _TestDashboardRenderingBase


class TestDashboardRenderingPart2(_TestDashboardRenderingBase, unittest.TestCase):
    def test_chart_zoom_modal_domain_aware_explanations_and_recommendations(self) -> None:
        import pandas as pd
        from apps.web.visualization.chart_modal import (
            generate_chart_smart_explanation,
            generate_contextual_action_recommendations,
        )
        from apps.web.visualization.crm_dashboard_charts import (
            build_horizontal_bar_chart,
            build_tickets_by_type_donut,
        )

        # 1. Sales Channel Donut (Tại quầy vs Zalo) — works both with humanized zoom df AND raw status_df
        raw_status_df = pd.DataFrame(
            [
                {"Category": "Tại quầy", "Count": 5, "MetricSum": 1290000.0},
                {"Category": "Zalo", "Count": 2, "MetricSum": 490000.0},
            ]
        )
        fig_donut = build_tickets_by_type_donut(raw_status_df, label_col="Category", val_col="MetricSum")
        exp_ch, anom_ch, stats_ch = generate_chart_smart_explanation(
            title="Cơ cấu theo Kênh bán",
            df=raw_status_df,
            fig=fig_donut,
            custom_explanation="Tỷ trọng đóng góp theo Kênh bán.",
            user_query="Cơ cấu theo Kênh bán",
        )
        recs_ch = generate_contextual_action_recommendations(
            title="Cơ cấu theo Kênh bán",
            user_query="Cơ cấu theo Kênh bán",
            df=raw_status_df,
            anomalies=anom_ch,
            stats_summary=stats_ch,
            fig=fig_donut,
        )
        combined_ch = " ".join([exp_ch] + [a.get("text", "") + " " + a.get("badge", "") for a in anom_ch] + [r.get("title", "") + " " + r.get("action", "") for r in recs_ch])

        # Must analyze Revenue (1,780,000 đ / 1,290,000 đ / 490,000 đ / 72.5%) and identify 'kênh bán'
        self.assertIn("1,780,000 đ", exp_ch)
        self.assertIn("1,290,000 đ", exp_ch)
        self.assertIn("490,000 đ", exp_ch)
        self.assertIn("72.5%", exp_ch)
        self.assertIn("2 kênh bán", exp_ch)
        self.assertIn("kênh", combined_ch.lower())

        # Must NEVER output the old absurd phrases
        for forbidden_phrase in (
            "2 team",
            "chỉ số Count",
            "3.50",
            "Thông Điệp Điều Hành Cốt Lõi",
            "Chuyên Gia BI",
            "Ngôi đầu thuộc về",
            "Á quân",
            "Đầu Tàu Dẫn Dắt",
            "dòng sản phẩm chủ lực dẫn đầu Tại quầy",
            "mã sản phẩm chậm luân chuyển (Zalo)",
            "COGS Optimization",
        ):
            self.assertNotIn(forbidden_phrase, combined_ch)

        # 2. Medicine Ranking Chart (Xếp hạng Tên thuốc theo Doanh thu)
        cat_zoom_df = pd.DataFrame(
            [
                {"Tên thuốc": "Panadol Extra", "Doanh thu (đ)": 540000.0, "Số giao dịch": 2},
                {"Tên thuốc": "Men tiêu hóa Enterogermina", "Doanh thu (đ)": 480000.0, "Số giao dịch": 1},
                {"Tên thuốc": "Vitamin C 500mg", "Doanh thu (đ)": 475000.0, "Số giao dịch": 2},
                {"Tên thuốc": "Si rô ho Bảo Thanh", "Doanh thu (đ)": 165000.0, "Số giao dịch": 1},
                {"Tên thuốc": "Nước muối sinh lý", "Doanh thu (đ)": 120000.0, "Số giao dịch": 1},
            ]
        )
        fig_bar = build_horizontal_bar_chart(cat_zoom_df, y_col="Tên thuốc", x_col="Doanh thu (đ)", name="Doanh thu")
        exp_med, anom_med, stats_med = generate_chart_smart_explanation(
            title="Xếp hạng Tên thuốc theo Doanh thu",
            df=cat_zoom_df,
            fig=fig_bar,
            user_query="Xếp hạng Tên thuốc theo Doanh thu",
        )
        recs_med = generate_contextual_action_recommendations(
            title="Xếp hạng Tên thuốc theo Doanh thu",
            user_query="Xếp hạng Tên thuốc theo Doanh thu",
            df=cat_zoom_df,
            anomalies=anom_med,
            stats_summary=stats_med,
            fig=fig_bar,
        )
        self.assertIn("5 loại thuốc", exp_med)
        self.assertIn("540,000 đ", exp_med)
        self.assertIn("120,000 đ", exp_med)
        self.assertIn("4.5 lần", exp_med)
        self.assertNotIn("Thông Điệp Điều Hành Cốt Lõi", exp_med)
        self.assertTrue(any("Panadol Extra" in r.get("title", "") for r in recs_med))

        # 3. Payment Method Chart (Cafe Phố Việt: Tiền mặt vs Chuyển khoản)
        pay_df = pd.DataFrame(
            [
                {"Thanh toán": "Chuyển khoản", "Thành tiền (đ)": 740000.0, "Số giao dịch": 3},
                {"Thanh toán": "Tiền mặt", "Thành tiền (đ)": 522000.0, "Số giao dịch": 3},
            ]
        )
        exp_pay, anom_pay, stats_pay = generate_chart_smart_explanation(
            title="Cơ cấu theo Thanh toán",
            df=pay_df,
            user_query="Cơ cấu theo Thanh toán",
        )
        recs_pay = generate_contextual_action_recommendations(
            title="Cơ cấu theo Thanh toán",
            user_query="Cơ cấu theo Thanh toán",
            df=pay_df,
            anomalies=anom_pay,
            stats_summary=stats_pay,
        )
        self.assertIn("2 phương thức thanh toán", exp_pay)
        self.assertIn("740,000 đ", exp_pay)
        self.assertFalse(any("Cross-Selling" in r.get("title", "") or "tồn kho" in r.get("title", "") for r in recs_pay))

    def test_kpi_cards_option1_color_hierarchy_and_zoom_button_layout(self) -> None:
        from unittest.mock import patch
        from apps.web.ui.crm_dashboard import _render_diagnostic_kpi_card

        crm_src = "\n".join(
            p.read_text(encoding="utf-8")
            for p in sorted((ROOT_DIR / "apps" / "web" / "ui" / "crm_dashboard").glob("*.py"))
            + sorted((ROOT_DIR / "apps" / "web" / "ui" / "crm_dashboard_styles").glob("*.py"))
        )
        modal_path = ROOT_DIR / "apps" / "web" / "visualization" / "chart_modal"
        modal_src = (
            "\n".join(p.read_text(encoding="utf-8") for p in sorted(modal_path.glob("*.py")))
            if modal_path.is_dir()
            else (ROOT_DIR / "apps" / "web" / "visualization" / "chart_modal.py").read_text(encoding="utf-8")
        )

        # 1. Option 1 distinct per-class 3px top accents + zero #00F0FF neon
        for expected_accent in (
            "border-top: 3px solid #38BDF8",
            "border-top: 3px solid #A855F7",
            "border-top: 3px solid #10B981",
            "border-top: 3px solid #F59E0B",
            ".kpi-delta-up",
            ".kpi-delta-down",
            ".kpi-delta-warn",
            ".kpi-accent-dot",
            'st-key-btn_zoom_',
        ):
            self.assertIn(expected_accent, crm_src)
        self.assertNotIn("#00F0FF", crm_src.upper())

        # 2. Zoom button uses non-truncating layout & auto-width pill
        self.assertIn("st.columns([2.7, 1.5], vertical_alignment=\"center\")", modal_src)
        self.assertIn("use_container_width=False", modal_src)

        # 3. _render_diagnostic_kpi_card renders semantic delta & benchmark colors accurately
        captured: list[str] = []
        with patch("apps.web.ui.crm_dashboard.st.markdown", side_effect=lambda body, **kw: captured.append(str(body))):
            _render_diagnostic_kpi_card(
                color_class="kpi-card-cyan",
                title="Tổng Doanh Thu",
                value_html="<span>$22,694,950</span><span class='kpi-delta-tag'>▲ +5.4%</span>",
                bench_label="Mục tiêu $20.8M",
                bench_pct=109.1,
                sub_text="TB $0.95M/tháng",
            )
            _render_diagnostic_kpi_card(
                color_class="kpi-card-purple",
                title="Số Hộp Bán",
                value_html="<span>399,376</span><span class='kpi-delta-tag'>▼ -3.2%</span>",
                bench_label="Định mức 420k",
                bench_pct=81.0,
                sub_text="Dưới chỉ tiêu",
            )
            _render_diagnostic_kpi_card(
                color_class="kpi-card-emerald",
                title="Tổng Lượt Khách",
                val_html="85,371",
                delta_str="100% CORE",
                delta_dir="flat",
                bench_label="Chuẩn 90k",
                bench_pct=94.8,
                status_level="warn",
                sub_text="Sát mục tiêu",
            )
            _render_diagnostic_kpi_card(
                color_class="kpi-card-amber",
                title="Tỷ trọng Top 1",
                val_html="Panadol Extra",
                delta_str="30.3% Share",
                delta_dir="up",
                bench_label="Tỷ trọng đóng góp",
                bench_pct=30.3,
                status_level="good",
                fill_color="linear-gradient(90deg, #F59E0B, #FBBF24)",
                sub_text="540,000 đ",
            )

        self.assertEqual(len(captured), 4)
        # Positive Sales card: accent dot + green delta + green benchmark pct + no kpi-top-row
        self.assertIn("kpi-accent-dot", captured[0])
        self.assertIn("kpi-delta-tag kpi-delta-up", captured[0])
        self.assertIn("color: #34D399;", captured[0])
        self.assertNotIn("kpi-top-row", captured[0])

        # Negative / below-target card: red delta + red benchmark pct
        self.assertIn("kpi-delta-tag kpi-delta-down", captured[1])
        self.assertIn("color: #F87171;", captured[1])

        # Warning card: warn delta + amber benchmark pct
        self.assertIn("kpi-delta-tag kpi-delta-warn", captured[2])
        self.assertIn("color: #FBBF24;", captured[2])

        # Share card with explicit status_level="good" + fill_color: stays amber accent, not falsely red!
        self.assertIn("kpi-delta-tag kpi-delta-up", captured[3])
        self.assertIn("color: #FBBF24;", captured[3])
        self.assertNotIn("#F87171", captured[3])

    def test_loading_stale_guard_and_surface_isolation_prevents_dashboard_ghosts(self) -> None:
        from apps.web.ui.components import render_loading_stale_guard_css

        guard_css = render_loading_stale_guard_css()
        self.assertIn('data-vx-loading-guard="1"', guard_css)
        self.assertIn('[data-testid="stElementContainer"][data-stale="true"]', guard_css)
        self.assertIn('section[data-testid="stMain"]', guard_css)
        self.assertIn('display: none !important;', guard_css)
        # Must strictly scope to main viewport and never hide sidebar elements
        self.assertNotIn('stSidebar', guard_css)

        app_src = "\n".join([
            (ROOT_DIR / "apps" / "web" / "app.py").read_text(encoding="utf-8"),
            (ROOT_DIR / "apps" / "web" / "ui" / "app_workspace_view.py").read_text(encoding="utf-8"),
            (ROOT_DIR / "apps" / "web" / "ui" / "app_prompt_runner.py").read_text(encoding="utf-8"),
        ])
        import re as _re
        # Non-chat surfaces must be isolated inside st.container() at main[1] so chatMessage replaces them atomically
        self.assertRegex(app_src, r'if view_mode == "dashboard" and not prompt_to_run:\s+with st\.container\(\):\s+render_crm_dashboard\(\)')
        self.assertRegex(app_src, r'elif view_mode == "evolution" and not prompt_to_run:\s+with st\.container\(\):')
        self.assertRegex(app_src, r'if not history and focused_turn_idx is None and not prompt_to_run and view_mode == "chat":\s+with st\.container\([^)]*\):')
        # Focused turn reset must occur BEFORE routing when prompt_to_run is active
        reset_m = _re.search(r'if prompt_to_run:\s+focused_turn_idx = None', app_src)
        route_m = _re.search(r'if view_mode == "dashboard" and not prompt_to_run:', app_src)
        self.assertIsNotNone(reset_m)
        self.assertIsNotNone(route_m)
        self.assertLess(reset_m.start(), route_m.start())
        # Scoped loading guard must be mounted before run_agent and cleaned up in finally
        self.assertIn("loading_guard_placeholder.markdown(render_loading_stale_guard_css(), unsafe_allow_html=True)", app_src)
        self.assertIn("loading_guard_placeholder.empty()", app_src)


if __name__ == "__main__":
    unittest.main()
