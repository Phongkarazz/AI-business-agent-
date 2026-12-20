from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_sales_performance_comparison_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa các câu truy vấn so sánh hiệu quả bán hàng (Sales Performance / Efficiency),
    đảm bảo luôn có các chỉ số hiệu quả chuẩn (AvgOrderValue, RevenuePerBox) thay vì chỉ xuất tổng doanh thu."""
    if not sql or not user_query:
        return sql

    from server.llm.prompts import parse_top_bottom_extremes
    if parse_top_bottom_extremes(user_query)[0]:
        return auto_fix_chocolates_dual_extreme_query(sql, user_query, dialect=dialect)

    q_low = user_query.lower()
    sql_low = sql.lower()

    is_efficiency = any(k in q_low for k in [
        "hiệu quả", "efficiency", "effectiveness", "năng suất", 
        "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình mỗi đơn", 
        "trung bình mỗi hộp", "đơn giá trung bình", "giá trung bình", "bình quân mỗi hộp", "giá bán trung bình",
        "số tiền trung bình", "tiền trung bình", "doanh số trung bình", "doanh thu trung bình", "mức bán trung bình",
        "order value", "per box", "profit per box", "revenue per box", "revenueperbox", "avg price per box", "avgpriceperbox",
        "lợi nhuận", "profit", "margin", "tỉ suất", "tỷ suất", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"
    ]) or (
        any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"])
        and any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "các team", "giữa các team"])
    )
    if not is_efficiency:
        return sql

    # Không can thiệp nếu là câu hỏi so sánh 6 tháng đầu năm / 6 tháng cuối năm, trung bình tháng, chuỗi tháng liên tiếp hoặc mặt bằng chung
    if (
        any(k in q_low for k in ["6 tháng đầu", "6 tháng cuối", "nửa đầu", "nửa cuối", "trung bình tháng", "trung bình mỗi tháng", "bình quân tháng", "liên tiếp", "liên tục", "mặt bằng chung", "tỷ lệ cải thiện"])
        or "halfyearstats" in sql_low
        or "streaksummary" in sql_low
        or "productlaunchaudit" in sql_low
    ):
        return sql

    # Không can thiệp nếu là câu hỏi báo cáo P&L / Lãi Lỗ / Chi phí / Lợi nhuận ròng (để auto_fix_chocolates_pnl_query xử lý)
    has_pnl_keywords = any(k in q_low for k in [
        "lãi", "lỗ", "lãi, lỗ", "lãi lỗ", "kết quả kinh doanh", "profit and loss", "p&l", "pnl", 
        "cost_per_box", "chi phí", "cost", "giá vốn", "cogs", "lợi nhuận ròng", "net profit"
    ]) or (any(k in q_low for k in ["doanh thu", "sales"]) and any(k in q_low for k in ["chi phí", "cost", "giá vốn", "lợi nhuận", "profit"]))
    has_time = any(k in q_low for k in ["tháng", "quý", "month", "quarter", "năm 20", "year", "2021", "2022"])
    if has_pnl_keywords or (has_time and any(k in q_low for k in ["lợi nhuận", "profit"])):
        return sql

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate", "thị trường", "mỹ", "ấn độ", "india", "usa"])
    if not is_chocolates:
        return sql

    # Không can thiệp nếu người dùng yêu cầu phân nhóm rõ ràng theo Size (Kích thước) hoặc Region (Khu vực)
    if (
        any(k in q_low for k in ["kích thước", "cỡ hộp"])
        or bool(re.search(r"\bsize\b", q_low))
        or bool(re.search(r"\bregion\b", q_low))
        or any(k in q_low for k in ["apac", "europe", "americas"])
    ):
        return sql

    # 1. So sánh hiệu quả giữa các thị trường / quốc gia
    if any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "usa", "mỹ", "hoa kỳ", "united states", "nước"]):
        is_sqlite = "sqlite" in (dialect or "").lower()
        calc_avg_box = (
            "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)"
            if is_sqlite
            else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
        )
        is_price_per_box = any(k in q_low for k in [
            "đơn giá", "đơn giá trung bình", "giá trung bình", "mỗi hộp", "bình quân mỗi hộp", 
            "trung bình mỗi hộp", "giá bán trung bình", "per box", "revenue per box", "revenueperbox", "avg price per box", "avgpriceperbox", "giá mỗi hộp"
        ]) and not any(k in q_low for k in ["đơn hàng trung bình", "giá trị đơn hàng", "order value", "mỗi đơn", "aov"])

        specific_geos = []
        if re.search(r'\b(usa|mỹ|hoa kỳ|united states)\b', q_low):
            specific_geos.append("'USA'")
        if re.search(r'\b(india|ấn độ|an do)\b', q_low):
            specific_geos.append("'India'")
        if re.search(r'\b(uk|nước anh|vương quốc anh|united kingdom)\b', q_low):
            specific_geos.append("'UK'")
        if re.search(r'\b(canada)\b', q_low):
            specific_geos.append("'Canada'")
        if re.search(r'\b(australia|úc)\b', q_low):
            specific_geos.append("'Australia'")
        if re.search(r'\b(new zealand)\b', q_low):
            specific_geos.append("'New Zealand'")

        where_clause = f"WHERE g.Geo IN ({', '.join(specific_geos)})\n" if specific_geos else ""

        if is_price_per_box:
            is_lowest = any(k in q_low for k in ["thấp nhất", "nhỏ nhất", "kém nhất", "lowest", "bottom", "least", "tệ nhất"])
            sort_dir = "ASC" if is_lowest else "DESC"

            top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
            if top_m:
                req_limit = f"\nLIMIT {int(top_m.group(1))}"
            elif any(k in q_low for k in ["nào", "gì", "cao nhất", "thấp nhất", "best", "worst"]) and not any(k in q_low for k in ["các quốc gia", "các nước", "các thị trường", "từng nước", "từng quốc gia", "từng thị trường", "mỗi nước", "mỗi quốc gia", "mỗi thị trường", "so sánh", "tất cả", "danh sách"]):
                req_limit = "\nLIMIT 1"
            elif any(k in q_low for k in ["tất cả", "từng", "các", "so sánh"]):
                req_limit = ""
            else:
                req_limit = "\nLIMIT 10"

            needs_fix = (
                "avgpriceperbox" not in sql_low
                or "with " in sql_low
                or "order by avgordervalue" in sql_low
                or (specific_geos and not any(g.lower().replace("'", "") in sql_low for g in specific_geos))
                or (("limit 1" in req_limit.lower()) and "limit 1" not in sql_low)
                or ("revenueperbox" in sql_low and "order by" not in sql_low)
            )
            if needs_fix:
                return f"""SELECT 
    g.Geo AS Market,
    {calc_avg_box} AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY g.Geo
