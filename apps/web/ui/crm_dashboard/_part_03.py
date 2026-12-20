from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_layer_overview(engine):
    """Trang chủ Overview: Thanh trượt thời gian linh hoạt, 4 KPI tóm tắt, Biểu đồ phân bổ & Biểu đồ Trend sóng kép (Bilingual)."""
    is_en = (get_current_language() == "en")

    # 1. THANH TRƯỢT THỜI GIAN & TIÊU CHÍ PHÂN TÍCH
    start_year, end_year = _render_timeline_slider("overview")

    if is_en:
        criteria_opts = {
            "active_headcount": "📈 Active Headcount Growth Across Years",
            "hiring": "👥 New Hires Scale & Gender Distribution",
            "salary": "💰 Payroll & Average Compensation",
            "dept_transfer": "🏢 Department Distribution & Staffing",
            "promotions": "🎓 Title Appointments & Promotions"
        }
    else:
        criteria_opts = {
            "active_headcount": "📈 Quy mô Nhân sự Đang Làm Việc qua các năm (Active Headcount Growth)",
            "hiring": "👥 Quy mô Tuyển dụng & Giới tính (Hiring & Gender)",
            "salary": "💰 Quỹ lương & Thu nhập Bình quân (Payroll & Avg Salary)",
            "dept_transfer": "🏢 Phân bổ & Điều chuyển phòng ban (Department Staffing)",
            "promotions": "🎓 Bổ nhiệm & Thăng tiến chức danh (Title Appointments)"
        }
    cur_cr = st.session_state.get("overview_time_criteria", "active_headcount")
    cr_keys = list(criteria_opts.keys())
    cr_idx = cr_keys.index(cur_cr) if cur_cr in cr_keys else 0
    
    col_cr1, col_cr2 = st.columns([4, 2])
    with col_cr1:
        sel_criteria = st.selectbox(
            "🎯 " + t("timeline_criteria_title"),
            cr_keys,
            format_func=lambda k: criteria_opts[k],
            index=cr_idx,
            key="sb_time_criteria"
        )
        if sel_criteria != cur_cr:
            st.session_state["overview_time_criteria"] = sel_criteria
            st.rerun()

    # TRUY VẤN DỮ LIỆU ĐỒNG BỘ THEO TIME FILTER ĐÃ CHỌN
    data = fetch_hr_overview_data(engine, start_year=start_year, end_year=end_year, time_criteria=sel_criteria)
    sy, ey = data['start_year'], data['end_year']
    period_badge = str(sy) if sy == ey else f"{sy} — {ey}"

    # 3. 4 THẺ CHỈ SỐ KPI TÓM TẮT TOÀN BỘ CÔNG TY (KPI 1 NỔI BẬT NHẤT)
    period_badge_label = f"Period: {period_badge}" if is_en else f"Mốc: {period_badge}"
    st.markdown(f"""
    <div style="font-size: 1.02rem; font-weight: 700; color: #F8FAFC; margin: 12px 0; display: flex; align-items: center; justify-content: space-between;">
        <div style="display: flex; align-items: center; gap: 8px;">
            <span><b>{t('kpi_overview_header')}</b></span>
        </div>
        <span style="font-size: 0.82rem; color: #94A3B8; font-weight: 500;">{period_badge_label}</span>
    </div>
    """, unsafe_allow_html=True)

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        badge_kpi1 = ("Peak 264k" if is_en else "Đỉnh 264k") if data["is_all_time"] else (f"Snapshot {ey}" if is_en else f"Năm {ey}")
        sub_kpi1 = ("Active workforce" if is_en else "Nhân sự đang làm việc") if data["is_all_time"] else (f"Active in {ey}" if is_en else f"Đang làm việc năm {ey}")
        emp_bench_pct = round(min(115.0, max(60.0, (float(data["total_employees"]) / 240000.0) * 100.0)), 1)
        _render_diagnostic_kpi_card(
            color_class="kpi-card-cyan",
            title=t("kpi_total_employees"),
            value_html=f"<span>{data['total_employees']:,}</span><span class='kpi-delta-tag'>🟢 ACTIVE</span>",
            status_pill="🟢 OPTIMAL" if is_en else "🟢 ĐỦ ĐỊNH BIÊN",
            bench_label="Target Headcount 240k" if is_en else "Định biên chuẩn 240k",
            bench_pct=emp_bench_pct,
            badge_text=badge_kpi1,
            sub_text=sub_kpi1
        )

    with kpi2:
        dept_badge_val = f"{data['total_departments']} " + ("Depts" if is_en else "Khối")
        avg_per_dept = int(round(float(data["total_employees"]) / max(1, int(data["total_departments"]))))
        _render_diagnostic_kpi_card(
            color_class="kpi-card-purple",
            title=t("kpi_total_depts"),
            value_html=f"<span>{data['total_departments']}</span><span class='kpi-delta-tag'>100% CORE</span>",
            status_pill="🟢 BALANCED" if is_en else "🟢 VẬN HÀNH TỐT",
            bench_label="Full 9 Divisions" if is_en else "Đủ 9 Khối chức năng",
            bench_pct=100.0,
            badge_text=dept_badge_val,
            sub_text=f"Avg {avg_per_dept:,}/dept" if is_en else f"TB {avg_per_dept:,} người/khối"
        )

    with kpi3:
        badge_kpi3 = ("Standard" if is_en else "Chuẩn Kỳ") if data["is_all_time"] else (f"Year {ey}" if is_en else f"Năm {ey}")
        sub_kpi3 = ("vs Market $60,000" if is_en else "So với chuẩn ngành $60,000")
        sal_bench_pct = round((float(data["avg_salary"]) / 60000.0) * 100.0, 1)
        sal_diff = round(sal_bench_pct - 100.0, 1)
        sal_d_str = f"▲ +{sal_diff:.1f}%" if sal_diff >= 0 else f"▼ {sal_diff:.1f}%"
        _render_diagnostic_kpi_card(
            color_class="kpi-card-emerald",
            title=t("kpi_avg_salary"),
            value_html=f"<span>${data['avg_salary']:,.0f}</span><span class='kpi-delta-tag'>{sal_d_str}</span>",
            status_pill="🟢 COMPETITIVE" if is_en else "🟢 CẠNH TRANH",
            bench_label="Market Bench $60,000" if is_en else "Chuẩn thị trường $60,000",
            bench_pct=sal_bench_pct,
            badge_text=badge_kpi3,
            sub_text=sub_kpi3
        )

    with kpi4:
        title_badge_val = f"{data['distinct_titles']} " + ("Roles" if is_en else "Cấp Bậc")
        _render_diagnostic_kpi_card(
            color_class="kpi-card-amber",
            title=t("kpi_distinct_titles"),
            value_html=f"<span>{data['distinct_titles']}</span><span class='kpi-delta-tag'>7/7 TIERS</span>",
            status_pill="🟢 STANDARDIZED" if is_en else "🟢 CHUẨN HÓA",
            bench_label="7 Career Ladders" if is_en else "Khung 7 ngạch chuẩn",
            bench_pct=100.0,
            badge_text=title_badge_val,
            sub_text=t("kpi_sub_distinct_titles")
        )

    _render_sql_modal("Executive Overview KPIs" if is_en else "Chỉ Số Tổng Hợp", data["sql"], data["exec_time_ms"], "overview_kpi_sql")

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 4. BỐ CỤC ĐỒNG BỘ 2 CỘT: BÊN TRÁI PHÂN BỔ & TOP 5, BÊN PHẢI BIỂU ĐỒ TREND DÒNG THỜI GIAN
    time_label = f"Year {data['start_year']}" if (data['start_year'] == data['end_year'] and is_en) else (f"Năm {data['start_year']}" if data['start_year'] == data['end_year'] else (f"Period {data['start_year']} — {data['end_year']}" if is_en else f"Giai đoạn {data['start_year']} — {data['end_year']}"))
    col_left, col_right = st.columns([1.1, 1.45])

    with col_left:
        # Donut Chart
        fig_donut = build_tickets_by_type_donut(data["dept_df"], label_col="Department", val_col="Headcount")
        donut_expl = f"Distribution of employee headcount across operational departments during {time_label}. Engineering (Development) and Production represent the largest talent concentration." if is_en else f"Biểu đồ phân bổ tỷ lệ nhân sự làm việc giữa các phòng ban trong {time_label}. Cho thấy cơ cấu nhân lực tập trung lớn nhất ở khối kỹ thuật (Development) và sản xuất (Production)."
        render_zoomable_chart_card(
            title=t("chart_dept_dist_title"),
            fig=fig_donut,
            df=data["dept_df"],
            badge=period_badge,
            explanation=donut_expl,
            key="overview_donut"
        )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

        # Top 5 Horizontal Bar Chart
        fig_top5 = build_horizontal_bar_chart(data["top5_dept_df"], x_col="Headcount", y_col="Department")
        top5_expl = f"Rank of top 5 largest departments by total headcount in {time_label}." if is_en else f"Xếp hạng 5 phòng ban có số lượng nhân sự đông đảo nhất trong {time_label}. Development và Production áp đảo hoàn toàn các phòng ban hỗ trợ."
        render_zoomable_chart_card(
            title=t("chart_top5_dept_title"),
            fig=fig_top5,
            df=data["top5_dept_df"],
            badge="Headcount",
            explanation=top5_expl,
            key="overview_top5"
        )

    with col_right:
        # Dynamic Trend Wave Chart
        m1_name = data["metric1_name"]
        m2_name = data["metric2_name"]
        if is_en:
            if sel_criteria == "active_headcount":
                m1_name = "Active Headcount"
                m2_name = "Permanent Workforce"
            elif sel_criteria == "salary":
                m1_name = "Average Salary ($)"
                m2_name = "Total Payroll ($M)"
            elif sel_criteria == "promotions":
                m1_name = "New Appointments"
                m2_name = "Promoted Staff"
            elif sel_criteria == "dept_transfer":
                m1_name = "Staff Allocations"
                m2_name = "Active Departments"
            else:
                m1_name = "Total Hires"
                m2_name = "Male Staff (M)"

        fig_trend = build_hr_trend_chart(
            data["trend_df"],
            x_col="TimePeriod",
            y1_col="Metric1",
            y2_col="Metric2",
            name_1=m1_name,
            name_2=m2_name,
            unit=data["unit"],
            max_point=data.get("max_point"),
            height=280
        )
        if sel_criteria == "active_headcount":
            trend_expl = f"Company active workforce expansion from 18,293 employees in 1985, peaking at 264,196 in 1999, and sustaining 244,109 in 2002 (+1,234% total expansion). Click 'Phóng to ⤢' for full-screen analysis." if is_en else f"Biểu đồ tăng trưởng quy mô nhân sự thực tế từ 18,293 người (1985), đạt đỉnh 264,196 người (1999) và ổn định ở 244,109 người (2002) — tăng trưởng +1,234%. Bấm nút 'Phóng to ⤢' để xem toàn màn hình và tra cứu bảng số liệu chi tiết."
        else:
            trend_expl = f"Historical timeline trajectory for {m1_name} and {m2_name} from {data['start_year']} to {data['end_year']}." if is_en else f"Diễn biến dòng thời gian {data['metric1_name']} và {data['metric2_name']} qua các năm từ {data['start_year']} đến {data['end_year']}."
        render_zoomable_chart_card(
            title=t("chart_trend_title", metric=m1_name),
            fig=fig_trend,
            df=data["trend_df"],
            badge="Trend Spline Neon",
            explanation=trend_expl,
            key="overview_trend"
        )

    # Master Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="overview",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="overview"
    )


