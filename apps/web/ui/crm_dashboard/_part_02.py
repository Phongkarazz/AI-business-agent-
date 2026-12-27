from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_timeline_slider(layer_key: str = "global", min_year: int = 1985, max_year: int = 2002, domain_key: str = "hr") -> tuple:
    """Thanh trượt thời gian 2 điểm linh hoạt đồng bộ trên toàn bộ dashboard (Bilingual)."""
    is_en = (get_current_language() == "en")
    state_key = f"{domain_key}_timeline_years"
    slider_key = f"slider_timeline_{domain_key}_{layer_key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = (min_year, max_year)
    
    default_val = st.session_state.get(state_key, (min_year, max_year))
    if not isinstance(default_val, (tuple, list)) or len(default_val) != 2:
        default_val = (min_year, max_year)
    else:
        y0, y1 = int(default_val[0]), int(default_val[1])
        if y0 < min_year or y1 > max_year or y0 > max_year or y1 < min_year or y0 > y1:
            default_val = (min_year, max_year)
            st.session_state[state_key] = default_val
        else:
            default_val = (y0, y1)

    if slider_key in st.session_state:
        sl_val = st.session_state.get(slider_key)
        if not isinstance(sl_val, (tuple, list)) or len(sl_val) != 2 or int(sl_val[0]) < min_year or int(sl_val[1]) > max_year or int(sl_val[0]) > max_year:
            st.session_state[slider_key] = default_val

    slider_title = t("timeline_slider_title")
    st.markdown(f"""
    <div style="background: linear-gradient(145deg, #13172B 0%, #0D1020 100%); border: 1.5px solid rgba(0, 240, 255, 0.25); border-radius: 16px; padding: 14px 18px; margin-bottom: 16px; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45);">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">⏳</span>
                <span style="font-size: 1.02rem; font-weight: 800; color: #FFFFFF;">{slider_title}:</span>
            </div>
            <span class="crm-badge-neon">{min_year} — {max_year}</span>
        </div>
    """, unsafe_allow_html=True)

    if min_year >= max_year:
        snap_text = f"📍 <b>Survey Year:</b> {min_year} (Single Year Snapshot)" if is_en else f"📍 <b>Năm khảo sát:</b> {min_year} (Snapshot cố định)"
        st.markdown(f"<div style='font-size: 0.9rem; color: #38BDF8;'>{snap_text}</div></div>", unsafe_allow_html=True)
        return min_year, max_year

    col_sl, col_rst = st.columns([5.2, 1.0])
    with col_sl:
        selected_years = st.slider(
            "Select Year Range:" if is_en else "Chọn khoảng năm:",
            min_value=min_year,
            max_value=max_year,
            value=default_val,
            step=1,
            key=slider_key,
            label_visibility="collapsed"
        )
    with col_rst:
        reset_label = "All Time" if is_en else "Toàn Bộ"
        reset_help = f"Reset to full period {min_year} - {max_year}" if is_en else f"Đặt lại toàn bộ mốc {min_year} - {max_year}"
        if st.button(reset_label, key=f"btn_reset_slider_{domain_key}_{layer_key}", use_container_width=True, help=reset_help):
            st.session_state[state_key] = (min_year, max_year)
            st.session_state[slider_key] = (min_year, max_year)
            st.rerun()

    start_year, end_year = selected_years[0], selected_years[1]
    st.session_state[state_key] = (start_year, end_year)

    if start_year == end_year:
        badge_text = f"<b>Survey Year:</b> <b>{start_year}</b> (Single Year Snapshot)" if is_en else f"<b>Thời điểm khảo sát:</b> Năm <b>{start_year}</b> (Snapshot một thời điểm duy nhất)"
    else:
        badge_text = f"<b>Survey Period:</b> <b>{start_year} — {end_year}</b> ({end_year - start_year + 1} continuous years)" if is_en else f"<b>Khoảng thời gian khảo sát:</b> Giai đoạn <b>{start_year} — {end_year}</b> ({end_year - start_year + 1} năm liên tục)"

    auto_up_text = "Data automatically updates according to timeline filter" if is_en else "Dữ liệu tự động cập nhật theo mốc thời gian"
    st.markdown(f"""
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px 12px; font-size: 0.86rem; color: #38BDF8; font-weight: 700; padding-top: 6px; border-top: 1px solid rgba(255,255,255,0.08);">
            <span>{badge_text}</span>
            <span style="color: #94A3B8; font-size: 0.78rem; font-weight: 500;">{auto_up_text}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    return start_year, end_year


def render_crm_dashboard():
    """Hàm chính hiển thị Dashboard đa tầng tự động thích ứng với CSDL hiện tại."""
    engine = st.session_state.get("engine")
    auto_domain = detect_dashboard_domain(engine)

    # 1. Custom CSS Theme Cyber Dark / Glassmorphism (High-Contrast SaaS Executive Layout)
    from apps.web.ui.crm_dashboard_styles import CRM_DASHBOARD_CSS
    st.markdown(CRM_DASHBOARD_CSS, unsafe_allow_html=True)

    # Router hiển thị theo domain của CSDL
    if auto_domain == "sales_commerce":
        _render_sales_dashboard(engine)
    elif auto_domain == "northwind_erp":
        _render_northwind_dashboard(engine)
    elif auto_domain == "hr_employees":
        _render_hr_dashboard(engine)
    elif auto_domain == "crm_support":
        _render_crm_legacy_view(engine)
    else:
        _render_generic_dashboard(engine)


def _render_hr_dashboard(engine):
    """Giao diện Dashboard Đa Tầng cho CSDL Quản lý Nhân sự & Tiền lương (Employees) - Bilingual."""
    is_en = (get_current_language() == "en")
    current_layer = st.session_state.get("hr_dashboard_layer", "overview")

    # Header điều hành
    c_hdr1, c_hdr2, c_hdr3 = st.columns([4.6, 2.8, 1.8])
    with c_hdr1:
        st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 4px;">
            <div style="font-size: 1.45rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">{t('hr_dash_title')}</div>
        </div>
        """, unsafe_allow_html=True)

    with c_hdr2:
        if is_en:
            layer_names = {
                "overview": "🏠 Executive Overview",
                "dept_mgmt": "🏢 Department Management",
                "employee_dir": "👥 Employee Directory",
                "salary_analysis": "💰 Compensation & Salary",
                "org_structure": "🌳 Organizational Structure",
                "title_positions": "🎓 Titles & Positions",
                "dept_managers": "👔 Department Managers",
            }
        else:
            layer_names = {
                "overview": "🏠 Trang chủ Tổng quan (Overview)",
                "dept_mgmt": "🏢 Quản lý Phòng ban (Departments)",
                "employee_dir": "👥 Danh bạ Nhân viên (Directory)",
                "salary_analysis": "💰 Phân tích Tiền lương (Salary)",
                "org_structure": "🌳 Cơ cấu Tổ chức (Org Structure)",
                "title_positions": "🎓 Chức danh & Vị trí (Titles)",
                "dept_managers": "👔 Đội ngũ Quản lý (Managers)",
            }
        layer_keys = list(layer_names.keys())
        current_idx = layer_keys.index(current_layer) if current_layer in layer_keys else 0

        selected_l = st.selectbox(
            t("hr_select_layer_label"),
            layer_keys,
            format_func=lambda x: layer_names[x],
            index=current_idx,
            label_visibility="collapsed"
        )
        if selected_l != current_layer:
            st.session_state["hr_dashboard_layer"] = selected_l
            st.rerun()
        current_layer = st.session_state.get("hr_dashboard_layer", "overview")

    with c_hdr3:
        if st.button(t("hr_btn_main_chat"), type="secondary", use_container_width=True, help=t("hr_main_chat_help")):
            st.session_state["view_mode"] = "chat"
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # ROUTING TỚI CÁC LAYER CHUYÊN BIỆT
    if current_layer == "overview":
        _render_layer_overview(engine)
    elif current_layer == "dept_mgmt":
        _render_layer_department_management(engine)
    elif current_layer == "employee_dir":
        _render_layer_employee_directory(engine)
    elif current_layer == "salary_analysis":
        _render_layer_salary_analysis(engine)
    elif current_layer == "org_structure":
        _render_layer_org_structure(engine)
    elif current_layer == "title_positions":
        _render_layer_title_positions(engine)
    elif current_layer == "dept_managers":
        _render_layer_dept_managers(engine)

