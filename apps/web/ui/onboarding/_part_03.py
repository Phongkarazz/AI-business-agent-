from __future__ import annotations
from apps.web.ui.onboarding._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_render_onboarding_s2_b1_b1_s2(*, is_already_connected=None, is_custom_upload=None, is_en=None, saved=None, tab_ai=None, tab_opts=None, **_extra):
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
    return {**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}}

