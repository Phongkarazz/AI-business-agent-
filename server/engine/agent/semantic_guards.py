"""Extended SQL semantic guards for grouped shares, case-folded duplicates, and unrequested filters."""

from __future__ import annotations

import re
from typing import Any, Optional, Tuple

from server.engine.sql_executor import SQLExecutionResult, norm_vn

_SHARE_CUE_RE = re.compile(
    r"\b(?:ty\s+le|ti\s+le|ty\s+trong|ti\s+trong|dong\s+gop|phan\s+tram|%|share|percent)\b",
    re.IGNORECASE,
)
_GROUPED_BREAKDOWN_RE = re.compile(
    r"\b(?:cua\s+tung|theo\s+tung|tung\s+(?:loai|nhom|kenh|khach|mon|san\s+pham|mat\s+hang|thuoc|vat\s+lieu|nhan\s+vien|cua\s+hang|chi\s+nhanh)"
    r"|moi\s+(?:loai|nhom|kenh|khach|mon|san\s+pham|mat\s+hang)"
    r"|by\s+(?:category|type|group|channel|product|customer)"
    r"|each\s+(?:category|type|group|channel|product|customer))\b",
    re.IGNORECASE,
)
_WHERE_LIT_RE = re.compile(
    r"\b(?:[a-zA-Z0-9_]+\.)?([a-zA-Z0-9_]+)\s*(=|!=|<>)\s*'([^']{2,60})'",
    re.IGNORECASE,
)
_STATUS_COL_RE = re.compile(r"(?:status|trang_thai|tinh_trang|state|source_sheet|to_date|from_date)", re.IGNORECASE)
_STATUS_VAL_RE = re.compile(
    r"(?:huy|hoan|tra\s+hang|cancel|return|void|reject|thanh\s+cong|hoan\s+thanh|da\s+thanh\s+toan|chua\s+thanh\s+toan|con\s+no|da\s+tra|chuoc|thanh\s+ly|active|completed|paid|unpaid)",
    re.IGNORECASE,
)
_DATE_OR_NUM_RE = re.compile(r"^(?:\d{4}[-/]\d{1,2}(?:[-/]\d{1,2})?|\d+(?:[.,]\d+)?%?)$")
_CUST_COL_RE = re.compile(
    r"^(?:ten_?khach(?:_?hang)?|khach_?hang|ho_?va_?ten|ho_?ten|ten_?kh|customer(?:_?name)?|company_?name)$",
    re.IGNORECASE,
)
_ITEM_COL_RE = re.compile(
    r"^(?:mon_?cam|ten_?mon|ten_?thuoc|ten_?hang|ten_?sp|ten_?vl|vat_?lieu|san_?pham|mat_?hang|product(?:_?name)?|item(?:_?name)?)$",
    re.IGNORECASE,
)
_DOC_ID_COL_RE = re.compile(
    r"^(?:so_?bn|so_?hd|so_?phieu|ma_?don(?:_?hang)?|ma_?hd|ma_?phieu|order_?id|invoice_?id)$",
    re.IGNORECASE,
)
_ASKS_ITEM_RE = re.compile(
    r"\b(?:mon\s+nao|top\s*\d*\s*mon|san\s+pham\s+nao|top\s*\d*\s*san\s+pham|mat\s+hang\s+nao|top\s*\d*\s*mat\s+hang|thuoc\s+nao|top\s*\d*\s*thuoc|vat\s+lieu\s+nao)\b",
    re.IGNORECASE,
)
_ASKS_CUST_RE = re.compile(
    r"\b(?:khach\s+hang\s+nao|khach\s+nao|top\s*\d*\s*khach|ai\s+(?:mua|chi|cam|no|co\s+doanh\s+thu))\b",
    re.IGNORECASE,
)


def _try_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        return float(str(val).replace(",", "").strip())
    except Exception:
        return None


def _count_outer_select_cols(sql: str) -> int:
    """Count top-level comma-separated expressions in the final outer SELECT clause."""
    s = (sql or "").strip()
    m = re.search(r"\bselect\b(.*?)\bfrom\b", s, flags=re.IGNORECASE | re.DOTALL)
    if not m:
        return 0
    head = m.group(1)
    depth = 0
    commas = 0
    for ch in head:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        elif ch == "," and depth == 0:
            commas += 1
    return commas + 1 if head.strip() else 0


