"""Shared Vietnamese/English column label formatter (server-safe, zero UI dependencies)."""

import re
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


def expand_vn_abbreviations(col_str: str) -> str:
    """Decode common Vietnamese SME abbreviated column identifiers into readable labels."""
    if not col_str:
        return ""
    raw = str(col_str).strip()
    snake = re.sub(r"([a-z])([A-Z])", r"\1_\2", raw).lower()
    snake = re.sub(r"[\s\-]+", "_", snake).strip("_")
    if snake in _VN_EXACT_ABBR:
        return _VN_EXACT_ABBR[snake]
    tokens = [tok for tok in snake.split("_") if tok]
    if len(tokens) < 2:
        return ""
    # Replace known two-word prefix pairs first
    if f"{tokens[0]}_{tokens[1]}" in _VN_EXACT_ABBR:
        head = _VN_EXACT_ABBR[f"{tokens[0]}_{tokens[1]}"]
        tail_tokens = [_VN_TOKEN_ABBR.get(tk, tk) for tk in tokens[2:]]
        return " ".join([head, *tail_tokens]).strip()
    # Only expand token-by-token when at least one genuine short abbreviation token is present
    if any(tk in _SHORT_TRIGGER_TOKENS for tk in tokens):
        expanded = [_VN_TOKEN_ABBR.get(tk, tk) for tk in tokens]
        out = " ".join(expanded).strip()
        out = re.sub(r"\b(Tổng)\s+\1\b", r"\1", out, flags=re.IGNORECASE)
        return out[:1].upper() + out[1:]
    return ""


def format_col_title(col_name: str) -> str:
    """Chuyển đổi tên cột kỹ thuật (e.g. YearsOfService, g_moi, tong_t_tien) sang tên tiếng Việt dễ hiểu."""
    if not col_name:
        return ""
    col_str = str(col_name).strip()
    if any(c in col_str for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđýỳỷỹỵÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐÝỲỶỸỴ"):
        return col_str
    norm = re.sub(r"[^a-zA-Z0-9]", "", col_str).lower()
    if norm in VI_COLUMN_MAP:
        return VI_COLUMN_MAP[norm]
    abbr_hit = expand_vn_abbreviations(col_str)
    if abbr_hit:
        return abbr_hit
    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", col_str).replace("_", " ").strip().title()
    try:
        from server.analytics.heuristics import restore_vietnamese_diacritics
        clean = restore_vietnamese_diacritics(clean)
    except Exception:
        pass
    return clean

__all__ = ['VI_COLUMN_MAP', 'expand_vn_abbreviations', 'format_col_title']
