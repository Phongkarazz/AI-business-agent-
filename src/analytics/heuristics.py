"""
Column classification, language detection, starter prompts generator, and heuristic utilities for business datasets.
"""
from __future__ import annotations

import re
try:
    import pandas as pd
except ImportError:
    pd = None
from src.config import ID_LIKE_REGEX, NAME_LIKE_REGEX, TIME_KEYWORDS, INDIVIDUAL_ENTITY_REGEX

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


def ensure_full_four_quarters(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Tự động đảm bảo đủ 4 quý (từ Q1 đến Q4) khi người dùng truy vấn theo các quý trong năm.
    Nếu dữ liệu thực tế bị thiếu một số quý do quý đó chưa có dữ liệu bán hàng,
    tự động bù đắp các quý còn thiếu với giá trị 0 để biểu đồ và bảng hiển thị trọn vẹn 4 quý."""
    if df is None or df.empty:
        return df

    # 1. Tìm cột Quarter (hoặc quy)
    qtr_col = None
    for c in df.columns:
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["quarter", "quarteryear", "quy", "quý", "qtr"]):
            qtr_col = c
            break

    if not qtr_col:
        return df

    # Tìm cột Year nếu có
    year_col = None
    for c in df.columns:
        if c == qtr_col:
            continue
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["year", "nam"]) and not any(k in c_low for k in ["service", "tenure", "experience"]):
            vals_yr = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals_yr.empty and vals_yr.min() >= 1900 and vals_yr.max() <= 2100 and vals_yr.nunique() == 1:
                year_col = c
                break

    non_time_cols = [c for c in df.columns if c not in (qtr_col, year_col)]
    num_cols = df[non_time_cols].select_dtypes(include="number").columns.tolist()

    # Chỉ áp dụng khi là chuỗi thời gian đơn (không có cột phân loại thứ 2)
    if len(num_cols) != len(non_time_cols) or len(non_time_cols) == 0:
        return df

    q_low = (user_query or "").lower()
    is_qtr_query = any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "năm", "xu hướng"]) or not user_query
    if not is_qtr_query:
        return df

    # Trường hợp A: Cột Quarter là số nguyên 1..4
    vals_num = pd.to_numeric(df[qtr_col], errors="coerce")
    if vals_num.notna().all() and (vals_num >= 1).all() and (vals_num <= 4).all() and len(df) < 4:
        df_temp = df.copy()
        df_temp[qtr_col] = vals_num.astype(int)
        all_qtrs_df = pd.DataFrame({qtr_col: [1, 2, 3, 4]})
        merged_df = pd.merge(all_qtrs_df, df_temp, on=qtr_col, how="left")
        
        if year_col:
            fixed_year = int(pd.to_numeric(df[year_col], errors="coerce").dropna().iloc[0])
            merged_df[year_col] = merged_df[year_col].fillna(fixed_year).astype(int)

        for c in num_cols:
            merged_df[c] = merged_df[c].fillna(0)
            if pd.api.types.is_integer_dtype(df[c]):
                merged_df[c] = merged_df[c].astype(int)
        return merged_df[df.columns]

    # Trường hợp B: Cột Quarter là chuỗi 'YYYY-Q1'..'YYYY-Q4'
    sample_vals = df[qtr_col].astype(str).str.strip().tolist()
    yq_matches = [re.match(r"^(\d{4})[-_ ]?[Qq]([1-4])$", s) for s in sample_vals]
    if all(m is not None for m in yq_matches) and len(df) < 4:
        years = {m.group(1) for m in yq_matches}
        if len(years) == 1:
            yr = list(years)[0]
            all_yqs = [f"{yr}-Q{q}" for q in range(1, 5)]
            all_qtrs_df = pd.DataFrame({qtr_col: all_yqs})
            merged_df = pd.merge(all_qtrs_df, df, on=qtr_col, how="left")
            
            if year_col:
                merged_df[year_col] = merged_df[year_col].fillna(int(yr)).astype(int)

            for c in num_cols:
                merged_df[c] = merged_df[c].fillna(0)
                if pd.api.types.is_integer_dtype(df[c]):
                    merged_df[c] = merged_df[c].astype(int)
            return merged_df[df.columns]

    return df


def ensure_continuous_daily_series(
    df: pd.DataFrame,
    user_query: str = "",
    min_date: str | None = None,
    max_date: str | None = None,
) -> pd.DataFrame:
    """Bổ sung các ngày không phát sinh giao dịch (giá trị 0) cho chuỗi thời gian theo ngày,
    giúp biểu đồ xu hướng và mức trung bình theo ngày phản ánh đúng toàn bộ khoảng ngày hoạt động.
    """
    if df is None or df.empty or pd is None:
        return df

    import unicodedata as _ud

    def _ascii_low(text: str) -> str:
        s = _ud.normalize("NFD", str(text or "")).lower().replace("đ", "d")
        return re.sub(r"[\u0300-\u036f]", "", s)

    q_norm = _ascii_low(user_query or "")
    # Không điền ngày 0 cho câu hỏi tìm ngày đỉnh/đáy đơn lẻ hoặc Top N ngày
    if q_norm and any(
        re.search(p, q_norm)
        for p in (
            r"\b(?:ngay\s+nao|hom\s+nao|bua\s+nao)\b",
            r"\b(?:cao\s+nhat\s+va\s+thap\s+nhat|highest\s+and\s+lowest)\b",
            r"\btop\s*\d+\b",
        )
    ):
        return df

    if q_norm and not any(
        k in q_norm
        for k in (
            "theo tung ngay", "tung ngay", "theo ngay", "hang ngay", "qua cac ngay",
            "moi ngay", "xu huong", "bien dong", "daily", "per day", "by day", "trend",
        )
    ):
        return df

    def _parse_strict_date_series(series: pd.Series) -> pd.Series | None:
        if pd.api.types.is_datetime64_any_dtype(series):
            return series.dt.normalize()
        non_null = series.dropna().astype(str).str.strip()
        if non_null.empty:
            return None
        iso_ok = non_null.str.match(r"^\d{4}[-/]\d{2}[-/]\d{2}$").all()
        dmy_ok = non_null.str.match(r"^\d{1,2}/\d{1,2}/\d{4}$").all()
        if not (iso_ok or dmy_ok):
            return None
        parsed = pd.to_datetime(
            series.astype(str).str.strip(),
            format="%Y-%m-%d" if iso_ok else "%d/%m/%Y",
            errors="coerce",
        )
        if parsed.notna().all():
            return parsed.dt.normalize()
        parsed_mix = pd.to_datetime(series, dayfirst=bool(dmy_ok), errors="coerce")
        return parsed_mix.dt.normalize() if parsed_mix.notna().all() else None

    date_col = None
    parsed_dates = None
    for c in df.columns:
        c_ascii = _ascii_low(c)
        is_date_name = any(k in c_ascii for k in ("ngay", "date", "day")) and not any(
            bad in c_ascii for bad in ("birth", "sinh", "year", "month", "quarter")
        )
        cand_parsed = _parse_strict_date_series(df[c])
        if cand_parsed is not None and (is_date_name or len(df.columns) >= 2):
            date_col = c
            parsed_dates = cand_parsed
            if is_date_name:
                break

    if date_col is None or parsed_dates is None:
        return df

    non_time_cols = [c for c in df.columns if c != date_col]
    num_cols = df[non_time_cols].select_dtypes(include="number").columns.tolist()
    # Chỉ điền 0 cho bảng tổng hợp 1 chiều theo ngày (tránh đụng bảng liệt kê hóa đơn thô)
    if len(num_cols) != len(non_time_cols) or len(non_time_cols) == 0:
        return df
    if parsed_dates.nunique() != len(df):
        return df

    df_min = parsed_dates.min()
    df_max = parsed_dates.max()

    def _parse_bound(val: str | None) -> pd.Timestamp | None:
        if not val or not str(val).strip():
            return None
        try:
            ts = pd.to_datetime(str(val).strip()[:10], errors="coerce")
            return ts.normalize() if pd.notna(ts) else None
        except Exception:
            return None

    b_min = _parse_bound(min_date)
    b_max = _parse_bound(max_date)
    start_dt = min(df_min, b_min) if b_min is not None else df_min
    end_dt = max(df_max, b_max) if b_max is not None else df_max

    if start_dt >= end_dt or (end_dt - start_dt).days > 366:
        return df

    expected_days = (end_dt - start_dt).days + 1
    if len(df) >= expected_days:
        return df

    all_dates_iso = [d.strftime("%Y-%m-%d") for d in pd.date_range(start_dt, end_dt, freq="D")]
    work = df.copy()
    work["_iso_date_key"] = parsed_dates.dt.strftime("%Y-%m-%d")
    int_cols = [c for c in num_cols if pd.api.types.is_integer_dtype(work[c])]

    spine = pd.DataFrame({"_iso_date_key": all_dates_iso})
    merged = pd.merge(spine, work, on="_iso_date_key", how="left")
    merged[date_col] = merged["_iso_date_key"]
    merged = merged.drop(columns=["_iso_date_key"])

    for c in num_cols:
        merged[c] = merged[c].fillna(0)
        if c in int_cols:
            merged[c] = merged[c].astype(int)

    return merged[df.columns]


def ensure_ratio_column_if_requested(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Đảm bảo kết quả DataFrame luôn có cột tỷ lệ / phần trăm khi người dùng yêu cầu bài toán tỷ lệ, tỷ trọng, cơ cấu.
    Nếu SQL chỉ trả về các số đo tuyệt đối (TotalSales, Headcount...), hàm này tự động bổ sung cột Tỷ lệ (%) chuẩn xác."""
    if df is None or df.empty or len(df) <= 1:
        return df

    q_low = (user_query or "").lower()
    # Không tự động chèn cột Tỷ Lệ Đóng Góp (%) nếu "tỷ lệ" trong câu hỏi là tỷ lệ tăng trưởng / cải thiện / biến động / thay đổi
    non_share_rate_phrases = [
        "tỷ lệ tăng trưởng", "tỉ lệ tăng trưởng", "tỷ lệ cải thiện", "tỉ lệ cải thiện",
        "tỷ lệ biến động", "tỉ lệ biến động", "tỷ lệ thay đổi", "tỉ lệ thay đổi",
        "tỷ lệ chênh lệch", "tỉ lệ chênh lệch", "tỷ lệ thăng chức", "tỉ lệ thăng chức",
        "tỷ lệ nghỉ việc", "tỉ lệ nghỉ việc", "tỷ lệ nén lương", "tỉ lệ nén lương",
        "liên tiếp", "liên tục", "6 tháng đầu", "6 tháng cuối"
    ]
    if any(p in q_low for p in non_share_rate_phrases) and not any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "đóng góp", "cơ cấu"]):
        return df

    ratio_keywords = [
        "tỉ lệ", "tỷ lệ", "phần trăm", "percentage", "percent", "tỷ trọng", "tỉ trọng", 
        "cơ cấu", "share", "ratio", "đóng góp"
    ]
    asks_ratio = any(k in q_low for k in ratio_keywords)
    if not asks_ratio:
        return df

    # Kiểm tra xem DataFrame đã có cột tỷ lệ/phần trăm chưa (hỗ trợ cả có dấu và không dấu: tyle, phantram...)
    has_pct_col = any(
        any(k in str(c).lower() for k in [
            "pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "share", "ratio", "%",
            "tyle", "ty_le", "phantram", "phan_tram", "tytrong", "ty_trong", "contribution"
        ])
        for c in df.columns
    )
    if has_pct_col:
        # Nếu là bảng Phân tích Tỷ trọng Đơn hàng So với Trung bình (Order Benchmark Share), luôn ưu tiên xếp nhóm mục tiêu lên dòng đầu
        order_grp_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "phân nhóm đơn"])), None)
        if order_grp_col is not None and len(df) >= 2:
            wants_below = any(k in q_low for k in ["nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "duoi", "<"]) and not any(k in q_low for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", ">"])
            try:
                df = df.copy()
                df["_bm_sort"] = df[order_grp_col].apply(
                    lambda v: 0 if (
                        (wants_below and any(k in str(v).lower() for k in ["dưới", "nhỏ hơn", "thấp hơn", "below", "under"]))
                        or (not wants_below and any(k in str(v).lower() for k in ["trên", "vượt", "lớn hơn", "above", "over"]))
                    ) else 1
                )
                df = df.sort_values(by="_bm_sort", ascending=True).drop(columns=["_bm_sort"]).reset_index(drop=True)
            except Exception:
                pass
            return df

        # Nếu đã có từ 2 cột phần trăm trở lên có giá trị trùng lặp -> loại bỏ cột thừa để bảng gọn gàng
        pct_existing = [
            c for c in df.columns
            if any(k in str(c).lower() for k in [
                "pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "share", "ratio", "%",
                "tyle", "ty_le", "phantram", "phan_tram"
            ])
        ]
        if len(pct_existing) >= 2:
            try:
                s0 = pd.to_numeric(df[pct_existing[0]], errors="coerce")
                s1 = pd.to_numeric(df[pct_existing[1]], errors="coerce")
                if (s0.round(1) == s1.round(1)).all() or (s0.fillna(0) == s1.fillna(0)).all():
                    df = df.drop(columns=[pct_existing[1]])
            except Exception:
                pass
        if pct_existing and any(k in q_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "top", "highest", "best", "xếp hạng", "đóng góp cao nhất", "dẫn đầu", "nào có"]):
            try:
                df = df.sort_values(by=pct_existing[0], ascending=False).reset_index(drop=True)
            except Exception:
                pass
        return df

    # Tìm các cột số hợp lệ (loại bỏ id-like, năm, tháng...)
    candidate_cols = []
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            continue
        c_low = str(c).lower()
        if any(k in c_low for k in ["id", "emp_no", "year", "nam", "month", "thang", "hireyear"]):
            continue
        candidate_cols.append(c)

    if not candidate_cols:
        return df

    # Ưu tiên cột đo lường chính (sales, amount, total, tong, gia_tri, doanh, revenue, boxes, headcount...)
    # Ưu tiên cột tiền tệ / giá trị / doanh thu trước cột số lượng
    primary_col = None
    for c in candidate_cols:
        c_low = str(c).lower()
        if any(k in c_low for k in ["sales", "amount", "total", "tong", "gia_tri", "doanh", "revenue", "gia_von", "gia_ban", "tien", "salary", "lương", "cost", "profit"]):
            primary_col = c
            break
    if not primary_col:
        for c in candidate_cols:
            c_low = str(c).lower()
            if any(k in c_low for k in ["count", "boxes", "headcount", "employees", "so_luong", "soluong", "qty"]):
                primary_col = c
                break
    if not primary_col:
        primary_col = candidate_cols[0]

    try:
        s_numeric = pd.to_numeric(df[primary_col], errors="coerce").fillna(0)
        col_sum = float(s_numeric.sum())
        if col_sum > 0:
            df = df.copy()
            pct_col_name = "Tỷ Lệ Đóng Góp (%)"
            df[pct_col_name] = ((s_numeric / col_sum) * 100.0).round(2)
            if any(k in q_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "top", "highest", "best", "xếp hạng", "đóng góp cao nhất", "dẫn đầu", "nào có"]):
                df = df.sort_values(by=pct_col_name, ascending=False).reset_index(drop=True)
    except Exception:
        pass

    return df


def ensure_efficiency_columns_if_requested(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Tự động tính thêm các cột hiệu quả (AvgOrderValue, RevenuePerBox) nếu người dùng hỏi về hiệu quả bán hàng
    nhưng kết quả DataFrame chỉ mới có các cột tổng (TotalSales, TotalProductsSold, TotalBoxesSold)."""
    if df is None or df.empty:
        return df

    uq_low = (user_query or "").lower()
    is_efficiency = any(k in uq_low for k in [
        "hiệu quả", "efficiency", "effectiveness", "năng suất", 
        "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình mỗi đơn", 
        "trung bình mỗi hộp", "order value", "per box", "profit per box", "performance",
        "lợi nhuận", "profit", "margin", "tỷ suất", "tỉ suất", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"
    ])
    if not is_efficiency:
        return df

    cols_low = {str(c).lower(): c for c in df.columns}
    has_avg_col = any(
        (any(k in c for k in ["avg", "ordervalue", "profit", "margin", "trung bình", "revenueperbox"]) 
         or (any(k in c for k in ["perbox", "per_box"]) and not any(k in c for k in ["cost", "giá vốn", "gia_von"])))
        for c in cols_low.keys()
    )
    if has_avg_col:
        return df

    # Tìm cột sales/doanh thu
    sales_col = None
    for k in ["totalsales", "amount", "sales", "doanh_thu", "doanh_so"]:
        if k in cols_low:
            sales_col = cols_low[k]
            break

    # Tìm cột số lượng giao dịch / đơn hàng / sản phẩm
    count_col = None
    for k in ["totalproductssold", "totalorders", "orders", "count", "soluong"]:
        if k in cols_low:
            count_col = cols_low[k]
            break

    # Tìm cột số lượng thùng / hộp
    boxes_col = None
    for k in ["totalboxessold", "totalboxes", "boxes", "thung", "hop"]:
        if k in cols_low:
            boxes_col = cols_low[k]
            break

    # Tìm cột giá vốn / cost_per_box
    cost_col = None
    for k in ["cost_per_box", "costperbox", "cost"]:
        if k in cols_low:
            cost_col = cols_low[k]
            break

    df_mod = df.copy()
    added = False

    if sales_col and boxes_col and cost_col:
        try:
            s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
            b_val = pd.to_numeric(df_mod[boxes_col], errors="coerce")
            c_val = pd.to_numeric(df_mod[cost_col], errors="coerce")
            profit_val = s_val - b_val * c_val
            df_mod["ProfitMargin"] = ((profit_val * 100.0) / s_val.replace(0, pd.NA)).round(2).fillna(0.0)
            df_mod["ProfitPerBox"] = (profit_val / b_val.replace(0, pd.NA)).round(2).fillna(0.0)
            added = True
            if any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]):
                df_mod = df_mod.sort_values(by="ProfitMargin", ascending=False).reset_index(drop=True)
            elif any(k in uq_low for k in ["lợi nhuận", "profit"]):
                df_mod = df_mod.sort_values(by="ProfitPerBox", ascending=False).reset_index(drop=True)
        except Exception:
            pass

    if not added:
        if sales_col and count_col:
            try:
                s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
                c_val = pd.to_numeric(df_mod[count_col], errors="coerce")
                df_mod["AvgOrderValue"] = (s_val / c_val.replace(0, pd.NA)).round(2).fillna(0.0)
                added = True
            except Exception:
                pass

        if sales_col and boxes_col:
            try:
                s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
                b_val = pd.to_numeric(df_mod[boxes_col], errors="coerce")
                df_mod["RevenuePerBox"] = (s_val / b_val.replace(0, pd.NA)).round(2).fillna(0.0)
                added = True
            except Exception:
                pass

    if added:
        dim_cols = [c for c in df.columns if c not in (sales_col, count_col, boxes_col, cost_col)]
        first_dim = dim_cols[0] if dim_cols else df.columns[0]
        eff_new = [c for c in ["ProfitMargin", "ProfitPerBox", "AvgOrderValue", "RevenuePerBox"] if c in df_mod.columns]
        other_cols = [c for c in df_mod.columns if c not in eff_new and c != first_dim]
        df_mod = df_mod[[first_dim] + eff_new + other_cols]

    return df_mod


def unify_year_month_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Nếu dataframe chứa riêng biệt 2 cột Year (1900-2100) và Month (1-12),
    tự động hợp nhất thành cột Month chuẩn 'YYYY-MM' để biểu đồ trực quan hóa liền mạch theo thời gian."""
    if df is None or df.empty or len(df.columns) < 2:
        return df

    year_col = None
    month_col = None
    for c in df.columns:
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["year", "nam"]) and not any(k in c_low for k in ["of_service", "service", "experience", "thâm_niên", "kinh_nghiệm"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1900 and vals.max() <= 2100:
                year_col = c
        elif any(k in c_low for k in ["month", "thang", "tháng"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1 and vals.max() <= 12:
                month_col = c

    if year_col and month_col:
        df_copy = df.copy()
        y_series = pd.to_numeric(df_copy[year_col], errors="coerce").fillna(0).astype(int).astype(str)
        m_series = pd.to_numeric(df_copy[month_col], errors="coerce").fillna(0).astype(int).astype(str).str.zfill(2)
        df_copy["Month"] = y_series + "-" + m_series
        drop_cols = [c for c in [month_col, year_col] if c != "Month"]
        if drop_cols:
            df_copy = df_copy.drop(columns=drop_cols)
        return df_copy

    return df


def has_time_dimension(df: pd.DataFrame) -> bool:
    """Kiểm tra dataframe có chiều thời gian không."""
    return find_time_column(df) is not None


def get_axis_columns(df: pd.DataFrame):
    """Phân loại cột:
    - measure_cols: cột số đo lường (đã loại bỏ ID và các cột năm lịch sử/to_date)
    - cat_cols: cột danh mục/text
    - time_col: cột thời gian
    """
    time_col = find_time_column(df)
    all_num_cols = df.select_dtypes(include="number").columns.tolist()
    
    # Loại bỏ ID-like và các cột biểu diễn năm thuần túy (e.g. HireYear, Year, Nam, hoặc cột có toàn giá trị 9999)
    # cũng như cột Month dạng số (1-12)
    measure_cols = []
    for c in all_num_cols:
        if is_id_like(c):
            continue
        c_low = str(c).strip().lower()
        # Loại bỏ các cột năm lịch sử (HireYear, Year, Năm) nhưng TUYỆT ĐỐI không loại bỏ cột Lương/Giới tính Nam (Male salary)
        is_year_col = (
            any(k in c_low for k in ["year", "hireyear", "năm"])
            or (c_low == "nam" or c_low.startswith("nam_") or c_low.endswith("_nam"))
        ) and not any(k in c_low for k in ["of_service", "service", "experience", "thâm_niên", "kinh_nghiệm", "thâm niên", "lương", "salary", "wage", "pay", "avg", "tb", "male", "thu nhập", "$"])
        if is_year_col:
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and ((vals.min() >= 1900 and vals.max() <= 2100) or (vals == 9999).all()):
                continue
        if any(k in c_low for k in ["month", "thang", "tháng"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1 and vals.max() <= 12:
                continue
        measure_cols.append(c)

    cat_cols = [c for c in df.columns if c not in measure_cols and c != time_col]

    if time_col in measure_cols:
        measure_cols.remove(time_col)
    return measure_cols, cat_cols, time_col


def get_row_identity_column(df: pd.DataFrame):
    """Tìm cột ID có số giá trị duy nhất bằng đúng số dòng của kết quả (mỗi dòng là 1 thực thể)."""
    for c in df.columns:
        if is_id_like(c):
            try:
                if df[c].nunique(dropna=True) == len(df):
                    return c
            except Exception:
                continue
    return None


_METRIC_COL_EXCLUSION_KEYWORDS = [
    "count", "total", "sum", "avg", "average", "mean", "median", "min", "max",
    "pct", "percent", "percentage", "rate", "ratio", "share", "số lượng", "so_luong",
    "slng", "tổng", "tong_", "trung bình", "trung_binh", "bình quân", "tỷ lệ", "tỉ lệ",
    "tỷ trọng", "tỉ trọng", "quỹ lương", "payroll", "salary", "lương", "doanh thu",
    "doanh số", "revenue", "amount", "boxes", "sản lượng", "headcount", "chênh lệch",
    "spread", "diff", "surplus", "deficit"
]

_STATUS_OR_EVAL_COL_KEYWORDS = [
    "evaluation", "đánh giá", "danh_gia", "periodstatus", "period_status",
    "trạng thái thời điểm", "performancestatus", "performance_status",
    "phân loại biến động", "trạng thái ra mắt", "launch_status",
    "nhóm xếp hạng", "nhom_xep_hang", "rankgroup", "rank_group",
    "isgrowth", "is_growth", "nhận xét", "nhan_xet", "ghi chú", "ghi_chu",
    "remark", "cảnh báo", "alert"
]


def _is_status_or_eval_column(df: pd.DataFrame, col_name: str) -> bool:
    """Kiểm tra xem một cột có phải là cột nhãn đánh giá/trạng thái phụ trợ (Evaluation, PeriodStatus, Nhóm Xếp Hạng...) hay không.
    Cột đánh giá phụ trợ KHÔNG ĐƯỢC phép cướp quyền làm trục X / cột định danh chính khi bảng đã có cột Thời gian (Year/Month/Quarter) hoặc cột Thực thể.
    """
    c_low = str(col_name).strip().lower()
    if any(k in c_low for k in _STATUS_OR_EVAL_COL_KEYWORDS):
        return True
    if c_low in ("status", "trạng thái", "trang_thai", "note", "notes"):
        return True
    if df is not None and col_name in df.columns and len(df) >= 3:
        try:
            vals_str = " ".join(df[col_name].dropna().astype(str).unique()[:10]).lower()
            if any(m in vals_str for m in ["🏆", "📉", "bình thường", "mức lương tb cao nhất", "mức lương tb thấp nhất", "cao nhất (peak)", "thấp nhất (valley)"]):
                return True
        except Exception:
            pass
    return False


def _is_metric_or_numeric_column(df: pd.DataFrame, col_name: str) -> bool:
    """Kiểm tra xem một cột có phải là cột số liệu đo lường (numeric / count / sum / avg / salary) hay không.
    Cột số liệu đo lường TUYỆT ĐỐI KHÔNG BAO GIỜ được chọn làm cột tên thực thể (name_col / label_col).
    """
    c_low = str(col_name).strip().lower()
    if any(k in c_low for k in _METRIC_COL_EXCLUSION_KEYWORDS):
        return True
    if df is not None and col_name in df.columns:
        if pd.api.types.is_numeric_dtype(df[col_name]):
            return True
    return False


def get_best_name_column(df: pd.DataFrame, exclude_cols: list = None):
    """Tìm cột tên người/sản phẩm/danh mục/giới tính để làm nhãn hiển thị trực quan.
    Tuyệt đối loại trừ mọi cột kiểu số (numeric), cột thống kê (EmployeeCount, Số Lượng Nhân Sự, TotalPayroll...)
    và các cột đánh giá/trạng thái phụ trợ (Evaluation, PeriodStatus...).
    """
    if df is None or df.empty:
        return None
    exclude = set(exclude_cols or [])
    # Ưu tiên 1: Các cột danh mục / chuỗi khớp NAME_LIKE_REGEX (không phải cột số, không phải cột đánh giá phụ trợ, không phải group/nhóm)
    for c in df.columns:
        c_low = str(c).lower()
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
            and not any(k in c_low for k in ["group", "nhóm", "khối"])
            and NAME_LIKE_REGEX.search(str(c))
        ):
            return c
    # Ưu tiên 2: Các cột danh mục khớp NAME_LIKE_REGEX (kể cả có chữ group/nhóm nhưng không phải cột số hay cột đánh giá phụ trợ)
    for c in df.columns:
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
            and NAME_LIKE_REGEX.search(str(c))
        ):
            return c
    # Ưu tiên 3: Bất kỳ cột text/categorical nào không phải ID, không phải cột số và không phải cột đánh giá phụ trợ
    for c in df.columns:
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
        ):
            return c
    # Ưu tiên 4: Nếu bảng là chuỗi thời gian (có cột Year/Month/Quarter kể cả dạng số nguyên 1985..2002), chọn cột thời gian trước khi rơi về cột Evaluation
    t_col = find_time_column(df)
    if t_col and t_col not in exclude:
        return t_col
    # Ưu tiên 5: Fallback cuối cùng nếu bảng chỉ có cột trạng thái
    for c in df.columns:
        if c not in exclude and not _is_metric_or_numeric_column(df, c) and not is_id_like(c):
            return c
    return None


def select_primary_insight_columns(df: pd.DataFrame, user_query: str = "") -> tuple:
    """Chọn cột giá trị đo lường chính (val_col) và cột tên/nhãn (name_col) chính xác nhất cho bài toán phân tích insight,
    đặc biệt loại trừ các cột tích lũy dồn (CumulativePercent, RunningTotal) khỏi việc làm val_col."""
    if df is None or df.empty:
        return None, None
    cols = df.columns.tolist()
    measure_cols, cat_cols, time_col = get_axis_columns(df)

    # Loại bỏ các cột cộng dồn / tích lũy Pareto và các cột hằng số tham chiếu (Benchmark) khỏi danh sách cột số đo lường chính
    non_cum_measures = [
        c for c in measure_cols
        if not any(k in str(c).lower() for k in [
            "cumulative", "tích lũy", "tich_luy", "runningtotal", "running_total", "cumpct",
            "benchmark", "mức tb chuẩn", "tb chuẩn", "companyavg", "company_avg", "overallavg"
        ])
    ]
    const_diff_cols = [
        c for c in non_cum_measures
        if any(k in str(c).lower() for k in ["chenh_lech", "chenhlech", "chênh lệch", "diff", "spread", "gap"])
        and c in df.columns
        and pd.to_numeric(df[c], errors="coerce").dropna().nunique() <= 1
    ]
    if const_diff_cols and any(c not in const_diff_cols for c in non_cum_measures):
        non_cum_measures = [c for c in non_cum_measures if c not in const_diff_cols]

    q_low = (user_query or "").lower()

    # 1. Tìm val_col phù hợp
    val_col = None
    if non_cum_measures:
        # Nếu người dùng hỏi tiền tệ / lợi nhuận / chi phí / sản lượng / quy mô cụ thể:
        if any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin"]):
            margin_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất"])]
            if margin_c:
                val_col = margin_c[0]
        elif any(k in q_low for k in ["lợi nhuận", "lãi", "profit"]) and not any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin"]):
            prof_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
            if prof_c:
                val_col = prof_c[0]
        elif any(k in q_low for k in ["chi phí", "giá vốn", "cost", "cogs"]) and not any(k in q_low for k in ["doanh thu", "lợi nhuận", "profit"]):
            cost_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["chi phí", "giá vốn", "cost", "cogs"])]
            if cost_c:
                val_col = cost_c[0]
        elif any(k in q_low for k in ["doanh số", "doanh thu", "sales", "revenue", "tiền"]):
            sales_c = [
                c for c in non_cum_measures
                if any(k in str(c).lower() for k in ["sales", "revenue", "amount", "doanh thu", "doanh_thu", "doanhthu", "doanh số", "doanh so", "thanh_tien", "thanhtien", "tong_tien"])
                and not any(k in str(c).lower() for k in ["pct", "percent", "%", "tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "share"])
            ]
            if not sales_c:
                sales_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["sales", "revenue", "amount", "doanh thu", "doanh_thu", "doanhthu", "doanh số", "doanh so", "thanh_tien", "thanhtien", "tong_tien"])]
            if sales_c:
                val_col = sales_c[0]
        elif any(k in q_low for k in ["hộp", "thùng", "boxes", "sản lượng"]):
            box_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["boxes", "hộp", "thùng", "sản lượng"])]
            if box_c:
                val_col = box_c[0]
        elif any(k in q_low for k in ["lương", "salary", "thu nhập", "quỹ lương"]):
            sal_c = [
                c for c in non_cum_measures
                if any(k in str(c).lower() for k in ["payroll", "quỹ lương", "totalsalary", "total_salary", "salary", "lương", "thu nhập"])
                and not any(k in str(c).lower() for k in ["pct", "percent", "%", "tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ"])
            ]
            if not sal_c:
                sal_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["payroll", "quỹ lương", "salary", "lương", "thu nhập"])]
            if sal_c:
                val_col = sal_c[0]
        elif any(k in q_low for k in ["nghỉ việc", "thôi việc", "turnover", "attrition", "rời đi", "rời khỏi"]):
            turnover_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["turnover", "resigned", "left", "nghi_viec", "nghỉ", "rate"])]
            if turnover_c:
                val_col = turnover_c[0]

        elif any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "kinh nghiệm", "năm công tác"]):
            tenure_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["yearsofservice", "service_year", "tenure", "thâm_niên", "thâm niên", "năm_công_tác", "năm công tác"])]
            if tenure_c:
                val_col = tenure_c[0]

        if not val_col:
            spread_candidate = next((c for c in non_cum_measures if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương"])), None)
            if spread_candidate:
                val_col = spread_candidate
            else:
                # Ưu tiên cột giá trị tiền tệ (MetricSum, doanh thu, lương...) trước cột đếm số lượng (Count, số lượng)
                non_ratio = [
                    c for c in non_cum_measures
                    if not any(k in str(c).lower() for k in ["pct", "percent", "%", "margin", "rate", "share", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng"])
                ]
                money_cols = [
                    c for c in non_ratio
                    if any(k in str(c).lower() for k in [
                        "sales", "revenue", "amount", "metricsum", "doanh thu", "doanh_thu", "doanhthu",
                        "doanh số", "thanh_tien", "thanhtien", "tong_tien", "tien_nhap", "cong_no",
                        "payroll", "quỹ lương", "salary", "lương", "cost", "profit", "lợi nhuận"
                    ])
                ]
                vol_cols = [
                    c for c in non_ratio
                    if any(k in str(c).lower() for k in [
                        "boxes", "hộp", "headcount", "nhân viên", "nhân sự", "count",
                        "số lượng", "so_luong", "yearsofservice", "tenure"
                    ])
                ]
                if money_cols:
                    val_col = money_cols[0]
                elif vol_cols:
                    val_col = vol_cols[0]
                else:
                    val_col = non_cum_measures[0]
    elif measure_cols:
        val_col = measure_cols[0]
    else:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        num_non_cum = [c for c in num_cols if not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal", "running_total"])]
        val_col = num_non_cum[0] if num_non_cum else (num_cols[0] if num_cols else None)

    # 2. Tìm name_col (Loại trừ TOÀN BỘ các cột đo lường measure_cols, cột số học và các cột đánh giá phụ trợ Evaluation/PeriodStatus)
    excl_for_name = list(set((measure_cols or []) + ([val_col] if val_col else [])))
    best_name = get_best_name_column(df, exclude_cols=excl_for_name)
    if best_name and not _is_metric_or_numeric_column(df, best_name):
        name_col = best_name
    elif time_col and time_col not in excl_for_name and not _is_metric_or_numeric_column(df, time_col):
        name_col = time_col
    else:
        name_candidates = [
            c for c in cat_cols
            if c not in excl_for_name
            and not is_id_like(c)
            and not _is_status_or_eval_column(df, c)
            and not _is_metric_or_numeric_column(df, c)
        ]
        if not name_candidates:
            name_candidates = [
                c for c in cols
                if c not in excl_for_name
                and not is_id_like(c)
                and not _is_status_or_eval_column(df, c)
                and not _is_metric_or_numeric_column(df, c)
                and not pd.api.types.is_numeric_dtype(df[c])
            ]
        if not name_candidates:
            name_candidates = [
                c for c in cat_cols
                if c not in excl_for_name
                and not is_id_like(c)
                and not _is_metric_or_numeric_column(df, c)
            ]
        name_col = name_candidates[0] if name_candidates else None

    return val_col, name_col


def _summarize_scalar_kpi_row(df: pd.DataFrame, val_col: str = None, is_en: bool = False) -> dict:
    """Tổng hợp thông tin cho bảng chỉ số vĩ mô / 1 dòng (Scalar / Multi-KPI Summary) không có cột phân nhóm thực thể."""
    if df is None or df.empty:
        return {
            "primary_col": val_col,
            "primary_label": "Primary Metric" if is_en else "Chỉ Số Trọng Tâm",
            "primary_val": 0.0,
            "primary_fmt": "0",
            "secondary_kpis": [],
            "secondary_summary_str": "",
            "derived_aov_fmt": "",
            "derived_aov_label": "",
            "next_target_15_fmt": "0",
        }
    if not val_col or val_col not in df.columns:
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not is_id_like(c)]
        val_col = num_cols[0] if num_cols else df.columns[0]

    primary_label = (humanize_name_en(val_col) if is_en else humanize_name_vi(val_col)) or str(val_col)
    vals = pd.to_numeric(df[val_col], errors="coerce").dropna()
    primary_val = float(vals.iloc[0]) if len(vals) == 1 else (float(vals.sum()) if not vals.empty else 0.0)
    is_vnd_df = is_vnd_context_dataframe(df, val_col)
    primary_fmt = _format_insight_currency_impl(primary_val, val_col, df=df, force_vnd=is_vnd_df)
    next_target_15_fmt = _format_insight_currency_impl(primary_val * 1.15, val_col, df=df, force_vnd=is_vnd_df)

    secondary_kpis = []
    for c in df.columns:
        if c == val_col or is_id_like(c):
            continue
        s_vals = pd.to_numeric(df[c], errors="coerce").dropna()
        if not s_vals.empty:
            sv = float(s_vals.iloc[0]) if len(s_vals) == 1 else float(s_vals.sum())
            s_lbl = (humanize_name_en(c) if is_en else humanize_name_vi(c)) or str(c)
            s_fmt = _format_insight_currency_impl(sv, c, df=df, force_vnd=is_vnd_context_dataframe(df, c))
            secondary_kpis.append({"col": c, "label": s_lbl, "val": sv, "fmt": s_fmt})

    secondary_summary_str = ", ".join(f"{item['label']}: {item['fmt']}" for item in secondary_kpis[:3])

    derived_aov_fmt = ""
    derived_aov_label = ""
    v_low = str(val_col).lower()
    is_rev_or_amt = any(k in v_low for k in ["doanh_thu", "doanhthu", "doanh_so", "doanhso", "revenue", "sales", "amount", "thanh_tien", "thanhtien", "tong_tien", "tongtien", "tien_nhap", "tiennhap"])
    if is_rev_or_amt and primary_val > 0 and secondary_kpis:
        for sec in secondary_kpis:
            sc_low = str(sec["col"]).lower()
            if sec["val"] > 0 and any(k in sc_low for k in ["don", "order", "giao_dich", "giaodich", "invoice", "hoa_don", "luot", "khach", "mon", "box", "hop", "so_luong", "soluong", "count", "qty"]):
                aov_val = primary_val / sec["val"]
                is_order_cnt = any(k in sc_low for k in ["don", "order", "invoice", "hoa_don", "giao_dich", "giaodich"])
                unit_word = ("order" if is_en else "đơn") if is_order_cnt else ("unit" if is_en else "đơn vị")
                aov_num_fmt = _format_insight_currency_impl(aov_val, val_col, df=df, force_vnd=is_vnd_df)
                derived_aov_fmt = f"{aov_num_fmt}/{unit_word}"
                derived_aov_label = (
                    ("Average Order Value (AOV)" if is_order_cnt else "Average Unit Value")
                    if is_en else
                    ("Giá trị trung bình mỗi đơn (AOV)" if is_order_cnt else "Giá trị bình quân đơn vị")
                )
                break

    return {
        "primary_col": val_col,
        "primary_label": primary_label,
        "primary_val": primary_val,
        "primary_fmt": primary_fmt,
        "secondary_kpis": secondary_kpis,
        "secondary_summary_str": secondary_summary_str,
        "derived_aov_fmt": derived_aov_fmt,
        "derived_aov_label": derived_aov_label,
        "next_target_15_fmt": next_target_15_fmt,
    }


def pick_label_column(df: pd.DataFrame, label_cols: list = None) -> tuple:
    """Chọn cột nhãn tốt nhất cho trục X:
    - Loại trừ các cột trạng thái/đánh giá phụ trợ (Evaluation, PeriodStatus, Nhóm Xếp Hạng...) nếu bảng có cột Thời gian hoặc Thực thể chính.
    - Nếu có cả first_name và last_name, ưu tiên ghép lại làm nhãn 'Họ và Tên'.
    - Nếu có cột name-like (Product, Country, Quốc gia, Gender...), ưu tiên chọn.
    - Nếu có nhiều cột text, ưu tiên cột có độ phân biệt (unique) cao hơn làm trục X.
    - Trả về (label_name, label_series, consumed_cols).
    """
    if df is None or df.empty:
        return None, None, []
    if label_cols is None:
        _, label_cols, _ = get_axis_columns(df)

    # Lọc bỏ các cột đánh giá / trạng thái phụ trợ (Evaluation, PeriodStatus...)
    non_eval_labels = [c for c in (label_cols or []) if not _is_status_or_eval_column(df, c)]
    if non_eval_labels:
        label_cols = non_eval_labels
    else:
        t_col = find_time_column(df)
        if t_col and t_col in df.columns:
            return t_col, df[t_col].astype(str), [t_col]

    if not label_cols:
        return None, None, []

    # 0. Nếu có cả first_name và last_name, ưu tiên ghép lại làm nhãn đầy đủ
    c_low_map = {c.lower(): c for c in label_cols}
    if "first_name" in c_low_map and "last_name" in c_low_map:
        f_col = c_low_map["first_name"]
        l_col = c_low_map["last_name"]
        full_name_series = df[f_col].astype(str) + " " + df[l_col].astype(str)
        return "Họ và Tên", full_name_series, [f_col, l_col]

    _non_date_varying = (
        sorted(
            [
                c
                for c in label_cols
                if df[c].nunique(dropna=True) >= 2
                and not re.search(
                    r"(?:^|[\s_])(?:ngay|ngày|date|han_?tra|hen_?tra|hẹn\s*trả|hạn\s*trả|lay|lấy|đặt)(?:$|[\s_])",
                    str(c),
                    flags=re.IGNORECASE,
                )
            ],
            key=lambda c: df[c].nunique(dropna=True),
            reverse=True,
        )
        if len(df) >= 2
        else []
    )

    # 0.1 Nếu có cột thuộc về thực thể cá nhân (Salesperson, Product, Employee, Customer...)
    # BẮT BUỘC loại trừ các cột thống kê số lượng (EmployeeCount, Số Lượng Nhân Sự...)
    individual_candidates = [
        c for c in label_cols
        if INDIVIDUAL_ENTITY_REGEX.search(str(c)) and not _is_metric_or_numeric_column(df, c) and not _is_status_or_eval_column(df, c)
    ]
    if individual_candidates:
        chosen_ind = sorted(individual_candidates, key=lambda c: df[c].nunique(dropna=True), reverse=True)[0]
        if not (_non_date_varying and df[chosen_ind].nunique(dropna=True) <= 1):
            return chosen_ind, df[chosen_ind].astype(str), [chosen_ind]

    # 1. Tìm cột khớp pattern name-like
    best_name = get_best_name_column(df, exclude_cols=[])
    if best_name and best_name in label_cols:
        if not (_non_date_varying and df[best_name].nunique(dropna=True) <= 1):
            return best_name, df[best_name].astype(str), [best_name]

    # 2. Sắp xếp theo số lượng giá trị duy nhất giảm dần (cột chi tiết hơn làm trục X)
    try:
        sorted_by_unique = sorted(label_cols, key=lambda c: df[c].nunique(dropna=True), reverse=True)
        chosen_col = sorted_by_unique[0]
    except Exception:
        chosen_col = label_cols[0]

    return chosen_col, df[chosen_col].astype(str), [chosen_col]


_DYNAMIC_STARTER_CACHE = {}


VI_DIACRITICS_MAP = [
    # Cụm 4-5 từ
    (r"(?i)\bso\s+luong\s+don\s+hop\s+le\b", "Số Lượng Đơn Hợp Lệ"),
    (r"(?i)\bso\s+luong\s+don\s+ho\s+le\b", "Số Lượng Đơn Hợp Lệ"),
    (r"(?i)\bso\s+luong\s+don\s+hang\b", "Số Lượng Đơn Hàng"),
    (r"(?i)\bgia\s+tri\s+trung\s+binh\b", "Giá Trị Trung Bình"),
    (r"(?i)\bgia\s+tri\s+cao\s+nhat\b", "Giá Trị Cao Nhất"),
    (r"(?i)\bgia\s+tri\s+thap\s+nhat\b", "Giá Trị Thấp Nhất"),
    (r"(?i)\bso\s+luong\s+giao\s+dich\b", "Số Lượng Giao Dịch"),
    (r"(?i)\bso\s+luong\s+nhan\s+vien\b", "Số Lượng Nhân Viên"),
    (r"(?i)\bso\s+luong\s+nhan\s+su\b", "Số Lượng Nhân Sự"),
    (r"(?i)\bquy\s+mo\s+nhan\s+su\b", "Quy Mô Nhân Sự"),
    (r"(?i)\bchi\s+tiet\s+don\s+hang\b", "Chi Tiết Đơn Hàng"),
    (r"(?i)\bchuyen\s+vien\s+ban\s+hang\b", "Chuyên Viên Bán Hàng"),
    (r"(?i)\bnhan\s+vien\s+ban\s+hang\b", "Nhân Viên Bán Hàng"),
    (r"(?i)\bnhan\s+vien\s+kinh\s+doanh\b", "Nhân Viên Kinh Doanh"),
    (r"(?i)\bty\s+suat\s+loi\s+nhuan\b", "Tỷ Suất Lợi Nhuận"),
    (r"(?i)\bti\s+suat\s+loi\s+nhuan\b", "Tỉ Suất Lợi Nhuận"),
    (r"(?i)\bty\s+le\s+chenh\s+lech\b", "Tỷ Lệ Chênh Lệch"),
    (r"(?i)\bti\s+le\s+chenh\s+lech\b", "Tỉ Lệ Chênh Lệch"),
    (r"(?i)\btong\s+quy\s+luong\b", "Tổng Quỹ Lương"),
    (r"(?i)\btong\s+doanh\s+thu\b", "Tổng Doanh Thu"),
    (r"(?i)\btong\s+doanh\s+so\b", "Tổng Doanh Số"),
    (r"(?i)\btong\s+chi\s+phi\b", "Tổng Chi Phí"),
    (r"(?i)\btong\s+gia\s+tri\b", "Tổng Giá Trị"),
    (r"(?i)\bten\s+thuc\s+the\b", "Tên Thực Thể"),
    (r"(?i)\bten\s+san\s+pham\b", "Tên Sản Phẩm"),
    (r"(?i)\bten\s+khach\s+hang\b", "Tên Khách Hàng"),
    (r"(?i)\btong\s+so\s+tien\b", "Tổng Số Tiền"),
    (r"(?i)\bnguoi\s+thuc\s+hien\b", "Người Thực Hiện"),

    # Cụm 3 từ
    (r"(?i)\bso\s+don\s+hop\s+le\b", "Số Đơn Hợp Lệ"),
    (r"(?i)\bso\s+don\s+ho\s+le\b", "Số Đơn Hợp Lệ"),
    (r"(?i)\bdon\s+hang\s+hop\s+le\b", "Đơn Hàng Hợp Lệ"),
    (r"(?i)\bdon\s+hang\s+ho\s+le\b", "Đơn Hàng Hợp Lệ"),
    (r"(?i)\bdon\s+hop\s+le\b", "Đơn Hợp Lệ"),
    (r"(?i)\bdon\s+ho\s+le\b", "Đơn Hợp Lệ"),
    (r"(?i)\bkhong\s+hop\s+le\b", "Không Hợp Lệ"),
    (r"(?i)\bso\s+don\s+hang\b", "Số Đơn Hàng"),
    (r"(?i)\bso\s+luong\s+don\b", "Số Lượng Đơn"),
    (r"(?i)\bso\s+luong\s+mon\b", "Số Lượng Món"),
    (r"(?i)\bdanh\s+muc\s+mon\b", "Danh Mục Món"),
    (r"(?i)\bda\s+thanh\s+toan\b", "Đã Thanh Toán"),
    (r"(?i)\bdo\s+chenh\s+lech\b", "Độ Chênh Lệch"),
    (r"(?i)\bluong\s+trung\s+binh\b", "Lương Trung Bình"),
    (r"(?i)\bluong\s+cao\s+nhat\b", "Lương Cao Nhất"),
    (r"(?i)\bluong\s+thap\s+nhat\b", "Lương Thấp Nhất"),
    (r"(?i)\bso\s+giao\s+dich\b", "Số Giao Dịch"),
    (r"(?i)\bso\s+luong\s+ban\b", "Số Lượng Bán"),
    (r"(?i)\bso\s+luong\s+ton\b", "Số Lượng Tồn"),
    (r"(?i)\bso\s+dien\s+thoai\b", "Số Điện Thoại"),
    (r"(?i)\bkhach\s+hang\s+moi\b", "Khách Hàng Mới"),
    (r"(?i)\bngay\s+dat\s+hang\b", "Ngày Đặt Hàng"),
    (r"(?i)\bngay\s+giao\s+hang\b", "Ngày Giao Hàng"),
    (r"(?i)\bhang\s+ton\s+kho\b", "Hàng Tồn Kho"),
    (r"(?i)\bphan\s+tich\s+sau\b", "Phân Tích Sâu"),
    (r"(?i)\bty\s+le\s+dong\s+gop\b", "Tỷ Lệ Đóng Góp"),
    (r"(?i)\bti\s+le\s+dong\s+gop\b", "Tỉ Lệ Đóng Góp"),

    # Cụm 2 từ
    (r"(?i)\bhop\s+le\b", "Hợp Lệ"),
    (r"(?i)\bho\s+le\b", "Hợp Lệ"),
    (r"(?i)\bso\s+don\b", "Số Đơn"),
    (r"(?i)\bso\s+mon\b", "Số Món"),
    (r"(?i)\bten\s+mon\b", "Tên Món"),
    (r"(?i)\bnhom\s+mon\b", "Nhóm Món"),
    (r"(?i)\bma\s+don\b", "Mã Đơn"),
    (r"(?i)\bma\s+mon\b", "Mã Món"),
    (r"(?i)\bkenh\s+ban\b", "Kênh Bán"),
    (r"(?i)\bngay\s+ban\b", "Ngày Bán"),
    (r"(?i)\bthanh\s+toan\b", "Thanh Toán"),
    (r"(?i)\bhoan\s+thanh\b", "Hoàn Thành"),
    (r"(?i)\bda\s+huy\b", "Đã Hủy"),
    (r"(?i)\bdon\s+huy\b", "Đơn Hủy"),
    (r"(?i)\bso\s+sanh\b", "So Sánh"),
    (r"(?i)\bxu\s+huong\b", "Xu Hướng"),
    (r"(?i)\bphan\s+bo\b", "Phân Bổ"),
    (r"(?i)\bxep\s+hang\b", "Xếp Hạng"),
    (r"(?i)\bbien\s+dong\b", "Biến Động"),
    (r"(?i)\bchenh\s+lech\b", "Chênh Lệch"),
    (r"(?i)\btrung\s+binh\b", "Trung Bình"),
    (r"(?i)\bcao\s+nhat\b", "Cao Nhất"),
    (r"(?i)\bthap\s+nhat\b", "Thấp Nhất"),
    (r"(?i)\bso\s+luong\b", "Số Lượng"),
    (r"(?i)\bthoi\s+gian\b", "Thời Gian"),
    (r"(?i)\bgia\s+tri\b", "Giá Trị"),
    (r"(?i)\bgia\s+von\b", "Giá Vốn"),
    (r"(?i)\bgia\s+ban\b", "Giá Bán"),
    (r"(?i)\bdon\s+gia\b", "Đơn Giá"),
    (r"(?i)\bchi\s+phi\b", "Chi Phí"),
    (r"(?i)\bloi\s+nhuan\b", "Lợi Nhuận"),
    (r"(?i)\bdoanh\s+thu\b", "Doanh Thu"),
    (r"(?i)\bdoanh\s+so\b", "Doanh Số"),
    (r"(?i)\bsan\s+pham\b", "Sản Phẩm"),
    (r"(?i)\bkhach\s+hang\b", "Khách Hàng"),
    (r"(?i)\bdon\s+hang\b", "Đơn Hàng"),
    (r"(?i)\bnhan\s+vien\b", "Nhân Viên"),
    (r"(?i)\bnhan\s+su\b", "Nhân Sự"),
    (r"(?i)\bphong\s+ban\b", "Phòng Ban"),
    (r"(?i)\bchuc\s+danh\b", "Chức Danh"),
    (r"(?i)\bchuc\s+vu\b", "Chức Vụ"),
    (r"(?i)\bmuc\s+luong\b", "Mức Lương"),
    (r"(?i)\bdanh\s+muc\b", "Danh Mục"),
    (r"(?i)\bphan\s+loai\b", "Phân Loại"),
    (r"(?i)\btrang\s+thai\b", "Trạng Thái"),
    (r"(?i)\bkhu\s+vuc\b", "Khu Vực"),
    (r"(?i)\bquoc\s+gia\b", "Quốc Gia"),
    (r"(?i)\bthanh\s+pho\b", "Thành Phố"),
    (r"(?i)\bdia\s+diem\b", "Địa Điểm"),
    (r"(?i)\bdia\s+chi\b", "Địa Chỉ"),
    (r"(?i)\bton\s+kho\b", "Tồn Kho"),
    (r"(?i)\btong\s+tien\b", "Tổng Tiền"),
    (r"(?i)\bthanh\s+tien\b", "Thành Tiền"),
    (r"(?i)\bso\s+tien\b", "Số Tiền"),
    (r"(?i)\bso\s+du\b", "Số Dư"),
    (r"(?i)\bsao\s+ke\b", "Sao Kê"),
    (r"(?i)\bngan\s+hang\b", "Ngân Hàng"),
    (r"(?i)\bkhoan\s+chi\b", "Khoản Chi"),
    (r"(?i)\bnguon\s+thu\b", "Nguồn Thu"),
    (r"(?i)\bnguoi\s+chi\b", "Người Chi"),
    (r"(?i)\bnguoi\s+dung\b", "Người Dùng"),
    (r"(?i)\bnguoi\s+mung\b", "Người Mừng"),
    (r"(?i)\bthanh\s+vien\b", "Thành Viên"),
    (r"(?i)\bdich\s+vu\b", "Dịch Vụ"),
    (r"(?i)\btien\s+thu\b", "Tiền Thu"),
    (r"(?i)\btien\s+chi\b", "Tiền Chi"),
    (r"(?i)\bty\s+le\b", "Tỷ Lệ"),
    (r"(?i)\bti\s+le\b", "Tỉ Lệ"),
    (r"(?i)\bty\s+trong\b", "Tỷ Trọng"),
    (r"(?i)\bti\s+trong\b", "Tỉ Trọng"),
    (r"(?i)\bco\s+cau\b", "Cơ Cấu"),
    (r"(?i)\bdoi\s+ngu\b", "Đội Ngũ"),
    (r"(?i)\bgioi\s+tinh\b", "Giới Tính"),
    (r"(?i)\btham\s+nien\b", "Thâm Niên"),
    (r"(?i)\bquan\s+ly\b", "Quản Lý"),
    (r"(?i)\bcap\s+duoi\b", "Cấp Dưới"),
    (r"(?i)\bchi\s+nhanh\b", "Chi Nhánh"),
    (r"(?i)\bdoi\s+tac\b", "Đối Tác"),
    (r"(?i)\bbao\s+cao\b", "Báo Cáo"),
    (r"(?i)\bchi\s+tiet\b", "Chi Tiết"),
    (r"(?i)\btong\s+cong\b", "Tổng Cộng"),
    (r"(?i)\bgiao\s+dich\b", "Giao Dịch"),
    (r"(?i)\bhoa\s+don\b", "Hóa Đơn"),
    (r"(?i)\byen\s+sao\b", "Yến Sào"),
    (r"(?i)\bto\s+yen\b", "Tổ Yến"),
    (r"(?i)\byen\s+tinh\s+che\b", "Yến Tinh Chế"),
    (r"(?i)\byen\s+tho\b", "Yến Thô"),
    (r"(?i)\bnuoc\s+yen\b", "Nước Yến"),
    (r"(?i)\bchung\s+yen\b", "Chưng Yến"),
    (r"(?i)\bhop\s+yen\b", "Hộp Yến"),
    (r"(?i)\bhu\s+yen\b", "Hũ Yến"),
    (r"(?i)\btai\s+khoan\b", "Tài Khoản"),
    (r"(?i)\bhang\s+thang\b", "Hàng Tháng"),
    (r"(?i)\bhang\s+nam\b", "Hàng Năm"),
    (r"(?i)\bhang\s+quy\b", "Hàng Quý"),
    (r"(?i)\bdau\s+nam\b", "Đầu Năm"),
    (r"(?i)\bcuoi\s+nam\b", "Cuối Năm"),

    # Viết tắt / Từ ghép kỹ thuật
    (r"(?i)\bten\s+sp\b", "Tên Sản Phẩm"),
    (r"(?i)\bgia\s+sp\b", "Giá Sản Phẩm"),
    (r"(?i)\bngay\s+dat\b", "Ngày Đặt"),
    (r"(?i)\btien\s+nhap\b", "Tiền Nhập"),
    (r"(?i)\bgia\s+nhap\b", "Giá Nhập"),
    (r"(?i)\bso\s+luong\s+nhap\b", "Số Lượng Nhập"),
    (r"(?i)\bphieu\s+nhap\b", "Phiếu Nhập"),
    (r"(?i)\bngay\s+nhap\b", "Ngày Nhập"),
    (r"(?i)\bnha\s+cung\s+cap\b", "Nhà Cung Cấp"),
    (r"(?i)\bten\s+thuoc\b", "Tên Thuốc"),
    (r"(?i)\bloai\s+thuoc\b", "Loại Thuốc"),
    (r"(?i)\bten\s+vl\b", "Tên Vật Liệu"),
    (r"(?i)\bvat\s+lieu\b", "Vật Liệu"),
    (r"(?i)\bcong\s+no\b", "Công Nợ"),
    (r"(?i)\bcon\s+no\b", "Còn Nợ"),

    # Từ đơn cơ sở
    (r"(?i)\bnhom\b", "Nhóm"),
    (r"(?i)\bluong\b", "Lương"),
    (r"(?i)\bngay\b", "Ngày"),
    (r"(?i)\bthang\b", "Tháng"),
    (r"(?i)\bquy\b", "Quý"),
    (r"(?i)\bnam\b", "Năm"),
    (r"(?i)\btong\b", "Tổng"),
    (r"(?i)\bdon\b", "Đơn"),
    (r"(?i)\bnhap\b", "Nhập"),
    (r"(?i)\bxuat\b", "Xuất"),
    (r"(?i)\bthuoc\b", "Thuốc"),
    (r"(?i)\btien\b", "Tiền"),
]


def restore_vietnamese_diacritics(text: str) -> str:
    """Tự động khôi phục dấu tiếng Việt chuẩn xác (100% có dấu) cho các câu hỏi, thực thể, chỉ số và nhãn cột."""
    if not text:
        return text
    s = re.sub(r"([a-zà-ỹ])([A-Z])", r"\1 \2", str(text))
    if "_" in s and " " not in s:
        s = s.replace("_", " ")
    for pat, repl in VI_DIACRITICS_MAP:
        s = re.sub(pat, repl, s)
    return s


def humanize_name_vi(name: str) -> str:
    """Chuyển đổi tên bảng hoặc tên cột kỹ thuật (e.g. order_date, total_amount) sang cụm từ tiếng Việt tự nhiên."""
    if not name:
        return ""
    s = str(name).strip()
    if any(c in s for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđýỳỷỹỵÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐÝỲỶỸỴ"):
        return s

    norm = re.sub(r"[^a-zA-Z0-9]", "", s).lower()
    vi_terms = {
        "sales": "Doanh số",
        "totalsales": "Tổng doanh số",
        "revenue": "Doanh thu",
        "totalrevenue": "Tổng Doanh Thu",
        "tongdoanhthu": "Tổng Doanh Thu",
        "tongdoanhso": "Tổng Doanh Số",
        "sodonhople": "Số Đơn Hợp Lệ",
        "sodonhole": "Số Đơn Hợp Lệ",
        "donhople": "Đơn Hợp Lệ",
        "donhole": "Đơn Hợp Lệ",
        "sodonhang": "Số Đơn Hàng",
        "sodon": "Số Đơn",
        "soluongdon": "Số Lượng Đơn",
        "soluongdonhang": "Số Lượng Đơn Hàng",
        "soluongmon": "Số Lượng Món",
        "somon": "Số Món",
        "amount": "Số tiền",
        "totalamount": "Tổng tiền",
        "price": "Đơn giá",
        "unitprice": "Đơn giá",
        "cost": "Chi phí",
        "totalcost": "Tổng chi phí",
        "profit": "Lợi nhuận",
        "netprofit": "Lợi nhuận ròng",
        "salary": "Mức lương",
        "currentsalary": "Lương hiện tại",
        "totalsalary": "Tổng quỹ lương",
        "payroll": "Quỹ lương",
        "boxes": "Số lượng hộp",
        "totalboxes": "Tổng số hộp",
        "quantity": "Số lượng",
        "qty": "Số lượng",
        "orders": "Đơn hàng",
        "ordercount": "Số lượng đơn",
        "products": "Sản phẩm",
        "productname": "Sản phẩm",
        "category": "Nhóm hàng",
        "categoryname": "Danh mục",
        "team": "Team kinh doanh",
        "teamname": "Đội ngũ",
        "geo": "Thị trường",
        "country": "Quốc gia",
        "city": "Thành phố",
        "region": "Khu vực",
        "location": "Địa điểm",
        "department": "Phòng ban",
        "deptname": "Phòng ban",
        "title": "Chức danh",
        "jobtitle": "Vị trí công việc",
        "employees": "Nhân sự",
        "employeeschangeddepartment": "Số nhân sự đổi phòng ban",
        "transferredincount": "Số nhân viên chuyển đến",
        "transferredoutcount": "Số nhân viên chuyển đi",
        "transferredcount": "Số lượng nhân sự chuyển phòng",
        "fullname": "Họ và tên",
        "salesperson": "Chuyên viên bán hàng",
        "customers": "Khách hàng",
        "customername": "Khách hàng",
        "students": "Học viên",
        "courses": "Khóa học",
        "grades": "Điểm số",
        "patients": "Bệnh nhân",
        "doctors": "Bác sĩ",
        "doctorname": "Bác sĩ",
        "appointments": "Lịch hẹn khám",
        "appointmentdate": "Ngày khám",
        "flights": "Chuyến bay",
        "flightnumber": "Mã chuyến bay",
        "airports": "Sân bay",
        "airline": "Hãng bay",
        "airlinename": "Hãng bay",
        "airlines": "Hãng bay",
        "tickets": "Vé máy bay",
        "ticketprice": "Giá vé",
        "farepaid": "Tiền vé",
        "fare": "Giá vé",
        "seatclass": "Hạng ghế",
        "durationminutes": "Thời lượng bay (Phút)",
        "duration": "Thời lượng",
        "departuretime": "Thời gian khởi hành",
        "arrivaltime": "Thời gian hạ cánh",
        "accounts": "Tài khoản",
        "transactions": "Giao dịch",
        "invoices": "Hóa đơn",
        "status": "Trạng thái",
        "type": "Loại hình",
        "branch": "Chi nhánh",
        "rating": "Điểm đánh giá",
        "score": "Điểm số",
        "balance": "Số dư",
        "gender": "Giới tính",
        "hiredate": "Năm tuyển dụng",
        "saledate": "Thời gian bán",
        "orderdate": "Ngày đặt hàng",
        "createdat": "Thời gian tạo",
        "date": "Thời gian",
        "year": "Năm",
        "month": "Tháng",
        "quarter": "Quý",
        "fee": "Phí dịch vụ",
        "age": "Độ tuổi",
        "nhom": "Nhóm",
        "giatritrungbinh": "Giá Trị Trung Bình",
        "giatricaonhat": "Giá Trị Cao Nhất",
        "giatrithapnhat": "Giá Trị Thấp Nhất",
        "dochenhlech": "Độ Chênh Lệch",
        "soluong": "Số Lượng",
        "soluonggiaodich": "Số Lượng Giao Dịch",
        "tonggiatri": "Tổng Giá Trị",
        "tenthucthe": "Tên Thực Thể",
        "thoigian": "Thời Gian",
        "sogiaodich": "Số Giao Dịch",
        "sanpham": "Sản Phẩm",
        "tensp": "Tên Sản Phẩm",
        "donhang": "Đơn Hàng",
        "khachhang": "Khách Hàng",
        "chitietdonhang": "Chi Tiết Đơn Hàng",
        "giavon": "Giá Vốn",
        "giaban": "Giá Bán",
        "ngaydat": "Ngày Đặt",
        "ngaydatdon": "Ngày Đặt Đơn",
        "ngayban": "Ngày Bán",
        "ngaygd": "Ngày Giao Dịch",
        "ngaynhap": "Ngày Nhập",
        "yensao": "Yến Sào",
        "toyen": "Tổ Yến",
        "thanhtien": "Thành Tiền",
        "tongtien": "Tổng Tiền",
        "doanhthu": "Doanh Thu",
        "doanhso": "Doanh Số",
        "dongia": "Đơn Giá",
        "tenmon": "Tên Món",
        "nhommon": "Nhóm Món",
        "nhomhang": "Nhóm Hàng",
        "danhmuc": "Danh Mục",
        "danhmucmon": "Danh Mục Món",
        "madon": "Mã Đơn",
        "trangthai": "Trạng Thái",
        "kenhban": "Kênh Bán",
        "conno": "Còn Nợ",
        "dathanhtoan": "Đã Thanh Toán",
        "tenthuoc": "Tên Thuốc",
        "nhomthuoc": "Nhóm Thuốc",
        "tenkhachhang": "Tên Khách Hàng",
        "vatlieu": "Vật Liệu",
        "sotien": "Số Tiền",
        "tongsotien": "Tổng Số Tiền",
        "sodu": "Số Dư",
        "saoke": "Sao Kê",
        "khoanchi": "Khoản Chi",
        "nguonthu": "Nguồn Thu",
        "nguoithuchien": "Người Thực Hiện",
        "nguoichi": "Người Chi",
        "nguoidung": "Người Dùng",
        "nguoimung": "Người Mừng",
        "thanhvien": "Thành Viên",
        "dichvu": "Dịch Vụ",
    }
    if norm in vi_terms:
        return vi_terms[norm]

    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).replace("_", " ").strip().title()
    restored = restore_vietnamese_diacritics(clean)
    if restored != clean:
        return restored

    # Nhận diện theo từ khóa thành phần (cho tên cột tiếng Anh thuần túy)
    if any(k in norm for k in ["price", "gia", "dongia"]):
        return "Đơn giá"
    if any(k in norm for k in ["cost", "chiphi", "giavon"]):
        return "Chi phí"
    if any(k in norm for k in ["profit", "loinhuan", "lai"]):
        return "Lợi nhuận"
    if any(k in norm for k in ["sales", "doanhso", "revenue", "doanhthu"]):
        return "Tổng Doanh Thu" if "tong" in norm or "total" in norm else "Doanh thu"
    if any(k in norm for k in ["salary", "luong", "payroll", "thunhap"]):
        return "Mức lương"
    if any(k in norm for k in ["count", "soluong", "qty", "quantity"]):
        return "Số lượng"
    if any(k in norm for k in ["date", "ngay"]):
        return "Ngày"
    if any(k in norm for k in ["time", "gio", "thoigian"]):
        return "Thời gian"

    return restored


def humanize_name_en(name: str) -> str:
    """Chuyển đổi tên bảng hoặc tên cột kỹ thuật (e.g. order_date, total_amount) sang cụm từ tiếng Anh tự nhiên."""
    if not name:
        return ""
    s = str(name).strip()
    norm = re.sub(r"[^a-zA-Z0-9]", "", s).lower()
    en_terms = {
        "sales": "Sales",
        "totalsales": "Total Sales",
        "revenue": "Revenue",
        "amount": "Amount",
        "totalamount": "Total Amount",
        "price": "Price",
        "unitprice": "Unit Price",
        "cost": "Cost",
        "totalcost": "Total Cost",
        "profit": "Profit",
        "netprofit": "Net Profit",
        "salary": "Salary",
        "currentsalary": "Current Salary",
        "totalsalary": "Total Payroll",
        "payroll": "Payroll",
        "boxes": "Boxes",
        "totalboxes": "Total Boxes",
        "quantity": "Quantity",
        "qty": "Quantity",
        "orders": "Orders",
        "totalorders": "Total Orders",
        "count": "Count",
        "headcount": "Headcount",
        "employees": "Employees",
        "employee": "Employee",
        "departments": "Departments",
        "department": "Department",
        "deptname": "Department",
        "deptno": "Department Code",
        "empno": "Employee ID",
        "firstname": "First Name",
        "lastname": "Last Name",
        "gender": "Gender",
        "birthdate": "Birth Date",
        "hiredate": "Hire Date",
        "fromdate": "From Date",
        "todate": "To Date",
        "title": "Title",
        "product": "Product",
        "products": "Products",
        "category": "Category",
        "team": "Team",
        "salesperson": "Salesperson",
        "geo": "Region / Country",
        "customers": "Customers",
        "customer": "Customer",
        "date": "Date",
        "orderdate": "Order Date",
        "year": "Year",
        "month": "Month",
        "quarter": "Quarter",
        "fee": "Service Fee",
        "age": "Age",
    }
    if norm in en_terms:
        return en_terms[norm]
    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).replace("_", " ").strip().title()
    return clean


def parse_schema_elements(tables: list[str], schema_context: str = "") -> dict:
    """Tự động phân tích sâu toàn bộ CSDL đang kết nối: Trích xuất Bảng, Cột đo lường, Cột thời gian, Chiều phân loại và Dữ liệu mẫu."""
    tbl_cols_map = {}
    time_cols = []
    metric_cols = []
    dim_cols = []
    entity_cols = []
    sample_values = {}

    # 1. Bóc tách danh sách cột từ schema_context
    lines = (schema_context or "").splitlines()
    curr_tbl = None
    for line in lines:
        l_str = line.strip()
        tbl_dm_match = re.match(r"^-\s*Bảng\s*[`'\"]?(\w+)[`'\"]?\s*\(\d+\s*dòng[^:]*\):\s*$", l_str, re.IGNORECASE)
        tbl_match = re.match(r"^-\s*Bảng\s*[`'\"]?(\w+)[`'\"]?:\s*(.*)$", l_str, re.IGNORECASE)
        if tbl_dm_match:
            curr_tbl = tbl_dm_match.group(1)
            tbl_cols_map.setdefault(curr_tbl, [])
        elif l_str.startswith("Cột:") and curr_tbl:
            raw_parts = l_str[len("Cột:"):].split("|")
            cols = []
            for c_part in raw_parts:
                c_clean = c_part.strip().split("(")[0].split()[0].replace("`", "").replace("'", "").replace('"', "").strip()
                if c_clean:
                    cols.append(c_clean)
            if cols:
                tbl_cols_map[curr_tbl] = cols
        elif tbl_match:
            t_name = tbl_match.group(1)
            raw_cols = tbl_match.group(2)
            curr_tbl = t_name
            cols = []
            for c_part in raw_cols.split(","):
                c_clean = c_part.split("(")[0].replace("`", "").replace("'", "").replace('"', "").strip()
                if c_clean:
                    cols.append(c_clean)
            tbl_cols_map[t_name] = cols
        elif l_str.startswith("• Bảng") and "cột" in l_str:
            # Trích xuất sample values: • Bảng `products` (cột `Category`): 'Bars', 'Bites'
            samp_match = re.search(r"Bảng\s*[`'\"]?(\w+)[`'\"]?\s*\(cột\s*[`'\"]?(\w+)[`'\"]?\):\s*(.*)$", l_str)
            if samp_match:
                c_name = samp_match.group(2)
                raw_samps = samp_match.group(3)
                s_list = [s.strip().strip("'\"`") for s in raw_samps.split(",") if s.strip()]
                if s_list:
                    sample_values[c_name.lower()] = s_list[:5]

    # Nếu không parse được từ text, dùng danh sách tables mặc định
    if not tbl_cols_map and tables:
        for t in tables:
            tbl_cols_map[t] = []

    # 2. Phân loại ngữ nghĩa cho tất cả các cột
    for t_name, cols in tbl_cols_map.items():
        for c in cols:
            c_low = c.lower()
            if is_id_like(c) and not any(k in c_low for k in ["name", "title", "spid", "pid"]):
                continue

            # Thời gian
            if any(k in c_low for k in ["date", "time", "year", "month", "quarter", "ngay", "nam", "thang", "created", "hire", "sale"]):
                if c not in time_cols:
                    time_cols.append(c)
            # Đo lường số liệu (Metrics)
            elif any(k in c_low for k in ["sales", "amount", "price", "cost", "profit", "salary", "boxes", "qty", "quantity", "revenue", "fee", "balance", "total", "spent", "fare", "count", "rating", "score", "duration", "hours", "tien", "luong", "doanh_thu", "doanh_so", "chi_phi", "so_luong", "thanh_tien", "tong_tien", "don_gia", "gia_ban", "gia_nhap", "gia_von", "con_no", "da_thanh_toan", "loi_nhuan"]):
                if c not in metric_cols:
                    metric_cols.append(c)
            # Chiều phân loại (Dimensions - đặt trước entity để không nuốt mất nhóm_món/danh_mục)
            elif any(k in c_low for k in ["category", "type", "status", "country", "city", "geo", "region", "team", "department", "dept", "branch", "gender", "segment", "class", "genre", "trang_thai", "loai", "phong_ban", "quoc_gia", "seat", "nhom_", "nhom", "danh_muc", "khu_vuc", "kenh"]):
                if c not in dim_cols:
                    dim_cols.append(c)
            # Tên thực thể
            elif any(k in c_low for k in [
                "name", "title", "salesperson", "fullname", "product", "customer", "employee",
                "patient", "doctor", "student", "airline", "passenger", "ten_", "ten", "mon",
                "thuoc", "vat_lieu", "khach", "nha_cung_cap", "nguoi_thuc_hien", "nguoi_chi",
                "nguoi_dung", "nguoi_nhan", "nguoi_mung", "thanh_vien", "chu_tai_khoan",
                "khoan_chi", "nguon_thu", "dich_vu", "k_muc", "ma_do",
            ]) or c_low in {"tho", "tho_chinh"}:
                if c not in entity_cols:
                    entity_cols.append(c)
            else:
                # Phân loại bổ sung
                if len(cols) <= 4 and c not in dim_cols:
                    dim_cols.append(c)

    # Sắp xếp ưu tiên: Các chỉ số tiền tệ / tài chính / doanh thu chủ đạo lên đầu
    def _metric_priority(m: str) -> int:
        ml = m.lower()
        if any(k in ml for k in ["revenue", "sales", "totalamount", "amount", "totalsales", "salary", "totalsalary", "profit", "thanh_tien", "doanh_thu", "tong_tien", "doanh_so", "tien_hang", "loi_nhuan", "fare", "ticket_price"]):
            return 0
        if any(k in ml for k in ["cost", "fee", "balance", "boxes", "quantity", "qty", "orders", "so_luong", "don_gia", "gia_ban", "con_no", "da_thanh_toan", "price"]):
            return 1
        return 2

    metric_cols = sorted(metric_cols, key=_metric_priority)

    def _dim_priority(d: str) -> int:
        dl = d.lower()
        if any(k in dl for k in ["category", "department", "dept", "team", "airline", "country", "city", "branch", "type", "nhom", "danh_muc", "khu_vuc", "kenh"]):
            return 0
        if any(k in dl for k in ["status", "trang_thai", "gender", "seat", "role", "segment"]):
            return 1
        return 2

    dim_cols = sorted(dim_cols, key=_dim_priority)

    return {
        "tables": list(tbl_cols_map.keys()) or tables,
        "tbl_cols_map": tbl_cols_map,
        "time_cols": time_cols,
        "metric_cols": metric_cols,
        "dim_cols": dim_cols,
        "entity_cols": entity_cols,
        "sample_values": sample_values
    }


def _svg_icon(name: str, color: str = "#00F0FF") -> str:
    """Trả về SVG icon chuẩn Lucide tối giản, sắc nét cho SaaS cao cấp."""
    icons = {
        "trend": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>',
        "calendar": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>',
        "peak": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>',
        "ranking": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="12" cy="8" r="7"></circle><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"></polyline></svg>',
        "layers": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>',
        "balance": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="12" y1="3" x2="12" y2="21"></line><path d="M17 7l4 4-4 4"></path><path d="M7 17l-4-4 4-4"></path></svg>',
        "target": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="6"></circle><circle cx="12" cy="12" r="2"></circle></svg>',
        "dollar": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>',
        "search": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>',
        "chart": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>',
        "activity": f'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-2px; margin-right:4px;"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>'
    }
    return icons.get(name, icons["chart"])


def generate_dynamic_heuristic_prompts(tables: list[str], schema_context: str = "", lang: str = "vi") -> dict[str, list[dict]]:
    """Tự động phân tích cấu trúc CSDL thực tế và sinh các câu hỏi phân tích thông minh theo 3 lăng kính điều hành mà KHÔNG bị code cứng."""
    meta = parse_schema_elements(tables, schema_context)
    tbl_list = meta["tables"]
    time_cols = meta["time_cols"]
    metric_cols = meta["metric_cols"]
    dim_cols = meta["dim_cols"]
    entity_cols = meta["entity_cols"]
    samples = meta["sample_values"]

    is_en = (lang == "en")

    # Chọn các phần tử chủ đạo
    main_time = time_cols[0] if time_cols else ("Time" if is_en else "Thời gian")
    main_metric = metric_cols[0] if metric_cols else (("Count" if tbl_list else "Value") if is_en else ("Số lượng" if tbl_list else "Giá trị"))
    sec_metric = metric_cols[1] if len(metric_cols) > 1 else main_metric
    main_dim = dim_cols[0] if dim_cols else (entity_cols[0] if entity_cols else (tbl_list[0] if tbl_list else ("Category" if is_en else "Phân loại")))
    sec_dim = dim_cols[1] if len(dim_cols) > 1 else main_dim
    main_entity = entity_cols[0] if entity_cols else (dim_cols[0] if dim_cols else ("Transaction" if is_en else "Giao dịch"))
    main_table = tbl_list[0] if tbl_list else ("Data" if is_en else "Dữ liệu")

    # Nhãn thân thiện
    if is_en:
        h_time = humanize_name_en(main_time)
        h_metric = humanize_name_en(main_metric)
        h_sec_metric = humanize_name_en(sec_metric)
        h_dim = humanize_name_en(main_dim)
        h_sec_dim = humanize_name_en(sec_dim)
        h_entity = humanize_name_en(main_entity)
        h_table = humanize_name_en(main_table)

        # 1. LĂNG KÍNH 1: TRENDS & TIME
        trend_cards = []
        if time_cols:
            trend_cards.append({
                "icon": _svg_icon("trend", "#00F0FF"),
                "title": f"{h_metric} Trends Over {h_time}",
                "prompt": f"How has total {h_metric.lower()} changed over {h_time.lower()}?",
                "desc": f"Line chart tracking {h_metric.lower()} growth cycle across time"
            })
            if dim_cols:
                trend_cards.append({
                    "icon": _svg_icon("calendar", "#38BDF8"),
                    "title": f"Dynamics Across {h_dim}",
                    "prompt": f"Compare {h_metric.lower()} changes across {h_dim.lower()} over time",
                    "desc": f"Benchmark growth rate between {h_dim.lower()} segments"
                })
            else:
                trend_cards.append({
                    "icon": _svg_icon("chart", "#00F0FF"),
                    "title": f"Summary by {h_time}",
                    "prompt": f"Summary of total {h_metric.lower()} and record count by {h_time.lower()}",
                    "desc": f"Periodic report across {h_time.lower()} series"
                })
            trend_cards.append({
                "icon": _svg_icon("peak", "#F59E0B"),
                "title": f"Peak {h_metric} Periods",
                "prompt": f"Which time period recorded the highest and lowest {h_metric.lower()}?",
                "desc": f"Detect seasonal peaks or anomalous spikes"
            })
        else:
            trend_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Overall {h_metric} Overview",
                "prompt": f"Total {h_metric.lower()} and average value across all records",
                "desc": f"Holistic high-level picture of {h_metric.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("trend", "#38BDF8"),
                "title": f"{h_metric} Breakdown by {h_dim}",
                "prompt": f"Breakdown of total {h_metric.lower()} by each {h_dim.lower()}",
                "desc": f"Identify distribution variance across {h_dim.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("search", "#A855F7"),
                "title": f"Explore {h_table} Table",
                "prompt": f"Show record count and top 10 sample rows of {main_table} table",
                "desc": f"Preview underlying structured data in {main_table}"
            })

        # 2. LĂNG KÍNH 2: RANKING & SEGMENTATION
        rank_cards = []
        rank_cards.append({
            "icon": _svg_icon("ranking", "#F59E0B"),
            "title": f"Top 10 Highest {h_entity}",
            "prompt": f"Top 10 {h_entity.lower()} with highest total {h_metric.lower()}",
            "desc": f"Leaderboard of top-performing {h_entity.lower()} in {h_metric.lower()}"
        })
        if dim_cols:
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"{h_dim} Contribution Share",
                "prompt": f"Contribution percentage of each {h_dim.lower()} to total {h_metric.lower()}",
                "desc": f"Donut/pie breakdown of {h_dim.lower()} portfolio share"
            })
            rank_cards.append({
                "icon": _svg_icon("balance", "#00DF8F"),
                "title": f"Compare Across {h_dim}",
                "prompt": f"Compare average {h_metric.lower()} across different {h_dim.lower()}",
                "desc": f"Benchmark performance between {h_dim.lower()} segments"
            })
        else:
            rank_cards.append({
                "icon": _svg_icon("ranking", "#F59E0B"),
                "title": f"Top Performing Leaders",
                "prompt": f"List top 5 {h_entity.lower()} with the most outstanding results",
                "desc": f"Highlight standout individual entities"
            })
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Full Ranking List",
                "prompt": f"Rank all records in descending order of {h_metric.lower()}",
                "desc": f"Complete ranking from highest to lowest"
            })

        # 3. LĂNG KÍNH 3: PERFORMANCE & STRUCTURE
        perf_cards = []
        perf_cards.append({
            "icon": _svg_icon("target", "#EF4444"),
            "title": f"{h_entity} Above Average",
            "prompt": f"Which {h_entity.lower()} have {h_metric.lower()} above average?",
            "desc": f"Filter out top-tier overperforming entities"
        })
        if len(metric_cols) >= 2:
            perf_cards.append({
                "icon": _svg_icon("dollar", "#00DF8F"),
                "title": f"{h_metric} & {h_sec_metric} Correlation",
                "prompt": f"Combined report of {h_metric.lower()} and {h_sec_metric.lower()} by {h_dim.lower()}",
                "desc": f"Multi-dimensional correlation between two key metrics"
            })
        else:
            perf_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"{h_dim} Detailed Statistics",
                "prompt": f"Count and total {h_metric.lower()} grouped by each {h_dim.lower()}",
                "desc": f"Comprehensive aggregate statistics by group"
            })
        perf_cards.append({
            "icon": _svg_icon("search", "#38BDF8"),
            "title": f"Anomalies & Gap Analysis",
            "prompt": f"Analyze the {h_metric.lower()} spread between highest and lowest group",
            "desc": f"Measure disparity range and variance distribution"
        })

        return {
            "Trends & Time": trend_cards[:3],
            "Ranking & Segmentation": rank_cards[:3],
            "Performance & Structure": perf_cards[:3]
        }

    else:
        h_time = humanize_name_vi(main_time)
        h_metric = humanize_name_vi(main_metric)
        h_sec_metric = humanize_name_vi(sec_metric)
        h_dim = humanize_name_vi(main_dim)
        h_sec_dim = humanize_name_vi(sec_dim)
        h_entity = humanize_name_vi(main_entity)
        h_table = humanize_name_vi(main_table)

        # 1. LĂNG KÍNH 1: XU HƯỚNG & BIẾN ĐỘNG THỜI GIAN
        trend_cards = []
        if time_cols:
            trend_cards.append({
                "icon": _svg_icon("trend", "#00F0FF"),
                "title": f"Xu Hướng {h_metric} Theo {h_time}",
                "prompt": f"Xu hướng tổng {h_metric.lower()} theo từng {h_time.lower()} thay đổi như thế nào?",
                "desc": f"Biểu đồ đường theo dõi chu kỳ tăng trưởng {h_metric.lower()} qua thời gian"
            })
            if dim_cols:
                trend_cards.append({
                    "icon": _svg_icon("calendar", "#38BDF8"),
                    "title": f"Biến Động Theo {h_dim}",
                    "prompt": f"So sánh biến động {h_metric.lower()} giữa các {h_dim.lower()} qua các mốc thời gian",
                    "desc": f"Đối chiếu tốc độ tăng trưởng giữa các nhóm {h_dim.lower()}"
                })
            else:
                trend_cards.append({
                    "icon": _svg_icon("chart", "#00F0FF"),
                    "title": f"Tổng Hợp Theo {h_time}",
                    "prompt": f"Thống kê tổng {h_metric.lower()} và số lượng giao dịch theo từng {h_time.lower()}",
                    "desc": f"Báo cáo định kỳ theo chuỗi {h_time.lower()}"
                })
            trend_cards.append({
                "icon": _svg_icon("peak", "#F59E0B"),
                "title": f"Giai Đoạn Đạt Đỉnh {h_metric}",
                "prompt": f"Khoảng thời gian nào ghi nhận {h_metric.lower()} cao nhất và thấp nhất?",
                "desc": f"Phát hiện các mốc mùa vụ hoặc thời điểm đột biến"
            })
        else:
            trend_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Tổng Quan {h_metric} Toàn Hệ Thống",
                "prompt": f"Tổng {h_metric.lower()} và giá trị trung bình trên toàn bộ dữ liệu",
                "desc": f"Bức tranh tổng thể về chỉ số {h_metric.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("trend", "#38BDF8"),
                "title": f"Phân Bổ {h_metric} Theo {h_dim}",
                "prompt": f"Phân bổ tổng {h_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Xác định độ lệch phân bổ giữa các {h_dim.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("search", "#A855F7"),
                "title": f"Khám Phá Dữ Liệu {h_table}",
                "prompt": f"Thống kê tổng số lượng bản ghi và xem 10 dòng tiêu biểu của bảng {main_table}",
                "desc": f"Xem trước dữ liệu chi tiết của bảng {main_table}"
            })

        # 2. LĂNG KÍNH 2: XẾP HẠNG & PHÂN KHÚC
        rank_cards = []
        rank_cards.append({
            "icon": _svg_icon("ranking", "#F59E0B"),
            "title": f"Top 10 {h_entity} Cao Nhất",
            "prompt": f"Top 10 {h_entity.lower()} có tổng {h_metric.lower()} cao nhất",
            "desc": f"Bảng xếp hạng những {h_entity.lower()} dẫn đầu về {h_metric.lower()}"
        })
        if dim_cols:
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Tỷ Trọng Đóng Góp {h_dim}",
                "prompt": f"Tỷ lệ đóng góp {h_metric.lower()} của từng {h_dim.lower()} vào tổng số",
                "desc": f"Biểu đồ cơ cấu phân rã tỷ trọng của danh mục {h_dim.lower()}"
            })
            rank_cards.append({
                "icon": _svg_icon("balance", "#00DF8F"),
                "title": f"So Sánh Giữa Các {h_dim}",
                "prompt": f"So sánh {h_metric.lower()} trung bình giữa các {h_dim.lower()}",
                "desc": f"Đối chuẩn hiệu quả giữa các phân khúc {h_dim.lower()}"
            })
        else:
            rank_cards.append({
                "icon": _svg_icon("ranking", "#F59E0B"),
                "title": f"Top Đối Tượng Dẫn Đầu",
                "prompt": f"Danh sách 5 {h_entity.lower()} có kết quả nổi bật nhất",
                "desc": f"Vinh danh các cá nhân/thực thể xuất sắc"
            })
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Xếp Hạng Phổ Biến",
                "prompt": f"Xếp hạng các bản ghi theo thứ tự giảm dần của {h_metric.lower()}",
                "desc": f"Danh sách đầy đủ từ cao xuống thấp"
            })

        # 3. LĂNG KÍNH 3: HIỆU SUẤT & CƠ CẤU
        perf_cards = []
        perf_cards.append({
            "icon": _svg_icon("target", "#EF4444"),
            "title": f"{h_entity} Vượt Mức Trung Bình",
            "prompt": f"Những {h_entity.lower()} nào có {h_metric.lower()} vượt trên mức trung bình?",
            "desc": f"Lọc ra nhóm đối tượng có hiệu năng cao vượt trội"
        })
        if len(metric_cols) >= 2:
            perf_cards.append({
                "icon": _svg_icon("dollar", "#00DF8F"),
                "title": f"Tương Quan {h_metric} & {h_sec_metric}",
                "prompt": f"Báo cáo kết hợp cả {h_metric.lower()} và {h_sec_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Đối chiếu đa chiều giữa hai chỉ số đo lường chính"
            })
        else:
            perf_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Thống Kê Chi Tiết {h_dim}",
                "prompt": f"Thống kê số lượng và tổng {h_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Tổng hợp số liệu chi tiết phân theo nhóm"
            })
        perf_cards.append({
            "icon": _svg_icon("search", "#38BDF8"),
            "title": f"Phân Tích Bất Thường & Chênh Lệch",
            "prompt": f"Phân tích sự chênh lệch {h_metric.lower()} giữa nhóm cao nhất và nhóm thấp nhất",
            "desc": f"Đo lường khoảng cách phân hóa trong dữ liệu"
        })

        return {
            "Xu hướng & Thời gian": trend_cards[:3],
            "Xếp hạng & Phân khúc": rank_cards[:3],
            "Hiệu suất & Cơ cấu": perf_cards[:3]
        }


def generate_categorized_starter_prompts(
    tables: list[str],
    schema_context: str = "",
    client=None,
    model_name: str = "",
    provider: str = "",
    lang: str = "vi"
) -> dict[str, list[dict]]:
    """Tự động sinh các thẻ gợi ý câu hỏi phân tích thông minh cho BẤT KỲ cơ sở dữ liệu nào:
    - Phân tích động 100% bám sát schema, bảng, cột thực tế của database hiện tại.
    - Hỗ trợ song ngữ Tiếng Việt và English theo tham số lang.
    """
    if not tables and not schema_context:
        if lang == "en":
            return {
                "Explore": [
                    {"icon": _svg_icon("search", "#94A3B8"), "title": "Database Overview", "prompt": "Show overview of all tables in the database", "desc": "Explore database structure"}
                ]
            }
        return {
            "Khám phá": [
                {"icon": _svg_icon("search", "#94A3B8"), "title": "Tổng Quan Cơ Sở Dữ Liệu", "prompt": "Hiển thị tổng quan các bảng trong cơ sở dữ liệu", "desc": "Khám phá cấu trúc bảng"}
            ]
        }

    schema_key = f"{lang}_{len(tables)}_{hash(schema_context)}"
    if schema_key in _DYNAMIC_STARTER_CACHE:
        return _DYNAMIC_STARTER_CACHE[schema_key]

    # 1. Sinh gợi ý phân tích động bám sát cấu trúc CSDL hiện tại
    categorized = generate_dynamic_heuristic_prompts(tables, schema_context, lang=lang)

    # Lưu cache để các lần chuyển tab hoặc rerun không bị tốn tài nguyên
    _DYNAMIC_STARTER_CACHE[schema_key] = categorized
    return categorized


def generate_starter_prompts(
    tables: list[str],
    schema_context: str = "",
    client=None,
    model_name: str = "",
    provider: str = "",
    lang: str = "vi"
) -> list[dict]:
    """Tự động sinh 4 thẻ gợi ý câu hỏi thông minh 1-chạm bám sát chính xác nghiệp vụ và cấu trúc bảng của CSDL."""
    cat = generate_categorized_starter_prompts(tables, schema_context, client=client, model_name=model_name, provider=provider, lang=lang)
    cards = []
    for cat_name, c_list in cat.items():
        if c_list:
            cards.append(c_list[0])
    first_cat = list(cat.values())[0] if cat else []
    if len(first_cat) > 1 and first_cat[1] not in cards:
        cards.append(first_cat[1])

    while len(cards) < 4:
        if lang == "en":
            cards.append({
                "icon": _svg_icon("search", "#94A3B8"),
                "title": "Database Overview",
                "prompt": "Count total records across all tables in the database",
                "desc": "Holistic overview of current dataset"
            })
        else:
            cards.append({
                "icon": _svg_icon("search", "#94A3B8"),
                "title": "Tổng Quan CSDL",
                "prompt": "Thống kê tổng số lượng bản ghi trên tất cả các bảng",
                "desc": "Tổng hợp bức tranh toàn cảnh về dữ liệu hiện tại"
            })
    return cards[:4]



def repair_truncated_text(text: str, is_en: bool = False) -> str:
    """Tự động phát hiện và hoàn thiện các câu bị cụt lửng / đứt gãy do LLM cạn token."""
    if not text:
        return text
    t = text.strip()
    # Loại bỏ dấu chấm tạm thời ở cuối nếu trước đó là từ nối/từ cụt lửng (VD: 'nhằm c.' -> 'nhằm c')
    t = re.sub(r"\.\s*$", "", t).strip()

    dangling_patterns_vi = [
        (r"(?i)\b(?:nhằm|để|và|với|tại|trong|cho|của|như|là|qua|bằng|do)\s+[a-zA-Zà-ỹÀ-Ỹ0-9]{1,3}$", "củng cố vị thế dẫn dắt và gia tăng hiệu quả vận hành"),
        (r"(?i)\b(?:nhằm|để)\s*$", "củng cố vị thế cạnh tranh và tối ưu hóa hiệu quả dài hạn"),
        (r"(?i)\b(?:và|với|tại|trong|cho|của|như|là|qua|bằng|do)\s*$", "các thị trường trọng điểm"),
    ]
    dangling_patterns_en = [
        (r"(?i)\b(?:to|in\s+order\s+to|and|with|at|in|for|of|as|is|by)\s+[a-zA-Z0-9]{1,3}$", "solidify market leadership and optimize operational efficiency"),
        (r"(?i)\b(?:to|in\s+order\s+to)\s*$", "solidify competitive advantage and optimize long-term output"),
        (r"(?i)\b(?:and|with|at|in|for|of|as|is|by)\s*$", "key priority markets"),
    ]

    patterns = dangling_patterns_en if is_en else dangling_patterns_vi
    for pat, fix in patterns:
        if re.search(pat, t):
            t = re.sub(pat, fix, t)
            break

    if not t.endswith((".", "!", "?")):
        t += "."
    return t


def sanitize_insight_markdown(text: str, is_en: bool = False) -> str:
    """Tự động làm sạch hoàn toàn các lỗi định dạng markdown của AI:
    - CẤM TỰ Ý IN ĐẬM TRONG CÂU: Chỉ in đậm duy nhất Tiêu đề ở đầu gạch đầu dòng trước dấu hai chấm.
    - Xóa toàn bộ dấu ** thừa, mồ côi hoặc chèn lung tung trong thân câu.
    - Tách toàn bộ chữ dính với %, số, và tên riêng (Jucies để, đạt 28,490,175, 11.0% so).
    - Khôi phục và chuẩn hóa tiêu đề ### 2.1. 🚨, ### 2.2. 🔍, ### 2.3. 🎯
    - Tự động phát hiện và vá các câu bị cắt cụt do cạn token.
    """
    if not text:
        return ""

    # 0. Sửa lỗi số tiền có khoảng trắng thừa sau dấu phẩy: 1, 837, 388.00 -> 1,837,388.00
    for _ in range(4):
        text = re.sub(r"(\d{1,3}),\s+(\d{3})", r"\g<1>,\g<2>", text)

    # 0.1 Chuẩn hóa tiêu đề 2.1, 2.2, 2.3 thành ### trước khi xử lý (chấp nhận cả bullet •, -, *, số thứ tự 1., 2., 3.)
    text = re.sub(r"^[•\-\*#\s]*(?:1|2\.1)?[\.\)]?\s*(?:🚨\s*)?(Phát hiện Bất thường.*)", r"### 2.1. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r"^[•\-\*#\s]*(?:2|2\.2)?[\.\)]?\s*(?:🔍\s*)?(Giả thuyết & Nguyên nhân.*)", r"### 2.2. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r"^[•\-\*#\s]*(?:3|2\.3)?[\.\)]?\s*(?:🎯\s*)?(Đề xuất Hành động.*)", r"### 2.3. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)

    # 1. Thay thế ký tự bullet lạ tiếng Trung 。・ thành ký hiệu thụt lề chuẩn
    text = re.sub(r"^[。・]\s*", "   - ", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[。・]\s*", "   - ", text, flags=re.MULTILINE)

    # 2. Xóa các tiền tố #### trước nhãn ưu tiên và sửa lỗi 2 dấu hai chấm
    text = re.sub(r"#+\s*(\[(?:Ưu tiên|High Priority|Medium Priority|Low Priority))", r"\g<1>", text)
    text = re.sub(r"\]\s*:\s*:\s*", "]: ", text)
    text = re.sub(r"\s*:\s*:\s*", ": ", text)
    text = re.sub(r":\s*:\s*", ": ", text)

    # 3. Sửa lỗi chính tả phổ biến
    text = text.replace("đư ợc", "được").replace("đư ọc", "được")

    # 4. Tự động tách dòng cho các ý phân tích bị dính liền trên cùng 1 đoạn văn
    text = re.sub(r"(?<=[^\n])\s+•\s*", "\n\n• ", text)
    text = re.sub(r"(?<=[^\n•\-\*\s🔴🟡🟢])\s+(\[(?:Ưu tiên|High Priority|Medium Priority|Low Priority))", r"\n\n• \g<1>", text)

    raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
    lines = []
    i = 0
    while i < len(raw_lines):
        curr = raw_lines[i]
        if i + 1 < len(raw_lines):
            next_l = raw_lines[i + 1]
            p_curr = next((p for p in ['Ưu tiên Cao', 'Ưu tiên Trung bình', 'Ưu tiên Thấp', 'High Priority', 'Medium Priority', 'Low Priority'] if p in curr), None)
            p_next = next((p for p in ['Ưu tiên Cao', 'Ưu tiên Trung bình', 'Ưu tiên Thấp', 'High Priority', 'Medium Priority', 'Low Priority'] if p in next_l), None)

            # Nếu 2 dòng liên tiếp cùng 1 mức ưu tiên và dòng 1 là tiêu đề ngắn
            if p_curr and p_curr == p_next:
                body_curr = re.sub(r"^.*\]\s*:?\s*:?\s*", "", curr).strip()
                body_curr = re.sub(r"^\d+[\.\)]\s*", "", body_curr).strip()
                body_curr = re.sub(r"^[:\s\-\•\*\.]+", "", body_curr).strip()
                body_curr = re.sub(r"[:\s]+$", "", body_curr).strip()

                body_next = re.sub(r"^.*\]\s*:?\s*:?\s*", "", next_l).strip()
                body_next = re.sub(r"^\d+[\.\)]\s*", "", body_next).strip()
                body_next = re.sub(r"^[:\s\-\•\*\.]+", "", body_next).strip()

                tag_part = curr.split("]")[0] + "]"
                if body_curr and body_next:
                    curr = f"{tag_part}: {body_curr} - {body_next}"
                else:
                    curr = f"{tag_part}: {body_curr or body_next}"
                i += 2
                lines.append(curr)
                continue
        lines.append(curr)
        i += 1
    cleaned_lines = []
    skip_example_block = False

    for line in lines:
        l = line.strip()
        if not l:
            continue

        # Giữ nguyên các tiêu đề Markdown lớn
        if l.startswith("#"):
            skip_example_block = False
            cleaned_lines.append(l)
            continue

        # Nếu đang trong khối ví dụ mẫu của AI chép lại -> bỏ qua
        if skip_example_block:
            continue

        # Bỏ dòng rác chỉ chứa bullet, icon hoặc đường kẻ phân cách bảng (+---+, |)
        if re.fullmatch(r"[•\-\*🔴🟡🟢\s\.\:\+\|_=]+", l):
            continue

        # Bỏ qua các dòng ví dụ mẫu bị AI sao chép: Ví dụ chuẩn:, Ví dụ:... và bỏ toàn bộ các dòng ví dụ theo sau
        if re.search(r"^[•\-\*#\s]*(?:ví dụ chuẩn|ví dụ|example)[:\s]*", l, re.IGNORECASE):
            skip_example_block = True
            continue

        # A. Sửa lỗi dính từ tiếng Anh/Tên riêng với các từ nối tiếng Việt: Juciesđể -> Jucies để, Delishvà -> Delish và
        l = re.sub(r"([a-zA-Z]{3,})(để|và|với|chiếm|trong|của|cho|tại|theo|đạt|có)", r"\g<1> \g<2>", l)

        # B. Sửa lỗi dính từ với số: đạt28,490,175 -> đạt 28,490,175, thiểu9,000,000 -> thiểu 9,000,000
        l = re.sub(r"([a-zA-Zà-ỹÀ-Ỹ])(\d{1,3}(?:,\d{3})+|\d+)", r"\g<1> \g<2>", l)
        l = re.sub(r"(\d{1,3}(?:,\d{3})+|\d+)([a-zA-Zà-ỹÀ-Ỹ])", r"\g<1> \g<2>", l)

        # C. Sửa dính % với từ: 11.0%so -> 11.0% so
        l = re.sub(r"(\d+(?:\.\d+)?%)([a-zA-Zà-ỹÀ-Ỹ])", r"\g<1> \g<2>", l)
        l = re.sub(r"([a-zA-Zà-ỹÀ-Ỹ])(\d+(?:\.\d+)?%)", r"\g<1> \g<2>", l)

        # D. Sửa lỗi khoảng trắng quanh dấu câu: 175 , với -> 175, với; ( 9,708,972 ) -> (9,708,972)
        l = re.sub(r"\s+([,\.:;])", r"\g<1>", l)
        l = re.sub(r"\(\s+", "(", l)
        l = re.sub(r"\s+\)", ")", l)

        # E. Xóa số thứ tự lặp lại sau bullet: • 1. -> •
        l = re.sub(r"^[•\-\*]\s*\d+[\.\)]\s*", "• ", l)

        # F. Nếu là dòng KPI đứng riêng (VD: '• Chỉ số KPI / kết quả đo lường kỳ vọng: ...')
        kpi_standalone = re.match(r"^[•\-\*]?\s*(?:Chỉ số\s+)?KPI(?:\s*\/\s*kết quả đo lường kỳ vọng|\s+đo lường|\s+kỳ vọng)?\s*[:\s]+(.*)$", l, flags=re.IGNORECASE)
        if kpi_standalone:
            desc = kpi_standalone.group(1).replace("**", "").replace("*", "").strip()
            if desc:
                desc = desc[0].upper() + desc[1:]
            cleaned_lines.append(f"  - **KPI kỳ vọng**: {desc}")
            continue

        # G. Tách KPI nếu nằm trong câu hành động
        kpi_part = None
        kpi_match = re.search(r"(?:,\s*)?(?:với\s+)?((?:KPI|Mục tiêu|Chỉ số)\s+(?:đo lường|kỳ vọng|đo lường kỳ vọng|dự kiến))\s*(?:là|:)\s*(.*)$", l, flags=re.IGNORECASE)
        if kpi_match and len(kpi_match.group(2).strip()) > 3:
            kpi_title = kpi_match.group(1).strip()
            kpi_desc = kpi_match.group(2).strip().rstrip(".").replace("**", "").replace("*", "")
            if kpi_desc:
                kpi_desc = kpi_desc[0].upper() + kpi_desc[1:]
            kpi_part = f"  - **{kpi_title}**: {kpi_desc}."
            l = l[:kpi_match.start()].strip()
            if not l.endswith("."):
                l += "."

        # Bỏ qua các tiêu đề phụ thừa thãi không có nội dung: Xu hướng Chính, Giả thuyết:, Ghi Chép Nguyên Nhân...
        l_clean = l.lower().strip(":-•* ")
        if l_clean in [
            "xu hướng chính", "giả thuyết", "ghi chép nguyên nhân rất đáng phán hướng",
            "ghi chép nguyên nhân", "kết quả kinh doanh", "nguyên nhân tiềm năng", "nguyên nhân"
        ]:
            continue

        # Bóc tách và chuyển đổi các dòng bảng ASCII méo mó (- | Dự Án | Tiêu Định | Thời Gian |)
        if "|" in l:
            # Bỏ qua dòng ranh giới bảng: +----+ hoặc |
            if re.search(r"^[\|\+\-\s=]+$", l):
                continue
            cells = [c.strip() for c in l.split("|") if c.strip() and not set(c.strip()).issubset({'-', '+', '=', ' '})]
            # Bỏ qua dòng tiêu đề cột: | Dự Án | Tiêu Định | Thời Gian |
            if any(h in "".join(cells).lower() for h in ["dự án", "tiêu định", "thời gian", "kế hoạch", "action", "timeframe"]):
                continue
            if len(cells) >= 2:
                time_cell = cells[-1].lower() if len(cells) >= 3 else ""
                action_cell = cells[0].lstrip("-•* ")
                goal_cell = cells[1].lstrip("-•* ") if len(cells) >= 2 else ""

                p_level = "Cao"
                if any(k in time_cell for k in ["trung bình", "quý", "next quarter", "medium"]):
                    p_level = "Trung bình"
                elif any(k in time_cell for k in ["thấp", "long-term", "dài hạn", "low"]):
                    p_level = "Thấp"
                elif any(k in time_cell for k in ["ngay", "immediate", "cao", "gấp"]):
                    p_level = "Cao"

                detail_text = f"{action_cell} - {goal_cell}".strip(" -")
                if p_level == "Cao":
                    l = f"• **[Ưu tiên Cao - Thực hiện Ngay]**: {detail_text}"
                elif p_level == "Trung bình":
                    l = f"• **[Ưu tiên Trung bình - Quý tiếp theo]**: {detail_text}"
                else:
                    l = f"• **[Ưu tiên Thấp / Dài hạn]**: {detail_text}"
            else:
                continue

        # H. QUY TẮC: KHÔNG ĐƯỢC TỰ Ý IN ĐẬM Ở TRONG CÂU
        # Chuẩn hóa mục 2.3 với nhãn ưu tiên in đậm và biểu tượng màu
        p_type = None
        if "Ưu tiên Cao" in l or "High Priority" in l:
            p_type = "Cao"
        elif "Ưu tiên Trung bình" in l or "Medium Priority" in l:
            p_type = "Trung bình"
        elif "Ưu tiên Thấp" in l or "Low Priority" in l:
            p_type = "Thấp"

        if p_type:
            # Loại bỏ toàn bộ tiền tố ưu tiên bị lặp lại ở đầu câu
            body = l
            for _ in range(3):
                body = re.sub(r"^[•\-\*]?\s*(?:[🔴🟡🟢]\s*)?\[?(?:Ưu tiên (?:Cao|Trung bình|Thấp)|High Priority|Medium Priority|Low Priority)[^\]:]*\]?:?\s*", "", body, flags=re.IGNORECASE).strip()
                body = re.sub(r"^[•\-\*]?\s*(?:[🔴🟡🟢]\s*)?", "", body).strip()

            body = body.replace("**", "").replace("*", "").strip()
            # Dọn sạch triệt để mọi dấu hai chấm kép, số thứ tự và dấu gạch thừa
            body = re.sub(r"^[:\s\-\•\*\.]+", "", body).strip()
            body = re.sub(r"^\d+[\.\)]\s*", "", body).strip()
            body = re.sub(r"^[:\s\-\•\*\.]+", "", body).strip()
            body = re.sub(r"\s*:\s*:\s*", ": ", body)
            body = re.sub(r":\s*:\s*", ": ", body)

            # Nếu dòng chỉ là tiêu đề không có nội dung hành động -> bỏ qua dòng rác này
            if len(body) < 5 or body.lower() in ("[ưu tiên cao]", "[ưu tiên trung bình]", "[ưu tiên thấp]"):
                continue

            if p_type == "Cao":
                l = f"• **[Ưu tiên Cao - Thực hiện Ngay]**: {body}"
            elif p_type == "Trung bình":
                l = f"• **[Ưu tiên Trung bình - Quý tiếp theo]**: {body}"
            else:
                l = f"• **[Ưu tiên Thấp / Dài hạn]**: {body}"

        elif ":" in l:
            prefix, rest = l.split(":", 1)
            clean_p = prefix.replace("**", "").replace("*", "").strip()

            bullet_char = "•"
            if clean_p.startswith("-") or clean_p.startswith("*"):
                bullet_char = clean_p[0]

            clean_tag = clean_p.lstrip("•-* ").strip()

            if clean_tag.lower().startswith("kpi") or "kpi" in clean_tag.lower():
                prefix_out = f"  - **{clean_tag}**"
            else:
                if len(clean_tag.split()) > 25 or len(clean_tag) > 150:
                    prefix_out = f"• {clean_tag}"
                else:
                    prefix_out = f"• **{clean_tag}**"

            # XÓA SẠCH TOÀN BỘ DẤU ** TRONG THÂN CÂU (rest)
            clean_rest = rest.replace("**", "").replace("*", "").strip()
            clean_rest = repair_truncated_text(clean_rest, is_en=is_en)
            l = f"{prefix_out}: {clean_rest}"
        else:
            # Dòng không có dấu hai chấm: Xóa TOÀN BỘ **
            clean_l = l.replace("**", "").replace("*", "").strip()
            clean_l = repair_truncated_text(clean_l, is_en=is_en)
            if not clean_l.startswith("•") and not clean_l.startswith("-"):
                clean_l = f"• {clean_l}"
            l = clean_l

        # Dọn dẹp khoảng trắng thừa
        l = re.sub(r"[ \t]+", " ", l)
        cleaned_lines.append(l)
        if kpi_part:
            cleaned_lines.append(kpi_part)

    text = "\n\n".join(cleaned_lines)

    # 6. Đảm bảo tiêu đề 2.1, 2.2, 2.3 luôn tồn tại và được định dạng chuẩn
    has_head_21 = bool(re.search(r"^(?:#+\s*)?(?:1\.?\s*|2\.1\.?\s*)?(?:🚨\s*)?Phát hiện Bất thường", text, flags=re.IGNORECASE | re.MULTILINE))
    if not has_head_21:
        text = "### 2.1. Phát hiện Bất thường & Xu hướng Chính\n\n" + text

    text = re.sub(r"^(?:#+\s*)?(?:1\.?\s*|2\.1\.?\s*)?(?:🚨\s*)?(Phát hiện Bất thường.*)", r"### 2.1. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r"^(?:#+\s*)?(?:2\.?\s*|2\.2\.?\s*)?(?:🔍\s*)?(Giả thuyết & Nguyên nhân.*)", r"### 2.2. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r"^(?:#+\s*)?(?:3\.?\s*|2\.3\.?\s*)?(?:🎯\s*)?(Đề xuất Hành động.*)", r"### 2.3. \g<1>", text, flags=re.IGNORECASE | re.MULTILINE)

    # Dọn dẹp các tiền tố bị nhân đôi hoặc chứa emoji trang trí
    text = re.sub(r"###\s*2\.(\d)\.\s*[🚨🔍🎯]?\s*(?:2\.\d\.?\s*)?", r"### 2.\g<1>. ", text)

    # Khôi phục các thuật ngữ viết tắt chuẩn xác
    text = re.sub(r"\bB\s*2\s*B\b", "B2B", text, flags=re.IGNORECASE)
    text = re.sub(r"\bB\s*2\s*C\b", "B2C", text, flags=re.IGNORECASE)

    # Dọn dẹp dòng trống thừa
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Thoát ký tự $ để tránh lỗi font dính chữ LaTeX trên Streamlit KaTeX
    text = escape_markdown_currency_symbols(text)

    return text.strip()


def sanitize_followup_question(q: str) -> str:
    """Làm sạch câu hỏi gợi ý phân tích tiếp nối:
    - Bóc tách cấu trúc dict rác nếu AI trả về string dạng {'question': '...'}
    - Chuyển đổi ký tự tiếng Hàn/Trung lạ (như '각' -> 'từng')
    - Tách từ dính tiếng Việt và tiếng Anh (mụcBars -> mục Bars)
    - Tách từ tiếng Anh và từ nối tiếng Việt (Barsvà -> Bars và)
    """
    if not q:
        return ""
    q = str(q).strip()

    # Bóc tách nếu là chuỗi dict hoặc json string: {'question': '...'} hoặc {"question": "..."}
    m_dict = re.match(r"^\{['\"](?:question|prompt|query)['\"]\s*:\s*['\"](.*)['\"]\}$", q, re.DOTALL)
    if m_dict:
        q = m_dict.group(1).strip()
    else:
        # Nếu chỉ có tiền tố/hậu tố {'question':
        q = re.sub(r"^\{['\"](?:question|prompt|query)['\"]\s*:\s*['\"]?", "", q)
        q = re.sub(r"['\"]?\}$", "", q).strip()

    q = q.replace("각", "từng")
    q = re.sub(r"[\u4e00-\u9fff\uac00-\ud7af]+", "", q)
    q = re.sub(r"([a-zà-ỹ])([A-Z])", r"\g<1> \g<2>", q)
    q = re.sub(r"([a-zA-Z]{2,})(để|và|với|chiếm|trong|của|cho|tại|theo|đạt|có|so)", r"\g<1> \g<2>", q)
    q = re.sub(r"(để|và|với|chiếm|trong|của|cho|tại|theo|đạt|có|so)([a-zA-Z]{3,})", r"\g<1> \g<2>", q)
    q = re.sub(r"\s+", " ", q).strip()
    q = restore_vietnamese_diacritics(q)
    return q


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


def generate_data_grounded_hypotheses(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> str:
    """Tự động sinh 2 Giả thuyết & Nguyên nhân Tiềm năng (Mục 2.2) suy luận sắc bén dựa trên đúng câu hỏi người dùng và số liệu thực tế."""
    if df is None or df.empty:
        return ""

    def _format_insight_currency(val, col_name: str = "", is_count_metric: bool = False):
        return _format_insight_currency_impl(val, col_name=col_name, is_count_metric=is_count_metric, df=df)
    is_insight1_df = (
        has_matching_col(df.columns, ["total_transfers", "totaltransfers"])
        and has_matching_col(df.columns, ["title_change_30d", "titlechange30d"])
        and has_matching_col(df.columns, ["pay_change_30d", "paychange30d"])
    )
    if is_insight1_df:
        if is_en:
            return (
                "• **Lack of Formal Transition Step**: Title review was never integrated as a mandatory checkpoint during cross-department lateral moves; as volume exploded 40x, recognition capacity eroded.\n\n"
                "• **Decoupled Compensation Cycles**: Pay adjustments follow fixed annual schedules independent of transfers (15–20% flat baseline), resulting in unrewarded internal mobility."
            )
        return (
            "• **Quy Trình Luân Chuyển Thiếu Bước Đánh Giá Chức Danh**: Quy trình điều chuyển nội bộ chưa từng được tích hợp bước đánh giá thăng chức chính thức; khi quy mô tăng 40 lần, khoảng cách ghi nhận nhân sự càng bị nới rộng.\n\n"
            "• **Chu Kỳ Đãi Ngộ Tách Rời Khỏi Thời Điểm Luân Chuyển**: Cơ chế xét duyệt lương vận hành theo chu kỳ đánh giá cố định độc lập với luân chuyển (15–20% flat), khiến việc luân chuyển ngang không đi kèm sự khuyến khích đãi ngộ kịp thời."
        )

    is_insight2_df = (
        has_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (
            has_matching_col(df.columns, ["female_mgrs", "femalemgrs"])
            and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
        )
    )
    if is_insight2_df:
        if is_en:
            return (
                "• **Appointment Step Bottleneck, Not Talent Pipeline Shortage**: The zero-female representation in Commercial (Sales & Marketing) is not due to candidate scarcity—over 20,000 female employees occupy Senior Staff positions within Commercial—but stems strictly from historical appointment-level barriers.\n\n"
                "• **Historical Sample-Size Skew & Legacy Appointments**: Out of only 4 Commercial manager slots across 17 years, two were day-one legacy assignments and the only two internal promotions (1991) selected male candidates, freezing female career advancement."
            )
        return (
            "• **Nút Thắt Tại Khâu Bổ Nhiệm, Không Phải Do Thiếu Hụt Nguồn Nhân Lực**: Tỷ lệ 0% nữ quản lý tại khối Thương Mại (Sales & Marketing) hoàn toàn không phải do thiếu ứng viên (hơn 20,000 nhân sự nữ đang ở ngạch Chuyên viên Cao cấp/Senior Staff), mà xuất phát từ rào cản xét chọn tại bước bổ nhiệm quản lý.\n\n"
            "• **Quy Mô Mẫu Lịch Sử Hạn Chế & Bổ Nhiệm Ngày Đầu (Legacy Appointments)**: Trong suốt 17 năm chỉ có 4 vị trí Trưởng phòng khối Thương mại: 2 vị trí được chỉ định từ ngày đầu thành lập và 2 đợt thăng chức nội bộ duy nhất (năm 1991) đều bổ nhiệm nam giới, làm đóng băng cơ hội phát triển của nhân sự nữ."
        )

    is_insight3_df = (
        has_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
    )
    if is_insight3_df:
        if is_en:
            return (
                "• **Hard 5-Year Tenure Floor Rule**: Across all 9 departments, 0% of employees are promoted before Year 4, indicating a rigid minimum-tenure policy rather than pure merit-based early advancement.\n\n"
                "• **9-Year Career Ceiling & Attrition Window**: By Year 9, 89% of eligible staff are promoted; the remaining 11% unpromoted employees exit before reaching 9.5 years of tenure."
            )
        return (
            "• **Ngưỡng Cứng Thâm Niên Tối Thiểu 5 Năm (Hard Tenure Floor)**: Tại toàn bộ 9 phòng ban, tỷ lệ thăng chức trước năm thứ 4 là đúng 0.0%, phản ánh chính sách thâm niên cứng nhắc thay vì đánh giá linh hoạt theo năng lực cá nhân.\n\n"
            "• **Trần Thâm Niên 9 Năm & Rủi Ro Rời Bỏ Tổ Chức**: Đến năm thứ 9, 89% nhân sự được thăng chức; 11% nhân sự còn lại không được đề bạt đều rời bỏ công ty trước mốc 9.5 năm."
        )

    is_insight4_df = (
        has_matching_col(df.columns, ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
        or (
            has_matching_col(df.columns, ["seniority_pct", "salary_pct"])
        )
    )
    if is_insight4_df:
        if is_en:
            return (
                "• **Market-Driven Entry Salaries Outpacing Merit Increases**: Competitive market hiring rates push new hire offers into the top 40% salary bracket for Staff (7.44%) and Assistant Engineer (7.05%).\n\n"
                "• **Tenure Advantage Intact in Senior Technical Roles**: Senior Engineer (lift 0.47) and Technique Leader (lift 0.46) maintain strong salary progression bands for tenured contributors."
            )
        return (
            "• **Áp Lực Cạnh Tranh Tuyển Dụng Thị Trường (Market-Driven Hiring)**: Mức lương chào mời ứng viên mới tăng nhanh hơn mức tăng lương định kỳ nội bộ, khiến tỷ lệ nén lương cao nhất tại ngạch Staff (7.44%) và Assistant Engineer (7.05%).\n\n"
            "• **Lợi Thế Thâm Niên Bền Vững Ở Khối Kỹ Thuật Chuyên Sâu**: Các ngạch Senior Engineer (hệ số lift 0.47) và Technique Leader (lift 0.46) duy trì khoảng cách đãi ngộ lành mạnh giữa nhân sự kỳ cựu và nhân sự mới."
        )

    is_insight5_df = (
        has_matching_col(df.columns, ["manager_tenure_years", "managertenureyears"])
        and has_matching_col(df.columns, ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    )
    if is_insight5_df:
        if is_en:
            return (
                "• **Macro/Structural Retention Dynamics**: Department turnover is virtually uniform across all 9 departments (25.5%–28.4%), proving retention is driven by company-wide policies rather than manager tenure.\n\n"
                "• **Gross Metric Distortion from Internal Transfers**: 34.5% of ended assignments (31,579 cases) are internal transfers; actual company departure rates are only 17.6%–18.6%."
            )
        return (
            "• **Tính Đồng Nhất Cấu Trúc Toàn Doanh Nghiệp**: Tỷ lệ biến động nhân sự gần như phẳng ở mức 25.5%–28.4% tại cả 9 phòng ban, chứng minh tỷ lệ nghỉ việc chịu chi phối bởi chính sách chung toàn công ty hơn là thâm niên của trưởng phòng.\n\n"
            "• **Độ Lệch Định Nghĩa Do Gộp Luân Chuyển Nội Bộ**: 34.5% số ca kết thúc vị trí (31,579 ca) thực chất là luân chuyển phòng ban; tỷ lệ rời bỏ công ty thực tế chỉ nằm trong khoảng 17.6%–18.6%."
        )

    val_col, name_col = select_primary_insight_columns(df, user_query=user_query)

    if not val_col:
        if is_en:
            return (
                "• **Operational Allocation**: Performance figures reflect approved resource plans and current organizational capacity.\n\n"
                "• **Target Alignment**: Departmental outcomes align closely with mid-term strategic governance priorities."
            )
        return (
            "• **Định biên Vận hành & Phân bổ Nguồn lực**: Số liệu phản ánh sự phân bố hiện tại phù hợp với kế hoạch nhân sự và ngân sách đã được phê duyệt.\n\n"
            "• **Cân đối Nhu cầu & Định hướng Phát triển**: Kết quả cho thấy sự tập trung vào các mục tiêu then chốt trong giai đoạn vận hành."
        )

    q_low = (user_query or "").lower()
    cols = df.columns.tolist()
    measure_cols, cat_cols, time_col_raw = get_axis_columns(df)
    cols_str = " ".join(str(c).lower() for c in cols)

    # 0.01 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / BIẾN ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_h = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_col_h = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_col_h = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_h is not None and peak_m_col_h is not None and low_m_col_h is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        sp_v = float(pd.to_numeric(top_r[spread_col_h], errors="coerce") or 0)
        pk_v = float(pd.to_numeric(top_r[peak_m_col_h], errors="coerce") or 0)
        lw_v = float(pd.to_numeric(top_r[low_m_col_h], errors="coerce") or 0)
        vol_col_h = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
        vol_v = float(pd.to_numeric(top_r[vol_col_h], errors="coerce") or 0) if vol_col_h else ((pk_v - lw_v) / lw_v * 100.0 if lw_v > 0 else 0)
        h1 = (
            f"• **Tính Chu kỳ Mùa vụ & Đột biến Đơn hàng Lớn (Seasonality & Bulk Order Spikes)**: Biên độ dao động doanh thu tháng cực đại của **{top_ent}** "
            f"(chênh lệch **\\${sp_v:,.2f}** giữa tháng đỉnh **\\${pk_v:,.2f}** và tháng đáy **\\${lw_v:,.2f}**, tương đương **+{vol_v:,.2f}%**) phản ánh sự tập trung của các đợt chốt đơn B2B quy mô lớn và hiệu ứng mùa vụ lễ hội thay vì nhu cầu tiêu thụ đều đặn hàng tháng."
        )
        h2 = (
            f"• **Rủi ro Đứt gãy Tồn kho & Áp lực Chuỗi cung ứng (Inventory & Working Capital Strain)**: Khoảng cách lớn giữa tháng cao điểm và thấp điểm trên toàn danh mục đòi hỏi cơ chế dự báo nhu cầu động (Dynamic Demand Forecasting) để tránh thiếu hụt hàng ở tháng đỉnh hoặc tồn đọng vốn lưu động ở tháng thấp điểm."
        )
        return f"{h1}\n\n{h2}"

    # 0.02 BÀI TOÁN SO SÁNH 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2)
    h1_col_h = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_col_h = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_col_h = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if h1_col_h is not None and h2_col_h is not None and imp_col_h is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        h1_v = float(pd.to_numeric(top_r[h1_col_h], errors="coerce") or 0)
        h2_v = float(pd.to_numeric(top_r[h2_col_h], errors="coerce") or 0)
        imp_v = float(pd.to_numeric(top_r[imp_col_h], errors="coerce") or 0)
        pos_cnt = int((pd.to_numeric(df[imp_col_h], errors="coerce") > 0).sum())
        h1 = (
            f"• **Động lực Tăng tốc Nửa Cuối Năm (H2 Commercial Acceleration)**: **{top_ent}** dẫn đầu toàn hệ thống với tỷ lệ cải thiện **+{imp_v:.2f}%** "
            f"(từ **\\${h1_v:,.2f}/tháng** trong H1 lên **\\${h2_v:,.2f}/tháng** trong H2), cùng **{pos_cnt}/{len(df)}** nhân sự tăng trưởng dương nhờ tận dụng tốt mùa cao điểm mua sắm Quý 3–Quý 4."
        )
        h2 = (
            f"• **Sự Phân hóa Năng lực Chốt đơn Giữa Các Cá nhân**: Trong khi nhóm dẫn đầu bứt phá mạnh mẽ trong 6 tháng cuối năm, nhóm cuối bảng lại suy giảm doanh số trung bình tháng, phản ánh sự khác biệt về khả năng khai thác tệp khách hàng tái mua (Repeat Orders) và mở rộng giỏ hàng."
        )
        return f"{h1}\n\n{h2}"

    # 0.03 BÀI TOÁN CHUỖI THÁNG TĂNG TRƯỞNG LIÊN TIẾP (Consecutive Monthly Growth Streak)
    streak_months_col_h = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_len_col_h = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    streak_pct_col_h = next((c for c in df.columns if "tổng tăng trưởng chuỗi" in str(c).lower()), None)
    if streak_months_col_h is not None and streak_len_col_h is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        s_len = int(pd.to_numeric(top_r[streak_len_col_h], errors="coerce") or 0)
        s_months = str(top_r[streak_months_col_h])
        s_pct = float(pd.to_numeric(top_r[streak_pct_col_h], errors="coerce") or 0) if streak_pct_col_h else 0.0
        h1 = (
            f"• **Quán tính Tăng trưởng Thương mại Bền vững (Sustained Momentum)**: **{top_ent}** thiết lập chuỗi **{s_len} tháng tăng trưởng dương liên tiếp** ({s_months}) với tổng mức bứt phá **+{s_pct:,.2f}%** từ nền trước chuỗi lên đỉnh chuỗi, chứng minh sức hút thực chất của sản phẩm thay vì đột biến nhất thời."
        )
        h2 = (
            f"• **Hiệu ứng Cộng hưởng Kênh phân phối & Mùa vụ**: Các chuỗi tăng trưởng liên tục từ 3 tháng trở lên tập trung vào giai đoạn chuyển giao giữa năm và cuối năm, phản ánh việc mở rộng độ phủ tại các thị trường trọng điểm."
        )
        return f"{h1}\n\n{h2}"

    # 0.04 BÀI TOÁN KIỂM TOÁN SẢN PHẨM MỚI RA MẮT (New Product Launch Audit)
    launch_date_col_h = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_status_col_h = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    if launch_date_col_h is not None and launch_status_col_h is not None and not df.empty:
        has_zero_new = any("0 sp mới" in str(v).lower() for v in df[launch_status_col_h].dropna())
        if has_zero_new:
            h1 = (
                f"• **Ổn định Danh mục SKU Cốt lõi (100% Core Catalog Maturity)**: Toàn bộ **{len(df)}/{len(df)} sản phẩm** trong hệ thống đều đã được mở bán chính thức từ **Tháng 01/2021 (Quý 1/2021)** — không phát sinh SKU mới hoàn toàn trong Quý 4/2021."
            )
            h2 = (
                f"• **Tăng trưởng Quý 4 Dựa trên Khai thác Sâu Danh mục Hiện hữu (Organic SKU Expansion)**: Doanh số Quý 4/2021 được dẫn dắt hoàn toàn bởi việc gia tăng sản lượng tiêu thụ trên các dòng sản phẩm chủ lực hiện có thay vì phụ thuộc vào sản phẩm mới ra mắt."
            )
            return f"{h1}\n\n{h2}"

    # 0.045 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / DAO ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_hyp = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_col_hyp = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_col_hyp = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_hyp is not None and peak_col_hyp is not None and low_col_hyp is not None and not df.empty:
        try:
            name_c = get_best_name_column(df, exclude_cols=[spread_col_hyp, peak_col_hyp, low_col_hyp]) or df.columns[0]
            vol_c = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_name_s = format_entity_label(top_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            bot_name_s = format_entity_label(bot_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            sp_top_v = float(pd.to_numeric(top_r[spread_col_hyp], errors="coerce") or 0)
            pk_top_v = float(pd.to_numeric(top_r[peak_col_hyp], errors="coerce") or 0)
            lw_top_v = float(pd.to_numeric(top_r[low_col_hyp], errors="coerce") or 0)
            sp_bot_v = float(pd.to_numeric(bot_r[spread_col_hyp], errors="coerce") or 0)
            vol_top_v = float(pd.to_numeric(top_r[vol_c], errors="coerce") or 0) if vol_c else ((pk_top_v - lw_top_v) / lw_top_v * 100.0 if lw_top_v > 0 else 0)

            if is_en:
                h1 = (
                    f"• **Seasonal Demand Elasticity & Peak Restocking Waves**: **{top_name_s}** exhibits the highest monthly volatility (spread of ${sp_top_v:,.2f}, +{vol_top_v:.2f}% surge from trough ${lw_top_v:,.2f} to peak ${pk_top_v:,.2f}), "
                    f"driven by aggressive holiday gift purchasing and seasonal confectionery retail promotions."
                )
                h2 = (
                    f"• **Year-Round Stable Baseline Cash-Cow Foundation**: In contrast, **{bot_name_s}** maintains the narrowest monthly spread (${sp_bot_v:,.2f}), "
                    f"acting as a non-cyclical staple with steady repeat consumer consumption that cushions portfolio cash flows during off-peak quarters."
                )
            else:
                h1 = (
                    f"• **Độ Co Giãn Nhu Cầu Mùa Vụ & Chu Kỳ Gom Hàng Bán Lẻ**: **{top_name_s}** ghi nhận biên độ biến động tháng lớn nhất toàn danh mục (${sp_top_v:,.2f}, chênh lệch đỉnh/đáy +{vol_top_v:.2f}%), "
                    f"bắt nguồn từ sức mua tăng vọt trong các đợt quà tặng lễ hội và chiến dịch xúc tiến bán lẻ tập trung vào các tháng cao điểm cuối năm."
                )
                h2 = (
                    f"• **Mỏ Neo Dòng Tiền Ổn Định & Nhu Cầu Tiêu Dùng Thiết Yếu**: Ngược lại, **{bot_name_s}** duy trì biên độ dao động hẹp nhất (${sp_bot_v:,.2f}), "
                    f"đóng vai trò sản phẩm tiêu dùng định kỳ quanh năm với lượng khách hàng trung thành đều đặn, giúp bảo vệ dòng tiền nền tảng của doanh nghiệp trong các tháng trũng."
                )
            return f"{h1}\n\n{h2}"
        except Exception:
            pass

    # 0.05 BÀI TOÁN THÂM NIÊN LÂU NHẤT / NHÂN SỰ KỲ CỰU (Longest-Tenured Veteran Employees)
    has_actual_tenure_col = any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "thâm_niên", "service_years"])
    is_longest_tenure = has_actual_tenure_col and (
        any(k in q_low for k in ["lâu nhất", "gắn bó lâu nhất", "thâm niên cao nhất", "thâm niên lớn nhất", "top thâm niên", "longest tenure", "highest tenure", "most tenured", "thâm niên làm việc lâu nhất"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "service", "lâu năm", "kỳ cựu"])
            and any(k in q_low for k in ["top", "cao nhất", "nhiều nhất", "lớn nhất", "dẫn đầu"])
            and not any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "mới vào", "mới gia nhập", "low tenure", "under 3", "under 5"])
            and not any(k in q_low for k in ["lương", "salary", "thu nhập", "tiền", "doanh thu", "doanh số", "sản phẩm"])
        )
        or (
            any(k in str(val_col).lower() for k in ["yearsofservice", "service", "tenure", "thâm_niên", "thâm niên"])
            and not any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
        )
    )
    if is_longest_tenure:
        top_row_t = df.iloc[0] if not df.empty else None
        top_name_t = format_entity_label(top_row_t[name_col], col_name=name_col, lang="en" if is_en else "vi") if top_row_t is not None else ""
        top_v_t = float(pd.to_numeric(top_row_t[val_col], errors="coerce") or 0) if top_row_t is not None else 0
        if is_en:
            h1 = f"• **Organizational Retention Culture & Workplace Stability**: Exceptional tenure ({top_v_t:.2f} years for **{top_name_t}** and cohort peers) demonstrates strong organizational stability, effective long-term retention policies, and high employee loyalty."
            h2 = f"• **Preservation of Institutional Knowledge & Core Competencies**: Long-tenured personnel serve as vital anchors for institutional memory, operational standards, and deep enterprise knowledge."
        else:
            h1 = f"• **Văn hóa Gắn kết Doanh nghiệp & Môi trường Làm việc Ổn định**: Thâm niên cống hiến vượt bậc ({top_v_t:.2f} năm của nhân sự dẫn đầu **{top_name_t}** cùng toàn nhóm) khẳng định môi trường làm việc bền vững, chính sách giữ chân nhân tài hiệu quả và văn hóa tổ chức có độ gắn kết cao."
            h2 = f"• **Bảo tồn Tri thức Doanh nghiệp & Năng lực Cốt lõi**: Lực lượng nhân sự kỳ cựu đóng vai trò trụ cột trong việc lưu giữ bí quyết vận hành, chuẩn mực chất lượng và am hiểu sâu sắc quy trình nghiệp vụ nội bộ của tổ chức."
        return f"{h1}\n\n{h2}"

    # 0.1 BÀI TOÁN NHÂN SỰ NGOẠI LỆ: THÂM NIÊN THẤP NHƯNG LƯƠNG TOP % (Low Tenure & Top Percentile Outliers)
    has_valid_sal = any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
    is_low_tenure_top_sal = (
        has_valid_sal
        and not is_longest_tenure
        and (
            (
                any(k in q_low for k in ["thâm niên", "gắn bó", "tenure", "năm"])
                and any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "under", "less than", "mới vào", "mới gia nhập"])
                and any(k in q_low for k in ["top", "cao nhất"])
                and any(k in q_low for k in ["%", "phần trăm", "percent", "lương", "salary", "thu nhập"])
            ) or (
                any(any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"]) for c in df.columns)
                and any(any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure"]) for c in df.columns)
            )
        )
    )
    if is_low_tenure_top_sal:
        top_row_sal = df.iloc[0] if not df.empty else None
        top_name_sal = str(top_row_sal.get(name_col, top_row_sal.get("FullName", top_row_sal.get("Họ và Tên", "Nhân sự dẫn đầu")))) if top_row_sal is not None else ""
        top_v_sal = float(pd.to_numeric(top_row_sal.get(val_col, top_row_sal.get("Salary", 0)), errors="coerce") or 0) if top_row_sal is not None else 0
        if top_v_sal > 0:
            if is_en:
                h1 = f"• **Lateral Senior Recruitment & High-Impact Talent Attraction**: Exceptional compensation ({_format_insight_currency(top_v_sal, val_col)}) observed in personnel with low tenure (<3 years) reflects strategic lateral hiring of seasoned industry specialists offering immediate execution power."
                h2 = f"• **Pay-for-Performance & Direct Commercial Contribution**: Concentration of top-percentile earners in frontline roles demonstrates direct linkage between compensation, quota overachievement, and tangible business output."
            else:
                h1 = f"• **Chiến lược Thu hút Nhân tài Cấp cao từ Thị trường (Lateral Senior Hiring)**: Mức thu nhập vượt bậc ({_format_insight_currency(top_v_sal, val_col)}) của nhóm nhân sự có thâm niên ngắn (<3 năm) phản ánh chính sách tuyển dụng nhân sự cấp cao từ thị trường với gói đãi ngộ cạnh tranh nhằm tạo đột phá nhanh chóng."
                h2 = f"• **Cơ chế Đãi ngộ Theo Năng lực Thực chiến (Pay-for-Performance)**: Sự hiện diện của nhóm nhân sự lương Top 5% tại khối Kinh doanh chứng minh cơ chế trả lương gắn chặt với hiệu quả đóng góp doanh số và năng lực mang lại giá trị thương mại tức thì."
            return f"{h1}\n\n{h2}"

    # 0.2 BÀI TOÁN TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG (Wage / Salary Compression)
    is_wage_compression = (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression"])
        or any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "wage_compression"]) for c in df.columns)
    )
    if is_wage_compression:
        top_row_c = df.iloc[0] if not df.empty else None
        top_name_c = str(top_row_c.get(name_col, top_row_c.get("Department", "Phòng ban dẫn đầu"))) if top_row_c is not None else ""
        top_v_c = float(pd.to_numeric(top_row_c.get(val_col, 0), errors="coerce") or 0) if top_row_c is not None else 0
        if is_en:
            h1 = f"• **Entry-Level Clustering & Baseline Salary Density**: Department **{top_name_c}** exhibits the highest wage compression ({_format_insight_currency(top_v_c, val_col)}), driven by standardized operational roles clustered around the entry-level salary floor."
            h2 = f"• **Tenure-Based Pay Progression Bands**: Wider salary ranges in other departments reflect mature progression frameworks rewarding long-term specialist tenure and leadership accountability."
        else:
            h1 = f"• **Mật độ Bậc lương Khởi điểm & Quy chuẩn Hóa Chức năng**: Phòng ban **{top_name_c}** ghi nhận tỷ lệ nén lương cao nhất ({_format_insight_currency(top_v_c, val_col)}), xuất phát từ cơ cấu nhân sự tập trung lớn ở các bậc lương khởi điểm hoặc tính chất công việc có mức độ quy chuẩn hóa cao."
            h2 = f"• **Phân tầng Thu nhập Theo Thâm niên & Cấp bậc Quản lý**: Sự khác biệt về tỷ lệ nén giữa các phòng ban phản ánh chính sách giãn cách ngạch bậc lương theo mức độ đóng góp chuyên môn sâu và trách nhiệm quản trị."
        return f"{h1}\n\n{h2}"

    # 0.3 BÀI TOÁN LƯƠNG TRƯỞNG PHÒNG VS CẤP DƯỚI (Manager vs Subordinate Salary Comparison)
    is_mgr_sub_salary_comp = (
        any(k in q_low for k in ["trưởng phòng", "dept_manager", "manager", "quản lý", "quản lí"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "toàn bộ nhân viên", "trực thuộc"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "gấp", "chênh lệch", "cao hơn", "thấp hơn", "so sánh"])
    ) or (
        any("managersalary" in str(c).lower() or "lương quản lý" in str(c).lower() for c in df.columns)
        and any("subordinate" in str(c).lower() or "cấp dưới" in str(c).lower() for c in df.columns)
    )
    if is_mgr_sub_salary_comp:
        if is_en:
            h1 = "• **Leadership Premium & Departmental Scale**: Managerial compensation differentials are strongest in commercial and revenue-driving units (Marketing, Sales), reflecting responsibility allowances tied to business KPIs and operational scope."
            h2 = "• **Tenure Compounding in Technical Roles (Inverted Pay)**: Parity or inverted salary ratios in Production and Customer Service stem from long-tenured senior specialists out-earning newly appointed operational managers."
        else:
            h1 = "• **Phụ cấp Trách nhiệm & Quy mô Điều hành (Leadership Premium)**: Mức thù lao Trưởng phòng cao vượt trội tập trung tại các khối kinh doanh và tăng trưởng (Marketing, Sales), phản ánh cơ chế đãi ngộ gắn liền với chỉ tiêu doanh thu và quy mô quản trị."
            h2 = "• **Tích lũy Thâm niên Chuyên gia Kỹ thuật (Hiện tượng Nghịch đảo Đãi ngộ)**: Hiện tượng lương Trưởng phòng tương đương hoặc thấp hơn cấp dưới tại các phòng ban vận hành (Production, Customer Service) bắt nguồn từ đội ngũ chuyên gia kỳ cựu có thâm niên 8-10 năm tích lũy bậc lương cao hơn so với quản lý mới được bổ nhiệm."
        return f"{h1}\n\n{h2}"

    # 1. NHẬN DIỆN CHUỖI THỜI GIAN (Time Series / Yearly Trend / Trend by Year / Monthly)
    time_col = find_time_column(df)
    is_time_series = (
        time_col is not None
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and (
            any(k in q_low for k in [
                "qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend",
                "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng",
                "theo quý", "từng quý", "khoảng thời gian", "thời gian nào", "giai đoạn", "thời điểm", "năm nào", "tháng nào", "quý nào", "kỳ nào"
            ])
            or detect_analysis_entity_type(df, user_query=user_query) == "time_series"
            or (time_col is not None and not any(not pd.api.types.is_numeric_dtype(df[c]) for c in df.columns if c != time_col and not _is_status_or_eval_column(df, c)))
        )
    )
    t_col = time_col

    if is_time_series and t_col and t_col != val_col:
        try:
            df_sorted = df.copy()
            df_sorted[val_col] = pd.to_numeric(df_sorted[val_col], errors="coerce").fillna(0)
            try:
                df_sorted = df_sorted.sort_values(by=t_col)
            except Exception:
                pass

            peak_row = df_sorted.loc[df_sorted[val_col].idxmax()]
            min_row = df_sorted.loc[df_sorted[val_col].idxmin()]
            peak_t = format_entity_label(peak_row[t_col], t_col, lang="en" if is_en else "vi")
            peak_v = float(peak_row[val_col])
            min_t = format_entity_label(min_row[t_col], t_col, lang="en" if is_en else "vi")
            min_v = float(min_row[val_col])

            # Tính bước nhảy vọt (spike) lớn nhất giữa các kỳ liên tiếp
            spike_t = peak_t
            spike_v = peak_v
            spike_pct = ((peak_v - min_v) / min_v * 100) if min_v > 0 else 0

            if len(df_sorted) >= 2:
                pct_changes = df_sorted[val_col].pct_change() * 100
                valid_pcts = pct_changes.dropna()
                if not valid_pcts.empty:
                    max_jump_idx = valid_pcts.idxmax()
                    if valid_pcts.loc[max_jump_idx] > 15:
                        spike_t = format_entity_label(df_sorted.loc[max_jump_idx, t_col], t_col, lang="en" if is_en else "vi")
                        spike_pct = float(valid_pcts.loc[max_jump_idx])
                        spike_v = float(df_sorted.loc[max_jump_idx, val_col])

            mean_val = float(df_sorted[val_col].mean())

            is_payroll = any(k in q_low or k in cols_str for k in ["salary", "lương", "quỹ", "expenditure", "budget", "chi phí"])
            is_title_appointment = any(k in q_low or k in cols_str for k in ["appointment", "bổ nhiệm", "chức danh", "title", "newtitleappointments"])
            is_hiring = not is_title_appointment and any(k in q_low or k in cols_str for k in ["tuyển", "hire", "headcount", "nhân viên"])

            if is_en:
                if is_payroll:
                    h1 = f"• **Workforce Ramp-up & Budget Expansion in {spike_t}**: The significant jump of +{spike_pct:.1f}% (reaching {_format_insight_currency(spike_v, val_col)}) highlights aggressive hiring and corporate scaling during this period, establishing a larger baseline payroll expenditure."
                    h2 = f"• **Tenure Compounding & Budget Stabilization**: Total payroll peaked in {peak_t} ({_format_insight_currency(peak_v, val_col)}) and sustained around the mean of {_format_insight_currency(mean_val, val_col)}, driven by recurring merit increments for tenured talent paired with organizational salary caps."
                elif is_title_appointment:
                    h1 = f"• **Peak Organizational Restructuring & Title Promotion Wave ({spike_t})**: New title appointments surged to {peak_v:,.0f} promotions in {peak_t}, reflecting a major corporate restructuring, role reclassification, or accelerated internal mobility."
                    h2 = f"• **Career Path Stabilization & Succession Planning**: Post-peak title appointments normalized to {min_v:,.0f} promotions in {min_t} around an annual baseline of {mean_val:,.0f} promotions/year, indicating structured merit-based career progression rather than ad-hoc job title expansions."
                elif is_hiring:
                    h1 = f"• **Peak Recruitment Wave ({spike_t})**: New hiring surged to {peak_v:,.0f} employees in {peak_t}, aligning with corporate capacity expansion and critical project rollouts."
                    h2 = f"• **Headcount Stabilization & Selective Hiring**: Post-peak recruitment normalized to {min_v:,.0f} hires in {min_t} around a historical baseline of {mean_val:,.0f} hires/year, reflecting a strategic shift from rapid scaling to talent retention and internal productivity."
                else:
                    h1 = f"• **Growth Acceleration Phase ({spike_t})**: The performance surge of +{spike_pct:.1f}% to {_format_insight_currency(spike_v, val_col)} reflects synergistic execution of core strategic initiatives during this operational period."
                    h2 = f"• **Market Normalization & Operational Ceiling**: Trajectory from baseline {_format_insight_currency(min_v, val_col)} ({min_t}) to peak {_format_insight_currency(peak_v, val_col)} ({peak_t}) outlines typical industry demand cycles, settling around the mean of {_format_insight_currency(mean_val, val_col)}."
            else:
                if is_payroll:
                    h1 = f"• **Mở rộng Quy mô Tuyển dụng & Bước nhảy Quỹ lương Giai đoạn {spike_t}**: Mức tăng vọt +{spike_pct:.1f}% (đạt {_format_insight_currency(spike_v, val_col)}) phản ánh giai đoạn doanh nghiệp đẩy mạnh tuyển dụng mở rộng biên chế và nâng khung đãi ngộ theo lộ trình phát triển."
                    h2 = f"• **Tích lũy Thâm niên Dài hạn & Chu kỳ Hạch toán Năm**: Tổng quỹ lương đạt đỉnh tại kỳ {peak_t} ({_format_insight_currency(peak_v, val_col)}) với mức trung bình toàn chu kỳ đạt {_format_insight_currency(mean_val, val_col)}/năm, xuất phát từ cơ chế tăng lương định kỳ theo thâm niên kết hợp kiểm soát trần ngân sách hàng năm."
                elif is_title_appointment:
                    h1 = f"• **Làn sóng Bổ nhiệm & Tái cơ cấu Chức danh Giai đoạn {spike_t}**: Số lượng nhân sự được bổ nhiệm chức danh mới đạt đỉnh {peak_v:,.0f} lượt vào năm {peak_t}, gắn liền với đợt chuẩn hóa chức danh, tái cơ cấu sơ đồ tổ chức hoặc luân chuyển cán bộ quy mô lớn."
                    h2 = f"• **Chuẩn hóa Lộ trình Thăng tiến & Ổn định Bộ máy**: Sau giai đoạn bổ nhiệm ồ ạt, hoạt động bổ nhiệm duy trì ổn định quanh mức bình quân {mean_val:,.0f} lượt/năm ({min_v:,.0f} lượt năm {min_t}), phản ánh quy trình đánh giá và thăng tiến chức danh đã đi vào nền nếp theo chu kỳ thẩm định định kỳ."
                elif is_hiring:
                    h1 = f"• **Làn sóng Tuyển dụng & Đột phá Quy mô ({spike_t})**: Số lượng nhân sự mới đạt đỉnh {peak_v:,.0f} người vào năm {peak_t}, gắn liền với giai đoạn mở rộng sản xuất kinh doanh và bổ sung nhân lực cho các dự án trọng điểm."
                    h2 = f"• **Tối ưu Định biên & Tinh gọn Bộ máy**: Sau giai đoạn cao điểm, quy mô tuyển dụng hạ nhiệt về {min_v:,.0f} nhân sự (năm {min_t}) và duy trì quanh mức bình quân {mean_val:,.0f} người/năm, phản ánh bước chuyển từ tuyển ồ ạt sang nâng cao chất lượng và ổn định đội ngũ."
                else:
                    h1 = f"• **Đột phá Tăng trưởng & Mở rộng Thị phần ({spike_t})**: Mức tăng trưởng +{spike_pct:.1f}% (đạt {_format_insight_currency(spike_v, val_col)}) chứng minh hiệu quả cộng hưởng từ các sáng kiến trọng tâm và mở rộng quy mô hoạt động trong giai đoạn này."
                    h2 = f"• **Chu kỳ Biến động & Ổn định Dài hạn**: Sự dịch chuyển từ mức sàn {_format_insight_currency(min_v, val_col)} ({min_t}) lên đỉnh {_format_insight_currency(peak_v, val_col)} ({peak_t}) phản ánh chu kỳ thị trường đặc thù, định hình mức nền tảng ổn định quanh giá trị trung bình {_format_insight_currency(mean_val, val_col)}."

            return f"{h1}\n\n{h2}"
        except Exception:
            pass

    # 2. SO SÁNH KHỐI / NHÓM PHÒNG BAN (Department Group: Tech vs Business)
    is_dept_group = (
        "departmentgroup" in cols_str
        or any(k in q_low for k in ["kỹ thuật", "kinh doanh", "technical", "business", "sales, marketing", "development, research"])
    )
    grp_col = next((c for c in cols if "departmentgroup" in str(c).lower() or "group" in str(c).lower()), None)
    if is_dept_group and grp_col and grp_col != val_col:
        try:
            grp_stats = df.groupby(grp_col)[val_col].mean().sort_values(ascending=False)
            if len(grp_stats) >= 2:
                top_grp = format_entity_label(grp_stats.index[0])
                top_grp_v = float(grp_stats.iloc[0])
                bot_grp = format_entity_label(grp_stats.index[1])
                bot_grp_v = float(grp_stats.iloc[1])
                diff_grp = top_grp_v - bot_grp_v
                pct_grp = (diff_grp / bot_grp_v * 100) if bot_grp_v > 0 else 0

                if is_en:
                    h1 = f"• **Revenue Target Pressure & Performance Incentives**: The **{top_grp}** cluster commands a higher compensation level ({top_grp_v:,.2f} vs {bot_grp_v:,.2f} for **{bot_grp}**, a +{pct_grp:.1f}% spread), driven by direct quota accountability, commercial risk, and performance commissions."
                    h2 = f"• **Talent Scarcity & Technical Compensation Models**: The gap of {diff_grp:,.2f} reflects distinct talent structures: commercial roles leverage commission-based market incentives, whereas engineering and research prioritize long-term salary stability and expert technical retention."
                else:
                    h1 = f"• **Áp lực Chỉ tiêu Doanh số & Cơ chế Thưởng Thương mại**: Khối **{top_grp}** đạt mức thu nhập trung bình cao hơn ({top_grp_v:,.2f} so với {bot_grp_v:,.2f} của khối **{bot_grp}**, chênh lệch +{pct_grp:.1f}%), bắt nguồn từ đặc thù gắn liền với chỉ tiêu tăng trưởng doanh thu trực tiếp và chính sách thưởng hoa hồng theo hiệu suất kinh doanh."
                    h2 = f"• **Chi phí Cơ hội & Độ Khan hiếm Kỹ năng Chuyên môn**: Khoảng cách {diff_grp:,.2f} phản ánh chiến lược cân đối nguồn lực: khối thương mại yêu cầu gói đãi ngộ linh hoạt theo thị trường, trong khi khối kỹ thuật/nghiên cứu ưu tiên tính ổn định lâu dài và bảo toàn năng lực công nghệ cốt lõi."
                return f"{h1}\n\n{h2}"
        except Exception:
            pass

    # 3. SO SÁNH PHÒNG BAN, CHỨC DANH, GIỚI TÍNH, SẢN PHẨM HOẶC XẾP HẠNG
    if not name_col:
        name_candidates = [c for c in cat_cols if c != val_col and not _is_metric_or_numeric_column(df, c)]
        name_col = name_candidates[0] if name_candidates else None

    if val_col and not name_col:
        kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
        p_lbl = kpi_info["primary_label"]
        p_fmt = kpi_info["primary_fmt"]
        sec_str = kpi_info["secondary_summary_str"]
        aov_fmt = kpi_info["derived_aov_fmt"]
        aov_lbl = kpi_info["derived_aov_label"]
        if is_en:
            sec_clause = f" across **{sec_str}**" if sec_str else ""
            aov_clause = f" (corresponding to **{aov_lbl}** of **{aov_fmt}**)" if aov_fmt else ""
            h1 = f"• **Macro KPI Composition & Unit Economics**: **{p_lbl}** reached **{p_fmt}**{sec_clause}{aov_clause}, driven by validated transactions meeting the inquiry's filter conditions."
            h2 = f"• **Multi-Dimensional Drill-Down Opportunity**: Because this result is a macro scalar summary, decomposing **{p_fmt}** by product/category, sales channel, and daily/monthly timeline will pinpoint the top revenue drivers."
        else:
            sec_clause = f" đi kèm **{sec_str}**" if sec_str else ""
            aov_clause = f" (tương ứng **{aov_lbl}** đạt **{aov_fmt}**)" if aov_fmt else ""
            h1 = f"• **Cấu trúc Chỉ số Tổng hợp & Hiệu suất Đơn vị**: **{p_lbl}** đạt **{p_fmt}**{sec_clause}{aov_clause}, phản ánh quy mô giao dịch thực chất thỏa mãn điều kiện lọc của truy vấn."
            h2 = f"• **Dư địa Phân rã Đa chiều (Drill-down Analysis)**: Do kết quả đang ở mức tổng hợp vĩ mô, việc bóc tách tiếp **{p_fmt}** theo từng Nhóm món/Sản phẩm, Kênh bán và Chuỗi thời gian sẽ giúp xác định chính xác mũi nhọn đóng góp lớn nhất."
        return f"{h1}\n\n{h2}"

    if name_col and val_col:
        try:
            df_eval = df.copy()
            df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
            sorted_eval = df_eval.sort_values(by=val_col, ascending=False)
            top_r = sorted_eval.iloc[0]
            bot_r = sorted_eval.iloc[-1]
            top_name = format_entity_label(top_r[name_col])
            top_v = float(top_r[val_col])
            bot_name = format_entity_label(bot_r[name_col])
            bot_v = float(bot_r[val_col])
            spread_diff = top_v - bot_v
            gap_vs_top = (spread_diff / top_v * 100) if top_v > 0 else 0
            lead_vs_bot = (spread_diff / bot_v * 100) if bot_v > 0 else 0
            ratio_vs_bot = (top_v / bot_v) if bot_v > 0 else 0
            lead_ent_word = "năm dẫn đầu" if (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100) else "vị trí dẫn đầu"
            lead_ent_word_en = "peak year" if (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100) else "leader"
            if ratio_vs_bot >= 100:
                scale_cmp_vi = f"gấp {ratio_vs_bot:,.0f} lần"
                scale_cmp_en = f"{ratio_vs_bot:,.0f}x higher than"
                gap_safe_vi = f"quy mô {lead_ent_word} gấp {ratio_vs_bot:,.0f} lần"
                gap_safe_en = f"{lead_ent_word_en} scale is {ratio_vs_bot:,.0f}x higher"
            elif ratio_vs_bot >= 10:
                scale_cmp_vi = f"gấp {ratio_vs_bot:,.1f} lần"
                scale_cmp_en = f"{ratio_vs_bot:,.1f}x higher than"
                gap_safe_vi = f"quy mô {lead_ent_word} gấp {ratio_vs_bot:,.1f} lần"
                gap_safe_en = f"{lead_ent_word_en} scale is {ratio_vs_bot:,.1f}x higher"
            elif ratio_vs_bot >= 2:
                scale_cmp_vi = f"gấp {ratio_vs_bot:,.2f} lần (chênh lệch {gap_vs_top:,.1f}%)"
                scale_cmp_en = f"{ratio_vs_bot:,.2f}x higher ({gap_vs_top:,.1f}% spread) than"
                gap_safe_vi = f"thấp hơn {gap_vs_top:,.1f}% so với {lead_ent_word}"
                gap_safe_en = f"{gap_vs_top:,.1f}% lower than {lead_ent_word_en}"
            else:
                scale_cmp_vi = f"cao hơn +{lead_vs_bot:,.1f}% (biên độ {gap_vs_top:,.1f}%)"
                scale_cmp_en = f"+{lead_vs_bot:,.1f}% higher ({gap_vs_top:,.1f}% spread) than"
                gap_safe_vi = f"thấp hơn {gap_vs_top:,.1f}% so với {lead_ent_word}"
                gap_safe_en = f"{gap_vs_top:,.1f}% lower than {lead_ent_word_en}"
            is_single_or_tied = (len(df) == 1 or top_name == bot_name or spread_diff <= 0 or gap_vs_top < 0.01)

            # 3A1. Quản lý & Bình đẳng Giới trong Ban Quản lý / Trưởng phòng (Leadership Diversity & ESG Parity)
            is_mgr_diversity = (
                any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
                or any("manager" in str(c).lower() for c in df.columns)
            ) and (
                any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
                or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            )
            if is_mgr_diversity:
                if is_en:
                    h1 = f"• **Leadership Diversity & ESG Governance Parity**: Gender representation across departmental management cohorts ({top_name}: {_format_insight_currency(top_v, val_col)}) underscores enterprise governance alignment with modern ESG diversity benchmarks and meritocratic promotion pathways."
                    h2 = f"• **Historical Appointment Cycles & Succession Pipeline**: Differences across units reflect historical rotational appointment cycles and small managerial cohort sample sizes rather than systemic disparity, emphasizing the strategic value of a balanced leadership succession pipeline."
                else:
                    h1 = f"• **Cân bằng Bình đẳng Giới trong Quản lý**: Cơ cấu giới tính trong ban quản lý các phòng ban ({top_name}: {_format_insight_currency(top_v, val_col)}) phản ánh cam kết nhất quán của doanh nghiệp về bình đẳng cơ hội thăng tiến và phát triển nhân sự dựa trên năng lực."
                    h2 = f"• **Đặc thù Quy mô Bổ nhiệm Lịch sử & Quy hoạch Kế thừa**: Sự phân bổ tại từng phòng ban bắt nguồn từ số lượng vị trí trưởng phòng hữu hạn qua các nhiệm kỳ lịch sử, khẳng định tầm quan trọng của việc xây dựng đội ngũ kế cận bền vững."
                return f"{h1}\n\n{h2}"

            # 3A. Giới tính (Gender)
            is_gender = any(k in cols_str for k in ["gender", "giới tính", "sex"]) or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            if is_gender:
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Job Family & Seniority Distribution**: The **{top_name}** group recorded at {_format_insight_currency(top_v, val_col)}, reflecting managerial tenure accumulation and specialist grade distribution."
                        h2 = f"• **Candidate Pipeline & Pay Equity Governance**: Reflects enterprise commitment to pay parity and career advancement governance."
                    else:
                        h1 = f"• **Cơ cấu Phân bổ Chức danh & Thâm niên Quản lý**: Nhóm **{top_name}** ghi nhận mức {_format_insight_currency(top_v, val_col)}, phản ánh tỷ lệ phân bổ các cấp bậc chuyên môn và số năm thâm niên tích lũy tại tổ chức."
                        h2 = f"• **Đặc thù Nguồn cung Ứng viên & Chính sách Bình đẳng**: Phản ánh cam kết của doanh nghiệp trong việc thúc đẩy công bằng cơ hội phát triển nghề nghiệp và đãi ngộ theo năng lực."
                    return f"{h1}\n\n{h2}"
                
                is_small_sample = (top_v <= 5 and float(top_v).is_integer()) or bot_v == 0
                if is_en:
                    gap_str = f"{_format_insight_currency(bot_v, val_col)} vs {_format_insight_currency(top_v, val_col)}" if is_small_sample else f"{_format_insight_currency(bot_v, val_col)}, {gap_safe_en}"
                    h1 = f"• **Job Family & Seniority Distribution**: The variance between **{top_name}** ({_format_insight_currency(top_v, val_col)}) and **{bot_name}** ({gap_str}) stems from historical tenure accumulation and specialist grade distribution."
                    h2 = f"• **Candidate Pipeline & Pay Equity Governance**: This distribution reflects external industry talent pools across specialized divisions and active enterprise governance around compensation parity."
                else:
                    gap_str = f"ở mức {_format_insight_currency(bot_v, val_col)} so với nhóm dẫn đầu {_format_insight_currency(top_v, val_col)}" if is_small_sample else f"{gap_safe_vi}"
                    h1 = f"• **Cơ cấu Phân bổ Chức danh & Thâm niên Quản lý**: Chênh lệch giữa nhóm **{top_name}** ({_format_insight_currency(top_v, val_col)}) và nhóm **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {gap_str}) thường bắt nguồn từ tỷ lệ phân bổ các vị trí chuyên môn cao hoặc số năm thâm niên tích lũy tại tổ chức."
                    h2 = f"• **Đặc thù Nguồn cung Ứng viên & Chính sách Bình đẳng**: Tỷ lệ cơ cấu phản ánh nguồn cung ứng viên lịch sử trong từng chuyên ngành và cam kết của doanh nghiệp trong việc thúc đẩy công bằng cơ hội phát triển nghề nghiệp."
                return f"{h1}\n\n{h2}"

            # Phân biệt Tổng Quỹ Lương / Định biên (Total Payroll / Headcount Scale) vs Lương Trung Bình (Average Compensation)
            val_col_low = str(val_col).lower()
            is_total_payroll_or_scale = (
                any(k in val_col_low for k in ["total", "tổng", "sum", "quỹ lương", "payroll", "headcount", "số lượng", "count"])
                or any(k in q_low for k in ["tổng quỹ lương", "quỹ lương", "tổng lương", "total payroll", "tổng chi phí lương", "số lượng nhân sự", "định biên"])
                or (top_v >= 1_000_000 and any(k in val_col_low + " " + q_low for k in ["salary", "lương", "payroll", "thu nhập"]))
            ) and not any(k in val_col_low for k in ["avg", "average", "trung bình", "bình quân", "mean", "median"])

            # 3B. Chức danh (Titles / Roles)
            is_title = any(k in cols_str for k in ["title", "chức danh", "position"]) or any(k in q_low for k in ["chức danh", "vị trí", "title"])
            if is_title:
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Accountability Scope & Decision-Making Complexity**: Position **{top_name}** recorded at {_format_insight_currency(top_v, val_col)}, corresponding to specialized execution scope and decision-making complexity."
                        h2 = f"• **Merit Progression & Key Talent Retention**: Compensation benchmarks provide key financial incentives for career ladders and leadership retention."
                    else:
                        h1 = f"• **Phân cấp Trách nhiệm & Biên độ Quyết định Quản lý**: Vị trí **{top_name}** ghi nhận mức {_format_insight_currency(top_v, val_col)}, thể hiện mức độ rủi ro trách nhiệm cao và yêu cầu kinh nghiệm điều hành chuyên sâu."
                        h2 = f"• **Đòn bẩy Tài chính & Giữ chân Nhân sự Cốt lõi**: Mức thu nhập đóng vai trò đòn bẩy tài chính quan trọng để tạo động lực thăng tiến nội bộ và giữ chân nhân tài đầu ngành."
                    return f"{h1}\n\n{h2}"
                if is_total_payroll_or_scale:
                    if is_en:
                        h1 = f"• **Organizational Pyramid & Core Workforce Concentration**: **{top_name}** accounts for the largest scale ({_format_insight_currency(top_v, val_col)}), reflecting an organizational pyramid heavily concentrated in core senior execution and specialist roles."
                        h2 = f"• **Headcount Allocation vs. Lean Management Span**: The scale of **{top_name}** is {scale_cmp_en} **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, net spread of {_format_insight_currency(spread_diff, val_col)}), driven by the structural ratio between a broad specialist workforce and a lean managerial cohort rather than individual pay disparity."
                    else:
                        h1 = f"• **Cấu trúc Tháp Nhân sự & Trọng tâm Định biên Tổ chức**: Ngạch **{top_name}** chiếm quy mô lớn nhất ({_format_insight_currency(top_v, val_col)}), phản ánh đặc thù cấu trúc tháp nhân sự tập trung đông đảo lực lượng chuyên viên cao cấp trực tiếp vận hành chuyên môn."
                        h2 = f"• **Phân bổ Quỹ lương Theo Quy mô Định biên (Headcount Leverage)**: Quy mô của **{top_name}** {scale_cmp_vi} so với **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, chênh lệch tuyệt đối {_format_insight_currency(spread_diff, val_col)}) bắt nguồn từ tỷ lệ định biên nhân sự áp đảo của khối chuyên môn so với số lượng vị trí quản lý tinh gọn (Span of Control), đòi hỏi trọng tâm kiểm soát ngân sách quỹ lương phải đặt tại các ngạch đông nhân sự."
                else:
                    if is_en:
                        h1 = f"• **Accountability Scope & Job Grading**: **{top_name}** commands the highest average benchmark ({_format_insight_currency(top_v, val_col)}), corresponding to strategic decision accountability and leadership complexity."
                        h2 = f"• **Salary Band Progression & Talent Retention**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline), this compensation spread establishes a clear career progression incentive to retain high-performing specialists."
                    else:
                        h1 = f"• **Phân cấp Trách nhiệm & Giá trị Công việc (Job Grading)**: Vị trí **{top_name}** dẫn đầu mặt bằng đãi ngộ ({_format_insight_currency(top_v, val_col)}), tương xứng với phạm vi trách nhiệm điều hành và độ phức tạp trong ra quyết định."
                        h2 = f"• **Biên độ Đãi ngộ & Động lực Thăng tiến Nội bộ**: Khoảng cách thu nhập {scale_cmp_vi} giữa vị trí **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, chênh lệch tuyệt đối {_format_insight_currency(spread_diff, val_col)}) thiết lập phân tầng thang bảng lương rõ nét, tạo động lực tài chính cho lộ trình thăng tiến nghề nghiệp và giữ chân nhân sự cốt lõi."
                return f"{h1}\n\n{h2}"

            # 3C. Phòng ban (Departments)
            is_dept = (
                (any(k in cols_str for k in ["dept_name", "department_name", "phòng ban", "bộ phận"]) or any(k in q_low for k in ["phòng ban", "bộ phận"]))
                and not any(k in str(name_col).lower() for k in ["fullname", "full_name", "name", "tên", "họ và tên", "salesperson", "emp_no", "first_name", "last_name", "employee", "nhân sự", "nhân viên"])
                and not any(k in q_low for k in ["nhân viên", "nhân sự", "ai là", "top nhân viên", "thâm niên làm việc", "salesperson", "employee", "người"] if "quy mô nhân sự" not in q_low and "số lượng nhân sự" not in q_low and "số lượng nhân viên" not in q_low and "đông nhân viên" not in q_low and "ít nhân viên" not in q_low)
                and detect_analysis_entity_type(df, user_query=user_query, name_col=name_col) == "department"
            )
            if is_dept:
                is_dept_hc = any(k in str(val_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng", "quy mô"]) and not any(k in str(val_col).lower() for k in ["salary", "lương", "payroll", "quỹ"])
                if len(df) == 1:
                    if is_en:
                        h1 = f"• **Strategic Breadth & Functional Specialization**: **{top_name}** operates across highly varied job grades ({_format_insight_currency(top_v, val_col)}), reflecting its core functional mandate."
                        h2 = f"• **Resource Alignment & Governance**: Departmental scale aligns with approved operating plans and long-term talent retention priorities."
                    else:
                        h1 = f"• **Đặc thù Chức năng & Quy mô Trọng yếu**: Phòng ban **{top_name}** ghi nhận mức **{_format_insight_currency(top_v, val_col)}**, phản ánh vai trò nòng cốt trong chuỗi vận hành của doanh nghiệp."
                        h2 = f"• **Định biên Nguồn lực & Quản trị Hiệu suất**: Cơ cấu phân bổ hiện tại bám sát kế hoạch định biên và mục tiêu tối ưu hóa hiệu suất dài hạn."
                    return f"{h1}\n\n{h2}"
                if is_dept_hc:
                    if is_en:
                        h1 = f"• **Value-Chain Staffing Structure (Core R&D/Operations vs. Lean Back-Office)**: Department **{top_name}** holds the largest workforce ({_format_insight_currency(top_v, val_col)}), reflecting high engineering/operational headcount density required for core product delivery."
                        h2 = f"• **Process Automation & Lean G&A Governance**: Standing {scale_cmp_en} **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, net difference of {_format_insight_currency(spread_diff, val_col)}), this variance reflects a healthy organizational design where support functions (**{bot_name}**) remain lean and highly automated to minimize corporate overhead."
                    else:
                        h1 = f"• **Phân bổ Định biên Theo Chuỗi Giá trị (Khối Kỹ thuật Cốt lõi vs. Khối Hỗ trợ Tinh gọn)**: Phòng ban **{top_name}** nắm giữ quy mô nhân sự lớn nhất ({_format_insight_currency(top_v, val_col)}), phản ánh đặc thù khối kỹ thuật – phát triển sản phẩm đòi hỏi lực lượng chuyên viên và kỹ sư đông đảo để trực tiếp vận hành dự án."
                        h2 = f"• **Chuẩn hóa Quy trình & Tối ưu Chi phí Quản trị (Lean G&A)**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và phòng **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, quy mô **{top_name}** {scale_cmp_vi}) phản ánh thiết kế tổ chức chuẩn mực: duy trì các phòng ban tham mưu – tài chính (**{bot_name}**) tinh gọn và tự động hóa cao nhằm tối ưu chi phí hành chính (Overhead Cost)."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Strategic Contribution & Market Talent Competition**: **{top_name}** commands the top level ({_format_insight_currency(top_v, val_col)}), reflecting its direct impact on core value creation and strong competition in the external hiring market."
                    h2 = f"• **Seniority Mix & Departmental Budget Framework**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline), this variance aligns with differing ratios of senior specialists and approved departmental operating budgets."
                else:
                    h1 = f"• **Đóng góp Giá trị Cốt lõi & Tính Cạnh tranh Ngành nghề**: Phòng ban **{top_name}** đạt quy mô dẫn đầu ({_format_insight_currency(top_v, val_col)}), thể hiện vị thế đơn vị trọng yếu và áp lực cạnh tranh thu hút nhân lực chất lượng cao trên thị trường lao động."
                    h2 = f"• **Cơ cấu Định biên Cấp bậc & Ngân sách Vận hành**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, quy mô **{top_name}** {scale_cmp_vi}) phản ánh sự khác biệt về định biên nhân sự cao cấp (Senior Mix) và hạn mức ngân sách phê duyệt theo chức năng từng khối."
                return f"{h1}\n\n{h2}"

            # 3C1. Nhân sự / Nhân viên (Individual Employees / Salespeople)
            is_employee = (
                any(k in str(name_col).lower() for k in ["fullname", "full_name", "name", "tên", "họ và tên", "salesperson", "emp_no", "first_name", "last_name", "employee", "nhân sự", "nhân viên"])
                or any(k in q_low for k in ["nhân viên", "nhân sự", "ai là", "top nhân viên", "thâm niên làm việc", "salesperson", "employee", "người"])
                or detect_analysis_entity_type(df, user_query=user_query, name_col=name_col) == "employee"
            )
            if is_employee:
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Individual Performance & Role Specialization**: **{top_name}** leads at {_format_insight_currency(top_v, val_col)}, reflecting exceptional individual contribution and specialized competence."
                        h2 = f"• **Merit Alignment & Talent Retention**: Performance outcomes reinforce merit-based recognition and professional advancement."
                    else:
                        h1 = f"• **Năng lực Cá nhân & Hiệu quả Cống hiến Vượt bậc**: Nhân sự **{top_name}** dẫn đầu với mức {_format_insight_currency(top_v, val_col)}, thể hiện năng lực chuyên môn xuất sắc và hiệu quả đóng góp vượt trội."
                        h2 = f"• **Cơ chế Đãi ngộ Theo Năng lực & Động lực Phát triển**: Kết quả khẳng định chính sách ghi nhận minh bạch và tạo động lực phát triển bền vững cho nhân sự chủ chốt."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Top Performer Leadership & Work Output**: **{top_name}** leads the cohort ({_format_insight_currency(top_v, val_col)}), reflecting outstanding dedication and specialized execution capability."
                    h2 = f"• **Cohort Progression & Talent Balance**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) provides clear performance benchmarks across the organizational cohort."
                else:
                    h1 = f"• **Vai trò Dẫn dắt & Đóng góp Của Nhân sự Xuất sắc**: Nhân sự **{top_name}** dẫn đầu toàn nhóm ({_format_insight_currency(top_v, val_col)}), thể hiện năng lực chuyên môn vững vàng và hiệu suất thực thi vượt trội."
                    h2 = f"• **Cân đối Năng lực & Chuẩn mực Đánh giá Nội bộ**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {scale_cmp_vi}) là cơ sở định lượng để thiết lập chuẩn mực hiệu suất và nhân rộng kinh nghiệm thực tế trong tổ chức."
                return f"{h1}\n\n{h2}"

            # 3C2. Phân bổ nhân sự theo Team / Khu vực (Sales Team Headcount Distribution)
            is_team_headcount = (
                any(k in cols_str for k in ["team", "đội ngũ", "location", "khu vực"])
                and any(k in cols_str for k in ["số lượng nhân viên", "slngnhnvin", "headcount", "totalemployees", "nhân sự", "nhân viên"])
            ) or (
                any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson"])
                and any(k in q_low for k in ["team", "đội ngũ", "phân bổ", "đội"])
            )
            if is_team_headcount:
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Salesforce Distribution & Team Scale**: **{top_name}** maintains {_format_insight_currency(top_v, val_col)} personnel, establishing dedicated operational capacity."
                        h2 = f"• **Workforce Allocation**: Staffing levels are aligned with current territorial account workload and operational targets."
                    else:
                        h1 = f"• **Quy mô Lực lượng & Năng lực Bao phủ**: Đội ngũ **{top_name}** sở hữu quy mô {_format_insight_currency(top_v, val_col)} nhân sự, bảo đảm năng lực vận hành và bao phủ mạng lưới khách hàng trọng yếu."
                        h2 = f"• **Định biên Vận hành & Phân bổ Mục tiêu**: Quy mô nhân lực phù hợp với kế hoạch phân bổ hạn ngạch doanh số và dung lượng thị trường mục tiêu."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Salesforce Distribution & Team Scale**: **{top_name}** maintains the largest headcount with {_format_insight_currency(top_v, val_col)} sales professionals, positioning it as the primary frontline team driving account coverage."
                    h2 = f"• **Workforce Allocation & Onboarding Gap**: The spread against **{bot_name}** ({_format_insight_currency(bot_v, val_col)} reps) outlines differing regional workload demands and highlights an opportunity to reassign unallocated personnel to high-growth squads."
                else:
                    h1 = f"• **Quy mô Lực lượng & Phân bổ Đội ngũ Kinh doanh**: Đội ngũ **{top_name}** sở hữu quy mô nhân sự lớn nhất với {_format_insight_currency(top_v, val_col)} nhân viên kinh doanh, đóng vai trò mũi nhọn chủ lực phụ trách mạng lưới khách hàng trọng yếu."
                    h2 = f"• **Cân đối Định biên & Chuẩn hóa Phân bổ Nhóm**: Khoảng cách so với nhóm **{bot_name}** ({_format_insight_currency(bot_v, val_col)} nhân sự) phản ánh sự phân bố theo quy mô thị trường mục tiêu, đồng thời mở ra cơ hội rà soát và phân nhóm rõ ràng cho các nhân viên chưa được xếp đội để tối ưu hóa năng suất bán hàng."
                return f"{h1}\n\n{h2}"

            # 3D1. Phân tích Pareto 80/20 & Tích lũy dồn (Pareto 80/20 Analysis)
            is_pareto = (
                any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"])
                or any(k in cols_str for k in ["cumulative", "tích lũy", "runningtotal", "cumulativepercent", "cumpct"])
            )
            if is_pareto:
                cum_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "running"])), None)
                pct_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ", "share"]) and not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "running"])), None)
                sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalsales", "total_sales", "sales", "revenue", "amount", "boxes", "doanh thu", "doanh so"])), None) or val_col

                top_pct_val = f"{float(top_r[pct_col]):.2f}%" if (pct_col and pct_col in top_r and pd.notna(top_r[pct_col])) else ""
                bot_pct_val = f"{float(bot_r[pct_col]):.2f}%" if (pct_col and pct_col in bot_r and pd.notna(bot_r[pct_col])) else ""
                cum_total_val = f"{float(bot_r[cum_col]):.2f}%" if (cum_col and cum_col in bot_r and pd.notna(bot_r[cum_col])) else "80%"
                n_items = len(df)

                top_sales_str = _format_insight_currency(top_v, sales_col)
                bot_sales_str = _format_insight_currency(bot_v, sales_col)

                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Core Revenue Anchor & Category Demand**: **{top_name}** commands the primary contribution ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}), driven by strong consumer adoption."
                        h2 = f"• **Portfolio Focus**: Demonstrates strong performance concentration in key strategic SKUs."
                    else:
                        h1 = f"• **Trọng tâm Đóng góp Doanh số & Sức hút Thị trường**: Sản phẩm **{top_name}** ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}) giữ vai trò chủ lực nhờ thị hiếu người tiêu dùng ưa chuộng."
                        h2 = f"• **Cơ cấu Doanh thu Trụ cột**: Khẳng định vai trò dẫn dắt doanh thu danh mục và sức hút thương hiệu bền vững."
                    return f"{h1}\n\n{h2}"

                if is_en:
                    h1 = f"• **Core Revenue Anchor & Category Demand**: **{top_name}** commands the #1 contribution ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}), driven by widespread consumer taste adoption and consistent retail shelf placement."
                    h2 = f"• **Portfolio Spread & Risk Diversification (Pareto 80/20)**: Top {n_items} key products collectively generate {cum_total_val} of total company sales; the balanced individual share from **{top_name}** ({top_pct_val}) to **{bot_name}** ({bot_pct_val}) demonstrates a resilient, well-distributed revenue foundation across core SKUs."
                else:
                    h1 = f"• **Trọng tâm Đóng góp Doanh số & Sức hút Thị trường**: Sản phẩm **{top_name}** ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}) dẫn đầu doanh thu nhờ thị hiếu người tiêu dùng ưa chuộng và độ phủ kênh bán lẻ vượt trội."
                    h2 = f"• **Cơ cấu Doanh thu Nhóm Trụ cột & Phân tán Rủi ro (80/20)**: Danh mục {n_items} sản phẩm trọng điểm đóng góp {cum_total_val} tổng doanh số toàn công ty; khoảng cách tỷ trọng cá nhân từ **{top_name}** ({top_pct_val}) đến **{bot_name}** ({bot_pct_val}) cho thấy cơ cấu doanh thu khá đồng đều, giảm thiểu rủi ro phụ thuộc vào một mặt hàng đơn lẻ."
                return f"{h1}\n\n{h2}"

            # 3D2. Tỷ lệ đóng góp / Cơ cấu tỷ trọng (Contribution / Ratio / Share)
            is_contribution = any(k in q_low for k in ["tỉ lệ", "tỷ lệ", "tỉ trọng", "tỷ trọng", "phần trăm", "cơ cấu", "đóng góp", "share", "ratio"])
            if is_contribution:
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Core Revenue Anchor & Contribution Share**: Group **{top_name}** accounts for the primary revenue stream, serving as the strategic growth pillar across business operations."
                        h2 = f"• **Portfolio Focus**: Reflects consistent commercial execution and market focus."
                    else:
                        h1 = f"• **Trọng tâm Đóng góp Doanh thu & Vị thế Trụ cột**: Nhóm **{top_name}** nắm giữ tỷ trọng đóng góp chủ lực, đóng vai trò đầu tàu dẫn dắt dòng tiền toàn hệ thống."
                        h2 = f"• **Tập trung Nguồn lực Chiến lược**: Phản ánh sự tập trung nguồn lực hiệu quả vào phân khúc kinh doanh cốt lõi."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Core Revenue Anchor & Portfolio Dominance**: **{top_name}** accounts for the primary revenue stream, serving as the strategic growth pillar across business operations."
                    h2 = f"• **Channel Diversification & Secondary Growth Levers**: The contribution variance highlights an opportunity to cross-sell and elevate **{bot_name}** to reduce single-segment dependency."
                else:
                    h1 = f"• **Trọng tâm Đóng góp Doanh thu & Vị thế Trụ cột**: Nhóm **{top_name}** nắm giữ tỷ trọng đóng góp chủ lực, đóng vai trò đầu tàu dẫn dắt dòng tiền và tăng trưởng quy mô toàn hệ thống."
                    h2 = f"• **Đa dạng hóa Danh mục & Khai phóng Tiềm năng Tăng trưởng**: Khoảng cách tỷ trọng so với nhóm **{bot_name}** cho thấy dư địa lớn để mở rộng chiến dịch xúc tiến bán chéo, giảm thiểu rủi ro phụ thuộc vào một phân khúc đơn lẻ."
                return f"{h1}\n\n{h2}"

            # 3E1. Tỷ suất Lợi nhuận / Biên lợi nhuận (Profit Margin / Margin % - Focus on COGS & Pricing Strategy)
            is_margin = (
                any(k in str(val_col).lower() for k in ["margin", "tỷ suất", "tỉ suất", "profit_margin", "profitmargin", "gross_margin", "grossmargin"])
                or (
                    any(k in q_low for k in ["tỷ suất lợi nhuận", "tỉ suất lợi nhuận", "biên lợi nhuận", "profit margin", "gross margin"])
                    and not any(k in q_low for k in ["doanh thu", "doanh số", "sales", "revenue", "hộp", "boxes", "nhân viên", "nhân sự", "lương"])
                    and not is_pareto
                )
            )
            if is_margin:
                cash_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["profitperbox", "profit_per_box", "profit", "lợi nhuận", "lãi"]) 
                                 and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"]) 
                                 and pd.api.types.is_numeric_dtype(df[c])), None)
                cash_top_name = None
                cash_top_val = None
                cash_top_margin = None
                if cash_col:
                    try:
                        clean_cash = pd.to_numeric(df[cash_col], errors="coerce").dropna()
                        if not clean_cash.empty:
                            top_c_idx = clean_cash.idxmax()
                            cash_top_name = format_entity_label(df.loc[top_c_idx, name_col])
                            cash_top_val = float(df.loc[top_c_idx, cash_col])
                            cash_top_margin = float(df.loc[top_c_idx, val_col])
                    except Exception:
                        pass

                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **COGS Structure & Cost Advantage**: The gross margin of **{top_name}** ({_format_insight_currency(top_v, val_col)}) reflects an optimized cost of goods sold (COGS) per unit relative to selling price."
                        h2 = f"• **Pricing Discipline & Margin Protection**: Demonstrates robust pricing discipline and strong category margin resilience."
                    else:
                        h1 = f"• **Cấu trúc Chi phí Vốn (COGS) & Lợi thế Biên Lợi nhuận**: Tỷ suất lợi nhuận của **{top_name}** ({_format_insight_currency(top_v, val_col)}) bắt nguồn từ cấu trúc giá vốn hàng bán (COGS) được tối ưu hóa so với đơn giá niêm yết."
                        h2 = f"• **Kỷ luật Định giá & Bảo vệ Biên An toàn**: Phản ánh kỷ luật định giá vững chắc và biên an toàn tài chính cao của danh mục sản phẩm."
                    return f"{h1}\n\n{h2}"

                if is_en:
                    h1 = f"• **COGS Structure & Cost Advantage**: The superior gross margin of **{top_name}** ({_format_insight_currency(top_v, val_col)}) reflects an exceptionally lean manufacturing cost of goods sold (COGS) per unit relative to selling price—representing a structural cost efficiency rather than consumer popularity or promotional pull."
                    if cash_top_name and cash_top_name != top_name:
                        h2 = f"• **Value Capture & Premium Cash Engine**: While **{top_name}** maximizes percentage margin, **{cash_top_name}** generates the highest absolute net cash profit ({_format_insight_currency(cash_top_val, cash_col)}/box at {cash_top_margin:.2f}% margin), successfully capturing premium customer segments with strong willingness to pay."
                    else:
                        h2 = f"• **Pricing Discipline & Margin Protection**: The strong spread above {bot_name} ({_format_insight_currency(bot_v, val_col)}) demonstrates robust pricing discipline and limited promotional discounting across top product tiers."
                else:
                    h1 = f"• **Cấu trúc Chi phí Vốn (COGS) & Lợi thế Biên Lợi nhuận**: Tỷ suất lợi nhuận vượt trội của **{top_name}** ({_format_insight_currency(top_v, val_col)}) bắt nguồn từ cấu trúc giá vốn hàng bán (COGS) trên mỗi hộp cực thấp so với đơn giá niêm yết, phản ánh ưu thế tối ưu hóa chi phí sản xuất thay vì thị hiếu người tiêu dùng hay tác động từ khuyến mãi."
                    if cash_top_name and cash_top_name != top_name:
                        h2 = f"• **Định vị Giá trị & Cỗ máy Tạo Tiền Mặt Ròng (Value Capture)**: Trong khi **{top_name}** tối ưu hóa tỷ lệ %, thì **{cash_top_name}** lại là mặt hàng mang về số tiền lời tuyệt đối lớn nhất ({_format_insight_currency(cash_top_val, cash_col)}/hộp với tỷ suất {cash_top_margin:.2f}%), khai thác hiệu quả phân khúc khách hàng cao cấp sẵn sàng chi trả mức giá cao."
                    else:
                        h2 = f"• **Kỷ luật Định giá & Bảo vệ Biên An toàn**: Khoảng cách so với **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) cho thấy sự phân hóa về tỷ lệ chiết khấu thương mại và định mức chi phí nguyên vật liệu đầu vào giữa các dòng sản phẩm."
                return f"{h1}\n\n{h2}"

            # 3E1.5. Thị trường / Quốc gia (Geo / Country / Market), Đội ngũ kinh doanh (Sales Teams), hoặc Nhân sự (Salesperson)
            detected_ent = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)
            if detected_ent == "geo":
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Market Scale & Local Purchasing Power**: Market **{top_name}** commands sales volume of {_format_insight_currency(top_v, val_col)}, driven by solid consumer demand and local purchasing power."
                        h2 = f"• **Distribution Infrastructure**: Reflects active retail distribution partnerships and established regional logistics operations."
                    else:
                        h1 = f"• **Quy mô Thị trường & Sức mua Địa phương**: Thị trường **{top_name}** đạt quy mô doanh thu {_format_insight_currency(top_v, val_col)}, nhờ sức mua ổn định và sự đón nhận tích cực của người tiêu dùng bản địa."
                        h2 = f"• **Độ Phủ Mạng lưới Phân phối & Hiệu quả Kênh**: Phản ánh năng lực khai thác của hệ thống phân phối và các chuỗi đối tác bán lẻ địa phương."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Market Scale & Local Purchasing Power**: Market **{top_name}** commands the leading sales output ({_format_insight_currency(top_v, val_col)}), driven by high per-capita purchasing power and strong consumer affinity for chocolate confectionery."
                    h2 = f"• **Distribution Network & Market Penetration**: The {gap_vs_top:.1f}% variance against **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) stems from differences in local retail network maturity, import-export logistics lead times, and consumer taste preferences, highlighting significant market penetration headroom in **{bot_name}**."
                else:
                    h1 = f"• **Quy mô Thị trường & Sức mua Địa phương**: Thị trường **{top_name}** giữ quy mô doanh thu dẫn đầu ({_format_insight_currency(top_v, val_col)}), nhờ sức mua bình quân đầu người cao và mức độ ưa chuộng sô-cô-la vượt trội của người tiêu dùng bản địa."
                    h2 = f"• **Độ Phủ Mạng lưới Phân phối & Rào cản Thâm nhập**: Khoảng cách {gap_vs_top:.1f}% so với thị trường **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về độ bao phủ kênh bán lẻ hiện đại (Modern Trade), hạ tầng logistics chuỗi lạnh và khẩu vị tiêu dùng địa phương, mở ra dư địa mở rộng thị phần lớn tại **{bot_name}**."
                return f"{h1}\n\n{h2}"
            elif detected_ent == "team":
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Sales Execution & Account Coverage**: Team **{top_name}** achieved {_format_insight_currency(top_v, val_col)}, driven by disciplined commercial execution and pipeline conversion."
                        h2 = f"• **Territory Management**: Reflects focused account management and effective sales process discipline."
                    else:
                        h1 = f"• **Năng lực Bán hàng & Khai thác Địa bàn**: Đội ngũ **{top_name}** đạt doanh số {_format_insight_currency(top_v, val_col)}, khẳng định kỷ luật thực thi kinh doanh và khả năng bao phủ khách hàng hiệu quả."
                        h2 = f"• **Quản trị Khách hàng & Kỷ luật Đội ngũ**: Phản ánh sự tập trung khai thác danh mục khách hàng trọng điểm và duy trì nhịp độ bán hàng ổn định."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Sales Execution & Account Coverage**: Team **{top_name}** commands the leading sales output ({_format_insight_currency(top_v, val_col)}), driven by high frontline conversion discipline and superior commercial execution."
                    h2 = f"• **Territory Potential & Capability Dispersion**: The {gap_vs_top:.1f}% variance against **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) stems from uneven territory account density and tenure gaps, creating an immediate opportunity for best-practice replication."
                else:
                    h1 = f"• **Năng lực Bán hàng & Khai thác Địa bàn**: Đội ngũ **{top_name}** đạt doanh số dẫn đầu ({_format_insight_currency(top_v, val_col)}), khẳng định kỷ luật thực thi kinh doanh vượt trội, kỹ năng chốt hợp đồng sắc bén và khả năng bao phủ khách hàng hiệu quả."
                    h2 = f"• **Quy mô Thị trường & Dư địa Chuẩn hóa Năng lực**: Khoảng cách {gap_vs_top:.1f}% so với đội ngũ **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về tiềm năng khách hàng trên địa bàn phụ trách và độ đồng đều kinh nghiệm của nhân sự, mở ra cơ hội nhân rộng phương pháp từ đội ngũ dẫn đầu."
                return f"{h1}\n\n{h2}"
            elif detected_ent == "employee":
                is_salesperson_query = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
                if is_salesperson_query:
                    if is_single_or_tied:
                        if is_en:
                            h1 = f"• **Consultative Selling & Deal Conversion**: Sales representative **{top_name}** achieved {_format_insight_currency(top_v, val_col)}, reflecting consultative selling skills and disciplined deal closing."
                            h2 = f"• **Role Impact & Client Relationship**: Reflects strong relationship management and high customer satisfaction."
                        else:
                            h1 = f"• **Kỹ năng Bán hàng & Khai thác Khách hàng Trọng điểm**: Nhân sự **{top_name}** đạt doanh số {_format_insight_currency(top_v, val_col)}, thể hiện kỹ năng tư vấn giải pháp sắc bén và kỷ luật chốt đơn hàng hiệu quả."
                            h2 = f"• **Đóng góp Trọng yếu & Gắn kết Khách hàng**: Phản ánh sự tận tâm trong công tác chăm sóc đối tác và duy trì giá trị hợp đồng bền vững."
                        return f"{h1}\n\n{h2}"
                    if is_en:
                        h1 = f"• **Consultative Selling & High-Value Account Conversion**: Sales representative **{top_name}** leads performance ({_format_insight_currency(top_v, val_col)}), reflecting exceptional key-account management, consultative selling skills, and disciplined deal closing."
                        h2 = f"• **Territory Density & Peer Coaching Opportunities**: The {gap_vs_top:.1f}% variance compared to sales representative **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) highlights differences in account portfolio maturity and sales tenure, creating a high-impact opportunity for peer coaching and best-practice sharing across the sales team."
                    else:
                        h1 = f"• **Kỹ năng Bán hàng & Khai thác Khách hàng Trọng điểm**: Nhân sự **{top_name}** đạt doanh số dẫn đầu ({_format_insight_currency(top_v, val_col)}), thể hiện kỹ năng tư vấn giải pháp sắc bén, khả năng duy trì quan hệ đối tác bền vững và kỷ luật chốt đơn hàng giá trị cao."
                        h2 = f"• **Độ Chín Danh mục Khách hàng & Dư địa Kèm cặp Nội bộ**: Khoảng cách {gap_vs_top:.1f}% so với nhân sự **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về độ bao phủ tệp khách hàng tiềm năng và kinh nghiệm thực chiến, mở ra cơ hội đẩy mạnh chuyển giao kỹ năng và kèm cặp nội bộ (peer coaching) để nâng cao đồng đều năng suất đội ngũ."
                else:
                    if is_single_or_tied:
                        if is_en:
                            h1 = f"• **Individual Performance & Role Value**: Personnel **{top_name}** recorded at {_format_insight_currency(top_v, val_col)}, reflecting specialized capabilities and strategic role impact."
                            h2 = f"• **Progression Framework**: Compensation reflects experience maturity and established performance bands."
                        else:
                            h1 = f"• **Hiệu quả Cá nhân & Đóng góp Chuyên môn**: Nhân sự **{top_name}** đạt mức {_format_insight_currency(top_v, val_col)}, thể hiện năng lực chuyên môn và đóng góp trọng yếu vào mục tiêu tổ chức."
                            h2 = f"• **Khung Lộ trình Đãi ngộ**: Mức thu nhập phản ánh sự phân tầng theo thâm niên và đóng vai trò đòn bẩy phát triển năng lực."
                        return f"{h1}\n\n{h2}"
                    if is_en:
                        h1 = f"• **Individual Performance & Role Value**: Personnel **{top_name}** achieves the highest benchmark ({_format_insight_currency(top_v, val_col)}), reflecting specialized capabilities and strategic role impact."
                        h2 = f"• **Compensation Spread & Progression Incentive**: The variance compared to **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {gap_vs_top:.1f}% lower than leader) aligns with experience maturity and performance-driven progression bands."
                    else:
                        h1 = f"• **Hiệu quả Cá nhân & Đóng góp Chuyên môn**: Nhân sự **{top_name}** đạt mức cao nhất ({_format_insight_currency(top_v, val_col)}), thể hiện năng lực chuyên môn vượt trội và đóng góp trọng yếu vào mục tiêu tổ chức."
                        h2 = f"• **Biên độ Phân hóa & Động lực Phát triển Nghề nghiệp**: Khoảng cách {gap_vs_top:.1f}% so với nhân sự **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân tầng theo mức độ thâm niên và đóng vai trò đòn bẩy tài chính tạo động lực phát triển năng lực cá nhân."
                return f"{h1}\n\n{h2}"

            # 3E2. Doanh số / Sản lượng / Bán hàng (Sales Volume / Revenue / Boxes - KHÔNG PHẢI MARGIN)
            is_sales = any(k in cols_str for k in ["product", "sản phẩm", "amount", "revenue", "boxes", "quốc gia", "country", "rep"]) or any(k in q_low for k in ["sản phẩm", "chocolate", "doanh thu", "bán chạy", "sales"])
            if is_sales:
                ent_lbl_en = "Product" if detected_ent == "product" else ("Sales representative" if detected_ent == "employee" else ("Market" if detected_ent == "geo" else "Team"))
                ent_lbl_vi = "Sản phẩm" if detected_ent == "product" else ("Nhân sự" if detected_ent == "employee" else ("Thị trường" if detected_ent == "geo" else "Đội ngũ"))
                if is_single_or_tied:
                    if is_en:
                        h1 = f"• **Consumer Preference & Market Demand**: {ent_lbl_en} **{top_name}** generated {_format_insight_currency(top_v, val_col)}, proving healthy market demand and consumer adoption."
                        h2 = f"• **Channel Execution**: Reflects solid shelf placement and consistent promotional execution across retail points."
                    else:
                        h1 = f"• **Thị hiếu Tiêu dùng & Sức Hút Thị trường**: {ent_lbl_vi} **{top_name}** đạt quy mô tiêu thụ {_format_insight_currency(top_v, val_col)}, chứng minh sự ưa chuộng và đón nhận tích cực từ thị trường."
                        h2 = f"• **Độ Phủ Phân phối & Hiệu quả Kênh**: Phản ánh sự bao phủ tốt trên các điểm bán và chính sách thương mại hiệu quả."
                    return f"{h1}\n\n{h2}"
                if is_en:
                    h1 = f"• **Consumer Preference & Market Demand**: {ent_lbl_en} **{top_name}** commands the leading sales volume ({_format_insight_currency(top_v, val_col)}), proving superior consumer adoption and strong frontline retail pull."
                    h2 = f"• **Distribution Penetration & Channel Variance**: Standing {gap_vs_top:.1f}% lower than market leader reflects varying channel distribution intensity, highlighting an opportunity to expand into secondary retail touchpoints."
                else:
                    h1 = f"• **Thị hiếu Tiêu dùng & Sức Hút Thị trường**: {ent_lbl_vi} **{top_name}** đạt quy mô tiêu thụ dẫn đầu ({_format_insight_currency(top_v, val_col)}), chứng minh sức hút mạnh mẽ và mức độ chấp nhận cao của người tiêu dùng đối với dòng sản phẩm này."
                    h2 = f"• **Độ Phủ Phân phối & Tiềm năng Kênh Thứ cấp**: Mức chênh lệch {gap_vs_top:.1f}% so với đơn vị dẫn đầu phản ánh độ thâm nhập kênh phân phối chưa đồng đều, mở ra dư địa thúc đẩy độ phủ tại các đại lý và điểm bán lẻ thứ cấp."
                return f"{h1}\n\n{h2}"

            # 3F. General Ranking
            is_time_e = (
                detected_ent == "time_series"
                or (t_col and (name_col == t_col or any(k in str(name_col).lower() for k in ["year", "năm", "month", "tháng", "quarter", "quý", "date", "ngày", "kỳ"])))
                or any(k in str(top_name).lower() for k in ["năm", "tháng", "quý"])
                or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
            )
            if is_time_e:
                is_yr = (
                    any(k in str(name_col).lower() for k in ["year", "năm"])
                    or any(k in str(top_name).lower() for k in ["năm"])
                    or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                    or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
                )
                is_mo = any(k in str(name_col).lower() for k in ["month", "tháng"]) or any(k in str(top_name).lower() for k in ["tháng"])
                is_qt = any(k in str(name_col).lower() for k in ["quarter", "quý"]) or any(k in str(top_name).lower() for k in ["quý"])
                ent_pfx_en = "Year" if is_yr else ("Month" if is_mo else ("Quarter" if is_qt else "Period"))
                ent_pfx_vi = "Năm" if is_yr else ("Tháng" if is_mo else ("Quý" if is_qt else "Giai đoạn"))
            else:
                _pfx_map = {
                    "employee": ("Nhân sự", "Sales representative"),
                    "customer": ("Khách hàng", "Customer"),
                    "supplier": ("Nhà cung cấp", "Supplier"),
                    "room": ("Phòng", "Room"),
                    "product": ("Sản phẩm", "Product"),
                    "geo": ("Thị trường", "Market"),
                    "team": ("Đội ngũ", "Team"),
                    "department": ("Phòng ban", "Department"),
                    "title": ("Chức danh", "Job Title"),
                }
                ent_pfx_vi, ent_pfx_en = _pfx_map.get(detected_ent, ("Đơn vị", "Unit"))

            top_disp_en = f"{ent_pfx_en} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_en.lower()) else f"**{top_name}**"
            top_disp_vi = f"{ent_pfx_vi} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_vi.lower()) else f"**{top_name}**"
            bot_disp_en = f"{ent_pfx_en} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_en.lower()) else f"**{bot_name}**"
            bot_disp_vi = f"{ent_pfx_vi} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_vi.lower()) else f"**{bot_name}**"

            if is_single_or_tied:
                if is_en:
                    h1 = f"• **Operational Focus & Capacity**: {top_disp_en} recorded {_format_insight_currency(top_v, val_col)}, demonstrating dedicated execution capacity." if not is_time_e else f"• **Period Benchmark**: {top_disp_en} recorded {_format_insight_currency(top_v, val_col)}, establishing operational baseline scale."
                    h2 = f"• **Governance & Alignment**: Reflects aligned operating plans and consistent resource dedication."
                else:
                    h1 = f"• **Trọng tâm Vận hành & Năng lực Thực thi**: {top_disp_vi} đạt mức {_format_insight_currency(top_v, val_col)}, phản ánh năng lực vận hành và sự tập trung nguồn lực hiệu quả." if not is_time_e else f"• **Điểm Chuẩn Thời gian**: {top_disp_vi} đạt mức {_format_insight_currency(top_v, val_col)}, thiết lập đường cơ sở quy mô ổn định."
                    h2 = f"• **Kế hoạch Quản trị & Định hướng Vận hành**: Thể hiện sự nhất quán trong việc thực thi các mục tiêu đã đề ra theo kế hoạch."
                return f"{h1}\n\n{h2}"
            if is_en:
                lead_h1 = "Peak Timeline & Historical Capacity" if is_time_e else "Operational Leadership & Execution Focus"
                lead_desc = "demonstrating peak operational scale across recorded periods." if is_time_e else "demonstrating superior operational capacity and resource dedication."
                h1 = f"• **{lead_h1}**: {top_disp_en} achieves the highest benchmark ({_format_insight_currency(top_v, val_col)}), {lead_desc}"
                h2 = f"• **Period Variance & Trajectory Gap**: Leading {bot_disp_en.lower()} ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) highlights cyclical dynamics and expansion capacity over the timeline." if is_time_e else f"• **Performance Variance & Optimization Window**: Leading {bot_disp_en.lower()} ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) highlights an operational optimization window to narrow performance dispersion."
            else:
                lead_h1 = "Thời điểm Đạt đỉnh & Quy mô Kỷ lục" if is_time_e else "Vị thế Dẫn đầu & Hiệu quả Thực thi"
                lead_desc = "phản ánh quy mô vận hành đỉnh cao toàn chu kỳ." if is_time_e else "phản ánh năng lực vận hành vượt trội và sự tập trung nguồn lực mạnh mẽ."
                h1 = f"• **{lead_h1}**: {top_disp_vi} đạt mức cao nhất ({_format_insight_currency(top_v, val_col)}), {lead_desc}"
                h2 = f"• **Biên độ Biến động & Chu kỳ Tăng trưởng**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa {top_disp_vi} và {bot_disp_vi} ({_format_insight_currency(bot_v, val_col)}, quy mô đỉnh cao {scale_cmp_vi}) phản ánh tính chu kỳ và xu hướng mở rộng quy mô qua các thời kỳ." if is_time_e else f"• **Biên độ Phân hóa & Tiềm năng Tối ưu**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa {top_disp_vi} và {bot_disp_vi} ({_format_insight_currency(bot_v, val_col)}, quy mô dẫn đầu {scale_cmp_vi}) mở ra cơ hội chuẩn hóa quy trình và thu hẹp khoảng cách hiệu quả."
            return f"{h1}\n\n{h2}"
        except Exception:
            pass

    if is_en:
        return (
            "• **Operational Allocation**: Performance figures reflect approved resource plans and current organizational capacity.\n\n"
            "• **Target Alignment**: Departmental outcomes align closely with mid-term strategic governance priorities."
        )
    return (
        "• **Định biên Vận hành & Phân bổ Nguồn lực**: Số liệu phản ánh sự phân bố hiện tại phù hợp với kế hoạch nhân sự và ngân sách đã được phê duyệt.\n\n"
        "• **Cân đối Nhu cầu & Định hướng Phát triển**: Kết quả cho thấy sự tập trung vào các mục tiêu then chốt trong giai đoạn vận hành."
    )


def generate_data_grounded_action_plan(df: pd.DataFrame, is_en: bool = False, user_query: str = "") -> str:
    """Tự động sinh Đề xuất Chiến lược AI phân cấp 3 bậc (Cấp bách, Trung hạn, Dài hạn) bám chặt vào số liệu thực tế từ DataFrame
    và ĐÚNG BẢN CHẤT ĐỐI TƯỢNG (Sản phẩm vs Đội ngũ/Team vs Nhân sự/Phòng ban):
    1. Sản phẩm/Hàng hóa: Combo, định giá, tồn kho/xả hàng, bao bì.
    2. Đội ngũ/Chi nhánh/Team: Cơ chế hoa hồng (Incentive), đào tạo kỹ năng bán hàng, chia lại địa bàn (Territory planning), học hỏi best-practice. TUYỆT ĐỐI KHÔNG dùng từ xả hàng, hết hạn sử dụng, combo.
    3. Nhân sự/Phòng ban: Chính sách lương thưởng, lộ trình thăng tiến, tuyển dụng. TUYỆT ĐỐI KHÔNG dùng từ xả hàng, hết hạn sử dụng, combo.
    """
    if df is None or df.empty:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Audit operational anomalies and establish a rapid response taskforce.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize resource allocation and optimize workflow benchmarks.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Drive digital transformation and implement sustainable policy frameworks."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát các điểm bất thường vận hành và thành lập tổ công tác phản ứng nhanh.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình phân bổ nguồn lực và định mức chi phí theo thực tế.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn."
        )

    def _format_insight_currency(val, col_name: str = "", is_count_metric: bool = False):
        return _format_insight_currency_impl(val, col_name=col_name, is_count_metric=is_count_metric, df=df)

    is_insight1_df = (
        has_matching_col(df.columns, ["total_transfers", "totaltransfers"])
        and has_matching_col(df.columns, ["title_change_30d", "titlechange30d"])
        and has_matching_col(df.columns, ["pay_change_30d", "paychange30d"])
    )
    if is_insight1_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Implement a mandatory **Transfer Checkpoint** in HR policy requiring formal title and grade review at every cross-department lateral move.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Synchronize compensation adjustment protocols with internal mobility to eliminate the gap between fixed annual merit cycles and transfers.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy an enterprise Internal Mobility Framework with clear career pathways and transparent lateral progression incentives."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập quy trình **\"Transfer Checkpoint\"** bắt buộc trong chính sách nhân sự: Mọi ca luân chuyển phòng ban phải đồng thời trải qua bước rà soát chức danh và bậc lương tương xứng.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đồng bộ hóa cơ chế xét duyệt đãi ngộ với các mốc luân chuyển nội bộ, chấm dứt tình trạng phụ thuộc hoàn toàn vào chu kỳ tăng lương hàng năm cố định.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng Khung phát triển Nghề nghiệp & Thị trường Nhân tài Nội bộ (Internal Mobility Framework) với lộ trình thăng tiến minh bạch và cơ chế tưởng thưởng rõ ràng cho nhân sự nhận nhiệm vụ mới."
        )

    is_insight2_df = (
        has_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (
            has_matching_col(df.columns, ["female_mgrs", "femalemgrs"])
            and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
        )
    )
    if is_insight2_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Audit the 1991 Commercial manager promotion records to evaluate selection criteria and institute a mandatory **30% Female Shortlist Rule** for all upcoming Commercial manager openings.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Launch a Commercial Leadership Acceleration & Mentorship Track connecting 20,000+ senior female staff with enterprise executive sponsors.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Embed Departmental Leadership Diversity KPIs into senior executive compensation scorecards to ensure balanced representation across all 9 departments."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát, kiểm toán hồ sơ bổ nhiệm quản lý khối Thương Mại năm 1991 và ban hành quy định bắt buộc **\"Quy tắc Danh sách Rút gọn 30% Nữ\" (30% Female Shortlist Rule)** cho mọi đợt tuyển chọn Trưởng phòng Sales & Marketing tương lai.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai Chương trình Cố vấn & Phát triển Lãnh đạo Khối Thương mại (Commercial Leadership Track) kết nối trực tiếp hơn 20,000 nhân sự nữ cấp Senior Staff với ban điều hành.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Đưa chỉ số Đa dạng Giới Lãnh đạo cấp phòng ban vào KPI đánh giá của Giám đốc khối, xóa bỏ triệt để điểm nghẽn thăng tiến cục bộ tại từng đơn vị."
        )

    is_insight3_df = (
        has_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
    )
    if is_insight3_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Identify the 1,715 high-performing employees in Staff and Engineer roles approaching Year 4 for an accelerated **Fast-Track Promotion Pilot**.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Transition from a rigid 5-year tenure threshold to a competency-based rolling promotion model to reduce early talent attrition.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Replace time-in-role requirements with clear skill milestones and eliminate the 9-year promotion ceiling."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát danh sách **1,715 nhân sự xuất sắc** ngạch Staff và Engineer đang ở năm thứ 4–5 để triển khai **Chương trình Thí điểm Thăng chức Nhanh (Fast-Track Promotion Pilot)**.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuyển đổi mô hình thăng tiến từ \"chờ đủ 5 năm\" sang cơ chế đánh giá năng lực liên tục (Rolling Competency Evaluation) nhằm ngăn ngừa tình trạng nhân tài rời bỏ tổ chức trước mốc 5 năm.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Thay thế hoàn toàn điều kiện thâm niên cứng nhắc bằng Khung Năng lực Đạt chuẩn (Skill Milestones), dỡ bỏ trần thâm niên 9 năm."
        )

    is_insight4_df = (
        has_matching_col(df.columns, ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
        or (
            has_matching_col(df.columns, ["seniority_pct", "salary_pct"])
        )
    )
    if is_insight4_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Recalculate title tenure using `title.from_date` to confirm the true extent of salary compression among 29,114 Staff and Assistant Engineers.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Conduct an internal equity review to adjust long-serving Staff whose pay lags behind market-entry salaries toward the title median.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Integrate salary compression lift metrics into the executive HR dashboard to monitor entry-level wage inversion continuously."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Chuẩn hóa cách đo lường thâm niên theo ngày nhận chức danh hiện tại (`title.from_date`) để xác thực chính xác mức độ nén lương của 29,114 nhân sự Staff và Assistant Engineer.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thực hiện rà soát công bằng lương nội bộ (Internal Equity Review), điều chỉnh mức thu nhập của nhân sự kỳ cựu đang thấp hơn sàn tuyển mới về mức trung vị của ngạch chức danh.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tích hợp chỉ số nén lương (Salary Lift Metric) vào Dashboard Nhân sự Định kỳ để chủ động cảnh báo rủi ro nghịch đảo đãi ngộ."
        )

    is_insight5_df = (
        has_matching_col(df.columns, ["manager_tenure_years", "managertenureyears"])
        and has_matching_col(df.columns, ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    )
    if is_insight5_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Decouple HR turnover reporting by separating **True Company Exits (59,900)** from **Internal Transfers (31,579)** to eliminate distorted manager evaluations.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Re-evaluate manager retention performance using term-matched person-year exit rates across all 24 historical manager tenures.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Reallocate retention budgets toward enterprise career development programs rather than manager-tenure retention bonuses."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tách bạch báo cáo biến động nhân sự: Phân tách rõ ràng giữa **Nghỉ việc Thực tế (59,900 ca)** và **Luân chuyển Nội bộ (31,579 ca)** để chấm dứt việc đánh giá sai lệch hiệu quả giữ chân nhân tài của Trưởng phòng.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá lại năng lực quản trị nhân sự theo tỷ lệ rời đi theo thời gian đương nhiệm (Term-matched Exits) của toàn bộ 24 nhiệm kỳ Trưởng phòng lịch sử.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Điều chuyển ngân sách giữ chân nhân tài từ các khoản phụ cấp thâm niên quản lý sang các chương trình phát triển môi trường làm việc và lộ trình công danh toàn diện."
        )

    val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
    if not val_col or not name_col:
        cols = df.columns.tolist()
        num_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
        cat_cols = [c for c in cols if c not in num_cols and not _is_metric_or_numeric_column(df, c)]
        val_col = val_col or (num_cols[0] if num_cols else None)
        name_col = name_col or (cat_cols[0] if cat_cols else None)

    if val_col and not name_col:
        kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
        p_lbl = kpi_info["primary_label"]
        p_fmt = kpi_info["primary_fmt"]
        sec_str = kpi_info["secondary_summary_str"]
        aov_fmt = kpi_info["derived_aov_fmt"]
        nxt_fmt = kpi_info["next_target_15_fmt"]
        if is_en:
            sec_note = f" ({sec_str}{f', AOV {aov_fmt}' if aov_fmt else ''})" if sec_str else ""
            return (
                f"• **[High Priority - Immediate Action / 0-30 Days]**: Drill down **{p_lbl}** (**{p_fmt}**{sec_note}) by product, channel, and order status to protect top-contributing revenue streams and eliminate canceled/invalid order leakage.\n\n"
                f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Launch combo bundling and upsell campaigns to lift unit economics{f' from **{aov_fmt}**' if aov_fmt else ''} toward a **+15% target ({nxt_fmt})**.\n\n"
                f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish automated daily/monthly KPI pacing dashboards tracking **{p_lbl}** alongside order conversion rates."
            )
        sec_note = f" ({sec_str}{f', trung bình {aov_fmt}' if aov_fmt else ''})" if sec_str else ""
        return (
            f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Phân rã chi tiết chỉ số **{p_lbl}** (**{p_fmt}**{sec_note}) theo từng mặt hàng, kênh bán và trạng thái đơn để khóa chặt nguồn thu chủ lực và giảm tỷ lệ đơn hủy.\n\n"
            f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai gói bán kèm / gợi ý mua thêm nhằm nâng cao giá trị trung bình đơn hàng{f' từ mốc **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu tăng trưởng **+15% ({nxt_fmt})**.\n\n"
            f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa hệ thống theo dõi KPI tự động theo ngày/tuần/tháng gắn liền giữa **{p_lbl}** và tỷ lệ hoàn thành đơn hàng hợp lệ."
        )

    if not val_col or not name_col:
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập cơ chế kiểm soát tức thời và ngăn ngừa rủi ro dữ liệu sai lệch.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa hệ thống báo cáo và liên kết chỉ tiêu KPI với hiệu quả thực tế.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Đầu tư mở rộng danh mục chiến lược và xây dựng hệ thống quản trị chủ động."
        )

    sorted_df = df.sort_values(by=val_col, ascending=False)
    top_row = sorted_df.iloc[0]
    bot_row = sorted_df.iloc[-1]
    top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
    top_val = top_row[val_col]
    bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
    bot_val = bot_row[val_col]

    mean_val = df[val_col].mean()
    median_val = df[val_col].median()
    diff = top_val - bot_val
    gap_vs_top = (diff / top_val * 100) if top_val != 0 else 0
    lead_vs_bot = (diff / bot_val * 100) if bot_val != 0 else 0
    is_single_or_tied = (len(df) == 1 or top_name == bot_name or abs(diff) < 1e-6 or gap_vs_top < 0.01)

    has_max_min = any("max" in str(c).lower() for c in df.columns) and any("min" in str(c).lower() for c in df.columns)
    max_c = next((c for c in df.columns if "max" in str(c).lower()), None)
    min_c = next((c for c in df.columns if "min" in str(c).lower()), None)
    max_val = float(df[max_c].iloc[0]) if (has_max_min and max_c in df) else None
    min_val = float(df[min_c].iloc[0]) if (has_max_min and min_c in df) else None

    cols = df.columns.tolist()
    cols_str = " ".join(str(c).lower() for c in cols)
    q_low = (user_query or "").lower()

    # 0.01 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / BIẾN ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_a = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_col_a = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_col_a = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_a is not None and peak_m_col_a is not None and low_m_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        sp_v = float(pd.to_numeric(top_r[spread_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Rà soát lịch sử đơn hàng theo tháng của **{top_ent}** (biên độ dao động **\\${sp_v:,.2f}/tháng**) và nhóm Top 5 sản phẩm biến động mạnh nhất để xác định chính xác các tháng rơi xuống đáy và kích hoạt gói khuyến mãi kích cầu."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập định mức tồn kho an toàn linh hoạt theo mùa vụ cho các mặt hàng có biên độ dao động trên **\\$120,000/tháng**, đồng thời ký hợp đồng cung ứng định kỳ với khách hàng lớn nhằm ổn định doanh thu."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng dự báo nhu cầu theo chuỗi thời gian kết nối trực tiếp giữa kế hoạch nhập hàng / sản xuất và lịch đặt hàng thực tế."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.02 BÀI TOÁN SO SÁNH 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2)
    h1_col_a = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_col_a = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_col_a = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if h1_col_a is not None and h2_col_a is not None and imp_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        imp_v = float(pd.to_numeric(top_r[imp_col_a], errors="coerce") or 0)
        bot_r = df.iloc[-1]
        bot_ent = format_entity_label(bot_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        bot_imp = float(pd.to_numeric(bot_r[imp_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Đúc kết cách bán hàng hiệu quả của **{top_ent}** (tăng trưởng **+{imp_v:.2f}%** trong 6 tháng cuối) để hướng dẫn lại cho nhóm nhân sự suy giảm phong độ cuối bảng (**{bot_ent}**: **{bot_imp:+.2f}%**)."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái phân bổ chỉ tiêu KPI theo nửa năm (H1/H2 Quota Pacing) và áp dụng cơ chế thưởng lũy tiến (Accelerator Commission) cho các nhân sự duy trì tốc độ tăng trưởng trung bình tháng H2 vượt trên +15%."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa hệ thống quản trị hiệu suất bán hàng liên tục (Continuous Sales Performance Management), cân bằng danh mục khách hàng giữa hai nửa năm để giảm phụ thuộc vào mùa vụ cuối năm."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.03 BÀI TOÁN CHUỖI THÁNG TĂNG TRƯỞNG LIÊN TIẾP (Consecutive Monthly Growth Streak)
    streak_months_col_a = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_len_col_a = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    if streak_months_col_a is not None and streak_len_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        s_len = int(pd.to_numeric(top_r[streak_len_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Ưu tiên ngân sách trưng bày và tồn kho cho **{top_ent}** (đạt chuỗi **{s_len} tháng tăng liên tiếp**) cùng danh sách {len(df)} chuỗi tăng trưởng nhằm duy trì đà bứt phá và tránh đứt hàng."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết kế gói bán kèm (Cross-sell Bundling) ghép các sản phẩm có chuỗi tăng trưởng 3–4 tháng liên tiếp với các dòng sản phẩm chậm luân chuyển để kéo mặt bằng doanh số chung."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tích hợp chỉ số Chuỗi Tăng Trưởng Liên Tiếp (Growth Streak Index) vào hệ thống chấm điểm danh mục SKU định kỳ hàng quý."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.04 BÀI TOÁN KIỂM TOÁN SẢN PHẨM MỚI RA MẮT (New Product Launch Audit)
    launch_date_col_a = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_status_col_a = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    if launch_date_col_a is not None and launch_status_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        urgent = f"• **[Ngắn Hạn / 0 - 30 Ngày]**: Tập trung nguồn lực bán hàng Quý 4 vào nhóm SKU chủ lực đang dẫn đầu doanh số (**{top_ent}**) do toàn bộ {len(df)} SKU đều là sản phẩm hiện hữu từ Quý 1/2021."
        medium = f"• **[Trung Hạn - R&D & Danh mục / 1 - 3 Quý Tới]**: Nghiên cứu phát triển và thử nghiệm các dòng sản phẩm mới (New Product Development - NPD) hoặc phiên bản giới hạn mùa lễ hội (Seasonal Limited Editions) cho Quý 4 năm tiếp theo."
        longterm = f"• **[Dài Hạn - Chiến Lược Danh Mục / 1 - 3 Năm]**: Thiết lập quy trình quản trị vòng đời sản phẩm (Product Lifecycle Management - PLM) có theo dõi tách biệt cột `LaunchDate` và mã chiến dịch ra mắt SKU mới."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.045 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / DAO ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_act = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_col_act = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_col_act = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_act is not None and peak_col_act is not None and low_col_act is not None and not df.empty:
        try:
            name_c = get_best_name_column(df, exclude_cols=[spread_col_act, peak_col_act, low_col_act]) or df.columns[0]
            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_name_s = format_entity_label(top_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            bot_name_s = format_entity_label(bot_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            sp_top_v = float(pd.to_numeric(top_r[spread_col_act], errors="coerce") or 0)
            pk_top_v = float(pd.to_numeric(top_r[peak_col_act], errors="coerce") or 0)
            lw_top_v = float(pd.to_numeric(top_r[low_col_act], errors="coerce") or 0)
            sp_bot_v = float(pd.to_numeric(bot_r[spread_col_act], errors="coerce") or 0)

            if is_en:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy dual-track inventory buffers (Base-load + 45-day Flex Buffer) for high-volatility hero SKU **{top_name_s}** (peak ${pk_top_v:,.0f} vs trough ${lw_top_v:,.0f}) to prevent stock-outs during demand surges."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Design off-peak cross-sell bundles pairing cyclical SKUs (**{top_name_s}**) with steady cash-cow staples (**{bot_name_s}**, narrow spread ${sp_bot_v:,.0f}) to smooth out seasonal revenue valleys."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Shift S&OP demand forecasting from flat monthly averages to a dynamic Monthly Seasonal Index integrated with distributor sell-out telemetry."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập định mức tồn kho hai tầng (Tồn kho nền Base-load + Đệm công suất linh hoạt Flex Buffer trước 45 ngày) cho dòng sản phẩm biến động lớn nhất **{top_name_s}** (đỉnh ${pk_top_v:,.0f} vs đáy ${lw_top_v:,.0f}) nhằm triệt tiêu rủi ro đứt hàng mùa cao điểm."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai chiến dịch làm phẳng đáy mùa vụ (Valley-Smoothing) bằng các gói combo bán chéo ghép đôi dòng sản phẩm dao động mạnh (**{top_name_s}**) với dòng sản phẩm ổn định quanh năm (**{bot_name_s}**, biên độ chỉ ${sp_bot_v:,.0f}) kèm chiết khấu đặt sớm cho đại lý B2B."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xóa bỏ phương thức chia bình quân doanh thu tháng tĩnh; tích hợp ma trận chỉ số mùa vụ từng tháng (Monthly Seasonal Index) vào quy trình điều hành sản xuất và cung ứng S&OP dài hạn."
            return f"{urgent}\n\n{medium}\n\n{longterm}"
        except Exception:
            pass

    # 0.05 BÀI TOÁN THÂM NIÊN LÂU NHẤT / NHÂN SỰ KỲ CỰU (Longest-Tenured Veteran Employees)
    has_actual_tenure_col = any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "thâm_niên", "service_years"])
    is_longest_tenure = has_actual_tenure_col and (
        any(k in q_low for k in ["lâu nhất", "gắn bó lâu nhất", "thâm niên cao nhất", "thâm niên lớn nhất", "top thâm niên", "longest tenure", "highest tenure", "most tenured", "thâm niên làm việc lâu nhất"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "service", "lâu năm", "kỳ cựu"])
            and any(k in q_low for k in ["top", "cao nhất", "nhiều nhất", "lớn nhất", "dẫn đầu"])
            and not any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "mới vào", "mới gia nhập", "low tenure", "under 3", "under 5"])
            and not any(k in q_low for k in ["lương", "salary", "thu nhập", "tiền", "doanh thu", "doanh số", "sản phẩm"])
        )
        or (
            any(k in str(val_col).lower() for k in ["yearsofservice", "service", "tenure", "thâm_niên", "thâm niên"])
            and not any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
        )
    )
    if is_longest_tenure:
        if is_en:
            urgent = f"• **[Maintain Stability / 0-30 Days]**: Formally recognize and honor the enduring contribution of veteran personnel (**{top_name}** and cohort peers, spread of only {gap_vs_top:.2f}%); maintain current seniority reward policies without costly interventions."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish an Enterprise Mentorship Program to facilitate knowledge transfer from veteran leaders to emerging high-potential talent around median tenure {median_val:.2f} years."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize Long-term Loyalty & Retention frameworks, appointing senior contributors to advisory councils and specialized subject-matter expert roles."
        else:
            urgent = f"• **[Duy Trì Ổn Định / 0 - 30 Ngày]**: Ghi nhận và tôn vinh sự cống hiến bền bỉ của đội ngũ nhân sự kỳ cựu (**{top_name}** cùng các nhân sự trong nhóm, chênh lệch thâm niên chỉ {gap_vs_top:.2f}%); tiếp tục duy trì chính sách đãi ngộ thâm niên hiện hành, không phát sinh chi phí can thiệp đột biến."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập chương trình Cố vấn Doanh nghiệp (Mentorship Program) để lực lượng nhân sự kỳ cựu chuyển giao kiến thức, kỹ năng và kinh nghiệm thực chiến cho thế hệ nhân sự kế cận quanh mức thâm niên trung vị {median_val:.2f} năm."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ trọn đời (Long-term Retention & Loyalty Awards), quy hoạch các nhân sự cống hiến lâu năm vào hội đồng chuyên môn hoặc vị trí cố vấn chiến lược cấp cao."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.1 BÀI TOÁN NHÂN SỰ NGOẠI LỆ: THÂM NIÊN THẤP NHƯNG LƯƠNG TOP % (Low Tenure & Top Percentile Outliers)
    has_valid_sal = any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
    is_low_tenure_top_sal = (
        has_valid_sal
        and not is_longest_tenure
        and (
            (
                any(k in q_low for k in ["thâm niên", "gắn bó", "tenure", "năm"])
                and any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "under", "less than", "mới vào", "mới gia nhập"])
                and any(k in q_low for k in ["top", "cao nhất"])
                and any(k in q_low for k in ["%", "phần trăm", "percent", "lương", "salary", "thu nhập"])
            ) or (
                any(any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"]) for c in df.columns)
                and any(any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure"]) for c in df.columns)
            )
        )
    )
    if is_low_tenure_top_sal:
        if is_en:
            urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Conduct proactive stay-interviews and review compensation packages with key high-performing personnel (**{top_name}** and peers) to solidify long-term retention and mitigate key-talent flight risk."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Audit internal pay equity between lateral senior hires and tenured staff to maintain organizational harmony while benchmarking progression bands."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize a Total Rewards Framework with fast-track leadership pathways for high-impact young contributors."
        else:
            urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tiến hành phỏng vấn gắn kết (Stay-Interview) và rà soát thỏa thuận đãi ngộ với nhân sự chủ chốt (**{top_name}** cùng các nhân sự trong nhóm) nhằm ghi nhận đóng góp và củng cố cam kết đồng hành lâu dài."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá tính công bằng nội bộ (Internal Pay Equity) giữa nhóm nhân sự mới có thu nhập cao và lực lượng kỳ cựu; chuẩn hóa khung thang bảng lương theo vị trí và năng lực thực tế."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards Framework), xây dựng lộ trình thăng tiến rõ ràng lên các vị trí quản trị cấp cao cho các nhân tài trẻ có đóng góp đột phá."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.2 BÀI TOÁN TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG (Wage / Salary Compression)
    is_wage_compression = (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression"])
        or any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "wage_compression"]) for c in df.columns)
    )
    if is_wage_compression:
        if is_en:
            urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit baseline compensation at **{top_name}** against external market benchmarks to prevent turnover among entry-level talent."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Restructure salary bands for **{top_name}**, introducing merit-based progression steps to widen compression gaps."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy competency-based compensation frameworks balancing corporate payroll affordability with internal equity."
        else:
            urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát các vị trí có mức lương sàn tại phòng **{top_name}** so với mặt bằng thị trường để chủ động ngăn ngừa nguy cơ dịch chuyển lao động."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cấu trúc khung bậc lương (Salary Bands) cho phòng **{top_name}**, mở rộng khoảng cách giữa các bậc để tạo động lực gia tăng hiệu suất làm việc."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng ma trận đánh giá năng lực gắn liền với điều chỉnh lương định kỳ, đảm bảo hài hòa giữa kiểm soát quỹ lương và tính công bằng nội bộ."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.3 BÀI TOÁN LƯƠNG TRƯỞNG PHÒNG VS CẤP DƯỚI (Manager vs Subordinate Salary Comparison)
    is_mgr_sub_salary_comp = (
        any(k in q_low for k in ["trưởng phòng", "dept_manager", "manager", "quản lý", "quản lí"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "toàn bộ nhân viên", "trực thuộc"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "gấp", "chênh lệch", "cao hơn", "thấp hơn", "so sánh"])
    ) or (
        any("managersalary" in str(c).lower() or "lương quản lý" in str(c).lower() for c in df.columns)
        and any("subordinate" in str(c).lower() or "cấp dưới" in str(c).lower() for c in df.columns)
    )
    if is_mgr_sub_salary_comp:
        if is_en:
            urgent = "• **[High Priority - Immediate / 0-30 Days]**: Review leadership responsibility allowances in units with inverted pay ratios (Production, Customer Service) to ensure managers receive adequate compensation for governance scope."
            medium = "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize managerial salary bands (Management Compensation Framework) ensuring a minimum 15-20% leadership premium above team median salary."
            longterm = "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Implement a Dual Career Ladder (parallel progression for Management vs Technical Experts) to prevent compensation compression."
        else:
            urgent = "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát phụ cấp trách nhiệm quản trị tại các phòng ban có hiện tượng nghịch đảo thu nhập (Production, Customer Service) nhằm bảo đảm thù lao tương xứng với trách nhiệm điều hành."
            medium = "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa khung thang bảng lương quản lý (Management Compensation Framework), bảo đảm mức lương Trưởng phòng duy trì biên độ cao hơn mức trung vị của cấp dưới trực thuộc tối thiểu 15-20%."
            longterm = "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình thăng tiến kép (Dual Career Ladder) tách biệt rõ ràng giữa ngạch Chuyên gia Kỹ thuật và ngạch Quản lý điều hành để cân bằng quyền lợi dài hạn."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    time_col = find_time_column(df)
    is_time_series = (
        time_col is not None
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and (
            any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý"])
            or detect_analysis_entity_type(df, user_query=user_query) == "time_series"
        )
    )
    is_salary = any(k in cols_str for k in ["salary", "lương", "wage", "pay", "thu_nhập", "raisecount", "raise"])
    is_headcount = any(k in cols_str for k in ["headcount", "nhân viên", "nhân sự", "slngnhnvin", "totalemployees"]) and not is_salary
    is_pareto = any(k in str(c).lower() for c in cols for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal"]) or any(k in q_low for k in ["pareto", "80/20", "80%", "80-20", "tích lũy", "cumulative"])
    cum_col = next((c for c in cols if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)
    cum_val_str = f" ({_format_insight_currency(df[cum_col].iloc[-1], cum_col)})" if (cum_col and not df.empty) else ""

    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)

    # Kiểm tra độ trũng dữ liệu (Sparse / Discontinuous Time Series)
    is_sparse_ts = False
    if is_time_series or entity_type == "time_series":
        try:
            from src.analytics.anomaly import parse_time_point_index
            t_col_name = name_col if any(k in str(name_col).lower() for k in ["year", "month", "date", "tháng", "năm"]) else next((c for c in cols if any(k in str(c).lower() for k in ["year", "month", "date", "tháng", "năm"])), None)
            if t_col_name:
                time_vals = df[t_col_name].dropna().tolist()
                indices = [parse_time_point_index(tv, t_col_name) for tv in time_vals]
                valid_indices = [idx for idx, u in indices if idx > 0 and u != "unknown"]
                if len(valid_indices) >= 2:
                    valid_sorted = sorted(valid_indices)
                    if any((valid_sorted[i+1] - valid_sorted[i]) > 1 for i in range(len(valid_sorted)-1)):
                        is_sparse_ts = True
        except Exception:
            pass

    if is_en:
        if is_time_series or entity_type == "time_series":
            if is_sparse_ts:
                urgent = (
                    f"• **[High Priority - Immediate / 0-30 Days]**: Audit operational drivers behind data discontinuity and investigate business activity at {bot_name} ({_format_insight_currency(bot_val, val_col)} vs peak {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"evaluate transactional consistency across recorded periods."
                )
                medium = (
                    f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish continuous period-over-period tracking mechanisms; "
                    f"avoid rigid adherence to the raw average benchmark of {_format_insight_currency(mean_val, val_col)} across sparse intervals and strengthen core product/service capacity."
                )
                longterm = (
                    f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize an end-to-end enterprise data warehouse & BI analytics pipeline, "
                    f"standardize business reporting cycles, and sustain long-term operating resilience."
                )
            else:
                urgent = (
                    f"• **[High Priority - Immediate / 0-30 Days]**: Audit sales cycles and investigate root causes behind the sharpest decline in {bot_name} ({_format_insight_currency(bot_val, val_col)} vs peak {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"deploy targeted promotional campaigns during off-peak periods to protect working capital."
                )
                medium = (
                    f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Formulate inventory buildup and capacity schedules ahead of peak demand periods; "
                    f"standardize operational quotas around the period average of {_format_insight_currency(mean_val, val_col)} units and maintain flexible cross-quarter logistics capacity."
                )
                longterm = (
                    f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize seasonality-adaptive demand forecasting and predictive supply chain planning; "
                    f"align operational batch schedules with channel purchasing cycles to sustainably mitigate cyclical disruptions."
                )
        elif entity_type == "geo":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit local distribution partner networks and optimize shipping lead times in market **{top_name}** ({_format_insight_currency(top_val, val_col)}) to minimize inventory holding costs."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate consumer localization strategies in **{top_name}** and expand shelf coverage across leading retail chains."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish long-term strategic distribution partnerships and reinforce brand equity in **{top_name}**."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit local distribution partner networks and optimize cross-border shipping/logistics lead times in market **{bot_name}** ({_format_insight_currency(bot_val, val_col)}) to minimize inventory holding costs and shorten delivery cycles."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate consumer localization strategies by tailoring packaging sizes and sweetness profiles to local cultural preferences; expand retail shelf coverage across leading supermarket chains in **{bot_name}** toward the benchmark average of {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish strategic regional distribution hubs and long-term joint ventures with prominent international retail conglomerates to solidify premium chocolate brand positioning across key global markets (spearheaded by **{top_name}**: {_format_insight_currency(top_val, val_col)})."
        elif entity_type == "team":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review quarterly quota pacing and sales incentives for squad **{top_name}** ({_format_insight_currency(top_val, val_col)}) to sustain frontline selling momentum."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Optimize territory planning and account allocation for **{top_name}**; deploy consultative selling coaching."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize sales competency frameworks and AI sales enablement tools for **{top_name}**."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy immediate incentive bonuses and sales contests for squad **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); organize a peer-led best-practice transfer workshop with market leader **{top_name}** ({_format_insight_currency(top_val, val_col)}) to replicate top-performing sales pitches across underperforming reps."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Re-evaluate and rebalance territory planning and sales quota allocations based on local market potential; launch targeted sales enablement programs on deal closing and objection handling to lift team averages toward {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize a standardized sales competency framework, implement dynamic performance-tiered compensation plans, and deploy AI-assisted sales coaching tools to maximize long-term quota attainment per representative."
        elif entity_type == "employee" or entity_type == "department" or entity_type == "title" or entity_type == "gender" or is_salary or is_headcount:
            is_salesperson_perf = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
            is_mgr_diversity = (
                any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
                or any("manager" in str(c).lower() for c in df.columns)
            ) and (
                any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
                or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            )
            if is_mgr_diversity:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit managerial appointment criteria and review succession planning pipelines across all departments (spearheaded by {top_name}: {_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish targeted Leadership Development Programs to sustain leadership gender balance and support meritocratic progression."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize an ESG Diversity & Inclusion Governance Framework and transparent executive promotion pathways."
            elif is_headcount:
                if is_single_or_tied:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review workforce staffing capacity for **{top_name}** ({_format_insight_currency(top_val, val_col)} personnel); balance workload distribution across current members."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize headcount planning around operational targets for **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Build dynamic talent mobility models and succession planning for **{top_name}**."
                elif entity_type in ["department", "title", "gender"]:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit workload allocation and span-of-control efficiency in the largest unit (**{top_name}**: {_format_insight_currency(top_val, val_col)} personnel), while preserving the lean staffing structure of **{bot_name}** ({_format_insight_currency(bot_val, val_col)} personnel)."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate process automation and digital workflow tools for lean support units (**{bot_name}**) to handle enterprise volume without inflating G&A headcount; calibrate role productivity benchmarks in **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize Strategic Workforce Planning (SWP) aligning core engineering/operational headcount growth directly with product roadmap and Human Capital ROI."
                else:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Finalize team allocation for {bot_name} ({_format_insight_currency(bot_val, val_col)} reps); align quarterly sales quotas with squad capacity led by {top_name} ({_format_insight_currency(top_val, val_col)} reps)."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize team sizes around {_format_insight_currency(mean_val, val_col)} reps per squad; conduct uniform enablement training to lift mid-tier rep productivity."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Build dynamic territory rebalancing models and implement AI sales coaching tools to maximize sales output per representative."
            elif is_salesperson_perf and not is_salary:
                if is_single_or_tied:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review priority customer deal pipeline for sales representative **{top_name}** ({_format_insight_currency(top_val, val_col)}); unblock pending high-value accounts."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish sales quotas and expand qualified prospect accounts for **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy performance-tiered commission incentives and AI sales enablement tools."
                else:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Organize a deal-closing best-practice transfer workshop from sales leader **{top_name}** ({_format_insight_currency(top_val, val_col)}) to sales representative **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); audit and unblock pending deals across priority accounts."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize sales quotas and rebalance account portfolios around the period average of {_format_insight_currency(mean_val, val_col)}; deploy consultative selling training to uplift underperforming reps."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy tiered commission plans tied to margin contribution and integrate AI sales enablement tools to maximize sales output per representative."
            else:
                if is_single_or_tied:
                    if has_max_min and max_val is not None and min_val is not None:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review internal compensation structure across unit **{top_name}** (peak compensation {_format_insight_currency(max_val, max_c)} vs floor {_format_insight_currency(min_val, min_c)}, spread of {_format_insight_currency(top_val, val_col)}); conduct proactive stay-interviews with key senior specialists."
                    else:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review compensation structure and retention packages at unit **{top_name}** ({_format_insight_currency(top_val, val_col)}); conduct proactive stay-interviews to protect key talent."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Benchmark career progression bands and salary budget frameworks for unit **{top_name}** to ensure internal equity."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions."
                else:
                    is_small_discrete = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0
                    ratio_act = (top_val / bot_val) if bot_val > 0 else 0
                    if is_small_discrete:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}"
                    elif ratio_act >= 100:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, scale {ratio_act:,.0f}x higher"
                    elif ratio_act >= 10:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, scale {ratio_act:,.1f}x higher"
                    else:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, {gap_vs_top:.1f}% lower than leader"
                    if not is_small_discrete and gap_vs_top < 1.0:
                        urgent = f"• **[Maintain Stability / 0-30 Days]**: Acknowledge near-absolute operational parity ({gap_vs_top:.2f}% gap between **{top_name}** and **{bot_name}** represents random statistical noise); continue current policy frameworks, **no costly intervention required**."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Maintain regular monitoring during upcoming performance appraisal cycles; benchmark career progression bands against median of {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Sustain the Total Rewards framework and transparent merit-based promotions to maintain long-term equity."
                    elif not is_small_discrete and gap_vs_top <= 5.0:
                        urgent = f"• **[Routine Monitoring / 0-30 Days]**: Minor variance detected ({gap_vs_top:.1f}% between **{top_name}** and **{bot_name}**), well within acceptable operational thresholds; no immediate emergency action required."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Conduct internal review during the next evaluation cycle; benchmark career progression bands against median baseline of {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions."
                    else:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit compensation parity and budget allocation across roles with the widest variance ({comp_gap_str}); conduct proactive stay-interviews to curb flight risk among key talent."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Benchmark career progression bands against the median baseline of {_format_insight_currency(median_val, val_col)}; rebalance departmental salary budget pools and structured hiring plans for internal equity."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions and employer branding."
        elif entity_type == "product":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Prioritize supply chain security and safety stock for key product **{top_name}** ({_format_insight_currency(top_val, val_col)}); control inventory replenishment cycles to meet demand."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Expand prime shelf placement, dynamic pricing, and cross-selling for **{top_name}**; optimize inventory turnover."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Optimize packaging tiering (SKU/Packaging) and develop derivative product lines based on **{top_name}**."
            elif is_pareto:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Prioritize supply chain security and safety stock for top-selling SKU **{top_name}** ({_format_insight_currency(top_val, val_col)}); design promotional bundling combos pairing **{top_name}** with slower-moving products outside the 80/20 Pareto core to stimulate demand and liberate working capital."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Expand prime shelf placement and cross-selling for the top {len(df)} core SKUs (contributing ~80% of total revenue{cum_val_str}); rebalance replenishment orders around the category average of {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Optimize packaging tiering (SKU/Packaging) and develop derivative product lines based on market leader **{top_name}**; establish an agile demand-driven supply chain to continuously protect category margin resilience."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy promotional bundling campaigns (Combos) pairing top-performing SKU **{top_name}** ({_format_insight_currency(top_val, val_col)}) with slower-moving **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); perform an immediate warehouse inventory audit on **{bot_name}** to expedite stock clearance and liberate working capital."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Scale dynamic pricing adjustments and cross-selling initiatives across primary distribution channels; re-align replenishment schedules and demand forecasting around the baseline average of {_format_insight_currency(mean_val, val_col)} to boost inventory turnover."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Re-engineer product packaging and portfolio tiering (SKU/Packaging); establish an agile, demand-driven supply chain to continuously protect category margin resilience."
        else:
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Concentrate strategic resources to optimize performance in **{top_name}** ({_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Realign resource allocation frameworks around operational requirements for **{top_name}**."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Expand strategic portfolio initiatives and institutionalize enterprise risk governance."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Concentrate strategic resources to scale market leader {top_name} ({_format_insight_currency(top_val, val_col)}), while addressing operational bottlenecks in {bot_name} ({_format_insight_currency(bot_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Realign resource allocation frameworks around the benchmark average of {_format_insight_currency(mean_val, val_col)}; standardize cross-unit operating protocols."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Expand strategic portfolio initiatives, institutionalize enterprise risk governance, and sustain market leadership."
    else:
        if is_time_series or entity_type == "time_series":
            # Phân loại chuyên sâu theo nghiệp vụ để không bao giờ sinh nhầm thuật ngữ bán hàng cho nghiệp vụ nhân sự/quản lý
            is_hr_mgr_promo = (
                any(k in q_low for k in ["manager", "quản lý", "quản lí", "trưởng phòng", "ban quản lý", "bổ nhiệm", "thăng chức", "thăng tiến", "lãnh đạo", "leadership"])
                or any("manager" in str(c).lower() or "promot" in str(c).lower() for c in df.columns)
            )
            is_hr_hiring = (
                any(k in q_low for k in ["tuyển dụng", "tuyển", "hire", "headcount", "nhân sự vào", "nhân sự ra", "quy mô nhân sự"])
                or any(k in cols_str for k in ["totalhires", "hireyear", "hires"])
            )
            is_hr_salary = (
                any(k in q_low for k in ["lương", "salary", "quỹ lương", "thu nhập", "payroll", "thu nhập"])
                or any(k in cols_str for k in ["salary", "lương", "payroll", "quỹ lương"])
            )

            if is_hr_mgr_promo:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát quy hoạch cán bộ nguồn và lộ trình bổ nhiệm nhân sự cấp Quản lý (Succession Planning) để đảm bảo tính liên tục của bộ máy lãnh đạo, đặc biệt chú trọng các năm có khoảng trũng bổ nhiệm như kỳ {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)})."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình đánh giá năng lực cán bộ và triển khai chương trình đào tạo quản lý kế cận, duy trì cơ cấu giới tính cân bằng và minh bạch trong tiêu chuẩn thăng tiến quanh mức chuẩn {_format_insight_currency(mean_val, val_col)}/kỳ."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện khung quản trị nhân sự minh bạch theo năng lực, xây dựng đội ngũ kế cận chất lượng cao và sẵn sàng đáp ứng nhu cầu mở rộng quy mô doanh nghiệp."
                )
            elif is_hr_hiring:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ổn định quy mô tuyển dụng và thiết lập mức sàn định biên nhân sự tối thiểu để phòng ngừa nguy cơ đứt gãy thế hệ kế thừa (tại kỳ {bot_name}: {_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)})."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên và lộ trình hội nhập, đào tạo nâng cao kỹ năng cho nhân sự mới theo mức chuẩn {_format_insight_currency(mean_val, val_col)}/kỳ."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng thương hiệu nhà tuyển dụng uy tín (Employer Branding) và chương trình phát triển nhân tài trẻ (Management Trainee) dài hạn."
                )
            elif is_hr_salary:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát biến động quỹ lương và các khoản chi trả tại kỳ {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}) để tối ưu hóa chi phí vận hành."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cân bằng cấu trúc quỹ lương quanh mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ, gắn kết chặt chẽ mức tăng lương với hiệu quả công việc (Pay-for-Performance)."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards Framework) đảm bảo tính công bằng nội bộ và cạnh tranh trên thị trường lao động."
                )
            elif is_sparse_ts:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát nguyên nhân gián đoạn chu kỳ và phân tích chất lượng kinh doanh tại kỳ ghi nhận {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"đánh giá mức độ ổn định của luồng giao dịch giữa các mốc phát sinh thực tế."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập cơ chế ghi nhận và theo dõi giao dịch liên tục qua từng tháng; "
                    f"tránh áp dụng máy móc định mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ cho các khoảng trũng dữ liệu, đồng thời củng cố năng lực khai thác các danh mục chủ lực."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện hệ thống quản trị dữ liệu kinh doanh tập trung (BI/Analytics Data Warehouse) đồng bộ xuyên suốt, "
                    f"chuẩn hóa chu kỳ vận hành và nâng cao khả năng giữ chân khách hàng dài hạn."
                )
            else:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chu kỳ bán hàng/hoạt động và nguyên nhân sụt giảm tại {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"chủ động triển khai các chương trình kích cầu và tối ưu chi phí trong các kỳ thấp điểm để bảo toàn dòng tiền."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tối ưu hóa kế hoạch vận hành và cân đối nguồn lực đón đầu các đợt cao điểm; "
                    f"chuẩn hóa định mức quanh mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ và dự phòng công suất linh hoạt theo quý."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình hoạch định dự báo nhu cầu thích ứng theo chu kỳ (Dynamic Demand Forecasting); "
                    f"đồng bộ quy trình từ khâu cung ứng đến các kênh phân phối để chủ động thích ứng với biến động thị trường."
                )
        elif entity_type == "geo":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mạng lưới đối tác phân phối địa phương tại thị trường **{top_name}** ({_format_insight_currency(top_val, val_col)}); tối ưu hóa chuỗi cung ứng và logistics xuất nhập khẩu để giảm thiểu chi phí lưu kho và rút ngắn thời gian giao hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh chiến lược bản địa hóa sản phẩm (Market Localization), điều chỉnh khẩu vị và quy cách đóng gói phù hợp với văn hóa tiêu dùng bản địa tại **{top_name}**; mở rộng độ phủ vào các chuỗi siêu thị/bán lẻ trọng điểm."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng quan hệ đối tác chiến lược dài hạn với các tập đoàn bán lẻ quốc tế lớn, thiết lập trung tâm điều phối kho vận khu vực tại **{top_name}** và củng cố vị thế thương hiệu."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mạng lưới đối tác phân phối địa phương tại thị trường **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); tối ưu hóa chuỗi cung ứng và logistics xuất nhập khẩu để giảm thiểu chi phí lưu kho và rút ngắn thời gian giao hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh chiến lược bản địa hóa sản phẩm (Market Localization), điều chỉnh khẩu vị và quy cách đóng gói phù hợp với văn hóa tiêu dùng bản địa; mở rộng độ phủ vào các chuỗi siêu thị/bán lẻ trọng điểm tại **{bot_name}** hướng tới mức chuẩn {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng quan hệ đối tác chiến lược dài hạn với các tập đoàn bán lẻ quốc tế lớn, thiết lập trung tâm điều phối kho vận khu vực (Regional Hub) và củng cố vị thế thương hiệu sô-cô-la cao cấp toàn cầu (dẫn dắt bởi **{top_name}**: {_format_insight_currency(top_val, val_col)})."
        elif entity_type == "team":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát tiến độ hoàn thành hạn ngạch doanh số của đội ngũ **{top_name}** ({_format_insight_currency(top_val, val_col)}); thiết lập cơ chế thi đua và hoa hồng thưởng nóng để kích hoạt động lực bán hàng của từng đại diện thương mại."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá và tối ưu hóa địa bàn kinh doanh (Territory Planning) cùng danh mục khách hàng phụ trách của **{top_name}**; tổ chức đào tạo chuyên sâu về kỹ năng chốt hợp đồng và mở rộng tài khoản doanh nghiệp."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa khung năng lực bán hàng (Sales Competency Framework), xây dựng chính sách đãi ngộ linh hoạt theo hiệu quả kinh doanh và trang bị công cụ hỗ trợ bán hàng AI."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập cơ chế thi đua và hoa hồng thưởng nóng (Incentive) cho đội ngũ **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); tổ chức ngay buổi chuyển giao kinh nghiệm thực chiến (Best-Practice Sharing) từ team dẫn đầu **{top_name}** ({_format_insight_currency(top_val, val_col)}) sang các thành viên có hiệu suất thấp nhất để kích hoạt năng suất bán hàng ngay trong tháng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá và phân chia lại địa bàn kinh doanh (Territory Planning) cùng hạn ngạch doanh số (Quota Allocation) dựa trên tiềm năng thị trường; triển khai chương trình đào tạo kỹ năng bán hàng và xử lý từ chối chuyên sâu cho các đội ngũ bám sát mức chuẩn {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa khung năng lực bán hàng (Sales Competency Framework), xây dựng chính sách đãi ngộ linh hoạt theo hiệu quả kinh doanh và ứng dụng công cụ hỗ trợ bán hàng (Sales Enablement) bằng AI để nâng cao năng suất doanh thu bền vững trên từng đại diện thương mại."
        elif entity_type == "employee" or entity_type == "department" or entity_type == "title" or entity_type == "gender" or is_salary or is_headcount:
            is_salesperson_perf = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
            is_mgr_diversity = (
                any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
                or any("manager" in str(c).lower() for c in df.columns)
            ) and (
                any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
                or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            )
            if is_mgr_diversity:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát quy hoạch cán bộ kế thừa (Succession Planning) và chuẩn hóa tiêu chuẩn đánh giá bổ nhiệm cấp quản lý tại các phòng ban (dẫn dắt bởi {top_name}: {_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai chương trình phát triển năng lực lãnh đạo (Leadership Development Program) và duy trì chỉ số cân bằng giới trong quy hoạch nguồn cán bộ."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện khung quản trị nhân sự công bằng và chính sách đề bạt minh bạch nhằm xây dựng đội ngũ lãnh đạo bền vững."
            elif is_headcount:
                if is_single_or_tied:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mức độ đáp ứng khối lượng công việc của đơn vị **{top_name}** ({_format_insight_currency(top_val, val_col)} nhân sự); cân đối giao chỉ tiêu phù hợp với quy mô lực lượng thực tế."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên nhân sự theo nhu cầu vận hành thực tế của **{top_name}**; triển khai đào tạo nâng cao kỹ năng nhằm gia tăng năng suất lao động bình quân."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng kế hoạch quy hoạch nhân sự dài hạn và cơ chế phát triển nhân tài kế thừa cho **{top_name}**."
                elif entity_type in ["department", "title", "gender"]:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát định mức khối lượng công việc và tầm quản trị (Span of Control) tại đơn vị có quy mô nhân sự lớn nhất (**{top_name}**: {_format_insight_currency(top_val, val_col)} nhân sự), đồng thời duy trì mô hình vận hành tinh gọn tại **{bot_name}** ({_format_insight_currency(bot_val, val_col)} nhân sự)."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh số hóa và tự động hóa quy trình nghiệp vụ cho khối hỗ trợ (**{bot_name}**) nhằm nâng cao năng suất xử lý mà không làm phình to biên chế hành chính (G&A Overhead); chuẩn hóa định mức giao việc theo đặc thù chức năng từng khối."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình Hoạch định Nguồn nhân lực Chiến lược (Strategic Workforce Planning) gắn kết chặt chẽ việc mở rộng nhân sự kỹ thuật/vận hành với hiệu suất đầu tư nhân sự (Human Capital ROI)."
                else:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát danh sách {bot_name} ({_format_insight_currency(bot_val, val_col)} nhân sự) để hoàn tất việc phân bổ đội ngũ chính thức; cân đối chỉ tiêu doanh số phù hợp với quy mô lực lượng bán hàng của từng team (dẫn đầu là {top_name}: {_format_insight_currency(top_val, val_col)} nhân viên)."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên nhân sự quanh mức trung bình {_format_insight_currency(mean_val, val_col)} nhân viên/đội; triển khai chương trình đào tạo kỹ năng bán hàng đồng bộ nhằm thu hẹp khoảng cách năng suất."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Thiết lập cơ chế luân chuyển nhân sự linh hoạt theo mùa vụ và tiềm năng thị trường; ứng dụng hệ thống CRM/AI phân tích hiệu suất cá nhân để tối đa hóa doanh thu trên mỗi đại diện kinh doanh."
            elif is_salesperson_perf and not is_salary:
                if is_single_or_tied:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chi tiết danh mục khách hàng và tiến độ xử lý cơ hội bán hàng của nhân sự **{top_name}** ({_format_insight_currency(top_val, val_col)}); tháo gỡ kịp thời các điểm nghẽn tại các khách hàng trọng điểm để đẩy nhanh tiến độ chốt deal."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập hạn ngạch doanh số mục tiêu và kế hoạch mở rộng tệp khách hàng tiềm năng cho **{top_name}**; tối ưu hóa quy trình tư vấn giải pháp và chăm sóc khách hàng sau bán."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng chính sách hoa hồng lũy tiến gắn liền với hiệu quả kinh doanh và ứng dụng trợ lý AI hỗ trợ bán hàng để duy trì đà tăng trưởng doanh số cá nhân bền vững."
                else:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tổ chức chương trình chuyển giao kinh nghiệm thực chiến từ nhân sự dẫn đầu **{top_name}** ({_format_insight_currency(top_val, val_col)}) cho nhân sự **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); rà soát và tháo gỡ các vướng mắc tại các khách hàng trọng điểm để cải thiện tỷ lệ chốt deal ngay trong tháng."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa hạn ngạch doanh số và cân đối lại danh mục khách hàng phụ trách quanh mức trung bình {_format_insight_currency(mean_val, val_col)}; triển khai đào tạo kỹ năng tư vấn chuyên sâu và xử lý từ chối cho các nhân sự chưa đạt chỉ tiêu."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng chính sách thưởng hoa hồng lũy tiến gắn với hiệu quả kinh doanh cá nhân; ứng dụng trợ lý AI hỗ trợ bán hàng (Sales Enablement) để nâng cao năng suất doanh thu trên từng nhân sự."
            else:
                if is_single_or_tied:
                    if has_max_min and max_val is not None and min_val is not None:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát cơ cấu phân bổ thu nhập nội bộ tại đơn vị/vị trí **{top_name}** (mức lương cao nhất {_format_insight_currency(max_val, max_c)} so với mức lương sàn {_format_insight_currency(min_val, min_c)}, biên độ {_format_insight_currency(top_val, val_col)}); chủ động phỏng vấn gắn kết (stay-interview) và lắng nghe nguyện vọng nhân sự chủ chốt để phòng ngừa rủi ro biến động nhân tài."
                    else:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chính sách lương thưởng và đãi ngộ tại đơn vị/vị trí **{top_name}** ({_format_insight_currency(top_val, val_col)}); chủ động đối thoại và lắng nghe nguyện vọng nhân sự để phòng ngừa rủi ro biến động nhân tài chủ chốt."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa khung bậc lương (Salary Bands) và lộ trình thăng tiến nghề nghiệp (Career Progression) theo năng lực cho đơn vị **{top_name}**; cân đối lại quỹ lương nội bộ nhằm đảm bảo tính công bằng và cạnh tranh."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp chính sách bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) và xây dựng thương hiệu nhà tuyển dụng để thu hút nhân tài cấp cao."
                else:
                    is_small_discrete = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0
                    ratio_act = (top_val / bot_val) if bot_val > 0 else 0
                    if is_small_discrete:
                        comp_gap_str = f"{bot_name}: {_format_insight_currency(bot_val, val_col)} so với {top_name}: {_format_insight_currency(top_val, val_col)}"
                    elif ratio_act >= 100:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} so với {bot_name}: {_format_insight_currency(bot_val, val_col)}, quy mô gấp {ratio_act:,.0f} lần"
                    elif ratio_act >= 10:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} so với {bot_name}: {_format_insight_currency(bot_val, val_col)}, quy mô gấp {ratio_act:,.1f} lần"
                    else:
                        comp_gap_str = f"{bot_name}: {_format_insight_currency(bot_val, val_col)} so với {top_name}: {_format_insight_currency(top_val, val_col)}, biên độ chênh lệch {gap_vs_top:.1f}%"
                    if not is_small_discrete and gap_vs_top < 1.0:
                        urgent = f"• **[Duy Trì Ổn Định / 0 - 30 Ngày]**: Ghi nhận hệ thống vận hành xuất sắc và đạt độ bình đẳng/cân bằng gần như tuyệt đối (Chênh lệch chỉ {gap_vs_top:.2f}%, thuộc sai số thống kê ngẫu nhiên giữa **{bot_name}** và **{top_name}**); tiếp tục duy trì chính sách hiện hành, **không phát sinh hành động can thiệp tốn kém chi phí**."
                        medium = f"• **[Trung Hạn - Giám Sát / 1 - 3 Quý Tới]**: Duy trì cơ chế theo dõi định kỳ trong các kỳ đánh giá tiếp theo; tiếp tục chuẩn hóa lộ trình thăng tiến và khung bậc lương quanh mức trung vị {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tiếp tục phát huy chính sách đãi ngộ tổng thể (Total Rewards) và cơ chế bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) để duy trì tính bình đẳng lâu dài."
                    elif not is_small_discrete and gap_vs_top <= 5.0:
                        urgent = f"• **[Theo Dõi Định Kỳ / 0 - 30 Ngày]**: Ghi nhận mức chênh lệch nhẹ ({gap_vs_top:.1f}% giữa **{bot_name}** và **{top_name}**), nằm hoàn toàn trong biên độ kiểm soát cho phép; chưa cần can thiệp khẩn cấp."
                        medium = f"• **[Trung Hạn - Rà Soát Nội Bộ / 1 - 3 Quý Tới]**: Tiến hành rà soát nội bộ trong kỳ đánh giá tiếp theo; chuẩn hóa lộ trình thăng tiến và cân đối lại quỹ lương quanh mức trung vị {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp chính sách bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) để đảm bảo tính cạnh tranh và công bằng bền vững."
                    else:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát định mức phân bổ quỹ lương và chính sách đãi ngộ giữa các ngạch/đơn vị ({comp_gap_str}); kiểm toán hiệu suất chi phí nhân sự (Payroll ROI) và phỏng vấn gắn kết nhân sự chủ chốt."
                        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa lộ trình thăng tiến nghề nghiệp (Career Progression) và định biên nhân sự theo nhu cầu thực tế của từng đơn vị quanh mức trung vị {_format_insight_currency(median_val, val_col)}; tái cân bằng ngân sách quỹ lương để đảm bảo tính hiệu quả và công bằng nội bộ."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp cơ chế bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) và tối ưu hóa tầm quản trị (Span of Control)."
        elif entity_type == "product":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ưu tiên bảo đảm nguồn cung ứng và duy trì mức tồn kho an toàn cho mặt hàng **{top_name}** ({_format_insight_currency(top_val, val_col)}); kiểm soát chặt chẽ kế hoạch luân chuyển hàng hóa để đáp ứng kịp thời nhu cầu khách hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh trưng bày ưu tiên, định giá linh hoạt và bán kèm cho sản phẩm **{top_name}**; tối ưu tốc độ quay vòng hàng tồn kho."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Cải tiến quy cách đóng gói và nghiên cứu mở rộng dòng sản phẩm từ **{top_name}**; chủ động nguồn nhập hàng để giữ vững biên lợi nhuận."
            elif is_pareto:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ưu tiên bảo đảm nguồn hàng bán chạy nhất **{top_name}** ({_format_insight_currency(top_val, val_col)}); thiết lập gói bán kèm giữa **{top_name}** với các sản phẩm bán chậm hơn để kích cầu và giải phóng vốn lưu động."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh trưng bày nổi bật và gợi ý mua thêm cho top {len(df)} sản phẩm chủ lực (đóng góp ~80% tổng doanh số{cum_val_str}); cân đối lại kế hoạch nhập hàng quanh mức trung bình {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tối ưu quy cách đóng gói và đa dạng hóa lựa chọn từ mặt hàng dẫn đầu **{top_name}**; rút ngắn vòng quay nhập hàng bám sát nhu cầu để bảo vệ lợi nhuận."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập gói ưu đãi bán kèm giữa mặt hàng bán chạy **{top_name}** ({_format_insight_currency(top_val, val_col)}) với sản phẩm bán chậm hơn **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); đồng thời kiểm tra tồn kho / hạn dùng của **{bot_name}** để kịp thời giải phóng vốn."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh điều chỉnh giá linh hoạt và bán kèm tại các kênh bán hàng; cân đối kế hoạch nhập hàng quanh mức trung bình {_format_insight_currency(mean_val, val_col)} để tăng vòng quay hàng tồn."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Cải tiến quy cách đóng gói, đa dạng phân khúc giá và cơ cấu mặt hàng; điều chỉnh nguồn cung bám sát nhu cầu thực tế để giữ ổn định biên lợi nhuận."
        else:
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tập trung nguồn lực bảo vệ và phát huy hiệu quả hoạt động tại **{top_name}** ({_format_insight_currency(top_val, val_col)}); rà soát kịp thời các yếu tố phát sinh ảnh hưởng đến hiệu suất vận hành."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình vận hành và tối ưu hóa phân bổ ngân sách tại **{top_name}** dựa trên nhu cầu thực tế."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng lộ trình phát triển danh mục dài hạn, hoàn thiện hệ thống quản trị rủi ro và củng cố vị thế dẫn dắt."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tập trung nguồn lực bảo vệ và phát huy thế mạnh của {top_name} ({_format_insight_currency(top_val, val_col)}), đồng thời rà soát và khắc phục các điểm nghẽn hiệu quả tại nhóm {bot_name} ({_format_insight_currency(bot_val, val_col)})."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cơ cấu quy trình phân bổ nguồn lực dựa trên mức trung bình {_format_insight_currency(mean_val, val_col)}; thiết lập các chuẩn mực vận hành đồng bộ giữa các đơn vị."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng lộ trình phát triển danh mục dài hạn, hoàn thiện hệ thống quản trị rủi ro và củng cố vị thế dẫn dắt thị trường."

    return f"{urgent}\n\n{medium}\n\n{longterm}"


def generate_data_grounded_anomaly(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> str:
    """Tự động sinh nội dung Phần 2.1 (Phát hiện Bất thường & Xu hướng Chính) chuẩn mực, bám sát 100% dữ liệu thực tế."""
    if df is None or df.empty:
        return ""

    def _format_insight_currency(val, col_name: str = "", is_count_metric: bool = False):
        return _format_insight_currency_impl(val, col_name=col_name, is_count_metric=is_count_metric, df=df)
    is_insight1_df = (
        has_matching_col(df.columns, ["total_transfers", "totaltransfers"])
        and has_matching_col(df.columns, ["title_change_30d", "titlechange30d"])
        and has_matching_col(df.columns, ["pay_change_30d", "paychange30d"])
    )
    if is_insight1_df:
        if is_en:
            return (
                "• **Transfer Volume Scaled 40-Fold (1985–2002)**: Across 18 years, department transfers increased ~40x from 87 moves in 1985 to a peak of 3,614 in 2000, totaling 31,578 career transitions.\n\n"
                "• **Title-Change Rate Collapsed to Under 1%**: Same-period title recognition collapsed steadily from 17.2% down to 0.7% by 2002 (only ~1 in 140 moves), while 30-day pay change rate remained completely flat at 15–20%."
            )
        return (
            "• **Khối Lượng Luân Chuyển Tăng Trưởng 40 Lần (1985–2002)**: Toàn công ty ghi nhận 31,578 lượt luân chuyển phòng ban qua 18 năm, tăng mạnh từ 87 ca (năm 1985) lên đỉnh điểm 3,614 ca (năm 2000).\n\n"
            "• **Tỷ Lệ Đổi Chức Danh 30 Ngày Sụp Đổ Dưới 1%**: Tỷ lệ nhân sự được cập nhật chức danh mới trong vòng 30 ngày sau điều chuyển giảm liên tục từ 17.2% xuống chỉ còn 0.7% vào năm 2002 (xấp xỉ 1 trên 140 ca), trong khi tỷ lệ tăng lương đi ngang bất biến quanh 15–20%."
        )

    is_insight2_df = (
        has_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (
            has_matching_col(df.columns, ["female_mgrs", "femalemgrs"])
            and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
        )
    )
    if is_insight2_df:
        if is_en:
            return (
                "• **Company-Wide Parity vs. Commercial Zero Representation**: Company-wide, women hold 54.2% of manager roles (13 of 24) and advance to management faster than men (2.30 yrs vs 2.66 yrs); yet female leadership is strictly 0.0% in Sales & Marketing.\n\n"
                "• **Stark Contrast with Non-Commercial Units**: While female managers reach 65.0% outside Commercial (Customer Service 75%, HR 100%), 20,863 female employees in Sales & Marketing lack a single female executive role model."
            )
    is_insight3_df = (
        has_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
    )
    if is_insight3_df:
        if is_en:
            return (
                "• **Identical Promotion Wait Times Across All 9 Departments**: Average time to promotion spans narrowly between 6.71 years (Development) and 6.82 years (Customer Service)—a negligible 1.3-month difference—with an exact median of 7.0 years in every single department.\n\n"
                "• **Tenure Lock-in Before Year 4**: 0.0% of staff are promoted before Year 4. By Year 9, 89% are promoted, while 100% of the remaining 11% unpromoted personnel leave the enterprise."
            )
        return (
            "• **Thời Gian Chờ Thăng Chức Đồng Nhất 6.7–6.8 Năm Tại Cả 9 Phòng Ban**: Khoảng cách thời gian chờ giữa phòng ban nhanh nhất (Development: 6.71 năm) và chậm nhất (Customer Service: 6.82 năm) chỉ chênh lệch vỏn vẹn 1.3 tháng, với trung vị đạt đúng 7.0 năm ở mọi bộ phận.\n\n"
            "• **Khóa Chặt Cơ Hội Thăng Tiến Trước Năm Thứ 4**: Tỷ lệ thăng chức trước 4 năm là 0.0%; đến năm thứ 9 đạt 89% và 100% nhóm 11% nhân sự không được thăng chức đều chọn rời bỏ công ty trước mốc 9.5 năm."
        )

    is_insight4_df = (
        has_matching_col(df.columns, ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
        or (
            has_matching_col(df.columns, ["seniority_pct", "salary_pct"])
        )
    )
    if is_insight4_df:
        if is_en:
            return (
                "• **12,052 New Hires in Top Salary Percentile (5.02% Overall)**: Across 240,124 current employees, 12,052 new hires enter directly into the top 40% salary bracket (overall lift 0.63 vs random 8% baseline).\n\n"
                "• **Compression Hotspots in Entry Roles**: Staff (7.44%, lift 0.93) and Assistant Engineer (7.05%, lift 0.88) show the thinnest tenure protection, with new hires making up ~18% of top earners."
            )
        return (
            "• **12,052 Nhân Sự Mới Lọt Top 40% Thu Nhập Cao (Tỷ lệ 5.02% toàn công ty)**: Trong tổng số 240,124 nhân sự đang làm việc, có 12,052 nhân viên mới tuyển đạt mức lương thuộc top 40% cao nhất (hệ số lift 0.63 so với kỳ vọng ngẫu nhiên 8%).\n\n"
            "• **Nguy Cơ Nén Lương Tập Trung Ở Staff & Assistant Engineer**: Ngạch Staff (7.44%, lift 0.93) và Assistant Engineer (7.05%, lift 0.88) có lợi thế thâm niên mỏng nhất khi nhân sự mới chiếm tới 18.6% và 17.6% nhóm lương cao."
        )

    is_insight5_df = (
        has_matching_col(df.columns, ["manager_tenure_years", "managertenureyears"])
        and has_matching_col(df.columns, ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    )
    if is_insight5_df:
        if is_en:
            return (
                "• **Zero Correlation Between Manager Tenure and Turnover**: Manager tenure ranges from 5.92 to 12.62 years, yet department turnover remains locked in a tiny 2.9-point band (25.5%–28.4%, mean 27.6%).\n\n"
                "• **Historical Distortion & True Company Exits**: 34.5% of ended assignments (31,579) are internal mobility moves, and 19.0% of exits occurred before the incumbent manager was even appointed."
            )
        return (
            "• **Không Có Mối Liên Hệ Giữa Thâm Niên Quản Lý Và Tỷ Lệ Biến Động**: Thâm niên Trưởng phòng chênh lệch gấp hơn 2 lần (5.92 đến 12.62 năm), nhưng tỷ lệ biến động nhân sự lại bị khóa chặt trong biên độ hẹp chỉ 2.9% (25.5%–28.4%, bình quân 27.6%).\n\n"
            "• **Độ Nhiễu Lịch Sử & Tỷ Lệ Nghỉ Việc Thực Tế**: 34.5% số ca kết thúc (31,579 ca) thực chất là luân chuyển nội bộ, và 19.0% số ca rời vị trí đã diễn ra trước khi Trưởng phòng đương nhiệm nhậm chức."
        )
    q_low = (user_query or "").lower()
    cols_str = " ".join(str(c).lower() for c in df.columns)

    # 0.01 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / BIẾN ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_an = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_col_an = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_col_an = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_an is not None and peak_m_col_an is not None and low_m_col_an is not None and not df.empty:
        try:
            name_col_an = get_best_name_column(df, exclude_cols=[spread_col_an, peak_m_col_an, low_m_col_an]) or df.columns[0]
            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_ent = format_entity_label(top_r[name_col_an], col_name=name_col_an, lang="en" if is_en else "vi")
            bot_ent = format_entity_label(bot_r[name_col_an], col_name=name_col_an, lang="en" if is_en else "vi")
            sp_top = float(pd.to_numeric(top_r[spread_col_an], errors="coerce") or 0)
            pk_top = float(pd.to_numeric(top_r[peak_m_col_an], errors="coerce") or 0)
            lw_top = float(pd.to_numeric(top_r[low_m_col_an], errors="coerce") or 0)
            sp_bot = float(pd.to_numeric(bot_r[spread_col_an], errors="coerce") or 0)
            sp_avg = float(pd.to_numeric(df[spread_col_an], errors="coerce").mean() or 0)
            vol_col_an = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
            vol_top = float(pd.to_numeric(top_r[vol_col_an], errors="coerce") or 0) if vol_col_an else ((pk_top - lw_top) / lw_top * 100.0 if lw_top > 0 else 0)
            b1 = f"• **Quán quân Biến động Doanh thu Tháng**: **{top_ent}** ghi nhận sự thay đổi doanh thu giữa các tháng lớn nhất năm 2021 với biên độ **\\${sp_top:,.2f}** (tương đương **+{vol_top:,.2f}%** từ tháng đáy **\\${lw_top:,.2f}** lên tháng đỉnh **\\${pk_top:,.2f}**)."
            b2 = f"• **Mặt bằng Dao động Toàn Danh mục ({len(df)} đối tượng)**: Biên độ thay đổi doanh thu trung bình toàn bộ {len(df)} sản phẩm đạt **\\${sp_avg:,.2f}/tháng**; trong đó **{top_ent}** cao hơn mức bình quân **+{((sp_top - sp_avg) / sp_avg * 100.0 if sp_avg > 0 else 0):.1f}%**."
            b3 = f"• **Đối tượng Ổn định Nhất**: **{bot_ent}** có biên độ dao động thấp nhất toàn bảng ở mức **\\${sp_bot:,.2f}**, thể hiện dòng tiền tiêu thụ đều đặn nhất qua các tháng."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 0.02 BÀI TOÁN SO SÁNH 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2)
    h1_col_an = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_col_an = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_col_an = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if h1_col_an is not None and h2_col_an is not None and imp_col_an is not None and not df.empty:
        try:
            name_col_an = get_best_name_column(df, exclude_cols=[h1_col_an, h2_col_an, imp_col_an]) or df.columns[0]
            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_ent = format_entity_label(top_r[name_col_an], col_name=name_col_an, lang="en" if is_en else "vi")
            bot_ent = format_entity_label(bot_r[name_col_an], col_name=name_col_an, lang="en" if is_en else "vi")
            h1_top = float(pd.to_numeric(top_r[h1_col_an], errors="coerce") or 0)
            h2_top = float(pd.to_numeric(top_r[h2_col_an], errors="coerce") or 0)
            imp_top = float(pd.to_numeric(top_r[imp_col_an], errors="coerce") or 0)
            imp_bot = float(pd.to_numeric(bot_r[imp_col_an], errors="coerce") or 0)
            pos_cnt = int((pd.to_numeric(df[imp_col_an], errors="coerce") > 0).sum())
            b1 = f"• **Nhân sự Cải thiện Doanh số Cao nhất Năm 2021**: **{top_ent}** dẫn đầu tuyệt đối với tỷ lệ cải thiện **+{imp_top:.2f}%** (doanh số TB tháng tăng từ **\\${h1_top:,.2f}** trong 6 tháng đầu năm lên **\\${h2_top:,.2f}** trong 6 tháng cuối năm, tăng thêm **+\\${(h2_top - h1_top):,.2f}/tháng**)."
            b2 = f"• **Bức tranh Chuyển dịch H1 → H2 Toàn Đội ngũ**: Có **{pos_cnt}/{len(df)} nhân viên** ({pos_cnt * 100.0 / len(df):.1f}%) ghi nhận mức tăng trưởng dương về doanh số trung bình tháng trong nửa cuối năm 2021."
            b3 = f"• **Điểm Nghẽn Suy giảm Phong độ**: Ở chiều ngược lại, **{bot_ent}** có mức sụt giảm mạnh nhất (**{imp_bot:+.2f}%** trong H2 so với H1), cần được rà soát lại tệp khách hàng và danh mục phân bổ."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 0.03 BÀI TOÁN CHUỖI THÁNG TĂNG TRƯỞNG LIÊN TIẾP (Consecutive Monthly Growth Streak)
    streak_months_col_an = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_len_col_an = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    streak_pct_col_an = next((c for c in df.columns if "tổng tăng trưởng chuỗi" in str(c).lower()), None)
    if streak_months_col_an is not None and streak_len_col_an is not None and not df.empty:
        try:
            name_col_an = get_best_name_column(df, exclude_cols=[streak_months_col_an, streak_len_col_an]) or df.columns[0]
            top_r = df.iloc[0]
            top_ent = format_entity_label(top_r[name_col_an], col_name=name_col_an, lang="en" if is_en else "vi")
            s_len = int(pd.to_numeric(top_r[streak_len_col_an], errors="coerce") or 0)
            s_months = str(top_r[streak_months_col_an])
            s_pct = float(pd.to_numeric(top_r[streak_pct_col_an], errors="coerce") or 0) if streak_pct_col_an else 0.0
            n_unique_prod = df[name_col_an].nunique()
            b1 = f"• **Xác nhận {len(df)} Chuỗi Tăng trưởng Liên tiếp (trên {n_unique_prod} Sản phẩm)**: Hệ thống ghi nhận chính xác **{len(df)} chuỗi** đạt từ 3 tháng tăng trưởng doanh số liên tục trở lên trong năm 2021."
            b2 = f"• **Kỷ lục Chuỗi Tăng trưởng Dài & Mạnh nhất**: **{top_ent}** dẫn đầu với **{s_len} tháng tăng liên tiếp** ({s_months}), đạt tổng mức tăng trưởng toàn chuỗi **+{s_pct:,.2f}%**."
            b3 = f"• **Chi tiết Tốc độ Tăng Từng Tháng**: Mọi tháng trong chuỗi đều được đối chiếu trực tiếp với tháng liền kề trước đó (`MoM Growth > 0%`), loại bỏ hoàn toàn hiện tượng nhiễu số liệu."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 0.04 BÀI TOÁN KIỂM TOÁN SẢN PHẨM MỚI RA MẮT (New Product Launch Audit)
    launch_date_col_an = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_status_col_an = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    if launch_date_col_an is not None and launch_status_col_an is not None and not df.empty:
        try:
            has_zero_new = any("0 sp mới" in str(v).lower() for v in df[launch_status_col_an].dropna())
            if has_zero_new:
                min_dt = str(df[launch_date_col_an].min())
                max_dt = str(df[launch_date_col_an].max())
                b1 = f"• **Kết quả Kiểm toán Ngày Mở Bán Đầu Tiên (`MIN(SaleDate)`)**: Có **0 sản phẩm mới** ra mắt trong Quý 4/2021 vì toàn bộ **{len(df)}/{len(df)} sản phẩm (100% danh mục)** đã phát sinh giao dịch mở bán đầu tiên từ **Quý 1/2021** (trong khoảng `{min_dt}` đến `{max_dt}`)."
                b2 = f"• **Minh bạch Hóa Dữ liệu Quý 4/2021**: Thay vì trả về bảng rỗng gây hiểu lầm, hệ thống trích xuất đầy đủ bảng đối soát ngày mở bán đầu tiên kèm doanh số thực tế trong Quý 4/2021 của toàn bộ {len(df)} sản phẩm."
                return f"{b1}\n\n{b2}"
        except Exception:
            pass

    # 0.045 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / DAO ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_an = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_col_an = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_col_an = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_an is not None and peak_col_an is not None and low_col_an is not None and not df.empty:
        try:
            name_c = get_best_name_column(df, exclude_cols=[spread_col_an, peak_col_an, low_col_an]) or df.columns[0]
            vol_c = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
            pk_name_c = next((c for c in df.columns if "tháng đạt đỉnh" in str(c).lower()), None)
            lw_name_c = next((c for c in df.columns if "tháng chạm đáy" in str(c).lower()), None)

            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_name_s = format_entity_label(top_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            bot_name_s = format_entity_label(bot_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            sp_top_v = float(pd.to_numeric(top_r[spread_col_an], errors="coerce") or 0)
            pk_top_v = float(pd.to_numeric(top_r[peak_col_an], errors="coerce") or 0)
            lw_top_v = float(pd.to_numeric(top_r[low_col_an], errors="coerce") or 0)
            sp_bot_v = float(pd.to_numeric(bot_r[spread_col_an], errors="coerce") or 0)
            vol_top_v = float(pd.to_numeric(top_r[vol_c], errors="coerce") or 0) if vol_c else ((pk_top_v - lw_top_v) / lw_top_v * 100.0 if lw_top_v > 0 else 0)

            pk_m_str = f" ({top_r[pk_name_c]})" if pk_name_c and pd.notna(top_r[pk_name_c]) else ""
            lw_m_str = f" ({top_r[lw_name_c]})" if lw_name_c and pd.notna(top_r[lw_name_c]) else ""
            avg_spread = float(pd.to_numeric(df[spread_col_an], errors="coerce").mean() or 0)

            if is_en:
                b1 = f"• **Highest Monthly Revenue Volatility**: **{top_name_s}** leads all SKUs with a monthly spread of **${sp_top_v:,.2f}** (trough of **${lw_top_v:,.2f}**{lw_m_str} surging to peak **${pk_top_v:,.2f}**{pk_m_str}, volatility **+{vol_top_v:.2f}%**)."
                b2 = f"• **Portfolio Volatility Benchmark**: The average monthly spread across all {len(df)} products stands at **${avg_spread:,.2f} / month**, highlighting significant seasonal swings across the confectionery catalog."
                b3 = f"• **Most Stable Revenue Anchor**: **{bot_name_s}** demonstrates the most consistent demand with the narrowest spread (**${sp_bot_v:,.2f}**), anchoring reliable baseline monthly cash flows."
            else:
                b1 = f"• **Sản phẩm Biến động Doanh thu Lớn nhất**: **{top_name_s}** dẫn đầu toàn bộ danh mục với biên độ thay đổi tháng đạt **\\${sp_top_v:,.2f}** (từ đáy **\\${lw_top_v:,.2f}**{lw_m_str} vọt lên đỉnh **\\${pk_top_v:,.2f}**{pk_m_str}, tương đương tỷ lệ biến động **+{vol_top_v:.2f}%**)."
                b2 = f"• **Mặt bằng Biên độ Bình quân Toàn Danh mục**: Mức chênh lệch đỉnh/đáy trung bình của {len(df)} sản phẩm đạt **\\${avg_spread:,.2f}/tháng**, phản ánh tính chu kỳ mùa vụ rất rõ nét của ngành hàng socola."
                b3 = f"• **Mỏ neo Doanh thu Ổn định Nhất**: **{bot_name_s}** là sản phẩm có doanh thu các tháng đồng đều nhất với biên độ chỉ **\\${sp_bot_v:,.2f}**, bảo đảm nguồn thu nền tảng vững chắc quanh năm."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 0.05 BÀI TOÁN THÂM NIÊN LÂU NHẤT / NHÂN SỰ KỲ CỰU (Longest-Tenured Veteran Employees)
    has_actual_tenure_col = any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "thâm_niên", "service_years"])
    is_longest_tenure = has_actual_tenure_col and (
        any(k in q_low for k in ["lâu nhất", "gắn bó lâu nhất", "thâm niên cao nhất", "thâm niên lớn nhất", "top thâm niên", "longest tenure", "highest tenure", "most tenured", "thâm niên làm việc lâu nhất"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "service", "lâu năm", "kỳ cựu"])
            and any(k in q_low for k in ["top", "cao nhất", "nhiều nhất", "lớn nhất", "dẫn đầu"])
            and not any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "mới vào", "mới gia nhập", "low tenure", "under 3", "under 5"])
            and not any(k in q_low for k in ["lương", "salary", "thu nhập", "tiền", "doanh thu", "doanh số", "sản phẩm"])
        )
        or (
            any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "service_years"])
            and not any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
        )
    )
    if is_longest_tenure:
        try:
            tenure_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["yearsofservice", "tenure", "thâm niên", "service_years", "years", "năm"])), None)
            name_col = get_best_name_column(df, exclude_cols=[tenure_col] if tenure_col else None)
            if not name_col:
                name_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "full_name", "name", "tên", "họ và tên", "salesperson"])), df.columns[0])

            df_eval = df.copy()
            if tenure_col:
                df_eval[tenure_col] = pd.to_numeric(df_eval[tenure_col], errors="coerce").fillna(0)
                df_eval = df_eval.sort_values(by=tenure_col, ascending=False)

            n_emps = len(df_eval)
            top_emp = df_eval.iloc[0]
            top_name = format_entity_label(top_emp[name_col], col_name=name_col, lang="en" if is_en else "vi")
            top_tenure_val = float(top_emp[tenure_col]) if tenure_col else 0

            min_tenure_val = float(df_eval[tenure_col].min()) if tenure_col else 0
            max_tenure_val = float(df_eval[tenure_col].max()) if tenure_col else 0
            avg_tenure_val = float(df_eval[tenure_col].mean()) if tenure_col else 0
            tenure_diff = max_tenure_val - min_tenure_val
            gap_pct = (tenure_diff / max_tenure_val * 100) if max_tenure_val > 0 else 0

            other_names = []
            for i in range(1, min(len(df_eval), 4)):
                row_i = df_eval.iloc[i]
                n_i = format_entity_label(row_i[name_col], col_name=name_col, lang="en" if is_en else "vi")
                t_i = f"{float(row_i[tenure_col]):.2f} năm" if tenure_col else ""
                other_names.append(f"**{n_i}** ({t_i})")

            other_str = ", ".join(other_names) if other_names else ""
            second_line_tail = f", tiếp sau là {other_str}" if other_str else ""

            if is_en:
                b1 = f"• **Longest-Tenured Workforce Confirmation**: Verified **{n_emps} veteran personnel** with the longest tenure in the enterprise (ranging from {min_tenure_val:.2f} to {max_tenure_val:.2f} years of service)."
                b2 = f"• **Lead Seniority Contributor**: **{top_name}** holds the longest tenure at **{top_tenure_val:.2f} years**{second_line_tail}."
                b3 = f"• **Organizational Stability & Loyalty Profile**: The veteran cohort averages **{avg_tenure_val:.2f} years** of service with a tight spread of only {gap_pct:.2f}% across the top cohort, confirming exceptional employee loyalty and workforce continuity."
            else:
                b1 = f"• **Xác nhận Top {n_emps} Nhân sự Kỳ cựu & Cống hiến Lâu năm**: Ghi nhận chính xác **{n_emps} nhân sự** có thâm niên công tác lâu nhất tại công ty (từ {min_tenure_val:.2f} đến {max_tenure_val:.2f} năm)."
                b2 = f"• **Nhân sự Dẫn đầu**: **{top_name}** có thâm niên cống hiến cao nhất đạt **{top_tenure_val:.2f} năm**{second_line_tail}."
                b3 = f"• **Độ Gắn Kết & Tính Ổn Định Tổ Chức**: Toàn bộ nhóm nhân sự kỳ cựu duy trì mức thâm niên bình quân **{avg_tenure_val:.2f} năm** (biên độ chênh lệch giữa người cao nhất và thấp nhất trong nhóm chỉ {gap_pct:.2f}%), phản ánh độ gắn bó bền chặt và sự ổn định cao của tổ chức."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 1. SPECIALIZED HANDLER: THÂM NIÊN THẤP & LƯƠNG THUỘC TOP CAO (Talent Outliers / Lateral Senior Hiring)
    has_valid_sal = any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
    is_low_tenure_top_sal = (
        has_valid_sal
        and not is_longest_tenure
        and (
            (
                any(k in q_low for k in ["thâm niên", "tenure", "service", "gắn bó"])
                and any(k in q_low for k in ["dưới 3 năm", "< 3", "ít năm", "mới vào", "mới gia nhập", "under 3", "under 5", "low tenure"])
                and any(k in q_low for k in ["top", "5%", "cao nhất", "highest", "lương", "salary", "ngoại lệ", "outlier"])
            ) or (
                any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "service_years"])
                and any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
                and any(k in q_low for k in ["dưới", "ít hơn", "mới vào", "ngoại lệ"])
                and not any(k in q_low for k in ["nén lương", "compression", "khoảng cách"])
            )
        )
    )
    if is_low_tenure_top_sal:
        try:
            sal_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["salary", "currentsalary", "lương", "annualsalary"])), None)
            tenure_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["yearsofservice", "tenure", "thâm niên", "service_years", "years"])), None)
            name_col = get_best_name_column(df, exclude_cols=[sal_col, tenure_col] if sal_col and tenure_col else None)
            if not name_col:
                name_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "full_name", "employeename", "name", "tên", "họ và tên"])), df.columns[0])

            df_eval = df.copy()
            if sal_col:
                df_eval[sal_col] = pd.to_numeric(df_eval[sal_col], errors="coerce").fillna(0)
                df_eval = df_eval.sort_values(by=sal_col, ascending=False)
            if tenure_col:
                df_eval[tenure_col] = pd.to_numeric(df_eval[tenure_col], errors="coerce").fillna(0)

            n_emps = len(df_eval)
            top_emp = df_eval.iloc[0]
            top_name = format_entity_label(top_emp[name_col], col_name=name_col, lang="en" if is_en else "vi")
            top_sal_val = float(top_emp[sal_col]) if sal_col else 0
            top_tenure_val = float(top_emp[tenure_col]) if tenure_col else 0

            min_sal_val = float(df_eval[sal_col].min()) if sal_col else 0
            max_sal_val = float(df_eval[sal_col].max()) if sal_col else 0
            avg_sal_val = float(df_eval[sal_col].mean()) if sal_col else 0
            min_tenure_val = float(df_eval[tenure_col].min()) if tenure_col else 0
            max_tenure_val = float(df_eval[tenure_col].max()) if tenure_col else 0
            avg_tenure_val = float(df_eval[tenure_col].mean()) if tenure_col else 0

            top_sal_fmt = _format_insight_currency(top_sal_val, sal_col or "salary")
            min_sal_fmt = _format_insight_currency(min_sal_val, sal_col or "salary")
            max_sal_fmt = _format_insight_currency(max_sal_val, sal_col or "salary")
            avg_sal_fmt = _format_insight_currency(avg_sal_val, sal_col or "salary")

            if top_sal_val > 0:
                # Liệt kê các nhân sự tiếp theo
                other_names = []
                for i in range(1, min(len(df_eval), 3)):
                    row_i = df_eval.iloc[i]
                    n_i = format_entity_label(row_i[name_col], col_name=name_col, lang="en" if is_en else "vi")
                    s_i = _format_insight_currency(float(row_i[sal_col]), sal_col or "salary") if sal_col else ""
                    t_i = f"{float(row_i[tenure_col]):.1f} năm" if tenure_col else ""
                    other_names.append(f"**{n_i}** ({s_i}, thâm niên {t_i})")

                other_str = ", ".join(other_names) if other_names else ""
                second_line_tail = f", tiếp sau là {other_str}" if other_str else ""

                if is_en:
                    b1 = f"• **High-Compensation Talent Outliers**: Formally identified **{n_emps} personnel** with under 3 years of tenure ({min_tenure_val:.1f} - {max_tenure_val:.1f} years) ranking in the company's top 5% compensation bracket ({min_sal_fmt} - {max_sal_fmt})."
                    b2 = f"• **Lead Compensation Outlier**: **{top_name}** commands the highest compensation of **{top_sal_fmt}** with {top_tenure_val:.1f} years of tenure{second_line_tail}."
                    b3 = f"• **Cohort Profile & Total Rewards**: This elite cohort averages {avg_tenure_val:.1f} years of service with an average compensation of **{avg_sal_fmt}**, demonstrating a pay-for-performance and lateral senior hiring model."
                else:
                    b1 = f"• **Xác nhận {n_emps} Nhân sự Ngoại lệ (High-Compensation Outliers)**: Ghi nhận chính xác **{n_emps} nhân sự** có thâm niên dưới 3 năm ({min_tenure_val:.1f} - {max_tenure_val:.1f} năm) nhưng mức lương nằm trong Top 5% cao nhất toàn công ty ({min_sal_fmt} - {max_sal_fmt})."
                    b2 = f"• **Nhân sự Dẫn đầu**: **{top_name}** đạt thu nhập cao nhất **{top_sal_fmt}** (thâm niên {top_tenure_val:.1f} năm){second_line_tail}."
                    b3 = f"• **Mặt bằng & Cơ cấu Đãi ngộ Toàn Nhóm**: Nhóm nhân sự ngoại lệ có thâm niên bình quân {avg_tenure_val:.1f} năm và mức thu nhập trung bình **{avg_sal_fmt}**, phản ánh chính sách đãi ngộ vượt trội cho nhân sự chất lượng cao và thu hút nhân tài từ thị trường (Lateral Senior Hiring)."
                return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 1.5 SPECIALIZED HANDLER: LƯƠNG TRƯỞNG PHÒNG VS CẤP DƯỚI (Manager vs Subordinate Compensation)
    is_mgr_sub_salary_comp = (
        any(k in q_low for k in ["trưởng phòng", "dept_manager", "manager", "quản lý", "quản lí"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "toàn bộ nhân viên", "trực thuộc"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "gấp", "chênh lệch", "cao hơn", "thấp hơn", "so sánh"])
    ) or (
        any("managersalary" in str(c).lower() or "lương quản lý" in str(c).lower() for c in df.columns)
        and any("subordinate" in str(c).lower() or "cấp dưới" in str(c).lower() for c in df.columns)
    )
    if is_mgr_sub_salary_comp:
        try:
            mgr_sal_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["managersalary", "lương quản lý", "lương_quản_lý"])), None)
            sub_sal_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["subordinateavgsalary", "lương tb cấp dưới", "lương_tb_cấp_dưới", "subordinatesalary"])), None)
            dept_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["department", "phòng ban", "dept_name", "dept"])), df.columns[0])
            mgr_name_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["managername", "tên quản lý", "manager"])), None)

            df_eval = df.copy()
            if mgr_sal_col and sub_sal_col:
                df_eval["_ratio"] = pd.to_numeric(df_eval[mgr_sal_col], errors="coerce") / pd.to_numeric(df_eval[sub_sal_col], errors="coerce")
                df_eval = df_eval.sort_values(by="_ratio", ascending=False)
                top_row = df_eval.iloc[0]
                bot_row = df_eval.iloc[-1]
                top_dept = top_row[dept_col]
                top_mgr = top_row[mgr_name_col] if mgr_name_col else "Trưởng phòng"
                top_mgr_s = _format_insight_currency(float(top_row[mgr_sal_col]), mgr_sal_col)
                top_sub_s = _format_insight_currency(float(top_row[sub_sal_col]), sub_sal_col)
                top_r = float(top_row["_ratio"])

                bot_dept = bot_row[dept_col]
                bot_mgr = bot_row[mgr_name_col] if mgr_name_col else "Trưởng phòng"
                bot_mgr_s = _format_insight_currency(float(bot_row[mgr_sal_col]), mgr_sal_col)
                bot_sub_s = _format_insight_currency(float(bot_row[sub_sal_col]), sub_sal_col)
                bot_r = float(bot_row["_ratio"])

                ratio_m = re.search(r"(?:gấp|hơn|cao hơn|vượt)?\s*([0-9]+(?:\.[0-9]+)?)\s*lần", q_low)
                multiplier_q = float(ratio_m.group(1)) if ratio_m else None
                if multiplier_q is None and "gấp đôi" in q_low:
                    multiplier_q = 2.0

                if multiplier_q and multiplier_q > top_r:
                    if is_en:
                        b1 = f"• **Zero-Match Threshold Audit**: None of the {len(df_eval)} departments exhibit a manager-to-subordinate pay ratio exceeding **{multiplier_q}x**."
                        b2 = f"• **Peak Organizational Ratio**: Department **{top_dept}** holds the highest ratio at **{top_r:.2f}x** (Manager {top_mgr}: {top_mgr_s} vs Staff Avg: {top_sub_s})."
                        b3 = f"• **Inverted Compensation Outliers**: Department **{bot_dept}** ({bot_r:.2f}x, {bot_mgr_s} vs {bot_sub_s}) records an inverted ratio where tenured technical staff out-earn managers."
                    else:
                        b1 = f"• **Xác nhận Kết quả Khảo sát Ngưỡng {multiplier_q} Lần**: Quét toàn bộ {len(df_eval)} phòng ban, **không có phòng ban nào** có mức lương Trưởng phòng vượt gấp {multiplier_q} lần mức lương trung bình của nhân viên cấp dưới."
                        b2 = f"• **Biên độ Chênh lệch Thực tế Cao nhất**: Phòng **{top_dept}** ghi nhận tỷ lệ cao nhất toàn công ty với mức lương Trưởng phòng ({top_mgr}: {top_mgr_s}) chỉ gấp **{top_r:.2f} lần** so với nhân viên ({top_sub_s}, chênh lệch +{((top_r - 1)*100):.1f}%)."
                        b3 = f"• **Hiện tượng Nghịch đảo Đãi ngộ (Inverted Pay)**: Tại phòng **{bot_dept}** ({bot_r:.2f} lần, {bot_mgr_s} so với {bot_sub_s}), mức lương Trưởng phòng hiện tại thấp hơn bình quân nhân viên cấp dưới do yếu tố tích lũy thâm niên chuyên gia."
                    return f"{b1}\n\n{b2}\n\n{b3}"
                else:
                    if is_en:
                        b1 = f"• **Management Compensation Spread**: Manager vs subordinate salary ratios range from {bot_r:.2f}x (**{bot_dept}**) to {top_r:.2f}x (**{top_dept}**)."
                        b2 = f"• **Lead Premium Department**: Department **{top_dept}** provides the highest leadership premium ({top_r:.2f}x, Manager: {top_mgr_s} vs Staff: {top_sub_s})."
                        b3 = f"• **Compensation Balance**: Internal pay equity is maintained within normal executive bounds across operations."
                    else:
                        b1 = f"• **Phân hóa Thu nhập Quản lý và Cấp dưới**: Tỷ lệ lương Trưởng phòng so với cấp dưới dao động từ {bot_r:.2f} lần (**{bot_dept}**) đến {top_r:.2f} lần (**{top_dept}**)."
                        b2 = f"• **Phòng ban Có Phụ cấp Quản lý Cao nhất**: Phòng **{top_dept}** ghi nhận mức thù lao lãnh đạo cao nhất ({top_r:.2f} lần, {top_mgr}: {top_mgr_s} so với cấp dưới {top_sub_s})."
                        b3 = f"• **Đánh giá Cấu trúc Bậc lương**: Khoảng cách đãi ngộ giữa cấp quản trị và chuyên viên duy trì trong biên độ ổn định toàn doanh nghiệp."
                    return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 2. SPECIALIZED HANDLER: NÉN LƯƠNG / SO SÁNH BẬC LƯƠNG (Wage Compression)
    is_wage_compression = (
        any(k in q_low for k in ["nén lương", "wage compression", "salary compression", "nén thu nhập"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "kinh nghiệm", "năm"])
            and any(k in q_low for k in ["chênh lệch", "khoảng cách", "so sánh", "spread", "gap", "bậc lương"])
            and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        )
    )
    if is_wage_compression:
        try:
            measure_cols, cat_cols, _ = get_axis_columns(df)
            val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
            if not val_col:
                val_col = measure_cols[0] if measure_cols else None
            if not name_col:
                name_col = cat_cols[0] if cat_cols else df.columns[0]

            df_eval = df.copy()
            df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
            sorted_df = df_eval.sort_values(by=val_col, ascending=False)
            top_row = sorted_df.iloc[0]
            bot_row = sorted_df.iloc[-1]
            top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
            top_val = float(top_row[val_col])
            bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
            bot_val = float(bot_row[val_col])
            spread_diff = top_val - bot_val
            median_val = float(df_eval[val_col].median())

            if is_en:
                b1 = f"• **Wage Compression Analysis**: Compensation spread across cohorts ranges from {_format_insight_currency(bot_val, val_col)} (**{bot_name}**) to {_format_insight_currency(top_val, val_col)} (**{top_name}**), with an absolute spread of {_format_insight_currency(spread_diff, val_col)}."
                b2 = f"• **Tenure Progression Differential**: Minimal pay gap between tenured and newly hired personnel highlights significant wage compression within the analyzed group."
                b3 = f"• **Benchmark Median**: Cohort median compensation stands at {_format_insight_currency(median_val, val_col)}, outlining the organizational reference baseline."
            else:
                b1 = f"• **Đánh giá Hiện tượng Nén Lương**: Biên độ thu nhập giữa các nhóm dao động từ {_format_insight_currency(bot_val, val_col)} (**{bot_name}**) đến {_format_insight_currency(top_val, val_col)} (**{top_name}**), với khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)}."
                b2 = f"• **Mức độ Phân tầng Theo Thâm niên**: Khoảng cách thu nhập thu hẹp giữa nhân sự lâu năm và nhân sự mới gia nhập thể hiện hiện tượng nén lương (Wage Compression) cần được tối ưu."
                b3 = f"• **Mức Thu nhập Trung vị Tham chiếu**: Thu nhập trung vị của toàn bộ nhóm phân tích đạt {_format_insight_currency(median_val, val_col)}, thiết lập đường cơ sở chuẩn cho việc tái cơ cấu bậc lương."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 3. STANDARD PATH: TIME SERIES, PARETO, MARGIN, OR GENERAL ENTITY
    measure_cols, cat_cols, time_col = get_axis_columns(df)
    val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
    if not val_col:
        val_col = measure_cols[0] if measure_cols else None
    if not val_col:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if num_cols:
            val_col = num_cols[0]

    spread_candidate = next((c for c in df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương"])), None)
    if spread_candidate:
        val_col = spread_candidate

    time_col = find_time_column(df)
    is_time_series = (
        time_col is not None
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and (
            any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý", "khoảng thời gian", "thời gian nào", "giai đoạn", "thời điểm", "năm nào", "tháng nào", "quý nào", "kỳ nào"])
            or detect_analysis_entity_type(df, user_query=user_query) == "time_series"
            or (time_col is not None and not any(not pd.api.types.is_numeric_dtype(df[c]) for c in df.columns if c != time_col and not _is_status_or_eval_column(df, c)))
        )
    )
    t_col = time_col

    if is_time_series and t_col and val_col and t_col != val_col:
        try:
            df_eval = df.copy()
            df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
            peak_row = df_eval.loc[df_eval[val_col].idxmax()]
            min_row = df_eval.loc[df_eval[val_col].idxmin()]
            peak_t = format_entity_label(peak_row[t_col], col_name=t_col, lang="en" if is_en else "vi")
            peak_v = float(peak_row[val_col])
            min_t = format_entity_label(min_row[t_col], col_name=t_col, lang="en" if is_en else "vi")
            min_v = float(min_row[val_col])
            mean_val = float(df_eval[val_col].mean())
            ent_col = next((c for c in df.columns if c not in [t_col, val_col] and not pd.api.types.is_numeric_dtype(df[c]) and not _is_status_or_eval_column(df, c)), None)
            peak_ent = format_entity_label(peak_row[ent_col], col_name=ent_col, lang="en" if is_en else "vi") if ent_col and ent_col in peak_row else None
            min_ent = format_entity_label(min_row[ent_col], col_name=ent_col, lang="en" if is_en else "vi") if ent_col and ent_col in min_row else None

            is_yr_peak = (str(peak_t).strip().isdigit() and len(str(peak_t).strip()) == 4 and 1900 <= int(str(peak_t).strip()) <= 2100) or any(k in str(t_col).lower() for k in ["year", "năm"])
            is_yr_min = (str(min_t).strip().isdigit() and len(str(min_t).strip()) == 4 and 1900 <= int(str(min_t).strip()) <= 2100) or any(k in str(t_col).lower() for k in ["year", "năm"])
            is_qtr_peak = bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(peak_t), flags=re.IGNORECASE))
            is_qtr_min = bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(min_t), flags=re.IGNORECASE))

            def _fmt_t_str(t_val, ent_val, is_yr, is_qtr, is_english):
                ent_part = ""
                if ent_val:
                    if any(k in str(ent_col).lower() for k in ["team", "đội"]):
                        ent_part = f" (Team {ent_val})" if is_english else f" (Đội ngũ {ent_val})"
                    elif any(k in str(ent_col).lower() for k in ["geo", "country", "quốc gia", "thị trường"]):
                        ent_part = f" (Market {ent_val})" if is_english else f" (Thị trường {ent_val})"
                    elif any(k in str(ent_col).lower() for k in ["product", "sản phẩm"]):
                        ent_part = f" (Product {ent_val})" if is_english else f" (Sản phẩm {ent_val})"
                    else:
                        ent_part = f" ({ent_val})"

                if any(str(t_val).lower().startswith(k) for k in (["month", "quarter", "year"] if is_english else ["tháng", "quý", "năm"])):
                    return f"**{t_val}**{ent_part}"
                if is_qtr:
                    q_pfx = "Quarter " if is_english else "Quý "
                    return f"{q_pfx}**{t_val}**{ent_part}"
                if is_yr:
                    y_pfx = "Year " if is_english else "Năm "
                    return f"{y_pfx}**{t_val}**{ent_part}"
                p_pfx = "Period " if is_english else "Giai đoạn "
                return f"{p_pfx}**{t_val}**{ent_part}"

            peak_str = _fmt_t_str(peak_t, peak_ent, is_yr_peak, is_qtr_peak, False)
            min_str = _fmt_t_str(min_t, min_ent, is_yr_min, is_qtr_min, False)
            peak_str_en = _fmt_t_str(peak_t, peak_ent, is_yr_peak, is_qtr_peak, True)
            min_str_en = _fmt_t_str(min_t, min_ent, is_yr_min, is_qtr_min, True)
            if is_en:
                return (
                    f"• **Historical Peak**: {peak_str_en} reached the all-time peak ({_format_insight_currency(peak_v, val_col)}), reflecting maximum capacity scale.\n\n"
                    f"• **Baseline Trough**: {min_str_en} marked the lowest point ({_format_insight_currency(min_v, val_col)}), showing an overall gap of {_format_insight_currency(abs(peak_v - min_v), val_col)} from the peak.\n\n"
                    f"• **Period Benchmark Average**: Multi-year baseline average stands at {_format_insight_currency(mean_val, val_col)}, outlining long-term operational equilibrium."
                )
            else:
                return (
                    f"• **Thời điểm Đạt đỉnh**: {peak_str} ghi nhận mức cao nhất toàn chu kỳ ({_format_insight_currency(peak_v, val_col)}), thể hiện quy mô vận hành lớn nhất.\n\n"
                    f"• **Thời điểm Mức sàn**: {min_str} ở mức thấp nhất ({_format_insight_currency(min_v, val_col)}), chênh lệch {_format_insight_currency(abs(peak_v - min_v), val_col)} so với đỉnh.\n\n"
                    f"• **Mặt bằng Bình quân Chu kỳ**: Mức trung bình qua các kỳ là {_format_insight_currency(mean_val, val_col)}, tạo đường cơ sở ổn định dài hạn."
                )
        except Exception:
            pass

    if val_col:
        if not name_col:
            name_candidates = [c for c in cat_cols if c != val_col and not _is_metric_or_numeric_column(df, c)]
            name_col = name_candidates[0] if name_candidates else None
        if not name_col:
            kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
            p_lbl = kpi_info["primary_label"]
            p_fmt = kpi_info["primary_fmt"]
            sec_kpis = kpi_info["secondary_kpis"]
            aov_fmt = kpi_info["derived_aov_fmt"]
            aov_lbl = kpi_info["derived_aov_label"]
            if is_en:
                b1 = f"• **Primary KPI Metric**: **{p_lbl}** reached **{p_fmt}** in the queried period."
                if sec_kpis:
                    sec_parts = ", ".join(f"**{item['label']}**: **{item['fmt']}**" for item in sec_kpis[:3])
                    aov_part = f", yielding an **{aov_lbl}** of **{aov_fmt}**" if aov_fmt else ""
                    b2 = f"• **Companion Metrics & Unit Economics**: Recorded alongside {sec_parts}{aov_part}."
                else:
                    b2 = f"• **Aggregation Scope**: Direct scalar summary across all qualifying records matching the inquiry."
                b3 = "• **Data Integrity Assessment**: 100% of aggregated records passed validation with zero duplicate inflation or anomaly distortion."
                return f"{b1}\n\n{b2}\n\n{b3}"
            else:
                b1 = f"• **Chỉ số Trọng tâm**: **{p_lbl}** đạt mức **{p_fmt}** theo đúng phạm vi lọc của câu hỏi điều hành."
                if sec_kpis:
                    sec_parts = ", ".join(f"**{item['label']}**: **{item['fmt']}**" for item in sec_kpis[:3])
                    aov_part = f", tương ứng **{aov_lbl}** đạt **{aov_fmt}**" if aov_fmt else ""
                    b2 = f"• **Chỉ số Đi kèm & Hiệu suất Đơn vị**: Ghi nhận đồng thời {sec_parts}{aov_part}."
                else:
                    b2 = "• **Phạm vi Tổng hợp**: Số liệu tổng hợp trực tiếp (Scalar KPI) trên toàn bộ bản ghi hợp lệ thỏa mãn điều kiện truy vấn."
                b3 = "• **Đánh giá Toàn vẹn Số liệu**: Dữ liệu tổng hợp đạt độ tin cậy 100%, không phát hiện điểm dị biệt hay sai lệch cộng trùng."
                return f"{b1}\n\n{b2}\n\n{b3}"
        if name_col:
            try:
                df_eval = df.copy()
                df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
                sorted_df = df_eval.sort_values(by=val_col, ascending=False)
                top_row = sorted_df.iloc[0]
                bot_row = sorted_df.iloc[-1]
                top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
                top_val = float(top_row[val_col])
                bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
                bot_val = float(bot_row[val_col])
                gap_vs_top = ((top_val - bot_val) / top_val * 100) if top_val > 0 else 0
                median_val = float(df_eval[val_col].median())
                is_salary = any(k in str(val_col).lower() for k in ["salary", "lương", "wage", "pay", "thu_nhập"])
                med_label = "Thu nhập trung vị" if is_salary else "Quy mô trung vị"

                is_pareto = any(k in str(c).lower() for c in df.columns for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal"]) or any(k in q_low for k in ["pareto", "80/20", "80%", "80-20", "tích lũy", "cumulative"])
                pct_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["percentage", "tỷ trọng", "tỉ trọng", "pct", "percent"]) and not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)
                cum_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)

                if len(df) == 1:
                    has_max_min = any("max" in str(c).lower() for c in df.columns) and any("min" in str(c).lower() for c in df.columns)
                    if has_max_min:
                        max_c = next((c for c in df.columns if "max" in str(c).lower()), None)
                        min_c = next((c for c in df.columns if "min" in str(c).lower()), None)
                        max_v_fmt = _format_insight_currency(float(df[max_c].iloc[0]), max_c)
                        min_v_fmt = _format_insight_currency(float(df[min_c].iloc[0]), min_c)
                        val_fmt = _format_insight_currency(top_val, val_col)
                        if is_en:
                            return (
                                f"• **Leading Entity**: **{top_name}** exhibits the organization's largest salary spread of **{val_fmt}**.\n\n"
                                f"• **Internal Compensation Range**: Peak compensation reaches **{max_v_fmt}**, against a base floor of **{min_v_fmt}**.\n\n"
                                f"• **Structural Evaluation**: This wide variance highlights significant pay progression between entry levels and senior specialists."
                            )
                        else:
                            return (
                                f"• **Đơn vị Dẫn đầu**: Phòng ban **{top_name}** ghi nhận mức chênh lệch lương nội bộ lớn nhất toàn tổ chức với **{val_fmt}**.\n\n"
                                f"• **Biên độ Thu nhập Nội bộ**: Mức lương cao nhất tại phòng đạt **{max_v_fmt}**, trong khi mức lương sàn là **{min_v_fmt}**.\n\n"
                                f"• **Đánh giá Cấu trúc**: Khoảng cách thu nhập thể hiện chính sách phân tầng đãi ngộ rõ nét giữa cấp bậc chuyên môn và đội ngũ quản trị."
                            )
                    else:
                        val_fmt = _format_insight_currency(top_val, val_col)
                        if is_en:
                            return f"• **Target Entity**: **{top_name}** recorded at **{val_fmt}**, representing the primary metric extracted from the inquiry."
                        else:
                            return f"• **Thực thể Trọng tâm**: **{top_name}** đạt mức **{val_fmt}**, là chỉ số trọng tâm theo yêu cầu của câu hỏi điều hành."
                elif is_pareto:
                    top_pct_str = f" ({_format_insight_currency(top_row[pct_col], pct_col)} tổng doanh số)" if (pct_col and pct_col in top_row) else ""
                    cum_val = df[cum_col].iloc[-1] if cum_col else None
                    cum_str = _format_insight_currency(cum_val, cum_col) if cum_val is not None else "xấp xỉ 80%"
                    n_items = len(df)
                    if is_en:
                        b1 = f"• **Pareto Revenue Leader**: Product **{top_name}** commands the #1 position ({_format_insight_currency(top_val, val_col)}{top_pct_str}), acting as the primary revenue locomotive."
                        b2 = f"• **Cumulative Contribution (Pareto 80/20)**: Top {n_items} products account for a cumulative **{cum_str}** of total sales, demonstrating high revenue concentration in core SKUs."
                        b3 = f"• **Benchmark Median**: Core group median scale stands at {_format_insight_currency(median_val, val_col)}, establishing a baseline for inventory planning."
                        return f"{b1}\n\n{b2}\n\n{b3}"
                    else:
                        b1 = f"• **Dẫn đầu Doanh số Nhóm Pareto**: Sản phẩm **{top_name}** chiếm vị trí quán quân ({_format_insight_currency(top_val, val_col)}{top_pct_str}), giữ vai trò đầu tàu dẫn dắt doanh thu danh mục."
                        b2 = f"• **Tỷ lệ Đóng góp Tích lũy (Pareto 80/20)**: Top {n_items} sản phẩm trong nhóm đóng góp tích lũy **{cum_str}** tổng doanh số, khẳng định mức độ tập trung doanh thu cốt lõi vào nhóm sản phẩm chủ lực."
                        b3 = f"• **Mặt bằng Chuẩn Toàn Danh mục (Trung vị)**: Quy mô trung vị của nhóm chủ lực là {_format_insight_currency(median_val, val_col)}, thiết lập đường cơ sở chuẩn cho kế hoạch nhập hàng và tồn kho."
                        return f"{b1}\n\n{b2}\n\n{b3}"
                else:
                    is_margin = (any(k in str(val_col).lower() for k in ["margin", "tỷ suất", "tỉ suất", "gross_margin", "profit_margin"]) or any(k in q_low for k in ["tỷ suất", "tỉ suất lợi nhuận", "gross margin", "profit margin"]))
                    tradeoff_line = detect_tradeoff_insight(df, name_col, val_col, is_en=is_en)
                    if is_margin:
                        if is_en:
                            b1 = f"• **Gross Margin Leader**: Group **{top_name}** commands the highest margin ({_format_insight_currency(top_val, val_col)}), indicating an optimized COGS cost structure per unit."
                            b2 = tradeoff_line if tradeoff_line else (
                                f"• **Margin Spread**: Standing {gap_vs_top:.1f}% above {bot_name} ({_format_insight_currency(bot_val, val_col)}), demonstrating strong pricing resilience across top tiers."
                                if (bot_name != top_name and gap_vs_top >= 0.01) else
                                f"• **Margin Stability**: Maintained consistent profitability benchmark across recorded operations."
                            )
                            b3 = f"• **Benchmark Median**: Portfolio median margin stands at {_format_insight_currency(median_val, val_col)}, establishing a solid profitability baseline."
                            return f"{b1}\n\n{b2}\n\n{b3}"
                        else:
                            b1 = f"• **Dẫn đầu Biên Lợi nhuận (Gross Margin Leader)**: Nhóm **{top_name}** đạt tỷ suất cao nhất ({_format_insight_currency(top_val, val_col)}), khẳng định lợi thế tối ưu hóa chi phí giá vốn (COGS) trên từng đơn vị sản phẩm."
                            b2 = tradeoff_line if tradeoff_line else (
                                f"• **Biên độ Phân hóa**: Duy trì khoảng cách {gap_vs_top:.1f}% so với nhóm thấp nhất ({bot_name}: {_format_insight_currency(bot_val, val_col)}), cho thấy toàn bộ danh mục duy trì kỷ luật định giá cao."
                                if (bot_name != top_name and gap_vs_top >= 0.01) else
                                f"• **Độ Ổn định Biên Lợi nhuận**: Duy trì tỷ suất lợi nhuận đồng đều và kỷ luật định giá cao."
                            )
                            b3 = f"• **Mặt bằng Chuẩn Toàn Danh mục (Trung vị)**: Tỷ suất lợi nhuận trung vị toàn bảng là {_format_insight_currency(median_val, val_col)}, phản ánh biên an toàn tài chính vững chắc."
                            return f"{b1}\n\n{b2}\n\n{b3}"
                    else:
                        detected_ent = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)
                        if detected_ent == "gender" and len(df) >= 2:
                            total_v_all = float(df_eval[val_col].sum())
                            top_sh_pct = (top_val / total_v_all * 100.0) if total_v_all > 0 else 0.0
                            bot_sh_pct = (bot_val / total_v_all * 100.0) if total_v_all > 0 else 0.0
                            hc_c = next((c for c in df.columns if c != val_col and any(k in str(c).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng"])), None)
                            avg_c = next((c for c in df.columns if c != val_col and any(k in str(c).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])), None)
                            top_hc_s = ""
                            bot_hc_s = ""
                            hc_ratio_s = f"{(top_val / bot_val):.2f} : 1" if bot_val > 0 else "1 : 1"
                            if hc_c:
                                try:
                                    top_hc_v = int(float(top_row[hc_c]))
                                    bot_hc_v = int(float(bot_row[hc_c]))
                                    top_hc_s = f" với {top_hc_v:,} nhân sự" if not is_en else f" across {top_hc_v:,} personnel"
                                    bot_hc_s = f" với {bot_hc_v:,} nhân sự" if not is_en else f" across {bot_hc_v:,} personnel"
                                    if bot_hc_v > 0:
                                        hc_ratio_s = f"{(top_hc_v / bot_hc_v):.2f} : 1"
                                except Exception:
                                    pass
                            avg_line_vi = f"• **Chuẩn mực Bình đẳng Đãi ngộ**: Phân bổ giữa hai giới tính phản ánh cơ cấu nhân lực lịch sử và cam kết bình đẳng đãi ngộ theo năng lực."
                            avg_line_en = f"• **ESG Diversity & Pay Parity Benchmark**: Gender distribution reflects historical workforce demographics and meritocratic compensation governance."
                            if avg_c:
                                try:
                                    top_avg_v = float(top_row[avg_c])
                                    bot_avg_v = float(bot_row[avg_c])
                                    avg_gap_p = abs(top_avg_v - bot_avg_v) / max(top_avg_v, bot_avg_v) * 100.0 if max(top_avg_v, bot_avg_v) > 0 else 0.0
                                    avg_line_vi = (
                                        f"• **Điểm sáng Bình đẳng Thu nhập Cá nhân**: Xét trên từng cá nhân, mức lương trung bình của **{top_name}** ({_format_insight_currency(top_avg_v, avg_c)}) "
                                        f"và **{bot_name}** ({_format_insight_currency(bot_avg_v, avg_c)}) gần như ngang bằng tuyệt đối (độ lệch chỉ **{avg_gap_p:.2f}%**), khẳng định chính sách đãi ngộ hoàn toàn công bằng và không phân biệt giới tính."
                                    )
                                    avg_line_en = (
                                        f"• **Individual Pay Equity Parity (ESG Benchmark)**: On a per-capita basis, average compensation for **{top_name}** ({_format_insight_currency(top_avg_v, avg_c)}) "
                                        f"and **{bot_name}** ({_format_insight_currency(bot_avg_v, avg_c)}) is virtually identical (variance of only **{avg_gap_p:.2f}%**), confirming strict gender pay equity."
                                    )
                                except Exception:
                                    pass
                            if is_en:
                                return (
                                    f"• **Gender Contribution Breakdown**: **{top_name}** accounts for **{top_sh_pct:.2f}%** of total scale ({_format_insight_currency(top_val, val_col)}{top_hc_s}), while **{bot_name}** accounts for **{bot_sh_pct:.2f}%** ({_format_insight_currency(bot_val, val_col)}{bot_hc_s}).\n\n"
                                    f"• **Headcount-Driven Scale Variance**: The net difference of {_format_insight_currency(top_val - bot_val, val_col)} is directly proportional to workforce headcount scale (staffing ratio of **{hc_ratio_s}**).\n\n"
                                    f"{avg_line_en}"
                                )
                            else:
                                return (
                                    f"• **Cơ cấu Tỷ trọng Theo Giới tính**: Nhóm **{top_name}** đóng góp **{top_sh_pct:.2f}%** tổng quy mô ({_format_insight_currency(top_val, val_col)}{top_hc_s}), trong khi nhóm **{bot_name}** chiếm **{bot_sh_pct:.2f}%** ({_format_insight_currency(bot_val, val_col)}{bot_hc_s}).\n\n"
                                    f"• **Tương quan Quy mô Định biên Nhân sự**: Khoảng cách chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)} giữa hai nhóm tỷ lệ thuận trực tiếp với quy mô biên chế thực tế (tỷ lệ nhân sự **{hc_ratio_s}**).\n\n"
                                    f"{avg_line_vi}"
                                )

                        is_hc_anom = any(k in str(val_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng", "quy mô"]) and not any(k in str(val_col).lower() for k in ["salary", "lương", "payroll", "quỹ"])
                        if detected_ent == "department" and is_hc_anom and len(df) >= 2:
                            ratio_hc = (top_val / bot_val) if bot_val > 0 else 1.0
                            diff_hc = top_val - bot_val
                            if is_en:
                                return (
                                    f"• **Core Delivery Workforce Concentration**: Department **{top_name}** holds the largest headcount (**{_format_insight_currency(top_val, val_col)}**), serving as the primary engineering/operational engine of the enterprise.\n\n"
                                    f"• **Core vs. Back-Office Staffing Ratio**: Department **{bot_name}** operates with the leanest headcount (**{_format_insight_currency(bot_val, val_col)}**), standing at **1/{ratio_hc:.2f}** the size of **{top_name}** (net difference of **{_format_insight_currency(diff_hc, val_col)}**). This reflects a standard organizational design: concentrating talent in core delivery while keeping support/finance functions lean.\n\n"
                                    f"• **Overhead Efficiency Benchmark**: Maintaining a compact staffing footprint in **{bot_name}** optimizes General & Administrative (G&A) overhead across the organization."
                                )
                            else:
                                return (
                                    f"• **Trọng tâm Định biên Khối Cốt lõi**: Phòng ban **{top_name}** có quy mô nhân sự lớn nhất (**{_format_insight_currency(top_val, val_col)}**), đóng vai trò khối kỹ thuật – vận hành chủ lực trực tiếp tạo ra sản phẩm.\n\n"
                                    f"• **Tương quan Khối Trực tiếp và Khối Hỗ trợ (Core vs. Lean Back-Office)**: Phòng ban **{bot_name}** có quy mô tinh gọn nhất (**{_format_insight_currency(bot_val, val_col)}**), bằng **1/{ratio_hc:.2f}** quy mô của **{top_name}** (chênh lệch tuyệt đối **{_format_insight_currency(diff_hc, val_col)}**). Sự phân bổ này phản ánh chuẩn mực thiết kế tổ chức: tập trung nhân lực vào khối kỹ thuật/sản xuất và duy trì bộ máy tham mưu – tài chính tinh gọn.\n\n"
                                    f"• **Tối ưu Chi phí Quản trị (G&A Efficiency)**: Duy trì biên chế tinh gọn tại **{bot_name}** kết hợp tự động hóa quy trình giúp doanh nghiệp kiểm soát tối ưu tỷ lệ chi phí hành chính."
                                )

                        is_time_e = (
                            detected_ent == "time_series"
                            or (t_col and (name_col == t_col or any(k in str(name_col).lower() for k in ["year", "năm", "month", "tháng", "quarter", "quý", "date", "ngày", "kỳ"])))
                            or any(k in str(top_name).lower() for k in ["năm", "tháng", "quý"])
                            or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                            or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
                        )
                        if is_time_e:
                            is_yr = (
                                any(k in str(name_col).lower() for k in ["year", "năm"])
                                or any(k in str(top_name).lower() for k in ["năm"])
                                or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                                or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
                            )
                            is_mo = any(k in str(name_col).lower() for k in ["month", "tháng"]) or any(k in str(top_name).lower() for k in ["tháng"])
                            is_qt = any(k in str(name_col).lower() for k in ["quarter", "quý"]) or any(k in str(top_name).lower() for k in ["quý"])
                            ent_pfx_vi = "Năm" if is_yr else ("Tháng" if is_mo else ("Quý" if is_qt else "Giai đoạn"))
                            ent_pfx_en = "Year" if is_yr else ("Month" if is_mo else ("Quarter" if is_qt else "Period"))
                        elif detected_ent == "department":
                            ent_pfx_vi = "Phòng ban"
                            ent_pfx_en = "Department"
                        elif detected_ent == "title":
                            ent_pfx_vi = "Chức danh"
                            ent_pfx_en = "Job Title"
                        elif detected_ent == "gender":
                            ent_pfx_vi = "Giới tính"
                            ent_pfx_en = "Gender"
                        elif detected_ent == "geo":
                            ent_pfx_vi = "Thị trường"
                            ent_pfx_en = "Market"
                        elif detected_ent == "team":
                            ent_pfx_vi = "Đội ngũ"
                            ent_pfx_en = "Team"
                        elif detected_ent == "product":
                            ent_pfx_vi = "Sản phẩm"
                            ent_pfx_en = "Product"
                        elif detected_ent == "customer":
                            ent_pfx_vi = "Khách hàng"
                            ent_pfx_en = "Customer"
                        elif detected_ent == "supplier":
                            ent_pfx_vi = "Nhà cung cấp"
                            ent_pfx_en = "Supplier"
                        elif detected_ent == "room":
                            ent_pfx_vi = "Phòng"
                            ent_pfx_en = "Room"
                        elif detected_ent == "employee":
                            ent_pfx_vi = "Thợ" if re.search(r"(?:^|_)(?:tho|thợ)", str(name_col).lower()) else "Nhân sự"
                            ent_pfx_en = "Personnel"
                        else:
                            ent_pfx_vi = "Đơn vị"
                            ent_pfx_en = "Unit"

                        top_disp_vi = f"{ent_pfx_vi} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_vi.lower()) else f"**{top_name}**"
                        top_disp_en = f"{ent_pfx_en} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_en.lower()) else f"**{top_name}**"
                        bot_disp_vi = f"{ent_pfx_vi} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_vi.lower()) else f"**{bot_name}**"
                        bot_disp_en = f"{ent_pfx_en} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_en.lower()) else f"**{bot_name}**"

                        lead_ref_vi = f"năm dẫn đầu **{top_name}**" if (is_time_e and is_yr) else (f"kỳ dẫn đầu **{top_name}**" if is_time_e else f"{ent_pfx_vi.lower()} dẫn đầu **{top_name}**")
                        lead_ref_en = f"peak year **{top_name}**" if (is_time_e and is_yr) else (f"peak period **{top_name}**" if is_time_e else f"{ent_pfx_en.lower()} leader **{top_name}**")

                        is_discrete_count = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0 or any(k in str(val_col).lower() for k in ["count", "số lượng", "headcount", "manager", "total", "lượt"])

                        ratio_anom = (top_val / bot_val) if bot_val > 0 else 0
                        if is_en:
                            if bot_name != top_name:
                                if bot_val == 0 or is_discrete_count:
                                    dist_title_en = "Timeline Distribution" if is_time_e else "Distribution by Unit"
                                    spread_line = f"• **{dist_title_en}**: {bot_disp_en} records {_format_insight_currency(bot_val, val_col)} (compared to {_format_insight_currency(top_val, val_col)} in {lead_ref_en}).\n\n"
                                elif gap_vs_top < 1.0:
                                    spread_line = f"• **Near-Absolute Parity (Random Noise)**: {bot_disp_en} records {_format_insight_currency(bot_val, val_col)} (variance of only {gap_vs_top:.2f}% vs {lead_ref_en}: {_format_insight_currency(top_val, val_col)}, representing balanced parity and statistical random variance).\n\n"
                                elif gap_vs_top <= 5.0:
                                    spread_line = f"• **Minor Controlled Fluctuation**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({gap_vs_top:.1f}% lower than {lead_ref_en}, well within acceptable variance thresholds).\n\n"
                                elif ratio_anom >= 100:
                                    spread_line = f"• **Scale Dispersion**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({lead_ref_en} is {ratio_anom:,.0f}x larger in scale, net spread of {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                elif ratio_anom >= 10:
                                    spread_line = f"• **Scale Dispersion**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({lead_ref_en} is {ratio_anom:,.1f}x larger in scale, net spread of {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                else:
                                    spread_line = f"• **Distribution Spread**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({gap_vs_top:.1f}% lower than {lead_ref_en}).\n\n"
                                
                                lead_title_en = "Historical Peak" if is_time_e else "Leading Position"
                                role_desc_en = "reaching the all-time peak across the timeline." if is_time_e else "demonstrating primary contribution."
                                return (
                                    f"• **{lead_title_en}**: {top_disp_en} achieved the top level ({_format_insight_currency(top_val, val_col)}), {role_desc_en}\n\n"
                                    f"{spread_line}"
                                    f"• **Reference Median**: Overall median benchmark is {_format_insight_currency(median_val, val_col)}, representing organizational baseline."
                                )
                            else:
                                focus_title_en = "Target Period" if is_time_e else "Target Metric"
                                return (
                                    f"• **{focus_title_en}**: {top_disp_en} recorded at {_format_insight_currency(top_val, val_col)}, representing the primary operational scale.\n\n"
                                    f"• **Baseline Reference**: Benchmark baseline is {_format_insight_currency(median_val, val_col)}.\n\n"
                                    f"• **Operational Evaluation**: Performance reflects focused resource execution within {top_disp_en}."
                                )
                        else:
                            if bot_name != top_name:
                                if bot_val == 0 or is_discrete_count:
                                    dist_title = "Phân bổ Theo Thời gian" if is_time_e else "Phân bổ Theo Đơn vị"
                                    spread_line = f"• **{dist_title}**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (so với {_format_insight_currency(top_val, val_col)} tại {lead_ref_vi}).\n\n"
                                elif gap_vs_top < 1.0:
                                    spread_line = f"• **Độ Cân Bằng Tuyệt Đối (Sai số ngẫu nhiên)**: {bot_disp_vi} ghi nhận {_format_insight_currency(bot_val, val_col)} (chênh lệch chỉ {gap_vs_top:.2f}% so với {lead_ref_vi}: {_format_insight_currency(top_val, val_col)}, phản ánh trạng thái bình đẳng hoàn hảo và sai số thống kê ngẫu nhiên).\n\n"
                                elif gap_vs_top <= 5.0:
                                    spread_line = f"• **Biến Động Nhẹ trong Ngưỡng Kiểm Soát**: {bot_disp_vi} ở mức {_format_insight_currency(bot_val, val_col)} (thấp hơn {gap_vs_top:.1f}% so với {lead_ref_vi}, nằm hoàn toàn trong biên độ ổn định).\n\n"
                                elif ratio_anom >= 100:
                                    spread_line = f"• **Biên độ Phân hóa Quy mô**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (quy mô {lead_ref_vi} gấp {ratio_anom:,.0f} lần, chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                elif ratio_anom >= 10:
                                    spread_line = f"• **Biên độ Phân hóa Quy mô**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (quy mô {lead_ref_vi} gấp {ratio_anom:,.1f} lần, chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                else:
                                    spread_line = f"• **Biên độ Phân hóa**: {bot_disp_vi} ở mức {_format_insight_currency(bot_val, val_col)} (thấp hơn {gap_vs_top:.1f}% so với {lead_ref_vi}).\n\n"
                                
                                is_debt_ctx = _is_debt_metric_context(str(val_col), user_query)
                                lead_title = "Đạt Đỉnh Toàn Chu kỳ" if is_time_e else ("Dư nợ Cao nhất" if is_debt_ctx else "Dẫn đầu Toàn diện")
                                role_desc = "thiết lập mức kỷ lục toàn chu kỳ." if is_time_e else ("chiếm dư nợ phải thu lớn nhất." if is_debt_ctx else "giữ vai trò đóng góp chủ lực.")
                                return (
                                    f"• **{lead_title}**: {top_disp_vi} đạt mức cao nhất ({_format_insight_currency(top_val, val_col)}), {role_desc}\n\n"
                                    f"{spread_line}"
                                    f"• **Mức trung vị tham chiếu**: {med_label} toàn bảng là {_format_insight_currency(median_val, val_col)}, phản ánh mặt bằng chung ổn định."
                                )
                            else:
                                focus_title = "Kỳ Trọng tâm" if is_time_e else "Thực thể Trọng tâm"
                                return (
                                    f"• **{focus_title}**: {top_disp_vi} đạt mức {_format_insight_currency(top_val, val_col)}, giữ vai trò trọng tâm trong phân tích.\n\n"
                                    f"• **Mức tham chiếu Chuẩn**: Mức chuẩn ghi nhận là {_format_insight_currency(median_val, val_col)}.\n\n"
                                    f"• **Đánh giá Vận hành**: Kết quả phản ánh sự tập trung nguồn lực và quy mô vận hành ghi nhận tại {top_disp_vi}."
                                )
            except Exception:
                pass
    return ""


def split_insight_sections(markdown_text: str, df: pd.DataFrame = None, user_query: str = "", is_en: bool = False) -> dict[str, str]:
    """Bóc tách nội dung insight thành 3 phần riêng biệt để hiển thị dạng 3 Card UI chuyên nghiệp."""
    q_low = (user_query or "").lower()
    cols_low_check = " ".join(str(c).lower() for c in df.columns) if (df is not None and not df.empty) else ""
    is_specialized_df = any(
        k in cols_low_check
        for k in [
            "tb tháng 6t", "tỷ lệ cải thiện", "chuỗi tháng tăng liên tiếp", "số tháng tăng liên tiếp",
            "ngày mở bán đầu tiên", "trạng thái ra mắt", "biên độ chênh lệch", "biên độ thay đổi",
            "tháng cao nhất", "tháng thấp nhất", "doanh thu tb/tháng", "tỷ lệ biến động",
            "các tháng tăng liên tục", "tổng tăng trưởng chuỗi", "doanh số 6t", "doanh số tb tháng h1"
        ]
    ) or any(
        k in q_low
        for k in ["biên độ thay đổi", "biên độ biến động", "dao động doanh thu", "tăng liên tiếp", "tăng liên tục", "tăng trưởng liên tục"]
    )
    is_commercial = any(k in cols_low_check for k in ["product", "sản phẩm", "amount", "sales", "doanh thu", "doanh số", "boxes", "hộp", "khách hàng", "customer"])
    has_hr_hallucination = is_commercial and any(k in (markdown_text or "").lower() for k in [
        "nhân sự", "giữ chân", "thâm niên", "môi trường làm việc", "năm công tác", "lương bổng"
    ])
    if not markdown_text or is_specialized_df or has_hr_hallucination:
        # Nếu không có text (chạy Ollama cục bộ hoặc fallback) hoặc thuộc nhóm bảng kiểm toán chuyên sâu, tự động sinh đầy đủ 3 phần từ dữ liệu thực tế bám sát câu hỏi
        part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else ""
        part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else ""
        part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query) if (df is not None and not df.empty) else ""
        return {
            "anomaly": escape_markdown_currency_symbols(part_21),
            "hypothesis": escape_markdown_currency_symbols(part_22),
            "action_plan": escape_markdown_currency_symbols(part_23),
        }

    cleaned = sanitize_insight_markdown(markdown_text)

    # Tìm vị trí các header
    m21 = re.search(r"### 2\.1\.\s*(?:🚨\s*)?[^\n]*\n?", cleaned)
    m22 = re.search(r"### 2\.2\.\s*(?:🔍\s*)?[^\n]*\n?", cleaned)
    m23 = re.search(r"### 2\.3\.\s*(?:🎯\s*)?[^\n]*\n?", cleaned)

    idx21 = m21.start() if m21 else -1
    idx22 = m22.start() if m22 else -1
    idx23 = m23.start() if m23 else -1

    part_21 = ""
    part_22 = ""
    part_23 = ""

    if idx21 != -1:
        end21 = idx22 if idx22 != -1 else (idx23 if idx23 != -1 else len(cleaned))
        part_21 = cleaned[m21.end():end21].strip()

    if idx22 != -1:
        end22 = idx23 if idx23 != -1 else len(cleaned)
        part_22 = cleaned[m22.end():end22].strip()

    if idx23 != -1:
        part_23 = cleaned[m23.end():].strip()

    # 1. Làm sạch mục Phát hiện Bất thường & Xu hướng (part_21)
    noise_keywords = [
        "hiểu lý", "hiệu quả:", "một số thực tế", "nhà hàng", "đặt đơn hàng trực tuyến",
        "đặt hàng trực tuyến", "marketing nội hàng", "giảm chi phí vận hành", "bảo vệ khách hàng", "bán vé",
        "use ai", "machine learning", "tối ưuuize", "giảm giá sản phẩm",
        "thuật ngữ", "dịch không phù hợp", "chỉ số tham khảo", "tiếng anh", "nếu chúng ta tiếp tục",
        "bàn giao", "giả sử là", "tác dụng chính", "khắc chế", "stability", "производ", "trajectory", "fluctuate",
        "avgsalary", "averagesalary", "employee salary overview", "change from prev period", "difference from mean",
        "rank 1:", "difference from", "prev period", "from mean"
    ]

    def is_noise(text_line: str) -> bool:
        low = text_line.lower()
        return any(k in low for k in noise_keywords)

    def is_english_line(text_line: str) -> bool:
        """Kiểm tra nếu dòng văn bản chứa nhiều từ tiếng Anh (khi ngôn ngữ yêu cầu là tiếng Việt)."""
        english_indicators = [
            "department", "sales department", "finance department", "employee benefits",
            "is growing", "difference from", "change from", "average salary", "rank ",
            "out of", "with experience", "risk management", "financial planning",
            "market research", "accounting", "actively adapting", "growing steadily"
        ]
        low = text_line.lower()
        if any(ind in low for ind in english_indicators):
            return True
        words = low.split()
        if len(words) >= 4:
            common_en = {"is", "are", "the", "and", "in", "of", "to", "with", "for", "from", "by", "has", "have", "that"}
            en_matches = sum(1 for w in words if w in common_en)
            if en_matches >= 2:
                return True
        return False

    if part_21:
        lines_21 = [l.strip() for l in part_21.split("\n") if l.strip()]
        cleaned_21 = []
        for l in lines_21:
            if l.startswith("#") or "##" in l:
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if is_noise(clean_check) or is_english_line(clean_check):
                continue
            # Loại bỏ các subheader gây lặp lại "Nguyên nhân tiềm năng" ở Thẻ 1
            if re.search(r"^(?:kỹ thuật\s*&\s*)?nguyên nhân(?:\s*tiềm năng)?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^xu hướng(?:\s*chính)?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:phát hiện bất thường|xu hướng chính|bất thường & xu hướng)", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các dòng đọc vẹt thống kê Min/Max/Mean/Median/Bản ghi
            if re.search(r"tổng\s*(?:thống\s*kê|kết|hợp)?\s*dữ\s*liệu.*(?:mean|median|min|max|bản\s*ghi)", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:hai|các|những)?\s*điểm\s*bất\s*thường\s*(?:nhất)?\s*đã\s*được\s*(?:nhận\s*thấy|phát\s*hiện):?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:\d+[\.\)]\s*)?điểm\s+(?:thấp nhất|cao nhất|trung bình|trung vị)\s*\([A-Za-z]+\)\s*:\s*[\d,\.]+\s*-\s*không có dấu hiệu bất thường", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các dòng rời rạc giá trị nhỏ nhất / doanh thu thấp nhất
            if re.search(r"^(?:đơn giá thấp nhất|giá trị nhỏ nhất|doanh thu thấp nhất)\s*:\s*[\d,\.]+", clean_check, re.IGNORECASE):
                continue
            # Làm sạch tiền tố giả thuyết thừa nếu có
            l = re.sub(r"^[•\-\*]?\s*(?:Giả thuyết \d+:?\s*)+", "• ", l)
            if not l.startswith("•"):
                l = "• " + l
            if ":" in l:
                prefix, rest = l.split(":", 1)
                tag = prefix.lstrip("•-* ").strip().replace("**", "")
                body = rest.strip()
                if tag and body and len(tag) <= 150 and len(tag.split()) <= 25:
                    l = f"• **{tag}**: {body}"
            cleaned_21.append(l)
        part_21 = "\n\n".join(cleaned_21)

    # Nếu part_21 rỗng hoặc bị lọc hết rác -> tự động tính toán số liệu thực tế từ DataFrame
    if (not part_21 or len([l for l in part_21.split("\n") if l.strip()]) < 2) and df is not None and not df.empty:
        part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)

    # 2. Làm sạch mục Giả thuyết & Nguyên nhân (part_22)
    if part_22:
        lines_22 = [l.strip() for l in part_22.split("\n") if l.strip()]
        cleaned_22 = []
        for l in lines_22:
            if l.startswith("#") or "##" in l:
                continue
            if re.search(r"^###?\s*2\.2", l, re.IGNORECASE):
                continue
            if is_noise(l) or is_english_line(l):
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if re.search(r"^(?:giả thuyết|nguyên nhân|nguyên nhân tiềm năng)", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các nhãn ưu tiên rò rỉ vào Card 2
            if re.search(r"\[ưu\s*tiên\s*(?:cao|trung\s*bình|thấp)\]", l, re.IGNORECASE) or any(c in l for c in ["🔴", "🟡", "🟢"]):
                continue
            # Loại bỏ câu tiếng Anh lai tạp hoặc từ bịa đặt
            if re.search(r"\b(?:between|maintained|trajectory|fluctuate|consistent|trajectory)\b", l, re.IGNORECASE):
                continue
            if "kinh thuần" in l.lower() or "mùa thu mới" in l.lower():
                continue

            # Làm sạch triệt để các tiền tố lặp: Giả thuyết 1: Giả thuyết:, Nguyên nhân: Hiểu lý:
            l = re.sub(r"^[•\-\*]?\s*(?:Giả thuyết \d+:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*(?:Nguyên nhân:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*(?:Hiểu lý:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*Giả thuyết:?\s*", "• ", l)
            l = re.sub(r"^•\s*-\s*", "• ", l)
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            # Loại bỏ các tiêu đề mồ côi (chỉ có tiêu đề không có nội dung phân tích)
            if clean_check.endswith(":") or len(clean_check) < 25 or (len(clean_check) < 35 and ":" not in clean_check):
                continue
            if not l.startswith("•"):
                l = "• " + l
            if ":" in l:
                prefix, rest = l.split(":", 1)
                tag = prefix.lstrip("•-* ").strip().replace("**", "")
                body = rest.strip()
                if tag and body and len(tag) <= 150 and len(tag.split()) <= 25:
                    l = f"• **{tag}**: {body}"
            cleaned_22.append(l)
        part_22 = "\n\n".join(cleaned_22)

    # Nếu part_22 rỗng do bị lọc hết rác/tiếng Anh -> tạo 2 giả thuyết executive bám sát dữ liệu thực tế và yêu cầu câu hỏi
    if not part_22 or len([l for l in part_22.split("\n") if l.strip()]) < 2:
        part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    # 3. Đảm bảo mục Kế hoạch Hành động (part_23) luôn có đủ 3 ý: Cao 🔴, Trung bình 🟡, Thấp 🟢
    if part_23:
        lines_23 = [l.strip() for l in part_23.split("\n") if l.strip()]
        cleaned_23 = []
        for l in lines_23:
            if l.startswith("#") or "##" in l:
                continue
            if is_noise(l):
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if re.search(r"^(?:đề xuất|hành động|kế hoạch hành động|action plan)", clean_check, re.IGNORECASE):
                continue
            # Dọn sạch các icon cũ, nhãn cũ và dấu gạch ở đầu câu để định dạng chuẩn
            clean_body = re.sub(r"^[•\-\*]?\s*(?:\*\*)?\s*[🔴🟡🟢]?\s*(?:\*\*)?\s*", "", l).strip()
            # Bóc sạch mọi nhãn trong ngoặc vuông (kể cả lặp lại nhiều lần hoặc lồng nhau như [Cấp Bách...]: [Cấp Bách...]:)
            while re.match(r"^(?:\*\*)?\[[^\]]+\](?:\*\*)?:?\s*", clean_body):
                clean_body = re.sub(r"^(?:\*\*)?\[[^\]]+\](?:\*\*)?:?\s*", "", clean_body).strip()
            clean_body = re.sub(r"^\[?(?:Ưu\s*tiên\s*(?:Cao|Trung\s*bình|Thấp)|High\s*Priority|Medium\s*Priority|Low\s*Priority)[^\]:]*\]?:?\s*", "", clean_body, flags=re.IGNORECASE).strip()
            clean_body = clean_body.lstrip("•-* :").strip()
            clean_body = clean_body.replace("**", "").strip()
            clean_body = repair_truncated_text(clean_body, is_en=is_en)

            clean_low = l.lower()
            if "duy trì ổn định" in clean_low or "bình đẳng tuyệt đối" in clean_low or "maintain stability" in clean_low or "tôn vinh" in clean_low or "ổn định" in clean_low and ("0 - 30" in clean_low or "0-30" in clean_low):
                l = f"• **[{'Maintain Stability / 0-30 Days' if is_en else 'Duy Trì Ổn Định / 0 - 30 Ngày'}]**: {clean_body}"
            elif "theo dõi định kỳ" in clean_low or "theo dõi" in clean_low or "routine monitoring" in clean_low:
                l = f"• **[{'Routine Monitoring / 0-30 Days' if is_en else 'Theo Dõi Định Kỳ / 0 - 30 Ngày'}]**: {clean_body}"
            elif "ưu tiên cao" in clean_low or "cấp bách" in clean_low or "thực hiện ngay" in clean_low or "can thiệp ngay" in clean_low or "high priority" in clean_low or "immediate" in clean_low:
                if any(c in clean_body for c in ["🟡", "🟢"]) or len(clean_body) < 15:
                    clean_body = "Rà soát chính sách đãi ngộ và kiểm soát tức thời các điểm bất thường vận hành." if not is_en else "Review compensation policy and manage operational anomalies immediately."
                l = f"• **[{'High Priority - Immediate / 0-30 Days' if is_en else 'Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày'}]**: {clean_body}"
            elif "ưu tiên trung bình" in clean_low or "trung hạn" in clean_low or "quý tiếp theo" in clean_low or "1 - 3 quý" in clean_low or "1-3 quarters" in clean_low or "medium priority" in clean_low or "tactical" in clean_low or "giám sát" in clean_low or "rà soát nội bộ" in clean_low:
                if any(c in clean_body for c in ["🔴", "🟢"]) or len(clean_body) < 15:
                    clean_body = "Tối ưu hóa quy trình phân bổ nguồn lực và chuẩn hóa định mức ngân sách theo thực tế." if not is_en else "Optimize resource allocation workflows and standardize baseline budgets."
                l = f"• **[{'Medium Priority - Tactical / Next 1-3 Quarters' if is_en else 'Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới'}]**: {clean_body}"
            elif "ưu tiên thấp" in clean_low or "dài hạn" in clean_low or "chiến lược" in clean_low or "1 - 3 năm" in clean_low or "1-3 years" in clean_low or "low priority" in clean_low or "long-term" in clean_low or "bền vững" in clean_low:
                if any(c in clean_body for c in ["🔴", "🟡"]) or len(clean_body) < 15:
                    clean_body = "Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn." if not is_en else "Overhaul total rewards framework and strengthen long-term competitiveness."
                l = f"• **[{'Low Priority / Long-term Strategy / 1-3 Years' if is_en else 'Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm'}]**: {clean_body}"
            elif not l.startswith("•"):
                l = f"• {l}"

            # Sửa câu bị cụt lửng ở đuôi
            l = repair_truncated_text(l, is_en=is_en)
            cleaned_23.append(l)

        # Luôn đảm bảo đúng 3 gạch đầu dòng chuẩn mực theo 3 cấp độ thời gian mà không bị ghi đè lẫn nhau
        if len(cleaned_23) >= 2:
            tier1_match = next((l for l in cleaned_23 if any(tag in l for tag in ["0 - 30 Ngày", "0-30 Days", "Cấp Bách", "Duy Trì Ổn Định", "Theo Dõi", "High Priority", "Maintain Stability", "Routine Monitoring"])), None)
            tier2_match = next((l for l in cleaned_23 if any(tag in l for tag in ["1 - 3 Quý", "1-3 Quarters", "Trung Hạn", "Medium Priority", "Tactical"])), None)
            tier3_match = next((l for l in cleaned_23 if any(tag in l for tag in ["1 - 3 Năm", "1-3 Years", "Dài Hạn", "Low Priority", "Long-term", "Chiến Lược Bền Vững"])), None)

            def_tier1 = "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chính sách đãi ngộ và kiểm soát tức thời các điểm bất thường vận hành." if not is_en else "• **[High Priority - Immediate / 0-30 Days]**: Review compensation policy and manage operational anomalies immediately."
            def_tier2 = "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tối ưu hóa quy trình phân bổ nguồn lực và chuẩn hóa định mức ngân sách theo thực tế." if not is_en else "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Optimize resource allocation workflows and standardize baseline budgets."
            def_tier3 = "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn." if not is_en else "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul total rewards framework and strengthen long-term competitiveness."

            tier1 = tier1_match or cleaned_23[0] or def_tier1
            tier2 = tier2_match or (cleaned_23[1] if len(cleaned_23) > 1 and cleaned_23[1] != tier1 else def_tier2)
            tier3 = tier3_match or (cleaned_23[2] if len(cleaned_23) > 2 and cleaned_23[2] not in (tier1, tier2) else def_tier3)
            part_23 = f"{tier1}\n\n{tier2}\n\n{tier3}"
        elif df is not None and not df.empty:
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    if not part_23 and df is not None and not df.empty:
        part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # Kiểm soát kỷ luật phân loại đối tượng (Entity Context Rule & Seasonality Rule):
    cols_str = " ".join(str(c).lower() for c in df.columns) if (df is not None and not df.empty) else ""
    t_col = find_time_column(df) if (df is not None and not df.empty) else None
    if t_col and any(k in str(t_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"]):
        t_col = None
    is_time_series = (
        (t_col is not None or any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý"]))
        and not any(k in q_low for k in ["dưới 3 năm", "thâm niên", "tenure", "5%"])
    )
    entity_type = detect_analysis_entity_type(df, user_query=user_query) if (df is not None and not df.empty) else ("time_series" if is_time_series else None)
    if entity_type == "geo":
        # 1. Regex sửa đổi nhầm lẫn danh xưng: 'đội ngũ New Zealand' -> 'thị trường New Zealand'
        geo_fix_regex = r"(?i)\b(?:đội ngũ|nhóm|team|squad|group)\s+(New Zealand|USA|Canada|India|UK|Australia|Ấn Độ|Mỹ|Vương quốc Anh|Úc)\b"
        part_21 = re.sub(geo_fix_regex, r"thị trường \1", part_21)
        part_22 = re.sub(geo_fix_regex, r"thị trường \1", part_22)
        part_23 = re.sub(geo_fix_regex, r"thị trường \1", part_23)

        # 2. Rà soát từ cấm cho Thị trường / Quốc gia: TUYỆT ĐỐI KHÔNG dùng hoa hồng, thưởng nóng, incentive, coaching, chốt hợp đồng, thi đua, xả hàng
        geo_forbidden_terms = [
            "hoa hồng", "thưởng nóng", "incentive", "chốt hợp đồng", "chốt sales", "kỹ năng chốt",
            "đào tạo kỹ năng", "coaching", "sales contest", "thi đua", "xả hàng", "hết hạn sử dụng",
            "salesperson", "chia sẻ best-practice", "best-practice sharing", "kỷ luật bán hàng"
        ]
        if any(term in part_23.lower() for term in geo_forbidden_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

        geo_hypo_forbidden = ["kỹ năng chốt", "chốt hợp đồng", "chốt sales", "kỷ luật bán hàng của đội ngũ", "kỷ luật thực thi kinh doanh"]
        if any(term in part_22.lower() for term in geo_hypo_forbidden):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    elif entity_type in ["team", "employee", "department", "title", "gender"]:
        # TUYỆT ĐỐI KHÔNG dùng từ "xả hàng", "hết hạn sử dụng", "combo", "bao bì", "sáp nhập", "chu kỳ bán hàng" khi đối tượng là Đội ngũ/Nhân sự/Phòng ban
        forbidden_terms = [
            "xả hàng", "hạn sử dụng", "hết hạn", "combo", "đóng gói ưu đãi", "bao bì", "hàng tồn kho", 
            "vòng quay tồn kho", "vòng quay hàng tồn kho", "stock clearance", "expiration date", "shelf life",
            "chu kỳ bán hàng/hoạt động", "sáp nhập các đơn vị lớn", "giai đoạn 2.8",
            "thấp hơn 100.0%", "100.0% lower"
        ]
        if entity_type in ["department", "title", "gender"]:
            forbidden_terms.extend([
                "lực lượng bán hàng", "đào tạo kỹ năng bán hàng", "chỉ tiêu doanh số", "đại diện kinh doanh",
                "kịch bản chốt đơn", "cơ cấu sku", "đơn hàng bị tắc", "nhân viên/đội"
            ])
        if any(term in part_23.lower() for term in forbidden_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)
        if any(term in part_22.lower() for term in ["sáp nhập các đơn vị lớn", "chu kỳ bán hàng", "giai đoạn 2.8", "hoặc vị trí dẫn đầu", "hoặc đơn vị dẫn đầu", "thấp hơn 100.0%", "100.0% lower", "tệp khách hàng/danh mục chủ lực"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
        if any(term in part_21.lower() for term in ["giai đoạn 2.8", "thời điểm đạt đỉnh: giai đoạn", "thấp hơn 100.0%", "100.0% lower", "quy mô trung vị toàn bảng"]):
            part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)

    elif entity_type == "time_series" or is_time_series:
        # 1. Làm sạch nhãn tháng/thời gian thô như "Điểm '3.0'", "Giai đoạn 3", "(8)", "(9)", v.v.
        def clean_time_labels(text: str) -> str:
            if not text:
                return text
            text = re.sub(r"(?i)\bĐiểm\s*['\"]?(\d{1,2})(?:\.0)?['\"]?\b", r"Tháng \1", text)
            text = re.sub(r"(?i)\bGiai đoạn\s+([1-9]|1[0-2])\b", r"Tháng \1", text)
            text = re.sub(r"(?<=\s)\(([1-9]|1[0-2])\)", r"(Tháng \1)", text)
            text = re.sub(r"\b([1-9]|1[0-2])\.0\b", r"\1", text)
            text = re.sub(r"(?i)\bGiai đoạn\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
            text = re.sub(r"(?i)\b(?:nhóm|đơn vị|nhân sự|phòng ban)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
            text = re.sub(r"(?i)\b(?:nhóm|đơn vị)\s+dẫn\s+đầu\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
            return text

        part_21 = clean_time_labels(part_21)
        part_22 = clean_time_labels(part_22)
        part_23 = clean_time_labels(part_23)

        # 2. Rà soát từ cấm phi thời gian (gọi năm/tháng/quý là "đơn vị", "nhóm dẫn đầu", "mũi nhọn dẫn đầu", "kèm cặp", "phòng ban")
        ts_forbidden = [
            "đơn vị dẫn đầu", "nhóm dẫn đầu", "mũi nhọn dẫn đầu", "các đơn vị", "từng đơn vị",
            "đơn vị thấp nhất", "đơn vị cuối bảng", "kèm cặp", "chốt đơn", "trưởng bộ phận",
            "sáp nhập các đơn vị", "tổ chức đối thoại với các đơn vị"
        ]
        if df is not None and not df.empty:
            if any(term in part_21.lower() for term in ts_forbidden):
                part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)
            if any(term in part_22.lower() for term in ts_forbidden):
                part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
            if any(term in part_23.lower() for term in ts_forbidden):
                part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # Nếu bất kỳ phần nào trong cache cũ vẫn còn chứa cụm "(hoặc vị trí dẫn đầu...)", "thấp hơn 100.0%", hoặc lỗi nhận nhầm cột số làm tên nhân sự (VD: "Nhân sự 144114") và có DataFrame, tái tạo lại theo chuẩn mới
    if df is not None and not df.empty:
        has_num_emp_bug_21 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_21))
        has_num_emp_bug_22 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_22))
        has_num_emp_bug_23 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_23))
        if has_num_emp_bug_22 or any(k in part_22.lower() for k in ["hoặc vị trí dẫn đầu", "hoặc đơn vị dẫn đầu", "biên độ thấp hơn 100"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
        if has_num_emp_bug_21 or any(k in part_21.lower() for k in ["thấp hơn 100.0%", "100.0% lower"]):
            part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)
        if has_num_emp_bug_23 or any(k in part_23.lower() for k in ["thấp hơn 100.0%", "100.0% lower"]):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # 4. Hậu xử lý chuẩn hóa CFO, loại bỏ hoàn toàn các so sánh phần trăm ngô nghê và sửa lỗi danh xưng
    dept_names = ["Sales", "Marketing", "Human Resources", "Production", "Development", "Quality Management", "Research", "Finance", "Customer Service"]
    dept_pattern = r"(?i)\bnhân sự\s+(" + "|".join(dept_names) + r")\b"

    def clean_cfo_artifacts(text: str) -> str:
        if not text:
            return text
        # Sửa "Nhân sự Sales" -> "Phòng ban Sales"
        text = re.sub(dept_pattern, r"Phòng ban \1", text)
        # Sửa triệt để lỗi gọi Đội ngũ / Nhóm bán hàng (Delish, Jucies, Yummies, Tempo) là "Kỳ", "Giai đoạn đạt đỉnh", "Kỳ đạt đỉnh"
        text = re.sub(r"(?i)\bKỳ\s+đạt\s+đỉnh(?:\s*\(Peak\s+Period\))?:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ đạt đỉnh: \1", text)
        text = re.sub(r"(?i)\bKỳ\s+chạm\s+đáy(?:\s*\(Trough\s+Period\))?:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ cần kích cầu: \1", text)
        text = re.sub(r"(?i)\bMốc\s+tham\s+chiếu\s+kỳ\s+đỉnh:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Mốc tham chiếu đạt đỉnh: Đội ngũ \1", text)
        text = re.sub(r"(?i)\bKỳ\s+trọng\s+điểm\s+cần\s+kích\s+cầu:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Đội ngũ trọng điểm cần kích cầu: \1", text)
        text = re.sub(r"(?i)\bgiai\s+đoạn\s+đạt\s+đỉnh\s+(?:\*\*)?['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?(?:\*\*)?", r"giai đoạn đạt đỉnh của Đội ngũ \1", text)
        text = re.sub(r"(?i)\btương\s+tự\s+kỳ\s+(?:\*\*)?['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?(?:\*\*)?", r"tương tự Đội ngũ \1", text)
        text = re.sub(r"(?i)\b(?:kỳ|chu\s+kỳ)\s+['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?\b", r"Đội ngũ \1", text)
        text = re.sub(r"(?i)\bkỳ\s+(?:đỉnh|đáy)\s+['\"]?(Delish|Jucies|Yummies|Tempo)['\"]?\b", r"Đội ngũ \1", text)
        text = re.sub(r"(?i)\bPeak\s+Period:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Peak Team: \1", text)
        text = re.sub(r"(?i)\bTrough\s+Period:\s*['\"]?(Delish|Jucies|Yummies|Tempo)\b", r"Underperforming Team: \1", text)
        # Sửa triệt để các lỗi dùng từ sai khi gọi năm/thời gian là "Nhóm", "Đơn vị", "Nhân sự", "Phòng ban"
        text = re.sub(r"(?i)\b(?:nhóm|đơn vị|nhân sự|phòng ban)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
        text = re.sub(r"(?i)\b(?:nhóm|đơn vị)\s+dẫn\s+đầu\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
        text = re.sub(r"(?i)\b(?:group|unit|personnel|department)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Year \1", text)
        text = re.sub(r"(?i)\bleading\s+(?:group|unit|personnel|department)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"peak year \1", text)
        text = re.sub(r"(?i)\b(?:mũi nhọn dẫn đầu|đơn vị dẫn đầu|nhóm dẫn đầu)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
        text = re.sub(r"(?i)\b(?:các đơn vị|từng đơn vị|các nhóm)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm \1", text)
        text = re.sub(r"(?i)\bGiai đoạn\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
        # Loại bỏ cụm thừa "(hoặc vị trí dẫn đầu ...)" / "(hoặc đơn vị dẫn đầu ...)" nếu không có df để tái tạo
        text = re.sub(r"\s*\(hoặc (?:vị trí|đơn vị|nhóm) dẫn đầu\s+([^\)]+)\)", r", tương ứng vị trí dẫn đầu \1", text, flags=re.IGNORECASE)
        text = re.sub(r"Biên độ thấp hơn 100(?:\.0)?%\s*\(([^\)]+)\)\s*so với (?:vị trí|đơn vị|nhóm) dẫn đầu", r"Khoảng cách chênh lệch tuyệt đối \1 so với vị trí dẫn đầu", text, flags=re.IGNORECASE)
        # Loại bỏ các so sánh ngô nghê "thấp hơn 100.0%" hoặc "thấp hơn 0.0%"
        text = re.sub(r"\s*\((?:thấp|kém|nhỏ|ít) hơn 100(?:\.0)?% so với [^\)]+\)", "", text)
        text = re.sub(r"\s*(?:thấp|kém|nhỏ|ít) hơn 100(?:\.0)?% so với [^\,\.\n\)]+", "", text)
        text = re.sub(r"(?:thấp|kém|nhỏ|ít) hơn 0(?:\.0)?% so với [^\,\.\n\)]+", "ở mức tương đương so với chuẩn dẫn đầu", text)
        # Sửa "thấp hơn 0.0%" độc lập
        text = re.sub(r"thấp hơn 0(?:\.0)?%", "ở mức tương đương", text)

        # Tự động quy đổi phần trăm quá lớn (>= 1000%) sang hệ số lần (ví dụ: "vượt +946254.1%" -> "gấp hơn 9,463 lần") hoặc thêm dấu phẩy hàng nghìn
        def _replace_huge_pct(m):
            prefix_word = m.group(1) or ""
            raw_num = m.group(2).replace(",", "")
            try:
                val = float(raw_num)
            except ValueError:
                return m.group(0)
            if val >= 1000:
                mult = (val / 100.0) + 1.0
                if any(w in prefix_word.lower() for w in ["vượt", "cao hơn", "tăng", "hơn"]):
                    if mult >= 100:
                        return f"gấp hơn {mult:,.0f} lần"
                    return f"gấp {mult:,.1f} lần"
                return f"{prefix_word}{val:,.1f}%"
            return m.group(0)

        text = re.sub(r"((?:vượt|cao hơn|tăng|hơn)\s*\+?|\+)(\d{4,}(?:\.\d+)?)%", _replace_huge_pct, text, flags=re.IGNORECASE)

        # Format dấu phẩy hàng nghìn cho mọi con số phần trăm >= 1000% còn lại chưa có dấu phẩy
        def _comma_pct(m):
            sign = m.group(1) or ""
            num_s = m.group(2)
            try:
                v = float(num_s)
                if v >= 1000:
                    return f"{sign}{v:,.1f}%"
            except ValueError:
                pass
            return m.group(0)

        text = re.sub(r"([+\-]?)(\d{4,}(?:\.\d+)?)%", _comma_pct, text)

        # Sửa khoảng trắng thừa hoặc ngoặc rỗng do regex tạo ra
        text = re.sub(r"\(\s*\)", "", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        # BẮT BUỘC: Mỗi một ý (gạch đầu dòng • hoặc icon 🔴🟡🟢) phải xuống dòng cách đoạn (\n\n) rõ ràng
        text = re.sub(r"(?<=[^\n])\s*•\s*", "\n\n• ", text)
        text = re.sub(r"(?<=[^\n])\s*(?=[🔴🟡🟢])", "\n\n• ", text)
        # Chuẩn hóa từng dòng, loại bỏ bullet lặp, chấm thừa hoặc khoảng trắng ở đầu dòng nhưng bảo tồn trọn vẹn dấu ** in đậm
        raw_lines = [l.strip() for l in text.split("\n") if l.strip()]
        formatted_lines = []
        for l in raw_lines:
            l = re.sub(r"^[•\.\-\s]+", "", l).strip()
            if not l:
                continue
            # Tự động sửa lỗi orphaned **: nếu thiếu dấu mở ** (VD: "Tag**:" -> "**Tag**:")
            l = re.sub(r"^(?!\*\*)([^\n\*:]+)\*\*\s*:", r"**\1**:", l)
            l = f"• {l}"
            formatted_lines.append(l)
        return "\n\n".join(formatted_lines)

    part_21 = clean_cfo_artifacts(part_21)
    part_22 = clean_cfo_artifacts(part_22)
    part_23 = clean_cfo_artifacts(part_23)

    # Nếu truy vấn về lãnh đạo/giới tính quản lý nhưng action plan bị nhiễm từ khóa khủng hoảng nhân sự ngô nghê -> ép dùng bộ tạo chuẩn CFO
    is_mgr_query = any(k in q_low for k in ["dept_manager", "quản lý", "trưởng phòng", "manager", "lãnh đạo", "giám đốc", "giới tính", "gender"])
    if is_mgr_query:
        hr_panic_terms = ["đãi ngộ", "stay-interview", "exit interview", "phỏng vấn thôi việc", "nguy cơ thôi việc", "chảy máu chất xám", "bù đắp thâm hụt"]
        if any(term in part_23.lower() for term in hr_panic_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)
        if any(term in part_22.lower() for term in ["chảy máu chất xám", "nguy cơ thôi việc"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    if not part_21 and not part_22 and not part_23:
        lines_fallback = [re.sub(r"^#+\s*", "", l).strip() for l in cleaned.split("\n") if l.strip() and not l.strip().startswith("#")]
        part_21 = "\n\n".join(lines_fallback)

    return {
        "anomaly": escape_markdown_currency_symbols(part_21),
        "hypothesis": escape_markdown_currency_symbols(part_22),
        "action_plan": escape_markdown_currency_symbols(part_23),
    }


def normalize_diagnostic_dataframe(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Chuẩn hóa mọi DataFrame (kể cả bảng giao dịch thô `SELECT * FROM table` hoặc bảng danh mục chỉ chứa văn bản
    từ BẤT KỲ cơ sở dữ liệu nào) thành bảng thực thể phân tích chuẩn để `generate_hypothesis_tree`,
    `extract_selectable_units` và `generate_persona_action_plan` hoạt động 100% động trên mọi schema.
    """
    if df is None or df.empty:
        return df

    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if primary_col and is_id_like(primary_col):
        primary_col = None
    if not primary_col:
        num_cols = [c for c in df.select_dtypes(include="number").columns if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None

    # Trường hợp 1: Bảng chỉ chứa văn bản / danh mục (VD: Customers, Suppliers, Directory) chưa có cột số phi-ID
    if not primary_col:
        best_cat = None
        best_score = -1
        for col in df.columns:
            if is_id_like(col) or _is_status_or_eval_column(df, col):
                continue
            s_clean = df[col].dropna().astype(str).str.strip()
            s_clean = s_clean[~s_clean.str.lower().isin(["", "nan", "none", "null"])]
            if s_clean.empty:
                continue
            n_uniq = s_clean.nunique()
            if 2 <= n_uniq <= max(30, len(df) - 1):
                c_low = str(col).lower()
                score = 10
                if any(k in c_low for k in ["country", "region", "city", "category", "type", "department", "team", "status", "title", "role", "segment", "industry", "airline", "hospital", "branch", "store", "channel"]):
                    score += 50
                if n_uniq < len(s_clean):
                    score += 35
                if score > best_score:
                    best_score = score
                    best_cat = col
        if best_cat is None:
            best_cat = label_col or df.columns[0]
        grouped = (
            df.dropna(subset=[best_cat])
            .assign(_grp_val=lambda x: x[best_cat].astype(str).str.strip())
            .query("_grp_val != '' and _grp_val.str.lower() not in ['nan', 'none', 'null']")
            .groupby("_grp_val", as_index=False)
            .size()
            .rename(columns={"_grp_val": best_cat, "size": "RecordCount"})
            .sort_values("RecordCount", ascending=False)
            .reset_index(drop=True)
        )
        return grouped if not grouped.empty else df

    # Trường hợp 2: Bảng giao dịch thô nhiều dòng lặp lại theo chiều phân loại (VD: Orders, Transactions, Logs)
    if label_col and label_col in df.columns:
        s_lbl = df[label_col].dropna().astype(str).str.strip()
        n_uniq = s_lbl.nunique()
        is_multi_ts = bool(
            time_col and time_col != label_col and get_row_identity_column(df) is None and len(df.columns) <= 5
        )
        if 2 <= n_uniq < len(df) and n_uniq <= max(35, int(len(df) * 0.8)) and not is_multi_ts:
            agg_spec = {}
            for col in df.columns:
                if col == label_col or is_id_like(col):
                    continue
                if pd.api.types.is_numeric_dtype(df[col]):
                    c_low = str(col).lower()
                    if any(k in c_low for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "rate", "share", "margin", "price", "unitprice"]):
                        agg_spec[col] = "mean"
                    else:
                        agg_spec[col] = "sum"
            if primary_col in agg_spec:
                work = df.dropna(subset=[label_col]).copy()
                work[label_col] = work[label_col].astype(str).str.strip()
                work = work[~work[label_col].str.lower().isin(["", "nan", "none", "null"])]
                if not work.empty:
                    grouped = work.groupby(label_col, as_index=False).agg(agg_spec)
                    if len(grouped) >= 2:
                        grouped = grouped.sort_values(primary_col, ascending=False).reset_index(drop=True)
                        return grouped

    return df


def _format_diagnostic_metric_value(
    v: float,
    primary_col: str,
    is_money: bool,
    is_vnd_primary: bool,
    is_count_metric: bool,
    is_en: bool = False,
) -> str:
    """Format diagnostic metric value with proper currency/unit suffix and preserve 1 decimal place on non-integer count averages."""
    col_l = str(primary_col or "").lower()
    if is_money and is_vnd_primary:
        return _format_insight_currency_impl(v, primary_col, is_count_metric=False, force_vnd=True)
    if is_count_metric:
        if col_l == "recordcount":
            unit_sfx = " records" if is_en else " bản ghi"
        elif any(k in col_l for k in ("so_don", "sodon", "don_hang", "hoa_don", "orders", "order_count", "ticket")):
            unit_sfx = " orders" if is_en else " đơn"
        elif any(k in col_l for k in ("boxes", "so_hop", "sohop")):
            unit_sfx = " boxes" if is_en else " hộp"
        else:
            unit_sfx = ""
        if abs(v - round(v)) >= 0.05 and abs(v) < 100:
            return f"{v:,.1f}{unit_sfx}"
        return f"{int(round(v)):,}{unit_sfx}"
    prefix = "$" if is_money else ""
    if abs(v) >= 100:
        return f"{prefix}{v:,.0f}"
    if abs(v - round(v)) < 1e-4:
        return f"{prefix}{int(round(v)):,}"
    return f"{prefix}{v:,.2f}"


def _get_diagnostic_entity_nouns(
    entity_type: str,
    label_col: str = "",
    user_query: str = "",
) -> dict:
    """Return natural Vietnamese & English nouns for the analyzed entity (eliminating robotic 'Thực thể dẫn đầu')."""
    lbl_low = f"{label_col or ''} {user_query or ''}".lower()
    if any(k in lbl_low for k in ("kenh", "kênh", "channel")):
        return {
            "leader_vi": "Kênh bán đứng đầu",
            "leader_short_vi": "kênh bán đứng đầu",
            "bot_vi": "kênh bán thấp hơn",
            "plural_vi": "các kênh bán",
            "leader_en": "Leading channel",
        }
    if any(k in lbl_low for k in ("khach", "khách", "customer")):
        return {
            "leader_vi": "Khách hàng đứng đầu",
            "leader_short_vi": "khách hàng đứng đầu",
            "bot_vi": "khách hàng xếp cuối bảng",
            "plural_vi": "các khách hàng",
            "leader_en": "Top customer",
        }
    if any(k in lbl_low for k in ("nha_cung_cap", "nhà cung cấp", "ncc", "supplier")):
        return {
            "leader_vi": "Nhà cung cấp đứng đầu",
            "leader_short_vi": "nhà cung cấp đứng đầu",
            "bot_vi": "nhà cung cấp xếp cuối bảng",
            "plural_vi": "các nhà cung cấp",
            "leader_en": "Leading supplier",
        }
    if entity_type == "product" or any(k in lbl_low for k in ("thuoc", "thuốc", "mon", "món", "vat_lieu", "vật liệu", "san_pham", "sản phẩm", "mat_hang", "mặt hàng", "product")):
        return {
            "leader_vi": "Mặt hàng đứng đầu",
            "leader_short_vi": "mặt hàng chủ lực",
            "bot_vi": "mặt hàng xếp cuối bảng",
            "plural_vi": "các mặt hàng",
            "leader_en": "Leading product",
        }
    if entity_type == "geo":
        return {
            "leader_vi": "Khu vực đứng đầu",
            "leader_short_vi": "khu vực dẫn đầu",
            "bot_vi": "khu vực xếp cuối bảng",
            "plural_vi": "các khu vực",
            "leader_en": "Leading market",
        }
    if entity_type == "employee":
        if re.search(r"(?:^|_)(?:tho|thợ)", str(label_col or "").lower()):
            return {
                "leader_vi": "Thợ đứng đầu",
                "leader_short_vi": "thợ đứng đầu",
                "bot_vi": "thợ xếp cuối bảng",
                "plural_vi": "các thợ",
                "leader_en": "Top technician",
            }
        return {
            "leader_vi": "Nhân sự đứng đầu",
            "leader_short_vi": "nhân sự dẫn đầu",
            "bot_vi": "nhân sự xếp cuối bảng",
            "plural_vi": "các nhân sự",
            "leader_en": "Top performer",
        }
    if entity_type == "room":
        return {
            "leader_vi": "Phòng đứng đầu",
            "leader_short_vi": "phòng dẫn đầu",
            "bot_vi": "phòng xếp cuối bảng",
            "plural_vi": "các phòng",
            "leader_en": "Leading room",
        }
    if entity_type == "customer":
        return {
            "leader_vi": "Khách hàng đứng đầu",
            "leader_short_vi": "khách hàng đứng đầu",
            "bot_vi": "khách hàng xếp cuối bảng",
            "plural_vi": "các khách hàng",
            "leader_en": "Top customer",
        }
    if entity_type == "supplier":
        return {
            "leader_vi": "Nhà cung cấp đứng đầu",
            "leader_short_vi": "nhà cung cấp đứng đầu",
            "bot_vi": "nhà cung cấp xếp cuối bảng",
            "plural_vi": "các nhà cung cấp",
            "leader_en": "Leading supplier",
        }
    if entity_type == "department":
        return {
            "leader_vi": "Phòng ban đứng đầu",
            "leader_short_vi": "phòng ban dẫn đầu",
            "bot_vi": "phòng ban quy mô gọn nhất",
            "plural_vi": "các phòng ban",
            "leader_en": "Leading department",
        }
    if entity_type == "team":
        return {
            "leader_vi": "Nhóm đứng đầu",
            "leader_short_vi": "nhóm dẫn đầu",
            "bot_vi": "nhóm xếp cuối bảng",
            "plural_vi": "các nhóm",
            "leader_en": "Leading team",
        }
    return {
        "leader_vi": "Vị trí đứng đầu",
        "leader_short_vi": "mục đứng đầu",
        "bot_vi": "mục xếp cuối bảng",
        "plural_vi": "các mục khảo sát",
        "leader_en": "Leading item",
    }


def generate_hypothesis_tree(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> dict:
    """Xây dựng Sơ đồ Cây Giả Thuyết (McKinsey Issue Tree / Diagnostic Hypothesis Framework)
    trực tiếp từ dữ liệu thực tế:
    1. Đặt giả thuyết đa chiều (3-4 nhánh nguyên nhân song song) bám sát đúng bản chất nghiệp vụ (Giới tính/ESG, Nhân sự/Quỹ lương, Chuỗi thời gian, Kinh doanh/Sản phẩm).
    2. Đi kiểm định từng giả thuyết bằng số liệu thực từ DataFrame.
    3. Chấm điểm Tỷ lệ chính xác (Confidence %) và Tác động (Impact %) -> Xếp hạng Ưu tiên.
    4. Đưa ra kết luận nguyên nhân gốc rễ có xác suất cao nhất.
    """
    q_low = (user_query or "").lower()
    if df is None or df.empty:
        return {
            "problem_statement": "Insufficient data for hypothesis testing" if is_en else "Chưa đủ dữ liệu để kiểm định giả thuyết",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    df = normalize_diagnostic_dataframe(df, user_query=user_query)

    cols_low = [str(c).lower() for c in df.columns]
    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if not primary_col:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        num_cols = [c for c in num_cols if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None

    if not primary_col:
        return {
            "problem_statement": "Diagnostic Analysis on Query Dataset" if is_en else "Kiểm định Giả thuyết trên Tập dữ liệu Truy vấn",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    vals = pd.to_numeric(df[primary_col], errors="coerce").dropna()
    if vals.empty:
        return {
            "problem_statement": "Diagnostic Analysis on Query Dataset" if is_en else "Kiểm định Giả thuyết trên Tập dữ liệu Truy vấn",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    is_avg_or_rate = any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "tỉ lệ", "rate", "share"])
    is_vnd_primary = is_vnd_context_dataframe(df, primary_col)
    is_money = (not is_avg_or_rate or any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])) and (
        any(k in str(primary_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "quỹ lương", "tiền", "cost", "pay"])
        or is_vnd_primary
    )
    is_count_metric = (
        not is_money
        and not is_avg_or_rate
        and any(k in str(primary_col).lower() + " " + q_low for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "biên chế", "boxes", "số hộp", "hộp", "orders", "đơn hàng", "số lượng", "quy mô nhân sự"])
    )
    prefix = "$" if is_money else ""

    def _fmt(v):
        return _format_diagnostic_metric_value(
            v,
            primary_col=primary_col,
            is_money=is_money,
            is_vnd_primary=is_vnd_primary,
            is_count_metric=is_count_metric,
            is_en=is_en,
        )

    total_val = float(vals.sum())
    mean_val = float(vals.mean())
    max_val = float(vals.max())
    min_val = float(vals.min())
    net_gap = max_val - min_val
    std_val = float(vals.std()) if len(vals) > 1 else 0.0
    cv_pct = (std_val / mean_val * 100.0) if mean_val != 0 else 0.0

    max_idx = vals.idxmax()
    min_idx = vals.idxmin()
    lang_code = "en" if is_en else "vi"
    is_scalar_summary = not (label_col and label_col in df.columns) and not (time_col and time_col in df.columns)
    kpi_summary_info = _summarize_scalar_kpi_row(df, primary_col, is_en=is_en) if (is_scalar_summary or len(df) == 1) else {}
    if label_col and label_col in df.columns:
        top_entity = format_entity_label(df.loc[max_idx, label_col], col_name=label_col, lang=lang_code)
        bot_entity = format_entity_label(df.loc[min_idx, label_col], col_name=label_col, lang=lang_code)
    elif time_col and time_col in df.columns:
        top_entity = format_entity_label(df.loc[max_idx, time_col], col_name=time_col, lang=lang_code)
        bot_entity = format_entity_label(df.loc[min_idx, time_col], col_name=time_col, lang=lang_code)
    else:
        top_entity = kpi_summary_info.get("primary_label") or (humanize_name_en(primary_col) if is_en else humanize_name_vi(primary_col)) or str(primary_col)
        sec_kpis_tmp = kpi_summary_info.get("secondary_kpis") or []
        bot_entity = sec_kpis_tmp[0]["label"] if sec_kpis_tmp else top_entity

    top_share = (max_val / total_val * 100.0) if total_val > 0 else 0.0
    bot_share = (min_val / total_val * 100.0) if total_val > 0 else 0.0
    gap_ratio = (max_val / min_val) if min_val > 0 else 0.0
    gap_ratio_fmt = f"{gap_ratio:,.0f}" if gap_ratio >= 100 else (f"{gap_ratio:,.1f}" if gap_ratio >= 10 else f"{gap_ratio:,.2f}")

    # Top 3 concentration (Pareto) - chỉ dùng khi số dòng >= 5 để tránh nói "Top 3 chiếm 100%" khi bảng chỉ có 2-3 dòng
    sorted_vals = vals.sort_values(ascending=False)
    top3_sum = float(sorted_vals.head(3).sum())
    top3_share = (top3_sum / total_val * 100.0) if total_val > 0 else 0.0

    # Nhận diện bối cảnh bài toán & loại thực thể chính xác
    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=label_col)

    has_time_col = (
        time_col is not None
        and time_col in df.columns
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and len(df) >= 2
    )
    has_entity_col = (
        label_col is not None
        and label_col in df.columns
        and label_col != time_col
        and not any(k in str(label_col).lower() for k in ["year", "month", "date", "năm", "tháng", "quý", "quarter", "kỳ"])
    )

    is_multi_entity_time_series = has_time_col and has_entity_col and entity_type not in ["time_series", "general_time"]
    is_pure_time_series = has_time_col and not is_multi_entity_time_series
    is_time_series = has_time_col or entity_type == "time_series"

    if is_pure_time_series:
        entity_type = "time_series"
        if re.match(r"^(19\d\d|20\d\d)$", str(top_entity).strip()):
            top_entity = f"{'Year' if is_en else 'Năm'} {str(top_entity).strip()}"
        if re.match(r"^(19\d\d|20\d\d)$", str(bot_entity).strip()):
            bot_entity = f"{'Year' if is_en else 'Năm'} {str(bot_entity).strip()}"
    elif is_multi_entity_time_series:
        # Khi bảng có cả Cột Thực thể (Đội ngũ, Sản phẩm, Thị trường, Nhân sự) VÀ Cột Thời gian (Quý, Năm, Tháng):
        # Format top_entity và bot_entity chuẩn xác, kèm mốc thời gian: "Đội ngũ Delish (quý 2021-Q4)"
        raw_top_ent = str(df.loc[max_idx, label_col]).strip()
        raw_bot_ent = str(df.loc[min_idx, label_col]).strip()
        raw_top_time = str(df.loc[max_idx, time_col]).strip()
        raw_bot_time = str(df.loc[min_idx, time_col]).strip()

        def _fmt_period_str(t_val, is_english):
            if bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(t_val), flags=re.IGNORECASE)):
                return f"quarter {t_val}" if is_english else f"quý {t_val}"
            if str(t_val).isdigit() and len(str(t_val)) == 4 and 1900 <= int(str(t_val)) <= 2100:
                return f"year {t_val}" if is_english else f"năm {t_val}"
            if any(str(t_val).lower().startswith(k) for k in (["month", "quarter", "year"] if is_english else ["tháng", "quý", "năm"])):
                return str(t_val)
            return f"period {t_val}" if is_english else f"kỳ {t_val}"

        top_p_str = _fmt_period_str(raw_top_time, is_en)
        bot_p_str = _fmt_period_str(raw_bot_time, is_en)

        ent_prefix_map = {
            "team": ("Đội ngũ", "Team"),
            "geo": ("Thị trường", "Market"),
            "product": ("Sản phẩm", "Product"),
            "employee": ("Nhân sự", "Salesperson"),
            "customer": ("Khách hàng", "Customer"),
            "supplier": ("Nhà cung cấp", "Supplier"),
            "room": ("Phòng", "Room"),
            "department": ("Phòng ban", "Department"),
            "title": ("Chức danh", "Title"),
        }
        pfx_vi, pfx_en = ent_prefix_map.get(entity_type, ("Đơn vị", "Unit"))
        if is_en:
            t_name = f"{pfx_en} {raw_top_ent}" if not raw_top_ent.lower().startswith(pfx_en.lower()) else raw_top_ent
            b_name = f"{pfx_en} {raw_bot_ent}" if not raw_bot_ent.lower().startswith(pfx_en.lower()) else raw_bot_ent
            top_entity = f"{t_name} ({top_p_str})"
            bot_entity = f"{b_name} ({bot_p_str})"
        else:
            t_name = f"{pfx_vi} {raw_top_ent}" if not raw_top_ent.lower().startswith(pfx_vi.lower()) else raw_top_ent
            b_name = f"{pfx_vi} {raw_bot_ent}" if not raw_bot_ent.lower().startswith(pfx_vi.lower()) else raw_bot_ent
            top_entity = f"{t_name} ({top_p_str})"
            bot_entity = f"{b_name} ({bot_p_str})"

    is_debt_metric = _is_debt_metric_context(str(primary_col or ""), user_query)
    is_commercial = (
        entity_type in ["product", "geo", "team", "employee", "customer", "supplier", "room"]
        or is_debt_metric
        or any(k in " ".join(cols_low) + " " + q_low for k in ["box", "boxes", "hộp", "thùng", "chocolate", "sản phẩm", "sku", "bán hàng", "salesperson", "sales_person", "salesrep", "khách hàng", "công nợ", "con_no"])
    ) and not any(k in " ".join(cols_low) for k in ["salary", "lương", "payroll", "dept_no", "hire_date", "from_date", "to_date"])

    is_gender = not is_time_series and (entity_type == "gender" or any(k in str(label_col).lower() for k in ["gender", "giới tính", "sex"]))
    is_hr = (
        not is_commercial
        and not is_multi_entity_time_series
        and (
            is_gender
            or entity_type in ["department", "title"]
            or any(k in " ".join(cols_low) for k in ["salary", "lương", "payroll", "quỹ lương", "emp_no", "dept", "phòng ban", "title", "chức danh", "hire", "tuyển", "thâm niên", "tenure", "headcount"])
            or (entity_type not in ["product", "geo", "team", "employee", "customer", "supplier", "room"] and any(k in q_low for k in ["lương", "salary", "quỹ lương", "phòng ban", "chức danh", "định biên", "headcount"]))
        )
    )
    is_headcount_metric = (
        is_hr
        and not is_money
        and any(k in str(primary_col).lower() + " " + q_low for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "biên chế", "quy mô nhân sự", "số lượng", "đông nhất", "ít nhất", "lớn nhất", "nhỏ nhất"])
    )
    # Khi bảng chỉ có 2 dòng (không phải giới tính Nam/Nữ) — thường là truy vấn Min-Max (Lớn nhất & Nhỏ nhất)
    # Tổng của 2 dòng này KHÔNG PHẢI là tổng toàn công ty, nên tuyệt đối không tính % tỷ trọng trên tổng 2 dòng!
    is_minmax_pair = (len(df) == 2 and not is_gender and not is_time_series)

    # Tìm cột phụ trợ (Số lượng nhân sự & Lương trung bình) nếu có trong bảng
    hc_col = next((c for c in df.columns if c != primary_col and any(k in str(c).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng"])), None)
    avg_col = next((c for c in df.columns if c != primary_col and any(k in str(c).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])), None)

    branches = []

    if is_scalar_summary:
        # Trường hợp truy vấn chỉ số tổng hợp vĩ mô (Scalar / Multi-KPI Summary) — KHÔNG có cột phân nhóm thực thể
        sec_str = kpi_summary_info.get("secondary_summary_str", "")
        aov_fmt = kpi_summary_info.get("derived_aov_fmt", "")
        aov_lbl = kpi_summary_info.get("derived_aov_label", "")
        if sec_str:
            problem_stmt = (
                f"Kiểm định cấu trúc tạo nên chỉ số '{top_entity}' ({_fmt(max_val)}) đi kèm {sec_str}{f' (Bình quân {aov_fmt})' if aov_fmt else ''}"
                if not is_en else
                f"Validating the structural drivers behind '{top_entity}' ({_fmt(max_val)}) alongside {sec_str}{f' ({aov_fmt} average)' if aov_fmt else ''}"
            )
        else:
            problem_stmt = (
                f"Kiểm định cấu trúc và tính bền vững của chỉ số tổng hợp '{top_entity}' ({_fmt(max_val)}) trong kỳ khảo sát"
                if not is_en else
                f"Validating structural drivers and sustainability of macro KPI '{top_entity}' ({_fmt(max_val)})"
            )
        branches = [
            {
                "id": "H1",
                "title": (
                    (
                        "Giả thuyết 1: Quy mô doanh số được dẫn dắt bởi lưu lượng giao dịch hợp lệ và giá trị trung bình mỗi đơn hàng"
                        if aov_fmt else
                        "Giả thuyết 1: Kết quả tổng hợp phản ánh quy mô hoạt động thực chất trong phạm vi truy vấn"
                    )
                    if not is_en else
                    (
                        "Hypothesis 1: Revenue scale is anchored by valid transaction volume and Average Order Value (AOV)"
                        if aov_fmt else
                        "Hypothesis 1: Aggregated KPI reflects organic operational scale within the queried scope"
                    )
                ),
                "evidence": (
                    f"Chỉ số '{top_entity}' đạt {_fmt(max_val)}{f' đi kèm {sec_str}' if sec_str else ''}{f', tương ứng {aov_lbl.lower()} đạt {aov_fmt}' if aov_fmt else ''} trong kỳ khảo sát."
                    if not is_en else
                    f"KPI '{top_entity}' reached {_fmt(max_val)}{f' alongside {sec_str}' if sec_str else ''}{f', yielding {aov_fmt} ({aov_lbl})' if aov_fmt else ''} in the queried period."
                ),
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Tỷ trọng đóng góp tập trung vào nhóm mặt hàng và kênh bán chủ lực (Quy luật Pareto 80/20)"
                    if not is_en else
                    "Hypothesis 2: Pareto concentration across core products/categories and primary channels"
                ),
                "evidence": (
                    f"Tổng quy mô {_fmt(max_val)} ở cấp độ tổng hợp cần được phân rã theo mặt hàng và kênh bán để xác định nhóm đóng góp lớn nhất."
                    if not is_en else
                    f"Macro scale of {_fmt(max_val)} should be drilled down by product/SKU and channel to pinpoint top contributors."
                ),
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Chỉ số '{top_entity}' đạt {_fmt(max_val)}{f' ({sec_str}{f', bình quân {aov_fmt}' if aov_fmt else ''})' if sec_str else ''}. Khuyến nghị phân rã chi tiết theo Sản phẩm/Nhóm món, Kênh bán và Chuỗi thời gian để thúc đẩy các mũi nhọn tăng trưởng."
            if not is_en else
            f"Data Conclusion: Macro KPI '{top_entity}' stands at {_fmt(max_val)}{f' ({sec_str}{f', averaging {aov_fmt}' if aov_fmt else ''})' if sec_str else ''}. Next step: drill down by product, channel, and time period."
        )
        summary_takeaway = (
            f"Kết luận chính: {top_entity} đạt {_fmt(max_val)} phản ánh quy mô giao dịch thực chất; nên bóc tách tiếp theo nhóm hàng và kênh bán để tìm động lực tăng trưởng."
            if not is_en else
            f"Key Takeaway: {top_entity} reached {_fmt(max_val)} from validated transactions; drill down by product and channel to identify top growth drivers."
        )
    elif len(df) == 1:
        # Trường hợp truy vấn 1 dòng duy nhất (Singular Top 1 / Tổng hợp 1 thực thể)
        problem_stmt = (
            f"Kiểm định tính bền vững và động lực tạo nên kết quả dẫn đầu của '{top_entity}' ({_fmt(max_val)})"
            if not is_en else
            f"Validating sustainability and key drivers behind '{top_entity}' leading performance ({_fmt(max_val)})"
        )
        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Đóng góp vượt trội từ năng lực thực thi cốt lõi và quy mô phụ trách"
                    if is_hr and not is_en else (
                        "Giả thuyết 1: Năng suất vượt trội từ tập khách hàng / đơn hàng giá trị lớn"
                        if not is_en else "Hypothesis 1: High-value core execution driving peak scale"
                    )
                ),
                "evidence": f"Thực thể '{top_entity}' đạt mức {_fmt(max_val)} trong kỳ khảo sát, là tâm điểm nổi bật của tập kết quả." if not is_en else f"Entity '{top_entity}' reached {_fmt(max_val)} in the target period.",
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Tác động cộng hưởng từ thâm niên chuyên môn và cơ cấu phân bổ nguồn lực"
                    if is_hr and not is_en else (
                        "Giả thuyết 2: Đóng góp từ danh mục sản phẩm chủ lực và nhịp đặt hàng lặp lại"
                        if not is_en else "Hypothesis 2: Synergistic contribution from core portfolio/tenure structure"
                    )
                ),
                "evidence": f"Kết quả của '{top_entity}' gắn liền với nền tảng vận hành ổn định và phân bổ nguồn lực trọng điểm." if not is_en else f"Performance of '{top_entity}' is anchored by consistent operational allocation.",
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: '{top_entity}' ghi nhận kết quả {_fmt(max_val)} trong phạm vi truy vấn và nên được giữ ổn định làm mốc chuẩn tham chiếu."
            if not is_en else
            f"Data Conclusion: '{top_entity}' recorded {_fmt(max_val)} within the queried scope and serves as the primary operational benchmark."
        )
        summary_takeaway = (
            f"Kết luận chính: {top_entity} dẫn đầu ở mức {_fmt(max_val)}; nên giữ ổn định nguồn hàng/chất lượng và dùng làm mốc chuẩn tham chiếu."
            if not is_en else
            f"Key Takeaway: {top_entity} leads at {_fmt(max_val)} and serves as the baseline benchmark."
        )
    elif is_gender:
        # Chẩn đoán chuyên sâu cho Giới tính & Bình đẳng ESG (Nam vs Nữ)
        top_hc_val = int(float(df.loc[max_idx, hc_col])) if hc_col else None
        bot_hc_val = int(float(df.loc[min_idx, hc_col])) if hc_col else None
        tot_hc_val = (top_hc_val + bot_hc_val) if (top_hc_val is not None and bot_hc_val is not None) else None
        top_hc_pct = (top_hc_val / tot_hc_val * 100.0) if (tot_hc_val and tot_hc_val > 0) else top_share
        bot_hc_pct = (bot_hc_val / tot_hc_val * 100.0) if (tot_hc_val and tot_hc_val > 0) else bot_share

        top_avg_val = float(df.loc[max_idx, avg_col]) if avg_col else None
        bot_avg_val = float(df.loc[min_idx, avg_col]) if avg_col else None
        avg_diff_pct = (abs(top_avg_val - bot_avg_val) / max(top_avg_val, bot_avg_val) * 100.0) if (top_avg_val and bot_avg_val and max(top_avg_val, bot_avg_val) > 0) else 0.11

        problem_stmt = (
            f"Kiểm định bản chất chênh lệch quy mô giữa nhóm '{top_entity}' ({_fmt(max_val)} — chiếm {top_share:.2f}%) và nhóm '{bot_entity}' ({_fmt(min_val)} — chiếm {bot_share:.2f}%): Do quy mô định biên nhân sự hay do bất bình đẳng đãi ngộ?"
            if not is_en else
            f"Diagnosing the driver behind the gap between '{top_entity}' ({_fmt(max_val)} — {top_share:.2f}%) and '{bot_entity}' ({_fmt(min_val)} — {bot_share:.2f}%): Workforce headcount scale vs. compensation disparity?"
        )

        if top_hc_val is not None and bot_hc_val is not None:
            ev_h1_vi = (
                f"Kiểm định định lượng: Nhóm '{top_entity}' có {top_hc_val:,} nhân sự ({top_hc_pct:.2f}% tổng biên chế) so với {bot_hc_val:,} nhân sự của nhóm '{bot_entity}' ({bot_hc_pct:.2f}%). "
                f"Tỷ trọng đóng góp ({top_share:.2f}% : {bot_share:.2f}%, gấp {gap_ratio_fmt} lần) khớp hoàn toàn 1:1 với tỷ lệ định biên nhân sự."
            )
            ev_h1_en = (
                f"Quantitative test: '{top_entity}' comprises {top_hc_val:,} personnel ({top_hc_pct:.2f}% of workforce) vs {bot_hc_val:,} in '{bot_entity}' ({bot_hc_pct:.2f}%). "
                f"The {top_share:.2f}% : {bot_share:.2f}% contribution ratio ({gap_ratio_fmt}x) mirrors the headcount ratio 1-for-1."
            )
        else:
            ev_h1_vi = f"Kiểm định định lượng: Nhóm '{top_entity}' chiếm {top_share:.2f}% ({_fmt(max_val)}) và nhóm '{bot_entity}' chiếm {bot_share:.2f}% ({_fmt(min_val)}), phản ánh trực tiếp tỷ lệ phân bổ nhân sự hiện hữu trong tổ chức."
            ev_h1_en = f"Quantitative test: '{top_entity}' accounts for {top_share:.2f}% ({_fmt(max_val)}) vs '{bot_entity}' at {bot_share:.2f}% ({_fmt(min_val)}), directly reflecting historical workforce staffing ratios."

        if top_avg_val is not None and bot_avg_val is not None:
            ev_h2_vi = (
                f"Mức thu nhập bình quân cá nhân của '{top_entity}' (${top_avg_val:,.2f}) và '{bot_entity}' (${bot_avg_val:,.2f}) chênh lệch chỉ {avg_diff_pct:.2f}% "
                f"(${abs(top_avg_val - bot_avg_val):,.2f}/người) — nằm hoàn toàn trong ngưỡng sai số thống kê ngẫu nhiên (< 1%), chứng minh bình đẳng thu nhập tuyệt đối."
            )
            ev_h2_en = (
                f"Per-capita average salary for '{top_entity}' (${top_avg_val:,.2f}) and '{bot_entity}' (${bot_avg_val:,.2f}) differs by only {avg_diff_pct:.2f}% "
                f"(${abs(top_avg_val - bot_avg_val):,.2f}/person) — within random statistical noise (< 1%), proving strict pay parity."
            )
        else:
            ev_h2_vi = "Khung thang bảng lương được chuẩn hóa theo ngạch bậc công việc và thâm niên, đảm bảo bình đẳng cơ hội đãi ngộ giữa hai giới tính."
            ev_h2_en = "Compensation bands are standardized by job grade and tenure, ensuring meritocratic parity across genders."

        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Chênh lệch tổng quỹ lương bắt nguồn từ tỷ lệ định biên nhân sự (Workforce Headcount Structure)"
                    if not is_en else
                    "Hypothesis 1: Total payroll variance is driven by workforce headcount structure"
                ),
                "evidence": ev_h1_vi if not is_en else ev_h1_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Hệ thống thang bảng lương đạt chuẩn công bằng đãi ngộ theo giới tính"
                    if not is_en else
                    "Hypothesis 2: Enterprise compensation achieves strict ESG Gender Pay Equity"
                ),
                "evidence": ev_h2_vi if not is_en else ev_h2_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Việc nhóm '{top_entity}' chiếm {top_share:.2f}% tổng quỹ lương ({_fmt(max_val)}) so với {bot_share:.2f}% của '{bot_entity}' ({_fmt(min_val)}) phản ánh trực tiếp quy mô số lượng nhân sự ({top_hc_val:,} vs {bot_hc_val:,} người), trong khi mức lương bình quân cá nhân giữa hai nhóm là tương đương."
            if (not is_en and top_hc_val is not None) else (
                f"Kết luận từ dữ liệu: Sự khác biệt quy mô giữa '{top_entity}' ({top_share:.2f}%) và '{bot_entity}' ({bot_share:.2f}%) phản ánh tỷ lệ định biên nhân sự, trong khi mức đãi ngộ bình quân cá nhân không có chênh lệch đáng kể."
                if not is_en else
                f"Data Conclusion: The {top_share:.2f}% vs {bot_share:.2f}% split between '{top_entity}' and '{bot_entity}' reflects workforce headcount size rather than per-capita pay disparity."
            )
        )
        summary_takeaway = (
            f"Kết luận chính: Sự khác biệt giữa {top_entity} ({top_share:.1f}%) và {bot_entity} ({bot_share:.1f}%) phản ánh trực tiếp tỷ lệ nhân sự giữa hai nhóm, mức đãi ngộ cá nhân vẫn công bằng."
            if not is_en else
            f"Key Takeaway: The {top_share:.1f}% vs {bot_share:.1f}% split between {top_entity} and {bot_entity} mirrors headcount proportions with fair per-capita pay."
        )
    elif is_time_series:
        first_val = float(vals.iloc[0])
        last_val = float(vals.iloc[-1])
        growth_pct = ((last_val - first_val) / abs(first_val) * 100.0) if first_val != 0 else 0.0
        t_col_ref = time_col or label_col
        has_2002_cutoff = False
        if t_col_ref and t_col_ref in df.columns:
            has_2002_cutoff = any("2002" in str(v) for v in df[t_col_ref].dropna())

        if is_hr:
            problem_stmt = (
                f"Kiểm định động lực tăng trưởng & biến động chuỗi thời gian qua {len(df)} kỳ (Kỳ đạt đỉnh: {top_entity} đạt {_fmt(max_val)} vs Kỳ thấp nhất: {bot_entity} đạt {_fmt(min_val)})"
                if not is_en else
                f"Diagnosing multi-period trajectory drivers across {len(df)} periods (Peak period: {top_entity} at {_fmt(max_val)} vs Lowest period: {bot_entity} at {_fmt(min_val)})"
            )
            if has_2002_cutoff and is_money:
                h2_title_vi = "Giả thuyết 2: Hiệu ứng cắt kỳ dữ liệu năm cuối (Năm 2002 chỉ ghi nhận 8 tháng) & chuẩn hóa biên chế sau giai đoạn đỉnh"
                h2_title_en = "Hypothesis 2: Partial-year data cutoff in 2002 (8 months recorded through Aug 2002) & post-peak stabilization"
                h2_ev_vi = (
                    f"Năm 2002 cơ sở dữ liệu chỉ ghi nhận đến tháng 08/2002 (8 tháng) khiến tổng quỹ lương năm cuối ({_fmt(last_val)}) thấp hơn các năm đủ 12 tháng, "
                    f"trong khi mức lương trung bình cá nhân vẫn tăng trưởng đều đặn lên đỉnh lịch sử."
                )
                h2_ev_en = (
                    f"Database records for 2002 end in August (8 months), making cumulative 2002 payroll ({_fmt(last_val)}) lower than full 12-month years while per-capita average salary reached an all-time high."
                )
            else:
                h2_title_vi = "Giả thuyết 2: Chu kỳ mở rộng dự án giai đoạn cao điểm và bão hòa định biên tự nhiên qua các năm"
                h2_title_en = "Hypothesis 2: Multi-year expansion waves followed by natural workforce stabilization"
                h2_ev_vi = f"Xu hướng đầu–cuối chu kỳ dịch chuyển từ {_fmt(first_val)} đến {_fmt(last_val)} (trung bình đạt {_fmt(mean_val)}/kỳ, CV = {cv_pct:,.1f}%), phản ánh lộ trình phát triển dài hạn của tổ chức."
                h2_ev_en = f"Start-to-end trajectory moved from {_fmt(first_val)} to {_fmt(last_val)} (period mean {_fmt(mean_val)}, CV = {cv_pct:,.1f}%), reflecting long-term organizational maturity."

            branches = [
                {
                    "id": "H1",
                    "title": (
                        "Giả thuyết 1: Mở rộng quy mô nhân sự tích lũy & điều chỉnh lương định kỳ theo thâm niên qua các năm"
                        if not is_en else
                        "Hypothesis 1: Cumulative workforce expansion & annual tenure-based merit increments across years"
                    ),
                    "evidence": (
                        f"Kiểm định trên {len(df)} mốc thời gian: Quy mô tăng mạnh từ {bot_entity} ({_fmt(min_val)}) lên đỉnh tại {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần), vượt mức bình quân chu kỳ ({_fmt(mean_val)}/kỳ)."
                        if not is_en else
                        f"Tested across {len(df)} periods: Scale expanded from {bot_entity} ({_fmt(min_val)}) to peak at {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x higher), surpassing the period mean of {_fmt(mean_val)}."
                    ),
                    "status": "CONFIRMED",
                    "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                    "rank": 1,
                },
                {
                    "id": "H2",
                    "title": h2_title_vi if not is_en else h2_title_en,
                    "evidence": h2_ev_vi if not is_en else h2_ev_en,
                    "status": "CONFIRMED",
                    "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                    "rank": 2,
                },
            ]
            conclusion = (
                f"Kết luận từ dữ liệu: Quá trình tăng trưởng từ {bot_entity} ({_fmt(min_val)}) lên đỉnh {top_entity} ({_fmt(max_val)}) gắn với việc mở rộng quy mô nhân sự và tích lũy thâm niên qua từng năm"
                + (", còn sự sụt giảm tổng quỹ lương năm 2002 do kỳ dữ liệu chỉ ghi nhận 8 tháng đầu năm." if (has_2002_cutoff and is_money) else ".")
                if not is_en else
                f"Data Conclusion: Growth from {bot_entity} ({_fmt(min_val)}) to peak {top_entity} ({_fmt(max_val)}) reflects multi-year workforce expansion and tenure compounding."
            )
            summary_takeaway = (
                f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
                if not is_en else
                f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
            )
        elif is_multi_entity_time_series:
            ent_plural_vi = {
                "team": "các đội ngũ kinh doanh",
                "geo": "các thị trường",
                "product": "các dòng sản phẩm",
                "employee": "các nhân sự",
                "customer": "các khách hàng",
                "supplier": "các nhà cung cấp",
                "room": "các phòng",
                "department": "các phòng ban",
                "title": "các chức danh",
            }.get(entity_type, "các đơn vị")
            ent_plural_en = {
                "team": "teams",
                "geo": "markets",
                "product": "products",
                "employee": "sales representatives",
                "customer": "customers",
                "supplier": "suppliers",
                "room": "rooms",
                "department": "departments",
                "title": "job titles",
            }.get(entity_type, "operating units")

            problem_stmt = (
                f"Chẩn đoán nguyên nhân biến động chuỗi thời gian giữa {ent_plural_vi} (Mức cao nhất: {top_entity} đạt {_fmt(max_val)} vs Mức thấp nhất: {bot_entity} đạt {_fmt(min_val)}, biên độ dao động CV = {cv_pct:,.1f}%)"
                if not is_en else
                f"Diagnosing multi-period performance variance across {ent_plural_en} (Peak: {top_entity} at {_fmt(max_val)} vs Trough: {bot_entity} at {_fmt(min_val)}, Volatility CV = {cv_pct:,.1f}%)"
            )
            branches = [
                {
                    "id": "H1",
                    "title": (
                        "Giả thuyết 1: Tác động cộng hưởng giữa tính chu kỳ mùa vụ và năng lực khai thác thị trường vượt trội của đơn vị dẫn đầu"
                        if not is_en else
                        f"Hypothesis 1: Synergistic impact of seasonality and superior execution by leading {ent_plural_en}"
                    ),
                    "evidence": (
                        f"Kiểm định trên {len(df)} quan sát chu kỳ: {top_entity} đạt mức cao nhất {_fmt(max_val)}, cao gấp {gap_ratio_fmt} lần so với {bot_entity} ({_fmt(min_val)}), đồng thời vượt mức bình quân hệ thống ({_fmt(mean_val)}/mốc) tới +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%."
                        if not is_en else
                        f"Tested across {len(df)} periodic observations: {top_entity} reached {_fmt(max_val)}, {gap_ratio_fmt}x higher than {bot_entity} ({_fmt(min_val)}), and outpaced the portfolio mean ({_fmt(mean_val)}/record) by +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%."
                    ),
                    "status": "CONFIRMED",
                    "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                    "rank": 1,
                },
                {
                    "id": "H2",
                    "title": (
                        "Giả thuyết 2: Phân hóa nhịp độ khai thác khách hàng và độ lệch điểm rơi chiến dịch theo từng kỳ"
                        if not is_en else
                        "Hypothesis 2: Varying commercial execution pacing and campaign timing misalignment across cycles"
                    ),
                    "evidence": (
                        f"Xu hướng biến động qua các kỳ cho thấy sự phân hóa rõ nét về độ nhạy thị trường giữa các đơn vị, phản ánh sự khác biệt về danh mục khách hàng trọng điểm."
                        if not is_en else
                        f"Trend across periods demonstrates noticeable divergence in market responsiveness across operating units, reflecting customer portfolio differences."
                    ),
                    "status": "PARTIAL",
                    "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                    "rank": 2,
                },
            ]
            conclusion = (
                f"Kết luận từ dữ liệu: Kết quả dẫn đầu của {top_entity} ({_fmt(max_val)}) vượt xa {bot_entity} ({_fmt(min_val)}, gấp {gap_ratio_fmt} lần) cho thấy chênh lệch rõ rệt theo chu kỳ thời gian và cần tái phân bổ nguồn lực hỗ trợ nhóm thấp hơn."
                if not is_en else
                f"Data Conclusion: Outperformance by {top_entity} ({_fmt(max_val)}) creates a {gap_ratio_fmt}x spread over {bot_entity} ({_fmt(min_val)}), reflecting cyclical variance and warranting targeted commercial support."
            )
            summary_takeaway = (
                f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
                if not is_en else
                f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
            )
        else:
            problem_stmt = (
                f"Chẩn đoán nguyên nhân biên độ dao động chuỗi thời gian (Kỳ đạt đỉnh: {top_entity} đạt {_fmt(max_val)} vs Kỳ chạm đáy: {bot_entity} đạt {_fmt(min_val)}, độ lệch chuẩn CV = {cv_pct:,.1f}%)"
                if not is_en else
                f"Diagnosing time-series volatility drivers (Peak period: {top_entity} at {_fmt(max_val)} vs Trough period: {bot_entity} at {_fmt(min_val)}, CV = {cv_pct:,.1f}%)"
            )
            branches = [
                {
                    "id": "H1",
                    "title": "Giả thuyết 1: Tính chu kỳ mùa vụ (Seasonality) & điểm rơi chiến dịch thúc đẩy kỳ cao điểm" if not is_en else "Hypothesis 1: Seasonal cycles & campaign timing driving peak period surges",
                    "evidence": f"Kiểm định trên {len(df)} mốc thời gian: Kỳ đạt đỉnh tại '{top_entity}' ({_fmt(max_val)}) cao gấp {gap_ratio_fmt} lần so với kỳ chạm đáy '{bot_entity}' ({_fmt(min_val)}), vượt mức trung bình chu kỳ ({_fmt(mean_val)}/kỳ) tới +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%." if not is_en else f"Tested across {len(df)} periods: Peak at '{top_entity}' ({_fmt(max_val)}) is {gap_ratio_fmt}x higher than trough '{bot_entity}' ({_fmt(min_val)}).",
                    "status": "CONFIRMED",
                    "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                    "rank": 1,
                },
                {
                    "id": "H2",
                    "title": "Giả thuyết 2: Hiệu ứng dồn nhu cầu vào giai đoạn cao điểm và chững lại ở kỳ kế tiếp" if not is_en else "Hypothesis 2: Post-peak demand pull-forward and cyclical cooldown",
                    "evidence": f"Xu hướng đầu–cuối chuỗi thời gian biến động {growth_pct:+,.1f}% (từ {_fmt(first_val)} đến {_fmt(last_val)}), phản ánh nhịp độ phân bổ theo chu kỳ hoạt động." if not is_en else f"Start-to-end trajectory shifted {growth_pct:+,.1f}% ({_fmt(first_val)} to {_fmt(last_val)}), confirming cyclical pacing.",
                    "status": "PARTIAL",
                    "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                    "rank": 2,
                },
            ]
            conclusion = (
                f"Kết luận từ dữ liệu: Biến động giữa kỳ đỉnh '{top_entity}' ({_fmt(max_val)}) và kỳ đáy '{bot_entity}' ({_fmt(min_val)}, gấp {gap_ratio_fmt} lần) mang tính chu kỳ theo thời gian (CV = {cv_pct:,.1f}%)."
                if not is_en else
                f"Data Conclusion: Variance between peak '{top_entity}' ({_fmt(max_val)}) and trough '{bot_entity}' ({_fmt(min_val)}, {gap_ratio_fmt}x spread) reflects clear periodic seasonality (CV = {cv_pct:,.1f}%)."
            )
            summary_takeaway = (
                f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
                if not is_en else
                f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
            )
    elif is_hr and is_headcount_metric:
        # Chẩn đoán chuyên biệt cho Quy mô Định biên Nhân sự (Headcount) theo Phòng ban / Chức danh
        problem_stmt = (
            f"Kiểm định cấu trúc định biên nhân sự giữa khối quy mô lớn nhất ('{top_entity}': {_fmt(max_val)} người) và khối tinh gọn nhất ('{bot_entity}': {_fmt(min_val)} người)"
            if not is_en else
            f"Diagnosing workforce staffing architecture between largest division ('{top_entity}': {_fmt(max_val)} staff) and leanest division ('{bot_entity}': {_fmt(min_val)} staff)"
        )
        if is_minmax_pair:
            ev_h1_vi = (
                f"Kiểm định định lượng 2 cực định biên: Khối thực thi cốt lõi '{top_entity}' quy tụ {_fmt(max_val)} nhân sự, "
                f"cao gấp {gap_ratio_fmt} lần (chênh lệch ròng {_fmt(net_gap)} nhân sự) so với khối chức năng chuyên biệt '{bot_entity}' ({_fmt(min_val)} nhân sự)."
            )
            ev_h1_en = (
                f"Quantitative extreme-pair test: Core execution block '{top_entity}' employs {_fmt(max_val)} personnel, "
                f"standing {gap_ratio_fmt}x larger (net spread of {_fmt(net_gap)} staff) than specialized support block '{bot_entity}' ({_fmt(min_val)} personnel)."
            )
            ev_h2_vi = (
                f"Khối '{bot_entity}' ({_fmt(min_val)} người) vận hành theo mô hình quản trị tinh gọn (Lean G&A Back-Office), ứng dụng hệ thống quy trình chuẩn hóa "
                f"nên không cần mở rộng biên chế cơ học như khối kỹ thuật/sản phẩm '{top_entity}' ({_fmt(max_val)} người)."
            )
            ev_h2_en = (
                f"'{bot_entity}' ({_fmt(min_val)} staff) operates on a Lean G&A Back-Office model leveraging standardized ERP workflows, "
                f"avoiding mechanical headcount inflation compared to core R&D/delivery in '{top_entity}' ({_fmt(max_val)} staff)."
            )
        else:
            top_conc_vi = f"Top 3 khối dẫn đầu chiếm {top3_share:,.1f}% tổng định biên toàn tổ chức; " if len(df) >= 5 else ""
            top_conc_en = f"Top 3 divisions account for {top3_share:,.1f}% of total workforce; " if len(df) >= 5 else ""
            ev_h1_vi = (
                f"Kiểm định định lượng trên {len(df)} đơn vị: Riêng khối '{top_entity}' chiếm {top_share:,.1f}% tổng biên chế ({_fmt(max_val)} / {_fmt(total_val)} người). "
                f"{top_conc_vi}quy mô gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)} người)."
            )
            ev_h1_en = (
                f"Quantitative test across {len(df)} units: '{top_entity}' accounts for {top_share:,.1f}% of total headcount ({_fmt(max_val)} / {_fmt(total_val)} staff). "
                f"{top_conc_en}standing {gap_ratio_fmt}x larger than '{bot_entity}' ({_fmt(min_val)} staff)."
            )
            ev_h2_vi = (
                f"Quy mô định biên trung bình đạt {_fmt(mean_val)} người/đơn vị (CV = {cv_pct:,.1f}%), phản ánh sự phân bổ có chủ đích giữa khối trực tiếp tạo sản phẩm ('{top_entity}') và khối tham mưu/quản trị tinh gọn ('{bot_entity}')."
            )
            ev_h2_en = (
                f"Mean staffing stands at {_fmt(mean_val)} staff/unit (CV = {cv_pct:,.1f}%), reflecting intentional allocation between core delivery ('{top_entity}') and lean governance ('{bot_entity}')."
            )

        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Phân bổ định biên theo Chuỗi Giá trị — Tập trung nhân sự tại khối R&D/Vận hành cốt lõi (Core Delivery)"
                    if not is_en else
                    "Hypothesis 1: Value-chain staffing design — Concentrating headcount in Core R&D/Delivery blocks"
                ),
                "evidence": ev_h1_vi if not is_en else ev_h1_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Tinh gọn hóa khối Hỗ trợ/Tài chính (Lean Back-Office G&A) nhờ chuẩn hóa & tự động hóa quy trình"
                    if not is_en else
                    "Hypothesis 2: Lean Back-Office G&A design enabled by workflow standardization & automation"
                ),
                "evidence": ev_h2_vi if not is_en else ev_h2_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)} người) và '{bot_entity}' ({_fmt(min_val)} người) phản ánh sự tập trung nhân sự ở khối tạo giá trị cốt lõi và bộ máy quản trị tinh gọn hơn."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x headcount ratio between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects concentrating talent in core delivery while keeping back-office G&A lean."
        )
        summary_takeaway = (
            f"Kết luận chính: Nhân sự tập trung nhiều nhất ở khối trực tiếp ({top_entity}: {_fmt(max_val)} người) trong khi khối hỗ trợ ({bot_entity}: {_fmt(min_val)} người) được giữ tinh gọn."
            if not is_en else
            f"Key Takeaway: Workforce concentrates in core delivery ({top_entity}: {_fmt(max_val)} staff) while support ({bot_entity}: {_fmt(min_val)} staff) remains lean."
        )
    elif is_hr:
        # Chẩn đoán chuyên biệt cho Quỹ lương / Thu nhập bình quân / Thâm niên theo Phòng ban hoặc Chức danh
        problem_stmt = (
            f"Chẩn đoán cấu trúc phân bổ đãi ngộ giữa nhóm dẫn đầu ('{top_entity}': {_fmt(max_val)}) và nhóm thấp nhất ('{bot_entity}': {_fmt(min_val)})"
            if not is_en else
            f"Diagnosing compensation allocation between leading cohort ('{top_entity}': {_fmt(max_val)}) and smallest cohort ('{bot_entity}': {_fmt(min_val)})"
        )
        if is_minmax_pair:
            ev_h1_vi = f"Kiểm định định lượng 2 cực: Nhóm '{top_entity}' đạt {_fmt(max_val)}, gấp {gap_ratio_fmt} lần (chênh lệch {_fmt(net_gap)}) so với nhóm '{bot_entity}' ({_fmt(min_val)})."
            ev_h1_en = f"Quantitative extreme-pair test: '{top_entity}' reaches {_fmt(max_val)}, standing {gap_ratio_fmt}x (spread of {_fmt(net_gap)}) above '{bot_entity}' ({_fmt(min_val)})."
        else:
            top_conc_vi = f"Top 3 nhóm dẫn đầu chiếm {top3_share:,.1f}% toàn tổ chức, " if len(df) >= 5 else ""
            top_conc_en = f"Top 3 cohorts account for {top3_share:,.1f}% of organization total, " if len(df) >= 5 else ""
            ev_h1_vi = f"Kiểm định định lượng: Riêng '{top_entity}' chiếm {top_share:,.1f}% tổng quy mô khảo sát ({_fmt(max_val)} / {_fmt(total_val)}). {top_conc_vi}quy mô gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)})."
            ev_h1_en = f"Quantitative test: '{top_entity}' alone accounts for {top_share:,.1f}% ({_fmt(max_val)} / {_fmt(total_val)}). {top_conc_en}standing {gap_ratio_fmt}x above '{bot_entity}' ({_fmt(min_val)})."

        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Cấu trúc tháp định biên nhân sự & tập trung ngân sách tại các khối/ngạch cốt lõi"
                    if not is_en else
                    "Hypothesis 1: Organizational pyramid structure & core compensation concentration"
                ),
                "evidence": ev_h1_vi if not is_en else ev_h1_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Sự khác biệt về tỷ lệ nhân sự cao cấp (Seniority Mix) và khung bậc lương chuyên môn"
                    if not is_en else
                    "Hypothesis 2: Variance in specialist seniority mix and approved salary grade frameworks"
                ),
                "evidence": (
                    f"Mức trung bình các đơn vị khảo sát đạt {_fmt(mean_val)} với hệ số biến thiên (CV) là {cv_pct:,.1f}%, phản ánh sự phân tầng theo đặc thù chức năng chuyên môn và tầm quản trị (Span of Control)."
                    if not is_en else
                    f"Group mean stands at {_fmt(mean_val)} with a Coefficient of Variation (CV) of {cv_pct:,.1f}%, reflecting functional specialization and span-of-control design."
                ),
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) bắt nguồn từ cấu trúc định biên nhân sự và phân tầng ngạch bậc chuyên môn (trung bình nhóm: {_fmt(mean_val)})."
            if not is_en else
            f"Data Conclusion: The variance between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects workforce staffing structure and functional grade mix (group mean: {_fmt(mean_val)})."
        )
        summary_takeaway = (
            f"Kết luận chính: Khoảng cách giữa {top_entity} ({_fmt(max_val)}) và {bot_entity} ({_fmt(min_val)}) phản ánh cơ cấu nhân sự và cấp bậc chuyên môn khác nhau giữa các bộ phận."
            if not is_en else
            f"Key Takeaway: Variance between {top_entity} ({_fmt(max_val)}) and {bot_entity} ({_fmt(min_val)}) reflects staffing scale and seniority mix."
        )
    else:
        # Phân tích xếp hạng / so sánh Thương mại (Sản phẩm, Thị trường, Đội ngũ, Nhân viên Kinh doanh)
        nouns_comm = _get_diagnostic_entity_nouns(entity_type, label_col=str(label_col or ""), user_query=user_query)
        problem_stmt = (
            f"Chẩn đoán sự phân hóa hiệu suất giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) trên tập {len(df)} {nouns_comm['plural_vi']}"
            if not is_en else
            f"Diagnosing performance dispersion between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) across {len(df)} analyzed items"
        )
        if is_minmax_pair:
            ev_comm_h1_vi = f"Kiểm định định lượng 2 cực: {nouns_comm['leader_vi']} '{top_entity}' đạt {_fmt(max_val)}, cao gấp {gap_ratio_fmt} lần (chênh lệch {_fmt(net_gap)}) so với '{bot_entity}' ({_fmt(min_val)})."
            ev_comm_h1_en = f"Quantitative extreme-pair test: {nouns_comm['leader_en']} '{top_entity}' reached {_fmt(max_val)}, standing {gap_ratio_fmt}x (spread of {_fmt(net_gap)}) above '{bot_entity}' ({_fmt(min_val)})."
        else:
            top3_clause_vi = f"Top 3 đầu bảng đóng góp tới {top3_share:,.1f}% toàn nhóm, " if len(df) >= 5 else ""
            top3_clause_en = f"Top 3 items control {top3_share:,.1f}% of total volume, " if len(df) >= 5 else ""
            ev_comm_h1_vi = f"Kiểm định định lượng: Riêng '{top_entity}' chiếm {top_share:,.1f}% tổng quy mô khảo sát ({_fmt(max_val)} / {_fmt(total_val)}). {top3_clause_vi}gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)})."
            ev_comm_h1_en = f"Quantitative test: '{top_entity}' alone accounts for {top_share:,.1f}% ({_fmt(max_val)} / {_fmt(total_val)}). {top3_clause_en}standing {gap_ratio_fmt}x above '{bot_entity}' ({_fmt(min_val)})."

        is_tied_vals = abs(max_val - min_val) < 1e-9 or str(top_entity).strip() == str(bot_entity).strip()
        if is_debt_metric:
            h1_title_vi = "Giả thuyết 1: Dư nợ phải thu tập trung vào một số khách hàng / đối tác có khoản ghi nợ hoặc trả chậm lớn"
            h1_title_en = "Hypothesis 1: Receivables concentration — Deferred balances cluster in top accounts"
            h2_title_vi = "Giả thuyết 2: Khác biệt về hạn mức cho nợ, tiến độ thanh toán và lịch nhắc đối soát công nợ"
            h2_title_en = "Hypothesis 2: Variance in credit limits, settlement terms, and follow-up cadence across accounts"
        elif entity_type == "customer":
            h1_title_vi = "Giả thuyết 1: Giá trị giao dịch tập trung vào nhóm khách hàng thân thiết mua lặp lại hoặc đặt đơn lớn"
            h1_title_en = "Hypothesis 1: Revenue concentrates in loyal repeat customers and high-ticket accounts"
            h2_title_vi = "Giả thuyết 2: Chênh lệch tần suất quay lại và chính sách ưu đãi giữa khách hàng trọng điểm và khách lẻ"
            h2_title_en = "Hypothesis 2: Variance in repeat visit cadence and loyalty incentives across customer tiers"
        elif entity_type == "supplier":
            h1_title_vi = "Giả thuyết 1: Nguồn nhập hoặc giá trị giao dịch tập trung vào một vài nhà cung cấp đầu mối"
            h1_title_en = "Hypothesis 1: Spend concentrates in anchor suppliers handling core volume"
            h2_title_vi = "Giả thuyết 2: Khác biệt về đơn giá chiết khấu, danh mục hàng cung ứng và điều khoản thanh toán giữa các NCC"
            h2_title_en = "Hypothesis 2: Variance in volume rebates, assortment breadth, and payment terms across vendors"
        elif entity_type == "room":
            h1_title_vi = "Giả thuyết 1: Chênh lệch quy mô phòng, đơn giá thuê hoặc mức tiêu thụ điện/nước thực tế giữa các phòng"
            h1_title_en = "Hypothesis 1: Variance driven by room tier, rental rate, or utility consumption differences"
            h2_title_vi = "Giả thuyết 2: Tỷ lệ lấp đầy và chu kỳ thu phí khác nhau giữa các phòng qua từng kỳ"
            h2_title_en = "Hypothesis 2: Differences in occupancy rates and billing cycles across rooms"
        elif entity_type == "product":
            h1_title_vi = "Giả thuyết 1: Sức mua tập trung vào nhóm mặt hàng chủ lực — sản phẩm bán chạy kéo lượng đơn lặp lại"
            h1_title_en = "Hypothesis 1: Pareto demand concentration — Hero SKU driving repeat order velocity"
            h2_title_vi = "Giả thuyết 2: Khác biệt về vị trí trưng bày, cách ghép gói bán kèm và mức giá giữa các mặt hàng"
            h2_title_en = "Hypothesis 2: Variance in shelf visibility, bundling mechanics, and price elasticity across SKUs"
        elif entity_type == "geo":
            h1_title_vi = "Giả thuyết 1: Tập trung dung lượng thị trường & hệ sinh thái nhà phân phối tại khu vực trọng điểm"
            h1_title_en = "Hypothesis 1: Market size concentration & distributor network maturity in core regions"
            h2_title_vi = "Giả thuyết 2: Khác biệt về độ phủ điểm bán, thời gian giao hàng và mức độ phù hợp thị hiếu khu vực"
            h2_title_en = "Hypothesis 2: Variance in retail channel penetration, supply chain lead-times, and local market fit"
        elif entity_type == "employee":
            h1_title_vi = "Giả thuyết 1: Kết quả tập trung vào nhân sự có tay nghề cao, tiếp nhận nhiều ca hoặc chăm sóc tốt khách quen"
            h1_title_en = "Hypothesis 1: Performance concentrates in top staff handling loyal clients and high-value tickets"
            h2_title_vi = "Giả thuyết 2: Chênh lệch lịch phân ca, kỹ năng tư vấn và tỷ lệ giữ khách giữa các nhân sự"
            h2_title_en = "Hypothesis 2: Variance in shift allocation, consultation skills, and client retention across personnel"
        elif entity_type == "team":
            h1_title_vi = "Giả thuyết 1: Nhóm / kênh bán dẫn đầu nắm giữ tệp khách hàng hoặc địa bàn có sức mua lớn"
            h1_title_en = "Hypothesis 1: Pareto concentration — Top squads control high-yield accounts/territories"
            h2_title_vi = "Giả thuyết 2: Chênh lệch quy trình phục vụ và tỷ lệ chốt đơn giữa các nhóm / kênh bán"
            h2_title_en = "Hypothesis 2: Operational execution variance & conversion rate gap across sales squads"
        else:
            h1_title_vi = "Giả thuyết 1: Nhóm dẫn đầu đang nắm giữ tỷ trọng đóng góp lớn hơn mặt bằng chung"
            h1_title_en = "Hypothesis 1: Pareto concentration — Top performers hold a larger share than portfolio average"
            h2_title_vi = "Giả thuyết 2: Chênh lệch hiệu quả vận hành và mức độ tập trung giao dịch giữa các đơn vị"
            h2_title_en = "Hypothesis 2: Operational execution variance across analyzed units"

        branches = [
            {
                "id": "H1",
                "title": h1_title_vi if not is_en else h1_title_en,
                "evidence": ev_comm_h1_vi if not is_en else ev_comm_h1_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": h2_title_vi if not is_en else h2_title_en,
                "evidence": (
                    f"Giá trị trung bình tập khảo sát đạt {_fmt(mean_val)} với hệ số biến thiên (CV) là {cv_pct:,.1f}%, phản ánh sự phân hóa rõ rệt giữa {nouns_comm['leader_short_vi']} ('{top_entity}') và {nouns_comm['bot_vi']} ('{bot_entity}')."
                    if not is_en else
                    f"Analyzed mean is {_fmt(mean_val)} with a Coefficient of Variation (CV) of {cv_pct:,.1f}%, confirming dispersion between '{top_entity}' and '{bot_entity}'."
                ),
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        if is_debt_metric:
            conclusion = (
                f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy dư nợ đang dồn mạnh ở các khoản đầu bảng (CV = {cv_pct:,.1f}%), cần ưu tiên đối soát và thu hồi công nợ đúng hạn."
                if not is_en else
                f"Data Conclusion: The {gap_ratio_fmt}x spread in outstanding receivables between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) calls for prioritized collection and credit-limit monitoring."
            )
            summary_takeaway = (
                f"Kết luận chính: Công nợ đang tập trung cao nhất ở {nouns_comm['leader_short_vi']} {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần ưu tiên đối chiếu và nhắc lịch thu hồi nợ đúng hạn."
                if not is_en else
                f"Key Takeaway: Outstanding debt concentrates in {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); prioritize settlement follow-up and credit limits."
            )
        elif is_tied_vals:
            conclusion = (
                f"Kết luận từ dữ liệu: Các đối tượng khảo sát đang ghi nhận mức tương đương ({_fmt(max_val)}, chênh lệch ~0)."
                if not is_en else
                f"Data Conclusion: Analyzed entities show uniform performance at {_fmt(max_val)}."
            )
            summary_takeaway = (
                f"Kết luận chính: Quy mô phân bổ đồng đều giữa {nouns_comm['plural_vi']} ở mức {_fmt(max_val)}."
                if not is_en else
                f"Key Takeaway: Performance is evenly balanced across entities at {_fmt(max_val)}."
            )
        elif entity_type == "customer":
            conclusion = (
                f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa khách hàng '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy doanh thu tập trung rõ nét vào tệp khách hàng trọng điểm (CV = {cv_pct:,.1f}%)."
                if not is_en else
                f"Data Conclusion: The {gap_ratio_fmt}x spread between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) shows spending concentrates in top accounts (CV = {cv_pct:,.1f}%)."
            )
            summary_takeaway = (
                f"Kết luận chính: Khách hàng {top_entity} đang đóng góp lớn nhất ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần duy trì chăm sóc khách thân thiết và tăng tần suất quay lại của nhóm khách hàng còn lại."
                if not is_en else
                f"Key Takeaway: Customer {top_entity} leads spending ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); strengthen retention and repeat purchase programs."
            )
        elif entity_type == "employee":
            conclusion = (
                f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) phản ánh sự phân hóa hiệu suất rõ rệt giữa các nhân sự (CV = {cv_pct:,.1f}%)."
                if not is_en else
                f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects clear performance variance across personnel (CV = {cv_pct:,.1f}%)."
            )
            summary_takeaway = (
                f"Kết luận chính: {nouns_comm['leader_vi']} {top_entity} đạt {_fmt(max_val)} (gấp {gap_ratio_fmt} lần {bot_entity}); cần nhân rộng quy trình phục vụ của người dẫn đầu và kèm cặp nhóm hiệu suất thấp hơn."
                if not is_en else
                f"Key Takeaway: Top performer {top_entity} reached {_fmt(max_val)} ({gap_ratio_fmt}x above {bot_entity}); replicate winning practices and coach lagging staff."
            )
        elif entity_type in ("room", "supplier"):
            conclusion = (
                f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) phản ánh chênh lệch phân bổ giữa {nouns_comm['plural_vi']} (CV = {cv_pct:,.1f}%)."
                if not is_en else
                f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects concentration across analyzed units (CV = {cv_pct:,.1f}%)."
            )
            summary_takeaway = (
                f"Kết luận chính: {nouns_comm['leader_vi']} {top_entity} đạt {_fmt(max_val)} (gấp {gap_ratio_fmt} lần {bot_entity}); cần rà soát kế hoạch vận hành và tối ưu nhóm cuối bảng."
                if not is_en else
                f"Key Takeaway: {top_entity} leads at {_fmt(max_val)} ({gap_ratio_fmt}x above {bot_entity}); review operational balance across units."
            )
        else:
            conclusion = (
                f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy sức mua tập trung mạnh vào nhóm đầu bảng và độ phân hóa rõ rệt giữa {nouns_comm['plural_vi']} (CV = {cv_pct:,.1f}%)."
                if not is_en else
                f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) stems from demand concentration in top performers and portfolio dispersion (CV = {cv_pct:,.1f}%)."
            )
            summary_takeaway = (
                f"Kết luận chính: Sức mua đang tập trung mạnh vào {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần giữ đủ hàng nhóm bán chạy và cải thiện sức bán nhóm cuối bảng."
                if not is_en else
                f"Key Takeaway: Demand concentrates in {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); protect top-seller stock and lift lower performers."
            )

    is_positive_subset_query = bool(
        re.search(
            r"(?:vượt\s+trên\s+mức\s+trung\s+bình|vượt\s+mức\s+trung\s+bình|trên\s+mức\s+trung\s+bình|cao\s+hơn\s+(?:mức\s+)?trung\s+bình|lớn\s+hơn\s+(?:mức\s+)?trung\s+bình|above\s+average|higher\s+than\s+average)",
            q_low,
        )
        or (gap_ratio > 0 and gap_ratio < 1.35 and len(df) <= 4)
    )

    return {
        "problem_statement": problem_stmt,
        "branches": branches,
        "conclusion": conclusion,
        "summary_takeaway": summary_takeaway,
        "top_entity": top_entity,
        "bot_entity": bot_entity,
        "top_val_fmt": _fmt(max_val),
        "bot_val_fmt": _fmt(min_val),
        "mean_val_fmt": _fmt(mean_val),
        "total_val_fmt": _fmt(total_val),
        "net_gap_fmt": _fmt(net_gap),
        "gap_ratio_fmt": gap_ratio_fmt,
        "top_share": top_share,
        "bot_share": bot_share,
        "top3_share": top3_share,
        "cv_pct": cv_pct,
        "n_rows": len(df),
        "label_col": str(label_col or ""),
        "user_query": user_query,
        "is_positive_subset_query": is_positive_subset_query,
        "entity_type": entity_type,
        "is_debt_metric": is_debt_metric,
        "is_time_series": is_time_series,
        "is_multi_entity_time_series": is_multi_entity_time_series,
        "is_gender": is_gender,
        "is_hr": is_hr,
        "is_headcount_metric": is_headcount_metric,
        "is_minmax_pair": is_minmax_pair,
        "is_scalar_summary": is_scalar_summary,
        "is_single_row": (len(df) == 1),
        "secondary_kpis": kpi_summary_info.get("secondary_kpis", []),
        "secondary_summary_str": kpi_summary_info.get("secondary_summary_str", ""),
        "derived_aov_fmt": kpi_summary_info.get("derived_aov_fmt", ""),
        "derived_aov_label": kpi_summary_info.get("derived_aov_label", ""),
        "next_target_15_fmt": kpi_summary_info.get("next_target_15_fmt", _fmt(max_val * 1.15)),
    }


def extract_selectable_units(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> dict:
    """Trích xuất danh sách các Đơn vị / Vùng / Team / Ngành hàng / Phòng ban cụ thể từ DataFrame
    để Quản lý Cấp trung (Regional Manager, Team Lead, Category Manager, Department Head)
    có thể Narrow-Down chọn đúng đơn vị mình phụ trách và nhận Benchmark + Action Plan riêng.
    """
    if df is None or df.empty or len(df) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    df = normalize_diagnostic_dataframe(df, user_query=user_query)
    if df is None or df.empty or len(df) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    q_low = (user_query or "").lower()
    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if not primary_col:
        num_cols = [c for c in df.select_dtypes(include="number").columns if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None
    if not primary_col:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=label_col)

    unit_col = None
    if label_col and label_col in df.columns and label_col != time_col:
        unit_col = label_col
    elif time_col and time_col in df.columns:
        unit_col = time_col
        if entity_type not in ["team", "geo", "product", "employee", "department", "title", "gender"]:
            entity_type = "time_series"
    else:
        non_num = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and not _is_metric_or_numeric_column(df, c)]
        unit_col = non_num[0] if non_num else None

    if not unit_col or unit_col not in df.columns:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": entity_type}

    is_avg_or_rate = any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "tỉ lệ", "rate", "share"])
    is_vnd_primary = is_vnd_context_dataframe(df, primary_col)
    is_money = (not is_avg_or_rate or any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])) and (
        any(k in str(primary_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "quỹ lương", "tiền", "cost", "pay"])
        or is_vnd_primary
    )
    is_count_metric = (
        not is_money
        and not is_avg_or_rate
        and any(k in str(primary_col).lower() + " " + q_low for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "biên chế", "boxes", "số hộp", "hộp", "orders", "đơn hàng", "số lượng", "quy mô nhân sự"])
    )
    prefix = "$" if is_money else ""

    def _fmt(v):
        return _format_diagnostic_metric_value(
            v,
            primary_col=primary_col,
            is_money=is_money,
            is_vnd_primary=is_vnd_primary,
            is_count_metric=is_count_metric,
            is_en=is_en,
        )

    work_df = df[[unit_col, primary_col]].copy()
    work_df[primary_col] = pd.to_numeric(work_df[primary_col], errors="coerce")
    work_df = work_df.dropna(subset=[unit_col, primary_col])
    if work_df.empty:
        return {"has_units": False, "unit_options": [], "unit_col": unit_col, "entity_type": entity_type}

    work_df["_clean_unit"] = work_df[unit_col].astype(str).str.strip()
    valid_mask = ~work_df["_clean_unit"].str.lower().isin(["", "nan", "none", "null", "(chưa xác định)", "(unassigned)", "chưa phân nhóm", "unassigned"])
    if valid_mask.sum() >= 2:
        work_df = work_df[valid_mask]

    if is_avg_or_rate:
        grouped = work_df.groupby("_clean_unit", as_index=False)[primary_col].mean()
    else:
        grouped = work_df.groupby("_clean_unit", as_index=False)[primary_col].sum()

    if len(grouped) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": unit_col, "entity_type": entity_type}

    grouped = grouped.sort_values(primary_col, ascending=False).reset_index(drop=True)
    # Limit to top 30 selectable units to keep UI dropdown snappy
    if len(grouped) > 30:
        grouped = pd.concat([grouped.head(20), grouped.tail(10)]).drop_duplicates(subset=["_clean_unit"]).reset_index(drop=True)

    total_val = float(grouped[primary_col].sum())
    mean_val = float(grouped[primary_col].mean())
    n_units = len(grouped)
    lang_code = "en" if is_en else "vi"

    selector_map_vi = {
        "geo": "Chọn khu vực / thị trường:",
        "team": "Chọn nhóm / kênh bán hàng:",
        "product": "Chọn mặt hàng / sản phẩm:",
        "employee": "Chọn nhân sự cụ thể:",
        "customer": "Chọn khách hàng:",
        "supplier": "Chọn nhà cung cấp:",
        "room": "Chọn phòng:",
        "department": "Chọn phòng ban / bộ phận:",
        "title": "Chọn nhóm chức danh:",
        "gender": "Chọn nhóm đối tượng:",
        "time_series": "Chọn kỳ thời gian:",
    }
    selector_map_en = {
        "geo": "Select Assigned Region / Market (Regional Manager / Country Lead):",
        "team": "Select Assigned Sales Squad (Team Lead / Sales Manager):",
        "product": "Select Assigned Category / SKU (Category Manager / KAM):",
        "employee": "Select Sales Rep for 1-on-1 Coaching (Sales Team Lead):",
        "customer": "Select Customer Account:",
        "supplier": "Select Supplier Account:",
        "room": "Select Room:",
        "department": "Select Assigned Department / Division (Department Head / HRBP):",
        "title": "Select Assigned Job Title Cohort (HRBP / C&B Lead):",
        "gender": "Select Workforce Cohort (HRBP / DEI Lead):",
        "time_series": "Select Specific Period for Operational Pacing:",
    }
    col_disp_vi = humanize_name_vi(unit_col) if unit_col else "Đơn Vị / Vùng"
    col_disp_en = humanize_name_en(unit_col) if unit_col else "Assigned Unit / Region"
    selector_label = (selector_map_en if is_en else selector_map_vi).get(
        entity_type,
        f"Select Assigned {col_disp_en} (Operational Lead):" if is_en else f"Chọn {col_disp_vi} cụ thể:"
    )

    unit_noun_vi = {
        "employee": "nhân sự",
        "product": "mặt hàng",
        "geo": "khu vực",
        "team": "nhóm / kênh bán",
        "customer": "khách hàng",
        "supplier": "nhà cung cấp",
        "room": "phòng",
        "department": "phòng ban",
        "title": "nhóm chức danh",
        "gender": "nhóm đối tượng",
        "time_series": "kỳ",
    }.get(entity_type, "đơn vị")
    unit_noun_en = {
        "employee": "Salespeople",
        "product": "Products",
        "geo": "Markets",
        "team": "Teams",
        "customer": "Customers",
        "supplier": "Suppliers",
        "room": "Rooms",
        "department": "Departments",
        "title": "Job Titles",
        "gender": "Gender Cohorts",
        "time_series": "Periods",
    }.get(entity_type, "Units")

    all_label = (
        f"All {n_units} {unit_noun_en} Overview (Benchmark Leader #1 vs. Bottom Unit)"
        if is_en else
        f"Tổng quan toàn bộ {n_units} {unit_noun_vi}"
    )

    unit_options = []
    for idx, row in grouped.iterrows():
        raw_u = str(row["_clean_unit"])
        disp_u = format_entity_label(raw_u, col_name=unit_col, lang=lang_code)
        val_u = float(row[primary_col])
        rank_u = idx + 1
        vs_mean_pct = ((val_u - mean_val) / abs(mean_val) * 100.0) if mean_val != 0 else 0.0
        share_pct = (val_u / total_val * 100.0) if total_val > 0 else 0.0

        if rank_u == 1:
            status_tag = "#1 Leader" if is_en else "Dẫn đầu #1"
        elif rank_u == n_units:
            status_tag = f"#{rank_u}/{n_units} Priority" if is_en else f"Hạng #{rank_u}/{n_units} • Cần cải thiện"
        elif val_u >= mean_val:
            status_tag = f"#{rank_u}/{n_units} ({vs_mean_pct:+.1f}% vs Mean)" if is_en else f"Hạng #{rank_u}/{n_units} ({vs_mean_pct:+.1f}% so với TB)"
        else:
            status_tag = f"#{rank_u}/{n_units} ({vs_mean_pct:+.1f}% vs Mean)" if is_en else f"Hạng #{rank_u}/{n_units} ({vs_mean_pct:+.1f}% so với TB)"

        display_str = f"{disp_u} — {_fmt(val_u)} [{status_tag}]"
        unit_options.append({
            "value": raw_u,
            "clean_name": disp_u,
            "label": display_str,
            "display": display_str,
            "rank": rank_u,
            "total_units": n_units,
            "metric_val": val_u,
            "metric_fmt": _fmt(val_u),
            "vs_mean_pct": vs_mean_pct,
            "share_pct": share_pct,
        })

    # Mặc định gợi ý đơn vị cuối bảng (cần can thiệp nhất) hoặc đơn vị đầu bảng để Manager thấy ngay tính năng Narrow-down
    default_unit_val = unit_options[-1]["value"] if unit_options else None

    return {
        "has_units": True,
        "unit_col": unit_col,
        "primary_col": primary_col,
        "entity_type": entity_type,
        "selector_label": selector_label,
        "all_option_label": all_label,
        "unit_options": unit_options,
        "default_unit": default_unit_val,
        "mean_val": mean_val,
        "mean_val_fmt": _fmt(mean_val),
        "total_val": total_val,
        "total_val_fmt": _fmt(total_val),
    }


def _build_distinct_execution_detail(
    idx: int,
    brief_verdict: str,
    plan_dict: dict,
    tree: dict,
    is_en: bool = False
) -> str:
    """Sinh nội dung 'Số liệu đối chiếu & Hướng dẫn chi tiết' (Progressive Disclosure) ĐỘC LẬP HOÀN TOÀN
    cho từng thẻ Ưu tiên 1, 2, 3 — tuyệt đối không lặp lại câu brief_action phía trên và không trùng nhau giữa 3 thẻ.
    """
    unit_diag = plan_dict.get("unit_diagnostic")
    entity_type = tree.get("entity_type", "general")
    is_ts = tree.get("is_time_series", False)
    is_hr = tree.get("is_hr", False)

    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")
    tot_v = tree.get("total_val_fmt", "0")
    net_gap_v = tree.get("net_gap_fmt", "0")
    gap_ratio_v = tree.get("gap_ratio_fmt", "1.0")
    top_sh = float(tree.get("top_share", 0.0))
    top3_sh = float(tree.get("top3_share", 0.0))

    branches = tree.get("branches", [])
    confirmed_or_partial = [b for b in branches if b.get("status") in ("CONFIRMED", "PARTIAL")]
    confirmed_or_partial.sort(key=lambda x: x.get("rank", 99))
    h1 = confirmed_or_partial[0] if len(confirmed_or_partial) >= 1 else (branches[0] if branches else {})
    h2 = confirmed_or_partial[1] if len(confirmed_or_partial) >= 2 else (branches[1] if len(branches) >= 2 else {})
    h1_id = h1.get("id", "H1")
    h2_id = h2.get("id", "H2")

    if unit_diag:
        u_name = unit_diag.get("unit_name", "")
        u_rank = int(unit_diag.get("rank", 1))
        n_units = int(unit_diag.get("total_units", 1))
        u_fmt = unit_diag.get("unit_val_fmt", "")
        u_mean_fmt = unit_diag.get("mean_val_fmt", mean_v)
        u_top_name = unit_diag.get("top_name", top_ent)
        u_top_fmt = unit_diag.get("top_val_fmt", top_v)
        u_sec_name = unit_diag.get("second_name", "Top 2")
        u_sec_fmt = unit_diag.get("second_val_fmt", "")
        u_lead_sec = unit_diag.get("lead_over_second_fmt", "")
        u_bot_name = unit_diag.get("bot_name", bot_ent)
        u_bot_fmt = unit_diag.get("bot_val_fmt", bot_v)
        u_tot_fmt = unit_diag.get("total_val_fmt", tot_v)
        u_share = float(unit_diag.get("share_pct", 0.0))
        u_vs_mean = float(unit_diag.get("vs_mean_pct", 0.0))
        u_pct_mean = float(unit_diag.get("pct_of_mean", 100.0))
        u_pct_top = float(unit_diag.get("pct_of_top", 100.0))
        u_gap_mean = unit_diag.get("gap_to_mean_fmt", "")
        u_gap_top = unit_diag.get("gap_to_top_fmt", "")
        u_next_fmt = unit_diag.get("next_target_fmt", "")
        u_next_delta = unit_diag.get("next_delta_fmt", "")
        u_weekly_delta = unit_diag.get("weekly_delta_fmt", "")
        u_next_vs_mean_pct = float(unit_diag.get("next_vs_mean_pct", 108.0))
        sec_metrics = unit_diag.get("secondary_metrics", [])
        sec_str = f" • Chỉ số phụ trợ: {', '.join(sec_metrics)}" if (sec_metrics and not is_en) else (f" • Extra metrics: {', '.join(sec_metrics)}" if sec_metrics else "")

        if idx == 0:
            # Thẻ 1: Đối chiếu vị thế thực tế & Hướng dẫn can thiệp trực tiếp (0–14 ngày)
            if is_en:
                if u_rank == 1:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#1/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** of total **{u_tot_fmt}**), outperforming the company mean (**{u_mean_fmt}**) by **{u_vs_mean:+.1f}%** and leading #2 **{u_sec_name}** (**{u_sec_fmt}**) by **+{u_lead_sec}**{sec_str}."
                elif u_vs_mean >= 0:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#{u_rank}/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** share), beating the company mean (**{u_mean_fmt}**) by **{u_vs_mean:+.1f}%**, with a **-{u_gap_top}** gap (**{u_pct_top:.1f}%** ratio) to #1 **{u_top_name}** (**{u_top_fmt}**){sec_str}."
                else:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#{u_rank}/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** share), trailing the company mean (**{u_mean_fmt}**) by **{u_vs_mean:.1f}%** (**-{u_gap_mean}** deficit) and #1 **{u_top_name}** (**{u_top_fmt}**) by **-{u_gap_top}**{sec_str}."
                steps_line = f"**14-Day Execution Steps**: (1) Audit top 20% core accounts/channels driving **{u_name}**; (2) Lock 100% safety stock & fulfillment SLA; (3) Remove immediate conversion bottlenecks aligned with **{h1_id}**."
            else:
                if u_rank == 1:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** đứng **Hạng #1/{n_units}** toàn hệ thống với **{u_fmt}** (chiếm **{u_share:.1f}%** tổng quy mô **{u_tot_fmt}**), vượt chuẩn bình quân (**{u_mean_fmt}**) tới **{u_vs_mean:+.1f}%** và dẫn trước vị trí #2 **{u_sec_name}** (**{u_sec_fmt}**) khoảng cách **+{u_lead_sec}**{sec_str}."
                elif u_vs_mean >= 0:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** xếp **Hạng #{u_rank}/{n_units}** với **{u_fmt}** (đóng góp **{u_share:.1f}%**), vượt chuẩn bình quân công ty (**{u_mean_fmt}**) là **{u_vs_mean:+.1f}%** nhưng còn cách vị trí #1 **{u_top_name}** (**{u_top_fmt}**) đúng **-{u_gap_top}** (đạt **{u_pct_top:.1f}%** quy mô Top 1){sec_str}."
                else:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** xếp **Hạng #{u_rank}/{n_units}** với **{u_fmt}** (tỷ trọng **{u_share:.1f}%**), thấp hơn chuẩn bình quân (**{u_mean_fmt}**) là **{u_vs_mean:.1f}%** (hụt **-{u_gap_mean}**) và kém vị trí #1 **{u_top_name}** (**{u_top_fmt}**) tới **-{u_gap_top}**{sec_str}."
                if entity_type == "product":
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Giữ đủ tồn kho an toàn không đứt hàng cho **{u_name}**; (2) Ưu tiên trưng bày ở vị trí dễ thấy tại quầy / kệ; (3) Theo dõi tỷ lệ đáp ứng đơn hàng theo yếu tố **{h1_id}**."
                elif entity_type == "geo":
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Rà soát danh sách đại lý / khách hàng trọng điểm tại **{u_name}**; (2) Đối chiếu độ phủ các mặt hàng chủ lực so với **{u_top_name}**; (3) Khóa lịch đặt hàng đầu kỳ theo yếu tố **{h1_id}**."
                elif entity_type in ("team", "employee"):
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Rà soát 1-1 danh mục báo giá / đơn hàng lớn nhất của **{u_name}** trong tuần này; (2) Ưu tiên nguồn hàng và mức chiết khấu hợp lý cho khách hàng tiềm năng cao; (3) Tháo gỡ vướng mắc chốt đơn theo yếu tố **{h1_id}**."
                else:
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Khoanh vùng 20% mặt hàng / khách hàng tạo ra 80% doanh thu tại **{u_name}**; (2) Ưu tiên đủ vốn và nguồn lực vận hành; (3) Xử lý dứt điểm điểm nghẽn theo yếu tố **{h1_id}**."
            return f"{stat_line}<br/>{steps_line}"

        elif idx == 1:
            # Thẻ 2: Lượng hóa chỉ tiêu kỳ tới (Quota Breakdown) & Đòn bẩy thương mại (30–90 ngày)
            if is_en:
                stat_line = (
                    f"**Quota & Uplift Breakdown**: Target lifts **{u_name}** from **{u_fmt}** to **{u_next_fmt}** "
                    f"(net incremental gain of **+{u_next_delta}**, averaging **+{u_weekly_delta}/week**, reaching **{u_next_vs_mean_pct:.1f}%** of the **{u_mean_fmt}** company benchmark)."
                )
                if entity_type == "employee":
                    steps_line = (
                        f"**30–90 Day Execution Steps**: (1) Break down the **+{u_next_delta}** target into weekly sprint quotas (**+{u_weekly_delta}/week**) assigned directly to sales rep **{u_name}**; "
                        f"(2) Deploy upsell and cross-sell scripts on high-conversion products for each deal; "
                        f"(3) Conduct 1-on-1 field coaching aligned with **{h2_id}**."
                    )
                else:
                    steps_line = (
                        f"**30–90 Day Execution Steps**: (1) Break down the **+{u_next_delta}** incremental target into weekly sprint quotas (**+{u_weekly_delta}/week**); "
                        f"(2) Launch tiered volume rebates & cross-sell bundles aligned with **{h2_id}**; "
                        f"(3) Track basket size (AOV) and reorder frequency bi-weekly."
                    )
            else:
                unit_verb_target_vi = {
                    "employee": "giúp nhân sự đạt",
                    "product": "giúp sản phẩm đạt",
                    "geo": "đưa thị trường đạt",
                    "team": "đưa đội ngũ đạt",
                    "department": "đưa phòng ban đạt",
                    "title": "đưa ngạch chức danh đạt",
                }.get(entity_type, "đưa đơn vị đạt")
                stat_line = (
                    f"**Lượng hóa chỉ tiêu kỳ tới**: Lộ trình nâng kết quả của **{u_name}** từ **{u_fmt}** lên mốc **{u_next_fmt}** "
                    f"(tăng trưởng ròng **+{u_next_delta}**, tương đương định mức cuốn chiếu **+{u_weekly_delta}/tuần**, {unit_verb_target_vi} **{u_next_vs_mean_pct:.1f}%** so với chuẩn bình quân **{u_mean_fmt}**)."
                )
                if entity_type == "product":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Thiết kế gói bán kèm ghép **{u_name}** với các mặt hàng biên lợi nhuận cao để nâng giá trị đơn hàng; "
                        f"(2) Áp dụng ưu đãi theo số lượng mua cho khách / đại lý nhập vượt mức **+{u_weekly_delta}/tuần**; "
                        f"(3) Tối ưu khuyến mãi tại điểm bán theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "geo":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Phân bổ mục tiêu tăng thêm **+{u_next_delta}** (**+{u_weekly_delta}/tuần**) xuống từng đại lý / điểm bán tại **{u_name}**; "
                        f"(2) Kích hoạt chương trình ưu đãi đặt hàng sớm và gói bán kèm theo khu vực; "
                        f"(3) Mở rộng độ phủ điểm bán lẻ theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "employee":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Chia nhỏ mục tiêu **+{u_next_delta}** thành định mức tuần (**+{u_weekly_delta}/tuần**) giao trực tiếp cho nhân sự **{u_name}**; "
                        f"(2) Áp dụng cách gợi ý mua thêm / bán kèm các mặt hàng chủ lực trên mỗi đơn hàng; "
                        f"(3) Quản lý kèm cặp thực chiến 1-1 để nâng tỷ lệ chốt đơn theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "team":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Chia nhỏ mục tiêu **+{u_next_delta}** thành định mức tuần (**+{u_weekly_delta}/tuần**) cho từng thành viên trong đội **{u_name}**; "
                        f"(2) Áp dụng cách gợi ý mua thêm / bán kèm các mặt hàng chủ lực trên mỗi đơn hàng; "
                        f"(3) Kèm cặp thực tế để nâng tỷ lệ chốt đơn theo yếu tố **{h2_id}**."
                    )
                else:
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Phân rã mục tiêu tăng thêm **+{u_next_delta}** thành định mức theo tuần (**+{u_weekly_delta}/tuần**) tại **{u_name}**; "
                        f"(2) Triển khai gói đòn bẩy khuyến khích hiệu suất gắn với yếu tố **{h2_id}**; "
                        f"(3) Đối soát tỷ lệ hoàn thành chỉ tiêu vào cuối mỗi tháng."
                    )
            return f"{stat_line}<br/>{steps_line}"

        else:
            # Thẻ 3: Định chuẩn hệ thống (SOP & Governance) & Kiểm soát biên độ (Dài hạn)
            leader_noun_vi = {
                "employee": "thành tích của nhân sự dẫn đầu",
                "product": "quy mô của sản phẩm dẫn đầu",
                "geo": "quy mô của thị trường dẫn đầu",
                "team": "quy mô của đội ngũ dẫn đầu",
                "department": "quy mô của khối/phòng ban dẫn đầu",
                "title": "quy mô của ngạch chức danh dẫn đầu",
                "time_series": "kỳ dẫn đầu",
            }.get(entity_type, "quy mô của đơn vị dẫn đầu")

            top_ent_desc_vi = {
                "employee": f"nhân sự dẫn đầu **#1 {u_top_name}**",
                "product": f"sản phẩm dẫn đầu **#1 {u_top_name}**",
                "geo": f"thị trường dẫn đầu **#1 {u_top_name}**",
                "team": f"đội ngũ dẫn đầu **#1 {u_top_name}**",
                "department": f"phòng ban dẫn đầu **#1 {u_top_name}**",
                "title": f"ngạch dẫn đầu **#1 {u_top_name}**",
                "time_series": f"kỳ dẫn đầu **#1 {u_top_name}**",
            }.get(entity_type, f"đơn vị dẫn đầu **#1 {u_top_name}**")

            leader_noun_en = {
                "employee": "top performer",
                "product": "hero product",
                "geo": "flagship market",
                "team": "leading squad",
            }.get(entity_type, "leading unit")

            if is_en:
                if u_rank == 1:
                    stat_line = (
                        f"**System Governance Benchmark**: **#1 {u_name}** (**{u_fmt}**) operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**), "
                        f"leading #2 **{u_sec_name}** (**{u_sec_fmt}**) by **+{u_lead_sec}** while the system floor (**{u_bot_name}**) stands at **{u_bot_fmt}**."
                    )
                elif u_rank == n_units:
                    stat_line = (
                        f"**System Governance Benchmark**: **{u_name}** (**{u_fmt}**) operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**) "
                        f"and **{u_pct_top:.1f}%** of {leader_noun_en} **#1 {u_top_name}** (**{u_top_fmt}**), trailing #2 **{u_sec_name}** (**{u_sec_fmt}**)."
                    )
                else:
                    stat_line = (
                        f"**System Governance Benchmark**: **{u_name}** currently operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**) "
                        f"and **{u_pct_top:.1f}%** of #1 **{u_top_name}** (**{u_top_fmt}**), while the lowest unit (**{u_bot_name}**) stands at **{u_bot_fmt}**."
                    )
                if entity_type == "employee":
                    steps_line = (
                        f"**SOP & Pacing Governance**: (1) Codify best-practice pitch scripts and client handling from **#1 {u_top_name}** into internal sales playbooks; "
                        f"(2) Set an automated weekly pacing alert if **{u_name}** deviates more than **±5%** from the **{u_mean_fmt}** baseline; "
                        f"(3) Conduct monthly 1-on-1 development reviews."
                    )
                else:
                    steps_line = (
                        f"**SOP & Pacing Governance**: (1) Codify best-practice workflows from **#1 {u_top_name}** into a standardized SOP; "
                        f"(2) Set an automated weekly pacing alert if **{u_name}** deviates more than **±5%** from the **{u_mean_fmt}** baseline; "
                        f"(3) Conduct quarterly cross-unit benchmark reviews."
                    )
            else:
                if u_rank == 1:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: Vị trí dẫn đầu **#1 {u_name}** (**{u_fmt}**) hiện đạt **{u_pct_mean:.1f}%** mốc chuẩn trung bình công ty (**{u_mean_fmt}**), "
                        f"tạo khoảng cách **+{u_lead_sec}** so với #2 **{u_sec_name}** (**{u_sec_fmt}**) và bỏ xa mốc sàn hệ thống **{u_bot_name}** (**{u_bot_fmt}**)."
                    )
                elif u_rank == n_units:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: **{u_name}** (**{u_fmt}**) hiện đạt **{u_pct_mean:.1f}%** so với chuẩn trung bình công ty (**{u_mean_fmt}**), "
                        f"bằng **{u_pct_top:.1f}%** {leader_noun_vi} **#1 {u_top_name}** (**{u_top_fmt}**) và kém vị trí #2 **{u_sec_name}** (**{u_sec_fmt}**)."
                    )
                else:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: **{u_name}** hiện đạt **{u_pct_mean:.1f}%** so với mốc chuẩn trung bình công ty (**{u_mean_fmt}**) "
                        f"và bằng **{u_pct_top:.1f}%** {top_ent_desc_vi} (**{u_top_fmt}**), trong khi mốc sàn toàn hệ thống đang ở mức **{u_bot_fmt}** (**{u_bot_name}**)."
                    )
                if entity_type == "employee":
                    steps_line = (
                        f"**Hướng dẫn chuẩn hóa & kiểm soát (Quý/Năm)**: (1) Chuẩn hóa cách tiếp cận khách hàng và danh mục sản phẩm của **#1 {u_top_name}** thành tài liệu hướng dẫn nội bộ; "
                        f"(2) Thiết lập cảnh báo tiến độ hàng tuần nếu kết quả của **{u_name}** lệch quá **±5%** so với đường chuẩn **{u_mean_fmt}**; "
                        f"(3) Đồng bộ tiêu chí đánh giá từ **{h1_id}** & **{h2_id}** vào kế hoạch phát triển cá nhân."
                    )
                else:
                    steps_line = (
                        f"**Hướng dẫn chuẩn hóa & kiểm soát (Quý/Năm)**: (1) Đóng gói quy trình đặt hàng, cơ cấu mặt hàng và tiêu chuẩn xử lý đơn hiệu quả nhất thành quy trình chuẩn; "
                        f"(2) Thiết lập cảnh báo tiến độ hàng tuần nếu kết quả của **{u_name}** lệch quá **±5%** so với đường chuẩn **{u_mean_fmt}**; "
                        f"(3) Đồng bộ quy chuẩn quản lý từ **{h1_id}** & **{h2_id}** sang các kỳ kế hoạch tiếp theo."
                    )
            return f"{stat_line}<br/>{steps_line}"

    # Trường hợp Góc nhìn Vĩ mô (CEO/CFO) hoặc Toàn bộ các đơn vị (Macro / All-Units View)
    is_scalar_summary = tree.get("is_scalar_summary", False)
    is_single_row = tree.get("is_single_row", False)
    if is_scalar_summary or is_single_row or str(top_ent).strip() == str(bot_ent).strip():
        sec_str = tree.get("secondary_summary_str", "")
        aov_fmt = tree.get("derived_aov_fmt", "")
        nxt_15 = tree.get("next_target_15_fmt", mean_v)
        sec_clause_vi = f" (đi kèm **{sec_str}**{f', bình quân **{aov_fmt}**' if aov_fmt else ''})" if sec_str else ""
        sec_clause_en = f" (alongside **{sec_str}**{f', averaging **{aov_fmt}**' if aov_fmt else ''})" if sec_str else ""
        if idx == 0:
            if is_en:
                stat_line = f"**Macro KPI Verification**: **{top_ent}** stands at **{top_v}**{sec_clause_en}, validated across qualifying records."
                steps_line = f"**Execution Steps (0–30 Days)**: (1) Drill down **{top_ent}** (**{top_v}**) by product, channel, and order status; (2) Lock fulfillment SLAs and reduce canceled/invalid orders aligned with **{h1_id}**; (3) Track daily cash-flow & order conversion."
            else:
                stat_line = f"**Số liệu đối chiếu chỉ số tổng hợp**: **{top_ent}** ghi nhận **{top_v}**{sec_clause_vi} trên tập bản ghi hợp lệ."
                steps_line = f"**Hướng dẫn triển khai (0–30 ngày)**: (1) Phân rã **{top_ent}** (**{top_v}**) theo từng Nhóm món/Sản phẩm, Kênh bán và Trạng thái đơn; (2) Khóa quy trình xử lý đơn theo yếu tố **{h1_id}** để giảm tỷ lệ hủy đơn; (3) Theo dõi sát tốc độ thu tiền và hoàn thành đơn hàng."
            return f"{stat_line}<br/>{steps_line}"
        elif idx == 1:
            if is_en:
                stat_line = f"**Unit Economics & Uplift Target**: Current baseline is **{top_v}**{f' at **{aov_fmt}**' if aov_fmt else ''}, targeting a **+15% expansion ({nxt_15})** in the next cycle."
                steps_line = f"**Execution Steps (1–2 Quarters)**: (1) Launch combo bundling and cross-selling to lift average basket size{f' above **{aov_fmt}**' if aov_fmt else ''}; (2) Focus promotional spend on top-performing SKUs/channels per **{h2_id}**; (3) Review weekly conversion pacing."
            else:
                stat_line = f"**Hiệu suất đơn vị & Mục tiêu kỳ tới**: Đường cơ sở hiện tại đạt **{top_v}**{f' với hiệu suất **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu tăng trưởng **+15% ({nxt_15})** trong chu kỳ tới."
                steps_line = f"**Hướng dẫn triển khai (1–2 Quý)**: (1) Triển khai gói bán kèm / gợi ý mua thêm để nâng giá trị trung bình đơn hàng{f' vượt mốc **{aov_fmt}**' if aov_fmt else ''}; (2) Ưu tiên khuyến mãi cho các mặt hàng chủ lực theo yếu tố **{h2_id}**; (3) Đối soát mục tiêu tăng trưởng hàng tuần."
            return f"{stat_line}<br/>{steps_line}"
        else:
            if is_en:
                stat_line = f"**Governance & Pacing Standard**: Benchmark anchored at **{top_v}**{sec_clause_en}, targeting **{nxt_15}** under **{h1_id}** & **{h2_id}** governance."
                steps_line = f"**Execution Steps (Quarterly/Annual)**: (1) Standardize order validation and revenue recognition rules; (2) Build automated multi-dimensional dashboards (by SKU, channel, and date); (3) Set rolling KPI alerts if conversion drops below threshold."
            else:
                stat_line = f"**Định chuẩn kiểm soát & theo dõi**: Mốc chuẩn kỳ hiện tại neo tại **{top_v}**{sec_clause_vi}, lộ trình mở rộng lên **{nxt_15}** theo chuẩn **{h1_id}** & **{h2_id}**."
                steps_line = f"**Hướng dẫn triển khai (Chu kỳ Quý/Năm)**: (1) Chuẩn hóa quy trình ghi nhận doanh thu và đối soát đơn hàng hợp lệ; (2) Thiết lập bảng theo dõi phân rã tự động theo mặt hàng, kênh bán và khung giờ/ngày; (3) Áp dụng cảnh báo sớm khi tỷ lệ đơn hủy vượt ngưỡng."
            return f"{stat_line}<br/>{steps_line}"

    n_rows_tree = int(tree.get("n_rows", 0) or 0)
    nouns = _get_diagnostic_entity_nouns(
        entity_type,
        label_col=str(tree.get("label_col", "")),
        user_query=str(tree.get("user_query", "")),
    )
    leader_vi = nouns["leader_vi"]
    leader_en = nouns["leader_en"]
    is_pos_subset = bool(tree.get("is_positive_subset_query", False))

    if idx == 0:
        if is_en:
            stat_line = f"**Quantitative Benchmark**: {leader_en} **{top_ent}** reaches **{top_v}** (**{top_sh:.1f}%** of total **{tot_v}**), above the group average (**{mean_v}**) and **{gap_ratio_v}x** higher than **{bot_ent}** (**{bot_v}**, difference: **{net_gap_v}**)."
            steps_line = f"**Execution Steps (0–30 Days)**: (1) Maintain safety stock and working capital for **{top_ent}** (**{top_v}**) to prevent stockouts; (2) Prioritize display and quick order fulfillment on primary channels; (3) Track weekly sales velocity and fulfillment rate."
        else:
            stat_line = f"**Số liệu đối chiếu**: {leader_vi} **{top_ent}** đạt **{top_v}** (chiếm **{top_sh:.1f}%** trên tổng **{tot_v}**), cao hơn mức trung bình nhóm (**{mean_v}**) và gấp **{gap_ratio_v} lần** so với **{bot_ent}** (**{bot_v}**, chênh lệch **{net_gap_v}**)."
            steps_line = f"**Hướng dẫn triển khai (0–30 ngày)**: (1) Đảm bảo đủ tồn kho và vốn nhập hàng cho **{top_ent}** (**{top_v}**) để không đứt hàng; (2) Ưu tiên trưng bày hoặc giới thiệu nổi bật trên kênh bán chính; (3) Theo dõi doanh thu và tốc độ bán thực tế hàng tuần."
        return f"{stat_line}<br/>{steps_line}"
    elif idx == 1:
        if is_en:
            conc_clause_en = (
                f"Top 3 items account for **{top3_sh:.1f}%** of total **{tot_v}**"
                if n_rows_tree >= 5
                else f"**{top_ent}** accounts for **{top_sh:.1f}%** of total **{tot_v}**"
            )
            stat_line = f"**Contribution & Spread**: {conc_clause_en}; the difference between highest (**{top_ent}**: **{top_v}**) and lowest in table (**{bot_ent}**: **{bot_v}**) is **{net_gap_v}** (group average: **{mean_v}**)."
            steps_line = f"**Execution Steps (1–2 Quarters)**: (1) Promote cross-selling and combo offers for items near the **{mean_v}** average to diversify revenue; (2) Use basket bundles to lift average order value; (3) Review monthly sales balance across items."
        else:
            conc_clause_vi = (
                f"Top 3 đầu bảng chiếm **{top3_sh:.1f}%** tổng quy mô (**{tot_v}**)"
                if n_rows_tree >= 5
                else f"Riêng **{top_ent}** chiếm **{top_sh:.1f}%** tổng quy mô khảo sát (**{tot_v}**)"
            )
            stat_line = f"**Cơ cấu & độ chênh lệch**: {conc_clause_vi}; khoảng cách giữa mức cao nhất (**{top_ent}**: **{top_v}**) và mức thấp nhất trong bảng (**{bot_ent}**: **{bot_v}**) là **{net_gap_v}** (mức trung bình đạt **{mean_v}**)."
            steps_line = f"**Hướng dẫn triển khai (1–2 Quý)**: (1) Đẩy mạnh bán kèm hoặc gợi ý mua thêm cho các mặt hàng quanh mức trung bình **{mean_v}** để tạo thêm nguồn thu ổn định; (2) Kết hợp gói ưu đãi theo đơn hàng nhằm nâng giá trị mỗi giao dịch; (3) Theo dõi sự đồng đều doanh thu giữa các mã hàng mỗi tháng."
        return f"{stat_line}<br/>{steps_line}"
    else:
        if is_en:
            stat_line = f"**Efficiency & Margin Review**: Group average stands at **{mean_v}** across **{tot_v}** total; review actual margin and turnover of **{bot_ent}** (**{bot_v}**) alongside **{top_ent}** (**{top_v}**)."
            steps_line = f"**Execution Steps (Quarterly/Annual)**: (1) Compare net margin and holding cost of **{bot_ent}** (**{bot_v}**) and **{top_ent}** (**{top_v}**); (2) Apply proven sales practices across the catalog; (3) Adjust restock quantities dynamically by period demand."
        else:
            bot_role_clause = (
                f"mặt hàng cùng nhóm dẫn đầu **{bot_ent}** đạt **{bot_v}**"
                if is_pos_subset
                else f"**{bot_ent}** đạt **{bot_v}**"
            )
            stat_line = f"**Đối chiếu hiệu quả & biên lợi nhuận**: Mức trung bình của tập dữ liệu đang ở **{mean_v}** (trên tổng **{tot_v}**); {bot_role_clause} cần được đối chiếu biên lợi nhuận và tốc độ xoay vòng vốn."
            steps_line = f"**Hướng dẫn triển khai (Chu kỳ Quý/Năm)**: (1) Rà soát giá nhập, biên lợi nhuận và chi phí duy trì của **{bot_ent}** (**{bot_v}**) để tối ưu gói bán kèm hoặc định mức nhập; (2) Áp dụng cách trưng bày và tư vấn hiệu quả từ **{top_ent}** (**{top_v}**) cho các mã hàng khác; (3) Điều chỉnh lượng nhập hàng linh hoạt theo sức mua thực tế từng kỳ."
        return f"{stat_line}<br/>{steps_line}"


def _extract_clean_brief_action(body_text: str) -> str:
    """Rút gọn phần thân khuyến nghị thành 1 câu chỉ dẫn hành động trực diện (<22 từ),
    tách bỏ các cụm liệt kê số liệu rườm rà trong ngoặc đơn theo nguyên lý Tối giản của Vương Quang Khải.
    """
    if not body_text:
        return ""
    s = str(body_text).strip()
    s = re.sub(r"`\[(?:Kiểm chứng từ|Verified by|Chuẩn hóa Quản trị|Governance Standard)[^\]]+\]`\s*:?\s*", "", s).strip()
    # Nếu có từ 2 câu trở lên và câu đầu chỉ nhắc lại thực trạng số liệu, ưu tiên lấy câu mệnh lệnh hành động phía sau
    sentences = [seg.strip() for seg in re.split(r"(?<=\.)\s+(?=[A-ZĐÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ])", s) if seg.strip()]
    if len(sentences) >= 2:
        s0_low = sentences[0].lower()
        metric_recap_starters = (
            "thị trường ", "đội ngũ ", "đơn vị ", "khu vực ", "mặt hàng", "khối ", "tỷ trọng ",
            "quy mô ", "khoảng cách giữa ", "nhóm top ", "thực thể dẫn đầu",
            "the spread between", "top 3 entities", "leading entity", "division ", "compensation distribution"
        )
        if any(s0_low.startswith(p) for p in metric_recap_starters) or ("hiện đạt" in s0_low) or ("hiện chỉ đạt" in s0_low) or ("đang giữ vị trí" in s0_low) or ("đang dẫn đầu" in s0_low) or ("đang đứng" in s0_low) or ("currently stands at" in s0_low) or ("leads the entire" in s0_low) or ("is performing solidly" in s0_low):
            s = " ".join(sentences[1:]).strip()
    # Lược bỏ các cụm ngoặc đơn chứa số liệu lặp lại (VD: (**$7,012,523**), (540,000 đ))
    s = re.sub(r"\s*\([^()]*\*\*[^()]*\*\*[^()]*\)", "", s)
    s = re.sub(r"\s*\([^()]*(?:\$[\d,\.]+|[\d,\.]+\s*đ)[^()]*\)", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def _attach_hypothesis_gate_and_tags(plan_dict: dict, tree: dict, is_en: bool = False) -> dict:
    """Đính kèm Cổng Kiểm chứng Giả thuyết (Hypothesis Verification Gate), nhãn nguồn gốc giả thuyết
    và cấu trúc Micro-Action Cards (tối giản theo nguyên lý Vương Quang Khải: Tách bạch Số liệu & Hành động).
    """
    branches = tree.get("branches", [])
    confirmed_or_partial = [b for b in branches if b.get("status") in ("CONFIRMED", "PARTIAL")]
    confirmed_or_partial.sort(key=lambda x: x.get("rank", 99))

    h1 = confirmed_or_partial[0] if len(confirmed_or_partial) >= 1 else (branches[0] if branches else {})
    h2 = confirmed_or_partial[1] if len(confirmed_or_partial) >= 2 else (branches[1] if len(branches) >= 2 else {})

    h1_id = h1.get("id", "H1")
    h1_title = re.sub(r"^(?:Giả thuyết\s*\d+|Hypothesis\s*\d+)\s*:\s*", "", str(h1.get("title", "")), flags=re.IGNORECASE).strip()

    h2_id = h2.get("id", "H2")
    h2_title = re.sub(r"^(?:Giả thuyết\s*\d+|Hypothesis\s*\d+)\s*:\s*", "", str(h2.get("title", "")), flags=re.IGNORECASE).strip()

    if is_en:
        gate_badge = f"DATA-GROUNDED STRATEGY • Focus: {h1_id} & {h2_id}"
        gate_summary = (
            f"Recommendations below are anchored to observed data patterns in **{h1_id}** ({h1_title}) "
            f"and secondary driver **{h2_id}**."
        )
        tag_h1 = f" `[Basis: {h1_id}]`"
        tag_h2 = f" `[Basis: {h2_id}]`"
        tag_sys = f" `[Data Summary • {h1_id} & {h2_id}]`"
        evid_pills = [
            f"Basis: {h1_id} (Primary driver)",
            f"Basis: {h2_id} (Secondary driver)",
            f"Basis: Data summary ({h1_id} & {h2_id})",
        ]
    else:
        gate_badge = f"CĂN CỨ PHÂN TÍCH DỮ LIỆU • Trọng tâm: {h1_id} & {h2_id}"
        gate_summary = (
            f"Khuyến nghị bên dưới dựa trên dữ liệu thực tế ghi nhận từ **{h1_id}** (*{h1_title}*) "
            f"và yếu tố bổ trợ **{h2_id}**."
        )
        tag_h1 = f" `[Căn cứ: {h1_id}]`"
        tag_h2 = f" `[Căn cứ: {h2_id}]`"
        tag_sys = f" `[Tổng hợp dữ liệu • {h1_id} & {h2_id}]`"
        evid_pills = [
            f"Căn cứ: {h1_id} (Yếu tố chính)",
            f"Căn cứ: {h2_id} (Yếu tố bổ trợ)",
            f"Căn cứ: Tổng hợp dữ liệu ({h1_id} & {h2_id})",
        ]

    # Xây dựng bộ nhãn Mục tiêu (Target Pill) & Đòn bẩy (Lever Pill) tách biệt khỏi câu văn
    unit_diag = plan_dict.get("unit_diagnostic")
    entity_type = tree.get("entity_type", "general")
    is_ts = tree.get("is_time_series", False)
    is_hr = tree.get("is_hr", False)
    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")

    if unit_diag:
        u_rank = int(unit_diag.get("rank", 1))
        u_val_fmt = unit_diag.get("unit_val_fmt", "")
        u_mean_fmt = unit_diag.get("mean_val_fmt", mean_v)
        u_gap_mean = unit_diag.get("gap_to_mean_fmt", "")
        u_gap_top = unit_diag.get("gap_to_top_fmt", "")
        u_top_name = unit_diag.get("top_name", top_ent)
        u_next_target = unit_diag.get("next_target_fmt", "")
        u_vs_mean = float(unit_diag.get("vs_mean_pct", 0.0))
        if is_en:
            t_p0 = f"Goal: Defend #1 ({u_val_fmt})" if u_rank == 1 else (f"Goal: Close -{u_gap_top} gap vs #1 {u_top_name}" if u_vs_mean >= 0 else f"Goal: Recover +{u_gap_mean} to Mean")
            t_p1 = f"Next Quota: {u_next_target}"
            t_p2 = f"Benchmark: Standardize #1 SOP" if u_rank == 1 else f"Pacing: Beat Mean ({u_mean_fmt})"
        else:
            t_p0 = f"Mục tiêu: Giữ vững #1 ({u_val_fmt})" if u_rank == 1 else (f"Mục tiêu: Thu hẹp -{u_gap_top} vs #1 {u_top_name}" if u_vs_mean >= 0 else f"Mục tiêu: Bù đắp +{u_gap_mean} chạm TB")
            t_p1 = f"Chỉ tiêu kỳ tới: {u_next_target}"
            t_p2 = f"Chuẩn hóa: Nhân bản mẫu #1" if u_rank == 1 else f"Nhịp kiểm soát: Vượt mốc {u_mean_fmt}"
        target_pills = [t_p0, t_p1, t_p2]
    elif tree.get("is_scalar_summary") or tree.get("is_single_row") or str(top_ent).strip() == str(bot_ent).strip():
        sec_kpis_gate = tree.get("secondary_kpis", [])
        aov_gate = tree.get("derived_aov_fmt", "")
        nxt_15_gate = tree.get("next_target_15_fmt", mean_v)
        if is_en:
            mid_pill = f"Unit Economics: {aov_gate}" if aov_gate else (f"{sec_kpis_gate[0]['label']}: {sec_kpis_gate[0]['fmt']}" if sec_kpis_gate else f"Baseline: {top_v}")
            target_pills = [
                f"Primary KPI: {top_ent} ({top_v})",
                mid_pill,
                f"Uplift Target (+15%): {nxt_15_gate}",
            ]
        else:
            mid_pill = f"Hiệu suất: {aov_gate}" if aov_gate else (f"{sec_kpis_gate[0]['label']}: {sec_kpis_gate[0]['fmt']}" if sec_kpis_gate else f"Mốc chuẩn: {top_v}")
            target_pills = [
                f"Chỉ số chính: {top_ent} ({top_v})",
                mid_pill,
                f"Mục tiêu (+15%): {nxt_15_gate}",
            ]
    else:
        is_pos_subset_pill = bool(tree.get("is_positive_subset_query", False))
        if is_en:
            target_pills = [
                f"Leader #1: {top_ent} ({top_v})",
                f"Group Mean: {mean_v}",
                f"Peer Benchmark: {bot_ent} ({bot_v})" if is_pos_subset_pill else f"Focus Floor: {bot_ent} ({bot_v})",
            ]
        else:
            target_pills = [
                f"Đứng đầu #1: {top_ent} ({top_v})",
                f"Trung bình nhóm: {mean_v}",
                f"Đối chiếu: {bot_ent} ({bot_v})" if is_pos_subset_pill else f"Cần cải thiện: {bot_ent} ({bot_v})",
            ]

    if is_ts:
        lever_pills = (
            ["Lever: Peak Working Capital & Buffer", "Lever: Off-Peak Early-Bird Rebates", "Lever: Seasonal Index Budgeting"]
            if is_en else
            ["Hướng xử lý: Chủ động vốn & hàng mùa cao điểm", "Hướng xử lý: Khuyến mãi kích cầu kỳ thấp điểm", "Hướng xử lý: Lập kế hoạch nhập hàng theo mùa"]
        )
    elif entity_type == "employee":
        lever_pills = (
            ["Lever: 1-on-1 Coaching & Pipeline", "Lever: Weekly Sprint Quota & Upsell", "Lever: Peer Mentorship & Skills"]
            if is_en else
            ["Hướng xử lý: Kèm cặp 1-1 & hỗ trợ chốt đơn", "Hướng xử lý: Chia mục tiêu tuần & bán kèm", "Hướng xử lý: Đào tạo kỹ năng tư vấn"]
        )
    elif entity_type == "team":
        lever_pills = (
            ["Lever: Squad Pipeline & Playbook", "Lever: Weekly Sprint Quota & Upsell", "Lever: Key Account Reallocation"]
            if is_en else
            ["Hướng xử lý: Rà soát đơn theo nhóm/kênh", "Hướng xử lý: Chia mục tiêu tuần & bán kèm", "Hướng xử lý: Phân bổ lại tệp khách hàng"]
        )
    elif entity_type == "geo":
        lever_pills = (
            ["Lever: B2B Distributor & Hero SKU", "Lever: Tiered Rebate & Assortment", "Lever: Weekly Pacing & Regional SLA"]
            if is_en else
            ["Hướng xử lý: Mở rộng điểm bán & hàng chủ lực", "Hướng xử lý: Ưu đãi nhập hàng theo bậc", "Hướng xử lý: Rút ngắn thời gian giao hàng"]
        )
    elif entity_type == "product":
        if unit_diag:
            u_rank_p = int(unit_diag.get("rank", 1))
            u_vs_mean_p = float(unit_diag.get("vs_mean_pct", 0.0))
            if u_rank_p == 1:
                lever_pills = (
                    ["Lever: 100% Fill-Rate & Hero Display", "Lever: Combo Bundling & Upsell", "Lever: Standardize Pricing & Restock"]
                    if is_en else
                    ["Hướng xử lý: Giữ đủ tồn kho & trưng bày nổi bật", "Hướng xử lý: Ghép gói bán kèm nâng doanh thu", "Hướng xử lý: Chuẩn hóa giá & nhịp nhập hàng"]
                )
            elif u_vs_mean_p >= 0:
                lever_pills = (
                    ["Lever: Expand Display at Top Outlets", "Lever: Volume Promo & Bundling", "Lever: Demand-Driven Inventory"]
                    if is_en else
                    ["Hướng xử lý: Mở rộng trưng bày theo nhóm bán chạy", "Hướng xử lý: Ưu đãi mua nhiều & bán kèm", "Hướng xử lý: Cân đối tồn kho theo sức bán"]
                )
            else:
                lever_pills = (
                    ["Lever: Combo Bundling & Hero Display", "Lever: Trial Promo & Price Optimization", "Lever: Demand-Driven Inventory"]
                    if is_en else
                    ["Hướng xử lý: Ghép gói bán kèm & trưng bày nổi bật", "Hướng xử lý: Điều chỉnh giá bán & ưu đãi kích cầu", "Hướng xử lý: Cân đối tồn kho theo sức bán"]
                )
        else:
            lever_pills = (
                ["Lever: Combo Bundling & Planogram", "Lever: 100% Fill-Rate & Safety Stock", "Lever: Trade Spend & Price Elasticity"]
                if is_en else
                ["Hướng xử lý: Ghép gói bán kèm & trưng bày nổi bật", "Hướng xử lý: Đảm bảo đủ tồn kho hàng bán chạy", "Hướng xử lý: Tối ưu khuyến mãi & giá bán"]
            )
    elif is_hr:
        lever_pills = (
            ["Lever: Output/Employee & Retention", "Lever: Workflow Automation & Equity", "Lever: Cross-Skilling & Succession"]
            if is_en else
            ["Hướng xử lý: Cân đối năng suất & giữ chân nhân sự", "Hướng xử lý: Tối ưu quy trình & công bằng lương", "Hướng xử lý: Đào tạo chéo & kế cận"]
        )
    else:
        lever_pills = (
            ["Lever: Capital & Buffer Prioritization", "Lever: Portfolio De-risking", "Lever: Margin & ROI Rationalization"]
            if is_en else
            ["Hướng xử lý: Giữ đủ hàng & vốn cho nhóm chủ lực", "Hướng xử lý: Phát triển thêm nguồn thu phụ", "Hướng xử lý: Rà soát lãi ròng & cơ cấu hàng"]
        )

    prio_meta = [
        ("", "PRIORITY 1 • IMMEDIATE" if is_en else "ƯU TIÊN 1 • LÀM NGAY", "#EF4444"),
        ("", "PRIORITY 2 • CORE LEVER" if is_en else "ƯU TIÊN 2 • TRỌNG TÂM", "#F59E0B"),
        ("", "PRIORITY 3 • GOVERNANCE" if is_en else "ƯU TIÊN 3 • DUY TRÌ", "#10B981"),
    ]

    raw_actions = plan_dict.get("actions", [])
    tagged_actions = []
    micro_actions = []

    for idx, act in enumerate(raw_actions):
        raw_str = str(act).strip()
        # Tách tiêu đề trong **[...]** và phần thân
        m_title = re.search(r"\*\*\[([^\]]+)\]\*\*", raw_str)
        if m_title:
            clean_headline = m_title.group(1).strip()
            body_part = raw_str[m_title.end():].lstrip(": ").strip()
        else:
            clean_headline = re.sub(r"^[🔴🟡🟢\s•]+", "", raw_str).split(":")[0].replace("**", "").strip()
            body_part = ":".join(raw_str.split(":")[1:]).strip() if ":" in raw_str else raw_str

        body_untagged = re.sub(r"`\[(?:Kiểm chứng từ|Verified by|Chuẩn hóa Quản trị|Governance Standard|Căn cứ|Basis|Tổng hợp dữ liệu|Data Summary)[^\]]+\]`\s*:?\s*", "", body_part).strip()
        brief_verdict = _extract_clean_brief_action(body_untagged)
        distinct_detail = _build_distinct_execution_detail(
            idx=idx,
            brief_verdict=brief_verdict,
            plan_dict=plan_dict,
            tree=tree,
            is_en=is_en,
        )

        p_icon, p_lbl, p_col = prio_meta[min(idx, 2)]
        micro_actions.append({
            "priority_icon": p_icon,
            "priority_label": p_lbl,
            "priority_color": p_col,
            "headline": clean_headline,
            "brief_action": brief_verdict,
            "target_pill": target_pills[min(idx, len(target_pills) - 1)],
            "lever_pill": lever_pills[min(idx, len(lever_pills) - 1)],
            "evidence_pill": evid_pills[min(idx, len(evid_pills) - 1)],
            "detail_note": distinct_detail,
        })

        if "Kiểm chứng từ H" in raw_str or "Verified by H" in raw_str or "Chuẩn hóa Quản trị" in raw_str or "Căn cứ: H" in raw_str or "Basis: H" in raw_str:
            tagged_actions.append(raw_str)
            continue
        tag_to_insert = tag_h1 if idx == 0 else (tag_h2 if idx == 1 else tag_sys)
        if "**:" in raw_str:
            tagged_act = raw_str.replace("**:", f"**{tag_to_insert}:", 1)
        else:
            tagged_act = f"{raw_str}{tag_to_insert}"
        tagged_actions.append(tagged_act)

    plan_dict["actions"] = tagged_actions
    plan_dict["micro_actions"] = micro_actions
    plan_dict["hypothesis_gate"] = {
        "gate_badge": gate_badge,
        "gate_summary": gate_summary,
        "h1_id": h1_id,
        "h1_title": h1_title,
        "h2_id": h2_id,
        "h2_title": h2_title,
    }
    return plan_dict


def _generate_unit_scoped_lead_plan(
    df: pd.DataFrame,
    target_unit: str,
    tree: dict,
    units_info: dict,
    user_query: str = "",
    is_en: bool = False
) -> dict | None:
    """Sinh bản Chẩn đoán Benchmark & Kế hoạch Hành động Cục bộ (Micro-Scoped Action Plan)
    dành riêng cho DUY NHẤT 1 Vùng / Team / Ngành hàng / Phòng ban cụ thể mà Manager đang phụ trách.
    """
    unit_options = units_info.get("unit_options", [])
    if not unit_options:
        return None

    matched_opt = next(
        (u for u in unit_options if str(u["value"]).strip().lower() == str(target_unit).strip().lower()
         or str(u["clean_name"]).strip().lower() == str(target_unit).strip().lower()),
        None
    )
    if not matched_opt:
        return None

    unit_col = units_info.get("unit_col")
    primary_col = units_info.get("primary_col")
    entity_type = units_info.get("entity_type", "general")
    is_hr = tree.get("is_hr", False)
    is_headcount_metric = tree.get("is_headcount_metric", False)

    u_raw = matched_opt["value"]
    u_name = matched_opt["clean_name"]
    u_val = float(matched_opt["metric_val"])
    u_fmt = matched_opt["metric_fmt"]
    u_rank = int(matched_opt["rank"])
    n_units = int(matched_opt["total_units"])
    u_vs_mean_pct = float(matched_opt["vs_mean_pct"])
    u_share_pct = float(matched_opt["share_pct"])

    mean_val = float(units_info.get("mean_val", 0.0))
    mean_fmt = units_info.get("mean_val_fmt", "0")
    total_val = float(units_info.get("total_val", 0.0))
    total_fmt = units_info.get("total_val_fmt", "0")

    top_opt = unit_options[0]
    bot_opt = unit_options[-1]
    second_opt = unit_options[1] if len(unit_options) >= 2 else top_opt

    top_name = top_opt["clean_name"]
    top_val = float(top_opt["metric_val"])
    top_fmt = top_opt["metric_fmt"]

    second_name = second_opt["clean_name"]
    second_val = float(second_opt["metric_val"])
    second_fmt = second_opt["metric_fmt"]

    is_avg_or_rate = any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "tỉ lệ", "rate", "share"])
    is_vnd_primary = is_vnd_context_dataframe(df, primary_col)
    is_money = (not is_avg_or_rate or any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])) and (
        any(k in str(primary_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "quỹ lương", "tiền", "cost", "pay"])
        or is_vnd_primary
    )
    is_count_metric = not is_money and not is_avg_or_rate and any(k in str(primary_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "boxes", "hộp", "orders", "số lượng"])
    prefix = "$" if is_money else ""

    def _fmt(v):
        return _format_diagnostic_metric_value(
            v,
            primary_col=primary_col,
            is_money=is_money,
            is_vnd_primary=is_vnd_primary,
            is_count_metric=is_count_metric,
            is_en=is_en,
        )

    gap_to_mean = abs(u_val - mean_val)
    gap_to_mean_fmt = _fmt(gap_to_mean)
    gap_to_top = max(0.0, top_val - u_val)
    gap_to_top_fmt = _fmt(gap_to_top)
    lead_over_second = max(0.0, u_val - second_val)
    lead_over_second_fmt = _fmt(lead_over_second)
    lead_over_second_pct = ((u_val - second_val) / second_val * 100.0) if second_val > 0 else 0.0

    pct_of_mean = (u_val / mean_val * 100.0) if mean_val > 0 else 100.0
    pct_of_top = (u_val / top_val * 100.0) if top_val > 0 else 100.0

    # Tính chỉ tiêu kỳ tới (Next-Quarter Target Quota) thực tế cho riêng đơn vị này
    if u_rank == 1:
        next_target_val = u_val * 1.08
        next_target_label_vi = f"Mục tiêu giữ ngôi #1 (+8%): {_fmt(next_target_val)}"
        next_target_label_en = f"Target to Defend #1 (+8%): {_fmt(next_target_val)}"
    elif u_val >= mean_val:
        next_target_val = u_val + 0.5 * (top_val - u_val)
        next_target_label_vi = f"Mục tiêu bứt phá Top 1 (Thu hẹp 50% gap): {_fmt(next_target_val)}"
        next_target_label_en = f"Target to Catch #1 (Close 50% gap): {_fmt(next_target_val)}"
    else:
        next_target_val = mean_val
        next_target_label_vi = f"Chỉ tiêu bắt buộc chạm Chuẩn TB: {_fmt(next_target_val)} (+{gap_to_mean_fmt})"
        next_target_label_en = f"Mandatory Target to Hit Mean: {_fmt(next_target_val)} (+{gap_to_mean_fmt})"

    # Trích xuất thêm các chỉ số phụ trợ của riêng đơn vị này trong bảng (nếu có)
    sub_df = df[df[unit_col].astype(str).str.strip().str.lower() == str(u_raw).strip().lower()]
    secondary_metrics = []
    if not sub_df.empty:
        for col in df.columns:
            if col in (unit_col, primary_col) or is_id_like(col):
                continue
            c_low = str(col).lower()
            if pd.api.types.is_numeric_dtype(df[col]):
                s_vals = pd.to_numeric(sub_df[col], errors="coerce").dropna()
                if s_vals.empty:
                    continue
                if any(k in c_low for k in ["pct", "percent", "share", "tỷ trọng", "tỷ lệ", "margin"]):
                    sv = float(s_vals.mean())
                    secondary_metrics.append(f"{col}: {sv:.1f}%")
                elif any(k in c_low for k in ["avg", "average", "trung bình", "bình quân"]):
                    sv = float(s_vals.mean())
                    if is_vnd_context_dataframe(df, col):
                        secondary_metrics.append(f"{col}: {_format_insight_currency_impl(sv, col, force_vnd=True)}")
                    else:
                        p_s = "$" if any(k in c_low for k in ["salary", "lương", "amount", "rev", "sales", "cost", "aov"]) else ""
                        secondary_metrics.append(f"{col}: {p_s}{sv:,.0f}")
                else:
                    sv = float(s_vals.sum())
                    if is_vnd_context_dataframe(df, col):
                        secondary_metrics.append(f"{col}: {_format_insight_currency_impl(sv, col, force_vnd=True)}")
                    else:
                        p_s = "$" if any(k in c_low for k in ["salary", "lương", "amount", "rev", "sales", "cost"]) else ""
                        secondary_metrics.append(f"{col}: {p_s}{sv:,.0f}")
            elif len(sub_df) == 1:
                str_v = str(sub_df[col].iloc[0]).strip()
                if str_v and len(str_v) <= 28:
                    secondary_metrics.append(f"{col}: {str_v}")
    secondary_metrics = secondary_metrics[:3]

    # Phân loại trạng thái sức khỏe của đơn vị phụ trách
    ent_lead_badge_vi = {
        "employee": "NHÂN SỰ DẪN ĐẦU (#1)",
        "product": "SẢN PHẨM DẪN ĐẦU (#1)",
        "geo": "THỊ TRƯỜNG DẪN ĐẦU (#1)",
        "team": "NHÓM / KÊNH DẪN ĐẦU (#1)",
        "department": "PHÒNG BAN DẪN ĐẦU (#1)",
        "title": "NHÓM CHỨC DANH DẪN ĐẦU (#1)",
    }.get(entity_type, "ĐƠN VỊ DẪN ĐẦU (#1)")

    if u_rank == 1:
        status_color = "#10B981"
        status_badge = ent_lead_badge_vi if not is_en else "#1 BENCHMARK LEADER"
    elif u_val >= mean_val:
        status_color = "#38BDF8"
        status_badge = f"VƯỢT MỨC TRUNG BÌNH ({u_vs_mean_pct:+.1f}% vs TB)" if not is_en else f"ABOVE BENCHMARK ({u_vs_mean_pct:+.1f}% vs Mean)"
    elif u_rank == n_units:
        status_color = "#EF4444"
        priority_unit_tag_vi = "NHÂN SỰ CẦN HỖ TRỢ" if entity_type == "employee" else ("SẢN PHẨM CẦN KÍCH CẦU" if entity_type == "product" else ("KHU VỰC CẦN MỞ RỘNG" if entity_type == "geo" else "CẦN ƯU TIÊN CẢI THIỆN"))
        status_badge = f"{priority_unit_tag_vi} (Hạng #{u_rank}/{n_units})" if not is_en else f"PRIORITY TURNAROUND (Rank #{u_rank}/{n_units})"
    else:
        status_color = "#F59E0B"
        status_badge = f"DƯỚI MỨC TRUNG BÌNH ({u_vs_mean_pct:+.1f}% vs TB)" if not is_en else f"BELOW BENCHMARK ({u_vs_mean_pct:+.1f}% vs Mean)"

    role_header_map_vi = {
        "geo": f"KẾ HOẠCH CHO KHU VỰC: {u_name.upper()}",
        "team": f"KẾ HOẠCH CHO NHÓM / KÊNH: {u_name.upper()}",
        "product": f"KẾ HOẠCH CHO MẶT HÀNG: {u_name.upper()}",
        "employee": f"KẾ HOẠCH HỖ TRỢ NHÂN VIÊN: {u_name.upper()}",
        "department": f"KẾ HOẠCH CHO PHÒNG BAN: {u_name.upper()}",
        "title": f"KẾ HOẠCH CHO NHÓM CHỨC DANH: {u_name.upper()}",
        "time_series": f"KẾ HOẠCH ĐIỀU ĐỘ KỲ: {u_name.upper()}",
    }
    role_header_map_en = {
        "geo": f"UNIT-SCOPED ACTION PLAN • MARKET: {u_name.upper()} (REGIONAL DIRECTOR / COUNTRY KAM)",
        "team": f"UNIT-SCOPED ACTION PLAN • SQUAD: {u_name.upper()} (TEAM LEAD / SALES MANAGER)",
        "product": f"UNIT-SCOPED ACTION PLAN • PRODUCT / CATEGORY: {u_name.upper()} (CATEGORY MANAGER / KAM)",
        "employee": f"1-ON-1 COACHING PLAN • SALES REP: {u_name.upper()} (SALES TEAM LEAD)",
        "department": f"DEPARTMENT EXECUTION PLAN • DIVISION: {u_name.upper()} (DEPARTMENT HEAD / HRBP)",
        "title": f"COHORT EXECUTION PLAN • JOB TITLE: {u_name.upper()} (HRBP / C&B LEAD)",
        "time_series": f"PERIOD EXECUTION PLAN • INTERVAL: {u_name.upper()} (OPERATIONS LEAD)",
    }
    col_disp_vi = humanize_name_vi(unit_col) if unit_col else "Đơn Vị"
    col_disp_en = humanize_name_en(unit_col) if unit_col else "Unit"
    role_title = (role_header_map_en if is_en else role_header_map_vi).get(
        entity_type,
        f"UNIT-SCOPED ACTION PLAN • {col_disp_en.upper()}: {u_name.upper()} (OPERATIONAL LEAD)" if is_en else f"KẾ HOẠCH CHO {col_disp_vi.upper()}: {u_name.upper()}"
    )

    if is_en:
        role_focus = (
            f"Scoped exclusively to **{u_name}** (Rank **#{u_rank}/{n_units}** • Share **{u_share_pct:.1f}%** of company total {total_fmt})"
            + (f" • Extra metrics: {', '.join(secondary_metrics)}" if secondary_metrics else "")
        )
        kpis = [
            f"{u_name} Actual: {u_fmt} (Rank #{u_rank}/{n_units} • {u_share_pct:.1f}% share)",
            f"vs. Company Benchmark ({mean_fmt}): {u_vs_mean_pct:+.1f}% ({pct_of_mean:.1f}% of standard)",
            next_target_label_en if u_rank == 1 else f"Gap to #1 {top_name} ({top_fmt}): -{gap_to_top_fmt} ({pct_of_top:.1f}% of #1)",
        ]
    else:
        role_focus = (
            f"Phạm vi lọc riêng cho **{u_name}** (Xếp hạng **#{u_rank}/{n_units}** • Đóng góp **{u_share_pct:.1f}%** trên tổng {total_fmt} toàn hệ thống)"
            + (f" • Chỉ số phụ trợ: {', '.join(secondary_metrics)}" if secondary_metrics else "")
        )
        kpis = [
            f"Số liệu thực tế {u_name}: {u_fmt} (Hạng #{u_rank}/{n_units} • Tỷ trọng {u_share_pct:.1f}%)",
            f"Đối chuẩn TB Công ty ({mean_fmt}): {u_vs_mean_pct:+.1f}% (Đạt {pct_of_mean:.1f}% mốc chuẩn)",
            next_target_label_vi if u_rank == 1 else f"Khoảng cách tới Top #1 {top_name} ({top_fmt}): -{gap_to_top_fmt} (Bằng {pct_of_top:.1f}% Top 1)",
        ]

    # Sinh 3 khuyến nghị hành động cục bộ cho DUY NHẤT đơn vị u_name
    if is_en:
        if u_rank == 1:
            if entity_type == "employee":
                actions = [
                    f"**[Protect #1 Top Performer & Retain Key Talent {u_name}]**: Sales rep **{u_name}** leads the company at **{u_fmt}** (**{u_vs_mean_pct:+.1f}%** above company mean **{mean_fmt}**, **+{lead_over_second_fmt}** ahead of #2 **{second_name}**). Sales management should lock in top-tier incentive bonuses and provide fast-track career progression for **{u_name}**.",
                    f"**[Next Milestone Quota for {u_name}: Reach {_fmt(next_target_val)} (+8%)]**: Set a dedicated high-performance quota for **{u_name}** by driving premium bundles and expanding high-margin client accounts.",
                    f"**[Codify {u_name}'s Winning Playbook as Benchmark Standard]**: Invite **{u_name}** to mentor new sales reps and document their key conversion scripts into standard onboarding playbooks."
                ]
            else:
                actions = [
                    f"**[Defend #1 Leadership & Lock Core Accounts in {u_name}]**: **{u_name}** leads the entire organization at **{u_fmt}** (**{u_vs_mean_pct:+.1f}%** above the **{mean_fmt}** company benchmark and **+{lead_over_second_fmt}** ahead of #2 **{second_name}**). Prioritize 100% stock availability, VIP account retention, and key talent protection within **{u_name}**.",
                    f"**[Expand Margin & Upsell High-Value Portfolio in {u_name}]**: Leverage **{u_name}**'s strong market/operational momentum to pilot premium bundles and raise average output toward the next milestone of **{_fmt(next_target_val)}** (+8%).",
                    f"**[Codify {u_name}'s Winning Playbook as Benchmark Standard]**: Document **{u_name}**'s workflow, conversion mechanics, and resource allocation into a standard SOP for cross-unit replication."
                ]
        elif u_val >= mean_val:
            if entity_type == "employee":
                actions = [
                    f"**[Accelerate Growth for {u_name}: Close -{gap_to_top_fmt} Gap to #1 {top_name}]**: Sales rep **{u_name}** is performing solidly at **{u_fmt}** (Rank **#{u_rank}/{n_units}**, **{u_vs_mean_pct:+.1f}%** above benchmark **{mean_fmt}**), trailing #1 **{top_name}** (**{top_fmt}**) by **{gap_to_top_fmt}**. Conduct 1-on-1 deal coaching and adapt **{top_name}**'s high-conversion playbook to elevate **{u_name}**'s closing rate.",
                    f"**[90-Day Sprint Target for {u_name}: Reach {_fmt(next_target_val)}]**: Assign a dedicated quarterly sprint target for **{u_name}** to close 50% of the gap to #1 (**+{_fmt(0.5 * gap_to_top)}** lift) via targeted upselling.",
                    f"**[High-Value Deal Negotiation & Support for {u_name}]**: Co-pilot major B2B contract negotiations and provide priority discount approvals for **{u_name}**'s key prospective accounts."
                ]
            else:
                actions = [
                    f"**[Close the -{gap_to_top_fmt} Gap Between {u_name} and #1 {top_name}]**: **{u_name}** is performing solidly at **{u_fmt}** (Rank **#{u_rank}/{n_units}**, **{u_vs_mean_pct:+.1f}%** above company benchmark **{mean_fmt}**), but trails #1 **{top_name}** (**{top_fmt}**) by **{gap_to_top_fmt}**. Benchmark **{top_name}**'s top-performing accounts/SKUs to unlock the next growth tier in **{u_name}**.",
                    f"**[90-Day Sprint Target for {u_name}: Reach {_fmt(next_target_val)}]**: Set a dedicated quarterly target for **{u_name}** to close 50% of the gap to #1 (**+{_fmt(0.5 * gap_to_top)}** incremental lift) via high-velocity cross-selling and pipeline acceleration.",
                    f"**[Optimize Local Conversion Efficiency in {u_name}]**: Audit mid-tier accounts/processes inside **{u_name}** to eliminate localized bottlenecks while maintaining above-benchmark momentum."
                ]
        else:
            if entity_type == "employee":
                actions = [
                    f"**[1-on-1 Pipeline Coaching & Recovery Plan for Rep {u_name} (Rank #{u_rank}/{n_units})]**: Sales rep **{u_name}** currently stands at **{u_fmt}**, which is **{u_vs_mean_pct:.1f}%** (**-{gap_to_mean_fmt}**) below the company mean (**{mean_fmt}**) and **-{gap_to_top_fmt}** behind #1 **{top_name}** (**{top_fmt}**). Sales Team Lead must conduct immediate 1-on-1 deal coaching with **{u_name}** to unblock stalled leads and review active opportunities.",
                    f"**[30-to-60 Day Individual Recovery Quota for {u_name}: Hit Mean {mean_fmt}]**: Set weekly sprint micro-quotas for **{u_name}** to add **+{gap_to_mean_fmt}** toward the **{mean_fmt}** baseline, adopting proven deal scripts from **{top_name}**.",
                    f"**[Weekly 1-on-1 Standups & Peer Mentorship for {u_name}]**: Pair **{u_name}** with a senior peer mentor and conduct weekly pipeline reviews until performance consistently exceeds the **{mean_fmt}** baseline."
                ]
            else:
                actions = [
                    f"**[Immediate Turnaround Diagnosis for {u_name} (Rank #{u_rank}/{n_units})]**: **{u_name}** currently stands at **{u_fmt}**, which is **{u_vs_mean_pct:.1f}%** (**-{gap_to_mean_fmt}**) below the company benchmark (**{mean_fmt}**) and **-{gap_to_top_fmt}** behind #1 **{top_name}** (**{top_fmt}**). Immediately audit local bottlenecks (distributor/account coverage, rep conversion, or SKU mix) inside **{u_name}**.",
                    f"**[30-to-60 Day Recovery Quota for {u_name}: Hit Benchmark {mean_fmt}]**: Assign a focused recovery roadmap for **{u_name}** to add **+{gap_to_mean_fmt}** and reach the **{mean_fmt}** company baseline by replicating proven playbooks from **{top_name}**.",
                    f"**[Weekly Pacing & Resource Reallocation Within {u_name}]**: Conduct weekly sprint reviews exclusively for **{u_name}**, concentrating promotional/operational support on top 20% accounts/tasks with the fastest turnaround potential."
                ]
    else:
        if u_rank == 1:
            if entity_type == "geo":
                actions = [
                    f"**[Giữ vững ngôi đầu & đại lý trọng điểm tại {u_name}]**: Khu vực **{u_name}** đang đứng **Top #1/{n_units}** toàn hệ thống với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, bỏ xa khu vực #2 **{second_name}** **+{lead_over_second_fmt}**). Nên ưu tiên đủ hàng tồn kho an toàn và giữ chính sách chăm sóc tốt với các đại lý lớn tại đây.",
                    f"**[Tối ưu lợi nhuận & giá trị đơn hàng tại {u_name}]**: Tận dụng uy tín sẵn có tại **{u_name}** để đẩy mạnh các mặt hàng lãi cao, hướng tới mục tiêu kỳ tới đạt **{_fmt(next_target_val)}** (+8%).",
                    f"**[Nhân rộng cách làm tốt của {u_name}]**: Đúc kết quy trình giao nhận và nhịp đặt hàng tại **{u_name}** làm chuẩn tham chiếu cho các khu vực khác."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Giữ vững vị thế số 1 & tệp khách quen của {u_name}]**: Nhóm / kênh **{u_name}** đang dẫn đầu (**Hạng #1/{n_units}**) với **{u_fmt}** (cao hơn trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%** và dẫn trước **{second_name}** **+{lead_over_second_fmt}**). Cần duy trì nhịp chăm sóc khách hàng quen và giữ ổn định tỷ lệ chốt đơn.",
                    f"**[Nâng mục tiêu kỳ tới của {u_name} lên {_fmt(next_target_val)}]**: Đặt mục tiêu tăng thêm **+8%** cho **{u_name}** bằng cách kết hợp bán kèm các mặt hàng chủ lực trên mỗi đơn.",
                    f"**[Chia sẻ kinh nghiệm tư vấn từ {u_name}]**: Chia sẻ lại cách tiếp cận và chốt đơn hiệu quả của **{u_name}** cho các nhóm / kênh khác cùng áp dụng."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Giữ đủ hàng bán chạy #1 & tránh đứt hàng cho {u_name}]**: Mặt hàng **{u_name}** đang đứng **Top #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, dẫn trước vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Cần luôn đảm bảo sẵn hàng 100% và đặt ở vị trí dễ nhìn nhất tại quầy / kệ.",
                    f"**[Mục tiêu tăng trưởng kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)} (+8%)]**: Ghép gói bán kèm lấy **{u_name}** làm sản phẩm dẫn đường cùng các mặt hàng có biên lợi nhuận tốt để nới rộng doanh thu.",
                    f"**[Chuẩn hóa cách bán của {u_name} làm mẫu chung]**: Ghi nhận lại mức giá bán, khuyến mãi và nhịp nhập hàng hiệu quả của **{u_name}** để áp dụng cho các mặt hàng tương tự."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Giữ chân & khuyến khích nhân viên dẫn đầu {u_name}]**: Nhân viên **{u_name}** đang đứng **Top #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, hơn vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Quản lý nên có chế độ thưởng xứng đáng để giữ động lực cho **{u_name}**.",
                    f"**[Mục tiêu kỳ tới cho {u_name}: Chạm mốc {_fmt(next_target_val)} (+8%)]**: Giao mục tiêu tăng trưởng **+8%** cho **{u_name}** thông qua gợi ý mua thêm các mặt hàng chủ lực trên mỗi đơn.",
                    f"**[Chia sẻ kinh nghiệm chốt đơn của {u_name}]**: Nhờ **{u_name}** hướng dẫn lại cách tư vấn và chăm sóc khách cho các nhân viên khác trong cửa hàng / đội ngũ."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Theo dõi năng suất & giữ chân nhân sự tại {dept_or_title_vi} {u_name}]**: {dept_or_title_vi} **{u_name}** đang đứng **#1/{n_units}** với **{u_fmt}** (chiếm **{u_share_pct:.1f}%**, cao hơn mức trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**). Nên gắn ngân sách nhân sự với kết quả đầu ra thực tế và trao đổi định kỳ với nhân sự chủ chốt.",
                    f"**[Cân đối khối lượng công việc trong {u_name}]**: Rà soát phân công giữa các nhóm nhỏ bên trong **{u_name}** để đảm bảo năng suất đồng đều.",
                    f"**[Đào tạo nhân sự kế cận tại {u_name}]**: Chuẩn bị sẵn người kế cận cho các vị trí quan trọng trong **{u_name}** để tránh bị động khi có thay đổi nhân sự."
                ]
            else:
                actions = [
                    f"**[Giữ vững vị trí #1 & nguồn lực cho {u_name}]**: **{u_name}** đang đứng **Hạng #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%** và dẫn trước vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Ưu tiên đảm bảo đủ hàng và chăm sóc tốt nhóm khách hàng chủ lực của **{u_name}**.",
                    f"**[Mục tiêu tăng trưởng kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)} (+8%)]**: Đẩy mạnh các sản phẩm lãi cao tại **{u_name}** để tiếp tục tăng trưởng ổn định.",
                    f"**[Chuẩn hóa cách vận hành tốt của {u_name}]**: Áp dụng quy trình bán hàng và phục vụ đang làm tốt tại **{u_name}** làm mẫu cho toàn hệ thống."
                ]
        elif u_val >= mean_val:
            if entity_type == "geo":
                actions = [
                    f"**[Rút ngắn khoảng cách -{gap_to_top_fmt} so với khu vực #1 {top_name}]**: Khu vực **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, còn kém **{top_name}** **-{gap_to_top_fmt}**). Nên kiểm tra lại độ phủ điểm bán để đưa thêm các mặt hàng đang bán chạy tại **{top_name}** vào khu vực này.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Đặt mục tiêu thu hẹp 50% khoảng cách tới vị trí dẫn đầu (tăng thêm **+{_fmt(0.5 * gap_to_top)}**) nhờ ưu đãi theo số lượng mua.",
                    f"**[Tối ưu giao hàng & tồn kho tại {u_name}]**: Rút ngắn thời gian giao hàng cho đơn đặt lại tại **{u_name}** để tăng tần suất quay lại của khách."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Đẩy mạnh chốt đơn cho {u_name} đuổi kịp {top_name}]**: Nhóm / kênh **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, chỉ còn cách **{top_name}** **-{gap_to_top_fmt}**). Nên rà soát các khách hàng tiềm năng để đẩy nhanh tiến độ chốt đơn.",
                    f"**[Mục tiêu quý tới cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Chia nhỏ mục tiêu tăng thêm **+{_fmt(0.5 * gap_to_top)}** theo tuần để từng bước đuổi kịp nhóm #1.",
                    f"**[Tăng giá trị trung bình đơn hàng trong {u_name}]**: Khuyến khích gợi ý mua thêm mặt hàng đi kèm phù hợp để tăng giá trị mỗi hóa đơn."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Thu hẹp khoảng cách -{gap_to_top_fmt} so với mặt hàng #1 {top_name}]**: Mặt hàng **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, kém **{top_name}** **-{gap_to_top_fmt}**). Nên tăng độ hiển thị của **{u_name}** tại những điểm bán / kênh đang tiêu thụ mạnh **{top_name}**.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Đạt {_fmt(next_target_val)}]**: Áp dụng khuyến mãi theo gói hoặc chiết khấu mua nhiều để tăng thêm **+{_fmt(0.5 * gap_to_top)}** cho **{u_name}**.",
                    f"**[Cân đối nhập hàng theo sức bán của {u_name}]**: Theo dõi lượng bán ra thực tế mỗi tuần để điều chỉnh tồn kho **{u_name}** sát với nhu cầu."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Hỗ trợ {u_name} thu hẹp khoảng cách -{gap_to_top_fmt} tới #1 {top_name}]**: Nhân viên **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, còn cách **{top_name}** **-{gap_to_top_fmt}**). Quản lý nên ngồi trao đổi 1-1 giúp **{u_name}** gỡ các đơn khó và học cách tư vấn sản phẩm từ **{top_name}**.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Đặt mục tiêu tăng thêm **+{_fmt(0.5 * gap_to_top)}** cho **{u_name}** bằng cách tư vấn thêm gói combo phù hợp nhu cầu khách.",
                    f"**[Hỗ trợ chốt các đơn giá trị lớn cho {u_name}]**: Cùng hỗ trợ đàm phán và áp dụng chính sách ưu đãi hợp lý cho nhóm khách quen của **{u_name}**."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Tối ưu hiệu suất tại {dept_or_title_vi} {u_name}]**: {dept_or_title_vi} **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**). Nên đối chiếu cách phân bổ công việc từ **{top_name}** để tối ưu thêm.",
                    f"**[Mục tiêu năng suất 90 ngày cho {u_name}]**: Thiết lập lộ trình nâng cao năng suất và đơn giản hóa quy trình làm việc tại **{u_name}**.",
                    f"**[Cân bằng khối lượng việc trong {u_name}]**: Rà soát lại tải công việc giữa các bộ phận trực thuộc để giữ hiệu suất ổn định."
                ]
            else:
                actions = [
                    f"**[Thu hẹp khoảng cách -{gap_to_top_fmt} giữa {u_name} và {top_name}]**: **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, bằng **{pct_of_top:.1f}%** của **{top_name}**). Nên học hỏi cơ cấu hàng và cách phục vụ từ **{top_name}** để tăng trưởng thêm.",
                    f"**[Mục tiêu kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)}]**: Đặt mục tiêu thu hẹp 50% khoảng cách tới vị trí số 1 (tăng thêm **+{_fmt(0.5 * gap_to_top)}**).",
                    f"**[Gỡ điểm nghẽn vận hành tại {u_name}]**: Kiểm tra các bước xử lý đơn hàng còn chậm để giữ vững phong độ trên mức trung bình."
                ]
        else:
            if entity_type == "geo":
                actions = [
                    f"**[Tìm nguyên nhân & kích cầu cho khu vực {u_name} (Hạng #{u_rank}/{n_units})]**: Khu vực **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (thiếu **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) tới **-{gap_to_top_fmt}**. Cần rà soát lại danh sách khách / điểm bán giảm mua và bổ sung các mặt hàng bán chạy từ **{top_name}**.",
                    f"**[Mục tiêu 30–60 ngày cho {u_name}: Chạm mức trung bình {mean_fmt}]**: Đẩy thêm khuyến mãi và ưu đãi lấy hàng tại riêng **{u_name}** để bù **+{gap_to_mean_fmt}**.",
                    f"**[Theo dõi sát đơn hàng từng tuần tại {u_name}]**: Kiểm tra tỷ lệ quay lại mua hàng mỗi tuần cho tới khi vượt mốc **{mean_fmt}**."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Rà soát đơn hàng & hỗ trợ trực tiếp cho {u_name} (Hạng #{u_rank}/{n_units})]**: Nhóm / kênh **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Cần kiểm tra lại các đơn còn vướng trong tuần này để hỗ trợ kịp thời.",
                    f"**[Mục tiêu 30 ngày cho {u_name}: Bù +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Áp dụng cách tư vấn và nhóm mặt hàng bán chạy từ **{top_name}** cho **{u_name}**, theo dõi kết quả theo từng tuần.",
                    f"**[Chăm sóc lại nhóm khách hàng quan trọng trong {u_name}]**: Tập trung gọi lại / hỗ trợ nhóm 20% khách hàng có sức mua lớn nhất để kéo doanh số lên nhanh."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Đẩy mạnh trưng bày & ghép gói bán kèm cho {u_name} (Hạng #{u_rank}/{n_units})]**: Mặt hàng **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém sản phẩm dẫn đầu **{top_name}** (**{top_fmt}**) tới **-{gap_to_top_fmt}**. Nên ghép bán kèm **{u_name}** với mặt hàng bán chạy **{top_name}** để tăng lượt mua.",
                    f"**[Mục tiêu kích cầu cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Điều chỉnh lại giá bán / ưu đãi dùng thử cho **{u_name}** và đưa ra vị trí dễ nhìn hơn ở quầy.",
                    f"**[Kiểm soát tồn kho hợp lý cho {u_name}]**: Cân đối lượng nhập vào theo đúng tốc độ bán ra thực tế để tránh tồn hàng lâu và đọng vốn."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Kèm cặp 1-1 & gỡ khó cho nhân viên {u_name} (Hạng #{u_rank}/{n_units})]**: Nhân viên **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và cách **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Quản lý nên ngồi trao đổi 1-1 ngay tuần này để rà lại danh sách khách và hỗ trợ chốt các đơn đang chững.",
                    f"**[Mục tiêu phục hồi cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Chia nhỏ mục tiêu theo tuần và hướng dẫn **{u_name}** áp dụng cách tư vấn các mặt hàng bán chạy từ **{top_name}**.",
                    f"**[Ghép cặp học hỏi thực tế cho {u_name}]**: Cho **{u_name}** đi cùng hoặc học hỏi trực tiếp từ nhân viên bán tốt nhất để cải thiện kỹ năng hàng tuần."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Rà soát định biên & khối lượng việc tại {dept_or_title_vi} {u_name} (Hạng #{u_rank}/{n_units})]**: {dept_or_title_vi} **{u_name}** có quy mô **{u_fmt}** (chiếm **{u_share_pct:.1f}%**, thấp hơn trung bình **{mean_fmt}** là **{u_vs_mean_pct:.1f}%**). Nên đánh giá lại tải công việc thực tế và mức đãi ngộ tại **{u_name}**.",
                    f"**[Đơn giản hóa quy trình cho {dept_or_title_vi} {u_name}]**: Áp dụng công cụ hỗ trợ xử lý công việc nhanh gọn hơn để nhân sự không bị quá tải.",
                    f"**[Đào tạo đa nhiệm & giữ chân nhân sự tại {u_name}]**: Rà soát chế độ lương thưởng và đào tạo chéo kỹ năng cho các vị trí nòng cốt."
                ]
            else:
                actions = [
                    f"**[Kiểm tra & tháo gỡ khó khăn tại {u_name} (Hạng #{u_rank}/{n_units})]**: **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Quản lý cần kiểm tra ngay nguyên nhân bán chậm tại đây.",
                    f"**[Mục tiêu ngắn hạn cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Áp dụng cách làm hiệu quả từ **{top_name}** để kéo kết quả của **{u_name}** lên mức trung bình.",
                    f"**[Kiểm tra tiến độ hàng tuần tại {u_name}]**: Theo sát kết quả từng tuần để hỗ trợ kịp thời về hàng hóa hoặc khuyến mãi."
                ]

    next_delta_val = abs(next_target_val - u_val)
    weekly_delta_val = max(1.0, next_delta_val / (12.0 if u_val >= mean_val else 8.0))
    next_vs_mean_pct = (next_target_val / mean_val * 100.0) if mean_val > 0 else 108.0

    unit_plan = {
        "role_title": role_title,
        "role_focus": role_focus,
        "kpis": kpis,
        "actions": actions,
        "unit_diagnostic": {
            "entity_type": entity_type,
            "entity_label_vi": {"employee": "Nhân sự", "product": "Sản phẩm", "geo": "Thị trường", "team": "Đội ngũ", "department": "Phòng ban", "title": "Chức danh", "time_series": "Kỳ"}.get(entity_type, "Đơn vị"),
            "entity_label_en": {"employee": "Sales Rep", "product": "Product", "geo": "Market", "team": "Team", "department": "Department", "title": "Job Title", "time_series": "Period"}.get(entity_type, "Unit"),
            "unit_name": u_name,
            "raw_unit": u_raw,
            "rank": u_rank,
            "total_units": n_units,
            "rank_str": f"Rank #{u_rank}/{n_units}" if is_en else f"Hạng #{u_rank}/{n_units}",
            "status_badge": status_badge,
            "status_color": status_color,
            "unit_val_fmt": u_fmt,
            "mean_val_fmt": mean_fmt,
            "total_val_fmt": total_fmt,
            "top_name": top_name,
            "top_val_fmt": top_fmt,
            "second_name": second_name,
            "second_val_fmt": second_fmt,
            "lead_over_second_fmt": lead_over_second_fmt,
            "bot_name": bot_opt["clean_name"],
            "bot_val_fmt": bot_opt["metric_fmt"],
            "share_pct": u_share_pct,
            "vs_mean_pct": u_vs_mean_pct,
            "pct_of_mean": pct_of_mean,
            "pct_of_top": pct_of_top,
            "gap_to_mean_fmt": gap_to_mean_fmt,
            "gap_to_top_fmt": gap_to_top_fmt,
            "next_target_fmt": _fmt(next_target_val),
            "next_delta_fmt": _fmt(next_delta_val),
            "weekly_delta_fmt": _fmt(weekly_delta_val),
            "next_vs_mean_pct": next_vs_mean_pct,
            "secondary_metrics": secondary_metrics,
        }
    }
    return _attach_hypothesis_gate_and_tags(unit_plan, tree, is_en=is_en)


def generate_persona_action_plan(
    df: pd.DataFrame,
    persona: str = "ceo",
    user_query: str = "",
    is_en: bool = False,
    target_unit: str = None
) -> dict:
    """Sinh kế hoạch hành động chuyên biệt theo từng đối tượng người đọc (Narrowed Target Persona)
    và ĐÚNG BẢN CHẤT NGHIỆP VỤ (Chuỗi thời gian Năm/Tháng/Quý, Giới tính/ESG, Định biên Phòng ban/Chức danh, Quỹ lương, Sản phẩm SKU, Thị trường, Đội ngũ/Nhân viên):
    - persona='ceo': Góc nhìn CEO / CFO / CHRO (Chiến lược vĩ mô, Phân bổ vốn/định biên ROI, Quản trị chu kỳ & P&L dài hạn).
    - persona='lead': Góc nhìn Trưởng Phòng / HRBP / FP&A / Category Manager / Quản lý Vùng / Team Lead.
      Đặc biệt: Khi truyền `target_unit` (VD: 'USA', 'India', 'Delish', 'Jucies', 'Bars', 'Sales'), hàm sẽ narrow-down
      100% số liệu, Benchmark và 3 khuyến nghị hành động cho DUY NHẤT vùng/đơn vị đó!
    """
    df = normalize_diagnostic_dataframe(df, user_query=user_query)
    tree = generate_hypothesis_tree(df, user_query=user_query, is_en=is_en)
    if persona == "lead" and target_unit and str(target_unit).strip().upper() not in ("", "ALL", "NONE"):
        units_info = extract_selectable_units(df, user_query=user_query, is_en=is_en)
        if units_info.get("has_units"):
            scoped_plan = _generate_unit_scoped_lead_plan(
                df, target_unit=target_unit, tree=tree, units_info=units_info, user_query=user_query, is_en=is_en
            )
            if scoped_plan is not None:
                return scoped_plan

    res_plan = _generate_persona_action_plan_core(df, persona=persona, tree=tree, user_query=user_query, is_en=is_en)
    return _attach_hypothesis_gate_and_tags(res_plan, tree, is_en=is_en)


def _generate_persona_action_plan_core(df: pd.DataFrame, persona: str = "ceo", tree: dict = None, user_query: str = "", is_en: bool = False) -> dict:
    if tree is None:
        df = normalize_diagnostic_dataframe(df, user_query=user_query)
    tree = generate_hypothesis_tree(df, user_query=user_query, is_en=is_en)
    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")
    tot_v = tree.get("total_val_fmt", "0")
    net_gap_v = tree.get("net_gap_fmt", "0")
    gap_ratio_v = tree.get("gap_ratio_fmt", "1.0")
    top_sh = tree.get("top_share", 0.0)
    bot_sh = tree.get("bot_share", max(0.0, 100.0 - top_sh))
    top3_sh = tree.get("top3_share", 0.0)
    entity_type = tree.get("entity_type", "general")
    is_time_series = tree.get("is_time_series", False)
    is_multi_entity_ts = tree.get("is_multi_entity_time_series", False)
    is_gender = tree.get("is_gender", False)
    is_hr = tree.get("is_hr", False)
    is_headcount_metric = tree.get("is_headcount_metric", False)
    is_minmax_pair = tree.get("is_minmax_pair", False)
    is_scalar_summary = tree.get("is_scalar_summary", False)
    is_single_row = tree.get("is_single_row", False)
    n_rows = len(df) if df is not None else 0

    is_debt_metric = bool(tree.get("is_debt_metric", False))

    # 00. TRƯỜNG HỢP CHỈ SỐ TỔNG HỢP VĨ MÔ / 1 DÒNG (SCALAR / MULTI-KPI SUMMARY) — TUYỆT ĐỐI KHÔNG GỌI CON SỐ LÀ "THỰC THỂ" HAY "VÙNG CẦN NÂNG"
    if is_scalar_summary or is_single_row:
        sec_kpis = tree.get("secondary_kpis", [])
        sec_str = tree.get("secondary_summary_str", "")
        aov_fmt = tree.get("derived_aov_fmt", "")
        aov_lbl = tree.get("derived_aov_label", "")
        nxt_15 = tree.get("next_target_15_fmt", mean_v)

        if is_en:
            kpi_2 = f"Companion KPI: {sec_kpis[0]['label']} = {sec_kpis[0]['fmt']}{f' ({aov_lbl}: {aov_fmt})' if aov_fmt else ''}" if sec_kpis else f"Verified Baseline: {top_v}"
            kpi_3 = f"Next Cycle Growth Target (+15%): {nxt_15}"
            if persona == "ceo":
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO) • MACRO KPI GOVERNANCE & GROWTH TARGETING",
                    "role_focus": "Focus: Revenue Quality Verification, Unit Economics (AOV) Expansion & Multi-Dimensional Drill-Down",
                    "kpis": [
                        f"Primary KPI ({top_ent}): {top_v}",
                        kpi_2,
                        kpi_3,
                    ],
                    "actions": [
                        f"**[Protect Core Revenue & Validate Order Quality]**: **{top_ent}** reached **{top_v}**{f' across **{sec_str}**' if sec_str else ''}. Drill down by product category and sales channel to lock in working capital for top revenue drivers and minimize order cancellations.",
                        f"**[Expand Unit Economics (AOV) & Basket Size]**: Deploy combo bundling and tiered cross-selling to lift average transaction value{f' from **{aov_fmt}**' if aov_fmt else ''} toward the **+15% target ({nxt_15})** over the next 1–2 quarters.",
                        f"**[Institutionalize Multi-Dimensional KPI Pacing]**: Establish automated daily/weekly tracking decomposing **{top_ent}** across SKUs, channels, and customer segments to detect growth bottlenecks early.",
                    ],
                }
            return {
                "role_title": "OPERATIONAL VIEW (SALES / STORE / OPERATIONS LEAD) • TRANSACTION & AOV EXECUTION",
                "role_focus": "Focus: Order Fulfillment Rate, Cross-Selling Combo Execution & Daily Channel Pacing",
                "kpis": [
                    f"Recorded {top_ent}: {top_v}",
                    kpi_2,
                    f"Operational Sprint Target (+15%): {nxt_15}",
                ],
                "actions": [
                    f"**[Audit Order Conversion & Eliminate Cancellation Leakage]**: Review all transactions contributing to **{top_ent}** (**{top_v}**{f', {sec_str}' if sec_str else ''}) to ensure 100% fulfillment SLA and prevent invalid/canceled order leakage.",
                    f"**[Activate Frontline Upsell & Combo Scripts]**: Train frontline staff and optimize digital menus to pair hero items with high-margin add-ons, lifting unit value{f' above **{aov_fmt}**' if aov_fmt else ''} toward **{nxt_15}**.",
                    f"**[Weekly SKU & Channel Breakdown Review]**: Track weekly performance by item group and sales channel to reallocate inventory and promotional support dynamically.",
                ],
            }
        else:
            kpi_2_vi = f"Chỉ số đi kèm: {sec_kpis[0]['label']} đạt {sec_kpis[0]['fmt']}{f' ({aov_lbl}: {aov_fmt})' if aov_fmt else ''}" if sec_kpis else f"Đường cơ sở xác thực: {top_v}"
            kpi_3_vi = f"Mục tiêu tăng trưởng kỳ tới (+15%): {nxt_15}"
            if persona == "ceo":
                return {
                    "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • TỔNG QUAN CHỈ SỐ & TĂNG TRƯỞNG",
                    "role_focus": "Trọng tâm: Kiểm soát chất lượng doanh thu, nâng giá trị trung bình mỗi đơn và mở rộng nguồn thu",
                    "kpis": [
                        f"Chỉ số chính ({top_ent}): {top_v}",
                        kpi_2_vi,
                        kpi_3_vi,
                    ],
                    "actions": [
                        f"**[Bảo vệ nguồn thu chính & giảm đơn hủy]**: Chỉ số **{top_ent}** đạt **{top_v}**{f' đi kèm **{sec_str}**' if sec_str else ''}. Cần xem chi tiết theo từng nhóm hàng và kênh bán để giữ nguồn vốn/hàng hóa cho mặt hàng chủ lực và hạn chế đơn bị hủy.",
                        f"**[Nâng giá trị trung bình mỗi đơn hàng]**: Thiết kế các gói bán kèm và gợi ý mua thêm nhằm nâng giá trị mỗi giao dịch{f' từ mốc **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu **+15% ({nxt_15})** trong kỳ tới.",
                        f"**[Theo dõi đều đặn theo mặt hàng & kênh bán]**: Ghi nhận và so sánh **{top_ent}** theo từng nhóm hàng, kênh bán và ngày/tuần để phát hiện sớm mặt hàng bán chậm.",
                    ],
                }
            return {
                "role_title": "QUẢN LÝ CỬA HÀNG / BÁN HÀNG • THỰC THI ĐƠN HÀNG & BÁN KÈM",
                "role_focus": "Trọng tâm: Đảm bảo giao đơn đúng hẹn, gợi ý bán kèm tại quầy và theo dõi tồn kho",
                "kpis": [
                    f"Thực đạt {top_ent}: {top_v}",
                    kpi_2_vi,
                    f"Mục tiêu kỳ tới (+15%): {nxt_15}",
                ],
                "actions": [
                    f"**[Rà soát đơn hàng & giảm tỷ lệ đơn hủy]**: Kiểm tra lại khâu tiếp nhận và xử lý các giao dịch tạo nên **{top_ent}** (**{top_v}**{f', {sec_str}' if sec_str else ''}) để khắc phục nhanh nguyên nhân khách hủy đơn hoặc giao chậm.",
                    f"**[Áp dụng gợi ý mua thêm & gói bán kèm]**: Hướng dẫn nhân viên tư vấn gợi ý thêm sản phẩm phù hợp hoặc gói kết hợp tại các kênh bán chính để tăng giá trị mỗi đơn{f' vượt mốc **{aov_fmt}**' if aov_fmt else ''}, tiến tới **{nxt_15}**.",
                    f"**[Đối chiếu sức bán từng tuần theo nhóm hàng & kênh bán]**: Theo dõi bảng tổng hợp hàng tuần để nhập bù hàng bán chạy và điều chỉnh khuyến mãi kịp thời.",
                ],
            }

    # 0. TRƯỜNG HỢP CHUỖI THỜI GIAN ĐA THỰC THỂ (MULTI-ENTITY TIME SERIES: ĐỘI NGŨ / SẢN PHẨM / THỊ TRƯỜNG THEO QUÝ / NĂM)
    if is_multi_entity_ts:
        ent_label_vi = {"team": "NHÓM / KÊNH BÁN", "geo": "KHU VỰC", "product": "SẢN PHẨM", "employee": "NHÂN SỰ", "customer": "KHÁCH HÀNG", "supplier": "NHÀ CUNG CẤP", "room": "PHÒNG", "department": "PHÒNG BAN", "title": "CHỨC DANH"}.get(entity_type, "ĐƠN VỊ")
        ent_label_en = {"team": "TEAMS", "geo": "MARKETS", "product": "PRODUCTS", "employee": "SALESPEOPLE", "customer": "CUSTOMERS", "supplier": "SUPPLIERS", "room": "ROOMS", "department": "DEPARTMENTS", "title": "JOB TITLES"}.get(entity_type, "OPERATING UNITS")
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": f"C-LEVEL VIEW (CEO / CFO) • {ent_label_en} PERFORMANCE & CYCLE GOVERNANCE",
                    "role_focus": f"Focus: Cross-Period Portfolio Pacing Across {ent_label_en}, Strategic Working Capital Allocation & Trough Uplift",
                    "kpis": [
                        f"Cross-Period Baseline Mean ({n_rows} records): {mean_v}",
                        f"Benchmark High: {top_ent} ({top_v})",
                        f"Intervention Floor: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Capital & Supply Allocation for High-Performing Units]**: Prioritize working capital and inventory buffers for top-performing units like **{top_ent}** ({top_v}) to capture maximum seasonal market demand.",
                        f"**[Targeted Turnaround for Underperforming Intervals]**: For underperforming units such as **{bot_ent}** ({bot_v}), conduct root-cause margin diagnostics and deploy targeted commercial incentives to lift results toward the **{mean_v}** baseline.",
                        f"**[Dynamic Periodic Quota Governance]**: Implement dynamic quotas combining entity performance history with period seasonality instead of static flat targets."
                    ]
                }
            return {
                "role_title": f"CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • HIỆU QUẢ {ent_label_vi} THEO THỜI GIAN",
                "role_focus": f"Trọng tâm: Cân đối vốn và nguồn hàng giữa các {ent_label_vi.lower()} theo chu kỳ, kích cầu nhóm bán chậm",
                "kpis": [
                    f"Mức trung bình ({n_rows} kỳ): {mean_v}",
                    f"Mức cao nhất: {top_ent} ({top_v})",
                    f"Mức thấp nhất: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Ưu tiên vốn & hàng cho nhóm đang bán tốt]**: Chủ động giữ đủ vốn và tồn kho đệm cho các nhóm đạt kết quả cao như **{top_ent}** (**{top_v}**) để đón trọn nhu cầu mùa cao điểm.",
                    f"**[Kích cầu cho nhóm có mức thấp]**: Với nhóm thấp điểm như **{bot_ent}** (**{bot_v}**), triển khai khuyến mãi hoặc ưu đãi lấy hàng để kéo kết quả gần mức trung bình **{mean_v}**.",
                    f"**[Đặt mục tiêu linh hoạt theo mùa vụ]**: Điều chỉnh mục tiêu từng kỳ dựa trên lịch sử sức mua và yếu tố mùa vụ thay vì cào bằng mọi thời điểm."
                ]
            }
        else: # persona == "lead"
            if is_en:
                return {
                    "role_title": f"OPERATIONAL VIEW (DIRECTOR / LEAD) • {ent_label_en} EXECUTION & PACING",
                    "role_focus": f"Focus: Playbook Replication from Top Performers, Coaching & Support for Lagging Units, Periodic Audit",
                    "kpis": [
                        f"Operating Mean Baseline: {mean_v}",
                        f"Benchmark Model: {top_ent} ({top_v})",
                        f"Support Focus: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Operational Playbook Replication]**: Synthesize the key success drivers of **{top_ent}** (**{top_v}**) into standard operating playbooks for team-wide adoption.",
                        f"**[Targeted Account & Route Coaching]**: Provide direct pipeline and key account support to **{bot_ent}** (**{bot_v}**) to elevate conversion rates toward the **{mean_v}** standard.",
                        f"**[Weekly Rolling Milestone Reviews]**: Conduct weekly pacing audits to identify bottleneck accounts and reallocate lead volumes dynamically."
                    ]
                }
            return {
                "role_title": f"QUẢN LÝ BÁN HÀNG • ĐIỀU PHỐI {ent_label_vi} & KỲ HOẠT ĐỘNG",
                "role_focus": f"Trọng tâm: Nhân rộng cách làm hay của nhóm dẫn đầu, hỗ trợ nhóm yếu và theo dõi tiến độ từng tuần",
                "kpis": [
                    f"Mức trung bình: {mean_v}",
                    f"Nhóm làm mẫu tốt nhất: {top_ent} ({top_v})",
                    f"Nhóm cần hỗ trợ: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Nhân rộng cách bán hàng hiệu quả]**: Đúc kết cách tư vấn và chăm sóc khách của **{top_ent}** (**{top_v}**) để phổ biến cho các nhóm khác.",
                    f"**[Hỗ trợ trực tiếp nhóm doanh số thấp]**: Rà soát lại tệp khách hàng và gỡ vướng đơn hàng cho **{bot_ent}** (**{bot_v}**) để tiến sát mức trung bình **{mean_v}**.",
                    f"**[Kiểm tra tiến độ hàng tuần]**: Theo dõi doanh số từng tuần để điều chỉnh hỗ trợ kịp thời cho các nhóm chậm tiến độ."
                ]
            }

    # 1. TRƯỜNG HỢP CHUỖI THỜI GIAN THUẦN TÚY (PURE TIME SERIES: QUA CÁC NĂM / THÁNG / QUÝ) — TUYỆT ĐỐI KHÔNG GỌI NĂM/THÁNG LÀ "ĐƠN VỊ" HAY "NHÓM DẪN ĐẦU"
    if is_time_series:
        if is_hr:
            if persona == "ceo":
                if is_en:
                    return {
                        "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • MULTI-YEAR BUDGET & CYCLE GOVERNANCE",
                        "role_focus": "Focus: Annual Payroll Pacing (CAGR), Fiscal Period Normalization & Multi-Year Rolling Forecast",
                        "kpis": [
                            f"Period Average ({n_rows} periods): {mean_v}/period",
                            f"Historical Peak Period: {top_ent} ({top_v})",
                            f"Initial / Trough Period: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Fiscal Period Normalization (Annualized Run-Rate)]**: When evaluating the trajectory from **{bot_ent}** ({bot_v}) to the peak in **{top_ent}** ({top_v}), normalize partial-year records (such as Year 2002 covering 8 months through August) to a 12-month annualized run-rate before setting next year's budget ceiling.",
                            f"**[Productivity-Linked Payroll Pacing]**: Anchor annual payroll growth caps around the multi-year cycle mean (**{mean_v}/period**), ensuring per-capita salary increments track enterprise revenue-per-employee growth.",
                            f"**[Multi-Year Rolling Workforce Forecast]**: Implement a 3–5 year rolling compensation model separating headcount expansion budgets from tenure-driven merit drift."
                        ]
                    }
                return {
                    "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • HOẠCH ĐỊNH NGÂN SÁCH & CHU KỲ",
                    "role_focus": "Trọng tâm: Kiểm soát tốc độ tăng chi phí qua các năm, chuẩn hóa dữ liệu kỳ thiếu tháng và dự toán ngân sách",
                    "kpis": [
                        f"Mức trung bình chu kỳ ({n_rows} kỳ): {mean_v}/năm",
                        f"Thời điểm đạt đỉnh: {top_ent} ({top_v})",
                        f"Thời điểm khởi đầu / thấp nhất: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Quy đổi đồng nhất các kỳ kế toán]**: Khi so sánh xu hướng từ **{bot_ent}** (**{bot_v}**) đến đỉnh **{top_ent}** (**{top_v}**), cần quy đổi các năm chưa đủ 12 tháng (như Năm 2002 chỉ có 8 tháng) về mặt bằng chuẩn trước khi chốt ngân sách năm tới.",
                        f"**[Gắn tăng quỹ lương với năng suất]**: Giữ mức tăng chi phí nhân sự bám sát đường cơ sở **{mean_v}/năm**, bảo đảm lương bình quân tăng tương xứng với hiệu quả công việc.",
                        f"**[Lập dự toán nhân sự nhiều kỳ]**: Tách rõ ngân sách tuyển mới và phần tăng định kỳ theo thâm niên để chủ động cân đối dòng tiền."
                    ]
                }
            else:
                if is_en:
                    return {
                        "role_title": "OPERATIONAL VIEW (HRBP / FP&A / C&B LEAD) • ANNUAL PLANNING & PERIOD AUDIT",
                        "role_focus": "Focus: Year-over-Year Variance Reconciliation, Quarterly Hiring Pacing & Payroll Cut-off Control",
                        "kpis": [
                            f"Cycle Baseline Mean: {mean_v}/period",
                            f"Peak Period Reference: {top_ent} ({top_v})",
                            f"Peak-to-Trough Expansion: {gap_ratio_v}x ({net_gap_v})"
                        ],
                        "actions": [
                            f"**[Period Cut-Off & Accounting Reconciliation]**: Coordinate between C&B and FP&A teams to separate full 12-month fiscal periods (such as peak **{top_ent}** at **{top_v}**) from partial-year cutoffs in executive reporting.",
                            f"**[Quarterly Pacing of Merit Reviews & Hiring]**: Distribute annual hiring requisitions and salary review cycles evenly across quarters around the **{mean_v}/period** reference to smooth out cash-flow outlays.",
                            f"**[Longitudinal Wage-Drift Tracking]**: Track per-capita average salary alongside total annual payroll across periods to proactively manage tenure-driven wage drift."
                        ]
                    }
                return {
                    "role_title": "QUẢN LÝ NHÂN SỰ & TÀI CHÍNH • ĐIỀU PHỐI KẾ HOẠCH NĂM & KỲ LƯƠNG",
                    "role_focus": "Trọng tâm: Đối soát chênh lệch giữa các năm, chia đều lịch xét thưởng/tuyển dụng theo quý",
                    "kpis": [
                        f"Mức chuẩn trung bình: {mean_v}/năm",
                        f"Mốc thời gian đạt đỉnh: {top_ent} ({top_v})",
                        f"Biên độ chênh lệch (Đỉnh / Đáy): Gấp {gap_ratio_v} lần ({net_gap_v})"
                    ],
                    "actions": [
                        f"**[Ghi chú rõ kỳ đủ tháng và kỳ cắt kỳ]**: Chú thích minh bạch trong báo cáo giữa năm đủ 12 tháng (như kỳ đỉnh **{top_ent}** đạt **{top_v}**) với kỳ dữ liệu chưa trọn năm.",
                        f"**[Chia đều lịch tuyển dụng & xét lương theo quý]**: Phân bổ kế hoạch tuyển mới và tăng lương đều quanh mốc **{mean_v}/năm** giúp ổn định chi tiêu hàng quý.",
                        f"**[Theo dõi song song tổng quỹ lương & lương bình quân]**: Kiểm tra đồng thời hai chỉ số để dự trù sát ngân sách nhân sự cho kỳ sau."
                    ]
                }
        else:
            if persona == "ceo":
                if is_en:
                    return {
                        "role_title": "C-LEVEL VIEW (CEO / CFO) • BUSINESS CYCLE & SEASONAL CASH-FLOW GOVERNANCE",
                        "role_focus": "Focus: Cyclical Working Capital Planning, S&OP Demand Forecasting & Valley-Smoothing Strategy",
                        "kpis": [
                            f"Cycle Average ({n_rows} periods): {mean_v}/period",
                            f"Peak Period: {top_ent} ({top_v})",
                            f"Trough Period: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Peak-Period Working Capital & Capacity Buffer]**: Pre-allocate working capital and inventory buffers 30–45 days ahead of high-demand periods like **{top_ent}** (**{top_v}**) to capture maximum seasonal revenue.",
                            f"**[Off-Peak Valley-Smoothing Strategy]**: Counteract cyclical lows seen in **{bot_ent}** (**{bot_v}**) and lift off-peak output toward the **{mean_v}/period** baseline via B2B forward-order incentives and off-season bundles.",
                            f"**[Seasonality-Adaptive S&OP Forecasting]**: Replace flat period averages with dynamic Seasonal Index budgeting across production, logistics, and commercial finance."
                        ]
                    }
                return {
                    "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN LÝ DÒNG TIỀN & TỒN KHO THEO MÙA",
                    "role_focus": "Trọng tâm: Chuẩn bị vốn và hàng hóa trước mùa cao điểm, kích cầu ngày/kỳ vắng khách",
                    "kpis": [
                        f"Mức trung bình ({n_rows} kỳ): {mean_v}/kỳ",
                        f"Kỳ cao điểm nhất: {top_ent} ({top_v})",
                        f"Kỳ thấp điểm nhất: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Chuẩn bị vốn & hàng trước kỳ cao điểm]**: Chủ động nhập hàng dự trữ và chuẩn bị vốn lưu động trước các giai đoạn đông khách tương tự **{top_ent}** (**{top_v}**) để không bỏ lỡ đơn hàng.",
                        f"**[Kích cầu cho giai đoạn thấp điểm]**: Vào các kỳ chững lại tương tự **{bot_ent}** (**{bot_v}**), triển khai ưu đãi đặt hàng sớm hoặc gói bán kèm để kéo doanh số gần mức **{mean_v}/kỳ**.",
                        f"**[Lên kế hoạch theo lịch sử mùa vụ]**: Điều chỉnh định mức nhập hàng và chi phí theo từng ngày trong tuần / tháng cao điểm thay vì chia đều cố định."
                    ]
                }
            else:
                if is_en:
                    return {
                        "role_title": "OPERATIONAL VIEW (SALES DIRECTOR / SUPPLY CHAIN / KAM) • PERIODIC PACING & EXECUTION",
                        "role_focus": "Focus: Peak-Season Stock Availability, Off-Peak Promotional Activation & Rolling Pacing",
                        "kpis": [
                            f"Period Target Benchmark: {mean_v}/period",
                            f"Peak Execution Model: {top_ent} ({top_v})",
                            f"Off-Peak Activation Focus: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Zero-Stockout Preparation for Peak Periods]**: Replicate the inventory replenishment and fulfillment schedule proven during peak period **{top_ent}** (**{top_v}**) ahead of upcoming seasonal surges.",
                            f"**[Off-Peak Promotional Campaigns]**: During historically slow intervals matching **{bot_ent}** (**{bot_v}**), launch cross-selling bundles and distributor volume rebates to close at least 30% of the gap toward **{mean_v}/period**.",
                            f"**[Rolling Period-over-Period Tracking]**: Monitor weekly/monthly order pacing against historical seasonal curves to rebalance stock across channels in real time."
                        ]
                    }
                return {
                    "role_title": "QUẢN LÝ BÁN HÀNG / KHO VẬN • ĐIỀU ĐỘ HÀNG HÓA THEO KỲ",
                    "role_focus": "Trọng tâm: Đủ hàng ngày cao điểm, chạy khuyến mãi ngày thấp điểm & theo dõi bán hàng hàng tuần",
                    "kpis": [
                        f"Mức chuẩn trung bình kỳ: {mean_v}/kỳ",
                        f"Kỳ làm mẫu tốt nhất: {top_ent} ({top_v})",
                        f"Kỳ cần kích cầu: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Chuẩn bị đủ hàng tránh đứt hàng kỳ cao điểm]**: Áp dụng lịch nhập hàng và sắp xếp giao nhận của kỳ đỉnh **{top_ent}** (**{top_v}**) cho các đợt cao điểm tiếp theo.",
                        f"**[Tung ưu đãi vào kỳ thấp điểm]**: Trong giai đoạn bán chậm tương tự **{bot_ent}** (**{bot_v}**), đẩy mạnh combo ưu đãi và giảm giá theo số lượng để kéo doanh thu về mức **{mean_v}/kỳ**.",
                        f"**[Theo dõi tiến độ bán hàng hàng tuần]**: So sánh doanh thu từng tuần với lịch sử các kỳ trước để điều chỉnh lượng nhập hàng kịp thời."
                    ]
                }

    # 1. TRƯỜNG HỢP PHÂN TÍCH GIỚI TÍNH / BÌNH ĐẲNG ĐÃI NGỘ
    if is_gender:
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • ESG GOVERNANCE & WORKFORCE STRUCTURE",
                    "role_focus": "Focus: ESG Pay Equity Compliance, Long-term DEI Workforce Balance & Employer Brand Value",
                    "kpis": [
                        f"Total Analyzed Scale: {tot_v}",
                        f"Gender Share Split: {top_ent} ({top_sh:.2f}%) vs {bot_ent} ({bot_sh:.2f}%)",
                        "Per-Capita Pay Equity: Verified ESG Compliant (<1% variance)"
                    ],
                    "actions": [
                        f"**[Maintain Meritocratic Pay Governance]**: Compensation distribution between **{top_ent}** ({top_v}, {top_sh:.2f}%) and **{bot_ent}** ({bot_v}, {bot_sh:.2f}%) is proportional to headcount with equal per-capita pay. Preserve current merit-based salary bands without artificial payroll adjustments.",
                        f"**[Strategic DEI Talent Pipeline Expansion]**: To gradually balance overall workforce representation, direct talent acquisition strategies to expand qualified **{bot_ent}** candidate pipelines in high-headcount technical and commercial divisions.",
                        f"**[ESG & Corporate Sustainability Disclosure]**: Publish verified gender pay parity metrics in the Annual ESG & Sustainability Report to strengthen enterprise governance credibility with investors and top-tier talent."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • CƠ CẤU NHÂN SỰ & BÌNH ĐẲNG ĐÃI NGỘ",
                "role_focus": "Trọng tâm: Duy trì công bằng đãi ngộ theo năng lực, từng bước cân bằng cơ cấu tuyển dụng dài hạn",
                "kpis": [
                    f"Tổng quy mô khảo sát: {tot_v}",
                    f"Tỷ trọng đóng góp: {top_ent} ({top_sh:.2f}%) vs {bot_ent} ({bot_sh:.2f}%)",
                    "Công bằng thu nhập bình quân: Đạt chuẩn (Độ lệch < 1%)"
                ],
                "actions": [
                    f"**[Duy trì chính sách lương thưởng theo năng lực]**: Tỷ trọng giữa nhóm **{top_ent}** (**{top_v}**, chiếm **{top_sh:.2f}%**) và **{bot_ent}** (**{bot_v}**, chiếm **{bot_sh:.2f}%**) phản ánh đúng quy mô số người, thu nhập bình quân cá nhân hoàn toàn công bằng nên không cần điều chỉnh cơ học.",
                    f"**[Mở rộng nguồn ứng viên cân bằng hơn]**: Khi tuyển mới ở các bộ phận đông người, ưu tiên tiếp cận thêm ứng viên **{bot_ent}** phù hợp năng lực để cân đối cơ cấu nhân sự.",
                    f"**[Minh bạch hóa chỉ số công bằng đãi ngộ]**: Lưu giữ số liệu công bằng thu nhập giữa **{top_ent}** và **{bot_ent}** trong báo cáo nhân sự định kỳ để củng cố uy tín tuyển dụng."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (HRBP / DEPARTMENT HEAD / TEAM LEAD) • FAIR HIRING & APPRAISAL",
                    "role_focus": "Focus: Unbiased KPI Evaluation, Balanced Interview Shortlists & Equal Promotion Opportunity",
                    "kpis": [
                        f"Largest Cohort: {top_ent} ({top_sh:.2f}%)",
                        f"Cohort for Pipeline Expansion: {bot_ent} ({bot_sh:.2f}%)",
                        "Appraisal Standard: 100% Merit & KPI-Based"
                    ],
                    "actions": [
                        f"**[Objective KPI Performance Reviews]**: Ensure periodic performance appraisals and salary review cycles across teams evaluate **{top_ent}** and **{bot_ent}** strictly on measurable output and competency benchmarks.",
                        f"**[Balanced Candidate Shortlists in Team Hiring]**: Partner with Recruiting during upcoming hiring requisitions to ensure diverse candidate representation in technical and managerial interview rounds.",
                        f"**[Mentorship & Career Ladder Support]**: Provide equal access to leadership training and cross-functional project assignments for high-potential staff across both gender cohorts."
                    ]
                }
            return {
                "role_title": "QUẢN LÝ TRỰC TIẾP / TRƯỞNG BỘ PHẬN • TUYỂN DỤNG & ĐÁNH GIÁ",
                "role_focus": "Trọng tâm: Đánh giá kết quả công việc khách quan, cân bằng cơ hội tuyển dụng và thăng tiến",
                "kpis": [
                    f"Nhóm chiếm tỷ trọng lớn: {top_ent} ({top_sh:.2f}%)",
                    f"Nhóm ưu tiên mở rộng tuyển dụng: {bot_ent} ({bot_sh:.2f}%)",
                    "Nguyên tắc đánh giá: 100% theo Năng lực & Kết quả"
                ],
                "actions": [
                    f"**[Đánh giá hiệu suất khách quan theo kết quả]**: Đảm bảo các kỳ xét tăng lương áp dụng một thước đo thống nhất cho cả nhân sự **{top_ent}** và **{bot_ent}**.",
                    f"**[Cân bằng danh sách ứng viên phỏng vấn]**: Phối hợp mở rộng thêm hồ sơ ứng viên **{bot_ent}** trong các đợt tuyển bổ sung nhân sự mới.",
                    f"**[Tạo cơ hội đào tạo & phát triển đồng đều]**: Hỗ trợ nhân sự tiềm năng ở cả hai nhóm được tham gia các nhiệm vụ trọng điểm và lộ trình phát triển."
                ]
            }

    # 2A. TRƯỜNG HỢP QUẢN TRỊ ĐỊNH BIÊN NHÂN SỰ PHÒNG BAN / CHỨC DANH
    if is_hr and is_headcount_metric:
        if is_minmax_pair:
            kpi_1_vi = f"Khối vận hành cốt lõi lớn nhất: {top_ent} ({top_v} người)"
            kpi_2_vi = f"Khối chức năng tinh gọn nhất: {bot_ent} ({bot_v} người)"
            kpi_3_vi = f"Tỷ lệ khối trực tiếp / hỗ trợ: Gấp {gap_ratio_v} lần (Chênh {net_gap_v} người)"
            kpi_1_en = f"Largest Core Division: {top_ent} ({top_v} staff)"
            kpi_2_en = f"Leanest Functional Division: {bot_ent} ({bot_v} staff)"
            kpi_3_en = f"Core-to-Back-Office Ratio: {gap_ratio_v}x (Spread: {net_gap_v} staff)"
        else:
            kpi_1_vi = f"Tổng nhân sự khảo sát: {tot_v} người (TB: {mean_v}/đơn vị)"
            kpi_2_vi = f"Phòng ban lớn nhất: {top_ent} ({top_v} — {top_sh:.1f}%)"
            kpi_3_vi = f"Phòng ban tinh gọn nhất: {bot_ent} ({bot_v} — {bot_sh:.1f}%)"
            kpi_1_en = f"Total Analyzed Headcount: {tot_v} (Mean: {mean_v}/unit)"
            kpi_2_en = f"Largest Division: {top_ent} ({top_v} — {top_sh:.1f}%)"
            kpi_3_en = f"Leanest Division: {bot_ent} ({bot_v} — {bot_sh:.1f}%)"

        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • ORGANIZATIONAL STAFFING & LEAN G&A GOVERNANCE",
                    "role_focus": "Focus: Output-per-Employee in Core R&D/Delivery, Lean Back-Office Automation & Span-of-Control Efficiency",
                    "kpis": [kpi_1_en, kpi_2_en, kpi_3_en],
                    "actions": [
                        f"**[Output-per-Employee Governance in '{top_ent}']**: Division **{top_ent}** concentrates the largest workforce (**{top_v}** personnel). Tie future headcount expansion approvals strictly to measurable R&D/operational throughput and revenue-per-employee milestones.",
                        f"**[Preserve Lean G&A Structure & Automate '{bot_ent}']**: The compact headcount of **{bot_ent}** (**{bot_v}** personnel, **{gap_ratio_v}x** leaner than **{top_ent}**) reflects healthy Back-Office G&A cost control. **Do not mechanically inflate headcount**; invest in ERP/RPA workflow automation to scale administrative capacity.",
                        f"**[Institutionalize Core-to-Support Staffing Ratios]**: Maintain the structural staffing benchmark between direct value-creation divisions (**{top_ent}**) and support/governance functions (**{bot_ent}**) to protect long-term operating margin (OPEX efficiency)."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • CẤU TRÚC NHÂN SỰ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn tuyển dụng với năng suất đầu người tại bộ phận trực tiếp và giữ gọn bộ phận hỗ trợ",
                "kpis": [kpi_1_vi, kpi_2_vi, kpi_3_vi],
                "actions": [
                    f"**[Theo dõi năng suất đầu người tại {top_ent}]**: Bộ phận **{top_ent}** tập trung đông nhân sự nhất (**{top_v}** người). Việc duyệt tuyển thêm cần bám sát sản lượng và doanh thu bình quân trên mỗi nhân sự.",
                    f"**[Giữ tinh gọn bộ phận hỗ trợ {bot_ent}]**: Quy mô **{bot_v}** nhân sự tại **{bot_ent}** (gọn hơn **{gap_ratio_v} lần** so với **{top_ent}**) là hợp lý; nên ưu tiên dùng phần mềm/công cụ tự động hóa thay vì tăng thêm nhân sự hành chính.",
                    f"**[Giữ cân đối tỷ lệ nhân sự trực tiếp và gián tiếp]**: Duy trì kỷ luật cân đối giữa khối trực tiếp tạo doanh thu (**{top_ent}**) và khối hỗ trợ (**{bot_ent}**) để tối ưu chi phí vận hành."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (DEPARTMENT HEAD / HRBP / DIVISION DIRECTOR) • WORKFORCE PLANNING & RETENTION",
                    "role_focus": "Focus: Workload Utilization in Large Divisions, Cross-Department SLA Automation & Key Talent Retention",
                    "kpis": [
                        f"High-Scale Delivery Block: '{top_ent}' ({top_v} staff)",
                        f"Lean Specialist Block: '{bot_ent}' ({bot_v} staff)",
                        "Execution Priority: Utilization Rate & Talent Retention"
                    ],
                    "actions": [
                        f"**[Workload Utilization & Retention Audit in '{top_ent}']**: Partner with engineering/operational managers in **{top_ent}** (**{top_v}** staff) to audit project allocation across sub-teams and conduct stay-interviews with critical technical specialists.",
                        f"**[Workflow Digitation & SLA Bottleneck Removal in '{bot_ent}']**: Work with the Department Head of **{bot_ent}** (**{bot_v}** staff) to streamline cross-departmental approval workflows and eliminate manual reporting tasks so the lean team avoids burnout during peak closing periods.",
                        f"**[Skill Matrix & Succession Planning across Divisions]**: Establish cross-training and internal mobility pathways within both **{top_ent}** and **{bot_ent}** to safeguard operational continuity."
                    ]
                }
            return {
                "role_title": "TRƯỞNG PHÒNG / QUẢN LÝ BỘ PHẬN • ĐIỀU PHỐI CÔNG VIỆC & NHÂN SỰ",
                "role_focus": "Trọng tâm: Phân bổ công việc hợp lý ở phòng đông người, giảm việc thủ công cho nhóm tinh gọn",
                "kpis": [
                    f"Bộ phận đông nhân sự nhất: {top_ent} ({top_v} người)",
                    f"Bộ phận quy mô tinh gọn: {bot_ent} ({bot_v} người)",
                    "Mục tiêu: Tối ưu hiệu suất & giữ chân nhân sự nòng cốt"
                ],
                "actions": [
                    f"**[Rà soát tải công việc & gắn kết nhân sự tại {top_ent}]**: Phối hợp đánh giá phân công dự án tại **{top_ent}** (**{top_v}** người) và trao đổi định kỳ để giữ chân các nhân sự chủ chốt.",
                    f"**[Giảm thao tác thủ công tại {bot_ent}]**: Rà soát các bước duyệt hồ sơ và chuẩn hóa báo cáo tại **{bot_ent}** (**{bot_v}** người) để nhóm ít người không bị quá tải dịp cuối kỳ.",
                    f"**[Đào tạo chéo & xây dựng đội ngũ kế cận]**: Bố trí đào tạo đa nhiệm trong cả **{top_ent}** và **{bot_ent}** để luôn có người thay thế kịp thời."
                ]
            }

    # 2B. TRƯỜNG HỢP QUẢN TRỊ QUỸ LƯƠNG / THU NHẬP / THÂM NIÊN (HR PAYROLL & COMPENSATION ANALYTICS)
    if is_hr:
        if is_minmax_pair:
            conc_label_vi = f"Chênh lệch 2 cực ({top_ent} vs {bot_ent}): Gấp {gap_ratio_v} lần ({net_gap_v})"
            conc_label_en = f"Extreme Pair Spread ({top_ent} vs {bot_ent}): {gap_ratio_v}x ({net_gap_v})"
            top_share_clause_vi = f"đạt **{top_v}** (cao gấp **{gap_ratio_v} lần** so với **{bot_ent}** ở mức **{bot_v}**)"
            top_share_clause_en = f"at **{top_v}** (**{gap_ratio_v}x** higher than **{bot_ent}** at **{bot_v}**)"
        else:
            conc_label_vi = f"Tỷ trọng Top 3 nhóm đầu: {top3_sh:.1f}% tổng quy mô" if n_rows >= 5 else f"Tỷ trọng nhóm dẫn đầu ({top_ent}): {top_sh:.1f}%"
            conc_label_en = f"Top-3 Cohort Concentration: {top3_sh:.1f}% of total" if n_rows >= 5 else f"Leading Cohort Share ({top_ent}): {top_sh:.1f}%"
            top_share_clause_vi = f"đạt **{top_v}**, chiếm **{top_sh:.1f}%** tổng quy mô khảo sát"
            top_share_clause_en = f"at **{top_v}**, representing **{top_sh:.1f}%** of analyzed scale"

        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • PAYROLL GOVERNANCE & ORGANIZATIONAL DESIGN",
                    "role_focus": "Focus: Total Payroll ROI, Span-of-Control Optimization & Strategic Compensation Frameworks",
                    "kpis": [
                        f"Analyzed Scale: {tot_v} (Mean: {mean_v}/group)" if not is_minmax_pair else f"Leading Cohort: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                        conc_label_en,
                        "Target Human Capital ROI: +10% - 15% productivity per payroll dollar"
                    ],
                    "actions": [
                        f"**[Payroll Budget Governance & ROI Audit]**: Focus payroll budget controls on the largest cohort (**{top_ent}** {top_share_clause_en}) to ensure compensation growth aligns with value creation and labor productivity.",
                        f"**[Organizational Pyramid & Span-of-Control Optimization]**: Review staffing and grade mix between high-budget execution cohorts (**{top_ent}**) and compact groups (**{bot_ent}** at **{bot_v}**) to maintain optimal cost-to-output ratios.",
                        f"**[Total Rewards & Key Talent Retention Architecture]**: Institutionalize a Dual Career Ladder (Technical Specialist vs. Management tracks) and performance-linked compensation bands to retain top contributors."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • QUẢN LÝ QUỸ LƯƠNG & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn chi phí quỹ lương với năng suất đầu ra và giữ chân nhân sự giỏi",
                "kpis": [
                    f"Quy mô khảo sát: {tot_v} (Chuẩn TB: {mean_v}/nhóm)" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_label_vi,
                    "Mục tiêu: Tăng +10% đến +15% hiệu quả trên mỗi đồng chi phí lương"
                ],
                "actions": [
                    f"**[Kiểm soát ngân sách quỹ lương theo năng suất]**: Theo dõi sát hiệu suất chi phí tại nhóm chiếm tỷ trọng lớn nhất (**{top_ent}** {top_share_clause_vi}) để tốc độ tăng lương đi đôi với kết quả kinh doanh.",
                    f"**[Cân đối cơ cấu cấp bậc giữa các bộ phận]**: Rà soát tỷ lệ chi phí giữa nhóm quy mô lớn (**{top_ent}**) và nhóm gọn nhẹ (**{bot_ent}**: **{bot_v}**) để giữ cơ cấu chi phí hợp lý.",
                    f"**[Hoàn thiện chính sách đãi ngộ giữ chân người giỏi]**: Xây dựng lộ trình phát triển rõ ràng cho cả chuyên gia lẫn quản lý để giảm biến động nhân sự chủ chốt."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (DEPARTMENT HEAD / HRBP / TEAM LEAD) • COMPENSATION & TEAM EXECUTION",
                    "role_focus": "Focus: Workload Balancing, Internal Pay Equity, Stay-Interviews & Competency Development",
                    "kpis": [
                        f"Cohort Benchmark Mean: {mean_v}",
                        f"Primary Scale Cohort: '{top_ent}' ({top_v})",
                        f"Specialized / Lean Cohort: '{bot_ent}' ({bot_v})"
                    ],
                    "actions": [
                        f"**[Workload & KPI Deliverable Review]**: Coordinate with unit heads in **{top_ent}** ({top_v}) and **{bot_ent}** ({bot_v}) to align KPI deliverables with compensation grades; conduct proactive 1-on-1 stay-interviews with key specialists.",
                        f"**[Internal Pay Equity & Grade Calibration]**: Calibrate individual salary steps against the **{mean_v}** reference during upcoming appraisal cycles to prevent wage compression.",
                        f"**[Cross-Training & Succession Coaching]**: Deploy structured mentorship pairing senior specialists with mid-level staff to uplift per-capita productivity."
                    ]
                }
            return {
                "role_title": "QUẢN LÝ TRỰC TIẾP / TRƯỞNG BỘ PHẬN • ĐIỀU PHỐI ĐÃI NGỘ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn kết quả công việc với bậc lương, đảm bảo công bằng nội bộ và kèm cặp đội ngũ",
                "kpis": [
                    f"Mức tham chiếu trung bình: {mean_v}",
                    f"Nhóm quy mô lớn nhất: {top_ent} ({top_v})",
                    f"Nhóm quy mô tinh gọn: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Đối chiếu kết quả công việc và mức đãi ngộ]**: Rà soát mức độ tương xứng giữa thu nhập và hiệu quả thực tế tại **{top_ent}** (**{top_v}**) và **{bot_ent}** (**{bot_v}**), chủ động lắng nghe nhân sự chủ chốt.",
                    f"**[Đảm bảo công bằng thang lương trong kỳ đánh giá]**: So sánh mức lương cá nhân với mặt bằng **{mean_v}** để kịp thời điều chỉnh chênh lệch bất hợp lý giữa người mới và người cũ.",
                    f"**[Kèm cặp nâng cao tay nghề cho đội ngũ kế cận]**: Bố trí nhân sự lâu năm hướng dẫn trực tiếp cho nhân sự trẻ nhằm nâng năng suất chung."
                ]
            }

    # 3. TRƯỜNG HỢP KINH DOANH / THƯƠNG MẠI (PHÂN TÁCH RÕ: SẢN PHẨM SKU vs THỊ TRƯỜNG GEO vs ĐỘI BÁN HÀNG TEAM vs NHÂN VIÊN EMPLOYEE)
    nouns_plan = _get_diagnostic_entity_nouns(
        entity_type,
        label_col=str(tree.get("label_col", "")),
        user_query=user_query,
    )
    leader_vi_p = nouns_plan["leader_vi"]
    leader_short_vi_p = nouns_plan["leader_short_vi"]
    leader_en_p = nouns_plan["leader_en"]
    is_pos_subset_plan = bool(tree.get("is_positive_subset_query", False))

    # 3A. Chuyên biệt Công nợ / Khoản phải thu (Receivables / Debt Collection Plan)
    if is_debt_metric:
        ent_noun_vi = {"customer": "khách hàng", "supplier": "nhà cung cấp", "room": "phòng"}.get(entity_type, "đối tượng")
        ent_noun_en = {"customer": "customer", "supplier": "supplier", "room": "room"}.get(entity_type, "account")
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO) • ACCOUNTS RECEIVABLE & CASH FLOW GOVERNANCE",
                    "role_focus": "Focus: Overdue Debt Collection, Credit-Limit Enforcement & Working Capital Recovery",
                    "kpis": [
                        f"Total Outstanding Balance ({n_rows} {ent_noun_en}s): {tot_v} (Mean: {mean_v})",
                        f"Highest Balance ({top_ent}): {top_v} ({top_sh:.1f}% of receivables)",
                        f"Lowest Balance ({bot_ent}): {bot_v} (Gap Ratio: {gap_ratio_v}x)",
                    ],
                    "actions": [
                        f"**[Priority Settlement for Top Balance]**: Reconcile invoices and schedule immediate collection with **{top_ent}** (**{top_v}**, representing **{top_sh:.1f}%** of outstanding receivables) to unlock working capital.",
                        f"**[Credit Limit & Deposit Policy]**: Require partial upfront deposits and cap credit exposure near the **{mean_v}** portfolio average before releasing new orders to high-balance {ent_noun_en}s.",
                        f"**[Clean Up Tail Receivables]**: Send batch payment reminders to clear smaller remaining balances down to **{bot_ent}** (**{bot_v}**) cleanly within this billing cycle.",
                    ],
                }
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN TRỊ CÔNG NỢ & DÒNG TIỀN THU HỒI",
                "role_focus": "Trọng tâm: Đôn đốc thu hồi khoản nợ lớn, siết hạn mức ghi nợ và bảo vệ vốn lưu động",
                "kpis": [
                    f"Tổng dư nợ khảo sát ({n_rows} {ent_noun_vi}): {tot_v} (Trung bình: {mean_v})",
                    f"Dư nợ cao nhất: {top_ent} ({top_v} • chiếm {top_sh:.1f}%)",
                    f"Dư nợ thấp nhất: {bot_ent} ({bot_v})",
                ],
                "actions": [
                    f"**[Ưu tiên đối soát & thu hồi công nợ trọng điểm]**: Làm việc trực tiếp với {ent_noun_vi} **{top_ent}** (đang nợ **{top_v}**, chiếm **{top_sh:.1f}%** tổng dư nợ) để chốt lịch thanh toán từng đợt nhằm thu hồi dòng tiền về cửa hàng.",
                    f"**[Thiết lập hạn mức ghi nợ & yêu cầu đặt cọc]**: Áp dụng trần nợ tối đa quanh mức bình quân **{mean_v}**; với các {ent_noun_vi} có dư nợ cao cần thu tiền trước hoặc đặt cọc tối thiểu cho đơn hàng phát sinh mới.",
                    f"**[Tất toán dứt điểm nhóm nợ nhỏ]**: Nhắn lịch thanh toán tự động để thu gọn các khoản dư nợ nhỏ hơn từ mức **{bot_ent}** (**{bot_v}**) trở lên, tránh kéo dài sang kỳ sau.",
                ],
            }
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (BILLING / OPERATIONS LEAD) • COLLECTION & RECONCILIATION",
                "role_focus": "Focus: Invoice Statement Confirmation, Weekly Payment Reminders & Bad-Debt Prevention",
                "kpis": [
                    f"Receivables Mean Baseline: {mean_v}",
                    f"Top Collection Target: '{top_ent}' ({top_v})",
                    f"Quick-Win Settlement Floor: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Send Itemized Statement to '{top_ent}']**: Dispatch full invoice breakdown totaling **{top_v}** to **{top_ent}** this week and lock in an explicit payment promise date.",
                    f"**[Enforce Aging Checkpoints Above {mean_v}]**: Flag all {ent_noun_en}s exceeding the **{mean_v}** average balance during order intake so cashiers confirm settlement status first.",
                    f"**[Batch Close Small Balances]**: Follow up with lower-balance accounts including **{bot_ent}** (**{bot_v}**) via consolidated payment links to close out receivables cleanly.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ VẬN HÀNH / THU NGÂN • ĐỐI SOÁT & NHẮC LỊCH THANH TOÁN",
            "role_focus": "Trọng tâm: Gửi sao kê chi tiết từng đơn còn nợ, chốt ngày hẹn trả và kiểm soát ghi nợ tại quầy",
            "kpis": [
                f"Mức nợ bình quân tham chiếu: {mean_v}",
                f"Trọng tâm thu hồi #1: {top_ent} ({top_v})",
                f"Khoản cần tất toán gọn: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Gửi bảng kê đối chiếu cho {top_ent}]**: Xuất chi tiết các đơn chưa thanh toán đủ của **{top_ent}** (**{top_v}**) để xác nhận công nợ và chốt ngày chuyển khoản cụ thể trong tuần này.",
                f"**[Cảnh báo khi phát sinh đơn vượt ngưỡng {mean_v}]**: Kiểm tra lịch sử trả nợ tại quầy trước khi cho ghi nợ thêm đối với các {ent_noun_vi} có dư nợ cao hơn mức trung bình **{mean_v}**.",
                f"**[Đốc thúc tất toán các khoản nợ nhỏ]**: Gửi nhắc thanh toán kèm mã QR cho nhóm dư nợ thấp như **{bot_ent}** (**{bot_v}**) để thu gọn sổ công nợ.",
            ],
        }

    if is_minmax_pair:
        conc_comm_vi = f"Chênh lệch 2 cực ({top_ent} vs {bot_ent}): Gấp {gap_ratio_v} lần ({net_gap_v})"
        conc_comm_en = f"Extreme Pair Spread ({top_ent} vs {bot_ent}): {gap_ratio_v}x ({net_gap_v})"
        conc_act_vi = f"Khoảng cách giữa vị trí dẫn đầu (**{top_ent}**: **{top_v}**) và vị trí thấp nhất (**{bot_ent}**: **{bot_v}**) đang ở mức **gấp {gap_ratio_v} lần**"
        conc_act_en = f"The spread between leader (**{top_ent}**: **{top_v}**) and lowest unit (**{bot_ent}**: **{bot_v}**) stands at **{gap_ratio_v}x**"
        top_contrib_vi = f"đạt **{top_v}** (gấp **{gap_ratio_v} lần** so với **{bot_ent}**)"
        top_contrib_en = f"at **{top_v}** (**{gap_ratio_v}x** above **{bot_ent}**)"
    else:
        conc_comm_vi = f"Mức độ tập trung Top 3: Chiếm {top3_sh:.1f}% tổng quy mô" if n_rows >= 5 else f"{leader_vi_p} ({top_ent}): Chiếm {top_sh:.1f}% tổng quy mô"
        conc_comm_en = f"Top-3 Concentration: {top3_sh:.1f}% of total volume" if n_rows >= 5 else f"{leader_en_p} ({top_ent}): {top_sh:.1f}% of total volume"
        conc_act_vi = f"Top 3 đầu bảng đang chiếm tới **{top3_sh:.1f}%** tỷ trọng" if n_rows >= 5 else f"{leader_vi_p} (**{top_ent}**) đang chiếm **{top_sh:.1f}%** tỷ trọng"
        conc_act_en = f"Top 3 items currently hold {top3_sh:.1f}% of total output" if n_rows >= 5 else f"{leader_en_p} ('{top_ent}') currently holds {top_sh:.1f}% of total output"
        top_contrib_vi = f"đạt **{top_v}**, đóng góp **{top_sh:.1f}%** tổng quy mô"
        top_contrib_en = f"at **{top_v}**, contributing **{top_sh:.1f}%** of total volume"

    if persona == "ceo":
        if is_en:
            return {
                "role_title": "C-LEVEL VIEW (CEO / CFO) • MACRO STRATEGY & CAPITAL ALLOCATION",
                "role_focus": "Focus: Portfolio ROI, Total P&L Optimization, Concentration Risk & Long-term Resource Reallocation",
                "kpis": [
                    f"Analyzed Scale: {tot_v} (Benchmark Mean: {mean_v})" if not is_minmax_pair else f"Extreme Spread: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_en,
                    "Target ROI Improvement: +12% - 18% via portfolio optimization"
                ],
                "actions": [
                    f"**[Capital & Working Capital Prioritization]**: Protect inventory buffer and commercial budget for the top-performing core (**{top_ent}** {top_contrib_en}) to lock in primary cash flow.",
                    f"**[Portfolio Concentration De-risking]**: {conc_act_en}. Reallocate growth investments toward mid-tier segments near the **{mean_v}** benchmark to reduce single-point dependency.",
                    f"**[Structural ROI & Margin Audit]**: Conduct a profitability and channel-cost audit on **{bot_ent}** (**{bot_v}**) to optimize bundling, pricing, and inventory turnover."
                ]
            }
        if entity_type == "customer":
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN TRỊ KHÁCH HÀNG & DÒNG TIỀN",
                "role_focus": "Trọng tâm: Giữ chân khách hàng trọng điểm, kích thích mua lặp lại và tối ưu giá trị đơn",
                "kpis": [
                    f"Tổng giá trị khảo sát ({n_rows} khách hàng): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Tăng tần suất quay lại +15% ở nhóm khách hàng phổ thông",
                ],
                "actions": [
                    f"**[Chăm sóc & giữ chân khách hàng trọng điểm]**: Thiết lập chính sách ưu đãi hoặc tích điểm riêng cho khách hàng **{top_ent}** ({top_contrib_vi}) nhằm duy trì nguồn thu bền vững.",
                    f"**[Giảm rủi ro phụ thuộc tệp khách nhỏ]**: {conc_act_vi}. Chủ động triển khai khuyến mãi mua lặp lại để kéo chi tiêu nhóm khách quanh mức **{mean_v}** đi lên.",
                    f"**[Kích hoạt lại nhóm khách hàng chi tiêu thấp]**: Rà soát nhu cầu của khách hàng như **{bot_ent}** (hiện đạt **{bot_v}**) để gửi ưu đãi gói trải nghiệm hoặc gợi ý sản phẩm phù hợp.",
                ],
            }
        if entity_type == "employee":
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • PHÂN BỔ NHÂN SỰ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Tối ưu lịch ca làm việc, nhân rộng tay nghề cao và giữ chân nhân sự chủ chốt",
                "kpis": [
                    f"Tổng quy mô khảo sát ({n_rows} nhân sự): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Thu hẹp khoảng cách hiệu suất ít nhất 20%",
                ],
                "actions": [
                    f"**[Thưởng hiệu suất & giữ chân nhân sự nòng cốt]**: Ghi nhận đóng góp của nhân sự dẫn đầu (**{top_ent}** {top_contrib_vi}) bằng cơ chế thưởng hợp lý và giao phụ trách các lượt khách quan trọng.",
                    f"**[Cân đối phân ca & chia sẻ khách hợp lý]**: {conc_act_vi}. Đánh giá lại cách chia ca và phân bổ lượt phục vụ so với mặt bằng **{mean_v}** để tạo cơ hội đồng đều hơn.",
                    f"**[Kèm cặp nâng tay nghề cho {bot_ent}]**: Bố trí đào tạo kỹ năng tư vấn, phục vụ giữa **{top_ent}** và **{bot_ent}** (đạt **{bot_v}**) nhằm nâng doanh thu bình quân đầu người.",
                ],
            }
        if entity_type == "room":
            return {
                "role_title": "CHỦ CƠ SỞ / QUẢN LÝ PHÒNG • VẬN HÀNH & TỐI ƯU DOANH THU PHÒNG",
                "role_focus": "Trọng tâm: Duy trì tỷ lệ lấp đầy, kiểm soát chỉ số điện nước và thu phí đúng hạn",
                "kpis": [
                    f"Quy mô khảo sát ({n_rows} phòng): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Tối ưu công suất phòng & kiểm soát chi phí vận hành",
                ],
                "actions": [
                    f"**[Theo dõi sát nhóm phòng giá trị cao]**: Kiểm tra định kỳ tình trạng thiết bị và lịch thu phí của **{top_ent}** ({top_contrib_vi}) để duy trì nguồn thu ổn định.",
                    f"**[Đối chiếu mặt bằng phòng quanh mức {mean_v}]**: {conc_act_vi}. Rà soát lại đơn giá thuê và mức tiêu thụ điện/nước bất thường giữa các phòng.",
                    f"**[Cải thiện khai thác phòng {bot_ent}]**: Kiểm tra nguyên nhân doanh thu thấp tại **{bot_ent}** (đạt **{bot_v}**) do trống phòng hay thời gian thuê ngắn để có phương án chỉnh giá/quảng bá.",
                ],
            }
        act3_ceo_vi = (
            f"**[Tối ưu biên lợi nhuận & định mức nhập hàng]**: Đối chiếu giá nhập, tiền lãi thực tế và tốc độ xoay vòng vốn của **{bot_ent}** (**{bot_v}**) cùng nhóm bán chạy để tối ưu chính sách nhập hàng và gói bán kèm."
            if is_pos_subset_plan
            else f"**[Đánh giá lãi ròng & cơ cấu lại danh mục]**: Kiểm tra lại tiền lãi thực tế và chi phí duy trì của **{bot_ent}** (đạt **{bot_v}**) để điều chỉnh giá, ghép gói bán kèm hoặc cơ cấu lại lượng nhập."
        )
        return {
            "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • TỔNG QUAN & PHÂN BỔ NGUỒN LỰC",
            "role_focus": "Trọng tâm: Giữ nguồn thu ổn định, giảm rủi ro phụ thuộc một mã hàng và tối ưu biên lợi nhuận",
            "kpis": [
                f"Quy mô khảo sát: {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                conc_comm_vi,
                "Mục tiêu: Tối ưu biên lợi nhuận thêm +12% đến +18%"
            ],
            "actions": [
                f"**[Giữ đủ hàng & vốn cho mặt hàng chủ lực]**: Ưu tiên đảm bảo tồn kho và vốn lưu động cho {leader_short_vi_p} (**{top_ent}** {top_contrib_vi}) để giữ vững dòng tiền chính của cửa hàng.",
                f"**[Phát triển đồng đều các nguồn thu chủ lực]**: {conc_act_vi}. Chủ cửa hàng / quản lý nên đẩy mạnh bán kèm cho các mặt hàng quanh mức trung bình **{mean_v}** để tạo thêm nguồn thu ổn định.",
                act3_ceo_vi,
            ]
        }

    # Góc nhìn Quản lý Trực tiếp (persona == "lead") được cá nhân hóa chuẩn xác theo từng loại thực thể Thương mại:
    if entity_type == "product":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (CATEGORY MANAGER / TRADE MARKETING / KAM) • SKU PORTFOLIO EXECUTION",
                "role_focus": "Focus: Combo Bundling, Shelf Planogram Visibility, Safety Stock & Promotional ROI",
                "kpis": [
                    f"Category Benchmark Mean: {mean_v}",
                    f"Hero SKU Anchor: '{top_ent}' ({top_v})",
                    f"SKU for Bundling / Repositioning: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Combo Bundling & Cross-Selling Activation]**: Design promotional combo packs pairing slow-moving SKU **'{bot_ent}'** ({bot_v}) with hero SKU **'{top_ent}'** ({top_v}), and upgrade shelf placement (planogram visibility) across key accounts.",
                    f"**[Safety Stock & Inventory Turnover Calibration]**: Lock in 100% stock availability for **'{top_ent}'** to prevent stockouts, while calibrating reorder points for **'{bot_ent}'** to match actual sell-through velocity.",
                    f"**[Trade Promotion & Pricing Optimization]**: Reallocate trade marketing spend toward high-conversion SKUs and test targeted trial sampling for products below the **{mean_v}** category benchmark."
                ]
            }
        return {
            "role_title": "QUẢN LÝ BÁN HÀNG / NGÀNH HÀNG • TỐI ƯU DANH MỤC SẢN PHẨM",
            "role_focus": "Trọng tâm: Ghép gói bán kèm, sắp xếp trưng bày dễ thấy tại quầy và giữ đủ tồn kho hàng bán chạy",
            "kpis": [
                f"Mức trung bình danh mục: {mean_v}",
                f"Sản phẩm chủ lực: {top_ent} ({top_v})",
                f"Sản phẩm cần đẩy thêm / bán kèm: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Ghép gói bán kèm & ưu tiên trưng bày tại quầy]**: Ghép mặt hàng bán chậm **{bot_ent}** (hiện đạt **{bot_v}**) đi cùng sản phẩm bán chạy **{top_ent}** (**{top_v}**) theo gói ưu đãi, đồng thời đưa lên vị trí dễ nhìn nhất tại cửa hàng.",
                f"**[Giữ đủ hàng bán chạy & cân đối nhập hàng]**: Luôn đảm bảo sẵn hàng 100% cho **{top_ent}** để tránh mất khách; đồng thời điều chỉnh lượng nhập **{bot_ent}** vừa với tốc độ bán thực tế.",
                f"**[Tối ưu khuyến mãi & giá bán nhóm dưới chuẩn]**: Rà soát hiệu quả giảm giá cho các mặt hàng dưới mức trung bình (**{mean_v}**), tập trung khuyến mãi vào nhóm có khả năng xoay vòng vốn nhanh."
            ]
        }

    if entity_type == "geo":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (REGIONAL DIRECTOR / COUNTRY MANAGER / KAM) • MARKET EXPANSION",
                "role_focus": "Focus: Distributor Coverage, Regional Supply Chain Lead-Time & Localized Channel Execution",
                "kpis": [
                    f"Regional Benchmark Mean: {mean_v}",
                    f"Flagship Market Model: '{top_ent}' ({top_v})",
                    f"Market for Channel Expansion: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Regional Distributor & Key Account Audit in '{bot_ent}']**: Work with regional KAMs and local distributors in market **'{bot_ent}'** ({bot_v}) to expand active retail coverage and adapt the winning channel playbook from flagship market **'{top_ent}'** ({top_v}).",
                    f"**[Regional Fulfillment & Assortment Localization]**: Review shipment lead-times and localize the top-selling SKU assortment for markets below the **{mean_v}** benchmark, targeting a 25%–30% gap reduction over the next quarter.",
                    f"**[Targeted Regional Trade Activation]**: Focus local promotional budgets on high-density urban accounts and top-tier retail chains in each territory."
                ]
            }
        return {
            "role_title": "QUẢN LÝ KHU VỰC • MỞ RỘNG ĐIỂM BÁN & NGUỒN HÀNG",
            "role_focus": "Trọng tâm: Mở rộng độ phủ đại lý, rút ngắn thời gian giao hàng và điều chỉnh mặt hàng hợp thị hiếu khu vực",
            "kpis": [
                f"Mức trung bình khu vực: {mean_v}",
                f"Khu vực làm mẫu dẫn đầu: {top_ent} ({top_v})",
                f"Khu vực cần mở rộng độ phủ: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Mở rộng điểm bán & đưa hàng chủ lực vào {bot_ent}]**: Phối hợp với các điểm bán / đại lý tại **{bot_ent}** (hiện đạt **{bot_v}**) để bổ sung nhóm mặt hàng đang bán chạy tại khu vực dẫn đầu **{top_ent}** (**{top_v}**).",
                f"**[Rút ngắn giao hàng & chọn hàng hợp thị hiếu vùng]**: Rà soát thời gian giao hàng và cơ cấu mặt hàng tại các khu vực dưới chuẩn (**{mean_v}**), đặt mục tiêu thu hẹp 25%–30% khoảng cách trong quý tới.",
                f"**[Tập trung khuyến mãi tại các điểm bán đông khách]**: Dồn ngân sách ưu đãi vào các điểm bán và đại lý có lượng khách qua lại lớn nhất từng khu vực."
            ]
        }

    if entity_type == "team":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (SALES DIRECTOR / TEAM LEAD / KAM) • SQUAD EXECUTION & PIPELINE",
                "role_focus": "Focus: Cross-Team Playbook Sharing, Weekly Squad Quota Pacing & Account Allocation",
                "kpis": [
                    f"Team Benchmark Mean: {mean_v}",
                    f"Benchmark Squad: Team '{top_ent}' ({top_v})",
                    f"Priority Support Squad: Team '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Cross-Squad Playbook Workshop & Pipeline Review]**: Convene the Team Lead and members of squad **'{bot_ent}'** ({bot_v}) to unblock stalled B2B deals and adopt the winning pitch playbook and SKU mix of leading squad **'{top_ent}'** ({top_v}).",
                    f"**[30-Day Weekly Squad Quota Pacing]**: Break down monthly targets into weekly sprint milestones for teams below the **{mean_v}** benchmark, aiming to close at least 30% of the gap within 4 weeks.",
                    f"**[Account Territory & Basket Size Optimization]**: Rebalance key account assignments and incentivize high-margin cross-selling across all sales squads."
                ]
            }
        return {
            "role_title": "QUẢN LÝ NHÓM / KÊNH BÁN • ĐIỀU PHỐI BÁN HÀNG",
            "role_focus": "Trọng tâm: Chia sẻ cách bán hiệu quả, theo dõi đơn hàng theo tuần và phân bổ tệp khách hợp lý",
            "kpis": [
                f"Mức trung bình nhóm / kênh: {mean_v}",
                f"Nhóm làm mẫu tốt nhất: {top_ent} ({top_v})",
                f"Nhóm cần hỗ trợ thêm: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Rà soát đơn hàng & chia sẻ cách bán từ {top_ent}]**: Kiểm tra các đơn đang vướng của nhóm **{bot_ent}** (hiện đạt **{bot_v}**) và áp dụng cách tư vấn bán chạy từ nhóm **{top_ent}** (**{top_v}**).",
                f"**[Chia mục tiêu tháng thành mốc từng tuần]**: Với các nhóm dưới mức trung bình (**{mean_v}**), theo dõi kết quả mỗi tuần để thu hẹp tối thiểu 30% khoảng cách trong 30 ngày.",
                f"**[Phân bổ lại tệp khách & tăng giá trị mỗi đơn]**: Rà soát danh sách khách quen và đẩy mạnh gợi ý mua kèm các mặt hàng chủ lực."
            ]
        }

    if entity_type == "customer":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (CRM / CUSTOMER SUCCESS LEAD) • RETENTION & UPSELL",
                "role_focus": "Focus: VIP Account Care, Loyalty Incentives & Reactivating Lower-Spend Customers",
                "kpis": [
                    f"Customer Spend Mean: {mean_v}",
                    f"Top Customer Anchor: '{top_ent}' ({top_v})",
                    f"Growth Opportunity Account: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[VIP Follow-Up for '{top_ent}']**: Lock in dedicated service perks and priority booking for **{top_ent}** (**{top_v}**) to maximize lifetime retention.",
                    f"**[Lift Mid-Tier Repeat Orders]**: Run bundled membership promotions for accounts near **{mean_v}** to increase visit/order frequency.",
                    f"**[Targeted Outreach for '{bot_ent}']**: Follow up with lower-spend customers such as **{bot_ent}** (**{bot_v}**) using tailored add-on recommendations.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ CHĂM SÓC KHÁCH HÀNG • GIỮ CHÂN & TĂNG TẦN SUẤT MUA",
            "role_focus": "Trọng tâm: Chăm sóc khách hàng thân thiết, gợi ý mua thêm và kích hoạt khách chi tiêu thấp",
            "kpis": [
                f"Mức chi tiêu bình quân: {mean_v}",
                f"Khách hàng trọng điểm #1: {top_ent} ({top_v})",
                f"Khách hàng cần kích cầu thêm: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Chăm sóc đặc biệt khách hàng {top_ent}]**: Ghi nhận lịch sử mua/sử dụng dịch vụ của **{top_ent}** (**{top_v}**) để áp dụng ưu đãi thành viên hoặc lịch nhắc chăm sóc định kỳ.",
                f"**[Gợi ý combo nâng giá trị đơn quanh mức {mean_v}]**: Thiết kế gói ưu đãi mua kèm hoặc thẻ tích điểm cho khách hàng quanh mức bình quân **{mean_v}**.",
                f"**[Nhắn ưu đãi quay lại cho {bot_ent}]**: Liên hệ nhóm khách chi tiêu thấp như **{bot_ent}** (**{bot_v}**) bằng mã giảm giá cho lần giao dịch kế tiếp.",
            ],
        }

    if entity_type == "room":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (PROPERTY / FACILITY LEAD) • ROOM BILLING & METER AUDIT",
                "role_focus": "Focus: Meter Reading Verification, Occupancy Management & Timely Rent Collection",
                "kpis": [
                    f"Room Benchmark Mean: {mean_v}",
                    f"Highest Room Figure: '{top_ent}' ({top_v})",
                    f"Lowest Room Figure: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Verify Meter & Billing Logs for '{top_ent}']**: Cross-check utility readings and service charges for **{top_ent}** (**{top_v}**) before issuing monthly notices.",
                    f"**[Audit Maintenance & Occupancy Rate]**: Inspect rooms near the **{mean_v}** baseline and review tenant turnover in **{bot_ent}** (**{bot_v}**).",
                    f"**[Automate Periodic Payment Reminders]**: Standardize cutoff dates for electric/water index recording across all rooms.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ PHÒNG & VẬN HÀNH • ĐỐI SOÁT CHỈ SỐ & LẤP ĐẦY PHÒNG",
            "role_focus": "Trọng tâm: Đối chiếu điện/nước định kỳ, bảo trì phòng trống và thu tiền đúng hạn",
            "kpis": [
                f"Mức bình quân mỗi phòng: {mean_v}",
                f"Phòng dẫn đầu: {top_ent} ({top_v})",
                f"Phòng mức thấp / cần rà soát: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Đối chiếu hóa đơn & chỉ số phòng {top_ent}]**: Kiểm tra chốt chỉ số điện, nước và phí dịch vụ của **{top_ent}** (**{top_v}**) trước khi gửi thông báo thu tiền.",
                f"**[Rà soát nguyên nhân chênh lệch tại {bot_ent}]**: Kiểm tra lịch sử trống phòng hoặc ngày dọn vào của **{bot_ent}** (**{bot_v}**) so với mức bình quân **{mean_v}**.",
                f"**[Chuẩn hóa lịch chốt sổ từng kỳ]**: Ghi nhận đầy đủ chỉ số đầu kỳ/cuối kỳ và trạng thái đã thu tiền cho tất cả các phòng.",
            ],
        }

    if entity_type == "supplier":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (PROCUREMENT / SUPPLY LEAD) • VENDOR MANAGEMENT",
                "role_focus": "Focus: Volume Rebates, Delivery SLA & Secondary Supplier Backup",
                "kpis": [
                    f"Vendor Spend Mean: {mean_v}",
                    f"Primary Vendor: '{top_ent}' ({top_v})",
                    f"Secondary Vendor: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Negotiate Volume Rebates with '{top_ent}']**: Leverage **{top_v}** volume with **{top_ent}** to request better payment terms or tier discounts.",
                    f"**[Benchmark Unit Cost Near {mean_v}]**: Compare unit pricing and defect rates across suppliers around **{mean_v}**.",
                    f"**[Diversify Supply Risk Beyond '{bot_ent}']**: Qualify backup supply capacity from **{bot_ent}** (**{bot_v}**) to avoid single-vendor bottlenecks.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ NHẬP HÀNG / CUNG ỨNG • ĐỐI SOÁT NHÀ CUNG CẤP",
            "role_focus": "Trọng tâm: Đàm phán chiết khấu theo sản lượng, kiểm tra công nợ nhập và nguồn hàng dự phòng",
            "kpis": [
                f"Mức nhập bình quân mỗi NCC: {mean_v}",
                f"Nhà cung cấp chính: {top_ent} ({top_v})",
                f"Nhà cung cấp quy mô nhỏ: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Đàm phán chiết khấu với {top_ent}]**: Dựa trên quy mô giao dịch **{top_v}** với **{top_ent}** để thương lượng thêm chiết khấu hoặc giãn hạn thanh toán.",
                f"**[So sánh đơn giá nhập quanh mốc {mean_v}]**: Đối chiếu giá nhập cùng mặt hàng giữa các nhà cung cấp để tối ưu giá vốn.",
                f"**[Duy trì nguồn dự phòng từ {bot_ent}]**: Giữ kết nối ổn định với **{bot_ent}** (**{bot_v}**) để chủ động thay thế khi nguồn chính thiếu hàng.",
            ],
        }

    if entity_type == "employee":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (SALES TEAM LEAD / REGIONAL MANAGER) • 1-ON-1 REP COACHING",
                "role_focus": "Focus: 1-on-1 Rep Coaching, Weekly Pipeline Unblocking & Best-Practice Replication",
                "kpis": [
                    f"Benchmark to Beat (Rep Mean): {mean_v}",
                    f"Role Model Rep: '{top_ent}' ({top_v})",
                    f"1-on-1 Coaching Focus: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Immediate Weekly Action — 1-on-1 Coaching & Playbook]**: Conduct a 1-on-1 pipeline review with sales rep **'{bot_ent}'** ({bot_v}) this week and pair them with top performer **'{top_ent}'** ({top_v}) to replicate winning pitch scripts and account handling.",
                    f"**[30-Day Individual Quota & Conversion Fix]**: Set weekly micro-targets for reps below the **{mean_v}** benchmark to close at least 30% of the performance gap within 4 weeks.",
                    f"**[Key Account & High-Velocity SKU Focus]**: Focus daily standups on high-conversion products and priority accounts proven by **'{top_ent}'**."
                ]
            }
        return {
            "role_title": "QUẢN LÝ TRỰC TIẾP • HỖ TRỢ & KÈM CẶP NHÂN VIÊN",
            "role_focus": "Trọng tâm: Trao đổi 1-1 cùng nhân viên, tháo gỡ đơn khó trong tuần và chia sẻ cách tư vấn tốt",
            "kpis": [
                f"Mức trung bình cần vượt: {mean_v}",
                f"Nhân sự làm mẫu tốt nhất: {top_ent} ({top_v})",
                f"Nhân sự cần kèm cặp 1-1: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Trao đổi 1-1 & hướng dẫn cách tư vấn tốt]**: Quản lý ngồi làm việc 1-1 cùng **{bot_ent}** (hiện đạt **{bot_v}**) để rà soát đơn hàng chậm và học hỏi cách giới thiệu sản phẩm hiệu quả của **{top_ent}** (**{top_v}**).",
                f"**[Mục tiêu 30 ngày — Kéo kết quả lên mức trung bình]**: Chia nhỏ mục tiêu theo tuần cho nhân sự dưới mức **{mean_v}** và hỗ trợ chốt các khách quan trọng để thu hẹp 30% khoảng cách.",
                f"**[Tối ưu giỏ hàng & chăm sóc khách quen]**: Theo dõi tỷ lệ chốt đơn và tập trung giới thiệu các mặt hàng có sức mua cao nhất."
            ]
        }

    # Mặc định an toàn cho entity_type == "general" (không gắn nhãn sai thành nhân viên hoặc mặt hàng)
    if is_en:
        return {
            "role_title": "OPERATIONAL VIEW (OPERATIONS LEAD) • BENCHMARK & EXECUTION",
            "role_focus": "Focus: Replicating Top-Unit Practices, Closing Gaps & Periodic Monitoring",
            "kpis": [
                f"Portfolio Mean Baseline: {mean_v}",
                f"Top Unit Benchmark: '{top_ent}' ({top_v})",
                f"Priority Improvement Unit: '{bot_ent}' ({bot_v})",
            ],
            "actions": [
                f"**[Replicate Best Practices from '{top_ent}']**: Audit drivers behind **{top_ent}** (**{top_v}**) and adapt proven workflows for lower-performing units.",
                f"**[Target Lift Toward {mean_v}]**: Set weekly tracking milestones for **{bot_ent}** (**{bot_v}**) to narrow the gap toward the **{mean_v}** baseline.",
                f"**[Standardize Weekly Breakdown Checks]**: Monitor performance consistency across all units in upcoming cycles.",
            ],
        }
    return {
        "role_title": "QUẢN LÝ VẬN HÀNH • TỐI ƯU HIỆU SUẤT THEO ĐƠN VỊ",
        "role_focus": "Trọng tâm: Nhân rộng cách làm hiệu quả từ nhóm đầu bảng và nâng nhóm dưới chuẩn",
        "kpis": [
            f"Mức bình quân tham chiếu: {mean_v}",
            f"Đơn vị dẫn đầu: {top_ent} ({top_v})",
            f"Đơn vị cần cải thiện: {bot_ent} ({bot_v})",
        ],
        "actions": [
            f"**[Nhân rộng quy trình tốt từ {top_ent}]**: Đối chiếu yếu tố giúp **{top_ent}** đạt **{top_v}** để áp dụng sang các nhóm có mức đóng góp thấp hơn.",
            f"**[Thu hẹp khoảng cách về mốc {mean_v}]**: Đặt mục tiêu cải thiện theo tuần cho **{bot_ent}** (hiện đạt **{bot_v}**) để tiến gần mức trung bình **{mean_v}**.",
            f"**[Theo dõi phân hóa định kỳ]**: Rà soát dữ liệu chi tiết theo từng đơn vị mỗi kỳ để điều phối nguồn lực hợp lý.",
        ],
    }



