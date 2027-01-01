"""Shared Vietnamese/English column label formatter (server-safe, zero UI dependencies)."""

import re
import unicodedata
from server.shared.column_labels.map_a import _VI_COLUMN_MAP_A
from server.shared.column_labels.map_b import _VI_COLUMN_MAP_B

VI_COLUMN_MAP = {**_VI_COLUMN_MAP_A, **_VI_COLUMN_MAP_B}

_VN_EXACT_ABBR = {
    "tong_t_tien": "Tổng tiền",
    "t_tien": "Tổng tiền",
    "ng_ap_dung": "Ngày áp dụng",
    "g_moi": "Giá mới",
    "g_cu": "Giá cũ",
    "g_nhap": "Giá nhập",
    "g_ban": "Giá bán",
    "ng_pn": "Ngày phiếu nhập",
    "ng_px": "Ngày phiếu xuất",
    "ng_dat": "Ngày đặt",
    "ngay_dat": "Ngày đặt",
    "ten_mh": "Tên mặt hàng",
    "ma_mh": "Mã mặt hàng",
    "sl_huy": "Số lượng hủy",
    "sl_ban": "Số lượng bán",
    "sl_dat": "Số lượng đặt",
    "sl_ton": "Số lượng tồn",
    "sl_nhap": "Số lượng nhập",
    "c_lai": "Còn lại",
    "con_lai": "Còn lại",
    "so_dh": "Số đơn hàng",
    "ten_kh": "Tên khách hàng",
}

_VN_TOKEN_ABBR = {
    "tong": "Tổng",
    "t": "Tổng",
    "tien": "tiền",
    "ng": "Ngày",
    "ngay": "Ngày",
    "ap": "áp",
    "dung": "dụng",
    "dat": "đặt",
    "g": "Giá",
    "gia": "Giá",
    "moi": "mới",
    "cu": "cũ",
    "nhap": "nhập",
    "ban": "bán",
    "pn": "phiếu nhập",
    "px": "phiếu xuất",
    "ten": "Tên",
    "ma": "Mã",
    "mh": "mặt hàng",
    "sl": "Số lượng",
    "huy": "hủy",
    "ton": "tồn",
    "c": "Còn",
    "lai": "lại",
    "dh": "đơn hàng",
    "kh": "khách hàng",
    "ncc": "nhà cung cấp",
}

_SHORT_TRIGGER_TOKENS = {"t", "ng", "g", "pn", "px", "mh", "sl", "c", "dh", "kh", "ncc"}

_INLINE_PHRASE_PATTERNS = (
    (re.compile(r"\b(?:tổng|tong)\s+t[\s_]+ti(?:e|ề)n\b", re.IGNORECASE), "tổng tiền"),
    (re.compile(r"\bt[\s_]+ti(?:e|ề)n\b", re.IGNORECASE), "tổng tiền"),
    (re.compile(r"\bng[\s_]+(?:ap|áp)[\s_]+(?:dung|dụng)\b", re.IGNORECASE), "ngày áp dụng"),
    (re.compile(r"\bg[\s_]+(?:moi|mới)\b", re.IGNORECASE), "giá mới"),
    (re.compile(r"\bg[\s_]+(?:cu|cũ)\b", re.IGNORECASE), "giá cũ"),
    (re.compile(r"\bg[\s_]+(?:nhap|nhập)\b", re.IGNORECASE), "giá nhập"),
    (re.compile(r"\bg[\s_]+(?:ban|bán)\b", re.IGNORECASE), "giá bán"),
    (re.compile(r"\bng[\s_]+pn\b", re.IGNORECASE), "ngày phiếu nhập"),
    (re.compile(r"\bng[\s_]+px\b", re.IGNORECASE), "ngày phiếu xuất"),
    (re.compile(r"\b(?:ten|tên)[\s_]+mh\b", re.IGNORECASE), "tên mặt hàng"),
    (re.compile(r"\b(?:ma|mã)[\s_]+mh\b", re.IGNORECASE), "mã mặt hàng"),
    (re.compile(r"\bsl[\s_]+(?:huy|hủy)\b", re.IGNORECASE), "số lượng hủy"),
    (re.compile(r"\bsl[\s_]+(?:ban|bán)\b", re.IGNORECASE), "số lượng bán"),
    (re.compile(r"\bsl[\s_]+(?:dat|đặt)\b", re.IGNORECASE), "số lượng đặt"),
    (re.compile(r"\bsl[\s_]+(?:ton|tồn)\b", re.IGNORECASE), "số lượng tồn"),
    (re.compile(r"\bsl[\s_]+(?:nhap|nhập)\b", re.IGNORECASE), "số lượng nhập"),
    (re.compile(r"\bc[\s_]+(?:lai|lại)\b", re.IGNORECASE), "còn lại"),
    (re.compile(r"\b(?:so|số)[\s_]+dh\b", re.IGNORECASE), "số đơn hàng"),
)


