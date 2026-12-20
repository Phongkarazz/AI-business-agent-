from __future__ import annotations
from server.engine.schema_context._imports import *  # noqa: F401,F403

_NON_TX_DATE_RE = re.compile(
    r"(?:^|_)(?:sinh|sinh_nhat|ngay_sinh|han_su_dung|han_dung|het_han|ngay_het_han|han_tra|han_no|han_thanh_toan|hsd|khai_truong|nhan_viec|thoi_viec|tao_luc|ngay_tao|thoi_gian_tao|ngay_cap_nhat)(?:$|_)",
    re.IGNORECASE,
)


_MASTER_TABLE_RE = re.compile(
    r"(?:san_?pham|hang_?hoa|khach_?hang|nhan_?vien|chi_?nhanh|nha_?cung_?cap|thuoc|quy_?doi|don_?vi|danh_?muc|bang_?gia|lo_?hang)",
    re.IGNORECASE,
)


_CATEGORICAL_COL_RE = re.compile(
    r"(?:trang_?thai|status|tinh_?trang|ket_?qua|xu_?ly|ghi_?chu_?tt|kenh(?:_?ban)?|ban_?qua|nguon_?don|channel|"
    r"phuong_?thuc(?:_?tt|_?thanh_?toan)?|hinh_?thuc(?:_?tt|_?thanh_?toan)?|pttt|cach_?hoan|cach_?tt|"
    r"nhom|group|loai|danh_?muc|don_?vi|dvt|ban_?theo_?don|thuoc_?ke_?don|ke_?don|kieu|chuc_?vu|nguyen_?nhan|ly_?do|khu_?vuc|hang$)",
    re.IGNORECASE,
)


_SKIP_CAT_COL_RE = re.compile(
    r"(?:^|_)(?:ma_?so_?thue|mst|dien_?thoai|sdt|phone|so_?dien_?thoai|email|e_mail|cccd|cmnd|ma_?kh|ma_?hang|ma_?sku|ma_?vach|barcode|nguoi_?tao|picture|photo|image|img|avatar|thumbnail|blob|binary)(?:$|_)",
    re.IGNORECASE,
)


def _safe_preview_val(v: Any, max_len: int = 64) -> Optional[str]:
    """Filter out binary/JPEG BLOB payloads and clip overly long cell text for prompt safety."""
    if v is None or isinstance(v, (bytes, bytearray, memoryview)):
        return None
    s = normalize_nfc(str(v)).strip()
    if not s or s == "<binary>":
        return None
    if s.startswith(("b'\\x", 'b"\\x', "\\xff\\xd8", "\\x89PNG")):
        return None
    if len(s) > 180 and ("\\x" in s[:80] or " " not in s[:100]):
        return None
    return (s[: max_len - 1] + "…") if len(s) > max_len else s


_ORDER_STATUS_COL_RE = re.compile(
    r"(?:^|_)(?:status|trang_?thai(?:_?don(?:_?hang)?|_?xu_?ly)?|ket_?qua|tinh_?trang(?:_?don)?|ghi_?chu_?tt|xu_?ly)(?:$|_)",
    re.IGNORECASE,
)


_ORDER_ID_NAME_RE = re.compile(
    r"(?:^|_)(?:ma_?(?:hoa_?don|don(?:_?hang)?|phieu|bill|chung_?tu|gd)|so_?(?:hoa_?don|ct|bill|phieu)|order_?id)(?:$|_)",
    re.IGNORECASE,
)


_ENTITY_COL_RE = re.compile(
    r"(?:ten|name|hang|mon|san_?pham|product|khach|customer|hoat_?chat|thanh_?phan|nhom|danh_?muc|"
    r"loai|nha_?cung_?cap|nhan_?vien|ncc|sku|ma_hang|ma_khach|nguyen_?nhan|doi_?tac|ben_?mua|"
    r"(?:^|_)(?:sp|hoa|m_?hoa|mon_?cam|phong|ma_?do|dich_?vu|mua_?o|nguon_?thu|khoan_?chi|vua|nguoi_?(?:dat|mua|nhan|ban|giao|chi)|ten_?goi|biet_?danh|lop|mon|tho|tai_?xe)(?:$|_))",
    re.IGNORECASE,
)


_IGNORE_VALUE_TOKENS = frozenset(
    {"", "none", "null", "nan", "khach le", "vang lai", "khong", "co", "binh thuong"}
)


