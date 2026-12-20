from __future__ import annotations
from server.engine.schema_context._imports import *  # noqa: F401,F403

def _index_entities_and_categories(
    conn: sqlite3.Connection, tables: Dict[str, TableProfile]
) -> Tuple[Dict[str, List[Tuple[str, int]]], List[EntityEntry]]:
    categorical: Dict[str, List[Tuple[str, int]]] = {}
    entries: List[EntityEntry] = []
    seen_entry: Set[Tuple[str, str, str]] = set()

    for tname, tp in tables.items():
        if tp.row_count <= 0:
            continue
        for cp in _active_columns(tp):
            # Categorical distribution (query exact counts for status cols; reuse top_values otherwise)
            is_status = bool(_ORDER_STATUS_COL_RE.search(cp.sql_name))
            if (
                not _SKIP_CAT_COL_RE.search(cp.sql_name)
                and 1 <= cp.distinct_count <= 25
                and (
                    is_status
                    or _CATEGORICAL_COL_RE.search(cp.sql_name)
                    or (cp.inferred_type == "text" and cp.distinct_count <= 15)
                )
            ):
                if is_status or cp.distinct_count > len(cp.top_values):
                    cat_rows = conn.execute(
                        f'SELECT "{cp.sql_name}", COUNT(*) FROM "{tname}" '
                        f'WHERE "{cp.sql_name}" IS NOT NULL GROUP BY "{cp.sql_name}" ORDER BY COUNT(*) DESC'
                    ).fetchall()
                    safe_cats = [
                        (pv, int(cnt))
                        for v, cnt in cat_rows
                        if v is not None and (pv := _safe_preview_val(v, max_len=80)) is not None
                    ]
                else:
                    safe_cats = [
                        (pv, int(cnt))
                        for v, cnt in cp.top_values
                        if v is not None and (pv := _safe_preview_val(v, max_len=80)) is not None
                    ]
                if safe_cats:
                    categorical[f"{tname}.{cp.sql_name}"] = safe_cats

            # Entity lookup values for product / customer / category / active ingredient / unit grounding
            if (
                cp.inferred_type == "text"
                and 1 <= cp.distinct_count <= 5000
                and (_ENTITY_COL_RE.search(cp.sql_name) or _CATEGORICAL_COL_RE.search(cp.sql_name))
            ):
                rows = conn.execute(
                    f'SELECT DISTINCT "{cp.sql_name}" FROM "{tname}" '
                    f'WHERE "{cp.sql_name}" IS NOT NULL'
                ).fetchall()
                for (raw_val,) in rows:
                    s_raw = _safe_preview_val(raw_val, max_len=120) or ""
                    if not s_raw:
                        continue
                    s_norm = norm_vn(s_raw)
                    if not s_norm or len(s_norm) < 2 or s_norm in _IGNORE_VALUE_TOKENS:
                        continue
                    key = (tname, cp.sql_name, s_raw)
                    if key in seen_entry:
                        continue
                    seen_entry.add(key)
                    toks = tuple(t for t in re.split(r"[^a-z0-9]+", s_norm) if t)
                    if toks:
                        entries.append(
                            EntityEntry(
                                table=tname,
                                column=cp.sql_name,
                                raw_value=s_raw,
                                norm_value=s_norm,
                                tokens=toks,
                            )
                        )
    return categorical, entries


def _classify_status_values(values: Sequence[str]) -> Tuple[List[str], List[str], List[str]]:
    """Classify order status strings into (valid_sales, cancelled, returned)."""
    valid: List[str] = []
    cancelled: List[str] = []
    returned: List[str] = []
    for raw in values:
        nv = norm_vn(raw)
        if re.search(r"huy|cancel|khong giao duoc|that bai", nv):
            cancelled.append(raw)
        elif re.search(r"tra\s*hang|tra\s*lai|doi\s*tra|hoan\s*tra|hoan\s*hang|hoan\s*don|hang\s*tra\s*ve|returned", nv):
            returned.append(raw)
        else:
            valid.append(raw)
    return valid, cancelled, returned


