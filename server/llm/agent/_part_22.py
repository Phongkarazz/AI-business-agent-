from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_order_benchmark_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi phân tích tỷ trọng / số lượng đơn hàng
    có doanh số / số lượng lớn hơn (hoặc nhỏ hơn) mức trung bình trên CSDL Awesome Chocolates.
    Ví dụ: 'Tỷ trọng các đơn hàng có doanh số lớn hơn doanh số trung bình năm 2021'
    """
    if not user_query:
        return sql
    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    is_order = any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
    is_avg = any(k in q_low for k in ["trung bình", "bình quân", "avg", "average", "ngưỡng trung bình", "mức tb"])
    is_compare = any(k in q_low for k in [
        "lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", "nhiều hơn", ">", ">=",
        "nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "<", "<=", "vượt mức", "vượt trên"
    ])
    is_share = any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "phần trăm", "percentage", "share", "bao nhiêu", "số lượng", "đếm", "phân loại"])

    if not (is_order and is_avg and (is_compare or is_share)):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất năm nếu có (VD: 2021, 2022)
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None

    # Kiểm tra metric: hộp (Boxes) hay doanh số (Amount)
    is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
    metric_col = "s.Boxes" if is_boxes else "s.Amount"
    metric_label = "Số Hộp" if is_boxes else "Doanh Số ($)"
    metric_share_label = "Tỷ Trọng Số Hộp (%)" if is_boxes else "Tỷ Trọng Doanh Số (%)"

    from server.llm.prompts import match_chocolates_specific_country, match_chocolates_specific_team
    tx_geo = match_chocolates_specific_country(q_low)
    tx_team = match_chocolates_specific_team(q_low)

    joins = []
    if tx_geo:
        joins.append("JOIN geo g ON s.GeoID = g.GeoID")
    if tx_team:
        joins.append("JOIN people pe ON s.SPID = pe.SPID")
    joins_str = ("\n    " + "\n    ".join(joins)) if joins else ""

    where_conds = []
    if year_val:
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {year_val}")
    if tx_geo:
        where_conds.append(f"g.Geo = '{tx_geo}'")
    if tx_team:
        where_conds.append(f"pe.Team = '{tx_team}'")
    where_str = ("\n    WHERE " + " AND ".join(where_conds)) if where_conds else ""

    is_less = any(k in q_low for k in ["nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "<", "<="]) and not any(k in q_low for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", ">", ">="])
    comp_op = "<" if is_less else ">"
    target_label = "Đơn hàng dưới mức trung bình" if is_less else "Đơn hàng trên mức trung bình"
    other_label = "Đơn hàng từ trung bình trở lên" if is_less else "Đơn hàng dưới hoặc bằng trung bình"

    # Nếu SQL hiện tại đã có cấu trúc CTE OrderBenchmark và ClassifiedOrders hợp lệ
    if "orderbenchmark" in sql_low and "classifiedorders" in sql_low and "avgbenchmark" in sql_low:
        return re.sub(
            r"ORDER\s+BY\s+`?Số Lượng Đơn`?\s+DESC",
            f"ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = '{target_label}' THEN 0 ELSE 1 END",
            sql,
            flags=re.IGNORECASE,
        )

    return f"""WITH OrderBenchmark AS (
    SELECT 
        ROUND(AVG({metric_col}), 2) AS AvgBenchmark,
        COUNT(*) AS TotalOrdersCount,
        SUM({metric_col}) AS TotalRevenue
    FROM sales s{joins_str}{where_str}
),
ClassifiedOrders AS (
    SELECT 
        CASE 
            WHEN {metric_col} {comp_op} b.AvgBenchmark THEN '{target_label}'
            ELSE '{other_label}'
        END AS `Nhóm Đơn Hàng`,
        {metric_col} AS MetricVal
    FROM sales s{joins_str}
    CROSS JOIN OrderBenchmark b{where_str}
)
SELECT 
    co.`Nhóm Đơn Hàng`,
    COUNT(*) AS `Số Lượng Đơn`,
    ROUND(COUNT(*) * 100.0 / b.TotalOrdersCount, 2) AS `Tỷ Trọng Số Đơn (%)`,
    SUM(co.MetricVal) AS `Tổng {metric_label}`,
    ROUND(SUM(co.MetricVal) * 100.0 / NULLIF(b.TotalRevenue, 0), 2) AS `{metric_share_label}`,
    b.AvgBenchmark AS `Mức TB Chuẩn ($)`
