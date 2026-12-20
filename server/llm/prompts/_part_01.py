from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def get_dialect_hints(dialect: str, lang: str = "vi") -> str:
    """Trả về hướng dẫn cú pháp SQL theo từng hệ quản trị cơ sở dữ liệu và ngôn ngữ."""
    if lang == "en":
        if dialect == "SQLite":
            return "Database engine is SQLite: use strftime('%Y', col)/strftime('%m', col) for year/month, date((SELECT MAX(col) FROM tbl), '-1 year') for relative time. DO NOT use MySQL MONTH()/YEAR()/CURRENT_DATE()."
        elif dialect == "MySQL":
            return "Database engine is MySQL: you can use MONTH()/YEAR()/DATE_FORMAT(), DATE_SUB((SELECT MAX(col) FROM tbl), INTERVAL 1 YEAR) for relative time."
        return ""

    if dialect == "SQLite":
        return "Database đang dùng là SQLite: dùng strftime('%Y', col)/strftime('%m', col) để lấy năm/tháng, date((SELECT MAX(col) FROM tbl), '-1 year') cho thời gian tương đối. KHÔNG dùng MONTH()/YEAR()/CURRENT_DATE() của MySQL."
    elif dialect == "MySQL":
        return "Database đang dùng là MySQL: có thể dùng MONTH()/YEAR()/DATE_FORMAT(), DATE_SUB((SELECT MAX(col) FROM tbl), INTERVAL 1 YEAR) cho thời gian tương đối."
    return ""


def extract_schema_metadata_summary(schema_context: str) -> str:
    """Tự động phân tích và trích xuất bảng, cột thời gian, cột số liệu, cột định danh và khóa ngoại từ Schema bất kỳ."""
    if not schema_context or "Chưa kết nối" in schema_context:
        return ""

    table_lines = re.findall(r"-\s*Bảng\s+`?([a-zA-Z0-9_]+)`?:\s*([^\n]+)", schema_context, re.IGNORECASE)
    if not table_lines:
        return ""

    table_names = [t[0] for t in table_lines]
    date_cols = []
    metric_cols = []
    entity_cols = []

    for tbl, col_str in table_lines:
        cols = [c.strip().split()[0].strip("`,()") for c in col_str.split(",")]
        for c in cols:
            c_low = c.lower()
            full_c = f"`{tbl}`.`{c}`"
            if any(k in c_low for k in ["date", "time", "year", "month", "day", "created_at", "updated_at", "payment_date", "rental_date", "hire_date", "from_date", "saledate", "order_date"]):
                date_cols.append(full_c)
            elif any(k in c_low for k in ["amount", "salary", "price", "cost", "total", "revenue", "sales", "boxes", "rate", "fee", "quantity", "length", "duration", "replacement_cost", "spend", "balance"]):
                metric_cols.append(full_c)
            elif any(k in c_low for k in ["name", "title", "category", "product", "country", "city", "region", "team", "salesperson", "gender", "status", "type", "description"]):
                entity_cols.append(full_c)

    summary_lines = [
        "   - BẢN ĐỒ SCHEMA TỰ ĐỘNG CHO TRUY VẤN (DYNAMIC SCHEMA NAVIGATION):",
        f"     + Danh sách bảng tồn tại trong CSDL: {', '.join(f'`{t}`' for t in table_names)}",
    ]
    if date_cols:
        summary_lines.append(f"     + Cột Ngày tháng / Thời gian phát hiện: {', '.join(date_cols[:8])}")
    if metric_cols:
        summary_lines.append(f"     + Cột Số liệu đo lường / Tiền tệ / Số lượng phát hiện: {', '.join(metric_cols[:10])}")
    if entity_cols:
        summary_lines.append(f"     + Cột Phân loại / Thực thể / Tên gọi phát hiện: {', '.join(entity_cols[:10])}")
    summary_lines.extend([
        "     + QUY TẮC BẮT BUỘC: CHỈ ĐƯỢC PHÉP TRUY VẤN CÁC BẢNG VÀ CỘT NÊU TRÊN.",
        "       TUYỆT ĐỐI CẤM BỊA ĐẶT TÊN BẢNG HAY TÊN CỘT KHÔNG XUẤT HIỆN TRONG SCHEMA!"
    ])
    return "\n".join(summary_lines)


