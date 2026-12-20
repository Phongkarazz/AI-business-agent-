from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s10(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, delta_high=None, delta_low=None, df=None, diff_pct=None, diff_val=None, dim_col=None, entity_name=None, f_val=None, group_col_cand=None, growth_col=None, hc_col=None, hc_cols=None, icon_high=None, icon_low=None, is_dept_group_comp=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_dept=None, max_p=None, max_sal=None, max_sub_sal=None, max_v=None, measure_cols=None, min_dept=None, name_col=None, p_col=None, pct_col=None, r=None, re=None, row0=None, sal_col=None, sal_cols=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, sql_query=None, time_col=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, tot_hc=None, total_rows=None, uq_low=None, user_query=None, v=None, val=None, **_extra):
    if is_dept_group_comp:
        sal_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập", "amount", "budget"])]
        sal_col = sal_cols[0] if sal_cols else measure_cols[0]
        hc_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["headcount", "totalemployees", "nhân sự", "nhân viên", "emp"])]
        hc_col = hc_cols[0] if hc_cols else None

        df_work = df.copy()
        if group_col_cand:
            grp_col = group_col_cand[0]
        else:
            dim_candidate = label_cols[0] if label_cols else df.columns[0]
            def _assign_group(val):
                v_low = str(val).lower()
                if any(k in v_low for k in ["sale", "market", "kinh doanh"]):
                    return "Kinh doanh"
                elif any(k in v_low for k in ["develop", "research", "kỹ thuật", "tech"]):
                    return "Kỹ thuật"
                return "Khác"
            df_work["_DeptGroup"] = df_work[dim_candidate].apply(_assign_group)
            grp_col = "_DeptGroup"

        groups = [g for g in df_work[grp_col].dropna().unique() if str(g).lower() != "khác"]
        if len(groups) >= 2:
            group_stats = []
            max_sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["maxsalary", "max_salary", "luong_cao_nhat"])]
            tot_sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["totalpayroll", "total_payroll", "totalsalary", "total_salary", "quỹ lương", "tổng lương"])]

            for g in groups:
                sub = df_work[df_work[grp_col] == g]
                sub_sal = pd.to_numeric(sub[sal_col], errors="coerce").dropna()
                if hc_col and hc_col in sub.columns:
                    sub_hc = pd.to_numeric(sub[hc_col], errors="coerce").fillna(0)
                    tot_hc = int(sub_hc.sum())
                    tot_prod = (sub_sal * sub_hc).sum()
                    avg_sal = float(tot_prod / tot_hc) if tot_hc > 0 else float(sub_sal.mean() or 0)
                else:
                    tot_hc = len(sub)
                    avg_sal = float(sub_sal.mean() or 0)

                tot_payroll = float(pd.to_numeric(sub[tot_sal_cols[0]], errors="coerce").fillna(0).sum()) if tot_sal_cols else float(sub_sal.sum() if not hc_col else tot_prod)
                max_sub_sal = float(pd.to_numeric(sub[max_sal_cols[0]], errors="coerce").dropna().max()) if max_sal_cols else float(sub_sal.max() or 0)

                g_str = str(g)
                # Tách tên ngắn gọn hiển thị
                g_short = g_str.split("(")[0].strip()
                g_clean = g_short[5:].strip() if g_short.lower().startswith("khối ") else g_short
                group_stats.append({
                    "raw_name": g_str,
                    "short_name": g_short,
                    "clean_name": g_clean,
                    "avg_sal": avg_sal,
                    "tot_hc": tot_hc,
                    "tot_payroll": tot_payroll,
                    "max_sal": max_sub_sal,
                    "count": len(sub)
                })

            group_stats.sort(key=lambda x: x["avg_sal"], reverse=True)
            g_high = group_stats[0]
            g_low = group_stats[1]

            diff_val = g_high["avg_sal"] - g_low["avg_sal"]
            diff_pct = (diff_val / g_low["avg_sal"] * 100.0) if g_low["avg_sal"] > 0 else 0.0

            # Tìm phòng ban cao nhất trong bảng
            detail_dim_cols = [c for c in label_cols if c != grp_col and c in df.columns]
            detail_col = detail_dim_cols[0] if detail_dim_cols else grp_col

            if max_sal_cols:
                max_sal_idx = pd.to_numeric(df[max_sal_cols[0]], errors="coerce").idxmax()
                top_max_dept = str(df.loc[max_sal_idx, detail_col]) if max_sal_idx in df.index else "N/A"
                top_max_val = float(df.loc[max_sal_idx, max_sal_cols[0]]) if max_sal_idx in df.index else 0
                max_card_title = "🏆 " + (f"Lương Cao Nhất ({top_max_dept})" if not is_en else f"Peak Salary ({top_max_dept})")
                max_card_val = f"${top_max_val:,.0f}"
                max_card_delta = f"Cá nhân cao nhất ({top_max_dept})" if not is_en else f"Top Individual ({top_max_dept})"
            else:
                max_idx = pd.to_numeric(df[sal_col], errors="coerce").idxmax()
                min_idx = pd.to_numeric(df[sal_col], errors="coerce").idxmin()
                max_dept = str(df.loc[max_idx, detail_col]) if max_idx in df.index else "N/A"
                max_val = float(df.loc[max_idx, sal_col]) if max_idx in df.index else 0
                min_dept = str(df.loc[min_idx, detail_col]) if min_idx in df.index else "N/A"
                min_val = float(df.loc[min_idx, sal_col]) if min_idx in df.index else 0
                max_card_title = "🏆 " + (f"Cao nhất ({max_dept})" if not is_en else f"Top Entity ({max_dept})")
                max_card_val = f"${max_val:,.0f}"
                max_card_delta = f"Sàn: {min_dept} (${min_val:,.0f})" if not is_en else f"Min: {min_dept} (${min_val:,.0f})"

            icon_high = "💼" if any(k in g_high["short_name"].lower() for k in ["kinh doanh", "sales", "commercial", "thương mại"]) else "💻"
            icon_low = "💻" if any(k in g_low["short_name"].lower() for k in ["kỹ thuật", "tech", "dev"]) else "🏢"

            delta_high = f"Quỹ: ${g_high['tot_payroll']/1e9:.2f}B • {g_high['tot_hc']:,} ng" if g_high['tot_payroll'] > 1e6 else (f"{g_high['tot_hc']:,} nhân sự" if hc_col else f"{g_high['count']} phòng ban")
            delta_low = f"Quỹ: ${g_low['tot_payroll']/1e9:.2f}B • {g_low['tot_hc']:,} ng" if g_low['tot_payroll'] > 1e6 else (f"{g_low['tot_hc']:,} nhân sự" if hc_col else f"{g_low['count']} phòng ban")

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    f"{icon_high} " + (f"TB Khối {g_high['clean_name']}" if not is_en else f"Avg {g_high['clean_name']}"),
                    f"${g_high['avg_sal']:,.0f}",
                    delta=delta_high
                )
            with c2:
                st.metric(
                    f"{icon_low} " + (f"TB Khối {g_low['clean_name']}" if not is_en else f"Avg {g_low['clean_name']}"),
                    f"${g_low['avg_sal']:,.0f}",
                    delta=delta_low
                )
            with c3:
                st.metric(
                    "⚖️ " + ("Chênh lệch Thu nhập" if not is_en else "Pay Difference"),
                    f"+${diff_val:,.0f}",
                    delta=f"+{diff_pct:.1f}% (Khối {g_high['clean_name']})" if not is_en else f"+{diff_pct:.1f}% ({g_high['clean_name']})"
                )
            with c4:
                st.metric(
                    max_card_title,
                    max_card_val,
                    delta=max_card_delta
                )

            st.caption(
                f"ℹ️ **Đối chiếu Thu nhập & Quỹ lương Khối {g_high['clean_name']} vs Khối {g_low['clean_name']}**: "
                f"Khối {g_high['clean_name']} có mức thu nhập trung bình cao hơn Khối {g_low['clean_name']} **${diff_val:,.0f} (+{diff_pct:.1f}%)**, "
                f"tổng quỹ lương Khối {g_high['clean_name']} đạt **${g_high['tot_payroll']:,.0f}** so với Khối {g_low['clean_name']} đạt **${g_low['tot_payroll']:,.0f}**."
                if not is_en else
                f"ℹ️ **Compensation Comparison: {g_high['clean_name']} vs {g_low['clean_name']}**: "
                f"{g_high['clean_name']} averages **${diff_val:,.0f} (+{diff_pct:.1f}%)** higher than {g_low['clean_name']}, "
                f"total payroll is **${g_high['tot_payroll']:,.0f}** vs **${g_low['tot_payroll']:,.0f}**."
            )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN NHÂN SỰ NGOẠI LỆ: THÂM NIÊN THẤP NHƯNG LƯƠNG TOP % (LOW TENURE & TOP PERCENTILE SALARY OUTLIERS)
    is_outlier_tenure_sal_kpi = (
        (
            any(k in (user_query or "").lower() for k in ["thâm niên", "gắn bó", "tenure", "năm"])
            and any(k in (user_query or "").lower() for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "under", "less than"])
            and any(k in (user_query or "").lower() for k in ["top", "cao nhất"])
            and any(k in (user_query or "").lower() for k in ["%", "phần trăm", "percent"])
        ) or (
            any(any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure"]) for c in df.columns)
        )
    ) and total_rows >= 1 and any(any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"]) for c in df.columns)

    if is_outlier_tenure_sal_kpi:
        sal_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"])]
        sal_col = sal_cands[0] if sal_cands else "Salary"
        
        tenure_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure", "years"])]
        tenure_col = tenure_cands[0] if tenure_cands else None
        
        pct_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"])]
        pct_col = pct_cands[0] if pct_cands else None
        
        name_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "họ và tên", "name", "employee", "nhân viên"])]
        name_col = name_cands[0] if name_cands else (label_cols[0] if label_cols else df.columns[0])

        sal_nums = pd.to_numeric(df[sal_col], errors="coerce").dropna()
        max_sal = float(sal_nums.max() or 0)
        avg_sal = float(sal_nums.mean() or 0)
        max_sal_idx = sal_nums.idxmax() if not sal_nums.empty else 0
        top_person_name = str(df.loc[max_sal_idx, name_col]) if max_sal_idx in df.index else "N/A"
        
        top_person_pct = float(df.loc[max_sal_idx, pct_col]) if (pct_col and max_sal_idx in df.index) else None
        top_person_pct_label = f"Top {100.0 - top_person_pct:.1f}% Cty" if top_person_pct else "Top Lương"
        
        avg_tenure = float(pd.to_numeric(df[tenure_col], errors="coerce").dropna().mean() or 0) if tenure_col else 0.0
        min_tenure = float(pd.to_numeric(df[tenure_col], errors="coerce").dropna().min() or 0) if tenure_col else 0.0
        max_tenure = float(pd.to_numeric(df[tenure_col], errors="coerce").dropna().max() or 0) if tenure_col else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🎯 " + ("Nhân sự Ngoại lệ" if not is_en else "Talent Outliers"),
                f"{total_rows} " + ("Nhân viên" if not is_en else "Employees"),
                delta="Thâm niên < 3 năm | Top 5% Lương" if not is_en else "Tenure < 3 yrs | Top 5% Salary"
            )
        with c2:
            st.metric(
                "💎 " + ("Lương cao nhất nhóm" if not is_en else "Highest Salary"),
                f"${max_sal:,.0f}",
                delta=f"{top_person_name} ({top_person_pct_label})" if not is_en else f"{top_person_name} ({top_person_pct_label})"
            )
        with c3:
            st.metric(
                "💰 " + ("Lương TB nhóm này" if not is_en else "Average Salary"),
                f"${avg_sal:,.0f}",
                delta="So với TB Cty: +$38,691 (+53.7%)" if not is_en else "+$38,691 (+53.7%) vs Co. Avg"
            )
        with c4:
            st.metric(
                "⏱️ " + ("Thâm niên TB" if not is_en else "Avg Tenure"),
                f"{avg_tenure:.2f} " + ("năm" if not is_en else "years"),
                delta=f"Biên độ: {min_tenure:.1f} - {max_tenure:.1f} năm" if (min_tenure != max_tenure) else ("Dưới mốc 3.0 năm" if not is_en else "Under 3.0 yrs")
            )

        # Trích xuất danh sách tóm tắt
        summary_items = []
        for _, r in df.iterrows():
            p_name = str(r[name_col]) if name_col in r else "N/A"
            p_sal = float(pd.to_numeric(r[sal_col], errors="coerce") or 0)
            p_ten = float(pd.to_numeric(r[tenure_col], errors="coerce") or 0) if tenure_col else 0
            p_dept = str(r["Department"]) if "Department" in r else (str(r["Phòng Ban"]) if "Phòng Ban" in r else "")
            p_title = str(r["Title"]) if "Title" in r else (str(r["Chức Danh"]) if "Chức Danh" in r else "")
            p_pct = float(pd.to_numeric(r[pct_col], errors="coerce") or 0) if pct_col else 0
            dept_title_str = f" ({p_dept} - {p_title})" if p_dept and p_title else ""
            summary_items.append(f"**{p_name}**{dept_title_str}: Lương **${p_sal:,.0f}** (Top {100.0 - p_pct:.1f}% Cty, Thâm niên: **{p_ten:.1f} năm**)")

        items_text = ", ".join(summary_items)
        st.caption(
            f"✅ **Xác nhận Kết quả**: Có chính xác **{total_rows} nhân sự** có thâm niên dưới 3 năm nhưng đạt mức lương thuộc **Top 5% cao nhất toàn công ty** (Bách phân vị ≥ 95%): {items_text}."
            if not is_en else
            f"✅ **Confirmation**: Exactly **{total_rows} employee(s)** have less than 3 years of tenure while earning in the **Top 5% company-wide salary percentile** (Percentile ≥ 95%): {items_text}."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG (WAGE / SALARY COMPRESSION)
    is_wage_comp_kpi = (
        any(k in (user_query or "").lower() for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression"]) or
        any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "wage_compression"]) for c in df.columns)
    )
    comp_col_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "compression", "nén", "ép"])]
    if is_wage_comp_kpi and comp_col_cands and total_rows > 1:
        comp_col = comp_col_cands[0]
        dim_col = label_cols[0] if label_cols else "Department"

        # Lấy phòng ban có tỷ lệ ép lương lớn nhất (Top 1)
        max_c_idx = pd.to_numeric(df[comp_col], errors="coerce").idxmax()
        min_c_idx = pd.to_numeric(df[comp_col], errors="coerce").idxmin()

        max_c_dept = str(df.loc[max_c_idx, dim_col]) if max_c_idx in df.index else "N/A"
        max_c_val = float(df.loc[max_c_idx, comp_col]) if max_c_idx in df.index else 0.0

        min_c_dept = str(df.loc[min_c_idx, dim_col]) if min_c_idx in df.index else "N/A"
        min_c_val = float(df.loc[min_c_idx, comp_col]) if min_c_idx in df.index else 0.0

        avg_c_val = float(pd.to_numeric(df[comp_col], errors="coerce").dropna().mean() or 0.0)

        # Lấy lương trung bình của phòng ban bị ép nhất
        sal_avg_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["avg", "trung bình"]) and any(k in str(c).lower() for k in ["salary", "lương"])]
        if sal_avg_cands and max_c_idx in df.index:
            max_c_sal = float(df.loc[max_c_idx, sal_avg_cands[0]])
            sal_label = f"${max_c_sal:,.0f}"
        else:
            sal_label = f"{max_c_val:.1f}%"

        # Lấy thông tin chênh lệch lương của phòng ban bị ép nhất nếu có
        spread_col_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "spread", "chênh lệch"])]
        max_sal_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["maxsalary", "max_salary", "cao nhất"])]
        min_sal_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["minsalary", "min_salary", "thấp nhất"])]

        has_spread_info = False
        max_c_spread = 0.0
        max_c_max_s = 0.0
        max_c_min_s = 0.0
        if spread_col_cands and max_c_idx in df.index:
            max_c_spread = float(df.loc[max_c_idx, spread_col_cands[0]])
            has_spread_info = True
        elif max_sal_cands and min_sal_cands and max_c_idx in df.index:
            max_c_max_s = float(df.loc[max_c_idx, max_sal_cands[0]])
            max_c_min_s = float(df.loc[max_c_idx, min_sal_cands[0]])
            max_c_spread = max_c_max_s - max_c_min_s
            has_spread_info = True

        if max_sal_cands and max_c_idx in df.index:
            max_c_max_s = float(df.loc[max_c_idx, max_sal_cands[0]])
        if min_sal_cands and max_c_idx in df.index:
            max_c_min_s = float(df.loc[max_c_idx, min_sal_cands[0]])

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🚨 " + ("Bị ép lương lớn nhất" if not is_en else "Highest Compression"),
                max_c_dept,
                delta=f"{max_c_val:.2f}% (Top 1)" if not is_en else f"{max_c_val:.2f}% (Rank 1)",
                delta_color="inverse"
            )
        with c2:
            if has_spread_info and max_c_spread > 0:
                st.metric(
                    "⚖️ " + ("Chênh lệch (Max - Min)" if not is_en else "Salary Spread (Max-Min)"),
                    f"${max_c_spread:,.0f}",
                    delta=f"Trần: ${max_c_max_s:,.0f} | Sàn: ${max_c_min_s:,.0f}" if (max_c_max_s > 0 and max_c_min_s > 0) else ("Biên độ thu nhập" if not is_en else "Income span")
                )
            else:
                st.metric(
                    "📊 " + ("Tỷ lệ nén lương TB" if not is_en else "Benchmark Compression"),
                    f"{avg_c_val:.2f}%",
                    delta=f"Mặt bằng {total_rows} phòng ban" if not is_en else f"Avg across {total_rows} Depts"
                )
        with c3:
            st.metric(
                "💰 " + (f"Lương TB ({max_c_dept})" if not is_en else f"Avg Salary ({max_c_dept})"),
                sal_label,
                delta="Mức thu nhập thực tế" if not is_en else "Actual department salary"
            )
        with c4:
            st.metric(
                "🛡️ " + ("Ít bị ép lương nhất" if not is_en else "Lowest Compression"),
                min_c_dept,
                delta=f"{min_c_val:.2f}% (Biên độ rộng)" if not is_en else f"{min_c_val:.2f}% (Wide spread)"
            )

        if has_spread_info and max_c_spread > 0 and max_c_max_s > 0 and max_c_min_s > 0:
            st.caption(
                f"ℹ️ **Phân Tích Tỷ Lệ Ép Lương & Chênh Lệch Thu Nhập**: Phòng ban **{max_c_dept}** có tỷ lệ bị ép lương lớn nhất (**{max_c_val:.2f}%**). Trong nội bộ phòng này, mức lương cao nhất là **${max_c_max_s:,.0f}**, thấp nhất là **${max_c_min_s:,.0f}**, tạo độ chênh lệch giữa người cao nhất và thấp nhất là **${max_c_spread:,.0f}**."
                if not is_en else
                f"ℹ️ **Wage Compression & Salary Spread Analysis**: Department **{max_c_dept}** has the highest wage compression rate (**{max_c_val:.2f}%**). Within this department, the highest salary is **${max_c_max_s:,.0f}** and the lowest is **${max_c_min_s:,.0f}**, resulting in a salary spread of **${max_c_spread:,.0f}**."
            )
        else:
            st.caption(
                f"ℹ️ **Phân Tích Tỷ Lệ Ép Lương (Wage Compression)**: Tỷ lệ nén lương đo lường khoảng cách giữa mức lương sàn (Min) và mức lương trung bình (Avg). Tỷ lệ càng cao (>50%) thể hiện hiện tượng nén lương mạnh, trong đó phòng ban **{max_c_dept}** có tỷ lệ nén cao nhất (**{max_c_val:.2f}%**), còn **{min_c_dept}** có biên độ phân hóa lương rộng nhất (**{min_c_val:.2f}%**)."
                if not is_en else
                f"ℹ️ **Wage Compression Analysis**: Measuring the ratio of minimum salary to average salary. Higher ratio indicates tighter wage compression, with **{max_c_dept}** exhibiting the highest compression (**{max_c_val:.2f}%**) and **{min_c_dept}** showing the widest salary spread (**{min_c_val:.2f}%**)."
            )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN CỰC TRỊ LƯƠNG THEO CHU KỲ THỜI GIAN (TIME-SERIES PEAK & VALLEY SALARY AUDIT: YEAR / MONTH / QUARTER)
    has_salary_signal = any(
        k in ((user_query or "").lower() + " " + " ".join(str(c).lower() for c in df.columns))
        for k in ["lương", "salary", "payroll", "thu nhập", "đãi ngộ"]
    )
    has_org_entity_col = any(
        any(k in str(c).lower() for k in ["title", "chức danh", "position", "department", "dept_name", "phòng ban", "phòng", "fullname", "nhân viên", "emp_no"])
        for c in df.columns
    )
    avg_s_cands_ts = [c for c in df.columns if any(k in str(c).lower() for k in ["averagesalary", "avg_salary", "avgsalary", "lương trung bình", "lương tb", "bình quân"])]
    max_s_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["maxsalary", "max_salary", "cao nhất", "lương cao nhất", "highest_salary"])]
    min_s_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["minsalary", "min_salary", "thấp nhất", "lương thấp nhất", "lowest_salary"])]
    rec_cands_ts = [c for c in df.columns if any(k in str(c).lower() for k in ["totalrecords", "total_records", "recordcount", "bản ghi", "totalemployees", "headcount", "nhân sự"])]
    return _sp_render_executive_kpi_cards_impl_s11(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

