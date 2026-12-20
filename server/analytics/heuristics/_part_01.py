from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

try:
    import pandas as pd
except ImportError:
    pd = None


VI_CHAR_REGEX = re.compile(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]', re.IGNORECASE)


EN_MARKERS = {
    "what", "which", "how", "many", "much", "best", "selling", "revenue", "sales",
    "product", "products", "rep", "reps", "salesperson", "salespersons", "employee",
    "employees", "by", "per", "in", "of", "and", "the", "for", "year", "years",
    "month", "months", "trend", "trends", "change", "over", "time", "highest",
    "lowest", "average", "total", "count", "country", "countries", "region", "regions",
    "show", "list", "give", "me", "find", "get", "who", "where", "when"
}


VI_MARKERS = {
    "la", "gi", "nao", "bao", "nhieu", "nhan", "vien", "san", "pham", "doanh",
    "thu", "ban", "hang", "thang", "nam", "quy", "khu", "vuc", "quoc", "gia",
    "tong", "nhat", "hop", "moi", "theo", "cac", "nhung", "co", "hay", "khong",
    "cho", "toi", "xem", "liet", "ke"
}


def has_keyword(text: str, keywords: list[str]) -> bool:
    """Kiểm tra chuỗi text có chứa bất kỳ từ khóa nào trong keywords hay không (case-insensitive)."""
    t = str(text).lower()
    for k in keywords:
        if str(k).lower() in t:
            return True
    return False


