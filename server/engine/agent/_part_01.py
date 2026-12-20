from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

_ENGLISH_KEEP_WORDS = frozenset(
    {
        "bill", "bills", "size", "combo", "order", "orders", "staff", "coffee",
        "milk", "juice", "latte", "tea", "plus", "kids", "cool", "box", "pack",
        "pcs", "ok", "cod", "vat", "zalo", "store", "cash", "phone", "mail",
        "admin", "soda", "extra", "special", "gold", "silver", "max", "mini",
        "pro", "care", "gel", "cream", "spray", "oil", "gas", "led", "pvc",
        "categories", "category", "employees", "employee", "customers", "customer",
        "products", "product", "suppliers", "shippers", "regions", "territories",
        "sales", "revenue", "price", "prices", "status", "details", "units",
    }
)


_TELEX_DOUBLES = (
    ("dd", "d"),
    ("aa", "a"),
    ("ee", "e"),
    ("oo", "o"),
    ("aw", "a"),
    ("ow", "o"),
    ("uw", "u"),
)


_TEENCODE_MAP = {
    "hnay": "hom nay",
    "hqua": "hom qua",
    "bua": "hom",
    "dthu": "doanh thu",
    "bnhiu": "bao nhieu",
    "bnhieu": "bao nhieu",
    "nhiu": "nhieu",
    "bn": "bao nhieu",
    "trc": "truoc",
    "truowcs": "truoc",
    "dc": "duoc",
    "dk": "duoc",
    "duwowcj": "duoc",
    "sl": "so luong",
    "sp": "san pham",
    "kh": "khach hang",
    "nv": "nhan vien",
    "ncc": "nha cung cap",
    "ddon": "don",
    "ddown": "don",
    "ddonw": "don",
    "nguwowif": "nguoi",
    "cuwar": "cua",
    "cuar": "cua",
    "nhieeuf": "nhieu",
    "nhuwngx": "nhung",
    "vaayj": "vay",
    "chieems": "chiem",
    "trawm": "tram",
    "khoong": "khong",
    "toongr": "tong",
    "soos": "so",
    "tieenf": "tien",
    "heets": "het",
    "naof": "nao",
    "nhaats": "nhat",
    "cos": "co",
    "laf": "la",
    "thangs": "thang",
    "ngayf": "ngay",
    "hangf": "hang",
    "giups": "giup",
    "mays": "may",
    "tinhs": "tinh",
    "vaof": "vao",
    "boor": "bo",
    "ngayh": "ngay",
}


def normalize_vn_question(text: str) -> str:
    """
    Normalize accented Vietnamese, teencode (`hnay`, `hqua`, `dthu`, `bnhiu`, `trc`),
    and human Telex typing typos (`naof`, `nhaats`, `cos`, `khoong`, `trawm`)
    strictly for question intent, temporal, and semantic analysis.
    """
    s = norm_vn(text).replace("≥", ">=").replace("≤", "<=").replace("→", " ")
    if not s:
        return ""
    tokens = re.findall(r"[a-z0-9]+|[^a-z0-9\s]+", s)
    out: List[str] = []
    for tok in tokens:
        if not tok.isalnum() or tok.isdigit():
            out.append(tok)
            continue
        if tok in _TEENCODE_MAP:
            out.append(_TEENCODE_MAP[tok])
            continue
        if tok in _ENGLISH_KEEP_WORDS or len(tok) <= 2:
            out.append(tok)
            continue
        w = tok
        for src, dst in _TELEX_DOUBLES:
            if src in w:
                w = w.replace(src, dst)
        if w in _TEENCODE_MAP:
            out.append(_TEENCODE_MAP[w])
            continue
        # Strip conservative single trailing Telex tone modifier on Vietnamese syllables
        m_tone = re.match(r"^([a-z]*[aeiouy][a-z]{0,3}?)(f|s|r|x|j)$", w)
        if m_tone and len(w) >= 3 and w not in _ENGLISH_KEEP_WORDS:
            base = m_tone.group(1)
            # Only strip when ending looks like valid Vietnamese open/coda syllable
            if re.search(r"(?:[aeiouy]|n|m|ng|nh|c|ch|p|t)$", base):
                w = base
        out.append(_TEENCODE_MAP.get(w, w))
    # Collapse glued spacing around punctuation cleanly
    joined = " ".join(out)
    joined = re.sub(r"\s+([/%.,?!:])\s+", r"\1", joined)
    joined = re.sub(r"\s+([?!.,:%])", r"\1", joined)
    return re.sub(r"\s+", " ", joined).strip()


