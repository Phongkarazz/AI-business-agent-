from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_quarterly_growth_comparison_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn so sánh tốc độ tăng trưởng doanh thu giữa 2 quý (QoQ)
    của các Quốc gia (Geo), Sản phẩm (Product), Team hoặc Nhân viên trên CSDL Awesome Chocolates.
    Ví dụ: 'Top 3 quốc gia có mức tăng trưởng doanh thu mạnh nhất giữa quý 1 và quý 2 năm 2022'
    hoặc 'So sánh tăng trưởng doanh số quý 4/2021 so với quý 3/2021 của từng thị trường'."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Nhận diện bài toán so sánh tăng trưởng giữa 2 quý (QoQ)
    has_growth = any(k in q_low for k in [
        "tăng trưởng", "tốc độ tăng", "tỷ lệ tăng", "tỉ lệ tăng", "tăng hơn", "tăng trên", 
        "tăng ít nhất", "growth", "cải thiện", "mạnh nhất"
    ])
    has_qtr = any(k in q_low for k in ["quý", "quarter", "q1", "q2", "q3", "q4"])
    has_pair = (
        any(k in q_low for k in ["giữa", "so với", "vs", "so voi", "từ", "và", "qua 2 quý", "hai quý"])
        or len(re.findall(r"(?:quý|q)\s*[1-4]", q_low)) >= 2
    )

    if not (has_growth and has_qtr and has_pair):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất 2 quý
    qtr_matches = re.findall(r"(?:quý|q)\s*([1-4])(?:[/\s]*(?:năm\s*)?(20\d{2}))?", q_low)
    if len(qtr_matches) < 2:
        return sql

    q1_val = int(qtr_matches[0][0])
    q2_val = int(qtr_matches[1][0])

    # Nếu câu hỏi dạng "giữa quý 1 và quý 2" hoặc "từ quý 1 đến quý 2": quý gốc là q1, quý so sánh là q2
    if any(k in q_low for k in ["giữa", "từ"]) or q1_val < q2_val:
        base_q = min(q1_val, q2_val)
        target_q = max(q1_val, q2_val)
    else:
        # Nếu dạng "quý 2 so với quý 1"
        target_q = q1_val
        base_q = q2_val

    # Năm
    year_match = re.search(r"\b(20\d{2})\b", q_low)
    year_val = year_match.group(1) if year_match else "2021"

    # Top N
    top_match = re.search(r"top\s*(\d+)", q_low)
    limit_clause = f"\nLIMIT {top_match.group(1)}" if top_match else ""

    # Thực thể: Geo, Product, Team, Person
    is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "geo", "country", "nước"])
    is_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "kẹo", "socola"]) and not is_geo
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_geo and not is_product

    if is_geo:
        entity_cols = "g.Geo AS Country"
        entity_dim = "Country"
        join_clause = "JOIN geo g ON s.GeoID = g.GeoID"
        group_clause = "g.GeoID, g.Geo"
    elif is_product:
        entity_cols = "pr.Product AS Product, pr.Category AS Category"
        entity_dim = "Product, Category"
        join_clause = "JOIN products pr ON s.PID = pr.PID"
        group_clause = "pr.PID, pr.Product, pr.Category"
    elif is_team:
        entity_cols = "pe.Team AS Team"
        entity_dim = "Team"
        join_clause = "JOIN people pe ON s.SPID = pe.SPID\n    WHERE pe.Team != '' AND pe.Team IS NOT NULL"
        group_clause = "pe.Team"
    else:
        entity_cols = "pe.Salesperson AS Salesperson, pe.Team AS Team"
        entity_dim = "Salesperson, Team"
        join_clause = "JOIN people pe ON s.SPID = pe.SPID"
        group_clause = "pe.SPID, pe.Salesperson, pe.Team"

    q_base_col = f"Q{base_q}_Sales"
    q_target_col = f"Q{target_q}_Sales"

    if is_sqlite:
        base_case = f"ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '{year_val}' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {base_q} THEN s.Amount ELSE 0 END), 2)"
        target_case = f"ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '{year_val}' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {target_q} THEN s.Amount ELSE 0 END), 2)"
    else:
        base_case = f"ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = {year_val} AND QUARTER(s.SaleDate) = {base_q} THEN s.Amount ELSE 0 END), 2)"
        target_case = f"ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = {year_val} AND QUARTER(s.SaleDate) = {target_q} THEN s.Amount ELSE 0 END), 2)"

    return f"""WITH QuarterlySales AS (
    SELECT 
        {entity_cols},
        {base_case} AS {q_base_col},
        {target_case} AS {q_target_col}
    FROM sales s
    {join_clause}
    GROUP BY {group_clause}
)
SELECT 
    {entity_dim},
    {q_base_col},
    {q_target_col},
    ROUND({q_target_col} - {q_base_col}, 2) AS AbsoluteGrowth,
    ROUND((({q_target_col} - {q_base_col}) / NULLIF({q_base_col}, 0)) * 100.0, 2) AS GrowthPct
FROM QuarterlySales
ORDER BY GrowthPct DESC{limit_clause}"""


