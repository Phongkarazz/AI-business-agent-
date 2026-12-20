"""Split test suite for test_veraxus_step1_integration (part 1)."""

import unittest
from tests.integration._test_veraxus_step1_integration_shared import *  # noqa: F401,F403
from tests.integration._test_veraxus_step1_integration_shared import _TestVeraxusStep1IntegrationBase


class TestVeraxusStep1IntegrationPart1(_TestVeraxusStep1IntegrationBase, unittest.TestCase):
    def test_upload_save_build_engine_and_udfs(self) -> None:
        files = [
            _FakeUploadFile("orders.csv", (self._ws_dir / "orders.csv").read_bytes()),
            _FakeUploadFile("README.md", (self._ws_dir / "README.md").read_bytes()),
        ]
        saved_dir = save_uploaded_business_files(files, workspace_name=self._upload_slug)
        self.assertTrue((saved_dir / "orders.csv").exists())

        engine, knowledge = build_datamate_workspace_engine(saved_dir, force_rebuild=True)
        self.assertIsNotNone(knowledge)
        self.assertEqual(knowledge.data_max_date, "2026-10-04")
        self.assertTrue(knowledge.order_status_targets)
        self.assertIn("completed", knowledge.order_status_targets[0]["valid_values"])

        df_norm, is_truncated = read_sql_capped(
            "SELECT SUM(total_amount) AS rev, ROUND_HALF_UP(AVG(total_amount), 0) AS avg_rev "
            "FROM orders WHERE status = 'completed' AND NORM_VN(customer_name) = 'nguyen van an'",
            engine,
        )
        self.assertFalse(is_truncated)
        self.assertEqual(len(df_norm), 1)
        self.assertEqual(int(df_norm.iloc[0]["rev"]), 3600000)
        engine.dispose()

    def test_resolve_demo_engines_and_compose_schema(self) -> None:
        eng_yen, kn_yen, dial_yen, desc_yen, is_demo_yen = resolve_database_connection(
            use_demo=True,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="yen_sao_db",
            use_ssl=False,
        )
        self.assertEqual(dial_yen, "SQLite")
        self.assertEqual(desc_yen, "SQLite Yến Sào Demo")
        self.assertTrue(is_demo_yen)
        self.assertIsNotNone(kn_yen)
        df_udf, is_trunc_yen = read_sql_capped("SELECT NORM_VN('Yến Sào') AS norm_val", eng_yen)
        self.assertFalse(is_trunc_yen)
        self.assertEqual(df_udf.iloc[0]["norm_val"], "yen sao")
        # Shared via build_demo_engine cache; do not dispose mid-process.

        eng_choc, kn_choc, dial_choc, desc_choc, is_demo_choc = resolve_database_connection(
            use_demo=True,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="demo_sqlite",
            use_ssl=False,
        )
        self.assertEqual(dial_choc, "SQLite")
        self.assertEqual(desc_choc, "SQLite In-Memory Demo")
        self.assertTrue(is_demo_choc)
        self.assertIsNone(kn_choc)
        df_choc, is_trunc_choc = read_sql_capped("SELECT ROUND_HALF_UP(2.5, 0) AS r", eng_choc)
        self.assertFalse(is_trunc_choc)
        self.assertEqual(float(df_choc.iloc[0]["r"]), 3.0)
        # Shared via build_demo_engine cache; disposing StaticPool wipes in-memory tables.

        composed = compose_connection_schema("CREATE TABLE orders (id INT);", "Ghi chú riêng", kn_yen)
        self.assertIn("GHI CHÚ NGHIỆP VỤ BỔ SUNG", composed)
        self.assertIn("DATAMATE SEMANTIC KNOWLEDGE", composed)

    def test_augment_vietnamese_temporal_helper(self) -> None:
        teencode_q = augment_vietnamese_query_with_temporal("hnay dthu bnhieu")
        self.assertIn("Chuẩn hoá ý định tiếng Việt", teencode_q)
        eng_q = "Show monthly revenue trend"
        self.assertEqual(augment_vietnamese_query_with_temporal(eng_q), eng_q)

    def test_run_agent_preflight_unanswerable_returns_clean_governance_notice(self) -> None:
        engine, knowledge, *_ = resolve_database_connection(
            use_demo=False,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="shop_ws",
            use_ssl=False,
            custom_workspace_dir=str(self._ws_dir),
        )
        client = _QueuedOpenAIClient([])  # Must not be called at all
        res = run_agent(
            user_query="Lãi ròng theo giá vốn hôm nay là bao nhiêu?",
            client=client,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=engine,
            schema_context="",
            dialect="SQLite",
            datamate_knowledge=knowledge,
        )
        self.assertEqual(len(client.calls), 0)
        self.assertTrue(res.get("is_datamate_turn"))
        self.assertIsNone(res.get("error"))
        self.assertIsNone(res.get("df"))
        self.assertIn("🛡️", res.get("explanation", ""))
        self.assertEqual(res.get("evaluator", {}).get("verdict"), "UNANSWERABLE_BLOCKED")
        engine.dispose()

    def test_run_agent_repairs_flawed_sql_and_returns_bi_result(self) -> None:
        engine, knowledge, *_ = resolve_database_connection(
            use_demo=False,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="shop_ws",
            use_ssl=False,
            custom_workspace_dir=str(self._ws_dir),
        )
        bad_json = json.dumps(
            {
                "answerable": True,
                "sql": "SELECT SUM(total_amount) AS rev FROM orders",  # Missing status filter on revenue!
            }
        )
        good_json = json.dumps(
            {
                "answerable": True,
                "sql": (
                    "SELECT product_name, SUM(total_amount) AS doanh_thu, COUNT(*) AS so_don "
                    "FROM orders WHERE status = 'completed' "
                    "GROUP BY product_name ORDER BY doanh_thu DESC"
                ),
            }
        )
        client = _QueuedOpenAIClient([bad_json, good_json])
        res = run_agent(
            user_query="dthu theo tung san pham ban dc hnay va trong thang",
            client=client,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=engine,
            schema_context="",
            dialect="SQLite",
            enable_self_check=True,
            enable_auto_insights=True,
            datamate_knowledge=knowledge,
        )
        self.assertIsNone(res.get("error"))
        self.assertTrue(res.get("is_datamate_turn"))
        self.assertEqual(len(client.calls), 2)
        self.assertIsNotNone(res.get("df"))
        self.assertEqual(len(res["df"]), 3)
        self.assertIn("status = 'completed'", res.get("sql", ""))
        self.assertEqual(res.get("evaluator", {}).get("verdict"), "PASS")
        self.assertTrue(res.get("insights"))
        self.assertTrue(res.get("followups"))
        self.assertIn("planner", res.get("agent_trace", {}))
        self.assertIn("schema_linking", res.get("agent_trace", {}))
        self.assertIn("executor", res.get("agent_trace", {}))
        engine.dispose()

    def test_teencode_queries_not_misclassified_as_conversational(self) -> None:
        from server.analytics.heuristics import is_non_data_conversational

        for q in ("dthu hnay bnhiu", "món nào bán chạy", "công nợ khách"):
            self.assertFalse(is_non_data_conversational(q, schema_context=""))
        self.assertTrue(is_non_data_conversational("Tôi bị ốm rồi", schema_context=""))

    def test_ground_query_entities_ignores_generic_query_nouns(self) -> None:
        from server.engine.schema_context import ground_query_entities

        ws_dir = self._tmp_dir / "yen_sao_ws"
        ws_dir.mkdir(parents=True, exist_ok=True)
        (ws_dir / "don_hang.csv").write_text(
            "ma_don,ngay,ten_san_pham,thanh_tien,trang_thai\n"
            "1,2026-10-01,Yến chưng sẵn,500000,Hoàn thành\n"
            "2,2026-10-02,Tổ yến thô,1800000,Hoàn thành\n",
            encoding="utf-8",
        )
        engine, knowledge, *_ = resolve_database_connection(
            use_demo=False,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="yen_sao_ws",
            use_ssl=False,
            custom_workspace_dir=str(ws_dir),
        )
        matches = ground_query_entities("Tổng doanh thu các sản phẩm yến sào", knowledge)
        matched_vals = [val for _, _, val in matches]
        self.assertNotIn("Yến chưng sẵn", matched_vals)
        engine.dispose()

    def test_verify_sql_semantics_guards_and_repair_join_hints(self) -> None:
        from server.engine.agent import (
            DataMateAgent,
            QuestionAnalysis,
            verify_sql_semantics,
        )
        from server.engine.schema_context import ground_query_entities
        from server.engine.sql_executor import SQLExecutionResult

        ws_dir = self._tmp_dir / "multi_tbl_ws"
        ws_dir.mkdir(parents=True, exist_ok=True)
        (ws_dir / "orders.csv").write_text(
            "order_id,order_date,customer_name,product_name,total_amount,status\n"
            "1,2026-10-01,An,Trà đào,50000,completed\n"
            "2,2026-10-03,Bình,Cà phê sữa,35000,completed\n"
            "3,2026-10-04,An,Cà phê đen,30000,completed\n",
            encoding="utf-8",
        )
        (ws_dir / "categories.csv").write_text(
            "product_name,category_name\n"
            "Trà đào,Trà trái cây\n"
            "Cà phê sữa,Cà phê\n"
            "Cà phê đen,Cà phê\n",
            encoding="utf-8",
        )
        engine, knowledge, *_ = resolve_database_connection(
            use_demo=False,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="multi_tbl_ws",
            use_ssl=False,
            custom_workspace_dir=str(ws_dir),
        )
        dummy_res = SQLExecutionResult(
            ok=True, sql="", columns=["val"], rows=[(100000,)], row_count=1
        )

        # Check 2b: spurious single-day filter on open-ended all-time question
        ok_2b, msg_2b, _ = verify_sql_semantics(
            sql="SELECT product_name, SUM(total_amount) FROM orders WHERE status = 'completed' AND order_date = '2026-10-04' GROUP BY product_name",
            sql_res=dummy_res,
            question="Tổng doanh thu theo sản phẩm?",
            knowledge=knowledge,
            analysis=QuestionAnalysis(expected_type="table", money_like=True),
        )
        self.assertFalse(ok_2b)
        self.assertIn("LỖI LỌC NGÀY THỪA", msg_2b)

        # Check 2: wrong literal day when bounded_period asks yesterday ('2026-10-03')
        ok_day, msg_day, _ = verify_sql_semantics(
            sql="SELECT SUM(total_amount) FROM orders WHERE status = 'completed' AND order_date = '2026-10-04'",
            sql_res=dummy_res,
            question="Doanh thu hôm qua là bao nhiêu?",
            knowledge=knowledge,
            analysis=QuestionAnalysis(
                expected_type="number",
                money_like=True,
                bounded_period=("2026-10-03", "2026-10-03"),
            ),
        )
        self.assertFalse(ok_day)
        self.assertIn("LỖI MỐC NGÀY", msg_day)

        # Check 4b: entity ranking string missing GROUP BY
        ok_4b, msg_4b, _ = verify_sql_semantics(
            sql="SELECT customer_name FROM orders WHERE status = 'completed' ORDER BY total_amount DESC LIMIT 1",
            sql_res=SQLExecutionResult(ok=True, sql="", columns=["customer_name"], rows=[("An",)], row_count=1),
            question="Khách hàng nào tổng chi tiêu cao nhất?",
            knowledge=knowledge,
            analysis=QuestionAnalysis(expected_type="string"),
        )
        self.assertFalse(ok_4b)
        self.assertIn("LỖI THIẾU GROUP BY", msg_4b)

        # Check 6b: dropped grounded cross-table entity filter
        q_cat = "Tổng tiền các món nhóm Trà trái cây?"
        ents = ground_query_entities(q_cat, knowledge)
        ok_6b, msg_6b, _ = verify_sql_semantics(
            sql="SELECT SUM(total_amount) FROM orders WHERE status = 'completed'",
            sql_res=dummy_res,
            question=q_cat,
            knowledge=knowledge,
            analysis=QuestionAnalysis(expected_type="number", money_like=True),
            entity_matches=ents,
        )
        self.assertFalse(ok_6b)
        self.assertIn("LỖI BỎ SÓT BỘ LỌC", msg_6b)

        # Repair prompt emits exact valid table names & dynamic JOIN ... ON ... hints
        agent = DataMateAgent(backend=SimpleNamespace(generate=lambda *a, **kw: "{}"))
        prompt_tbl = agent._build_repair_prompt(
            question="Tổng doanh thu?",
            bad_sql="SELECT SUM(total_amount) FROM fake_orders",
            reason="SQLite execution error: no such table: fake_orders",
            knowledge=knowledge,
        )
        self.assertIn("fake_orders", prompt_tbl)
        self.assertIn("`orders`", prompt_tbl)
        self.assertIn("`categories`", prompt_tbl)

        prompt_join_6b = agent._build_repair_prompt(
            question=q_cat,
            bad_sql="SELECT SUM(total_amount) FROM orders WHERE status = 'completed'",
            reason=msg_6b,
            knowledge=knowledge,
        )
        self.assertIn("JOIN categories ON orders.product_name = categories.product_name", prompt_join_6b)

        prompt_join_col = agent._build_repair_prompt(
            question=q_cat,
            bad_sql="SELECT SUM(total_amount) FROM orders WHERE categories.category_name = 'Trà trái cây'",
            reason="no such column: categories.category_name",
            knowledge=knowledge,
        )
        self.assertIn("JOIN categories ON orders.product_name = categories.product_name", prompt_join_col)
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
