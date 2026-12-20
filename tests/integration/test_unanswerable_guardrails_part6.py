"""Split test suite for test_unanswerable_guardrails (part 6)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart6(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_two_part_entity_plus_metric_sanofi_and_other_dbs(self) -> None:
        from unittest.mock import patch

        from server.engine.agent import (
            classify_expected_type,
            verify_sql_semantics,
        )
        from server.engine.schema_context import ground_query_entities
        from server.engine.sql_executor import execute_sql_safe
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn

        eng_nt, know_nt = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "nha_thuoc_an_tam"
        )
        try:
            q_sanofi = "Nhà cung cấp Sanofi VN đã nhập những loại thuốc nào và tổng tiền nhập là bao nhiêu?"
            an = classify_expected_type(q_sanofi)
            self.assertEqual(an.expected_type, "table")
            self.assertTrue(an.money_like)

            ents = ground_query_entities(q_sanofi, know_nt, max_matches=12)

            # 1) Semantic guard MUST reject scalar-only SQL that omits medicine name
            scalar_sql = (
                "SELECT ROUND_HALF_UP(SUM(so_luong_nhap * gia_nhap), 0) AS tong_tien_nhap "
                "FROM phieu_nhap_thuoc WHERE NORM_VN(nha_cung_cap) = NORM_VN('Sanofi VN');"
            )
            res_scalar = execute_sql_safe(know_nt.workspace.open_connection, scalar_sql, know_nt.valid_tables)
            self.assertTrue(res_scalar.ok)
            sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                scalar_sql, res_scalar, q_sanofi, know_nt, an, entity_matches=ents
            )
            self.assertFalse(sem_ok)
            self.assertTrue(sem_fatal)
            self.assertIn("ten_thuoc", sem_msg)

            # 2) Semantic guard MUST also reject 2-numeric-col SQL still dropping ten_thuoc
            two_num_sql = (
                "SELECT SUM(so_luong_nhap) AS tong_sl, ROUND_HALF_UP(SUM(so_luong_nhap * gia_nhap), 0) AS tong_tien_nhap "
                "FROM phieu_nhap_thuoc WHERE NORM_VN(nha_cung_cap) = NORM_VN('Sanofi VN');"
            )
            res_2num = execute_sql_safe(know_nt.workspace.open_connection, two_num_sql, know_nt.valid_tables)
            sem_ok2, _, sem_fatal2 = verify_sql_semantics(
                two_num_sql, res_2num, q_sanofi, know_nt, an, entity_matches=ents
            )
            self.assertFalse(sem_ok2)
            self.assertTrue(sem_fatal2)

            # 3) Full turn with mock LLM outputting scalar-only SQL recovers via deterministic fallback
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value=f'{{"status": "ok", "sql": "{scalar_sql}"}}',
            ):
                turn = run_datamate_enhanced_turn(
                    user_query=q_sanofi,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_nt,
                    lang="vi",
                )
            df_out = turn.get("df")
            self.assertIsNotNone(df_out)
            self.assertFalse(df_out.empty)
            self.assertIn("ten_thuoc", df_out.columns)
            self.assertIn("tong_tien_nhap", df_out.columns)
            self.assertEqual(df_out["ten_thuoc"].tolist(), ["Men tiêu hóa Enterogermina"])
            self.assertEqual(int(round(float(df_out["tong_tien_nhap"].iloc[0]))), 1150000)
            exp = turn.get("explanation", "")
            self.assertIn("Men tiêu hóa Enterogermina", exp)
            self.assertIn("1.150.000 VNĐ", exp)
        finally:
            eng_nt.dispose()

    def test_no_unprovable_hypothesis_scores_or_h3_rejection(self) -> None:
        from server.analytics.heuristics import generate_hypothesis_tree, generate_persona_action_plan

        dfs = [
            (
                pd.DataFrame(
                    [
                        {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                        {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                        {"ten_thuoc": "Enterogermina", "doanh_thu": 120000},
                    ]
                ),
                "Top 5 loại thuốc có Doanh Thu bán ra cao nhất trong tháng 10/2026?",
            ),
            (
                pd.DataFrame(
                    [
                        {"ngay": "2026-10-01", "doanh_thu": 420000},
                        {"ngay": "2026-10-02", "doanh_thu": 680000},
                        {"ngay": "2026-10-03", "doanh_thu": 510000},
                    ]
                ),
                "Xu hướng doanh thu theo từng ngày",
            ),
            (
                pd.DataFrame([{"tong_doanh_thu": 1610000}]),
                "Tổng doanh thu là bao nhiêu?",
            ),
        ]

        banned_tokens = (
            "bác bỏ qua data",
            "rejected by data",
            "độ chính xác",
            "điểm ưu tiên",
            "điểm tác động",
            "/100",
            "4/100",
            "giả thuyết 3",
            "hypothesis 3",
            "h3",
        )

        for df_sample, q_sample in dfs:
            for lang_flag in (False, True):
                tree = generate_hypothesis_tree(df_sample, user_query=q_sample, is_en=lang_flag)
                branches = tree.get("branches", [])
                self.assertTrue(len(branches) >= 1)
                for b in branches:
                    self.assertNotEqual(b.get("status"), "REJECTED")
                    self.assertNotEqual(b.get("id"), "H3")
                    self.assertNotIn("confidence", b)
                    self.assertNotIn("priority_score", b)
                    self.assertNotIn("impact", b)
                blob_tree = f"{tree}".lower()
                for tok in banned_tokens:
                    self.assertNotIn(tok, blob_tree, msg=f"Forbidden '{tok}' leaked in tree ({q_sample})")

                for role in ("ceo", "lead"):
                    plan = generate_persona_action_plan(df_sample, persona=role, user_query=q_sample, is_en=lang_flag)
                    blob_plan = f"{plan}".lower()
                    for tok in banned_tokens:
                        self.assertNotIn(tok, blob_plan, msg=f"Forbidden '{tok}' leaked in {role} plan ({q_sample})")

        comp_src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((PROJECT_ROOT / "apps" / "web" / "ui" / "components").glob("*.py")))
        self.assertNotIn("Loại trừ", comp_src)
        self.assertNotIn("Ưu tiên: {prio_score}/100", comp_src)
        self.assertNotIn("Độ chính xác", comp_src)
        self.assertNotIn("3 giả thuyết đối chứng", comp_src)

    def test_sidebar_and_saved_templates_ui_hygiene(self) -> None:
        sidebar_src = (PROJECT_ROOT / "apps" / "web" / "ui" / "sidebar.py").read_text(encoding="utf-8")
        onboarding_src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((PROJECT_ROOT / "apps" / "web" / "ui" / "onboarding").glob("*.py")))
        evo_src = (PROJECT_ROOT / "apps" / "web" / "ui" / "evolution_dashboard.py").read_text(encoding="utf-8")
        i18n_src = "\n".join(
            p.read_text(encoding="utf-8")
            for p in sorted((PROJECT_ROOT / "server" / "shared" / "i18n").glob("*.py"))
        )

        # 1) Sidebar must NOT show Vòng Lặp Tiến Hóa button
        self.assertNotIn("sidebar_btn_toggle_evo", sidebar_src)
        self.assertNotIn("sidebar_btn_evolution", sidebar_src)

        # 2) Settings must expose Mẫu truy vấn đã lưu button
        self.assertIn("btn_onboarding_open_templates", onboarding_src)
        self.assertIn("Mẫu truy vấn đã lưu", onboarding_src)

        # 3) No internal dev/ML jargon in saved templates UI & i18n
        for jargon in (
            "Tier 2 Online Learning",
            "Two-Tier Feedback Loop",
            "Dynamic Few-Shot",
            "APIGen",
            "SELF-EVOLVING ACTIVE",
            "Vòng Lặp Tiến Hóa",
            "SELF-EVOLUTION LOOP",
        ):
            self.assertNotIn(jargon, evo_src, msg=f"Jargon '{jargon}' still in evolution_dashboard.py")
            self.assertNotIn(jargon, i18n_src, msg=f"Jargon '{jargon}' still in i18n.py")

    def test_multiturn_followup_anti_repeat_and_diversity(self) -> None:
        from server.engine.agent import (
            check_out_of_scope_or_irrelevant,
            check_preflight_unanswerable,
            classify_expected_type,
        )
        from server.engine.sql_executor import norm_vn
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import build_datamate_suggested_questions

        for db_dir, starter_q, init_df in (
            (
                "nha_thuoc_an_tam",
                "Top 5 loại thuốc có Doanh Thu bán ra cao nhất trong tháng 10/2026?",
                pd.DataFrame(
                    [
                        {"ten_thuoc": "Panadol Extra", "doanh_thu": 540000},
                        {"ten_thuoc": "Vitamin C 500mg", "doanh_thu": 475000},
                        {"ten_thuoc": "Men tiêu hóa Enterogermina", "doanh_thu": 115000},
                    ]
                ),
            ),
            (
                "cafe_pho_viet",
                "Top 5 món có Doanh Thu cao nhất trong tháng 10/2026?",
                pd.DataFrame(
                    [
                        {"ten_mon": "Trà đào cam sả", "doanh_thu": 495000},
                        {"ten_mon": "Cà phê sữa đá", "doanh_thu": 315000},
                        {"ten_mon": "Bạc xỉu", "doanh_thu": 195000},
                    ]
                ),
            ),
        ):
            eng, know = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / db_dir)
            try:
                asked = [starter_q]
                seen_fup_norms = {norm_vn(starter_q)}
                all_generated: list[str] = []
                cur_q = starter_q
                cur_df = init_df
                for turn_idx in range(6):
                    fups = build_datamate_suggested_questions(
                        know,
                        lang="vi",
                        user_query=cur_q,
                        df=cur_df if turn_idx == 0 else None,
                        asked_queries=asked,
                    )
                    self.assertGreaterEqual(len(fups), 2, msg=f"{db_dir} turn {turn_idx}: {fups}")
                    self.assertLessEqual(len(fups), 3)
                    for q_s in fups:
                        self.assertIsNone(check_out_of_scope_or_irrelevant(q_s, know), msg=q_s)
                        self.assertIsNone(
                            check_preflight_unanswerable(
                                q_s,
                                know.data_max_date or "2026-10-06",
                                know,
                                classify_expected_type(q_s),
                            ),
                            msg=q_s,
                        )
                        self.assertNotIn(
                            norm_vn(q_s),
                            {norm_vn(a) for a in asked},
                            msg=f"{db_dir} turn {turn_idx} repeated already-asked question: {q_s}",
                        )
                    all_generated.extend(fups)
                    # Simulate user clicking the first suggestion next turn
                    next_pick = fups[0]
                    self.assertNotIn(norm_vn(next_pick), seen_fup_norms)
                    seen_fup_norms.add(norm_vn(next_pick))
                    asked.append(next_pick)
                    cur_q = next_pick

                # Across 6 turns, suggestions must span multiple distinct business angles (not repetitive)
                unique_norm_count = len({norm_vn(x) for x in all_generated})
                self.assertGreaterEqual(
                    unique_norm_count,
                    8,
                    msg=f"Expected high question diversity across 6 turns on {db_dir}, got {unique_norm_count}: {all_generated}",
                )
            finally:
                eng.dispose()

    def test_daily_trend_zero_fill_kpi_label_and_vnd_line_chart(self) -> None:
        from unittest.mock import patch

        from server.analytics.heuristics import ensure_continuous_daily_series
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn
        from apps.web.visualization.charts import render_smart_chart

        eng_cf, know_cf = build_datamate_workspace_engine(
            PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet"
        )
        try:
            q_daily = "Xu hướng Doanh Thu của Cà phê sữa đá theo từng ngày trong tháng 10/2026?"
            sql_daily = (
                "SELECT ngay_ban, ROUND_HALF_UP(SUM(thanh_tien), 0) AS doanh_thu "
                "FROM donhang "
                "WHERE NORM_VN(ten_mon) = NORM_VN('Cà phê sữa đá') "
                "AND trang_thai = 'Hoàn thành' "
                "AND ngay_ban BETWEEN '2026-10-01' AND '2026-10-31' "
                "GROUP BY ngay_ban ORDER BY ngay_ban ASC;"
            )
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value=f'{{"status": "ok", "sql": "{sql_daily}"}}',
            ):
                res_daily = run_datamate_enhanced_turn(
                    user_query=q_daily,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know_cf,
                    lang="vi",
                )

            df_daily = res_daily.get("df")
            self.assertIsNotNone(df_daily)
            # All 6 continuous days in active operating window (2026-10-01..2026-10-06), NOT just 3 rows or 31 future days
            self.assertEqual(
                df_daily["ngay_ban"].tolist(),
                [
                    "2026-10-01",
                    "2026-10-02",
                    "2026-10-03",
                    "2026-10-04",
                    "2026-10-05",
                    "2026-10-06",
                ],
            )
            self.assertEqual(
                [int(round(v)) for v in df_daily["doanh_thu"].tolist()],
                [105000, 0, 175000, 0, 0, 210000],
            )
            exp = res_daily.get("explanation", "")
            for zero_day in ("2026-10-02", "2026-10-04", "2026-10-05"):
                self.assertIn(zero_day, exp)

            # Peak-day query must NOT be padded with 0-revenue days
            df_peak = pd.DataFrame([{"ngay_ban": "2026-10-06", "doanh_thu": 210000}])
            self.assertEqual(
                len(
                    ensure_continuous_daily_series(
                        df_peak,
                        user_query="Ngày nào có Doanh Thu cao nhất trong tháng 10/2026?",
                        min_date="2026-10-01",
                        max_date="2026-10-06",
                    )
                ),
                1,
            )

            # UI KPI label check: must NOT default time-series dimension to "Department" / "Số phòng ban"
            comp_src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((PROJECT_ROOT / "apps" / "web" / "ui" / "components").glob("*.py")))
            self.assertNotIn('_dim_col = label_cols[0] if label_cols else "Department"', comp_src)
            self.assertIn('"Số ngày"', comp_src)

            # Line chart currency check: must format VND ("đ"), NOT "$", and avoid inf% on 0->positive jump
            captured_figs = []
            with patch("apps.web.visualization.charts.st.plotly_chart", side_effect=lambda fig, **kw: captured_figs.append(fig)), \
                 patch("apps.web.visualization.charts.st.caption"):
                render_smart_chart(df_daily, "Tự động", "test_daily_vnd", user_query=q_daily)
            self.assertTrue(captured_figs, "Expected render_smart_chart to produce a Plotly figure")
            fig = captured_figs[0]
            yaxis_prefix = getattr(fig.layout.yaxis, "tickprefix", "") or ""
            yaxis_suffix = getattr(fig.layout.yaxis, "ticksuffix", "") or ""
            self.assertNotEqual(yaxis_prefix, "$")
            self.assertIn("đ", yaxis_suffix)
            hover_blob = " ".join(str(x) for x in (getattr(fig.data[0], "text", None) or []))
            self.assertNotIn("$", hover_blob)
            self.assertNotIn("inf%", hover_blob.lower())
            self.assertIn("đ", hover_blob)
        finally:
            eng_cf.dispose()


if __name__ == "__main__":
    unittest.main()
