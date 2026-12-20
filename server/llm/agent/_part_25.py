from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_missing_metric_in_having_query(sql: str, user_query: str) -> str:
    """Tự động bổ sung chỉ số đo lường vào SELECT nếu câu lệnh SQL có GROUP BY và HAVING
    lọc theo hàm gộp (aggregate) nhưng SELECT lại chỉ chứa các cột danh mục/chuỗi."""
    if not sql:
        return sql

    # 1. Tuyệt đối KHÔNG can thiệp nếu SQL có subquery hoặc CTE lồng nhau (tránh làm vỡ cấu trúc ngoặc)
    sql_low = sql.lower()
    if any(k in sql_low for k in ["from (", "with ", "(select", "from\n(", "from  (", ") s_agg", ") t"]):
        return sql

    # 2. Phải có GROUP BY ở mức truy vấn chính
    if not re.search(r'\bGROUP\s+BY\b', sql, re.IGNORECASE):
        return sql

    having_match = re.search(r'\bHAVING\s+([\s\S]+?)(?=\bORDER\s+BY\b|\bLIMIT\b|;|\s*$)', sql, re.IGNORECASE)
    if not having_match:
        return sql

    having_clause = having_match.group(1).strip()

    # Kiểm tra xem SELECT đã có hàm gộp (aggregate) chưa
    select_match = re.search(r'\bSELECT\b([\s\S]+?)\bFROM\b', sql, re.IGNORECASE)
    if not select_match:
        return sql

    select_clause = select_match.group(1).strip()
    has_agg_in_select = bool(re.search(r'\b(SUM|AVG|COUNT|MAX|MIN)\s*\(', select_clause, re.IGNORECASE))
    if has_agg_in_select:
        return sql

    # Nếu SELECT đã có các tên cột chỉ số thông dụng thì không thêm nữa
    if any(k in select_clause.lower() for k in ["total", "amount", "sales", "salary", "count", "boxes", "avg", "raisecount", "currentsalary"]):
        return sql

    # Trích xuất aggregate expression từ HAVING
    agg_match = re.search(r'\b(SUM|AVG|COUNT|MAX|MIN)\s*\([^)]+\)', having_clause, re.IGNORECASE)
    if not agg_match:
        return sql

    agg_expr = agg_match.group(0).strip()
    agg_low = agg_expr.lower()

    if 'amount' in agg_low:
        alias = 'TotalSales'
    elif 'boxes' in agg_low:
        alias = 'TotalBoxesSold'
    elif 'salary' in agg_low:
        alias = 'AvgSalary' if 'avg' in agg_low else 'TotalSalary'
    elif 'count' in agg_low:
        alias = 'TotalCount'
    else:
        alias = 'MetricValue'

    metric_col_str = f"{agg_expr} AS {alias}"

    # Bổ sung metric vào SELECT
    new_select_clause = f"{select_clause}, {metric_col_str}"
    sql = sql[:select_match.start(1)] + " " + new_select_clause + " " + sql[select_match.end(1):]

    # Cập nhật ORDER BY an toàn
    if re.search(r'\bORDER\s+BY\b', sql, re.IGNORECASE):
        sql = re.sub(r'\bORDER\s+BY\s+.*$', f'ORDER BY {alias} DESC', sql, flags=re.IGNORECASE)
    else:
        if re.search(r'\bLIMIT\b', sql, re.IGNORECASE):
            sql = re.sub(r'\bLIMIT\b', f'ORDER BY {alias} DESC LIMIT', sql, flags=re.IGNORECASE)
        else:
            sql = sql.rstrip(';').strip() + f' ORDER BY {alias} DESC'

    # Gỡ bỏ LIMIT nếu người dùng không yêu cầu Top N
    q_low = (user_query or '').lower()
    has_top_n = bool(re.search(r'\b(?:top|danh\s+sách|lấy|cho\s+tôi)\s*(\d+)\b', q_low, re.IGNORECASE))
    if not has_top_n:
        sql = re.sub(r'\s+LIMIT\s+\d+\s*;?$', '', sql, flags=re.IGNORECASE)

    return sql.strip()


