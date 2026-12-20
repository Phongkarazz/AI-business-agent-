from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def format_entity_label(val, col_name: str = "", lang: str = "vi") -> str:
    """Định dạng nhãn thực thể hoặc thời gian không bị đuôi số thập phân .0, microsecond timestamps .000000 và chuyển tháng/quý/năm sang nhãn thân thiện:
    - Tháng 1..12: 'Tháng 1', 'Tháng 2',..., 'Tháng 12' (hoặc 'Month 1' nếu tiếng Anh)
    - Quý 1..4: 'Quý 1',..., 'Quý 4' (hoặc 'Q1'..'Q4')
    - Năm YYYY: '2021'
    - Ngày YYYY-MM-DD: 'DD/MM/YYYY'
    """
    if val is None or (hasattr(pd, "isna") and pd.isna(val) is True):
        return "N/A"
    s = str(val).strip()
    s = re.sub(r"\s+00:00:00(?:\.0+)?$", "", s)
    s = re.sub(r"\.000000$", "", s)
    s = re.sub(r"\.0+$", "", s)
    if re.match(r"^-?\d+\.0+$", s):
        s = s.split(".")[0]
    c_low = str(col_name).lower() if col_name else ""
    try:
        f_val = float(val)
        if f_val.is_integer():
            i_val = int(f_val)
            is_m_col = any(k in c_low for k in ["month", "tháng", "thang"])
            is_q_col = any(k in c_low for k in ["quarter", "quý", "quy"])
            is_y_col = any(k in c_low for k in ["year", "năm", "nam", "hireyear"])
            if is_m_col and 1 <= i_val <= 12:
                return f"Tháng {i_val}" if lang != "en" else f"Month {i_val}"
            elif is_q_col and 1 <= i_val <= 4:
                return f"Quý {i_val}" if lang != "en" else f"Q{i_val}"
            elif is_y_col and 1900 <= i_val <= 2100:
                return str(i_val)
            elif 1 <= i_val <= 12 and any(k in c_low for k in ["tháng", "month"]):
                return f"Tháng {i_val}" if lang != "en" else f"Month {i_val}"
            return str(i_val)
    except Exception:
        pass
    m_ym = re.match(r"^(\d{4})-(\d{1,2})$", s)
    if m_ym:
        return f"Tháng {int(m_ym.group(2))}/{m_ym.group(1)}" if lang != "en" else f"Month {int(m_ym.group(2))}/{m_ym.group(1)}"
    m_ymd = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", s)
    if m_ymd:
        return f"{int(m_ymd.group(3)):02d}/{int(m_ymd.group(2)):02d}/{m_ymd.group(1)}"
    return s


_VND_CURRENCY_COL_MARKERS = (
    "doanh_thu", "doanhthu", "doanh thu", "doanh_so", "doanhso", "doanh số",
    "thanh_tien", "thanhtien", "thành tiền", "tong_tien", "tongtien", "tổng tiền",
    "tien_nhap", "tiennhap", "gia_nhap", "gianhap", "giá nhập",
    "gia_ban", "giaban", "giá bán", "gia_von", "giavon", "giá vốn",
    "don_gia", "dongia", "đơn giá",
    "cong_no", "congno", "công nợ", "con_no", "còn nợ", "tong_no", "tổng nợ", "du_no", "dư nợ", "tien_no", "tiền nợ",
    "da_thanh_toan", "con_thieu", "chua_tra", "da_tra", "da_thu", "đã thu",
    "tien_phong", "tiền phòng", "tien_thue", "tiền thuê", "gia_thue", "giá thuê", "tien_coc", "tiền cọc", "tien_cam", "tien_den", "đền",
    "chi_phi", "chiphi", "chi phí",
    "loi_nhuan", "loinhuan", "lợi nhuận",
    "so_tien", "sotien", "tien_hang", "tiền",
)


_VN_UNIQUE_CHARS_RE = re.compile(r"[\u1ea0-\u1ef9ăĂđĐơƠưƯ]")