def is_non_data_conversational(query: str, schema_context: str = "") -> bool:
    """Nhận diện các câu hỏi phi dữ liệu: chào hỏi, chia sẻ sức khỏe/cảm xúc cá nhân (như 'Tôi bị ốm'),
    đố vui, thời tiết hoặc các chủ đề ngoài phạm vi CSDL kinh doanh."""
    if not query or not query.strip():
        return True
    import unicodedata as _ud
    q_low = _ud.normalize("NFC", query.strip()).lower()

    # 1. Nhóm tín hiệu sức khỏe, cảm xúc cá nhân & chủ đề phi kinh doanh rõ ràng (thời tiết, xổ số, code...) -> 100% Conversational
    personal_health_signals = [
        "ốm", "bị ốm", "sốt", "bị sốt", "mệt", "mệt mỏi", "đau đầu", "đau bụng", "đau họng",
        "đau lưng", "chóng mặt", "buồn nôn", "bệnh", "không khỏe", "buồn ngủ", "buồn quá",
        "vui quá", "uống thuốc", "khám bệnh", "bác sĩ", "bệnh viện",
        "sick", "ill", "tired", "headache", "fever", "unwell", "not feeling well", "exhausted"
    ]
    if any(re.search(rf"\b{k}\b", q_low) for k in personal_health_signals):
        return True

    hard_non_data_re = re.compile(
        r"\b(?:"
        r"thời\s+tiết|mưa|trời\s+mưa|có\s+mưa|mưa\s+không|mưa\s+rào|mưa\s+to|trời\s+nắng|nắng\s+nóng|"
        r"nhiệt\s+độ|khí\s+hậu|cơn\s+bão|bão\s+số|áp\s+thấp|độ\s+ẩm|sương\s+mù|tuyết\s+rơi|gió\s+mùa|dự\s+báo\s+thời\s+tiết|"
        r"thoi\s+tiet|nhiet\s+do|khi\s+hau|du\s+bao\s+thoi\s+tiet|troi\s+(?:mua|nang|lanh|nong|am\s+u)|"
        r"weather|rain|raining|rainy|sunny|forecast|storm|typhoon|humidity|"
        r"giá\s+vàng|gia\s+vang|giá\s+xăng|gia\s+xang|bitcoin|ethereum|crypto|tiền\s+ảo|tien\s+ao|"
        r"chứng\s+khoán|chung\s+khoan|cổ\s+phiếu|co\s+phieu|vn-?index|xổ\s+số|xo\s+so|vietlott|lô\s+đề|lo\s+de|"
        r"bóng\s+đá|bong\s+da|world\s+cup|ngoại\s+hạng\s+anh|thủ\s+đô|tổng\s+thống|chủ\s+tịch\s+nước|"
        r"làm\s+thơ|lam\s+tho|bài\s+thơ|kể\s+chuyện|truyện\s+cười|joke|poem|bài\s+hát|"
        r"công\s+thức\s+nấu|cách\s+nấu|cach\s+nau|nấu\s+ăn|nau\s+an|"
        r"viết\s+code|viet\s+code|viết\s+chương\s+trình|thuật\s+toán|thuat\s+toan|dijkstra|lập\s+trình|lap\s+trinh|"
        r"mấy\s+giờ\s+rồi|what\s+time\s+is\s+it"
        r")\b",
        re.IGNORECASE,
    )
    if hard_non_data_re.search(q_low):
        return True

    # Unaccented "co mua khong/ko" without any business object (e.g. "ha noi hom nay co mua khong")
    if re.search(r"\bco\s+mua\s+(?:khong|ko|k)\b", q_low) and not re.search(
        r"\b(?:hàng|hang|món|mon|đơn|don|sản\s+phẩm|san\s+pham|khách|khach|cà\s+phê|ca\s+phe|trà|tra|thuốc|thuoc|vật\s+liệu|vat\s+lieu|xi\s+măng|xi\s+mang|hộp|hop|chai|gói|goi|thùng|thung)\b",
        q_low,
    ):
        return True

    # 2. Nhóm từ khóa thực thể & nghiệp vụ kinh doanh (loại bỏ từ để hỏi/thời gian thuần túy như 'hôm nay', 'bao nhiêu', 'cao nhất')
    data_signals = [
        "doanh thu", "doanh số", "doanh so", "bán hàng", "ban hang", "bán chạy", "ban chay",
        "đơn hàng", "don hang", "mã đơn", "ma don", "sản phẩm", "san pham", "mặt hàng", "mat hang",
        "nhóm món", "nhom mon", "tên món", "ten mon", "danh mục", "danh muc",
        "hộp", "boxes", "tiền", "tien", "thành tiền", "thanh tien", "đơn giá", "don gia",
        "lương", "luong", "thu nhập", "thu nhap", "quỹ lương", "quy luong", "nhân viên", "nhan vien",
        "nhân sự", "nhan su", "phòng ban", "phong ban", "quản lý", "quan ly", "thị trường", "thi truong", "quốc gia", "quoc gia", "geo",
        "team", "đội ngũ", "doi ngu", "ticket", "film", "phim", "rental", "actor", "khách hàng", "khach hang",
        "customer", "customers", "tăng trưởng", "tang truong", "thống kê", "thong ke", "báo cáo", "bao cao", "chỉ số", "chi so",
        "bảng", "bang", "table", "column", "cột",
        "revenue", "sales", "order", "orders", "product", "products", "quantity", "salary", "salaries", "employee", "employees",
        "department", "departments",
        "lợi nhuận", "loi nhuan", "lãi", "lai", "chi phí", "chi phi", "margin", "tồn kho", "ton kho", "kho hàng", "kho hang",
        "chiết khấu", "chiet khau", "giảm giá", "giam gia", "khuyến mãi", "khuyen mai", "thuế", "thue", "vat",
        "dthu", "công nợ", "cong no", "còn nợ", "con no", "chưa trả", "chua tra", "đã trả", "da tra",
        "thanh toán", "thanh toan", "giá nhập", "gia nhap", "giá vốn", "gia von", "giá bán", "gia ban", "nhập hàng", "nhap hang",
        "kênh", "kenh", "món", "mon", "thuốc", "thuoc", "kê đơn", "ke don", "vật liệu", "vat lieu", "hóa đơn", "hoa don", "phiếu", "phieu",
        "trả lại", "tra lai", "hoàn trả", "hoan tra", "đã hủy", "da huy", "khách", "khach", "bán được", "ban duoc",
        "số lượng", "so luong", "sản lượng", "san luong", "tỷ trọng", "ty trong", "tỷ lệ đóng góp", "ty le dong gop",
    ]
    has_data_signal = any(k in q_low for k in data_signals)
    if not has_data_signal and schema_context:
        s_low = schema_context.lower()
        schema_tokens = re.findall(r"\b[a-zA-Z_]{3,}\b", s_low)
        has_data_signal = any(
            re.search(rf"\b{re.escape(tok)}\b", q_low)
            for tok in set(schema_tokens)
            if tok not in {"table", "column", "null", "type", "integer", "varchar", "datetime", "text", "real", "float", "primary", "key"}
        )

    # 3. Nếu không có từ khóa dữ liệu nào, kiểm tra các chủ đề đời sống/giao tiếp
    if not has_data_signal:
        non_data_topics = [
            "thời tiết", "mưa", "nắng", "nhiệt độ", "khí hậu", "bão", "weather", "rain", "forecast", "sunny",
            "chào", "xin chào", "hello", "hi", "hey", "alo", "chúc buổi", "chúc ngủ ngon", "tạm biệt", "bye",
            "bạn là ai", "tên gì", "who are you", "what is your name", "what can you do", "bạn có thể làm gì", "mày là ai",
            "công thức", "nấu ăn", "món ăn", "ăn gì", "cách nấu", "recipe", "cook", "food",
            "giá vàng", "bitcoin", "crypto", "tiền ảo", "xổ số", "lô đề",
            "làm thơ", "bài thơ", "kể chuyện", "truyện cười", "joke", "poem", "hát", "bài hát",
            "viết code", "viết chương trình", "thuật toán", "dijkstra", "python", "lập trình",
            "mấy giờ", "what time", "thủ đô", "ai là", "who is", "cảm ơn", "thanks", "thank you",
            "giỏi quá", "hay quá", "tuyệt vời", "khen"
        ]
        if any(re.search(rf"\b{k}\b", q_low) for k in non_data_topics):
            return True

        # Nếu câu nói ngắn (<= 8 từ) mà không chứa bất kỳ từ khóa dữ liệu nào -> Coi là giao tiếp tự nhiên
        words = q_low.split()
        if len(words) <= 8:
            return True

        # Nếu có schema_context, kiểm tra xem câu hỏi có chứa tên bảng hoặc cột nào không
        if schema_context:
            return True

    return False