def _strip_vn_accents_ascii(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", str(text or ""))
    no_marks = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return no_marks.replace("đ", "d").replace("Đ", "D")


def expand_vn_abbreviations(col_str: str) -> str:
    """Decode Vietnamese SME abbreviated column identifiers (including mixed-diacritic / space-separated headers)."""
    if not col_str:
        return ""
    ascii_raw = _strip_vn_accents_ascii(str(col_str).strip())
    snake = re.sub(r"([a-z])([A-Z])", r"\1_\2", ascii_raw).lower()
    snake = re.sub(r"[^a-z0-9]+", "_", snake).strip("_")
    if snake in _VN_EXACT_ABBR:
        return _VN_EXACT_ABBR[snake]
    tokens = [tok for tok in snake.split("_") if tok]
    if len(tokens) < 2:
        return ""
    if any(tk in _SHORT_TRIGGER_TOKENS for tk in tokens):
        if f"{tokens[0]}_{tokens[1]}" in _VN_EXACT_ABBR:
            head = _VN_EXACT_ABBR[f"{tokens[0]}_{tokens[1]}"]
            tail_tokens = [_VN_TOKEN_ABBR.get(tk, tk) for tk in tokens[2:]]
            out = " ".join([head, *tail_tokens]).strip()
        else:
            expanded = [_VN_TOKEN_ABBR.get(tk, tk) for tk in tokens]
            out = " ".join(expanded).strip()
        out = re.sub(r"\b(Tổng)\s+\1\b", r"\1", out, flags=re.IGNORECASE)
        return out[:1].upper() + out[1:]
    return ""


def clean_vn_display_text(text: str) -> str:
    """Replace raw SME column abbreviations inside user-facing sentences, prompts, or saved thread titles."""
    if not text:
        return ""
    out = str(text)
    was_upper_start = out[:1].isupper()
    for pat, repl in _INLINE_PHRASE_PATTERNS:
        out = pat.sub(repl, out)
    out = re.sub(r"\b(tổng)\s+\1\b", r"\1", out, flags=re.IGNORECASE)
    if was_upper_start and out:
        out = out[:1].upper() + out[1:]
    return out


def format_col_title(col_name: str) -> str:
    """Chuyển đổi tên cột kỹ thuật (e.g. YearsOfService, g_moi, T Tiền) sang tên tiếng Việt dễ hiểu."""
    if not col_name:
        return ""
    col_str = str(col_name).strip()
    norm = re.sub(r"[^a-zA-Z0-9]", "", _strip_vn_accents_ascii(col_str)).lower()
    raw_norm = re.sub(r"[^a-zA-Z0-9]", "", col_str).lower()
    if raw_norm in VI_COLUMN_MAP:
        return VI_COLUMN_MAP[raw_norm]
    abbr_hit = expand_vn_abbreviations(col_str)
    if abbr_hit:
        return abbr_hit
    if any(c in col_str for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđýỳỷỹỵÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐÝỲỶỸỴ"):
        return col_str
    if norm in VI_COLUMN_MAP:
        return VI_COLUMN_MAP[norm]
    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", col_str).replace("_", " ").strip().title()
    try:
        from server.analytics.heuristics import restore_vietnamese_diacritics
        clean = restore_vietnamese_diacritics(clean)
    except Exception:
        pass
    return clean

__all__ = ['VI_COLUMN_MAP', 'clean_vn_display_text', 'expand_vn_abbreviations', 'format_col_title']
