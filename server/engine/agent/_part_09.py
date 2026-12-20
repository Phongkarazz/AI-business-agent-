from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def build_entity_and_metric_listing_sql_spec(
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
) -> Optional[Dict[str, Any]]:
    """
    Build deterministic SQL + metadata for two-part queries asking for BOTH a list/Top-K of entities
    AND an aggregated metric (e.g. 'Nhà cung cấp Sanofi VN đã nhập những loại thuốc nào và tổng tiền nhập là bao nhiêu?'
    or 'Top 5 thợ chính đem về tổng tiền dịch vụ cao nhất kèm doanh thu từng người?').
    """
    if not knowledge or not getattr(knowledge, "workspace", None):
        return None
    if getattr(analysis, "extreme_comparison", None) is not None:
        return None
    if extract_benchmark_average_entity_intent(question) is not None:
        return None
    tables_dict = getattr(knowledge.workspace, "tables", None) or {}
    if not tables_dict:
        return None

    q_nfc = normalize_nfc(question or "")
    qn = normalize_vn_question(q_nfc)
    if not qn:
        return None

    top_m = re.search(r"\btop\s*(\d+)\b", qn)
    limit_k = int(top_m.group(1)) if top_m else None

    _ent_noun_alt = (
        r"(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|dich\s+vu|hang\s+hoa|"
        r"khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|"
        r"danh\s+muc|khoan\s+muc|khoan\s+chi|nguon\s+thu|"
        r"nhan\s+vien|tho(?:\s+chinh|\s+phu)?|ky\s+thuat\s+vien|ktv|phong|"
        r"nguoi\s+thuc\s+hien|nguoi\s+chi|nguoi\s+dung|thanh\s+vien)"
    )
    has_named_tbl_top = bool(
        top_m
        and any(
            re.search(rf"\btop\s*\d+\s+(?:cua\s+|trong\s+)?{re.escape(norm_vn(tn.replace('_', ' ')))}\b", qn)
            or re.search(rf"\btop\s*\d+\s+(?:cua\s+|trong\s+)?{re.escape(tn.lower())}\b", q_nfc.lower())
            for tn in tables_dict
        )
    )
    has_entity_list_ask = bool(
        has_named_tbl_top
        or re.search(
            rf"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?{_ent_noun_alt}\s+nao\b|"
            rf"\b(?:danh\s+sach|liet\s+ke)\b[^?]{{0,80}}\b{_ent_noun_alt}\b|"
            rf"\btop\s*\d+\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?{_ent_noun_alt}\b)",
            qn,
        )
    )
    has_agg_metric_ask = bool(
        re.search(
            r"(?:(?:\bva\b|,|\bkem\b)\s*(?:tong\s+)?(?:tien\s+nhap|gia\s+tri\s+nhap|tien\s+dich\s+vu|tien\s+hang|doanh\s+thu|doanh\s+so|thanh\s+tien|so\s+luong(?:\s+nhap|\s+ban)?|cong\s+no|con\s+no|tong\s+tien|so\s+tien|chi\s+tieu|chi\s+phi)\b|"
            r"\b(?:dem\s+ve|mang\s+lai)\s+(?:tong\s+)?(?:tien(?:\s+dich\s+vu|\s+hang)?|doanh\s+thu|doanh\s+so|gia\s+tri)\b|"
            r"\bco\s+(?:tong\s+)?(?:so\s+tien|chi\s+tieu|chi\s+phi)\s+(?:cao|lon|nhieu|thap|it|nho)\s+nhat\b)",
            qn,
        )
        or (
            bool(top_m or has_named_tbl_top)
            and re.search(
                r"\bco\s+(?:tong\s+)?(?:doanh\s+thu|doanh\s+so|thanh\s+tien|so\s+tien|tong\s+tien|chi\s+tieu|chi\s+phi|gia\s+tri)\s+(?:cao|lon|nhieu|thap|it|nho)\s+nhat\b",
                qn,
            )
        )
    )
    if not (has_entity_list_ask and has_agg_metric_ask):
        return None

    wants_import = bool(re.search(r"\b(?:nhap|phieu\s+nhap|gia\s+nhap|tien\s+nhap|gia\s+tri\s+nhap)\b", qn))
    wants_debt = bool(re.search(r"\b(?:cong\s+no|con\s+no|con\s+thieu|chua\s+tra|\bno\b)\b", qn))
    wants_qty = bool(re.search(r"\b(?:so\s+luong|sl\b|so\s+hop|so\s+chai|so\s+goi|so\s+vien)\b", qn))
    wants_money = bool(
        re.search(
            r"\b(?:tien\s+nhap|gia\s+tri\s+nhap|tien\s+dich\s+vu|tien\s+hang|doanh\s+thu|doanh\s+so|thanh\s+tien|tong\s+tien|so\s+tien|chi\s+tieu|chi\s+phi|cong\s+no|con\s+no|gia\s+tri)\b",
            qn,
        )
    )

    # Collect valid grounded entity filters that actually appear in the normalized question
    matched_filters: List[Tuple[str, str, str]] = []
    seen_filter_pairs: set = set()
    for ent_tbl, ent_col, ent_val in entity_matches or ():
        if ent_tbl not in tables_dict:
            continue
        val_norm = norm_vn(str(ent_val or ""))
        if len(val_norm) < 2:
            continue
        if not re.search(rf"(?<![a-z0-9]){re.escape(val_norm)}(?![a-z0-9])", qn):
            continue
        pair_key = (ent_tbl, ent_col.lower())
        if pair_key not in seen_filter_pairs:
            seen_filter_pairs.add(pair_key)
            matched_filters.append((ent_tbl, ent_col, str(ent_val)))

    # 1. Pick best fact table
    tables_list = [tp for tp in tables_dict.values() if int(getattr(tp, "row_count", 0) or 0) > 0]
    if not tables_list:
        return None

    tx_names_low = {t["table"].lower() for t in (knowledge.order_status_targets or [])}
    money_priority = (
        "doanh_thu", "doanhthu", "thanh_tien", "thanhtien", "tong_tien", "tongtien",
        "tien_hang", "tienhang", "tong_doanh_thu", "revenue", "total_revenue",
        "sales", "total_sales", "amount", "total_amount", "gia_tri", "profit",
        "loi_nhuan", "salary", "chi_phi",
        "tien_dich_vu", "t_tien", "tong_bill", "so_tien", "sotien", "st_vnd", "tien", "tong", "da_thu",
    )
    qty_priority = ("so_luong_nhap", "so_luong", "soluong", "sl", "qty", "quantity", "so_hop", "boxes")
    debt_priority = ("con_no", "cong_no", "chua_tra", "con_thieu", "debt")

    best_fact = None
    best_fact_score = -10**9
    for tp in tables_list:
        tlow = tp.table_name.lower()
        t_norm_sp = norm_vn(tp.table_name.replace("_", " "))
        cols_l = {getattr(c, "sql_name", str(c)).lower() for c in tp.columns}
        has_date_col = any(
            getattr(c, "inferred_type", "") in ("date", "datetime")
            or re.search(r"(?:^|_)(?:ngay|thoi_?gian|date)", getattr(c, "sql_name", str(c)).lower())
            for c in tp.columns
        )
        has_money_col = any(m in cols_l for m in money_priority)
        sc = 0
        if _question_mentions_table(tp, q_nfc, qn):
            sc += 150
        if not wants_import and re.search(r"^(?:danh_?(?:sach|ba|muc)|dm_|bang_?gia|quy_?doi|ton_?kho)", tlow):
            sc -= 50
        if wants_import and (re.search(r"(?:phieu_?nhap|nhap_?hang)", tlow) or ("gia_nhap" in cols_l and "nha_cung_cap" in cols_l)):
            sc += 120
        elif wants_debt and (any(d in cols_l for d in debt_priority) or "da_thanh_toan" in cols_l or "da_tra" in cols_l):
            sc += 110
        elif not wants_import and not wants_debt and tlow in tx_names_low:
            sc += 100
        elif not wants_import and not wants_debt and has_date_col and has_money_col:
            sc += 75
            if re.search(r"(?:so_?thu|ban_?hang|phieu_?dv|soban)", tlow):
                sc += 15
        if any(f_tbl == tp.table_name for f_tbl, _, _ in matched_filters):
            sc += 60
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
        if has_money_col or ("gia_nhap" in cols_l and any(q in cols_l for q in qty_priority)):
            sc += 30
        if re.search(r"(?:don_?hang|hoa_?don|chi_?tiet)", tlow):
            sc += 10
        if sc > best_fact_score:
            best_fact_score = sc
            best_fact = tp

    if best_fact is None:
        return None

    fact_cols = [getattr(c, "sql_name", str(c)) for c in best_fact.columns]
    fact_cols_low = {c.lower(): c for c in fact_cols}

    # 2. Pick primary metric expression & alias (first numeric col in SELECT!)
    money_col = next((fact_cols_low[k] for k in money_priority if k in fact_cols_low), None)
    if money_col is None:
        money_col = next(
            (
                c
                for c in fact_cols
                if re.search(r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien_?hang|revenue|sales|amount|profit|salary)", c.lower())
                and not re.search(r"(?:pct|ratio|ty_le)", c.lower())
            ),
            None,
        )
    qty_col = next((fact_cols_low[k] for k in qty_priority if k in fact_cols_low), None)
    debt_col = next((fact_cols_low[k] for k in debt_priority if k in fact_cols_low), None)
    paid_col = next((fact_cols_low[k] for k in ("da_thanh_toan", "da_tra", "da_thu") if k in fact_cols_low), None)
    price_col = fact_cols_low.get("don_gia") or fact_cols_low.get("gia_ban") or fact_cols_low.get("gia")

    metric_expr = None
    metric_alias = None
    is_money_metric = True
    signed_where_cond: Optional[str] = None

    if wants_import and ("gia_nhap" in fact_cols_low) and qty_col and not (wants_qty and not wants_money):
        pcol = fact_cols_low["gia_nhap"]
        metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(qty_col)} * f.{_quote_sqlite_ident(pcol)}), 0)"
        metric_alias = "tong_tien_nhap"
    elif wants_debt:
        if debt_col:
            metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(debt_col)}), 0)"
            metric_alias = "tong_cong_no"
        elif "tong_tien" in fact_cols_low and paid_col:
            tcol = fact_cols_low["tong_tien"]
            metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(tcol)} - COALESCE(f.{_quote_sqlite_ident(paid_col)}, 0)), 0)"
            metric_alias = "tong_cong_no"
        elif money_col:
            metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(money_col)}), 0)"
            metric_alias = "tong_cong_no"
    elif wants_qty and not wants_money and qty_col:
        metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(qty_col)}), 0)"
        metric_alias = "tong_so_luong"
        is_money_metric = False
    elif money_col:
        raw_sum, signed_where_cond, metric_alias = resolve_signed_metric_sql(
            best_fact.table_name,
            money_col,
            "f.",
            qn,
            knowledge,
            default_alias="tong_tien_nhap" if wants_import else "tong_doanh_thu",
            question_raw=question,
        )
        metric_expr = f"ROUND_HALF_UP({raw_sum}, 0)"
    elif qty_col and price_col:
        metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(qty_col)} * f.{_quote_sqlite_ident(price_col)}), 0)"
        metric_alias = "tong_doanh_thu"
    elif qty_col:
        metric_expr = f"ROUND_HALF_UP(SUM(f.{_quote_sqlite_ident(qty_col)}), 0)"
        metric_alias = "tong_so_luong"
        is_money_metric = False

    if not metric_expr or not metric_alias:
        return None

    # 3. Pick requested entity column (prefer linked directory full names for staff/customers!)
    asks_staff_sub = bool(re.search(r"\btho\s+phu\b", qn))
    asks_staff = bool(re.search(r"\b(?:tho(?:\s+chinh|\s+phu)?|ky\s+thuat\s+vien|ktv|nhan\s+vien)\b", qn))
    asks_customer = bool(re.search(r"\bkhach(?:\s+hang)?\b", qn))
    pref_fact_rx = (
        r"^tho_?phu$"
        if asks_staff_sub
        else (r"^(?:tho_?chinh|tho|ktv|nhan_?vien|ma_?nv)$" if asks_staff else None)
    )

    dir_candidates: List[Tuple[Any, Optional[Tuple[str, str, bool]]]] = []
    fact_candidate: List[Tuple[Any, Optional[Tuple[str, str, bool]]]] = [(best_fact, None)]
    for tp in tables_list:
        if tp.table_name == best_fact.table_name:
            continue
        tlow = tp.table_name.lower()
        if asks_staff and re.search(r"(?:khach|danh_?ba)", tlow):
            continue
        if asks_customer and not asks_staff and re.search(r"(?:tho|nhan_?vien|ktv)", tlow):
            continue
        j_info = _resolve_fact_dim_join(
            best_fact, tp, knowledge.join_graph or (), preferred_fact_col_rx=pref_fact_rx
        )
        if j_info is not None:
            dir_candidates.append((tp, j_info))

    candidate_tables = (dir_candidates + fact_candidate) if (asks_staff or asks_customer) else (fact_candidate + dir_candidates)

    filtered_cols_on_tbl = {(ftbl, fcol.lower()) for ftbl, fcol, _ in matched_filters}
    entity_noun_rules = (
        (r"\btho\s+phu\b", r"^(?:ho_?ten|ho_?va_?ten|ten_?tho|tho_?phu)$"),
        (r"\b(?:tho(?:\s+chinh)?|ky\s+thuat\s+vien|ktv|nhan\s+vien)\b", r"^(?:ho_?ten|ho_?va_?ten|ten_?nv|ten_?tho|nhan_?vien|tho_?chinh|tho)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|ma\s+)?thuoc\b|danh\s+sach[^?]*thuoc\b|\btop\s*\d+[^?]*thuoc\b)", r"^(?:ten_?thuoc|thuoc)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|ma\s+)?mon\b|danh\s+sach[^?]*mon\b|\btop\s*\d+[^?]*mon\b)", r"^(?:ten_?mon|mon)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|ma\s+)?vat\s+lieu\b|danh\s+sach[^?]*vat\s+lieu\b)", r"^(?:ten_?vl|ten_?vat_?lieu|vat_?lieu)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|ma\s+)?dich\s+vu\b|danh\s+sach[^?]*dich\s+vu\b|\btop\s*\d+[^?]*dich\s+vu\b)", r"^(?:ten_?dich_?vu|dich_?vu)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|ma\s+)?(?:san\s+pham|mat\s+hang|hang\s+hoa)\b|danh\s+sach[^?]*(?:san\s+pham|mat\s+hang)\b|\btop\s*\d+[^?]*(?:san\s+pham|mat\s+hang|hang\s+hoa)\b)", r"^(?:ten_?san_?pham|ten_?hang|ten_?sp|ten_?thuoc|ten_?mon|ten_?vl|san_?pham|productname|product)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+)?khach(?:\s+hang)?\s+nao\b|danh\s+sach[^?]*khach(?:\s+hang)?\b|\btop\s*\d+[^?]*khach(?:\s+hang)?\b)", r"^(?:ten_?khach_?hang|khach_?hang|ten_?kh|ho_?ten|customer|companyname)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+)?(?:nha\s+cung\s+cap|ncc)\s+nao\b|danh\s+sach[^?]*(?:nha\s+cung\s+cap|ncc)\b|\btop\s*\d+[^?]*(?:nha\s+cung\s+cap|ncc)\b)", r"^(?:nha_?cung_?cap|ten_?ncc|supplier|companyname)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+)?kenh(?:\s+ban)?\s+nao\b|danh\s+sach[^?]*kenh\b)", r"^(?:kenh_?ban|kenh|channel)$"),
        (r"(?:(?:nhung|cac)\s+(?:ten\s+)?(?:nhom(?:\s+mon|\s+hang|\s+thuoc)?|danh\s+muc|khoan\s+muc)\s+nao\b|\btop\s*\d+[^?]*(?:danh\s+muc|nhom|khoan\s+muc)\b)", r"^(?:nhom_?mon|nhom_?hang|nhom_?thuoc|nhom|danh_?muc|k_?muc|category|categoryname)$"),
        (r"(?:\bkhoan\s+chi\b)", r"^(?:khoan_?chi|danh_?muc|nhom)$"),
        (r"(?:\bnguon\s+thu\b)", r"^(?:nguon_?thu|danh_?muc|nhom)$"),
        (r"(?:\bnguoi\s+thuc\s+hien|\bnguoi\s+chi|\bnguoi\s+dung|\bthanh\s+vien\b)", r"^(?:nguoi_?thuc_?hien|nguoi_?chi|nguoi_?dung|thanh_?vien)$"),
    )

    dim_pick: Optional[Tuple[Any, str, Optional[Tuple[str, str, bool]]]] = None
    for q_pat, c_pat in entity_noun_rules:
        if re.search(q_pat, qn):
            rx = re.compile(c_pat, re.IGNORECASE)
            for tp, j_info in candidate_tables:
                for col in tp.columns:
                    cname = getattr(col, "sql_name", str(col))
                    if (tp.table_name, cname.lower()) in filtered_cols_on_tbl:
                        continue
                    if rx.search(cname.lower()):
                        dim_pick = (tp, cname, j_info)
                        break
                if dim_pick is not None:
                    break
        if dim_pick is not None:
            break

    if dim_pick is None:
        fallback_item_rx = re.compile(
            r"^(?:ten_?thuoc|ten_?mon|ten_?san_?pham|ten_?hang|ten_?sp|ten_?vl|vat_?lieu|ten_?khach_?hang|khach_?hang|nha_?cung_?cap|kenh_?ban|nhom_?mon|nhom_?hang|nhom|danh_?muc|k_?muc|khoan_?chi|nguon_?thu|nguoi_?thuc_?hien|nguoi_?chi|thanh_?vien|dich_?vu|tho)$",
            re.IGNORECASE,
        )
        for tp, j_info in candidate_tables:
            for col in tp.columns:
                cname = getattr(col, "sql_name", str(col))
                if (tp.table_name, cname.lower()) in filtered_cols_on_tbl:
                    continue
                if fallback_item_rx.search(cname.lower()):
                    dim_pick = (tp, cname, j_info)
                    break
            if dim_pick is not None:
                break

    if dim_pick is None:
        return None

    dim_tbl, dim_col, dim_j_info = dim_pick
    # t_name -> (alias, f_col, d_col, use_left_join, use_norm)
    joined_tables: Dict[str, Tuple[str, str, str, bool, bool]] = {}
    dim_expr = f"f.{_quote_sqlite_ident(dim_col)}"
    dim_filter_expr = dim_expr
    if dim_tbl.table_name != best_fact.table_name and dim_j_info is not None:
        f_jk, d_jk, use_norm = dim_j_info
        is_opt_dir = bool(re.search(r"danh_?(?:sach|ba)|khach|tho|nhan_?vien|ktv", dim_tbl.table_name.lower())) or use_norm
        joined_tables[dim_tbl.table_name] = ("d1", f_jk, d_jk, is_opt_dir, use_norm)
        if f_jk.lower() != dim_col.lower():
            dim_expr = f"COALESCE(d1.{_quote_sqlite_ident(dim_col)}, f.{_quote_sqlite_ident(f_jk)})"
            dim_filter_expr = f"f.{_quote_sqlite_ident(f_jk)}"
        else:
            dim_expr = f"d1.{_quote_sqlite_ident(dim_col)}"
            dim_filter_expr = dim_expr

    # Attach matched filters whose table is either best_fact or reachable via join key
    where_conds: List[str] = []
    if signed_where_cond:
        where_conds.append(signed_where_cond)
    next_alias_idx = 2
    for f_tbl, f_col, f_val in matched_filters:
        esc_val = str(f_val).replace("'", "''")
        if f_tbl == best_fact.table_name:
            f_expr = f"f.{_quote_sqlite_ident(f_col)}"
            where_conds.append(f"NORM_VN({f_expr}) = NORM_VN('{esc_val}')")
        else:
            if f_tbl in joined_tables:
                t_alias = joined_tables[f_tbl][0]
            else:
                f_tp = tables_dict.get(f_tbl)
                f_j_info = _resolve_fact_dim_join(best_fact, f_tp, knowledge.join_graph or ()) if f_tp is not None else None
                if not f_j_info:
                    continue
                t_alias = f"d{next_alias_idx}"
                next_alias_idx += 1
                joined_tables[f_tbl] = (t_alias, f_j_info[0], f_j_info[1], False, f_j_info[2])
            f_expr = f"{t_alias}.{_quote_sqlite_ident(f_col)}"
            where_conds.append(f"NORM_VN({f_expr}) = NORM_VN('{esc_val}')")

    # Apply order status exclusion when querying valid sales tables
    if not _Q_ALLOW_ALL_STATUS_RE.search(qn) and getattr(knowledge, "order_status_targets", None):
        for tgt in knowledge.order_status_targets:
            if tgt.get("table", "").lower() == best_fact.table_name.lower():
                vfilt = tgt.get("valid_filter") or ""
                scol = tgt.get("status_col") or ""
                if vfilt and scol:
                    where_conds.append(re.sub(rf"\b{re.escape(scol)}\b", f"f.{scol}", vfilt, flags=re.IGNORECASE))
                break

    eff_bounded = analysis.bounded_period
    if eff_bounded is None:
        _, _, eff_bounded, _ = extract_temporal_context(
            question, getattr(knowledge, "data_max_date", None) or "2026-12-31", None
        )
    if eff_bounded is not None:
        date_ranges_map = getattr(knowledge, "table_date_ranges", None) or {}
        dcol = next(
            (
                k.split(".", 1)[1]
                for k in date_ranges_map
                if k.lower().startswith(f"{best_fact.table_name.lower()}.")
                and not re.search(r"(?:han_?dung|het_?han|hen_?tra|ngay_?sinh)", k.split(".", 1)[1], re.I)
            ),
            None,
        )
        if not dcol:
            dcol = next(
                (c for c in fact_cols if re.search(r"^(?:ngay_?giao_?dich|ngay_?gd|ngay_?ban|ngay_?dat|ngay_?nhap|ngay|thoi_?gian|orderdate|date)$", c.lower())),
                None,
            )
        if dcol:
            w_start, w_end = eff_bounded
            where_conds.append(f"substr(f.{_quote_sqlite_ident(dcol)}, 1, 10) BETWEEN '{w_start}' AND '{w_end}'")

    where_conds.append(f"{dim_filter_expr} IS NOT NULL")
    where_conds.append(f"TRIM(CAST({dim_filter_expr} AS TEXT)) != ''")

    join_clauses = ""
    for t_name, (t_alias, f_jk, d_jk, use_left, use_norm) in joined_tables.items():
        jkw = "LEFT JOIN" if use_left else "JOIN"
        on_expr = (
            f"NORM_VN(f.{_quote_sqlite_ident(f_jk)}) = NORM_VN({t_alias}.{_quote_sqlite_ident(d_jk)})"
            if use_norm
            else f"f.{_quote_sqlite_ident(f_jk)} = {t_alias}.{_quote_sqlite_ident(d_jk)}"
        )
        join_clauses += f"\n{jkw} {_quote_sqlite_ident(t_name)} {t_alias} ON {on_expr}"

    where_sql = f"\nWHERE {' AND '.join(where_conds)}"

    extra_qty_sel = ""
    if is_money_metric and qty_col and qty_col in fact_cols and (wants_qty or (analysis.expected_type != "table" and limit_k is None)):
        qty_alias = "tong_so_luong_nhap" if wants_import and qty_col == "so_luong_nhap" else "tong_so_luong"
        extra_qty_sel = f", SUM(f.{_quote_sqlite_ident(qty_col)}) AS {qty_alias}"

    limit_sql = f"\nLIMIT {limit_k}" if limit_k and limit_k > 0 else ""
    fact_ref = _quote_sqlite_ident(best_fact.table_name)
    suggested_sql = (
        f"SELECT {dim_expr} AS {dim_col}, {metric_expr} AS {metric_alias}{extra_qty_sel}\n"
        f"FROM {fact_ref} f{join_clauses}{where_sql}\n"
        f"GROUP BY {dim_expr}\n"
        f"ORDER BY {metric_alias} DESC, {dim_expr} ASC{limit_sql};"
    )
    return {
        "fact_table": best_fact.table_name,
        "dim_table": dim_tbl.table_name,
        "dim_col": dim_col,
        "metric_alias": metric_alias,
        "is_money": is_money_metric,
        "suggested_sql": suggested_sql,
    }