_RULE_CORE = """QUY TẮC CỐT LÕI DATAMATE (ưu tiên README shop nếu khác):
- Doanh thu & Số đơn hợp lệ: bỏ đơn HUỶ và TRẢ HÀNG (kể cả trả 1 phần); đơn đang giao VẪN TÍNH; lọc theo NGÀY ĐẶT. Doanh thu = tổng thành tiền các dòng hàng (đã trừ chiết khấu dòng), KHÔNG trừ giảm giá tổng đơn, KHÔNG cộng VAT/phí ship.
- CHỈ viết điều kiện `WHERE` cho đúng khoảng ngày, trạng thái đơn (`NOT IN (...)`), và đối tượng câu hỏi nhắc tới. TUYỆT ĐỐI KHÔNG tự thêm filter thừa như `da_tra = 0`, `chua_tra = 0`, `don_vi_tinh NOT IN (...)`, hay `so_luong > 0`.
- Làm tròn: tiền và trung bình tiền làm tròn ĐỒNG nguyên `ROUND_HALF_UP(x, 0)`; phần trăm và trung bình khác làm tròn 2 chữ số thập phân (dạng số %: `12.45`, không dùng `0.1245`)."""


_RULE_CUSTOMERS = "- Khách hàng: đơn khách lẻ / vãng lai KHÔNG đếm vào số khách, KHÔNG tính vào top khách hoặc nhóm `lẻ`, nhưng VẪN TÍNH vào tổng doanh thu & tổng nợ shop."


_RULE_DEBT = "- Công nợ: đơn không huỷ (đơn trả hàng VẪN TÍNH nếu còn nợ), bỏ COD & sàn TMĐT khỏi công nợ. Nợ tại ngày X = tổng đơn (sau giảm giá đơn, gồm phí ship) trừ khoản thu đến hết ngày X (>0). Tuổi nợ = `julianday(X) - julianday(ngay_dat)`. Thu/trả nợ = khoản trả SAU ngày mua."


_RULE_RANKING = "- Xếp hạng & Đếm món: 'bán chạy' / 'hot nhất' = tổng SL quy về ĐƠN VỊ CƠ BẢN (bỏ đơn huỷ/trả). Bỏ qua dòng 'Phí phục vụ' khi xếp hạng món (vẫn tính vào doanh thu). Bằng nhau xếp theo mã (hoặc tên) tăng dần. Tồn theo đơn vị lớn trả 2 số `[nguyên, lẻ]`. Khi hỏi đối tượng (thuốc, tên thuốc, món, sản phẩm, mặt hàng, vật liệu, khách hàng, nhà cung cấp, kênh bán, nhóm...) theo chỉ số (doanh thu, thành tiền, số lượng, tiền nhập, công nợ...), mệnh đề `SELECT` BẮT BUỘC phải chọn CẢ cột tên đối tượng VÀ cột chỉ số tổng hợp đi kèm (VD: `SELECT ten_thuoc, ROUND_HALF_UP(SUM(doanh_thu), 0) AS tong_doanh_thu ... GROUP BY ten_thuoc ORDER BY tong_doanh_thu DESC`); TUYỆT ĐỐI KHÔNG chỉ `SELECT` 1 cột tên đối tượng!"


_RULE_INVENTORY_COST = "- Nhập/Kho/Giá vốn/Lãi: tiền nhập tính mọi phiếu nhập không huỷ (kể cả nhập đầu kỳ) theo ngày phiếu; giá nhập BQ = `SUM(thanh_tien)/SUM(so_luong)`. Lãi gộp = doanh thu - `SUM(so_luong * gia_von_dong)`. Lãi ròng = lãi gộp - chi phí. Giá bán ngày D tính cả đơn huỷ/trả."


