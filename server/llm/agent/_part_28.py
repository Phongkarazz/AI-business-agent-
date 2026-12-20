from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def _sp_auto_fix_chocolates_top_rankings_query_s2(*, is_product=None, is_sqlite=None, k=None, limit_clause=None, lines=None, match_chocolates_specific_country=None, metric_expr=None, needs_fix=None, order_col=None, order_dir=None, q_low=None, sql=None, sql_low=None, wants_both_top=None, where_conditions=None, year_clause=None, year_cond=None, year_val=None, **_extra):
    if is_product:
        needs_fix = (
            "with " in sql_low
            or "s.product" in sql_low
            or "pr.pid" not in sql_low
            or "sales s" not in sql_low
            or ("saledate =" in sql_low and "year(" not in sql_low and "strftime(" not in sql_low)
            or (year_val and f"{year_val}" not in sql_low)
            or "group by" not in sql_low
            or "order by" not in sql_low
            or "pr.product" not in sql_low
        )
        if needs_fix:
            lines = [
                "SELECT",
                "    pr.Product,",
                f"    {metric_expr}",
                "FROM sales s",
                "JOIN products pr ON s.PID = pr.PID",
            ]
            if year_clause:
                lines.append(year_clause)
            lines.append("GROUP BY pr.Product")
            lines.append(f"ORDER BY {order_col} {order_dir}")
            if limit_clause:
                lines.append(limit_clause)
            return "\n".join(lines)

    # 4. Truy vấn Khách hàng / Giao dịch có tiền mặt lớn nhất (Customer / Transactions by Cash Amount)
    is_customer = any(k in q_low for k in ["customer", "customers", "khách hàng"])
    if is_customer and not any(k in q_low for k in ["sản phẩm", "product", "category", "danh mục", "quốc gia", "country"]):
        year_cond = ""
        if year_val:
            year_cond = f"WHERE strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {year_val}"
        
        lim = limit_clause if limit_clause else "LIMIT 10"
        is_cust_id_req = any(k in q_low for k in ["customer id", "customer_id", "mã khách hàng", "ma khach hang", "mã customer", "customerid"])
        if is_cust_id_req:
            lines = [
                "SELECT",
                "    s.CustomerID,",
                "    SUM(s.Amount) AS `Tổng Số Tiền`,",
                "    COUNT(s.SaleDate) AS `Số Giao Dịch`",
                "FROM sales s",
            ]
            if year_cond:
                lines.append(year_cond)
            lines.append("GROUP BY s.CustomerID")
            lines.append(f"ORDER BY `Tổng Số Tiền` {order_dir}")
            lines.append(lim)
            return "\n".join(lines)

        lines = [
            "SELECT",
            "    s.SaleDate AS `Ngày Bán`,",
            "    pe.Salesperson AS `Nhân Viên`,",
            "    pr.Product AS `Sản Phẩm`,",
            "    g.Geo AS `Thị Trường`,",
            "    s.Amount AS `Số Tiền Mặt`,",
            "    s.Customers AS `Số Khách Hàng`",
            "FROM sales s",
            "JOIN people pe ON s.SPID = pe.SPID",
            "JOIN products pr ON s.PID = pr.PID",
            "JOIN geo g ON s.GeoID = g.GeoID",
        ]
        if year_cond:
            lines.append(year_cond)
        lines.append(f"ORDER BY s.Amount {order_dir}")
        lines.append(lim)
        return "\n".join(lines)

    # 3. Bảng xếp hạng Thị trường / Quốc gia (Country / Geo)
    from server.llm.prompts import match_chocolates_specific_country
    specific_c = match_chocolates_specific_country(q_low)
    is_multi_country_rank = any(k in q_low for k in ["top", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất", "bảng xếp hạng", "các quốc gia", "từng quốc gia", "mỗi quốc gia", "tất cả", "so sánh", "nước nào"])

    if specific_c and not is_multi_country_rank and not any(k in q_low for k in ["nhân viên", "salesperson", "sản phẩm", "product"]):
        lines = [
            "SELECT",
            "    g.Geo AS Country,",
            f"    {metric_expr}",
            "FROM sales s",
            "JOIN geo g ON s.GeoID = g.GeoID",
            f"WHERE g.Geo = '{specific_c}'" + (f" AND strftime('%Y', s.SaleDate) = '{year_val}'" if (year_val and is_sqlite) else f" AND YEAR(s.SaleDate) = {year_val}" if year_val else ""),
            "GROUP BY g.Geo",
        ]
        return "\n".join(lines)

    is_country = (
        any(k in q_low for k in ["quốc gia", "country", "thị trường", "nước nào", "đất nước", "geo"])
        or (("geo" in sql_low or "geoid" in sql_low) and not any(k in q_low for k in ["team", "đội ngũ", "nhóm", "đội"]))
    )
    if is_country and not any(k in q_low for k in ["nhân viên", "salesperson", "sản phẩm", "product", "team", "đội ngũ", "nhóm", "đội"]):
        needs_fix = (
            "with " in sql_low
            or "s.country" in sql_low
            or "s.geo " in sql_low
            or "g.geoid" not in sql_low
            or "sales s" not in sql_low
            or ("saledate =" in sql_low and "year(" not in sql_low and "strftime(" not in sql_low)
            or (year_val and f"{year_val}" not in sql_low)
            or (wants_both_top and ("boxes" not in sql_low or "amount" not in sql_low))
            or "group by" not in sql_low
            or "order by" not in sql_low
        )
        if needs_fix:
            lines = [
                "SELECT",
                "    g.Geo AS Country,",
                f"    {metric_expr}",
                "FROM sales s",
                "JOIN geo g ON s.GeoID = g.GeoID",
            ]
            if year_clause:
                lines.append(year_clause)
            lines.append("GROUP BY Country")
            lines.append(f"ORDER BY {order_col} {order_dir}")
            if limit_clause:
                lines.append(limit_clause)
            return "\n".join(lines)

    # 4. Bảng xếp hạng Đội ngũ bán hàng (Team)
    has_headcount_mix = any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "count(distinct pe.spid)"]) or "count(" in sql_low
    is_team = (
        not has_headcount_mix
        and (
            any(k in q_low for k in ["đội ngũ", "team", "nhóm bán hàng", "nhóm kinh doanh", "các team", "giữa các team", "giữa nhóm", "giữa các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "theo nhóm", "từng nhóm", "mỗi nhóm"])
            or ("nhóm" in q_low and not any(k in q_low for k in ["nhóm kẹo", "nhóm sản phẩm", "nhóm bars", "nhóm bites", "nhóm hàng", "nhóm danh mục", "nhóm khách hàng", "nhóm đơn", "nhóm ticket", "nhóm ưu tiên", "phòng ban", "chức danh", "lương"]))
            or ("team" in sql_low and not any(k in q_low for k in ["quốc gia", "country", "thị trường"]))
        )
    )
    if is_team:
        has_both = (
            any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
            and any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])
        )
        if has_both:
            team_metric_clause = """    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS AvgPricePerBox"""
            order_col = "TotalSales"
        else:
            team_metric_clause = f"    {metric_expr}"

        needs_fix = (
            "with " in sql_low
            or "pe.spid" not in sql_low
            or "sales s" not in sql_low
            or ("saledate =" in sql_low and "year(" not in sql_low and "strftime(" not in sql_low)
            or (year_val and f"{year_val}" not in sql_low)
            or "group by" not in sql_low
            or "order by" not in sql_low
            or "pe.team" not in sql_low
            or "pr.product" in sql_low
            or (has_both and ("totalboxessold" not in sql_low or "totalsales" not in sql_low))
        )
        if needs_fix:
            lines = [
                "SELECT",
                "    pe.Team,",
                team_metric_clause,
                "FROM sales s",
                "JOIN people pe ON s.SPID = pe.SPID",
            ]
            where_conditions = ["pe.Team != ''", "pe.Team IS NOT NULL"]
            if year_clause:
                where_conditions.append(year_clause.replace("WHERE ", ""))
            lines.append("WHERE " + " AND ".join(where_conditions))
            lines.append("GROUP BY pe.Team")
            lines.append(f"ORDER BY {order_col} {order_dir}")
            if limit_clause:
                lines.append(limit_clause)
            return "\n".join(lines)

    return sql