ORDER BY AvgPricePerBox {sort_dir}{req_limit}"""
        else:
            needs_fix = (
                "avg(" not in sql_low
                or "avgordervalue" not in sql_low
                or "with " in sql_low
                or (specific_geos and not any(g.lower().replace("'", "") in sql_low for g in specific_geos))
            )
            if needs_fix:
                return f"""SELECT 
    g.Geo AS Market,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS RevenuePerBox,
    ROUND(AVG(s.Boxes), 2) AS AvgBoxesPerOrder,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY g.Geo
ORDER BY AvgOrderValue DESC"""

    # 2. Giá trị đơn hàng trung bình / hiệu quả theo Team
    elif any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng"]):
        is_sqlite = "sqlite" in (dialect or "").lower()
        calc_avg_box = (
            "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)"
            if is_sqlite
            else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
        )
        is_price_per_box = any(k in q_low for k in [
            "đơn giá", "đơn giá trung bình", "giá trung bình", "mỗi hộp", "bình quân mỗi hộp", 
            "trung bình mỗi hộp", "giá bán trung bình", "per box", "revenue per box", "revenueperbox", "avg price per box", "avgpriceperbox", "giá mỗi hộp"
        ]) and not any(k in q_low for k in ["đơn hàng trung bình", "giá trị đơn hàng", "order value", "mỗi đơn", "aov"])

        if is_price_per_box:
            is_lowest = any(k in q_low for k in ["thấp nhất", "nhỏ nhất", "kém nhất", "lowest", "bottom", "least", "tệ nhất"])
            sort_dir = "ASC" if is_lowest else "DESC"
            top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
            if top_m:
                req_limit = f"\nLIMIT {int(top_m.group(1))}"
            elif any(k in q_low for k in ["nào", "gì", "cao nhất", "thấp nhất", "best", "worst"]) and not any(k in q_low for k in ["các đội", "các team", "từng đội", "từng team", "mỗi đội", "mỗi team", "so sánh", "tất cả", "danh sách"]):
                req_limit = "\nLIMIT 1"
            elif any(k in q_low for k in ["tất cả", "từng", "các", "so sánh"]):
                req_limit = ""
            else:
                req_limit = "\nLIMIT 10"

            needs_fix = (
                "avgpriceperbox" not in sql_low
                or "with " in sql_low
                or "order by avgordervalue" in sql_low
                or (("limit 1" in req_limit.lower()) and "limit 1" not in sql_low)
            )
            if needs_fix:
                return f"""SELECT 
    pe.Team AS Team,
    {calc_avg_box} AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY AvgPricePerBox {sort_dir}{req_limit}"""
        else:
            needs_fix = "avg(" not in sql_low or "avgordervalue" not in sql_low or "with " in sql_low
            if needs_fix:
                return f"""SELECT 
    pe.Team AS Team,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS RevenuePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY AvgOrderValue DESC"""

    # 3. Lợi nhuận trung bình trên mỗi hộp / Tỷ suất lợi nhuận (Profit per box / Profit Margin)
    elif any(k in q_low for k in [
        "profit per box", "lợi nhuận trên mỗi hộp", "lợi nhuận mỗi hộp", 
        "lợi nhuận trung bình trên mỗi hộp", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận",
        "tỷ suất", "tỉ suất", "margin", "profit", "lợi nhuận"
    ]):
        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        req_limit = int(top_m.group(1)) if top_m else (25 if any(k in q_low for k in ["từng", "tất cả", "all", "các"]) else 10)
        is_margin_focus = any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin", "%", "phần trăm"])
        order_col = "ProfitMargin" if is_margin_focus else "ProfitPerBox"
        needs_fix = (
            "cost_per_box" not in sql_low 
            or (is_margin_focus and "profitmargin" not in sql_low)
            or (not is_margin_focus and "profitperbox" not in sql_low)
            or (is_margin_focus and "order by profitmargin" not in sql_low)
            or (not is_margin_focus and "order by profitperbox" not in sql_low)
            or "with " in sql_low
            or "order by cost_per_box" in sql_low.replace(" ", "")
            or "orderbypr.cost_per_box" in sql_low.replace(" ", "")
            or "orderbycost_per_box" in sql_low.replace(" ", "")
        )
        if needs_fix:
            return f"""SELECT 
    pr.Product AS Product,
    pr.Category AS Category,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS ProfitMargin,
    ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) / SUM(s.Boxes), 2) AS ProfitPerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Product, pr.Category
