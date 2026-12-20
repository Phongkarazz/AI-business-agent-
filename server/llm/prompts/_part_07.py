from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _build_cross_crm_sales_hint(
    q_low: str,
    is_sqlite: bool,
    req_limit: int,
    has_explicit_limit: bool,
) -> str:
    """Build a Cartesian-safe 2-CTE targeted SQL hint for cross-domain sales + crm_tickets queries."""
    req_years = list(dict.fromkeys(re.findall(r"\b(20\d{2})\b", q_low)))
    s_yr_where = ""
    t_yr_conds: list[str] = []
    if len(req_years) == 1:
        yr = req_years[0]
        s_yr_expr = f"strftime('%Y', s.SaleDate) = '{yr}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr}"
        t_yr_expr = f"strftime('%Y', t.CreatedAt) = '{yr}'" if is_sqlite else f"YEAR(t.CreatedAt) = {yr}"
        s_yr_where = f"\n    WHERE {s_yr_expr}"
        t_yr_conds.append(t_yr_expr)
    elif len(req_years) >= 2:
        y1, y2 = min(req_years), max(req_years)
        s_yr_expr = (
            f"strftime('%Y', s.SaleDate) BETWEEN '{y1}' AND '{y2}'"
            if is_sqlite else f"YEAR(s.SaleDate) BETWEEN {y1} AND {y2}"
        )
        t_yr_expr = (
            f"strftime('%Y', t.CreatedAt) BETWEEN '{y1}' AND '{y2}'"
            if is_sqlite else f"YEAR(t.CreatedAt) BETWEEN {y1} AND {y2}"
        )
        s_yr_where = f"\n    WHERE {s_yr_expr}"
        t_yr_conds.append(t_yr_expr)

    matched_types = []
    if re.search(r"\bbug\b", q_low):
        matched_types.append("Bug")
    if re.search(r"\bsetup\b", q_low):
        matched_types.append("Setup")
    if re.search(r"\bfeatures?\b", q_low):
        matched_types.append("Features")
    if re.search(r"(?:loại|type)\s*=?\s*['\"]?sales\b", q_low):
        matched_types.append("Sales")

    ticket_alias = "TotalTickets"
    if len(matched_types) == 1:
        t_type = matched_types[0]
        t_yr_conds.append(f"t.Type = '{t_type}'")
        ticket_alias = f"{t_type}Tickets"

    if any(k in q_low for k in ["đã giải quyết", "giải quyết xong"]) or re.search(r"\bsolved\b", q_low):
        if "tỷ lệ" not in q_low and "rate" not in q_low:
            t_yr_conds.append("t.Status = 'Solved'")

    t_where = ("\n    WHERE " + " AND ".join(t_yr_conds)) if t_yr_conds else ""

    asks_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"])
    asks_sales = any(k in q_low for k in ["doanh thu", "doanh số", "revenue", "sales"]) or not asks_boxes
    limit_clause = f"\nLIMIT {req_limit}" if (has_explicit_limit or req_limit == 1) else ""

    if any(k in q_low for k in ["customerid", "mã khách hàng", "từng gửi ticket"]):
        dim_key = "CustomerID"
        sales_cols = ["SUM(s.Amount) AS TotalRevenue", "COUNT(*) AS NumTransactions"]
        if asks_boxes:
            sales_cols.append("SUM(s.Boxes) AS TotalBoxes")
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP LIÊN BẢNG (`sales` + `crm_tickets` theo `{dim_key}`):
WITH SalesAgg AS (
    SELECT s.CustomerID, {', '.join(sales_cols)}
    FROM sales s{s_yr_where}
    GROUP BY s.CustomerID
),
TicketAgg AS (
    SELECT t.CustomerID, COUNT(DISTINCT t.TicketID) AS {ticket_alias}
    FROM crm_tickets t{t_where}
    GROUP BY t.CustomerID
)
SELECT
    sa.CustomerID,
    sa.TotalRevenue,
    sa.NumTransactions,
    COALESCE(ta.{ticket_alias}, 0) AS {ticket_alias}