def _find_top_level_sql_clauses(sql_text: str) -> dict[str, tuple[int, int]]:
    """Tìm vị trí (start, end) ở cấp cao nhất (depth=0, ngoài chuỗi/comment) của WHERE/GROUP BY/HAVING/ORDER BY/LIMIT."""
    clauses: dict[str, tuple[int, int]] = {}
    n = len(sql_text)
    i = 0
    depth = 0
    in_single = False
    in_double = False
    in_backtick = False
    kw_pat = re.compile(r"(?is)(where|group\s+by|having|order\s+by|limit)\b")

    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""

        if in_single:
            if ch == "\\" and nxt:
                i += 2
                continue
            if ch == "'":
                if nxt == "'":
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            if ch == "\\" and nxt:
                i += 2
                continue
            if ch == '"':
                if nxt == '"':
                    i += 2
                    continue
                in_double = False
            i += 1
            continue
        if in_backtick:
            if ch == "`":
                in_backtick = False
            i += 1
            continue

        if ch == "-" and nxt == "-":
            nl = sql_text.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        if ch == "/" and nxt == "*":
            end_cmt = sql_text.find("*/", i + 2)
            i = n if end_cmt == -1 else end_cmt + 2
            continue
        if ch == "'":
            in_single = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            i += 1
            continue
        if ch == "`":
            in_backtick = True
            i += 1
            continue
        if ch == "(":
            depth += 1
            i += 1
            continue
        if ch == ")":
            depth = max(0, depth - 1)
            i += 1
            continue

        if depth == 0 and (i == 0 or not (sql_text[i - 1].isalnum() or sql_text[i - 1] == "_")):
            m = kw_pat.match(sql_text, i)
            if m:
                key = re.sub(r"\s+", "_", m.group(1).lower())
                if key not in clauses:
                    clauses[key] = (m.start(), m.end())
                i = m.end()
                continue
        i += 1

    return clauses


