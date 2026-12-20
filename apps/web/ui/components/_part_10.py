from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s9(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, dept_col=None, dept_col_th=None, df=None, diff_pct=None, diff_val=None, dim_col=None, entity_name=None, f_val=None, growth_col=None, hc_cands=None, hc_col=None, hc_col_cands=None, hc_cols=None, is_dept_avg_thresh_kpi=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_dept=None, max_p=None, max_sal=None, max_sub_sal=None, max_v=None, measure_cols=None, min_dept=None, name_col=None, p_col=None, pct_col=None, r=None, re=None, sal_col=None, sal_col_th=None, sal_cols=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, sql_query=None, thresh_val=None, time_col=None, top_dept=None, top_p_val=None, top_row=None, top_sal=None, tot_col=None, tot_cols=None, tot_hc=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    if is_dept_avg_thresh_kpi:
        top_row = df.iloc[0]
        top_dept = str(top_row[dept_col_th])
        top_sal = float(pd.to_numeric(top_row[sal_col_th], errors="coerce") or 0.0)

        hc_col_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["headcount", "nhân sự", "employees", "emp_count", "quy mô"])]
        hc_c = hc_col_cands[0] if hc_col_cands else None
        tot_hc = int(pd.to_numeric(df[hc_c], errors="coerce").sum()) if hc_c else 0
        group_avg_sal = float(pd.to_numeric(df[sal_col_th], errors="coerce").mean() or 0.0)

        # Trích xuất ngưỡng
        thresh_val = 70000
        thresh_match = re.search(r'[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(?:k|nghìn|ngàn|usd|\$))?', uq_low)
        if thresh_match:
            raw_t = thresh_match.group(1).replace(",", "").replace(".", "")
            try:
                val_t = float(raw_t)
                if val_t < 1000 and any(k in uq_low for k in ["k", "nghìn", "ngàn"]):
                    val_t *= 1000
                thresh_val = int(val_t)
            except Exception:
                pass
        is_less = any(k in uq_low for k in ["dưới", "thấp hơn", "nhỏ hơn", "<", "<=", "below", "less than", "under"])

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏢 " + ("Phòng Ban Đạt Chuẩn" if not is_en else "Qualifying Depts"),
                f"{total_rows}/9 " + ("phòng ban" if not is_en else "depts"),
                delta=f"{total_rows / 9.0 * 100.0:.1f}% toàn công ty" if not is_en else f"{total_rows / 9.0 * 100.0:.1f}% of total"
            )
        with c2:
            st.metric(
                "🏆 " + (f"Lương Cao Nhất ({top_dept})" if not is_en else f"Top Dept ({top_dept})"),
                f"${top_sal:,.0f}",
                delta="Phòng ban dẫn đầu" if not is_en else "Top department"
            )
        with c3:
            diff_thresh = group_avg_sal - thresh_val
            diff_sign = "+" if diff_thresh >= 0 else "-"
            st.metric(
                "💵 " + ("Lương TB Nhóm Này" if not is_en else "Group Avg Salary"),
                f"${group_avg_sal:,.0f}",
                delta=f"{diff_sign}${abs(diff_thresh):,.0f} so với ngưỡng" if not is_en else f"{diff_sign}${abs(diff_thresh):,.0f} vs threshold"
            )
        with c4:
            st.metric(
                "👥 " + ("Tổng Quy Mô Nhóm" if not is_en else "Total Group Staff"),
                f"{tot_hc:,} người" if tot_hc else f"{total_rows} phòng",
                delta=f"{tot_hc / 240124.0 * 100.0:.1f}% toàn công ty" if tot_hc else ("Nhân sự hiện tại" if not is_en else "Active staff")
            )

        dept_names_str = ", ".join(str(d) for d in df[dept_col_th])
        st.caption(
            f"ℹ️ **Executive Summary**: Hiện có **{total_rows} phòng ban** (**{dept_names_str}**) có mức lương trung bình hiện tại "
            f"{'dưới' if is_less else 'vượt'} ngưỡng **${thresh_val:,.0f}**, dẫn đầu là **{top_dept}** (${top_sal:,.0f}/năm). "
            f"Nhóm này hiện có **{tot_hc:,} nhân sự** (chiếm **{tot_hc / 240124.0 * 100.0:.2f}%** quy mô toàn công ty) "
            f"với mức thu nhập bình quân **${group_avg_sal:,.0f}**."
            if (not is_en and tot_hc > 0) else
            (
                f"ℹ️ **Executive Summary**: Currently **{total_rows} departments** (**{dept_names_str}**) have average salary "
                f"{'below' if is_less else 'exceeding'} **${thresh_val:,.0f}**, led by **{top_dept}** (${top_sal:,.0f}/yr). "
                f"This segment employs **{tot_hc:,} personnel** (**{tot_hc / 240124.0 * 100.0:.2f}%** of company workforce) "
                f"with an average compensation of **${group_avg_sal:,.0f}**."
            )
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN SO SÁNH TRỰC TIẾP 2 ĐỐI TƯỢNG (VD: 2 PHÒNG BAN, 2 GIỚI TÍNH, 2 THỊ TRƯỜNG, 2 TEAM...)
    has_individual_person = any(any(k in str(c).lower() for k in ["emp_no", "fullname", "full_name", "họ và tên", "tên nhân viên", "mã nv", "first_name", "last_name", "employee_name", "salesperson"]) for c in df.columns)
    dept_label_cands = [c for c in label_cols if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
    dept_col = dept_label_cands[0] if dept_label_cands else (label_cols[0] if label_cols else None)
    sal_meas_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập", "payroll", "sales", "doanh số", "amount", "budget"])]
    sal_col = sal_meas_cands[0] if sal_meas_cands else None

    uq_low_comp = (user_query or "").lower()
    is_two_dept_salary_comp = (
        total_rows == 2
        and not has_individual_person
        and dept_col is not None
        and sal_col is not None
        and str(df[dept_col].iloc[0]).strip().lower() != str(df[dept_col].iloc[1]).strip().lower()
        and not any(k in uq_low_comp for k in ["khối", "nhóm khối", "bảng nhóm", "group of departments"])
        and (
            any(k in uq_low_comp for k in ["so sánh", "đối chiếu", "chênh lệch", "vs", "compare", "giữa"])
            or any(any(k in str(c).lower() for k in ["diff", "difference", "chênh lệch"]) for c in df.columns)
            or any(k in str(dept_col).lower() for k in ["dept", "phòng", "department", "gender", "giới tính", "team", "country", "market", "category"])
            or set(df[dept_col].dropna().astype(str).str.strip().str.upper()).issubset({"M", "F", "MALE", "FEMALE", "NAM", "NỮ", "NU"})
        )
    )

    if is_two_dept_salary_comp:
        row0 = df.iloc[0]
        row1 = df.iloc[1]
        dept0 = str(row0[dept_col])
        dept1 = str(row1[dept_col])
        sal0 = float(pd.to_numeric(row0[sal_col], errors="coerce") or 0.0)
        sal1 = float(pd.to_numeric(row1[sal_col], errors="coerce") or 0.0)

        # Nhận diện loại phân loại đối tượng (Gender, Market, Team, Category, Department, etc.)
        dim_name_low = str(dept_col).lower()
        raw_vals_upper = {str(v).strip().upper() for v in df[dept_col].dropna()}
        is_gender = (
            any(k in dim_name_low for k in ["gender", "giới tính", "gioi_tinh", "sex"])
            or raw_vals_upper.issubset({"M", "F"})
            or raw_vals_upper.issubset({"MALE", "FEMALE"})
            or raw_vals_upper.issubset({"NAM", "NỮ", "NU"})
            or any(k in uq_low_comp for k in ["giới tính", "gender", "nam", "nữ", "male", "female"])
        )

        if is_gender:
            dim_type = "Giới tính" if not is_en else "Gender"
            dim_icon = "🚻"
        elif any(k in dim_name_low for k in ["country", "geo", "quốc gia", "thị trường", "market"]):
            dim_type = "Thị trường" if not is_en else "Market"
            dim_icon = "🌍"
        elif any(k in dim_name_low for k in ["team", "đội"]):
            dim_type = "Đội ngũ" if not is_en else "Team"
            dim_icon = "👥"
        elif any(k in dim_name_low for k in ["product", "sản phẩm", "category", "nhóm hàng"]):
            dim_type = "Nhóm hàng" if not is_en else "Category"
            dim_icon = "📦"
        elif any(k in dim_name_low for k in ["title", "chức danh", "job"]):
            dim_type = "Chức danh" if not is_en else "Job Title"
            dim_icon = "🎖️"
        elif any(k in dim_name_low for k in ["dept", "phòng", "department"]):
            dim_type = "Phòng ban" if not is_en else "Department"
            dim_icon = "🏢"
        else:
            dim_type = "Đối tượng" if not is_en else "Entity"
            dim_icon = "📊"

        def _format_entity_label(val: str, is_gen: bool) -> str:
            v = str(val).strip()
            if is_gen:
                if v.upper() == "M":
                    return "Nam (M)"
                if v.upper() == "F":
                    return "Nữ (F)"
                if v.lower() == "male":
                    return "Nam (Male)"
                if v.lower() == "female":
                    return "Nữ (Female)"
            return v

        hc_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["headcount", "nhân sự", "nhân viên", "emp", "quy mô", "count", "số lượng"]) and c != sal_col]
        hc_col = hc_cands[0] if hc_cands else None
        hc0 = int(pd.to_numeric(row0[hc_col], errors="coerce") or 0) if hc_col else None
        hc1 = int(pd.to_numeric(row1[hc_col], errors="coerce") or 0) if hc_col else None

        diff_val_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["salarydifference", "salary_difference", "diff", "gap", "chênh lệch"]) and not any(k in str(c).lower() for k in ["pct", "percent", "%", "tỷ lệ"])]
        diff_pct_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["differencepercentage", "difference_percentage", "diffpercent", "diff_pct", "%", "tỷ lệ"])]

        if sal0 >= sal1:
            high_dept, high_sal, high_hc = dept0, sal0, hc0
            low_dept, low_sal, low_hc = dept1, sal1, hc1
        else:
            high_dept, high_sal, high_hc = dept1, sal1, hc1
            low_dept, low_sal, low_hc = dept0, sal0, hc0

        diff_val = float(row0[diff_val_cands[0]]) if diff_val_cands else (high_sal - low_sal)
        if diff_pct_cands:
            diff_pct = float(row0[diff_pct_cands[0]])
        else:
            diff_pct = (diff_val / low_sal * 100.0) if low_sal > 0 else 0.0

        def _get_entity_icon(d_name: str, is_gen: bool) -> str:
            if is_gen:
                dl = str(d_name).lower()
                if "nam" in dl or d_name.upper() == "M" or "male" in dl:
                    return "👨"
                if "nữ" in dl or "nu" in dl or d_name.upper() == "F" or "female" in dl:
                    return "👩"
                return "🚻"
            dl = (d_name or "").lower()
            if any(k in dl for k in ["marketing", "tiếp thị"]):
                return "📢"
            if any(k in dl for k in ["sales", "kinh doanh", "bán hàng"]):
                return "💼"
            if any(k in dl for k in ["dev", "phát triển", "tech"]):
                return "💻"
            if any(k in dl for k in ["research", "nghiên cứu"]):
                return "🔬"
            if any(k in dl for k in ["finance", "tài chính"]):
                return "💰"
            if any(k in dl for k in ["prod", "sản xuất"]):
                return "⚙️"
            if any(k in dl for k in ["customer", "khách hàng", "cskh"]):
                return "🎧"
            if any(k in dl for k in ["quality", "chất lượng", "qlcl"]):
                return "🛡️"
            if any(k in dl for k in ["human", "nhân sự", "hr"]):
                return "👥"
            return dim_icon

        high_name = _format_entity_label(high_dept, is_gender)
        low_name = _format_entity_label(low_dept, is_gender)
        icon_high = _get_entity_icon(high_dept, is_gender)
        icon_low = _get_entity_icon(low_dept, is_gender)

        is_tot_sal = any(k in str(sal_col).lower() for k in ["totalsalary", "total_salary", "totalpayroll", "total_payroll", "quỹ", "quỹ lương", "tổng"])
        is_sales = any(k in str(sal_col).lower() for k in ["sales", "revenue", "doanh số", "doanh thu"])
        
        if is_tot_sal:
            metric_prefix = "Tổng Quỹ Lương" if not is_en else "Total Payroll"
        elif is_sales:
            metric_prefix = "Tổng Doanh Thu" if not is_en else "Total Revenue"
        else:
            metric_prefix = "Lương TB" if not is_en else "Avg Salary"

        delta_high = f"{high_hc:,} nhân sự" if high_hc else ("Mức cao hơn" if not is_en else "Higher")
        delta_low = f"{low_hc:,} nhân sự" if low_hc else ("Mức thấp hơn" if not is_en else "Lower")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                f"{icon_high} {metric_prefix} {high_name}",
                f"${high_sal:,.0f}",
                delta=delta_high
            )
        with c2:
            st.metric(
                f"{icon_low} {metric_prefix} {low_name}",
                f"${low_sal:,.0f}",
                delta=delta_low
            )
        with c3:
            st.metric(
                "⚖️ " + (f"Chênh lệch {metric_prefix}" if not is_en else "Difference"),
                f"+${diff_val:,.0f}",
                delta=f"{high_name} cao hơn" if not is_en else f"Higher in {high_name}"
            )
        with c4:
            st.metric(
                "📊 " + ("Tỷ lệ Chênh lệch" if not is_en else "Difference Percentage"),
                f"+{diff_pct:.2f}%",
                delta=f"Nghiêng về {high_name}" if not is_en else f"Favors {high_name}"
            )

        st.caption(
            f"ℹ️ **Đối chiếu {metric_prefix} {dim_type} {high_name} vs {low_name}**: "
            f"Nhóm {dim_type.lower()} **{high_name}** có {metric_prefix.lower()} (${high_sal:,.0f}) "
            f"cao hơn nhóm {dim_type.lower()} **{low_name}** (${low_sal:,.0f}) là **+${diff_val:,.0f} (+{diff_pct:.2f}%)**."
            if not is_en else
            f"ℹ️ **{metric_prefix} Comparison: {high_name} vs {low_name}**: "
            f"{dim_type} **{high_name}** {metric_prefix.lower()} (${high_sal:,.0f}) is higher than **{low_name}** (${low_sal:,.0f}) "
            f"by **+${diff_val:,.0f} (+{diff_pct:.2f}%)**."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN SO SÁNH KHỐI / NHÓM PHÒNG BAN (VD: KỸ THUẬT VS KINH DOANH)
    group_col_cand = [
        c for c in df.columns
        if any(k in str(c).lower() for k in ["group", "nhóm", "khối"])
        and not is_id_like(c)
    ]
    uq_low_comp = (user_query or "").lower()
    is_tech_vs_comm_query = (
        (any(k in uq_low_comp for k in ["kỹ thuật", "tech"]) and any(k in uq_low_comp for k in ["kinh doanh", "commercial", "sales"]))
        or (("development" in uq_low_comp or "research" in uq_low_comp) and ("sales" in uq_low_comp or "marketing" in uq_low_comp) and any(k in uq_low_comp for k in ["khối", "nhóm", "group"]))
    ) and any(k in uq_low_comp for k in ["so sánh", "đối chiếu", "compare", "vs"])

    is_dept_group_comp = (
        (len(group_col_cand) > 0 or is_tech_vs_comm_query)
        and any(any(k in str(c).lower() for k in ["salary", "lương", "thu nhập", "amount", "budget"]) for c in measure_cols)
        and total_rows >= 2
    )
    return _sp_render_executive_kpi_cards_impl_s10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