_VN_SCHEMA_COL_MARKERS = (
    "ten_thuoc", "loai_thuoc", "nhom_thuoc", "hoat_chat", "don_vi_tinh",
    "ten_mon", "nhom_mon", "loai_mon", "danh_muc", "danhmuc",
    "ten_vl", "vat_lieu", "ten_hang", "ten_sp", "san_pham", "hang_hoa", "mat_hang",
    "kenh_ban", "kenh_mua", "phuong_thuc", "trang_thai",
    "nha_cung_cap", "khach_hang", "ten_kh", "ten_ncc", "nhan_vien",
    "chi_nhanh", "cua_hang", "kho_hang",
    "hoa_don", "phieu_nhap", "phieu_xuat", "don_hang", "donhang",
    "ma_hd", "ma_don", "ma_phieu", "ma_sp", "ma_thuoc", "ma_kh", "ma_ncc",
    "ngay_gd", "ngay_ban", "ngay_nhap", "ngay_tao", "ngay_lap",
    "so_luong", "don_gia", "thanh_tien", "doanh_thu", "doanh_so",
    "tong_tien", "tien_nhap", "gia_nhap", "gia_ban", "gia_von",
    "cong_no", "con_no", "tong_no", "du_no", "tien_no", "da_thu", "tien_phong", "tien_thue", "gia_thue",
    "chi_phi", "loi_nhuan", "khach_hang_ten",
)


_ENGLISH_USD_SCHEMA_COLS = frozenset({
    "geo", "salesperson", "sales_person", "boxes", "boxessold", "boxes_sold",
    "profitperbox", "costperbox", "shipcountry", "ship_country", "shipcity",
    "unitprice", "unit_price", "emp_no", "dept_no", "dept_name", "first_name",
    "last_name", "hire_date", "from_date", "to_date", "salary", "salaries",
    "totalsalarybudget", "categoryname", "companyname", "contactname",
    "productname", "orderdate", "freight",
})


_VN_SQL_TABLE_RE = re.compile(
    r"\b(?:hoa_don_ban|hoa_don|nhap_hang|phieu_nhap|phieu_xuat|donhang|don_hang|"
    r"danhmucmon|danh_muc_mon|chi_tiet_hoa_don|vat_lieu|nha_thuoc|khach_hang|nha_cung_cap|sothu|lich_thue|ds_phong|dien_nuoc)\b",
    re.IGNORECASE,
)


_GENERIC_MONEY_COL_MARKERS = (
    "revenue", "sales", "amount", "cost", "profit", "price", "spend", "budget",
    "payroll", "salary", "payment", "aov", "ordervalue", "doanh", "tiền",
    "chi_phi", "chi phí", "loi_nhuan", "lợi nhuận", "cong_no", "công nợ",
    "con_no", "còn nợ", "tong_no", "du_no", "tien_no", "tien_phong", "tien_thue", "gia_thue", "da_thu", "đã thu",
    "thanh_tien", "thành tiền", "lương",
)


_NON_MONEY_COL_MARKERS = (
    "margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "ty_le", "ti_le", "tỷ trọng",
    "ty_trong", "share", "ratio", "so_luong", "soluong", "số lượng", "count",
    "headcount", "boxes", "so_don", "số đơn", "years", "tenure", "thâm niên",
    "tham_nien", "dien_moi", "dien_cu", "điện mới", "điện cũ", "so_dien", "số điện",
    "nuoc_moi", "nuoc_cu", "nước mới", "nước cũ", "so_nuoc", "số nước", "chi_so", "chỉ số",
)


def _is_vnd_money_col(col_name: str = "") -> bool:
    """Return True if column represents a Vietnamese VND currency metric rather than a USD, count, or percentage metric."""
    c_low = str(col_name or "").lower()
    if "$" in c_low or any(k in c_low for k in _NON_MONEY_COL_MARKERS) or any(
        k in c_low
        for k in (
            "salary", "amount", "sales", "revenue", "cost", "budget", "payroll", "perbox", "per_box",
            "margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "ty_le", "ti_le", "tỷ trọng", "ty_trong", "share", "ratio",
            "so_luong", "soluong", "số lượng", "count", "headcount",
        )
    ):
        return False
    return any(k in c_low for k in _VND_CURRENCY_COL_MARKERS) or bool(re.search(r"(?:^|_)tien(?:$|_)", c_low))


