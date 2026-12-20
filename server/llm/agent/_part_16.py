from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_pnl_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn Báo cáo kết quả kinh doanh / Lãi, Lỗ / Doanh thu - Chi phí - Lợi nhuận (P&L)
    trên CSDL Awesome Chocolates. Đảm bảo JOIN bảng products pr ON s.PID = pr.PID để lấy pr.Cost_per_box,
    tính đầy đủ 4 chỉ số tài chính: Doanh Thu, Chi Phí, Lợi Nhuận (hoặc Lợi Nhuận Ròng), Tỷ Suất Lợi Nhuận,
    và các chiều Sản Phẩm/Danh Mục/Kích Thước/Đội Ngũ/Quốc Gia/Khu Vực/Tháng/Quý/Năm."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    from server.llm.prompts import parse_top_bottom_extremes
    if parse_top_bottom_extremes(user_query)[0]:
        return auto_fix_chocolates_dual_extreme_query(sql, user_query, dialect=dialect)

    q_low = user_query.lower()
    sql_low = sql.lower()

    is_catalog_price_q = any(k in q_low for k in ["đơn giá niêm yết", "giá niêm yết", "cost per box cao nhất", "cost per box thấp nhất", "cost_per_box cao nhất", "cost_per_box thấp nhất"]) or (
        any(k in q_low for k in ["cost per box", "cost_per_box"]) and any(k in q_low for k in ["sản phẩm nào", "mặt hàng nào", "cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất"]) and not any(k in q_low for k in ["doanh thu", "sales", "lợi nhuận", "profit", "báo cáo"])
    )
    if is_catalog_price_q:
        return sql

    is_pnl_q = any(k in q_low for k in [
        "lãi, lỗ", "lãi lỗ", "lãi", "lỗ", "kết quả kinh doanh", "profit and loss", "p&l", "pnl", "cost_per_box",
        "chi phí", "cost", "giá vốn", "cogs", "lợi nhuận ròng", "net profit"
    ]) or (
        any(k in q_low for k in ["lợi nhuận", "profit", "biên lợi nhuận", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"])
        and any(k in q_low for k in ["tháng", "quý", "năm", "month", "quarter", "báo cáo", "doanh thu", "chi phí", "từng", "sản phẩm", "product", "category", "danh mục", "size", "kích thước"])
    )

    if not is_pnl_q:
        return sql

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "thị trường", "quốc gia", "country", "geo", "cost_per_box", "chi phí", "giá vốn", "sản phẩm", "category", "danh mục"])
    if not is_chocolates:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    date_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"
    qtr_expr = (
        "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        if is_sqlite else
        "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    )

    year_cond, year_val, year_range = _build_saledate_year_cond(q_low, is_sqlite=is_sqlite, alias="s")

    has_month = any(k in q_low for k in ["tháng", "month"])
    has_quarter = any(k in q_low for k in ["quý", "quarter"])
    has_country = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"])
    has_category = any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "nhóm hàng"])
    has_size = any(k in q_low for k in ["kích thước", "cỡ hộp"]) or bool(re.search(r"\bsize\b", q_low))
    has_region = bool(re.search(r"\bregion\b", q_low)) or any(k in q_low for k in ["khu vực", "apac", "europe", "americas"])
    has_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"]) and not has_category and not has_size
    has_team = any(k in q_low for k in ["team", "đội ngũ"]) or ("nhóm" in q_low and not has_category and not any(k in q_low for k in ["nhóm khách hàng", "nhóm ticket"]))

    profit_alias = "Lợi Nhuận Ròng ($)" if any(k in q_low for k in ["ròng", "net"]) else "Lợi Nhuận ($)"

    has_cost = "cost_per_box" in sql_low
    has_profit_calc = ("amount -" in sql_low or "amount-" in sql_low or "lợi nhuận" in sql_low or "profit" in sql_low or "grossmargin" in sql_low or "biên lợi nhuận" in sql_low)
    has_full_dims = True
    if has_quarter and ("quarter" not in sql_low and "quý" not in sql_low):
        has_full_dims = False
    if has_month and ("date_format" not in sql_low and "strftime" not in sql_low and "month" not in sql_low and "tháng" not in sql_low):
        has_full_dims = False
    if has_country and ("geo" not in sql_low and "quốc gia" not in sql_low and "country" not in sql_low):
        has_full_dims = False
    if has_category and ("category" not in sql_low and "danh mục" not in sql_low):
        has_full_dims = False
    if has_size and ("size" not in sql_low and "kích thước" not in sql_low):
        has_full_dims = False
    if has_region and ("region" not in sql_low and "khu vực" not in sql_low):
        has_full_dims = False
    if has_product and ("product" not in sql_low and "sản phẩm" not in sql_low):
        has_full_dims = False
    if has_team and ("team" not in sql_low and "đội ngũ" not in sql_low):
        has_full_dims = False

    has_standard_vi_aliases = (
        any(k in sql_low for k in ["tổng doanh thu", "doanh thu", "totalsales", "totalrevenue", "revenue"])
        and any(k in sql_low for k in ["tổng chi phí", "chi phí", "giá vốn", "totalcost", "totalcogs", "cogs"])
        and any(k in sql_low for k in ["lợi nhuận", "lãi", "biên lợi nhuận", "profit", "grossmargin", "margin"])
    )
    has_weird_en_alias = any(k in sql_low for k in ["total_returns", "total returns", "packaging_cost", "packaging cost", "box_cost", "box cost"])

    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    unwanted_limit = (not top_m and "limit " in sql_low)

    needs_fix = not (has_cost and has_profit_calc and has_full_dims and has_standard_vi_aliases and not has_weird_en_alias and not unwanted_limit) or "with " in sql_low
    if not needs_fix:
        return sql

    # 1. Báo cáo P&L theo Quốc Gia
    if has_country:
        conds = []
        if year_cond:
            conds.append(year_cond)
        where_clause = f"WHERE {' AND '.join(conds)}\n" if conds else ""

        if has_month and has_quarter:
            time_cols = f"    {date_expr} AS `Tháng`,\n    {qtr_expr} AS `Quý`,\n    g.Geo AS `Quốc Gia`,"
            group_cols = "`Tháng`, `Quý`, `Quốc Gia`"
            order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
        elif has_quarter:
            time_cols = f"    {qtr_expr} AS `Quý`,\n    g.Geo AS `Quốc Gia`,"
            group_cols = "`Quý`, `Quốc Gia`"
            order_col = f"`Quý` ASC, `{profit_alias}` DESC"
        elif has_month:
            time_cols = f"    {date_expr} AS `Tháng`,\n    g.Geo AS `Quốc Gia`,"
            group_cols = "`Tháng`, `Quốc Gia`"
            order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
        else:
            time_cols = "    g.Geo AS `Quốc Gia`,"
            group_cols = "`Quốc Gia`"
            order_col = f"`{profit_alias}` DESC"

        limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""

        return f"""SELECT 
{time_cols}
    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY {group_cols}
ORDER BY {order_col}{limit_clause}"""

    # 2. Báo cáo P&L theo Sản phẩm
    if has_product:
        conds = []
        if year_cond:
            conds.append(year_cond)
        where_clause = f"WHERE {' AND '.join(conds)}\n" if conds else ""

        if has_month:
            time_cols = f"    {date_expr} AS `Tháng`,\n    pr.Product AS `Sản Phẩm`,"
            group_cols = "`Tháng`, `Sản Phẩm`"
            order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
        elif has_quarter:
            time_cols = f"    {qtr_expr} AS `Quý`,\n    pr.Product AS `Sản Phẩm`,"
            group_cols = "`Quý`, `Sản Phẩm`"
            order_col = f"`Quý` ASC, `{profit_alias}` DESC"
        else:
            time_cols = "    pr.Product AS `Sản Phẩm`,\n    pr.Category AS `Danh Mục`,"
            group_cols = "`Sản Phẩm`, `Danh Mục`"
            if any(k in q_low for k in ["doanh thu cao nhất", "doanh thu giảm dần", "doanh số cao nhất"]):
                order_col = "`Tổng Doanh Thu ($)` DESC"
            elif any(k in q_low for k in ["chi phí cao nhất", "chi phí lớn nhất"]):
                order_col = "`Tổng Chi Phí ($)` DESC"
            elif any(k in q_low for k in ["tỷ suất cao nhất", "biên lợi nhuận cao nhất"]):
                order_col = "`Tỷ Suất Lợi Nhuận (%)` DESC"
            else:
                order_col = f"`{profit_alias}` DESC"

        limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""

        return f"""SELECT 
{time_cols}
    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}GROUP BY {group_cols}
ORDER BY {order_col}{limit_clause}"""

    # 3. Báo cáo P&L theo Đội ngũ / Team
    if has_team:
        conds = ["pe.Team != '' AND pe.Team IS NOT NULL"]
        if year_cond:
            conds.append(year_cond)
        where_clause = f"WHERE {' AND '.join(conds)}\n"

        if has_month:
            time_cols = f"    {date_expr} AS `Tháng`,\n    pe.Team AS `Đội Ngũ`,"
            group_cols = "`Tháng`, `Đội Ngũ`"
            order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
        elif has_quarter:
            time_cols = f"    {qtr_expr} AS `Quý`,\n    pe.Team AS `Đội Ngũ`,"
            group_cols = "`Quý`, `Đội Ngũ`"
            order_col = f"`Quý` ASC, `{profit_alias}` DESC"
        else:
            time_cols = "    pe.Team AS `Đội Ngũ`,"
            group_cols = "`Đội Ngũ`"
            order_col = f"`{profit_alias}` DESC"

        limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""

        return f"""SELECT 
{time_cols}
    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN people pe ON s.SPID = pe.SPID
{where_clause}GROUP BY {group_cols}
ORDER BY {order_col}{limit_clause}"""

    # 3b. Báo cáo P&L theo Danh mục (Category) / Kích thước (Size) / Khu vực (Region)
    if has_category or has_size:
        dim_col = "pr.Category" if has_category else "pr.Size"
        dim_alias = "Danh Mục" if has_category else "Kích Thước"
        conds = [year_cond] if year_cond else []
        where_clause = f"WHERE {' AND '.join(conds)}\n" if conds else ""
        if has_month:
            time_cols = f"    {date_expr} AS `Tháng`,\n    {dim_col} AS `{dim_alias}`,"
            group_cols = f"`Tháng`, `{dim_alias}`"
            order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
        elif has_quarter:
            time_cols = f"    {qtr_expr} AS `Quý`,\n    {dim_col} AS `{dim_alias}`,"
            group_cols = f"`Quý`, `{dim_alias}`"
            order_col = f"`Quý` ASC, `{profit_alias}` DESC"
        else:
            time_cols = f"    {dim_col} AS `{dim_alias}`,"
            group_cols = dim_col
            order_col = "`Tổng Doanh Thu ($)` DESC" if any(k in q_low for k in ["doanh thu", "doanh số"]) else f"`{profit_alias}` DESC"

        limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""
        return f"""SELECT 
{time_cols}
    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / NULLIF(SUM(s.Amount), 0), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}GROUP BY {group_cols}
ORDER BY {order_col}{limit_clause}"""

    # 4. Báo cáo P&L theo Thời gian (Tháng / Quý) hoặc Toàn công ty
    conds = []
    if year_cond:
        conds.append(year_cond)
    where_clause = f"WHERE {' AND '.join(conds)}\n" if conds else ""

    if has_month and has_quarter:
        time_cols = f"    {date_expr} AS `Tháng`,\n    {qtr_expr} AS `Quý`,\n"
        group_clause = "GROUP BY `Tháng`, `Quý`\n"
        order_clause = "ORDER BY `Tháng` ASC\n"
    elif has_month:
        time_cols = f"    {date_expr} AS `Tháng`,\n"
        group_clause = "GROUP BY `Tháng`\n"
        order_clause = "ORDER BY `Tháng` ASC\n"
    elif has_quarter:
        time_cols = f"    {qtr_expr} AS `Quý`,\n"
        group_clause = "GROUP BY `Quý`\n"
        order_clause = "ORDER BY `Quý` ASC\n"
    else:
        time_cols = ""
        group_clause = ""
        order_clause = ""

    return f"""SELECT 
{time_cols}    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}{group_clause}{order_clause}""".strip()


