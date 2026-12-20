from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_datetime_year_filters(sql: str, dialect: str = "MySQL") -> str:
    """Tự động chuyển đổi các biểu thức so sánh trực tiếp cột ngày tháng với năm dạng số hoặc chuỗi năm (e.g. SaleDate = 2021 hoặc SaleDate = '2021')
    thành hàm YEAR(SaleDate) = 2021 (MySQL) hoặc strftime('%Y', SaleDate) = '2021' (SQLite).
    Tránh lỗi trả về 0 dòng khi MySQL so sánh DATETIME với số nguyên hoặc chuỗi năm ngắn."""
    if not sql:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    def replace_eq_year(m):
        col = m.group(1)
        yr = m.group(2)
        if is_sqlite:
            return f"strftime('%Y', {col}) = '{yr}'"
        return f"YEAR({col}) = {yr}"

    def replace_between_year(m):
        col = m.group(1)
        yr1 = m.group(2)
        yr2 = m.group(3)
        if is_sqlite:
            return f"strftime('%Y', {col}) BETWEEN '{yr1}' AND '{yr2}'"
        if yr1 == yr2:
            return f"YEAR({col}) = {yr1}"
        return f"YEAR({col}) BETWEEN {yr1} AND {yr2}"

    date_col_pattern = r'(\b(?:[a-zA-Z_]\w*\.)?(?:SaleDate|sale_date|hire_date|from_date|to_date|birth_date|order_date|CreatedAt|created_at))'

    # BETWEEN 2021 AND 2021 or BETWEEN '2021' AND '2021'
    sql = re.sub(
        date_col_pattern + r'\s+BETWEEN\s+[\'\"]?(20\d{2}|19\d{2})[\'\"]?\s+AND\s+[\'\"]?(20\d{2}|19\d{2})[\'\"]?',
        replace_between_year,
        sql,
        flags=re.IGNORECASE
    )

    # = 2021 or = '2021'
    sql = re.sub(
        date_col_pattern + r'\s*=\s*[\'\"]?(20\d{2}|19\d{2})[\'\"]?',
        replace_eq_year,
        sql,
        flags=re.IGNORECASE
    )

    # LIKE '2021%' or LIKE '2021'
    sql = re.sub(
        date_col_pattern + r'\s+LIKE\s+[\'\"](20\d{2}|19\d{2})(?:%)?[\'\"]',
        replace_eq_year,
        sql,
        flags=re.IGNORECASE
    )

    return sql


def auto_fix_pareto_cumulative_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn phân tích Pareto (Quy luật 80/20 / Tỷ lệ tích lũy)
    như 'Liệt kê danh sách các sản phẩm đem lại 80% doanh số cho công ty trong năm 2021',
    'Top sản phẩm chiếm 80% doanh thu', 'Những sản phẩm tạo ra 80% doanh số'.
    Sử dụng CTE và Window Functions (SUM() OVER) để tính Running Total chuẩn xác 100%,
    tránh triệt để lỗi HAVING SUM >= 0.8 * (SELECT...) khiến kết quả trả về 0 dòng."""
    if not user_query:
        return sql

    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    # 1. Nhận diện tỷ lệ phần trăm (VD: 80%, 70%, 90%, 80/20, pareto) hoặc lỗi HAVING quá chặt
    pct_m = re.search(r'\b(4\d|5\d|6\d|7\d|8\d|9\d)\s*%', q_low)
    is_pareto_kw = any(k in q_low for k in ["80/20", "80-20", "pareto", "tích lũy", "tích luỹ", "cumulative"])
    has_impossible_having = bool(re.search(r'having\s+sum\s*\([^)]+\)\s*>=\s*(?:0\.\d+|\(\s*select\b)', sql_low))

    if not pct_m and not is_pareto_kw and not has_impossible_having:
        return sql

    cutoff_pct = float(pct_m.group(1)) / 100.0 if pct_m else 0.80

    # Kiểm tra các động từ hành động đóng góp / đem lại / mang lại / chiếm / tạo ra
    has_pareto_intent = (
        any(k in q_low for k in [
            "đem lại", "mang lại", "tạo ra", "chiếm", "đóng góp", "chiếm khoảng", "đạt", 
            "tổng cộng", "chiếm tới", "chiếm hơn", "chiếm đến", "tạo nên", "cấu thành",
            "nguồn thu", "doanh số", "doanh thu", "chủ lực", "hàng đầu",
            "generate", "bring", "account for", "contribute", "sales", "revenue"
        ])
        or is_pareto_kw
        or has_impossible_having
    )
    if not has_pareto_intent:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    is_chocolates = (
        any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"])
        or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "sản phẩm", "salesperson", "thị trường", "quốc gia"])
    )
    is_employees = (
        any(k in sql_low for k in ["departments", "employees", "salaries", "titles", "dept_emp", "dept_manager"])
        or any(k in q_low for k in ["phòng ban", "lương", "salary", "nhân sự", "chức danh", "quỹ lương"])
    )

    if is_chocolates:
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_m.group(1) if yr_m else None
        yr_clause = (f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""

        has_boxes = any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng hộp"])
        metric_expr = "SUM(s.Boxes)" if has_boxes else "SUM(s.Amount)"
        metric_col = "TotalBoxesSold" if has_boxes else "TotalSales"

        is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "người bán", "sales rep", "rep", "thành viên", "yummies", "delish", "jucies"]) and not any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        is_country = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo", "nước"]) and not any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        is_category = any(k in q_low for k in ["nhóm sản phẩm", "category", "danh mục", "dòng sản phẩm"]) and not any(k in q_low for k in ["sản phẩm cụ thể", "từng sản phẩm"])
        is_product = not (is_person or is_country or is_category)

        if is_product:
            return f"""WITH ProductSales AS (
    SELECT 
        pr.Product AS Product,
        {metric_expr} AS {metric_col},
        SUM({metric_expr}) OVER () AS GrandTotal,
        SUM({metric_expr}) OVER (ORDER BY {metric_expr} DESC) AS RunningTotal
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    {yr_clause}
    GROUP BY pr.Product
)
SELECT 
    Product,
    {metric_col},
    ROUND(({metric_col} / GrandTotal) * 100, 2) AS Percentage,
    ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
