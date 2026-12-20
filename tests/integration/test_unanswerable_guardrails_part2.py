"""Split test suite for test_unanswerable_guardrails (part 2)."""

import unittest
from tests.integration._test_unanswerable_guardrails_shared import *  # noqa: F401,F403
from tests.integration._test_unanswerable_guardrails_shared import _TestUnanswerableGuardrailsBase


class TestUnanswerableGuardrailsPart2(_TestUnanswerableGuardrailsBase, unittest.TestCase):
    def test_cross_domain_sales_crm_and_fail_closed_auditor_gate(self) -> None:
        cross_q = (
            "Trong năm 2023, quốc gia (Geo) nào có doanh thu cao nhất "
            "nhưng đồng thời ghi nhận bao nhiêu ticket loại Bug?"
        )

        # 1. Cross-domain rules, targeted hint & few-shot selection must prioritize 2-CTE CRM+Sales
        rules = get_db_specific_rules(self.demo_schema, user_query=cross_q)
        self.assertLess(len(rules), 2500)
        self.assertIn("SalesAgg", rules)
        self.assertIn("TicketAgg", rules)

        hint = get_targeted_hint(cross_q, self.demo_schema, dialect="SQLite")
        self.assertIn("SalesAgg", hint)
        self.assertIn("TicketAgg", hint)
        self.assertIn("2023", hint)
        self.assertIn("Bug", hint)
        self.assertIn("LIMIT 1", hint)

        shots = select_dynamic_few_shots(
            cross_q, schema_context=self.demo_schema, dialect="SQLite", top_k=2
        )
        self.assertTrue(shots)
        self.assertEqual(shots[0]["id"], "choco_country_revenue_and_bug_tickets_2023")

        # 2. Evaluator must reject drifted Top-5 2021 Products SQL, raw Cartesian joins, and missing Bug filter
        drifted_sql = (
            "SELECT pr.Product, SUM(s.Amount) AS TotalSales "
            "FROM sales s JOIN products pr ON s.PID = pr.PID "
            "WHERE strftime('%Y', s.SaleDate) = '2021' "
            "GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5"
        )
        drifted_df = pd.DataFrame({"Product": ["70% Dark Bites", "Eclairs"], "TotalSales": [587379, 580000]})
        ev_drift = evaluate_execution(cross_q, drifted_sql, drifted_df, self.demo_schema, lang="vi")
        self.assertEqual(ev_drift.get("verdict"), "FAIL")
        self.assertFalse(ev_drift["criteria"]["semantic_alignment"]["passed"])
        self.assertFalse(ev_drift["criteria"]["temporal_validity"]["passed"])
        self.assertFalse(ev_drift["criteria"]["comparative_sufficiency"]["passed"])

        cartesian_sql = (
            "SELECT g.Geo, SUM(s.Amount) AS TotalSales, COUNT(DISTINCT t.TicketID) AS BugTickets "
            "FROM sales s JOIN geo g ON s.GeoID = g.GeoID "
            "JOIN crm_tickets t ON g.GeoID = t.GeoID "
            "WHERE t.Type = 'Bug' AND strftime('%Y', s.SaleDate) = '2023' "
            "GROUP BY g.Geo ORDER BY TotalSales DESC LIMIT 1"
        )
        ev_cart = evaluate_execution(
            cross_q,
            cartesian_sql,
            pd.DataFrame({"Geo": ["Australia"], "TotalSales": [1854356], "BugTickets": [55]}),
            self.demo_schema,
            lang="vi",
        )
        self.assertFalse(ev_cart["criteria"]["semantic_alignment"]["passed"])

        no_bug_sql = (
            "WITH SalesAgg AS (SELECT GeoID, SUM(Amount) AS TotalSales FROM sales WHERE strftime('%Y', SaleDate) = '2023' GROUP BY GeoID), "
            "TicketAgg AS (SELECT GeoID, COUNT(DISTINCT TicketID) AS BugTickets FROM crm_tickets WHERE strftime('%Y', CreatedAt) = '2023' GROUP BY GeoID) "
            "SELECT g.Geo, sa.TotalSales, ta.BugTickets FROM geo g JOIN SalesAgg sa ON g.GeoID = sa.GeoID LEFT JOIN TicketAgg ta ON g.GeoID = ta.GeoID "
            "ORDER BY sa.TotalSales DESC LIMIT 1"
        )
        ev_nobug = evaluate_execution(
            cross_q,
            no_bug_sql,
            pd.DataFrame({"Geo": ["Australia"], "TotalSales": [1854356], "BugTickets": [200]}),
            self.demo_schema,
            lang="vi",
        )
        self.assertFalse(ev_nobug["criteria"]["semantic_alignment"]["passed"])

        valid_sql = (
            "WITH SalesAgg AS ("
            "SELECT s.GeoID, SUM(s.Amount) AS TotalSales FROM sales s "
            "WHERE strftime('%Y', s.SaleDate) = '2023' GROUP BY s.GeoID), "
            "TicketAgg AS ("
            "SELECT t.GeoID, COUNT(DISTINCT t.TicketID) AS BugTickets FROM crm_tickets t "
            "WHERE t.Type = 'Bug' AND strftime('%Y', t.CreatedAt) = '2023' GROUP BY t.GeoID) "
            "SELECT g.Geo AS Country, sa.TotalSales, ta.BugTickets "
            "FROM geo g JOIN SalesAgg sa ON g.GeoID = sa.GeoID "
            "LEFT JOIN TicketAgg ta ON g.GeoID = ta.GeoID "
            "ORDER BY sa.TotalSales DESC LIMIT 1"
        )
        df_valid = pd.read_sql_query(valid_sql, self.demo_engine)
        self.assertEqual(len(df_valid), 1)
        self.assertEqual(df_valid.iloc[0]["Country"], "Australia")
        self.assertEqual(int(df_valid.iloc[0]["TotalSales"]), 1854356)
        self.assertEqual(int(df_valid.iloc[0]["BugTickets"]), 55)
        ev_valid = evaluate_execution(cross_q, valid_sql, df_valid, self.demo_schema, lang="vi")
        self.assertEqual(ev_valid.get("verdict"), "PASS")
        self.assertEqual(ev_valid.get("score"), 100)

        # 3. Domain auto-fix must preserve CustomerID CRM+sales queries and repair drifted cross-domain SQL
        cust_sql = "SELECT s.CustomerID, SUM(s.Amount) AS Rev FROM sales s LEFT JOIN crm_tickets t ON s.CustomerID = t.CustomerID GROUP BY s.CustomerID"
        self.assertEqual(
            auto_fix_chocolates_sales_crm_tickets_query(
                cust_sql, "Top 5 khách hàng CustomerID từng gửi ticket?", self.demo_schema, dialect="SQLite"
            ),
            cust_sql,
        )
        repaired_sql = auto_fix_chocolates_sales_crm_tickets_query(
            drifted_sql, cross_q, self.demo_schema, dialect="SQLite"
        )
        df_repaired = pd.read_sql_query(repaired_sql, self.demo_engine)
        self.assertEqual(df_repaired.iloc[0]["Country"], "Australia")
        self.assertEqual(int(df_repaired.iloc[0]["BugTickets"]), 55)

        # 4. Fail-Closed Auditor Gate: persistent semantic+temporal drift across all 3 attempts must NOT leak wrong df
        wrong_prod_2021_sql = (
            "SELECT pr.Product, SUM(s.Amount) AS TotalSales "
            "FROM sales s JOIN products pr ON s.PID = pr.PID "
            "WHERE strftime('%Y', s.SaleDate) = '2021' GROUP BY pr.Product"
        )
        client_stubborn_drift = _QueuedOpenAIClient([wrong_prod_2021_sql] * 6)
        with mock.patch("server.llm.datamate_bridge.detect_legacy_schema_gap", return_value=None):
            res_fail_closed = run_agent(
                user_query="Trong năm 2023, doanh thu theo từng Quốc gia (Geo) là bao nhiêu?",
                client=client_stubborn_drift,
                provider="Ollama (Local AI Offline)",
                model_name="qwen2.5-coder:3b",
                engine=self.demo_engine,
                schema_context=self.demo_schema,
                dialect="SQLite",
                lang="vi",
            )
        self.assertIsNone(res_fail_closed.get("df"))
        self.assertEqual((res_fail_closed.get("evaluator") or {}).get("verdict"), "FAIL")
        self.assertIn("🛡️", res_fail_closed.get("explanation", ""))
        self.assertTrue(res_fail_closed.get("followups"))

    def test_vietnamese_homographs_and_classic_northwind_schema_handling(self) -> None:
        from sqlalchemy import create_engine, text as sa_text
        from server.llm.prompts import extract_tables_from_schema

        nw_eng = create_engine("sqlite:///:memory:")
        try:
            with nw_eng.begin() as conn:
                conn.execute(sa_text('CREATE TABLE Categories (CategoryID INT, CategoryName TEXT, Description TEXT)'))
                conn.execute(sa_text('CREATE TABLE Customers (CustomerID TEXT, CompanyName TEXT, ContactName TEXT, Country TEXT)'))
                conn.execute(sa_text('CREATE TABLE Orders (OrderID INT, CustomerID TEXT, EmployeeID INT, OrderDate TEXT)'))
                conn.execute(sa_text('CREATE TABLE "Order Details" (OrderID INT, ProductID INT, UnitPrice REAL, Quantity INT, Discount REAL)'))
                conn.execute(sa_text('CREATE TABLE Products (ProductID INT, ProductName TEXT, CategoryID INT, UnitPrice REAL)'))
                conn.execute(sa_text('CREATE TABLE Employees (EmployeeID INT, FirstName TEXT, LastName TEXT)'))
                conn.execute(sa_text('CREATE TABLE Suppliers (SupplierID INT, CompanyName TEXT)'))
            nw_schema = auto_extract_schema(nw_eng)

            # 1. Vietnamese "các" and "vật" must NOT false-trigger CAC marketing or VAT invoice blocks
            self.assertIsNone(
                detect_legacy_schema_gap(
                    "Thống kê tổng quan các chỉ số chính của bảng Categories",
                    engine=nw_eng,
                    schema_context=nw_schema,
                    lang="vi",
                )
            )
            self.assertIsNone(
                detect_legacy_schema_gap(
                    "Tổng tiền vật liệu theo từng khách hàng là bao nhiêu?",
                    engine=nw_eng,
                    schema_context=nw_schema,
                    lang="vi",
                )
            )

            # 2. Classic Northwind tables with spaces must be parsed and receive Classic SQLite rules
            extracted = extract_tables_from_schema(nw_schema)
            self.assertIn("order details", extracted)
            self.assertIn("categories", extracted)
            rules = get_db_specific_rules(nw_schema, user_query="Thống kê bảng Categories")
            self.assertIn('"Order Details"', rules)
            self.assertNotIn("p.category,", rules.lower())
        finally:
            nw_eng.dispose()

    def test_geo_city_blocked_on_cafe_pho_viet_but_allowed_on_chocolates(self) -> None:
        from server.engine.agent import check_preflight_unanswerable, classify_expected_type
        from server.database.business_upload import build_datamate_workspace_engine, compose_connection_schema

        cafe_dir = PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet"
        eng, know = build_datamate_workspace_engine(cafe_dir)
        try:
            schema = compose_connection_schema(auto_extract_schema(eng, force_refresh=True), "", know)
            q = "Tỷ lệ đóng góp đơn giá của từng thành phố vào tổng số"
            gap = detect_legacy_schema_gap(q, engine=eng, schema_context=schema, lang="vi")
            self.assertIsNotNone(gap)
            self.assertIn("địa bàn", gap)

            pre = check_preflight_unanswerable(q, know.data_max_date or "2026-10-06", know, classify_expected_type(q))
            self.assertIsNotNone(pre)
            self.assertIn("thành phố", pre)

            # Demo DB with geo/Location must still allow geographic breakdown queries
            self.assertIsNone(
                detect_legacy_schema_gap(
                    "Doanh thu theo từng thành phố hoặc quốc gia?",
                    engine=self.demo_engine,
                    schema_context=self.demo_schema,
                    lang="vi",
                )
            )

            # Weather / general non-business / named city queries must be blocked across all layers
            from server.analytics.heuristics import is_non_data_conversational
            for oos_q in (
                "Hà Nội hôm nay có mưa không",
                "ha noi hom nay co mua khong",
                "Thời tiết Hà Nội hôm nay có mưa không?",
                "Hnay nhiệt độ cao nhất là bao nhiêu?",
                "Giá vàng hôm nay bao nhiêu?",
            ):
                self.assertTrue(is_non_data_conversational(oos_q, schema_context=schema), msg=oos_q)
                self.assertIsNotNone(
                    check_preflight_unanswerable(oos_q, know.data_max_date or "2026-10-06", know, classify_expected_type(oos_q)),
                    msg=oos_q,
                )
                self.assertIsNotNone(
                    detect_legacy_schema_gap(oos_q, engine=eng, schema_context=schema, lang="vi"),
                    msg=oos_q,
                )
                res_dm = run_agent(
                    user_query=oos_q,
                    client=_QueuedOpenAIClient(['{"status": "ok", "sql": "SELECT COUNT(*) FROM donhang"}']),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    engine=eng,
                    schema_context=schema,
                    dialect="SQLite",
                    lang="vi",
                    datamate_knowledge=know,
                )
                self.assertIsNone(res_dm.get("sql"), msg=oos_q)
                self.assertIsNone(res_dm.get("df"), msg=oos_q)
                self.assertEqual((res_dm.get("evaluator") or {}).get("verdict"), "UNANSWERABLE_BLOCKED", msg=oos_q)

            # Named city business query on cafe_pho_viet (no geo/city column) must also be blocked
            city_biz_q = "Doanh thu tại Hà Nội hôm nay là bao nhiêu?"
            self.assertIsNotNone(
                check_preflight_unanswerable(city_biz_q, know.data_max_date or "2026-10-06", know, classify_expected_type(city_biz_q))
            )

            # Valid 'mua' (buy) business query on cafe_pho_viet must NOT be misclassified as weather 'mưa'
            buy_q = "Hôm nay có đơn hàng nào mua cà phê không?"
            self.assertFalse(is_non_data_conversational(buy_q, schema_context=schema))
            self.assertIsNone(
                check_preflight_unanswerable(buy_q, know.data_max_date or "2026-10-06", know, classify_expected_type(buy_q))
            )
        finally:
            eng.dispose()

    def test_scalar_multi_kpi_insight_does_not_treat_number_as_entity(self) -> None:
        import pandas as pd
        from server.analytics.heuristics import (
            extract_selectable_units,
            generate_hypothesis_tree,
            generate_persona_action_plan,
            select_primary_insight_columns,
            split_insight_sections,
        )
        from apps.web.visualization.charts import format_col_title

        df = pd.DataFrame([{"tong_doanh_thu": 1262000, "so_don_ho_le": 9}])
        q = "Tổng Doanh Thu và số đơn hợp lệ trong tháng 10/2026 là bao nhiêu?"

        val_col, name_col = select_primary_insight_columns(df, q)
        self.assertEqual(val_col, "tong_doanh_thu")
        self.assertIsNone(name_col)

        self.assertEqual(format_col_title("so_don_ho_le"), "Số Đơn Hợp Lệ")
        self.assertEqual(format_col_title("so_don_hop_le"), "Số Đơn Hợp Lệ")

        sections = split_insight_sections("", df, user_query=q, is_en=False)
        for sec in (sections["anomaly"], sections["hypothesis"], sections["action_plan"]):
            self.assertNotIn("Thực thể Trọng tâm: **1262000**", sec)
            self.assertNotIn("Thực thể Trọng tâm: 1262000", sec)
        self.assertIn("Tổng Doanh Thu", sections["anomaly"])
        self.assertIn("Số Đơn Hợp Lệ", sections["anomaly"])
        self.assertIn("140,222 đ/đơn", sections["anomaly"])
        self.assertNotIn(r"\$", sections["anomaly"])

        ht = generate_hypothesis_tree(df, user_query=q, is_en=False)
        self.assertEqual(ht["top_entity"], "Tổng Doanh Thu")
        self.assertNotIn("'1262000'", ht["problem_statement"])
        self.assertNotIn("'1262000'", ht["conclusion"])
        self.assertIn("Tổng Doanh Thu", ht["problem_statement"])

        units_info = extract_selectable_units(df, user_query=q, is_en=False)
        self.assertFalse(units_info["has_units"])
        self.assertEqual(units_info["unit_options"], [])
        self.assertIsNone(units_info["unit_col"])

        plan = generate_persona_action_plan(
            df,
            persona="ceo",
            user_query=q,
            is_en=False,
        )
        plan_str = str(plan)
        self.assertNotIn("Tỷ trọng dẫn đầu (1262000)", plan_str)
        self.assertNotIn("Mũi nhọn: 1262000", plan_str)
        self.assertNotIn("Vùng cần nâng: 1262000", plan_str)
        self.assertIn("Tổng Doanh Thu", plan_str)
        self.assertIn("Số Đơn Hợp Lệ", plan_str)

    def test_ordinal_rank_third_product_with_revenue_on_cafe_pho_viet(self) -> None:
        from unittest.mock import patch
        from server.engine.agent import classify_expected_type, extract_ordinal_rank, rewrite_ranked_entity_sql
        from server.database.business_upload import build_datamate_workspace_engine
        from server.llm.datamate_bridge import run_datamate_enhanced_turn
        from apps.web.visualization.charts import format_col_title

        q = "Sản phẩm có doanh thu cao thứ 3 là sản phẩm nào"
        self.assertEqual(extract_ordinal_rank(q), (3, "DESC"))
        self.assertEqual(extract_ordinal_rank("Món bán chạy thứ 2 là món nào"), (2, "DESC"))
        self.assertEqual(extract_ordinal_rank("Sản phẩm có doanh thu thấp thứ 2"), (2, "ASC"))
        self.assertIsNone(extract_ordinal_rank("Doanh thu ngày thứ 3 tuần trước là bao nhiêu"))
        self.assertIsNone(extract_ordinal_rank("Top 3 sản phẩm có doanh thu cao nhất"))

        self.assertEqual(classify_expected_type(q).expected_type, "string")
        self.assertEqual(format_col_title("ten_mon"), "Tên Món")
        self.assertEqual(format_col_title("tong_doanh_thu"), "Tổng Doanh Thu ($)")

        raw_bad_sql = (
            "SELECT ten_mon FROM donhang WHERE trang_thai = 'Hoàn thành' "
            "GROUP BY ten_mon ORDER BY SUM(thanh_tien) DESC LIMIT 3"
        )
        rewritten = rewrite_ranked_entity_sql(raw_bad_sql, q, use_round_half_up=True)
        self.assertIn("ROUND_HALF_UP(SUM(thanh_tien), 0) AS tong_doanh_thu", rewritten)
        self.assertIn("LIMIT 1 OFFSET 2", rewritten)

        eng, know = build_datamate_workspace_engine(PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / "cafe_pho_viet")
        try:
            with patch(
                "server.llm.datamate_bridge.VeraxusClientLLMBackend.generate",
                return_value='{"status": "ok", "sql": "' + raw_bad_sql + '"}',
            ):
                res = run_datamate_enhanced_turn(
                    user_query=q,
                    client=object(),
                    provider="Ollama (Local AI Offline)",
                    model_name="qwen2.5-coder:3b",
                    knowledge=know,
                    lang="vi",
                )
            df = res.get("df")
            self.assertIsNotNone(df)
            self.assertEqual(len(df), 1)
            self.assertEqual(list(df.columns), ["ten_mon", "tong_doanh_thu"])
            self.assertEqual(df.iloc[0]["ten_mon"], "Bạc xỉu")
            self.assertEqual(int(df.iloc[0]["tong_doanh_thu"]), 195000)
            self.assertIn("Bạc xỉu", res.get("explanation", ""))
            self.assertIn("195.000 VNĐ", res.get("explanation", ""))
        finally:
            eng.dispose()


if __name__ == "__main__":
    unittest.main()
