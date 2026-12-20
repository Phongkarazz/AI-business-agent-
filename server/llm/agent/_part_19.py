from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def _sp_auto_fix_chocolates_monthly_sales_query_s2(*, date_expr=None, has_both=None, has_boxes=None, has_monthly=None, has_sales=None, is_country=None, is_person=None, is_product=None, is_sqlite=None, is_team=None, k=None, metric_part=None, needs_fix=None, order_col=None, q_low=None, specific_country=None, specific_person=None, specific_product=None, specific_team=None, sql=None, sql_low=None, user_query=None, year_clause=None, year_cond=None, year_range=None, year_val=None, **_extra):
    if is_person and not specific_person and not any(k in q_low for k in ["quốc gia", "country", "sản phẩm", "product"]):
        if has_both:
            metric_part = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
            order_col = "TotalRevenue"
        elif has_boxes:
            metric_part = "SUM(s.Boxes) AS TotalBoxesSold"
            order_col = "TotalBoxesSold"
        else:
            metric_part = "SUM(s.Amount) AS TotalSales"
            order_col = "TotalSales"
        needs_fix = (
            "with " in sql_low
            or ("year(" in sql_low and "month(" in sql_low)
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or "limit" in sql_low
            or "pe.salesperson" not in sql_low
            or (year_val and f"{year_val}" not in sql_low)
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            year_clause = f"WHERE {year_cond}\n" if year_cond else ""
            return f"""SELECT 
    {date_expr} AS Month,
    pe.Salesperson AS Salesperson,
    {metric_part}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{year_clause}GROUP BY Month, Salesperson
ORDER BY Month ASC, {order_col} DESC"""

    # 4 & 5. Doanh thu và/hoặc số lượng thùng/hộp qua các tháng (không phân nhóm đối tượng)
    is_general = not (is_country or is_product or is_person or is_team or specific_team or specific_country or specific_product or specific_person)
    if is_general:
        is_outlier_q = any(k in q_low for k in ["dị biệt", "outlier", "outliers", "bất thường", "anomaly", "z-score", "zscore"])
        has_ym_expr = ("date_format" in sql_low and not is_sqlite) or ("strftime('%y-%m'" in sql_low and is_sqlite) or ("strftime(\"%y-%m\"" in sql_low and is_sqlite)
        if is_outlier_q and ("with " in sql_low) and has_ym_expr:
            return sql
        if year_val:
            year_filter = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {year_val}"
            month_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
            if has_both:
                return f"""SELECT 
    {month_expr} AS Month,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{year_filter}
GROUP BY Month
ORDER BY Month ASC"""
            elif has_boxes and not has_sales:
                return f"""SELECT 
    {month_expr} AS Month,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{year_filter}
GROUP BY Month
ORDER BY Month ASC"""
            else:
                return f"""SELECT 
    {month_expr} AS Month,
    SUM(s.Amount) AS TotalSales
FROM sales s
{year_filter}
GROUP BY Month
ORDER BY Month ASC"""
        else:
            range_clause = f"WHERE {year_cond}\n" if year_cond else ""
            missing_range = bool(
                year_range
                and "where " in sql_low
                and (year_range[0] not in sql_low or year_range[1] not in sql_low)
            )
            if has_both:
                needs_fix = (
                    ("with " in sql_low and not is_outlier_q)
                    or ("year(" in sql_low and "month(" in sql_low)
                    or ("date_format" not in sql_low and not is_sqlite)
                    or ("strftime" not in sql_low and is_sqlite)
                    or "limit" in sql_low
                    or missing_range
                    or "boxes" not in sql_low
                    or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)
                )
                if needs_fix:
                    return f"""SELECT 
    {date_expr} AS Month,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{range_clause}GROUP BY Month
ORDER BY Month ASC"""
            elif has_boxes and not has_sales:
                needs_fix = (
                    ("with " in sql_low and not is_outlier_q)
                    or ("year(" in sql_low and "month(" in sql_low)
                    or ("date_format" not in sql_low and not is_sqlite)
                    or ("strftime" not in sql_low and is_sqlite)
                    or "limit" in sql_low
                    or missing_range
                    or "boxes" not in sql_low
                )
                if needs_fix:
                    return f"""SELECT 
    {date_expr} AS Month,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{range_clause}GROUP BY Month
ORDER BY Month ASC"""
            else:
                needs_fix = (
                    ("with " in sql_low and not is_outlier_q)
                    or ("year(" in sql_low and "month(" in sql_low)
                    or ("date_format" not in sql_low and not is_sqlite)
                    or ("strftime" not in sql_low and is_sqlite)
                    or "limit" in sql_low
                    or missing_range
                    or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)
                )
                if needs_fix:
                    return f"""SELECT 
    {date_expr} AS Month,
    SUM(s.Amount) AS TotalSales
FROM sales s
{range_clause}GROUP BY Month
ORDER BY Month ASC"""

    if has_monthly and not extract_requested_limit(user_query):
        sql = re.sub(r"\s+LIMIT\s+\d+\s*;?$", "", sql, flags=re.IGNORECASE).rstrip(";").strip()

    return sql


