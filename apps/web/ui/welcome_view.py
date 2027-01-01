"""Antigravity-style centered welcome screen inside the active Project."""

from __future__ import annotations

import html
from typing import Any, List

import streamlit as st

from apps.web.ui.components import render_voice_input_button
from server.analytics.heuristics import (
    generate_categorized_starter_prompts,
    generate_dynamic_heuristic_prompts,
)
from server.shared.i18n import t


def _clean_model_label(model_disp: str) -> str:
    low = (model_disp or "").lower()
    if "deepseek-chat" in low or "deepseek-v3" in low:
        return "DeepSeek V3"
    if "deepseek-r1" in low:
        return "DeepSeek R1"
    if "qwen2.5-coder" in low:
        return model_disp.split("/")[-1].replace(":latest", "")
    if "gemini" in low:
        return model_disp.split("/")[-1]
    if "claude" in low:
        return "Claude 3.5 Sonnet"
    return (model_disp or "qwen2.5-coder:3b").split("/")[-1].replace(":latest", "")


def render_antigravity_welcome(
    *,
    engine: Any,
    tables: List[str],
    schema_context: str,
    provider_name: str,
    model_disp: str,
    curr_lang: str,
) -> None:
    """Render Antigravity-style New Thread welcome screen (called inside vx_welcome_starter)."""
    is_en = curr_lang == "en"
    raw_pid = str(st.session_state.get("active_project_id") or st.session_state.get("db_name") or "workspace")
    dialect = str(st.session_state.get("db_dialect") or "SQLite")
    safe_pid = html.escape(raw_pid)
    safe_dialect = html.escape(dialect)
    tbl_count = len(tables or [])
    clean_model = html.escape(_clean_model_label(model_disp))

    st.markdown('<div class="vx-welcome-marker" style="display:none;"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <style>
        .st-key-vx_welcome_starter {
            max-width: 780px !important;
            margin: 0 auto !important;
            padding-top: clamp(1.5rem, 8vh, 4.5rem) !important;
        }
        .vx-ag-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 4px 12px;
            border-radius: 999px;
            border: 1px solid rgba(255, 255, 255, 0.09);
            background: #11151E;
            color: #94A3B8;
            font-size: 0.76rem;
            font-weight: 500;
            white-space: nowrap;
        }
        .vx-ag-dot {
            width: 6px;
            height: 6px;
            border-radius: 999px;
            background: #34D399;
            display: inline-block;
            flex-shrink: 0;
        }
        .vx-ag-hero {
            text-align: center !important;
            margin: 0 auto 20px auto !important;
            width: 100% !important;
        }
        .vx-ag-hero .hero-title {
            font-size: clamp(1.45rem, 2.5vw, 1.95rem) !important;
            font-weight: 600 !important;
            color: #F8FAFC !important;
            letter-spacing: -0.025em !important;
            line-height: 1.25 !important;
            margin: 12px 0 8px 0 !important;
            text-align: center !important;
            text-shadow: none !important;
        }
        .vx-ag-hero p.vx-ag-sub,
        .vx-ag-sub {
            color: #94A3B8 !important;
            font-size: 0.86rem !important;
            line-height: 1.5 !important;
            max-width: 560px !important;
            width: 100% !important;
            margin: 0 auto !important;
            text-align: center !important;
        }
        .st-key-vx_welcome_starter form[data-testid="stForm"] {
            background: #11151E !important;
            border: 1px solid rgba(255, 255, 255, 0.10) !important;
            border-radius: 16px !important;
            padding: 12px 14px 10px 14px !important;
            margin: 0 auto 18px auto !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25) !important;
        }
        .st-key-vx_welcome_starter form[data-testid="stForm"]:focus-within {
            border-color: rgba(59, 130, 246, 0.65) !important;
        }
        .st-key-vx_welcome_starter form[data-testid="stForm"] input {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: #F8FAFC !important;
            font-size: 0.94rem !important;
            padding: 6px 2px 10px 2px !important;
        }
        .st-key-vx_welcome_starter form[data-testid="stForm"] [data-testid="stTextInputRootElement"] {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
        }
        .vx-ag-chip-row {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px;
            padding: 2px 0 6px 0;
        }
        @media (max-width: 768px) {
            .vx-ag-chip-row {
                margin-bottom: 8px !important;
            }
        }
        .vx-ag-chip {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 999px;
            border: 1px solid rgba(255, 255, 255, 0.09);
            background: #0B0E14;
            color: #94A3B8;
            font-size: 0.74rem;
            font-weight: 500;
            white-space: nowrap;
        }
        @media (min-width: 769px) {
            .st-key-vx_welcome_starter .stTabs [data-baseweb="tab-list"] {
                justify-content: center !important;
                margin-bottom: 12px !important;
            }
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] .stButton > button,
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button[data-testid="stBaseButton-secondary"],
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] .stButton > button,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button[data-testid="stBaseButton-secondary"] {
            background: #11151E !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 12px !important;
            padding: 12px 14px !important;
            min-height: 86px !important;
            height: auto !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: flex-start !important;
            white-space: normal !important;
            overflow: visible !important;
            line-height: 1.44 !important;
            box-shadow: none !important;
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button[data-testid="stBaseButton-secondary"] > div,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button[data-testid="stBaseButton-secondary"] > div {
            width: 100% !important;
            text-align: left !important;
            justify-content: flex-start !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            word-break: normal !important;
            overflow-wrap: break-word !important;
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button[data-testid="stBaseButton-secondary"] p,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button[data-testid="stBaseButton-secondary"] p {
            margin: 0 0 4px 0 !important;
            font-size: 0.78rem !important;
            color: #94A3B8 !important;
            text-align: left !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            word-break: normal !important;
            overflow-wrap: break-word !important;
            line-height: 1.44 !important;
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button[data-testid="stBaseButton-secondary"] p strong,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button[data-testid="stBaseButton-secondary"] p strong {
            color: #F1F5F9 !important;
            font-size: 0.83rem !important;
            font-weight: 600 !important;
            display: block !important;
            margin-bottom: 4px !important;
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] .stButton > button:hover,
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button[data-testid="stBaseButton-secondary"]:hover,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] .stButton > button:hover,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button[data-testid="stBaseButton-secondary"]:hover {
            border-color: rgba(59, 130, 246, 0.55) !important;
            background: #151A26 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    heading = (
        "What would you like to analyze in this Project?"
        if is_en
        else "Bạn muốn phân tích gì trong Project này?"
    )
    subtitle = (
        "Each Thread keeps independent history and context inside this Project's database."
        if is_en
        else "Mỗi Thread giữ lịch sử & ngữ cảnh độc lập trong đúng CSDL của Project hiện tại."
    )
    tbl_word = "tables" if is_en else "bảng"
    st.markdown(
        f'<div class="vx-ag-hero">'
        f'<div class="vx-ag-pill"><span class="vx-ag-dot"></span>'
        f"Project: {safe_pid} · {tbl_count} {tbl_word} · {safe_dialect}</div>"
        f'<h1 class="hero-title">{heading}</h1>'
        f'<p class="vx-ag-sub">{subtitle}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )

    placeholder = (
        "Ask Veraxus in this Project..." if is_en else "Hỏi Veraxus trong Project này..."
    )
    submit_lbl = "Send →" if is_en else "Gửi →"
    with st.form(key="center_hero_search_form", clear_on_submit=True, border=True):
        hero_query = st.text_input(
            "Search",
            placeholder=placeholder,
            label_visibility="collapsed",
            key="hero_search_input",
        )
        c_chips, c_btn = st.columns([0.76, 0.24], gap="small", vertical_alignment="center")
        with c_chips:
            st.markdown(
                f'<div class="vx-ag-chip-row">'
                f'<span class="vx-ag-chip">{safe_pid} · {tbl_count} {tbl_word}</span>'
                f'<span class="vx-ag-chip">{clean_model}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with c_btn:
            hero_submit = st.form_submit_button(submit_lbl, type="primary", use_container_width=True)
        if hero_submit and hero_query.strip():
            st.session_state["pending_prompt"] = hero_query.strip()
            st.rerun()

    render_voice_input_button(compact=True)

    categorized = generate_categorized_starter_prompts(
        tables,
        schema_context,
        client=st.session_state.get("client"),
        model_name=model_disp,
        provider=provider_name,
        lang=curr_lang,
    )
    if not categorized or not isinstance(categorized, dict):
        categorized = generate_dynamic_heuristic_prompts(tables, schema_context, lang=curr_lang) or {}
    if not categorized:
        fallback_title = "Database Overview" if is_en else "Tổng Quan Cơ Sở Dữ Liệu"
        fallback_prompt = (
            "Show overview of all tables in the database"
            if is_en
            else "Hiển thị tổng quan các bảng trong cơ sở dữ liệu"
        )
        fallback_desc = "Explore table structures" if is_en else "Khám phá cấu trúc bảng"
        categorized = {
            t("starter_tab_trends"): [
                {"icon": "", "title": fallback_title, "prompt": fallback_prompt, "desc": fallback_desc}
            ]
        }

    cat_keys = list(categorized.keys())
    prompt_tabs = st.tabs(cat_keys)
    for tab_idx, cat_name in enumerate(cat_keys):
        with prompt_tabs[tab_idx]:
            card_list = categorized[cat_name]
            cols = st.columns(len(card_list), gap="small")
            for card_idx, card in enumerate(card_list):
                with cols[card_idx]:

                    def _make_click_handler(prompt_text: str = card["prompt"]):
                        def _handler() -> None:
                            st.session_state["pending_prompt"] = prompt_text

                        return _handler

                    card_md = f"**{card['title']}**\n\n{card['desc']}"
                    st.button(
                        card_md,
                        key=f"btn_cat_{tab_idx}_{card_idx}",
                        type="secondary",
                        use_container_width=True,
                        help=f"Run query: \"{card['prompt']}\"" if is_en else f"Chạy truy vấn: \"{card['prompt']}\"",
                        on_click=_make_click_handler(card["prompt"]),
                    )
