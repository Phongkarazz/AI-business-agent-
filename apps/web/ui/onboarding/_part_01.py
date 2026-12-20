from __future__ import annotations
from apps.web.ui.onboarding._imports import *  # noqa: F401,F403

_ONBOARDING_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent.parent.parent


def _resolve_workspace_dir_candidate(raw_candidate: str) -> pathlib.Path | None:
    """Resolve user-entered absolute, relative, or named workspace folder (e.g. 'cafe_pho_viet/')."""
    raw = (raw_candidate or "").strip().strip('"').strip("'")
    if not raw:
        return None
    p = pathlib.Path(raw).expanduser()
    candidates = [
        p,
        _ONBOARDING_PROJECT_ROOT / raw.rstrip("/\\"),
        _ONBOARDING_PROJECT_ROOT / "data" / "seeds" / "demo_businesses" / raw.rstrip("/\\"),
        _ONBOARDING_PROJECT_ROOT / ".runtime" / "uploaded_workspaces" / raw.rstrip("/\\"),
    ]
    for cand in candidates:
        try:
            if cand.exists() and cand.is_dir():
                return cand.resolve()
        except OSError:
            continue
    return None


def _resolve_demo_ai_target(saved: dict) -> tuple[str, str, str, str]:
    """Determine the effective (provider, api_key, model_name, base_url) for Quick Demo."""
    saved_prov = saved.get("provider", "")
    key_gemini = (saved.get("api_key_gemini") or "").strip()
    key_or = (saved.get("api_key_openrouter") or "").strip()
    key_qwen = (saved.get("api_key_qwen") or "").strip()

    if saved_prov == "Gemini (Google)" and key_gemini:
        effective_provider = "Gemini (Google)"
    elif saved_prov == "OpenRouter" and key_or:
        effective_provider = "OpenRouter"
    elif saved_prov == "Qwen (Alibaba Cloud)" and key_qwen:
        effective_provider = "Qwen (Alibaba Cloud)"
    elif saved_prov == "Ollama (Local AI Offline)":
        effective_provider = "Ollama (Local AI Offline)"
    elif key_gemini:
        effective_provider = "Gemini (Google)"
    elif key_or:
        effective_provider = "OpenRouter"
    elif key_qwen:
        effective_provider = "Qwen (Alibaba Cloud)"
    else:
        effective_provider = "Ollama (Local AI Offline)"

    saved_model = (saved.get("model_name") or "").strip()
    allowed_models = PROVIDER_CONFIGS.get(effective_provider, {}).get("models", [])

    if effective_provider == "Gemini (Google)":
        model = saved_model if saved_model in allowed_models else "gemini-3.7-flash"
        return effective_provider, key_gemini, model, ""
    if effective_provider == "OpenRouter":
        model = saved_model if (saved_model and ("/" in saved_model or saved_model in allowed_models)) else "deepseek/deepseek-chat"
        return effective_provider, key_or, model, saved.get("openrouter_base_url", OPENROUTER_BASE_URL)
    if effective_provider == "Qwen (Alibaba Cloud)":
        model = saved_model if saved_model in allowed_models else "qwen-plus"
        return effective_provider, key_qwen, model, saved.get("qwen_base_url", "")

    key_ollama = (saved.get("api_key_ollama") or "ollama").strip() or "ollama"
    model = saved_model if saved_model in allowed_models else "qwen2.5-coder:3b"
    return effective_provider, key_ollama, model, saved.get("ollama_base_url", OLLAMA_BASE_URL)


def _format_demo_engine_summary(provider: str, model: str, is_en: bool) -> str:
    """Return a concise, honest summary of the active AI engine for the Quick Demo card."""
    short_model = (model or "").split("/")[-1]
    if provider == "Ollama (Local AI Offline)":
        return f"Local Ollama ({short_model})" if is_en else f"Ollama cục bộ ({short_model})"
    if provider == "Gemini (Google)":
        return f"Google Gemini ({short_model})"
    if provider == "Qwen (Alibaba Cloud)":
        return f"Alibaba Qwen ({short_model})"
    return f"OpenRouter ({short_model})"