FROM ClassifiedOrders co
CROSS JOIN OrderBenchmark b
GROUP BY co.`Nhóm Đơn Hàng`, b.TotalOrdersCount, b.TotalRevenue, b.AvgBenchmark
ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = '{target_label}' THEN 0 ELSE 1 END;""".strip()


def auto_fix_contribution_percentage_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và đảm bảo câu truy vấn Tỷ lệ đóng góp / Tỷ trọng (Category, Country, Team, Product)
    trên CSDL Awesome Chocolates luôn trả về đầy đủ cột Tỷ lệ (Percentage) và Doanh số (TotalSales)."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    # Không can thiệp nếu là câu hỏi xu hướng theo tháng / quý
    if any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "quý", "quarter", "từng quý", "theo quý", "qua các quý"]):
        return sql

    # Không can thiệp nếu là câu hỏi Pareto / Tích lũy 80/20 (đã có auto_fix_pareto_cumulative_query xử lý)
    if any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"]) or re.search(r'\b(4\d|5\d|6\d|7\d|8\d|9\d)\s*%', q_low) or any(k in sql_low for k in ["runningtotal", "cumulativepercent", "productsales", "grandtotal"]):
        return sql

    # Không can thiệp nếu là câu hỏi tìm thị trường + sản phẩm bán chạy nhất
    if (
        any(k in q_low for k in ["sản phẩm bán chạy", "bán chạy nhất", "top product", "best selling", "mặt hàng bán chạy", "sản phẩm bán tốt", "sản phẩm chủ lực"]) 
        and any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "khu vực"])
    ):
        return sql

    # Không can thiệp nếu là câu hỏi phân tích / so sánh đơn hàng với mức trung bình (Order Benchmark Share)
    if any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"]) and any(k in q_low for k in ["trung bình", "bình quân", "avg", "average", "lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "nhỏ hơn", "nho hon", "vượt", "trên", "dưới", ">", "<"]):
        return sql

    from server.llm.datamate_bridge import has_headcount_qualifier_conflict

    if (
        any(k in q_low for k in ["nhân viên", "nhân sự", "employee", "staff"])
        and has_headcount_qualifier_conflict(q_low)
        and not any(k in q_low for k in ["đóng góp", "doanh thu", "doanh số", "bán hàng", "revenue", "sales", "boxes", "hộp", "lợi nhuận", "margin", "tỷ trọng", "tỉ trọng"])
    ):
        return sql

    is_explicit_ratio = any(k in q_low for k in [
        "tỉ lệ", "tỷ lệ", "phần trăm", "percentage", "percent", "%", "tỷ trọng", "tỉ trọng",
        "cơ cấu", "share", "ratio", "đóng góp bao nhiêu phần trăm", "đóng góp %"
    ])
    asks_multi_metrics = any(k in q_low for k in [
        "bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "headcount",
        "số hộp", "boxes", "khu vực", "region", "size", "kích thước",
    ])
    is_ratio_question = is_explicit_ratio or ("đóng góp" in q_low and not asks_multi_metrics)
    if not is_ratio_question:
        return sql

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "category", "nhóm sản phẩm", "nhóm hàng"])
    if not is_chocolates:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất năm nếu có (VD: 2021, 2022)
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None

    # Trích xuất LIMIT từ câu hỏi nếu có
    limit = extract_requested_limit(user_query)
    limit_clause = f"\nLIMIT {limit}" if limit else ""

    # Kiểm tra xem SQL hiện tại đã có cột tỷ lệ/phần trăm chưa
    has_percentage_in_sql = any(k in sql_low for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ", "share", "ratio"]) and ("*" in sql_low or "/" in sql_low)

    # 1. Tỷ lệ đóng góp theo Nhóm sản phẩm (Category)
    is_category = any(k in q_low for k in ["category", "nhóm sản phẩm", "nhóm hàng", "danh mục"])
    if is_category:
        if not has_percentage_in_sql or "with " in sql_low or "group by" not in sql_low or "pr.category" not in sql_low:
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'\n" if (year_val and is_sqlite) else f"WHERE YEAR(s.SaleDate) = {year_val}\n" if year_val else ""
            yr_inner = f" WHERE strftime('%Y', SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" WHERE YEAR(SaleDate) = {year_val}" if year_val else ""
            return f"""SELECT 
    pr.Category AS Category,
    SUM(s.Amount) AS TotalSales,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.Category
ORDER BY TotalSales DESC{limit_clause}"""

    # 2. Tỷ lệ đóng góp theo Quốc gia / Thị trường (Country / Geo)
    is_country = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"])
    if is_country and not is_category:
        if not has_percentage_in_sql or "with " in sql_low or "group by" not in sql_low or "g.geo" not in sql_low:
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'\n" if (year_val and is_sqlite) else f"WHERE YEAR(s.SaleDate) = {year_val}\n" if year_val else ""
            yr_inner = f" WHERE strftime('%Y', SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" WHERE YEAR(SaleDate) = {year_val}" if year_val else ""
            return f"""SELECT 
    g.Geo AS Country,
    SUM(s.Amount) AS TotalSales,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.Geo