def auto_fix_chocolates_product_quarterly_rankings_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn: Xếp hạng sản phẩm theo doanh số trong từng quý, so sánh thứ hạng giữa các quý
    và xác định: Sản phẩm tăng hạng mạnh nhất, sản phẩm giảm hạng mạnh nhất, sản phẩm luôn nằm trong top 5 ở tất cả các quý.
    Áp dụng chuẩn mực CTE theo 3 Quy tắc Phân rã Nghiệp vụ:
    - CTE QuarterlyProductSales: Doanh thu SUM(s.Amount) theo pr.Product và Quarter.
    - CTE QuarterlyRanks: DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC) AS ProductRank.
    - CTE PivotRanks: Pivot Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank và tính RankDelta với CAST AS SIGNED (tránh lỗi MySQL 1690).
    - CTE RankExtremes: MAX(RankDelta) AS MaxGain, MIN(RankDelta) AS MaxDrop.
    - SELECT: Product, Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank, RankChange, PerformanceStatus, TotalAnnualSales.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_prod_qtr_rank = (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter"])
        and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
    )
    if not is_prod_qtr_rank:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else "2021"
    yr_cond = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
    qtr_expr = (
        "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        if is_sqlite else
        "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    )
    qtr_num_expr = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(s.SaleDate)"
    cast_delta = (
        "CAST(MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS INTEGER) - CAST(MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS INTEGER)"
        if is_sqlite else
        "CAST(MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS SIGNED) - CAST(MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS SIGNED)"
    )

    sql_low = (sql or "").lower()
    has_product = "pr.product" in sql_low or "product" in sql_low
    has_rank = "dense_rank()" in sql_low or "rank()" in sql_low
    has_quarter = "quarter" in sql_low
    has_pivot = "q1_rank" in sql_low or "case when qtrnum" in sql_low or "q1" in sql_low
    has_extremes = "rankextremes" in sql_low or "performancestatus" in sql_low
    has_limit = bool(re.search(r"\blimit\s+\d+\b", sql_low))
    is_only_company_sales = "group by quarter" in sql_low and not has_product

    # Kiểm tra lỗi MySQL unsigned underflow 1690: (Q1_Rank - Q4_Rank) thiếu CAST AS SIGNED
    has_bad_unsigned_subtraction = bool(re.search(r"\b(?:q1_rank|productrank)\s*-\s*(?:q4_rank|productrank)\b", sql_low)) and "cast(" not in sql_low

    is_broken = (
        is_only_company_sales
        or not has_product
        or not has_rank
        or not has_quarter
        or not has_pivot
        or not has_extremes
        or has_limit
        or has_bad_unsigned_subtraction
        or "p.totalsales" in sql_low
        or not sql
    )

    if is_broken:
        return f"""WITH QuarterlyProductSales AS (
    SELECT 
        pr.Product,
        {qtr_expr} AS Quarter,
        {qtr_num_expr} AS QtrNum,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    {yr_cond}
    GROUP BY pr.Product, Quarter, QtrNum
),
QuarterlyRanks AS (
    SELECT 
        Product,
        Quarter,
        QtrNum,
        TotalSales,
        DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC) AS ProductRank
    FROM QuarterlyProductSales
),
PivotRanks AS (
    SELECT 
        Product,
        MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS Q1_Rank,
        MAX(CASE WHEN QtrNum = 2 THEN ProductRank END) AS Q2_Rank,
        MAX(CASE WHEN QtrNum = 3 THEN ProductRank END) AS Q3_Rank,
        MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS Q4_Rank,
        MAX(CASE WHEN QtrNum = 1 THEN TotalSales END) AS Q1_Sales,
        MAX(CASE WHEN QtrNum = 2 THEN TotalSales END) AS Q2_Sales,
        MAX(CASE WHEN QtrNum = 3 THEN TotalSales END) AS Q3_Sales,
        MAX(CASE WHEN QtrNum = 4 THEN TotalSales END) AS Q4_Sales,
        SUM(TotalSales) AS TotalAnnualSales,
        SUM(TotalSales) AS TotalSales,
        ({cast_delta}) AS RankDelta
    FROM QuarterlyRanks
    GROUP BY Product
),
RankExtremes AS (
    SELECT 
        MAX(RankDelta) AS MaxGain,
        MIN(RankDelta) AS MaxDrop
    FROM PivotRanks
)
SELECT 
    p.Product,
    p.Q1_Rank,
    p.Q2_Rank,
    p.Q3_Rank,
    p.Q4_Rank,
    p.RankDelta AS RankChange,
    CASE 
        WHEN p.RankDelta = e.MaxGain THEN 'Tăng hạng mạnh nhất'
        WHEN p.RankDelta = e.MaxDrop THEN 'Giảm hạng mạnh nhất'
        WHEN p.Q1_Rank <= 5 AND p.Q2_Rank <= 5 AND p.Q3_Rank <= 5 AND p.Q4_Rank <= 5 THEN 'Luôn trong Top 5'
        ELSE 'Bình thường'
    END AS PerformanceStatus,
    p.TotalAnnualSales
FROM PivotRanks p
CROSS JOIN RankExtremes e
ORDER BY p.RankDelta DESC, p.TotalAnnualSales DESC;""".strip()

    return sql


def auto_fix_chocolates_product_quarterly_consistency_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tìm sản phẩm luôn đạt doanh số trên ngưỡng X USD trong tất cả các quý của năm Y
    hoặc sản phẩm giữ vững phong độ / nhất quán qua các quý.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_prod_qtr_thresh = (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter", "tất cả các quý", "4 quý", "mỗi quý"])
        and (
            any(k in q_low for k in ["luôn đạt", "đạt doanh số", "doanh số trên", "doanh thu trên", "trên", "vượt", "tối thiểu", ">", ">="])
            or any(k in q_low for k in ["ổn định", "nhất quán", "duy trì"])
        )
        and not any(k in q_low for k in ["tăng hạng", "giảm hạng", "thay đổi thứ hạng"])
    )
    if not is_prod_qtr_thresh:
        return sql

    # 1. Trích xuất năm (mặc định 2022)
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else "2022"

    # 2. Trích xuất ngưỡng doanh số (mặc định 50000)
    thresh_match = re.search(r'(?:trên|vượt|tối thiểu|>=|>|đạt)\s*([0-9.,]+)\s*(?:usd|\$|k|nghìn|ngàn|đô)?', q_low)
    thresh_val = 50000
    if thresh_match:
        raw_num = thresh_match.group(1).replace(",", "").replace(".", "")
        try:
            val = float(raw_num)
            if "k" in q_low and val < 1000:
                val *= 1000
            if val > 0:
                thresh_val = int(val)
        except Exception:
            thresh_val = 50000

    is_sqlite = "sqlite" in (dialect or "").lower()
    yr_filter = f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}"
    qtr_calc = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(s.SaleDate)"
    sub_yr_filter = f"strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(SaleDate) = {yr_val}"
    sub_qtr_calc = "((CAST(strftime('%m', SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(SaleDate)"

    return f"""WITH ProductQuarterlySales AS (
    SELECT 
        p.PID,
        p.Product,
        p.Category,
        SUM(CASE WHEN {qtr_calc} = 1 THEN s.Amount ELSE 0 END) AS Q1_Revenue,
        SUM(CASE WHEN {qtr_calc} = 2 THEN s.Amount ELSE 0 END) AS Q2_Revenue,
        SUM(CASE WHEN {qtr_calc} = 3 THEN s.Amount ELSE 0 END) AS Q3_Revenue,
        SUM(CASE WHEN {qtr_calc} = 4 THEN s.Amount ELSE 0 END) AS Q4_Revenue,
        SUM(s.Amount) AS TotalAnnualRevenue
    FROM products p
    JOIN sales s ON p.PID = s.PID
    WHERE {yr_filter}
    GROUP BY p.PID, p.Product, p.Category
)
SELECT 
    Product,
    Category,
    Q1_Revenue,
    Q2_Revenue,
    Q3_Revenue,
    Q4_Revenue,
    TotalAnnualRevenue
FROM ProductQuarterlySales
WHERE Q1_Revenue > {thresh_val}
  AND (Q2_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales WHERE {sub_yr_filter}) < 2)
  AND (Q3_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales WHERE {sub_yr_filter}) < 3)
  AND (Q4_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales WHERE {sub_yr_filter}) < 4)
ORDER BY TotalAnnualRevenue DESC;""".strip()