@dataclass
class EntityEntry:
    table: str
    column: str
    raw_value: str
    norm_value: str
    tokens: Tuple[str, ...]


@dataclass
class WorkspaceKnowledge:
    workspace: BusinessWorkspace
    schema_prompt: str
    table_date_ranges: Dict[str, Tuple[str, str]]
    data_min_date: Optional[str]
    data_max_date: Optional[str]
    capabilities: Dict[str, bool]
    categorical_values: Dict[str, List[Tuple[str, int]]]
    entity_entries: List[EntityEntry] = field(default_factory=list)
    valid_tables: List[str] = field(default_factory=list)
    order_status_targets: List[Dict[str, Any]] = field(default_factory=list)
    semantic_summary: str = ""
    table_grains: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    datetime_columns: Set[str] = field(default_factory=set)
    join_graph: List[str] = field(default_factory=list)
    dictionary_summary: str = ""
    profiler_alerts: List[str] = field(default_factory=list)
    signed_amount_columns: Dict[str, Dict[str, int]] = field(default_factory=dict)


def _active_columns(tp: TableProfile) -> List[Any]:
    """Return columns that actually contain at least one non-null value."""
    if tp.row_count <= 0:
        return []
    return [cp for cp in tp.columns if cp.distinct_count > 0 and cp.null_count < tp.row_count]