def auto_fix_chocolates_unassigned_team_filter(sql: str, user_query: str = "", dialect: str = "MySQL") -> str:
    """Tự động kiểm tra và tiêm mệnh đề lọc loại bỏ các bản ghi Team rỗng/chưa xác định (WHERE pe.Team != '' AND pe.Team IS NOT NULL)
    khi câu lệnh SQL truy vấn hoặc nhóm theo Team trong CSDL Chocolates, đảm bảo không bao giờ xuất hiện dòng (Chưa xác định)."""
    if not sql:
        return sql

    sql_low = sql.lower()

    # Chỉ áp dụng cho các câu lệnh có liên quan đến bảng people / Team trong CSDL Chocolates
    has_team_col = bool(re.search(r'\b(pe\.team|people\.team|[a-z_][a-z0-9_]*\.team|`team`|team)\b', sql_low))
    has_people_table = bool(re.search(r'\bpeople\b|\bpe\.', sql_low))
    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"])

    if not (is_chocolates and has_team_col and has_people_table):
        return sql

    # Kiểm tra xem đã có điều kiện loại bỏ Team rỗng chưa
    has_team_filter = bool(
        re.search(
            r"(?:\bteam\s*(?:!=|<>|=|in\s*\(|is\s+not\s+null)|(?:length|char_length|trim)\s*\([^)]*\bteam\b[^)]*\))",
            sql_low,
        )
    )

    if has_team_filter:
        return sql

    # Xác định chính xác bí danh cột Team đang được sử dụng trong SQL
    col_alias_m = re.search(r'(?i)\b([a-z_][a-z0-9_]*)\.team\b', sql)
    if col_alias_m:
        team_expr = f"{col_alias_m.group(1)}.Team"
    else:
        tbl_alias_m = re.search(
            r'(?i)\b(?:from|join)\s+(?:`?[\w.]+`?\.)?`?people`?(?:\s+(?:as\s+)?`?([a-z_][a-z0-9_]*)`?)?',
            sql,
        )
        alias = tbl_alias_m.group(1) if tbl_alias_m else None
        sql_kw_stop = {"on", "where", "join", "inner", "left", "right", "cross", "full", "group", "order", "limit", "having", "union", "set"}
        if alias and alias.lower() not in sql_kw_stop:
            team_expr = f"{alias}.Team"
        else:
            team_expr = "people.Team" if re.search(r'\bpeople\b', sql_low) else "Team"
    team_clean_cond = f"{team_expr} != '' AND {team_expr} IS NOT NULL"

    # Tìm vị trí mệnh đề ở cấp cao nhất (depth=0) để không bao giờ chèn WHERE sau \nGROUP BY hoặc chèn nhầm vào CTE
    clauses = _find_top_level_sql_clauses(sql)
    if "where" in clauses:
        _, end_pos = clauses["where"]
        return f"{sql[:end_pos]} {team_clean_cond} AND{sql[end_pos:]}"
    if "group_by" in clauses:
        start_pos, _ = clauses["group_by"]
        return f"{sql[:start_pos]}WHERE {team_clean_cond}\n{sql[start_pos:]}"
    if "having" in clauses:
        start_pos, _ = clauses["having"]
        return f"{sql[:start_pos]}WHERE {team_clean_cond}\n{sql[start_pos:]}"
    if "order_by" in clauses:
        start_pos, _ = clauses["order_by"]
        return f"{sql[:start_pos]}WHERE {team_clean_cond}\n{sql[start_pos:]}"
    if "limit" in clauses:
        start_pos, _ = clauses["limit"]
        return f"{sql[:start_pos]}WHERE {team_clean_cond}\n{sql[start_pos:]}"

    # Nếu truy vấn dùng CTE (WITH ...) và outer query không join trực tiếp people, tránh nối WHERE pe.Team làm hỏng outer query
    if sql_low.lstrip().startswith("with "):
        return sql

    return f"{sql.rstrip()}\nWHERE {team_clean_cond}"


def is_safe_select(sql: str) -> bool:
    """Kiểm tra câu lệnh SQL có phải là SELECT/WITH hợp lệ và an toàn không."""
    if not sql:
        return False

    cleaned_sql = clean_sql_query(sql)
    if not cleaned_sql:
        return False

    cleaned = strip_comments_and_literals(cleaned_sql)
    raw_cleaned = cleaned.strip().rstrip(";")
    lowered = raw_cleaned.lower()

    if not (lowered.startswith("select") or lowered.startswith("with")):
        return False

    if ";" in raw_cleaned:  # Chặn stacked queries
        return False

    for kw in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{kw}\b", lowered):
            return False
    return True

