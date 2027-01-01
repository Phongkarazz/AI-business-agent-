"""Antigravity-style sidebar thread row with quick delete button and ⋯ action popover menu."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

import streamlit as st

from server.database.project_store import (
    archive_project_thread,
    create_project_thread,
    delete_project_thread,
    fork_project_thread,
    list_project_threads,
    rename_project_thread,
    toggle_pin_project,
    toggle_pin_thread,
)
from server.database.session_store import get_session
from server.shared.column_labels import clean_vn_display_text


def _build_thread_transcript(session_id: str) -> str:
    sess = get_session(session_id)
    if not sess or not sess.get("turns"):
        return sess.get("title", "") if sess else ""
    parts: List[str] = []
    for idx, tr in enumerate(sess["turns"], start=1):
        q = clean_vn_display_text(str(tr.get("query") or "").strip())
        ans = str(tr.get("insights") or tr.get("explanation") or tr.get("summary") or "").strip()
        sql = str(tr.get("sql") or "").strip()
        block = [f"### {idx}. {q}"]
        if ans:
            block.append(ans)
        if sql:
            block.append(f"```sql\n{sql}\n```")
        parts.append("\n\n".join(block))
    return "\n\n---\n\n".join(parts)


def _reset_after_thread_removal(
    pid: str,
    removed_tid: str,
    active_sid: str,
    is_active_proj: bool,
    hydrate_fn: Callable[[str, Any, str], List[Dict[str, Any]]],
    lang: str,
) -> None:
    """If the active thread was deleted/archived, switch smoothly to the next thread or a fresh empty one."""
    if not is_active_proj or removed_tid != active_sid:
        return
    remaining = list_project_threads(pid, limit=10)
    if remaining:
        next_tid = remaining[0]["session_id"]
        st.session_state["session_id"] = next_tid
        st.session_state["history"] = hydrate_fn(next_tid, st.session_state.get("engine"), lang)
    else:
        fresh = create_project_thread(pid)
        st.session_state["session_id"] = fresh["session_id"]
        st.session_state["history"] = []
    st.session_state["focused_turn_idx"] = None


@st.dialog("Đổi tên hội thoại")
def _rename_thread_dialog(tid: str, current_title: str, is_en: bool) -> None:
    new_name = st.text_input(
        "Thread name" if is_en else "Tên hội thoại",
        value=current_title,
        key=f"dlg_ren_in_{tid}",
    )
    c_cancel, c_save = st.columns(2, gap="small")
    with c_cancel:
        if st.button("Cancel" if is_en else "Hủy", key=f"dlg_ren_cancel_{tid}", use_container_width=True):
            st.rerun()
    with c_save:
        if st.button(
            "Save" if is_en else "Lưu",
            key=f"dlg_ren_save_{tid}",
            type="primary",
            use_container_width=True,
        ):
            if rename_project_thread(tid, new_name):
                st.rerun()


@st.dialog("Sao chép hội thoại")
def _copy_thread_dialog(tid: str, current_title: str) -> None:
    st.code(_build_thread_transcript(tid) or current_title, language="markdown")


def render_sidebar_thread_row(
    *,
    proj: Dict[str, Any],
    th: Dict[str, Any],
    is_active_proj: bool,
    active_sid: str,
    is_en: bool,
    lang: str,
    connect_fn: Callable[..., tuple[bool, str]],
    switch_fn: Callable[[Dict[str, Any], Callable[..., tuple[bool, str]]], bool],
    hydrate_fn: Callable[[str, Any, str], List[Dict[str, Any]]],
) -> None:
    """Render one thread row: [ Thread title | ⋯ Antigravity menu | × quick delete ]."""
    pid = proj["project_id"]
    tid = th["session_id"]
    raw_title = clean_vn_display_text((th.get("title") or "").strip()) or (
        "New thread" if is_en else "Thread mới"
    )
    is_pinned = bool(th.get("pinned"))
    pin_prefix = "★ " if is_pinned else ""
    short_title = (
        f"{pin_prefix}{raw_title}"
        if len(f"{pin_prefix}{raw_title}") <= 22
        else f"{pin_prefix}{raw_title}"[:21] + "…"
    )
    is_curr_th = is_active_proj and tid == active_sid

    with st.container(key=f"vx_throw_{pid}_{tid}"):
        c_title, c_menu, c_del = st.columns([0.74, 0.13, 0.13], gap="small", vertical_alignment="center")
        with c_title:
            if is_curr_th:
                with st.container(key=f"vx_active_th_{pid}_{tid}"):
                    clicked = st.button(
                        short_title,
                        key=f"sb_th_{pid}_{tid}",
                        use_container_width=True,
                        type="secondary",
                        help=raw_title,
                    )
            else:
                clicked = st.button(
                    short_title,
                    key=f"sb_th_{pid}_{tid}",
                    use_container_width=True,
                    type="secondary",
                    help=raw_title,
                )
            if clicked:
                if not is_active_proj and not switch_fn(proj, connect_fn):
                    return
                st.session_state["active_project_id"] = pid
                st.session_state["session_id"] = tid
                st.session_state["history"] = hydrate_fn(tid, st.session_state.get("engine"), lang)
                st.session_state["focused_turn_idx"] = None
                st.session_state["view_mode"] = "chat"
                st.rerun()

        with c_menu:
            with st.popover("⋯", use_container_width=True):
                if st.button(
                    "Rename" if is_en else "Đổi tên",
                    key=f"th_ren_btn_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    _rename_thread_dialog(tid, raw_title, is_en)

                pin_lbl = (
                    ("Unpin Conversation" if is_pinned else "Pin This Conversation")
                    if is_en
                    else ("Bỏ ghim hội thoại" if is_pinned else "Ghim hội thoại này")
                )
                if st.button(
                    pin_lbl,
                    key=f"th_pin_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    toggle_pin_thread(tid)
                    st.rerun()

                proj_pinned = bool(proj.get("pinned"))
                pin_proj_lbl = (
                    ("Unpin Entire Project" if proj_pinned else "Pin Entire Project")
                    if is_en
                    else ("Bỏ ghim Project" if proj_pinned else "Ghim toàn bộ Project")
                )
                if st.button(
                    pin_proj_lbl,
                    key=f"th_pinp_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    toggle_pin_project(pid)
                    st.rerun()

                st.markdown('<hr class="vx-menu-sep" />', unsafe_allow_html=True)

                if st.button(
                    "Copy" if is_en else "Sao chép",
                    key=f"th_copy_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    _copy_thread_dialog(tid, raw_title)

                if st.button(
                    "Fork" if is_en else "Tách nhánh (Fork)",
                    key=f"th_fork_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    forked = fork_project_thread(tid)
                    if forked:
                        if not is_active_proj and not switch_fn(proj, connect_fn):
                            return
                        st.session_state["active_project_id"] = pid
                        st.session_state["session_id"] = forked["session_id"]
                        st.session_state["history"] = hydrate_fn(
                            forked["session_id"], st.session_state.get("engine"), lang
                        )
                        st.session_state["focused_turn_idx"] = None
                        st.session_state["view_mode"] = "chat"
                        st.rerun()

                st.markdown('<hr class="vx-menu-sep" />', unsafe_allow_html=True)

                if st.button(
                    "Archive" if is_en else "Lưu trữ",
                    key=f"th_arch_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    archive_project_thread(tid)
                    _reset_after_thread_removal(
                        pid, tid, active_sid, is_active_proj, hydrate_fn, lang
                    )
                    st.rerun()

                if st.button(
                    "Delete" if is_en else "Xóa",
                    key=f"th_delm_{pid}_{tid}",
                    type="secondary",
                    use_container_width=True,
                ):
                    delete_project_thread(tid)
                    _reset_after_thread_removal(
                        pid, tid, active_sid, is_active_proj, hydrate_fn, lang
                    )
                    st.rerun()

        with c_del:
            if st.button(
                "×",
                key=f"sb_del_{pid}_{tid}",
                type="secondary",
                use_container_width=True,
                help="Delete thread" if is_en else "Xóa hội thoại",
            ):
                delete_project_thread(tid)
                _reset_after_thread_removal(
                    pid, tid, active_sid, is_active_proj, hydrate_fn, lang
                )
                st.rerun()