def _detect_capabilities(ws: BusinessWorkspace) -> Dict[str, bool]:
    """Infer shop schema capabilities strictly from populated columns and non-empty tables."""
    active_col_tokens: List[str] = []
    customer_table_cols: List[str] = []
    has_nonempty_cust_values = False

    for tname, tp in ws.tables.items():
        if tp.row_count <= 0:
            continue
        is_cust_tbl = bool(
            re.search(
                r"khach|customer|hoa_?don|don_?hang|ban_?hang|so_?chi_?tiet|sobanhang|"
                r"lich_?thue|tra_?do|danh_?ba|socamdo|thelieutrinh|lichhen|dondat|sothu|sothutien|ds_?lop",
                tname,
                re.I,
            )
        )
        is_named_person_tbl = bool(
            re.search(r"danh_?ba|khach|lich_?thue|socamdo|thelieutrinh|lichhen|sothutien|ds_?lop", tname, re.I)
        )
        for cp in _active_columns(tp):
            active_col_tokens.append(f"{tname}.{cp.sql_name}".lower())
            if is_cust_tbl:
                customer_table_cols.append(f"{tname}.{cp.sql_name}".lower())
            is_cust_col = bool(
                re.search(
                    r"^(?:khach|khach_?thue)$|(?:^|_)(?:ten_?kh(?:ach(?:_?hang)?)?|tenkh|khach_?hang|khach_?thue|"
                    r"ma_?kh(?:ach(?:_?hang)?)?|ma_kh_mua|customer_?id|customer_?name|customer|client_?name|"
                    r"ben_?mua|doi_?tac|so_?kh|nguoi_?(?:mua|nhan|dat)|ten_?hs|hoc_?sinh)(?:$|_)",
                    cp.sql_name,
                    re.I,
                )
                or (is_named_person_tbl and cp.sql_name.lower() in {"ten", "ho_ten", "ho_va_ten"})
            )
            if is_cust_col:
                non_anon = [
                    str(v) for v, _ in cp.top_values
                    if v is not None and norm_vn(v) not in {"", "khach le", "vang lai", "khach vang lai", "null", "none"}
                ]
                if non_anon or cp.distinct_count >= 2:
                    has_nonempty_cust_values = True

    active_combined = " ".join(active_col_tokens)
    cust_combined = " ".join(customer_table_cols)
    readme_low = norm_vn(ws.readme_text)

    def _has_col(pattern: str, text: str = active_combined) -> bool:
        return bool(re.search(pattern, text, re.IGNORECASE))

    # Import tables & price columns
    has_import = _has_col(
        r"(?:^|[.\s_])(?:nhap_?hang|phieu_?nhap|chi_?tiet_?nhap|don_?nhap|so_?nhap|sl_?nhap|so_luong_?nhap|gia_?nhap|nha_?cung_?cap|ncc)(?:$|[.\s_])"
    ) or any(re.search(r"nhap", t, re.I) and tp.row_count > 0 for t, tp in ws.tables.items())

    import_price_ok = False
    for tname, tp in ws.tables.items():
        if tp.row_count > 0 and re.search(r"nhap|import", tname, re.I):
            for c in _active_columns(tp):
                if re.search(r"(?:^|_)(?:gia_?nhap|don_?gia(?:_?nhap)?|dg_?nhap|can_?tra(?:_?ncc)?|thanh_?tien|tong_?tien|t_?tien|tong_?gia_?tri|gia)(?:$|_)", c.sql_name, re.I):
                    import_price_ok = True
                    break

    # Inventory can live in stock snapshot tables OR be tracked via import lots + order lot consumption
    has_stock_table = _has_col(
        r"(?:^|[.\s_])(?:ton_?kho|ton_?cuoi(?:_?ky)?|ton_?thuc|the_?kho|sl_?ton|so_luong_?ton|bao_?cao_?ton|baocaoton)(?:$|[.\s_])"
    ) or any(
        tp.row_count > 0
        and re.search(
            r"^(?:nv_?xuatnhapton|dm_?solo|ct_?nhapkho|kho_?do|nhap_?vuon|nhap_?hoa|nhap_?nguyen_?lieu|xuat_?banh_?theo_?lo|ton_?cuoi_?ky)$",
            t,
            re.I,
        )
        for t, tp in ws.tables.items()
    )
    has_lot_allocation = has_import and any(
        tp.row_count > 0 and re.search(r"don_?hang_?lo|chi_?tiet_?don_?lo|ban_?theo_?lo|ct_?banhang_?lo|nv_?xuatnhapton|dm_?solo", t, re.I)
        for t, tp in ws.tables.items()
    )
    has_inventory = has_stock_table or has_lot_allocation or bool(
        re.search(r"(?:^|\s)(?:the_?kho|baocaoton|sotay_?tonkho|ton_?thuc)(?:\s|$)", readme_low)
    )

    has_lot_cost_tables = any(
        tp.row_count > 0 and re.search(r"(?:nv_?xuatnhapton|ct_?nhapkho|dm_?solo|lo_?hang|chi_?tiet_?don_?lo)", t, re.I)
        for t, tp in ws.tables.items()
    )
    has_cost = _has_col(r"(?:^|[.\s_])(?:gia_?von|gia_?von_?luc_?ban|gia_?von_?hien_?tai|tien_?von)(?:$|[.\s_])") or (
        has_lot_cost_tables and _has_col(r"(?:^|[.\s_])(?:gia_?nhap|don_?gia_?nhap|dg_?nhap|tien_?von)(?:$|[.\s_])")
    )

    # Customer group requires >=2 non-empty values on a customer/order column (prevents 'nhom_hang' & single-value 'loai_hinh_khach' FPs)
    has_cust_group = False
    for tname, tp in ws.tables.items():
        if tp.row_count <= 0 or not re.search(r"khach|customer|hoa_?don|don_?hang|ban_?hang", tname, re.I):
            continue
        is_kh_tbl = bool(re.search(r"khach|customer", tname, re.I))
        for cp in _active_columns(tp):
            pat = r"(?:^|_)(?:nhom_?kh(?:ach_?hang)?|loai_?khach|hang_?khach|loai_?hinh_?kh(?:ach)?|phan_?loai_?kh)(?:$|_)"
            if is_kh_tbl:
                pat = r"(?:^(?:nhom|hang|phan_loai)$|(?:^|_)(?:nhom_?kh(?:ach_?hang)?|loai_?khach|hang_?khach|loai_?hinh_?kh(?:ach)?|phan_?loai_?kh)(?:$|_))"
            if re.search(pat, cp.sql_name, re.I) and cp.distinct_count >= 2:
                has_cust_group = True
                break

    has_gender = _has_col(r"(?:^|[.\s])(?:gioi_?tinh|gender|sex|nam_?nu|namnu|phai)(?:$|\s)|(?:^|[.\s_])(?:gioi_?tinh|gender|sex|nam_?nu)(?:$|[.\s_])")
    has_address = _has_col(
        r"(?:^|[.\s_])(?:dia_?chi|addr|address|duong|phuong_?xa|quan_?huyen|tinh_?thanh)(?:$|[.\s_])",
        cust_combined,
    )
    has_debt = _has_col(
        r"(?:^|[.\s_])(?:cong_?no|phai_?thu|con_?no|da_?tra|da_?thu|khach_?da_?tra|khach_?tra|chua_?tra|con_?lai|phieu_?thu|so_?quy|tien_?thu|so_?tien_?thu|no_?cu|tien_?coc|tra_?lien)(?:$|[.\s_])"
    ) or any(
        tp.row_count > 0
        and re.search(r"^(?:so_?quy|thanh_?toan|phieu_?thu|cong_?no|sono|thu_?no|socamdo|sothuchi|sothutien|unggiup|saokethanhtoan)", t, re.I)
        for t, tp in ws.tables.items()
    )
    has_unit_conv = _has_col(r"(?:^|[.\s_])(?:quy_?doi|ti_?le_?quy_?doi|he_?so_?qd|he_?so|dv_?lon|don_?vi_?quy_?doi|danhsachdonvitinh)(?:$|[.\s_])")
    has_expiry = _has_col(r"(?:^|[.\s_])(?:han_?su_?dung|han_?dung|het_?han|ngay_?het_?han|hsd)(?:$|[.\s_])")
    has_channel = _has_col(r"(?:^|[.\s_])(?:kenh|kenh_?ban|channel|ban_?qua|nguon_?don|noi_?ban)(?:$|[.\s_])")
    has_payment = _has_col(
        r"(?:^|[.\s_])(?:phuong_?thuc(?:_?tt|_?thanh_?toan)?|hinh_?thuc(?:_?tt|_?thanh_?toan)?|pttt|cach_?tt)(?:$|[.\s_])"
    )
    has_return_reason = _has_col(r"(?:^|[.\s_])(?:nguyen_?nhan|ly_?do)(?:$|[.\s_])")
    has_staff = _has_col(
        r"(?:^|[.\s_])(?:nhan_?vien|nhan_?su|ma_?nv|ma_?nv_?ban|ten_?nv|ho_?ten_?nv|nguoi_?ban|nguoi_?giao_?hang|tai_?xe|tho|chuc_?vu|chuc_?danh|"
        r"thu_?ngan|employee(?:s|_?id|_?name)?|emp_?no|staff|salesperson|sales_?rep|spid|job_?title|cashier|worker)(?:$|[.\s_])"
    ) or any(
        tp.row_count > 0 and re.search(r"^(?:nhan_?vien|nhan_?su|danh_?sach_?nv|danhsachtho|dm_?nhansu|employees?|staff|people|salaries|titles|dept_?emp)$", t, re.I)
        for t, tp in ws.tables.items()
    )
    has_attendance = _has_col(
        r"(?:^|[.\s_])(?:cham_?cong|nghi_?phep|ngay_?phep|lich_?ca|diem_?danh|vao_?ra|gio_?ot|overtime|tang_?ca|attendance|absent|leave_?days)(?:$|[.\s_])"
    ) or any(
        tp.row_count > 0 and re.search(r"^(?:cham_?cong|nghi_?phep|lich_?ca|dd|diem_?danh)$", t, re.I)
        for t, tp in ws.tables.items()
    )
    has_pharmacy_rx = _has_col(
        r"(?:^|[.\s_])(?:ke_?don|ban_?theo_?don|thuoc_?ke_?don|hoat_?chat|thanh_?phan_?chinh|danhsachthuoc|banhang_?thuoc|thong_?tin_?thuoc)(?:$|[.\s_])"
    )
    has_expenses = _has_col(r"(?:^|[.\s_])(?:chi_?phi|sotay_?chiphi|ngay_?chi|khoan_?chi)(?:$|[.\s_])") or any(
        tp.row_count > 0 and re.search(r"(?:chi_?phi|so_?chi|sothuchi)", t, re.I) for t, tp in ws.tables.items()
    )
    has_price_hist = _has_col(r"(?:^|[.\s_])(?:lich_?su_?gia|bang_?gia|banggia|gia_?moi|ngay_?ap_dung)(?:$|[.\s_])")
    has_delivery = _has_col(
        r"(?:^|[.\s_])(?:so_?giao_?hang|sogiaohang|bang_?ke_?phieu_?giao_?hang|luot_?giao|dot_?giao|lan_?giao|ngay_?cho|so_?xe|bien_?so_?xe)(?:$|[.\s_])"
    ) or any(
        tp.row_count > 0 and re.search(r"^(?:nhattrinhxe|hanhtrinhvandon|van_?don)$", t, re.I)
        for t, tp in ws.tables.items()
    )

    return {
        "has_import": has_import,
        "has_import_price": import_price_ok,
        "has_inventory": has_inventory,
        "has_cost_price": has_cost,
        "has_customers": has_nonempty_cust_values,
        "has_customer_group": has_cust_group,
        "has_customer_gender": has_gender,
        "has_customer_address": has_address,
        "has_debt_or_payments": has_debt,
        "has_unit_conversion": has_unit_conv,
        "has_expiry": has_expiry,
        "has_channel": has_channel,
        "has_payment_method": has_payment,
        "has_return_reason": has_return_reason,
        "has_staff": has_staff,
        "has_attendance": has_attendance,
        "has_pharmacy_rx": has_pharmacy_rx,
        "has_expenses": has_expenses,
        "has_price_history": has_price_hist,
        "has_delivery_schedule": has_delivery,
    }


