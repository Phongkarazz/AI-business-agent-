from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def _is_explicit_inflow_query(question_raw: str, qn: str) -> bool:
    """Detect genuine cash-inflow / credit queries without false-matching 'doanh thu', 'phụ thu', or 'đứng thứ'."""
    if not qn or re.search(r"\bthu\s+chi\b", qn):
        return False
    q_nfc_low = normalize_nfc(question_raw or "").lower()
    if re.search(
        r"(?<!doanh\s)(?<!phụ\s)\b(?:khoản\s+thu|tiền\s+thu|tổng\s+thu|nguồn\s+thu|thu\s+nhập|thu\s+vào|tiền\s+vào|nhận\s+tiền|nhận\s+được|nạp\s+vào|nạp\s+tiền|hoàn\s+tiền|lãi\s+ngân\s+hàng)\b"
        r"|(?<!doanh\s)(?<!phụ\s)\bthu\s+(?:vào|được|về|trong\s+tháng|trong\s+kỳ|ngân\s+hàng)\b",
        q_nfc_low,
    ):
        return True
    return bool(
        re.search(
            r"(?<!doanh\s)(?<!phu\s)\b(?:khoan\s+thu|tien\s+thu|tong\s+thu|nguon\s+thu|thu\s+nhap|thu\s+vao|tien\s+vao|nhan\s+tien|nap\s+vao|nap\s+tien|hoan\s+tien|lai\s+ngan\s+hang)\b",
            qn,
        )
    )


_TABLE_NATURAL_ALIASES: Dict[str, Tuple[str, ...]] = {
    "nganhanga_saoke": ("sao ke ngan hang a", "ngan hang a"),
    "nganhangb_giaodich": ("giao dich ngan hang b", "ngan hang b"),
    "vidientu_lichsu": ("lich su vi dien tu", "vi dien tu"),
    "so_chi": ("so chi",),
    "thu": ("bang thu",),
    "sotienmung": ("so tien mung", "tien mung"),
    "unggiup": ("so ung giup", "ung giup"),
}


def _question_mentions_table(tp: Any, q_nfc: str, qn: str) -> bool:
    """Return True if the question references `tp` by SQL name, raw sheet name, or natural Vietnamese alias."""
    tname = str(getattr(tp, "table_name", "") or "")
    tlow = tname.lower()
    if not tlow:
        return False
    q_nfc_low = (q_nfc or "").lower()
    if "_" in tlow or len(tlow) >= 5:
        if re.search(rf"(?<![a-z0-9]){re.escape(tlow)}(?![a-z0-9])", q_nfc_low) or re.search(
            rf"(?<![a-z0-9]){re.escape(tlow)}(?![a-z0-9])", qn
        ):
            return True
    else:
        if re.search(rf"(?:\b(?:bang|sheet|table)\s+{re.escape(tlow)}(?![a-z0-9])|[`'\"]{re.escape(tlow)}[`'\"])", qn) or re.search(
            rf"[`'\"]{re.escape(tlow)}[`'\"]", q_nfc_low
        ):
            return True
    t_norm_sp = norm_vn(tname.replace("_", " "))
    if ("_" in tlow or len(t_norm_sp) >= 5) and len(t_norm_sp) >= 4 and re.search(
        rf"(?<![a-z0-9]){re.escape(t_norm_sp)}(?![a-z0-9])", qn
    ):
        return True
    raw_norm = norm_vn(re.sub(r"[_\-]+", " ", str(getattr(tp, "raw_name", "") or "")))
    if len(raw_norm) >= 5 and re.search(rf"(?<![a-z0-9]){re.escape(raw_norm)}(?![a-z0-9])", qn):
        return True
    for alias_norm in _TABLE_NATURAL_ALIASES.get(tlow, ()):
        if re.search(rf"(?<![a-z0-9]){re.escape(alias_norm)}(?![a-z0-9])", qn):
            return True
    return False