def auto_fix_chocolates_quarterly_sales_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và sửa lỗi câu truy vấn doanh thu theo quý (theo Quốc gia, Sản phẩm, Team, hoặc Toàn công ty)
    trên CSDL Awesome Chocolates. Đảm bảo GROUP BY đúng Quarter và ORDER BY Quarter ASC để vẽ biểu đồ đường xu hướng."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    # Guard 0: Không can thiệp nếu là câu hỏi so sánh tăng trưởng giữa 2 quý (QoQ), Top tăng trưởng, hoặc so sánh theo thực thể giữa các quý (đã có auto_fix_chocolates_quarterly_growth_comparison_query xử lý)
    if any(k in q_low for k in ["tăng trưởng", "growth", "tốc độ", "tỷ lệ tăng", "tỉ lệ tăng", "cải thiện", "mạnh nhất"]):
        return sql
    if any(k in q_low for k in ["giữa quý", "từ quý", "so với quý", "vs quý", "qua 2 quý", "hai quý"]):
        return sql

    # Guard: Nếu câu hỏi về tìm/lọc/danh sách sản phẩm mới hoặc sản phẩm theo quý hoặc độ nhất quán qua các quý -> Tuyệt đối không đè thành doanh thu toàn công ty!
    if any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "sku"]):
        if any(k in q_low for k in [
            "luôn đạt", "luôn trong", "tất cả các quý", "mỗi quý", "từng quý", "4 quý", "ổn định", "nhất quán",
            "trên", "vượt", ">", "xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5",
            "top 10", "tìm", "danh sách", "liệt kê", "lọc", "mới", "ra mắt", "xuất hiện", "bắt đầu bán", "mở bán", "lần đầu"
        ]):
            return sql

    # Không can thiệp nếu là câu hỏi P&L / Lãi Lỗ / Lợi nhuận / Chi phí (để auto_fix_chocolates_pnl_query xử lý)
    is_pnl_q = any(k in q_low for k in [
        "lãi, lỗ", "lãi lỗ", "lãi", "lỗ", "kết quả kinh doanh", "profit and loss", "p&l", "pnl", "cost_per_box",
        "chi phí", "cost", "giá vốn", "cogs", "lợi nhuận ròng", "net profit"
    ]) or (
        any(k in q_low for k in ["lợi nhuận", "profit", "biên lợi nhuận", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"]) 
        and any(k in q_low for k in ["tháng", "quý", "năm", "month", "quarter", "báo cáo", "doanh thu", "chi phí", "từng", "sản phẩm"])
    )
    if is_pnl_q:
        return sql

    # Kiểm tra xem có phải câu hỏi theo quý không
    is_quarterly = any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "quarterly"])
    if not is_quarterly:
        return sql

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "thị trường", "quốc gia", "country", "geo", "ấn độ", "india", "mỹ", "usa", "team", "yummies"])
    if not is_chocolates:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    qtr_expr = (
        "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        if is_sqlite else
        "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    )

    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None
    year_cond = (f"strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {year_val}") if year_val else ""

    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    metric_expr = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"

    # 1. Doanh thu của một Quốc gia cụ thể qua từng quý (ví dụ: Ấn Độ / India năm 2021)
    from server.llm.prompts import match_chocolates_specific_country
    specific_country = match_chocolates_specific_country(q_low)

    if specific_country and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson"]):
        conds = [f"g.Geo = '{specific_country}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        needs_fix = (
            "with " in sql_low
            or "max(" in sql_low
            or "group by quarter" not in sql_low
            or "quarteryear" in sql_low
            or "g.geoid" not in sql_low
            or f"'{specific_country.lower()}'" not in sql_low
            or ("concat" not in sql_low and not is_sqlite)
            or (is_sqlite and "strftime" not in sql_low)
            or "group by g.geo" in sql_low
        )
        if needs_fix:
            return f"""SELECT 
    {qtr_expr} AS Quarter,
    {metric_expr}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}
GROUP BY Quarter
ORDER BY Quarter ASC"""

    # 2. Doanh thu theo từng Quốc gia qua các quý (so sánh đa quốc gia)
    elif any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and any(k in q_low for k in ["từng quốc gia", "từng thị trường", "các quốc gia", "mỗi quốc gia"]):
        where_clause = f"WHERE {year_cond}\n" if year_cond else ""
        needs_fix = (
            "with " in sql_low
            or "max(" in sql_low
            or "quarter" not in sql_low
            or "group by quarter, country" not in sql_low
        )
        if needs_fix:
            return f"""SELECT 
    {qtr_expr} AS Quarter,
    g.Geo AS Country,
    {metric_expr}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY Quarter, Country
ORDER BY Quarter ASC, TotalSales DESC"""

    # 3. Doanh thu & Tốc độ tăng trưởng của từng Team qua từng quý (Đa đội ngũ / Multi-team quarterly sales & growth)
    is_multi_team = (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "các team", "từng team", "mỗi team", "các đội", "từng đội", "các nhóm", "từng nhóm", "mỗi nhóm"])
        and not any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "nhân viên", "salesperson", "khách hàng", "customer"])
    )
    specific_team = None
    if "yummies" in q_low:
        specific_team = "Yummies"
    elif "delish" in q_low:
        specific_team = "Delish"
    elif "jucies" in q_low:
        specific_team = "Jucies"

    if is_multi_team and not specific_team:
        has_growth = any(k in q_low for k in [
            "tăng trưởng", "tốc độ", "tốc độ tăng trưởng", "growth", "qoq", 
            "tỷ lệ tăng", "tỉ lệ tăng", "chênh lệch %", "phần trăm tăng"
        ])
        metric_col = "TotalBoxesSold" if has_boxes else "TotalSales"
        conds = ["pe.Team != ''", "pe.Team IS NOT NULL"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)

        if has_growth:
            return f"""WITH QuarterlyTeamSales AS (
    SELECT 
        pe.Team AS Team,
        {qtr_expr} AS Quarter,
        {metric_expr}
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    {where_clause}
    GROUP BY pe.Team, Quarter
)
SELECT 
    Team,
    Quarter,
    {metric_col},
    LAG({metric_col}) OVER (PARTITION BY Team ORDER BY Quarter ASC) AS PrevQuarterSales,
    ROUND(
        ({metric_col} - LAG({metric_col}) OVER (PARTITION BY Team ORDER BY Quarter ASC)) * 100.0 / 
        NULLIF(LAG({metric_col}) OVER (PARTITION BY Team ORDER BY Quarter ASC), 0), 
        2
    ) AS QoQGrowthPct
FROM QuarterlyTeamSales
ORDER BY Team, Quarter ASC"""
        else:
            return f"""SELECT 
    pe.Team AS Team,
    {qtr_expr} AS Quarter,
    {metric_expr}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY pe.Team, Quarter
ORDER BY Team, Quarter ASC"""

    # 4. Doanh thu của một Team cụ thể qua từng quý (ví dụ: Yummies theo từng quý)
    if specific_team:
        conds = [f"pe.Team = '{specific_team}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        return f"""SELECT 
    {qtr_expr} AS Quarter,
    {metric_expr}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Quarter
ORDER BY Quarter ASC"""

    # 5. Doanh thu của một Sản phẩm cụ thể qua từng quý (ví dụ: 85% Dark Bars theo từng quý)
    specific_prod = match_chocolates_specific_product(q_low)
    if specific_prod:
        escaped_prod = specific_prod.replace("'", "''")
        conds = [f"pr.Product = '{escaped_prod}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        return f"""SELECT 
    {qtr_expr} AS Quarter,
    {metric_expr}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}
GROUP BY Quarter
ORDER BY Quarter ASC"""

    # 6. Doanh thu toàn công ty / tổng hợp theo từng quý
    if (
        not is_multi_team 
        and not specific_team 
        and not any(k in q_low for k in ["quốc gia", "country", "thị trường", "sản phẩm", "product", "nhân viên", "salesperson", "top", "xếp hạng", "thứ hạng"])
        and any(k in q_low for k in ["doanh thu", "doanh số", "sales", "số lượng", "hộp", "thùng"])
    ):
        where_clause = f"WHERE {year_cond}\n" if year_cond else ""
        needs_fix = "with " in sql_low or "max(" in sql_low or "group by quarter" not in sql_low
        if needs_fix:
            return f"""SELECT 
    {qtr_expr} AS Quarter,
    {metric_expr}
FROM sales s
{where_clause}GROUP BY Quarter
ORDER BY Quarter ASC"""

    return sql

