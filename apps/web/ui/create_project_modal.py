"""Antigravity-style Create Project popup modal (@st.dialog)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import streamlit as st

from server.database.business_upload import save_uploaded_business_files
from server.shared.i18n import get_current_language


def _resolve_current_ai_config() -> tuple[str, str, str, str]:
    """Read active (provider, api_key, base_url, model_name) from session state."""
    provider = str(st.session_state.get("provider") or "Ollama (Local AI Offline)")
    model_name = str(st.session_state.get("model_name") or "qwen2.5-coder:3b")
    api_key = ""
    base_url = ""
    prov_low = provider.lower()
    if "ollama" in prov_low:
        api_key = str(st.session_state.get("api_key_ollama") or "ollama")
        base_url = str(st.session_state.get("ollama_base_url") or "http://localhost:11434/v1")
    elif "gemini" in prov_low:
        api_key = str(st.session_state.get("api_key_gemini") or "")
    elif "openrouter" in prov_low:
        api_key = str(st.session_state.get("api_key_openrouter") or "")
        base_url = str(st.session_state.get("openrouter_base_url") or "https://openrouter.ai/api/v1")
    elif "qwen" in prov_low:
        api_key = str(st.session_state.get("api_key_qwen") or "")
        base_url = str(
            st.session_state.get("qwen_base_url") or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
        )
    return provider, api_key, base_url, model_name


@st.dialog("Create Project", width="small")
def _create_project_dialog(connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """Compact centered Antigravity modal for creating a DB Project or launching a demo/remote DB."""
    is_en = get_current_language() == "en"
    st.session_state.setdefault("_cp_modal_tab", "local")
    active_tab = str(st.session_state.get("_cp_modal_tab") or "local")

    # Compact segmented mode toggle matching Antigravity's Create Project modal
    with st.container(key="vx_cp_seg"):
        c_local, c_remote = st.columns(2, gap="small")
        with c_local:
            if st.button(
                "This Computer" if is_en else "Máy tính này",
                key="cp_tab_local",
                type="primary" if active_tab == "local" else "secondary",
                use_container_width=True,
            ):
                st.session_state["_cp_modal_tab"] = "local"
                st.rerun()
        with c_remote:
            if st.button(
                "Remote / Demo" if is_en else "Remote / Dữ liệu mẫu",
                key="cp_tab_remote",
                type="primary" if active_tab == "remote" else "secondary",
                use_container_width=True,
            ):
                st.session_state["_cp_modal_tab"] = "remote"
                st.rerun()

    provider, api_key, base_url, model_name = _resolve_current_ai_config()

    if active_tab == "local":
        proj_name = st.text_input(
            "Project Name" if is_en else "Tên Project",
            key="cp_modal_proj_name",
            placeholder="my_business_db",
        )
        uploaded_files = st.file_uploader(
            "Upload Data Files (.xlsx, .csv, .sqlite, .db, README.md)"
            if is_en
            else "Tải file dữ liệu (.xlsx, .csv, .sqlite, .db, README.md)",
            type=["csv", "xlsx", "xls", "sqlite", "db", "md"],
            accept_multiple_files=True,
            key="cp_modal_files",
        )
        folder_path = st.text_input(
            "Or Local Folder Path (optional)" if is_en else "Hoặc đường dẫn thư mục máy tính (tùy chọn)",
            key="cp_modal_folder",
            placeholder="/path/to/data_folder",
        )

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        c_skip, c_create = st.columns([1, 1], gap="small")
        with c_skip:
            if st.button(
                "Skip" if is_en else "Đóng",
                key="cp_modal_skip",
                type="secondary",
                use_container_width=True,
            ):
                st.rerun()
        with c_create:
            if st.button(
                "Create Project" if is_en else "Tạo Project",
                key="cp_modal_create",
                type="primary",
                use_container_width=True,
            ):
                resolved_dir = ""
                if uploaded_files:
                    try:
                        resolved_dir = str(
                            save_uploaded_business_files(
                                uploaded_files,
                                workspace_name=(proj_name or "").strip() or "uploaded_business",
                            )
                        )
                    except Exception as exc:
                        st.error(str(exc))
                        return
                elif (folder_path or "").strip():
                    cand = Path(folder_path.strip()).expanduser().resolve()
                    if cand.exists() and cand.is_dir():
                        resolved_dir = str(cand)
                    else:
                        st.error(
                            "Local folder path does not exist."
                            if is_en
                            else "Đường dẫn thư mục không tồn tại."
                        )
                        return
                else:
                    st.error(
                        "Please upload at least one data file or enter a valid folder path."
                        if is_en
                        else "Vui lòng tải ít nhất 1 file dữ liệu hoặc nhập đường dẫn thư mục hợp lệ."
                    )
                    return

                db_label = (proj_name or "").strip() or Path(resolved_dir).name
                ok, detail = connect_fn(
                    use_demo=False,
                    db_host="",
                    db_port="3306",
                    db_user="",
                    db_pass="",
                    db_name=db_label,
                    use_ssl=False,
                    run_local=False,
                    effective_provider=provider,
                    clean_api_key=api_key,
                    custom_base_url=base_url,
                    selected_model=model_name,
                    schema_context_input="",
                    custom_workspace_dir=resolved_dir,
                )
                if ok:
                    st.session_state["view_mode"] = "chat"
                    st.rerun()
                else:
                    st.error(str(detail)[:220])
        return

    # Remote / Demo tab
    st.caption("Quick Demo Databases" if is_en else "Cơ sở dữ liệu mẫu nhanh")
    cd1, cd2 = st.columns(2, gap="small")
    with cd1:
        if st.button(
            "Awesome Chocolates",
            key="cp_demo_choc",
            type="secondary",
            use_container_width=True,
        ):
            ok, detail = connect_fn(
                use_demo=True,
                db_host="",
                db_port="3306",
                db_user="",
                db_pass="",
                db_name="demo_chocolate",
                use_ssl=False,
                run_local=False,
                effective_provider=provider,
                clean_api_key=api_key,
                custom_base_url=base_url,
                selected_model=model_name,
                schema_context_input="",
            )
            if ok:
                st.session_state["view_mode"] = "chat"
                st.rerun()
            else:
                st.error(str(detail)[:220])
    with cd2:
        if st.button(
            "Yến Sào Khánh Hòa",
            key="cp_demo_yensao",
            type="secondary",
            use_container_width=True,
        ):
            ok, detail = connect_fn(
                use_demo=True,
                db_host="",
                db_port="3306",
                db_user="",
                db_pass="",
                db_name="demo_yen_sao",
                use_ssl=False,
                run_local=False,
                effective_provider=provider,
                clean_api_key=api_key,
                custom_base_url=base_url,
                selected_model=model_name,
                schema_context_input="",
            )
            if ok:
                st.session_state["view_mode"] = "chat"
                st.rerun()
            else:
                st.error(str(detail)[:220])

    st.markdown(
        "<hr style='margin: 12px 0 10px 0; border: none; border-top: 1px solid rgba(255,255,255,0.08);' />",
        unsafe_allow_html=True,
    )
    st.caption("Remote MySQL Connection" if is_en else "Kết nối MySQL từ xa")
    r1c1, r1c2 = st.columns([0.72, 0.28], gap="small")
    with r1c1:
        db_host = st.text_input("Host", key="cp_mysql_host", placeholder="db.example.com")
    with r1c2:
        db_port = st.text_input("Port", value="3306", key="cp_mysql_port")
    r2c1, r2c2 = st.columns(2, gap="small")
    with r2c1:
        db_name = st.text_input("Database", key="cp_mysql_db", placeholder="sales_db")
    with r2c2:
        db_user = st.text_input("User", key="cp_mysql_user", placeholder="readonly_user")
    db_pass = st.text_input("Password", type="password", key="cp_mysql_pass")
    use_ssl = st.checkbox("Use SSL / TLS" if is_en else "Bật SSL / TLS", key="cp_mysql_ssl")

    c_rskip, c_rconn = st.columns([1, 1], gap="small")
    with c_rskip:
        if st.button(
            "Skip" if is_en else "Đóng",
            key="cp_mysql_skip",
            type="secondary",
            use_container_width=True,
        ):
            st.rerun()
    with c_rconn:
        if st.button(
            "Connect Project" if is_en else "Kết nối Project",
            key="cp_mysql_connect",
            type="primary",
            use_container_width=True,
        ):
            if not (db_host and db_user and db_name):
                st.error(
                    "Please enter Host, User, and Database Name."
                    if is_en
                    else "Vui lòng nhập đầy đủ Host, User và Database."
                )
                return
            ok, detail = connect_fn(
                use_demo=False,
                db_host=db_host.strip(),
                db_port=(db_port or "3306").strip(),
                db_user=db_user.strip(),
                db_pass=db_pass,
                db_name=db_name.strip(),
                use_ssl=bool(use_ssl),
                run_local=False,
                effective_provider=provider,
                clean_api_key=api_key,
                custom_base_url=base_url,
                selected_model=model_name,
                schema_context_input="",
            )
            if ok:
                st.session_state["view_mode"] = "chat"
                st.rerun()
            else:
                st.error(str(detail)[:220])


def show_create_project_dialog(connect_fn: Callable[..., tuple[bool, str]]) -> None:
    """Open the Antigravity-style Create Project popup dialog."""
    _create_project_dialog(connect_fn)
