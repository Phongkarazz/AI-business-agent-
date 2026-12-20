from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def build_legacy_unanswerable_followups(valid_tables: List[str], lang: str = "vi") -> List[str]:
    """Return 2-3 schema-compatible suggested follow-ups for legacy Veraxus databases."""
    tbls = {t.lower() for t in (valid_tables or [])}
    is_en = lang == "en"
    if {"sales", "products", "people", "geo"}.issubset(tbls):
        if is_en:
            return [
                "Total revenue and total Boxes sold by country (Geo)?",
                "Top 5 products with the highest total revenue and their Categories?",
                "Top 5 salespeople by Boxes sold and corresponding revenue?",
            ]
        return [
            "Tổng doanh thu và tổng số hộp (Boxes) theo từng quốc gia (Geo) là bao nhiêu?",
            "Top 5 sản phẩm có doanh thu cao nhất và thuộc Category nào?",
            "Top 5 nhân viên bán hàng bán được nhiều hộp (Boxes) nhất?",
        ]
    if {"employees", "salaries", "departments"}.issubset(tbls):
        return (
            ["Average salary by department?", "Top 10 highest-paid employees?"]
            if is_en
            else ["Mức lương trung bình theo từng phòng ban?", "Top 10 nhân viên có mức lương hiện tại cao nhất?"]
        )
    if {"film", "rental", "payment"}.issubset(tbls):
        return (
            ["Top 10 highest-grossing films?"]
            if is_en
            else ["Top 10 bộ phim có doanh thu cho thuê cao nhất?"]
        )
    return []


def build_legacy_unanswerable_result(
    user_query: str,
    reason: str,
    valid_tables: List[str],
    lang: str = "vi",
    source_tag: str = "Schema Capability Guard",
) -> Dict[str, Any]:
    """Build a consistent Governance UI payload (🛡️) for unanswerable queries in legacy DB mode."""
    prefix = (
        "🛡️ **Insufficient data to answer accurately:**"
        if lang == "en"
        else "🛡️ **Dữ liệu không đủ thông tin để trả lời chính xác:**"
    )
    return {
        "query": user_query,
        "sql": None,
        "df": None,
        "insights": None,
        "explanation": f"{prefix} {reason}",
        "error": None,
        "attempts": 0,
        "logs": [f"🛡️ [{source_tag}] {reason}"],
        "plan": None,
        "anomalies_info": None,
        "followups": build_legacy_unanswerable_followups(valid_tables, lang=lang),
        "evaluator": {
            "verdict": "UNANSWERABLE_BLOCKED",
            "score": 0,
            "critique": reason,
            "details": {},
        },
        "agent_trace": {
            "router": None,
            "planner": None,
            "executor": None,
            "evaluator": {"verdict": "UNANSWERABLE_BLOCKED", "score": 0, "critique": reason},
        },
    }