def render_onboarding():
    """Render standalone Onboarding / Settings view in calm Dark Neutral BI aesthetic."""
    saved = load_saved_config()
    is_already_connected = st.session_state.get("connected", False)
    is_en = get_current_language() == "en"

    st.markdown(
        """
        <style>
            /* Hide sidebar and header anchor icons cleanly when on standalone Onboarding/Settings view */
            [data-testid="stSidebar"],
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="stExpandSidebarButton"],
            [data-testid="stHeaderActionElements"] {
                display: none !important;
            }
            .vx-ob-header {
                display: flex;
                align-items: center;
                gap: 14px;
                margin-bottom: 2px;
            }
            .vx-ob-logo-wrap {
                display: flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
            }
            .vx-ob-title {
                font-size: 1.65rem;
                font-weight: 800;
                color: #F8FAFC;
                margin: 0 0 3px 0;
                padding: 0;
                letter-spacing: -0.025em;
                line-height: 1.22;
            }
            .vx-ob-sub {
                color: #94A3B8;
                font-size: 0.9rem;
                margin: 0;
                line-height: 1.45;
            }
            .vx-ob-card-title {
                font-size: 1.2rem;
                font-weight: 700;
                color: #F8FAFC;
                margin: 0 0 4px 0;
                letter-spacing: -0.015em;
                line-height: 1.3;
            }
            .vx-ob-spec-box {
                background: #141821;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 10px;
                padding: 14px 16px;
                margin: 12px 0 16px 0;
            }
            .vx-ob-spec-row {
                display: flex;
                flex-direction: column;
                gap: 2px;
            }
            .vx-ob-spec-row + .vx-ob-spec-row {
                margin-top: 10px;
                padding-top: 10px;
                border-top: 1px solid rgba(255, 255, 255, 0.06);
            }
            .vx-ob-spec-label {
                font-size: 0.73rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                color: #94A3B8;
            }
            .vx-ob-spec-val {
                font-size: 0.87rem;
                color: #F8FAFC;
                line-height: 1.45;
            }
            .st-key-vx_card_demo [data-testid="stVerticalBlockBorderWrapper"],
            .st-key-vx_card_biz [data-testid="stVerticalBlockBorderWrapper"] {
                background-color: #11141C !important;
                border: 1px solid rgba(255, 255, 255, 0.08) !important;
                border-radius: 12px !important;
                padding: 18px 20px !important;
                box-shadow: none !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # 1. Header & Top Navigation (zero decorative status pills or emojis)
    col_head1, col_head2 = st.columns([3.5, 1.1], vertical_alignment="center")
    with col_head1:
        if is_already_connected:
            hdr_title = "Settings & Configuration" if is_en else "Cài đặt & Cấu hình"
            hdr_sub = (
                "Manage business data sources, AI model configuration, and report channels."
                if is_en
                else "Quản lý nguồn dữ liệu doanh nghiệp, mô hình AI và tùy chọn báo cáo."
            )
        else:
            hdr_title = "VERAXUS"
            hdr_sub = (
                "Business data analytics assistant for spreadsheets and databases."
                if is_en
                else "Trợ lý phân tích dữ liệu kinh doanh cho bảng tính và cơ sở dữ liệu."
            )
        logo_svg = render_veraxus_logo_svg(size=32, prefix="obHdr")
        st.markdown(
            f'<div class="vx-ob-header">'
            f'<div class="vx-ob-logo-wrap">{logo_svg}</div>'
            f'<div><div class="vx-ob-title" role="heading" aria-level="1">{html.escape(hdr_title)}</div>'
            f'<p class="vx-ob-sub">{html.escape(hdr_sub)}</p></div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    with col_head2:
        if is_already_connected:
            back_lbl = "← Back to Chat" if is_en else "← Quay lại Chat"
            if st.button(back_lbl, type="secondary", use_container_width=True, key="btn_back_to_chat_top"):
                st.session_state["view_mode"] = "chat"
                st.rerun()
        else:
            render_language_switcher_button(key_suffix="onboarding_top")

    # Auto-connect failure alert (clean copy, no decorative emoji spam)
    auto_err = st.session_state.get("_auto_connect_error")
    if auto_err and not is_already_connected:
        if is_en:
            st.warning(
                f"**Could not connect using saved settings:** `{auto_err}`\n\n"
                "Please review your database credentials or select another data source below."
            )
        else:
            st.warning(
                f"**Không thể kết nối với cấu hình đã lưu:** `{auto_err}`\n\n"
                "Vui lòng kiểm tra lại thông tin kết nối hoặc chọn nguồn dữ liệu khác ở khung bên phải."
            )

    st.markdown(
        "<hr style='margin: 14px 0 22px 0; border: none; border-top: 1px solid rgba(255,255,255,0.08);' />",
        unsafe_allow_html=True,
    )

    # 2. Proportional Two-Column Layout ([1, 1.35] prevents cramped radio wrapping)
    col_demo, col_enterprise = st.columns([1, 1.35], gap="large")

    demo_prov, demo_key, demo_model, demo_base_url = _resolve_demo_ai_target(saved)
    demo_ai_summary = html.escape(_format_demo_engine_summary(demo_prov, demo_model, is_en))

    # =========================================================
    # COLUMN 1: QUICK SAMPLE WORKSPACE
    # =========================================================
    with col_demo:
        with st.container(border=True, key="vx_card_demo"):
            demo_card_hdr = "Quick Demo" if is_en else "Trải nghiệm nhanh"
            st.markdown(f'<div class="vx-ob-card-title">{demo_card_hdr}</div>', unsafe_allow_html=True)
            st.caption(
                "Explore Veraxus immediately with a built-in sample dataset — no file upload required."
                if is_en
                else "Dùng thử ngay với dữ liệu mẫu có sẵn — không cần tải file hay cấu hình."
            )

            ds_lbl = "Sample Dataset" if is_en else "Dữ liệu mẫu"
            ds_val = (
                "Awesome Chocolates — Local SQLite (sales, products, regions, customer support)"
                if is_en
                else "Awesome Chocolates — SQLite cục bộ (doanh thu, sản phẩm, khu vực, CSKH)"
            )
            ai_lbl = "Active AI Engine" if is_en else "Bộ xử lý AI"

            st.markdown(
                f'<div class="vx-ob-spec-box">'
                f'<div class="vx-ob-spec-row">'
                f'<span class="vx-ob-spec-label">{ds_lbl}</span>'
                f'<span class="vx-ob-spec-val">{ds_val}</span>'
                f"</div>"
                f'<div class="vx-ob-spec-row">'
                f'<span class="vx-ob-spec-label">{ai_lbl}</span>'
                f'<span class="vx-ob-spec-val">{demo_ai_summary}</span>'
                f"</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            btn_demo_connect = st.button(
                "Open Sample Workspace" if is_en else "Mở bản dùng thử",
                type="primary",
                use_container_width=True,
                key="btn_demo_1click",
                help=(
                    "Load the built-in Awesome Chocolates SQLite dataset and start querying."
                    if is_en
                    else "Mở bộ dữ liệu mẫu Awesome Chocolates trên SQLite cục bộ để bắt đầu truy vấn."
                ),
            )

            st.caption(
                "Runs locally on in-memory SQLite. Switch to your own files anytime in Settings."
                if is_en
                else "Chạy trực tiếp trên SQLite cục bộ. Bạn có thể chuyển sang dữ liệu doanh nghiệp bất cứ lúc nào."
            )
    return _sp_render_onboarding_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_render_onboarding_s2(*, btn_demo_connect=None, col_enterprise=None, demo_base_url=None, demo_key=None, demo_model=None, demo_prov=None, is_already_connected=None, is_en=None, saved=None, **_extra):
    with col_enterprise:
        biz_ctx = _sp_sp_render_onboarding_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}}) or {}
    merged = {**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}, **biz_ctx}
    merged.pop("biz_ctx", None)
    return _sp_render_onboarding_s3(**merged)


def _sp_sp_render_onboarding_s2_b1(*, is_already_connected=None, is_en=None, saved=None, **_extra):
    with st.container(border=True, key="vx_card_biz"):
        return _sp_sp_sp_render_onboarding_s2_b1_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

