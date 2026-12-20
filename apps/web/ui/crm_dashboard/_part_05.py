from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_layer_org_structure(engine):
    """Layer 4: Sơ đồ cơ cấu tổ chức & Span of Control của từng Manager (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🌳 {t('card_org_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_4", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("org_structure")
    data = fetch_hr_org_structure_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} - {end_year}"

    org_card_title = f"🌳 Leadership Structure & Span of Control ({period_str})" if is_en else f"🌳 Cơ Cấu Lãnh Đạo & Quy Mô Quản Lý (Span of Control) ({period_str})"
    badge_org = "9 Operational Departments" if is_en else "9 Khối Phòng Ban"

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{org_card_title}</span>
            <span class="crm-badge-neon">{badge_org}</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    disp_df["ManagerSalary ($)"] = disp_df["ManagerSalary"].apply(lambda x: f"${x:,.0f}")
    st.dataframe(disp_df[["ManagerID", "ManagerName", "Department", "Status", "CurrentDepartmentSize", "ManagerSalary ($)"]], hide_index=True, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Organizational Structure" if is_en else "Cơ Cấu Tổ Chức", data["sql"], data["exec_time_ms"], "org_struct_sql")

    # 2 Biểu đồ: Span of control & Bổ nhiệm Manager qua các năm
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        fig_span = build_weekday_bar_chart(pd.DataFrame({"WeekDay": df["ManagerName"], "Total": df["CurrentDepartmentSize"]}))
        span_title = "📊 Direct Headcount Under Each Department Manager" if is_en else "📊 Quy Mô Nhân Sự Dưới Quyền Của Từng Manager"
        span_expl = f"Direct span of control (headcount size under manager supervision) during {period_str}." if is_en else f"Quy mô số lượng nhân sự trực tiếp dưới quyền điều hành của từng Trưởng phòng trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=span_title,
            fig=fig_span,
            df=pd.DataFrame({"ManagerName": df["ManagerName"], "CurrentDepartmentSize": df["CurrentDepartmentSize"]}),
            badge="Span of Control",
            explanation=span_expl,
            key="org_span"
        )

    with col_s2:
        m1_app_lbl = "Manager Appointments" if is_en else "Lượt Bổ Nhiệm Manager"
        m2_app_lbl = "Active Departments" if is_en else "Số Khối Hoạt Động"
        fig_appts = build_hr_trend_chart(
            data["appts_df"],
            x_col="TimePeriod",
            y1_col="Metric1",
            y2_col="Metric2",
            name_1=m1_app_lbl,
            name_2=m2_app_lbl,
            unit="turns" if is_en else "lượt",
            height=240
        )
        appts_title = f"👔 Manager Appointments & Handover Trends ({start_year} — {end_year})" if is_en else f"👔 Số Lượt Bổ Nhiệm Manager Qua Các Năm ({start_year} — {end_year})"
        appts_expl = f"Timeline trajectory of department manager appointments and transitions from {start_year} to {end_year}." if is_en else f"Số lượt bổ nhiệm và chuyển giao ghế Trưởng phòng qua các năm từ {start_year} đến {end_year}."
        render_zoomable_chart_card(
            title=appts_title,
            fig=fig_appts,
            df=data["appts_df"],
            badge="Appointments Wave",
            explanation=appts_expl,
            key="org_appts"
        )

    # Org Structure Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="org_structure",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="org"
    )


def _render_layer_title_positions(engine):
    """Layer 5: Danh sách chức danh, số lượng nhân viên và mức lương bình quân (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🎓 {t('card_title_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_5", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("title_positions")
    data = fetch_hr_titles_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} - {end_year}"

    title_card_hdr = f"🎓 Position Catalog & Professional Hierarchy (7 Titles) ({period_str})" if is_en else f"🎓 Danh Mục Vị Trí & Cơ Cấu Cấp Bậc (7 Titles) ({period_str})"
    badge_title = "Company-wide" if is_en else "Toàn Công Ty"

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{title_card_hdr}</span>
            <span class="crm-badge-neon">{badge_title}</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    disp_df["AvgSalary ($)"] = disp_df["AvgSalary"].apply(lambda x: f"${x:,.0f}")
    disp_df["MaxSalary ($)"] = disp_df["MaxSalary"].apply(lambda x: f"${x:,.0f}")
    disp_df["MinSalary ($)"] = disp_df["MinSalary"].apply(lambda x: f"${x:,.0f}")
    st.dataframe(disp_df[["Title", "Headcount", "Percentage", "AvgSalary ($)", "MaxSalary ($)", "MinSalary ($)"]], hide_index=True, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Titles & Positions" if is_en else "Chức Danh & Vị Trí", data["sql"], data["exec_time_ms"], "titles_sql")

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        fig_donut = build_tickets_by_type_donut(df, label_col="Title", val_col="Headcount")
        donut_t_title = "📊 Workforce Distribution by Professional Title" if is_en else "📊 Phân Bổ Nhân Sự Theo Chức Danh Trong Kỳ"
        donut_t_expl = f"Proportion of staff headcount across professional career levels during {period_str}." if is_en else f"Tỷ trọng cơ cấu các cấp bậc chuyên môn trong toàn bộ lực lượng lao động trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=donut_t_title,
            fig=fig_donut,
            df=df,
            badge="Headcount Share",
            explanation=donut_t_expl,
            key="title_donut"
        )

    with col_t2:
        title_sal_df = pd.DataFrame({"Title": df["Title"], "AvgSalary": df["AvgSalary"]})
        fig_sal = build_weekday_bar_chart(pd.DataFrame({"WeekDay": df["Title"], "Total": df["AvgSalary"]}))
        bar_t_title = "💰 Average Salary by Professional Title ($)" if is_en else "💰 Mức Lương Bình Quân Theo Chức Danh ($)"
        bar_t_expl = f"Average compensation levels by job role in {period_str}." if is_en else f"Mặt bằng lương bình quân chi trả cho từng chức danh công việc trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=bar_t_title,
            fig=fig_sal,
            df=title_sal_df,
            badge="Avg Compensation",
            explanation=bar_t_expl,
            key="title_sal"
        )

    # Biểu đồ dòng thời gian bổ nhiệm chức danh
    if "title_trend_df" in data and not data["title_trend_df"].empty and len(data["title_trend_df"]) > 1:
        m1_pr_lbl = "New Appointments" if is_en else "Lượt Bổ Nhiệm Mới"
        m2_pr_lbl = "Promoted Staff" if is_en else "Nhân Sự Thăng Cấp"
        fig_promo = build_hr_trend_chart(
            data["title_trend_df"],
            x_col="TimePeriod",
            y1_col="Metric1",
            y2_col="Metric2",
            name_1=m1_pr_lbl,
            name_2=m2_pr_lbl,
            unit="turns" if is_en else "lượt",
            height=250
        )
        promo_title = f"📈 Title Appointment & Career Promotion Trends ({start_year} — {end_year})" if is_en else f"📈 Xu Hướng Bổ Nhiệm & Thăng Tiến Chức Danh ({start_year} — {end_year})"
        promo_expl = f"Promotion rhythm and career progression patterns across years ({start_year} — {end_year})." if is_en else f"Nhịp điệu các đợt thăng chức và bổ nhiệm chức danh qua các năm ({start_year} — {end_year})."
        render_zoomable_chart_card(
            title=promo_title,
            fig=fig_promo,
            df=data["title_trend_df"],
            badge="Promotion Waves",
            explanation=promo_expl,
            key="title_promo"
        )

    # Titles & Positions Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="title_positions",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="titles"
    )


