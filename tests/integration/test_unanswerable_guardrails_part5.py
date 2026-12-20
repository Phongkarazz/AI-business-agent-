"""Split test suite for test_unanswerable_guardrails (part 5)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart5(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_benchmark_average_entity_query_prints_revenue_with_entity_name(self) -> None:
        from unittest.mock import patch
        from server.engine.agent import (
            classify_expected_type,
            extract_benchmark_average_entity_intent,
            rewrite_ranked_entity_sql,
            verify_sql_semantics,
        )
        from server.engine.sql_executor import SQLExecutionResult
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn

        q_above = "Những tên thuốc nào có doanh thu vượt trên mức trung bình?"
        q_below = "Những tên thuốc nào có doanh thu dưới mức trung bình?"

        self.assertEqual(extract_benchmark_average_entity_intent(q_above), ">")
        self.assertEqual(extract_benchmark_average_entity_intent(q_below), "<")
        an_above = classify_expected_type(q_above)
        self.assertEqual(an_above.expected_type, "list")
        self.assertTrue(an_above.money_like)

        # 1) rewrite_ranked_entity_sql enriches both HAVING and CTE 1-column outer SELECTs
        rewritten_hav = rewrite_ranked_entity_sql(
            "SELECT ten_thuoc FROM hoa_don_ban WHERE trang_thai NOT IN ('Đã hủy', 'Trả lại') GROUP BY ten_thuoc HAVING SUM(doanh_thu) > 350000",
            q_above,
        )
        self.assertIn("ROUND_HALF_UP(SUM(doanh_thu), 0) AS tong_doanh_thu", rewritten_hav)

        rewritten_cte = rewrite_ranked_entity_sql(
            "WITH grouped AS (SELECT ten_thuoc, ROUND_HALF_UP(SUM(doanh_thu), 0) AS tong_doanh_thu FROM hoa_don_ban WHERE trang_thai NOT IN ('Đã hủy', 'Trả lại') GROUP BY ten_thuoc) SELECT ten_thuoc FROM grouped WHERE tong_doanh_thu > (SELECT AVG(tong_doanh_thu) FROM grouped) ORDER BY tong_doanh_thu DESC",
            q_above,
        )
        self.assertIn("SELECT ten_thuoc, tong_doanh_thu FROM grouped", rewritten_cte)

        eng_ph, know_ph = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam"
        )
        try:
            # 2) verify_sql_semantics rejects ungrouped 1-column query with duplicate Panadol Extra rows
            bad_ungrouped_sql = (
                "SELECT ten_thuoc FROM hoa_don_ban WHERE trang_thai = 'Hoàn tất' "
                "AND doanh_thu > (SELECT AVG(doanh_thu) FROM hoa_don_ban WHERE trang_thai = 'Hoàn tất')"
            )
            bad_ungrouped_res = SQLExecutionResult(
                ok=True,
                sql=bad_ungrouped_sql,
                columns=["ten_thuoc"],
                rows=[("Panadol Extra",), ("Men tiêu hóa Enterogermina",), ("Panadol Extra",), ("Vitamin C 500mg",)],
                row_count=4,
            )
            sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                bad_ungrouped_sql,
                bad_ungrouped_res,
                q_above,
                know_ph,
                an_above,
            )
            self.assertFalse(sem_ok)
            self.assertTrue(sem_fatal)
            self.assertIn("WITH grouped AS", sem_msg)
            self.assertIn("tong_doanh_thu", sem_msg)

            # 3) End-to-end turn even when LLM emits broken ungrouped 1-col SQL: repairs/falls back to 2-col grouped CTE
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value=f'{{"status": "ok", "sql": "{bad_ungrouped_sql}"}}',
            ):
                res_above = run_datamate_enhanced_turn(
                    user_query=q_above,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_ph,
                    lang="vi",
                )
            df_above = res_above.get("df")
            self.assertIsNotNone(df_above)
            self.assertEqual(list(df_above.columns), ["ten_thuoc", "tong_doanh_thu"])
            self.assertEqual(len(df_above), 3)
            self.assertEqual(df_above.iloc[0]["ten_thuoc"], "Panadol Extra")
            self.assertEqual(int(df_above.iloc[0]["tong_doanh_thu"]), 540000)
            self.assertEqual(df_above.iloc[1]["ten_thuoc"], "Men tiêu hóa Enterogermina")
            self.assertEqual(int(df_above.iloc[1]["tong_doanh_thu"]), 480000)
            self.assertEqual(df_above.iloc[2]["ten_thuoc"], "Vitamin C 500mg")
            self.assertEqual(int(df_above.iloc[2]["tong_doanh_thu"]), 475000)

            exp_above = res_above.get("explanation", "")
            for tok in (
                "Panadol Extra",
                "540.000 VNĐ",
                "Men tiêu hóa Enterogermina",
                "480.000 VNĐ",
                "Vitamin C 500mg",
                "475.000 VNĐ",
            ):
                self.assertIn(tok, exp_above, msg=f"Missing '{tok}' in banner: {exp_above}")

            # 4) Below-average query returns the 2 medicines < 356,000 VND with their revenues
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value=f'{{"status": "ok", "sql": "{bad_ungrouped_sql}"}}',
            ):
                res_below = run_datamate_enhanced_turn(
                    user_query=q_below,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_ph,
                    lang="vi",
                )
            df_below = res_below.get("df")
            self.assertIsNotNone(df_below)
            self.assertEqual(list(df_below.columns), ["ten_thuoc", "tong_doanh_thu"])
            self.assertEqual(len(df_below), 2)
            self.assertEqual(df_below.iloc[0]["ten_thuoc"], "Nước muối sinh lý")
            self.assertEqual(int(df_below.iloc[0]["tong_doanh_thu"]), 120000)
            self.assertEqual(df_below.iloc[1]["ten_thuoc"], "Si rô ho Bảo Thanh")
            self.assertEqual(int(df_below.iloc[1]["tong_doanh_thu"]), 165000)

            # 5) Verify Action Plan & Hypothesis Tree wording on both 2-col revenue df and 1-col fallback df
            from server.analytics.heuristics import generate_persona_action_plan

            plan_above = generate_persona_action_plan(df_above, persona="ceo", user_query=q_above, is_en=False)
            blob_above = " ".join(plan_above.get("kpis", [])) + " " + " ".join(
                f"{m.get('headline', '')} {m.get('brief_action', '')} {m.get('target_pill', '')} {m.get('detail_note', '')}"
                for m in plan_above.get("micro_actions", [])
            )
            for banned in (
                "Thực thể dẫn đầu",
                "thực thể dẫn đầu",
                "Nhóm dẫn đầu chiếm 100.0%",
                "xoay quanh mốc chuẩn trung bình",
                "chênh lệch tuyệt đối 1",
                "Đường cơ sở toàn hệ thống neo tại mốc",
                "theo chuẩn H1 & H2",
                "cắt giảm mặt hàng không hiệu quả",
            ):
                self.assertNotIn(banned, blob_above, msg=f"Found banned robotic phrase '{banned}' in: {blob_above}")
            for expected_tok in ("540,000 đ", "475,000 đ", "498,333 đ", "Mặt hàng đứng đầu"):
                self.assertIn(expected_tok, blob_above, msg=f"Missing '{expected_tok}' in: {blob_above}")

            # 6) Verify scalar import KPI summary has zero backslash '\$' and full Vietnamese diacritics ('Tổng Tiền Nhập', '840,000 đ')
            import pandas as pd
            from server.analytics.heuristics import escape_markdown_currency_symbols, split_insight_sections

            df_imp = pd.DataFrame([{"tong_tien_nhap": 840000, "tong_so_luong_nhap": 20}])
            sec_imp = split_insight_sections("", df=df_imp, user_query="Tổng tiền nhập thuốc và số lượng nhập", is_en=False)
            full_imp_text = f"{sec_imp.get('anomaly', '')}\n{sec_imp.get('hypothesis', '')}\n{sec_imp.get('action_plan', '')}"
            self.assertNotIn(r"\$", full_imp_text)
            self.assertNotIn("$840,000", full_imp_text)
            self.assertNotIn("Tổng Tiền Nhap", full_imp_text)
            self.assertIn("Tổng Tiền Nhập", full_imp_text)
            self.assertIn("Tổng Số Lượng Nhập", full_imp_text)
            self.assertIn("840,000 đ", full_imp_text)
            self.assertIn("42,000 đ/đơn vị", full_imp_text)
            self.assertEqual(escape_markdown_currency_symbols(r"Doanh thu \$840,000 và \_test\*"), "Doanh thu $840,000 và _test*")
        finally:
            eng_ph.dispose()

    def test_cafe_pho_viet_catalog_listing_and_spurious_date_guard(self) -> None:
        from unittest.mock import patch
        from server.engine.agent import (
            _match_requested_dimension_col,
            build_catalog_listing_sql_spec,
            classify_expected_type,
            extract_temporal_context,
            normalize_vn_question,
            strip_spurious_single_day_filter,
        )
        from server.engine.schema_context import ground_query_entities
        from server.engine.sql_executor import execute_sql_safe
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn

        # 1) Classification distinguishes catalog listing ('list') vs scalar total/count ('number')
        self.assertEqual(classify_expected_type("Danh sách những món thuộc nhóm Cà Phê").expected_type, "list")
        self.assertEqual(classify_expected_type("Các món thuộc nhóm món Cà phê").expected_type, "list")
        self.assertEqual(
            classify_expected_type("Tổng doanh thu của các món thuộc nhóm Cà phê là bao nhiêu?").expected_type,
            "number",
        )
        self.assertEqual(classify_expected_type("Có bao nhiêu món thuộc nhóm Cà phê?").expected_type, "number")

        eng_cf, know_cf = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet"
        )
        try:
            # 2) semantic_summary includes pure catalog tables (danhmucmon)
            self.assertIn("danhmucmon", know_cf.semantic_summary)

            # 3) Membership filter ('thuộc nhóm món Cà phê') must NOT force GROUP BY nhom_mon,
            #    while true grouping breakdowns ('Nhóm món nào...', 'theo từng nhóm món') still match
            self.assertIsNone(
                _match_requested_dimension_col(
                    normalize_vn_question("Các món thuộc nhóm món Cà phê"),
                    know_cf,
                )
            )
            self.assertIsNotNone(
                _match_requested_dimension_col(
                    normalize_vn_question("Nhóm món nào mang lại doanh thu cao nhất?"),
                    know_cf,
                )
            )
            self.assertIsNotNone(
                _match_requested_dimension_col(
                    normalize_vn_question("Tỷ lệ đóng góp thành tiền của từng nhóm món vào tổng số"),
                    know_cf,
                )
            )

            # 4) strip_spurious_single_day_filter removes unrequested equality date filters safely
            q_open = "Danh sách những món thuộc nhóm Cà Phê"
            an_open = classify_expected_type(q_open)
            w_open, ts_open, bd_open, _ = extract_temporal_context(q_open, "2026-10-06", None)
            an_open.temporal_windows = w_open
            an_open.temporal_summary = ts_open
            an_open.bounded_period = bd_open

            stripped_and = strip_spurious_single_day_filter(
                "SELECT dm.ten_mon, dm.don_gia FROM danhmucmon dm JOIN donhang dh ON dm.ten_mon = dh.ten_mon "
                "WHERE dm.nhom_mon = 'Cà phê' AND dh.ngay_ban = '2026-10-06';",
                q_open,
                an_open,
            )
            self.assertNotIn("2026-10-06", stripped_and)
            self.assertIn("dm.nhom_mon = 'Cà phê'", stripped_and)

            stripped_lone = strip_spurious_single_day_filter(
                "SELECT ten_mon, thanh_tien FROM donhang WHERE ngay_ban = '2026-10-06' ORDER BY ten_mon;",
                q_open,
                an_open,
            )
            self.assertNotIn("WHERE", stripped_lone.upper())
            self.assertNotIn("2026-10-06", stripped_lone)

            or_sql = "SELECT * FROM donhang WHERE trang_thai = 'Hoàn thành' OR ngay_ban = '2026-10-06';"
            self.assertEqual(strip_spurious_single_day_filter(or_sql, q_open, an_open), or_sql)

            q_today = "Hôm nay bán được những món nào?"
            an_today = classify_expected_type(q_today)
            w_t, ts_t, bd_t, _ = extract_temporal_context(q_today, "2026-10-06", None)
            an_today.temporal_windows = w_t
            an_today.temporal_summary = ts_t
            an_today.bounded_period = bd_t
            today_sql = "SELECT ten_mon, SUM(thanh_tien) FROM donhang WHERE ngay_ban = '2026-10-06' GROUP BY ten_mon;"
            self.assertEqual(strip_spurious_single_day_filter(today_sql, q_today, an_today), today_sql)

            # 5) build_catalog_listing_sql_spec queries danhmucmon directly with NORM_VN matching all 3 coffee items
            ents_cf = ground_query_entities(q_open, know_cf, max_matches=12)
            spec = build_catalog_listing_sql_spec(q_open, know_cf, an_open, ents_cf)
            self.assertIsNotNone(spec)
            self.assertEqual(spec["table"], "danhmucmon")
            self.assertIn("NORM_VN(", spec["suggested_sql"])
            res_spec = execute_sql_safe(know_cf.workspace.open_connection, spec["suggested_sql"], know_cf.valid_tables)
            self.assertTrue(res_spec.ok)
            self.assertEqual(
                sorted(r[0] for r in res_spec.rows),
                ["Bạc xỉu", "Cà phê muối", "Cà phê sữa đá"],
            )

            # Transactional ranking prompt must NOT trigger catalog-only spec
            q_tx = "Top 5 món có Doanh Thu cao nhất trong tháng 10/2026?"
            an_tx = classify_expected_type(q_tx)
            self.assertIsNone(build_catalog_listing_sql_spec(q_tx, know_cf, an_tx, ents_cf))

            # 6) End-to-end turn never blocks even if LLM emits wrong-case category + spurious date filter
            bad_cat_sql = (
                "SELECT dm.ten_mon, dm.don_gia FROM danhmucmon dm "
                "JOIN donhang dh ON dm.ten_mon = dh.ten_mon "
                "WHERE dm.nhom_mon = 'Cà Phê' AND dh.ngay_ban = '2026-10-06'"
            )
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value=f'{{"status": "ok", "sql": "{bad_cat_sql}"}}',
            ):
                res_cat = run_datamate_enhanced_turn(
                    user_query=q_open,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_cf,
                    lang="vi",
                )
            df_cat = res_cat.get("df")
            self.assertIsNotNone(df_cat)
            self.assertFalse(df_cat.empty)
            self.assertEqual(
                sorted(df_cat["ten_mon"].tolist()),
                ["Bạc xỉu", "Cà phê muối", "Cà phê sữa đá"],
            )
            exp_cat = res_cat.get("explanation", "")
            self.assertNotIn("từ chối", exp_cat.lower())
            self.assertNotIn("LỖI LỌC NGÀY THỪA", exp_cat)
            for item_tok in ("Bạc xỉu", "39.000 VNĐ", "Cà phê muối", "40.000 VNĐ", "Cà phê sữa đá", "35.000 VNĐ"):
                self.assertIn(item_tok, exp_cat, msg=f"Missing '{item_tok}' in banner: {exp_cat}")

            # 7) Single-item catalog category ('Đá xay' -> Matcha đá xay, 55,000 VNĐ) prints item + unit price cleanly
            q_ice = "Danh sách những món thuộc nhóm Đá xay"
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value='{"status": "ok", "sql": "SELECT ten_mon, nhom_mon, don_gia FROM danhmucmon WHERE NORM_VN(nhom_mon) = NORM_VN(\'Đá xay\');"}',
            ):
                res_ice = run_datamate_enhanced_turn(
                    user_query=q_ice,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_cf,
                    lang="vi",
                )
            df_ice = res_ice.get("df")
            self.assertIsNotNone(df_ice)
            self.assertEqual(df_ice["ten_mon"].tolist(), ["Matcha đá xay"])
            exp_ice = res_ice.get("explanation", "")
            self.assertIn("Matcha đá xay", exp_ice)
            self.assertIn("55.000 VNĐ", exp_ice)
        finally:
            eng_cf.dispose()


if __name__ == "__main__":
    unittest.main()
