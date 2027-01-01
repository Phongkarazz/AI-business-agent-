"""Native Gemini (Google GenAI SDK) function-calling Agent loop emitting JSON-safe events."""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Iterator, List, Optional

from server.analytics.anomaly import analyze_data_anomalies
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
from server.llm.streaming import _normalize_gemini_model, call_llm_stream
from server.llm.tools import AgentToolbox, OPENAI_TOOLS_SCHEMA


def _build_gemini_tool_declarations(types_mod: Any) -> Any:
    """Convert canonical OPENAI_TOOLS_SCHEMA into a google.genai Tool object."""
    declarations = []
    for item in OPENAI_TOOLS_SCHEMA:
        fn = item.get("function", {})
        params = fn.get("parameters") or {"type": "object", "properties": {}}
        schema_props = {}
        for pname, pdef in (params.get("properties") or {}).items():
            ptype = str(pdef.get("type") or "STRING").upper()
            schema_props[pname] = types_mod.Schema(
                type=ptype,
                description=str(pdef.get("description") or ""),
            )
        param_schema = types_mod.Schema(
            type="OBJECT",
            properties=schema_props,
            required=list(params.get("required") or []),
        )
        declarations.append(
            types_mod.FunctionDeclaration(
                name=str(fn.get("name") or ""),
                description=str(fn.get("description") or ""),
                parameters=param_schema if schema_props else None,
            )
        )
    return types_mod.Tool(function_declarations=declarations)


def _extract_function_calls(resp: Any) -> List[Any]:
    fcs = getattr(resp, "function_calls", None)
    if fcs:
        return list(fcs)
    out = []
    for cand in getattr(resp, "candidates", None) or []:
        content = getattr(cand, "content", None)
        for part in getattr(content, "parts", None) or []:
            fc = getattr(part, "function_call", None)
            if fc is not None and getattr(fc, "name", None):
                out.append(fc)
    return out


def _build_synthesis_prompt(user_query: str, toolbox: AgentToolbox, lang: str) -> str:
    sample_str = toolbox.last_df.head(15).to_string(index=False) if (toolbox.last_df is not None and not toolbox.last_df.empty) else ""
    anom_str = ""
    if isinstance(toolbox.last_anomalies, dict) and toolbox.last_anomalies.get("summary"):
        anom_str = f"\nAnomalies: {toolbox.last_anomalies.get('summary')}"
    if lang == "en":
        return (
            f"Question: {user_query}\n"
            f"SQL used: {toolbox.last_sql or ''}\n"
            f"Result rows ({len(toolbox.last_df) if toolbox.last_df is not None else 0}):\n{sample_str}{anom_str}\n\n"
            "Write a concise, data-grounded executive answer with 2 short actionable recommendations in English. "
            "Use natural business terms and do NOT include raw database table/column identifiers in parentheses."
        )
    return (
        f"Câu hỏi: {user_query}\n"
        f"SQL đã chạy: {toolbox.last_sql or ''}\n"
        f"Kết quả ({len(toolbox.last_df) if toolbox.last_df is not None else 0} dòng):\n{sample_str}{anom_str}\n\n"
        "Hãy tổng hợp ngắn gọn, chính xác theo đúng số liệu trên và đề xuất 2 hành động ưu tiên bằng tiếng Việt. "
        "Chỉ dùng nhãn nghiệp vụ tự nhiên, KHÔNG chêm tên bảng/cột kỹ thuật trong ngoặc (VD: tránh `(g_moi)`, `(ng_ap_dung)`, `(tong_t_tien)`, `so_dat_banh`)."
    )


_TRANSIENT_ERR_HINTS = (
    "504",
    "503",
    "429",
    "deadline_exceeded",
    "deadline expired",
    "unavailable",
    "timeout",
    "overloaded",
    "high demand",
    "spikes in demand",
)


def _generate_with_resilience(
    client: Any,
    types: Any,
    *,
    model_name: str,
    contents: List[Any],
    system_instruction: str,
    tool_obj: Any,
) -> tuple[Any, str]:
    """Call Gemini generate_content with Flash thinking_budget=0 and 504/503 fallback."""
    candidates: List[str] = []
    for cand in (model_name, "gemini-3.5-flash-lite", "gemini-2.5-flash"):
        if cand and cand not in candidates:
            candidates.append(cand)

    last_err: Optional[Exception] = None
    for cand in candidates:
        use_no_think = "flash" in cand.lower()
        for attempt_cfg in ([True, False] if use_no_think else [False]):
            cfg_kwargs: Dict[str, Any] = {
                "system_instruction": system_instruction,
                "tools": [tool_obj],
                "temperature": 0.1,
                "max_output_tokens": 1024,
            }
            if attempt_cfg and hasattr(types, "ThinkingConfig"):
                try:
                    cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
                except Exception:
                    pass
            try:
                cfg = types.GenerateContentConfig(**cfg_kwargs)
            except (TypeError, ValueError):
                cfg_kwargs.pop("thinking_config", None)
                cfg = types.GenerateContentConfig(**cfg_kwargs)

            try:
                resp = client.models.generate_content(model=cand, contents=contents, config=cfg)
                return resp, cand
            except Exception as exc:
                last_err = exc
                err_low = str(exc).lower()
                if attempt_cfg and ("invalid_argument" in err_low or "400" in err_low or "thinking" in err_low):
                    continue
                if any(h in err_low for h in _TRANSIENT_ERR_HINTS):
                    break
                raise
    if last_err is not None:
        raise last_err
    raise RuntimeError("No Gemini candidate models available.")


