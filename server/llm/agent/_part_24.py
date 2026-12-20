from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_sales_headcount_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn đếm số lượng nhân viên bán hàng (Headcount)
    theo từng Đội ngũ (Team) hoặc Khu vực (Location) trên CSDL Awesome Chocolates.
    Ngăn chặn tuyệt đối việc tính nhầm sang SUM(Boxes) hay SUM(Amount) từ bảng sales."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    # BẢO VỆ TUYỆT ĐỐI CSDL EMPLOYEES:
    if (
        any(k in q_low for k in ["phòng ban", "phòng", "department", "chức danh", "title", "thâm niên", "lương"])
        or any(k in sql_low for k in ["departments", "dept_emp", "titles", "salaries", "dept_manager"])
    ):
        return sql

    from server.llm.datamate_bridge import has_headcount_qualifier_conflict

    if has_headcount_qualifier_conflict(q_low):
        return sql

    # Nhận diện câu hỏi về đếm số lượng nhân viên / headcount / quy mô nhân sự
    is_headcount = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson", "sales person", "người bán", "sales rep", "sales reps"])
        and any(k in q_low for k in ["số lượng", "quy mô", "bao nhiêu", "đếm", "phân bổ", "cơ cấu", "phân chia", "mỗi team có", "từng team có", "từng đội có"])
    )
    # Nếu câu hỏi về hiệu suất bán hàng, số lượng hộp, top nhân sự bán hàng xuất sắc thì tuyệt đối không can thiệp (đã có auto_fix_chocolates_top_rankings_query xử lý)
    if any(k in q_low for k in [
        "hộp", "boxes", "thùng", "sản lượng", "top", "xuất sắc", "bán chạy", "nhiều nhất", 
        "cao nhất", "thấp nhất", "dẫn đầu", "hiệu suất", "xếp hạng", "thứ hạng"
    ]):
        return sql

    # Nếu câu hỏi hỏi về doanh số, doanh thu, tiền bán thì không can thiệp
    if not is_headcount or any(k in q_low for k in ["doanh số", "doanh thu", "tiền bán", "bán được bao nhiêu tiền", "doanh thu bao nhiêu", "tháng", "quý"]):
        return sql

    is_chocolates = (
        any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"])
        or any(k in q_low for k in ["team", "đội ngũ", "kẹo", "chocolate", "chocolates", "hộp kẹo", "salesperson", "sales rep"])
    )
    if not is_chocolates:
        return sql

    # Phân biệt nhóm theo Location hay theo Team
    is_location = any(k in q_low for k in ["khu vực", "địa điểm", "location", "vị trí", "thành phố", "city"]) and not any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm"])

    if is_location:
        return (
            "SELECT\n"
            "    pe.Location AS `Khu Vực`,\n"
            "    COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`\n"
            "FROM people pe\n"
            "WHERE pe.Location != '' AND pe.Location IS NOT NULL\n"
            "GROUP BY pe.Location\n"
            "ORDER BY `Số Lượng Nhân Viên` DESC;"
        )
    else:
        return (
            "SELECT\n"
            "    pe.Team AS `Đội Ngũ`,\n"
            "    COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`,\n"
            "    ROUND(COUNT(DISTINCT pe.SPID) * 100.0 / (SELECT COUNT(*) FROM people WHERE Team != '' AND Team IS NOT NULL), 2) AS `Tỷ Lệ (%)`\n"
            "FROM people pe\n"
            "WHERE pe.Team != '' AND pe.Team IS NOT NULL\n"
            "GROUP BY pe.Team\n"
            "ORDER BY `Số Lượng Nhân Viên` DESC;"
        )