ORDER BY TotalSales DESC{limit_clause}"""

    # 3. Tỷ lệ đóng góp theo Đội ngũ bán hàng (Team)
    is_team = any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm bán hàng", "nhóm kinh doanh"])
    if is_team and not is_category and not is_country and not asks_multi_metrics:
        needs_fix = (
            not has_percentage_in_sql 
            or "with " in sql_low 
            or "group by" not in sql_low 
            or "pe.team" not in sql_low
            or "pe.team !=" not in sql_low.replace(" ", "")
            or "pe.team is not null" not in sql_low.replace("  ", " ")
            or "pe2.team" not in sql_low
        )
        if needs_fix:
            yr_filter = f" AND strftime('%Y', s.SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" AND YEAR(s.SaleDate) = {year_val}" if year_val else ""
            yr_inner = f" AND strftime('%Y', s2.SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" AND YEAR(s2.SaleDate) = {year_val}" if year_val else ""
            return f"""SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales s2 JOIN people pe2 ON s2.SPID = pe2.SPID WHERE pe2.Team != '' AND pe2.Team IS NOT NULL{yr_inner}), 2) AS Percentage
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_filter}
GROUP BY pe.Team
ORDER BY TotalSales DESC{limit_clause}"""

    # 4. Tỷ lệ đóng góp theo Sản phẩm (Product)
    is_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "kẹo", "socola", "chocolate"])
    if is_product and not is_category and not is_country and not is_team:
        if not has_percentage_in_sql or "with " in sql_low or "group by" not in sql_low or "pr.product" not in sql_low:
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'\n" if (year_val and is_sqlite) else f"WHERE YEAR(s.SaleDate) = {year_val}\n" if year_val else ""
            yr_inner = f" WHERE strftime('%Y', SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" WHERE YEAR(SaleDate) = {year_val}" if year_val else ""
            limit_prod = limit_clause if limit_clause else "\nLIMIT 10"
            return f"""SELECT 
    pr.Product AS Product,
    SUM(s.Amount) AS TotalSales,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.Product
ORDER BY TotalSales DESC{limit_prod}"""

    # 5. Tỷ lệ đóng góp theo Nhân viên bán hàng (Salesperson)
    is_person = (
        (any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "salesperson", "sales person", "sales rep", "từng nhân viên", "mỗi nhân viên"]) or bool(re.search(r"\brep\b", q_low)))
        and not is_category and not is_country and not is_team and not is_product
    )
    if is_person:
        has_benchmark = any(k in q_low for k in ["mặt bằng chung", "trung bình", "bình quân", "avg", "average", "benchmark", "so với"])
        if has_benchmark:
            yr_w = (f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {year_val}") if year_val else ""
            return f"""WITH PersonSales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    {yr_w}
    GROUP BY pe.SPID, pe.Salesperson
),
CompanyStats AS (
    SELECT 
        SUM(TotalSales) AS GrandTotal,
        ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM PersonSales
)
SELECT 
    ps.Salesperson,
    ps.TotalSales AS `Tổng Doanh Số ($)`,
    ROUND(ps.TotalSales * 100.0 / cs.GrandTotal, 2) AS `Tỷ Trọng (%)`,
    cs.BenchmarkAvg AS `Mặt Bằng Chung TB ($)`,
    ROUND(ps.TotalSales - cs.BenchmarkAvg, 2) AS `Chênh Lệch So Với TB ($)`,
    ROUND(((ps.TotalSales - cs.BenchmarkAvg) * 100.0 / cs.BenchmarkAvg), 2) AS `Tỷ Lệ So Với TB (%)`,
    ps.TotalBoxesSold AS `Số Hộp`
FROM PersonSales ps
CROSS JOIN CompanyStats cs
ORDER BY ps.TotalSales DESC{limit_clause}"""
        else:
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'\n" if (year_val and is_sqlite) else f"WHERE YEAR(s.SaleDate) = {year_val}\n" if year_val else ""
            yr_inner = f" WHERE strftime('%Y', SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" WHERE YEAR(SaleDate) = {year_val}" if year_val else ""
            return f"""SELECT 
    pe.Salesperson AS Salesperson,
    SUM(s.Amount) AS TotalSales,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}GROUP BY pe.SPID, pe.Salesperson
ORDER BY TotalSales DESC{limit_clause}"""

    return sql

