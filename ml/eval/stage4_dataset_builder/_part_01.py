from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

@dataclass
class ShopSchemaRoles:
    sales_table: Optional[str] = None
    sales_date_col: Optional[str] = None
    sales_order_id_col: Optional[str] = None
    sales_status_col: Optional[str] = None
    valid_filter: str = ""
    cancelled_values: Tuple[str, ...] = ()
    returned_values: Tuple[str, ...] = ()
    has_repeating_orders: bool = False
    sales_header_table: Optional[str] = None
    sales_header_key: Optional[str] = None
    sales_header_date_col: Optional[str] = None
    sales_header_status_col: Optional[str] = None
    sales_header_valid_filter: str = ""
    sales_header_join_col: Optional[str] = None
    amount_col: Optional[str] = None
    qty_col: Optional[str] = None
    unit_price_col: Optional[str] = None
    item_table: Optional[str] = None
    item_join_sales_col: Optional[str] = None
    item_join_dim_col: Optional[str] = None
    item_name_col: Optional[str] = None
    cat_table: Optional[str] = None
    cat_col: Optional[str] = None
    cat_join_sales_col: Optional[str] = None
    cat_join_dim_col: Optional[str] = None
    channel_col: Optional[str] = None
    cust_col: Optional[str] = None
    cust_table: Optional[str] = None
    cust_group_col: Optional[str] = None
    cust_join_sales_col: Optional[str] = None
    cust_join_dim_col: Optional[str] = None
    import_table: Optional[str] = None
    import_date_col: Optional[str] = None
    import_status_col: Optional[str] = None
    import_valid_filter: str = ""
    import_amt_col: Optional[str] = None
    import_qty_col: Optional[str] = None
    import_item_col: Optional[str] = None
    import_header_table: Optional[str] = None
    import_header_key: Optional[str] = None
    import_header_date_col: Optional[str] = None
    import_header_status_col: Optional[str] = None
    import_header_valid_filter: str = ""
    import_header_join_col: Optional[str] = None
    debt_col: Optional[str] = None
    paid_col: Optional[str] = None


def _qident(name: str) -> str:
    return f'"{name}"' if re.search(r"[^a-zA-Z0-9_]", name) else name


def _pick_first_col(cols: Sequence[str], patterns: Sequence[str]) -> Optional[str]:
    low_map = {c.lower(): c for c in cols}
    for pat in patterns:
        rx = re.compile(pat, re.IGNORECASE)
        for cl, orig in low_map.items():
            if rx.search(cl):
                return orig
    return None


def _find_join_key(
    src_cols: Sequence[str],
    dst_cols: Sequence[str],
    join_graph: Sequence[str],
    src_tbl: str,
    dst_tbl: str,
) -> Optional[Tuple[str, str]]:
    for edge in join_graph:
        clean = edge.split(" (", 1)[0]
        if " = " not in clean:
            continue
        l_part, r_part = [p.strip() for p in clean.split(" = ", 1)]
        if "." not in l_part or "." not in r_part:
            continue
        lt, lc = l_part.split(".", 1)
        rt, rc = r_part.split(".", 1)
        if lt.lower() == src_tbl.lower() and rt.lower() == dst_tbl.lower():
            return lc, rc
        if rt.lower() == src_tbl.lower() and lt.lower() == dst_tbl.lower():
            return rc, lc
    dst_low = {c.lower(): c for c in dst_cols}
    for c in src_cols:
        cl = c.lower()
        if cl in dst_low and cl not in {"ngay", "thang", "nam", "trang_thai", "ghi_chu", "so_luong", "don_gia"}:
            return c, dst_low[cl]
    return None


