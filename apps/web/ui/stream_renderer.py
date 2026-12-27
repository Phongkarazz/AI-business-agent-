"""4-layer progressive AI Agent streaming renderer for Streamlit (Claude / Antigravity UX)."""

from __future__ import annotations

import io
import time
from typing import Any, Callable, Dict, List, Optional

import pandas as pd
import streamlit as st

from apps.web.ui.components import render_executive_kpi_cards
from apps.web.visualization.charts import render_smart_chart
from server.llm.agent_loop import run_agent_stream

_TOOL_LABELS = {
    "list_tables": (
        ("Inspecting available tables", "Identified database tables"),
        ("Kiểm tra danh sách bảng dữ liệu", "Đã xác định danh sách bảng"),
    ),
    "describe_table": (
        ("Inspecting table schema", "Reviewed table schema"),
        ("Đọc cấu trúc bảng & trường dữ liệu", "Đã kiểm tra cấu trúc bảng"),
    ),
    "run_sql_query": (
        ("Querying database", "Retrieved query results"),
        ("Truy vấn dữ liệu từ CSDL", "Đã truy vấn dữ liệu"),
    ),
    "run_python_analysis": (
        ("Running statistical calculation", "Completed calculation"),
        ("Tính toán & phân tích dữ liệu", "Đã hoàn tất tính toán"),
    ),
    "analyze_anomalies": (
        ("Checking for anomalies", "Checked anomalies"),
        ("Rà soát điểm bất thường", "Đã kiểm tra điểm bất thường"),
    ),
}


def _tool_action_label(tool: str, is_en: bool, done: bool = False) -> str:
    pair = _TOOL_LABELS.get(
        tool,
        (("Processing data", "Processed data"), ("Xử lý dữ liệu", "Đã xử lý dữ liệu")),
    )
    return pair[0 if is_en else 1][1 if done else 0]


def _is_internal_agent_step(step_id: str, label: str) -> bool:
    return str(step_id or "").startswith("agent_") or ("agent step" in str(label or "").lower())


def _friendly_step_label(step_id: str, raw_label: str, *, is_en: bool, data_ready: bool) -> str:
    sid = str(step_id or "").lower()
    raw_low = str(raw_label or "").lower()
    if sid == "insight" or "insight" in raw_low or "synth" in raw_low or data_ready:
        return "Synthesizing insights & recommendations..." if is_en else "Đang tổng hợp phân tích & khuyến nghị..."
    if sid == "query_exec" or "executing query" in raw_low:
        return "Generating & running data query..." if is_en else "Đang sinh & thực thi truy vấn dữ liệu..."
    return "Planning data query..." if is_en else "Đang lập kế hoạch truy vấn..."


def _render_export_bar(df: Optional[pd.DataFrame], *, turn_id: str, is_en: bool) -> None:
    if df is None or df.empty:
        return
    c_csv, c_xlsx, _ = st.columns([1, 1, 4])
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    with c_csv:
        st.download_button(
            "CSV" if is_en else "Tải CSV",
            data=csv_bytes,
            file_name=f"veraxus_{turn_id}.csv",
            mime="text/csv",
            key=f"stream_csv_{turn_id}",
            use_container_width=True,
        )
    with c_xlsx:
        try:
            buf = io.BytesIO()
            df.to_excel(buf, index=False, engine="openpyxl")
            st.download_button(
                "Excel" if is_en else "Tải Excel",
                data=buf.getvalue(),
                file_name=f"veraxus_{turn_id}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"stream_xlsx_{turn_id}",
                use_container_width=True,
            )
        except Exception:
            pass


def _render_followup_chips(followups: List[str], *, turn_id: str, is_en: bool) -> None:
    clean = [str(f).strip() for f in (followups or []) if str(f).strip()][:4]
    if not clean:
        return
    st.caption("Suggested follow-ups" if is_en else "Gợi ý hỏi tiếp")
    with st.container(key=f"vx_followup_stream_{turn_id}"):
        cols = st.columns(len(clean))
        for idx, q_text in enumerate(clean):
            def _make_cb(q=q_text):
                def _cb():
                    st.session_state["pending_prompt"] = q
                return _cb

            with cols[idx]:
                st.button(
                    q_text,
                    key=f"stream_fup_{turn_id}_{idx}",
                    use_container_width=True,
                    on_click=_make_cb(q_text),
                )


