"""Mobile-only fixed bottom navigation bar and Projects/Threads sheet (@st.dialog)."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from apps.web.ui.create_project_modal import show_create_project_dialog
from apps.web.ui.projects_sidebar import _hydrate_thread_history, _switch_to_project
from apps.web.ui.settings_modal import show_settings_dialog
from server.database.project_store import (
    create_project_thread,
    delete_project_thread,
    list_project_threads,
    list_projects,
    slugify_project_id,
)
from server.shared.column_labels import clean_vn_display_text
from server.shared.i18n import get_current_language


@st.dialog("Projects & Threads", width="small")
def _mobile_projects_sheet(connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """Single-column mobile sheet for browsing Projects (DBs) and switching Threads."""
    is_en = get_current_language() == "en"
    lang = "en" if is_en else "vi"
    active_pid = slugify_project_id(
        st.session_state.get("active_project_id") or st.session_state.get("db_name") or "demo_chocolate"
    )
    active_sid = str(st.session_state.get("session_id") or "")

    projects = list_projects()
    if not projects:
        st.caption("No database projects yet." if is_en else "Chưa có Project CSDL nào.")
        return

    for proj in projects:
        pid = proj["project_id"]
        is_active = pid == active_pid
        t_count = int(proj.get("table_count") or 0)
        label = f"{proj['name']}" + (f" · {t_count}" if t_count > 0 else "")
        with st.expander(label, expanded=is_active):
            if st.button(
                "+ New Thread" if is_en else "+ Thread mới",
                key=f"mob_new_th_{pid}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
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

            threads = list_project_threads(pid, limit=8)
            if not threads:
                st.caption("No threads yet" if is_en else "Chưa có thread nào")
            for th in threads:
                tid = th["session_id"]
                raw_title = clean_vn_display_text((th.get("title") or "").strip()) or (
                    "New thread" if is_en else "Thread mới"
                )
                short_title = raw_title if len(raw_title) <= 32 else raw_title[:31] + "…"
                is_curr = is_active and tid == active_sid
                ct_open, ct_del = st.columns([0.84, 0.16], gap="small")
                with ct_open:
                    if st.button(
                        short_title,
                        key=f"mob_th_{pid}_{tid}",
                        type="primary" if is_curr else "secondary",
                        use_container_width=True,
                        help=raw_title,
                    ):
                        if not is_active and not _switch_to_project(proj, connect_fn):
                            return
                        st.session_state["active_project_id"] = pid
                        st.session_state["session_id"] = tid
                        st.session_state["history"] = _hydrate_thread_history(
                            tid, st.session_state.get("engine"), lang
                        )
                        st.session_state["focused_turn_idx"] = None
                        st.session_state["view_mode"] = "chat"
                        st.rerun()
                with ct_del:
                    if st.button("×", key=f"mob_del_{pid}_{tid}", use_container_width=True):
                        delete_project_thread(tid)
                        if is_curr:
                            fresh = create_project_thread(pid)
                            st.session_state["session_id"] = fresh["session_id"]
                            st.session_state["history"] = []
                        st.rerun()


def render_mobile_bottom_nav(*, connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """Render fixed 5-item mobile bottom navigation bar (hidden on desktop >= 769px via CSS)."""
    is_en = get_current_language() == "en"
    view_mode = str(st.session_state.get("view_mode") or "chat")

    with st.container(key="vx_mobile_nav"):
        c_chat, c_proj, c_new, c_dash, c_cfg = st.columns(5, gap="small")
        with c_chat:
            if st.button(
                "Chat",
                key="mob_nav_chat",
                type="primary" if view_mode == "chat" else "secondary",
                use_container_width=True,
            ):
                st.session_state["view_mode"] = "chat"
                st.rerun()
        with c_proj:
            if st.button(
                "Projects",
                key="mob_nav_projects",
                type="secondary",
                use_container_width=True,
            ):
                _mobile_projects_sheet(connect_fn)
        with c_new:
            if st.button(
                "+ New" if is_en else "+ Mới",
                key="mob_nav_new_proj",
                type="secondary",
                use_container_width=True,
            ):
                show_create_project_dialog(connect_fn=connect_fn)
        with c_dash:
            if st.button(
                "Dash",
                key="mob_nav_dash",
                type="primary" if view_mode == "dashboard" else "secondary",
                use_container_width=True,
            ):
                st.session_state["view_mode"] = "dashboard"
                st.rerun()
        with c_cfg:
            if st.button(
                "Config" if is_en else "Cài đặt",
                key="mob_nav_cfg",
                type="secondary",
                use_container_width=True,
            ):
                show_settings_dialog(connect_fn=connect_fn)