_RULE_INDUSTRY_PHARMACY = "- Nhà thuốc: thuốc kê đơn lấy theo cột kê đơn trong danh mục thuốc; còn tồn hết hạn `D..D+N` tính theo giá nhập chính lô đó. Hoạt chất phối hợp là loại riêng."


_RULE_INDUSTRY_CAFE = "- Cà phê: size M/L = món có tên kết thúc bằng `(M)` hoặc `(L)` (không phân biệt hoa thường)."


_RULE_INDUSTRY_VLXD = "- VLXD giao nhiều đợt: mỗi đợt của mỗi đơn có ngày giao trong kỳ tính 1 đợt (kể cả đơn sau đó trả hàng)."


_SUBJECTIVE_RE = re.compile(
    r"(?:l[aà]nh ngh[eề]|tay ngh[eề]|l[eễ] ph[eé]p|chu [dđ][aá]o|qu[yý] m[eế]n|th[aá]i [dđ][oộ]|nhi[eệ]t t[iì]nh|ngoan|th[oô]ng minh"
    r"|t[aậ]n t[aâ]m|t[aậ]n t[uụ]y|th[aâ]n thi[eệ]n|vui v[eẻ]|ch[aă]m ch[iỉ]"
    r"|(?:t[aạ]i sao|v[iì] sao|tai sao|vi sao|ly do|nguy[eê]n nh[aâ]n|nguyen nhan).*(?:th[ií]ch|thich|y[eê]u th[ií]ch|[uư]a chu[oộ]ng|ua chuong|h[aà]i l[oò]ng|hai long))",
    re.IGNORECASE,
)


_OUT_OF_SCOPE_ACCENTED_RE = re.compile(
    r"\b(?:"
    r"thời\s+tiết|mưa|trời\s+mưa|có\s+mưa|mưa\s+không|mưa\s+rào|mưa\s+to|trời\s+nắng|nắng\s+nóng|"
    r"nhiệt\s+độ|khí\s+hậu|cơn\s+bão|bão\s+số|áp\s+thấp|độ\s+ẩm|sương\s+mù|tuyết\s+rơi|gió\s+mùa|dự\s+báo\s+thời\s+tiết|"
    r"weather|rain|raining|rainy|sunny|storm|typhoon|humidity|"
    r"giá\s+vàng|giá\s+xăng|bitcoin|ethereum|crypto|tiền\s+ảo|chứng\s+khoán|cổ\s+phiếu|vn-?index|xổ\s+số|vietlott|lô\s+đề|"
    r"bóng\s+đá|world\s+cup|ngoại\s+hạng\s+anh|thủ\s+đô|tổng\s+thống|chủ\s+tịch\s+nước|"
    r"làm\s+thơ|bài\s+thơ|kể\s+chuyện|truyện\s+cười|bài\s+hát|công\s+thức\s+nấu|cách\s+nấu|nấu\s+ăn|"
    r"viết\s+code|viết\s+chương\s+trình|thuật\s+toán|dijkstra|lập\s+trình|mấy\s+giờ\s+rồi|what\s+time\s+is\s+it"
    r")\b",
    re.IGNORECASE,
)


_OUT_OF_SCOPE_UNACCENTED_RE = re.compile(
    r"\b(?:"
    r"thoi\s+tiet|nhiet\s+do|khi\s+hau|du\s+bao\s+thoi\s+tiet|troi\s+(?:mua|nang|lanh|nong|am\s+u)|"
    r"con\s+bao\s+so\s*\d+|sieu\s+bao|ap\s+thap\s+nhiet\s+doi|suong\s+mu|tuyet\s+roi|"
    r"gia\s+vang|gia\s+xang|bitcoin|ethereum|crypto|tien\s+ao|chung\s+khoan|co\s+phieu|vn-?index|xo\s+so|vietlott|"
    r"bong\s+da|world\s+cup|ngoai\s+hang\s+anh|thu\s+do\s+cua|tong\s+thong|chu\s+tich\s+nuoc|"
    r"lam\s+tho|bai\s+tho|ke\s+chuyen|truyen\s+cuoi|bai\s+hat|cong\s+thuc\s+nau|cach\s+nau|nau\s+an|"
    r"viet\s+code|viet\s+chuong\s+trinh|thuat\s+toan|dijkstra|lap\s+trinh|"
    r"bi\s+om|bi\s+sot|dau\s+dau|dau\s+bung|dau\s+hong|buon\s+ngu|kham\s+benh|benh\s+vien"
    r")\b",
    re.IGNORECASE,
)