def _render_layer2_data(
    container,
    *,
    df: pd.DataFrame,
    sql: Optional[str],
    user_query: str,
    turn_id: str,
    is_en: bool,
) -> None:
    with container.container():
        if df is not None and not df.empty:
            try:
                render_executive_kpi_cards(df, is_en=is_en, user_query=user_query, sql_query=str(sql or ""))
            except Exception:
                pass
            if len(df) >= 2 and len(df.columns) >= 2:
                chart_fig = None
                try:
                    chart_fig = render_smart_chart(df, "Tự động", f"stream_{turn_id}", user_query=user_query)
                except Exception:
                    chart_fig = None
                if chart_fig is None and len(df) <= 20:
                    try:
                        import plotly.express as px

                        cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
                        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
                        if cat_cols and num_cols:
                            fb_fig = px.bar(
                                df.head(15),
                                x=cat_cols[0],
                                y=num_cols[0],
                                template="plotly_dark",
                            )
                            fb_fig.update_layout(autosize=True, height=320, margin=dict(l=24, r=20, t=24, b=32))
                            st.plotly_chart(
                                fb_fig,
                                use_container_width=True,
                                config={"responsive": True, "displayModeBar": False},
                                key=f"stream_fb_{turn_id}",
                            )
                    except Exception:
                        pass
            from apps.web.ui.components.table_output import render_adaptive_dataframe
            render_adaptive_dataframe(
                df,
                display_df=df,
                hide_index=True,
                turn_id=f"stream_prev_{turn_id}",
                is_en=is_en,
                title=user_query,
                max_preview_rows=100,
                show_expand_button=False,
            )
        if sql:
            with st.expander("Technical Details (SQL)" if is_en else "Chi tiết Kỹ thuật (SQL)", expanded=False):
                st.code(sql, language="sql")