def _collect_table_date_ranges(
    conn: sqlite3.Connection, tables: Dict[str, TableProfile]
) -> Tuple[Dict[str, Tuple[str, str]], Optional[str], Optional[str]]:
    per_table: Dict[str, Tuple[str, str]] = {}
    tx_mins: List[str] = []
    tx_maxs: List[str] = []

    for tname, tp in tables.items():
        is_master = bool(_MASTER_TABLE_RE.search(tname))
        for cp in tp.columns:
            if cp.inferred_type not in ("date", "datetime"):
                continue
            if _NON_TX_DATE_RE.search(cp.sql_name):
                continue
            row = conn.execute(
                f'SELECT MIN(substr("{cp.sql_name}", 1, 10)), MAX(substr("{cp.sql_name}", 1, 10)) '
                f'FROM "{tname}" WHERE "{cp.sql_name}" IS NOT NULL AND length("{cp.sql_name}") >= 10'
            ).fetchone()
            if not row or not row[0] or not row[1]:
                continue
            mn, mx = str(row[0])[:10], str(row[1])[:10]
            if not (re.match(r"^\d{4}-\d{2}-\d{2}$", mn) and re.match(r"^\d{4}-\d{2}-\d{2}$", mx)):
                continue
            per_table[f"{tname}.{cp.sql_name}"] = (mn, mx)
            if not is_master:
                tx_mins.append(mn)
                tx_maxs.append(mx)

    if not tx_mins and per_table:
        tx_mins = [v[0] for v in per_table.values()]
        tx_maxs = [v[1] for v in per_table.values()]

    data_min = min(tx_mins) if tx_mins else None
    data_max = max(tx_maxs) if tx_maxs else None
    return per_table, data_min, data_max


