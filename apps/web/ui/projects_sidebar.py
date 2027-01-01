"""Antigravity-style Projects (1 Project = 1 DB) -> Multi-Threads sidebar renderer."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

import streamlit as st

from apps.web.ui.branding import render_veraxus_logo_svg
from apps.web.ui.create_project_modal import show_create_project_dialog
from apps.web.ui.i18n_ui import render_language_switcher_button
from apps.web.ui.settings_modal import show_settings_dialog
from apps.web.ui.thread_actions import render_sidebar_thread_row
from server.analytics.anomaly import analyze_data_anomalies
from server.database.project_store import (
    create_project_thread,
    list_project_threads,
    list_projects,
    slugify_project_id,
)
from server.database.query_runner import read_sql_capped
from server.database.schema import get_table_columns_info, get_table_names
from server.database.session_store import get_session
from server.shared.i18n import get_current_language


def _switch_to_project(
    proj: Dict[str, Any],
    connect_fn: Callable[..., tuple[bool, str]],
) -> bool:
    """Reconnect the Streamlit engine to a stored project using current AI credentials."""
    meta = proj.get("meta") or {}
    source_type = str(proj.get("source_type") or "upload")
    workspace_dir = str(proj.get("workspace_dir") or "")
    db_name = str(proj.get("db_name") or proj.get("project_id") or "")
    provider = str(st.session_state.get("provider") or "Ollama (Local AI Offline)")
    model_name = str(st.session_state.get("model_name") or "qwen2.5-coder:3b")
    api_key = ""
    base_url = ""
    if "ollama" in provider.lower():
        api_key = str(st.session_state.get("api_key_ollama") or "ollama")
        base_url = str(st.session_state.get("ollama_base_url") or "http://localhost:11434/v1")
    elif "gemini" in provider.lower():
        api_key = str(st.session_state.get("api_key_gemini") or "")
    elif "openrouter" in provider.lower():
        api_key = str(st.session_state.get("api_key_openrouter") or "")
        base_url = str(st.session_state.get("openrouter_base_url") or "https://openrouter.ai/api/v1")
    elif "qwen" in provider.lower():
        api_key = str(st.session_state.get("api_key_qwen") or "")
        base_url = str(st.session_state.get("qwen_base_url") or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1")

    ok, detail = connect_fn(
        use_demo=(source_type == "demo"),
        db_host=str(meta.get("db_host") or ""),
        db_port=str(meta.get("db_port") or "3306"),
        db_user=str(meta.get("db_user") or ""),
        db_pass=str(st.session_state.get("_db_pass_for_sanitize") or ""),
        db_name=db_name,
        use_ssl=bool(meta.get("use_ssl", False)),
        run_local=bool(meta.get("run_local", False)),
        effective_provider=provider,
        clean_api_key=api_key,
        custom_base_url=base_url,
        selected_model=model_name,
        schema_context_input="",
        custom_workspace_dir=workspace_dir if source_type == "upload" else "",
    )
    if not ok:
        st.warning(str(detail)[:140])
    return ok


def _hydrate_thread_history(session_id: str, engine: Any, lang: str) -> List[Dict[str, Any]]:
    """Load persisted thread turns with full SQL, Markdown insights, anomalies, and follow-ups."""
    sess = get_session(session_id)
    if not sess:
        return []
    hydrated: List[Dict[str, Any]] = []
    for tr in sess.get("turns") or []:
        sql = str(tr.get("sql") or "").strip()
        df = None
        anomalies_info: Dict[str, Any] = {}
        if sql and engine is not None and sql.lower().lstrip().startswith(("select", "with")):
            try:
                df, _ = read_sql_capped(sql, engine, cap=250, timeout_seconds=5.0)
                if df is not None and not df.empty:
                    anomalies_info = analyze_data_anomalies(df) or {}
            except Exception:
                df = None
        full_exp = str(tr.get("explanation") or tr.get("summary") or "").strip() or None
        full_ins = str(tr.get("insights") or "").strip() or None
        has_df = df is not None and not df.empty
        if has_df and full_exp and full_ins and full_exp == full_ins:
            full_exp = None
        hydrated.append({
            "query": str(tr.get("query") or ""),
            "sql": sql or None,
            "df": df,
            "explanation": full_exp,
            "insights": full_ins,
            "anomalies_info": anomalies_info,
            "followups": list(tr.get("followups") or []),
            "lang": lang,
            "is_datamate_turn": st.session_state.get("datamate_knowledge") is not None,
        })
    return hydrated


def render_antigravity_projects_sidebar(
    *,
    engine: Any,
    connect_fn: Callable[..., tuple[bool, str]],
    preview_dialog_fn: Callable[[Any, List[str], str], None],
) -> None:
    """Render the collapsible Antigravity Projects -> Multi-Threads sidebar."""
    is_en = get_current_language() == "en"
    lang = "en" if is_en else "vi"
    active_pid = slugify_project_id(
        st.session_state.get("active_project_id") or st.session_state.get("db_name") or "demo_chocolate"
    )
    active_sid = str(st.session_state.get("session_id") or "")

    with st.sidebar:
        st.markdown(
            """
            <style>
                [data-testid="stSidebar"],
                [data-testid="stSidebar"] > div:first-child,
                [data-testid="stSidebarContent"],
                [data-testid="stSidebarUserContent"] {
                    background-color: #0F1219 !important;
                    border-right: 1px solid rgba(255, 255, 255, 0.06) !important;
                }
                .vx-sb-hdr {
                    font-size: 0.70rem;
                    font-weight: 600;
                    letter-spacing: 0.06em;
                    text-transform: uppercase;
                    color: #8B95A7;
                    margin: 2px 0 0 2px;
                }
                [data-testid="stSidebar"] [data-testid="stExpander"] {
                    border: none !important;
                    border-radius: 8px !important;
                    background: transparent !important;
                    margin-bottom: 2px !important;
                }
                [data-testid="stSidebar"] [data-testid="stExpander"] > details {
                    border: none !important;
                    background: transparent !important;
                }
                [data-testid="stSidebar"] [data-testid="stExpander"] summary {
                    padding: 5px 6px !important;
                    font-size: 0.82rem !important;
                    font-weight: 600 !important;
                    color: #CBD5E1 !important;
                    border-radius: 7px !important;
                }
                [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
                    background: rgba(255, 255, 255, 0.05) !important;
                    color: #F8FAFC !important;
                }
                [data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
                    padding: 2px 0 4px 10px !important;
                    border: none !important;
                }
                [data-testid="stSidebar"] .stButton > button {
                    min-height: 30px !important;
                    padding: 4px 8px !important;
                    border-radius: 7px !important;
                    font-size: 0.80rem !important;
                    font-weight: 500 !important;
                    box-shadow: none !important;
                }
                [data-testid="stSidebar"] .stButton > button[kind="secondary"],
                [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
                    background: transparent !important;
                    border: none !important;
                    box-shadow: none !important;
                    color: #CBD5E1 !important;
                    justify-content: flex-start !important;
                    text-align: left !important;
                    min-height: 30px !important;
                    padding: 4px 8px !important;
                    border-radius: 7px !important;
                }
                [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] > div,
                [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] p {
                    width: 100% !important;
                    text-align: left !important;
                    justify-content: flex-start !important;
                    margin: 0 !important;
                }
                [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] button > div,
                [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] button p {
                    text-align: center !important;
                    justify-content: center !important;
                }
                [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover,
                [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
                    background: rgba(255, 255, 255, 0.06) !important;
                    border: none !important;
                    color: #F8FAFC !important;
                }
                [data-testid="stSidebar"] div[class*="st-key-vx_active_th_"] .stButton > button,
                [data-testid="stSidebar"] div[class*="st-key-vx_active_th_"] button[data-testid="stBaseButton-secondary"] {
                    background: rgba(255, 255, 255, 0.09) !important;
                    color: #F8FAFC !important;
                    font-weight: 600 !important;
                }
                [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] button {
                    padding: 4px 4px !important;
                    font-size: 0.77rem !important;
                    white-space: nowrap !important;
                    justify-content: center !important;
                }
                /* Keep thread title left-aligned inside 3-col thread action row */
                [data-testid="stSidebar"] div[class*="st-key-sb_th_"] button,
                [data-testid="stSidebar"] div[class*="st-key-sb_th_"] button > div,
                [data-testid="stSidebar"] div[class*="st-key-sb_th_"] button p {
                    text-align: left !important;
                    justify-content: flex-start !important;
                    padding-left: 6px !important;
                    font-size: 0.79rem !important;
                }
                /* Compact borderless Antigravity '⋯' popover & '×' delete buttons on thread rows */
                [data-testid="stSidebar"] div[class*="st-key-vx_throw_"] [data-testid="stPopover"] button,
                [data-testid="stSidebar"] div[class*="st-key-sb_del_"] button {
                    background: transparent !important;
                    border: none !important;
                    box-shadow: none !important;
                    min-height: 28px !important;
                    height: 28px !important;
                    min-width: 0 !important;
                    padding: 0 !important;
                    color: #64748B !important;
                    font-size: 0.92rem !important;
                    justify-content: center !important;
                }
                [data-testid="stSidebar"] div[class*="st-key-vx_throw_"] [data-testid="stPopover"] button > * {
                    display: none !important;
                }
                [data-testid="stSidebar"] div[class*="st-key-vx_throw_"] [data-testid="stPopover"] button::after {
                    content: "⋯";
                    display: inline-block;
                    font-size: 0.95rem;
                    line-height: 1;
                    color: inherit;
                }
                [data-testid="stSidebar"] div[class*="st-key-vx_throw_"] [data-testid="stPopover"] button:hover {
                    background: rgba(255, 255, 255, 0.08) !important;
                    color: #F8FAFC !important;
                }
                [data-testid="stSidebar"] div[class*="st-key-sb_del_"] button:hover {
                    background: rgba(248, 113, 113, 0.14) !important;
                    color: #F87171 !important;
                }
                /* Sleek dark Antigravity context menu popover */
                div[data-baseweb="popover"] > div,
                div[data-testid="stPopoverBody"] {
                    background: #141822 !important;
                    border: 1px solid rgba(255, 255, 255, 0.10) !important;
                    border-radius: 12px !important;
                    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55) !important;
                }
                div[data-testid="stPopoverBody"] {
                    padding: 6px !important;
                    min-width: 210px !important;
                    max-width: 245px !important;
                }
                div[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"] {
                    gap: 2px !important;
                }
                div[data-testid="stPopoverBody"] .stButton > button {
                    background: transparent !important;
                    border: none !important;
                    box-shadow: none !important;
                    min-height: 32px !important;
                    height: 32px !important;
                    padding: 4px 10px !important;
                    border-radius: 7px !important;
                    color: #CBD5E1 !important;
                    font-size: 0.82rem !important;
                    font-weight: 500 !important;
                    justify-content: flex-start !important;
                    text-align: left !important;
                }
                div[data-testid="stPopoverBody"] .stButton > button > div,
                div[data-testid="stPopoverBody"] .stButton > button p {
                    width: 100% !important;
                    text-align: left !important;
                    justify-content: flex-start !important;
                    margin: 0 !important;
                }
                div[data-testid="stPopoverBody"] .stButton > button:hover {
                    background: rgba(255, 255, 255, 0.07) !important;
                    color: #F8FAFC !important;
                }
                div[data-testid="stPopoverBody"] div[class*="st-key-th_delm_"] .stButton > button {
                    color: #FCA5A5 !important;
                }
                div[data-testid="stPopoverBody"] div[class*="st-key-th_delm_"] .stButton > button:hover {
                    background: rgba(248, 113, 113, 0.14) !important;
                    color: #F87171 !important;
                }
                hr.vx-menu-sep {
                    margin: 4px 6px !important;
                    border: none !important;
                    border-top: 1px solid rgba(255, 255, 255, 0.08) !important;
                }
                [data-testid="stSidebar"] div[class*="st-key-sidebar_btn_new_project"] .stButton > button,
                [data-testid="stSidebar"] div[class*="st-key-sidebar_btn_new_project"] button[data-testid="stBaseButton-primary"] {
                    background: #2563EB !important;
                    color: #FFFFFF !important;
                    border: 1px solid rgba(255, 255, 255, 0.08) !important;
                    min-height: 34px !important;
                    border-radius: 8px !important;
                    justify-content: center !important;
                }
            </style>
            """,
            unsafe_allow_html=True,
        )

        sb_logo = render_veraxus_logo_svg(size=22, prefix="sb")
        st.markdown(
            f'<div style="padding: 2px 2px 10px 2px; display:flex; align-items:center; gap:9px;">'
            f'{sb_logo}<span style="font-size:1.10rem; font-weight:700; color:#F8FAFC; letter-spacing:-0.02em;">Veraxus</span>'
            f"</div>",
            unsafe_allow_html=True,
        )

        # Primary CTA: Open Antigravity Create Project popup modal
        new_proj_lbl = "+ New Project" if is_en else "+ Project mới"
        if st.button(new_proj_lbl, type="primary", use_container_width=True, key="sidebar_btn_new_project"):
            show_create_project_dialog(connect_fn=connect_fn)

        # Projects header
        projects = list_projects()
        st.markdown(
            f'<div class="vx-sb-hdr" style="margin:12px 0 6px 2px;">Projects · {len(projects)}</div>',
            unsafe_allow_html=True,
        )

        if not projects:
            st.caption("No database projects yet." if is_en else "Chưa có Project CSDL nào.")

        for proj in projects:
            pid = proj["project_id"]
            is_active = pid == active_pid
            t_count = int(proj.get("table_count") or 0)
            p_pin = "★ " if proj.get("pinned") else ""
            label = f"{p_pin}{proj['name']}" + (f" · {t_count}" if t_count > 0 else "")
            with st.expander(label, expanded=is_active):
                c_new, c_dash = st.columns([0.46, 0.54], gap="small")
                with c_new:
                    if st.button(
                        "+ Thread",
                        key=f"sb_new_th_{pid}",
                        use_container_width=True,
                        type="secondary",
                    ):
                        if not is_active and not _switch_to_project(proj, connect_fn):
                            return
                        new_th = create_project_thread(pid)
                        st.session_state["active_project_id"] = pid
                        st.session_state["session_id"] = new_th["session_id"]
                        st.session_state["history"] = []
                        st.session_state["query_cache"] = {}
                        st.session_state["focused_turn_idx"] = None
                        st.session_state["view_mode"] = "chat"
                        st.rerun()
                with c_dash:
                    if st.button(
                        "Dashboard",
                        key=f"sb_dash_{pid}",
                        use_container_width=True,
                        type="secondary",
                    ):
                        if not is_active and not _switch_to_project(proj, connect_fn):
                            return
                        st.session_state["active_project_id"] = pid
                        st.session_state["view_mode"] = "dashboard"
                        st.rerun()

                # Active project schema explorer (collapsed by default to keep Projects -> Threads clean)
                if is_active and engine is not None:
                    tables = get_table_names(engine)
                    if tables:
                        tbl_hdr = f"Tables ({len(tables)})" if is_en else f"Bảng dữ liệu ({len(tables)})"
                        with st.expander(tbl_hdr, expanded=False):
                            selected_table = st.selectbox(
                                "Table" if is_en else "Bảng dữ liệu",
                                tables,
                                key="sidebar_selected_table",
                                label_visibility="collapsed",
                            )
                            col_cnt = len(get_table_columns_info(engine, selected_table))
                            open_lbl = f"Open {selected_table} ({col_cnt})" if is_en else f"Mở bảng {selected_table} ({col_cnt})"
                            if st.button(
                                open_lbl,
                                key=f"sidebar_btn_preview_{selected_table}",
                                use_container_width=True,
                                type="secondary",
                            ):
                                preview_dialog_fn(engine, tables, selected_table)

                # Project-scoped threads (keep at most 1 empty 'Thread mới' visible to prevent spam)
                raw_threads = list_project_threads(pid, limit=12)
                non_empty_threads = [t for t in raw_threads if int(t.get("turn_count") or 0) > 0]
                empty_threads = [t for t in raw_threads if int(t.get("turn_count") or 0) == 0]
                kept_empty = next(
                    (t for t in empty_threads if is_active and t["session_id"] == active_sid),
                    empty_threads[0] if empty_threads else None,
                )
                threads = ([kept_empty] if kept_empty is not None else []) + non_empty_threads
                if not threads:
                    st.caption("No threads yet" if is_en else "Chưa có thread nào")
                for th in threads:
                    render_sidebar_thread_row(
                        proj=proj,
                        th=th,
                        is_active_proj=is_active,
                        active_sid=active_sid,
                        is_en=is_en,
                        lang=lang,
                        connect_fn=connect_fn,
                        switch_fn=_switch_to_project,
                        hydrate_fn=_hydrate_thread_history,
                    )

        st.markdown("<hr style='margin: 12px 0 10px 0; border: none; border-top: 1px solid rgba(255,255,255,0.08);' />", unsafe_allow_html=True)

        # Bottom footer: AI Settings popup modal + Language toggle
        if st.button(
            "AI & DB Settings" if is_en else "Cấu hình AI & CSDL",
            key="sidebar_btn_settings",
            use_container_width=True,
            type="secondary",
        ):
            show_settings_dialog(connect_fn=connect_fn)

        render_language_switcher_button(key_suffix="sidebar_lang_switch")
