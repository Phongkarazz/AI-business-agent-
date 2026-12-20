"""Structured QueryState extraction and deterministic cross-turn follow-up rewriting."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from server.llm.history import normalize_chat_history

_TABLE_RE = re.compile(r"\b(?:FROM|JOIN)\s+`?([A-Za-z_][A-Za-z0-9_]*)`?", re.IGNORECASE)
_SELECT_RE = re.compile(r"\bSELECT\s+(.*?)\s+FROM\b", re.IGNORECASE | re.DOTALL)
_WHERE_RE = re.compile(
    r"\bWHERE\s+(.*?)(?=\bGROUP\s+BY\b|\bHAVING\b|\bORDER\s+BY\b|\bLIMIT\b|;|$)",
    re.IGNORECASE | re.DOTALL,
)
_GROUP_RE = re.compile(
    r"\bGROUP\s+BY\s+(.*?)(?=\bHAVING\b|\bORDER\s+BY\b|\bLIMIT\b|;|$)",
    re.IGNORECASE | re.DOTALL,
)
_ORDER_RE = re.compile(
    r"\bORDER\s+BY\s+(.*?)(?=\bLIMIT\b|;|$)",
    re.IGNORECASE | re.DOTALL,
)
_LIMIT_RE = re.compile(r"\bLIMIT\s+(\d+)\b", re.IGNORECASE)

_FOLLOWUP_CUES = (
    "riêng",
    "chỉ ",
    "lọc ",
    "còn ",
    "thì sao",
    "nhóm đó",
    "khu vực",
    "quốc gia",
    "thị trường",
    "năm ",
    "quý ",
    "tháng ",
    "tương tự",
    "tách theo",
    "phân tích thêm",
    "only ",
    "filter ",
    "what about",
    "same for",
    "in apac",
    "in europe",
    "in americas",
    "by quarter",
    "by month",
    "break down",
    "breakdown",
)
_STANDALONE_TOP_RE = re.compile(
    r"\b(?:top\s+\d+|tổng\s+doanh\s+thu|doanh\s+thu\s+của|số\s+lượng\s+nhân\s+viên|total\s+revenue)\b",
    re.IGNORECASE,
)


def _collapse(text: str, max_len: int = 180) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip().rstrip(";")
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip() + "…"


def extract_query_state(
    chat_history: Optional[List[Dict[str, Any]]],
) -> Optional[Dict[str, Any]]:
    """Extract structured SQL state from the latest turn that produced a SQL query."""
    turns = normalize_chat_history(chat_history, max_turns=4)
    latest: Optional[Dict[str, Any]] = None
    for turn in reversed(turns):
        if turn.get("sql"):
            latest = turn
            break
    if not latest:
        return None

    sql = str(latest["sql"])
    tables: List[str] = []
    for match in _TABLE_RE.finditer(sql):
        tbl = match.group(1)
        if tbl.lower() not in {t.lower() for t in tables}:
            tables.append(tbl)

    sel_m = _SELECT_RE.search(sql)
    whr_m = _WHERE_RE.search(sql)
    grp_m = _GROUP_RE.search(sql)
    ord_m = _ORDER_RE.search(sql)
    lim_m = _LIMIT_RE.search(sql)

    return {
        "last_query": str(latest.get("query") or ""),
        "last_sql": _collapse(sql, 320),
        "columns": list(latest.get("columns") or [])[:8],
        "row_count": int(latest.get("row_count") or 0),
        "tables": tables[:8],
        "select_clause": _collapse(sel_m.group(1), 180) if sel_m else "",
        "where_clause": _collapse(whr_m.group(1), 160) if whr_m else "",
        "group_by": _collapse(grp_m.group(1), 140) if grp_m else "",
        "order_by": _collapse(ord_m.group(1), 140) if ord_m else "",
        "limit": int(lim_m.group(1)) if lim_m else None,
    }


def is_followup_query(user_query: str, state: Optional[Dict[str, Any]]) -> bool:
    """Return True when a short query refines or filters the previous structured SQL state."""
    if not state or not (user_query or "").strip():
        return False
    q_clean = user_query.strip()
    words = q_clean.split()
    if len(words) > 12:
        return False
    q_low = q_clean.lower()
    if _STANDALONE_TOP_RE.search(q_low) and not any(
        c in q_low for c in ("riêng", "chỉ ", "lọc ", "còn ", "thì sao", "only ", "filter ", "what about", "same for")
    ):
        return False
    return any(cue in q_low for cue in _FOLLOWUP_CUES)


def rewrite_followup_query(
    user_query: str,
    state: Optional[Dict[str, Any]],
    lang: str = "vi",
) -> Tuple[str, str]:
    """Rewrite a short follow-up query with inherited QueryState constraints.

    Returns `(effective_query, state_block)` where `state_block` is empty for standalone turns.
    """
    if not is_followup_query(user_query, state) or not state:
        return user_query, ""

    if lang == "en":
        effective = f"{state['last_query']} (follow-up refinement: {user_query.strip()})"
        lines = [
            "=== STRUCTURED QUERY STATE ===",
            f"Base Query: {state['last_query']}",
        ]
        if state.get("tables"):
            lines.append("Tables: " + ", ".join(state["tables"]))
        if state.get("group_by"):
            lines.append(f"GROUP BY: {state['group_by']}")
        if state.get("order_by"):
            lines.append(f"ORDER BY: {state['order_by']}")
        if state.get("limit") is not None:
            lines.append(f"LIMIT: {state['limit']}")
        if state.get("where_clause"):
            lines.append(f"Previous WHERE: {state['where_clause']}")
        lines.append(f"Previous SQL: {state['last_sql']}")
        lines.append(
            "CARRYOVER RULE: Keep the previous query's entity grain, GROUP BY, ORDER BY, and LIMIT "
            "unless the user explicitly changes them. Add or update WHERE filters (and any required JOIN, "
            "e.g. JOIN geo g ON s.GeoID = g.GeoID for Region/Country) for the new refinement only."
        )
        return effective, "\n".join(lines)

    effective = f"{state['last_query']} (lọc/điều chỉnh nối tiếp: {user_query.strip()})"
    lines = [
        "=== TRẠNG THÁI TRUY VẤN CÓ CẤU TRÚC (QUERY STATE) ===",
        f"Câu hỏi gốc: {state['last_query']}",
    ]
    if state.get("tables"):
        lines.append("Các bảng đang dùng: " + ", ".join(state["tables"]))
    if state.get("group_by"):
        lines.append(f"GROUP BY bắt buộc giữ: {state['group_by']}")
    if state.get("order_by"):
        lines.append(f"ORDER BY bắt buộc giữ: {state['order_by']}")
    if state.get("limit") is not None:
        lines.append(f"LIMIT bắt buộc giữ: {state['limit']}")
    if state.get("where_clause"):
        lines.append(f"WHERE trước đó: {state['where_clause']}")
    lines.append(f"SQL trước đó: {state['last_sql']}")
    lines.append(
        "QUY TẮC KẾ THỪA BẮT BUỘC: PHẢI giữ nguyên đối tượng thống kê, GROUP BY, ORDER BY và LIMIT "
        "từ SQL trước đó trừ khi người dùng yêu cầu đổi rõ ràng. Chỉ thêm/sửa điều kiện WHERE "
        "(và JOIN bổ sung nếu cần, VD: JOIN geo g ON s.GeoID = g.GeoID khi lọc Region/Country)."
    )
    return effective, "\n".join(lines)


__all__ = [
    "extract_query_state",
    "is_followup_query",
    "rewrite_followup_query",
]