def auto_fix_chocolates_monthly_spread_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi tìm Sản phẩm / Nhân viên / Thị trường / Đội ngũ
    có sự thay đổi / biến động / dao động doanh thu lớn nhất giữa các tháng trong năm trên CSDL Awesome Chocolates.
    Ví dụ: 'Sản phẩm có sự thay đổi doanh thu lớn nhất trong các tháng đối với năm 2021'
    """
    if not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql
    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    has_change = any(k in q_low for k in ["thay đổi", "biến động", "dao động", "chênh lệch", "biên độ", "volatility", "spread", "fluctuation"])
    has_max = any(k in q_low for k in ["lớn nhất", "nhiều nhất", "mạnh nhất", "cao nhất", "rộng nhất", "largest", "highest", "most"])
    has_month = any(k in q_low for k in ["tháng", "month", "các tháng", "từng tháng", "giữa các tháng"])
    is_trend_how = any(k in q_low for k in ["như thế nào", "xu hướng", "diễn biến"]) and not any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "mạnh nhất", "biên độ"])

    if not (has_change and has_max and has_month) or is_trend_how:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    date_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"

    year_cond, year_val, _ = _build_saledate_year_cond(q_low, is_sqlite=is_sqlite, alias="s")

    is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
    metric_col = "s.Boxes" if is_boxes else "s.Amount"

    is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "salesperson"]) or bool(re.search(r"\brep\b", q_low))
    is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"])
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_person

    limit_val = extract_requested_limit(user_query)
    limit_clause = f"\nLIMIT {limit_val}" if limit_val else ""

    if is_person:
        ent_col = "pe.Salesperson AS Salesperson"
        ent_name = "Salesperson"
        ent_grp = "pe.SPID, pe.Salesperson"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_conds = [year_cond] if year_cond else []
    elif is_geo:
        ent_col = "g.Geo AS Market"
        ent_name = "Market"
        ent_grp = "g.GeoID, g.Geo"
        joins = "JOIN geo g ON s.GeoID = g.GeoID"
        where_conds = [year_cond] if year_cond else []
    elif is_team:
        ent_col = "pe.Team AS Team"
        ent_name = "Team"
        ent_grp = "pe.Team"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_conds = ["pe.Team != '' AND pe.Team IS NOT NULL"]
        if year_cond:
            where_conds.append(year_cond)
    else:  # Product
        ent_col = "pr.Product AS Product"
        ent_name = "Product"
        ent_grp = "pr.PID, pr.Product"
        joins = "JOIN products pr ON s.PID = pr.PID"
        where_conds = [year_cond] if year_cond else []

    where_clause = ("\n    WHERE " + " AND ".join(where_conds)) if where_conds else ""

    # Nếu SQL hiện tại đã có MonthlySales và MAX - MIN biên độ
    if "monthlysales" in sql_low and ("max(" in sql_low and "min(" in sql_low) and ("-" in sql_low):
        if is_geo and ("products" in sql_low or "pr.product" in sql_low) and "geo" not in sql_low:
            pass  # Xung đột thực thể: User hỏi Geo/Thị trường nhưng SQL lại là Product -> Phải tái tạo!
        elif is_person and ("products" in sql_low or "pr.product" in sql_low) and "people" not in sql_low:
            pass  # Xung đột thực thể: User hỏi Nhân sự nhưng SQL lại là Product -> Phải tái tạo!
        else:
            return sql

    return f"""WITH MonthlySales AS (
    SELECT 
        {ent_col},
        {date_expr} AS Month,
        SUM({metric_col}) AS MonthlyMetric
    FROM sales s
    {joins}{where_clause}
    GROUP BY {ent_grp}, Month
),
MonthlySpread AS (
    SELECT 
        {ent_name},
        MAX(MonthlyMetric) AS `Tháng Cao Nhất ($)`,
        MIN(MonthlyMetric) AS `Tháng Thấp Nhất ($)`,
        ROUND(MAX(MonthlyMetric) - MIN(MonthlyMetric), 2) AS `Biên Độ Thay Đổi ($)`,
        ROUND(AVG(MonthlyMetric), 2) AS `Doanh Thu TB/Tháng ($)`,
        ROUND(((MAX(MonthlyMetric) - MIN(MonthlyMetric)) / NULLIF(MIN(MonthlyMetric), 0)) * 100.0, 2) AS `Tỷ Lệ Biến Động (%)`
    FROM MonthlySales
    GROUP BY {ent_name}
)
SELECT 
    {ent_name},
    `Biên Độ Thay Đổi ($)`,
    `Tháng Cao Nhất ($)`,
    `Tháng Thấp Nhất ($)`,
    `Doanh Thu TB/Tháng ($)`,
    `Tỷ Lệ Biến Động (%)`
FROM MonthlySpread
ORDER BY `Biên Độ Thay Đổi ($)` DESC{limit_clause};""".strip()