def _render_layer_department_management(engine):
    """Layer 1: Danh sách phòng ban, Quản lý, Số lượng nhân viên, Tổng quỹ lương theo timeline slider (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🏢 {t('card_dept_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_1", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("dept_mgmt")
    data = fetch_hr_dept_management_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    # Bảng danh sách chi tiết
    period_str = str(start_year) if start_year == end_year else f"{start_year} - {end_year}"
    card_title = f"📋 All Operational Departments & Leadership Roster ({period_str})" if is_en else f"📋 Danh Sách Tất Cả Phòng Ban & Cơ Cấu Điều Hành ({period_str})"
    count_badge = f"{len(df)} Departments" if is_en else f"{len(df)} Phòng ban"

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{card_title}</span>
            <span style="font-size: 0.78rem; color: #94A3B8; font-weight: 500;">{count_badge}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    if "TotalPayroll" in disp_df.columns:
        disp_df["TotalPayroll ($)"] = disp_df["TotalPayroll"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) else "$0")
    if "AvgSalary" in disp_df.columns:
        disp_df["AvgSalary ($)"] = disp_df["AvgSalary"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) else "$0")
    
    show_cols = ["DeptID", "Department", "ActiveHeadcount", "CurrentManager", "TotalPayroll ($)", "AvgSalary ($)"]
    st.dataframe(disp_df[[c for c in show_cols if c in disp_df.columns]], hide_index=True, use_container_width=True)

    _render_sql_modal("Department Management" if is_en else "Quản Lý Phòng Ban", data["sql"], data["exec_time_ms"], "dept_mgmt_sql")

    # 2 Biểu đồ cột song song
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fig_bar = build_weekday_bar_chart(pd.DataFrame({"WeekDay": df["Department"], "Total": df["ActiveHeadcount"]}))
        bar1_title = "📊 Headcount Scale by Department" if is_en else "📊 Quy Mô Nhân Sự Theo Phòng Ban"
        bar1_expl = f"Direct comparison of workforce headcount across all 9 departments during {period_str}." if is_en else f"So sánh trực tiếp quy mô nhân sự làm việc giữa tất cả 9 phòng ban trong tổ chức trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=bar1_title,
            fig=fig_bar,
            df=pd.DataFrame({"Department": df["Department"], "ActiveHeadcount": df["ActiveHeadcount"]}),
            badge="Headcount",
            explanation=bar1_expl,
            key="dept_headcount"
        )

    with col_c2:
        fig_sal = build_weekday_bar_chart(pd.DataFrame({"WeekDay": df["Department"], "Total": df["AvgSalary"]}))
        bar2_title = "💰 Average Salary by Department ($)" if is_en else "💰 Mức Lương Bình Quân Từng Phòng Ban ($)"
        bar2_expl = f"Average compensation levels across all functional departments during {period_str}." if is_en else f"Mặt bằng thu nhập bình quân chi trả cho nhân sự tại từng phòng ban trong công ty trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=bar2_title,
            fig=fig_sal,
            df=pd.DataFrame({"Department": df["Department"], "AvgSalary": df["AvgSalary"]}),
            badge="Avg Salary",
            explanation=bar2_expl,
            key="dept_avg_sal"
        )

    # Biểu đồ dòng thời gian tăng trưởng phòng ban nếu chọn khoảng thời gian > 1 năm
    if "growth_df" in data and not data["growth_df"].empty and len(data["growth_df"]) > 1:
        series_map = {
            "Development": "Development",
            "Production": "Production",
            "Sales": "Sales",
            "Research": "Research",
            "Marketing": "Marketing"
        }
        fig_growth = build_multi_line_chart(data["growth_df"], x_col="TimePeriod", series_dict=series_map, height=280)
        growth_title = f"📈 Multi-Department Headcount Growth Trends ({start_year} — {end_year})" if is_en else f"📈 Xu Hướng Tăng Trưởng Nhân Sự Các Phòng Ban Chủ Lực ({start_year} — {end_year})"
        growth_expl = f"Comparative growth trajectories across the top 5 largest operational departments from {start_year} to {end_year}." if is_en else f"Đường cong biến động nhân sự qua các năm của 5 phòng ban trọng điểm trong giai đoạn {start_year} — {end_year}."
        render_zoomable_chart_card(
            title=growth_title,
            fig=fig_growth,
            df=data["growth_df"],
            badge="Multi-Series Spline",
            explanation=growth_expl,
            key="dept_growth"
        )

    # Department Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="department_management",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="dept"
    )

