from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def build_time_series_or_period_ranking_sql_spec(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
) -> Optional[Dict[str, Any]]:
    """
    Build deterministic SQL + metadata for daily/monthly/yearly time-series trend queries
    and peak/lowest single-day/month queries (avoiding missing aggregates or `source_sheet` date errors).
    """
    if not knowledge or not getattr(knowledge, "workspace", None):
        return None
    if getattr(analysis, "extreme_comparison", None) is not None:
        return None
    tables_dict = getattr(knowledge.workspace, "tables", None) or {}
    if not tables_dict:
        return None

    q_nfc = normalize_nfc(question or "")
    qn = normalize_vn_question(q_nfc)
    if not qn:
        return None
    if re.search(r"\b(?:so\s+voi|cung\s+ky|tang\s+truong|ty\s+le|ti\s+le|phan\s+tram|trung\s+binh\s+moi|binh\s+quan\s+moi)\b", qn):
        return None

    m_trend = re.search(
        r"(?:\b(?:xu\s+huong|dien\s+bien|bien\s+dong|bieu\s+do)\b[^?]*\btheo\s+(?:tung\s+|moi\s+|cac\s+)?(ngay|thang|nam)\b"
        r"|\btheo\s+tung\s+(ngay|thang|nam)\b)",
        qn,
    )
    m_peak = re.search(
        r"\b(ngay|hom|bua|thang)\s+nao\b[^?]*\b(cao\s+nhat|lon\s+nhat|nhieu\s+nhat|dat\s+nhat|tot\s+nhat|thap\s+nhat|it\s+nhat|nho\s+nhat|kem\s+nhat|vang\s+nhat)\b",
        qn,
    )
    if analysis.expected_type == "date" and m_peak:
        mode = "peak_period"
        gran = "month" if (m_peak.group(1) == "thang" or analysis.date_granularity == "month") else "day"
        sort_dir = "ASC" if re.search(r"(?:thap|it|nho|kem|vang)", m_peak.group(2)) else "DESC"
    elif analysis.expected_type == "table" and m_trend:
        mode = "trend"
        g_tok = m_trend.group(1) or m_trend.group(2)
        gran = "month" if g_tok == "thang" else ("year" if g_tok == "nam" else "day")
        sort_dir = "ASC"
    else:
        return None

    wants_import = bool(re.search(r"\b(?:nhap|phieu\s+nhap|gia\s+nhap|tien\s+nhap|gia\s+tri\s+nhap)\b", qn))
    wants_expense = bool(re.search(r"\b(?:chi\s+phi|tien\s+chi|khoan\s+chi)\b", qn))
    wants_orders = bool(re.search(r"\b(?:so\s+don|so\s+luot|so\s+hoa\s+don|so\s+phieu|bao\s+nhieu\s+don|may\s+don)\b", qn))
    wants_qty = bool(re.search(r"\b(?:so\s+luong|sl\b|so\s+hop|so\s+chai|so\s+goi|so\s+vien)\b", qn))
    wants_money = bool(
        re.search(
            r"\b(?:doanh\s+thu|doanh\s+so|thanh\s+tien|tong\s+tien|tien\s+dich\s+vu|tien\s+hang|tien\s+thue|tien\s+nhap|chi\s+phi|gia\s+tri|tien)\b",
            qn,
        )
    )

    matched_filters: List[Tuple[str, str, str]] = []
    seen_fp: set = set()
    for ent_tbl, ent_col, ent_val in entity_matches or ():
        if ent_tbl not in tables_dict:
            continue
        val_norm = norm_vn(str(ent_val or ""))
        if len(val_norm) < 2 or val_norm == norm_vn(ent_col):
            continue
        if not re.search(rf"(?<![a-z0-9]){re.escape(val_norm)}(?![a-z0-9])", qn):
            continue
        pk = (ent_tbl, ent_col.lower())
        if pk not in seen_fp:
            seen_fp.add(pk)
            matched_filters.append((ent_tbl, ent_col, str(ent_val)))

    tables_list = [tp for tp in tables_dict.values() if int(getattr(tp, "row_count", 0) or 0) > 0]
    if not tables_list:
        return None

    date_ranges = getattr(knowledge, "table_date_ranges", None) or {}
    tx_names_low = {t["table"].lower(): t for t in (getattr(knowledge, "order_status_targets", None) or [])}
    money_priority = (
        "doanh_thu", "doanhthu", "thanh_tien", "thanhtien", "tong_tien", "tongtien",
        "tien_hang", "tienhang", "tong_doanh_thu", "revenue", "total_revenue",
        "sales", "total_sales", "amount", "total_amount", "gia_tri",
        "tien_dich_vu", "tien_thue", "tien_phong", "t_tien", "tong_bill", "so_tien", "sotien", "st_vnd", "tien",
    )
    qty_priority = ("so_luong_nhap", "so_luong", "soluong", "sl", "qty", "quantity", "so_hop", "boxes")

    def _pick_table_date_col(tp: Any) -> Optional[str]:
        tname = tp.table_name
        tgt = tx_names_low.get(tname.lower()) or {}
        if tgt.get("date_col") and f"{tname}.{tgt['date_col']}" in date_ranges:
            return str(tgt["date_col"])
        for k, _ in date_ranges.items():
            if k.startswith(f"{tname}."):
                c = k.split(".", 1)[1]
                if not re.search(r"(?:han_?dung|het_?han|hen_?tra|ngay_?sinh)", c, re.I):
                    return c
        for cp in tp.columns:
            cn = getattr(cp, "sql_name", str(cp))
            if re.search(r"^(?:ngay_?gd|ngay_?ban|ngay_?dat|ngay_?nhap|ngay|orderdate|date)$", cn.lower()):
                return cn
        return None

    best_fact = None
    best_dcol = None
    best_score = -10**9
    for tp in tables_list:
        dcol = _pick_table_date_col(tp)
        if not dcol:
            continue
        tlow = tp.table_name.lower()
        t_norm_sp = norm_vn(tp.table_name.replace("_", " "))
        cols_l = {getattr(c, "sql_name", str(c)).lower() for c in tp.columns}
        has_money = any(m in cols_l for m in money_priority) or any("chi" in c and "phi" in c for c in cols_l)
        sc = 0
        if _question_mentions_table(tp, q_nfc, qn):
            sc += 150
        if not wants_import and re.search(r"^(?:danh_?(?:sach|ba|muc)|dm_|bang_?gia|quy_?doi|ton_?kho|lich_?hen|the_?lieu)", tlow):
            sc -= 60
        if wants_import and (re.search(r"(?:phieu_?nhap|nhap_?hang)", tlow) or ("gia_nhap" in cols_l and "nha_cung_cap" in cols_l)):
            sc += 120
        elif wants_expense and re.search(r"(?:chi_?phi|so_?chi|sothuchi)", tlow):
            sc += 120
        elif not wants_import and not wants_expense and tlow in tx_names_low:
            sc += 100
        elif not wants_import and has_money:
            sc += 75
        if any(f_tbl == tp.table_name for f_tbl, _, _ in matched_filters):
            sc += 40
        for q_col_pat, c_col_pat in (
            (r"\bdich\s+vu\b", r"^(?:ten_?dich_?vu|dich_?vu)$"),
            (r"\bkhoan\s+chi\b", r"^khoan_?chi$"),
            (r"\bnguon\s+thu\b", r"^nguon_?thu$"),
            (r"\bthuoc\b", r"^(?:ten_?thuoc|thuoc)$"),
            (r"\bmon\b", r"^(?:ten_?mon|mon)$"),
            (r"\bvat\s+lieu\b", r"^(?:ten_?vl|ten_?vat_?lieu|vat_?lieu)$"),
        ):
            if re.search(q_col_pat, qn) and any(re.search(c_col_pat, c) for c in cols_l):
                sc += 90
                break
        if has_money or wants_orders or wants_qty:
            sc += 25
        if sc > best_score:
            best_score = sc
            best_fact = tp
            best_dcol = dcol

    if best_fact is None or not best_dcol:
        return None

    fact_cols = [getattr(c, "sql_name", str(c)) for c in best_fact.columns]
    fact_cols_low = {c.lower(): c for c in fact_cols}
    money_col = next((fact_cols_low[k] for k in money_priority if k in fact_cols_low), None)
    if money_col is None:
        money_col = next(
            (
                c for c in fact_cols
                if re.search(r"(?:doanh_?thu|thanh_?tien|tong_?tien|so_?tien|st_?vnd|tien|chi_?phi|revenue|sales|amount)", c.lower())
                and not re.search(r"(?:pct|ratio|ty_le|gia_nhap)", c.lower())
            ),
            None,
        )
    qty_col = next((fact_cols_low[k] for k in qty_priority if k in fact_cols_low), None)
    price_col = fact_cols_low.get("don_gia") or fact_cols_low.get("gia_ban") or fact_cols_low.get("gia")
    order_id_col = (tx_names_low.get(best_fact.table_name.lower()) or {}).get("order_id_col")

    raw_metric_expr = None
    metric_expr = None
    metric_alias = None
    signed_where_cond: Optional[str] = None
    if wants_import and "gia_nhap" in fact_cols_low and qty_col and not (wants_qty and not wants_money):
        pcol = fact_cols_low["gia_nhap"]
        raw_metric_expr = f"SUM(f.{_quote_sqlite_ident(qty_col)} * f.{_quote_sqlite_ident(pcol)})"
        metric_expr = f"ROUND_HALF_UP({raw_metric_expr}, 0)"
        metric_alias = "tong_tien_nhap"
    elif wants_orders and not wants_money:
        raw_metric_expr = (
            f"COUNT(DISTINCT f.{_quote_sqlite_ident(order_id_col)})"
            if order_id_col
            else "COUNT(*)"
        )
        metric_expr = raw_metric_expr
        metric_alias = "so_don"
    elif wants_qty and not wants_money and qty_col:
        raw_metric_expr = f"SUM(f.{_quote_sqlite_ident(qty_col)})"
        metric_expr = f"ROUND_HALF_UP({raw_metric_expr}, 0)"
        metric_alias = "tong_so_luong"
    elif money_col:
        raw_metric_expr, signed_where_cond, metric_alias = resolve_signed_metric_sql(
            best_fact.table_name,
            money_col,
            "f.",
            qn,
            knowledge,
            default_alias="tong_chi_phi" if wants_expense else ("tong_tien_nhap" if wants_import else "tong_doanh_thu"),
            question_raw=question,
        )
        metric_expr = f"ROUND_HALF_UP({raw_metric_expr}, 0)"
    elif qty_col and price_col:
        raw_metric_expr = f"SUM(f.{_quote_sqlite_ident(qty_col)} * f.{_quote_sqlite_ident(price_col)})"
        metric_expr = f"ROUND_HALF_UP({raw_metric_expr}, 0)"
        metric_alias = "tong_doanh_thu"
    elif qty_col:
        raw_metric_expr = f"SUM(f.{_quote_sqlite_ident(qty_col)})"
        metric_expr = f"ROUND_HALF_UP({raw_metric_expr}, 0)"
        metric_alias = "tong_so_luong"

    if not metric_expr or not raw_metric_expr or not metric_alias:
        return None

    dcol_q = _quote_sqlite_ident(best_dcol)
    if gran == "month":
        period_expr, period_alias = f"substr(f.{dcol_q}, 1, 7)", "thang"
    elif gran == "year":
        period_expr, period_alias = f"substr(f.{dcol_q}, 1, 4)", "nam"
    else:
        period_expr, period_alias = f"substr(f.{dcol_q}, 1, 10)", "ngay"

    where_conds: List[str] = [
        f"f.{dcol_q} IS NOT NULL",
        f"TRIM(CAST(f.{dcol_q} AS TEXT)) != ''",
    ]
    if signed_where_cond:
        where_conds.append(signed_where_cond)
    joined_clauses = ""
    next_alias_idx = 1
    joined_tbls: Dict[str, str] = {}
    for f_tbl, f_col, f_val in matched_filters:
        esc_val = str(f_val).replace("'", "''")
        if f_tbl == best_fact.table_name:
            where_conds.append(f"NORM_VN(f.{_quote_sqlite_ident(f_col)}) = NORM_VN('{esc_val}')")
        else:
            f_tp = tables_dict.get(f_tbl)
            j_info = _resolve_fact_dim_join(best_fact, f_tp, knowledge.join_graph or ()) if f_tp is not None else None
            if not j_info:
                continue
            if f_tbl not in joined_tbls:
                t_alias = f"d{next_alias_idx}"
                next_alias_idx += 1
                joined_tbls[f_tbl] = t_alias
                f_jk, d_jk, use_norm = j_info
                on_expr = (
                    f"NORM_VN(f.{_quote_sqlite_ident(f_jk)}) = NORM_VN({t_alias}.{_quote_sqlite_ident(d_jk)})"
                    if use_norm
                    else f"f.{_quote_sqlite_ident(f_jk)} = {t_alias}.{_quote_sqlite_ident(d_jk)}"
                )
                joined_clauses += f"\nJOIN {_quote_sqlite_ident(f_tbl)} {t_alias} ON {on_expr}"
            else:
                t_alias = joined_tbls[f_tbl]
            where_conds.append(f"NORM_VN({t_alias}.{_quote_sqlite_ident(f_col)}) = NORM_VN('{esc_val}')")

    if not _Q_ALLOW_ALL_STATUS_RE.search(qn):
        tgt = tx_names_low.get(best_fact.table_name.lower())
        if tgt and tgt.get("valid_filter") and tgt.get("status_col"):
            scol = tgt["status_col"]
            where_conds.append(re.sub(rf"\b{re.escape(scol)}\b", f"f.{scol}", tgt["valid_filter"], flags=re.IGNORECASE))

    eff_bounded = analysis.bounded_period
    if eff_bounded is None:
        _, _, eff_bounded, _ = extract_temporal_context(
            question, getattr(knowledge, "data_max_date", None) or "2026-12-31", None
        )
    if eff_bounded is not None:
        w_start, w_end = eff_bounded
        if w_start and w_start != "0001-01-01":
            where_conds.append(f"substr(f.{dcol_q}, 1, 10) BETWEEN '{w_start}' AND '{w_end}'")
        elif w_end:
            where_conds.append(f"substr(f.{dcol_q}, 1, 10) <= '{w_end}'")

    fact_ref = _quote_sqlite_ident(best_fact.table_name)
    where_sql = f"\nWHERE {' AND '.join(where_conds)}"
    if mode == "peak_period":
        order_sql = f"{raw_metric_expr} {sort_dir}, {period_alias} ASC\nLIMIT 1;"
    else:
        order_sql = f"{period_alias} ASC;"

    suggested_sql = (
        f"SELECT {period_expr} AS {period_alias}, {metric_expr} AS {metric_alias}\n"
        f"FROM {fact_ref} f{joined_clauses}{where_sql}\n"
        f"GROUP BY {period_expr}\n"
        f"ORDER BY {order_sql}"
    )
    return {
        "mode": mode,
        "fact_table": best_fact.table_name,
        "date_col": best_dcol,
        "period_alias": period_alias,
        "metric_alias": metric_alias,
        "suggested_sql": suggested_sql,
    }


def format_effective_temporal_summary(
    temporal_summary: str,
    as_of_date: str,
    analysis: QuestionAnalysis,
) -> str:
    """Ensure open-ended questions explicitly forbid spurious today-only date filters in initial & repair prompts."""
    if not analysis.temporal_windows and analysis.bounded_period is None:
        base = (temporal_summary or "").strip()
        extra = (
            f"- Câu hỏi KHÔNG giới hạn ngày cụ thể -> tính trên TOÀN BỘ LỊCH SỬ đến hết `{as_of_date}`, "
            f"TUYỆT ĐỐI KHÔNG tự lọc `ngay = '{as_of_date}'`."
        )
        return f"{base}\n{extra}".strip() if base else extra
    return temporal_summary