def _render_layer_dept_managers(engine):
    """Layer 6: Hồ sơ chi tiết các Manager, nhiệm kỳ quản lý và mức lương theo mốc thời gian (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>👔 {t('card_mgr_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_6", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("dept_managers")
    data = fetch_hr_managers_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} - {end_year}"

    mgr_card_hdr = f"👔 Department Managers Roster & Tenures ({period_str})" if is_en else f"👔 Danh Sách Đội Ngũ Trưởng Phòng (Managers) Trong Kỳ ({period_str})"
    badge_mgr = "History & Incumbents" if is_en else "Lịch Sử & Đương Nhiệm"

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{mgr_card_hdr}</span>
            <span class="crm-badge-neon">{badge_mgr}</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    disp_df["CurrentSalary ($)"] = disp_df["CurrentSalary"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) and x > 0 else "N/A")
    st.dataframe(disp_df[["ManagerID", "ManagerName", "Gender", "Department", "StartDate", "EndDate", "TenureStatus", "CurrentDeptHeadcount", "CurrentSalary ($)"]], hide_index=True, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Department Managers" if is_en else "Đội Ngũ Managers", data["sql"], data["exec_time_ms"], "managers_sql")

    # 2 Biểu đồ chuyên biệt cho Manager Layer: Lương & Quy mô phòng ban phụ trách
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        mgr_sal_df = pd.DataFrame({
            "Department": df["Department"],
            "CurrentSalary": df["CurrentSalary"]
        })
        fig_msal = build_weekday_bar_chart(pd.DataFrame({
            "WeekDay": df["Department"],
            "Total": df["CurrentSalary"]
        }))
        msal_title = "💰 Manager Compensation by Department ($)" if is_en else "💰 Mức Lương Của Đội Ngũ Managers Theo Phòng Ban ($)"
        msal_expl = f"Compensation comparison among department managers during {period_str}." if is_en else f"So sánh mức thu nhập chi trả cho các Trưởng phòng giữa các phòng ban trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=msal_title,
            fig=fig_msal,
            df=mgr_sal_df,
            badge="Manager Compensation",
            explanation=msal_expl,
            key="mgr_sal"
        )

    with col_m2:
        mgr_hc_df = pd.DataFrame({
            "Department": df["Department"],
            "CurrentDeptHeadcount": df["CurrentDeptHeadcount"]
        })
        fig_mhc = build_weekday_bar_chart(pd.DataFrame({
            "WeekDay": df["Department"],
            "Total": df["CurrentDeptHeadcount"]
        }))
        mhc_title = "👥 Managed Department Headcount Scale" if is_en else "👥 Quy Mô Nhân Sự Khối Do Manager Quản Lý"
        mhc_expl = f"Headcount scale directly supervised by each Department Manager during {period_str}." if is_en else f"Quy mô số lượng nhân viên trực thuộc khối do từng Manager phụ trách trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=mhc_title,
            fig=fig_mhc,
            df=mgr_hc_df,
            badge="Managed Headcount",
            explanation=mhc_expl,
            key="mgr_hc"
        )

    # Managers Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="dept_managers",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="managers"
    )


def _render_crm_legacy_view(engine):
    """Fallback hiển thị CRM Support Dashboard nếu CSDL kết nối là CRM/Tickets (Bilingual)."""
    is_en = (get_current_language() == "en")
    kpis = fetch_crm_kpis(engine, "All")
    created_solved_data = fetch_tickets_created_vs_solved(engine, "All")
    type_data = fetch_tickets_by_type(engine, "All")
    retention_data = fetch_new_vs_returned(engine, "All")
    weekday_data = fetch_tickets_by_weekday(engine, "All")
    wave_data = fetch_latency_wave_data(engine, "All")

    col_kpi1, col_kpi2, col_kpi3, col_wave = st.columns([1.3, 1.3, 1.4, 2.0])
    with col_kpi1:
        st.markdown(f"""
        <div class="kpi-card-purple" style="justify-content: space-between;">
            <div style="font-size: 0.78rem; font-weight: 600; text-transform: uppercase; word-break: break-word;">Avg First Reply Time</div>
            <div style="font-size: clamp(1.3rem, 1.6vw, 1.65rem); font-weight: 800; line-height: 1.25; word-break: break-word;">{kpis['reply_hours']}h {kpis['reply_mins']}m</div>
            <div style="font-size: 0.75rem; opacity: 0.85; word-break: break-word;">SLA &lt; 32h</div>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi2:
        st.markdown(f"""
        <div class="kpi-card-cyan" style="justify-content: space-between;">
            <div style="font-size: 0.78rem; font-weight: 600; text-transform: uppercase; word-break: break-word;">Avg Full Resolve Time</div>
            <div style="font-size: clamp(1.3rem, 1.6vw, 1.65rem); font-weight: 800; line-height: 1.25; word-break: break-word;">{kpis['resolve_hours']}h {kpis['resolve_mins']}m</div>
            <div style="font-size: 0.75rem; opacity: 0.85; word-break: break-word;">{'Solve Ratio:' if is_en else 'Tỷ lệ:'} {round(kpis['solved_tickets']*100/max(1, kpis['total_tickets']), 1)}%</div>
        </div>
        """, unsafe_allow_html=True)
    with col_kpi3:
        st.markdown(f"""
        <div class="kpi-card-emerald" style="justify-content: space-between;">
            <div style="font-size: 0.76rem; font-weight: 600; text-transform: uppercase; word-break: break-word;">Total Tickets</div>
            <div style="font-size: clamp(1.3rem, 1.6vw, 1.65rem); font-weight: 800; line-height: 1.25; word-break: break-word;">{kpis['total_tickets']:,}</div>
            <div style="font-size: 0.75rem; opacity: 0.85; word-break: break-word;">Solved: {kpis['solved_tickets']:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with col_wave:
        fig_wave = build_latency_wave_chart(wave_data["df"])
        wave_title = "⚡ Ticket Response Latency Dynamics" if is_en else "⚡ Biến Động Thời Gian Phản Hồi Ticket"
        wave_expl = "Initial first-reply and full resolution latency." if is_en else "Thời gian phản hồi đầu tiên và thời gian xử lý dứt điểm ticket hỗ trợ."
        render_zoomable_chart_card(
            title=wave_title,
            fig=fig_wave,
            df=wave_data["df"],
            badge="Latency Wave",
            explanation=wave_expl,
            key="crm_wave"
        )

    fig_center = build_created_vs_solved_chart(created_solved_data["df"], created_solved_data.get("max_point"))
    render_zoomable_chart_card(
        title="📈 Created vs Solved Tickets Overview" if is_en else "📈 Tương Quan Tạo Mới & Xử Lý Ticket",
        fig=fig_center,
        df=created_solved_data["df"],
        badge="Activity Volume",
        explanation="Monthly comparison of incoming and completed support cases." if is_en else "So sánh khối lượng ticket tạo mới và đã hoàn thành theo từng tháng.",
        key="crm_created_solved"
    )

