from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s6(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, d_col=None, date_col=None, date_cols=None, delta_f=None, delta_m=None, dept_col=None, dept_cols=None, df=None, diff_avg=None, diff_avg_pct=None, diff_val=None, entity_name=None, gap_series=None, growth_col=None, hc_col=None, hc_cols=None, info_parts=None, is_en=None, k=None, label_cols=None, m_col=None, max_dept=None, max_gap_idx=None, max_sal=None, max_sub_sal=None, measure_cols=None, mgr_sal_cols=None, min_dept=None, min_gap_idx=None, min_sal=None, name_col=None, name_cols=None, newhire_sal_cols=None, note_text=None, p_col=None, pct_col=None, r=None, r0=None, re=None, s_col=None, sal_col=None, sal_cols=None, sales_col=None, sales_cols=None, senior_sal_cols=None, sign=None, sorted_df=None, sql_query=None, sub_sal_cols=None, t_col=None, thresh_val=None, time_col=None, top_curr=None, top_dept=None, top_init=None, top_name=None, top_p_val=None, top_row=None, top_sal=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    if senior_sal_cols and newhire_sal_cols and total_rows >= 1:
        m_senior = senior_sal_cols[0]
        m_newhire = newhire_sal_cols[0]
        s_senior = pd.to_numeric(df[m_senior], errors="coerce").fillna(0)
        s_newhire = pd.to_numeric(df[m_newhire], errors="coerce").fillna(0)

        avg_senior = float(s_senior.mean() or 0)
        avg_newhire = float(s_newhire.mean() or 0)
        diff_avg = avg_senior - avg_newhire
        diff_avg_pct = (diff_avg / avg_newhire * 100.0) if avg_newhire > 0 else 0.0

        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
        dept_col = dept_cols[0] if dept_cols else (label_cols[0] if label_cols else None)

        senior_cnt_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["seniorcount", "senior_count", "sl_ky_cuu"])]
        newhire_cnt_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["newhirecount", "newhire_count", "sl_moi_vao"])]
        total_senior_cnt = int(pd.to_numeric(df[senior_cnt_cols[0]], errors="coerce").fillna(0).sum()) if senior_cnt_cols else 0
        total_newhire_cnt = int(pd.to_numeric(df[newhire_cnt_cols[0]], errors="coerce").fillna(0).sum()) if newhire_cnt_cols else 0

        senior_higher_count = int((s_senior > s_newhire).sum())

        m_sen_y = re.search(r"(?:kỳ cựu|thâm niên|trên|hơn|>)\s*(\d+(?:\.\d+)?)\s*năm", uq_low)
        sen_yr_str = f">{m_sen_y.group(1)} năm" if m_sen_y else ">5 năm"
        m_new_y = re.search(r"(?:mới|dưới|ít hơn|<)\s*(\d+(?:\.\d+)?)\s*năm", uq_low)
        new_yr_str = f"<{m_new_y.group(1)} năm" if m_new_y else "<2 năm"

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            if total_rows == 1 and dept_col:
                dept_name_val = str(df.loc[0, dept_col])
                st.metric(
                    "🏢 " + ("Phòng Ban Khảo Sát" if not is_en else "Surveyed Department"),
                    dept_name_val,
                    delta="Đơn vị chỉ định" if not is_en else "Target Department"
                )
            else:
                st.metric(
                    "🏢 " + ("Số Phòng Ban Khảo Sát" if not is_en else "Surveyed Departments"),
                    f"{total_rows} " + ("Phòng Ban" if not is_en else "Departments"),
                    delta=f"{total_rows}/9 Đơn vị" if not is_en else f"{total_rows}/9 Units"
                )
        with c2:
            max_sen_idx = s_senior.idxmax() if not s_senior.empty else None
            max_sen_dept = str(df.loc[max_sen_idx, dept_col]) if (max_sen_idx is not None and dept_col and total_rows > 1) else ""
            delta_sen = f"Quy mô: {total_senior_cnt:,} ng" if total_senior_cnt > 0 else (f"Max: {max_sen_dept}" if max_sen_dept else f"Thâm niên {sen_yr_str}")
            st.metric(
                "🎖️ " + (f"Lương TB Kỳ Cựu ({sen_yr_str})" if not is_en else f"Avg Senior Salary ({sen_yr_str})"),
                f"${avg_senior:,.0f}",
                delta=delta_sen
            )
        with c3:
            max_new_idx = s_newhire.idxmax() if not s_newhire.empty else None
            max_new_dept = str(df.loc[max_new_idx, dept_col]) if (max_new_idx is not None and dept_col and total_rows > 1) else ""
            delta_new = f"Quy mô: {total_newhire_cnt:,} ng" if total_newhire_cnt > 0 else (f"Max: {max_new_dept}" if max_new_dept else f"Thâm niên {new_yr_str}")
            st.metric(
                "🌱 " + (f"Lương TB Mới Vào ({new_yr_str})" if not is_en else f"Avg New Hire Salary ({new_yr_str})"),
                f"${avg_newhire:,.0f}",
                delta=delta_new
            )
        with c4:
            sign = "+" if diff_avg > 0 else ""
            st.metric(
                "⚖️ " + ("Chênh Lệch Lương TB" if not is_en else "Avg Salary Premium"),
                f"{sign}${diff_avg:,.0f} ({sign}{diff_avg_pct:.1f}%)",
                delta=(f"{senior_higher_count}/{total_rows} phòng Kỳ cựu cao hơn" if total_rows > 1 else ("Kỳ cựu cao hơn" if diff_avg > 0 else "Mới vào cao hơn")) if not is_en else (f"{senior_higher_count}/{total_rows} depts Senior > New" if total_rows > 1 else ("Senior is higher" if diff_avg > 0 else "New hire is higher"))
            )

        gap_series = s_senior - s_newhire
        max_gap_idx = gap_series.idxmax() if not gap_series.empty else None
        min_gap_idx = gap_series.idxmin() if not gap_series.empty else None

        info_parts = []
        if total_rows == 1 and dept_col:
            dept_name_val = str(df.loc[0, dept_col])
            info_parts.append(f"Tại phòng **{dept_name_val}**, lương kỳ cựu ({sen_yr_str}) chênh lệch **{sign}${diff_avg:,.0f}** ({sign}{diff_avg_pct:.1f}%) so với nhân viên mới vào ({new_yr_str})")
        else:
            if max_gap_idx is not None and dept_col:
                max_dept = df.loc[max_gap_idx, dept_col]
                info_parts.append(f"Khoảng cách đãi ngộ lớn nhất tại phòng **{max_dept}** (+${gap_series.loc[max_gap_idx]:,.0f})")
            if min_gap_idx is not None and dept_col and min_gap_idx != max_gap_idx:
                min_dept = df.loc[min_gap_idx, dept_col]
                info_parts.append(f"thu hẹp nhất tại phòng **{min_dept}** (+${gap_series.loc[min_gap_idx]:,.0f})")

        note_text = " • ".join(info_parts)
        st.caption(
            f"ℹ️ **So sánh chế độ đãi ngộ theo thâm niên**: {note_text}." if not is_en else
            f"ℹ️ **Tenure Cohort Salary Analysis**: Senior employee salary premium across {total_rows} departments."
        )
        st.write("")
        return

    # 0.057 BÀI TOÁN SO SÁNH BỔ NHIỆM / THĂNG CHỨC QUẢN LÝ THEO GIỚI TÍNH TRONG N NĂM GẦN NHẤT
    is_recent_mgr_promo_query = (
        any(k in (user_query or "").lower() for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý"])
        and any(k in (user_query or "").lower() for k in ["nam", "nữ", "giới tính", "gender"])
        and any(k in (user_query or "").lower() for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"])
    )
    has_mgr_gender_cols = (
        any(any(k in str(c).lower() for k in ["malemanagers", "male_managers", "quản lý nam", "quan_ly_nam", "male"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["femalemanagers", "female_managers", "quản lý nữ", "quan_ly_nu", "female"]) for c in df.columns)
        and not any("salary" in str(c).lower() for c in df.columns)
    )

    if (is_recent_mgr_promo_query or has_mgr_gender_cols) and is_recent_mgr_promo_query and total_rows >= 1:
        male_cand = [c for c in df.columns if any(k in str(c).lower() for k in ["malemanagers", "male_managers", "quản lý nam", "quan_ly_nam", "male"]) and not any(k in str(c).lower() for k in ["pct", "percent", "%", "female"])]
        female_cand = [c for c in df.columns if any(k in str(c).lower() for k in ["femalemanagers", "female_managers", "quản lý nữ", "quan_ly_nu", "female"]) and not any(k in str(c).lower() for k in ["pct", "percent", "%"])]
        if male_cand and female_cand:
            m_c = male_cand[0]
            f_c = female_cand[0]
            s_male = pd.to_numeric(df[m_c], errors="coerce").fillna(0)
            s_female = pd.to_numeric(df[f_c], errors="coerce").fillna(0)
            tot_m = int(s_male.sum())
            tot_f = int(s_female.sum())
            tot_all = tot_m + tot_f
            pct_m = (tot_m / tot_all * 100.0) if tot_all > 0 else 0.0
            pct_f = (tot_f / tot_all * 100.0) if tot_all > 0 else 0.0

            year_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["year", "năm"])]
            dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]

            if year_cols:
                y_c = year_cols[0]
                min_y = int(df[y_c].min())
                max_y = int(df[y_c].max())
                time_span = f"Giai đoạn {min_y} – {max_y}" if min_y != max_y else f"Năm {min_y}"
            else:
                time_span = "5 năm gần nhất"

            diff_cnt = tot_m - tot_f
            who_lead = "Nam" if diff_cnt > 0 else ("Nữ" if diff_cnt < 0 else "Cân bằng")
            lead_delta = f"{who_lead} nhiều hơn {abs(diff_cnt)} người" if diff_cnt != 0 else "Cân bằng tuyệt đối 50-50"

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "👔 " + ("Tổng Bổ Nhiệm Quản Lý" if not is_en else "Total Manager Appointments"),
                    f"{tot_all} Lượt",
                    delta=time_span
                )
            with c2:
                st.metric(
                    "👨 " + ("Quản Lý Nam (Male)" if not is_en else "Male Managers"),
                    f"{tot_m} Người ({pct_m:.1f}%)",
                    delta=f"Tỷ lệ {pct_m:.1f}% toàn bộ"
                )
            with c3:
                st.metric(
                    "👩 " + ("Quản Lý Nữ (Female)" if not is_en else "Female Managers"),
                    f"{tot_f} Người ({pct_f:.1f}%)",
                    delta=f"Tỷ lệ {pct_f:.1f}% toàn bộ"
                )
            with c4:
                st.metric(
                    "⚖️ " + ("Chênh Lệch Giới Tính" if not is_en else "Gender Parity Gap"),
                    f"{who_lead} +{abs(diff_cnt)} Người" if diff_cnt != 0 else "0 Người",
                    delta=lead_delta
                )

            if year_cols:
                details = []
                for _, r in df.iterrows():
                    y_val = int(r[year_cols[0]])
                    m_val = int(r[m_c])
                    f_val = int(r[f_c])
                    details.append(f"Năm **{y_val}**: {m_val} Nam, {f_val} Nữ")
                detail_str = "; ".join(details)
                st.caption(
                    f"ℹ️ **Phân tích Bổ nhiệm Quản lý ({time_span})**: Toàn hệ thống ghi nhận **{tot_all} lượt thăng chức lên chức danh Manager** "
                    f"({tot_m} Nam - {pct_m:.1f}%, {tot_f} Nữ - {pct_f:.1f}%). Chi tiết từng đợt bổ nhiệm: {detail_str}."
                    if not is_en else
                    f"ℹ️ **Manager Appointments by Gender ({time_span})**: Total of {tot_all} promotions to Manager ({tot_m} Male - {pct_m:.1f}%, {tot_f} Female - {pct_f:.1f}%)."
                )
            elif dept_cols:
                st.caption(
                    f"ℹ️ **Phân tích Bổ nhiệm Quản lý ({time_span})**: Toàn hệ thống ghi nhận **{tot_all} lượt thăng chức lên chức danh Manager** "
                    f"({tot_m} Nam - {pct_m:.1f}%, {tot_f} Nữ - {pct_f:.1f}%) trên {total_rows} phòng ban có biến động quản lý."
                    if not is_en else
                    f"ℹ️ **Manager Appointments by Gender ({time_span})**: Total of {tot_all} promotions to Manager across {total_rows} departments."
                )
            st.write("")
            return

    # 0.058 KIỂM TRA BÀI TOÁN THỜI GIAN THĂNG CHỨC THEO PHÒNG BAN (TIME TO PROMOTION BY DEPARTMENT)
    is_promo_time_dept_q = (
        any(k in uq_low for k in ["thời gian", "bao lâu", "mấy năm", "thăng chức", "promotion", "speed", "nhanh nhất", "chậm nhất", "lâu nhất"])
        and any(k in uq_low for k in ["phòng ban", "phòng", "department", "dept", "đơn vị"])
        and any(any(k in str(c).lower() for k in ["avgyearstopromotion", "avg_years_to_promotion", "yearstopromotion", "avgdaystopromotion", "thời gian thăng chức", "promotiontime", "timetopromotion"]) for c in df.columns)
    )
    if is_promo_time_dept_q and total_rows >= 1:
        time_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["avgyearstopromotion", "avg_years_to_promotion", "yearstopromotion", "avgdaystopromotion", "thời gian thăng chức", "promotiontime", "timetopromotion", "years", "days"])]
        hc_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["promotedemployeescount", "promotedcount", "headcount", "employees", "count", "nhân sự", "nhân viên"]) and c not in time_cands]
        dept_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["department", "dept", "phòng"])]

        if time_cands and dept_cands:
            t_col = time_cands[0]
            d_col = dept_cands[0]
            h_col = hc_cands[0] if hc_cands else None

            is_days = "day" in str(t_col).lower() or "ngày" in str(t_col).lower()
            unit_str = "Ngày" if is_days else "Năm"
            unit_en = "Days" if is_days else "Years"

            valid_t = pd.to_numeric(df[t_col], errors="coerce").dropna().abs()
            avg_time = float(valid_t.mean() or 0.0)
            
            tot_promoted = int(pd.to_numeric(df[h_col], errors="coerce").fillna(0).sum()) if h_col else None

            # Sắp xếp để tìm phòng nhanh nhất (thời gian nhỏ nhất) và lâu nhất (thời gian lớn nhất)
            fastest_idx = valid_t.idxmin()
            slowest_idx = valid_t.idxmax()

            fast_dept = str(df.loc[fastest_idx, d_col]) if fastest_idx in df.index else "N/A"
            fast_val = abs(float(df.loc[fastest_idx, t_col])) if fastest_idx in df.index else 0.0
            fast_hc = int(df.loc[fastest_idx, h_col]) if (h_col and fastest_idx in df.index) else None

            slow_dept = str(df.loc[slowest_idx, d_col]) if slowest_idx in df.index else "N/A"
            slow_val = abs(float(df.loc[slowest_idx, t_col])) if slowest_idx in df.index else 0.0
            slow_hc = int(df.loc[slowest_idx, h_col]) if (h_col and slowest_idx in df.index) else None

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏢 " + ("Quy Mô Khảo Sát" if not is_en else "Surveyed Scope"),
                    f"{total_rows} " + ("Phòng Ban" if not is_en else "Departments"),
                    delta=f"{tot_promoted:,} NV thăng chức" if tot_promoted else ("Toàn công ty" if not is_en else "Company-wide")
                )
            with c2:
                st.metric(
                    "⏱️ " + ("TG Thăng Chức TB Toàn Cty" if not is_en else "Company Avg Time to Promotion"),
                    f"{avg_time:.2f} {unit_str}" if not is_en else f"{avg_time:.2f} {unit_en}",
                    delta="Mặt bằng chung toàn cty" if not is_en else "Company Benchmark"
                )
            with c3:
                delta_f = f"{fast_val:.2f} {unit_str}" + (f" ({fast_hc:,} NV)" if fast_hc else "") if not is_en else f"{fast_val:.2f} {unit_en}"
                st.metric(
                    "⚡ " + ("Thăng Chức Nhanh Nhất" if not is_en else "Fastest Promotion"),
                    fast_dept,
                    delta=delta_f
                )
            with c4:
                delta_s = f"{slow_val:.2f} {unit_str}" + (f" ({slow_hc:,} NV)" if slow_hc else "") if not is_en else f"{slow_val:.2f} {unit_en}"
                st.metric(
                    "⏳ " + ("Thời Gian Chờ Lâu Nhất" if not is_en else "Longest Wait Time"),
                    slow_dept,
                    delta=delta_s
                )

            diff_span = abs(slow_val - fast_val)
            st.caption(
                f"ℹ️ **Phân tích Thời gian Thăng chức theo Phòng Ban**: Nhân sự toàn công ty mất trung bình **{avg_time:.2f} {unit_str.lower()}** để được thăng chức. "
                f"Phòng **{fast_dept}** có tốc độ thăng chức nhanh nhất (**{fast_val:.2f} {unit_str.lower()}**)" + (f" với {fast_hc:,} lượt thăng chức" if fast_hc else "") + f", "
                f"trong khi phòng **{slow_dept}** có thời gian chờ lâu nhất (**{slow_val:.2f} {unit_str.lower()}**)" + (f" với {slow_hc:,} lượt thăng chức" if slow_hc else "") + f". "
                f"Khoảng cách chênh lệch giữa các phòng là **{diff_span:.2f} {unit_str.lower()}** (~{diff_span*365:.0f} ngày), phản ánh quy trình bổ nhiệm đồng đều trên toàn doanh nghiệp."
                if not is_en else
                f"ℹ️ **Time to Promotion by Department Analysis**: Company-wide average time to promotion is **{avg_time:.2f} {unit_en.lower()}**. "
                f"**{fast_dept}** has the fastest promotion path at **{fast_val:.2f} {unit_en.lower()}**, while **{slow_dept}** has the longest wait at **{slow_val:.2f} {unit_en.lower()}** (Gap: {diff_span:.2f} {unit_en.lower()})."
            )
            st.write("")
            return

    # 0.059 KIỂM TRA BÀI TOÁN NHÂN SỰ TRẢI QUA NHIỀU CHỨC DANH / LỘ TRÌNH PHÁT TRIỂN NGHỀ NGHIỆP (CAREER PROGRESSION / MULTIPLE TITLES)
    norm_cols_map = {re.sub(r'[^a-zA-Z0-9]', '', str(c)).lower(): c for c in df.columns}
    has_title_count_col = any(k in norm_cols_map for k in ["titlecount", "titlescount", "soluongchucdanh", "sochucdanh"])
    has_multi_title_cols = (
        any(k in norm_cols_map for k in ["initialtitle", "chucdanhkhoidiem", "firsttitle"])
        and any(k in norm_cols_map for k in ["currenttitle", "chucdanhhientai", "lasttitle"])
    )
    is_multi_titles_q = (
        any(k in (user_query or "").lower() for k in ["chức danh", "titles", "trải qua", "đổi chức danh", "lộ trình"])
        and any(k in (user_query or "").lower() for k in ["ít nhất", "nhiều", "khác nhau", "khởi điểm", "hiện tại", "3", "ba", "4", "bốn", "5", "năm"])
    )

    if (is_multi_titles_q or (has_title_count_col and has_multi_title_cols)) and 1 <= total_rows <= 100:
        tc_col = next((norm_cols_map[k] for k in ["titlecount", "titlescount", "soluongchucdanh", "sochucdanh"] if k in norm_cols_map), None)
        init_t_col = next((norm_cols_map[k] for k in ["initialtitle", "chucdanhkhoidiem", "firsttitle"] if k in norm_cols_map), None)
        curr_t_col = next((norm_cols_map[k] for k in ["currenttitle", "chucdanhhientai", "lasttitle"] if k in norm_cols_map), None)
        init_d_col = next((norm_cols_map[k] for k in ["initialtitlestartdate", "ngaybatdauchucdanhdau", "firsttitlestartdate", "startdate"] if k in norm_cols_map), None)
        curr_d_col = next((norm_cols_map[k] for k in ["currenttitlestartdate", "ngaybatdauchucdanhhientai", "lasttitlestartdate"] if k in norm_cols_map), None)
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "nhân sự", "employee"])]
        name_col = name_cols[0] if name_cols else None

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "👥 " + ("Nhân Sự Thăng Tiến" if not is_en else "Qualified Employees"),
                f"{total_rows} Nhân Sự",
                delta="Trải qua ≥ 3 chức danh" if not is_en else "Held ≥ 3 titles"
            )

        top_init = str(df[init_t_col].mode().iloc[0]) if (init_t_col and not df[init_t_col].dropna().empty) else "N/A"
        top_curr = str(df[curr_t_col].mode().iloc[0]) if (curr_t_col and not df[curr_t_col].dropna().empty) else "N/A"

        with c2:
            st.metric(
                "🔰 " + ("Khởi Điểm Phổ Biến" if not is_en else "Common Initial Title"),
                top_init,
                delta="Chức danh ban đầu" if not is_en else "Starting role"
            )
        with c3:
            st.metric(
                "⭐ " + ("Hiện Tại Tiêu Biểu" if not is_en else "Current Top Title"),
                top_curr,
                delta="Chức danh hiện tại" if not is_en else "Current role"
            )
        with c4:
            if tc_col and pd.api.types.is_numeric_dtype(df[tc_col]):
                avg_tc = float(pd.to_numeric(df[tc_col], errors="coerce").mean() or 3.0)
                st.metric(
                    "📈 " + ("Số Chức Danh TB" if not is_en else "Avg Titles Held"),
                    f"{avg_tc:.1f} Chức Danh" if not is_en else f"{avg_tc:.1f} Titles",
                    delta="Tích lũy kinh nghiệm" if not is_en else "Career growth"
                )
            else:
                st.metric(
                    "📈 " + ("Tiêu Chuẩn Đạt" if not is_en else "Criteria Met"),
                    "≥ 3 Chức Danh",
                    delta="Đa dạng vị trí" if not is_en else "Multi-role experience"
                )

        first_emp_str = ""
        if name_col and len(df) >= 1:
            r0 = df.iloc[0]
            emp_n = str(r0[name_col])
            emp_i = str(r0[init_t_col]) if init_t_col else ""
            emp_c = str(r0[curr_t_col]) if curr_t_col else ""
            first_emp_str = f" Tiêu biểu như **{emp_n}** (bắt đầu là *{emp_i}*, hiện là *{emp_c}*)."

        st.caption(
            f"ℹ️ **Lộ trình Phát triển Chức danh Nhân sự**: Toàn hệ thống ghi nhận **{total_rows} nhân sự** tiêu biểu đã trải qua từ 3 chức danh khác nhau trở lên trong sự nghiệp tại công ty.{first_emp_str} Minh chứng cho lộ trình thăng tiến sự nghiệp bền vững và gắn bó lâu dài."
            if not is_en else
            f"ℹ️ **Employee Career Progression Profile**: Recorded **{total_rows} employee(s)** who have held 3 or more distinct titles during their career at the company.{first_emp_str}"
        )
        st.write("")
        return
    return _sp_render_executive_kpi_cards_impl_s7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

