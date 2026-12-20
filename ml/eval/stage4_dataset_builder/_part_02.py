from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

def generate_candidate_sqls_for_question(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]],
    roles: ShopSchemaRoles,
) -> List[str]:
    """Generate schema-driven SQL candidates to match ground-truth answers under official PA."""
    qn = normalize_vn_question(question)
    cands: List[str] = []

    # 1. Include deterministic specs first when applicable
    if analysis.extreme_comparison is not None:
        sp = build_extreme_comparison_sql_spec(question, knowledge, analysis)
        if sp and sp.get("suggested_sql"):
            cands.append(sp["suggested_sql"])
    if extract_benchmark_average_entity_intent(question) is not None:
        sp = build_benchmark_average_entity_sql_spec(question, knowledge, analysis)
        if sp and sp.get("suggested_sql"):
            cands.append(sp["suggested_sql"])
    sp_em = build_entity_and_metric_listing_sql_spec(question, knowledge, analysis, entity_matches)
    if sp_em and sp_em.get("suggested_sql"):
        cands.append(sp_em["suggested_sql"])
    sp_cat = build_catalog_listing_sql_spec(question, knowledge, analysis, entity_matches)
    if sp_cat and sp_cat.get("suggested_sql"):
        cands.append(sp_cat["suggested_sql"])

    if not roles.sales_table:
        return cands

    bounded = analysis.bounded_period
    st_tbl = roles.sales_table
    amt_c = roles.amount_col
    qty_c = roles.qty_col

    # Collect matching entity predicates from entity_matches
    matched_item_vals = [
        (t, c, v)
        for t, c, v in entity_matches
        if re.search(r"(?:ten_?(?:sp|hang|mon|thuoc|vat_?lieu)|san_?pham|chi_?tiet)", c, re.I)
    ]
    matched_cat_vals = [
        (t, c, v)
        for t, c, v in entity_matches
        if re.search(r"(?:nhom|danh_?muc|loai|hoat_?chat|phan_?loai)", c, re.I)
    ]
    matched_chan_vals = [
        (t, c, v)
        for t, c, v in entity_matches
        if re.search(r"(?:kenh|channel|nguon_?don)", c, re.I)
    ]
    matched_cust_grp = [
        (t, c, v)
        for t, c, v in entity_matches
        if re.search(r"(?:nhom_?kh|doi_?tuong_?kh|hang|loai_?kh)", c, re.I)
    ]

    # Case A: Cancel / Return % rate
    if analysis.expected_type == "percent" and re.search(r"\b(?:huy|tra\s+hang|hoan\s+tra)\b", qn):
        bad_vals = list(roles.cancelled_values) if "huy" in qn and "tra" not in qn else list(roles.cancelled_values + roles.returned_values)
        if not bad_vals:
            bad_vals = ["Đã hủy đơn", "hủy", "cancelled"]
        base_tbl = roles.sales_header_table or st_tbl
        b_cols = [c.sql_name for c in knowledge.workspace.tables[base_tbl].columns]
        sc = roles.sales_header_status_col or roles.sales_status_col or _pick_first_col(b_cols, [r"trang_?thai|tinh_?trang"])
        dc = roles.sales_header_date_col or roles.sales_date_col or _pick_first_col(b_cols, [r"ngay|thoi_?gian"])
        oid = roles.sales_header_key or roles.sales_order_id_col
        if sc:
            in_vals = ", ".join(repr(v) for v in bad_vals)
            cnt_num = (
                f"COUNT(DISTINCT CASE WHEN {sc} IN ({in_vals}) THEN {_qident(oid)} END)"
                if oid
                else f"SUM(CASE WHEN {sc} IN ({in_vals}) THEN 1 ELSE 0 END)"
            )
            cnt_den = f"NULLIF(COUNT(DISTINCT {_qident(oid)}), 0)" if oid else "NULLIF(COUNT(*), 0)"
            w_d = f"\nWHERE {_date_clause(_qident(dc), bounded[0], bounded[1])}" if (bounded and dc) else ""
            cands.append(f"SELECT ROUND_HALF_UP({cnt_num} * 100.0 / {cnt_den}, 2) AS ty_le_pct\nFROM {_qident(base_tbl)}{w_d};")

    # Case B: Growth/Change % between 2 temporal windows
    if analysis.expected_type == "percent" and len(analysis.temporal_windows) >= 2 and amt_c:
        (_, s1, e1), (_, s2, e2) = analysis.temporal_windows[0], analysis.temporal_windows[1]
        from_s, wheres_s, d_expr, _ = _build_sales_from_and_where(roles, None, include_valid_status=True)
        if d_expr:
            w_sql = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
            amt_expr = f"f.{_qident(amt_c)}"
            cands.append(
                f"SELECT ROUND_HALF_UP(\n"
                f"  (SUM(CASE WHEN {_date_clause(d_expr, s1, e1)} THEN {amt_expr} ELSE 0 END) -\n"
                f"   SUM(CASE WHEN {_date_clause(d_expr, s2, e2)} THEN {amt_expr} ELSE 0 END)) * 100.0 /\n"
                f"  NULLIF(SUM(CASE WHEN {_date_clause(d_expr, s2, e2)} THEN {amt_expr} ELSE 0 END), 0),\n"
                f"  2\n) AS pct_change\nFROM {from_s}{w_sql};"
            )

    # Case C: Single-group % share (chiem bao nhieu % doanh thu)
    if analysis.expected_type == "percent" and re.search(r"\b(?:chiem|ty\s+trong|ti\s+trong|dong\s+gop)\b", qn) and amt_c:
        need_it = bool(roles.cat_table and roles.cat_col)
        from_s, wheres_s, _, _ = _build_sales_from_and_where(roles, bounded, include_valid_status=True, need_item_join=need_it)
        w_sql = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
        amt_expr = f"f.{_qident(amt_c)}"
        for _, col_g, val_g in matched_cat_vals + matched_chan_vals + matched_cust_grp:
            tbl_pref = "sp." if (roles.cat_table and col_g == roles.cat_col) else "f."
            cands.append(
                f"SELECT ROUND_HALF_UP(\n"
                f"  SUM(CASE WHEN NORM_VN({tbl_pref}{_qident(col_g)}) = NORM_VN({val_g!r}) THEN {amt_expr} ELSE 0 END) * 100.0 /\n"
                f"  NULLIF(SUM({amt_expr}), 0),\n"
                f"  2\n) AS ty_trong_pct\nFROM {from_s}{w_sql};"
            )

    # Case D: Number — Cancel count
    if analysis.expected_type == "number" and re.search(r"\b(?:don\s+huy|bi\s+huy|da\s+huy)\b", qn) and not re.search(r"\b(?:doanh\s+thu|tien|gia\s+tri)\b", qn):
        cvals = list(roles.cancelled_values) or ["Đã hủy đơn", "hủy"]
        base_tbl = roles.sales_header_table or st_tbl
        b_cols = [c.sql_name for c in knowledge.workspace.tables[base_tbl].columns]
        sc = roles.sales_header_status_col or roles.sales_status_col or _pick_first_col(b_cols, [r"trang_?thai|tinh_?trang"])
        dc = roles.sales_header_date_col or roles.sales_date_col or _pick_first_col(b_cols, [r"ngay|thoi_?gian"])
        oid = roles.sales_header_key or roles.sales_order_id_col
        if sc:
            whs = [f"{sc} IN ({', '.join(repr(v) for v in cvals)})"]
            if bounded and dc:
                whs.append(_date_clause(_qident(dc), bounded[0], bounded[1]))
            cnt_e = f"COUNT(DISTINCT {_qident(oid)})" if oid else "COUNT(*)"
            cands.append(f"SELECT {cnt_e} AS so_don_huy\nFROM {_qident(base_tbl)}\nWHERE {' AND '.join(whs)};")

    # Case E: Unit selling price of item on a date ('don gia ... bao nhieu')
    if analysis.expected_type == "number" and re.search(r"\b(?:don\s+gia|gia\s+ban)\b", qn) and roles.unit_price_col:
        from_s, wheres_s, _, _ = _build_sales_from_and_where(roles, bounded, include_valid_status=False, need_item_join=bool(roles.item_table))
        up_expr = f"f.{_qident(roles.unit_price_col)}"
        for ent_t, ent_c, ent_v in matched_item_vals[:2]:
            pf = "sp." if roles.item_table and ent_t == roles.item_table else "f."
            w2 = list(wheres_s) + [f"NORM_VN({pf}{_qident(ent_c)}) = NORM_VN({ent_v!r})"]
            cands.append(
                f"SELECT ROUND_HALF_UP(AVG({up_expr}), 0) AS don_gia\nFROM {from_s}\nWHERE {' AND '.join(w2)};"
            )

    # Case F: Import total / avg import price
    if analysis.expected_type == "number" and roles.import_table and re.search(r"\b(?:nhap\s+hang|phieu\s+nhap|gia\s+nhap|nhap\s+kho|tien\s+nhap)\b", qn):
        ic = roles.import_table
        imp_from = f"{_qident(ic)} i"
        imp_wh: List[str] = []
        d_imp = f"i.{_qident(roles.import_date_col)}" if roles.import_date_col else None
        if roles.import_valid_filter:
            imp_wh.append(_status_sql(roles.import_status_col, roles.import_valid_filter, "i"))
        if roles.import_header_table and roles.import_header_join_col and roles.import_header_key:
            imp_from += f"\nJOIN {_qident(roles.import_header_table)} ih ON i.{_qident(roles.import_header_join_col)} = ih.{_qident(roles.import_header_key)}"
            if roles.import_header_date_col and not d_imp:
                d_imp = f"ih.{_qident(roles.import_header_date_col)}"
        if bounded and d_imp:
            imp_wh.append(_date_clause(d_imp, bounded[0], bounded[1]))
        if re.search(r"\b(?:gia\s+nhap\s+binh\s+quan|gia\s+nhap\s+trung\s+binh)\b", qn) and roles.import_amt_col and roles.import_qty_col:
            for _, ic_col, ic_val in matched_item_vals[:2]:
                w2 = list(imp_wh) + [f"NORM_VN(i.{_qident(ic_col)}) = NORM_VN({ic_val!r})"] if roles.import_item_col else list(imp_wh)
                w_s = f"\nWHERE {' AND '.join(w2)}" if w2 else ""
                cands.append(
                    f"SELECT ROUND_HALF_UP(SUM(i.{_qident(roles.import_amt_col)}) * 1.0 / NULLIF(SUM(i.{_qident(roles.import_qty_col)}), 0), 0) AS gia_nhap_bq\n"
                    f"FROM {imp_from}{w_s};"
                )
        elif roles.import_amt_col:
            w_s = f"\nWHERE {' AND '.join(imp_wh)}" if imp_wh else ""
            cands.append(f"SELECT ROUND_HALF_UP(SUM(i.{_qident(roles.import_amt_col)}), 0) AS tong_nhap\nFROM {imp_from}{w_s};")

    # Case G: AOV ('gia tri trung binh mot don')
    if analysis.expected_type == "number" and re.search(r"\b(?:trung\s+binh|binh\s+quan)\b.*\b(?:don|hoa\s+don|bill)\b|\baov\b", qn) and amt_c:
        from_s, wheres_s, _, oid_e = _build_sales_from_and_where(roles, bounded, include_valid_status=True)
        if oid_e:
            w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
            cands.append(
                f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}) * 1.0 / NULLIF(COUNT(DISTINCT {oid_e}), 0), 0) AS aov\nFROM {from_s}{w_s};"
            )

    # Case H: Order count with min order value ('don co doanh thu tu X tro len' / plain order count)
    if analysis.expected_type == "number" and re.search(r"\b(?:so\s+don|may\s+don|bao\s+nhieu\s+don|co\s+bao\s+nhieu\s+hoa\s+don)\b", qn):
        from_s, wheres_s, _, oid_e = _build_sales_from_and_where(roles, bounded, include_valid_status=True)
        m_thresh = re.search(r"\btu\s+([\d.,]+)\s*(?:dong|d|nghin|k|tr|trieu)?\s+tro\s+len\b", qn)
        if m_thresh and oid_e and amt_c:
            num_raw = m_thresh.group(1).replace(".", "").replace(",", "")
            if num_raw.isdigit():
                w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
                cands.append(
                    f"WITH per_order AS (\n"
                    f"  SELECT {oid_e} AS oid, SUM(f.{_qident(amt_c)}) AS tot\n"
                    f"  FROM {from_s}{w_s}\n  GROUP BY {oid_e}\n  HAVING tot >= {int(num_raw)}\n)\n"
                    f"SELECT COUNT(*) AS so_don FROM per_order;"
                )
        elif not re.search(r"\b(?:huy|tra\s+hang)\b", qn):
            w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
            cnt_e = f"COUNT(DISTINCT {oid_e})" if oid_e else "COUNT(*)"
            cands.append(f"SELECT {cnt_e} AS so_don\nFROM {from_s}{w_s};")

    # Case I: Revenue / Quantity by matched item / customer group / channel / overall
    if analysis.expected_type == "number" and amt_c:
        need_c = bool(matched_cust_grp and roles.cust_table)
        need_i = bool((matched_item_vals or matched_cat_vals) and roles.item_table)
        from_s, wheres_s, _, _ = _build_sales_from_and_where(
            roles, bounded, include_valid_status=True, need_cust_join=need_c, need_item_join=need_i
        )
        # Item or qty for specific entity
        for ent_t, ent_c, ent_v in matched_item_vals[:2]:
            pf = "sp." if (roles.item_table and ent_t == roles.item_table) else "f."
            w2 = list(wheres_s) + [f"NORM_VN({pf}{_qident(ent_c)}) = NORM_VN({ent_v!r})"]
            if qty_c and re.search(r"\b(?:may|bao\s+nhieu|so\s+luong)\b", qn) and not re.search(r"\b(?:tien|doanh\s+thu)\b", qn):
                cands.append(f"SELECT ROUND_HALF_UP(SUM(f.{_qident(qty_c)}), 0) AS tong_sl\nFROM {from_s}\nWHERE {' AND '.join(w2)};")
            cands.append(f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\nFROM {from_s}\nWHERE {' AND '.join(w2)};")
        # Category / active ingredient
        for ent_t, ent_c, ent_v in matched_cat_vals[:2]:
            pf = "sp." if (roles.cat_table and ent_t == roles.cat_table) else "f."
            w2 = list(wheres_s) + [f"NORM_VN({pf}{_qident(ent_c)}) LIKE '%' || NORM_VN({ent_v!r}) || '%'"]
            cands.append(f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\nFROM {from_s}\nWHERE {' AND '.join(w2)};")
        # Customer group
        for ent_t, ent_c, ent_v in matched_cust_grp[:2]:
            pf = "kh." if (roles.cust_table and ent_t == roles.cust_table) else "f."
            w2 = list(wheres_s) + [f"NORM_VN({pf}{_qident(ent_c)}) = NORM_VN({ent_v!r})"]
            cands.append(f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\nFROM {from_s}\nWHERE {' AND '.join(w2)};")
        # Plain overall revenue
        if not (matched_item_vals or matched_cat_vals or matched_cust_grp or matched_chan_vals):
            w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
            cands.append(f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\nFROM {from_s}{w_s};")

    # Case J: Best month / best day (`date` expected)
    if analysis.expected_type == "date" and amt_c:
        from_s, wheres_s, d_expr, _ = _build_sales_from_and_where(roles, bounded, include_valid_status=True)
        if d_expr:
            w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
            grp = f"strftime('%Y-%m', {d_expr})" if analysis.date_granularity == "month" else f"substr({d_expr}, 1, 10)"
            direction = "ASC" if re.search(r"\b(?:thap\s+nhat|it\s+nhat|te\s+nhat)\b", qn) else "DESC"
            cands.append(
                f"SELECT {grp} AS period\nFROM {from_s}{w_s}\nGROUP BY period\nORDER BY SUM(f.{_qident(amt_c)}) {direction}\nLIMIT 1;"
            )

    # Case K: Monthly series list ('3 thang lien nhau') or Top-N best sellers list
    if analysis.expected_type == "list":
        top_m = re.search(r"\btop\s*(\d+)|\b(\d+)\s+mat\s+hang\s+ban\s+chay\b", qn)
        if top_m and (roles.item_name_col or roles.item_table):
            k_n = int(top_m.group(1) or top_m.group(2))
            from_s, wheres_s, _, _ = _build_sales_from_and_where(
                roles, bounded, include_valid_status=True, need_item_join=bool(roles.item_table)
            )
            ic_expr = f"sp.{_qident(roles.item_name_col)}" if roles.item_table else f"f.{_qident(roles.item_name_col)}"
            w2 = list(wheres_s) + [f"NORM_VN({ic_expr}) != 'phi phuc vu'"]
            metric_c = qty_c if (qty_c and re.search(r"\bban\s+chay\b", qn)) else amt_c
            if metric_c:
                cands.append(
                    f"SELECT {ic_expr} AS ten_hang\nFROM {from_s}\nWHERE {' AND '.join(w2)}\n"
                    f"GROUP BY {ic_expr}\nORDER BY SUM(f.{_qident(metric_c)}) DESC, {ic_expr} ASC\nLIMIT {k_n};"
                )
        elif amt_c and bounded and re.search(r"\bthang\s+lien\s+nhau\b", qn):
            from_s, wheres_s, d_expr, _ = _build_sales_from_and_where(roles, bounded, include_valid_status=True)
            if d_expr:
                w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
                cands.append(
                    f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\n"
                    f"FROM {from_s}{w_s}\nGROUP BY strftime('%Y-%m', {d_expr})\nORDER BY strftime('%Y-%m', {d_expr}) ASC;"
                )

    return list(dict.fromkeys(cands))


def _derive_unanswerable_reason(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    preflight_msg: Optional[str],
) -> str:
    if preflight_msg:
        return preflight_msg
    dmin = knowledge.data_min_date or "?"
    dmax = knowledge.data_max_date or "?"
    if analysis.bounded_period and (analysis.bounded_period[1] < dmin or analysis.bounded_period[0] > dmax):
        return f"Dữ liệu của shop chỉ có trong khoảng {dmin} đến {dmax}, không có phát sinh trong kỳ được hỏi."
    tbl_list = ", ".join(knowledge.valid_tables[:6])
    return (
        f"Lược đồ hiện có ({tbl_list}) không chứa đủ cột hoặc dữ liệu phát sinh phù hợp để tính chính xác câu hỏi này."
    )


_SQL_KEYWORDS_NO_MASK = frozenset({
    "select", "from", "where", "join", "left", "right", "inner", "outer", "on", "as",
    "and", "or", "not", "in", "is", "null", "group", "by", "order", "asc", "desc",
    "limit", "offset", "having", "distinct", "case", "when", "then", "else", "end",
    "sum", "count", "avg", "min", "max", "total", "coalesce", "nullif", "cast",
    "between", "like", "with", "union", "all", "over", "strftime", "substr", "trim",
    "lower", "upper", "round_half_up", "norm_vn", "real", "text", "integer", "float",
})

