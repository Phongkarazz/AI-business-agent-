"""Multi-turn conversation history normalization and compact formatting helpers."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def _collapse_text(value: Any, max_len: int) -> str:
    txt = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(txt) <= max_len:
        return txt
    return txt[: max_len - 1].rstrip() + "…"


def normalize_chat_history(
    history: Optional[List[Dict[str, Any]]],
    max_turns: int = 4,
) -> List[Dict[str, Any]]:
    """Normalize Streamlit or FastAPI turn dicts into compact, bounded multi-turn context items."""
    if not history or max_turns <= 0:
        return []
    items: List[Dict[str, Any]] = []
    for raw in history:
        if not isinstance(raw, dict):
            continue
        query = _collapse_text(raw.get("query") or raw.get("question") or "", 240)
        if not query:
            continue

        sql = _collapse_text(raw.get("sql") or "", 280)
        df = raw.get("df")
        columns: List[str] = []
        row_count = 0

        raw_cols = raw.get("columns")
        if isinstance(raw_cols, (list, tuple)):
            columns = [str(c) for c in raw_cols[:8]]
        elif df is not None and hasattr(df, "columns"):
            columns = [str(c) for c in list(df.columns)[:8]]

        if raw.get("row_count") is not None:
            try:
                row_count = max(0, int(raw.get("row_count") or 0))
            except Exception:
                row_count = 0
        elif df is not None and hasattr(df, "__len__"):
            try:
                row_count = max(0, len(df))
            except Exception:
                row_count = 0

        summary = _collapse_text(
            raw.get("summary") or raw.get("insights") or raw.get("explanation") or "",
            220,
        )
        items.append(
            {
                "query": query,
                "sql": sql,
                "columns": columns,
                "row_count": row_count,
                "summary": summary,
            }
        )
    return items[-max_turns:]


def format_history_block(
    history: Optional[List[Dict[str, Any]]],
    lang: str = "vi",
    max_turns: int = 4,
    max_chars: int = 1600,
) -> str:
    """Format recent turns into a compact prompt block trimmed from oldest turns to fit max_chars."""
    turns = normalize_chat_history(history, max_turns=max_turns)
    if not turns:
        return ""

    if lang == "en":
        header = "=== RECENT CONVERSATION CONTEXT ==="
        note = "If the current question is a follow-up (e.g., 'same for 2022', 'filter to APAC', 'break down by quarter'), inherit filters/metrics from the latest relevant turn unless overridden."
    else:
        header = "=== NGỮ CẢNH HỘI THOẠI GẦN ĐÂY ==="
        note = "Nếu câu hỏi hiện tại nối tiếp lượt trước (VD: 'của nhóm đó', 'lọc riêng APAC', 'theo từng quý', 'còn năm 2022?'), kế thừa bộ lọc/chỉ số từ lượt gần nhất phù hợp trừ khi người dùng ghi đè."

    blocks: List[str] = []
    for idx, t in enumerate(turns, start=1):
        lines = [f"[Turn {idx}] Q: {t['query']}"]
        if t["sql"]:
            lines.append(f"  SQL: {t['sql']}")
        meta_parts: List[str] = []
        if t["columns"]:
            meta_parts.append("cols=" + ", ".join(t["columns"]))
        if t["row_count"] or t["columns"]:
            meta_parts.append(f"rows={t['row_count']}")
        if meta_parts:
            lines.append("  Result: " + "; ".join(meta_parts))
        if t["summary"]:
            lines.append(f"  Summary: {t['summary']}")
        blocks.append("\n".join(lines))

    # Drop oldest turns first until the whole block fits within max_chars
    while blocks:
        candidate = "\n".join([header, note, *blocks])
        if len(candidate) <= max_chars or len(blocks) == 1:
            return candidate[:max_chars] if len(candidate) > max_chars else candidate
        blocks.pop(0)
    return ""


def build_openai_history_messages(
    history: Optional[List[Dict[str, Any]]],
    max_turns: int = 4,
) -> List[Dict[str, str]]:
    """Build alternating user/assistant messages for OpenAI-compatible native tool loops."""
    turns = normalize_chat_history(history, max_turns=max_turns)
    messages: List[Dict[str, str]] = []
    for t in turns:
        messages.append({"role": "user", "content": t["query"]})
        assistant_parts: List[str] = []
        if t["sql"]:
            assistant_parts.append(f"SQL: {t['sql']}")
        if t["columns"] or t["row_count"]:
            cols_txt = ", ".join(t["columns"]) if t["columns"] else "-"
            assistant_parts.append(f"Result: {t['row_count']} row(s), columns=[{cols_txt}]")
        if t["summary"]:
            assistant_parts.append(t["summary"])
        messages.append(
            {
                "role": "assistant",
                "content": "\n".join(assistant_parts) if assistant_parts else "(Completed previous query.)",
            }
        )
    return messages


__all__ = [
    "normalize_chat_history",
    "format_history_block",
    "build_openai_history_messages",
]