def _build_order_semantics(
    ws: BusinessWorkspace,
    categorical: Dict[str, List[Tuple[str, int]]],
    date_ranges: Dict[str, Tuple[str, str]],
    signed_cols: Optional[Dict[str, Dict[str, int]]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]], str]:
    """Derive generic SQL grain, status filter, and metric hints directly from profiled tables."""
    targets: List[Dict[str, Any]] = []
    grains: Dict[str, Dict[str, Any]] = {}
    hint_lines: List[str] = []
    signed_map = signed_cols or {}

    for tname, tp in ws.tables.items():
        if tp.row_count <= 0:
            continue
        active = _active_columns(tp)
        order_col: Optional[Any] = None
        date_col: Optional[str] = None
        status_col: Optional[str] = None
        rev_cols: List[str] = []
        debt_cols: List[str] = []

        for cp in active:
            if order_col is None and _ORDER_ID_NAME_RE.search(cp.sql_name):
                order_col = cp
            if date_col is None and f"{tname}.{cp.sql_name}" in date_ranges:
                date_col = cp.sql_name
            if status_col is None and _ORDER_STATUS_COL_RE.search(cp.sql_name) and not re.search(r"khach|nhap", tname, re.I):
                status_col = cp.sql_name
            if re.search(r"(?:^|_)(?:doanh_?thu|doanh_?so|tien_?hang|thanh_?tien|tt_?dong|tong_?tien_?hang|tong_?tien|tong_?bill|tien_?thue|tien_?dich_?vu|tien_?phong|gia_?thue|so_?tien|st_?vnd|tien)(?:$|_)", cp.sql_name, re.I):
                rev_cols.append(cp.sql_name)
            if re.search(r"(?:^|_)(?:da_?tra|da_?thu|chua_?tra|con_?no|con_?lai|khach_?da_?tra|khach_?tra)(?:$|_)", cp.sql_name, re.I):
                debt_cols.append(cp.sql_name)

        has_rep = bool(order_col is not None and order_col.distinct_count < tp.row_count)
        grains[tname] = {
            "row_count": tp.row_count,
            "order_id_col": order_col.sql_name if order_col else None,
            "distinct_orders": order_col.distinct_count if order_col else tp.row_count,
            "has_repeating_orders": has_rep,
            "date_col": date_col,
        }

        primary_rev = rev_cols[0] if rev_cols else None
        primary_signed = signed_map.get(f"{tname}.{primary_rev}") if primary_rev else None
        is_neg_majority = bool(primary_signed and primary_signed.get("neg_count", 0) > primary_signed.get("pos_count", 0))
        is_sales_tbl = bool(status_col) and not _MASTER_TABLE_RE.search(tname) and not re.search(r"nhap|khach|chi_?phi|so_?quy|thanh_?toan|giao_?hang", tname, re.I)
        is_tx_without_status = (
            not status_col
            and bool(date_col and rev_cols)
            and not is_neg_majority
            and not _MASTER_TABLE_RE.search(tname)
            and not re.search(
                r"nhap|khach|chi_?phi|so_?quy|thanh_?toan|giao_?hang|the_?lieu_?trinh|thelieutrinh|lich_?hen|lichhen|bang_?gia|banggia|sao_?ke|saoke|so_?chi|ung_?giup|unggiup|tien_?mung|sotienmung",
                tname,
                re.I,
            )
        )
        if not (is_sales_tbl or is_tx_without_status):
            continue

        if status_col:
            cat_vals = [v for v, _ in categorical.get(f"{tname}.{status_col}", [])]
            valid, cancelled, returned = _classify_status_values(cat_vals)
            bad_all = cancelled + returned
            valid_filter = (
                f"{status_col} NOT IN ({', '.join(repr(v) for v in bad_all)})"
                if bad_all
                else ""
            )
        else:
            valid, cancelled, returned, valid_filter = [], [], [], ""
        targets.append(
            {
                "table": tname,
                "status_col": status_col,
                "valid_values": valid,
                "cancelled_values": cancelled,
                "returned_values": returned,
                "valid_filter": valid_filter,
                "order_id_col": order_col.sql_name if order_col else None,
                "has_repeating_orders": has_rep,
                "date_col": date_col,
                "revenue_cols": rev_cols,
                "debt_cols": debt_cols,
                "is_signed_outflow": is_neg_majority,
            }
        )

        grain_desc = (
            f"1 dòng = 1 mặt hàng trong đơn -> đếm số đơn dùng COUNT(DISTINCT {order_col.sql_name})"
            if has_rep and order_col
            else "1 dòng = 1 đơn hàng -> đếm số đơn dùng COUNT(*)"
        )
        tbl_role_lbl = (
            "Bảng lịch sử giao dịch"
            if is_neg_majority
            else ("Bảng bán hàng" if status_col else "Bảng giao dịch/bán hàng")
        )
        line = f"- {tbl_role_lbl} `{tname}` ({grain_desc}"
        if date_col:
            line += f"; cột ngày chuẩn ISO = `{date_col}`"
        if not status_col and rev_cols:
            line += f"; cột tiền = `{rev_cols[0]}`"
        if valid_filter:
            line += (
                f"; lọc đơn thành công (CHỈ dùng khi tính doanh thu/số đơn thành công; "
                f"TUYỆT ĐỐI KHÔNG lọc khi hỏi đơn huỷ/tỷ lệ huỷ/trả hàng): `{valid_filter}` [giữ cả đang giao: {valid}]"
            )
        if cancelled:
            line += f"; đơn HUỶ = {cancelled}"
        if returned:
            line += f"; đơn TRẢ = {returned}"
        line += ")."
        hint_lines.append(line)
        if debt_cols:
            hint_lines.append(
                f"  Lưu ý: chỉ dùng các cột nợ/thu {debt_cols} khi câu hỏi hỏi công nợ/trả nợ/đã trả; TUYỆT ĐỐI KHÔNG tự lọc `= 0` khi tính doanh thu hoặc số đơn."
            )

    target_tables = {t["table"] for t in targets}
    for tname, tp in ws.tables.items():
        if tp.row_count <= 0 or tname in target_tables:
            continue
        active = _active_columns(tp)
        has_date_col = any(f"{tname}.{cp.sql_name}" in date_ranges for cp in active)
        if has_date_col:
            continue
        cols_csv = ", ".join(cp.sql_name for cp in active)
        hint_lines.append(
            f"- Bảng danh mục/tra cứu `{tname}` ({cols_csv}): dùng trực tiếp khi hỏi danh sách/thuộc tính/đơn giá mà không hỏi doanh thu hay giao dịch."
        )

    for tname, tp in ws.tables.items():
        if tp.row_count <= 0:
            continue
        sheet_cp = next((c for c in _active_columns(tp) if c.sql_name.lower() == "source_sheet"), None)
        if sheet_cp is not None and sheet_cp.distinct_count >= 2:
            samples = ", ".join(repr(v) for v, _ in sheet_cp.top_values[:4])
            tbl_date_cols = [c.sql_name for c in _active_columns(tp) if f"{tname}.{c.sql_name}" in date_ranges]
            if tbl_date_cols:
                hint_lines.append(
                    f"- Lưu ý bảng `{tname}`: cột `source_sheet` chỉ lưu tên sheet nguồn (VD: {samples}), KHÔNG phải cột ngày ISO! "
                    f"Khi lọc hoặc nhóm theo ngày/tháng/năm BẮT BUỘC dùng cột `{tbl_date_cols[0]}`, TUYỆT ĐỐI KHÔNG lọc `source_sheet BETWEEN ...` hay so sánh ngày trên `source_sheet`!"
                )
            else:
                hint_lines.append(
                    f"- Bảng `{tname}` gộp dữ liệu từ nhiều kỳ/sheet trong cột `source_sheet` (VD: {samples}) "
                    f"-> Khi câu hỏi hỏi lịch sử/diễn biến qua các kỳ hoặc từng tháng, BẮT BUỘC `SELECT source_sheet, ...` (TUYỆT ĐỐI KHÔNG `SUM` gộp mất `source_sheet` thành 1 dòng!)."
                )

    for full_col, s_info in sorted(signed_map.items()):
        t_part, c_part = full_col.split(".", 1)
        neg_cnt = int(s_info.get("neg_count", 0))
        pos_cnt = int(s_info.get("pos_count", 0))
        if neg_cnt > 0 and pos_cnt > 0:
            hint_lines.append(
                f"- QUY ƯỚC DẤU ÂM/DƯƠNG BẢNG `{t_part}` (cột `{c_part}` có {neg_cnt} dòng âm `< 0` và {pos_cnt} dòng dương `> 0`): "
                f"Số ÂM (`{c_part} < 0`) là khoản CHI RA / KHẤU TRỪ / PHÍ; Số DƯƠNG (`{c_part} > 0`) là khoản THU VÀO / NHẬN TIỀN. "
                f"Khi tính tổng chi/phí, hoặc xếp hạng Top / so sánh quy mô / tỷ trọng 'tổng số tiền cao nhất' theo danh mục/đối tượng (không hỏi chênh lệch ròng): "
                f"BẮT BUỘC lọc đúng chiều (VD: `WHERE {c_part} < 0` cho khoản chi, kèm `<cột_nhóm> IS NOT NULL`) và dùng `ROUND_HALF_UP(SUM(ABS({c_part})), 0)` "
                f"cùng `ORDER BY SUM(ABS({c_part})) DESC` để tổng tiền DƯƠNG và không bị đảo ngược thứ tự xếp hạng! "
                f"Chỉ giữ nguyên `SUM({c_part})` có dấu khi hỏi rõ chênh lệch thu chi / dòng tiền ròng / biến động số dư."
            )
        elif neg_cnt > 0:
            hint_lines.append(
                f"- QUY ƯỚC DẤU ÂM BẢNG `{t_part}`: cột `{c_part}` lưu toàn bộ giá trị dạng số âm (`< 0`) -> "
                f"khi tính tổng, trung bình hoặc xếp hạng BẮT BUỘC dùng `ABS({c_part})` (`ROUND_HALF_UP(SUM(ABS({c_part})), 0)`) "
                f"để kết quả dương và đúng thứ tự cao-thấp!"
            )

    return targets, grains, "\n".join(hint_lines)