ORDER BY {order_col} DESC
LIMIT {req_limit}"""

    # 4. So sánh hiệu quả / Doanh thu, số hộp và đơn giá trung bình giữa các danh mục sản phẩm (Category)
    elif any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "nhóm hàng"]):
        needs_fix = (
            "pr.category" not in sql_low
            or "avg" not in sql_low
            or "boxes" not in sql_low
            or "amount" not in sql_low
            or "with " in sql_low
        )
        if needs_fix:
            calc_avg = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if "sqlite" in (dialect or "").lower() else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
            return f"""SELECT 
    pr.Category AS Category,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    {calc_avg} AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Category
ORDER BY TotalRevenue DESC"""

    # 5. So sánh hiệu quả / Doanh thu, số hộp và đơn giá trung bình theo từng Sản phẩm (Product)
    elif any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"]) and not any(k in q_low for k in ["category", "danh mục", "nhóm"]):
        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        req_limit = int(top_m.group(1)) if top_m else (25 if any(k in q_low for k in ["từng", "tất cả", "all", "các"]) else 10)
        needs_fix = (
            "pr.product" not in sql_low
            or "avg" not in sql_low
            or "boxes" not in sql_low
            or "amount" not in sql_low
            or "with " in sql_low
        )
        if needs_fix:
            calc_avg = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if "sqlite" in (dialect or "").lower() else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
            return f"""SELECT 
    pr.Product AS Product,
    pr.Category AS Category,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    {calc_avg} AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Product, pr.Category
