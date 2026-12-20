from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def _resolve_dimension_entity_info(
    df: Optional[pd.DataFrame],
    title: str,
    user_query: str,
    label_col: Optional[str],
    is_en: bool = False,
) -> tuple[str, str, str, str]:
    """Classify the chart's dimension into a precise semantic kind and return
    (entity_kind, unit_plural_vi, unit_singular_vi, unit_plural_en)."""
    t_low = f"{title or ''} {user_query or ''}".lower()
    l_low = str(label_col or "").lower()
    combined = f"{t_low} {l_low}"

    sample_vals: list[str] = []
    if df is not None and not df.empty and label_col and label_col in df.columns:
        sample_vals = [str(v).strip().lower() for v in df[label_col].dropna().head(12)]
    vals_blob = " ".join(sample_vals)

    # 1. Time Series
    if (label_col and df is not None and label_col in df.columns and _is_time_column(label_col, df[label_col])) or any(
        k in l_low for k in ["ngày", "tháng", "năm", "quý", "date", "month", "year", "quarter", "timeperiod", "weekday"]
    ):
        if "ngày" in combined or "daily" in combined or "date" in l_low:
            return "time_series", "ngày", "ngày", "days"
        if "tháng" in combined or "month" in combined:
            return "time_series", "tháng", "tháng", "months"
        if "năm" in combined or "year" in combined:
            return "time_series", "năm", "năm", "years"
        return "time_series", "mốc thời gian", "kỳ", "time periods"

    # 2. Sales / Distribution Channel (Kênh bán: Tại quầy, Zalo, Online, Mang về...)
    channel_val_markers = {"tại quầy", "tai quay", "zalo", "online", "website", "shopee", "grab", "tiktok", "mang về", "tại quán", "giao hàng", "app"}
    if (
        any(k in combined for k in ["kênh bán", "kenh_ban", "kenh ban", "kênh phân phối", "sales channel", "channel", "hình thức bán"])
        or any(v in channel_val_markers for v in sample_vals)
    ):
        return "channel", "kênh bán", "kênh", "sales channels"

    # 3. Payment Method (Phương thức thanh toán: Tiền mặt, Chuyển khoản, Momo...)
    payment_val_markers = {"tiền mặt", "tien mat", "chuyển khoản", "chuyen khoan", "momo", "thẻ", "ví điện tử", "qr", "vnpay", "zalopay"}
    if (
        any(k in combined for k in ["thanh toán", "thanh_toan", "payment", "hình thức trả"])
        or any(v in payment_val_markers for v in sample_vals)
    ):
        return "payment", "phương thức thanh toán", "phương thức", "payment methods"

    # 4. Order / Transaction Status (Trạng thái: Hoàn tất, Đã hủy, Đang giao...)
    status_val_markers = {"hoàn tất", "đã hủy", "trả lại", "chờ xử lý", "đang giao", "đã thanh toán", "chưa thanh toán", "còn nợ"}
    if (
        any(k in combined for k in ["trạng thái", "trang_thai", "tình trạng", "order status"])
        or (sample_vals and sum(1 for v in sample_vals if v in status_val_markers) >= max(1, len(sample_vals) // 2))
    ):
        return "status", "nhóm trạng thái", "trạng thái", "status groups"

    # 5. Customer / Client / Account
    if any(k in combined for k in ["khách hàng", "khach_hang", "ten_khach_hang", "customer", "client", "account", "đại lý", "người mua"]):
        return "customer", "khách hàng", "khách hàng", "customers"

    # 6. Supplier / Vendor
    if any(k in combined for k in ["nhà cung cấp", "nha_cung_cap", "nhà cung ứng", "supplier", "vendor", "ncc"]):
        return "supplier", "nhà cung cấp", "nhà cung cấp", "suppliers"

    # 7. Department (Phòng ban)
    if any(k in combined for k in ["phòng ban", "phong_ban", "department", "dept", "bộ phận"]):
        return "department", "phòng ban", "phòng ban", "departments"

    # 8. Job Title (Chức danh)
    if any(k in combined for k in ["chức danh", "chuc_danh", "job title", "vị trí", "chức vụ"]) or l_low == "title":
        return "title", "chức danh", "chức danh", "job titles"

    # 9. Gender (Giới tính)
    if any(k in combined for k in ["giới tính", "gioi_tinh", "gender", "nam/nữ"]):
        return "gender", "nhóm giới tính", "nhóm", "gender groups"

    # 10. Geography / Market
    if any(k in combined for k in ["thị trường", "quốc gia", "khu vực", "thành phố", "tỉnh", "country", "geo", "market", "region", "city"]):
        return "geo", "thị trường", "thị trường", "markets"

    # 11. Sales Team / Branch
    if any(k in combined for k in ["đội ngũ", "team", "chi nhánh", "branch", "cửa hàng", "store"]):
        return "team", "đội kinh doanh", "đội", "sales teams"

    # 12. Employee / Salesperson / Manager
    if any(k in combined for k in ["nhân viên", "nhân sự", "salesperson", "sales rep", "representative", "employee", "quản lý", "manager", "người bán"]):
        return "employee", "nhân sự", "nhân sự", "employees"

    # 13. Product / Medicine / Menu Item / Material / SKU
    if any(k in combined for k in ["tên thuốc", "ten_thuoc", "loại thuốc", "thuốc"]):
        return "product", "loại thuốc", "loại thuốc", "medicines"
    if any(k in combined for k in ["tên món", "ten_mon", "nhóm món", "nhom_mon", "đồ uống", "món"]):
        return "product", "món", "món", "menu items"
    if any(k in combined for k in ["vật liệu", "ten_vl", "tên vật liệu"]):
        return "product", "mặt hàng vật liệu", "mặt hàng", "materials"
    if any(k in combined for k in ["sản phẩm", "san_pham", "product", "sku", "mặt hàng", "hàng hóa", "chocolate"]):
        return "product", "sản phẩm", "sản phẩm", "products"

    # 14. Fallback using clean label_col if meaningful
    if label_col and l_low not in ("category", "status", "type", "group", "name"):
        clean_lbl = str(label_col).replace("_", " ").strip().lower()
        return "general", clean_lbl, clean_lbl, f"{clean_lbl} groups"

    return "general", "nhóm phân loại", "nhóm", "segments"


def _is_time_column(col_name: str, series: Optional[pd.Series] = None) -> bool:
    """Check if a column is a temporal dimension (Quarter, Month, Year, Date)."""
    if is_id_like(col_name):
        return False
    name_lower = str(col_name).lower()
    
    duration_keywords = [
        "service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm",
        "kinh_nghiem", "duration", "tuoi", "age", "years_as", "yearsas", "số năm",
        "thời gian", "số tháng", "các tháng", "đạt đỉnh", "chạm đáy", "mở bán",
        "cao nhất", "thấp nhất", "tb tháng", "trung bình"
    ]
    if any(k in name_lower for k in duration_keywords):
        return False
        
    time_keywords = ["year", "time", "date", "period", "tháng", "năm", "quý", "quarter", "month", "qtr", "day", "ngày", "kỳ"]
    if any(k in name_lower for k in time_keywords):
        return True
    if series is not None and not series.empty:
        sample_vals = series.dropna().astype(str).head(10).tolist()
        pattern = re.compile(r"^(\d{4}-?Q[1-4]|Q[1-4]-?\d{4}|Q[1-4]|\d{4}-\d{2}|\d{4}/\d{2}|\d{4}|\d{2}/\d{4}|\d{2}-\d{4})$", re.IGNORECASE)
        match_count = sum(1 for v in sample_vals if pattern.match(v.strip()))
        if match_count >= max(1, len(sample_vals) * 0.5):
            return True
    return False


def _extract_query_context(query_str: str, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
    """Extract market, entities, time scope, and domain topic from user query and DataFrame."""
    q = query_str.strip()
    q_lower = q.lower()
    df_cols_str = " ".join(str(c).lower() for c in df.columns) if df is not None and not df.empty else ""
    combined_ctx = f"{q_lower} {df_cols_str}"
    
    # 1. Market / Country
    market = None
    market_matches = [
        ("Ấn Độ (India)", ["ấn độ", "india"]),
        ("Mỹ (USA)", ["mỹ", "usa", "united states", "hoa kỳ"]),
        ("Vương quốc Anh (UK)", ["anh", "uk", "united kingdom"]),
        ("Philippines", ["philippines", "philipin"]),
        ("New Zealand", ["new zealand", "nz"]),
        ("Canada", ["canada"]),
        ("Australia", ["australia", "úc"]),
        ("Việt Nam", ["việt nam", "vietnam", "vn"]),
    ]
    for standard_name, keywords in market_matches:
        if any(k in q_lower for k in keywords):
            market = standard_name
            break
            
    # 2. Time Scope
    time_scope = None
    if re.search(r"từng quý|các quý|quý\s*[1-4]|quarter|q[1-4]", q_lower):
        time_scope = "theo từng quý"
    elif re.search(r"từng tháng|các tháng|hàng tháng|month|mỗi tháng", q_lower):
        time_scope = "theo từng tháng"
    elif re.search(r"từng năm|các năm|hàng năm|year", q_lower):
        time_scope = "theo từng năm"

    year_match = re.search(r"\b(19\d{2}|20\d{2})\b", q)
    year_val = year_match.group(1) if year_match else None

    # 3. Domain Topic (Commercial Sales MUST take precedence when sales/revenue/boxes/products exist!)
    has_commercial_signals = any(
        k in combined_ctx
        for k in [
            "doanh số", "doanh thu", "bán hàng", "sales", "revenue", "amount",
            "boxes", "số hộp", "lượng hộp", "sản phẩm", "product", "chocolate",
            "cải thiện", "biên độ thay đổi", "tháng cao nhất", "tăng liên tục",
            "tăng liên tiếp", "salesperson", "khách hàng", "customer", "đơn hàng"
        ]
    )

    if has_commercial_signals:
        if any(k in combined_ctx for k in ["salesperson", "sales person", "nhân viên", "sales rep", "rep", "người bán", "đại diện kinh doanh", "team", "đội"]):
            topic = "sales_rep"
        elif any(k in combined_ctx for k in ["lợi nhuận", "biên lợi nhuận", "margin", "profit", "chi phí", "cost", "giá vốn", "cogs", "p&l", "pnl"]):
            topic = "finance"
        elif any(k in combined_ctx for k in ["sản phẩm", "product", "chocolate", "danh mục", "category", "bars", "bites", "mặt hàng", "sku"]):
            topic = "product"
        else:
            topic = "sales_trend"
    elif any(k in q_lower for k in ["manager", "quản lý", "thâm niên", "nhiệm kỳ", "lâu nhất", "lãnh đạo", "trưởng phòng", "leader", "giám đốc", "bổ nhiệm", "giữ chức vụ", "công tác lâu nhất", "thời gian quản lý", "yearsasmanager", "phụ trách lâu nhất"]):
        topic = "hr_leadership"
    elif any(k in q_lower for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "promotion", "promoted", "bổ nhiệm", "luân chuyển", "tiến cử"]):
        topic = "hr_promotion"
    elif any(k in q_lower for k in ["lương", "salary", "thu nhập", "payroll", "quỹ lương", "tăng lương", "nén lương", "ép lương", "compensation", "đãi ngộ", "mức lương"]):
        topic = "hr_salary"
    elif any(k in q_lower for k in ["nhân viên", "nhân sự", "headcount", "quy mô", "phòng ban", "department", "giới tính", "gender", "nam", "nữ", "tuổi", "age", "nghỉ việc", "turnover", "sa thải", "tuyển dụng"]):
        topic = "hr_workforce"
    elif any(k in q_lower for k in ["lợi nhuận", "biên lợi nhuận", "margin", "profit", "chi phí", "cost", "giá vốn", "cogs", "lãi", "lỗ", "p&l", "pnl"]):
        topic = "finance"
    elif any(k in q_lower for k in ["ticket", "khiếu nại", "hỗ trợ", "support", "khách hàng", "customer", "csat", "sla"]):
        topic = "customer_service"
    else:
        topic = "general"

    return {
        "market": market,
        "time_scope": time_scope,
        "year": year_val,
        "topic": topic,
        "raw_query": q
    }

