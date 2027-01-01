"""Single-screen Antigravity-style Settings popup modal (@st.dialog)."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from apps.web.ui.create_project_modal import show_create_project_dialog
from server.database.schema import get_table_names
from server.llm.client import get_llm_client, normalize_model_for_openrouter
from server.shared.config_store import load_saved_config, save_user_config
from server.shared.i18n import get_current_language, set_current_language

_PROVIDER_OPTIONS = [
    "Gemini (Google)",
    "Ollama (Local AI Offline)",
    "OpenRouter",
    "Alibaba Qwen",
]

_DEFAULT_MODELS = {
    "Gemini (Google)": "gemini-3.7-flash",
    "Ollama (Local AI Offline)": "qwen2.5-coder:3b",
    "OpenRouter": "google/gemini-2.5-flash",
    "Alibaba Qwen": "qwen-plus",
}

_DEFAULT_BASE_URLS = {
    "Ollama (Local AI Offline)": "http://localhost:11434/v1",
    "OpenRouter": "https://openrouter.ai/api/v1",
    "Alibaba Qwen": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
}


def _provider_key_field(provider: str) -> str:
    low = provider.lower()
    if "gemini" in low:
        return "api_key_gemini"
    if "openrouter" in low:
        return "api_key_openrouter"
    if "qwen" in low:
        return "api_key_qwen"
    return "api_key_ollama"


def _provider_url_field(provider: str) -> str:
    low = provider.lower()
    if "ollama" in low:
        return "ollama_base_url"
    if "openrouter" in low:
        return "openrouter_base_url"
    if "qwen" in low:
        return "qwen_base_url"
    return ""


@st.dialog("Cấu hình AI & CSDL", width="large")
def _settings_dialog(connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """In-place settings modal so users never leave the current Project/Thread."""
    is_en = get_current_language() == "en"
    tab_ai, tab_db, tab_prefs = st.tabs(
        ["AI & Model", "Current DB", "Interface & Cache"]
        if is_en
        else ["AI & Model", "CSDL hiện tại", "Giao diện & Dữ liệu"]
    )

    with tab_ai:
        cur_provider = str(st.session_state.get("provider") or "Gemini (Google)")
        if cur_provider not in _PROVIDER_OPTIONS:
            cur_provider = "Gemini (Google)"
        sel_provider = st.selectbox(
            "AI Provider" if is_en else "Nhà cung cấp AI",
            _PROVIDER_OPTIONS,
            index=_PROVIDER_OPTIONS.index(cur_provider),
            key="sm_provider_select",
        )
        default_model = (
            str(st.session_state.get("model_name") or "")
            if sel_provider == cur_provider
            else _DEFAULT_MODELS.get(sel_provider, "gemini-3.7-flash")
        )
        model_input = st.text_input(
            "Model",
            value=default_model or _DEFAULT_MODELS.get(sel_provider, "gemini-3.7-flash"),
            key="sm_model_input",
        )
        key_field = _provider_key_field(sel_provider)
        is_ollama = "ollama" in sel_provider.lower()
        cur_key = str(st.session_state.get(key_field) or ("ollama" if is_ollama else ""))
        api_key_input = st.text_input(
            "API Key",
            value=cur_key,
            type="password",
            key="sm_api_key_input",
            disabled=is_ollama,
            placeholder="ollama" if is_ollama else "sk-...",
        )
        url_field = _provider_url_field(sel_provider)
        base_url_input = ""
        if url_field:
            base_url_input = st.text_input(
                "Base URL",
                value=str(st.session_state.get(url_field) or _DEFAULT_BASE_URLS.get(sel_provider, "")),
                key="sm_base_url_input",
            )

        c_cancel, c_save = st.columns([1, 1], gap="small")
        with c_cancel:
            if st.button("Close" if is_en else "Đóng", key="sm_btn_close", use_container_width=True):
                st.rerun()
        with c_save:
            if st.button(
                "Save & Apply" if is_en else "Lưu & Áp dụng",
                key="sm_btn_save_ai",
                type="primary",
                use_container_width=True,
            ):
                eff_key = "ollama" if is_ollama else (api_key_input or "").strip()
                if not eff_key:
                    st.error("API Key is required." if is_en else "Vui lòng nhập API Key.")
                    return
                eff_model = (model_input or "").strip() or _DEFAULT_MODELS.get(sel_provider, "gemini-3.7-flash")
                if sel_provider == "OpenRouter":
                    eff_model = normalize_model_for_openrouter(eff_model)
                try:
                    client = get_llm_client(sel_provider, eff_key, base_url_input.strip())
                except Exception as exc:
                    st.error(str(exc)[:200])
                    return
                st.session_state["provider"] = sel_provider
                st.session_state["model_name"] = eff_model
                st.session_state[key_field] = eff_key
                if url_field:
                    st.session_state[url_field] = base_url_input.strip()
                st.session_state["client"] = client
                try:
                    cfg = load_saved_config()
                    cfg["provider"] = sel_provider
                    cfg["model_name"] = eff_model
                    if key_field != "api_key_ollama":
                        cfg[key_field] = eff_key
                    if url_field in ("openrouter_base_url", "qwen_base_url"):
                        cfg[url_field] = base_url_input.strip()
                    save_user_config(cfg)
                except Exception:
                    pass
                st.rerun()

    with tab_db:
        pid = str(st.session_state.get("active_project_id") or st.session_state.get("db_name") or "workspace")
        dialect = str(st.session_state.get("db_dialect") or "SQLite")
        engine = st.session_state.get("engine")
        tbl_count = 0
        try:
            if engine is not None:
                tbl_count = len(get_table_names(engine))
        except Exception:
            tbl_count = 0
        st.markdown(
            f"**{'Active Project' if is_en else 'Project đang mở'}:** `{pid}`  \n"
            f"**{'Engine' if is_en else 'Loại CSDL'}:** {dialect}  \n"
            f"**{'Tables' if is_en else 'Số bảng'}:** {tbl_count}"
        )
        if st.button(
            "+ New / Switch DB Project" if is_en else "+ Tạo / Chuyển Project CSDL",
            key="sm_btn_switch_proj",
            type="primary",
            use_container_width=True,
        ):
            st.session_state["_open_create_proj_next"] = True
            st.rerun()

    with tab_prefs:
        lang_choice = st.radio(
            "Language" if is_en else "Ngôn ngữ",
            ["Tiếng Việt (VI)", "English (EN)"],
            index=1 if is_en else 0,
            horizontal=True,
            key="sm_lang_radio",
        )
        new_lang = "en" if "English" in lang_choice else "vi"
        if new_lang != get_current_language():
            set_current_language(new_lang)
            st.rerun()
        if st.button(
            "Clear query cache" if is_en else "Xóa bộ nhớ đệm truy vấn",
            key="sm_btn_clear_cache",
            use_container_width=True,
        ):
            st.session_state["query_cache"] = {}
            st.success("Cache cleared." if is_en else "Đã xóa bộ nhớ đệm.")


def show_settings_dialog(connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """Open the Antigravity-style single-screen Settings modal."""
    _settings_dialog(connect_fn)
