"""Split test suite for test_veraxus_step1_integration (part 3)."""

import unittest
from tests.integration._test_veraxus_step1_integration_shared import *  # noqa: F401,F403
from tests.integration._test_veraxus_step1_integration_shared import _TestVeraxusStep1IntegrationBase


class TestVeraxusStep1IntegrationPart3(_TestVeraxusStep1IntegrationBase, unittest.TestCase):
    def test_q3_q5_q9_q11_q12_unassigned_team_and_evaluator_guards(self) -> None:
        import pandas as pd
        from sqlalchemy import inspect, text
        from server.database.demo_data import build_demo_engine
        from server.llm.agent import auto_fix_chocolates_unassigned_team_filter
        from server.llm.client import call_llm
        from server.llm.evaluator import evaluate_execution
        from server.llm.few_shot_selector import select_dynamic_few_shots
        from server.llm.prompts import get_db_specific_rules, get_targeted_hint
        from server.llm.sql_sanitizer import sanitize_sql_for_live_db

        engine = build_demo_engine()
        insp = inspect(engine)
        schema_lines = ["CSDL: SQLite Demo"]
        for t in insp.get_table_names():
            cols = [c["name"] for c in insp.get_columns(t)]
            schema_lines.append(f"- Bảng `{t}`: {', '.join(cols)}")
        schema_txt = "\n".join(schema_lines)

        # 1. auto_fix_chocolates_unassigned_team_filter must insert WHERE BEFORE \nGROUP BY and execute cleanly
        q5_sql = (
            "SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS Employees, SUM(s.Amount) AS TotalSales, SUM(s.Boxes) AS TotalBoxes\n"
            "FROM people pe\n"
            "JOIN sales s ON pe.SPID = s.SPID\n"
            "GROUP BY pe.Team\n"
            "ORDER BY TotalSales DESC"
        )
        fixed_q5 = auto_fix_chocolates_unassigned_team_filter(q5_sql, "Mỗi Team có bao nhiêu nhân viên và doanh thu?", dialect="SQLite")
        self.assertLess(fixed_q5.lower().index("where"), fixed_q5.lower().index("group by"))
        with engine.connect() as conn:
            df_q5 = pd.read_sql(text(fixed_q5), conn)
        self.assertFalse(df_q5.empty)
        self.assertTrue((df_q5["Team"].astype(str).str.strip() != "").all())

        # Alias p.Team preserved and CTE untouched at outer tail
        q_alias_sql = "SELECT p.Team, SUM(s.Amount) AS TotalSales\nFROM sales s\nJOIN people p ON s.SPID = p.SPID\nGROUP BY p.Team"
        fixed_alias = auto_fix_chocolates_unassigned_team_filter(q_alias_sql, dialect="SQLite")
        self.assertIn("p.Team != ''", fixed_alias)
        self.assertLess(fixed_alias.lower().index("where"), fixed_alias.lower().index("group by"))

        # 2. sql_sanitizer must NOT silently replace unknown table on Chocolates with fake products.Cost_per_box
        fake_tbl_sql = "SELECT r.Region, SUM(s.Amount) FROM sales s JOIN regions r ON s.GeoID = r.GeoID GROUP BY r.Region"
        sanitized = sanitize_sql_for_live_db(fake_tbl_sql, engine, schema_txt, user_query="Doanh thu theo Region", dialect="SQLite")
        self.assertNotIn("Cost_per_box", sanitized)
        self.assertNotIn("AS Nhom", sanitized)

        # 3. Evaluator Critic catches Q5/Q9 products.Category drift, Q3 AVG(Amount) per-box misuse, and TIMESTAMPDIFF on FirstReplyMinutes
        fake_df = pd.DataFrame({"Nhom": ["Bars", "Bites"], "TongGiaTri": [100.0, 80.0], "SoLuong": [10, 12]})
        ev_q5 = evaluate_execution(
            "Mỗi đội ngũ (Team) có bao nhiêu nhân viên, đóng góp tổng doanh thu và số hộp là bao nhiêu?",
            "SELECT Category AS Nhom, ROUND(SUM(Cost_per_box), 2) AS TongGiaTri, COUNT(*) AS SoLuong FROM products GROUP BY Category",
            fake_df, schema_context=schema_txt, lang="vi",
        )
        self.assertNotEqual(ev_q5["verdict"], "PASS")

        ev_q9 = evaluate_execution(
            "Phân bổ doanh thu theo từng Category sản phẩm và theo từng Khu vực (Region IN ('APAC', 'Europe')).",
            "SELECT Category AS Nhom, ROUND(SUM(Cost_per_box), 2) AS TongGiaTri, COUNT(*) AS SoLuong FROM products GROUP BY Category",
            fake_df, schema_context=schema_txt, lang="vi",
        )
        self.assertNotEqual(ev_q9["verdict"], "PASS")

        q3_bad_df = pd.DataFrame({"Size": ["SMALL", "LARGE"], "TotalRevenue": [1000.0, 2000.0], "AverageRevenuePerBox": [200.0, 250.0]})
        ev_q3_bad = evaluate_execution(
            "Phân tích doanh thu theo kích thước sản phẩm (Size) và tính doanh thu trung bình trên mỗi hộp theo từng Size.",
            "SELECT pr.Size, SUM(s.Amount) AS TotalRevenue, AVG(s.Amount) AS AverageRevenuePerBox FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Size",
            q3_bad_df, schema_context=schema_txt, lang="vi",
        )
        self.assertNotEqual(ev_q3_bad["verdict"], "PASS")

        ev_q3_ok = evaluate_execution(
            "Phân tích doanh thu theo kích thước sản phẩm (Size) và tính doanh thu trung bình trên mỗi hộp theo từng Size.",
            "SELECT pr.Size, SUM(s.Amount) AS TotalRevenue, ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Size",
            q3_bad_df, schema_context=schema_txt, lang="vi",
        )
        self.assertEqual(ev_q3_ok["verdict"], "PASS")

        ev_q11_ts = evaluate_execution(
            "Thống kê số lượng ticket theo Channel và Status, kèm thời gian phản hồi đầu tiên trung bình (FirstReplyMinutes).",
            "SELECT t.Channel, t.Status, COUNT(*) AS TicketCount, AVG(TIMESTAMPDIFF(MINUTE, t.CreatedAt, t.FirstReplyMinutes)) AS AvgFirstReply FROM crm_tickets t GROUP BY t.Channel, t.Status",
            pd.DataFrame({"Channel": ["Email"], "Status": ["Solved"], "TicketCount": [10], "AvgFirstReply": [None]}),
            schema_context=schema_txt, lang="vi",
        )
        self.assertNotEqual(ev_q11_ts["verdict"], "PASS")

        # 4. Q11/Q12 CRM isolation: no pe.Team hint hijack, concise CRM rules, and CRM-only few-shots
        q11 = "Thống kê số lượng ticket theo Kênh hỗ trợ (Channel) và Trạng thái (Status), kèm thời gian phản hồi đầu tiên trung bình (FirstReplyMinutes)"
        q12 = "So sánh tỷ lệ giải quyết xong (Status = 'Solved') và thời gian xử lý trung bình (FullResolveHours) giữa nhóm khách hàng mới (New) và khách hàng quay lại (Returned)"
        for q_crm in (q11, q12):
            hint_crm = get_targeted_hint(q_crm, schema_txt, dialect="SQLite")
            rules_crm = get_db_specific_rules(schema_txt, user_query=q_crm)
            fs_crm = select_dynamic_few_shots(q_crm, schema_context=schema_txt, dialect="SQLite", top_k=2)
            self.assertIn("crm_tickets", hint_crm.lower())
            self.assertNotIn("pe.team", hint_crm.lower())
            self.assertLess(len(rules_crm), 2000)
            self.assertTrue(fs_crm)
            for ex in fs_crm:
                self.assertIn("crm_tickets", (ex.get("selected_sql") or "").lower())

        # 4b. Q5 with 'đóng góp' + headcount + boxes must NOT be overwritten by auto_fix_contribution_percentage_query, and Q3/Q5/Q9 hints align accurately
        from server.llm.agent import auto_fix_contribution_percentage_query
        q5_txt = "Mỗi đội ngũ (Team) có bao nhiêu nhân viên, đóng góp tổng doanh thu và số hộp là bao nhiêu?"
        self.assertEqual(auto_fix_contribution_percentage_query(q5_sql, q5_txt, dialect="SQLite"), q5_sql)

        h_q3 = get_targeted_hint("Phân tích doanh thu theo kích thước sản phẩm (Size) và tính doanh thu trung bình trên mỗi hộp theo từng Size.", schema_txt, dialect="SQLite").lower()
        h_q5 = get_targeted_hint(q5_txt, schema_txt, dialect="SQLite").lower()
        h_q9 = get_targeted_hint("Phân bổ doanh thu theo từng Category sản phẩm và theo từng Khu vực (Region IN ('APAC', 'Europe')).", schema_txt, dialect="SQLite").lower()
        self.assertIn("pr.size", h_q3)
        self.assertIn("sum(s.boxes)", h_q3)
        self.assertIn("count(distinct pe.spid)", h_q5)
        self.assertIn("sum(s.boxes)", h_q5)
        self.assertIn("g.region", h_q9)
        self.assertIn("pr.category", h_q9)

        # 5. Ollama client sets deterministic temperature & enlarged num_ctx
        q_client = _QueuedOpenAIClient(["SELECT 1"])
        out_txt, err_txt = call_llm(q_client, "Ollama (Local AI Offline)", "qwen2.5-coder:3b", "SELECT 1")
        self.assertIsNone(err_txt)
        self.assertEqual(out_txt, "SELECT 1")
        self.assertEqual(q_client.calls[0].get("temperature"), 0.1)
        self.assertEqual(((q_client.calls[0].get("extra_body") or {}).get("options") or {}).get("num_ctx"), 12288)
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
