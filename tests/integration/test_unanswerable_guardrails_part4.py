"""Split test suite for test_unanswerable_guardrails (part 4)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart4(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_vnd_context_english_alias_and_ui_polish(self) -> None:
        from streamlit.testing.v1 import AppTest
        from server.analytics.heuristics import (
            extract_selectable_units,
            generate_hypothesis_tree,
            generate_persona_action_plan,
            is_vnd_context_dataframe,
            split_insight_sections,
        )

        df_ph_small = pd.DataFrame(
            [
                {"ten_thuoc": "Panadol Extra", "total_revenue": 540000},
                {"ten_thuoc": "Nước muối sinh lý", "total_revenue": 120000},
            ]
        )
        self.assertTrue(is_vnd_context_dataframe(df_ph_small, col_name="total_revenue"))
        self.assertTrue(
            is_vnd_context_dataframe(
                pd.DataFrame([{"total_revenue": 1780000}]),
                col_name="total_revenue",
                sql="SELECT SUM(doanh_thu) AS total_revenue FROM hoa_don_ban",
            )
        )
        self.assertFalse(
            is_vnd_context_dataframe(
                pd.DataFrame([{"Geo": "USA", "total_revenue": 540000}]),
                col_name="total_revenue",
            )
        )
        self.assertFalse(
            is_vnd_context_dataframe(
                pd.DataFrame([{"City": "São Paulo", "Sales": 50000}]),
                col_name="Sales",
            )
        )

        df_ph_5 = pd.DataFrame(
            [
                {"ten_thuoc": "Panadol Extra", "total_revenue": 540000},
                {"ten_thuoc": "Men tiêu hóa Enterogermina", "total_revenue": 480000},
                {"ten_thuoc": "Vitamin C 500mg", "total_revenue": 475000},
                {"ten_thuoc": "Si rô ho Bảo Thanh", "total_revenue": 165000},
                {"ten_thuoc": "Nước muối sinh lý", "total_revenue": 120000},
            ]
        )
        q = "Top 10 loại thuốc có tổng doanh thu cao nhất"

        sections = split_insight_sections("", df_ph_5, user_query=q, is_en=False)
        ht = generate_hypothesis_tree(df_ph_5, user_query=q, is_en=False)
        units = extract_selectable_units(df_ph_5, user_query=q, is_en=False)
        lead_plan = generate_persona_action_plan(
            df_ph_5,
            persona="lead",
            user_query=q,
            is_en=False,
            target_unit="Nước muối sinh lý",
        )

        for name, obj in (
            ("sections", sections),
            ("hypothesis_tree", ht),
            ("selectable_units", units),
            ("lead_plan", lead_plan),
        ):
            txt = repr(obj)
            self.assertIn("540,000 đ", txt, msg=f"{name} missing 540,000 đ")
            self.assertIn("120,000 đ", txt, msg=f"{name} missing 120,000 đ")
            self.assertNotIn("$540,000", txt, msg=f"{name} leaked $540,000")
            self.assertNotIn("$120,000", txt, msg=f"{name} leaked $120,000")

        micro_actions = lead_plan.get("micro_actions", [])
        self.assertEqual(len(micro_actions), 3)
        self.assertIn("Ghép gói", micro_actions[0].get("lever_pill", ""))
        self.assertIn("trưng bày", micro_actions[0].get("lever_pill", ""))
        self.assertIn("giá bán", micro_actions[1].get("lever_pill", ""))
        self.assertNotIn("tồn kho", micro_actions[1].get("lever_pill", "").lower())
        self.assertIn("tồn kho", micro_actions[2].get("lever_pill", ""))
        self.assertNotIn("khuyến mãi", micro_actions[2].get("lever_pill", "").lower())

        df_usd = pd.DataFrame(
            [
                {"Geo": "USA", "total_revenue": 540000},
                {"Geo": "India", "total_revenue": 120000},
            ]
        )
        usd_ht_str = repr(generate_hypothesis_tree(df_usd, user_query="Top regions", is_en=False))
        self.assertIn("$540,000", usd_ht_str)
        self.assertIn("$120,000", usd_ht_str)

        def _render_pharmacy_full_result():
            import pandas as pd
            import streamlit as st
            from apps.web.ui.components import render_result

            st.session_state["lang"] = "vi"
            df_ph = pd.DataFrame(
                [
                    {"ten_thuoc": "Panadol Extra", "total_revenue": 540000},
                    {"ten_thuoc": "Men tiêu hóa Enterogermina", "total_revenue": 480000},
                    {"ten_thuoc": "Vitamin C 500mg", "total_revenue": 475000},
                    {"ten_thuoc": "Si rô ho Bảo Thanh", "total_revenue": 165000},
                    {"ten_thuoc": "Nước muối sinh lý", "total_revenue": 120000},
                ]
            )
            render_result(
                {
                    "query": "Top 10 loại thuốc có tổng doanh thu cao nhất",
                    "sql": (
                        "SELECT ten_thuoc, SUM(doanh_thu) AS total_revenue FROM hoa_don_ban "
                        "WHERE trang_thai = 'Hoàn tất' GROUP BY ten_thuoc ORDER BY total_revenue DESC LIMIT 10"
                    ),
                    "df": df_ph,
                    "insights": "",
                    "lang": "vi",
                    "evaluator": {"score": 100, "verdict": "PASS"},
                    "followups": [
                        "Doanh Thu và số lượng bán của Panadol Extra theo từng kênh bán là bao nhiêu?"
                    ],
                },
                turn_id="vnd_alias_ui_test",
            )

        at = AppTest.from_function(_render_pharmacy_full_result)
        at.run(timeout=20)
        self.assertFalse(at.exception, msg=f"AppTest raised exception: {at.exception}")

        metric_blob = " | ".join(
            f"{getattr(m, 'label', '')} :: {getattr(m, 'value', '')} :: {getattr(m, 'delta', '')}"
            for m in at.metric
        )
        for expected_val in ("356,000 đ", "540,000 đ", "120,000 đ", "1.78 Tr đ"):
            self.assertIn(expected_val, metric_blob, msg=f"Missing {expected_val} in metrics: {metric_blob}")
        self.assertNotIn("$540,000", metric_blob)
        self.assertNotIn("$1.78", metric_blob)

        rendered_md = "\n".join(getattr(m, "value", "") for m in at.markdown)
        self.assertNotIn("$540,000", rendered_md)
        self.assertNotIn("$1.78", rendered_md)
        self.assertNotIn("▸ ", rendered_md)

    def test_extreme_comparison_prints_highest_lowest_and_difference(self) -> None:
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from server.engine.agent import (
            classify_expected_type,
            extract_extreme_comparison_intent,
            verify_sql_semantics,
        )
        from server.engine.sql_executor import SQLExecutionResult
        from server.analytics.heuristics import select_primary_insight_columns
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn

        q_main = "Phân tích sự chênh lệch doanh thu giữa nhóm cao nhất và nhóm thấp nhất"
        q_list = "Tôi muốn in ra danh sách cao nhất và thấp nhất rồi tính độ chênh lệch"
        q_top2 = "In ra 2 thuốc doanh thu cao nhất và 2 thuốc thấp nhất kèm chênh lệch"
        q_scalar_diff = "Doanh thu tháng 3/2026 chênh lệch bao nhiêu so với tháng 2/2026?"

        for q_ext in (q_main, q_list):
            an = classify_expected_type(q_ext)
            self.assertEqual(an.expected_type, "table")
            self.assertEqual(an.extreme_comparison, (1, 1, True))
            self.assertEqual(extract_extreme_comparison_intent(q_ext), (1, 1, True))

        an_top2 = classify_expected_type(q_top2)
        self.assertEqual(an_top2.expected_type, "table")
        self.assertEqual(an_top2.extreme_comparison, (2, 2, True))

        an_scalar = classify_expected_type(q_scalar_diff)
        self.assertEqual(an_scalar.expected_type, "number")
        self.assertIsNone(an_scalar.extreme_comparison)

        eng_ph, know_ph = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam"
        )
        try:
            bad_scalar_res = SQLExecutionResult(
                ok=True, sql="SELECT 300 AS chenh_lech", columns=["chenh_lech"], rows=[(300,)], row_count=1
            )
            sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                "SELECT 300 AS chenh_lech",
                bad_scalar_res,
                q_main,
                know_ph,
                classify_expected_type(q_main),
            )
            self.assertFalse(sem_ok)
            self.assertTrue(sem_fatal)
            self.assertIn("WITH grouped AS", sem_msg)

            # 1) Mocked LLM stubbornly emits scalar diff -> Guard #15 blocks & fallback produces full table
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value='{"status": "ok", "sql": "SELECT 300 AS chenh_lech"}',
            ):
                res = run_datamate_enhanced_turn(
                    user_query=q_main,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_ph,
                    lang="vi",
                )
            df_ph = res.get("df")
            self.assertIsNotNone(df_ph)
            self.assertEqual(len(df_ph), 2)
            self.assertEqual(df_ph.iloc[0]["ten_thuoc"], "Panadol Extra")
            self.assertEqual(df_ph.iloc[0]["nhom_xep_hang"], "Cao nhất")
            self.assertEqual(int(df_ph.iloc[0]["tong_doanh_thu"]), 540000)
            self.assertEqual(int(df_ph.iloc[0]["chenh_lech_cao_thap"]), 420000)
            self.assertEqual(df_ph.iloc[1]["ten_thuoc"], "Nước muối sinh lý")
            self.assertEqual(df_ph.iloc[1]["nhom_xep_hang"], "Thấp nhất")
            self.assertEqual(int(df_ph.iloc[1]["tong_doanh_thu"]), 120000)
            self.assertEqual(int(df_ph.iloc[1]["chenh_lech_cao_thap"]), 420000)

            exp = res.get("explanation", "")
            for tok in ("Panadol Extra", "540.000 VNĐ", "Nước muối sinh lý", "120.000 VNĐ", "420.000 VNĐ"):
                self.assertIn(tok, exp, msg=f"Missing '{tok}' in banner: {exp}")

            val_col, _ = select_primary_insight_columns(df_ph, q_main)
            self.assertEqual(val_col, "tong_doanh_thu")

            # 2) Sales-channel extreme comparison on nha_thuoc_an_tam
            q_ch = "Phân tích chênh lệch doanh thu giữa kênh cao nhất và kênh thấp nhất"
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value='{"status": "ok", "sql": "SELECT 300 AS chenh_lech"}',
            ):
                res_ch = run_datamate_enhanced_turn(
                    user_query=q_ch,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_ph,
                    lang="vi",
                )
            df_ch = res_ch.get("df")
            self.assertIsNotNone(df_ch)
            self.assertEqual(len(df_ch), 2)
            self.assertEqual(df_ch.iloc[0]["kenh_ban"], "Tại quầy")
            self.assertEqual(int(df_ch.iloc[0]["tong_doanh_thu"]), 1290000)
            self.assertEqual(df_ch.iloc[1]["kenh_ban"], "Zalo")
            self.assertEqual(int(df_ch.iloc[1]["tong_doanh_thu"]), 490000)
            self.assertEqual(int(df_ch.iloc[0]["chenh_lech_cao_thap"]), 800000)
        finally:
            eng_ph.dispose()

        # 3) On cafe_pho_viet, generic 'nhóm' automatically JOINs danhmucmon.nhom_mon
        eng_cf, know_cf = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet"
        )
        try:
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value='{"status": "ok", "sql": "SELECT 1 AS diff"}',
            ):
                res_cf = run_datamate_enhanced_turn(
                    user_query=q_main,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_cf,
                    lang="vi",
                )
            df_cf = res_cf.get("df")
            self.assertIsNotNone(df_cf)
            self.assertEqual(len(df_cf), 2)
            self.assertEqual(df_cf.iloc[0]["nhom_mon"], "Cà phê")
            self.assertEqual(int(df_cf.iloc[0]["tong_doanh_thu"]), 845000)
            self.assertEqual(df_cf.iloc[1]["nhom_mon"], "Trà trái cây")
            self.assertEqual(int(df_cf.iloc[1]["tong_doanh_thu"]), 417000)
            self.assertEqual(int(df_cf.iloc[0]["chenh_lech_cao_thap"]), 428000)
        finally:
            eng_cf.dispose()

        # 4) UI rendering via Streamlit AppTest (KPI cards, table, chart, Tab 2)
        def _render_extreme_cmp():
            import pandas as pd
            import streamlit as st
            from apps.web.ui.components import render_result

            st.session_state["lang"] = "vi"
            df_ext = pd.DataFrame(
                [
                    {
                        "ten_thuoc": "Panadol Extra",
                        "nhom_xep_hang": "Cao nhất",
                        "tong_doanh_thu": 540000,
                        "chenh_lech_cao_thap": 420000,
                    },
                    {
                        "ten_thuoc": "Nước muối sinh lý",
                        "nhom_xep_hang": "Thấp nhất",
                        "tong_doanh_thu": 120000,
                        "chenh_lech_cao_thap": 420000,
                    },
                ]
            )
            render_result(
                {
                    "query": "Phân tích sự chênh lệch doanh thu giữa nhóm cao nhất và nhóm thấp nhất",
                    "sql": "SELECT ten_thuoc, nhom_xep_hang, tong_doanh_thu, chenh_lech_cao_thap FROM hoa_don_ban",
                    "df": df_ext,
                    "insights": "",
                    "lang": "vi",
                    "evaluator": {"score": 100, "verdict": "PASS"},
                    "followups": [
                        "So sánh Doanh Thu bán thuốc theo từng kênh bán (Tại quầy, Zalo)?"
                    ],
                },
                turn_id="ext_cmp_ui_test",
            )

        at = AppTest.from_function(_render_extreme_cmp)
        at.run(timeout=20)
        self.assertFalse(at.exception, msg=f"AppTest raised exception: {at.exception}")

        metric_blob = " | ".join(
            f"{getattr(m, 'label', '')} :: {getattr(m, 'value', '')} :: {getattr(m, 'delta', '')}"
            for m in at.metric
        )
        for tok in ("Panadol Extra", "Nước muối sinh lý", "540,000 đ", "120,000 đ", "420,000 đ", "4.5x"):
            self.assertIn(tok, metric_blob, msg=f"Missing '{tok}' in KPI metrics: {metric_blob}")
        self.assertNotIn("$540,000", metric_blob)
        self.assertNotIn("$420,000", metric_blob)


if __name__ == "__main__":
    unittest.main()
