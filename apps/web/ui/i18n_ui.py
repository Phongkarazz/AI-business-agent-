"""Streamlit UI language switcher and session-state i18n binding."""

from __future__ import annotations

import streamlit as st
from server.shared.i18n import (
    get_current_language,
    register_language_store,
    set_current_language,
)


def bind_streamlit_i18n() -> None:
    """Bind server.shared.i18n language storage to Streamlit session_state."""
    def _get() -> str | None:
        if hasattr(st, "session_state") and "language" in st.session_state:
            return st.session_state.get("language")
        return None

    def _set(lang: str) -> None:
        if hasattr(st, "session_state"):
            st.session_state["language"] = lang

    register_language_store(_get, _set)


def render_language_switcher_button(key_suffix: str = "main") -> None:
    """Hiển thị nút chuyển đổi song ngữ gọn gàng, tối giản (VI / EN)."""
    bind_streamlit_i18n()
    current_lang = get_current_language()
    col1, col2 = st.columns([1, 1], gap="small")
    with col1:
        btn_type = "primary" if current_lang == "vi" else "secondary"
        if st.button("VI", key=f"lang_btn_vi_{key_suffix}", type=btn_type, use_container_width=True):
            if current_lang != "vi":
                set_current_language("vi")
                st.rerun()
    with col2:
        btn_type = "primary" if current_lang == "en" else "secondary"
        if st.button("EN", key=f"lang_btn_en_{key_suffix}", type=btn_type, use_container_width=True):
            if current_lang != "en":
                set_current_language("en")
                st.rerun()