def resolve_signed_metric_sql(
    table_name: str,
    col_name: str,
    prefix: str,
    qn: str,
    knowledge: WorkspaceKnowledge,
    default_alias: str = "tong_doanh_thu",
    question_raw: str = "",
) -> Tuple[str, Optional[str], str]:
    """
    For signed cashflow columns (e.g. bank statement outflows `< 0`, inflows `> 0`),
    return `(sum_expr, sign_where_cond_or_None, alias)` so magnitude/spending rankings
    use `SUM(ABS(col))` and direction filters instead of returning inverted negative totals.
    """
    col_q = _quote_sqlite_ident(col_name)
    signed_map = getattr(knowledge, "signed_amount_columns", None) or {}
    s_info = signed_map.get(f"{table_name}.{col_name}")
    if not s_info or _allows_negative_net_result(qn):
        return f"SUM({prefix}{col_q})", None, default_alias

    neg_cnt = int(s_info.get("neg_count", 0))
    pos_cnt = int(s_info.get("pos_count", 0))
    if neg_cnt <= 0:
        return f"SUM({prefix}{col_q})", None, default_alias

    asks_inflow = _is_explicit_inflow_query(question_raw or qn, qn)
    asks_outflow = bool(
        re.search(r"\b(?:chi(?:\s+tieu|\s+ra)?|tieu|ton|phi|khau\s+tru|tien\s+ra|chuyen\s+di)\b", qn)
    )

    if asks_inflow and not asks_outflow and pos_cnt > 0:
        return f"SUM({prefix}{col_q})", f"{prefix}{col_q} > 0", "tong_tien_thu"
    if asks_outflow or neg_cnt > pos_cnt:
        return f"SUM(ABS({prefix}{col_q}))", f"{prefix}{col_q} < 0", "tong_so_tien"
    return f"SUM(ABS({prefix}{col_q}))", None, "tong_so_tien"


def _inject_sql_where_conditions(sql: str, extra_conds: Sequence[str]) -> str:
    """Inject extra AND conditions into a single-SELECT SQLite query safely."""
    conds = [c.strip() for c in extra_conds if c and c.strip()]
    if not conds or re.sub(r"\s+", " ", sql.lower()).count("select ") != 1:
        return sql
    has_semi = sql.rstrip().endswith(";")
    body = sql.rstrip().rstrip(";").strip()
    m_where = re.search(
        r"\bWHERE\b([\s\S]*?)(?=\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|\bHAVING\b|$)",
        body,
        flags=re.IGNORECASE,
    )
    extra_sql = " AND ".join(conds)
    if m_where:
        w_body = m_where.group(1).strip()
        wrapped = f"({w_body})" if re.search(r"\bor\b", w_body, flags=re.IGNORECASE) else w_body
        updated = body[: m_where.start()] + f"WHERE {wrapped} AND {extra_sql} " + body[m_where.end() :].lstrip()
    else:
        m_tail = re.search(r"\b(?:GROUP\s+BY|ORDER\s+BY|LIMIT|HAVING)\b", body, flags=re.IGNORECASE)
        if m_tail:
            updated = body[: m_tail.start()].rstrip() + f"\nWHERE {extra_sql}\n" + body[m_tail.start() :]
        else:
            updated = f"{body}\nWHERE {extra_sql}"
    return f"{updated};" if has_semi else updated


