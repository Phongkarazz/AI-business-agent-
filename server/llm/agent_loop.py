"""Hybrid Native Tool-Calling AI Agent loop emitting JSON-safe events."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Iterator, List, Optional

from server.analytics.anomaly import analyze_data_anomalies
from server.analytics.heuristics import is_non_data_conversational
from server.llm.events import (
    ev_data_ready,
    ev_done,
    ev_error,
    ev_step_done,
    ev_step_start,
    ev_token,
    ev_tool_call,
    ev_tool_result,
    json_safe,
)
from server.llm.agent_prompts import (
    SYSTEM_PROMPT_EN as _SYSTEM_PROMPT_EN,
    SYSTEM_PROMPT_VI as _SYSTEM_PROMPT_VI,
    build_followups as _build_followups,
    chunk_text as _chunk_text,
)
from server.llm.history import build_openai_history_messages
from server.llm.query_state import extract_query_state, rewrite_followup_query
from server.llm.streaming import call_llm_stream
from server.llm.tools import AgentToolbox, OPENAI_TOOLS_SCHEMA


def should_use_native_tool_loop(provider: str, model_name: str, client: Any) -> bool:
    """Use native tool-calling loop for cloud/7B+ models (OpenAI-compatible & Gemini); keep single-pass for 3B Ollama."""
    if client is None:
        return False
    prov_low = (provider or "").lower()
    model_low = (model_name or "").lower()
    if "ollama" in prov_low and "3b" in model_low:
        return False
    if provider == "Gemini (Google)" and hasattr(client, "models") and hasattr(client.models, "generate_content"):
        return True
    has_openai_chat = hasattr(client, "chat") and hasattr(client.chat, "completions")
    return has_openai_chat


def _run_native_tool_loop(
    *,
    user_query: str,
    client: Any,
    provider: str,
    model_name: str,
    toolbox: AgentToolbox,
    schema_context: str,
    lang: str,
    asked_queries: Optional[List[str]],
    deadline: float,
    t0: float,
    max_steps: int = 5,
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> Iterator[Dict[str, Any]]:
    sys_prompt = _SYSTEM_PROMPT_EN if lang == "en" else _SYSTEM_PROMPT_VI
    eff_q, state_block = rewrite_followup_query(user_query, extract_query_state(chat_history), lang=lang)
    cur_user_text = (
        f"{state_block}\n\nDialect: {toolbox.dialect}\nQuestion: {eff_q}"
        if state_block
        else f"Dialect: {toolbox.dialect}\nQuestion: {eff_q}"
    )
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": sys_prompt},
        *build_openai_history_messages(chat_history),
        {"role": "user", "content": cur_user_text},
    ]
    data_emitted = False
    tool_ms_total = 0.0
    llm_ms_total = 0.0
    final_text = ""

    for step_idx in range(1, max_steps + 1):
        if time.monotonic() >= deadline:
            if not data_emitted:
                yield ev_error("DEADLINE_EXCEEDED", "Agent reached request time budget.", recoverable=False)
            break

        yield ev_step_start(f"agent_{step_idx}", f"Agent step {step_idx}/{max_steps}", step_idx, max_steps)
        t_llm = time.perf_counter()
        comp = client.chat.completions.create(
            model=model_name,
            messages=messages,
            tools=OPENAI_TOOLS_SCHEMA,
            tool_choice="auto",
            temperature=0.1,
            max_tokens=1024,
        )
        llm_ms_total += (time.perf_counter() - t_llm) * 1000
        msg = comp.choices[0].message
        tool_calls = getattr(msg, "tool_calls", None) or []

        if not tool_calls:
            final_text = str(getattr(msg, "content", "") or "")
            yield ev_step_done(f"agent_{step_idx}", "Final answer ready", (time.perf_counter() - t_llm) * 1000)
            break

        # Append assistant tool_calls turn
        messages.append(
            {
                "role": "assistant",
                "content": getattr(msg, "content", None),
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in tool_calls
                ],
            }
        )

        for tc in tool_calls:
            fn_name = tc.function.name
            try:
                fn_args = json.loads(tc.function.arguments or "{}")
            except Exception:
                fn_args = {}
            yield ev_tool_call(fn_name, fn_args, step_idx)
            out = toolbox.dispatch(fn_name, fn_args)
            t_ms = float(out.get("_ms", 0.0))
            tool_ms_total += t_ms
            yield ev_tool_result(fn_name, bool(out.get("ok")), str(out.get("_summary") or "ok"), t_ms)

            # Emit data_ready IMMEDIATELY after first valid SQL/Python result
            if fn_name in ("run_sql_query", "run_python_analysis") and out.get("ok") and toolbox.last_df is not None:
                anom = analyze_data_anomalies(toolbox.last_df) if not toolbox.last_df.empty else {}
                toolbox.last_anomalies = anom
                rows = toolbox.last_df.head(200).to_dict(orient="records")
                yield ev_data_ready(
                    sql=toolbox.last_sql,
                    columns=[str(c) for c in toolbox.last_df.columns],
                    rows=rows,
                    row_count=len(toolbox.last_df),
                    anomalies_info=anom,
                    timings={"tool_ms": round(tool_ms_total, 1), "llm_ms": round(llm_ms_total, 1)},
                )
                data_emitted = True

            tool_payload = {k: v for k, v in out.items() if not k.startswith("_")}
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(json_safe(tool_payload), ensure_ascii=False),
                }
            )
        yield ev_step_done(f"agent_{step_idx}", f"Executed {len(tool_calls)} tool(s)", tool_ms_total)

    streamed_any = False
    if data_emitted and toolbox.last_df is not None and not toolbox.last_df.empty and (deadline - time.monotonic()) > 6.0:
        from server.llm.gemini_tool_loop import _build_synthesis_prompt

        t_str = time.perf_counter()
        synth_prompt = _build_synthesis_prompt(user_query, toolbox, lang)
        buf: List[str] = []
        for delta in call_llm_stream(
            client, provider, model_name, synth_prompt, system_prompt=sys_prompt, max_tokens=1024
        ):
            streamed_any = True
            buf.append(delta)
            yield ev_token(delta)
        llm_ms_total += (time.perf_counter() - t_str) * 1000
        if buf:
            final_text = "".join(buf).strip()

    if not streamed_any and final_text:
        for delta in _chunk_text(final_text):
            yield ev_token(delta)

    followups = _build_followups(
        datamate_knowledge=toolbox.datamate_knowledge,
        df=toolbox.last_df,
        sql=toolbox.last_sql or "",
        schema_context=schema_context,
        user_query=user_query,
        lang=lang,
        asked_queries=asked_queries,
    )
    total_ms = round((time.perf_counter() - t0) * 1000, 1)
    timings = {
        "mode": "native_tool_agent",
        "tool_ms": round(tool_ms_total, 1),
        "llm_ms": round(llm_ms_total, 1),
        "total_ms": total_ms,
        "provider": provider,
        "model": model_name,
    }
    result_meta = {
        "query": user_query,
        "sql": toolbox.last_sql,
        "explanation": final_text,
        "insights": final_text if data_emitted else None,
        "anomalies_info": toolbox.last_anomalies or {},
        "followups": followups,
        "error": None,
        "lang": lang,
        "timings": timings,
        "tool_trace": toolbox.tool_trace,
        "_df": toolbox.last_df,
    }
    yield ev_done(followups=followups, timings=timings, result_meta={k: v for k, v in result_meta.items() if k != "_df"})


def _run_fallback_stream(
    *,
    user_query: str,
    client: Any,
    provider: str,
    model_name: str,
    engine: Any,
    schema_context: str,
    dialect: str,
    lang: str,
    datamate_knowledge: Any,
    enable_auto_insights: bool,
    asked_queries: Optional[List[str]],
    deadline: float,
    t0: float,
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> Iterator[Dict[str, Any]]:
    from server.llm.agent import run_agent

    yield ev_step_start("query_exec", "Executing query & verification", 1, 2)
    t_sql = time.perf_counter()
    raw = run_agent(
        user_query=user_query,
        client=client,
        provider=provider,
        model_name=model_name,
        engine=engine,
        schema_context=schema_context,
        dialect=dialect,
        enable_self_check=False,
        chat_history=chat_history,
        enable_auto_insights=False,
        lang=lang,
        datamate_knowledge=datamate_knowledge,
        asked_queries=asked_queries,
    )
    sql_ms = round((time.perf_counter() - t_sql) * 1000, 1)
    yield ev_step_done("query_exec", "Query completed", sql_ms)

    df = raw.get("df")
    if df is not None and hasattr(df, "columns"):
        anom = raw.get("anomalies_info") or (analyze_data_anomalies(df) if not df.empty else {})
        raw["anomalies_info"] = anom
        yield ev_data_ready(
            sql=raw.get("sql"),
            columns=[str(c) for c in df.columns],
            rows=df.head(200).to_dict(orient="records"),
            row_count=len(df),
            anomalies_info=anom,
            timings={"sql_gen_ms": sql_ms},
        )

    insight_ms = 0.0
    streamed_text = ""
    if enable_auto_insights and client is not None and df is not None and not df.empty and (deadline - time.monotonic()) > 8.0:
        yield ev_step_start("insight_stream", "Synthesizing insights", 2, 2)
        t_ins = time.perf_counter()
        sys_p = _SYSTEM_PROMPT_EN if lang == "en" else _SYSTEM_PROMPT_VI
        sample_str = df.head(12).to_string(index=False)
        ins_prompt = f"Question: {user_query}\nData:\n{sample_str}\nSummarize key findings and 2 concise actions."
        for delta in call_llm_stream(client, provider, model_name, ins_prompt, system_prompt=sys_p, max_tokens=1024):
            streamed_text += delta
            yield ev_token(delta)
        insight_ms = round((time.perf_counter() - t_ins) * 1000, 1)
        yield ev_step_done("insight_stream", "Insights ready", insight_ms)
        if streamed_text:
            raw["insights"] = streamed_text

    total_ms = round((time.perf_counter() - t0) * 1000, 1)
    timings = {
        "mode": "grounded_single_pass",
        "sql_gen_ms": sql_ms,
        "insight_ms": insight_ms,
        "total_ms": total_ms,
        "provider": provider,
        "model": model_name,
    }
    raw["timings"] = timings
    followups = list(raw.get("followups") or [])
    result_meta = {k: v for k, v in raw.items() if k != "df"}
    yield ev_done(followups=followups, timings=timings, result_meta=result_meta)


def run_agent_stream(
    *,
    user_query: str,
    client: Any,
    provider: str = "",
    model_name: str = "",
    engine: Any = None,
    schema_context: str = "",
    dialect: str = "SQLite",
    lang: str = "vi",
    datamate_knowledge: Any = None,
    enable_auto_insights: bool = True,
    asked_queries: Optional[List[str]] = None,
    deadline_seconds: float = 45.0,
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> Iterator[Dict[str, Any]]:
    """Run hybrid Veraxus AI Agent emitting JSON-safe lifecycle, tool, data, token, and done events."""
    t0 = time.perf_counter()
    deadline = time.monotonic() + float(deadline_seconds)
    use_native = (
        should_use_native_tool_loop(provider, model_name, client)
        and engine is not None
        and (bool(chat_history) or not is_non_data_conversational(user_query, schema_context=schema_context))
    )
    if use_native:
        toolbox = AgentToolbox(
            engine=engine,
            dialect=dialect,
            datamate_knowledge=datamate_knowledge,
            user_query=user_query,
            lang=lang,
        )
        emitted_any = False
        is_gemini = (
            provider == "Gemini (Google)"
            and hasattr(client, "models")
            and hasattr(client.models, "generate_content")
            and not ("openrouter.ai" in str(getattr(client, "base_url", "") or "").lower())
        )
        try:
            if is_gemini:
                from server.llm.gemini_tool_loop import run_gemini_native_tool_loop

                sys_prompt = _SYSTEM_PROMPT_EN if lang == "en" else _SYSTEM_PROMPT_VI
                loop_iter = run_gemini_native_tool_loop(
                    user_query=user_query,
                    client=client,
                    provider=provider,
                    model_name=model_name,
                    toolbox=toolbox,
                    system_prompt=sys_prompt,
                    schema_context=schema_context,
                    lang=lang,
                    asked_queries=asked_queries,
                    deadline=deadline,
                    t0=t0,
                    followups_fn=_build_followups,
                    chat_history=chat_history,
                )
            else:
                loop_iter = _run_native_tool_loop(
                    user_query=user_query,
                    client=client,
                    provider=provider,
                    model_name=model_name,
                    toolbox=toolbox,
                    schema_context=schema_context,
                    lang=lang,
                    asked_queries=asked_queries,
                    deadline=deadline,
                    t0=t0,
                    chat_history=chat_history,
                )
            for ev in loop_iter:
                emitted_any = True
                yield ev
            return
        except Exception as exc:
            err_low = str(exc).lower()
            if not emitted_any or "tool" in err_low or "function" in err_low or "unsupported" in err_low:
                yield from _run_fallback_stream(
                    user_query=user_query,
                    client=client,
                    provider=provider,
                    model_name=model_name,
                    engine=engine,
                    schema_context=schema_context,
                    dialect=dialect,
                    lang=lang,
                    datamate_knowledge=datamate_knowledge,
                    enable_auto_insights=enable_auto_insights,
                    asked_queries=asked_queries,
                    deadline=deadline,
                    t0=t0,
                    chat_history=chat_history,
                )
                return
            yield ev_error("AGENT_ERROR", str(exc), recoverable=False)
            return

    yield from _run_fallback_stream(
        user_query=user_query,
        client=client,
        provider=provider,
        model_name=model_name,
        engine=engine,
        schema_context=schema_context,
        dialect=dialect,
        lang=lang,
        datamate_knowledge=datamate_knowledge,
        enable_auto_insights=enable_auto_insights,
        asked_queries=asked_queries,
        deadline=deadline,
        t0=t0,
        chat_history=chat_history,
    )
