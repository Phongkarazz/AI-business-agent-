"""Minimal Antigravity/Claude-style centered welcome screen inside the active Project."""

from __future__ import annotations

from typing import Any, List

import streamlit as st

from apps.web.ui.components import render_voice_input_button
from server.analytics.heuristics import (
    generate_categorized_starter_prompts,
    generate_dynamic_heuristic_prompts,
)
from server.shared.i18n import t


def render_antigravity_welcome(
    *,
    engine: Any,
    tables: List[str],
    schema_context: str,
    provider_name: str,
    model_disp: str,
    curr_lang: str,
) -> None:
    """Render minimal centered New Thread view with zero redundant technical clutter."""
    is_en = curr_lang == "en"

    st.markdown('<div class="vx-welcome-marker" style="display:none;"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <style>
        .st-key-vx_welcome_starter {
            max-width: 760px !important;
            margin: 0 auto !important;
            padding-top: clamp(2.5rem, 10vh, 5.5rem) !important;
        }
        .vx-ag-hero {
            text-align: center !important;
            margin: 0 auto 22px auto !important;
            width: 100% !important;
        }
        .vx-ag-hero .hero-title {
            font-size: clamp(1.5rem, 2.6vw, 2rem) !important;
            font-weight: 600 !important;
            color: #F8FAFC !important;
            letter-spacing: -0.025em !important;
            line-height: 1.25 !important;
            margin: 0 !important;
            text-align: center !important;
            text-shadow: none !important;
        }
        /* Option A: Unified single-border Antigravity / Claude composer (Streamlit renders div[data-testid="stForm"]) */
        .st-key-vx_welcome_starter [data-testid="stForm"] {
            background: #121621 !important;
            border: 1px solid rgba(255, 255, 255, 0.11) !important;
            border-radius: 16px !important;
            padding: 6px 8px 6px 14px !important;
            margin: 0 auto 20px auto !important;
            box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28) !important;
            transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"]:hover {
            border-color: rgba(255, 255, 255, 0.19) !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"]:focus-within {
            border-color: rgba(59, 130, 246, 0.72) !important;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14), 0 8px 28px rgba(0, 0, 0, 0.34) !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stHorizontalBlock"] {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 6px !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            width: auto !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
            flex: 0 0 40px !important;
            min-width: 40px !important;
            max-width: 40px !important;
            width: 40px !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stTextInput"],
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stTextInput"] *,
        .st-key-vx_welcome_starter [data-testid="stForm"] .react-aria-TextField,
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stTextInputRootElement"],
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stTextInputRootElement"][data-focused="true"],
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stTextInputRootElement"][data-hovered="true"],
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-baseweb="input"],
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-baseweb="base-input"],
        .st-key-vx_welcome_starter [data-testid="stForm"] input[data-testid="stTextInputField"],
        .st-key-vx_welcome_starter [data-testid="stForm"] input {
            background: transparent !important;
            background-color: transparent !important;
            border: 0 none transparent !important;
            border-width: 0 !important;
            border-color: transparent !important;
            box-shadow: none !important;
            outline: none !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] input {
            color: #F8FAFC !important;
            font-size: 0.95rem !important;
            height: 40px !important;
            min-height: 40px !important;
            padding: 0 42px 0 2px !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button {
            width: 36px !important;
            min-width: 36px !important;
            max-width: 36px !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 0 !important;
            margin-left: auto !important;
            border-radius: 10px !important;
            background: #2563EB !important;
            border: none !important;
            color: #FFFFFF !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            line-height: 1 !important;
            box-shadow: none !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
        }
        .st-key-vx_welcome_starter [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button:hover {
            background: #3B82F6 !important;
            color: #FFFFFF !important;
        }
        @media (min-width: 769px) {
            .st-key-vx_welcome_starter .stTabs [data-baseweb="tab-list"] {
                justify-content: center !important;
                margin-bottom: 12px !important;
            }
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button {
            background: #11151E !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 10px !important;
            padding: 10px 13px !important;
            min-height: 44px !important;
            height: auto !important;
            text-align: left !important;
            justify-content: flex-start !important;
            white-space: normal !important;
            line-height: 1.38 !important;
            box-shadow: none !important;
            color: #E2E8F0 !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
        }
        .st-key-vx_welcome_starter [data-baseweb="tab-panel"] button:hover,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] button:hover {
            border-color: rgba(59, 130, 246, 0.55) !important;
            background: #151A26 !important;
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    heading = "What would you like to analyze?" if is_en else "Bạn cần phân tích gì?"
    st.markdown(f'<div class="vx-ag-hero"><h1 class="hero-title">{heading}</h1></div>', unsafe_allow_html=True)

    placeholder = "Ask about your data..." if is_en else "Hỏi về dữ liệu của bạn..."
    submit_help = "Send" if is_en else "Gửi câu hỏi"
    with st.form(key="center_hero_search_form", clear_on_submit=True, border=True):
        c_in, c_btn = st.columns([0.92, 0.08], gap="small", vertical_alignment="center")
        with c_in:
            hero_query = st.text_input(
                "Search",
                placeholder=placeholder,
                label_visibility="collapsed",
                key="hero_search_input",
            )
        with c_btn:
            hero_submit = st.form_submit_button(
                "↑",
                type="primary",
                help=submit_help,
                use_container_width=False,
            )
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
        fallback_title = "Database Overview" if is_en else "Tổng quan dữ liệu"
        fallback_prompt = (
            "Show overview of all tables in the database"
            if is_en
            else "Hiển thị tổng quan các bảng trong cơ sở dữ liệu"
        )
        categorized = {
            t("starter_tab_trends"): [
                {"icon": "", "title": fallback_title, "prompt": fallback_prompt, "desc": ""}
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

                    st.button(
                        str(card.get("title") or "").strip(),
                        key=f"btn_cat_{tab_idx}_{card_idx}",
                        type="secondary",
                        use_container_width=True,
                        help=str(card.get("prompt") or ""),
                        on_click=_make_click_handler(card["prompt"]),
                    )