def render_streaming_turn(
    *,
    prompt_to_run: str,
    format_user_display: Callable[[str], str],
    current_engine: Any,
    current_schema: str,
    asked_queries: List[str],
    active_lang: str,
    turn_id: str,
) -> Dict[str, Any]:
    """Execute run_agent_stream and render 4 progressive UI layers:

    1. Collapsible live timeline (st.status) showing tool_call / tool_result / step timings.
    2. Instant KPI cards + chart + table upon `data_ready` (before insight tokens finish).
    3. Token-by-token Markdown insight streaming (st.write_stream).
    4. Follow-up suggestion chips upon `done`.
    """
    is_en = active_lang == "en"
    t_start = time.perf_counter()
    provider = str(st.session_state.get("provider") or "")
    model_name = str(st.session_state.get("model_name") or "")
    dialect = str(st.session_state.get("db_dialect") or "SQLite")
    know = st.session_state.get("datamate_knowledge")
    enable_insights = bool(st.session_state.get("enable_auto_insights", True))
    client = st.session_state.get("client")
    deadline_s = 60.0 if "ollama" in provider.lower() else 75.0

    timeline_lines: List[str] = []
    latest_df: Optional[pd.DataFrame] = None
    latest_sql: Optional[str] = None
    anomalies_info: Dict[str, Any] = {}
    followups: List[str] = []
    streamed_tokens: List[str] = []
    final_result: Dict[str, Any] = {
        "query": prompt_to_run,
        "sql": None,
        "explanation": "",
        "insights": None,
        "df": None,
        "anomalies_info": {},
        "followups": [],
        "error": None,
        "lang": active_lang,
        "logs": [],
        "timings": {},
    }

    init_label = "Analyzing your data..." if is_en else "Đang phân tích dữ liệu..."
    status_box = st.status(init_label, expanded=True)
    timeline_slot = status_box.empty()
    data_slot = st.empty()
    insight_slot = st.empty()
    followup_slot = st.empty()

    def _flush_timeline() -> None:
        if timeline_lines:
            timeline_slot.markdown("\n\n".join(timeline_lines))

    step_count = 0
    had_error = False
    error_msg = ""

    event_gen = run_agent_stream(
        user_query=prompt_to_run,
        client=client,
        provider=provider,
        model_name=model_name,
        engine=current_engine,
        schema_context=current_schema,
        dialect=dialect,
        lang=active_lang,
        datamate_knowledge=know,
        enable_auto_insights=enable_insights,
        asked_queries=asked_queries,
        deadline_seconds=deadline_s,
        chat_history=list(st.session_state.get("history") or [])[-4:],
    )

    pending_token_buf: List[str] = []
    insight_started = False
    planning_logged = False
    synth_logged = False
    data_ready_seen = False

    try:
        for ev in event_gen:
            ev_type = ev.get("type")
            if ev_type == "step_start":
                sid = str(ev.get("id") or "")
                raw_lbl = str(ev.get("label") or "")
                is_internal = _is_internal_agent_step(sid, raw_lbl)
                friendly = _friendly_step_label(sid, raw_lbl, is_en=is_en, data_ready=data_ready_seen)
                status_box.update(label=friendly, state="running", expanded=True)
                if is_internal:
                    if data_ready_seen and not synth_logged:
                        step_count += 1
                        synth_logged = True
                        timeline_lines.append(f"• {friendly}")
                        _flush_timeline()
                    elif not data_ready_seen and not planning_logged:
                        step_count += 1
                        planning_logged = True
                        timeline_lines.append(f"• {friendly}")
                        _flush_timeline()
                else:
                    step_count += 1
                    timeline_lines.append(f"• {friendly}")
                    _flush_timeline()
            elif ev_type == "step_done":
                ms = float(ev.get("ms") or 0.0)
                raw_sum = str(ev.get("summary") or "")
                if "executed " in raw_sum.lower() and "tool" in raw_sum.lower():
                    continue
                if "final answer ready" in raw_sum.lower():
                    summary = "Synthesized answer" if is_en else "Đã tổng hợp phân tích"
                elif "query executed" in raw_sum.lower():
                    summary = "Retrieved query results" if is_en else "Đã thực thi truy vấn dữ liệu"
                else:
                    summary = raw_sum or ("Completed" if is_en else "Đã hoàn tất")
                done_line = f"✓ {summary} `({ms / 1000:.2f}s)`"
                if timeline_lines and timeline_lines[-1].startswith("• "):
                    timeline_lines[-1] = done_line
                else:
                    timeline_lines.append(done_line)
                _flush_timeline()
            elif ev_type == "tool_call":
                tool = str(ev.get("tool") or "tool")
                running_lbl = _tool_action_label(tool, is_en, done=False)
                status_box.update(label=f"{running_lbl}...", state="running", expanded=True)
                line = f"• {running_lbl}..."
                if timeline_lines and timeline_lines[-1].startswith("• ") and planning_logged and not data_ready_seen:
                    timeline_lines[-1] = line
                else:
                    timeline_lines.append(line)
                _flush_timeline()
            elif ev_type == "tool_result":
                tool = str(ev.get("tool") or "tool")
                ms = float(ev.get("ms") or 0.0)
                if ev.get("ok"):
                    done_lbl = _tool_action_label(tool, is_en, done=True)
                    summary = str(ev.get("summary") or "").strip()
                    suffix = f" — {summary}" if summary and summary.lower() != "ok" else ""
                    line = f"✓ {done_lbl}{suffix} `({ms / 1000:.2f}s)`"
                elif tool == "run_sql_query":
                    lbl = "Refining data query" if is_en else "Đang hiệu chỉnh lại truy vấn dữ liệu"
                    line = f"↻ {lbl} `({ms / 1000:.2f}s)`"
                else:
                    lbl = "Adjusting analysis step" if is_en else "Đang điều chỉnh bước phân tích"
                    line = f"↻ {lbl} `({ms / 1000:.2f}s)`"
                if timeline_lines and timeline_lines[-1].startswith("• "):
                    timeline_lines[-1] = line
                else:
                    timeline_lines.append(line)
                _flush_timeline()
            elif ev_type == "retry":
                reason = str(ev.get("reason") or "Retrying")
                retry_lbl = "Refining query" if is_en else "Đang tinh chỉnh lại truy vấn"
                timeline_lines.append(f"↻ {retry_lbl}: {reason}")
                _flush_timeline()
            elif ev_type == "data_ready":
                data_ready_seen = True
                latest_sql = ev.get("sql")
                rows = ev.get("rows") or []
                cols = ev.get("columns") or []
                latest_df = pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame(rows)
                anomalies_info = ev.get("anomalies_info") or {}
                synth_lbl = "Synthesizing insights & recommendations..." if is_en else "Đang tổng hợp phân tích & khuyến nghị..."
                status_box.update(label=synth_lbl, state="running", expanded=True)
                _render_layer2_data(
                    data_slot,
                    df=latest_df,
                    sql=latest_sql,
                    user_query=prompt_to_run,
                    turn_id=turn_id,
                    is_en=is_en,
                )
            elif ev_type == "token":
                delta = str(ev.get("delta") or "")
                if delta:
                    streamed_tokens.append(delta)
                    pending_token_buf.append(delta)
                    insight_started = True
                    insight_slot.markdown("".join(streamed_tokens) + " ▌")
            elif ev_type == "error":
                had_error = True
                error_msg = str(ev.get("message") or "Unknown error")
                timeline_lines.append(f"✕ {error_msg}")
                _flush_timeline()
            elif ev_type == "done":
                meta = ev.get("result") or {}
                followups = list(ev.get("followups") or meta.get("followups") or [])
                final_result.update(meta)
                final_result["df"] = latest_df
                final_result["sql"] = latest_sql or meta.get("sql")
                final_result["anomalies_info"] = anomalies_info or meta.get("anomalies_info") or {}
                final_result["followups"] = followups
                final_result["timings"] = dict(ev.get("timings") or meta.get("timings") or {})
    finally:
        close_fn = getattr(event_gen, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass

    full_stream_text = "".join(streamed_tokens).strip()
    if insight_started and full_stream_text:
        insight_slot.markdown(full_stream_text)
        final_result["insights"] = full_stream_text
        if not final_result.get("explanation"):
            final_result["explanation"] = full_stream_text
    elif final_result.get("explanation") and (latest_df is None or latest_df.empty):
        insight_slot.markdown(str(final_result["explanation"]))

    total_s = max(0.01, time.perf_counter() - t_start)
    final_result.setdefault("timings", {})["total_ms"] = round(total_s * 1000, 1)
    if had_error and (latest_df is None or latest_df.empty) and not final_result.get("error"):
        final_result["error"] = error_msg

    if had_error and latest_df is None:
        done_label = (f"Stopped with error · {total_s:.1f}s" if is_en else f"Dừng do lỗi · {total_s:.1f}s")
        status_box.update(label=done_label, state="error", expanded=True)
    else:
        steps_lbl = max(step_count, 1)
        done_label = (
            f"Completed {steps_lbl} step(s) · {total_s:.1f}s"
            if is_en
            else f"Hoàn tất {steps_lbl} bước · {total_s:.1f}s"
        )
        status_box.update(label=done_label, state="complete", expanded=False)

    final_result["query"] = prompt_to_run
    final_result["lang"] = active_lang

    if latest_df is not None and not latest_df.empty:
        # Render full result cleanly into followup_slot BEFORE clearing preview slots to avoid blank flash
        with followup_slot.container():
            try:
                from apps.web.ui.components import render_result

                render_result(final_result, turn_id=f"res_{turn_id}")
                data_slot.empty()
                insight_slot.empty()
            except Exception:
                _render_layer2_data(
                    data_slot,
                    df=latest_df,
                    sql=latest_sql,
                    user_query=prompt_to_run,
                    turn_id=turn_id,
                    is_en=is_en,
                )
                if full_stream_text:
                    insight_slot.markdown(full_stream_text)
                _render_export_bar(latest_df, turn_id=turn_id, is_en=is_en)
                _render_followup_chips(followups, turn_id=turn_id, is_en=is_en)
    else:
        with followup_slot.container():
            _render_followup_chips(followups, turn_id=turn_id, is_en=is_en)

    return final_result
