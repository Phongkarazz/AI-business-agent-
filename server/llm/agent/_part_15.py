from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_sales_crm_tickets_query(
    sql: str,
    user_query: str,
    schema_context: str = "",
    dialect: str = "MySQL",
) -> str:
    """Repair drifted/Cartesian SQL for cross-domain sales + crm_tickets queries using pre-aggregated 2-CTE SQL."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    sch_low = (schema_context or "").lower()
    if sch_low and ("crm_tickets" not in sch_low or "sales" not in sch_low):
        return sql

    has_crm_kw = any(k in q_low for k in ["ticket", "crm_tickets", "phiếu hỗ trợ"]) or bool(
        re.search(r"\b(?:bug|setup|features?)\b", q_low) and any(k in q_low for k in ["loại", "type", "hỗ trợ", "cskh", "crm"])
    )
    q_no_ticket_sales = re.sub(r"(?:loại|type)\s*=?\s*['\"]?sales\b", "", q_low)
    has_sales_kw = any(k in q_no_ticket_sales for k in ["doanh thu", "doanh số", "revenue", "sales", "boxes", "hộp", "thùng"])
    if not (has_crm_kw and has_sales_kw):
        return sql

    # Preserve valid CustomerID queries (e.g. CRM + sales customer lookup)
    if any(k in q_low for k in ["customerid", "mã khách hàng", "từng gửi ticket"]):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower() or "sqlite" in sch_low
    sql_low = (sql or "").lower()
    sql_compact = re.sub(r"\s+", "", sql_low)

    req_years = list(dict.fromkeys(re.findall(r"\b(20\d{2})\b", q_low)))
    wants_geo = any(k in q_low for k in ["quốc gia", "geo", "country", "thị trường", "khu vực", "region"])
    wants_people = any(k in q_low for k in ["nhân viên", "salesperson", "team", "đội ngũ"]) and not wants_geo
    matched_types = []
    if re.search(r"\bbug\b", q_low):
        matched_types.append("Bug")
    if re.search(r"\bsetup\b", q_low):
        matched_types.append("Setup")
    if re.search(r"\bfeatures?\b", q_low):
        matched_types.append("Features")
    if re.search(r"(?:loại|type)\s*=?\s*['\"]?sales\b", q_low):
        matched_types.append("Sales")

    is_singular_top = bool(
        re.search(
            r"\b(?:quốc gia|nước|thị trường|nhân viên|người|đội ngũ|đội|team|khu vực)(?:\s*\([^)]+\))?\s+nào\b",
            q_low,
        )
        and any(k in q_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "thấp nhất", "ít nhất", "dẫn đầu"])
        and not any(k in q_low for k in ["từng", "mỗi", "các ", "danh sách", "top "])
    )
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)

    # Check whether existing SQL is already structurally valid and aligned
    has_cte_or_subq = ("with " in sql_low) or ("(select" in sql_compact)
    dim_ok = True
    if wants_geo:
        dim_ok = ("geo" in sql_low) and ("products" not in sql_low or any(k in q_low for k in ["sản phẩm", "product", "category"]))
    elif wants_people:
        dim_ok = "people" in sql_low

    years_ok = True
    if len(req_years) == 1:
        yr = req_years[0]
        years_ok = (yr in sql_low) and ("saledate" in sql_low) and ("createdat" in sql_low)
    elif len(req_years) >= 2:
        years_ok = min(req_years) in sql_low and max(req_years) in sql_low

    type_ok = True
    if len(matched_types) == 1:
        type_ok = matched_types[0].lower() in sql_low

    limit_ok = True
    if is_singular_top and not top_m:
        limit_ok = bool(re.search(r"\blimit\s+1\b", sql_low))

    if (
        sql_low
        and "crm_tickets" in sql_low
        and "sales" in sql_low
        and has_cte_or_subq
        and dim_ok
        and years_ok
        and type_ok
        and limit_ok
    ):
        return sql

    # Reconstruct canonical Cartesian-safe 2-CTE query
    s_yr_where = ""
    t_conds: list[str] = []
    if len(req_years) == 1:
        yr = req_years[0]
        s_yr_where = f"\n    WHERE strftime('%Y', s.SaleDate) = '{yr}'" if is_sqlite else f"\n    WHERE YEAR(s.SaleDate) = {yr}"
        t_conds.append(f"strftime('%Y', t.CreatedAt) = '{yr}'" if is_sqlite else f"YEAR(t.CreatedAt) = {yr}")
    elif len(req_years) >= 2:
        y1, y2 = min(req_years), max(req_years)
        s_yr_where = (
            f"\n    WHERE strftime('%Y', s.SaleDate) BETWEEN '{y1}' AND '{y2}'"
            if is_sqlite else f"\n    WHERE YEAR(s.SaleDate) BETWEEN {y1} AND {y2}"
        )
        t_conds.append(
            f"strftime('%Y', t.CreatedAt) BETWEEN '{y1}' AND '{y2}'"
            if is_sqlite else f"YEAR(t.CreatedAt) BETWEEN {y1} AND {y2}"
        )

    ticket_alias = "TotalTickets"
    if len(matched_types) == 1:
        t_type = matched_types[0]
        t_conds.append(f"t.Type = '{t_type}'")
        ticket_alias = f"{t_type}Tickets"

    if (any(k in q_low for k in ["đã giải quyết", "giải quyết xong"]) or re.search(r"\bsolved\b", q_low)) and not any(
        k in q_low for k in ["tỷ lệ", "rate"]
    ):
        t_conds.append("t.Status = 'Solved'")

    t_where = ("\n    WHERE " + " AND ".join(t_conds)) if t_conds else ""

    asks_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"])
    asks_sales = any(k in q_low for k in ["doanh thu", "doanh số", "revenue", "sales"]) or not asks_boxes
    sales_expr = "SUM(s.Boxes)" if (asks_boxes and not asks_sales) else "SUM(s.Amount)"
    sales_col = "TotalBoxes" if (asks_boxes and not asks_sales) else "TotalSales"
    order_col = ticket_alias if any(k in q_low for k in ["nhiều ticket nhất", "nhiều bug nhất", "nhiều lỗi nhất"]) else sales_col

    if top_m:
        limit_clause = f"\nLIMIT {int(top_m.group(1))}"
    elif is_singular_top:
        limit_clause = "\nLIMIT 1"
    else:
        limit_clause = ""

    if wants_people:
        is_team = any(k in q_low for k in ["team", "đội ngũ"]) and not any(k in q_low for k in ["nhân viên", "salesperson"])
        select_dim = "pe.Team AS Team" if is_team else "pe.Salesperson AS Salesperson, pe.Team AS Team"
        grp_expr = "pe.Team" if is_team else "pe.SPID, pe.Salesperson, pe.Team"
        team_where = "\nWHERE pe.Team != '' AND pe.Team IS NOT NULL" if is_team else ""
        return f"""WITH SalesAgg AS (
    SELECT s.SPID, {sales_expr} AS {sales_col}
    FROM sales s{s_yr_where}
    GROUP BY s.SPID
),
TicketAgg AS (
    SELECT t.SPID, COUNT(DISTINCT t.TicketID) AS {ticket_alias}
    FROM crm_tickets t{t_where}
    GROUP BY t.SPID
)
SELECT
    {select_dim},
    SUM(COALESCE(sa.{sales_col}, 0)) AS {sales_col},
    SUM(COALESCE(ta.{ticket_alias}, 0)) AS {ticket_alias}
