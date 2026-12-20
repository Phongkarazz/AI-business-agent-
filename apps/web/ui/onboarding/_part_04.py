from __future__ import annotations
from apps.web.ui.onboarding._imports import *  # noqa: F401,F403

def _sp_render_onboarding_s3(*, auto_connect=None, btn_custom_connect=None, btn_demo_connect=None, clean_api_key=None, custom_base_url=None, custom_ws_dir_input=None, db_host=None, db_name=None, db_pass=None, db_port=None, db_user=None, demo_base_url=None, demo_key=None, demo_model=None, demo_prov=None, email_receivers=None, enable_auto_insights=None, enable_cache=None, enable_self_check=None, forecast_periods=None, is_already_connected=None, is_custom_upload=None, is_en=None, is_openrouter_key=None, provider=None, remember_config=None, run_local=None, saved=None, schema_context_input=None, selected_model=None, smtp_pass=None, smtp_port=None, smtp_server=None, smtp_user=None, telegram_bot_token=None, telegram_chat_id=None, uploaded_biz_files=None, use_demo_db=None, use_ssl=None, **_extra):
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

