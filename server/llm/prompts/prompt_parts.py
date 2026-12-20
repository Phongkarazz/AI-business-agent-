from __future__ import annotations

"""Compact, cache-friendly prompt builders separating static system context from query context."""

from typing import Any, Dict, List, Optional

from server.llm.few_shot_selector import format_few_shots_for_prompt, select_dynamic_few_shots
from server.llm.history import format_history_block
from server.llm.query_state import extract_query_state, rewrite_followup_query
from server.llm.prompts._part_01 import (
    _is_crm_tickets_query,
    _is_cross_crm_sales_query,
    extract_schema_metadata_summary,
    get_db_specific_rules,
    get_dialect_hints,
)
from server.llm.prompts._part_31 import get_targeted_hint

_CHOCOLATES_COMPACT_RULES = """   - CSDL AWESOME CHOCOLATES (bí danh cố định):
     + `products pr` (PID, Product, Category, Size, Cost_per_box), `people pe` (SPID, Salesperson, Team, Location), `geo g` (GeoID, Geo, Region), `sales s` (SPID, PID, GeoID, SaleDate, Amount, Boxes, Customers), `crm_tickets t` (nếu có: TicketID, CustomerID, CustomerType, Channel, Type, Status, CreatedAt, FirstReplyMinutes FLOAT phút, FullResolveHours FLOAT giờ, SPID, GeoID).
     + Doanh thu TB/hộp: `ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox` (không dùng `AVG(s.Amount)`).
     + Nhân viên chưa phân đội/team: `pe.Team = '' OR pe.Team IS NULL` (`COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại')`).
     + Đếm headcount nhân viên theo Team/Location: truy vấn thẳng `people pe` bằng `COUNT(DISTINCT pe.SPID)` (không JOIN `sales`). Nếu hỏi cả headcount lẫn doanh thu: JOIN `people pe` với `sales s`, lọc `pe.Team != '' AND pe.Team IS NOT NULL`.
     + `crm_tickets`: `FirstReplyMinutes` và `FullResolveHours` đã là FLOAT -> dùng `AVG(...)` trực tiếp, cấm `TIMESTAMPDIFF`/`DATEDIFF`/`JULIANDAY`."""

_EMPLOYEES_COMPACT_RULES = """   - CSDL EMPLOYEES (bí danh cố định):
     + `employees e` (emp_no, first_name, last_name, gender, hire_date), `dept_emp de` (emp_no, dept_no, from_date, to_date), `departments d` (dept_no, dept_name), `salaries s` (emp_no, salary, from_date, to_date), `titles ti` (emp_no, title, from_date, to_date), `dept_manager dm` (emp_no, dept_no, from_date, to_date).
     + `employees` KHÔNG có cột `dept_no` -> BẮT BUỘC JOIN qua `dept_emp de`.
     + Bản ghi hiện tại dùng `to_date = '9999-01-01'`. Lịch sử lương có nhiều dòng/người -> lọc `s.to_date = '9999-01-01'` hoặc `MAX(s.salary)` kèm `GROUP BY`."""

_SAKILA_COMPACT_RULES = """   - CSDL SAKILA (bí danh cố định):
     + `film f` (film_id, title, rental_rate, length, rating), `inventory i` (inventory_id, film_id, store_id), `rental r` (rental_id, rental_date, inventory_id, customer_id), `payment p` (payment_id, customer_id, rental_id, amount, payment_date), `customer c` (customer_id, store_id, first_name, last_name, active), `category cat` (category_id, name), `film_category fc` (film_id, category_id).
     + Doanh thu phim/thể loại: JOIN `payment p -> rental r -> inventory i -> film f (-> film_category fc -> category cat)`."""

_NORTHWIND_COMPACT_RULES = """   - CSDL NORTHWIND (bí danh cố định):
     + `orders o` (order_id, customer_id, employee_id, order_date, shipped_date), `order_details od` (order_id, product_id, unit_price, quantity, discount), `products p` (product_id, product_name, category_id, unit_price), `customers c` (customer_id, company_name, country), `employees e` (employee_id, first_name, last_name), `categories cat` (category_id, category_name).
     + Doanh thu ròng dòng hàng: `SUM(od.unit_price * od.quantity * (1 - COALESCE(od.discount, 0)))`."""

_GENERIC_COMPACT_RULES = """   - QUY TẮC SCHEMA CHUNG:
     + CHỈ sử dụng bảng và cột thực tế có trong SCHEMA ở trên.
     + Mỗi bảng JOIN phải có bí danh phân biệt, không trùng lặp."""


