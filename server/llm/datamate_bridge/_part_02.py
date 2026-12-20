from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _profile_datamate_followup_schema(knowledge: WorkspaceKnowledge) -> Dict[str, Any]:
    """Inspect active non-empty tables, columns, categories, capabilities, and date span."""
    caps = knowledge.capabilities or {}
    targets = knowledge.order_status_targets or []
    non_cashflow_targets = [
        t
        for t in targets
        if not t.get("is_signed_outflow")
        and not re.search(r"^(?:thu|so_?chi|ung_?giup|unggiup|sotienmung|sao_?ke|saoke|vidientu)", str(t.get("table") or ""), re.I)
    ]
    t0 = non_cashflow_targets[0] if non_cashflow_targets else (targets[0] if targets else {})
    sales_table = str(t0.get("table") or "")
    valid_tables = list(knowledge.valid_tables or [])
    if not sales_table:
        sales_table = next(
            (t for t in valid_tables if re.search(r"hoa_?don|don_?hang|ban_?hang|sales|orders|cong_?no|sothu|so_?thu|lich_?thue|dien_?nuoc|thu_?chi|sobanhoa|sovua", t, re.I)),
            next(iter(valid_tables), ""),
        )

    # Determine 1-hop connected table scope around sales_table so item_col & cat_col never cross unjoined sheets
    sales_scope_tables: Set[str] = {sales_table} if sales_table else set()
    for edge in getattr(knowledge, "join_graph", None) or ():
        m_e = re.match(r"^\s*([a-zA-Z0-9_]+)\.[a-zA-Z0-9_]+\s*=\s*([a-zA-Z0-9_]+)\.[a-zA-Z0-9_]+", str(edge or ""))
        if not m_e:
            continue
        t1, t2 = m_e.group(1), m_e.group(2)
        if t1 == sales_table:
            sales_scope_tables.add(t2)
        elif t2 == sales_table:
            sales_scope_tables.add(t1)

    active_cols: List[Tuple[str, str]] = []
    sales_cols: Set[str] = set()
    import_cols: Set[str] = set()
    for tname, tp in knowledge.workspace.tables.items():
        if tp.row_count <= 0:
            continue
        is_imp = bool(re.search(r"nhap|import", tname, re.I))
        for cp in tp.columns:
            if cp.distinct_count > 0 and cp.null_count < tp.row_count:
                cname = str(cp.sql_name)
                active_cols.append((tname, cname))
                if tname == sales_table:
                    sales_cols.add(cname.lower())
                if is_imp:
                    import_cols.add(cname.lower())

    if not sales_cols:
        sales_cols = {c.lower() for _, c in active_cols}

    sales_scope_cols = [(t, c) for t, c in active_cols if t in sales_scope_tables] or active_cols
    all_col_lows = {c.lower() for _, c in active_cols}

    is_personal_cashflow_tbl = bool(
        t0.get("is_signed_outflow")
        or re.search(r"^(?:thu|so_?chi|ung_?giup|unggiup|sotienmung|sao_?ke|saoke|nganhang|vidientu)", sales_table or "", re.I)
    )
    is_commercial_pos = bool(
        not is_personal_cashflow_tbl
        and (
            re.search(r"hoa_?don|don_?hang|ban_?hang|sales|orders|cong_?no|sothu|so_?thu|lich_?thue|dien_?nuoc|soban|sovua|phieu_?dv|chi_?tiet", sales_table or "", re.I)
            or any(
                re.search(r"(?:^|_)(?:doanh_?thu|doanh_?so|thanh_?tien|tien_?hang|tien_?thue|tien_?phong|gia_?ban|so_?luong|ma_?don|ma_?hd|ma_?hoa_?don|khach_?hang|khach)(?:$|_)", c)
                for c in sales_cols
            )
        )
    )

    # Primary item entity column & localized phrasing (scoped strictly to sales_table + joined tables)
    item_col = None
    item_noun_vi, item_noun_en = "mặt hàng", "item"
    sales_noun_vi, sales_noun_en = "bán hàng", "sales"
    doc_noun_vi, doc_noun_en = "đơn hàng", "orders"
    import_noun_vi, import_noun_en = "hàng", "goods"

    for pat, n_vi, n_en, s_vi, s_en, d_vi, d_en, i_vi, i_en in (
        (r"(?:^|_)(?:ten_?thuoc|thuoc)(?:$|_)", "loại thuốc", "medicine", "bán thuốc", "pharmacy sales", "hóa đơn", "invoices", "thuốc", "medicines"),
        (r"(?:^|_)(?:ten_?mon|mon)(?:$|_)", "món", "menu item", "bán hàng", "cafe sales", "đơn hàng", "orders", "nguyên liệu", "inventory"),
        (r"(?:^|_)(?:vat_?lieu|ten_?vat_?lieu)(?:$|_)", "vật liệu", "material", "bán vật liệu", "material sales", "đơn hàng", "orders", "vật liệu", "materials"),
        (r"(?:^|_)(?:dich_?vu|service)(?:$|_)", "dịch vụ", "service", "dịch vụ", "service sales", "lượt làm", "visits", "dịch vụ", "services"),
        (r"(?:^|_)(?:ten_?hoa|m_?hoa|hoa)(?:$|_)", "loại hoa", "flower item", "bán hoa", "flower sales", "đơn hàng", "orders", "hoa", "flowers"),
        (r"(?:^|_)(?:ten_?bo|ma_?do|bo_?do)(?:$|_)", "mẫu đồ thuê", "rental item", "cho thuê", "rental sales", "phiếu thuê", "rentals", "mẫu đồ", "items"),
        (r"(?:^|_)(?:phong|so_?phong|ten_?phong)(?:$|_)", "phòng", "room", "thu tiền phòng", "room billing", "hóa đơn phòng", "room bills", "phòng", "rooms"),
        (r"(?:^|_)(?:ten_?san_?pham|san_?pham|ten_?hang|hang_?hoa|product(?:_?name)?|mat_?hang)(?:$|_)", "sản phẩm", "product", "bán hàng", "sales", "đơn hàng", "orders", "hàng", "goods"),
    ):
        found = next((c for _, c in sales_scope_cols if re.search(pat, c, re.I)), None)
        if found:
            item_col = found
            item_noun_vi, item_noun_en = n_vi, n_en
            sales_noun_vi, sales_noun_en = s_vi, s_en
            doc_noun_vi, doc_noun_en = d_vi, d_en
            import_noun_vi, import_noun_en = i_vi, i_en
            break

    # Category column & phrasing (scoped strictly to sales_table + joined tables)
    cat_col = None
    cat_noun_vi, cat_noun_en = "danh mục", "category"
    if is_commercial_pos:
        for pat, c_vi, c_en in (
            (r"^nhom_?mon$", "nhóm món", "menu category"),
            (r"(?:^|_)(?:nhom_?thuoc|loai_?thuoc)(?:$|_)", "nhóm thuốc", "medicine category"),
            (r"(?:^|_)(?:nhom_?hang|danh_?muc|loai_?hang|category(?:_?name)?)(?:$|_)", "nhóm hàng", "product category"),
        ):
            found_cat = next((c for _, c in sales_scope_cols if re.search(pat, c, re.I)), None)
            if found_cat:
                cat_col = found_cat
                cat_noun_vi, cat_noun_en = c_vi, c_en
                break

    def _collect_role_values(col_regex: str, limit: int = 10, allowed_tables: Optional[Set[str]] = None) -> List[str]:
        rx = re.compile(col_regex, re.I)
        vals_out: List[str] = []
        seen_low: Set[str] = set()
        for k, pairs in (knowledge.categorical_values or {}).items():
            tbl_part, col_part = (k.split(".", 1) + [""])[:2]
            if allowed_tables and tbl_part not in allowed_tables:
                continue
            if rx.search(col_part.lower()):
                for raw_v, _cnt in pairs:
                    if raw_v is None:
                        continue
                    sv = str(raw_v).strip()
                    if not sv or len(sv) < 2 or len(sv) > 45:
                        continue
                    sl = sv.lower()
                    if sl in {"(chưa xác định)", "(unassigned)", "n/a", "none", "null", "nan", "unknown"}:
                        continue
                    if sl not in seen_low:
                        seen_low.add(sl)
                        vals_out.append(sv)
                        if len(vals_out) >= limit:
                            return vals_out
        for ent in getattr(knowledge, "entity_entries", None) or ():
            if allowed_tables and str(getattr(ent, "table", "")) not in allowed_tables:
                continue
            if rx.search(str(getattr(ent, "column", "")).lower()):
                sv = str(getattr(ent, "raw_value", "") or "").strip()
                if not sv or len(sv) < 2 or len(sv) > 45:
                    continue
                sl = sv.lower()
                if sl in {"(chưa xác định)", "(unassigned)", "n/a", "none", "null", "nan", "unknown"}:
                    continue
                if sl not in seen_low:
                    seen_low.add(sl)
                    vals_out.append(sv)
                    if len(vals_out) >= limit:
                        return vals_out
        return vals_out

    # Channel values & column
    channel_col = next(
        (c for _, c in sales_scope_cols if re.search(r"(?:^|_)(?:kenh_?ban|kenh|channel|ban_?qua|nguon_?don|noi_?ban)(?:$|_)", c, re.I)),
        None,
    )
    channel_values: List[str] = _collect_role_values(
        r"(?:^|_)(?:kenh_?ban|kenh|channel|ban_?qua|nguon_?don|noi_?ban)(?:$|_)",
        limit=6,
        allowed_tables=sales_scope_tables or None,
    )
    category_values: List[str] = _collect_role_values(
        r"(?:^|_)(?:nhom_?mon|nhom_?thuoc|nhom_?hang|danh_?muc|loai_?hang|category(?:_?name)?)(?:$|_)",
        limit=8,
        allowed_tables=sales_scope_tables or None,
    )
    supplier_values: List[str] = _collect_role_values(
        r"(?:^|_)(?:nha_?cung_?cap|ncc|supplier(?:_?name)?)(?:$|_)",
        limit=8,
    )
    item_values: List[str] = _collect_role_values(
        r"(?:^|_)(?:ten_?thuoc|ten_?mon|vat_?lieu|ten_?vat_?lieu|ten_?san_?pham|ten_?hang|product(?:_?name)?)(?:$|_)",
        limit=12,
        allowed_tables=sales_scope_tables or None,
    )
    customer_values: List[str] = _collect_role_values(
        r"(?:^|_)(?:ten_?khach(?:_?hang)?|khach_?hang|customer(?:_?name)?|ben_?mua|doi_?tac)(?:$|_)",
        limit=8,
    )

    # Supplier / customer / numeric measure availability
    supplier_col = next(
        (c for _, c in active_cols if re.search(r"(?:^|_)(?:nha_?cung_?cap|ncc|supplier(?:_?name)?)(?:$|_)", c, re.I)),
        None,
    )
    customer_col = next(
        (c for _, c in active_cols if re.search(r"(?:^|_)(?:ten_?khach(?:_?hang)?|khach_?hang(?:_?ten)?|khach|khach_?thue|customer(?:_?name)?|ben_?mua|doi_?tac|hay_?goi)(?:$|_)", c, re.I)),
        None,
    )
    has_qty = any(re.search(r"(?:^|_)(?:so_?luong|sl|qty|quantity|so_?hop|boxes)(?:$|_)", c) for c in sales_cols)
    has_revenue = bool(
        is_commercial_pos
        and any(
            re.search(r"(?:^|_)(?:doanh_?thu|doanh_?so|thanh_?tien|tong_?tien|tien_?hang|tien_?thue|tien_?phong|t_?tien|da_?thu|tien_?cam|tien|gia_?thue|revenue|sales|total_?amount|amount)(?:$|_)", c)
            for c in sales_cols
        )
    )
    has_item_in_import = any(
        re.search(r"(?:^|_)(?:ten_?thuoc|thuoc|ten_?mon|mon|vat_?lieu|ten_?san_?pham|san_?pham|ten_?hang|hang_?hoa|product(?:_?name)?)(?:$|_)", c)
        for c in import_cols
    )

    sales_dcol = str(t0.get("date_col") or "")
    sales_range = None
    if sales_table and sales_dcol:
        sales_range = (knowledge.table_date_ranges or {}).get(f"{sales_table}.{sales_dcol}")
    if not sales_range and sales_table:
        for k, span in (knowledge.table_date_ranges or {}).items():
            if k.lower().startswith(f"{sales_table.lower()}.") and not re.search(
                r"(?:han_?dung|het_?han|hen_?tra|ngay_?sinh)", k.split(".", 1)[1], re.I
            ):
                sales_range = span
                break

    date_ref = (sales_range[1] if sales_range and len(sales_range) == 2 else None) or knowledge.data_max_date or ""
    ym = date_ref[:7] if len(date_ref) >= 7 else ""
    ym_phrase_vi = f"trong tháng {ym[5:7]}/{ym[:4]}" if ym else ""
    ym_phrase_en = f"in {ym}" if ym else ""

    if not sales_range and knowledge.data_min_date and knowledge.data_max_date:
        sales_range = (knowledge.data_min_date, knowledge.data_max_date)
    has_multi_day_sales = bool(sales_range and sales_range[0] != sales_range[1])

    has_cancelled = bool(t0.get("cancelled_values") or t0.get("returned_values"))

    # Generic fallback table info when schema does not match POS sales conventions
    def _pick_generic_table_cols(tp_obj: Any) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
        if tp_obj is None:
            return None, None, None, None
        preferred_txt = (
            "danh_muc", "nhom", "dich_vu", "ten_dich_vu", "khoan_chi", "nguon_thu",
            "loai", "hang_muc", "kenh", "nguoi_thuc_hien", "nguoi_chi", "nguoi_dung",
        )
        preferred_num = ("so_tien", "thanh_tien", "tong_tien", "doanh_thu", "chi_phi", "tien", "gia_tri", "amount")
        col_map = {str(cp.sql_name).lower(): cp for cp in tp_obj.columns if cp.distinct_count > 0 and cp.null_count < tp_obj.row_count}
        g_txt_cp = None
        for k in preferred_txt:
            cand_cp = col_map.get(k)
            if cand_cp is not None and cand_cp.inferred_type == "text" and 2 <= cand_cp.distinct_count <= max(80, tp_obj.row_count):
                g_txt_cp = cand_cp
                break
        if g_txt_cp is None:
            for cp in tp_obj.columns:
                if cp.distinct_count <= 0 or cp.null_count >= tp_obj.row_count:
                    continue
                c_low = str(cp.sql_name).lower()
                if cp.inferred_type == "text" and 2 <= cp.distinct_count <= max(50, tp_obj.row_count):
                    if not re.search(r"^(?:ma_|id\b|sdt|dien_?thoai|ngay|thoi_?gian|ghi_?chu|mo_?ta|source_?sheet|trang_?thai)", c_low):
                        g_txt_cp = cp
                        break
        g_num_cp = None
        for k in preferred_num:
            cand_cp = col_map.get(k)
            if cand_cp is not None and cand_cp.inferred_type in ("integer", "real", "numeric"):
                g_num_cp = cand_cp
                break
        if g_num_cp is None:
            for cp in tp_obj.columns:
                if cp.distinct_count <= 0 or cp.null_count >= tp_obj.row_count:
                    continue
                c_low = str(cp.sql_name).lower()
                if cp.inferred_type in ("integer", "real", "numeric") and not re.search(r"(?:^|_)(?:id|ma_|stt)(?:$|_)", c_low):
                    g_num_cp = cp
                    break
        t_col = g_txt_cp.sql_name if g_txt_cp is not None else None
        t_disp = _humanize_vi_schema_label(getattr(g_txt_cp, "raw_name", t_col), t_col) if g_txt_cp is not None else None
        n_col = g_num_cp.sql_name if g_num_cp is not None else None
        n_disp = _humanize_vi_schema_label(getattr(g_num_cp, "raw_name", n_col), n_col) if g_num_cp is not None else None
        return t_col, t_disp, n_col, n_disp

    fallback_table = sales_table or (valid_tables[0] if valid_tables else "data")
    tp_fb = knowledge.workspace.tables.get(fallback_table)
    fallback_table_disp = _humanize_vi_schema_label(getattr(tp_fb, "raw_name", fallback_table), fallback_table, is_table=True)
    fb_text_col, fb_text_disp, fb_num_col, fb_num_disp = _pick_generic_table_cols(tp_fb)

    multi_table_generics: List[Dict[str, str]] = []
    sorted_valid = sorted(
        valid_tables,
        key=lambda tn: -(getattr(knowledge.workspace.tables.get(tn), "row_count", 0) or 0),
    )
    for tn in sorted_valid[:6]:
        tp_cur = knowledge.workspace.tables.get(tn)
        if tp_cur is None or getattr(tp_cur, "row_count", 0) <= 0:
            continue
        tc, td, nc, nd = _pick_generic_table_cols(tp_cur)
        if tc and nc:
            multi_table_generics.append(
                {
                    "table": tn,
                    "table_disp": _humanize_vi_schema_label(getattr(tp_cur, "raw_name", tn), tn, is_table=True),
                    "text_col": tc,
                    "text_disp": td or tc,
                    "num_col": nc,
                    "num_disp": nd or nc,
                }
            )

    return {
        "caps": caps,
        "targets": targets,
        "sales_table": sales_table,
        "item_col": item_col,
        "item_noun_vi": item_noun_vi,
        "item_noun_en": item_noun_en,
        "sales_noun_vi": sales_noun_vi,
        "sales_noun_en": sales_noun_en,
        "doc_noun_vi": doc_noun_vi,
        "doc_noun_en": doc_noun_en,
        "import_noun_vi": import_noun_vi,
        "import_noun_en": import_noun_en,
        "cat_col": cat_col,
        "cat_noun_vi": cat_noun_vi,
        "cat_noun_en": cat_noun_en,
        "has_channel": bool(caps.get("has_channel") or channel_col),
        "channel_col": channel_col,
        "channel_values": channel_values,
        "category_values": category_values,
        "supplier_values": supplier_values,
        "item_values": item_values,
        "customer_values": customer_values,
        "has_import": bool(caps.get("has_import")),
        "has_import_price": bool(caps.get("has_import_price")),
        "has_supplier": bool(supplier_col),
        "has_item_in_import": has_item_in_import,
        "has_customers": bool(caps.get("has_customers") or customer_col),
        "has_debt": bool(caps.get("has_debt_or_payments")),
        "has_staff": bool(caps.get("has_staff")),
        "has_inventory": bool(caps.get("has_inventory")),
        "has_expiry": bool(caps.get("has_expiry")),
        "has_qty": has_qty,
        "has_revenue": has_revenue,
        "has_cancelled": has_cancelled,
        "returned_values": list(t0.get("returned_values") or []),
        "ym": ym,
        "ym_phrase_vi": ym_phrase_vi,
        "ym_phrase_en": ym_phrase_en,
        "has_multi_day_sales": has_multi_day_sales,
        "fallback_table": fallback_table,
        "fallback_table_disp": fallback_table_disp,
        "fb_text_col": fb_text_col,
        "fb_text_disp": fb_text_disp or fb_text_col,
        "fb_num_col": fb_num_col,
        "fb_num_disp": fb_num_disp or fb_num_col,
        "multi_table_generics": multi_table_generics,
        "all_col_lows": all_col_lows,
    }