FROM people pe
JOIN SalesAgg sa ON pe.SPID = sa.SPID
LEFT JOIN TicketAgg ta ON pe.SPID = ta.SPID{team_where}
GROUP BY {grp_expr}
ORDER BY {order_col} DESC{limit_clause};""".strip()

    is_region = any(k in q_low for k in ["khu vực", "region"]) and not any(k in q_low for k in ["quốc gia", "geo", "country"])
    geo_select = "g.Region AS Region" if is_region else "g.Geo AS Country"
    geo_grp = "g.Region" if is_region else "g.GeoID, g.Geo"
    return f"""WITH SalesAgg AS (
    SELECT s.GeoID, {sales_expr} AS {sales_col}
    FROM sales s{s_yr_where}
    GROUP BY s.GeoID
),
TicketAgg AS (
    SELECT t.GeoID, COUNT(DISTINCT t.TicketID) AS {ticket_alias}
    FROM crm_tickets t{t_where}
    GROUP BY t.GeoID
)
SELECT
    {geo_select},
    SUM(COALESCE(sa.{sales_col}, 0)) AS {sales_col},
    SUM(COALESCE(ta.{ticket_alias}, 0)) AS {ticket_alias}
FROM geo g
JOIN SalesAgg sa ON g.GeoID = sa.GeoID
LEFT JOIN TicketAgg ta ON g.GeoID = ta.GeoID
GROUP BY {geo_grp}
ORDER BY {order_col} DESC{limit_clause};""".strip()


def _extract_single_or_range_years(q_low: str) -> tuple[Optional[str], Optional[tuple[str, str]]]:
    """Return `(single_year, None)` when 1 distinct year appears, `(None, (min_y, max_y))` for multi-year ranges, else `(None, None)`."""
    years = list(dict.fromkeys(re.findall(r'\b(20\d{2})\b', q_low or "")))
    if len(years) == 1:
        return years[0], None
    if len(years) >= 2:
        return None, (min(years), max(years))
    return None, None


def _build_saledate_year_cond(
    q_low: str, is_sqlite: bool, alias: str = "s"
) -> tuple[str, Optional[str], Optional[tuple[str, str]]]:
    """Build SQLite/MySQL year or year-range WHERE predicate for SaleDate without truncating multi-year ranges."""
    single_y, yr_range = _extract_single_or_range_years(q_low)
    col = f"{alias}.SaleDate" if alias else "SaleDate"
    if single_y:
        cond = f"strftime('%Y', {col}) = '{single_y}'" if is_sqlite else f"YEAR({col}) = {single_y}"
        return cond, single_y, None
    if yr_range:
        y1, y2 = yr_range
        cond = (
            f"strftime('%Y', {col}) BETWEEN '{y1}' AND '{y2}'"
            if is_sqlite
            else f"YEAR({col}) BETWEEN {y1} AND {y2}"
        )
        return cond, None, yr_range
    return "", None, None


def auto_fix_chocolates_dual_extreme_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa các câu truy vấn Kép 2 Đầu Cực Trị (Top N Cao Nhất VÀ Bottom M Thấp Nhất)
    trên CSDL Awesome Chocolates, đảm bảo luôn trả về đầy đủ cả N đối tượng cao nhất và M đối tượng thấp nhất
    bằng CTE 2 bước (BaseStats -> RankedStats) kèm cột phân loại `Nhóm Xếp Hạng`."""
    if not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql
    from server.llm.prompts import build_chocolates_dual_extreme_sql
    dual_sql = build_chocolates_dual_extreme_sql(user_query, dialect=dialect)
    if dual_sql:
        return dual_sql
    return sql