def _extract_crm_and_sales_flags(user_query: str, schema_context: str = "") -> tuple[bool, bool, bool]:
    """Return `(has_crm_schema_and_sales, is_crm_kw, is_sales_kw)` for pure vs cross-domain CRM routing."""
    schema_low = (schema_context or "").lower()
    has_crm_tbl = "crm_tickets" in schema_low
    has_sales_tbl = "sales" in schema_low
    if not has_crm_tbl:
        return False, False, False
    q_low = (user_query or "").lower()
    has_crm_kw = any(
        k in q_low
        for k in [
            "ticket", "crm_tickets", "phiếu hỗ trợ", "kênh hỗ trợ", "channel",
            "firstreply", "fullresolve", "phản hồi đầu tiên", "thời gian phản hồi",
            "thời gian xử lý", "customertype", "customer type", "khách hàng quay lại",
            "returned", "solved", "responded", "createdat",
        ]
    ) or bool(re.search(r"\b(?:bug|setup|features?)\b", q_low) and any(k in q_low for k in ["loại", "type", "hỗ trợ", "cskh", "khách hàng", "crm"]))
    q_no_ticket_sales_type = re.sub(r"(?:loại|type)\s*=?\s*['\"]?sales\b", "", q_low)
    has_sales_kw = any(
        k in q_no_ticket_sales_type
        for k in [
            "doanh thu", "doanh số", "revenue", "sales", "boxes", "hộp", "thùng",
            "sô-cô-la", "chocolate", "cost_per_box", "lợi nhuận",
        ]
    )
    return (has_crm_tbl and has_sales_tbl), has_crm_kw, has_sales_kw


def _is_crm_tickets_query(user_query: str, schema_context: str = "") -> bool:
    """Nhận diện câu hỏi đang truy vấn thuần bảng `crm_tickets` (chăm sóc khách hàng / hỗ trợ ticket)."""
    schema_low = (schema_context or "").lower()
    if "crm_tickets" not in schema_low:
        return False
    _, has_crm_kw, has_sales_kw = _extract_crm_and_sales_flags(user_query, schema_context)
    return has_crm_kw and not has_sales_kw


def _is_cross_crm_sales_query(user_query: str, schema_context: str = "") -> bool:
    """Nhận diện câu hỏi liên bảng kết hợp doanh số (`sales`/`geo`/`people`) và hỗ trợ (`crm_tickets`)."""
    has_both_tbls, has_crm_kw, has_sales_kw = _extract_crm_and_sales_flags(user_query, schema_context)
    return has_both_tbls and has_crm_kw and has_sales_kw


