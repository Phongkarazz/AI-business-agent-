"""Typed JSON-safe event schema and SSE serializer for Veraxus AI Agent streaming."""

from __future__ import annotations

import datetime as dt
import json
import math
from decimal import Decimal
from typing import Any, Dict, List, Optional


def json_safe(obj: Any) -> Any:
    """Recursively normalize Python/Pandas/NumPy values into strict JSON-safe primitives."""
    if obj is None or isinstance(obj, (bool, str, int)):
        return obj
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, Decimal):
        val = float(obj)
        return None if (math.isnan(val) or math.isinf(val)) else val
    if isinstance(obj, (dt.datetime, dt.date)):
        return obj.isoformat()
    if isinstance(obj, bytes):
        try:
            return obj.decode("utf-8")
        except Exception:
            return "<binary>"
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [json_safe(item) for item in obj]
    # Pandas Timestamp / NA or NumPy scalars
    iso_fn = getattr(obj, "isoformat", None)
    if callable(iso_fn):
        try:
            return str(iso_fn())
        except Exception:
            pass
    item_fn = getattr(obj, "item", None)
    if callable(item_fn):
        try:
            return json_safe(item_fn())
        except Exception:
            pass
    # Handle pandas NaT / NA gracefully
    type_name = type(obj).__name__
    if type_name in ("NAType", "NaTType"):
        return None
    return str(obj)


def ev_step_start(step_id: str, label: str, step: int, total: int) -> Dict[str, Any]:
    return {
        "type": "step_start",
        "id": step_id,
        "label": label,
        "step": int(step),
        "total": int(total),
    }


def ev_step_done(step_id: str, summary: str, ms: float) -> Dict[str, Any]:
    return {
        "type": "step_done",
        "id": step_id,
        "summary": summary,
        "ms": round(float(ms), 1),
    }


def ev_tool_call(tool: str, args: Dict[str, Any], step: int) -> Dict[str, Any]:
    return {
        "type": "tool_call",
        "tool": tool,
        "args": json_safe(args),
        "step": int(step),
    }


def ev_tool_result(tool: str, ok: bool, summary: str, ms: float) -> Dict[str, Any]:
    return {
        "type": "tool_result",
        "tool": tool,
        "ok": bool(ok),
        "summary": summary,
        "ms": round(float(ms), 1),
    }


def ev_retry(attempt: int, reason: str) -> Dict[str, Any]:
    return {
        "type": "retry",
        "attempt": int(attempt),
        "reason": reason,
    }


def ev_data_ready(
    *,
    sql: Optional[str],
    columns: List[str],
    rows: List[Dict[str, Any]],
    row_count: int,
    anomalies_info: Optional[Dict[str, Any]] = None,
    timings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "type": "data_ready",
        "sql": sql,
        "columns": [str(c) for c in columns],
        "rows": json_safe(rows),
        "row_count": int(row_count),
        "anomalies_info": json_safe(anomalies_info or {}),
        "timings": json_safe(timings or {}),
    }


def ev_token(delta: str) -> Dict[str, Any]:
    return {"type": "token", "delta": str(delta)}


def ev_done(
    *,
    followups: List[str],
    timings: Dict[str, Any],
    result_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "type": "done",
        "followups": [str(f) for f in followups],
        "timings": json_safe(timings),
    }
    if result_meta is not None:
        payload["result"] = json_safe(result_meta)
    return payload


def ev_error(code: str, message: str, recoverable: bool = False) -> Dict[str, Any]:
    return {
        "type": "error",
        "code": str(code),
        "message": str(message),
        "recoverable": bool(recoverable),
    }


def format_sse_event(event: Dict[str, Any]) -> str:
    """Format a structured event dictionary into an SSE frame."""
    ev_type = str(event.get("type") or "message")
    data = json.dumps(json_safe(event), ensure_ascii=False, allow_nan=False)
    return f"event: {ev_type}\ndata: {data}\n\n"