ORDER BY TotalRevenue DESC
LIMIT {req_limit}"""

    # 6. Hiệu quả bán hàng theo Nhân viên (Salesperson: Đơn giá trung bình / AvgPricePerBox hoặc Giá trị đơn hàng trung bình)
    elif any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai bán", "ai là", "ai có", "thành viên", "sales rep"]) or bool(re.search(r"\brep\b", q_low)):
        is_sqlite = "sqlite" in (dialect or "").lower()
        calc_avg_box = (
            "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)"
            if is_sqlite
            else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
        )

        # Trích xuất năm nếu có (VD: 2021, 2022)
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_m.group(1) if yr_m else None
        where_yr = (f"\nWHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"\nWHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""

        # Trích xuất điều kiện ngưỡng (HAVING filter)
        having_clause = ""
        thresh_val = None
        thresh_metric = "SUM(s.Amount)"
        thresh_op = ">"

        # 1. Kiểm tra ngưỡng doanh số / tiền / USD
        m_thresh_amt = re.search(r'(?:doanh số|doanh thu|tiền|amount|sales)\s*(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(?:\$|usd\s*)?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)', q_low)
        if not m_thresh_amt:
            m_thresh_amt = re.search(r'(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(?:\$|usd\s*)?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)\s*(?:usd|\$|đô|vnd|đồng)', q_low)

        if m_thresh_amt:
            raw_val = m_thresh_amt.group(1).replace(',', '').replace('.', '')
            thresh_val = float(raw_val)
            thresh_metric = "SUM(s.Amount)"
            if any(k in q_low for k in ["ít nhất", "tối thiểu", ">=", "at least"]):
                thresh_op = ">="
            elif any(k in q_low for k in ["dưới", "nhỏ hơn", "thấp hơn", "<", "less than"]):
                thresh_op = "<"
            elif any(k in q_low for k in ["tối đa", "<="]):
                thresh_op = "<="
            else:
                thresh_op = ">"
            having_clause = f"\nHAVING {thresh_metric} {thresh_op} {int(thresh_val) if thresh_val.is_integer() else thresh_val}"
        else:
            # 2. Kiểm tra ngưỡng sản lượng / số hộp
            m_thresh_box = re.search(r'(?:sản lượng|số hộp|boxes)?\s*(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)\s*(?:hộp|hop|thùng|thung|boxes)', q_low)
            if m_thresh_box:
                raw_val = m_thresh_box.group(1).replace(',', '').replace('.', '')
                thresh_val = float(raw_val)
                thresh_metric = "SUM(s.Boxes)"
                if any(k in q_low for k in ["ít nhất", "tối thiểu", ">=", "at least"]):
                    thresh_op = ">="
                elif any(k in q_low for k in ["dưới", "nhỏ hơn", "thấp hơn", "<"]):
                    thresh_op = "<"
                else:
                    thresh_op = ">"
                having_clause = f"\nHAVING {thresh_metric} {thresh_op} {int(thresh_val) if thresh_val.is_integer() else thresh_val}"

        # Xác định chiều sắp xếp (DESC / ASC) và LIMIT
        is_lowest = any(k in q_low for k in ["thấp nhất", "kém nhất", "nhỏ nhất", "lowest", "bottom", "least", "tệ nhất"])
        sort_dir = "ASC" if is_lowest else "DESC"

        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        if top_m:
            req_limit = f"\nLIMIT {int(top_m.group(1))}"
        elif any(k in q_low for k in ["nào", "ai", "cao nhất", "thấp nhất", "best", "worst"]):
            req_limit = "\nLIMIT 1"
        elif any(k in q_low for k in ["tất cả", "từng", "các"]):
            req_limit = ""
        else:
            req_limit = "\nLIMIT 10"

        needs_fix = (
            "avgpriceperbox" not in sql_low
            or ("with " in sql_low)
            or ("having sum(s.boxes) > 500000" in sql_low)
            or (thresh_val is not None and "having" not in sql_low)
            or (thresh_metric == "SUM(s.Amount)" and "having sum(s.boxes)" in sql_low)
            or (any(k in q_low for k in ["nào", "ai", "cao nhất"]) and "limit 1" not in sql_low)
        )
        if needs_fix:
            return f"""SELECT 
    pe.Salesperson AS Salesperson,
    {calc_avg_box} AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID{where_yr}
GROUP BY pe.Salesperson{having_clause}
ORDER BY AvgPricePerBox {sort_dir}{req_limit}"""

    return sql