_JOIN_KEY_RE = re.compile(
    r"^(?:ma_[a-z0-9_]+|so_bn|so_hd|so_ct|so_phieu|phieu|phong|sdt|dien_?thoai|di_?dong|phone|sku|barcode|khach|ten_khach|ma_nv|ma_hs|tho|tho_chinh|ma_do|dich_vu|[a-z0-9_]+_id|[a-z0-9_]+_code)$",
    re.IGNORECASE,
)


_DICT_TABLE_RE = re.compile(
    r"(?:ghi_?tat|quy_?doi|quy_?cach|tru_?bi|ca_?lam|lich_?nghi|ds_?phong|dm_?coso)",
    re.IGNORECASE,
)


_OVERLAP_FK_COL_RE = re.compile(
    r"^(?:ma|ma_[a-z0-9_]+|so_[a-z0-9_]+|id$|customer_id|phieu|phong|khach|ten_khach|khach_hang|ho_ten|ten_goi|hay_goi|biet_danh|tho|tho_chinh|tho_phu|hen_tho|nhan_vien|dich_vu|ten_sp|ten_mon|ten_hang|ma_do|m_hoa|sdt|dien_thoai|di_dong)|(?:_id|_code|_ban|_tu|_ct)$",
    re.IGNORECASE,
)


