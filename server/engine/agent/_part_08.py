from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def build_catalog_listing_sql_spec(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
) -> Optional[Dict[str, Any]]:
    """
    Build deterministic SQL + metadata for pure catalog/attribute listing queries
    (e.g. 'Danh sách những món thuộc nhóm Cà Phê', 'Các món thuộc nhóm món Cà phê')
    directly against non-transactional catalog tables without joining order history.
    """
    if not knowledge or not getattr(knowledge, "workspace", None):
        return None
    if getattr(analysis, "temporal_windows", None) or getattr(analysis, "bounded_period", None) is not None:
        return None
    tables_dict = getattr(knowledge.workspace, "tables", None) or {}
    if not tables_dict:
        return None

    q_nfc = normalize_nfc(question or "")
    qn = normalize_vn_question(q_nfc)
    if not qn:
        return None

    has_list_ask = bool(
        re.search(
            r"(?:\b(?:danh\s+sach|liet\s+ke|in\s+ra)\b|"
            r"\b(?:nhung|cac)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?(?:mon|thuoc|san\s+pham|mat\s+hang|vat\s+lieu|hang\s+hoa|khach(?:\s+hang)?|nha\s+cung\s+cap|nhan\s+vien|danh\s+muc)\b|"
            r"\b(?:menu|thuc\s+don|danh\s+muc)\b)",
            qn,
        )
    )
    if not has_list_ask:
        return None

    has_metric_or_tx_ask = bool(
        re.search(
            r"(?:\b(?:doanh\s+thu|doanh\s+so|thanh\s+tien|ban\s+duoc|ban\s+chay|da\s+ban|"
            r"mua|da\s+mua|dat\s+mua|dat\s+thue|da\s+dat|da\s+lam|da\s+su\s+dung|"
            r"so\s+don|hoa\s+don|so\s+luong(?:\s+ban)?|tien\s+nhap|nhap\s+kho|ton\s+kho|cong\s+no|con\s+no|no|lai|chi\s+phi|"
            r"top\s*\d+|cao\s+nhat|thap\s+nhat|trung\s+binh|vuot|bao\s+nhieu|may|"
            r"ty\s+le|ti\s+le|ty\s+trong|phan\s+tram|xu\s+huong|huy|tra\s+hang|"
            r"ngay|thang|nam|hom\s+nay|hom\s+qua|cao\s+thu|thap\s+thu|dung\s+thu|xep\s+thu|"
            r"tong\s+(?:so|tien|doanh|luong)|cua\s+khach|khach\s+hang\s+\S+)\b|%)",
            qn,
        )
    )
    if has_metric_or_tx_ask:
        return None

    tx_tables = {t["table"] for t in (knowledge.order_status_targets or [])}
    tables_with_dates = {
        tbl_col.split(".", 1)[0]
        for tbl_col in (knowledge.table_date_ranges or {}).keys()
        if "." in tbl_col
    }
    catalog_tables = [
        tp
        for tp in tables_dict.values()
        if getattr(tp, "row_count", 0) > 0
        and tp.table_name not in tx_tables
        and tp.table_name not in tables_with_dates
    ]
    if not catalog_tables:
        return None

    cat_by_name = {tp.table_name: tp for tp in catalog_tables}

    # Bail out if entity_matches grounded an entity (e.g. a customer or tx row) whose table is NOT a catalog table
    for ent_tbl, _ent_col, ent_val in entity_matches or ():
        val_norm = norm_vn(str(ent_val or ""))
        if len(val_norm) >= 2 and re.search(rf"(?<![a-z0-9]){re.escape(val_norm)}(?![a-z0-9])", qn):
            if ent_tbl in tx_tables or ent_tbl in tables_with_dates:
                return None
            if ent_tbl in cat_by_name and re.search(r"khach|benh_?nhan|hoc_?vien|nhan_?vien", ent_tbl, re.I) and not re.search(r"\b(?:danh\s+sach|liet\s+ke)\s+(?:tat\s+ca\s+|toan\s+bo\s+)?khach", qn):
                return None

    # Prefer grounded entities whose table is a catalog table and value appears as an exact token in question
    matched_candidates: List[Tuple[int, str, str, str]] = []
    for ent_tbl, ent_col, ent_val in entity_matches or ():
        if ent_tbl not in cat_by_name:
            continue
        val_norm = norm_vn(str(ent_val or ""))
        if len(val_norm) < 2:
            continue
        if not re.search(rf"(?<![a-z0-9]){re.escape(val_norm)}(?![a-z0-9])", qn):
            continue
        col_low = str(ent_col or "").lower()
        is_attr_col = bool(re.search(r"(?:nhom|loai|danh_?muc|category|nha_cung_cap|ncc|hang|thuong_hieu)", col_low))
        score = (100 if is_attr_col else 40) + len(val_norm)
        matched_candidates.append((score, ent_tbl, ent_col, str(ent_val)))

    chosen_tbl = None
    filter_col = None
    filter_val = None
    if matched_candidates:
        matched_candidates.sort(key=lambda x: x[0], reverse=True)
        _, t_name, filter_col, filter_val = matched_candidates[0]
        chosen_tbl = cat_by_name[t_name]
    else:
        has_all_cue = bool(re.search(r"\b(?:tat\s+ca|toan\s+bo|menu|thuc\s+don)\b", qn))
        has_specific_filter_cue = bool(re.search(r"\b(?:thuoc|cua|tai|duoi|tren|hon|kem|khong)\b", qn))
        if has_specific_filter_cue and not has_all_cue:
            return None
        if not (has_all_cue or re.search(r"\b(?:danh\s+sach|liet\s+ke|nhung|cac|danh\s+muc)\b", qn)):
            return None
        # Pick the catalog table whose columns/table name align best with the question
        best_score = -1
        for tp in catalog_tables:
            t_low = norm_vn(tp.table_name)
            col_names = [norm_vn(getattr(c, "sql_name", str(c))) for c in tp.columns]
            sc = 0
            if any(w in qn and w in t_low for w in ("mon", "thuoc", "san pham", "khach", "nha cung cap", "nhan vien", "danh muc")):
                sc += 10
            if any(w in qn and any(w in cn for cn in col_names) for w in ("mon", "thuoc", "san pham", "khach", "nha cung cap", "nhan vien", "don gia", "gia")):
                sc += 5
            if re.search(r"(?:mon|menu|thuc\s+don)", qn) and any("mon" in cn for cn in col_names):
                sc += 8
            if sc > best_score:
                best_score = sc
                chosen_tbl = tp

    if chosen_tbl is None:
        return None

    active_cols = [
        getattr(c, "sql_name", str(c))
        for c in chosen_tbl.columns
        if chosen_tbl.row_count == 0
        or (getattr(c, "distinct_count", 1) > 0 and getattr(c, "null_count", 0) < chosen_tbl.row_count)
    ]
    if not active_cols:
        active_cols = [getattr(c, "sql_name", str(c)) for c in chosen_tbl.columns]
    if not active_cols:
        return None

    name_col = next(
        (
            c
            for c in active_cols
            if re.search(r"(?:^|_)(?:ten_?(?:mon|thuoc|sp|san_?pham|hang|kh|khach_?hang|ncc)|name|title)(?:$|_)", c.lower())
        ),
        active_cols[0],
    )
    ordered_cols = [name_col] + [c for c in active_cols if c != name_col]
    select_cols_sql = ", ".join(_quote_sqlite_ident(c) for c in ordered_cols)
    tbl_ref = _quote_sqlite_ident(chosen_tbl.table_name)
    name_col_ref = _quote_sqlite_ident(name_col)

    where_sql = ""
    if filter_col and filter_val is not None:
        esc_val = str(filter_val).replace("'", "''")
        fcol_ref = _quote_sqlite_ident(filter_col)
        where_sql = f"\nWHERE NORM_VN({fcol_ref}) = NORM_VN('{esc_val}')"

    suggested_sql = f"SELECT {select_cols_sql}\nFROM {tbl_ref}{where_sql}\nORDER BY {name_col_ref} ASC;"
    return {
        "table": chosen_tbl.table_name,
        "filter_col": filter_col,
        "filter_val": filter_val,
        "suggested_sql": suggested_sql,
    }


