from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_above_average_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi tìm các đối tượng (Sản phẩm, Nhân viên, Quốc gia, Đội ngũ)
    có doanh số / số tiền / số lượng vượt trên mức trung bình trên CSDL Awesome Chocolates.
    Tạo truy vấn CTE 2 bước kèm BenchmarkAvg, SalesSurplus, SurplusPct để hỗ trợ biểu đồ Dual-Axis."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    is_above_avg = any(k in q_low for k in [
        "vượt trên mức trung bình", "vượt mức trung bình", "trên mức trung bình",
        "cao hơn mức trung bình", "cao hơn trung bình", "vượt trung bình",
        "above average", "above the average", "vượt ngưỡng trung bình",
        "lớn hơn doanh số trung bình", "lớn hơn mức trung bình", "lớn hơn trung bình",
        "cao hơn doanh số trung bình", "nhiều hơn trung bình", "vượt mức tb", "vượt tb",
        "lớn hơn tb", "cao hơn tb", "trên trung bình", "trên tb",
        "higher than average", "greater than average", "exceeding average", "more than average"
    ])
    if not is_above_avg:
        return sql

    is_order = any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
    if is_order:
        return auto_fix_chocolates_order_benchmark_query(sql, user_query, dialect=dialect)

    is_sqlite = "sqlite" in (dialect or "").lower()
    is_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"]) and not any(k in q_low for k in ["tiền", "amount", "sales", "doanh thu", "doanh số", "số tiền", "dollar", "$"])
    is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "chuyên viên", "chuyên viên bán hàng", "salesperson", "sales person", "người bán", "sales rep", "rep", "thành viên"])
    is_geo = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "khu vực"])
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_person
    is_prod = any(k in q_low for k in ["product", "sản phẩm", "mặt hàng", "kẹo", "socola"]) or (not is_person and not is_geo and not is_team)

    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None
    year_cond = (f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {year_val}") if year_val else ""
    yr_clause = f"\n    {year_cond}" if year_cond else ""

    if is_prod:
        needs_fix = (
            "benchmark" not in sql_low
            or "surplus" not in sql_low
            or "products" not in sql_low
            or (year_val and f"{year_val}" not in sql_low)
        )
        if needs_fix:
            if is_boxes:
                return f"""WITH ProductSummary AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN products pr ON s.PID = pr.PID{yr_clause}
    GROUP BY pr.PID, pr.Product
),
Benchmark AS (
    SELECT ROUND(AVG(TotalBoxesSold), 2) AS BenchmarkAvg
    FROM ProductSummary
)
SELECT 
    ps.Product,
    ps.TotalBoxesSold,
    b.BenchmarkAvg,
    ROUND(ps.TotalBoxesSold - b.BenchmarkAvg, 2) AS BoxesSurplus,
    ROUND(((ps.TotalBoxesSold - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalSales
FROM ProductSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalBoxesSold > b.BenchmarkAvg
ORDER BY ps.TotalBoxesSold DESC;""".strip()
            else:
                return f"""WITH ProductSummary AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN products pr ON s.PID = pr.PID{yr_clause}
    GROUP BY pr.PID, pr.Product
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM ProductSummary
)
SELECT 
    ps.Product,
    ps.TotalSales,
    b.BenchmarkAvg,
    ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalBoxesSold
FROM ProductSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;""".strip()

    elif is_person:
        needs_fix = (
            "benchmark" not in sql_low
            or "surplus" not in sql_low
            or "people" not in sql_low
            or (year_val and f"{year_val}" not in sql_low)
        )
        if needs_fix:
            if is_boxes:
                return f"""WITH PersonSummary AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID{yr_clause}
    GROUP BY pe.SPID, pe.Salesperson
),
Benchmark AS (
    SELECT ROUND(AVG(TotalBoxesSold), 2) AS BenchmarkAvg
    FROM PersonSummary
)
SELECT 
    ps.Salesperson,
    ps.TotalBoxesSold,
    b.BenchmarkAvg,
    ROUND(ps.TotalBoxesSold - b.BenchmarkAvg, 2) AS BoxesSurplus,
    ROUND(((ps.TotalBoxesSold - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalSales
FROM PersonSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalBoxesSold > b.BenchmarkAvg
ORDER BY ps.TotalBoxesSold DESC;""".strip()
            else:
                return f"""WITH PersonSummary AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID{yr_clause}
    GROUP BY pe.SPID, pe.Salesperson
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM PersonSummary
)
SELECT 
    ps.Salesperson,
    ps.TotalSales,
    b.BenchmarkAvg,
    ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalBoxesSold
FROM PersonSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;""".strip()

    elif is_team:
        needs_fix = "benchmark" not in sql_low or "surplus" not in sql_low
        if needs_fix:
            if is_boxes:
                return f"""WITH TeamSummary AS (
    SELECT 
        pe.Team AS Team,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
    GROUP BY pe.Team
),
Benchmark AS (
    SELECT ROUND(AVG(TotalBoxesSold), 2) AS BenchmarkAvg
    FROM TeamSummary
)
SELECT 
    ts.Team,
    ts.TotalBoxesSold,
    b.BenchmarkAvg,
    ROUND(ts.TotalBoxesSold - b.BenchmarkAvg, 2) AS BoxesSurplus,
    ROUND(((ts.TotalBoxesSold - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ts.TotalSales
FROM TeamSummary ts
CROSS JOIN Benchmark b
WHERE ts.TotalBoxesSold > b.BenchmarkAvg
ORDER BY ts.TotalBoxesSold DESC;""".strip()
            else:
                return f"""WITH TeamSummary AS (
    SELECT 
        pe.Team AS Team,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
    GROUP BY pe.Team
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM TeamSummary
)
SELECT 
    ts.Team,
    ts.TotalSales,
    b.BenchmarkAvg,
    ROUND(ts.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((ts.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ts.TotalBoxesSold
FROM TeamSummary ts
CROSS JOIN Benchmark b
WHERE ts.TotalSales > b.BenchmarkAvg
ORDER BY ts.TotalSales DESC;""".strip()

    elif is_geo:
        needs_fix = "benchmark" not in sql_low or "surplus" not in sql_low
        if needs_fix:
            if is_boxes:
                return f"""WITH GeoSummary AS (
    SELECT 
        g.Geo AS Country,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID{yr_clause}
    GROUP BY g.GeoID, g.Geo
),
Benchmark AS (
    SELECT ROUND(AVG(TotalBoxesSold), 2) AS BenchmarkAvg
    FROM GeoSummary
)
SELECT 
    gs.Country,
    gs.TotalBoxesSold,
    b.BenchmarkAvg,
    ROUND(gs.TotalBoxesSold - b.BenchmarkAvg, 2) AS BoxesSurplus,
    ROUND(((gs.TotalBoxesSold - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    gs.TotalSales
FROM GeoSummary gs
CROSS JOIN Benchmark b
WHERE gs.TotalBoxesSold > b.BenchmarkAvg
ORDER BY gs.TotalBoxesSold DESC;""".strip()
            else:
                return f"""WITH GeoSummary AS (
    SELECT 
        g.Geo AS Country,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID{yr_clause}
    GROUP BY g.GeoID, g.Geo
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM GeoSummary
)
SELECT 
    gs.Country,
    gs.TotalSales,
    b.BenchmarkAvg,
    ROUND(gs.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((gs.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    gs.TotalBoxesSold
FROM GeoSummary gs
CROSS JOIN Benchmark b
WHERE gs.TotalSales > b.BenchmarkAvg
ORDER BY gs.TotalSales DESC;""".strip()

    return sql