_NAMED_GEO_PLACE_RE = re.compile(
    r"\b(?:ha\s+noi|hanoi|tp\s*hcm|tphcm|ho\s+chi\s+minh|sai\s+gon|da\s+nang|hai\s+phong|can\s+tho|"
    r"nha\s+trang|da\s+lat|vung\s+tau|bien\s+hoa|binh\s+duong|dong\s+nai|quang\s+ninh|ha\s+long|"
    r"bac\s+ninh|hai\s+duong|nam\s+dinh|thai\s+binh|nghe\s+an|thanh\s+hoa|quy\s+nhon|buon\s+ma\s+thuot|phu\s+quoc|"
    r"tokyo|seoul|bangkok|singapore|beijing|shanghai|london|paris|berlin|new\s+york|seattle|boston|chicago|hyderabad|bangalore|mumbai)\b",
    re.IGNORECASE,
)


_BUSINESS_RELEVANCE_RE = re.compile(
    r"\b(?:"
    r"doanh\s+thu|doanh\s+so|ban|mua|don|ma\s+don|hang|mon|san\s+pham|mat\s+hang|nhom|danh\s+muc|loai|"
    r"khach|nhan\s+vien|nhan\s+su|luong|tien|gia|chi\s+phi|loi\s+nhuan|lai|lo|ton|kho|nhap|xuat|"
    r"no|chua\s+tra|da\s+tra|con\s+thieu|phai\s+thu|thu|chi|tra|huy|hoan|thanh\s+toan|chuyen\s+khoan|tien\s+mat|cod|"
    r"phieu|hoa\s+don|so\s+luong|san\s+luong|hop|thung|chai|goi|vien|loc|tui|cay|tan|m3|bao|lieu|ke\s+don|thuoc|hoat\s+chat|lo\s+hang|han\s+dung|"
    r"dot|giao|chiet\s+khau|giam\s+gia|khuyen\s+mai|thue|vat|kenh|cua\s+hang|chi\s+nhanh|ncc|nha\s+cung\s+cap|"
    r"bang|cot|dong|du\s+lieu|csdl|thong\s+ke|bao\s+cao|chi\s+so|ty\s+le|ti\s+le|ty\s+trong|phan\s+tram|dong\s+gop|"
    r"trung\s+binh|binh\s+quan|tong|top|xep\s+hang|xu\s+huong|danh\s+sach|cao\s+nhat|thap\s+nhat|chenh\s+lech|"
    r"revenue|sales|order|orders|product|products|customer|customers|employee|employees|salary|salaries|department|"
    r"price|cost|profit|stock|inventory|debt|payment|ticket|tickets|boxes|amount|category|categories|table|column"
    r")\b",
    re.IGNORECASE,
)


