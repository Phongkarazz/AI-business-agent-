from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def rewrite_ranked_entity_sql(sql: str, question: str, use_round_half_up: bool = True) -> str:
    """
    Deterministically enrich ranked/filtered entity queries so that:
    1. Single-column entity SELECTs with GROUP BY + (ORDER BY <metric> or HAVING <metric>) automatically include
       the aggregated metric column in SELECT (and wrap bare summable metric columns in SUM(...) in ORDER BY).
    1b. Single-column outer SELECTs from a grouped CTE (WITH grouped AS (SELECT entity, metric_alias ...) SELECT entity FROM grouped ...)
        automatically include the CTE's metric_alias in the outer SELECT.
    2. Ordinal rank queries ('cao thứ 3', 'lớn thứ 2', 'đứng thứ N') use LIMIT 1 OFFSET {N - 1}
       instead of returning all top N rows with LIMIT N.
    """
    if not sql or not isinstance(sql, str):
        return sql
    s = sql.strip()
    if not s:
        return sql

    has_semi = s.endswith(";")
    body = s.rstrip(";").strip()
    body_low = re.sub(r"\s+", " ", body).lower()
    qn = normalize_vn_question(normalize_nfc(question or ""))
    ord_rank = extract_ordinal_rank(question or "")

    # Part A1: Enrich single-column entity SELECT (or unaggregated 2nd metric col) when GROUP BY and ORDER BY exist
    if (
        body_low.startswith("select ")
        and " from " in body_low
        and " group by " in body_low
        and " order by " in body_low
        and " union " not in body_low
    ):
        m_from = re.search(r"\bfrom\b", body, flags=re.IGNORECASE)
        m_group = re.search(r"\bgroup\s+by\b", body, flags=re.IGNORECASE)
        m_order = re.search(r"\border\s+by\b", body, flags=re.IGNORECASE)
        if m_from and m_group and m_order and m_from.start() < m_group.start() < m_order.start():
            select_head = body[: m_from.start()].strip()
            select_exprs = _split_top_level_select_exprs(select_head)
            group_clause_only = body[m_group.end() : m_order.start()].strip().lower()
            order_tail = body[m_order.end() :].strip()
            order_clause_only = re.split(r"\blimit\b", order_tail, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            first_order_item = _split_top_level_select_exprs("SELECT " + order_clause_only)
            raw_order_expr = (
                re.sub(
                    r"(?:\s+(?:asc|desc))?(?:\s+nulls\s+(?:first|last))?\s*$",
                    "",
                    first_order_item[0].strip(),
                    flags=re.IGNORECASE,
                ).strip()
                if first_order_item
                else ""
            )

            if len(select_exprs) == 1 and raw_order_expr:
                first_sel = select_exprs[0]
                is_sel_agg = bool(
                    re.search(r"\b(?:sum|count|avg|min|max|total|group_concat)\s*\(", first_sel, flags=re.IGNORECASE)
                )
                if not is_sel_agg:
                    is_order_agg = bool(
                        re.search(r"\b(?:sum|count|avg|min|max|total)\s*\(", raw_order_expr, flags=re.IGNORECASE)
                    )
                    is_bare_summable = bool(_BARE_SUMMABLE_METRIC_RE.match(raw_order_expr)) and (
                        raw_order_expr.lower() not in group_clause_only
                    )

                    agg_expr_for_select: Optional[str] = None
                    if is_order_agg:
                        agg_expr_for_select = raw_order_expr
                    elif is_bare_summable:
                        agg_expr_for_select = f"SUM({raw_order_expr})"
                        order_part_updated = re.sub(
                            rf"\b{re.escape(raw_order_expr)}\b",
                            f"SUM({raw_order_expr})",
                            body[m_order.start() :],
                            count=1,
                        )
                        body = body[: m_order.start()] + order_part_updated
                        m_from = re.search(r"\bfrom\b", body, flags=re.IGNORECASE)
                    else:
                        m_hav_agg = re.search(
                            r"\bhaving\b.*?\b((?:sum|count|avg|total)\s*\([^()]+\))",
                            body[m_group.end() : m_order.start()],
                            flags=re.IGNORECASE | re.DOTALL,
                        )
                        if m_hav_agg:
                            agg_expr_for_select = m_hav_agg.group(1).strip()

                    if agg_expr_for_select and m_from:
                        alias = _infer_ranked_metric_alias(agg_expr_for_select, qn)
                        if (
                            use_round_half_up
                            and re.search(r"\b(?:sum|avg|total)\s*\(", agg_expr_for_select, flags=re.IGNORECASE)
                            and "round" not in agg_expr_for_select.lower()
                        ):
                            metric_col_sql = f"ROUND_HALF_UP({agg_expr_for_select}, 0) AS {alias}"
                        else:
                            metric_col_sql = f"{agg_expr_for_select} AS {alias}"
                        body = f"{body[:m_from.start()].rstrip()}, {metric_col_sql} {body[m_from.start():].lstrip()}"

            elif len(select_exprs) == 2:
                has_any_agg = any(
                    re.search(r"\b(?:sum|count|avg|min|max|total|group_concat)\s*\(", ex, flags=re.IGNORECASE)
                    for ex in select_exprs
                )
                if not has_any_agg:
                    sec_core = re.sub(r"\s+as\s+[`\"']?[a-z0-9_]+[`\"']?\s*$", "", select_exprs[1].strip(), flags=re.IGNORECASE).strip()
                    if _BARE_SUMMABLE_METRIC_RE.match(sec_core) and sec_core.lower() not in group_clause_only:
                        alias = _infer_ranked_metric_alias(sec_core, qn)
                        wrapped_sel = (
                            f"ROUND_HALF_UP(SUM({sec_core}), 0) AS {alias}"
                            if use_round_half_up
                            else f"SUM({sec_core}) AS {alias}"
                        )
                        if _BARE_SUMMABLE_METRIC_RE.match(raw_order_expr) and raw_order_expr.lower() == sec_core.lower():
                            order_part_updated = re.sub(
                                rf"\b{re.escape(raw_order_expr)}\b",
                                f"SUM({raw_order_expr})",
                                body[m_order.start() :],
                                count=1,
                            )
                            body = body[: m_order.start()] + order_part_updated
                            m_from = re.search(r"\bfrom\b", body, flags=re.IGNORECASE)
                        if m_from:
                            body = f"SELECT {select_exprs[0]}, {wrapped_sel} {body[m_from.start():].lstrip()}"

    # Part A2: Single-column entity SELECT with GROUP BY + HAVING (when ORDER BY is absent)
    elif (
        body_low.startswith("select ")
        and " from " in body_low
        and " group by " in body_low
        and " having " in body_low
        and " order by " not in body_low
        and " union " not in body_low
    ):
        m_from = re.search(r"\bfrom\b", body, flags=re.IGNORECASE)
        m_group = re.search(r"\bgroup\s+by\b", body, flags=re.IGNORECASE)
        m_having = re.search(r"\bhaving\b", body, flags=re.IGNORECASE)
        if m_from and m_group and m_having and m_from.start() < m_group.start() < m_having.start():
            select_head = body[: m_from.start()].strip()
            select_exprs = _split_top_level_select_exprs(select_head)
            if len(select_exprs) == 1 and not re.search(
                r"\b(?:sum|count|avg|min|max|total|group_concat)\s*\(", select_exprs[0], flags=re.IGNORECASE
            ):
                m_hav_agg = re.search(
                    r"\b((?:sum|count|avg|total)\s*\([^()]+\))",
                    body[m_having.end() :],
                    flags=re.IGNORECASE,
                )
                if m_hav_agg:
                    agg_expr = m_hav_agg.group(1).strip()
                    alias = _infer_ranked_metric_alias(agg_expr, qn)
                    if (
                        use_round_half_up
                        and re.search(r"\b(?:sum|avg|total)\s*\(", agg_expr, flags=re.IGNORECASE)
                        and "round" not in agg_expr.lower()
                    ):
                        metric_col_sql = f"ROUND_HALF_UP({agg_expr}, 0) AS {alias}"
                    else:
                        metric_col_sql = f"{agg_expr} AS {alias}"
                    body = f"{body[:m_from.start()].rstrip()}, {metric_col_sql} {body[m_from.start():].lstrip()} ORDER BY {alias} DESC"

    # Part A3: CTE query where outer SELECT only selects 1 entity column from a CTE that already computed a metric alias
    elif body_low.startswith("with ") and " group by " in body_low and " union " not in body_low:
        outer_sel_head = _extract_outer_select_head(body)
        outer_exprs = _split_top_level_select_exprs(outer_sel_head)
        if (
            len(outer_exprs) == 1
            and outer_exprs[0] != "*"
            and not re.search(r"\b(?:sum|count|avg|min|max|total|group_concat)\s*\(", outer_exprs[0], flags=re.IGNORECASE)
        ):
            idx_outer = body.rfind(outer_sel_head)
            if idx_outer > 0:
                outer_tail = body[idx_outer + len(outer_sel_head) :].lstrip()
                m_cte_from = re.match(r"from\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", outer_tail, flags=re.IGNORECASE)
                if m_cte_from:
                    cte_name = m_cte_from.group(1)
                    m_cte_def = re.search(
                        rf"\b{re.escape(cte_name)}\s+as\s*\(\s*(select\b.*?)\bfrom\b",
                        body[:idx_outer],
                        flags=re.IGNORECASE | re.DOTALL,
                    )
                    if m_cte_def:
                        cte_sel_exprs = _split_top_level_select_exprs(m_cte_def.group(1))
                        if len(cte_sel_exprs) >= 2:
                            m_alias = re.search(
                                r"\bas\s+[`\"']?([a-zA-Z_][a-zA-Z0-9_]*)[`\"']?\s*$",
                                cte_sel_exprs[1].strip(),
                                flags=re.IGNORECASE,
                            )
                            if m_alias:
                                metric_alias = m_alias.group(1)
                                new_outer_head = f"{outer_sel_head.rstrip()}, {metric_alias}"
                                body = body[:idx_outer] + new_outer_head + " " + outer_tail
                                if not re.search(r"\border\s+by\b", outer_tail, flags=re.IGNORECASE):
                                    avg_dir = "ASC" if extract_benchmark_average_entity_intent(question or "") == "<" else "DESC"
                                    body = f"{body} ORDER BY {metric_alias} {avg_dir}"

    # Part B: Enforce LIMIT 1 OFFSET {rank_n - 1} for ordinal rank queries ('cao thứ 3', 'đứng thứ 2', etc.)
    if ord_rank is not None:
        rank_n, _ = ord_rank
        offset_val = rank_n - 1
        body_low_cur = re.sub(r"\s+", " ", body).lower()
        has_valid_offset = bool(
            re.search(rf"\blimit\s+1\s+offset\s+{offset_val}\b", body_low_cur)
            or re.search(rf"\blimit\s+{offset_val}\s*,\s*1\b", body_low_cur)
            or re.search(rf"\b(?:rn|rk|rank|thu_hang|hang|rnum|row_num)\s*=\s*{rank_n}\b", body_low_cur)
        )
        if not has_valid_offset and " order by " in body_low_cur:
            if re.search(r"\blimit\s+\d+(?:\s+offset\s+\d+)?\s*$", body, flags=re.IGNORECASE):
                body = re.sub(
                    r"\blimit\s+\d+(?:\s+offset\s+\d+)?\s*$",
                    f"LIMIT 1 OFFSET {offset_val}",
                    body,
                    flags=re.IGNORECASE,
                )
            else:
                body = f"{body} LIMIT 1 OFFSET {offset_val}"

    return f"{body};" if has_semi else body


def strip_spurious_single_day_filter(
    sql: str,
    question: str,
    analysis: QuestionAnalysis,
) -> str:
    """
    Remove an unrequested single-day equality predicate (e.g. `AND dh.ngay_ban = '2026-10-06'`)
    when an open-ended query asks about all history / catalog items without temporal constraints.
    Preserves compound OR predicates untouched.
    """
    if not sql or not isinstance(sql, str) or not analysis:
        return sql
    qn = normalize_vn_question(question or "")
    if (
        analysis.temporal_windows
        or analysis.bounded_period is not None
        or re.search(
            r"\b(?:hom nay|hnay|hom qua|hqua|ngay \d|thang \d|nam \d{4}|gan nhat|moi nhat|cuoi cung|dau tien)\b",
            qn,
        )
    ):
        return sql

    date_eq_pat = r"\b[a-zA-Z0-9_.]*(?:ngay|date|thoi_gian)[a-zA-Z0-9_]*\s*=\s*'20\d{2}-\d{2}-\d{2}'"
    has_semi = sql.rstrip().endswith(";")
    body = sql.rstrip().rstrip(";").strip()
    if "where" not in body.lower() or not re.search(date_eq_pat, body, flags=re.IGNORECASE):
        return sql

    # Only touch WHERE clauses (never SELECT CASE WHEN ...)
    def _clean_where_segment(m_seg: re.Match) -> str:
        seg = m_seg.group(0)
        seg_out = re.sub(rf"(?i)\s+\bAND\b\s+{date_eq_pat}(?!\s+\bOR\b)", "", seg)
        seg_out = re.sub(rf"(?i)(?<!\bOR\s)\b({date_eq_pat[2:]})\s+\bAND\b\s+", "", seg_out)
        seg_out = re.sub(
            rf"(?i)\bWHERE\b\s+{date_eq_pat}(?=\s*(?:\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|\bHAVING\b|;|\)|$))",
            "",
            seg_out,
        )
        return seg_out

    updated = re.sub(
        r"(?i)\bWHERE\b[\s\S]*?(?=(?:\bGROUP\s+BY\b|\bORDER\s+BY\b|\bLIMIT\b|\bHAVING\b|\bUNION\b|\)|$))",
        _clean_where_segment,
        body,
    )
    updated = re.sub(r"[ \t]{2,}", " ", updated).strip()
    updated = re.sub(r"\s+\)", ")", updated)
    return f"{updated};" if has_semi else updated


def _quote_sqlite_ident(ident: str) -> str:
    s = str(ident or "").strip()
    if " " in s or "-" in s or not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", s):
        return f'"{s}"'
    return s


def rewrite_misused_source_sheet_date_filter(sql: str, knowledge: WorkspaceKnowledge) -> str:
    """Rewrite ISO date comparisons or functions mistakenly targeting `source_sheet` onto the table's real date column."""
    if not sql or "source_sheet" not in sql.lower() or not getattr(knowledge, "table_date_ranges", None):
        return sql

    alias_to_date: Dict[str, str] = {}
    fallback_dcols: List[str] = []
    kw_stop = {"where", "group", "order", "limit", "having", "on", "join", "inner", "left", "right", "cross", "union"}
    for m in re.finditer(
        r"\b(?:from|join)\s+[`\"]?([a-zA-Z_][a-zA-Z0-9_]*)[`\"]?(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        sql,
        flags=re.IGNORECASE,
    ):
        tname = m.group(1)
        alias = m.group(2)
        if alias and alias.lower() in kw_stop:
            alias = None
        dcol = next(
            (
                k.split(".", 1)[1]
                for k in knowledge.table_date_ranges
                if k.lower().startswith(f"{tname.lower()}.")
                and not re.search(r"(?:han_?dung|het_?han|hen_?tra|ngay_?sinh)", k.split(".", 1)[1], re.I)
            ),
            None,
        )
        if not dcol:
            dcol = next(
                (k.split(".", 1)[1] for k in knowledge.table_date_ranges if k.lower().startswith(f"{tname.lower()}.")),
                None,
            )
        if dcol:
            alias_to_date[tname.lower()] = dcol
            if alias:
                alias_to_date[alias.lower()] = dcol
            if dcol not in fallback_dcols:
                fallback_dcols.append(dcol)

    default_dcol = fallback_dcols[0] if len(fallback_dcols) == 1 else next(iter(alias_to_date.values()), None)
    if not default_dcol:
        return sql

    def _resolve_dcol(prefix: str) -> str:
        p_clean = (prefix or "").rstrip(".").strip("`\"").lower()
        return alias_to_date.get(p_clean, default_dcol)

    out = sql
    out = re.sub(
        r"((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?)source_sheet\s+(BETWEEN\s+'(?:19|20)\d{2}-\d{2}(?:-\d{2})?'\s+AND\s+'(?:19|20)\d{2}-\d{2}(?:-\d{2})?')",
        lambda m: f"substr({m.group(1)}{_quote_sqlite_ident(_resolve_dcol(m.group(1)))}, 1, 10) {m.group(2)}",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?)source_sheet\s*(=|>=|<=|>|<|LIKE)\s*('(?:19|20)\d{2}-\d{2}[^']*')",
        lambda m: f"substr({m.group(1)}{_quote_sqlite_ident(_resolve_dcol(m.group(1)))}, 1, 10) {m.group(2)} {m.group(3)}",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"strftime\s*\(\s*('[^']+')\s*,\s*((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?)source_sheet\s*\)",
        lambda m: f"strftime({m.group(1)}, substr({m.group(2)}{_quote_sqlite_ident(_resolve_dcol(m.group(2)))}, 1, 10))",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"substr\s*\(\s*((?:[a-zA-Z_][a-zA-Z0-9_]*\.)?)source_sheet\s*,\s*1\s*,\s*(7|10)\s*\)",
        lambda m: f"substr({m.group(1)}{_quote_sqlite_ident(_resolve_dcol(m.group(1)))}, 1, {m.group(2)})",
        out,
        flags=re.IGNORECASE,
    )
    return out


_ALLOW_NET_NEGATIVE_RE = re.compile(
    r"\b(?:rong|net|chenh\s+lech|thu\s+tru\s+chi|chi\s+tru\s+thu|can\s+doi|con\s+du|de\s+danh|"
    r"lai\s+lo|loi\s+nhuan|lai\s+gop|lai\s+rong|thieu\s+hut|tham\s+hut|tang\s+giam|"
    r"bien\s+dong\s+rong|thay\s+doi|am\b|duong\s+hay\s+am|du\s+hay\s+thieu)\b",
    re.IGNORECASE,
)


def _allows_negative_net_result(qn: str) -> bool:
    """Return True only when the question explicitly asks for a signed net/delta/balance/profit-or-loss metric."""
    if not qn:
        return False
    return bool(
        _ALLOW_NET_NEGATIVE_RE.search(qn)
        or re.search(r"\b(?:thu\s+chi|dong\s+tien)\b", qn)
        or (re.search(r"\blo\b", qn) and re.search(r"\b(?:lai|ban|kinh\s+doanh|doanh\s+thu|thang|nam)\b", qn))
    )

