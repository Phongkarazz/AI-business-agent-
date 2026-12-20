"""Backend service facade bridging HTTP API routes to server.database, server.engine, and server.llm."""

from __future__ import annotations

import pathlib
import time
from typing import Any, Dict, Iterator, List, Optional, Tuple

from server.database.business_upload import build_datamate_workspace_engine
from server.database.crm_queries import detect_dashboard_domain, discover_generic_database_schema
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema, get_table_columns_info, get_table_names
from server.database.session_store import (
    append_turn as _store_append_turn,
    create_session as _store_create_session,
    delete_session as _store_delete_session,
    get_session as _store_get_session,
    list_sessions as _store_list_sessions,
)
from server.llm.agent import run_agent
from server.llm.agent_loop import run_agent_stream
from server.llm.client import get_llm_client
from server.llm.events import format_sse_event
from server.shared.config_store import load_saved_config

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


def resolve_engine(source: str = "demo_chocolate") -> Tuple[Any, Optional[Any]]:
    """Resolve a read-only SQLAlchemy engine (and optional WorkspaceKnowledge) from a source identifier."""
    src = (source or "demo_chocolate").strip()
    if src in ("demo_yen_sao", "yen_sao"):
        return build_demo_engine("yen_sao"), None
    if src.startswith("workspace:"):
        ws_name = src.split(":", 1)[1].strip().strip("/\\")
        if not ws_name or ".." in ws_name:
            raise ValueError("Invalid workspace name.")
        for base in (_REPO_ROOT / "data" / "seeds" / "demo_businesses", _REPO_ROOT / ".runtime" / "uploaded_workspaces"):
            cand = base / ws_name
            if cand.is_dir():
                return build_datamate_workspace_engine(cand)
        raise FileNotFoundError(f"Workspace '{ws_name}' not found.")
    return build_demo_engine("chocolate"), None


def inspect_schema_summary(source: str = "demo_chocolate") -> Dict[str, Any]:
    """Return structured table/column schema and compact text summary."""
    t0 = time.perf_counter()
    engine, _ = resolve_engine(source)
    table_names = get_table_names(engine)
    tables = [{"name": tbl, "columns": get_table_columns_info(engine, tbl)} for tbl in table_names]
    schema_text = auto_extract_schema(engine)
    return {
        "source": source,
        "tables": tables,
        "schema_text": schema_text,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
    }


def get_dashboard_overview(source: str = "demo_chocolate") -> Dict[str, Any]:
    """Return domain classification and schema-level overview metrics for a database source."""
    t0 = time.perf_counter()
    engine, _ = resolve_engine(source)
    domain = detect_dashboard_domain(engine)
    schema_meta = discover_generic_database_schema(engine)
    tables = schema_meta.get("tables", [])
    meta = schema_meta.get("meta", {})
    total_records = sum(int(m.get("row_count", 0) or 0) for m in meta.values())
    return {
        "source": source,
        "domain": domain,
        "total_tables": len(tables),
        "total_records": total_records,
        "tables": tables,
        "summary": {
            "date_col": schema_meta.get("date_col"),
            "date_table": schema_meta.get("date_table"),
            "has_timeline": bool(schema_meta.get("has_timeline", False)),
            "min_year": schema_meta.get("min_year"),
            "max_year": schema_meta.get("max_year"),
        },
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
    }