def auto_fix_chocolates_team_spread_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn: Phân tích sự chênh lệch giữa nhóm cao nhất và nhóm thấp nhất (hoặc giữa các nhóm kinh doanh).
    Đảm bảo 100% nhóm theo pe.Team (bảng people), tuyệt đối không dùng bảng geo (quốc gia) hay products."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    # BẢO VỆ TUYỆT ĐỐI CSDL EMPLOYEES:
    if any(k in q_low for k in ["phòng ban", "phòng", "department", "chức danh", "title", "lương", "salary", "thâm niên"]):
        return sql

    is_team_spread = (
        ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low or "nhóm thấp nhất" in q_low or "giữa nhóm dẫn đầu" in q_low)
        or (
            any(k in q_low for k in ["chênh lệch", "khoảng cách", "disparity", "spread", "gap", "phân hóa"])
            and any(k in q_low for k in ["giữa nhóm", "giữa các nhóm", "nhóm", "team", "đội ngũ", "các đội", "các team"])
            and not any(k in q_low for k in ["quốc gia", "country", "thị trường", "sản phẩm", "product", "mặt hàng", "nhân sự", "salesperson", "khách hàng"])
        )
    )
    if not is_team_spread:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None
    year_cond = f" AND strftime('%Y', s.SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" AND YEAR(s.SaleDate) = {year_val}" if year_val else ""

    has_pe_team = "pe.team" in sql_low or ("team" in sql_low and "geo" not in sql_low and "product" not in sql_low)
    has_amount = "amount" in sql_low or "totalsales" in sql_low
    has_geo_err = "geo" in sql_low or "country" in sql_low
    has_product_err = "product" in sql_low and "team" not in sql_low

    if not has_pe_team or has_geo_err or has_product_err or not has_amount or "with " in sql_low:
        return f"""SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    COUNT(s.PID) AS TotalOrders,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{year_cond}
GROUP BY pe.Team
ORDER BY TotalSales DESC;"""

    return sql


