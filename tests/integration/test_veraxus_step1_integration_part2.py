"""Split test suite for test_veraxus_step1_integration (part 2)."""

import unittest
from tests.integration._test_veraxus_step1_integration_shared import *  # noqa: F401,F403
from tests.integration._test_veraxus_step1_integration_shared import _TestVeraxusStep1IntegrationBase


class TestVeraxusStep1IntegrationPart2(_TestVeraxusStep1IntegrationBase, unittest.TestCase):
    def test_awesome_chocolates_schema_gap_blocks_hallucination_without_blocking_valid_queries(self) -> None:
        import pandas as pd
        from server.database.schema import auto_extract_schema
        from server.llm.datamate_bridge import detect_legacy_schema_gap
        from server.llm.evaluator import evaluate_execution
        from server.llm.prompts import build_sql_prompt

        engine, knowledge, dialect, *_ = resolve_database_connection(
            use_demo=True,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="awesome chocolates",
            use_ssl=False,
        )
        self.assertIsNone(knowledge)
        schema_txt = auto_extract_schema(engine)

        # Prompt must enforce honesty rather than fabricating substitute columns
        prompt_vi = build_sql_prompt(schema_txt, dialect, "Phân tích doanh thu theo độ tuổi", lang="vi")
        self.assertIn("UNANSWERABLE:", prompt_vi)
        self.assertNotIn("SMART ADAPTATION", prompt_vi)

        # Exact two bug-report queries on Awesome Chocolates must stop cleanly at preflight
        for bad_q in (
            "Liệt kê 5 khách hàng (CustomerID) có tỷ lệ hoàn trả đơn hàng (return rate) cao nhất.",
            "Phân tích doanh thu theo độ tuổi và giới tính của khách hàng.",
        ):
            client = _QueuedOpenAIClient([])
            res = run_agent(
                user_query=bad_q,
                client=client,
                provider="Ollama (Local AI Offline)",
                model_name="qwen2.5-coder:3b",
                engine=engine,
                schema_context=schema_txt,
                dialect=dialect,
            )
            self.assertEqual(len(client.calls), 0, f"Preflight should block before LLM call for: {bad_q}")
            self.assertIsNone(res.get("df"))
            self.assertIsNone(res.get("sql"))
            self.assertIn("🛡️", res.get("explanation", ""))
            self.assertEqual((res.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")
            self.assertTrue(res.get("followups"))

        # Valid queries on Awesome Chocolates & Employees must NOT be blocked
        for valid_q in (
            "Tính doanh thu, ước tính tổng giá vốn (Boxes * Cost_per_box) và biên lợi nhuận gộp theo từng Category.",
            "Thống kê số lượng ticket theo Kênh hỗ trợ (Channel) và Trạng thái (Status).",
            "Tỷ lệ ticket của nhóm khách hàng quay lại (CustomerType = 'Returned') là bao nhiêu?",
            "dthu sp Milk Bars tai India la bnhiu?",
        ):
            self.assertIsNone(
                detect_legacy_schema_gap(valid_q, engine=engine, schema_context=schema_txt, lang="vi"),
                f"Valid query falsely flagged as missing schema: {valid_q}",
            )

        employees_schema = (
            "Cơ sở dữ liệu bao gồm các bảng và cột sau:\n"
            "- Bảng `employees`: emp_no (INT), birth_date (DATE), gender (VARCHAR)\n"
            "- Bảng `salaries`: emp_no (INT), salary (INT), to_date (DATE)"
        )
        self.assertIsNone(
            detect_legacy_schema_gap(
                "So sánh mức lương theo giới tính và độ tuổi của nhân viên",
                engine=None,
                schema_context=employees_schema,
                lang="vi",
            )
        )

        # Unseen missing column handled via LLM returning UNANSWERABLE: ...
        # (route_and_plan -> SQL gen -> UNANSWERABLE)
        client_unans = _QueuedOpenAIClient(
            [
                "UNANSWERABLE: Bảng sales và geo không có cột ZipCode / mã bưu chính.",
                "UNANSWERABLE: Bảng sales và geo không có cột ZipCode / mã bưu chính.",
            ]
        )
        res_unans = run_agent(
            user_query="Thống kê doanh thu theo mã bưu chính ZipCode của khách hàng?",
            client=client_unans,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=engine,
            schema_context=schema_txt,
            dialect=dialect,
        )
        self.assertIsNone(res_unans.get("df"))
        self.assertIsNone(res_unans.get("sql"))
        self.assertIn("🛡️", res_unans.get("explanation", ""))
        self.assertEqual((res_unans.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED")

        # Evaluator defense-in-depth must also reject partial/hallucinated SQL on missing schema attrs
        ev = evaluate_execution(
            user_query="Phân tích doanh thu theo độ tuổi và giới tính của khách hàng.",
            sql_query="SELECT Product, SUM(Amount) FROM sales JOIN products ON sales.PID = products.PID GROUP BY Product",
            df=pd.DataFrame({"Product": ["Milk Bars"], "Total": [1000]}),
            schema_context=schema_txt,
            lang="vi",
        )
        self.assertEqual(ev.get("verdict"), "UNANSWERABLE_BLOCKED")
        self.assertEqual(ev.get("score"), 0)
        engine.dispose()

    def test_awesome_chocolates_crm_tickets_and_dimensions_not_hijacked(self) -> None:
        import pandas as pd
        from server.database.schema import auto_extract_schema
        from server.llm.agent import (
            auto_fix_chocolates_monthly_sales_query,
            auto_fix_chocolates_pnl_query,
            auto_fix_chocolates_team_sales_and_boxes_query,
            auto_fix_chocolates_top_rankings_query,
            auto_fix_chocolates_top_transactions_query,
            auto_fix_sales_performance_comparison_query,
            run_agent,
        )
        from server.llm.evaluator import evaluate_execution

        engine, _knowledge, dialect, *_ = resolve_database_connection(
            use_demo=True,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="awesome chocolates",
            use_ssl=False,
        )
        schema_txt = auto_extract_schema(engine)

        # 1. End-to-end Q11 CRM tickets must NOT be hijacked by monthly_sales ("thời gian", "số lượng", "rep" in FirstReplyMinutes)
        q11 = (
            "Thống kê số lượng ticket theo Kênh hỗ trợ (Channel) và Trạng thái (Status), "
            "kèm thời gian phản hồi đầu tiên trung bình (FirstReplyMinutes)"
        )
        q11_sql = (
            "SELECT Channel, Status, COUNT(TicketID) AS TicketCount, "
            "ROUND(AVG(FirstReplyMinutes), 2) AS AvgFirstReplyMinutes "
            "FROM crm_tickets GROUP BY Channel, Status ORDER BY TicketCount DESC"
        )
        client_q11 = _QueuedOpenAIClient([
            "DIRECT_SQL: Query crm_tickets grouped by Channel and Status.",
            q11_sql,
        ])
        res_q11 = run_agent(
            user_query=q11,
            client=client_q11,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=engine,
            schema_context=schema_txt,
            dialect=dialect,
        )
        self.assertIn("crm_tickets", (res_q11.get("sql") or "").lower())
        self.assertNotIn("salesperson", (res_q11.get("sql") or "").lower())
        df_q11 = res_q11.get("df")
        self.assertIsNotNone(df_q11)
        self.assertFalse(df_q11.empty)
        cols_q11 = {c.lower() for c in df_q11.columns}
        self.assertTrue({"channel", "status", "ticketcount", "avgfirstreplyminutes"}.issubset(cols_q11))

        # 2. Evaluator defense-in-depth rejects CRM ticket query if SQL drifted to sales/people, then repairs cleanly
        ev_drift = evaluate_execution(
            user_query=q11,
            sql_query="SELECT pe.Salesperson, SUM(s.Amount) FROM sales s JOIN people pe ON s.SPID = pe.SPID GROUP BY pe.Salesperson",
            df=pd.DataFrame({"Salesperson": ["A"], "Amount": [100]}),
            schema_context=schema_txt,
            lang="vi",
        )
        self.assertFalse(ev_drift["criteria"]["semantic_alignment"]["passed"])
        self.assertLess(ev_drift.get("score", 100), 100)

        client_drift = _QueuedOpenAIClient([
            "DIRECT_SQL: Ticket summary",
            "SELECT pe.Salesperson, SUM(s.Boxes) AS Boxes FROM sales s JOIN people pe ON s.SPID = pe.SPID GROUP BY pe.Salesperson",
            q11_sql,
        ])
        res_repaired = run_agent(
            user_query=q11,
            client=client_drift,
            provider="Ollama (Local AI Offline)",
            model_name="qwen2.5-coder:3b",
            engine=engine,
            schema_context=schema_txt,
            dialect=dialect,
        )
        self.assertIn("crm_tickets", (res_repaired.get("sql") or "").lower())
        self.assertEqual((res_repaired.get("evaluator") or {}).get("verdict"), "PASS")

        # 3. Direct preservation checks across Q1, Q3, Q5, Q7, Q9, Q10, Q12, Q13
        preservation_cases = [
            (
                "Tổng doanh thu và tổng số hộp (Boxes) theo từng quốc gia",
                "SELECT g.Geo, SUM(s.Amount) AS TotalAmount, SUM(s.Boxes) AS TotalBoxes FROM sales s JOIN geo g ON s.GeoID = g.GeoID GROUP BY g.Geo ORDER BY TotalAmount DESC",
            ),
            (
                "So sánh doanh thu trung bình trên mỗi hộp giữa các kích thước (Size) sản phẩm",
                "SELECT pr.Size, ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Size ORDER BY AvgRevenuePerBox DESC",
            ),
            (
                "Mỗi Team (Yummies, Delish, Jucies) có bao nhiêu nhân viên và tổng doanh thu bao nhiêu?",
                "SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS NumEmployees, SUM(s.Amount) AS TotalRevenue FROM people pe LEFT JOIN sales s ON pe.SPID = s.SPID WHERE pe.Team IN ('Yummies', 'Delish', 'Jucies') GROUP BY pe.Team ORDER BY TotalRevenue DESC",
            ),
            (
                "Phân tích xu hướng doanh thu theo từng tháng từ 2021 đến 2023 và chỉ ra các tháng dị biệt (outliers)",
                "SELECT strftime('%Y-%m', s.SaleDate) AS Month, SUM(s.Amount) AS TotalRevenue FROM sales s GROUP BY Month ORDER BY Month ASC",
            ),
            (
                "Thống kê số lượng hộp bán được theo khu vực APAC và Europe",
                "SELECT g.Region, SUM(s.Boxes) AS TotalBoxes FROM sales s JOIN geo g ON s.GeoID = g.GeoID WHERE g.Region IN ('APAC', 'Europe') GROUP BY g.Region ORDER BY TotalBoxes DESC",
            ),
            (
                "Tính doanh thu, ước tính tổng giá vốn (Boxes * Cost_per_box) và biên lợi nhuận gộp theo từng Category",
                "SELECT pr.Category, SUM(s.Amount) AS TotalRevenue, SUM(s.Boxes * pr.Cost_per_box) AS TotalCOGS, ROUND((SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box)) * 100.0 / NULLIF(SUM(s.Amount), 0), 2) AS GrossMarginPct FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Category ORDER BY TotalRevenue DESC",
            ),
            (
                "Khách hàng nào thuộc nhóm khách hàng mua lặp lại hoặc từng gửi ticket? Hãy thống kê tổng doanh thu, số giao dịch và số ticket của Top 10 CustomerID",
                "SELECT s.CustomerID, SUM(s.Amount) AS TotalRevenue, COUNT(*) AS NumTransactions, COUNT(DISTINCT t.TicketID) AS NumTickets FROM sales s LEFT JOIN crm_tickets t ON s.CustomerID = t.CustomerID GROUP BY s.CustomerID ORDER BY TotalRevenue DESC LIMIT 10",
            ),
        ]
        for q_text, sql_text in preservation_cases:
            for fn in (
                lambda s, q: auto_fix_chocolates_pnl_query(s, q, dialect="SQLite"),
                lambda s, q: auto_fix_chocolates_monthly_sales_query(s, q, dialect="SQLite"),
                lambda s, q: auto_fix_sales_performance_comparison_query(s, q, dialect="SQLite"),
                lambda s, q: auto_fix_chocolates_team_sales_and_boxes_query(s, q, dialect="SQLite"),
                lambda s, q: auto_fix_chocolates_top_transactions_query(s, q, dialect="SQLite"),
                lambda s, q: auto_fix_chocolates_top_rankings_query(s, q, dialect="SQLite"),
            ):
                self.assertEqual(fn(sql_text, q_text), sql_text, f"Auto-fix unexpectedly altered SQL for: {q_text}")

        # 4. Edge repairs keep ALL requested metrics/ranges/dimensions
        q1_fixed = auto_fix_chocolates_top_rankings_query(
            "SELECT g.Geo, SUM(Amount) AS TotalAmount FROM sales JOIN geo g USING(GeoID) GROUP BY g.Geo",
            "Tổng doanh thu và tổng số hộp (Boxes) theo từng quốc gia",
            dialect="SQLite",
        ).lower()
        self.assertIn("sum(s.amount)", q1_fixed)
        self.assertIn("sum(s.boxes)", q1_fixed)

        q7_fixed = auto_fix_chocolates_monthly_sales_query(
            "SELECT strftime('%m', s.SaleDate) AS Month, SUM(s.Amount) FROM sales s WHERE YEAR(s.SaleDate) = 2021 GROUP BY Month",
            "Phân tích xu hướng doanh thu theo từng tháng từ 2021 đến 2023 và chỉ ra các tháng dị biệt (outliers)",
            dialect="SQLite",
        ).lower()
        self.assertIn("between '2021' and '2023'", q7_fixed)
        self.assertIn("%y-%m", q7_fixed)

        q10_fixed = auto_fix_chocolates_pnl_query(
            "SELECT pr.Category, SUM(s.Amount) FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Category",
            "Tính doanh thu, ước tính tổng giá vốn (Boxes * Cost_per_box) và biên lợi nhuận gộp theo từng Category",
            dialect="SQLite",
        ).lower()
        self.assertIn("pr.category", q10_fixed)
        self.assertIn("cost_per_box", q10_fixed)
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