FROM ProductSales
WHERE (RunningTotal - {metric_col}) / GrandTotal < {cutoff_pct}
ORDER BY {metric_col} DESC"""

        elif is_person:
            return f"""WITH PersonSales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        {metric_expr} AS {metric_col},
        SUM({metric_expr}) OVER () AS GrandTotal,
        SUM({metric_expr}) OVER (ORDER BY {metric_expr} DESC) AS RunningTotal
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    {yr_clause}
    GROUP BY pe.Salesperson
)
SELECT 
    Salesperson,
    {metric_col},
    ROUND(({metric_col} / GrandTotal) * 100, 2) AS Percentage,
    ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
FROM PersonSales
WHERE (RunningTotal - {metric_col}) / GrandTotal < {cutoff_pct}
ORDER BY {metric_col} DESC"""

        elif is_country:
            return f"""WITH CountrySales AS (
    SELECT 
        g.Geo AS Country,
        {metric_expr} AS {metric_col},
        SUM({metric_expr}) OVER () AS GrandTotal,
        SUM({metric_expr}) OVER (ORDER BY {metric_expr} DESC) AS RunningTotal
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID
    {yr_clause}
    GROUP BY g.Geo
)
SELECT 
    Country,
    {metric_col},
    ROUND(({metric_col} / GrandTotal) * 100, 2) AS Percentage,
    ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
FROM CountrySales
WHERE (RunningTotal - {metric_col}) / GrandTotal < {cutoff_pct}
ORDER BY {metric_col} DESC"""

        elif is_category:
            return f"""WITH CategorySales AS (
    SELECT 
        pr.Category AS Category,
        {metric_expr} AS {metric_col},
        SUM({metric_expr}) OVER () AS GrandTotal,
        SUM({metric_expr}) OVER (ORDER BY {metric_expr} DESC) AS RunningTotal
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    {yr_clause}
    GROUP BY pr.Category
)
SELECT 
    Category,
    {metric_col},
    ROUND(({metric_col} / GrandTotal) * 100, 2) AS Percentage,
    ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