def check_out_of_scope_or_irrelevant(
    question: str,
    knowledge: Optional[WorkspaceKnowledge] = None,
) -> Optional[str]:
    """Return block reason if question asks about weather/non-business topics or has zero business/schema relevance."""
    q_nfc = normalize_nfc(question or "").strip()
    if not q_nfc:
        return "Câu hỏi rỗng hoặc không hợp lệ."
    q_low = q_nfc.lower()
    qn = normalize_vn_question(q_nfc)

    if _OUT_OF_SCOPE_ACCENTED_RE.search(q_low) or _OUT_OF_SCOPE_UNACCENTED_RE.search(qn):
        return "Câu hỏi thuộc chủ đề ngoài phạm vi dữ liệu kinh doanh của CSDL hiện tại (ví dụ: thời tiết, đời sống, tin tức chung)."

    if re.search(r"\bco\s+mua\s+(?:khong|ko|k)\b", qn) and not re.search(
        r"\b(?:hang|mon|don|san\s+pham|mat\s+hang|khach|ca\s+phe|tra|thuoc|vat\s+lieu|xi\s+mang|cat|gach|da|thep|yen|socola|hop|chai|goi|thung|loc|vien|bao)\b",
        qn,
    ):
        return "Câu hỏi thuộc chủ đề ngoài phạm vi dữ liệu kinh doanh của CSDL hiện tại (ví dụ: thời tiết, đời sống, tin tức chung)."

    # Mask accented weather homographs ('mưa' -> rain, 'nắng' -> sunny, 'bão' -> storm) before unaccented business token check
    q_masked = re.sub(r"\b(?:mưa|trời\s+mưa)\b", "weather_rain", q_low)
    q_masked = re.sub(r"\b(?:nắng|trời\s+nắng)\b", "weather_sunny", q_masked)
    q_masked = re.sub(r"\b(?:bão|cơn\s+bão)\b", "weather_storm", q_masked)
    qn_masked = normalize_vn_question(q_masked)

    has_biz_token = bool(_BUSINESS_RELEVANCE_RE.search(qn_masked))
    has_schema_or_entity = False
    if knowledge is not None:
        ws_tokens = {t.lower() for t in knowledge.workspace.tables} | {
            getattr(c, "sql_name", str(c)).lower()
            for t in knowledge.workspace.tables.values()
            for c in t.columns
        }
        has_schema_or_entity = any(
            len(tok) >= 3 and re.search(rf"\b{re.escape(tok)}\b", qn_masked)
            for tok in ws_tokens
        )
        if not has_schema_or_entity:
            has_schema_or_entity = bool(ground_query_entities(q_nfc, knowledge, max_matches=3))

    if not has_biz_token and not has_schema_or_entity:
        return "Câu hỏi nằm ngoài phạm vi dữ liệu kinh doanh của cơ sở dữ liệu hiện tại."

    return None


@dataclass
class AgentConfig:
    llm_config: Optional[LLMConfig] = None
    max_sql_retries: int = 3
    abstain_threshold: float = 0.52
    sql_timeout_seconds: float = 8.0
    max_rows: int = 500
    enable_preflight_unanswerable: bool = True
    enable_llm_formatter_fallback: bool = True
    use_json_mode: bool = True
    sql_max_tokens: int = 640
    enable_python_sandbox: bool = True
    enable_auto_probe: bool = True
    max_probe_steps: int = 1
    enable_forced_python_escalation: bool = True
    enable_dual_path_consensus: bool = True
    force_stage3_on_custom_backend: bool = False


@dataclass
class QuestionAnalysis:
    expected_type: str  # number, percent, date, boolean, string, list, table
    date_granularity: str = "day"  # day | month
    money_like: bool = False
    is_list_unit_pair: bool = False
    expected_list_len: Optional[int] = None
    expected_table_cols: Optional[List[str]] = None
    temporal_windows: List[Tuple[str, str, str]] = field(default_factory=list)
    temporal_summary: str = ""
    prior_needed_start: Optional[str] = None
    bounded_period: Optional[Tuple[str, str]] = None
    extreme_comparison: Optional[Tuple[int, int, bool]] = None  # (top_n, bottom_n, wants_diff)


@dataclass
class AgentResult:
    question_id: str
    prediction: Dict[str, Any]
    confidence: float
    sql: str = ""
    sql_attempts: int = 0
    error: str = ""
    notes: List[str] = field(default_factory=list)


_VN_ORDINAL_WORD_MAP: Dict[str, int] = {
    "nhat": 1,
    "nhi": 2,
    "hai": 2,
    "ba": 3,
    "tu": 4,
    "bon": 4,
    "nam": 5,
    "sau": 6,
    "bay": 7,
    "tam": 8,
    "chin": 9,
    "muoi": 10,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
}


def _parse_ordinal_token(tok: str) -> Optional[int]:
    t = (tok or "").strip().lower()
    if not t:
        return None
    if t.isdigit():
        val = int(t)
        return val if 2 <= val <= 50 else None
    val = _VN_ORDINAL_WORD_MAP.get(t)
    return val if (val is not None and 2 <= val <= 50) else None