_SIGNED_AMOUNT_COL_RE = re.compile(
    r"(?:^|_)(?:so_?tien|tien|st_?vnd|thanh_?tien|tong_?tien|gia_?tri|amount|thu_?chi|phat_?sinh)(?:$|_)",
    re.IGNORECASE,
)


_SIGNED_DELTA_COL_SKIP_RE = re.compile(
    r"(?:chenh_?lech|tang_?giam|loi_?nhuan|lai_?lo|ty_?le|pct)",
    re.IGNORECASE,
)


def _profile_signed_amount_columns(
    conn: sqlite3.Connection, tables: Dict[str, TableProfile]
) -> Dict[str, Dict[str, int]]:
    """Detect numeric monetary columns containing negative outflows/fees alongside or without positive inflows."""
    signed: Dict[str, Dict[str, int]] = {}
    for tname, tp in tables.items():
        if tp.row_count <= 0:
            continue
        for cp in _active_columns(tp):
            if cp.inferred_type not in ("integer", "real", "numeric"):
                continue
            cname = cp.sql_name
            if not _SIGNED_AMOUNT_COL_RE.search(cname) or _SIGNED_DELTA_COL_SKIP_RE.search(cname):
                continue
            try:
                row = conn.execute(
                    f'SELECT SUM(CASE WHEN "{cname}" < 0 THEN 1 ELSE 0 END), '
                    f'SUM(CASE WHEN "{cname}" > 0 THEN 1 ELSE 0 END) '
                    f'FROM "{tname}" WHERE typeof("{cname}") IN (\'integer\', \'real\')'
                ).fetchone()
            except sqlite3.Error:
                continue
            neg_cnt = int((row[0] if row else 0) or 0)
            pos_cnt = int((row[1] if row else 0) or 0)
            if neg_cnt > 0:
                signed[f"{tname}.{cname}"] = {"neg_count": neg_cnt, "pos_count": pos_cnt}
    return signed

