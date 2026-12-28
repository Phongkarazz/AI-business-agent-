from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def build_extreme_comparison_sql_spec(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
) -> Optional[Dict[str, Any]]:
    """Build deterministic CTE SQL + metadata for extreme comparison queries (highest vs lowest + diff)."""
    if not analysis.extreme_comparison or not knowledge or not getattr(knowledge, "workspace", None):
        return None
    tables_dict = getattr(knowledge.workspace, "tables", None) or {}
    if not tables_dict:
        return None

    top_n, bottom_n, wants_diff = analysis.extreme_comparison
    qn = normalize_vn_question(normalize_nfc(question or ""))

    # 1. Pick primary fact table
    tables_list = list(tables_dict.values())
    wants_import = bool(re.search(r"\b(?:nhap|phieu nhap|gia nhap|tien nhap|nha cung cap|ncc)\b", qn))
    fact_profile = None
    if wants_import:
        for tp in tables_list:
            tlow = tp.table_name.lower()
            cols_l = {getattr(c, "sql_name", str(c)).lower() for c in tp.columns}
            if re.search(r"(?:phieu_?nhap|nhap_?hang)", tlow) or ("gia_nhap" in cols_l and "nha_cung_cap" in cols_l):
                fact_profile = tp
                break
    if fact_profile is None and getattr(knowledge, "order_status_targets", None):
        for tgt in knowledge.order_status_targets:
            tname = tgt.get("table", "")
            for tp in tables_list:
                if tp.table_name.lower() == tname.lower():
                    fact_profile = tp
                    break
            if fact_profile is not None:
                break
    if fact_profile is None:
        money_pats = re.compile(r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien_?hang|amount|sales|revenue|salary|luong|chi_?phi|tien)", re.IGNORECASE)
        fact_profile = max(
            tables_list,
            key=lambda tp: (
                any(money_pats.search(getattr(c, "sql_name", str(c))) for c in tp.columns),
                int(getattr(tp, "row_count", 0) or 0),
            ),
        )

    fact_cols = [getattr(c, "sql_name", str(c)) for c in fact_profile.columns]
    fact_cols_low = {c.lower(): c for c in fact_cols}

    # 2. Pick metric expression on fact table
    asks_qty = bool(re.search(r"\b(?:so luong|sl\b|so hop|so chai|so goi|so vien|ban chay)\b", qn))
    asks_money = bool(re.search(r"\b(?:doanh thu|doanh so|tien|gia tri|cong no|revenue|sales|amount)\b", qn))
    asks_debt = bool(re.search(r"\b(?:cong no|con no|con thieu|chua tra|\bno\b)\b", qn))

    money_priority = (
        "doanh_thu", "doanhthu", "thanh_tien", "thanhtien", "tong_tien", "tongtien",
        "tien_hang", "tienhang", "tien_cam", "tong_doanh_thu", "revenue", "total_revenue",
        "sales", "total_sales", "amount", "total_amount", "gia_tri", "profit",
        "loi_nhuan", "salary", "chi_phi", "so_tien", "sotien", "st_vnd",
    )
    qty_priority = ("so_luong_nhap", "so_luong", "soluong", "sl", "qty", "quantity", "so_hop", "boxes")
    debt_priority = ("con_no", "cong_no", "chua_tra", "con_thieu", "debt")

    money_col = next((fact_cols_low[k] for k in money_priority if k in fact_cols_low), None)
    if money_col is None:
        money_col = next(
            (c for c in fact_cols if re.search(r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien_?hang|revenue|sales|amount|profit|salary|so_?tien|st_?vnd)", c.lower()) and not re.search(r"(?:pct|ratio|ty_le)", c.lower())),
            None,
        )
    qty_col = next((fact_cols_low[k] for k in qty_priority if k in fact_cols_low), None)
    debt_col = next((fact_cols_low[k] for k in debt_priority if k in fact_cols_low), None)
    paid_col = next((fact_cols_low[k] for k in ("da_thanh_toan", "da_tra", "da_thu") if k in fact_cols_low), None)

    is_money_metric = True
    signed_where_cond: Optional[str] = None
    if wants_import and ("gia_nhap" in fact_cols_low) and qty_col and not (asks_qty and not asks_money):
        pcol = fact_cols_low["gia_nhap"]
        metric_expr = f"ROUND_HALF_UP(SUM(f.{qty_col} * f.{pcol}), 0)"
        metric_alias = "tong_tien_nhap"
    elif asks_debt:
        if debt_col:
            metric_expr = f"ROUND_HALF_UP(SUM(f.{debt_col}), 0)"
            metric_alias = "tong_cong_no"
        elif "tong_tien" in fact_cols_low and paid_col:
            tcol = fact_cols_low["tong_tien"]
            metric_expr = f"ROUND_HALF_UP(SUM(f.{tcol} - COALESCE(f.{paid_col}, 0)), 0)"
            metric_alias = "tong_cong_no"
        elif money_col:
            metric_expr = f"ROUND_HALF_UP(SUM(f.{money_col}), 0)"
            metric_alias = "tong_cong_no"
        else:
            return None
    elif asks_qty and not asks_money and qty_col:
        metric_expr = f"ROUND_HALF_UP(SUM(f.{qty_col}), 0)"
        metric_alias = "tong_so_luong"
        is_money_metric = False
    elif money_col:
        raw_sum, signed_where_cond, metric_alias = resolve_signed_metric_sql(
            fact_profile.table_name,
            money_col,
            "f.",
            qn,
            knowledge,
            default_alias="tong_doanh_thu",
            question_raw=question,
        )
        metric_expr = f"ROUND_HALF_UP({raw_sum}, 0)"
    elif qty_col:
        metric_expr = f"ROUND_HALF_UP(SUM(f.{qty_col}), 0)"
        metric_alias = "tong_so_luong"
        is_money_metric = False
    else:
        num_cands = [
            c for c in fact_profile.columns
            if getattr(c, "inferred_type", "") in ("integer", "real", "number", "float", "numeric")
            and not re.match(r"^(?:ma_|id$)|_id$", getattr(c, "sql_name", str(c)).lower())
        ]
        if not num_cands:
            return None
        ncol = getattr(num_cands[0], "sql_name", str(num_cands[0]))
        metric_expr = f"ROUND_HALF_UP(SUM(f.{ncol}), 0)"
        metric_alias = f"tong_{ncol.lower()}"
        is_money_metric = False

    # 3. Pick grouping dimension (supporting JOIN to companion lookup table like danhmucmon.nhom_mon)
    candidate_tables: List[Tuple[Any, Optional[str]]] = [(fact_profile, None)]
    for tp in tables_list:
        if tp.table_name == fact_profile.table_name:
            continue
        jk = _find_join_key(fact_profile, tp)
        if jk:
            candidate_tables.append((tp, jk))

    def _find_dim_by_regex(pat: str) -> Optional[Tuple[Any, str, Optional[str]]]:
        rx = re.compile(pat, re.IGNORECASE)
        for tp, jk in candidate_tables:
            for col in tp.columns:
                cname = getattr(col, "sql_name", str(col))
                if rx.search(cname.lower()):
                    return tp, cname, jk
        return None

    dim_pick: Optional[Tuple[Any, str, Optional[str]]] = None
    explicit_dim_rules = (
        (r"\bnhom\s+mon\b", r"^nhom_?mon$"),
        (r"\b(?:nhom\s+thuoc|loai\s+thuoc)\b", r"^(?:nhom|loai)_?thuoc$"),
        (r"\b(?:nhom\s+hang|danh\s+muc|category)\b", r"^(?:nhom_?hang|danh_?muc|category|categoryname)$"),
        (r"\bkenh\b", r"^(?:kenh_?ban|kenh|channel)$"),
        (r"\b(?:nha\s+cung\s+cap|ncc)\b", r"^(?:nha_?cung_?cap|ten_?ncc|supplier|companyname)$"),
        (r"\bkhach(?:\s+hang)?\b", r"^(?:ten_?khach_?hang|ten_?khach|khach_?hang|ten_?kh|ho_?va_?ten|customer|companyname)$"),
        (r"\bthuoc\b", r"^(?:ten_?thuoc|thuoc)$"),
        (r"\bmon\b", r"^(?:ten_?mon|mon_?cam|mon)$"),
        (r"\bvat\s+lieu\b", r"^(?:ten_?vl|vat_?lieu)$"),
        (r"\b(?:san\s+pham|mat\s+hang|hang\s+hoa)\b", r"^(?:ten_?thuoc|ten_?mon|mon_?cam|ten_?vl|vat_?lieu|ten_?hang|ten_?sp|san_?pham|productname|product)$"),
        (r"\bnhan\s+vien\b", r"^(?:ten_?nhan_?vien|nhan_?vien|salesperson|employee)$"),
        (r"\bdon\s+vi\b", r"^(?:don_?vi|don_?vi_?tinh)$"),
        (r"\bngay\b", r"^(?:ngay_?gd|ngay_?ban|ngay_?dat|ngay_?nhap|ngay|orderdate)$"),
    )
    for q_pat, c_pat in explicit_dim_rules:
        if re.search(q_pat, qn):
            dim_pick = _find_dim_by_regex(c_pat)
            if dim_pick is not None:
                break

    if dim_pick is None:
        # Generic group/category column first (e.g. nhom_mon on cafe_pho_viet), then primary entity column on fact table
        dim_pick = _find_dim_by_regex(
            r"^(?:nhom_?mon|nhom_?thuoc|nhom_?hang|nhom_?sp|danh_?muc|danhmuc|loai_?mon|loai_?thuoc|loai_?hang|category|categoryname|team|dept_?name|department)$"
        )
    if dim_pick is None:
        dim_pick = _find_dim_by_regex(
            r"^(?:ten_?thuoc|ten_?mon|mon_?cam|vat_?lieu|ten_?vl|ten_?hang|ten_?sp|san_?pham|productname|product)$"
        )
    if dim_pick is None:
        dim_pick = _find_dim_by_regex(
            r"^(?:ten_?khach_?hang|ten_?khach|khach_?hang|kenh_?ban|nha_?cung_?cap)$"
        )
    if dim_pick is None:
        for tp, jk in candidate_tables:
            for col in tp.columns:
                cname = getattr(col, "sql_name", str(col))
                cl = cname.lower()
                if getattr(col, "inferred_type", "text") == "text" and not re.match(
                    r"^(?:ma_|id$|so_?(?:bn|hd|phieu|don|ct)$|trang_?thai|status|ngay|date|ghi_?chu|note)", cl
                ):
                    dim_pick = (tp, cname, jk)
                    break
            if dim_pick is not None:
                break

    if dim_pick is None:
        return None

    dim_tbl, dim_col, join_key = dim_pick
    fact_ref = _quote_sqlite_ident(fact_profile.table_name)
    if dim_tbl.table_name == fact_profile.table_name:
        dim_expr = f"f.{dim_col}"
        join_sql = ""
    else:
        dim_expr = f"d.{dim_col}"
        join_sql = f"\n    JOIN {_quote_sqlite_ident(dim_tbl.table_name)} d ON f.{join_key} = d.{join_key}"

    # 4. Build safe WHERE predicates (status exclusion + signed cashflow direction + bounded temporal filter + non-empty group)
    where_conds: List[str] = []
    if signed_where_cond:
        where_conds.append(signed_where_cond)
    if not _Q_ALLOW_ALL_STATUS_RE.search(qn) and getattr(knowledge, "order_status_targets", None):
        for tgt in knowledge.order_status_targets:
            if tgt.get("table", "").lower() == fact_profile.table_name.lower():
                vfilt = tgt.get("valid_filter") or ""
                scol = tgt.get("status_col") or ""
                if vfilt and scol:
                    where_conds.append(re.sub(rf"\b{re.escape(scol)}\b", f"f.{scol}", vfilt, flags=re.IGNORECASE))
                break

    if analysis.bounded_period is not None:
        dcol = next(
            (c for c in fact_cols if re.search(r"^(?:ngay_?gd|ngay_?ban|ngay_?dat|ngay_?nhap|ngay|orderdate|date)$", c.lower())),
            None,
        )
        if dcol:
            w_start, w_end = analysis.bounded_period
            where_conds.append(f"f.{dcol} BETWEEN '{w_start}' AND '{w_end}'")

    where_conds.append(f"{dim_expr} IS NOT NULL")
    where_conds.append(f"TRIM(CAST({dim_expr} AS TEXT)) != ''")
    where_sql = f"\n    WHERE {' AND '.join(where_conds)}"

    high_lbl = "Cao nhất" if top_n == 1 else f"Top {top_n} Cao nhất"
    low_lbl = "Thấp nhất" if bottom_n == 1 else f"Top {bottom_n} Thấp nhất"

    diff_ranked_line = (
        f",\n        ROUND_HALF_UP(MAX({metric_alias}) OVER () - MIN({metric_alias}) OVER (), 0) AS chenh_lech_cao_thap"
        if wants_diff
        else ""
    )
    diff_outer_line = ",\n    chenh_lech_cao_thap" if wants_diff else ""

    suggested_sql = (
        f"WITH grouped AS (\n"
        f"    SELECT {dim_expr} AS {dim_col}, {metric_expr} AS {metric_alias}\n"
        f"    FROM {fact_ref} f{join_sql}{where_sql}\n"
        f"    GROUP BY {dim_expr}\n"
        f"),\n"
        f"ranked AS (\n"
        f"    SELECT\n"
        f"        {dim_col},\n"
        f"        {metric_alias},\n"
        f"        ROW_NUMBER() OVER (ORDER BY {metric_alias} DESC, {dim_col} ASC) AS rn_high,\n"
        f"        ROW_NUMBER() OVER (ORDER BY {metric_alias} ASC, {dim_col} DESC) AS rn_low{diff_ranked_line}\n"
        f"    FROM grouped\n"
        f")\n"
        f"SELECT\n"
        f"    {dim_col},\n"
        f"    CASE WHEN rn_high <= {top_n} THEN '{high_lbl}' ELSE '{low_lbl}' END AS nhom_xep_hang,\n"
        f"    {metric_alias}{diff_outer_line}\n"
        f"FROM ranked\n"
        f"WHERE rn_high <= {top_n} OR rn_low <= {bottom_n}\n"
        f"ORDER BY {metric_alias} DESC, rn_high ASC;"
    )

    return {
        "fact_table": fact_profile.table_name,
        "dim_table": dim_tbl.table_name,
        "dim_col": dim_col,
        "metric_alias": metric_alias,
        "is_money": is_money_metric,
        "top_n": top_n,
        "bottom_n": bottom_n,
        "wants_diff": wants_diff,
        "suggested_sql": suggested_sql,
    }


def build_benchmark_average_entity_sql_spec(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
) -> Optional[Dict[str, Any]]:
    """
    Build deterministic CTE SQL + metadata for queries asking which entities (medicines, dishes, products,
    materials, customers, channels, categories) have a total metric above ('>') or below ('<') the entity-level average.
    Always selects BOTH the entity name column AND the aggregated metric column.
    """
    cmp_op = extract_benchmark_average_entity_intent(question)
    if not cmp_op or not knowledge or not getattr(knowledge, "workspace", None):
        return None

    # Reuse the schema/table/dimension/metric resolution from build_extreme_comparison_sql_spec via a temp analysis
    tmp_analysis = QuestionAnalysis(
        expected_type=analysis.expected_type,
        date_granularity=analysis.date_granularity,
        money_like=analysis.money_like,
        bounded_period=analysis.bounded_period,
        extreme_comparison=(1, 1, False),
    )
    base_spec = build_extreme_comparison_sql_spec(question, knowledge, tmp_analysis)
    if not base_spec or not base_spec.get("suggested_sql"):
        return None

    # Extract the `WITH grouped AS (...)` CTE block from base_spec["suggested_sql"]
    base_sql = str(base_spec["suggested_sql"])
    m_grouped = re.search(r"^(WITH\s+grouped\s+AS\s*\(\s*SELECT.*?\bGROUP\s+BY\s+[^\n]+\n\))", base_sql, flags=re.IGNORECASE | re.DOTALL)
    if not m_grouped:
        return None

    grouped_cte = m_grouped.group(1)
    dim_col = base_spec["dim_col"]
    metric_alias = base_spec["metric_alias"]
    order_dir = "DESC" if cmp_op == ">" else "ASC"

    suggested_sql = (
        f"{grouped_cte}\n"
        f"SELECT\n"
        f"    {dim_col},\n"
        f"    {metric_alias}\n"
        f"FROM grouped\n"
        f"WHERE {metric_alias} {cmp_op} (SELECT AVG({metric_alias}) FROM grouped)\n"
        f"ORDER BY {metric_alias} {order_dir}, {dim_col} ASC;"
    )

    return {
        "fact_table": base_spec["fact_table"],
        "dim_table": base_spec["dim_table"],
        "dim_col": dim_col,
        "metric_alias": metric_alias,
        "is_money": base_spec["is_money"],
        "cmp_op": cmp_op,
        "suggested_sql": suggested_sql,
    }