def execute_query_turn(
    *,
    question: str,
    source: str = "demo_chocolate",
    lang: str = "vi",
    provider: str = "",
    model_name: str = "",
    enable_auto_insights: bool = True,
    history: Optional[List[Dict[str, Any]]] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run one analytics turn through server.llm.agent.run_agent with timing telemetry."""
    t0 = time.perf_counter()
    engine, know = resolve_engine(source)
    schema_context = auto_extract_schema(engine)
    eff_history = list(history or [])
    if session_id and not eff_history:
        saved = _store_get_session(session_id)
        if saved:
            eff_history = list(saved.get("turns") or [])
    cfg = load_saved_config()
    eff_provider = provider or cfg.get("provider") or "Ollama (Local AI Offline)"
    eff_model = model_name or cfg.get("model_name") or "qwen2.5-coder:3b"

    api_key = ""
    base_url = None
    if eff_provider == "OpenRouter":
        api_key = cfg.get("api_key_openrouter", "")
        base_url = cfg.get("openrouter_base_url")
    elif eff_provider == "Gemini (Google)":
        api_key = cfg.get("api_key_gemini", "")
    elif eff_provider == "Ollama (Local AI Offline)":
        api_key = "ollama"
        base_url = cfg.get("ollama_base_url")
    else:
        api_key = cfg.get("api_key_qwen", "")
        base_url = cfg.get("qwen_base_url")

    client = get_llm_client(eff_provider, api_key, base_url) if api_key else None
    raw = run_agent(
        user_query=question,
        client=client,
        provider=eff_provider,
        model_name=eff_model,
        engine=engine,
        schema_context=schema_context,
        dialect="SQLite",
        enable_auto_insights=enable_auto_insights,
        lang=lang,
        datamate_knowledge=know,
        chat_history=eff_history,
    )
    df = raw.get("df")
    rows = df.head(200).to_dict(orient="records") if (df is not None and hasattr(df, "to_dict")) else []
    cols = [str(c) for c in df.columns] if (df is not None and hasattr(df, "columns")) else []
    if session_id and not raw.get("error"):
        _store_append_turn(
            session_id,
            {
                "query": question,
                "sql": raw.get("sql") or "",
                "columns": cols,
                "row_count": len(df) if (df is not None and hasattr(df, "__len__")) else 0,
                "summary": str(raw.get("insights") or raw.get("explanation") or ""),
            },
            source=source,
        )
    timings = dict(raw.get("timings") or {})
    timings["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    timings.setdefault("provider", eff_provider)
    timings.setdefault("model", eff_model)
    return {
        "query": question,
        "sql": raw.get("sql"),
        "explanation": str(raw.get("explanation") or ""),
        "insights": raw.get("insights"),
        "columns": cols,
        "rows": rows,
        "row_count": len(df) if (df is not None and hasattr(df, "__len__")) else 0,
        "followups": list(raw.get("followups") or []),
        "error": raw.get("error"),
        "timings": timings,
    }


def _resolve_llm_client(provider: str, model_name: str) -> Tuple[Any, str, str]:
    cfg = load_saved_config()
    eff_provider = provider or cfg.get("provider") or "Ollama (Local AI Offline)"
    eff_model = model_name or cfg.get("model_name") or "qwen2.5-coder:3b"
    api_key = ""
    base_url = None
    if eff_provider == "OpenRouter":
        api_key = cfg.get("api_key_openrouter", "")
        base_url = cfg.get("openrouter_base_url")
    elif eff_provider == "Gemini (Google)":
        api_key = cfg.get("api_key_gemini", "")
    elif eff_provider == "Ollama (Local AI Offline)":
        api_key = "ollama"
        base_url = cfg.get("ollama_base_url")
    else:
        api_key = cfg.get("api_key_qwen", "")
        base_url = cfg.get("qwen_base_url")
    client = get_llm_client(eff_provider, api_key, base_url) if api_key else None
    return client, eff_provider, eff_model


def stream_query_turn(
    *,
    question: str,
    source: str = "demo_chocolate",
    lang: str = "vi",
    provider: str = "",
    model_name: str = "",
    enable_auto_insights: bool = True,
    history: Optional[List[Dict[str, Any]]] = None,
    session_id: Optional[str] = None,
) -> Iterator[str]:
    """Yield SSE-formatted agent events for POST /api/v1/query/stream with clean teardown."""
    engine, know = resolve_engine(source)
    schema_context = auto_extract_schema(engine)
    client, eff_provider, eff_model = _resolve_llm_client(provider, model_name)
    is_workspace = str(source or "").startswith("workspace:")
    eff_history = list(history or [])
    if session_id and not eff_history:
        saved = _store_get_session(session_id)
        if saved:
            eff_history = list(saved.get("turns") or [])
    stream_gen = run_agent_stream(
        user_query=question,
        client=client,
        provider=eff_provider,
        model_name=eff_model,
        engine=engine,
        schema_context=schema_context,
        dialect="SQLite",
        lang=lang,
        datamate_knowledge=know,
        enable_auto_insights=enable_auto_insights,
        chat_history=eff_history,
    )
    last_sql = ""
    last_cols: List[str] = []
    last_row_count = 0
    token_buf: List[str] = []
    saw_done = False
    try:
        for ev in stream_gen:
            et = ev.get("type")
            if et == "data_ready":
                last_sql = str(ev.get("sql") or "")
                last_cols = [str(c) for c in (ev.get("columns") or [])]
                last_row_count = int(ev.get("row_count") or 0)
            elif et == "token":
                token_buf.append(str(ev.get("text") or ev.get("delta") or ""))
            elif et == "done":
                saw_done = True
            yield format_sse_event(ev)
        if session_id and saw_done:
            _store_append_turn(
                session_id,
                {
                    "query": question,
                    "sql": last_sql,
                    "columns": last_cols,
                    "row_count": last_row_count,
                    "summary": "".join(token_buf),
                },
                source=source,
            )
    finally:
        close_fn = getattr(stream_gen, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass
        if is_workspace and engine is not None and hasattr(engine, "dispose"):
            try:
                engine.dispose()
            except Exception:
                pass


def create_session_record(source: str = "demo_chocolate", title: str = "") -> Dict[str, Any]:
    return _store_create_session(source=source, title=title)


def list_session_records(limit: int = 20, source: Optional[str] = None) -> List[Dict[str, Any]]:
    return _store_list_sessions(limit=limit, source=source)


def get_session_record(session_id: str) -> Optional[Dict[str, Any]]:
    return _store_get_session(session_id)


def delete_session_record(session_id: str) -> bool:
    return _store_delete_session(session_id)