FROM CategorySales
WHERE (RunningTotal - {metric_col}) / GrandTotal < {cutoff_pct}
ORDER BY {metric_col} DESC"""

    elif is_employees:
        return f"""WITH DeptSalaries AS (
    SELECT 
        d.dept_name AS Department,
        SUM(s.salary) AS TotalSalaryBudget,
        SUM(SUM(s.salary)) OVER () AS GrandTotal,
        SUM(SUM(s.salary)) OVER (ORDER BY SUM(s.salary) DESC) AS RunningTotal
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department,
    TotalSalaryBudget,
    ROUND((TotalSalaryBudget / GrandTotal) * 100, 2) AS Percentage,
    ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
FROM DeptSalaries
WHERE (RunningTotal - TotalSalaryBudget) / GrandTotal < {cutoff_pct}
ORDER BY TotalSalaryBudget DESC"""

    return sql


def auto_fix_chocolates_dominant_market_top_product_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa truy vấn tìm thị trường chiếm tỷ trọng lớn (> X% doanh số toàn cầu)
    kèm sản phẩm bán chạy nhất tại thị trường đó."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "thị trường", "toàn cầu"])
    if not is_chocolates:
        return sql

    is_market = any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "khu vực"]) or "geo" in sql_low or "geoid" in sql_low
    is_global_share = any(k in q_low for k in ["toàn cầu", "toan cau", "global", "tổng doanh số", "tổng doanh thu", "doanh số công ty", "doanh thu công ty", "chiếm", "đóng góp", "%", "phần trăm", "tỷ trọng", "tỉ trọng", "tỉ lệ", "tỷ lệ"]) or bool(re.search(r'\b\d+\s*%', q_low))
    is_top_product = any(k in q_low for k in ["sản phẩm bán chạy", "bán chạy nhất", "sản phẩm nào bán chạy", "top product", "best selling", "mặt hàng bán chạy", "sản phẩm bán tốt", "sản phẩm chủ lực", "sản phẩm đứng đầu"]) or ("top" in q_low and "sản phẩm" in q_low)

    if not (is_market and is_global_share and is_top_product):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất ngưỡng phần trăm (VD: 30%, 25%, 20%)
    thresh_match = re.search(r'(?:trên|hơn|>|vượt|từ|đạt|chiếm)\s*(\d+(?:\.\d+)?)\s*%', q_low)
    if not thresh_match:
        thresh_match = re.search(r'(\d+(?:\.\d+)?)\s*%\s*(?:trở lên|trở lại)?', q_low)
    
    threshold_val = float(thresh_match.group(1)) if thresh_match else 30.0
    op = ">=" if any(k in q_low for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="]) else ">"

    # Trích xuất năm nếu có
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None

    yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'\n    " if (year_val and is_sqlite) else f"WHERE YEAR(s.SaleDate) = {year_val}\n    " if year_val else ""
    yr_inner = f" WHERE strftime('%Y', SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" WHERE YEAR(SaleDate) = {year_val}" if year_val else ""

    # Kiểm tra xem SQL hiện tại có hợp lệ và đã lọc đúng rn = 1 và threshold chưa
    needs_fix = (
        "row_number" not in sql_low
        or ("market" not in sql_low and "country" not in sql_low and "geo" not in sql_low)
        or "product" not in sql_low
        or ("rn = 1" not in sql_low and "rn=1" not in sql_low and "countryrank = 1" not in sql_low and "countryrank=1" not in sql_low and "rank = 1" not in sql_low and "rank=1" not in sql_low)
        or str(int(threshold_val)) not in sql_low
    )

    if needs_fix:
        return f"""WITH MarketSales AS (
    SELECT 
        g.GeoID,
        g.Geo AS Market,
        SUM(s.Amount) AS MarketRevenue,
        ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS MarketSharePct
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID
    {yr_filter}GROUP BY g.GeoID, g.Geo
    HAVING (SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner})) {op} {threshold_val}
),
RankedMarketProducts AS (
    SELECT 
        ms.Market,
        ms.MarketRevenue,
        ms.MarketSharePct,
        pr.Product AS TopProduct,
        pr.Category AS ProductCategory,
        SUM(s.Amount) AS TopProductRevenue,
        ROW_NUMBER() OVER (PARTITION BY ms.GeoID ORDER BY SUM(s.Amount) DESC) AS rn
    FROM MarketSales ms
    JOIN sales s ON ms.GeoID = s.GeoID
    JOIN products pr ON s.PID = pr.PID
    {yr_filter}GROUP BY ms.GeoID, ms.Market, ms.MarketRevenue, ms.MarketSharePct, pr.PID, pr.Product, pr.Category
)
SELECT 
    Market,
    MarketRevenue,
    MarketSharePct,
    TopProduct,
    ProductCategory,
    TopProductRevenue
FROM RankedMarketProducts
WHERE rn = 1
ORDER BY MarketRevenue DESC;"""

    return sql