def _check_grouped_share_breakdown(
    sql: str,
    sql_low: str,
    sql_res: SQLExecutionResult,
    qn: str,
) -> Optional[Tuple[bool, str, bool]]:
    """Reject scalar 1-row/1-col 100% outputs when user asks for contribution share per group."""
    if not (_SHARE_CUE_RE.search(qn) and _GROUPED_BREAKDOWN_RE.search(qn)):
        return None

    sql_col_cnt = _count_outer_select_cols(sql)
    cols = list(sql_res.columns or ())
    single_col = (sql_col_cnt == 1) or (sql_col_cnt == 0 and len(cols) < 2)

    if "group by" not in sql_low or single_col:
        return (
            False,
            "LỖI THIẾU PHÂN NHÓM TỶ TRỌNG (%): Câu hỏi yêu cầu tỷ lệ đóng góp CỦA TỪNG LOẠI/NHÓM vào tổng số! "
            "BẮT BUỘC phải `SELECT` cả cột tên nhóm và cột phần trăm (`ROUND_HALF_UP(SUM(<cột_tiền>) * 100.0 / SUM(SUM(<cột_tiền>)) OVER (), 2) AS ty_le_pct`), "
            "kèm `GROUP BY NORM_VN(<cột_nhóm>)` và KHÔNG lọc riêng 1 giá trị nhóm nào trong `WHERE`.",
            True,
        )
    return None


def _check_duplicate_norm_entities(
    sql_low: str,
    sql_res: SQLExecutionResult,
) -> Optional[Tuple[bool, str, bool]]:
    """Catch case/accent duplicate entities in GROUP BY results (e.g., 'Xe Future' vs 'XE FUTURE')."""
    if "group by" not in sql_low or len(sql_res.columns or ()) < 2:
        return None
    rows = list(sql_res.rows or ())
    if len(rows) < 2:
        return None

    seen: dict[str, str] = {}
    for r in rows[:50]:
        if not r or r[0] is None:
            continue
        raw = str(r[0]).strip()
        if not raw or _DATE_OR_NUM_RE.match(raw):
            continue
        key = norm_vn(raw)
        if not key:
            continue
        if key in seen and seen[key] != raw:
            return (
                False,
                f"LỖI TRÙNG ĐỐI TƯỢNG DO CHỮ HOA/THƯỜNG HOẶC DẤU (`{seen[key]}` và `{raw}`): "
                "SQLite `GROUP BY` mặc định phân biệt hoa/thường khiến cùng một đối tượng bị tách thành nhiều dòng! "
                "BẮT BUỘC gom nhóm bằng `GROUP BY NORM_VN(<cột_tên>)` và hiển thị tên bằng `MIN(TRIM(<cột_tên>))`.",
                True,
            )
        seen[key] = raw
    return None


def _check_unrequested_categorical_filters(
    sql: str,
    qn: str,
    knowledge: Any,
) -> Optional[Tuple[bool, str, bool]]:
    """Reject hallucinated WHERE equality/inequality filters on categorical values not in the question."""
    where_split = re.split(r"\bwhere\b", sql or "", maxsplit=1, flags=re.IGNORECASE)
    if len(where_split) < 2:
        return None
    where_clause = re.split(r"\b(?:group\s+by|order\s+by|limit)\b", where_split[1], maxsplit=1, flags=re.IGNORECASE)[0]
    readme_n = norm_vn(str(getattr(knowledge, "readme_text", "") or ""))

    for m in _WHERE_LIT_RE.finditer(where_clause):
        col, op, raw_val = m.group(1), m.group(2), m.group(3).strip()
        if _STATUS_COL_RE.search(col) or _DATE_OR_NUM_RE.match(raw_val):
            continue
        val_n = norm_vn(raw_val)
        if not val_n or len(val_n) < 2 or _STATUS_VAL_RE.search(val_n):
            continue
        if val_n in qn or (readme_n and val_n in readme_n):
            continue
        val_tokens = [tok for tok in val_n.split() if len(tok) >= 3]
        if val_tokens and any(tok in qn for tok in val_tokens):
            continue
        return (
            False,
            f"LỖI TỰ Ý THÊM BỘ LỌC KHÔNG ĐƯỢC HỎI: Câu hỏi KHÔNG hề yêu cầu lọc `{col} {op} '{raw_val}'`! "
            "Hãy XÓA bỏ điều kiện lọc tự bịa này khỏi `WHERE` để không làm thiếu hoặc sai lệch kết quả.",
            True,
        )
    return None


