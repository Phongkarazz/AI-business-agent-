"""Regression tests guaranteeing 100% visibility (zero truncation/clipping) on KPI cards across databases."""

from __future__ import annotations

import pathlib
import re
import unittest
from unittest.mock import patch

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool
from streamlit.testing.v1 import AppTest

from apps.web.ui.crm_dashboard import _format_total_kpi_title, _render_diagnostic_kpi_card

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]


def _extract_css_block(css_src: str, selector_needle: str) -> str:
    idx = css_src.find(selector_needle)
    if idx < 0:
        return ""
    open_brace = css_src.find("{", idx)
    close_brace = css_src.find("}", open_brace)
    if open_brace < 0 or close_brace < 0:
        return ""
    return css_src[open_brace : close_brace + 1]


def _render_generic_dash_for_test():
    import streamlit as st
    from apps.web.ui.crm_dashboard import _render_generic_dashboard

    eng = st.session_state["kpi_test_engine"]
    _render_generic_dashboard(eng)


def _render_chat_kpis_for_test():
    import streamlit as st
    from apps.web.ui.components import render_executive_kpi_cards

    df = st.session_state["kpi_test_df"]
    q = st.session_state["kpi_test_query"]
    render_executive_kpi_cards(df, is_en=False, user_query=q, sql_query="SELECT ten_san_pham, SUM(tong_tien) AS tong_tien FROM sales GROUP BY 1")


