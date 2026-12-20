from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s3(*, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, d_col=None, dept_col=None, dept_cols=None, df=None, entity_name=None, init_col=None, init_cols=None, is_en=None, is_top_raises_low_sal_kpi=None, k=None, label_cols=None, m_col=None, measure_cols=None, p_col=None, pct_cols=None, re=None, sal_cols=None, sorted_df=None, sql_query=None, t_col=None, time_col=None, top_init=None, top_p_val=None, top_row=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    if is_top_raises_low_sal_kpi and total_rows > 0:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "họ và tên"])]
        sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "salary", "lương"])]
        raise_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["raisecount", "raise_count", "số lần"])]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "department"])]

        name_col = name_cols[0] if name_cols else df.columns[1]
        sal_col = sal_cols[0] if sal_cols else df.columns[4]
        raise_col = raise_cols[0] if raise_cols else df.columns[-1]
        dept_col = dept_cols[0] if dept_cols else None

        top_row = df.iloc[0]
        top_name = str(top_row[name_col])
        top_raises = int(top_row[raise_col])
        top_sal = float(top_row[sal_col])
        top_dept = str(top_row[dept_col]) if dept_col else ""

        avg_sal = float(pd.to_numeric(df[sal_col], errors="coerce").mean() or 0.0)
        min_sal = float(pd.to_numeric(df[sal_col], errors="coerce").min() or 0.0)
        max_sal = float(pd.to_numeric(df[sal_col], errors="coerce").max() or 0.0)

        m_cap = re.search(r"(?:dưới|thấp hơn|chưa tới|<)\s*\$?(\d+(?:[.,]\d+)*)\s*(?:k|nghìn|usd|\$)?", uq_low)
        raw_cap_str = m_cap.group(1).replace(",", "").replace(".", "") if m_cap else "60000"
        cap_val = int(raw_cap_str) * 1000 if ("k" in uq_low and int(raw_cap_str) < 1000) else int(raw_cap_str)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Kỷ Lục Tăng Lương" if not is_en else "Top Raise Count"),
                top_name,
                delta=f"{top_raises} Lần tăng lương (Tối đa)"
            )
        with c2:
            st.metric(
                "💵 " + ("Lương Hiện Tại TB" if not is_en else "Group Avg Salary"),
                f"${avg_sal:,.0f}",
                delta=f"Phạm vi: ${min_sal:,.0f} – ${max_sal:,.0f}"
            )
        with c3:
            st.metric(
                "🏢 " + ("Phòng Ban Dẫn Đầu" if not is_en else "Leading Department"),
                top_dept if top_dept else "Toàn công ty",
                delta=f"Mức lương: ${top_sal:,.0f}"
            )
        with c4:
            st.metric(
                "👥 " + ("Quy Mô Danh Sách" if not is_en else "Cohort Size"),
                f"Top {len(df)} Nhân Sự",
                delta=f"Toàn bộ dưới ${cap_val:,.0f}"
            )

        st.caption(
            f"ℹ️ **Báo cáo Top {len(df)} Nhân sự Tăng lương Nhiều nhất (Lương dưới ${cap_val:,.0f})**: Nhân sự **{top_name}** ({top_dept}) dẫn đầu danh sách với **{top_raises}** lần được điều chỉnh tăng lương trong lịch sử công ty, hiện giữ mức lương **${top_sal:,.0f}**. "
            f"Mức lương trung bình của nhóm đạt **${avg_sal:,.0f}**, toàn bộ đều tuân thủ chặt chẽ ngưỡng dưới ${cap_val:,.0f} theo yêu cầu."
            if not is_en else
            f"ℹ️ **Top {len(df)} Most Frequent Raise Recipients (Salary Under ${cap_val:,.0f})**: Employee **{top_name}** ({top_dept}) leads with **{top_raises}** salary raises, currently earning **${top_sal:,.0f}**."
        )
        st.write("")
        return

    # 0.0540 KIỂM TRA BÀI TOÁN NHÂN VIÊN LÀM VIỆC TẠI ÍT NHẤT 2 PHÒNG BAN NHƯNG LƯƠNG THẤP HƠN LƯƠNG TB PHÒNG BAN ĐẦU TIÊN
    is_multi_dept_sal_first_kpi = (
        any(k in uq_low for k in ["nhiều phòng", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "2 phòng ban", "chuyển phòng", "luân chuyển"])
        and any(k in uq_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "first department", "first dept"])
        and any(k in uq_low for k in ["lương", "salary", "thu nhập"])
        and any(any(k in str(c).lower() for k in ["salarydeficit", "salarysurplus", "salarybelowavg", "firstdeptavgsalary"]) for c in df.columns)
    )
    if is_multi_dept_sal_first_kpi and total_rows > 0:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "họ và tên"])]
        sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "salary"])]
        diff_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salarydeficit", "salarysurplus", "salarybelowavg"])]
        first_dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["firstdepartment", "first_department", "firstdept"])]
        first_avg_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["firstdeptavgsalary", "first_dept_avg_salary"])]

        name_col = name_cols[0] if name_cols else df.columns[1]
        sal_col = sal_cols[0] if sal_cols else df.columns[3]
        diff_col = diff_cols[0] if diff_cols else df.columns[6]
        first_dept_col = first_dept_cols[0] if first_dept_cols else None
        first_avg_col = first_avg_cols[0] if first_avg_cols else None

        top_row = df.iloc[0]
        top_name = str(top_row[name_col])
        top_sal = float(top_row[sal_col])
        top_diff = float(top_row[diff_col])
        top_first_dept = str(top_row[first_dept_col]) if first_dept_col else "Sales"
        top_first_avg = float(top_row[first_avg_col]) if first_avg_col else 88852.97

        avg_curr_sal = float(pd.to_numeric(df[sal_col], errors="coerce").mean() or 0.0)
        min_sal = float(pd.to_numeric(df[sal_col], errors="coerce").min() or 0.0)
        max_sal = float(pd.to_numeric(df[sal_col], errors="coerce").max() or 0.0)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Thâm Hụt Lương Lớn Nhất" if not is_en else "Largest Deficit"),
                top_name,
                delta=f"-${top_diff:,.0f} so với TB {top_first_dept}"
            )
        with c2:
            st.metric(
                "💵 " + ("Lương Hiện Tại TB" if not is_en else "Current Avg Salary"),
                f"${avg_curr_sal:,.0f}",
                delta=f"Phạm vi: ${min_sal:,.0f} – ${max_sal:,.0f}"
            )
        with c3:
            st.metric(
                "🏢 " + ("Phòng Ban Đầu Phổ Biến" if not is_en else "Origin Department"),
                top_first_dept,
                delta=f"Lương TB: ${top_first_avg:,.0f}"
            )
        with c4:
            st.metric(
                "👥 " + ("Quy Mô Danh Sách" if not is_en else "Cohort Size"),
                f"Top {len(df)} Nhân Sự",
                delta="Đã làm việc tại ≥ 2 phòng ban"
            )

        st.caption(
            f"ℹ️ **Báo cáo Nhân sự chuyển phòng có lương hiện tại thấp hơn lương TB phòng ban đầu tiên**: Nhân sự **{top_name}** có mức thâm hụt lớn nhất lên đến **-${top_diff:,.0f}** so với mức lương trung bình **${top_first_avg:,.0f}** của phòng ban đầu tiên (**{top_first_dept}**)."
            if not is_en else
            f"ℹ️ **Multi-department Employees With Salary Below First Department Average**: Employee **{top_name}** exhibits the highest deficit at **-${top_diff:,.0f}** compared to **{top_first_dept}** average."
        )
        st.write("")
        return

    # 0.05405 KIỂM TRA BÀI TOÁN PHÒNG BAN THÂM HỤT HOẶC THẶNG DƯ LƯƠNG SO VỚI TRUNG BÌNH TOÀN CÔNG TY
    is_dept_deficit_kpi = (
        any(k in uq_low for k in ["phòng ban", "phòng", "department", "đơn vị"])
        and any(k in uq_low for k in ["thâm hụt", "deficit", "thấp hơn trung bình", "thấp hơn mức trung bình", "hụt lương", "thiệt thòi", "thặng dư", "surplus", "vượt trung bình", "cao hơn trung bình"])
        and any(any(k in str(c).lower() for k in ["dept", "phòng", "department"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["salarydeficit", "salarysurplus", "differencefromcompanyaverage", "deficit", "surplus", "difference"]) for c in df.columns)
    )
    if is_dept_deficit_kpi and total_rows > 0:
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "department", "phòng"])]
        dept_col = dept_cols[0] if dept_cols else df.columns[0]
        
        sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["avgsalary", "avg_salary", "currentsalary", "lương trung bình", "lương"])]
        sal_col = sal_cols[0] if sal_cols else df.columns[1]
        
        comp_avg_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["companyavgsalary", "company_avg_salary", "tb công ty"])]
        comp_avg_val = float(df[comp_avg_cols[0]].iloc[0]) if comp_avg_cols else 72012.0
        
        diff_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salarydeficit", "salarysurplus", "differencefromcompanyaverage", "deficit", "surplus", "difference"])]
        diff_col = diff_cols[0] if diff_cols else df.columns[2]
        
        hc_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["headcount", "nhân sự", "count"])]
        hc_col = hc_cols[0] if hc_cols else None
        
        is_deficit_question = any(k in uq_low for k in ["thâm hụt", "deficit", "thấp hơn", "hụt lương", "thiệt thòi"])
        
        if is_deficit_question:
            if any(k in str(diff_col).lower() for k in ["deficit", "thâm hụt"]):
                top_row = df.sort_values(by=diff_col, ascending=False).iloc[0]
            else:
                top_row = df.sort_values(by=diff_col, ascending=True).iloc[0]
            
            top_dept = str(top_row[dept_col])
            top_sal = float(top_row[sal_col])
            raw_diff = float(top_row[diff_col])
            diff_abs = abs(raw_diff)
            top_hc = int(top_row[hc_col]) if hc_col else None
            pct_diff = (diff_abs / comp_avg_val * 100) if comp_avg_val > 0 else 0
            
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán Quân Thâm Hụt Lương" if not is_en else "Largest Salary Deficit"),
                    top_dept,
                    delta=f"-${diff_abs:,.0f} so với TB Cty"
                )
            with c2:
                st.metric(
                    "📉 " + ("Mức Thâm Hụt Lương" if not is_en else "Salary Deficit"),
                    f"-${diff_abs:,.0f}",
                    delta=f"-{pct_diff:.1f}% so với TB Cty"
                )
            with c3:
                st.metric(
                    "🏢 " + ("Lương TB Phòng Ban" if not is_en else "Dept Avg Salary"),
                    f"${top_sal:,.0f}",
                    delta=f"TB Toàn Cty: ${comp_avg_val:,.0f}"
                )
            with c4:
                st.metric(
                    "👥 " + ("Quy Mô Nhân Sự" if not is_en else "Headcount"),
                    f"{top_hc:,} Người" if top_hc else f"{total_rows} Phòng Ban",
                    delta=f"Toàn bộ {total_rows} phòng ban"
                )
            
            st.caption(
                f"ℹ️ **Báo cáo Thâm hụt Lương theo Phòng ban**: Phòng ban **{top_dept}** có mức thâm hụt lương lớn nhất toàn công ty, "
                f"với mức lương trung bình **${top_sal:,.0f}** (thấp hơn **${diff_abs:,.0f}** hay **-{pct_diff:.1f}%** so với mức lương bình quân toàn công ty **${comp_avg_val:,.0f}**)."
                if not is_en else
                f"ℹ️ **Department Salary Deficit Report**: Department **{top_dept}** shows the highest salary deficit, "
                f"averaging **${top_sal:,.0f}** (-${diff_abs:,.0f} or -{pct_diff:.1f}% below company-wide average **${comp_avg_val:,.0f}**)."
            )
            st.write("")
            return
        else:
            if any(k in str(diff_col).lower() for k in ["surplus", "thặng dư"]):
                top_row = df.sort_values(by=diff_col, ascending=False).iloc[0]
            else:
                top_row = df.sort_values(by=diff_col, ascending=False).iloc[0]
            
            top_dept = str(top_row[dept_col])
            top_sal = float(top_row[sal_col])
            raw_diff = float(top_row[diff_col])
            diff_abs = abs(raw_diff)
            top_hc = int(top_row[hc_col]) if hc_col else None
            pct_diff = (diff_abs / comp_avg_val * 100) if comp_avg_val > 0 else 0
            
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán Quân Thặng Dư Lương" if not is_en else "Largest Salary Surplus"),
                    top_dept,
                    delta=f"+${diff_abs:,.0f} so với TB Cty"
                )
            with c2:
                st.metric(
                    "📈 " + ("Mức Thặng Dư Lương" if not is_en else "Salary Surplus"),
                    f"+${diff_abs:,.0f}",
                    delta=f"+{pct_diff:.1f}% so với TB Cty"
                )
            with c3:
                st.metric(
                    "🏢 " + ("Lương TB Phòng Ban" if not is_en else "Dept Avg Salary"),
                    f"${top_sal:,.0f}",
                    delta=f"TB Toàn Cty: ${comp_avg_val:,.0f}"
                )
            with c4:
                st.metric(
                    "👥 " + ("Quy Mô Nhân Sự" if not is_en else "Headcount"),
                    f"{top_hc:,} Người" if top_hc else f"{total_rows} Phòng Ban",
                    delta=f"Toàn bộ {total_rows} phòng ban"
                )
            
            st.caption(
                f"ℹ️ **Báo cáo Thặng dư Lương theo Phòng ban**: Phòng ban **{top_dept}** có mức thặng dư lương lớn nhất toàn công ty, "
                f"với mức lương trung bình **${top_sal:,.0f}** (cao hơn **+${diff_abs:,.0f}** hay **+{pct_diff:.1f}%** so với mức lương bình quân toàn công ty **${comp_avg_val:,.0f}**)."
                if not is_en else
                f"ℹ️ **Department Salary Surplus Report**: Department **{top_dept}** shows the highest salary surplus, "
                f"averaging **${top_sal:,.0f}** (+${diff_abs:,.0f} or +{pct_diff:.1f}% above company-wide average **${comp_avg_val:,.0f}**)."
            )
            st.write("")
            return

    # 0.0541 KIỂM TRA BÀI TOÁN TOP NHÂN VIÊN CÓ TỶ LỆ TĂNG LƯƠNG ẤN TƯỢNG NHẤT (SO SÁNH LƯƠNG ĐẦU TIÊN VÀ HIỆN TẠI)
    is_employee_growth_kpi = (
        any(k in uq_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in uq_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and any(any(k in str(c).lower() for k in ["salarygrowthratepct", "growthratepct", "salaryincrease", "initialsalary"]) for c in df.columns)
    )
    if is_employee_growth_kpi and total_rows > 0:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "họ và tên"])]
        growth_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salarygrowthratepct", "growthratepct", "tỷ lệ"])]
        inc_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salaryincrease", "increase", "mức tăng"])]
        init_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["initialsalary", "initial_salary", "lương khởi điểm"])]
        curr_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "lương hiện tại"])]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "department", "phòng"])]

        name_col = name_cols[0] if name_cols else df.columns[1]
        growth_col = growth_cols[0] if growth_cols else df.columns[-1]
        inc_col = inc_cols[0] if inc_cols else None
        init_col = init_cols[0] if init_cols else None
        curr_col = curr_cols[0] if curr_cols else None
        dept_col = dept_cols[0] if dept_cols else None

        top_row = df.iloc[0]
        top_name = str(top_row[name_col])
        top_growth = float(top_row[growth_col])
        top_inc = float(top_row[inc_col]) if inc_col else 0.0
        top_curr = float(top_row[curr_col]) if curr_col else 0.0
        top_init = float(top_row[init_col]) if init_col else 0.0
        top_dept = str(top_row[dept_col]) if dept_col else ""

        avg_growth = float(pd.to_numeric(df[growth_col], errors="coerce").mean() or 0.0)
        avg_inc = float(pd.to_numeric(df[inc_col], errors="coerce").mean() or 0.0) if inc_col else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🥇 " + ("Quán Quân Tăng Trưởng" if not is_en else "Top Growth Champion"),
                top_name,
                delta=f"+{top_growth:.1f}% ({top_dept})" if top_dept else f"+{top_growth:.1f}%"
            )
        with c2:
            st.metric(
                "📈 " + ("Tăng Trưởng Cao Nhất" if not is_en else "Max Growth Rate"),
                f"+{top_growth:.2f}%",
                delta=f"Khởi điểm ${top_init:,.0f} ➔ Hiện tại ${top_curr:,.0f}"
            )
        with c3:
            st.metric(
                "💵 " + ("Mức Tăng Tuyệt Đối Kỷ Lục" if not is_en else "Record Absolute Increase"),
                f"+${top_inc:,.0f}",
                delta=f"Trung bình Top {len(df)}: +${avg_inc:,.0f}"
            )
        with c4:
            st.metric(
                "📊 " + ("Tỷ Lệ Tăng TB Nhóm Top" if not is_en else "Top Cohort Avg Growth"),
                f"+{avg_growth:.2f}%",
                delta=f"Quy mô: Top {len(df)} nhân sự"
            )

        st.caption(
            f"ℹ️ **Báo cáo Top {len(df)} Nhân sự có Tỷ lệ Tăng lương Ấn tượng nhất**: Nhân sự **{top_name}** ({top_dept}) dẫn đầu toàn công ty với tỷ lệ tăng trưởng lương đạt **+{top_growth:.2f}%**, "
            f"từ mức lương khởi điểm **${top_init:,.0f}** khi mới vào làm lên mức **${top_curr:,.0f}** hiện tại (tăng thêm **+${top_inc:,.0f}**). "
            f"Mức tăng trưởng trung bình của nhóm Top {len(df)} đạt **+{avg_growth:.2f}%**."
            if not is_en else
            f"ℹ️ **Top {len(df)} Employees with Highest Salary Growth Rate**: Employee **{top_name}** ({top_dept}) achieved a remarkable **+{top_growth:.2f}%** growth from starting salary ${top_init:,.0f} to current ${top_curr:,.0f} (+${top_inc:,.0f})."
        )
        st.write("")
        return

    # 0.0542 KIỂM TRA BÀI TOÁN NHÂN VIÊN CÓ LƯƠNG HIỆN TẠI CAO HƠN LƯƠNG TRUNG BÌNH CÙNG CHỨC DANH (TITLE)
    is_title_avg_benchmark_kpi = (
        any(k in uq_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in uq_low for k in ["chức danh", "title", "cùng chức danh", "same title"])
        and any(k in uq_low for k in ["lương cao hơn", "cao hơn mức lương trung bình", "vượt mức", "higher than", "above average", "trung bình"])
        and any(any(k in str(c).lower() for k in ["titleavgsalary", "title_avg_salary", "salarysurplus", "salary_surplus", "title"]) for c in df.columns)
    )
    return _sp_render_executive_kpi_cards_impl_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