def is_vnd_context_dataframe(df: Optional[pd.DataFrame], col_name: str = "", sql: str = "") -> bool:
    """Return True when a monetary column sits inside a Vietnamese VND DataFrame or SQL context."""
    c_low = str(col_name or "").strip().lower()
    if c_low:
        if "$" in c_low or any(k in c_low for k in _NON_MONEY_COL_MARKERS):
            return False
        if _is_vnd_money_col(c_low):
            return True
        if not any(k in c_low for k in _GENERIC_MONEY_COL_MARKERS) and not re.search(r"(?:^|_)tien(?:$|_)", c_low):
            return False

    if df is not None and not df.empty:
        cols_low = [str(c).strip().lower() for c in df.columns]
        if any(cl in _ENGLISH_USD_SCHEMA_COLS for cl in cols_low):
            return False
        if any(
            any(m in cl for m in _VN_SCHEMA_COL_MARKERS) or bool(_VN_UNIQUE_CHARS_RE.search(str(col)))
            for col, cl in zip(df.columns, cols_low)
        ):
            return True
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                continue
            sample_vals = df[col].dropna().astype(str).head(30)
            if any(_VN_UNIQUE_CHARS_RE.search(val) for val in sample_vals):
                return True

    if sql and _VN_SQL_TABLE_RE.search(str(sql)):
        return True
    return False


def _format_insight_currency_impl(
    val,
    col_name: str = "",
    is_count_metric: bool = False,
    df: Optional[pd.DataFrame] = None,
    force_vnd: bool = False,
) -> str:
    """Format Insight/Action Plan currency values using ' đ' for Vietnamese VND context and '$' for USD columns."""
    if val is None or pd.isna(val):
        return "N/A"
    try:
        v = float(val)
    except Exception:
        return str(val)
    if is_count_metric:
        return f"{int(round(v)):,}"
    use_vnd = bool(force_vnd) or _is_vnd_money_col(col_name) or (
        df is not None and is_vnd_context_dataframe(df, col_name)
    )
    if use_vnd:
        if abs(v) >= 100 or v.is_integer():
            return f"{int(round(v)):,} đ" if abs(v - round(v)) < 1e-4 else f"{v:,.0f} đ"
        return f"{v:,.2f} đ"
    return format_metric_value(v, col_name)


_format_insight_currency = _format_insight_currency_impl


def format_metric_value(val, col_name: str = "") -> str:
    """Định dạng số liệu hiển thị trong Insight theo ngữ cảnh nghiệp vụ:
    - Boxes / Headcount / Count / Số lượng: Số nguyên có dấu phẩy phân cách hàng nghìn (117,165), tuyệt đối không để .00 hay .40.
    - Currency (Sales, Amount, Revenue, Profit, Cost, Salary, Lương): $165,736 hoặc $165,736.50 nếu có số lẻ.
    - Percent / Margin / Tỷ lệ: 40.8% hoặc 40.85%.
    """
    if val is None or pd.isna(val):
        return "N/A"
    try:
        f_val = float(val)
    except Exception:
        return str(val)

    c_low = str(col_name).lower() if col_name else ""
    is_pct = any(k in c_low for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "share", "ratio"])
    if is_pct:
        return f"{f_val:.2f}%" if not f_val.is_integer() else f"{f_val:.1f}%"

    is_perbox_curr = any(k in c_low for k in ["profitperbox", "profit_per_box", "cost_per_box", "costperbox", "revenueperbox", "revenue_per_box", "priceperbox", "price_per_box", "perbox", "per_box"])
    if is_perbox_curr:
        return f"${f_val:.2f}" if not f_val.is_integer() else f"${f_val:,.0f}"

    is_count = any(k in c_low for k in ["totalboxes", "boxes", "box", "hộp", "thùng", "headcount", "nhân sự", "nhân viên", "slngnhnvin", "count", "số lượng", "employee", "customer", "đối tượng"]) and not is_perbox_curr
    if is_count:
        return f"{round(f_val):,.0f}"

    if _is_vnd_money_col(c_low):
        if abs(f_val) >= 100 or f_val.is_integer():
            return f"{round(f_val):,.0f} đ"
        return f"{f_val:,.2f} đ"

    is_curr = any(
        k in c_low
        for k in [
            "salary", "lương", "cost", "revenue", "sales", "amount", "profit", "budget",
            "thu_nhập", "price", "giá", "đơn giá", "tiền", "spread", "delta", "dongia", "giaban",
            "doanh_thu", "doanhthu", "doanh thu", "doanh_so", "doanhso", "doanh số",
            "thanh_tien", "thanhtien", "tong_tien", "tongtien", "lợi nhuận", "loinhuan", "chi_phi", "chiphi"
        ]
    )
    if is_curr:
        if abs(f_val) >= 1000 or f_val.is_integer():
            return f"${round(f_val):,.0f}"
        return f"${f_val:,.2f}"

    if f_val.is_integer():
        return f"{int(f_val):,}"
    return f"{f_val:,.2f}"


