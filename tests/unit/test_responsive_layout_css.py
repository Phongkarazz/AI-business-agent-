from __future__ import annotations

import pathlib
import re
import unittest

import plotly.graph_objects as go

from apps.web.ui.app_styles import APP_MAIN_CSS
from apps.web.ui.components.table_output import compute_dataframe_height
from apps.web.visualization.responsive_plotly import (
    RESPONSIVE_PLOTLY_CONFIG,
    apply_responsive_chart_layout,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


class TestResponsiveLayoutAndHygiene(unittest.TestCase):
    def test_app_main_css_wide_canvas_and_no_global_narrow_caps(self) -> None:
        self.assertIn("--vx-canvas-chat: min(1480px, 96vw)", APP_MAIN_CSS)
        self.assertIn("--vx-prose-measure: 78ch", APP_MAIN_CSS)
        self.assertIn(".st-key-vx_welcome_starter", APP_MAIN_CSS)
        self.assertNotIn("max-width: 1040px !important", APP_MAIN_CSS)
        self.assertIsNone(
            re.search(r"(?m)^\s*\.stTabs\s*\{\s*max-width:\s*860px", APP_MAIN_CSS),
            "Global .stTabs must not be capped at 860px",
        )

    def test_app_main_css_has_mobile_tablet_breakpoints(self) -> None:
        for expected in [
            "@media (max-width: 1024px) and (min-width: 641px)",
            "@media (max-width: 768px)",
            "@media (max-width: 640px)",
            'section[data-testid="stSidebar"][aria-expanded="false"]',
            '[data-testid="stFormSubmitButton"] > button',
            "overflow-x: auto !important",
            "env(safe-area-inset-bottom)",
            "min-height: 44px !important",
            "max-width: 85vw !important",
            "padding-top: 3.5rem !important",
        ]:
            self.assertIn(expected, APP_MAIN_CSS)

    def test_app_sidebar_starts_auto(self) -> None:
        app_src = (REPO_ROOT / "apps/web/app.py").read_text(encoding="utf-8")
        self.assertIn('initial_sidebar_state="auto"', app_src)
        self.assertNotIn('initial_sidebar_state="expanded"', app_src)

    def test_dashboard_styles_mobile_single_col_and_no_duplicate_font_import(self) -> None:
        dash_p1 = (REPO_ROOT / "apps/web/ui/crm_dashboard_styles/part_1.py").read_text(encoding="utf-8")
        dash_p2 = (REPO_ROOT / "apps/web/ui/crm_dashboard_styles/part_2.py").read_text(encoding="utf-8")
        self.assertNotIn("@import url(", dash_p1)
        self.assertIn("@media (max-width: 640px)", dash_p1)
        self.assertIn("var(--vx-canvas-dash", dash_p1)
        self.assertNotIn("max-height: 58px !important", dash_p2)
        self.assertIn("@media (max-width: 768px)", dash_p2)
        self.assertIn("min-height: 44px !important", dash_p2)

    def test_compute_dataframe_height_bounds(self) -> None:
        self.assertEqual(compute_dataframe_height(0), 120)
        self.assertEqual(compute_dataframe_height(5), 219)
        self.assertEqual(compute_dataframe_height(15), 569)
        self.assertEqual(compute_dataframe_height(500), 569)
        self.assertEqual(compute_dataframe_height(500, max_visible_rows=30), 580)

    def test_responsive_plotly_layout_and_config(self) -> None:
        self.assertTrue(RESPONSIVE_PLOTLY_CONFIG["responsive"])
        self.assertFalse(RESPONSIVE_PLOTLY_CONFIG["displaylogo"])
        fig = go.Figure(
            data=[
                go.Bar(name="A", x=["x1", "x2"], y=[10, 20]),
                go.Bar(name="B", x=["x1", "x2"], y=[15, 25]),
            ]
        )
        apply_responsive_chart_layout(fig)
        self.assertTrue(fig.layout.autosize)
        self.assertEqual(fig.layout.legend.orientation, "h")
        self.assertGreaterEqual(fig.layout.margin.b, 64)

    def test_no_hardcoded_personal_email_in_web_source(self) -> None:
        for py_file in (REPO_ROOT / "apps/web").rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            self.assertNotIn("huunghi1811@gmail.com", content, f"Hardcoded email found in {py_file}")

    def test_no_banned_emojis_in_core_chat_modules(self) -> None:
        banned_pat = re.compile(
            r"(?:👉|🚀|⬇️|📤|🔮|👍|👎|📥|⚡|📧|✉️|📋|🛠️|🥇|🥈|🥉|✨)"
        )
        targets = [
            "apps/web/ui/components/_part_23.py",
            "apps/web/ui/components/_part_24.py",
            "apps/web/ui/components/_part_25.py",
            "apps/web/ui/components/_part_26.py",
            "apps/web/ui/components/share_panel.py",
            "apps/web/ui/components/table_output.py",
            "apps/web/ui/stream_renderer.py",
            "apps/web/visualization/charts/_part_03.py",
        ]
        for rel in targets:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            hits = banned_pat.findall(text)
            self.assertEqual(hits, [], f"Banned emojis {hits} found in {rel}")

    def test_no_legacy_welcome_narrow_override(self) -> None:
        runner_src = (REPO_ROOT / "apps/web/ui/app_prompt_runner.py").read_text(encoding="utf-8")
        self.assertIn('key="vx_welcome_starter"', runner_src)
        self.assertNotIn(".main .block-container", runner_src)
        self.assertIn("vx-user-msg", runner_src)


    def test_horizontal_bar_chart_returns_fig(self) -> None:
        import pandas as pd
        from unittest.mock import MagicMock, patch
        import streamlit as st
        from apps.web.visualization.charts import render_smart_chart

        df = pd.DataFrame(
            {"Product": ["P1", "P2", "P3", "P4", "P5"], "TotalSales": [500, 400, 300, 200, 100]}
        )
        with (
            patch.object(st, "columns", return_value=(MagicMock(), MagicMock())),
            patch.object(st, "caption"),
            patch.object(st, "button", return_value=False),
            patch.object(st, "plotly_chart") as mock_pc,
            patch.object(st, "info"),
        ):
            fig = render_smart_chart(df, "Tự động", "t_hbar", "Top 10 sản phẩm có doanh thu cao nhất")
        self.assertIsNotNone(fig)
        self.assertTrue(mock_pc.called)

    def test_sidebar_expanded_width_is_capped_and_main_canvas_bounded(self) -> None:
        self.assertIn("max-width: 300px !important", APP_MAIN_CSS)
        self.assertIn("flex: 0 0 280px !important", APP_MAIN_CSS)
        self.assertIn("box-sizing: border-box !important", APP_MAIN_CSS)

    def test_mobile_bottom_nav_and_anti_overflow_css(self) -> None:
        from apps.web.ui import mobile_nav

        self.assertTrue(callable(getattr(mobile_nav, "render_mobile_bottom_nav", None)))
        for token in (
            ".st-key-vx_mobile_nav",
            "bottom: 0 !important",
            "overflow-wrap: break-word !important",
            "max-height: 88dvh !important",
        ):
            self.assertIn(token, APP_MAIN_CSS)
        ws_src = (REPO_ROOT / "apps/web/ui/app_workspace_view.py").read_text(encoding="utf-8")
        self.assertIn("render_mobile_bottom_nav", ws_src)


if __name__ == "__main__":
    unittest.main()