def has_matching_col(cols: list, keywords: list[str]) -> bool:
    """Kiểm tra danh sách tên cột có cột nào chứa bất kỳ từ khóa nào hay không."""
    for c in cols:
        if has_keyword(str(c), keywords):
            return True
    return False


def find_matching_col(cols: list, keywords: list[str], default=None):
    """Tìm cột đầu tiên trong cols khớp với một trong các từ khóa."""
    for c in cols:
        if has_keyword(str(c), keywords):
            return c
    return default


def filter_matching_cols(cols: list, keywords: list[str], exclude_keywords: list[str] = None) -> list:
    """Lọc danh sách các cột thỏa mãn từ khóa và không chứa từ khóa loại trừ."""
    res = []
    excl = exclude_keywords or []
    for c in cols:
        c_str = str(c)
        if has_keyword(c_str, keywords):
            if not excl or not has_keyword(c_str, excl):
                res.append(c)
    return res


def detect_query_language(query: str) -> str:
    """Tự động phát hiện ngôn ngữ của câu hỏi: 'vi' (Tiếng Việt) hoặc 'en' (Tiếng Anh)."""
    if not query or not query.strip():
        return "vi"

    text = query.strip()
    # 1. Nếu có ký tự có dấu tiếng Việt
    if VI_CHAR_REGEX.search(text):
        return "vi"

    words = set(re.findall(r'\b[a-zA-Z]+\b', text.lower()))
    en_matches = len(words.intersection(EN_MARKERS))
    vi_matches = len(words.intersection(VI_MARKERS))

    if en_matches > vi_matches:
        return "en"

    return "vi"