def get_compact_db_rules(schema_context: str, user_query: str = "") -> str:
    """Return concise DB-fingerprinted rules (~500-1,200 chars) instead of the legacy 13.3 KB rulebook."""
    if user_query and (
        _is_crm_tickets_query(user_query, schema_context)
        or _is_cross_crm_sales_query(user_query, schema_context)
    ):
        return get_db_specific_rules(schema_context, user_query=user_query)

    schema_low = (schema_context or "").lower()
    is_northwind_db = any(
        k in schema_low
        for k in (
            "order_details",
            "`order_details`",
            "order details",
            "`order details`",
            "orders_status",
            "inventory_transactions",
            "purchase_orders",
        )
    ) or (
        ("products" in schema_low or "`products`" in schema_low)
        and ("orders" in schema_low or "`orders`" in schema_low)
        and not any(k in schema_low for k in ("geoid", "spid", "boxes", "`film`", "`rental`"))
    )
    is_sakila_db = any(
        k in schema_low
        for k in ("`film`", "`rental`", "film_id", "rental_id", "`actor`", "actor_id", "film_actor", "film_category", "rental_date")
    ) and not is_northwind_db
    is_employees_db = (
        ("departments" in schema_low or "dept_emp" in schema_low or "hire_date" in schema_low or "salaries" in schema_low)
        and not is_sakila_db
        and not is_northwind_db
    )
    is_chocolates_db = ("people" in schema_low and "products" in schema_low) and not is_sakila_db and not is_northwind_db

    if is_employees_db:
        return _EMPLOYEES_COMPACT_RULES
    if is_chocolates_db:
        return _CHOCOLATES_COMPACT_RULES
    if is_sakila_db:
        return _SAKILA_COMPACT_RULES
    if is_northwind_db:
        return _NORTHWIND_COMPACT_RULES

    schema_summary = extract_schema_metadata_summary(schema_context)
    return schema_summary if schema_summary else _GENERIC_COMPACT_RULES


def _build_system_prompt(
    schema_context: str,
    dialect: str,
    lang: str,
    compact: bool,
) -> str:
    dialect_hint = get_dialect_hints(dialect, lang=lang)
    static_rules = (
        get_compact_db_rules(schema_context, user_query="")
        if compact
        else get_db_specific_rules(schema_context, user_query="")
    )

    if lang == "en":
        return f"""You are a world-class SQL engineer.
=== ACTUAL DATABASE SCHEMA ===
{schema_context}
==============================

Dialect Notice: {dialect_hint}

CORE RULES (MANDATORY):
1. PURE SCHEMA GROUNDING:
   - ONLY use tables, views, and columns present in the SCHEMA above. Never invent tables/columns from other domains.
   - If the requested metric, dimension, or attribute does NOT exist in the schema, do NOT fabricate SQL or drop the constraint. Return strictly one line:
     `UNANSWERABLE: <concise reason naming the missing column/data>`
   - IMPORTANT: NEVER return `UNANSWERABLE:` if the metric can be computed from existing tables/columns (e.g., headcount via `COUNT(DISTINCT people.SPID)`, revenue via `SUM(sales.Amount)` or `SUM(don_hang.tong_tien)`, monthly anomalies via `GROUP BY` month + `SUM`, or joining a dimension table such as `san_pham` for product names).
   - When filtering status/category columns (`trang_thai`, `Status`, `Team`, etc.), use ONLY exact values present in the SCHEMA or omit unnecessary filters.
{static_rules}
2. HISTORICAL DATES: Anchor relative dates to `(SELECT MAX(date_col) FROM table_name)` — never `CURRENT_DATE()`/`NOW()`.
3. ACCURACY & STRUCTURE:
   - Keep all comparison filters (WHERE/HAVING) and use CTEs (`WITH ... AS`) for multi-step/average comparisons.
   - Never put aggregate functions (`MAX`/`AVG`/`SUM`) directly inside `WHERE`.
   - Top-N / rankings: `GROUP BY` entity so each appears once, `ORDER BY ... DESC LIMIT N` (default 10 if unspecified).
   - Time trends (by month/quarter/date): `ORDER BY ... ASC` and NEVER apply `LIMIT 10`.
   - Share/percentage queries: include `ROUND(val * 100.0 / NULLIF(total, 0), 2) AS Percentage`.
   - Entity threshold/above-average queries: always SELECT both the entity column and the computed metric.
4. CLEAN OUTPUT: Return ONLY one raw executable SQL statement (`SELECT` or `WITH`), OR one `UNANSWERABLE: ...` line. No markdown fences, no comments, no extra prose."""

    return f"""Bạn là chuyên gia SQL hàng đầu.
=== SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ ===
{schema_context}
====================================

Lưu ý Dialect: {dialect_hint}

QUY TẮC BẮT BUỘC:
1. TUÂN THỦ SCHEMA TUYỆT ĐỐI (PURE SCHEMA GROUNDING):
   - CHỈ dùng bảng, view và cột có thật trong SCHEMA ở trên. Cấm bịa bảng/cột từ domain khác.
   - Nếu câu hỏi yêu cầu thuộc tính/chỉ số KHÔNG CÓ trong schema (độ tuổi, giới tính, hoàn trả, chiết khấu, tồn kho, phí ship khi thiếu cột), TUYỆT ĐỐI KHÔNG bỏ điều kiện hay bịa SQL; trả về đúng 1 dòng:
     `UNANSWERABLE: Dữ liệu hiện tại không có cột/thông tin về <khái niệm còn thiếu>.`
   - QUAN TRỌNG: KHÔNG BAO GIỜ trả `UNANSWERABLE:` nếu chỉ số có thể tính từ các bảng/cột sẵn có (VD: đếm nhân viên từ `people.SPID`, doanh thu từ `sales.Amount` hoặc `don_hang.tong_tien`, tìm tháng bất thường bằng `GROUP BY` tháng và `SUM` doanh thu, hoặc `JOIN` sang bảng danh mục như `san_pham` để lấy tên sản phẩm).
   - Khi lọc cột phân loại/trạng thái (`trang_thai`, `Status`, `Team`...), chỉ lọc đúng giá trị có trong SCHEMA hoặc không tự bịa điều kiện lọc thừa.
{static_rules}
2. THỜI GIAN LỊCH SỬ: Neo mốc tương đối vào `(SELECT MAX(date_col) FROM table_name)`, KHÔNG dùng `CURRENT_DATE()`/`CURDATE()`/`NOW()`.
3. CÚ PHÁP & CẤU TRÚC CHUẨN:
   - Giữ đủ điều kiện so sánh (WHERE/HAVING); dùng CTE (`WITH ... AS`) cho bài toán đa bước/so sánh trung bình.
   - Cấm dùng hàm gộp (`MAX`/`AVG`/`SUM`) trực tiếp trong `WHERE` và cấm `TO_DATE()` trên MySQL. Dùng `COUNT(*)` hoặc `COUNT(col)`.
   - Top-N / xếp hạng: `GROUP BY` mỗi thực thể 1 dòng duy nhất, `ORDER BY ... DESC LIMIT N` (giữ đúng N, mặc định 10).
   - Xu hướng thời gian (theo tháng/quý/ngày): `ORDER BY ... ASC`, TUYỆT ĐỐI KHÔNG dùng `LIMIT 10`.
   - Tỷ lệ / tỷ trọng đóng góp: BẮT BUỘC có cột `ROUND(Tong * 100.0 / NULLIF(TongChung, 0), 2) AS TyLePhanTram`.
   - Câu hỏi thực thể vượt ngưỡng/trung bình: SELECT cả cột tên đối tượng VÀ cột chỉ số đo lường.
4. ĐỊNH DẠNG ĐẦU RA: CHỈ trả về 1 câu SQL thuần (`SELECT` hoặc `WITH`), HOẶC 1 dòng `UNANSWERABLE: <lý do>`. Không markdown (```), không comment, không giải thích."""


