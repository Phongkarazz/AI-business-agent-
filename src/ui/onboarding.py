"""
Full-screen Onboarding and Settings UI for Veraxus.
Designed around restrained Dark Neutral BI principles: zero decorative emojis,
clear visual hierarchy, and honest data/model configuration.
"""

from __future__ import annotations

import html
import pathlib
import streamlit as st
from src.config import (
    PROVIDER_CONFIGS,
    OPENROUTER_BASE_URL,
    OLLAMA_BASE_URL,
)
from src.config_store import load_saved_config, save_user_config, clear_saved_config
from src.database.business_upload import save_uploaded_business_files
from src.database.connection import try_connect
from src.i18n import get_current_language, render_language_switcher_button
from src.ui.branding import render_info_callout, render_veraxus_logo_svg
from src.ui.connection_dialog import show_connecting_dialog

_ONBOARDING_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def _resolve_workspace_dir_candidate(raw_candidate: str) -> pathlib.Path | None:
    """Resolve user-entered absolute, relative, or named workspace folder (e.g. 'cafe_pho_viet/')."""
    raw = (raw_candidate or "").strip().strip('"').strip("'")
    if not raw:
        return None
    p = pathlib.Path(raw).expanduser()
    candidates = [
        p,
        _ONBOARDING_PROJECT_ROOT / raw.rstrip("/\\"),
        _ONBOARDING_PROJECT_ROOT / "data" / "demo_businesses" / raw.rstrip("/\\"),
        _ONBOARDING_PROJECT_ROOT / "data" / "uploaded_workspaces" / raw.rstrip("/\\"),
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

    # =========================================================
    # COLUMN 2: BUSINESS DATA & AI CONFIGURATION
    # =========================================================
    with col_enterprise:
        with st.container(border=True, key="vx_card_biz"):
            biz_card_hdr = "Business Data & AI Setup" if is_en else "Kết nối dữ liệu doanh nghiệp"
            st.markdown(f'<div class="vx-ob-card-title">{biz_card_hdr}</div>', unsafe_allow_html=True)
            st.caption(
                "Upload Excel, CSV, or SQLite files, connect to MySQL, and customize your AI model."
                if is_en
                else "Tải lên Excel, CSV, SQLite hoặc kết nối MySQL và tùy chỉnh mô hình AI."
            )

            # Safe defaults for optional settings
            telegram_bot_token = saved.get("telegram_bot_token", "")
            telegram_chat_id = saved.get("telegram_chat_id", "")
            smtp_server = saved.get("smtp_server", "smtp.gmail.com")
            smtp_port = saved.get("smtp_port", "587")
            smtp_user = saved.get("smtp_user", "")
            smtp_pass = saved.get("smtp_pass", "")
            email_receivers = saved.get("email_receivers", "")
            remember_config = saved.get("remember_config", True)
            auto_connect = saved.get("auto_connect", True)
            enable_auto_insights = saved.get("enable_auto_insights", True)
            enable_self_check = saved.get("enable_self_check", True)
            enable_cache = saved.get("enable_cache", True)
            forecast_periods = saved.get("forecast_periods", 3)
            schema_context_input = ""

            tab_labels = (
                ["Data Source", "AI Model", "Options & Sharing"]
                if is_en
                else ["Nguồn dữ liệu", "Cấu hình AI", "Tùy chọn & Chia sẻ"]
            )
            tab_mysql, tab_ai, tab_opts = st.tabs(tab_labels)

            with tab_mysql:
                saved_mode_idx = saved.get("data_mode_index", 0)
                saved_db_name = (saved.get("db_name", "") or "").lower()

                opt_demo_choc = (
                    "Sample Dataset — Awesome Chocolates (SQLite)"
                    if is_en
                    else "Dữ liệu mẫu — Awesome Chocolates (SQLite)"
                )
                opt_demo_yen = (
                    "Sample Dataset — Khanh Hoa Bird's Nest (SQLite)"
                    if is_en
                    else "Dữ liệu mẫu — Yến Sào Khánh Hòa (SQLite)"
                )
                opt_custom_upload = (
                    "Upload Business Files (Excel, CSV, SQLite)"
                    if is_en
                    else "Tải lên file doanh nghiệp (Excel, CSV, SQLite)"
                )
                opt_mysql_local = (
                    "Local MySQL (Localhost)"
                    if is_en
                    else "MySQL cục bộ (Localhost)"
                )
                opt_mysql_remote = (
                    "Remote / Cloud MySQL"
                    if is_en
                    else "MySQL từ xa (Server / Cloud)"
                )
                options = [
                    opt_demo_choc,
                    opt_demo_yen,
                    opt_custom_upload,
                    opt_mysql_local,
                    opt_mysql_remote,
                ]

                if saved_mode_idx == 2:
                    default_idx = 2
                elif saved_mode_idx == 0:
                    default_idx = 1 if "yen" in saved_db_name else 0
                elif saved.get("run_local", True):
                    default_idx = 3
                else:
                    default_idx = 4

                db_source = st.radio(
                    "Select Data Source" if is_en else "Chọn nguồn dữ liệu",
                    options,
                    index=default_idx,
                    key="onboarding_db_source",
                )
                use_demo_db = db_source in (opt_demo_choc, opt_demo_yen)
                is_yen_demo = db_source == opt_demo_yen
                is_custom_upload = db_source == opt_custom_upload
                run_local = db_source == opt_mysql_local
                uploaded_biz_files = None
                custom_ws_dir_input = ""

                if is_yen_demo:
                    db_host = ""
                    db_user = ""
                    db_pass = ""
                    db_name = "yen_sao_db"
                    db_port = "3306"
                    use_ssl = False
                    st.markdown(
                        render_info_callout(
                            "Khanh Hoa Bird's Nest Sample (Local SQLite)"
                            if is_en
                            else "CSDL mẫu Yến Sào Khánh Hòa (SQLite cục bộ)",
                            (
                                "Includes 4 tables: <code>san_pham</code>, <code>khach_hang</code>, "
                                "<code>don_hang</code>, and <code>chi_tiet_don_hang</code> for sales and receivables analysis."
                                if is_en
                                else "Gồm 4 bảng <code>san_pham</code>, <code>khach_hang</code>, "
                                "<code>don_hang</code>, <code>chi_tiet_don_hang</code> để phân tích doanh số, đơn hàng và công nợ."
                            ),
                        ),
                        unsafe_allow_html=True,
                    )
                elif use_demo_db:
                    db_host = ""
                    db_user = ""
                    db_pass = ""
                    db_name = "demo_sqlite"
                    db_port = "3306"
                    use_ssl = False
                    st.markdown(
                        render_info_callout(
                            "Awesome Chocolates Sample (In-Memory SQLite)"
                            if is_en
                            else "CSDL mẫu Awesome Chocolates (SQLite cục bộ)",
                            (
                                "Built-in multi-table dataset (<code>sales</code>, <code>products</code>, "
                                "<code>people</code>, <code>geo</code>, <code>crm_tickets</code>) — ready without MySQL setup."
                                if is_en
                                else "Tích hợp sẵn các bảng <code>sales</code>, <code>products</code>, "
                                "<code>people</code>, <code>geo</code>, <code>crm_tickets</code> — không cần cài đặt MySQL."
                            ),
                        ),
                        unsafe_allow_html=True,
                    )
                elif is_custom_upload:
                    db_host = ""
                    db_user = ""
                    db_pass = ""
                    db_port = "3306"
                    use_ssl = False
                    st.markdown(
                        render_info_callout(
                            "Import Business Spreadsheets or SQLite"
                            if is_en
                            else "Tải lên dữ liệu doanh nghiệp",
                            (
                                "Drop one or more <code>.xlsx</code>, <code>.csv</code>, <code>.sqlite</code>/<code>.db</code> "
                                "files (plus an optional <code>README.md</code> describing business rules), or point to a local folder."
                                if is_en
                                else "Chọn một hoặc nhiều file <code>.xlsx</code>, <code>.csv</code>, <code>.sqlite</code>/<code>.db</code> "
                                "(kèm <code>README.md</code> mô tả quy tắc nghiệp vụ nếu có), hoặc nhập đường dẫn thư mục cục bộ."
                            ),
                        ),
                        unsafe_allow_html=True,
                    )
                    uploaded_biz_files = st.file_uploader(
                        (
                            "Select data files (.xlsx, .csv, .sqlite, .db, .md)"
                            if is_en
                            else "Chọn bộ file dữ liệu (.xlsx, .csv, .sqlite, .db, .md)"
                        ),
                        type=["csv", "xlsx", "sqlite", "db", "md"],
                        accept_multiple_files=True,
                        key="onboarding_custom_files",
                    )
                    c_ws1, c_ws2 = st.columns([1, 1.8])
                    with c_ws1:
                        custom_ws_name_input = st.text_input(
                            "Workspace Name" if is_en else "Tên Workspace",
                            value=(saved.get("db_name") or "my_business") if saved_mode_idx == 2 else "my_business",
                            placeholder="e.g. my_shop" if is_en else "VD: cua_hang_ban_le",
                            key="onboarding_custom_ws_name",
                        )
                    with c_ws2:
                        custom_ws_dir_input = st.text_input(
                            "Or local data folder path (optional)"
                            if is_en
                            else "Hoặc đường dẫn thư mục cục bộ (tùy chọn)",
                            value=saved.get("custom_workspace_dir", "") if saved_mode_idx == 2 else "",
                            placeholder="e.g. /path/to/data_folder" if is_en else "VD: /duong/dan/thu_muc_du_lieu",
                            key="onboarding_custom_dir",
                        )
                    db_name = (custom_ws_name_input or "my_business").strip()
                    if uploaded_biz_files:
                        f_preview = ", ".join(f"`{getattr(f, 'name', '')}`" for f in uploaded_biz_files[:5])
                        if is_en:
                            st.info(
                                f"Selected **{len(uploaded_biz_files)}** file(s) ({f_preview}). "
                                "Click **Import Data & Connect** below to load them into Veraxus."
                            )
                        else:
                            st.info(
                                f"Đã chọn **{len(uploaded_biz_files)}** file ({f_preview}). "
                                "Nhấn **Nạp dữ liệu & Kết nối** bên dưới để tiếp tục."
                            )
                elif run_local:
                    db_host = "localhost"
                    use_ssl = False

                    st.markdown(
                        render_info_callout(
                            "Localhost MySQL Connection" if is_en else "Kết nối MySQL cục bộ",
                            (
                                "Connects directly to <code>127.0.0.1:3306</code> on this machine."
                                if is_en
                                else "Kết nối trực tiếp tới máy chủ <code>127.0.0.1:3306</code> trên máy tính hiện tại."
                            ),
                            accent="#10B981",
                        ),
                        unsafe_allow_html=True,
                    )

                    c_u1, c_u2 = st.columns([1, 1.8])
                    with c_u1:
                        db_user = st.text_input(
                            "User",
                            value=saved.get("db_user", "root") or "root",
                            key="onboarding_db_user_local",
                        )
                    with c_u2:
                        db_pass = st.text_input(
                            "Password",
                            value=saved.get("db_pass", ""),
                            type="password",
                            key="onboarding_db_pass_local",
                        )

                    db_name = st.text_input(
                        "Database Name",
                        value=saved.get("db_name", "employees") or "employees",
                        placeholder="e.g. retail_db" if is_en else "VD: ban_hang_db",
                        key="onboarding_db_name_local",
                    )

                    with st.expander("Port Settings" if is_en else "Cấu hình cổng (Port)", expanded=False):
                        db_port_raw = st.text_input(
                            "Port",
                            value=saved.get("db_port", "3306") or "3306",
                            key="onboarding_db_port_local",
                        )
                    db_port_digits = "".join(ch for ch in str(db_port_raw) if ch.isdigit())
                    db_port = db_port_digits or "3306"
                else:
                    default_cloud_host = saved.get("db_host", "")
                    if default_cloud_host in ("localhost", "127.0.0.1"):
                        default_cloud_host = ""
                    db_host = st.text_input(
                        "MySQL Host" if is_en else "Địa chỉ máy chủ MySQL (Host)",
                        value=default_cloud_host,
                        placeholder="e.g. mysql-xxx.aivencloud.com" if is_en else "VD: mysql-xxx.aivencloud.com",
                        key="onboarding_db_host",
                    )

                    c_p1, c_p2 = st.columns([1, 1.8])
                    with c_p1:
                        db_port_raw = st.text_input(
                            "Port",
                            value=saved.get("db_port", "3306") or "3306",
                            key="onboarding_db_port_remote",
                        )
                    with c_p2:
                        db_user = st.text_input(
                            "User",
                            value=saved.get("db_user", "root") or "root",
                            key="onboarding_db_user_remote",
                        )

                    db_pass = st.text_input(
                        "Password",
                        value=saved.get("db_pass", ""),
                        type="password",
                        key="onboarding_db_pass_remote",
                    )
                    db_name = st.text_input(
                        "Database Name",
                        value=saved.get("db_name", ""),
                        placeholder="e.g. company_db" if is_en else "VD: my_company_db",
                        key="onboarding_db_name_remote",
                    )
                    use_ssl = st.checkbox(
                        (
                            "Require SSL (recommended for cloud MySQL: Aiven, Railway, RDS)"
                            if is_en
                            else "Sử dụng kết nối SSL (khuyên dùng cho MySQL Cloud: Aiven, Railway, RDS)"
                        ),
                        value=saved.get("use_ssl", True),
                        key="onboarding_use_ssl",
                    )
                    db_port_digits = "".join(ch for ch in str(db_port_raw) if ch.isdigit())
                    db_port = db_port_digits or "3306"

                if not use_demo_db and not is_custom_upload:
                    db_host = (db_host or "localhost" if run_local else db_host or "").strip()
                    db_user = db_user.strip()
                    db_name = db_name.strip()

                    if st.button(
                        "Test MySQL Connection" if is_en else "Kiểm tra kết nối MySQL",
                        use_container_width=True,
                        type="secondary",
                        key="btn_ping_mysql",
                    ):
                        if not db_user or not db_name or (not run_local and not db_host):
                            st.warning(
                                "Please fill in User, Database Name, and Host before testing."
                                if is_en
                                else "Vui lòng nhập đầy đủ User, Database Name và Host trước khi kiểm tra."
                            )
                        else:
                            try:
                                spinner_msg = (
                                    f"Testing MySQL connection ({db_host}:{db_port})..."
                                    if is_en
                                    else f"Đang kiểm tra kết nối tới MySQL ({db_host}:{db_port})..."
                                )
                                with st.spinner(spinner_msg):
                                    test_eng = try_connect(
                                        db_host, db_port, db_user, db_pass, db_name, use_ssl, run_local=run_local
                                    )
                                    test_eng.dispose()
                                st.success(
                                    f"Connected to `{db_name}` ({db_host}:{db_port})."
                                    if is_en
                                    else f"Kết nối thành công tới `{db_name}` ({db_host}:{db_port})."
                                )
                            except Exception as p_err:
                                st.error(
                                    f"Connection failed: {p_err}"
                                    if is_en
                                    else f"Kết nối thất bại: {p_err}"
                                )

            with tab_ai:
                provider_list = list(PROVIDER_CONFIGS.keys())
                saved_provider = saved.get("provider", "Gemini (Google)")
                provider_idx = provider_list.index(saved_provider) if saved_provider in provider_list else 0

                provider = st.selectbox(
                    "AI Provider" if is_en else "Nhà cung cấp mô hình AI",
                    provider_list,
                    index=provider_idx,
                    key="onboarding_provider",
                )
                provider_cfg = PROVIDER_CONFIGS[provider]

                if provider == "OpenRouter":
                    default_key = saved.get("api_key_openrouter", "")
                elif provider == "Gemini (Google)":
                    default_key = saved.get("api_key_gemini", "")
                elif provider == "Ollama (Local AI Offline)":
                    default_key = saved.get("api_key_ollama", "ollama")
                else:
                    default_key = saved.get("api_key_qwen", "")

                if provider == "Ollama (Local AI Offline)":
                    api_key = default_key or "ollama"
                    st.caption(
                        "Ollama runs locally on this machine (100% offline, no API key required)."
                        if is_en
                        else "Ollama chạy trực tiếp trên máy tính (offline hoàn toàn, không cần API Key)."
                    )
                else:
                    api_key = st.text_input(
                        f"API Key ({provider})",
                        value=default_key,
                        type="password",
                        help=provider_cfg["key_help"],
                        placeholder=provider_cfg["key_placeholder"],
                        key=f"onboarding_api_key_{provider}",
                    )

                clean_api_key = api_key.strip()
                is_openrouter_key = clean_api_key.startswith("sk-or-v1-")

                model_options = list(provider_cfg["models"])
                if provider == "Ollama (Local AI Offline)":
                    try:
                        import json
                        import urllib.request

                        req = urllib.request.Request(
                            "http://localhost:11434/api/tags", headers={"User-Agent": "Veraxus"}
                        )
                        with urllib.request.urlopen(req, timeout=0.6) as response:
                            data = json.loads(response.read().decode())
                            installed = [m["name"] for m in data.get("models", []) if "name" in m]
                            for inst in reversed(installed):
                                if inst in model_options:
                                    model_options.remove(inst)
                                model_options.insert(0, inst)
                    except Exception:
                        pass

                saved_model = saved.get("model_name", "")
                model_idx = model_options.index(saved_model) if saved_model in model_options else 0
                selected_model = st.selectbox(
                    "Model" if is_en else "Chọn mô hình AI",
                    model_options,
                    index=model_idx,
                    key=f"onboarding_model_{provider}",
                )

                custom_base_url = ""
                if provider == "OpenRouter" or is_openrouter_key:
                    custom_base_url = (
                        st.text_input(
                            "Base URL",
                            value=saved.get("openrouter_base_url", OPENROUTER_BASE_URL),
                            help="Default: https://openrouter.ai/api/v1"
                            if is_en
                            else "Mặc định: https://openrouter.ai/api/v1",
                            key="onboarding_openrouter_base_url",
                        ).strip()
                        or OPENROUTER_BASE_URL
                    )
                elif provider == "Ollama (Local AI Offline)":
                    custom_base_url = (
                        st.text_input(
                            "Ollama Base URL" if is_en else "Base URL Ollama",
                            value=saved.get("ollama_base_url", OLLAMA_BASE_URL),
                            help="Default: http://localhost:11434/v1"
                            if is_en
                            else "Mặc định: http://localhost:11434/v1",
                            key="onboarding_ollama_base_url",
                        ).strip()
                        or OLLAMA_BASE_URL
                    )

            with tab_opts:
                c_opt1, c_opt2 = st.columns(2)
                with c_opt1:
                    remember_config = st.checkbox(
                        "Save configuration on this device"
                        if is_en
                        else "Tự động lưu cấu hình trên máy này",
                        value=saved.get("remember_config", True),
                        key="onboarding_remember_config",
                    )
                    auto_connect = st.checkbox(
                        "Reconnect automatically on startup"
                        if is_en
                        else "Tự động kết nối ở lần mở sau",
                        value=saved.get("auto_connect", True),
                        key="onboarding_auto_connect",
                    )
                    enable_auto_insights = st.checkbox(
                        "Generate insights & anomaly alerts"
                        if is_en
                        else "Tự động tạo nhận xét và phát hiện bất thường",
                        value=saved.get("enable_auto_insights", True),
                        key="onboarding_enable_auto_insights",
                    )
                with c_opt2:
                    enable_self_check = st.checkbox(
                        "Enable automatic SQL verification"
                        if is_en
                        else "Bật kiểm định câu lệnh SQL tự động",
                        value=saved.get("enable_self_check", True),
                        key="onboarding_enable_self_check",
                    )
                    enable_cache = st.checkbox(
                        "Reuse cached results for identical questions"
                        if is_en
                        else "Dùng lại kết quả cho câu hỏi trùng lặp (cache)",
                        value=saved.get("enable_cache", True),
                        key="onboarding_enable_cache",
                    )
                    forecast_periods = st.slider(
                        "Forecast horizon (periods)" if is_en else "Số kỳ dự báo xu hướng",
                        1,
                        12,
                        saved.get("forecast_periods", 3),
                        key="onboarding_forecast_periods",
                    )

                raw_saved_notes = saved.get("custom_business_notes", "")
                if raw_saved_notes.startswith("Cơ sở dữ liệu bao gồm"):
                    raw_saved_notes = ""
                schema_context_input = st.text_area(
                    "Additional Business Rules (optional)"
                    if is_en
                    else "Ghi chú quy tắc nghiệp vụ bổ sung (tùy chọn)",
                    value=raw_saved_notes,
                    placeholder=(
                        "e.g. Count only completed orders; exclude shipping fees from net revenue..."
                        if is_en
                        else "VD: Chỉ tính đơn Hoàn thành, không gộp phí vận chuyển vào doanh thu thuần..."
                    ),
                    height=68,
                    key="onboarding_schema_context_input",
                )

                with st.expander(
                    "Report Sharing Channels (Telegram / Email)"
                    if is_en
                    else "Kênh chia sẻ báo cáo (Telegram / Email)",
                    expanded=False,
                ):
                    telegram_bot_token = st.text_input(
                        "Telegram Bot Token",
                        value=saved.get("telegram_bot_token", ""),
                        type="password",
                        key="onboarding_telegram_bot_token",
                    )
                    telegram_chat_id = st.text_input(
                        "Telegram Chat ID",
                        value=saved.get("telegram_chat_id", ""),
                        key="onboarding_telegram_chat_id",
                    )
                    smtp_server = st.text_input(
                        "SMTP Server",
                        value=saved.get("smtp_server", "smtp.gmail.com"),
                        key="onboarding_smtp_server",
                    )
                    smtp_port = st.text_input(
                        "SMTP Port",
                        value=saved.get("smtp_port", "587"),
                        key="onboarding_smtp_port",
                    )
                    smtp_user = st.text_input(
                        "Sender Email" if is_en else "Email người gửi",
                        value=saved.get("smtp_user", ""),
                        key="onboarding_smtp_user",
                    )
                    smtp_pass = st.text_input(
                        "SMTP App Password (optional)" if is_en else "Mật khẩu ứng dụng SMTP (tùy chọn)",
                        value=saved.get("smtp_pass", ""),
                        type="password",
                        key="onboarding_smtp_pass",
                    )
                    email_receivers = st.text_input(
                        "Recipient Email(s)" if is_en else "Email người nhận",
                        value=saved.get("email_receivers", ""),
                        key="onboarding_email_receivers",
                    )
                    st.caption(
                        "SMTP password is optional — you can also open Gmail directly from any report to send without storing credentials."
                        if is_en
                        else "Không bắt buộc nhập mật khẩu ứng dụng SMTP — khi xem kết quả, bạn vẫn có thể mở nhanh Gmail để gửi báo cáo trực tiếp."
                    )

            st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
            if is_custom_upload:
                primary_cta_label = "Import Data & Connect" if is_en else "Nạp dữ liệu & Kết nối"
            elif is_already_connected:
                primary_cta_label = "Save & Apply Settings" if is_en else "Lưu & Áp dụng cấu hình"
            else:
                primary_cta_label = "Connect & Start" if is_en else "Kết nối & Bắt đầu"

            btn_custom_connect = st.button(
                primary_cta_label,
                type="primary",
                use_container_width=True,
                key="btn_onboarding_connect",
            )

    # 3. Secondary Footer Actions
    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    c_sub1, c_sub2, c_sub3 = st.columns([2.1, 1.2, 1.2])
    with c_sub2:
        if is_already_connected:
            _tpl_btn_lbl = "Saved Query Templates" if is_en else "Mẫu truy vấn đã lưu"
            if st.button(_tpl_btn_lbl, use_container_width=True, type="secondary", key="btn_onboarding_open_templates"):
                st.session_state["view_mode"] = "evolution"
                st.rerun()
    with c_sub3:
        clear_lbl = "Reset Saved Settings" if is_en else "Xóa cấu hình đã lưu"
        if st.button(clear_lbl, use_container_width=True, type="secondary", key="btn_onboarding_clear_config"):
            clear_saved_config()
            st.session_state["_auto_connect_attempted"] = True
            st.session_state["connected"] = False
            st.success(
                "Cleared all saved configuration."
                if is_en
                else "Đã xóa toàn bộ cấu hình đã lưu."
            )
            st.rerun()

    # 4. Connection Action Handlers
    # A. Quick Sample Workspace
    if btn_demo_connect:
        def on_demo_success(model_used):
            config_to_save = saved.copy()
            config_to_save.update({
                "data_mode_index": 0,
                "custom_workspace_dir": "",
                "run_local": False,
                "provider": demo_prov,
                "model_name": model_used,
                "remember_config": True,
                "auto_connect": True,
            })
            save_user_config(config_to_save)

        show_connecting_dialog(
            use_demo=True,
            db_host="",
            db_port="3306",
            db_user="",
            db_pass="",
            db_name="",
            use_ssl=False,
            run_local=False,
            effective_provider=demo_prov,
            clean_api_key=demo_key,
            custom_base_url=demo_base_url,
            selected_model=demo_model,
            schema_context_input="",
            on_success_callback=on_demo_success,
        )

    # B. Custom / Business Connection
    if btn_custom_connect:
        effective_provider = "OpenRouter" if is_openrouter_key else provider
        if effective_provider == "Ollama (Local AI Offline)" and not clean_api_key:
            clean_api_key = "ollama"

        is_mysql_mode = (not use_demo_db) and (not is_custom_upload)
        resolved_ws_dir = ""
        upload_error = ""
        if is_custom_upload:
            dir_candidate = (custom_ws_dir_input or "").strip()
            resolved_dir_path = _resolve_workspace_dir_candidate(dir_candidate) if dir_candidate else None
            if uploaded_biz_files:
                try:
                    resolved_ws_dir = str(
                        save_uploaded_business_files(
                            uploaded_biz_files,
                            workspace_name=db_name or "uploaded_business",
                        )
                    )
                except Exception as up_err:
                    upload_error = str(up_err)
            elif resolved_dir_path is not None:
                resolved_ws_dir = str(resolved_dir_path)
            else:
                upload_error = (
                    "Please upload at least one data file (.xlsx, .csv, .sqlite, .db) or enter a valid local folder path."
                    if is_en
                    else "Vui lòng chọn ít nhất 1 file (.xlsx, .csv, .sqlite, .db) hoặc nhập đường dẫn thư mục dữ liệu hợp lệ."
                )

        if not clean_api_key and effective_provider != "Ollama (Local AI Offline)":
            st.error(
                f"Please enter an API Key for {effective_provider}."
                if is_en
                else f"Vui lòng nhập API Key cho {effective_provider}."
            )
        elif upload_error:
            st.error(upload_error)
        elif is_mysql_mode and run_local and not db_name:
            st.error(
                "Please enter a Database Name."
                if is_en
                else "Vui lòng nhập tên cơ sở dữ liệu (Database Name)."
            )
        elif is_mysql_mode and run_local and not db_user:
            st.error(
                "Please enter a MySQL User (default: root)."
                if is_en
                else "Vui lòng nhập User MySQL (mặc định: root)."
            )
        elif is_mysql_mode and not run_local and not db_host:
            st.error(
                "Please enter the remote MySQL Host (or choose a built-in sample dataset)."
                if is_en
                else "Vui lòng nhập địa chỉ Host MySQL từ xa (hoặc chọn dữ liệu mẫu có sẵn)."
            )
        elif is_mysql_mode and not run_local and not (db_user and db_name):
            st.error(
                "Please enter both User and Database Name."
                if is_en
                else "Vui lòng điền đầy đủ User và Database Name."
            )
        else:
            st.session_state["enable_auto_insights"] = enable_auto_insights
            st.session_state["enable_self_check"] = enable_self_check
            st.session_state["enable_cache"] = enable_cache
            st.session_state["forecast_periods"] = forecast_periods
            st.session_state["telegram_bot_token"] = telegram_bot_token
            st.session_state["telegram_chat_id"] = telegram_chat_id
            st.session_state["smtp_server"] = smtp_server
            st.session_state["smtp_port"] = smtp_port
            st.session_state["smtp_user"] = smtp_user
            st.session_state["smtp_pass"] = smtp_pass
            st.session_state["email_receivers"] = email_receivers

            def on_custom_success(model_used):
                if remember_config:
                    config_to_save = saved.copy()
                    config_to_save.update({
                        "data_mode_index": 2 if is_custom_upload else (0 if use_demo_db else 1),
                        "custom_workspace_dir": resolved_ws_dir if is_custom_upload else "",
                        "run_local": run_local if is_mysql_mode else False,
                        "db_host": db_host if is_mysql_mode else "",
                        "db_port": db_port if is_mysql_mode else "3306",
                        "db_user": db_user if is_mysql_mode else "",
                        "db_pass": db_pass if is_mysql_mode else "",
                        "db_name": db_name,
                        "use_ssl": use_ssl if is_mysql_mode else False,
                        "provider": effective_provider,
                        "model_name": model_used,
                        "enable_auto_insights": enable_auto_insights,
                        "enable_self_check": enable_self_check,
                        "enable_cache": enable_cache,
                        "forecast_periods": forecast_periods,
                        "remember_config": True,
                        "auto_connect": auto_connect,
                        "custom_business_notes": schema_context_input,
                        "telegram_bot_token": telegram_bot_token,
                        "telegram_chat_id": telegram_chat_id,
                        "smtp_server": smtp_server,
                        "smtp_port": smtp_port,
                        "smtp_user": smtp_user,
                        "smtp_pass": smtp_pass,
                        "email_receivers": email_receivers,
                    })
                    if effective_provider == "OpenRouter":
                        config_to_save["api_key_openrouter"] = clean_api_key
                        config_to_save["openrouter_base_url"] = custom_base_url
                    elif effective_provider == "Gemini (Google)":
                        config_to_save["api_key_gemini"] = clean_api_key
                    elif effective_provider == "Ollama (Local AI Offline)":
                        config_to_save["api_key_ollama"] = clean_api_key
                        config_to_save["ollama_base_url"] = custom_base_url
                    elif effective_provider == "Qwen (Alibaba Cloud)":
                        config_to_save["api_key_qwen"] = clean_api_key
                        config_to_save["qwen_base_url"] = custom_base_url

                    save_user_config(config_to_save)

            show_connecting_dialog(
                use_demo=use_demo_db,
                db_host=db_host if is_mysql_mode else "",
                db_port=db_port if is_mysql_mode else "3306",
                db_user=db_user if is_mysql_mode else "",
                db_pass=db_pass if is_mysql_mode else "",
                db_name=db_name,
                use_ssl=use_ssl if is_mysql_mode else False,
                run_local=run_local if is_mysql_mode else False,
                effective_provider=effective_provider,
                clean_api_key=clean_api_key,
                custom_base_url=custom_base_url,
                selected_model=selected_model,
                schema_context_input=schema_context_input,
                on_success_callback=on_custom_success,
                custom_workspace_dir=resolved_ws_dir,
            )