def _resolve_fact_dim_join(
    fact_tp: Any,
    dim_tp: Any,
    join_graph: Sequence[str] = (),
    preferred_fact_col_rx: Optional[str] = None,
) -> Optional[Tuple[str, str, bool]]:
    """Resolve (fact_col, dim_col, use_norm_vn) from same-name keys or heterogeneous join_graph edges."""
    if fact_tp is None or dim_tp is None:
        return None
    f_name = fact_tp.table_name
    d_name = dim_tp.table_name
    f_cols = [getattr(c, "sql_name", str(c)) for c in getattr(fact_tp, "columns", [])]

    edge_pairs: List[Tuple[str, str]] = []
    for edge in join_graph or ():
        m_edge = re.match(
            r"^\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)",
            str(edge or ""),
        )
        if not m_edge:
            continue
        t1, c1, t2, c2 = m_edge.group(1), m_edge.group(2), m_edge.group(3), m_edge.group(4)
        if t1.lower() == f_name.lower() and t2.lower() == d_name.lower():
            edge_pairs.append((c1, c2))
        elif t2.lower() == f_name.lower() and t1.lower() == d_name.lower():
            edge_pairs.append((c2, c1))

    if preferred_fact_col_rx:
        pref_rx = re.compile(preferred_fact_col_rx, re.IGNORECASE)
        for fc, dc in edge_pairs:
            if pref_rx.search(fc):
                use_norm = bool(re.search(r"(?:ten_?goi|biet_?danh|hay_?goi|tho|khach|ten)", f"{fc}_{dc}", re.I))
                return fc, dc, use_norm
        jk_same = _find_join_key(fact_tp, dim_tp)
        if jk_same and pref_rx.search(jk_same):
            return jk_same, jk_same, False
        # e.g. 'tho_phu' on fact matching 'ten_goi' on danhsachtho when join_graph mapped 'tho = ten_goi'
        for fc in f_cols:
            if pref_rx.search(fc):
                for _, dc in edge_pairs:
                    if re.search(r"(?:ten_?goi|biet_?danh|hay_?goi)", dc, re.I):
                        return fc, dc, True
        return None

    jk_same = _find_join_key(fact_tp, dim_tp)
    if jk_same:
        return jk_same, jk_same, False
    if edge_pairs:
        fc, dc = edge_pairs[0]
        use_norm = bool(re.search(r"(?:ten_?goi|biet_?danh|hay_?goi|tho|khach|ten)", f"{fc}_{dc}", re.I))
        return fc, dc, use_norm
    return None

