"""Split test suite for test_unanswerable_guardrails (part 1)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart1(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_attrition_query_blocked_across_all_layers_on_awesome_chocolates(self) -> None:
        query = "có bao nhiêu nhân viên nghỉ việc"

        # Layer 1: Schema capability guard catches missing HR termination/status columns (ignoring crm_tickets.Status)
        gap = detect_legacy_schema_gap(
            query,
            engine=self.demo_engine,
            schema_context=self.demo_schema,
            lang="vi",
        )
        self.assertIsNotNone(gap)

        # Layer 2: Prompt hint & headcount auto-fix must NOT hijack to GROUP BY pe.Team
        self.assertTrue(has_headcount_qualifier_conflict(query))
        self.assertEqual(get_targeted_hint(query, self.demo_schema, dialect="SQLite"), "")
        raw_sql = "SELECT COUNT(*) AS ResignedCount FROM people"
        self.assertEqual(auto_fix_sales_headcount_query(raw_sql, query, dialect="SQLite"), raw_sql)

        # Layer 3: End-to-end run_agent blocks BEFORE calling LLM
        client = _QueuedOpenAIClient([])
        res = run_agent(
            user_query=query,
            client=client,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=self.demo_engine,
            schema_context=self.demo_schema,
            dialect="SQLite",
            lang="vi",
        )
        self.assertEqual(len(client.calls), 0)
        self.assertIsNone(res.get("sql"))
        self.assertIsNone(res.get("df"))
        self.assertIn("🛡️", res.get("explanation", ""))
        self.assertEqual((res.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertTrue(res.get("followups"))

        # Layer 4: Evaluator directly blocks hallucinated GROUP BY pe.Team result
        fake_df = pd.DataFrame({"Team": ["Delish", "Yummies", "Jucies"], "EmployeeCount": [9, 5, 3]})
        ev = evaluate_execution(
            user_query=query,
            sql_query="SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS EmployeeCount FROM people pe GROUP BY pe.Team",
            df=fake_df,
            schema_context=self.demo_schema,
            lang="vi",
        )
        self.assertEqual(ev.get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertEqual(ev.get("score"), 0)

    def test_other_missing_concepts_blocked_on_awesome_chocolates(self) -> None:
        unanswerable_queries = [
            "nhân viên có hoa hồng cao nhất",
            "mức lương trung bình của nhân viên",
            "có bao nhiêu nhân viên vào làm năm 2021",
            "số lượng nhân viên nghỉ phép trong tháng",
            "có bao nhiêu nhân viên đang thử việc",
            "thời gian giao hàng trung bình theo từng khu vực",
            "danh sách số điện thoại khách hàng",
            "chi phí marketing và tỷ lệ ROAS theo từng tháng",
            "tổng tiền thuế VAT phải nộp theo quốc gia",
            "tỷ lệ khách hàng rời bỏ (churn rate) theo năm",
            "trình độ học vấn của đội ngũ bán hàng",
        ]
        for q in unanswerable_queries:
            with self.subTest(query=q):
                gap = detect_legacy_schema_gap(
                    q,
                    engine=self.demo_engine,
                    schema_context=self.demo_schema,
                    lang="vi",
                )
                self.assertIsNotNone(gap, f"Expected schema gap block for: {q}")
                self.assertEqual(
                    get_targeted_hint(q, self.demo_schema, dialect="SQLite"),
                    "",
                    f"Expected empty targeted hint for unanswerable query: {q}",
                )

    def test_evaluator_short_circuit_and_multiline_unanswerable_extraction(self) -> None:
        # 1. If preflight detect_legacy_schema_gap were bypassed in run_agent, Evaluator must catch & short-circuit to UNANSWERABLE_BLOCKED
        client_fake_sql = _QueuedOpenAIClient(
            [
                "SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS EmployeeCount FROM people pe WHERE pe.Team != '' GROUP BY pe.Team",
            ]
        )
        with mock.patch("server.llm.datamate_bridge.detect_legacy_schema_gap", return_value=None):
            res = run_agent(
                user_query="có bao nhiêu nhân viên nghỉ việc",
                client=client_fake_sql,
                provider="Ollama (Local AI Offline)",
                model_name="qwen2.5-coder:3b",
                engine=self.demo_engine,
                schema_context=self.demo_schema,
                dialect="SQLite",
                lang="vi",
            )
        self.assertIsNone(res.get("df"))
        self.assertIsNone(res.get("sql"))
        self.assertEqual((res.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertIn("🛡️", res.get("explanation", ""))
        self.assertLessEqual(len(client_fake_sql.calls), 1)

        # 2. Multi-line UNANSWERABLE response on unseen missing concept extracts cleanly
        client_multiline = _QueuedOpenAIClient(
            [
                "Dữ liệu không có cột phù hợp.\nUNANSWERABLE: Bảng sales không lưu mã bưu chính (ZipCode).",
            ]
        )
        res_ml = run_agent(
            user_query="Thống kê doanh thu theo mã bưu chính ZipCode của khách hàng?",
            client=client_multiline,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=self.demo_engine,
            schema_context=self.demo_schema,
            dialect="SQLite",
            lang="vi",
        )
        self.assertIsNone(res_ml.get("df"))
        self.assertIsNone(res_ml.get("sql"))
        self.assertEqual((res_ml.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertIn("ZipCode", res_ml.get("explanation", ""))

        # 3. Employees DB WITH to_date must FAIL if generated SQL drops to_date filter on attrition query
        ev_emp_drop = evaluate_execution(
            user_query="Có bao nhiêu nhân viên nghỉ việc?",
            sql_query="SELECT COUNT(*) AS Cnt FROM employees",
            df=pd.DataFrame({"Cnt": [300024]}),
            schema_context=self.employees_schema,
            lang="vi",
        )
        self.assertEqual(ev_emp_drop.get("verdict"), "FAIL")
        self.assertFalse(ev_emp_drop["criteria"]["semantic_alignment"]["passed"])

        # 4. Arbitrary ungrounded staff attribute ('sở hữu xe công ty') must NOT get hijacked & MUST be blocked
        car_q = "tỷ lệ nhân viên sở hữu xe công ty là bao nhiêu"
        self.assertTrue(has_headcount_qualifier_conflict(car_q))
        self.assertEqual(get_targeted_hint(car_q, self.demo_schema, dialect="SQLite"), "")
        car_raw_sql = "SELECT COUNT(*) FROM people"
        self.assertEqual(auto_fix_sales_headcount_query(car_raw_sql, car_q, dialect="SQLite"), car_raw_sql)
        cli_car = _QueuedOpenAIClient(
            ["SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS Cnt FROM people pe WHERE pe.Team != '' GROUP BY pe.Team"]
        )
        res_car = run_agent(
            user_query=car_q,
            client=cli_car,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=self.demo_engine,
            schema_context=self.demo_schema,
            dialect="SQLite",
            lang="vi",
        )
        self.assertIsNone(res_car.get("df"))
        self.assertIsNone(res_car.get("sql"))
        self.assertEqual((res_car.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertIn("🛡️", res_car.get("explanation", ""))

    def test_zero_false_positives_on_valid_schemas(self) -> None:
        # 1. Valid Awesome Chocolates queries MUST pass schema guard
        valid_choco_queries = [
            "Mỗi đội ngũ (Team) có bao nhiêu nhân viên, đóng góp tổng doanh thu và số hộp là bao nhiêu?",
            "Số lượng nhân viên theo từng Đội ngũ (Team) là bao nhiêu?",
            "Thống kê số lượng ticket theo Kênh hỗ trợ (Email, Phone) và thời gian phản hồi đầu tiên",
            "Tính doanh thu và lợi nhuận ước tính (Amount - Boxes * Cost_per_box) theo từng Category",
            "Đơn hàng có sản lượng và số lượng hộp cao nhất ở từng quốc gia",
        ]
        for q in valid_choco_queries:
            with self.subTest(choco_query=q):
                self.assertIsNone(
                    detect_legacy_schema_gap(
                        q,
                        engine=self.demo_engine,
                        schema_context=self.demo_schema,
                        lang="vi",
                    )
                )

        # Headcount by Team still keeps targeted hint & auto-fix on pure team headcount questions
        pure_team_q = "Mỗi đội ngũ (Team) có bao nhiêu nhân viên?"
        self.assertFalse(has_headcount_qualifier_conflict(pure_team_q))
        self.assertIn("pe.team", get_targeted_hint(pure_team_q, self.demo_schema, dialect="SQLite").lower())

        # 2. Employees DB (supports to_date, hire_date, salary, gender, birth_date) MUST pass
        valid_emp_queries = [
            "Có bao nhiêu nhân viên nghỉ việc?",
            "Tỷ lệ nhân sự nghỉ việc theo từng phòng ban?",
            "Thống kê nhân viên vào làm từ năm 1995 và mức lương trung bình theo giới tính",
        ]
        for q in valid_emp_queries:
            with self.subTest(emp_query=q):
                self.assertIsNone(
                    detect_legacy_schema_gap(q, schema_context=self.employees_schema, lang="vi")
                )

        # 3. Yen Sao DB supports ton_kho and so_dien_thoai, while don_hang.trang_thai must NOT pass HR attrition!
        self.assertIsNone(
            detect_legacy_schema_gap(
                "Thống kê sản phẩm sắp hết tồn kho", schema_context=self.yen_sao_schema, lang="vi"
            )
        )
        self.assertIsNone(
            detect_legacy_schema_gap(
                "Danh sách số điện thoại khách hàng còn công nợ", schema_context=self.yen_sao_schema, lang="vi"
            )
        )
        self.assertIsNotNone(
            detect_legacy_schema_gap(
                "Có bao nhiêu nhân viên nghỉ việc", schema_context=self.yen_sao_schema, lang="vi"
            )
        )

        # 4. Sakila film rental ('thuê') must NOT collide with tax ('thuế')
        self.assertIsNone(
            detect_legacy_schema_gap(
                "Top 10 bộ phim được thuê nhiều nhất và tiền thuê cao nhất",
                schema_context=self.sakila_schema,
                lang="vi",
            )
        )

    def test_datamate_workspace_preflight_attrition(self) -> None:
        def _make_know(table_cols: dict[str, list[str]]) -> WorkspaceKnowledge:
            tables = {}
            for tname, cols in table_cols.items():
                tables[tname] = TableProfile(
                    table_name=tname,
                    raw_name=tname,
                    source_files=[f"{tname}.csv"],
                    row_count=5,
                    columns=[
                        ColumnProfile(raw_name=c, sql_name=c, inferred_type="text", null_count=0, distinct_count=2)
                        for c in cols
                    ],
                    raw_to_sql={c: c for c in cols},
                )
            ws = BusinessWorkspace(
                business_id="test_ws",
                business_dir=pathlib.Path("."),
                db_path=pathlib.Path("test_ws.sqlite"),
                readme_text="",
                tables=tables,
                source_kind="tabular_files",
            )
            return WorkspaceKnowledge(
                workspace=ws,
                schema_prompt="",
                table_date_ranges={},
                data_min_date=None,
                data_max_date=None,
                capabilities={},
                categorical_values={},
                valid_tables=list(table_cols.keys()),
            )

        q_hr_ws = "có bao nhiêu nhân viên nghỉ việc"
        a_hr_ws = classify_expected_type(q_hr_ws)

        wk_choco = _make_know(
            {
                "people": ["SPID", "Salesperson", "Team", "Location"],
                "sales": ["SPID", "GeoID", "PID", "SaleDate", "Amount", "Boxes"],
                "crm_tickets": ["TicketID", "Status", "CreatedAt"],
            }
        )
        blocked_msg = check_preflight_unanswerable(q_hr_ws, "2026-10-05", wk_choco, a_hr_ws)
        self.assertIsNotNone(blocked_msg)

        wk_hr = _make_know(
            {
                "employees": ["emp_no", "hire_date", "gender"],
                "dept_emp": ["emp_no", "dept_no", "from_date", "to_date"],
            }
        )
        self.assertIsNone(check_preflight_unanswerable(q_hr_ws, "2026-10-05", wk_hr, a_hr_ws))


if __name__ == "__main__":
    unittest.main()