def rewrite_signed_cashflow_sql(
    sql: str,
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
) -> str:
    """
    When querying signed cashflow tables (negative outflows `< 0`) for magnitude/Top-K/spending,
    rewrite `SUM(so_tien)` -> `SUM(ABS(so_tien))`, inject `< 0` (or `> 0` for inflow),
    and exclude NULL group keys in Top-K breakdowns.
    """
    signed_map = getattr(knowledge, "signed_amount_columns", None) or {}
    if not sql or not signed_map:
        return sql
    qn = normalize_vn_question(normalize_nfc(question or ""))
    if _allows_negative_net_result(qn):
        return sql
    if re.search(r"\babs\s*\(|\bsum\s*\(\s*-|-\s*sum\s*\(|\bcase\s+when\b", sql, flags=re.IGNORECASE):
        return sql

    kw_stop = {"where", "group", "order", "limit", "having", "on", "join", "inner", "left", "right", "cross", "union"}
    ref_tables: List[Tuple[str, str]] = []
    for m in re.finditer(
        r"\b(?:from|join)\s+[`\"]?([a-zA-Z_][a-zA-Z0-9_]*)[`\"]?(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        sql,
        flags=re.IGNORECASE,
    ):
        tname = m.group(1)
        alias = m.group(2)
        if alias and alias.lower() in kw_stop:
            alias = None
        ref_tables.append((tname, alias or ""))

    target_hit = None
    for full_col, s_info in signed_map.items():
        t_part, c_part = full_col.split(".", 1)
        for ref_t, ref_alias in ref_tables:
            if ref_t.lower() == t_part.lower() and re.search(
                rf"\b(?:sum|avg)\s*\(\s*(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?{re.escape(c_part)}\s*\)",
                sql,
                flags=re.IGNORECASE,
            ):
                target_hit = (t_part, c_part, ref_alias, s_info)
                break
        if target_hit:
            break

    if not target_hit:
        return sql

    tname, scol, ref_alias, s_info = target_hit
    neg_cnt = int(s_info.get("neg_count", 0))
    pos_cnt = int(s_info.get("pos_count", 0))
    if neg_cnt <= 0:
        return sql

    asks_inflow = _is_explicit_inflow_query(question or "", qn)
    asks_outflow = bool(
        re.search(r"\b(?:chi(?:\s+tieu|\s+ra)?|tieu|ton|phi|khau\s+tru|tien\s+ra|chuyen\s+di)\b", qn)
    )

    col_prefix = f"{ref_alias}." if (ref_alias and f"{ref_alias.lower()}.{scol.lower()}" in sql.lower()) else (
        f"{tname}." if f"{tname.lower()}.{scol.lower()}" in sql.lower() else ""
    )
    out = sql
    extra_conds: List[str] = []
    has_sign_filter = bool(re.search(rf"\b{re.escape(scol)}\s*[<>]=?\s*0\b", sql, flags=re.IGNORECASE))

    if asks_inflow and not asks_outflow and pos_cnt > 0:
        if not has_sign_filter:
            extra_conds.append(f"{col_prefix}{_quote_sqlite_ident(scol)} > 0")
    elif asks_outflow or neg_cnt > pos_cnt:
        out = re.sub(
            rf"\b(SUM|AVG)\s*\(\s*((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?{_quote_sqlite_ident(scol)}|(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?{re.escape(scol)})\s*\)",
            lambda m: f"{m.group(1)}(ABS({m.group(2)}))",
            out,
            flags=re.IGNORECASE,
        )
        if "doanh thu" not in qn:
            out = re.sub(r"\bAS\s+(?:tong_)?doanh_thu\b", "AS tong_so_tien", out, flags=re.IGNORECASE)
            out = re.sub(r"\bORDER\s+BY\s+(?:tong_)?doanh_thu\b", "ORDER BY tong_so_tien", out, flags=re.IGNORECASE)
        if not has_sign_filter:
            extra_conds.append(f"{col_prefix}{_quote_sqlite_ident(scol)} < 0")

    # Exclude NULL/blank group keys in ranking queries unless explicitly requested
    if (
        "group by" in out.lower()
        and not re.search(r"\b(?:null|trong|chua\s+phan\s+loai|chua\s+xac\s+dinh)\b", qn)
        and re.search(r"\b(?:top\s*\d+|cao\s+nhat|lon\s+nhat|nhieu\s+nhat|thap\s+nhat|it\s+nhat|phan\s+bo)\b", qn)
    ):
        m_gb = re.search(
            r"\bGROUP\s+BY\s+((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?)([a-zA-Z_][a-zA-Z0-9_]*)\b",
            out,
            flags=re.IGNORECASE,
        )
        if m_gb:
            gpfx, gcol = m_gb.group(1), m_gb.group(2)
            # Only inject when gcol is an actual column name of a queried table (not an alias like `period`)
            t_col_lows = {
                getattr(c, "sql_name", str(c)).lower()
                for ref_t, _ in ref_tables
                if ref_t in (knowledge.workspace.tables or {})
                for c in knowledge.workspace.tables[ref_t].columns
            }
            if gcol.lower() in t_col_lows and not re.search(rf"\b{re.escape(gcol)}\s+is\s+not\s+null\b", out, flags=re.IGNORECASE):
                extra_conds.append(f"{gpfx}{_quote_sqlite_ident(gcol)} IS NOT NULL")
                extra_conds.append(f"TRIM(CAST({gpfx}{_quote_sqlite_ident(gcol)} AS TEXT)) != ''")

    if extra_conds:
        out = _inject_sql_where_conditions(out, extra_conds)
    return out


def _find_join_key(fact_tbl: Any, other_tbl: Any) -> Optional[str]:
    ignore = {"ngay", "thang", "nam", "ghi_chu", "trang_thai", "status", "note", "notes"}
    fact_cols = [getattr(c, "sql_name", str(c)) for c in getattr(fact_tbl, "columns", [])]
    other_map = {getattr(c, "sql_name", str(c)).lower(): getattr(c, "sql_name", str(c)) for c in getattr(other_tbl, "columns", [])}
    for fc in fact_cols:
        fl = fc.lower()
        if fl in ignore:
            continue
        if fl in other_map:
            return fc
    return None

