from __future__ import annotations
from apps.web.ui.onboarding._imports import *  # noqa: F401,F403

def _sp_sp_sp_render_onboarding_s2_b1_b1(*, is_already_connected=None, is_en=None, saved=None, **_extra):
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
    return _sp_sp_sp_sp_render_onboarding_s2_b1_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

