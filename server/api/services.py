"""Backend service facade bridging HTTP API routes to server.database, server.engine, and server.llm."""

from __future__ import annotations

import pathlib
import time
from typing import Any, Dict, Iterator, List, Optional, Tuple

from server.database.business_upload import build_datamate_workspace_engine
from server.database.crm_queries import detect_dashboard_domain, discover_generic_database_schema
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema, get_table_columns_info, get_table_names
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
) -> Dict[str, Any]:
    """Run one analytics turn through server.llm.agent.run_agent with timing telemetry."""
    t0 = time.perf_counter()
    engine, know = resolve_engine(source)
    schema_context = auto_extract_schema(engine)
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
        chat_history=history,
    )
    df = raw.get("df")
    rows = df.head(200).to_dict(orient="records") if (df is not None and hasattr(df, "to_dict")) else []
    cols = [str(c) for c in df.columns] if (df is not None and hasattr(df, "columns")) else []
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
) -> Iterator[str]:
    """Yield SSE-formatted agent events for POST /api/v1/query/stream with clean teardown."""
    engine, know = resolve_engine(source)
    schema_context = auto_extract_schema(engine)
    client, eff_provider, eff_model = _resolve_llm_client(provider, model_name)
    is_workspace = str(source or "").startswith("workspace:")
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
        chat_history=history,
    )
    try:
        for ev in stream_gen:
            yield format_sse_event(ev)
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