def auto_fix_chocolates_segment_large_orders_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa các câu truy vấn phân tích đơn hàng lớn theo phân khúc
    kết hợp giữa Ngưỡng số lượng hộp đơn hàng (>= 500, 1000) với Danh mục sản phẩm (Bites, Bars)
    và/hoặc Thị trường (USA, Canada, India...)."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    # Nhận diện có điều kiện ngưỡng đơn hàng không
    has_order_thresh = (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
        and any(k in q_low for k in ["trên", "hơn", "vượt", "lớn hơn", ">", "cao hơn", "từ", "trở lên", "ít nhất", "tối thiểu", ">="])
        and any(char.isdigit() for char in q_low)
    )
    if not has_order_thresh:
        return sql

    # Nhận diện danh mục
    cat = None
    if any(k in q_low for k in ["bites", "bite"]):
        cat = "Bites"
    elif any(k in q_low for k in ["bars", "bar"]):
        cat = "Bars"
    elif "other" in q_low:
        cat = "Other"

    # Nhận diện các thị trường
    geos = []
    if re.search(r'\b(usa|mỹ|hoa kỳ|united states)\b', q_low):
        geos.append("USA")
    if re.search(r'\b(canada)\b', q_low):
        geos.append("Canada")
    if re.search(r'\b(india|ấn độ|an do)\b', q_low):
        geos.append("India")
    if re.search(r'\b(uk|nước anh|vương quốc anh|united kingdom)\b', q_low):
        geos.append("UK")
    if re.search(r'\b(australia|úc)\b', q_low):
        geos.append("Australia")
    if re.search(r'\b(new zealand|newzealand|nz)\b', q_low):
        geos.append("New Zealand")

    if not cat and not geos:
        return sql

    box_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|từ|ít nhất|tối thiểu|[><]=?)\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)(?:\s*(?:trở lên|trở đi))?', q_low)
    is_gte = any(k in q_low for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="])
    thresh_val = int(box_m.group(1).replace(',', '').replace('.', '')) if box_m else 500
    op = ">=" if is_gte else ">"

    yr_m = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_m.group(1) if yr_m else None
    is_sqlite = "sqlite" in (dialect or "").lower()

    needs_fix = False
    if cat and f"'{cat.lower()}'" not in sql_low:
        needs_fix = True
    if geos:
        for g in geos:
            if f"'{g.lower()}'" not in sql_low:
                needs_fix = True
                break
    if f"{thresh_val}" not in sql_low or "count(" not in sql_low or "sum(s.amount)" not in sql_low:
        needs_fix = True
    if "group by pr.product" in sql_low and "geo" not in sql_low and len(geos) > 0:
        needs_fix = True
    if "with " in sql_low:
        needs_fix = True

    if not needs_fix:
        return sql

    where_conds = []
    if cat:
        where_conds.append(f"pr.Category = '{cat}'")
    if geos:
        if len(geos) == 1:
            where_conds.append(f"g.Geo = '{geos[0]}'")
        else:
            geos_str = ", ".join([f"'{g}'" for g in geos])
            where_conds.append(f"g.Geo IN ({geos_str})")
    where_conds.append(f"s.Boxes {op} {thresh_val}")
    if yr_val:
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")

    where_clause = "WHERE " + "\n  AND ".join(where_conds)

    lines = ["SELECT"]
    joins = ["FROM sales s"]
    if cat or any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"]):
        joins.append("JOIN products pr ON s.PID = pr.PID")
    if geos:
        joins.append("JOIN geo g ON s.GeoID = g.GeoID")

    if geos and (cat or any(k in q_low for k in ["sản phẩm", "product"])):
        lines.append("    g.Geo AS Market,")
        lines.append("    pr.Product AS Product,")
        lines.append("    COUNT(*) AS LargeOrdersCount,")
        lines.append("    SUM(s.Amount) AS TotalRevenue,")
        lines.append("    SUM(s.Boxes) AS TotalBoxesSold")
        lines.extend(joins)
        lines.append(where_clause)
        lines.append("GROUP BY g.Geo, pr.Product")
        lines.append("ORDER BY g.Geo, TotalRevenue DESC")
    elif geos:
        lines.append("    g.Geo AS Market,")
        lines.append("    COUNT(*) AS LargeOrdersCount,")
        lines.append("    SUM(s.Amount) AS TotalRevenue,")
        lines.append("    SUM(s.Boxes) AS TotalBoxesSold")
        lines.extend(joins)
        lines.append(where_clause)
        lines.append("GROUP BY g.Geo")
        lines.append("ORDER BY TotalRevenue DESC")
    else:
        lines.append("    pr.Product AS Product,")
        lines.append("    COUNT(*) AS LargeOrdersCount,")
        lines.append("    SUM(s.Amount) AS TotalRevenue,")
        lines.append("    SUM(s.Boxes) AS TotalBoxesSold")
        lines.extend(joins)
        lines.append(where_clause)
        lines.append("GROUP BY pr.Product")
        lines.append("ORDER BY TotalRevenue DESC")

    return "\n".join(lines)


def auto_fix_chocolates_threshold_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn điều kiện ngưỡng (Threshold Condition Queries)
    như 'Những nhân viên bán hàng có tổng doanh số vượt mức 500,000 USD'.
    Bảo đảm SELECT luôn có cả cột thực thể và cột đo lường số học để vẽ biểu đồ."""
    if not sql or not user_query:
        return sql

    q_low = user_query.lower()

    # 0. Tuyệt đối KHÔNG can thiệp nếu là câu hỏi xu hướng theo thời gian (quý, tháng, năm,...)
    if any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "xu hướng", "trend", "biến động"]):
        return sql

    # 0.1 Tuyệt đối KHÔNG can thiệp nếu SQL đã gom nhóm theo thời gian (Quarter, Month, SaleDate)
    sql_low = sql.lower()
    if any(k in sql_low for k in ["quarter", "month", "date_format", "strftime"]) or "group by quarter" in sql_low or "group by month" in sql_low:
        return sql

    # 0.2 Nếu câu hỏi có nhắc đến một quốc gia cụ thể (Ấn Độ, India, USA...), không can thiệp
    from server.llm.prompts import match_chocolates_specific_country
    if match_chocolates_specific_country(q_low):
        return sql

    # 0.3 Tuyệt đối KHÔNG can thiệp nếu là câu hỏi Pareto / Tỷ lệ tích lũy
    if any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"]) or re.search(r'\b(4\d|5\d|6\d|7\d|8\d|9\d)\s*%', q_low) or any(k in sql_low for k in ["runningtotal", "cumulativepercent", "productsales", "grandtotal"]):
        return sql

    # 0.4 Tuyệt đối KHÔNG can thiệp nếu là câu hỏi hiệu quả bán hàng / đơn giá trung bình / avg price per box
    if any(k in q_low for k in [
        "đơn giá", "giá trung bình", "bình quân mỗi hộp", "trung bình mỗi hộp", 
        "giá bán trung bình", "avg price per box", "avgpriceperbox", "hiệu quả", "efficiency"
    ]):
        return sql

    from server.llm.prompts import parse_threshold_query_info
    thresh_info = parse_threshold_query_info(q_low)
    if not thresh_info:
        return sql

    val = thresh_info['val']
    op = thresh_info['op']
    has_boxes = thresh_info['has_boxes']
    entity_type = thresh_info['entity_type']

    sql_low = sql.lower()
    is_chocolates = (
        any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"])
        or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate"])
    )
    if not is_chocolates:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất năm nếu có (VD: 2021, 2022)
    yr_m = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_m.group(1) if yr_m else None
    yr_filter = (f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""

    metric_agg = "SUM(s.Boxes)" if has_boxes else "SUM(s.Amount)"
    metric_label = "Tổng Số Hộp" if has_boxes else "Tổng Doanh Số ($)"

    has_orders = any(k in q_low for k in ["đơn hàng", "số đơn", "orders", "giao dịch"])
    order_col_label = "Số Lượng Giao Dịch" if "giao dịch" in q_low else "Số Lượng Đơn Hàng"

    if entity_type == 'person':
        select_cols = [
            "    pe.Salesperson AS `Nhân Viên Kinh Doanh`",
            f"    {metric_agg} AS `{metric_label}`",
        ]
        if has_orders:
            select_cols.append(f"    COUNT(*) AS `{order_col_label}`")
        lines = [
            "SELECT",
            ",\n".join(select_cols),
            "FROM sales s",
            "JOIN people pe ON s.SPID = pe.SPID",
        ]
        if yr_filter:
            lines.append(yr_filter)
        lines.append("GROUP BY pe.Salesperson")
        lines.append(f"HAVING {metric_agg} {op} {val}")
        lines.append(f"ORDER BY `{metric_label}` DESC")
        return "\n".join(lines)

    elif entity_type == 'product':
        select_cols = [
            "    pr.Product AS `Sản Phẩm`",
            f"    {metric_agg} AS `{metric_label}`",
        ]
        if has_orders:
            select_cols.append(f"    COUNT(*) AS `{order_col_label}`")
        lines = [
            "SELECT",
            ",\n".join(select_cols),
            "FROM sales s",
            "JOIN products pr ON s.PID = pr.PID",
        ]
        if yr_filter:
            lines.append(yr_filter)
        lines.append("GROUP BY pr.Product")
        lines.append(f"HAVING {metric_agg} {op} {val}")
        lines.append(f"ORDER BY `{metric_label}` DESC")
        return "\n".join(lines)

    elif entity_type == 'geo':
        select_cols = [
            "    g.Geo AS `Quốc Gia`",
            f"    {metric_agg} AS `{metric_label}`",
        ]
        if has_orders:
            select_cols.append(f"    COUNT(*) AS `{order_col_label}`")
        lines = [
            "SELECT",
            ",\n".join(select_cols),
            "FROM sales s",
            "JOIN geo g ON s.GeoID = g.GeoID",
        ]
        if yr_filter:
            lines.append(yr_filter)
        lines.append("GROUP BY g.Geo")
        lines.append(f"HAVING {metric_agg} {op} {val}")
        lines.append(f"ORDER BY `{metric_label}` DESC")
        return "\n".join(lines)

    elif entity_type == 'team':
        select_cols = [
            "    pe.Team AS `Đội Ngũ`",
            f"    {metric_agg} AS `{metric_label}`",
        ]
        if has_orders:
            select_cols.append(f"    COUNT(*) AS `{order_col_label}`")
        team_where = "WHERE pe.Team != '' AND pe.Team IS NOT NULL"
        if yr_val:
            team_where += f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}"
        lines = [
            "SELECT",
            ",\n".join(select_cols),
            "FROM sales s",
            "JOIN people pe ON s.SPID = pe.SPID",
            team_where,
            "GROUP BY pe.Team",
            f"HAVING {metric_agg} {op} {val}",
            f"ORDER BY `{metric_label}` DESC"
        ]
        return "\n".join(lines)

    return sql