FROM SalesAgg sa
LEFT JOIN TicketAgg ta ON sa.CustomerID = ta.CustomerID
ORDER BY sa.TotalRevenue DESC{limit_clause or chr(10) + 'LIMIT 10'};
"""

    use_people = any(k in q_low for k in ["nhân viên", "salesperson", "team", "đội ngũ"]) and not any(
        k in q_low for k in ["quốc gia", "geo", "country", "thị trường"]
    )
    if use_people:
        is_team = any(k in q_low for k in ["team", "đội ngũ"]) and not any(k in q_low for k in ["nhân viên", "salesperson"])
        group_expr = "pe.Team" if is_team else "pe.SPID, pe.Salesperson, pe.Team"
        select_dim = "pe.Team AS Team" if is_team else "pe.Salesperson AS Salesperson, pe.Team AS Team"
        team_where = " WHERE pe.Team != '' AND pe.Team IS NOT NULL" if is_team else ""
        sales_metric = "SUM(s.Boxes) AS TotalBoxes" if (asks_boxes and not asks_sales) else "SUM(s.Amount) AS TotalSales"
        order_col = ticket_alias if ("nhiều ticket" in q_low or "nhiều bug" in q_low) else ("TotalBoxes" if (asks_boxes and not asks_sales) else "TotalSales")
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP LIÊN BẢNG (`sales` + `people` + `crm_tickets` qua 2 CTE):
WITH SalesAgg AS (
    SELECT pe.SPID, {sales_metric}
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID{s_yr_where}
    GROUP BY pe.SPID
),
TicketAgg AS (
    SELECT t.SPID, COUNT(DISTINCT t.TicketID) AS {ticket_alias}
    FROM crm_tickets t{t_where}
    GROUP BY t.SPID
)
SELECT
    {select_dim},
    SUM(COALESCE(sa.{'TotalBoxes' if (asks_boxes and not asks_sales) else 'TotalSales'}, 0)) AS {'TotalBoxes' if (asks_boxes and not asks_sales) else 'TotalSales'},
    SUM(COALESCE(ta.{ticket_alias}, 0)) AS {ticket_alias}
FROM people pe
JOIN SalesAgg sa ON pe.SPID = sa.SPID
LEFT JOIN TicketAgg ta ON pe.SPID = ta.SPID{team_where}
GROUP BY {group_expr}
ORDER BY {order_col} DESC{limit_clause};
(CẢNH BÁO: Bắt buộc tách 2 CTE `SalesAgg` và `TicketAgg` rồi mới JOIN `people`, KHÔNG JOIN thẳng `sales` với `crm_tickets`!)
"""

    is_region = any(k in q_low for k in ["khu vực", "region"]) and not any(k in q_low for k in ["quốc gia", "geo", "country"])
    geo_col = "g.Region AS Region" if is_region else "g.Geo AS Country"
    geo_grp = "g.Region" if is_region else "g.GeoID, g.Geo"
    sales_metric = "SUM(s.Boxes) AS TotalBoxes" if (asks_boxes and not asks_sales) else "SUM(s.Amount) AS TotalSales"
    sales_out_col = "TotalBoxes" if (asks_boxes and not asks_sales) else "TotalSales"
    order_col = ticket_alias if ("nhiều ticket" in q_low or "nhiều bug" in q_low) else sales_out_col
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP LIÊN BẢNG (`sales` + `geo` + `crm_tickets` qua 2 CTE):
WITH SalesAgg AS (
    SELECT s.GeoID, {sales_metric}
    FROM sales s{s_yr_where}
    GROUP BY s.GeoID
),
TicketAgg AS (
    SELECT t.GeoID, COUNT(DISTINCT t.TicketID) AS {ticket_alias}
    FROM crm_tickets t{t_where}
    GROUP BY t.GeoID
)
SELECT
    {geo_col},
    SUM(COALESCE(sa.{sales_out_col}, 0)) AS {sales_out_col},
    SUM(COALESCE(ta.{ticket_alias}, 0)) AS {ticket_alias}