_DIRECTORY_TABLE_RE = re.compile(
    r"^(?:danh_?ba|danh_?sach|khach_?hang|dm_|nhan_?vien|tho|banggia|bang_?gia|san_?pham|hang_?hoa)",
    re.IGNORECASE,
)


def _annotate_optional_directory_edge(
    conn: Optional[sqlite3.Connection],
    t1: str,
    c1: str,
    t2: str,
    c2: str,
) -> str:
    """Append a LEFT JOIN + COALESCE note when transaction rows exist without a directory match."""
    edge = f"{t1}.{c1} = {t2}.{c2}"
    if conn is None:
        return edge
    is_d1 = bool(_DIRECTORY_TABLE_RE.search(t1))
    is_d2 = bool(_DIRECTORY_TABLE_RE.search(t2))
    if is_d1 == is_d2:
        return edge
    t_dir, c_dir, t_tx, c_tx = (t1, c1, t2, c2) if is_d1 else (t2, c2, t1, c1)
    try:
        tx_rows = conn.execute(
            f'SELECT DISTINCT trim(CAST(v AS TEXT)) FROM ('
            f'SELECT "{c_tx}" AS v FROM "{t_tx}" WHERE "{c_tx}" IS NOT NULL LIMIT 3000'
            f') WHERE trim(CAST(v AS TEXT)) != \'\' LIMIT 600'
        ).fetchall()
        tx_vals = {str(r[0]).strip() for r in tx_rows if r and r[0] is not None and str(r[0]).strip()}
        if not tx_vals:
            return edge
        dir_rows = conn.execute(
            f'SELECT DISTINCT trim(CAST("{c_dir}" AS TEXT)) FROM "{t_dir}" '
            f'WHERE "{c_dir}" IS NOT NULL LIMIT 10000'
        ).fetchall()
        dir_vals = {str(r[0]).strip() for r in dir_rows if r and r[0] is not None and str(r[0]).strip()}
        if tx_vals - dir_vals:
            return f"{edge} (dùng LEFT JOIN {t_dir} + COALESCE vì có dòng ở {t_tx} chưa có trong {t_dir})"
    except sqlite3.Error:
        pass
    return edge