def _check_entity_dimension_mismatch(
    sql_low: str,
    sql_res: SQLExecutionResult,
    qn: str,
    knowledge: Any,
) -> Optional[Tuple[bool, str, bool]]:
    """Reject SQL grouping by customer/doc-ID when user asks for items, or by item when user asks for customers."""
    cols = list(sql_res.columns or ())
    if not cols:
        return None
    first_col = str(cols[0]).strip().lower()
    m_grp = re.search(r"\bgroup\s+by\s+(?:norm_vn\s*\(\s*)?(?:[a-z0-9_]+\.)?([a-z0-9_]+)", sql_low)
    grp_col = m_grp.group(1).lower() if m_grp else ""
    check_cols = [c for c in (first_col, grp_col) if c]

    ws = getattr(knowledge, "workspace", None)
    tables_dict = getattr(ws, "tables", None) or {}
    all_cols = [
        getattr(c, "sql_name", str(c))
        for tp in tables_dict.values()
        for c in getattr(tp, "columns", ())
    ]
    item_cols = [c for c in all_cols if _ITEM_COL_RE.match(c)]
    cust_cols = [c for c in all_cols if _CUST_COL_RE.match(c)]

    asks_item = bool(_ASKS_ITEM_RE.search(qn)) and not re.search(r"\b(?:khach|khach\s+hang|customer|nguoi\s+mua)\b", qn)
    if asks_item and item_cols and not any(_ITEM_COL_RE.match(c) for c in check_cols):
        bad = next((c for c in check_cols if _CUST_COL_RE.match(c) or _DOC_ID_COL_RE.match(c)), None)
        if bad:
            return (
                False,
                f"LỖI SAI CỘT ĐỐI TƯỢNG: Câu hỏi hỏi về MÓN/SẢN PHẨM nhưng SQL lại gom theo `{bad}` (khách hàng / mã phiếu)! "
                f"Bắt buộc dùng cột món/sản phẩm `{item_cols[0]}` (`SELECT MIN(TRIM({item_cols[0]})) AS {item_cols[0]}, ... GROUP BY NORM_VN({item_cols[0]})`).",
                True,
            )

    asks_cust = bool(_ASKS_CUST_RE.search(qn)) and not _ASKS_ITEM_RE.search(qn)
    if asks_cust and cust_cols and not any(_CUST_COL_RE.match(c) for c in check_cols):
        bad = next((c for c in check_cols if _ITEM_COL_RE.match(c) or _DOC_ID_COL_RE.match(c)), None)
        if bad:
            return (
                False,
                f"LỖI SAI CỘT ĐỐI TƯỢNG: Câu hỏi hỏi về KHÁCH HÀNG nhưng SQL lại gom theo `{bad}`! "
                f"Bắt buộc dùng cột khách hàng `{cust_cols[0]}` (`SELECT MIN(TRIM({cust_cols[0]})) AS {cust_cols[0]}, ... GROUP BY NORM_VN({cust_cols[0]})`).",
                True,
            )
    return None


def verify_extended_semantics(
    sql: str,
    sql_res: SQLExecutionResult,
    question: str,
    knowledge: Any,
    analysis: Any,
) -> Optional[Tuple[bool, str, bool]]:
    """Run extended semantic checks; return (False, feedback, True) on violation or None when clean."""
    _ = analysis
    sql_low = (sql or "").lower()
    qn = norm_vn(question or "")

    for check_res in (
        _check_entity_dimension_mismatch(sql_low, sql_res, qn, knowledge),
        _check_grouped_share_breakdown(sql, sql_low, sql_res, qn),
        _check_duplicate_norm_entities(sql_low, sql_res),
        _check_unrequested_categorical_filters(sql, qn, knowledge),
    ):
        if check_res is not None:
            return check_res
    return None