FROM geo g
JOIN SalesAgg sa ON g.GeoID = sa.GeoID
LEFT JOIN TicketAgg ta ON g.GeoID = ta.GeoID
GROUP BY {geo_grp}
ORDER BY {order_col} DESC{limit_clause};
(CẢNH BÁO BẮT BUỘC:
1. Bảng ticket là `crm_tickets` (`t.Type = 'Bug'`...), KHÔNG có bảng `bugs` và KHÔNG truy vấn `products`!
2. Bắt buộc tách `SalesAgg` (từ `sales`) và `TicketAgg` (từ `crm_tickets`) trong 2 CTE riêng trước khi JOIN `geo`, KHÔNG JOIN thẳng `sales` với `crm_tickets`!)
"""


def _compute_targeted_hint_raw(user_query: str, schema_context: str = "", dialect: str = "") -> str:
    """Tự động sinh chỉ dẫn chuyên biệt (Targeted Hint) cho câu hỏi cụ thể, áp dụng cho cả prompt gốc và prompt sửa lỗi."""
    q_low = (user_query or "").lower()
    schema_low = (schema_context or "").lower()
    is_sqlite = "sqlite" in (dialect or "").lower() or "sqlite" in schema_low
    date_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"

    # Trích xuất số lượng N linh hoạt từ câu hỏi (VD: Top 10, top 5, 10 nhân viên, danh sách 10...)
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    # Nhận diện câu hỏi cực trị số ít (Singular Top 1 / Quán quân):
    is_asking_single_entity = any(k in q_low for k in [
        "ai là", "ai bán", "ai có", "người nào", "nhân viên nào", "sản phẩm nào", 
        "mặt hàng nào", "quốc gia nào", "nước nào", "khách hàng nào", "đội nào", 
        "team nào", "tháng nào", "năm nào", "quý nào", "đâu là", "ai đứng đầu",
        "ai dẫn đầu", "ai đạt", "nhân viên xuất sắc nhất", "sản phẩm bán chạy nhất", "quán quân"
    ]) or bool(re.search(
        r"\b(?:quốc gia|nước|thị trường|sản phẩm|nhân viên|người|đội ngũ|đội|team|khách hàng)(?:\s*\([^)]+\))?\s+nào\b",
        q_low,
    ))
    has_superlative = any(k in q_low for k in [
        "nhất", "xuất sắc nhất", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất",
        "bán chạy nhất", "lớn nhất", "nhỏ nhất", "đỉnh nhất", "giỏi nhất",
        "dẫn đầu", "quán quân", "vô địch", "top 1"
    ])
    is_multi_req = any(k in q_low for k in ["từng", "mỗi", "các", "tất cả", "danh sách", "top ", "và thấp nhất", "và ít nhất"])
    if top_m:
        req_limit = int(top_m.group(1))
    elif (is_asking_single_entity and has_superlative) and not is_multi_req:
        req_limit = 1
    elif any(k in q_low for k in ["nhân viên xuất sắc nhất", "người xuất sắc nhất", "sản phẩm bán chạy nhất", "quán quân doanh số", "best seller", "top 1"]) and not is_multi_req:
        req_limit = 1
    else:
        req_limit = 10

    # 0. Phân biệt ngữ cảnh CSDL (Northwind vs Sakila vs Employees vs Awesome Chocolates)
    is_northwind_db = any(k in schema_low for k in ["order_details", "`order_details`", "order details", "`order details`", "orders_status", "inventory_transactions", "purchase_orders"]) or (("products" in schema_low or "`products`" in schema_low) and ("orders" in schema_low or "`orders`" in schema_low) and not any(k in schema_low for k in ["geoid", "spid", "boxes", "`film`", "`rental`"]))
    is_sakila_db = any(k in schema_low for k in ["`film`", "`rental`", "film_id", "rental_id", "`actor`", "actor_id", "film_actor", "film_category", "rental_date"]) and not is_northwind_db
    is_employees_db = (
        ("dept_emp" in schema_low or "dept_manager" in schema_low or "titles" in schema_low or "salaries" in schema_low or "hire_date" in schema_low)
        and not any(k in schema_low for k in ["geoid", "spid", "boxes", "`sales`", "bảng sales", "bảng `sales`", "order_details"])
        and not is_sakila_db
        and not is_northwind_db
    )
    is_choco_context = (
        (any(k in schema_low for k in ["geo", "products", "spid", "geoid", "boxes"])
         or ("`sales`" in schema_low or "bảng sales" in schema_low or "table sales" in schema_low))
        and not is_employees_db
        and not is_sakila_db
        and not is_northwind_db
    )

    if _is_crm_tickets_query(user_query, schema_context):
        has_first_reply = any(k in q_low for k in ["firstreply", "phản hồi đầu tiên", "thời gian phản hồi"])
        has_resolve = any(k in q_low for k in ["fullresolve", "thời gian xử lý", "solved", "giải quyết"])
        metric_notes = []
        if has_first_reply:
            metric_notes.append("- `FirstReplyMinutes` là số thực (FLOAT phút): tính bằng `ROUND(AVG(t.FirstReplyMinutes), 2) AS AvgFirstReplyMinutes` (TUYỆT ĐỐI KHÔNG dùng TIMESTAMPDIFF/TIMEDIFF/JULIANDAY).")
        if has_resolve:
            metric_notes.append("- `FullResolveHours` là số thực (FLOAT giờ): tính bằng `ROUND(AVG(t.FullResolveHours), 2) AS AvgFullResolveHours`.")
            metric_notes.append("- Tỷ lệ giải quyết xong (`Solved`): `ROUND(SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS SolvedRatePct`.")
        if not metric_notes:
            metric_notes.append("- Đếm số lượng ticket bằng `COUNT(*) AS TicketCount`, trung bình thời gian dùng `AVG(t.FirstReplyMinutes)` / `AVG(t.FullResolveHours)`.")
        metrics_guide = "\n".join(metric_notes)
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO BẢNG `crm_tickets` (CHĂM SÓC KHÁCH HÀNG):
- Truy vấn trực tiếp bảng `crm_tickets t`, KHÔNG thay bằng `people`/`sales`/`products` và KHÔNG dùng `DECLARE`.
- Chỉ dùng các cột tồn tại trong SCHEMA `crm_tickets` (`TicketID`, `CustomerID`, `CustomerType`, `Channel`, `Type`, `Status`, `CreatedAt`, `FirstReplyMinutes`, `FullResolveHours`, `SPID`, `GeoID`).
{metrics_guide}
"""

    if _is_cross_crm_sales_query(user_query, schema_context):
        return _build_cross_crm_sales_hint(
            q_low=q_low,
            is_sqlite=is_sqlite,
            req_limit=req_limit,
            has_explicit_limit=bool(top_m),
        )
    return _sp_compute_targeted_hint_raw_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