class TestKPICardsFullVisibility(unittest.TestCase):
    def test_kpi_and_stmetric_css_blocks_have_zero_ellipsis_or_hidden_clipping(self) -> None:
        dash_src = "\n".join(
            p.read_text(encoding="utf-8")
            for p in sorted((PROJECT_ROOT / "apps/web/ui/crm_dashboard").glob("*.py"))
            + sorted((PROJECT_ROOT / "apps/web/ui/crm_dashboard_styles").glob("*.py"))
        )
        app_src = "\n".join(
            p.read_text(encoding="utf-8")
            for p in [PROJECT_ROOT / "apps" / "web" / "app.py", *sorted((PROJECT_ROOT / "apps/web/ui/app_styles").glob("*.py"))]
        )

        # Hardcoded 16-char Python slicing must never exist in crm_dashboard.py
        self.assertNotIn("[:16]…", dash_src)
        self.assertNotIn("[:18]…", dash_src)

        for dash_sel in (
            ".kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber",
            ".kpi-val {",
            ".kpi-delta-tag {",
            ".kpi-sub {",
            ".kpi-sub-text {",
            ".kpi-bench-lbl {",
        ):
            blk = _extract_css_block(dash_src, dash_sel)
            self.assertTrue(blk, f"Missing CSS block for {dash_sel}")
            self.assertNotIn("ellipsis", blk, f"Ellipsis still present in {dash_sel}: {blk}")
            self.assertNotIn("overflow: hidden", blk, f"overflow: hidden still present in {dash_sel}: {blk}")
            self.assertNotIn("nowrap", blk, f"nowrap still present in {dash_sel}: {blk}")

        for app_sel in (
            'div[data-testid="stMetric"] {',
            'div[data-testid="stMetricLabel"] {',
            'div[data-testid="stMetricValue"] {',
            'div[data-testid="stMetricDelta"]',
            ".health-card-value {",
        ):
            blk = _extract_css_block(app_src, app_sel)
            self.assertTrue(blk, f"Missing CSS block for {app_sel}")
            self.assertNotIn("ellipsis", blk, f"Ellipsis still present in {app_sel}: {blk}")
            self.assertNotIn("overflow: hidden", blk, f"overflow: hidden still present in {app_sel}: {blk}")
            self.assertNotIn("nowrap", blk, f"nowrap still present in {app_sel}: {blk}")

    def test_format_total_kpi_title_deduplicates_existing_total_prefix(self) -> None:
        self.assertEqual(_format_total_kpi_title("Tổng tiền", is_en=False), "TỔNG TIỀN")
        self.assertEqual(_format_total_kpi_title("TỔNG SỐ LƯỢNG SẢN PHẨM", is_en=False), "TỔNG SỐ LƯỢNG SẢN PHẨM")
        self.assertEqual(_format_total_kpi_title("Doanh thu", is_en=False), "TỔNG DOANH THU")
        self.assertEqual(_format_total_kpi_title("Số lượng sản phẩm", is_en=False), "TỔNG SỐ LƯỢNG SẢN PHẨM")
        self.assertEqual(_format_total_kpi_title("Total Amount", is_en=True), "TOTAL AMOUNT")
        self.assertEqual(_format_total_kpi_title("Revenue", is_en=True), "TOTAL REVENUE")

    def test_adaptive_kpi_value_typography_tiers_and_safe_attributes(self) -> None:
        captured: list[str] = []
        with patch("apps.web.ui.crm_dashboard.st.markdown", side_effect=lambda html_str, **kw: captured.append(html_str)):
            _render_diagnostic_kpi_card(
                card_class="kpi-card-cyan",
                title="TỔNG TIỀN",
                val_html="5.37B đ",
                sub_text="TB/dòng: 65,348 đ",
                delta_str="82,158 hợp lệ (-3871 hủy/trả)",
                bench_label="Độ phủ bản ghi",
                bench_pct=100.0,
            )
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title="DẪN ĐẦU (TÊN SẢN PHẨM)",
                val_html="Dầu ăn Tường An 1L",
                sub_text="285,091,500 đ (1,452 dòng)",
                delta_str="5.3% Share",
                bench_label="Tỷ trọng đóng góp",
                bench_pct=5.3,
            )
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title='DẪN ĐẦU ("NHÓM HÀNG")',
                val_html='Nước giặt Ariel Matic "Cửa Trước" Hương Downy 3.2L',
                sub_text="183,728,000 đ (980 dòng)",
                delta_str="12.4% Share",
                bench_label="Tỷ trọng đóng góp",
                bench_pct=12.4,
            )

        self.assertEqual(len(captured), 3)
        self.assertIn("kpi-val-lg", captured[0])
        self.assertIn("kpi-val-md", captured[1])
        self.assertIn("Dầu ăn Tường An 1L", captured[1])
        self.assertIn("kpi-val-sm", captured[2])
        self.assertIn("&quot;Cửa Trước&quot;", captured[2])

    def test_generic_dashboard_renders_long_entity_and_submetrics_in_full(self) -> None:
        eng = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        long_product = "Dầu ăn Tường An Thượng Hạng Can 5 Lít"
        second_product = "Nước giặt Ariel Matic Cửa Trước Hương Downy 3.2L"
        try:
            with eng.begin() as conn:
                conn.execute(
                    text(
                        "CREATE TABLE danhsachquydoi ("
                        "ma_sp TEXT PRIMARY KEY, ten_san_pham TEXT, don_vi TEXT, ti_le_quy_doi INTEGER)"
                    )
                )
                conn.execute(
                    text(
                        "CREATE TABLE donhang_chitiet ("
                        "ma_don TEXT, ngay_dat TEXT, ten_san_pham TEXT, so_luong INTEGER, tong_tien REAL, trang_thai TEXT)"
                    )
                )
                conn.execute(
                    text(
                        "INSERT INTO danhsachquydoi VALUES "
                        "('SP1', :p1, 'Can', 5), ('SP2', :p2, 'Túi', 3)"
                    ),
                    {"p1": long_product, "p2": second_product},
                )
                conn.execute(
                    text(
                        "INSERT INTO donhang_chitiet VALUES "
                        "('D01', '2025-01-01', :p1, 12, 285091500, 'Đã hoàn thành'),"
                        "('D02', '2025-08-15', :p2, 8, 183728000, 'Đã hoàn thành'),"
                        "('D03', '2026-06-30', :p1, 5, 45000000, 'Đã hủy')"
                    ),
                    {"p1": long_product, "p2": second_product},
                )

            # 1) Overview layer
            at_ov = AppTest.from_function(_render_generic_dash_for_test)
            at_ov.session_state["kpi_test_engine"] = eng
            at_ov.session_state["generic_dashboard_layer"] = "overview"
            at_ov.run(timeout=20)
            self.assertFalse(at_ov.exception)
            ov_html = " ".join(getattr(m, "value", "") for m in at_ov.markdown)

            self.assertIn(long_product, ov_html)
            self.assertNotIn(f"{long_product[:16]}…", ov_html)
            self.assertIn("TỔNG TIỀN", ov_html)
            self.assertNotIn("TỔNG TỔNG TIỀN", ov_html)
            self.assertIn("TB/dòng:", ov_html)
            self.assertIn("2025-01-01 → 2026-06-30", ov_html)

            # 2) Single-table layer
            at_tbl = AppTest.from_function(_render_generic_dash_for_test)
            at_tbl.session_state["kpi_test_engine"] = eng
            at_tbl.session_state["generic_dashboard_layer"] = "table_donhang_chitiet"
            at_tbl.run(timeout=20)
            self.assertFalse(at_tbl.exception)
            tbl_html = " ".join(getattr(m, "value", "") for m in at_tbl.markdown)

            self.assertIn(long_product, tbl_html)
            self.assertNotIn("TỔNG TỔNG TIỀN", tbl_html)
        finally:
            eng.dispose()

    def test_chat_executive_kpi_cards_preserve_full_unabbreviated_names(self) -> None:
        long_entity = "Senior Regional Sales Representative — Khu vực Miền Nam"
        second_entity = "Account Coordinator — Chi nhánh Thành phố Hồ Chí Minh"
        df = pd.DataFrame(
            [
                {"ten_san_pham": long_entity, "tong_tien": 285091500.0},
                {"ten_san_pham": second_entity, "tong_tien": 183728000.0},
                {"ten_san_pham": "Dầu ăn Tường An 1L", "tong_tien": 154171000.0},
            ]
        )
        at = AppTest.from_function(_render_chat_kpis_for_test)
        at.session_state["kpi_test_df"] = df
        at.session_state["kpi_test_query"] = "Top 3 đối tượng có tổng tiền cao nhất"
        at.run(timeout=15)
        self.assertFalse(at.exception)

        metric_values = [str(m.value) for m in at.metric]
        self.assertTrue(
            any(long_entity in val for val in metric_values),
            f"Expected full entity name {long_entity!r} in st.metric values, got {metric_values!r}",
        )


if __name__ == "__main__":
    unittest.main()
