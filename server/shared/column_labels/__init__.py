"""Shared Vietnamese/English column label formatter (server-safe, zero UI dependencies)."""

import re
from server.shared.column_labels.map_a import _VI_COLUMN_MAP_A
from server.shared.column_labels.map_b import _VI_COLUMN_MAP_B

VI_COLUMN_MAP = {**_VI_COLUMN_MAP_A, **_VI_COLUMN_MAP_B}

def format_col_title(col_name: str) -> str:
    """Chuyển đổi tên cột kỹ thuật (e.g. YearsOfService, FullName) sang tên tiếng Việt dễ hiểu cho người dùng."""
    if not col_name:
        return ""
    col_str = str(col_name).strip()
    # Nếu tên cột đã có dấu tiếng Việt chuẩn xác (e.g. 'Số Lượng Nhân Viên', 'Đội Ngũ') -> giữ nguyên
    if any(c in col_str for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđýỳỷỹỵÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐÝỲỶỸỴ"):
        return col_str
    norm = re.sub(r"[^a-zA-Z0-9]", "", col_str).lower()
    if norm in VI_COLUMN_MAP:
        return VI_COLUMN_MAP[norm]
    # Fallback to readable title case with Vietnamese diacritics restored
    clean = re.sub(r"([a-z])([A-Z])", r"\1 \2", col_str).replace("_", " ").strip().title()
    try:
        from server.analytics.heuristics import restore_vietnamese_diacritics
        clean = restore_vietnamese_diacritics(clean)
    except Exception:
        pass
    return clean

__all__ = ['VI_COLUMN_MAP', 'format_col_title']