def discover_shop_roles(knowledge: WorkspaceKnowledge) -> ShopSchemaRoles:
    """Extract main sales, header, item, customer, debt, and import tables/columns generically."""
    roles = ShopSchemaRoles()
    ws = knowledge.workspace
    targets = {t["table"]: t for t in (knowledge.order_status_targets or [])}
    tables = ws.tables

    # 1. Pick line/fact sales table
    sales_candidates: List[Tuple[int, str]] = []
    for tname, tp in tables.items():
        if tp.row_count <= 0:
            continue
        cols = [c.sql_name for c in tp.columns]
        has_amt = any(re.search(r"(?:thanh_?tien|tt_?dong|tien_?hang|tong_?sau_?giam|tong_?tien|t_?tien|tong_?bill|^tong$|tien)", c, re.I) for c in cols)
        has_item = any(re.search(r"(?:ten_?(?:sp|hang|mon|thuoc)|ma_?(?:hang|sp|thuoc|mat_hang)|id_?(?:sp|hang|mon)|san_?pham|vat_?lieu)", c, re.I) for c in cols)
        if re.search(r"nhap|khach|nha_cung|ton_kho|lich_?su|quy_?doi|lo_?hang|thuoc$", tname, re.I):
            continue
        score = 0
        if tname in targets:
            score += 40
        if has_amt:
            score += 25
        if has_item:
            score += 20
        if re.search(r"chi_?tiet|chitiet", tname, re.I):
            score += 15
        if re.search(r"ban_?hang|don_?hang|hoa_?don|banhang", tname, re.I):
            score += 12
        score += min(10, tp.row_count // 100)
        if score >= 25:
            sales_candidates.append((score, tname))
    sales_candidates.sort(key=lambda x: (-x[0], x[1]))

    if sales_candidates:
        st = sales_candidates[0][1]
        roles.sales_table = st
        st_cols = [c.sql_name for c in tables[st].columns]
        tgt = targets.get(st, {})
        roles.sales_order_id_col = tgt.get("order_id_col") or _pick_first_col(
            st_cols,
            [r"^(?:ma_?(?:hoa_?don|don(?:_?hang)?|giao_?dich|chung_?tu|bill)|so_?(?:hoa_?don|hd))$"],
        )
        roles.sales_date_col = tgt.get("date_col") or next(
            (k.split(".", 1)[1] for k in knowledge.table_date_ranges if k.startswith(f"{st}.")),
            None,
        )
        roles.sales_status_col = tgt.get("status_col") or _pick_first_col(
            st_cols, [r"^(?:trang_?thai(?:_?don)?|tinh_?trang|ket_?qua|xu_?ly)$"]
        )
        roles.valid_filter = tgt.get("valid_filter") or ""
        roles.cancelled_values = tuple(tgt.get("cancelled_values") or ())
        roles.returned_values = tuple(tgt.get("returned_values") or ())
        roles.has_repeating_orders = bool(tgt.get("has_repeating_orders"))
        roles.amount_col = _pick_first_col(
            st_cols,
            [
                r"^(?:thanh_?tien|tt_?dong|tien_?hang|tong_?sau_?giam_?gia|tong_?tien(?:_?hang)?|t_?tien|tong_?bill|tong|tien)$",
                r"(?:thanh_?tien|tien_?hang|tong_?tien|t_?tien|tong_?bill)",
            ],
        )
        roles.qty_col = _pick_first_col(
            st_cols,
            [r"^(?:so_?luong_?quy_?doi|sl_?quy_?ra_?le|sl_?quy_?doi|sl_?co_?ban|so_?luong(?:_?san_?pham)?|slg|sluong|sl|qty)$"],
        )
        roles.unit_price_col = _pick_first_col(
            st_cols,
            [r"^(?:gia_?ban|don_?gia|gia_?niem_?yet|gia_?san_?pham|gia)$"],
        )
        roles.channel_col = _pick_first_col(st_cols, [r"(?:kenh_?ban|kenh|nguon_?don|channel)"])
        roles.item_name_col = _pick_first_col(
            st_cols,
            [r"^(?:ten_?(?:hang(?:_?hoa)?|san_?pham|sp|mon|thuoc|vat_?lieu)|san_?pham|vat_?lieu|chi_?tiet_?hang)$"],
        )
        roles.cust_col = _pick_first_col(
            st_cols, [r"^(?:ten_?khach(?:_?hang)?|ten_?kh|khach_?hang|khach|doi_?tac)$"]
        )
        roles.debt_col = _pick_first_col(st_cols, [r"^(?:con_?no|du_?no|no|cong_?no)$"])
        roles.paid_col = _pick_first_col(st_cols, [r"^(?:khach_?da_?tra|da_?tra|da_?thu)$"])

        # Look for separate sales header table (when date or status lives in hoadon while amount lives in chitiet)
        for _, cand_h in sales_candidates[1:]:
            h_cols = [c.sql_name for c in tables[cand_h].columns]
            if roles.sales_date_col and roles.valid_filter:
                break
            jk = _find_join_key(st_cols, h_cols, knowledge.join_graph, st, cand_h)
            if not jk:
                continue
            h_tgt = targets.get(cand_h, {})
            h_dcol = h_tgt.get("date_col") or next(
                (k.split(".", 1)[1] for k in knowledge.table_date_ranges if k.startswith(f"{cand_h}.")),
                None,
            )
            if h_dcol or h_tgt.get("valid_filter"):
                roles.sales_header_table = cand_h
                roles.sales_header_join_col, roles.sales_header_key = jk
                roles.sales_header_date_col = h_dcol
                roles.sales_header_status_col = h_tgt.get("status_col")
                roles.sales_header_valid_filter = h_tgt.get("valid_filter") or ""
                if not roles.sales_order_id_col:
                    roles.sales_order_id_col = jk[0]
                if not roles.cancelled_values and h_tgt.get("cancelled_values"):
                    roles.cancelled_values = tuple(h_tgt["cancelled_values"])
                if not roles.returned_values and h_tgt.get("returned_values"):
                    roles.returned_values = tuple(h_tgt["returned_values"])
                if not roles.channel_col:
                    roles.channel_col = _pick_first_col(h_cols, [r"(?:kenh_?ban|kenh|nguon_?don|channel)"])
                if not roles.cust_col:
                    roles.cust_col = _pick_first_col(
                        h_cols, [r"^(?:ten_?khach(?:_?hang)?|ten_?kh|khach_?hang|khach)$"]
                    )
                if not roles.debt_col:
                    roles.debt_col = _pick_first_col(h_cols, [r"^(?:con_?no|du_?no|no)$"])
                if not roles.paid_col:
                    roles.paid_col = _pick_first_col(h_cols, [r"^(?:khach_?da_?tra|da_?tra|da_?thu)$"])
                break

        # Item / category lookup table if missing on fact
        for tname, tp in tables.items():
            if tp.row_count <= 0 or tname == st:
                continue
            cols = [c.sql_name for c in tp.columns]
            if re.search(r"san_?pham|hang_?hoa|thuoc|danh_?muc", tname, re.I):
                jk = _find_join_key(st_cols, cols, knowledge.join_graph, st, tname)
                if jk:
                    name_c = _pick_first_col(cols, [r"^(?:ten_?(?:hang(?:_?hoa)?|san_?pham|sp|thuoc|mon)|san_?pham)$"])
                    cat_c = _pick_first_col(cols, [r"(?:nhom|danh_?muc|loai|hoat_?chat|phan_?loai)"])
                    if name_c and not roles.item_name_col:
                        roles.item_table = tname
                        roles.item_join_sales_col, roles.item_join_dim_col = jk
                        roles.item_name_col = name_c
                    if cat_c and not roles.cat_col:
                        roles.cat_table = tname
                        roles.cat_col = cat_c
                        roles.cat_join_sales_col, roles.cat_join_dim_col = jk
            if re.search(r"khach", tname, re.I):
                src_tbl_c = roles.sales_header_table or st
                src_cols_c = [c.sql_name for c in tables[src_tbl_c].columns]
                jk = _find_join_key(src_cols_c, cols, knowledge.join_graph, src_tbl_c, tname)
                if jk:
                    cg = _pick_first_col(cols, [r"(?:nhom_?khach|doi_?tuong_?kh|hang|loai_?khach)"])
                    cn = _pick_first_col(cols, [r"(?:ten_?khach(?:_?hang)?|ten_?kh|ho_?ten)"])
                    if cg or cn:
                        roles.cust_table = tname
                        roles.cust_join_sales_col, roles.cust_join_dim_col = jk
                        roles.cust_group_col = cg
                        if not roles.cust_col and cn:
                            roles.cust_col = cn

        # Import tables
        imp_cands = [
            tname
            for tname, tp in tables.items()
            if tp.row_count > 0 and re.search(r"nhap_?hang|phieu_?nhap|nhap_?kho", tname, re.I)
        ]
        for ic in imp_cands:
            icols = [c.sql_name for c in tables[ic].columns]
            amt = _pick_first_col(icols, [r"^(?:thanh_?tien|tong_?tien(?:_?nhap)?|tien_?nhap)$"])
            qty = _pick_first_col(icols, [r"^(?:so_?luong(?:_?nhap)?|sl_?nhap|sl)$"])
            if amt or qty:
                roles.import_table = ic
                roles.import_amt_col = amt
                roles.import_qty_col = qty
                roles.import_item_col = _pick_first_col(icols, [r"(?:ten_?(?:hang|sp|thuoc)|product|san_?pham|ma_?hang)"])
                roles.import_date_col = next(
                    (k.split(".", 1)[1] for k in knowledge.table_date_ranges if k.startswith(f"{ic}.")),
                    _pick_first_col(icols, [r"(?:ngay_?nhap|thoi_?gian|ngay)"]),
                )
                roles.import_status_col = _pick_first_col(icols, [r"^(?:trang_?thai|tinh_?trang)$"])
                if roles.import_status_col and f"{ic}.{roles.import_status_col}" in knowledge.categorical_values:
                    bad = [
                        v
                        for v, _ in knowledge.categorical_values[f"{ic}.{roles.import_status_col}"]
                        if re.search(r"huy|cancel", norm_vn(v))
                    ]
                    if bad:
                        roles.import_valid_filter = f"{roles.import_status_col} NOT IN ({', '.join(repr(b) for b in bad)})"
                break
        if roles.import_table and not roles.import_date_col:
            ic = roles.import_table
            icols = [c.sql_name for c in tables[ic].columns]
            for h_cand in imp_cands:
                if h_cand == ic:
                    continue
                hcols = [c.sql_name for c in tables[h_cand].columns]
                jk = _find_join_key(icols, hcols, knowledge.join_graph, ic, h_cand)
                hd = next((k.split(".", 1)[1] for k in knowledge.table_date_ranges if k.startswith(f"{h_cand}.")), None)
                if jk and hd:
                    roles.import_header_table = h_cand
                    roles.import_header_join_col, roles.import_header_key = jk
                    roles.import_header_date_col = hd
                    roles.import_header_status_col = _pick_first_col(hcols, [r"^(?:trang_?thai|tinh_?trang)$"])
                    break

    return roles


def _date_clause(alias_col: str, start: str, end: str) -> str:
    if start == "0001-01-01":
        return f"substr({alias_col}, 1, 10) <= '{end}'"
    if start == end:
        return f"substr({alias_col}, 1, 10) = '{start}'"
    return f"substr({alias_col}, 1, 10) BETWEEN '{start}' AND '{end}'"


def _status_sql(status_col: Optional[str], valid_filter: str, alias: str) -> str:
    if not valid_filter or not status_col:
        return ""
    if f"{status_col}" in valid_filter:
        return valid_filter.replace(status_col, f"{alias}.{status_col}", 1)
    return f"{alias}.{valid_filter}"


def _build_sales_from_and_where(
    roles: ShopSchemaRoles,
    bounded: Optional[Tuple[str, str]],
    include_valid_status: bool = True,
    need_cust_join: bool = False,
    need_item_join: bool = False,
) -> Tuple[str, List[str], str, Optional[str]]:
    """Build (FROM clause, WHERE list, date_col_expr, order_id_expr) for main sales schema."""
    st = roles.sales_table or ""
    from_sql = f"{_qident(st)} f"
    wheres: List[str] = []
    d_expr = f"f.{_qident(roles.sales_date_col)}" if roles.sales_date_col else None
    oid_expr = f"f.{_qident(roles.sales_order_id_col)}" if roles.sales_order_id_col else None

    st_f = _status_sql(roles.sales_status_col, roles.valid_filter, "f")
    if include_valid_status and st_f:
        wheres.append(st_f)

    if roles.sales_header_table and roles.sales_header_join_col and roles.sales_header_key:
        from_sql += (
            f"\nJOIN {_qident(roles.sales_header_table)} h "
            f"ON f.{_qident(roles.sales_header_join_col)} = h.{_qident(roles.sales_header_key)}"
        )
        if roles.sales_header_date_col and not d_expr:
            d_expr = f"h.{_qident(roles.sales_header_date_col)}"
        hf = _status_sql(roles.sales_header_status_col, roles.sales_header_valid_filter, "h")
        if include_valid_status and hf:
            wheres.append(hf)
        if not oid_expr:
            oid_expr = f"h.{_qident(roles.sales_header_key)}"

    if need_item_join and roles.item_table and roles.item_join_sales_col and roles.item_join_dim_col:
        from_sql += (
            f"\nJOIN {_qident(roles.item_table)} sp "
            f"ON f.{_qident(roles.item_join_sales_col)} = sp.{_qident(roles.item_join_dim_col)}"
        )

    if need_cust_join and roles.cust_table and roles.cust_join_sales_col and roles.cust_join_dim_col:
        src_al = "h" if (roles.sales_header_table and roles.cust_join_sales_col in {
            roles.sales_header_key
        } or roles.sales_header_table) else "f"
        from_sql += (
            f"\nLEFT JOIN {_qident(roles.cust_table)} kh "
            f"ON {src_al}.{_qident(roles.cust_join_sales_col)} = kh.{_qident(roles.cust_join_dim_col)}"
        )

    if bounded and d_expr:
        wheres.append(_date_clause(d_expr, bounded[0], bounded[1]))

    return from_sql, wheres, (d_expr or ""), oid_expr

