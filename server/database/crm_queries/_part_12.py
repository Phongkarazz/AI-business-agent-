from server.database.crm_queries._imports import *  # noqa: F401,F403

def _get_northwind_year_range(engine) -> tuple:
    """Tự động xác định khoảng năm của CSDL Northwind (MySQL & Classic SQLite)."""
    if not engine:
        return 2006, 2006
    try:
        m = _northwind_schema_map(engine)
        d_col = m["o_date_bare"]
        y_expr = _nw_year_expr(m, d_col)
        sql = build_select(
            m["q_orders"],
            f"MIN({y_expr}) AS min_y, MAX({y_expr}) AS max_y",
            where_expr=f"{d_col} IS NOT NULL AND {y_expr} BETWEEN 1990 AND 2099",
            semicolon=True,
        )
        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
            if not df.empty and pd.notna(df["min_y"].iloc[0]) and pd.notna(df["max_y"].iloc[0]):
                return int(df["min_y"].iloc[0]), int(df["max_y"].iloc[0])
    except Exception:
        pass
    return 2006, 2006


def fetch_northwind_overview_data(engine, start_year: int = 2006, end_year: int = 2006) -> dict:
    """Layer 0: Tổng quan Điều hành Chuỗi cung ứng & Doanh số (Northwind Traders Overview)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
    except Exception as e:
        return {"total_revenue": 0.0, "total_orders": 0, "active_products": 0, "total_customers": 0, "total_quantity": 0, "avg_order_value": 0.0, "trend_df": pd.DataFrame(), "category_df": pd.DataFrame(), "top_products_df": pd.DataFrame(), "geo_df": pd.DataFrame(), "sample_df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}

    y_expr = _nw_year_expr(m, m["o_date"])
    m_expr = _nw_month_expr(m, m["o_date"])
    where_c = f"WHERE {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}" if start_year and end_year else ""
    rev = m["line_rev"]

    sql_kpis = f"""SELECT
    COALESCE(SUM({rev}), 0) AS total_revenue,
    COUNT(DISTINCT {m['o_id']}) AS total_orders,
    COUNT(DISTINCT {m['od_prod']}) AS active_products,
    COUNT(DISTINCT {m['o_cust']}) AS total_customers,
    COALESCE(SUM({m['od_qty']}), 0) AS total_quantity
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
{where_c};"""

    sql_trend = f"""SELECT
    {m_expr} AS Month,
    SUM({rev}) AS Revenue,
    COUNT(DISTINCT {m['o_id']}) AS Orders,
    SUM({m['od_qty']}) AS Quantity
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
{where_c}
GROUP BY Month
ORDER BY Month ASC;"""

    cat_grp = [m["cat_group_col"]] if m["cat_group_col"] else []
    sql_cat = f"""SELECT
    {m['cat_expr']} AS Category,
    SUM({rev}) AS Revenue,
    SUM({m['od_qty']}) AS Quantity,
    COUNT(DISTINCT {m['o_id']}) AS Orders
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
JOIN {m['q_prod']} p ON {m['od_prod']} = {m['p_id']}
{m['cat_join_sql']}
{where_c}
GROUP BY {', '.join(cat_grp) if cat_grp else 'Category'}
ORDER BY Revenue DESC;"""

    tp_grp = [m["p_name"]] + cat_grp
    sql_top_prod = f"""SELECT
    {m['p_name']} AS Product,
    {m['cat_expr']} AS Category,
    SUM({rev}) AS Revenue,
    SUM({m['od_qty']}) AS Quantity
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
JOIN {m['q_prod']} p ON {m['od_prod']} = {m['p_id']}
{m['cat_join_sql']}
{where_c}
GROUP BY {', '.join(tp_grp)}
ORDER BY Revenue DESC
LIMIT 5;"""

    country_expr = f"COALESCE({m['c_country']}, {m['o_ship_country']}, 'Unknown')" if m["c_country"] != "NULL" else f"COALESCE({m['o_ship_country']}, 'Unknown')"
    sql_geo = f"""SELECT
    {country_expr} AS Country,
    SUM({rev}) AS Revenue,
    COUNT(DISTINCT {m['o_id']}) AS Orders
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
LEFT JOIN {m['q_cust']} c ON {m['o_cust']} = {m['c_id']}
{where_c}
GROUP BY Country
ORDER BY Revenue DESC
LIMIT 8;"""

    sql_sample = f"""SELECT
    {m['o_id']} AS OrderID,
    {m['c_contact']} AS Customer,
    {m['p_name']} AS Product,
    {m['od_qty']} AS Qty,
    {m['od_price']} AS UnitPrice,
    ROUND({rev}, 2) AS TotalAmount,
    {m['o_date']} AS OrderDate
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
JOIN {m['q_prod']} p ON {m['od_prod']} = {m['p_id']}
LEFT JOIN {m['q_cust']} c ON {m['o_cust']} = {m['c_id']}
{where_c}
ORDER BY {m['o_date']} DESC, {m['o_id']} DESC
LIMIT 100;"""

    try:
        with engine.connect() as conn:
            kpi_df = pd.read_sql(text(sql_kpis), conn)
            trend_df = pd.read_sql(text(sql_trend), conn)
            cat_df = pd.read_sql(text(sql_cat), conn)
            top_prod_df = pd.read_sql(text(sql_top_prod), conn)
            geo_df = pd.read_sql(text(sql_geo), conn)
            sample_df = pd.read_sql(text(sql_sample), conn)

        total_rev = float(kpi_df["total_revenue"].iloc[0] or 0.0) if not kpi_df.empty else 0.0
        total_orders = int(kpi_df["total_orders"].iloc[0] or 0) if not kpi_df.empty else 0
        active_prods = int(kpi_df["active_products"].iloc[0] or 0) if not kpi_df.empty else 0
        total_custs = int(kpi_df["total_customers"].iloc[0] or 0) if not kpi_df.empty else 0
        total_qty = int(kpi_df["total_quantity"].iloc[0] or 0) if not kpi_df.empty else 0
        avg_order = round(total_rev / max(1, total_orders), 2)

        if not cat_df.empty and total_rev > 0:
            cat_df["SharePct"] = (cat_df["Revenue"] / total_rev * 100).round(1)

        anomalies = []
        if not top_prod_df.empty:
            star_prod = top_prod_df.iloc[0]
            anomalies.append({
                "title": f"Sản phẩm chủ lực: {star_prod['Product']} đạt doanh số ${star_prod['Revenue']:,.2f}",
                "severity": "CRITICAL",
                "metrics_summary": f"Đã xuất bán {int(star_prod['Quantity']):,} sản phẩm thuộc danh mục {star_prod['Category']}.",
                "root_cause": "Nhu cầu thị trường cao và chuỗi cung ứng ổn định cho mặt hàng này.",
                "quantified_impact": f"Chiếm {round(star_prod['Revenue']/max(1, total_rev)*100, 1)}% tổng doanh thu toàn hệ thống."
            })
        if not cat_df.empty:
            top_cat = cat_df.iloc[0]
            share_v = top_cat["SharePct"] if "SharePct" in cat_df.columns else 0.0
            anomalies.append({
                "title": f"Danh mục dẫn đầu doanh số: {top_cat['Category']} (${top_cat['Revenue']:,.2f})",
                "severity": "WARNING",
                "metrics_summary": f"Đóng góp {share_v}% tổng doanh số qua {int(top_cat['Orders']):,} đơn đặt hàng.",
                "root_cause": "Dòng sản phẩm cốt lõi có vòng quay tồn kho nhanh và biên lợi nhuận tốt.",
                "quantified_impact": "Đóng vai trò then chốt trong tăng trưởng dòng tiền doanh nghiệp."
            })

        return {
            "total_revenue": total_rev,
            "total_orders": total_orders,
            "active_products": active_prods,
            "total_customers": total_custs,
            "total_quantity": total_qty,
            "avg_order_value": avg_order,
            "trend_df": trend_df,
            "category_df": cat_df,
            "top_products_df": top_prod_df,
            "geo_df": geo_df,
            "sample_df": sample_df,
            "anomalies": anomalies,
            "sql": f"{sql_kpis}\n\n{sql_trend}\n\n{sql_cat}\n\n{sql_top_prod}",
            "exec_time_ms": round((time.time() - start_t) * 1000, 2)
        }
    except Exception as e:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "active_products": 0,
            "total_customers": 0,
            "total_quantity": 0,
            "avg_order_value": 0.0,
            "trend_df": pd.DataFrame(),
            "category_df": pd.DataFrame(),
            "top_products_df": pd.DataFrame(),
            "geo_df": pd.DataFrame(),
            "sample_df": pd.DataFrame(),
            "anomalies": [],
            "sql": str(e),
            "exec_time_ms": 0.0
        }


def fetch_northwind_products_data(engine, start_year: int = 2006, end_year: int = 2006) -> dict:
    """Layer 1: Phân tích Danh mục & Sản phẩm (Products & Catalog Intelligence)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
        y_expr = _nw_year_expr(m, m["o_date"])
        date_join = f" AND {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}" if start_year and end_year else ""
        rev = m["line_rev"]
        grp_cols = [m["p_id"], m["p_name"]]
        if m["p_code"] != m["p_id"]:
            grp_cols.append(m["p_code"])
        if m["cat_group_col"]:
            grp_cols.append(m["cat_group_col"])
        if m["p_price"] != "0":
            grp_cols.append(m["p_price"])

        if m["p_cost"]:
            grp_cols.append(m["p_cost"])
            select_extra = f"""{m['p_cost']} AS StandardCost,
    {m['p_price']} AS ListPrice,
    ROUND({m['p_price']} - {m['p_cost']}, 2) AS UnitMargin,
    ROUND(({m['p_price']} - {m['p_cost']}) / NULLIF({m['p_price']}, 0) * 100, 1) AS MarginPct,"""
        else:
            stock_col = f", {m['p_stock']} AS UnitsInStock" if m["p_stock"] else ""
            order_col = f", {m['p_on_order']} AS UnitsOnOrder" if m["p_on_order"] else ""
            if m["p_stock"]:
                grp_cols.append(m["p_stock"])
            if m["p_on_order"]:
                grp_cols.append(m["p_on_order"])
            select_extra = f"""{m['p_price']} AS UnitPrice{stock_col}{order_col},"""

        sql = f"""SELECT
    {m['p_id']} AS ProductID,
    {m['p_code']} AS CodeOrPack,
    {m['p_name']} AS ProductName,
    {m['cat_expr']} AS Category,
    {select_extra}
    COALESCE(SUM({m['od_qty']}), 0) AS UnitsSold,
    ROUND(COALESCE(SUM({rev}), 0), 2) AS TotalRevenue
FROM {m['q_prod']} p
{m['cat_join_sql']}
LEFT JOIN {m['q_od']} od ON {m['p_id']} = {m['od_prod']}
LEFT JOIN {m['q_orders']} o ON {m['od_ord']} = {m['o_id']}{date_join}
GROUP BY {', '.join(grp_cols)}
ORDER BY TotalRevenue DESC;"""

        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
        return {"df": df, "anomalies": [], "sql": sql, "exec_time_ms": round((time.time() - start_t) * 1000, 2)}
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def fetch_northwind_orders_data(engine, start_year: int = 2006, end_year: int = 2006) -> dict:
    """Layer 2: Phân tích Đơn hàng & Vận chuyển (Orders & Fulfillment Operations)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
        y_expr = _nw_year_expr(m, m["o_date"])
        where_c = f"WHERE {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}" if start_year and end_year else ""
        pay_sel = f",\n    {m['o_pay_type']} AS PaymentType" if m["o_pay_type"] else ""

        grp_cols = [m["o_id"], m["o_date"]]
        for c_cand in (m["o_shipped"], m["c_company"], m["o_ship_city"], m["o_ship_country"], m["o_ship_fee"], m["o_pay_type"]):
            if c_cand and c_cand not in ("NULL", "0"):
                grp_cols.append(c_cand)
        grp_cols.extend(m["c_group_cols"])
        grp_cols.extend(m["e_group_cols"])

        sql = f"""SELECT
    {m['o_id']} AS OrderID,
    {m['o_date']} AS OrderDate,
    {m['o_shipped']} AS ShippedDate,
    {m['c_contact']} AS Customer,
    {m['c_company']} AS Company,
    {m['e_name']} AS SalesRep,
    {m['o_ship_city']} AS ShipCity,
    {m['o_ship_country']} AS ShipCountry,
    {m['o_ship_fee']} AS ShippingFee{pay_sel},
    ROUND(SUM({m['line_rev']}), 2) AS OrderValue