def auto_fix_chocolates_team_sales_and_boxes_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn: So sánh tổng doanh số và số lượng hộp bán ra giữa các Team kinh doanh.
    Đảm bảo:
    - Bắt buộc JOIN giữa sales s và people pe ON s.SPID = pe.SPID.
    - Nhóm theo pe.Team (loại trừ các bản ghi trống: WHERE pe.Team != '' AND pe.Team IS NOT NULL).
    - Tính đồng thời cả 2 chỉ số cốt lõi: SUM(s.Amount) AS TotalSales VÀ SUM(s.Boxes) AS TotalBoxesSold.
    - Bổ sung chỉ số hiệu quả ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS AvgPricePerBox.
    - Sắp xếp ORDER BY TotalSales DESC.
    """
    if not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql
    q_low = user_query.lower()

    is_team_q = (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "các team", "giữa các team", "giữa nhóm", "giữa các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "theo nhóm", "từng nhóm", "mỗi nhóm"])
        or ("nhóm" in q_low and not any(k in q_low for k in ["nhóm kẹo", "nhóm sản phẩm", "nhóm bars", "nhóm bites", "nhóm hàng", "nhóm danh mục", "nhóm khách hàng", "nhóm đơn", "nhóm ticket", "nhóm ưu tiên", "phòng ban", "chức danh"]))
    )
    has_sales_kw = any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
    has_boxes_kw = any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])

    if not (is_team_q and (has_sales_kw or has_boxes_kw)):
        return sql

    # Không can thiệp nếu là câu hỏi theo thời gian (quý, tháng, năm) hoặc tốc độ tăng trưởng (growth / QoQ / MoM / xu hướng)
    if any(k in q_low for k in [
        "quý", "quarter", "từng quý", "theo quý", "qua các quý", "quarterly",
        "tháng", "month", "từng tháng", "theo tháng", "qua các tháng", "monthly",
        "tăng trưởng", "tốc độ", "tốc độ tăng trưởng", "growth", "qoq", "mom",
        "theo thời gian", "qua thời gian", "xu hướng"
    ]):
        return sql

    # Không can thiệp nếu là câu hỏi P&L theo thời gian hoặc P&L Đội ngũ (đã có auto_fix_chocolates_pnl_query)
    if any(k in q_low for k in ["p&l", "pnl", "lãi, lỗ", "lãi lỗ", "kết quả kinh doanh", "chi phí", "cost", "giá vốn", "cogs", "lợi nhuận ròng", "net profit"]):
        return sql

    # Không can thiệp nếu là câu hỏi đếm nhân sự / headcount thuần túy (đã có auto_fix_sales_headcount_query)
    is_headcount_only = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "quy mô nhân sự", "đếm", "bao nhiêu người", "mỗi team có bao nhiêu"])
        and not any(k in q_low for k in ["doanh số", "doanh thu", "hộp bán ra", "số lượng hộp"])
    )
    if is_headcount_only:
        return sql

    # Không can thiệp nếu là câu hỏi tỷ lệ đóng góp % (đã có auto_fix_contribution_percentage_query)
    if any(k in q_low for k in ["tỉ lệ", "tỷ lệ", "phần trăm", "percentage", "tỷ trọng", "tỉ trọng", "đóng góp"]):
        return sql

    # Không can thiệp nếu là phân tích phân khúc sản phẩm, danh mục, quốc gia, nhân sự hoặc lọc theo một team cụ thể
    from server.llm.prompts import match_chocolates_specific_team, match_chocolates_specific_country
    has_specific_team = (
        match_chocolates_specific_team(q_low) is not None 
        or any(k in q_low for k in ["riêng team", "riêng đội", "team delish", "team yummies", "team jucies"])
    )
    has_product_or_cat = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "nhóm hàng", "danh mục", "category", "bars", "bites", "chủ lực", "loại kẹo"])
    has_geo = (
        match_chocolates_specific_country(q_low) is not None 
        or any(k in q_low for k in ["quốc gia", "country", "thị trường", "canada", "india", "usa", "uk", "new zealand", "australia"])
    )
    has_salesperson = any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai là", "top nhân viên"])

    if has_specific_team or has_product_or_cat or has_geo or has_salesperson:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else None
    year_cond = f"strftime('%Y', s.SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f"YEAR(s.SaleDate) = {year_val}" if year_val else ""

    where_conds = ["pe.Team != ''", "pe.Team IS NOT NULL"]
    if year_cond:
        where_conds.append(year_cond)
    where_clause = "WHERE " + " AND ".join(where_conds)

    sql_low = (sql or "").lower()
    has_team_col = "pe.team" in sql_low or "team" in sql_low
    has_amount = "sum(s.amount)" in sql_low or "totalsales" in sql_low or "amount" in sql_low
    has_boxes = "sum(s.boxes)" in sql_low or "totalboxessold" in sql_low or "boxes" in sql_low
    is_grouped_product = "pr.product" in sql_low or "group by pr.product" in sql_low

    is_broken = (
        not sql
        or not has_team_col
        or is_grouped_product
        or (has_sales_kw and not has_amount)
        or (has_boxes_kw and not has_boxes)
        or "pe.spid" not in sql_low
        or "group by" not in sql_low
    )

    if is_broken:
        return f"""SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS AvgPricePerBox
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY pe.Team
ORDER BY TotalSales DESC;"""

    return sql


def auto_fix_chocolates_top_transactions_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn Top N giao dịch / đơn hàng cá nhân có giá trị hoặc sản lượng lớn nhất.
    Đảm bảo 100% không dùng GROUP BY (trả về từng dòng giao dịch độc lập) và JOIN đủ các bảng people, products, geo."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    is_top_tx = (
        any(k in q_low for k in ["giao dịch", "đơn hàng", "orders", "transactions"])
        and any(k in q_low for k in ["top", "cao nhất", "lớn nhất", "nhiều nhất", "giá trị nhất", "giá trị đơn hàng cao nhất", "khủng nhất", "đỉnh nhất", "thông tin top"])
        and not any(k in q_low for k in [
            "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình trên mỗi giao dịch", "trung bình mỗi giao dịch", "aov",
            "bao nhiêu đơn", "có bao nhiêu", "đếm số đơn", "số lượng đơn", "số giao dịch", "tổng số giao dịch",
            "tổng doanh thu", "tổng doanh số", "tỷ lệ", "tổng doanh thu từ các đơn hàng",
            "customerid", "customer_id", "mã khách hàng", "ma khach hang", "mỗi khách hàng", "theo khách hàng",
            "từ 500", "từ 1000", "từ 1,000", "từ 500 hộp", "trên 1000 hộp", "trên 500 hộp"
        ])
    )
    if not is_top_tx:
        return sql

    from server.llm.prompts import (
        match_chocolates_specific_country,
        match_chocolates_specific_team,
        match_chocolates_specific_person,
        match_chocolates_specific_product,
    )

    limit = extract_requested_limit(user_query) or 5
    tx_geo = match_chocolates_specific_country(q_low)
    tx_team = match_chocolates_specific_team(q_low)
    tx_person = match_chocolates_specific_person(q_low)
    tx_product = match_chocolates_specific_product(q_low)

    # Kiểm tra xem SQL đã đáp ứng tiêu chuẩn giao dịch từng dòng hay chưa
    has_group_by = "group by" in sql_low
    has_amount_or_boxes = "amount" in sql_low or "boxes" in sql_low
    has_saledate = "saledate" in sql_low
    has_salesperson = "salesperson" in sql_low
    has_product = "product" in sql_low
    has_geo_filter = (tx_geo.lower() in sql_low) if tx_geo else True

    is_broken = (
        has_group_by
        or not has_amount_or_boxes
        or not has_saledate
        or not has_salesperson
        or not has_product
        or not has_geo_filter
        or "sales s" not in sql_low
    )

    if not is_broken:
        return sql

    select_cols = []
    if any(k in q_low for k in ["ngày", "ngày bán", "date", "saledate", "thời gian"]):
        select_cols.append("s.SaleDate AS SaleDate")
    if any(k in q_low for k in ["tên nhân viên", "nhân viên", "người bán", "salesperson", "sales person"]):
        select_cols.append("pe.Salesperson AS Salesperson")
    if any(k in q_low for k in ["tên sản phẩm", "sản phẩm", "mặt hàng", "product", "kẹo", "socola"]):
        select_cols.append("pr.Product AS Product")
    if any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"]) and not tx_geo:
        select_cols.append("g.Geo AS Geo")
    if any(k in q_low for k in ["số tiền", "tiền", "giá trị", "giá trị đơn hàng", "amount", "doanh thu", "doanh số"]):
        select_cols.append("s.Amount AS Amount")
    if any(k in q_low for k in ["số hộp", "hộp", "boxes", "thùng"]):
        select_cols.append("s.Boxes AS Boxes")
    if not select_cols:
        select_cols = ["s.SaleDate AS SaleDate", "pe.Salesperson AS Salesperson", "pr.Product AS Product", "s.Amount AS Amount"]

    joins = ["FROM sales s"]
    if any("pe." in c for c in select_cols) or tx_team or tx_person:
        joins.append("JOIN people pe ON s.SPID = pe.SPID")
    if any("pr." in c for c in select_cols) or tx_product:
        joins.append("JOIN products pr ON s.PID = pr.PID")
    if any("g." in c for c in select_cols) or tx_geo:
        joins.append("JOIN geo g ON s.GeoID = g.GeoID")

    where_conds = []
    if tx_geo:
        where_conds.append(f"g.Geo = '{tx_geo}'")
    if tx_team:
        where_conds.append(f"pe.Team = '{tx_team}'")
    if tx_person:
        where_conds.append(f"pe.Salesperson = '{tx_person}'")
    if tx_product:
        where_conds.append(f"pr.Product = '{tx_product}'")
    where_str = ("\nWHERE " + " AND ".join(where_conds)) if where_conds else ""

    order_col = "s.Boxes" if (any(k in q_low for k in ["hộp", "boxes"]) and not any(k in q_low for k in ["giá trị", "số tiền", "tiền", "amount"])) else "s.Amount"

    cols_str = ",\n    ".join(select_cols)
    joins_str = "\n".join(joins)

    return f"""SELECT 
    {cols_str}
{joins_str}{where_str}
ORDER BY {order_col} DESC
LIMIT {limit};"""

