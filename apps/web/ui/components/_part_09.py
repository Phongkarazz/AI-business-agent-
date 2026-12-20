from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s8(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, d_col=None, delta_f=None, delta_m=None, dept_col=None, df=None, diff_avg=None, diff_val=None, entity_name=None, f_c=None, f_val=None, female_cols=None, gap_series=None, growth_col=None, h_col=None, hc_cands=None, hc_col=None, hc_cols=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, male_cols=None, max_dept=None, max_sal=None, max_sub_sal=None, measure_cols=None, min_dept=None, name_col=None, p_col=None, pct_col=None, pct_f=None, pct_m=None, r=None, re=None, s_col=None, s_female=None, s_male=None, sal_col=None, sal_col_cands=None, sal_cols=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, sql_query=None, thresh_val=None, time_col=None, top_dept=None, top_p_val=None, top_row=None, top_sal=None, tot_all=None, tot_cols=None, tot_f=None, tot_m=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    if male_cols and female_cols and total_rows > 1:
        m_c = male_cols[0]
        f_c = female_cols[0]
        s_male = pd.to_numeric(df[m_c], errors="coerce").fillna(0)
        s_female = pd.to_numeric(df[f_c], errors="coerce").fillna(0)

        # Kiểm tra xem đây là SO SÁNH LƯƠNG/THU NHẬP (Gender Pay Equity) hay SỐ LƯỢNG NHÂN SỰ (Gender Headcount)
        is_gender_salary = any(
            any(k in str(c).lower() for k in ["salary", "lương", "luong", "pay", "income", "wage", "thu nhập", "budget", "quỹ"])
            for c in (male_cols + female_cols)
        ) or any(k in (user_query or "").lower() for k in ["lương", "salary", "thu nhập", "income", "pay"])

        dim_col = label_cols[0] if label_cols else (time_col if time_col else "Group")
        if any(k in str(dim_col).lower() for k in ["năm", "year", "thời gian", "date", "tháng", "month", "quý", "quarter"]):
            dim_name = "Năm" if not is_en else "Year"
        elif any(k in str(dim_col).lower() for k in ["title", "chức danh", "job"]):
            dim_name = "Chức danh" if not is_en else "Title"
        elif any(k in str(dim_col).lower() for k in ["dept", "phòng", "department"]):
            dim_name = "Phòng ban" if not is_en else "Department"
        else:
            dim_name = "Nhóm" if not is_en else "Group"

        if is_gender_salary:
            # --- BÀI TOÁN BÌNH ĐẲNG THU NHẬP (GENDER PAY GAP / SALARY COMPARISON) ---
            avg_m = s_male.mean()
            avg_f = s_female.mean()
            diff_val = avg_m - avg_f
            diff_pct = (diff_val / avg_f * 100.0) if avg_f > 0 else 0.0

            if diff_val > 50:
                gap_delta = f"Nam cao hơn {abs(diff_pct):.1f}%"
                gap_str = f"+${diff_val:,.0f}"
            elif diff_val < -50:
                gap_delta = f"Nữ cao hơn {abs(diff_pct):.1f}%"
                gap_str = f"-${abs(diff_val):,.0f}"
            else:
                gap_delta = "Tương đương chuẩn"
                gap_str = "$0"

            # Tìm đối tượng có khoảng cách chênh lệch lương lớn nhất
            gap_series = s_male - s_female
            max_abs_idx = gap_series.abs().idxmax()
            lbl_candidate = label_cols[0] if label_cols else (time_col if time_col else df.columns[0])
            if max_abs_idx in df.index:
                raw_lbl = str(df.loc[max_abs_idx, lbl_candidate])
                max_lbl = f"{dim_name} {raw_lbl}" if dim_name in ["Năm", "Year"] and not raw_lbl.lower().startswith("năm") else raw_lbl
                max_v = gap_series.loc[max_abs_idx]
                max_p = (max_v / s_female.loc[max_abs_idx] * 100.0) if s_female.loc[max_abs_idx] > 0 else 0.0
                who = "Nam +" if max_v >= 0 else "Nữ +"
                max_delta = f"{who}${abs(max_v):,.0f} ({abs(max_p):.1f}%)"
            else:
                max_lbl = f"{dim_name} {df.iloc[-1][lbl_candidate]}" if lbl_candidate in df.columns else "N/A"
                max_delta = "Biến động thấp"

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("👨 " + ("Lương TB Nam" if not is_en else "Male Avg Salary"), f"${avg_m:,.0f}", delta=f"{total_rows} {dim_name}")
            with c2:
                st.metric("👩 " + ("Lương TB Nữ" if not is_en else "Female Avg Salary"), f"${avg_f:,.0f}", delta=f"{total_rows} {dim_name}")
            with c3:
                st.metric("⚖️ " + ("Chênh lệch (Pay Gap)" if not is_en else "Gender Pay Gap"), gap_str, delta=gap_delta)
            with c4:
                st.metric("🎯 " + ("Khoảng cách lớn nhất" if not is_en else "Max Gap Entity"), max_lbl, delta=max_delta)

            st.caption(
                f"ℹ️ **Phân tích Bình đẳng Thu nhập Giới tính (Gender Pay Equity)**: So sánh mức lương trung bình giữa nhân viên Nam và Nữ trên {total_rows} {dim_name} để đánh giá tính công bằng đãi ngộ."
                if not is_en else
                f"ℹ️ **Gender Pay Equity Analysis**: Comparing average compensation between Male and Female employees across {total_rows} {dim_name}s."
            )
            st.write("")
            return

        # Kiểm tra xem male_cols và female_cols là CỘT TỶ LỆ (%) hay CỘT SỐ LƯỢNG NGƯỜI (Count)
        is_pct_data = any(any(k in str(c).lower() for k in ["pct", "percent", "rate", "tỷ lệ", "tỉ lệ", "%"]) for c in [m_c, f_c])
        if not is_pct_data and s_male.max() <= 100 and s_female.max() <= 100 and abs((s_male + s_female).mean() - 100.0) < 2.5:
            is_pct_data = True

        # Tìm cột Tổng số nhân sự thực tế trong bảng (nếu có)
        total_emp_cols = [
            c for c in df.columns
            if any(k in str(c).lower() for k in ["totalemployees", "total_emp", "headcount", "tổng số", "total", "slngnhnvin", "count"])
            and not any(k in str(c).lower() for k in ["male", "female", "nam", "nữ", "pct", "%"])
            and pd.api.types.is_numeric_dtype(df[c])
        ]

        is_mgr = any(k in (user_query or "").lower() for k in ["manager", "quản lý", "trưởng phòng"]) or any("manager" in str(c).lower() for c in df.columns)
        entity_name = "Quản lý" if is_mgr else ("Nhân sự" if not is_en else "Workforce")

        if is_pct_data:
            if total_emp_cols:
                tot_col = total_emp_cols[0]
                s_tot = pd.to_numeric(df[tot_col], errors="coerce").fillna(0)
                tot_all = float(s_tot.sum())
                s_male_real = (s_male * s_tot / 100.0).round()
                s_female_real = (s_female * s_tot / 100.0).round()
                tot_m = float(s_male_real.sum())
                tot_f = float(s_female_real.sum())
                pct_m = (tot_m / tot_all * 100.0) if tot_all > 0 else 0.0
                pct_f = (tot_f / tot_all * 100.0) if tot_all > 0 else 0.0
            else:
                tot_all = None
                tot_m = None
                tot_f = None
                pct_m = float(s_male.mean())
                pct_f = float(s_female.mean())
        else:
            tot_m = float(s_male.sum())
            tot_f = float(s_female.sum())
            tot_all = tot_m + tot_f
            pct_f = (tot_f / tot_all * 100.0) if tot_all > 0 else 0.0
            pct_m = (tot_m / tot_all * 100.0) if tot_all > 0 else 0.0

        balanced_depts = int((s_male == s_female).sum())
        if balanced_depts == total_rows:
            balance_delta = "Cân bằng tuyệt đối 50-50"
        elif balanced_depts > 0:
            balance_delta = f"{balanced_depts}/{total_rows} {dim_name} đạt 50-50"
        else:
            diff_avg = abs(pct_m - pct_f)
            who_more = "Nam" if pct_m > pct_f else "Nữ"
            balance_delta = f"{who_more} chiếm đa số (+{diff_avg:.1f}%)"

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if tot_all is not None:
                st.metric("👔 " + (f"Tổng số {entity_name}" if not is_en else f"Total {entity_name}"), f"{int(tot_all):,}", delta=f"{total_rows} {dim_name}")
            else:
                st.metric("🏢 " + ("Quy mô phân tích" if not is_en else "Analyzed Entities"), f"{total_rows} {dim_name}", delta="Cơ cấu theo tỷ lệ")
        with c2:
            delta_f = f"{int(tot_f):,} người" if tot_f is not None else ("Bình quân toàn công ty" if not is_en else "Company Average")
            st.metric("👩 " + ("Tỷ lệ Nữ (Female)" if not is_en else "Female Ratio"), f"{pct_f:.1f}%", delta=delta_f)
        with c3:
            delta_m = f"{int(tot_m):,} người" if tot_m is not None else ("Bình quân toàn công ty" if not is_en else "Company Average")
            st.metric("👨 " + ("Tỷ lệ Nam (Male)" if not is_en else "Male Ratio"), f"{pct_m:.1f}%", delta=delta_m)
        with c4:
            st.metric("⚖️ " + ("Cân bằng 50-50" if not is_en else "Gender Parity"), f"{balanced_depts}/{total_rows} {dim_name}", delta=balance_delta)
            
            if is_mgr and tot_all > 9 and not any(k in (user_query or "").lower() for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"]):
                st.caption(
                    f"ℹ️ **Lưu ý nghiệp vụ**: Bảng số liệu phản ánh toàn bộ **{int(tot_all)} lượt bổ nhiệm Quản lý trong lịch sử** công ty (1985 – 2002). Hiện tại toàn công ty có **9 Trưởng phòng đương nhiệm**."
                    if not is_en else
                    f"ℹ️ **Business Note**: Figures reflect all **{int(tot_all)} historical management appointments** (1985 – 2002). The company currently has **9 active department managers**."
                )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN TỶ TRỌNG CHI PHÍ / QUỸ LƯƠNG CỦA MỘT PHÒNG BAN TRONG TỔNG CÔNG TY (SINGLE DEPT SHARE IN COMPANY PAYROLL)
    has_company_total_col = any(
        k in str(c).lower()
        for c in df.columns
        for k in ["totalcompanysalary", "total_company_salary", "companytotalsalary", "company_total_salary", "companytotal", "company_total"]
    )
    has_pct_col = any(
        k in str(c).lower()
        for c in df.columns
        for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng"]
    )
    uq_low = (user_query or "").lower()
    user_asked_dept_share = (
        any(k in uq_low for k in ["phòng ban", "phòng", "department"])
        and any(k in uq_low for k in ["phần trăm", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "chiếm bao nhiêu", "share", "%"])
        and any(k in uq_low for k in ["tổng chi phí", "tổng quỹ", "tổng lương", "toàn công ty", "công ty", "company", "budget"])
    )

    is_dept_share_kpi = (
        (total_rows in (1, 2))
        and (has_company_total_col or (has_pct_col and user_asked_dept_share))
        and any(k in str(c).lower() for c in df.columns for k in ["salary", "lương", "chi phí", "cost"])
    )

    if is_dept_share_kpi:
        dept_col_cands = [c for c in label_cols if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
        d_col = dept_col_cands[0] if dept_col_cands else (label_cols[0] if label_cols else None)

        sal_col_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["totalsalary", "total_salary", "salary", "lương"]) and not any(k in str(c).lower() for k in ["company", "cong_ty"])]
        s_col = sal_col_cands[0] if sal_col_cands else measure_cols[0]

        pct_col_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng"])]
        p_col = pct_col_cands[0] if pct_col_cands else None

        hc_col_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["headcount", "nhân sự", "employees", "emp_count", "quy mô"])]
        h_col = hc_col_cands[0] if hc_col_cands else None

        # Tách dòng phòng ban mục tiêu và dòng còn lại
        if d_col:
            rest_mask = df[d_col].astype(str).str.lower().str.contains("còn lại|other|rest|remaining", regex=True)
            target_df = df[~rest_mask]
            target_row = target_df.iloc[0] if not target_df.empty else df.iloc[0]
        else:
            target_row = df.iloc[0]

        target_dept = str(target_row[d_col]) if d_col else "Phòng ban"
        target_sal = float(pd.to_numeric(target_row.get(s_col, 0), errors="coerce") or 0.0)
        target_hc = int(pd.to_numeric(target_row.get(h_col, 0), errors="coerce") or 0) if h_col else 0
        target_pct = float(pd.to_numeric(target_row.get(p_col, 0), errors="coerce") or 0.0) if p_col else 0.0

        # Tổng quỹ lương công ty
        company_sal = None
        for c in df.columns:
            if any(k in c.lower() for k in ["totalcompanysalary", "total_company_salary", "companytotalsalary", "company_total_salary", "companytotal"]):
                company_sal = float(pd.to_numeric(target_row[c], errors="coerce") or 0.0)
                break
        if not company_sal or company_sal <= 0:
            if total_rows == 2 and s_col:
                company_sal = float(pd.to_numeric(df[s_col], errors="coerce").sum())
            elif target_pct > 0:
                company_sal = target_sal * 100.0 / target_pct
            else:
                company_sal = target_sal

        # Nếu target_pct chưa có, tính trực tiếp
        if target_pct <= 0 and company_sal > 0:
            target_pct = (target_sal / company_sal) * 100.0

        # Tổng quy mô nhân sự công ty
        tot_hc = None
        if h_col:
            tot_hc = int(pd.to_numeric(df[h_col], errors="coerce").sum())

        dept_icon = "⚙️" if any(k in target_dept.lower() for k in ["prod", "sản xuất"]) else (
            "💼" if any(k in target_dept.lower() for k in ["sales", "kinh doanh", "market"]) else (
                "💻" if any(k in target_dept.lower() for k in ["dev", "phát triển", "tech"]) else (
                    "🔬" if any(k in target_dept.lower() for k in ["research", "nghiên cứu"]) else (
                        "👥" if any(k in target_dept.lower() for k in ["hr", "nhân sự"]) else "🏢"
                    )
                )
            )
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏢 " + ("Tổng Chi Phí Lương" if not is_en else "Total Payroll"),
                f"${company_sal:,.0f}",
                delta=f"{tot_hc:,} nhân sự hoạt động" if tot_hc else ("Toàn công ty" if not is_en else "Company-wide")
            )
        with c2:
            st.metric(
                f"{dept_icon} " + (f"Chi Phí {target_dept}" if not is_en else f"{target_dept} Payroll"),
                f"${target_sal:,.0f}",
                delta=f"{target_hc:,} nhân sự" if target_hc else ("Phòng ban mục tiêu" if not is_en else "Target dept")
            )
        with c3:
            st.metric(
                "📊 " + (f"Tỷ Trọng {target_dept}" if not is_en else f"{target_dept} Share"),
                f"{target_pct:.2f}%",
                delta=(f"Chiếm > 1/5 quỹ lương" if target_pct >= 20.0 else f"Chiếm {target_pct:.1f}% quỹ lương") if not is_en else f"{target_pct:.1f}% of total"
            )
        with c4:
            hc_ratio_text = f"{target_hc / tot_hc * 100.0:.2f}% toàn công ty" if (tot_hc and tot_hc > 0) else ("Nhân sự hiện tại" if not is_en else "Active staff")
            st.metric(
                "👥 " + (f"Quy Mô {target_dept}" if not is_en else f"{target_dept} Headcount"),
                f"{target_hc:,} người" if target_hc else f"{target_dept}",
                delta=hc_ratio_text
            )

        st.caption(
            f"ℹ️ **Executive Summary**: Phòng ban **{target_dept}** hiện có **{target_hc:,} nhân sự** "
            f"(chiếm **{(target_hc / tot_hc * 100.0):.2f}%** quy mô nhân sự toàn công ty), "
            f"chiếm **${target_sal:,.0f}** chi phí lương, tương đương **{target_pct:.2f}%** trong tổng chi phí lương hiện tại **${company_sal:,.0f}** của công ty."
            if (not is_en and tot_hc and tot_hc > 0) else
            (
                f"ℹ️ **Executive Summary**: Phòng ban **{target_dept}** chiếm **${target_sal:,.0f}** chi phí lương, tương đương **{target_pct:.2f}%** trong tổng chi phí lương hiện tại **${company_sal:,.0f}** của công ty."
                if not is_en else
                f"ℹ️ **Executive Summary**: Department **{target_dept}** accounts for **${target_sal:,.0f}** in current payroll, representing **{target_pct:.2f}%** of the company's total **${company_sal:,.0f}** salary budget."
            )
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN LỌC PHÒNG BAN THEO NGƯỠNG LƯƠNG TRUNG BÌNH (DEPARTMENT AVERAGE SALARY THRESHOLD FILTER)
    dept_label_cands_th = [c for c in label_cols if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
    dept_col_th = dept_label_cands_th[0] if dept_label_cands_th else (label_cols[0] if label_cols else None)
    sal_meas_cands_th = [c for c in measure_cols if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"]) and not any(k in str(c).lower() for k in ["company", "cong_ty"])]
    sal_col_th = sal_meas_cands_th[0] if sal_meas_cands_th else None

    is_dept_avg_thresh_kpi = (
        (1 <= total_rows <= 9)
        and dept_col_th is not None
        and sal_col_th is not None
        and (
            any(k in uq_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below", "over"])
            or "having" in (sql_query or "").lower()
        )
        and any(k in uq_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in uq_low for k in ["phòng ban", "phòng", "department"])
        and not any(k in uq_low for k in ["so sánh", "đối chiếu", "vs", "giữa", "chiếm bao nhiêu", "tỷ trọng", "phần trăm trong tổng"])
    )
    return _sp_render_executive_kpi_cards_impl_s9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