FROM {m['q_orders']} o
JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
LEFT JOIN {m['q_cust']} c ON {m['o_cust']} = {m['c_id']}
LEFT JOIN {m['q_emp']} e ON {m['o_emp']} = {m['e_id']}
{where_c}
GROUP BY {', '.join(grp_cols)}
ORDER BY {m['o_date']} DESC
LIMIT 150;"""

        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
        return {"df": df, "anomalies": [], "sql": sql, "exec_time_ms": round((time.time() - start_t) * 1000, 2)}
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def fetch_northwind_employees_data(engine, start_year: int = 2006, end_year: int = 2006) -> dict:
    """Layer 3: Phân tích Đội ngũ Sales & Đại diện bán hàng (Sales Reps & Team)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
        y_expr = _nw_year_expr(m, m["o_date"])
        date_join = f" AND {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}" if start_year and end_year else ""
        rev = m["line_rev"]
        grp_cols = [m["e_id"]] + m["e_group_cols"]
        for c_cand in (m["e_title"], m["e_city"], m["e_country"]):
            if c_cand and c_cand != "NULL":
                grp_cols.append(c_cand)

        sql = f"""SELECT
    {m['e_id']} AS EmployeeID,
    {m['e_name']} AS SalesRep,
    {m['e_title']} AS JobTitle,
    {m['e_city']} AS City,
    {m['e_country']} AS Country,
    COUNT(DISTINCT {m['o_id']}) AS TotalOrders,
    ROUND(COALESCE(SUM({rev}), 0), 2) AS TotalRevenue,
    ROUND(COALESCE(SUM({rev}), 0) / NULLIF(COUNT(DISTINCT {m['o_id']}), 0), 2) AS AvgDealSize
FROM {m['q_emp']} e
LEFT JOIN {m['q_orders']} o ON {m['e_id']} = {m['o_emp']}{date_join}
LEFT JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
GROUP BY {', '.join(grp_cols)}
ORDER BY TotalRevenue DESC;"""

        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
        return {"df": df, "anomalies": [], "sql": sql, "exec_time_ms": round((time.time() - start_t) * 1000, 2)}
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def fetch_northwind_customers_data(engine, start_year: int = 2006, end_year: int = 2006) -> dict:
    """Layer 4: Phân tích Khách hàng & Thị trường (Global Customers Intelligence)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
        y_expr = _nw_year_expr(m, m["o_date"])
        date_join = f" AND {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}" if start_year and end_year else ""
        rev = m["line_rev"]
        grp_cols = [m["c_id"]] + m["c_group_cols"]
        for c_cand in (m["c_company"], m["c_title"], m["c_city"], m["c_country"]):
            if c_cand and c_cand != "NULL":
                grp_cols.append(c_cand)

        sql = f"""SELECT
    {m['c_id']} AS CustomerID,
    {m['c_company']} AS Company,
    {m['c_contact']} AS ContactName,
    {m['c_title']} AS JobTitle,
    {m['c_city']} AS City,
    {m['c_country']} AS Country,
    COUNT(DISTINCT {m['o_id']}) AS OrdersCount,
    ROUND(COALESCE(SUM({rev}), 0), 2) AS TotalSpend
FROM {m['q_cust']} c
LEFT JOIN {m['q_orders']} o ON {m['c_id']} = {m['o_cust']}{date_join}
LEFT JOIN {m['q_od']} od ON {m['o_id']} = {m['od_ord']}
GROUP BY {', '.join(grp_cols)}
ORDER BY TotalSpend DESC;"""

        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
        return {"df": df, "anomalies": [], "sql": sql, "exec_time_ms": round((time.time() - start_t) * 1000, 2)}
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}