def is_id_like(col_name: str) -> bool:
    """True nếu tên cột trông giống định danh (emp_no, GeoID, SupplierID, ProductCode...)."""
    s = str(col_name).strip()
    s_low = s.lower()
    if re.search(
        r"(?:^|_)(?:con_?no|cong_?no|tong_?no|du_?no|tien_?no|no_?cu|no_?moi|no_?dau|no_?cuoi|phai_thu|phai_tra)$|^no$|^no_",
        s_low,
    ):
        return False
    if ID_LIKE_REGEX.search(s):
        return True
    if re.search(r"[a-z0-9](?:ID|Id|Code|Key)$", s):
        return True
    return bool(re.search(r"(?:Emp|Dept|Order|Invoice|Account|Serial|Part|Flight|Ticket|Room)No$", s))


def _is_debt_metric_context(val_col: str = "", user_query: str = "") -> bool:
    """True when the analyzed metric represents outstanding debt / receivables rather than revenue."""
    col_low = str(val_col or "").strip().lower()
    q_low = str(user_query or "").strip().lower()
    if re.search(
        r"(?:^|_|\b)(?:con_?no|cong_?no|tong_?no|du_?no|tien_?no|còn\s*nợ|công\s*nợ|dư\s*nợ|tiền\s*nợ|phải\s*thu|phai_thu|receivable|debt)(?:$|_|\b)",
        col_low,
    ):
        return True
    return bool("nợ" in col_low and ("nợ" in q_low or not q_low))


def find_time_column(df: pd.DataFrame):
    """Tìm cột thời gian hợp lệ.
    Ưu tiên:
    1) dtype datetime gốc
    2) Tên khớp từ khóa thời gian VÀ parse thành công >= 80% giá trị.
    Luôn loại các cột dạng ID."""
    if df is None or df.empty:
        return None

    # 1. Cột có dtype datetime sẵn
    dt_cols = df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()
    dt_cols = [c for c in dt_cols if not is_id_like(c)]
    if dt_cols:
        return dt_cols[0]

    # 2. Cột tên khớp từ khóa thời gian, không phải ID, và parse được thành ngày hoặc là số nguyên biểu diễn năm (1900 - 2100)
    duration_keywords = [
        "service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "kinh_nghiem",
        "duration", "tuoi", "age", "spent", "count", "so_luong",
        "mở bán đầu tiên", "kỳ mở bán", "firstsaledate", "first_sale", "launch", "ra mắt",
        "các tháng tăng", "giai đoạn tăng", "số tháng tăng", "chuỗi tháng",
    ]
    candidates = [
        c for c in df.columns
        if any(k in str(c).lower() for k in TIME_KEYWORDS)
        and not any(k in str(c).lower() for k in duration_keywords)
        and not is_id_like(c)
    ]
    for c in candidates:
        try:
            if pd.api.types.is_numeric_dtype(df[c]):
                vals = pd.to_numeric(df[c], errors="coerce").dropna()
                if not vals.empty and vals.min() >= 1900 and vals.max() <= 2100:
                    return c
                # Nhận diện cột Month dạng số (1..12) hoặc Quý dạng số (1..4)
                if any(k in str(c).lower() for k in ["month", "thang", "tháng"]) and not vals.empty and vals.min() >= 1 and vals.max() <= 12:
                    return c
                if any(k in str(c).lower() for k in ["quy", "quarter"]) and not vals.empty and vals.min() >= 1 and vals.max() <= 4:
                    return c
                # Cột số nhưng không phải năm/tháng/quý -> KHÔNG PHẢI cột thời gian lịch
                continue

            # Nhận diện chuỗi Quý: 2021-Q1, 2021-Q2... hoặc Q1, Q2, Q3, Q4
            c_str = df[c].astype(str).str.strip().str.upper()
            if any(k in str(c).lower() for k in ["quy", "quarter", "quý"]) and c_str.str.contains(r'Q[1-4]').mean() >= 0.8:
                return c

            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                parsed = pd.to_datetime(df[c], errors="coerce")
            if parsed.notna().mean() >= 0.8:
                return c
        except Exception:
            continue
    return None


