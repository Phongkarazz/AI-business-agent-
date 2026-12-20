from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def detect_analysis_entity_type(df: pd.DataFrame = None, user_query: str = "", name_col: str = None) -> str:
    """Xác định chính xác đối tượng đang phân tích trong bảng dữ liệu:
    - 'product': Sản phẩm, hàng hóa, SKU, danh mục hàng hóa (Chocolate, Bars, Bites, Category...)
    - 'team': Đội ngũ, chi nhánh, team kinh doanh (Delish, Jucies, Yummies, Branch, Chi nhánh...)
    - 'employee': Nhân sự, nhân viên, chức danh, phòng ban trong tổ chức (Salesperson, Title, Department...)
    - 'geo': Thị trường, quốc gia, vùng địa lý (New Zealand, USA, India, UK, Canada, Australia, g.Geo, Country...)
    - 'time_series': Chuỗi thời gian (Năm, Quý, Tháng, Ngày)
    - 'general': Chung / không xác định
    """
    q_low = (user_query or "").lower()
    ncol_low = str(name_col or "").lower()

    cols_str = ""
    t_col_found = None
    if df is not None and not df.empty:
        cols_str = " ".join(str(c).lower() for c in df.columns)
        t_col_found = find_time_column(df)
        if not name_col:
            for c in df.columns:
                if not pd.api.types.is_numeric_dtype(df[c]) and not _is_status_or_eval_column(df, c):
                    name_col = c
                    ncol_low = str(c).lower()
                    break
            if not name_col and t_col_found:
                name_col = t_col_found
                ncol_low = str(t_col_found).lower()

    # 1. Nhận diện Time Series
    is_time_col = (
        (t_col_found is not None and (name_col == t_col_found or not any(not pd.api.types.is_numeric_dtype(df[c]) for c in df.columns if c != t_col_found and not _is_status_or_eval_column(df, c))))
        or (any(k in ncol_low for k in ["year", "month", "date", "năm", "tháng", "quý", "quarter", "kỳ"]) and not any(k in ncol_low for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"]))
    )
    is_time_query = any(k in q_low for k in [
        "qua các năm", "theo năm", "từng năm", "over time", "per year", "yearly", "xu hướng", "trend",
        "qua các tháng", "từng tháng", "theo quý", "qua các quý", "các năm", "khoảng thời gian",
        "thời gian nào", "giai đoạn", "thời điểm", "năm nào", "tháng nào", "quý nào", "kỳ nào"
    ])
    if is_time_col or (is_time_query and not any(k in cols_str for k in ["team", "đội ngũ", "product", "sản phẩm", "employee", "nhân viên", "salesperson", "geo", "country", "quốc gia", "thị trường", "dept", "phòng", "fullname", "họ và tên"])):
        return "time_series"

    # 1b. Nhận diện Phòng thuê / Phòng trọ / Phòng khách sạn (Room — tách biệt khỏi Phòng ban HR)
    sample_vals_ent = []
    if df is not None and not df.empty and name_col and name_col in df.columns:
        sample_vals_ent = [str(v).strip().lower() for v in df[name_col].dropna().head(10)]
    is_room_col = (
        ncol_low in ("phong", "phòng", "ma_phong", "so_phong", "ten_phong")
        or (
            ("phong" in ncol_low or "phòng" in ncol_low)
            and "ban" not in ncol_low
            and (
                any(k in cols_str for k in ["dien", "điện", "nuoc", "nước", "tien_phong", "tiền phòng", "gia_thue", "giá thuê", "tien_thue", "khach_thue", "dat_coc", "source_sheet"])
                or any(re.match(r"^(?:p\.?\s*\d+|phòng\s*\d+)", v) for v in sample_vals_ent)
            )
        )
    )
    if is_room_col:
        return "room"

    # 2. Nhận diện Phòng ban (Department)
    is_dept_col = any(k in ncol_low for k in ["department", "dept_name", "dept_no", "dept", "phòng ban", "phong_ban", "bộ phận", "bo_phan"])
    known_depts = ["customer service", "development", "finance", "human resources", "marketing", "production", "quality management", "research", "sales", "tiếp thị", "nhân sự", "kỹ thuật", "tài chính", "sản xuất", "kinh doanh", "cskh"]
    is_dept_values = any(v in known_depts for v in sample_vals_ent)
    if is_dept_col or is_dept_values:
        return "department"

    # 2b. Nhận diện Khách hàng (Customer / Client / Tenant / Patient)
    is_cust_col = any(
        k in ncol_low
        for k in [
            "khach_hang", "khách hàng", "ten_khach", "tên khách", "khach_thue", "khách thuê",
            "khach", "khách", "customer", "client", "nguoi_mua", "người mua", "nguoi_thue", "người thuê",
            "benh_nhan", "bệnh nhân", "hoc_vien", "học viên", "ben_mua",
        ]
    ) or (
        ncol_low in ("ho_ten", "họ tên", "ho_va_ten", "họ và tên", "ten", "tên")
        and any(k in (q_low + " " + cols_str) for k in ["khách", "khach", "công nợ", "cong_no", "con_no", "còn nợ", "đặt thuê", "mua hàng"])
    )
    if is_cust_col:
        return "customer"

    # 2c. Nhận diện Nhà cung cấp / Đối tác (Supplier / Vendor)
    is_sup_col = any(
        k in ncol_low
        for k in ["nha_cung_cap", "nhà cung cấp", "ten_ncc", "ncc", "supplier", "vendor", "doi_tac", "đối tác"]
    )
    if is_sup_col:
        return "supplier"

    # 3. Nhận diện Chức danh (Job Title)
    is_title_col = any(k in ncol_low for k in ["title", "chức danh", "vị trí", "chức vụ", "job"])
    known_titles = ["senior engineer", "staff engineer", "engineer", "assistant engineer", "senior staff", "technique leader", "manager", "chuyên viên", "kỹ sư"]
    is_title_values = False
    if df is not None and not df.empty and name_col and name_col in df.columns:
        sample_vals = [str(v).strip().lower() for v in df[name_col].dropna().head(10)]
        if any(v in known_titles for v in sample_vals):
            is_title_values = True
    if is_title_col or is_title_values:
        return "title"

    # 4. Nhận diện Giới tính (Gender)
    is_gen_col = any(k in ncol_low for k in ["gender", "giới tính", "gioi_tinh", "sex"])
    if df is not None and not df.empty and name_col and name_col in df.columns:
        raw_vals_upper = {str(v).strip().upper() for v in df[name_col].dropna()}
        if is_gen_col or raw_vals_upper.issubset({"M", "F", "MALE", "FEMALE", "NAM", "NỮ", "NU"}):
            return "gender"

    # 5. Nhận diện Thị trường / Quốc gia / Khu vực / Thành phố (Geo / Country / City / Region / Market)
    is_geo_col = any(k in ncol_low for k in [
        "geo", "country", "quốc gia", "thị trường", "market", "nation",
        "city", "thành phố", "tỉnh", "state", "province", "region", "khu vực", "vùng",
        "location", "địa điểm", "airport", "sân bay", "zone", "territory", "shipcountry", "shipcity"
    ])
    is_geo_query = any(k in q_low for k in ["thị trường", "quốc gia", "các nước", "từng nước", "country", "market", "geo", "thành phố", "khu vực", "city", "region"])

    known_geos = ["usa", "united states", "india", "uk", "united kingdom", "canada", "australia", "new zealand", "ấn độ", "mỹ", "úc"]
    is_geo_values = False
    if df is not None and not df.empty and name_col and name_col in df.columns:
        sample_vals = [str(v).strip().lower() for v in df[name_col].dropna().head(10)]
        if any(v in known_geos for v in sample_vals):
            is_geo_values = True

    if is_geo_col or is_geo_values or (is_geo_query and not any(k in ncol_low for k in ["team", "đội ngũ", "product", "sản phẩm", "sku", "salesperson", "nhân viên", "salesrep"])):
        return "geo"

    # 6. Nhận diện Đội ngũ / Chi nhánh / Kênh / Team kinh doanh (Team / Branch / Channel / Store)
    is_team_col = any(k in ncol_low for k in ["team", "đội ngũ", "đội", "chinhanh", "chi nhánh", "branch", "store", "cửa hàng", "channel", "kênh", "kenh"])
    is_team_query = any(k in q_low for k in ["team", "đội ngũ", "các đội", "từng đội", "chi nhánh", "branch", "giữa các team", "từng team", "các team", "kênh bán", "từng kênh"])

    is_team_values = False
    if df is not None and not df.empty and name_col and name_col in df.columns:
        sample_vals = [str(v).strip().lower() for v in df[name_col].dropna().head(10)]
        if any(v in ["delish", "jucies", "yummies"] for v in sample_vals):
            is_team_values = True

    if is_team_col or is_team_values or (is_team_query and not any(k in ncol_low for k in ["product", "sản phẩm", "sku", "geo", "country", "quốc gia", "salesperson", "nhân viên", "nhân sự", "salesrep"])):
        return "team"

    # 7. Nhận diện Sản phẩm / Danh mục / Hàng hóa / Dịch vụ / Khóa học (Product / Category / SKU / Service)
    is_prod_col = any(k in ncol_low for k in [
        "product", "sản phẩm", "san_pham", "category", "danh mục", "danh_muc", "sku", "item", "hàng hóa", "hang_hoa",
        "pid", "mặt hàng", "mat_hang", "loai_hang", "loại hàng", "ten_sp",
        "thuoc", "thuốc", "ten_mon", "nhom_mon", "loai_mon", "món", "vat_lieu", "vật liệu", "ten_vl",
        "brand", "thương hiệu", "size", "kích cỡ", "package", "course", "khóa học", "service", "dịch vụ", "seatclass", "hạng ghế"
    ])
    is_prod_query = any(k in q_low for k in [
        "sản phẩm", "mặt hàng", "hàng hóa", "chocolate", "kẹo", "sku", "hộp", "thùng", "combo", "bao bì",
        "sản phẩm bán chạy", "danh mục", "thuốc", "loại thuốc", "món", "nhóm món", "đồ uống", "vật liệu"
    ])
    is_prod_metric = any(k in cols_str for k in ["cost_per_box", "profit_per_box", "profitperbox", "unitmargin", "listprice", "standardcost"])
    if is_prod_col or is_prod_metric or (is_prod_query and not any(k in ncol_low for k in ["customer", "company", "supplier", "salesperson", "salesrep", "nhân viên", "khách hàng", "khach_hang", "nhà cung cấp", "nha_cung_cap", "ncc"])):
        return "product"

    # 8. Nhận diện Nhân sự / Chuyên viên bán hàng cá nhân (Salesperson / Individual Employees)
    # Lưu ý: Tuyệt đối KHÔNG khớp từ khóa chung 'name'/'tên' nếu thuộc về CustomerName, CompanyName, SupplierName, AirlineName...
    non_emp_entity_keywords = [
        "customer", "company", "client", "supplier", "vendor", "shipper", "carrier", "shipvia",
        "airline", "airport", "flight", "ticket", "payment", "status", "type", "account", "project",
        "khách hàng", "khach_hang", "doanh nghiệp", "công ty", "nhà cung cấp", "nha_cung_cap", "ncc",
        "đối tác", "hãng bay", "thanh toán", "trạng thái", "loại"
    ]
    is_non_emp_col = any(k in ncol_low for k in non_emp_entity_keywords)
    is_emp_col = (not is_non_emp_col) and (
        any(k in ncol_low for k in [
            "fullname", "full_name", "họ và tên", "employeename", "emp_name", "salesperson", "sales_person",
            "sales person", "salesrep", "sales_rep", "nhân viên", "nhan_vien", "ten_nv", "nhân sự", "nhan_su", "người bán", "emp_no",
            "first_name", "last_name", "spid", "managername", "tên quản lý", "tên nhân viên", "doctor", "bác sĩ", "giảng viên",
            "tho_chinh", "thợ chính", "tho_phu", "hen_tho", "ten_goi", "thu_ngan", "ky_thuat_vien", "tai_xe",
        ])
        or bool(re.search(r"(?:^|_)(?:tho|thợ)(?:$|_)", ncol_low))
        or (ncol_low in ("name", "tên", "rep") and not any(k in cols_str for k in non_emp_entity_keywords))
    )

    known_salespeople = [
        "andria kimpton", "barr faughny", "benny karolovsky", "beverie moffet", "brien boise",
        "camilla castle", "ches bonnell", "curtice advani", "dennison crosswaite", "dotty strutley",
        "dyna doucette", "ebonee roxburgh", "gigi bohling", "gray seamon", "gunar cockshoot",
        "husein augar", "jan morforth", "janene hairsine", "jehu rudeforth", "kaine padly",
        "karlen mccaffrey", "kelci walkden", "madelene upcott", "mallorie waber", "marney o'breen",
        "niall selesnick", "oby sorrel", "orton livick", "rafaelita blaksland", "roddy speechley",
        "van tuxwell", "wilone o'kielt", "zach polon"
    ]
    is_emp_values = False
    if df is not None and not df.empty and name_col and name_col in df.columns:
        sample_vals = [str(v).strip().lower() for v in df[name_col].dropna().head(10)]
        if any(v in known_salespeople for v in sample_vals):
            is_emp_values = True

    is_emp_query = any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "salesrep", "người bán", "ai là", "top 5 nhân sự", "top nhân sự", "top nhân viên", "thợ chính", "thợ phụ", "kỹ thuật viên"])

    if is_emp_col or is_emp_values or (is_emp_query and not is_non_emp_col and not any(k in ncol_low for k in ["product", "sản phẩm", "sku", "geo", "country", "quốc gia", "team", "đội ngũ", "dept", "department", "phòng", "khach", "khách"])):
        return "employee"

    # Fallback cho CSDL thương mại: nếu có Boxes / Product và không phải cột Khách hàng / Nhà cung cấp
    if not is_non_emp_col and any(k in cols_str for k in ["box", "hộp", "thùng", "product"]):
        return "product"

    return "general"