def get_db_specific_rules(schema_context: str, user_query: str = "") -> str:
    """Tự động nhận diện CSDL và sinh quy tắc chi tiết theo từng bảng."""
    schema_low = (schema_context or "").lower()
    if _is_crm_tickets_query(user_query, schema_context):
        return """   - QUY TẮC BẢNG CRM_TICKETS (CHĂM SÓC KHÁCH HÀNG):
     + Truy vấn trực tiếp bảng `crm_tickets` (bí danh `t`), CHỈ sử dụng các cột thực tế xuất hiện trong SCHEMA ở trên:
       `TicketID`, `CustomerID`, `CustomerType` ('Returned', 'New'), `Channel`, `Type`, `Status` ('Solved', 'Responded', 'Open', 'Created'), `CreatedAt`, `FirstReplyMinutes`, `FullResolveHours`, `SPID`, `GeoID`.
     + QUAN TRỌNG VỀ KIỂU DỮ LIỆU THỜI GIAN PHẢN HỒI / XỬ LÝ:
       * `FirstReplyMinutes` ĐÃ LÀ SỐ THỰC (FLOAT) tính bằng PHÚT -> tính trung bình bằng `ROUND(AVG(t.FirstReplyMinutes), 2)`. TUYỆT ĐỐI CẤM dùng `TIMESTAMPDIFF`, `TIMEDIFF`, `DATEDIFF`, `JULIANDAY` trên `FirstReplyMinutes`!
       * `FullResolveHours` ĐÃ LÀ SỐ THỰC (FLOAT) tính bằng GIỜ -> tính trung bình bằng `ROUND(AVG(t.FullResolveHours), 2)`. TUYỆT ĐỐI CẤM dùng `TIMESTAMPDIFF`, `TIMEDIFF`, `DATEDIFF` trên `FullResolveHours`!
     + Tỷ lệ giải quyết xong (`Status = 'Solved'`):
       `ROUND(SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS SolvedRatePct`.
     + CHỈ trả về 1 câu lệnh `SELECT` chuẩn xác (TUYỆT ĐỐI KHÔNG dùng `DECLARE`, KHÔNG truy vấn bảng `products` hay `sales` khi chỉ thống kê ticket)."""

    if _is_cross_crm_sales_query(user_query, schema_context):
        return """   - QUY TẮC LIÊN BẢNG SALES + CRM_TICKETS (QUAN TRỌNG TUYỆT ĐỐI):
     + CSDL hiện tại CHỈ CÓ các bảng: `sales` (`s`), `geo` (`g`), `people` (`pe`), `products` (`pr`), `crm_tickets` (`t`).
     + TUYỆT ĐỐI KHÔNG bịa bảng `bugs` hay `tickets`! Loại ticket ('Bug', 'Sales', 'Features', 'Setup') nằm ở cột `t.Type` và trạng thái ('Solved', 'Open', 'Responded', 'Created') nằm ở cột `t.Status` của bảng `crm_tickets` (`TicketID`, `CustomerID`, `CustomerType`, `Channel`, `Type`, `Status`, `CreatedAt`, `FirstReplyMinutes`, `FullResolveHours`, `SPID`, `GeoID`).
     + QUY TẮC CHỐNG NHÂN BẢN DÒNG DESCARTES (BẮT BUỘC DÙNG 2 CTE RIÊNG):
       * KHÔNG BAO GIỜ JOIN thô `sales s` trực tiếp với `crm_tickets t` trong cùng một `FROM`/`SELECT` theo `GeoID` hay `SPID` vì sẽ làm `SUM(s.Amount)` bị nhân gấp hàng trăm lần!
       * BẮT BUỘC tách thành 2 CTE: `SalesAgg AS (SELECT s.GeoID, SUM(s.Amount) AS TotalSales ... GROUP BY s.GeoID)` và `TicketAgg AS (SELECT t.GeoID, COUNT(DISTINCT t.TicketID) AS BugTickets ... GROUP BY t.GeoID)` (hoặc `SPID`), rồi `JOIN` với `geo g` (hoặc `people pe`).
     + KHI HỎI THEO MỘT NĂM CỤ THỂ (VD: 2023): BẮT BUỘC lọc đúng năm đó trên CẢ `s.SaleDate` trong `SalesAgg` VÀ `t.CreatedAt` trong `TicketAgg`. TUYỆT ĐỐI KHÔNG tự ý đổi sang năm 2021 hoặc chuyển sang bảng `products`!"""

    is_northwind_db = any(k in schema_low for k in ["order_details", "`order_details`", "order details", "`order details`", "orders_status", "inventory_transactions", "purchase_orders"]) or (("products" in schema_low or "`products`" in schema_low) and ("orders" in schema_low or "`orders`" in schema_low) and not any(k in schema_low for k in ["geoid", "spid", "boxes", "`film`", "`rental`"]))
    is_sakila_db = any(k in schema_low for k in ["`film`", "`rental`", "film_id", "rental_id", "`actor`", "actor_id", "film_actor", "film_category", "rental_date"]) and not is_northwind_db
    is_employees_db = ("departments" in schema_low or "dept_emp" in schema_low or "hire_date" in schema_low or "salaries" in schema_low) and not is_sakila_db and not is_northwind_db
    is_chocolates_db = ("people" in schema_low and "products" in schema_low) and not is_sakila_db and not is_northwind_db
    return _sp_get_db_specific_rules_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_get_db_specific_rules_s2(*, is_chocolates_db=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, k=None, schema_context=None, schema_low=None, **_extra):
    if is_employees_db:
        return _sp_sp_get_db_specific_rules_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_chocolates_db:
        return _sp_sp_get_db_specific_rules_s2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_sakila_db:
        return _sp_sp_get_db_specific_rules_s2_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_northwind_db:
        return _sp_sp_get_db_specific_rules_s2_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    else:
        schema_summary = extract_schema_metadata_summary(schema_context)
        if schema_summary:
            return schema_summary
        return """   - QUY TẮC SCHEMA CHUNG:
     + CHỈ ĐƯỢC PHÉP SỬ DỤNG các bảng và cột xuất hiện thực tế trong SCHEMA ở trên.
     + Mỗi bảng được JOIN phải có bí danh phân biệt, không được trùng nhau."""