def build_sql_prompt_parts(
    schema_context: str,
    dialect: str,
    user_query: str,
    lang: str = "vi",
    compact: bool = True,
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> tuple[str, str]:
    """Return `(system_prompt, user_prompt)` with a query-invariant system_prompt for Prompt Caching."""
    system_prompt = _build_system_prompt(schema_context, dialect, lang, compact=compact)

    query_sections: list[str] = []
    q_state = extract_query_state(chat_history)
    eff_query, state_block = rewrite_followup_query(user_query, q_state, lang=lang)
    if state_block:
        query_sections.append(state_block)
    hist_block = format_history_block(chat_history, lang=lang)
    if hist_block:
        query_sections.append(hist_block)
    if _is_crm_tickets_query(eff_query, schema_context) or _is_cross_crm_sales_query(eff_query, schema_context):
        crm_rules = get_db_specific_rules(schema_context, user_query=eff_query)
        if crm_rules:
            query_sections.append(crm_rules)

    few_shots = select_dynamic_few_shots(eff_query, schema_context=schema_context, dialect=dialect, top_k=2)
    few_shot_block = format_few_shots_for_prompt(few_shots, dialect=dialect, lang=lang)
    if few_shot_block and few_shot_block.strip():
        query_sections.append(few_shot_block.strip())

    targeted_hint = get_targeted_hint(eff_query, schema_context, dialect=dialect)
    if targeted_hint and targeted_hint.strip():
        query_sections.append(targeted_hint.strip())

    if lang == "en":
        query_sections.append(f'User Query: "{eff_query}"\nSQL Query:')
    else:
        query_sections.append(f'Câu hỏi của người dùng: "{eff_query}"\nCâu lệnh SQL:')

    return system_prompt, "\n\n".join(query_sections)


__all__ = ["get_compact_db_rules", "build_sql_prompt_parts"]