def escape_markdown_currency_symbols(text: str) -> str:
    r"""Loại bỏ các ký tự gạch chéo ngược thừa (\$, \_, \*) trước ký hiệu tiền tệ và dấu câu
    để không bao giờ hiển thị ký tự '\' thừa trên giao diện UI (kể cả trong thẻ HTML <details>/<div> lẫn Markdown).
    """
    if not text:
        return ""
    s = str(text)
    s = s.replace(r"\$", "$").replace(r"\_", "_").replace(r"\*", "*")
    return s


def detect_tradeoff_insight(df: pd.DataFrame, name_col: str = None, val_col: str = None, is_en: bool = False) -> str | None:
    """Phát hiện Nghịch lý Đánh đổi (Trade-off Matrix) giữa chỉ số tỷ lệ (%) và chỉ số tiền mặt tuyệt đối ($)."""
    if df is None or df.empty:
        return None
    try:
        if not name_col:
            cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
            name_col = cat_cols[0] if cat_cols else df.columns[0]

        pct_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"]) and pd.api.types.is_numeric_dtype(df[c])), None)
        cash_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["profitperbox", "profit_per_box", "profit", "lợi nhuận", "lãi", "amount", "revenue", "cost_per_box"]) 
                         and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"]) 
                         and pd.api.types.is_numeric_dtype(df[c])), None)

        if not pct_col or not cash_col:
            return None

        clean_pct = pd.to_numeric(df[pct_col], errors="coerce").dropna()
        clean_cash = pd.to_numeric(df[cash_col], errors="coerce").dropna()
        if clean_pct.empty or clean_cash.empty:
            return None

        top_pct_idx = clean_pct.idxmax()
        top_cash_idx = clean_cash.idxmax()

        top_pct_name = format_entity_label(df.loc[top_pct_idx, name_col])
        top_cash_name = format_entity_label(df.loc[top_cash_idx, name_col])

        top_pct_val = float(df.loc[top_pct_idx, pct_col])
        top_pct_cash = float(df.loc[top_pct_idx, cash_col])

        top_cash_val = float(df.loc[top_cash_idx, cash_col])
        top_cash_pct = float(df.loc[top_cash_idx, pct_col])

        if top_pct_name != top_cash_name:
            pct_cash_fmt = format_metric_value(top_pct_cash, cash_col)
            if not pct_cash_fmt.startswith("$") and not pct_cash_fmt.endswith("%"):
                pct_cash_fmt = f"${pct_cash_fmt}"
            cash_val_fmt = format_metric_value(top_cash_val, cash_col)
            if not cash_val_fmt.startswith("$") and not cash_val_fmt.endswith("%"):
                cash_val_fmt = f"${cash_val_fmt}"

            if is_en:
                return (
                    f"• **Trade-off Matrix (Margin % vs. Net Cash $)**: **{top_pct_name}** commands the highest margin ({top_pct_val:.2f}%) but yields the lowest net unit profit ({pct_cash_fmt}/box). "
                    f"Conversely, **{top_cash_name}** operates at a lower margin ({top_cash_pct:.2f}% but reaches {cash_val_fmt}/box)."
                )
            else:
                return (
                    f"• **Nghịch lý Đánh đổi (Trade-off Matrix)**: **{top_pct_name}** dẫn đầu về tỷ suất lợi nhuận ({top_pct_val:.2f}%) nhưng thu về mức tiền lời ròng mỗi hộp thấp nhất ({pct_cash_fmt}/hộp). "
                    f"Trái lại, **{top_cash_name}** có tỷ suất thấp hơn ({top_cash_pct:.2f}% nhưng đạt tới {cash_val_fmt}/hộp)."
                )
    except Exception:
        pass
    return None

