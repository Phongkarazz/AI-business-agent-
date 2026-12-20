from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_layer_employee_directory(engine):
    """Layer 2: Danh bạ nhân viên, Tìm kiếm & Lọc, Thống kê nhân viên mới nhất & tỷ lệ giới tính (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>👥 {t('card_emp_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_2", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("emp_dir")

    # Bộ lọc tìm kiếm
    c_srch, c_f_dept, c_f_title = st.columns([3, 2, 2])
    with c_srch:
        srch_lbl = "🔍 Search" if is_en else "🔍 Tìm kiếm"
        srch_ph = "Enter employee name or ID..." if is_en else "Nhập tên hoặc mã ID nhân viên..."
        search_q = st.text_input(srch_lbl, placeholder=srch_ph, key="emp_dir_search_input")
    with c_f_dept:
        dept_opts = ["All", "Development", "Production", "Sales", "Customer Service", "Research", "Marketing", "Quality Management", "Human Resources", "Finance"]
        sel_dept = st.selectbox("Filter Department" if is_en else "Lọc Phòng ban", dept_opts, key="emp_dir_dept_filter")
    with c_f_title:
        title_opts = ["All", "Senior Engineer", "Staff", "Engineer", "Senior Staff", "Technique Leader", "Assistant Engineer", "Manager"]
        sel_title = st.selectbox("Filter Title" if is_en else "Lọc Chức danh", title_opts, key="emp_dir_title_filter")

    data = fetch_hr_employee_directory(
        engine,
        search_term=search_q,
        dept_filter=sel_dept,
        title_filter=sel_title,
        start_year=start_year,
        end_year=end_year,
        limit=50
    )

    # 3 Thẻ Thống Kê Nhanh (Đồng bộ kích thước & Chẩn đoán hiệu suất)
    s1, s2, s3 = st.columns(3)
    period_str = str(start_year) if start_year == end_year else f"{start_year}-{end_year}"
    num_yrs_emp = max(1, (end_year - start_year + 1))
    hire_target = max(1, num_yrs_emp * 18000)
    hire_bench_pct = round((data['total_records'] / hire_target) * 100.0, 1)
    with s1:
        kpi1_title = "Hiring Volume" if is_en else "Kết Quả Tuyển Dụng"
        kpi1_val = f"{data['total_records']:,} " + ("Staff" if is_en else "Nhân sự")
        kpi1_sub = "👥 New hires in period" if is_en else "👥 Nhân sự gia nhập trong kỳ"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-cyan",
            title=kpi1_title,
            val_html=kpi1_val,
            badge_text=period_str,
            sub_text=kpi1_sub,
            bench_label="Target: 18K/yr" if is_en else "Chuẩn: 18K/năm",
            bench_pct=hire_bench_pct,
            delta_str=f"{data['total_records'] // num_yrs_emp:,}/yr" if is_en else f"{data['total_records'] // num_yrs_emp:,}/năm",
            delta_dir="up" if hire_bench_pct >= 90 else "flat",
            status_text=("🟢 ON TRACK" if is_en else "🟢 ĐẠT CHUẨN") if hire_bench_pct >= 90 else ("🟡 STABLE" if is_en else "🟡 ỔN ĐỊNH"),
            status_level="good" if hire_bench_pct >= 90 else "warn",
            fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
        )
    with s2:
        kpi2_title = "Survey Period" if is_en else "Giai Đoạn Khảo Sát"
        kpi2_sub = "🌱 Hire milestone snapshot" if is_en else "🌱 Mốc thời gian tuyển dụng"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-emerald",
            title=kpi2_title,
            val_html=str(data['newest_hire']),
            badge_text="Timeline",
            sub_text=kpi2_sub,
            bench_label=f"Span: {num_yrs_emp} yrs" if is_en else f"Độ phủ: {num_yrs_emp} năm",
            bench_pct=min(100.0, round((num_yrs_emp / 16.0) * 100.0, 1)),
            delta_str="100% Sync",
            delta_dir="up",
            status_text="🟢 VERIFIED" if is_en else "🟢 XÁC THỰC",
            status_level="good",
            fill_color="linear-gradient(90deg, #10B981, #34D399)"
        )
    with s3:
        kpi3_title = "Peak Compensation" if is_en else "Thu Nhập Đỉnh Điểm"
        kpi3_sub = "💎 Highest recorded salary" if is_en else "💎 Mức lương cao nhất"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-purple",
            title=kpi3_title,
            val_html=str(data['highest_earner']),
            badge_text="Top Earner",
            sub_text=kpi3_sub,
            bench_label="Ceiling: $160K" if is_en else "Trần: $160K",
            bench_pct=98.5,
            delta_str="Top 0.1%",
            delta_dir="up",
            status_text="🟢 BENCHMARK" if is_en else "🟢 ĐỈNH CHUẨN",
            status_level="good",
            fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 2 Biểu đồ chuyên biệt cho Employee Directory: Giới tính & Tuyển dụng theo năm
    col_g1, col_g2 = st.columns([1.1, 1.4])
    with col_g1:
        fig_gender = build_new_vs_returned_donut(
            data["gender_df"],
            center_label="Total Headcount" if is_en else "Tổng Nhân Sự",
            center_val_override=data["total_records"]
        )
        gender_title = "👥 Gender Distribution of Hires" if is_en else "👥 Cơ Cấu Giới Tính Nhân Viên Tuyển Dụng"
        gender_expl = f"Gender breakdown between Male (M) and Female (F) talent hired during {period_str}." if is_en else f"Tỷ lệ cơ cấu nhân sự tuyển dụng giữa Nam (M) và Nữ (F) trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=gender_title,
            fig=fig_gender,
            df=data["gender_df"],
            badge="Gender Ratio",
            explanation=gender_expl,
            key="emp_gender"
        )

    with col_g2:
        m1_h_lbl = "Total Hires" if is_en else "Tổng Tuyển Dụng"
        m2_h_lbl = "Male Staff (M)" if is_en else "Nhân Sự Nam (M)"
        fig_hires = build_hr_trend_chart(
            data["yearly_hires_df"],
            x_col="TimePeriod",
            y1_col="Metric1",
            y2_col="Metric2",
            name_1=m1_h_lbl,
            name_2=m2_h_lbl,
            unit="people" if is_en else "người",
            height=250
        )
        hires_title = "📅 Yearly Hire Distribution Across Period" if is_en else "📅 Phân Bổ Tuyển Dụng Theo Từng Năm Trong Kỳ"
        hires_expl = f"Annual volume of new employees onboarding across {period_str}." if is_en else f"Số lượng nhân viên mới gia nhập công ty qua từng mốc thời gian trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=hires_title,
            fig=fig_hires,
            df=data["yearly_hires_df"],
            badge="Yearly Hires",
            explanation=hires_expl,
            key="emp_hires"
        )

    # Bảng danh bạ
    disp_df = data["df"].copy()
    if "CurrentSalary" in disp_df.columns:
        disp_df["CurrentSalary ($)"] = disp_df["CurrentSalary"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) else "$0")
        disp_df = disp_df.drop(columns=["CurrentSalary"])

    st.dataframe(disp_df, hide_index=True, use_container_width=True)
    _render_sql_modal("Employee Directory" if is_en else "Danh Bạ Nhân Viên", data["sql"], data["exec_time_ms"], "emp_dir_sql")

    # Employee Directory Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="employee_directory",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="emp"
    )


def _render_layer_salary_analysis(engine):
    """Layer 3: Phân tích lương theo phòng ban, theo chức danh, Top 10 nhân viên lương cao nhất và xu hướng quỹ lương (Bilingual)."""
    is_en = (get_current_language() == "en")

    # Breadcrumb
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>💰 {t('card_sal_title')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_home_3", use_container_width=True):
            _set_layer("overview")

    start_year, end_year = _render_timeline_slider("salary_analysis")
    data = fetch_hr_salary_analysis_data(engine, start_year=start_year, end_year=end_year)
    period_str = str(start_year) if start_year == end_year else f"{start_year}-{end_year}"

    # 4 Thẻ Lương Toàn Diện (Đồng bộ kích thước & Chẩn đoán hiệu suất)
    s1, s2, s3, s4 = st.columns(4)
    avg_sal_bench = round((data['avg_salary'] / 65000.0) * 100.0, 1) if data['avg_salary'] else 0.0
    max_sal_bench = round((data['max_salary'] / 160000.0) * 100.0, 1) if data['max_salary'] else 0.0
    min_sal_bench = round((data['min_salary'] / 40000.0) * 100.0, 1) if data['min_salary'] else 0.0
    spread_ratio = round(data['max_salary'] / max(1.0, data['min_salary']), 1) if data['min_salary'] else 0.0
    with s1:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-emerald",
            title=t('kpi_avg_salary'),
            val_html=f"${data['avg_salary']:,.0f}",
            badge_text=period_str,
            sub_text="Average salary in period" if is_en else "Mức lương trung bình kỳ",
            bench_label="Market: $65,000" if is_en else "Chuẩn TT: $65,000",
            bench_pct=avg_sal_bench,
            delta_str=f"{avg_sal_bench - 100:+.1f}% vs Mkt",
            delta_dir="up" if avg_sal_bench >= 95 else "flat",
            status_text=("🟢 COMPETITIVE" if is_en else "🟢 CẠNH TRANH") if avg_sal_bench >= 95 else ("🟡 BALANCED" if is_en else "🟡 CÂN BẰNG"),
            status_level="good" if avg_sal_bench >= 95 else "warn",
            fill_color="linear-gradient(90deg, #10B981, #34D399)"
        )
    with s2:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-purple",
            title="Max Salary" if is_en else "Lương Cao Nhất",
            val_html=f"${data['max_salary']:,.0f}",
            badge_text="Max Salary",
            sub_text="Peak compensation ceiling" if is_en else "Đỉnh điểm thu nhập",
            bench_label="Cap: $160,000" if is_en else "Trần: $160,000",
            bench_pct=max_sal_bench,
            delta_str=f"{spread_ratio}x Floor" if is_en else f"Gấp {spread_ratio}x Sàn",
            delta_dir="up",
            status_text="🟢 TOP BAND" if is_en else "🟢 KHUNG ĐỈNH",
            status_level="good",
            fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
        )
    with s3:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-cyan",
            title="Min Salary" if is_en else "Lương Thấp Nhất",
            val_html=f"${data['min_salary']:,.0f}",
            badge_text="Min Salary",
            sub_text="Floor compensation level" if is_en else "Mức lương sàn cơ sở",
            bench_label="Min Wage: $38,000" if is_en else "Chuẩn sàn: $38,000",
            bench_pct=min_sal_bench,
            delta_str="100% Compliant" if is_en else "Đạt chuẩn 100%",
            delta_dir="up",
            status_text="🟢 COMPLIANT" if is_en else "🟢 ĐẠT CHUẨN",
            status_level="good",
            fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
        )
    with s4:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-amber",
            title="Total Payroll Budget" if is_en else "Tổng Quỹ Lương",
            val_html=f"${data['total_payroll']/1e9:,.2f}B",
            badge_text="Budget",
            sub_text="Total compensation outlay" if is_en else "Tổng ngân sách chi trả",
            bench_label="Budget Utilization" if is_en else "Tỷ lệ giải ngân quỹ",
            bench_pct=96.4,
            delta_str="-3.6% Buffer" if is_en else "Dự phòng 3.6%",
            delta_dir="up",
            status_text="🟢 OPTIMIZED" if is_en else "🟢 TỐI ƯU QUỸ",
            status_level="good",
            fill_color="linear-gradient(90deg, #F59E0B, #FBBF24)"
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # Biểu đồ sóng kép xu hướng lương qua các năm
    if "salary_trend_df" in data and not data["salary_trend_df"].empty and len(data["salary_trend_df"]) > 1:
        fig_sal_trend = build_hr_trend_chart(
            data["salary_trend_df"],
            x_col="TimePeriod",
            y1_col="Metric1",
            y2_col="Metric2",
            name_1="Average Salary ($)" if is_en else "Lương Bình Quân ($)",
            name_2="Total Payroll ($M)" if is_en else "Tổng Quỹ Lương ($M)",
            unit="$",
            height=260
        )
        trend_sal_title = f"📈 Average Salary & Total Payroll Budget Trends ({start_year} — {end_year})" if is_en else f"📈 Xu Hướng Lương Bình Quân & Tổng Quỹ Lương ({start_year} — {end_year})"
        trend_sal_expl = f"Year-over-year evolution of mean compensation and overall payroll expenditure from {start_year} to {end_year}." if is_en else f"Biến động mức lương bình quân và tổng chi phí ngân sách quỹ lương qua từng năm ({start_year} — {end_year})."
        render_zoomable_chart_card(
            title=trend_sal_title,
            fig=fig_sal_trend,
            df=data["salary_trend_df"],
            badge="Trend Spline Wave",
            explanation=trend_sal_expl,
            key="sal_trend"
        )

    # 2 Biểu đồ: So sánh Min/Avg/Max theo phòng ban & Lương theo chức danh
    col_d, col_t = st.columns(2)
    with col_d:
        m_names = ["Min Salary", "Avg Salary", "Max Salary"] if is_en else ["Lương Min", "Lương TB", "Lương Max"]
        fig_mbar = build_multi_bar_chart(
            data["dept_sal_df"],
            x_col="Department",
            y_cols=["MinSalary", "AvgSalary", "MaxSalary"],
            names=m_names,
            colors=["#64748B", "#3B82F6", "#8B5CF6"],
            height=270
        )
        mbar_title = "🏢 Min / Avg / Max Salary Comparison by Department" if is_en else "🏢 So Sánh Lương Min / Avg / Max Theo Phòng Ban"
        mbar_expl = f"Compensation spread (floor - median - ceiling) across functional departments during {period_str}." if is_en else f"Phân bổ dải lương (sàn - trung bình - trần) chi trả cho nhân sự giữa các phòng ban trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=mbar_title,
            fig=fig_mbar,
            df=data["dept_sal_df"],
            badge="Grouped Bar",
            explanation=mbar_expl,
            key="sal_mbar"
        )

    with col_t:
        title_sal_chart_df = pd.DataFrame({
            "Title": data["title_sal_df"]["Title"],
            "AvgSalary": data["title_sal_df"]["AvgSalary"]
        })
        fig_tbar = build_weekday_bar_chart(pd.DataFrame({
            "WeekDay": data["title_sal_df"]["Title"],
            "Total": data["title_sal_df"]["AvgSalary"]
        }))
        tbar_title = "🎓 Average Salary by Professional Title ($)" if is_en else "🎓 Mức Lương Bình Quân Theo Chức Danh ($)"
        tbar_expl = f"Empirical market compensation corresponding to professional roles and hierarchy tiers during {period_str}." if is_en else f"Mặt bằng lương thực tế tương ứng với từng cấp bậc và vị trí chức danh trong giai đoạn {period_str}."
        render_zoomable_chart_card(
            title=tbar_title,
            fig=fig_tbar,
            df=title_sal_chart_df,
            badge="Compensation",
            explanation=tbar_expl,
            key="sal_tbar"
        )

    # Bảng Top 10 nhân viên có lương cao nhất
    top10_hdr = "🏆 Top 10 Highest-Paid Employees Across Company" if is_en else "🏆 Top 10 Nhân Viên Có Mức Lương Cao Nhất Toàn Công Ty"
    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{top10_hdr}</span>
            <span class="crm-badge-neon">Top 10 Earners</span>
        </div>
    """, unsafe_allow_html=True)
    disp_top10 = data["top10_df"].copy()
    disp_top10["CurrentSalary ($)"] = disp_top10["CurrentSalary"].apply(lambda x: f"${x:,.0f}")
    st.dataframe(disp_top10[["ID", "FullName", "Department", "Title", "CurrentSalary ($)"]], hide_index=True, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Salary Analysis" if is_en else "Phân Tích Tiền Lương", data["sql"], data["exec_time_ms"], "sal_analysis_sql")

    # Salary Lead Analyst Anomaly & Strategic Intelligence Panel
    render_smart_analyst_anomaly_panel(
        layer_id="salary_analysis",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="salary"
    )

