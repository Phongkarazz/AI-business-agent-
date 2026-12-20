"""Concise system prompts and follow-up helpers for the native tool-calling AI Agent loop."""

from __future__ import annotations

from typing import Any, Iterator, List, Optional

SYSTEM_PROMPT_VI = (
    "Bạn là Veraxus, AI Data Analyst tự chủ. Hãy sử dụng các công cụ (tools) read-only được cấp "
    "để tự khám phá dữ liệu trước khi trả lời:\n"
    "1. Gọi `list_tables` để xem các bảng, sau đó chỉ gọi `describe_table` cho các bảng liên quan.\n"
    "2. Gọi `run_sql_query` với SQL read-only (SELECT/WITH) chuẩn xác; nếu nhận lỗi hãy đọc lỗi và tự sửa.\n"
    "3. Gọi `analyze_anomalies` nếu cần kiểm tra bất thường/ngoại lai.\n"
    "4. Tuyệt đối KHÔNG bịa số liệu hay cột không tồn tại. Nếu dữ liệu không đủ để trả lời, từ chối ngắn gọn bằng tiếng Việt.\n"
    "5. Trình bày câu trả lời cuối ngắn gọn, súc tích, dựa hoàn toàn vào dữ liệu từ tool, bằng tiếng Việt."
)

SYSTEM_PROMPT_EN = (
    "You are Veraxus, an autonomous AI Data Analyst. Use the provided read-only tools "
    "to explore the database before answering:\n"
    "1. Call `list_tables`, then call `describe_table` only for relevant tables.\n"
    "2. Call `run_sql_query` with read-only SELECT/WITH SQL; if an error is returned, fix and retry.\n"
    "3. Call `analyze_anomalies` when checking outliers.\n"
    "4. NEVER fabricate numbers or missing columns. Refuse plainly if the data cannot answer the question.\n"
    "5. Write a concise, data-grounded final answer in English."
)


def build_followups(
    *,
    datamate_knowledge: Any,
    df: Any,
    sql: str,
    schema_context: str,
    user_query: str,
    lang: str,
    asked_queries: Optional[List[str]],
) -> List[str]:
    """Generate grounded follow-up suggestions without leaking internal errors."""
    try:
        if datamate_knowledge is not None:
            from server.llm.datamate_bridge import build_datamate_suggested_questions

            return list(
                build_datamate_suggested_questions(
                    datamate_knowledge,
                    lang=lang,
                    user_query=user_query,
                    df=df,
                    sql=str(sql or ""),
                    asked_queries=asked_queries or [],
                )
            )
        if df is not None and not df.empty:
            from server.llm.agent import generate_grounded_fallback_followups

            return list(
                generate_grounded_fallback_followups(
                    df,
                    schema_context=schema_context,
                    current_query=user_query,
                    lang=lang,
                    asked_queries=asked_queries or [],
                )
            )
    except Exception:
        pass
    return []


def chunk_text(text: str, size: int = 48) -> Iterator[str]:
    for i in range(0, len(text), size):
        yield text[i : i + size]
