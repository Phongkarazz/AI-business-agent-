from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_monthly_sales_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và sửa lỗi câu truy vấn doanh thu theo tháng (theo Quốc gia, Sản phẩm, Nhân viên, hoặc Số lượng hộp/thùng bán ra) trên CSDL Awesome Chocolates.
    Loại bỏ triệt để CTE bị vỡ (WITH ...), JOIN trùng lặp và chuyển thành câu SELECT đơn trực tiếp định dạng YYYY-MM hoặc Month số."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    is_country_query = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson", "team", "yummies", "delish", "jucies"])
    is_trend_how = any(k in q_low for k in ["như thế nào", "xu hướng", "diễn biến"]) and not any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "mạnh nhất", "biên độ"])

    # Phát hiện xung đột thực thể hoặc lệch mục đích truy vấn (Entity / Intent Mismatch)
    # Ví dụ: Người dùng hỏi Quốc gia (Country) qua các tháng hoặc hỏi xu hướng thời gian ("như thế nào"),
    # nhưng AI / few-shot lại sinh nhầm CTE MonthlySpread tính biên độ hoặc truy vấn theo Sản phẩm (Product).
    is_entity_or_intent_mismatch = (
        (is_country_query and ("products" in sql_low or "pr.product" in sql_low or "geo" not in sql_low or "monthlyspread" in sql_low))
        or (is_trend_how and any(k in sql_low for k in ["monthlyspread", "biên độ thay đổi"]))
    )

    # Nếu SQL đã là CTE tính chuỗi tăng liên tiếp hoặc biên độ dao động và KHÔNG bị xung đột thực thể/ý định -> không can thiệp
    if not is_entity_or_intent_mismatch:
        if any(k in sql_low for k in ["streak3", "monthlyspread", "các tháng tăng liên tục", "biên độ thay đổi"]):
            return sql

    # Không can thiệp nếu là câu hỏi so sánh 6 tháng đầu năm (H1) và 6 tháng cuối năm (H2)
    if any(k in q_low for k in ["6 tháng đầu", "sáu tháng đầu", "nửa đầu năm", "h1"]) and any(k in q_low for k in ["6 tháng cuối", "sáu tháng cuối", "nửa cuối năm", "h2"]):
        return auto_fix_chocolates_half_year_comparison_query(sql, user_query, dialect=dialect)

    # Không can thiệp nếu là câu hỏi chuỗi tháng tăng trưởng liên tiếp / liên tục (Consecutive Growth Streak)
    if any(k in q_low for k in ["liên tiếp", "liên tục", "consecutive", "streak"]) and any(k in q_low for k in ["tháng", "month"]):
        return auto_fix_chocolates_consecutive_growth_streak_query(sql, user_query, dialect=dialect)

    # Không can thiệp nếu là câu hỏi lọc sản phẩm mới ra mắt
    if any(k in q_low for k in ["sản phẩm mới", "mặt hàng mới", "mới ra mắt", "mới của quý", "mới trong quý"]):
        return auto_fix_chocolates_new_products_query(sql, user_query, dialect=dialect)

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

    # Không can thiệp nếu là câu hỏi tìm đối tượng có sự thay đổi / biến động doanh thu lớn nhất qua các tháng (đã có auto_fix_chocolates_monthly_spread_query xử lý)
    is_monthly_spread = (
        any(k in q_low for k in ["thay đổi", "biến động", "dao động", "chênh lệch", "biên độ", "volatility", "spread", "fluctuation"])
        and any(k in q_low for k in ["lớn nhất", "nhiều nhất", "mạnh nhất", "cao nhất", "rộng nhất", "largest", "highest", "most"])
        and not is_trend_how
    )
    if is_monthly_spread:
        return auto_fix_chocolates_monthly_spread_query(sql, user_query, dialect=dialect)

    # Kiểm tra xem có phải câu hỏi theo tháng / thời gian trên Chocolates DB không
    has_non_trend_time = any(k in q_low for k in ["thời gian phản hồi", "thời gian xử lý", "response time", "resolve time", "reply time"])
    has_monthly = (
        any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "theo thời gian", "qua thời gian", "dòng thời gian", "xu hướng", "thay đổi", "biến động"])
        and not (has_non_trend_time and not any(k in q_low for k in ["tháng", "month", "từng tháng", "theo tháng"]))
    )
    has_sales = (
        any(k in q_low for k in ["doanh thu", "doanh số", "tiền bán", "amount", "bán hàng", "tiền"])
        or bool(re.search(r"\b(?:sales|revenue)\b", q_low))
        or any(k in sql_low for k in ["s.amount", "totalsales", "totalrevenue", "amount"])
        or bool(re.search(r"\bfrom\s+sales\b", sql_low))
    )
    has_non_box_qty = any(k in q_low for k in ["ticket", "nhân viên", "nhân sự", "khách hàng", "đơn hàng", "giao dịch"])
    has_boxes = (
        any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"])
        or ("số lượng" in q_low and not has_non_box_qty)
        or any(k in sql_low for k in ["s.boxes", "totalboxes", "boxessold"])
    )
    has_both = has_sales and has_boxes

    if not (has_monthly and (has_sales or has_boxes)):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    date_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"

    year_cond, year_val, year_range = _build_saledate_year_cond(q_low, is_sqlite=is_sqlite, alias="s")

    # 0. Doanh thu của một Team cụ thể (Yummies, Delish, Jucies) qua các tháng
    specific_team = None
    if "yummies" in q_low:
        specific_team = "Yummies"
    elif "delish" in q_low:
        specific_team = "Delish"
    elif "jucies" in q_low:
        specific_team = "Jucies"

    if specific_team and has_monthly:
        conds = [f"pe.Team = '{specific_team}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
        return f"""SELECT 
    {date_expr} AS Month,
    {metric_expr}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month
ORDER BY Month ASC"""

    # 0.1 Doanh thu của một Quốc gia cụ thể (India, USA, Canada, New Zealand, Australia, UK) qua các tháng
    from server.llm.prompts import match_chocolates_specific_country
    specific_country = match_chocolates_specific_country(q_low)

    if specific_country and has_monthly and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson"]):
        conds = [f"g.Geo = '{specific_country}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
        needs_fix = (
            "with " in sql_low
            or "g.geoid" not in sql_low
            or f"'{specific_country.lower()}'" not in sql_low
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or "group by month" not in sql_low
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            return f"""SELECT 
    {date_expr} AS Month,
    {metric_expr}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}
GROUP BY Month
ORDER BY Month ASC"""

    specific_product = match_chocolates_specific_product(q_low) or match_chocolates_specific_product(sql_low)
    specific_person = match_chocolates_specific_person(q_low) or match_chocolates_specific_person(sql_low)

    # 0.14 Doanh thu của Sản phẩm cụ thể kết hợp với Nhân viên cụ thể qua các tháng
    if specific_product and specific_person and has_monthly:
        escaped_prod = specific_product.replace("'", "''")
        escaped_pers = specific_person.replace("'", "''")
        conds = [f"pr.Product = '{escaped_prod}'", f"pe.Salesperson = '{escaped_pers}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
        return f"""SELECT 
    {date_expr} AS Month,
    {metric_expr}
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month
ORDER BY Month ASC"""

    # 0.15 Doanh thu của một Sản phẩm cụ thể (ví dụ 85% Dark Bars, Mint Chip Choco...) qua các tháng
    if specific_product and has_monthly and not any(k in q_low for k in ["nhân viên", "salesperson", "quốc gia", "country"]):
        escaped_prod = specific_product.replace("'", "''")
        conds = [f"pr.Product = '{escaped_prod}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
        clean_prod_name = specific_product.lower().replace("'", "")
        clean_sql = sql_low.replace("'", "").replace("''", "")
        needs_fix = (
            "with " in sql_low
            or "pr.pid" not in sql_low
            or "products" not in sql_low
            or clean_prod_name not in clean_sql
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or "group by month, product" in sql_low
            or "group by month" not in sql_low
            or (year_val and f"{year_val}" not in sql_low)
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            return f"""SELECT 
    {date_expr} AS Month,
    {metric_expr}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}
GROUP BY Month
ORDER BY Month ASC"""

    # 0.16 Doanh thu của một Nhân viên cụ thể (ví dụ Ches Bonnell, Brijesh Shah...) qua các tháng
    if specific_person and has_monthly and not any(k in q_low for k in ["sản phẩm", "product", "quốc gia", "country"]):
        escaped_pers = specific_person.replace("'", "''")
        conds = [f"pe.Salesperson = '{escaped_pers}'"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
        clean_pers_name = specific_person.lower().replace("'", "")
        clean_sql = sql_low.replace("'", "").replace("''", "")
        needs_fix = (
            "with " in sql_low
            or "pe.spid" not in sql_low
            or "people" not in sql_low
            or clean_pers_name not in clean_sql
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or "group by month, salesperson" in sql_low
            or "group by month" not in sql_low
            or (year_val and f"{year_val}" not in sql_low)
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            return f"""SELECT 
    {date_expr} AS Month,
    {metric_expr}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month
ORDER BY Month ASC"""

    # 0.2 Doanh thu theo từng Team qua các tháng (tất cả các team)
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng"]) or "team" in sql_low
    if is_team and not specific_team and not any(k in q_low for k in ["yummies", "delish", "jucies", "sản phẩm", "product", "quốc gia", "country", "nhân viên", "salesperson"]):
        conds = ["pe.Team != ''"]
        if year_cond:
            conds.append(year_cond)
        where_clause = "WHERE " + " AND ".join(conds)
        if has_both:
            metric_expr = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
            order_col = "TotalRevenue"
        elif has_boxes:
            metric_expr = "SUM(s.Boxes) AS TotalBoxesSold"
            order_col = "TotalBoxesSold"
        else:
            metric_expr = "SUM(s.Amount) AS TotalSales"
            order_col = "TotalSales"
        needs_fix = (
            "with " in sql_low
            or "pe.spid" not in sql_low
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or "group by month, team" not in sql_low
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            return f"""SELECT 
    {date_expr} AS Month,
    pe.Team AS Team,
    {metric_expr}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month, Team
ORDER BY Month ASC, {order_col} DESC"""

    # 1. Doanh thu theo từng quốc gia / thị trường qua các tháng
    is_country = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) or any(k in sql_low for k in ["country", "country_sales", "geo", "geoid"])
    if is_country and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson", "team", "yummies", "delish", "jucies"]):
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
            or "monthlyspread" in sql_low
            or "monthlysales" in sql_low
            or "products" in sql_low
            or "pr.product" in sql_low
            or "country_sales" in sql_low
            or "cs.geoid" in sql_low
            or "s.saledate" in sql_low
            or sql_low.count("geo ") > 1
            or ("year(" in sql_low and "month(" in sql_low)
            or not re.search(r"join\s+geo", sql_low)
            or "g.geo" not in sql_low
            or ("date_format" not in sql_low and not is_sqlite)
            or ("strftime" not in sql_low and is_sqlite)
            or (year_val and f"{year_val}" not in sql_low)
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            year_clause = f"WHERE {year_cond}\n" if year_cond else ""
            return f"""SELECT 
    {date_expr} AS Month,
    g.Geo AS Country,
    {metric_part}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{year_clause}GROUP BY Month, Country
ORDER BY Month ASC, {order_col} DESC"""

    # 2. Doanh thu theo từng sản phẩm qua các tháng
    is_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "loại kẹo", "socola", "chocolate"])
    if is_product and not specific_product and not any(k in q_low for k in ["quốc gia", "country", "nhân viên", "salesperson", "team", "yummies", "delish", "jucies"]):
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
            or (year_val and f"{year_val}" not in sql_low)
            or (has_both and ("boxes" not in sql_low or ("amount" not in sql_low and "totalsales" not in sql_low and "totalrevenue" not in sql_low)))
        )
        if needs_fix:
            year_clause = f"WHERE {year_cond}\n" if year_cond else ""
            return f"""SELECT 
    {date_expr} AS Month,
    pr.Product AS Product,
    {metric_part}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{year_clause}GROUP BY Month, Product
ORDER BY Month ASC, {order_col} DESC"""

    # 3. Doanh thu theo nhân viên / chuyên viên bán hàng qua các tháng
    is_person = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "chuyên viên", "chuyên viên bán hàng", "salesperson", "sales person", "người bán", "thành viên", "sales rep"])
        or bool(re.search(r"\brep\b", q_low))
        or "people" in sql_low
        or "spid" in sql_low
        or "salesperson" in sql_low
    )
    return _sp_auto_fix_chocolates_monthly_sales_query_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

