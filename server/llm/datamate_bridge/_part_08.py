from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _collect_schema_tables_and_cols(
    engine: Any = None,
    schema_context: str = "",
) -> Dict[str, Set[str]]:
    """Extract lowercase {table_name: {col_name, ...}} from SQLAlchemy engine or schema text."""
    table_cols: Dict[str, Set[str]] = {}
    if engine is not None:
        try:
            insp = sa_inspect(engine)
            for tname in insp.get_table_names():
                cols = {str(c["name"]).strip().lower() for c in insp.get_columns(tname) if c.get("name")}
                table_cols[str(tname).strip().lower()] = cols
        except Exception:
            table_cols = {}

    if not table_cols and schema_context:
        for line in (schema_context or "").splitlines():
            line_s = line.strip()
            m = re.match(
                r"^\s*[-*]?\s*(?:Bảng|Table)\s+[`\"']?([a-zA-Z0-9_]+)[`\"']?\s*:\s*(.+)$",
                line_s,
                flags=re.IGNORECASE,
            )
            if not m:
                m_paren = re.match(
                    r"^\s*[-*]?\s*(?:(?:Bảng|Table)\s+)?[`\"']?([a-zA-Z_][a-zA-Z0-9_]*)[`\"']?\s*\(([^()]+)\)\s*$",
                    line_s,
                    flags=re.IGNORECASE,
                )
                if m_paren and "," in m_paren.group(2):
                    m = m_paren
            if not m:
                continue
            tname = m.group(1).strip().lower()
            cols_raw = re.sub(r"\([^)]*\)", "", m.group(2))
            cols = {
                tok.strip(" `\"'").lower()
                for tok in cols_raw.split(",")
                if tok.strip(" `\"'")
            }
            if cols:
                table_cols[tname] = cols
    return table_cols


_HEADCOUNT_SAFE_STOPWORDS = frozenset({
    "nhan", "vien", "su", "nguoi", "ban", "hang", "kinh", "doanh",
    "salesperson", "sales", "person", "rep", "reps", "employee", "employees", "staff", "headcount",
    "team", "doi", "ngu", "nhom", "khu", "vuc", "location", "region", "chi", "nhanh", "vung",
    "co", "bao", "nhieu", "so", "luong", "quy", "mo", "tong", "tat", "ca", "moi", "tung", "theo",
    "phan", "bo", "cau", "chia", "tinh", "dem", "liet", "ke", "thong", "xem", "la",
    "va", "voi", "o", "tai", "trong", "cua", "tu", "den", "cho", "duoc", "nao", "gi", "hien", "nay",
    "cong", "ty", "toan", "truc", "thuoc", "danh", "sach", "ty", "le", "tram",
    "count", "total", "number", "many", "how", "per", "each", "by", "of", "in", "at",
    "the", "are", "is", "there", "percentage", "share", "ratio", "breakdown", "distribution",
})


_HEADCOUNT_ANALYTICS_STOPWORDS = _HEADCOUNT_SAFE_STOPWORDS | frozenset({
    "don", "giao", "dich", "khach", "san", "pham", "category", "size", "ticket", "tickets",
    "ho", "tro", "kenh", "channel", "status", "trang", "thai", "nam", "thang", "quy", "ngay",
    "top", "nhat", "cao", "thap", "it", "chua", "khong", "tren", "duoi", "hon", "dat",
    "doanh", "thu", "hop", "boxes", "loi", "nhuan", "chi", "phi", "gia", "von", "quoc", "gia",
    "dong", "gop", "so", "sanh", "giua", "cac", "nhung", "the", "nao", "nhu", "tang", "giam",
    "truong", "xuat", "sac", "hieu", "suat", "chay", "nhat", "kem", "theo", "va", "hay",
    "muc", "tieu", "phan", "tich", "trung", "binh", "tong", "hop", "thi",
})


def _headcount_residual_tokens(user_query: str) -> Set[str]:
    qn = norm_vn(user_query)
    qn = re.sub(r"^(?:hay\s+)?(?:cho\s+(?:toi\s+)?biet|vui\s+long\s+(?:cho\s+biet|thong\s+ke)|hay\s+)", "", qn)
    tokens = {tok for tok in re.findall(r"[a-z0-9]+", qn) if not tok.isdigit()}
    return tokens - _HEADCOUNT_SAFE_STOPWORDS


def get_ungrounded_headcount_tokens(user_query: str, schema_context: str = "") -> Set[str]:
    """Trả về tập token thuộc tính/chủ đề nhân sự không xuất hiện trong schema khi câu hỏi hỏi đếm/tỷ lệ nhân viên."""
    qn = norm_vn(user_query)
    has_staff = any(k in qn for k in ("nhan vien", "nhan su", "headcount", "salesperson", "sales person", "sales rep", "nguoi ban", "employee", "staff"))
    has_count_or_rate = any(k in qn for k in ("so luong", "quy mo", "bao nhieu", "dem", "phan bo", "co cau", "phan chia", "ty le", "ti le", "phan tram"))
    if not (has_staff and has_count_or_rate):
        return set()
    schema_tokens = set(re.findall(r"[a-z0-9]+", norm_vn(schema_context)))
    tokens = {tok for tok in re.findall(r"[a-z0-9]+", qn) if not tok.isdigit() and len(tok) >= 2}
    return tokens - _HEADCOUNT_ANALYTICS_STOPWORDS - schema_tokens


def has_headcount_qualifier_conflict(user_query: str) -> bool:
    """Trả về True nếu câu hỏi chứa thuộc tính/trạng thái nhân sự hoặc bộ lọc cụ thể, tránh ép về SQL đếm headcount thuần theo Team/Location."""
    q_raw_low = (user_query or "").lower()
    qn = norm_vn(user_query)
    if re.search(
        r"\b(?:lương|thưởng|tuổi|nữ|nam\s+giới|phái\s+nam|nhân\s+viên\s+nam)\b",
        q_raw_low,
    ):
        return True
    if re.search(
        r"\b(?:nghi\s+viec|thoi\s+viec|nghi\s+lam|nghi\s+huu|sa\s+thai|duoi\s+viec|bo\s+viec|da\s+nghi|roi\s+di|con\s+lam|nghi\s+phep|cham\s+cong|thai\s+san|thu\s+viec|thuc\s+tap|hop\s+dong|ky\s+luat|tham\s+nien|vao\s+lam|tuyen\s+dung|tuyen\s+moi|thang\s+chuc|bo\s+nhiem|tien\s+thuong|hoa\s+hong|kpi|do\s+tuoi|tuoi\s+tac|trinh\s+do|bang\s+cap|chuc\s+danh|chuc\s+vu|phong\s+ban|resign(?:ed|ation)?|attrition|turnover|terminat(?:ed|ion)|layoff|laid\s+off|fired|retire(?:d|ment)?|probation|intern(?:ship|s)?|contract|gender|female|age|hire(?:d)?|tenure|bonus|commission|salary|salaries|wage|hyderabad|bangalore|mumbai|seattle|boston|paris|wellington|delish|yummies|jucies|chua\s+ban|chua\s+tung|chua\s+co|ban\s+duoc|dat\s+duoc|khach\s+hang|ticket)\b",
        qn,
    ):
        return True
    return bool(_headcount_residual_tokens(user_query))

