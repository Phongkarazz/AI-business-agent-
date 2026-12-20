"""Split test suite for test_unanswerable_guardrails (part 3)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart3(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_missing_staff_and_gender_blocked_on_pos_databases(self) -> None:
        from server.engine.agent import check_preflight_unanswerable, classify_expected_type, verify_sql_semantics
        from server.engine.sql_executor import SQLExecutionResult
        from server.database.business_upload import build_datamate_workspace_engine, compose_connection_schema

        eng, know = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet")
        try:
            self.assertFalse(know.capabilities["has_staff"])
            self.assertFalse(know.capabilities["has_customer_gender"])
            schema = compose_connection_schema(auto_extract_schema(eng, force_refresh=True), "", know)

            for q in (
                "Có bao nhiêu nhân viên nữ?",
                "Có bao nhiêu nhân viên?",
                "Nhân viên nào bán chạy nhất?",
                "Mức lương trung bình của nhân viên là bao nhiêu?",
                "Khách hàng nữ mua cà phê nhiều nhất?",
            ):
                with self.subTest(blocked_query=q):
                    pre = check_preflight_unanswerable(q, know.data_max_date or "2026-10-06", know, classify_expected_type(q))
                    self.assertIsNotNone(pre)

                    # Even if preflight were skipped, verify_sql_semantics rejects substituted COUNT(*) FROM donhang!
                    dummy = SQLExecutionResult(ok=True, sql="", columns=["COUNT(*)"], rows=[(9,)], row_count=1)
                    sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                        "SELECT COUNT(*) FROM donhang WHERE trang_thai = 'Hoàn thành'",
                        dummy,
                        q,
                        know,
                        classify_expected_type(q),
                    )
                    self.assertFalse(sem_ok)
                    self.assertTrue(sem_fatal)
                    self.assertTrue(sem_msg)

                    # Legacy gap detector must also catch it
                    self.assertIsNotNone(detect_legacy_schema_gap(q, engine=eng, schema_context=schema, lang="vi"))

                    # End-to-end DataMate run_agent must block cleanly without invoking SQL
                    res_dm = run_agent(
                        user_query=q,
                        client=_QueuedOpenAIClient(['{"status": "ok", "sql": "SELECT COUNT(*) FROM donhang"}']),
                        provider="Ollama (Local AI Offline)",
                        model_name="qwen2.5-coder:3b",
                        engine=eng,
                        schema_context=schema,
                        dialect="SQLite",
                        lang="vi",
                        datamate_knowledge=know,
                    )
                    self.assertIsNone(res_dm.get("df"))
                    self.assertIsNone(res_dm.get("sql"))
                    self.assertEqual((res_dm.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")

            # Valid cafe revenue query mentioning 'năm' or 'số lượng' must NOT false-trigger staff/gender/salary
            for valid_q in (
                "Doanh thu và số lượng bán năm 2026 là bao nhiêu?",
                "Sản phẩm có doanh thu cao thứ 3 là sản phẩm nào",
            ):
                self.assertIsNone(
                    check_preflight_unanswerable(
                        valid_q,
                        know.data_max_date or "2026-10-06",
                        know,
                        classify_expected_type(valid_q),
                    ),
                    msg=valid_q,
                )
        finally:
            eng.dispose()

        # On Employees DB (has gender column), asking about female employees MUST pass legacy gap check
        self.assertIsNone(
            detect_legacy_schema_gap("Có bao nhiêu nhân viên nữ?", schema_context=self.employees_schema, lang="vi")
        )
        # On Awesome Chocolates (has people/Salesperson but NO gender column), asking female employees MUST block
        self.assertIsNotNone(
            detect_legacy_schema_gap(
                "Có bao nhiêu nhân viên nữ?",
                engine=self.demo_engine,
                schema_context=self.demo_schema,
                lang="vi",
            )
        )

    def test_datamate_followups_contextual_and_db_grounded_across_businesses(self) -> None:
        from server.engine.agent import (
            check_out_of_scope_or_irrelevant,
            check_preflight_unanswerable,
            classify_expected_type,
        )
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import build_datamate_suggested_questions

        legacy_static = {
            "Tổng Doanh Thu và số đơn hợp lệ trong tháng 10/2026 là bao nhiêu?",
            "Ngày nào có Doanh Thu cao nhất trong tháng 10/2026?",
        }

        # 1. Pharmacy DB (nha_thuoc_an_tam): follow-ups after top medicine revenue query
        eng_nt, know_nt = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam")
        try:
            df_nt = pd.DataFrame(
                [
                    {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                    {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                    {"ten_thuoc": "Nước muối sinh lý", "doanh_thu": 120000},
                ]
            )
            q_nt = "Top 10 loại thuốc có tổng doanh thu cao nhất"
            f_nt = build_datamate_suggested_questions(know_nt, lang="vi", user_query=q_nt, df=df_nt)
            self.assertGreaterEqual(len(f_nt), 2)
            self.assertLessEqual(len(f_nt), 3)
            self.assertFalse(any(q in legacy_static for q in f_nt), msg=f"Legacy static leak: {f_nt}")
            nt_joined = " | ".join(f_nt).lower()
            self.assertTrue(
                any(tok in nt_joined for tok in ("panadol extra", "kênh bán", "nhà cung cấp", "nhập thuốc")),
                msg=f"Expected contextual pharmacy follow-up, got: {f_nt}",
            )
            for cross_tok in ("nhóm món", "món", "vật liệu", "công nợ"):
                self.assertNotIn(cross_tok, nt_joined, msg=f"Cross-DB leakage ({cross_tok}) in: {f_nt}")
            for cand in f_nt:
                self.assertIsNone(check_out_of_scope_or_irrelevant(cand, know_nt), msg=cand)
                self.assertIsNone(
                    check_preflight_unanswerable(cand, know_nt.data_max_date or "2026-10-05", know_nt, classify_expected_type(cand)),
                    msg=cand,
                )
        finally:
            eng_nt.dispose()

        # 2. Cafe DB (cafe_pho_viet): follow-ups after top drink/dish revenue query
        eng_cf, know_cf = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet")
        try:
            df_cf = pd.DataFrame(
                [
                    {"ten_mon": "Trà đào cam sả", "doanh_thu": 495000},
                    {"ten_mon": "Cà phê sữa đá", "doanh_thu": 315000},
                ]
            )
            q_cf = "Top 5 món có doanh thu cao nhất"
            f_cf = build_datamate_suggested_questions(know_cf, lang="vi", user_query=q_cf, df=df_cf)
            self.assertGreaterEqual(len(f_cf), 2)
            self.assertLessEqual(len(f_cf), 3)
            cf_joined = " | ".join(f_cf).lower()
            for cross_tok in ("thuốc", "nhà cung cấp", "vật liệu", "công nợ"):
                self.assertNotIn(cross_tok, cf_joined, msg=f"Cross-DB leakage ({cross_tok}) in: {f_cf}")
            for cand in f_cf:
                self.assertIsNone(check_out_of_scope_or_irrelevant(cand, know_cf), msg=cand)
                self.assertIsNone(
                    check_preflight_unanswerable(cand, know_cf.data_max_date or "2026-10-06", know_cf, classify_expected_type(cand)),
                    msg=cand,
                )
        finally:
            eng_cf.dispose()

        # 3. Building materials DB (vlxd_minh_phat): blocked/starter follow-ups (df=None)
        eng_vl, know_vl = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "vlxd_minh_phat")
        try:
            f_vl = build_datamate_suggested_questions(know_vl, lang="vi", user_query="Hôm nay có mưa không?", df=None)
            self.assertGreaterEqual(len(f_vl), 2)
            self.assertLessEqual(len(f_vl), 3)
            vl_joined = " | ".join(f_vl).lower()
            self.assertTrue(
                "vật liệu" in vl_joined or "công nợ" in vl_joined,
                msg=f"Expected VLXD concepts in follow-ups, got: {f_vl}",
            )
            for cross_tok in ("thuốc", "món"):
                self.assertNotIn(cross_tok, vl_joined, msg=f"Cross-DB leakage ({cross_tok}) in: {f_vl}")
            for cand in f_vl:
                self.assertIsNone(check_out_of_scope_or_irrelevant(cand, know_vl), msg=cand)
                self.assertIsNone(
                    check_preflight_unanswerable(cand, know_vl.data_max_date or "2026-10-05", know_vl, classify_expected_type(cand)),
                    msg=cand,
                )
        finally:
            eng_vl.dispose()

    def test_insight_and_action_plan_no_decorative_emojis_and_vnd_currency(self) -> None:
        import re
        from server.analytics.heuristics import (
            extract_selectable_units,
            generate_hypothesis_tree,
            generate_persona_action_plan,
            split_insight_sections,
        )

        df = pd.DataFrame(
            [
                {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                {"ten_thuoc": "Efferalgan 500mg", "doanh_thu": 320000},
                {"ten_thuoc": "Berberin", "doanh_thu": 210000},
                {"ten_thuoc": "Nước muối sinh lý", "doanh_thu": 120000},
            ]
        )
        q = "Top 10 loại thuốc có tổng doanh thu cao nhất"

        sections = split_insight_sections("", df, user_query=q, is_en=False)
        ht = generate_hypothesis_tree(df, user_query=q, is_en=False)
        units = extract_selectable_units(df, user_query=q, is_en=False)
        ceo_plan = generate_persona_action_plan(df, persona="ceo", user_query=q, is_en=False)
        lead_plan = generate_persona_action_plan(
            df,
            persona="lead",
            user_query=q,
            is_en=False,
            target_unit="Nước muối sinh lý",
        )

        combined = "\n".join([repr(sections), repr(ht), repr(units), repr(ceo_plan), repr(lead_plan)])
        self.assertIsNone(
            re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", combined),
            msg=f"Unexpected decorative emojis found in insight/action outputs",
        )
        self.assertIn("540,000 đ", combined)
        self.assertIn("120,000 đ", combined)
        self.assertNotIn("$540,000", combined)
        self.assertNotIn("$120,000", combined)
        self.assertNotIn("ĐỒNG TAC ĐỘNG", combined)

    def test_phase2_vietnamese_sme_language_and_product_entity_detection(self) -> None:
        import re
        from server.analytics.heuristics import (
            detect_analysis_entity_type,
            extract_selectable_units,
            generate_hypothesis_tree,
            generate_persona_action_plan,
        )

        # Product entity detection across Vietnamese SME schemas vs time_series protection on 'month'
        self.assertEqual(
            detect_analysis_entity_type(pd.DataFrame([{"ten_thuoc": "Panadol Extra", "doanh_thu": 540000}])),
            "product",
        )
        self.assertEqual(
            detect_analysis_entity_type(pd.DataFrame([{"ten_mon": "Trà đào cam sả", "doanh_thu": 495000}])),
            "product",
        )
        self.assertEqual(
            detect_analysis_entity_type(pd.DataFrame([{"nhom_mon": "Trà", "doanh_thu": 495000}])),
            "product",
        )
        self.assertEqual(
            detect_analysis_entity_type(pd.DataFrame([{"ten_vl": "Xi măng Hà Tiên", "doanh_thu": 1200000}])),
            "product",
        )
        self.assertEqual(
            detect_analysis_entity_type(pd.DataFrame([{"month": "2026-10", "doanh_thu": 100000}])),
            "time_series",
        )

        df = pd.DataFrame(
            [
                {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                {"ten_thuoc": "Efferalgan 500mg", "doanh_thu": 320000},
                {"ten_thuoc": "Berberin", "doanh_thu": 210000},
                {"ten_thuoc": "Nước muối sinh lý", "doanh_thu": 120000},
            ]
        )
        q = "Top 10 loại thuốc có tổng doanh thu cao nhất"

        ht = generate_hypothesis_tree(df, user_query=q, is_en=False)
        self.assertEqual(ht.get("entity_type"), "product")
        self.assertTrue(ht.get("summary_takeaway"))

        units = extract_selectable_units(df, user_query=q, is_en=False)
        ceo_plan = generate_persona_action_plan(df, persona="ceo", user_query=q, is_en=False)
        lead_plan = generate_persona_action_plan(
            df,
            persona="lead",
            user_query=q,
            is_en=False,
            target_unit="Nước muối sinh lý",
        )

        combined = "\n".join([repr(ht), repr(units), repr(ceo_plan), repr(lead_plan)])
        self.assertIsNone(
            re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", combined),
            msg="Phase 2 Vietnamese outputs must remain free of decorative emojis.",
        )

        jargon_tokens = [
            "Macro P&L", "KAM", "Planogram", "Portfolio De-risking", "Category Manager",
            "Trade Marketing", "Trade Activation", "Safety Stock", "Fill-rate",
            "Weekly Pacing", "Hero SKU", "Playbook", "Pipeline", "ESG", "Meritocracy",
            "SOP", "SKU", "AOV", "ROI", "B2B", "CEO / CFO",
        ]
        for tok in jargon_tokens:
            self.assertNotIn(tok, combined, msg=f"Corporate jargon '{tok}' leaked into SME Vietnamese output")

    def test_phase2_progressive_disclosure_render_insight_cards(self) -> None:
        from streamlit.testing.v1 import AppTest

        def _render_pharmacy_insights():
            import pandas as pd
            from apps.web.ui.components import render_insight_cards

            df_ph = pd.DataFrame(
                [
                    {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                    {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                    {"ten_thuoc": "Efferalgan 500mg", "doanh_thu": 320000},
                    {"ten_thuoc": "Berberin", "doanh_thu": 210000},
                    {"ten_thuoc": "Nước muối sinh lý", "doanh_thu": 120000},
                ]
            )
            render_insight_cards(
                "",
                df=df_ph,
                is_en=False,
                user_query="Top 10 loại thuốc có tổng doanh thu cao nhất",
                turn_id="phase2_test",
            )

        at = AppTest.from_function(_render_pharmacy_insights)
        at.run(timeout=15)
        self.assertFalse(at.exception, msg=f"AppTest raised exception: {at.exception}")

        # Tier 2: Both deep-dive expanders exist and default to collapsed (expanded=False)
        self.assertEqual(len(at.expander), 2)
        for exp in at.expander:
            self.assertFalse(exp.proto.expanded)

        # Tier 1 controls: 2 selectboxes, friendly Vietnamese labels, no Macro P&L
        self.assertGreaterEqual(len(at.selectbox), 2)
        self.assertIn("Chủ cửa hàng / Quản lý chung", at.selectbox[0].options)
        all_opts_str = " | ".join(str(o) for sb in at.selectbox for o in sb.options)
        self.assertNotIn("Macro P&L", all_opts_str)

        # Pick 'Nước muối sinh lý' directly in Dropdown 2 without switching Dropdown 1
        unit_sb = at.selectbox[1]
        target_opt = next((opt for opt in unit_sb.options if "Nước muối sinh lý" in opt), None)
        self.assertIsNotNone(target_opt, msg=f"Expected 'Nước muối sinh lý' in unit options: {unit_sb.options}")
        unit_sb.select(target_opt).run(timeout=15)
        self.assertFalse(at.exception, msg=f"AppTest raised exception after selecting unit: {at.exception}")

        rendered_md = "\n".join(getattr(m, "value", "") for m in at.markdown)
        self.assertIn("Nước muối sinh lý", rendered_md)


if __name__ == "__main__":
    unittest.main()