def run_gemini_native_tool_loop(
    *,
    user_query: str,
    client: Any,
    provider: str,
    model_name: str,
    toolbox: AgentToolbox,
    system_prompt: str,
    schema_context: str,
    lang: str,
    asked_queries: Optional[List[str]],
    deadline: float,
    t0: float,
    followups_fn: Callable[..., List[str]],
    max_steps: int = 5,
    chat_history: Optional[List[Dict[str, Any]]] = None,
) -> Iterator[Dict[str, Any]]:
    """Run Gemini native function-calling loop with instant data_ready and live token streaming."""
    from google.genai import types
    from server.llm.history import format_history_block
    from server.llm.query_state import extract_query_state, rewrite_followup_query

    active_model = _normalize_gemini_model(model_name)
    tool_obj = _build_gemini_tool_declarations(types)
    enriched_sys_prompt = system_prompt
    if schema_context and schema_context.strip():
        enriched_sys_prompt = (
            f"{system_prompt}\n\n=== DATABASE SCHEMA ===\n{schema_context.strip()[:3200]}\n"
            "Call run_sql_query directly when the needed tables/columns are already shown above."
        )
    eff_q, state_block = rewrite_followup_query(user_query, extract_query_state(chat_history), lang=lang)
    hist_block = format_history_block(chat_history, lang=lang)
    prefix = "\n\n".join(p for p in (state_block, hist_block) if p)
    initial_user_text = (
        f"{prefix}\n\nDialect: {toolbox.dialect}\nQuestion: {eff_q}"
        if prefix
        else f"Dialect: {toolbox.dialect}\nQuestion: {eff_q}"
    )
    contents: List[Any] = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=initial_user_text)],
        )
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

        yield ev_step_start(f"agent_{step_idx}", f"Gemini agent step {step_idx}/{max_steps}", step_idx, max_steps)
        t_llm = time.perf_counter()
        try:
            resp, active_model = _generate_with_resilience(
                client,
                types,
                model_name=active_model,
                contents=contents,
                system_instruction=enriched_sys_prompt,
                tool_obj=tool_obj,
            )
        except Exception:
            if data_emitted:
                break
            raise
        llm_ms_total += (time.perf_counter() - t_llm) * 1000

        fcs = _extract_function_calls(resp)
        if not fcs:
            final_text = str(getattr(resp, "text", "") or "").strip()
            yield ev_step_done(f"agent_{step_idx}", "Final answer ready", (time.perf_counter() - t_llm) * 1000)
            break

        # Append model's tool-call turn if candidates provide content
        cands = getattr(resp, "candidates", None) or []
        if cands and getattr(cands[0], "content", None) is not None:
            contents.append(cands[0].content)

        response_parts = []
        for fc in fcs:
            fn_name = str(getattr(fc, "name", "") or "")
            raw_args = getattr(fc, "args", None)
            fn_args = dict(raw_args) if isinstance(raw_args, dict) else {}
            yield ev_tool_call(fn_name, fn_args, step_idx)
            out = toolbox.dispatch(fn_name, fn_args)
            t_ms = float(out.get("_ms", 0.0))
            tool_ms_total += t_ms
            yield ev_tool_result(fn_name, bool(out.get("ok")), str(out.get("_summary") or "ok"), t_ms)

            if fn_name in ("run_sql_query", "run_python_analysis") and out.get("ok") and toolbox.last_df is not None:
                anom = analyze_data_anomalies(toolbox.last_df) if not toolbox.last_df.empty else {}
                toolbox.last_anomalies = anom
                yield ev_data_ready(
                    sql=toolbox.last_sql,
                    columns=[str(c) for c in toolbox.last_df.columns],
                    rows=toolbox.last_df.head(200).to_dict(orient="records"),
                    row_count=len(toolbox.last_df),
                    anomalies_info=anom,
                    timings={"tool_ms": round(tool_ms_total, 1), "llm_ms": round(llm_ms_total, 1)},
                )
                data_emitted = True

            tool_payload = json_safe({k: v for k, v in out.items() if not k.startswith("_")})
            response_parts.append(types.Part.from_function_response(name=fn_name, response={"result": tool_payload}))

        contents.append(types.Content(role="user", parts=response_parts))
        yield ev_step_done(f"agent_{step_idx}", f"Executed {len(fcs)} tool(s)", tool_ms_total)

    streamed_any = False
    if data_emitted and toolbox.last_df is not None and not toolbox.last_df.empty and (deadline - time.monotonic()) > 6.0:
        t_str = time.perf_counter()
        synth_prompt = _build_synthesis_prompt(user_query, toolbox, lang)
        buf: List[str] = []
        for delta in call_llm_stream(
            client,
            provider,
            active_model,
            synth_prompt,
            system_prompt=enriched_sys_prompt,
            max_tokens=1024,
        ):
            streamed_any = True
            buf.append(delta)
            yield ev_token(delta)
        llm_ms_total += (time.perf_counter() - t_str) * 1000
        if buf:
            final_text = "".join(buf).strip()

    if not streamed_any and final_text:
        yield ev_token(final_text)

    followups = followups_fn(
        datamate_knowledge=toolbox.datamate_knowledge,
        df=toolbox.last_df,
        sql=toolbox.last_sql or "",
        schema_context=schema_context,
        user_query=user_query,
        lang=lang,
        asked_queries=asked_queries,
    )
    timings = {
        "mode": "gemini_native_tool_agent",
        "tool_ms": round(tool_ms_total, 1),
        "llm_ms": round(llm_ms_total, 1),
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "provider": provider,
        "model": active_model,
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
    }
    yield ev_done(followups=followups, timings=timings, result_meta=result_meta)