def ensure_full_twelve_months(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Tự động đảm bảo đủ 12 tháng (từ tháng 1 đến tháng 12) khi người dùng truy vấn theo các tháng trong năm.
    Nếu dữ liệu thực tế bị thiếu một số tháng (ví dụ chỉ có tháng 3-12 do quý 1 chưa bán hoặc bị cắt xén),
    tự động bù đắp các tháng còn thiếu với giá trị 0 để biểu đồ và bảng hiển thị trọn vẹn 12 tháng."""
    if df is None or df.empty:
        return df

    # 1. Tìm cột Month (hoặc thang)
    month_col = None
    for c in df.columns:
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["month", "thang", "tháng"]):
            month_col = c
            break

    if not month_col:
        return df

    # Tìm cột Year nếu có duy nhất 1 năm (ví dụ câu lệnh SELECT YEAR(...) AS Year, MONTH(...) AS Month)
    year_col = None
    for c in df.columns:
        if c == month_col:
            continue
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["year", "nam", "năm"]) and not any(k in c_low for k in ["service", "tenure", "experience"]):
            vals_yr = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals_yr.empty and vals_yr.min() >= 1900 and vals_yr.max() <= 2100 and vals_yr.nunique() == 1:
                year_col = c
                break

    non_time_cols = [c for c in df.columns if c not in (month_col, year_col)]
    num_cols = df[non_time_cols].select_dtypes(include="number").columns.tolist()

    # Chỉ áp dụng khi là chuỗi thời gian đơn (không có cột phân loại thứ 2)
    if len(num_cols) != len(non_time_cols) or len(non_time_cols) == 0:
        return df

    q_low = (user_query or "").lower()
    is_monthly_query = any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "năm", "12 tháng", "xu hướng"]) or not user_query
    if not is_monthly_query:
        return df

    # Trường hợp A: Cột Month là số nguyên 1..12 (hoặc dạng chuỗi số '1'..'12')
    vals_num = pd.to_numeric(df[month_col], errors="coerce")
    if vals_num.notna().all() and (vals_num >= 1).all() and (vals_num <= 12).all() and len(df) < 12:
        orig_dtype = df[month_col].dtype
        df_temp = df.copy()
        df_temp[month_col] = vals_num.astype(int)
        all_months_df = pd.DataFrame({month_col: list(range(1, 13))})
        merged_df = pd.merge(all_months_df, df_temp, on=month_col, how="left")
        
        if year_col:
            fixed_year = int(pd.to_numeric(df[year_col], errors="coerce").dropna().iloc[0])
            merged_df[year_col] = merged_df[year_col].fillna(fixed_year).astype(int)

        for c in num_cols:
            merged_df[c] = merged_df[c].fillna(0)
            if pd.api.types.is_integer_dtype(df[c]):
                merged_df[c] = merged_df[c].astype(int)
                
        if str(orig_dtype) not in ("int64", "int32", "int16", "int8"):
            try:
                merged_df[month_col] = merged_df[month_col].astype(orig_dtype)
            except Exception:
                pass

        # Giữ nguyên thứ tự cột ban đầu
        return merged_df[df.columns]

    # Trường hợp B: Cột Month là chuỗi 'YYYY-MM' (cùng 1 năm và số tháng < 12)
    sample_vals = df[month_col].astype(str).tolist()
    ym_matches = [re.match(r"^(\d{4})[-/](0?[1-9]|1[0-2])$", s.strip()) for s in sample_vals]
    if all(m is not None for m in ym_matches) and len(df) < 12:
        years = {m.group(1) for m in ym_matches}
        if len(years) == 1:
            yr = list(years)[0]
            all_yms = [f"{yr}-{m:02d}" for m in range(1, 13)]
            all_months_df = pd.DataFrame({month_col: all_yms})
            merged_df = pd.merge(all_months_df, df, on=month_col, how="left")
            
            if year_col:
                merged_df[year_col] = merged_df[year_col].fillna(int(yr)).astype(int)

            for c in num_cols:
                merged_df[c] = merged_df[c].fillna(0)
                if pd.api.types.is_integer_dtype(df[c]):
                    merged_df[c] = merged_df[c].astype(int)
            return merged_df[df.columns]

    return df

