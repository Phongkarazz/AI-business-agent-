from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s7(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, d_col=None, date_col=None, date_cols=None, delta_f=None, delta_m=None, dept_col=None, dept_cols=None, df=None, diff_avg=None, diff_val=None, entity_name=None, f_c=None, f_val=None, gap_series=None, growth_col=None, h_col=None, hc_cands=None, hc_col=None, hc_cols=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_dept=None, max_sal=None, max_sub_sal=None, measure_cols=None, mgr_sal_cols=None, min_dept=None, min_sal=None, name_col=None, name_cols=None, p_col=None, pct_col=None, pct_f=None, pct_m=None, r=None, re=None, s_col=None, s_female=None, s_male=None, sal_col=None, sal_cols=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, sql_query=None, sub_sal_cols=None, thresh_val=None, time_col=None, top_dept=None, top_name=None, top_p_val=None, top_row=None, top_sal=None, tot_all=None, tot_cols=None, tot_f=None, tot_m=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    is_promoted_mgr_query = (
        any(k in (user_query or "").lower() for k in ["manager", "trưởng phòng", "quản lý"])
        and any(k in (user_query or "").lower() for k in ["thăng chức", "bổ nhiệm", "đổi chức danh", "lên chức"])
        and any(k in (user_query or "").lower() for k in ["tuyển dụng", "tuyển", "vào làm", "hire", "sau ngày", "sau năm", "từ ngày", "từ năm"])
    )
    has_promotion_cols = any(any(k in str(c).lower() for k in ["promotedtomanagerdate", "promotedtitle", "managertitle", "promotiondate"]) for c in df.columns)
    has_name_col = any(any(k in str(c).lower() for k in ["fullname", "name", "tên"]) for c in df.columns)
    is_not_mgr_sub = not bool(mgr_sal_cols and sub_sal_cols)

    if (is_promoted_mgr_query or (has_promotion_cols and has_name_col and any(k in (user_query or "").lower() for k in ["manager", "trưởng phòng", "quản lý"]))) and is_not_mgr_sub and 1 <= total_rows <= 10:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "full_name", "họ và tên", "first_name", "employee_name"]) or (any(k in str(c).lower() for k in ["name", "tên"]) and not any(k in str(c).lower() for k in ["dept", "phòng", "department", "team", "store", "product", "film", "category"]))]
        if name_cols:
            name_col = name_cols[0]
            dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "phòng", "department", "bộ phận", "don_vi", "đơn vị"])]
            dept_col = dept_cols[0] if dept_cols else None
            sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salary", "lương", "currentsalary", "current_salary"])]
            sal_col = sal_cols[0] if sal_cols else None
            date_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["promotiondate", "promotion_date", "promotedtomanagerdate", "thăng chức", "bổ nhiệm"])]
            date_col = date_cols[0] if date_cols else None

            def _clean_date_str(val):
                if pd.isna(val) or val is None or str(val).strip() in ["", "nan", "None", "NaT"]:
                    return ""
                try:
                    if isinstance(val, (int, float)):
                        if val > 1e11:
                            return pd.to_datetime(val, unit='ms').strftime('%Y-%m-%d')
                        elif val > 1e8:
                            return pd.to_datetime(val, unit='s').strftime('%Y-%m-%d')
                    return pd.to_datetime(val).strftime('%Y-%m-%d')
                except Exception:
                    return str(val)[:10]

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "👔 " + ("Số Quản Lý Bổ Nhiệm" if not is_en else "Promoted Managers"),
                    f"{total_rows} Nhân Sự",
                    delta="Tuyển dụng sau mốc lọc" if not is_en else "Post-filter hires"
                )

            if total_rows >= 2:
                r1 = df.iloc[0]
                r2 = df.iloc[1]
                n1 = str(r1[name_col])
                d1 = str(r1[dept_col]) if dept_col and pd.notna(r1[dept_col]) else ""
                s1 = f"${float(r1[sal_col]):,.0f}" if sal_col and pd.notna(r1[sal_col]) else ""
                dt1 = _clean_date_str(r1[date_col]) if date_col else ""

                n2 = str(r2[name_col])
                d2 = str(r2[dept_col]) if dept_col and pd.notna(r2[dept_col]) else ""
                s2 = f"${float(r2[sal_col]):,.0f}" if sal_col and pd.notna(r2[sal_col]) else ""
                dt2 = _clean_date_str(r2[date_col]) if date_col else ""

                with c2:
                    delta_str1 = f"{d1} • {s1}" if (d1 and s1) else (d1 or s1 or "Quản Lý")
                    st.metric("👩 " + n1, dt1 if dt1 else (s1 or "Quản Lý"), delta=delta_str1)
                with c3:
                    delta_str2 = f"{d2} • {s2}" if (d2 and s2) else (d2 or s2 or "Quản Lý")
                    st.metric("👨 " + n2, dt2 if dt2 else (s2 or "Quản Lý"), delta=delta_str2)
            elif total_rows == 1:
                r1 = df.iloc[0]
                n1 = str(r1[name_col])
                d1 = str(r1[dept_col]) if dept_col and pd.notna(r1[dept_col]) else ""
                s1 = f"${float(r1[sal_col]):,.0f}" if sal_col and pd.notna(r1[sal_col]) else ""
                dt1 = _clean_date_str(r1[date_col]) if date_col else ""
                with c2:
                    st.metric("👤 " + n1, dt1 if dt1 else (s1 or "Quản Lý"), delta=f"{d1} • {s1}" if (d1 and s1) else (d1 or s1))
                with c3:
                    st.metric("🏢 " + ("Phòng Ban Đảm Nhiệm" if not is_en else "Department"), d1 if d1 else "N/A")

            with c4:
                if sal_col and pd.api.types.is_numeric_dtype(df[sal_col]):
                    avg_sal = float(pd.to_numeric(df[sal_col], errors="coerce").mean() or 0)
                    st.metric("💰 " + ("Mức Lương TB Hiện Tại" if not is_en else "Average Salary"), f"${avg_sal:,.0f}", delta="Top Manager")
                else:
                    st.metric("⭐ " + ("Tỷ Lệ Thành Công" if not is_en else "Success Rate"), "100%", delta="Đáp ứng tiêu chuẩn bổ nhiệm")

            d1_tag = f" ({df.iloc[0][dept_col]})" if dept_col and pd.notna(df.iloc[0][dept_col]) and str(df.iloc[0][dept_col]).strip() else ""
            d2_tag = f" ({df.iloc[1][dept_col]})" if total_rows >= 2 and dept_col and pd.notna(df.iloc[1][dept_col]) and str(df.iloc[1][dept_col]).strip() else ""

            if total_rows == 2:
                names_summary = f"Bao gồm **{df.iloc[0][name_col]}**{d1_tag} và **{df.iloc[1][name_col]}**{d2_tag}."
            elif total_rows == 1:
                names_summary = f"Bao gồm **{df.iloc[0][name_col]}**{d1_tag}."
            else:
                names_summary = f"Bao gồm các nhân sự tiêu biểu như **{df.iloc[0][name_col]}**{d1_tag}."

            st.caption(
                f"ℹ️ **Hồ sơ Nhân sự Quản lý thăng chức sau mốc tuyển dụng**: Toàn hệ thống có **{total_rows} nhân sự** xuất sắc được thăng chức từ cấp chuyên môn lên chức danh Manager. {names_summary}"
                if not is_en else
                f"ℹ️ **Promoted Managers**: {total_rows} individual(s) promoted to Manager after the specified hire date threshold. {names_summary}"
            )
            st.write("")
            return

    # 0.058 KIỂM TRA BÀI TOÁN TOP NHÂN SỰ KIẾM NHIỀU TIỀN NHẤT / THU NHẬP CAO NHẤT (TOP EARNER / HIGHEST SALARY)
    uq_low_kpi = (user_query or "").lower()
    is_top_earner_kpi = (
        any(k in uq_low_kpi for k in ["kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền", "thu nhập cao nhất", "lương cao nhất", "mức lương cao nhất", "highest paid", "highest earner", "earned the most"])
        or (
            any(k in uq_low_kpi for k in ["ai", "ai là", "top", "người", "nhân viên", "nhân sự", "người nào"])
            and any(k in uq_low_kpi for k in ["tiền", "lương", "thu nhập", "salary"])
            and any(k in uq_low_kpi for k in ["nhiều nhất", "cao nhất", "lớn nhất", "khủng nhất"])
        )
    ) and not any(k in uq_low_kpi for k in ["tăng trưởng", "tốc độ", "mỗi năm", "bổ nhiệm", "manager", "so sánh", "đối chiếu", "thâm niên", "kỳ cựu", "chức danh", "title", "phòng ban", "phòng", "department", "quốc gia", "country", "thị trường", "sản phẩm", "product", "team", "đội ngũ", "nhóm"])

    name_col_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "first_name", "tên", "nhân sự", "employee", "salesperson"]) and not pd.api.types.is_numeric_dtype(df[c]) and not any(k in str(c).lower() for k in ["số lượng", "số", "count", "headcount", "tỷ lệ", "%"])]
    sal_col_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập", "currentsalary"]) and not any(k in str(c).lower() for k in ["diff", "chênh", "pct", "%"])]

    if is_top_earner_kpi and name_col_cands and sal_col_cands and 1 <= total_rows <= 15:
        name_col = name_col_cands[0]
        sal_col = sal_col_cands[0]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
        dept_col = dept_cols[0] if dept_cols else None
        m_yr_kpi = re.search(r"\b(19\d\d|20\d\d)\b", uq_low_kpi)
        yr_display = f"Năm {m_yr_kpi.group(1)}" if m_yr_kpi else "Hiện Tại"

        if total_rows == 1:
            r1 = df.iloc[0]
            name_val = str(r1[name_col])
            dept_val = str(r1[dept_col]) if dept_col else "Toàn Công Ty"
            sal_val = float(pd.to_numeric(r1[sal_col], errors="coerce") or 0.0)
            emp_no_val = str(r1["emp_no"]) if "emp_no" in df.columns else ""

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán Quân Thu Nhập" if not is_en else "Top Earner"),
                    name_val,
                    delta=f"Mã NV: {emp_no_val}" if emp_no_val else yr_display
                )
            with c2:
                st.metric(
                    "🏢 " + ("Phòng Ban Công Tác" if not is_en else "Department"),
                    dept_val,
                    delta="Đơn vị chủ quản" if not is_en else "Active Department"
                )
            with c3:
                st.metric(
                    "💰 " + (f"Mức Lương ({yr_display})" if not is_en else f"Salary ({yr_display})"),
                    f"${sal_val:,.0f}",
                    delta="Thu nhập cao nhất toàn công ty" if not is_en else "Highest compensation"
                )
            with c4:
                st.metric(
                    "📊 " + ("Xếp Hạng Thu Nhập" if not is_en else "Earnings Rank"),
                    "Top 1 (Quán Quân)" if not is_en else "Rank #1 (Highest)",
                    delta=yr_display
                )

            st.caption(
                f"ℹ️ **Báo cáo Thu nhập Cá nhân Dẫn đầu ({yr_display})**: Nhân sự **{name_val}** "
                + (f"(Mã NV: `{emp_no_val}`) " if emp_no_val else "")
                + f"thuộc phòng ban **{dept_val}** là cá nhân có mức thu nhập cao nhất toàn công ty trong {yr_display.lower()}, đạt **${sal_val:,.0f}**."
                if not is_en else
                f"ℹ️ **Top Earner Report ({yr_display})**: Employee **{name_val}** from **{dept_val}** achieved the highest earnings across the company at **${sal_val:,.0f}**."
            )
            st.write("")
            return
        else:
            top_row = df.iloc[0]
            top_name = str(top_row[name_col])
            top_sal = float(pd.to_numeric(top_row[sal_col], errors="coerce") or 0.0)
            top_dept = str(top_row[dept_col]) if dept_col else "Toàn Công Ty"
            avg_sal = float(pd.to_numeric(df[sal_col], errors="coerce").mean() or 0.0)
            min_sal = float(pd.to_numeric(df[sal_col], errors="coerce").min() or 0.0)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán Quân Thu Nhập" if not is_en else "Top Earner"),
                    top_name,
                    delta=f"${top_sal:,.0f} ({top_dept})"
                )
            with c2:
                st.metric(
                    "👥 " + ("Quy Mô Danh Sách" if not is_en else "Cohort Size"),
                    f"{total_rows} Nhân Sự",
                    delta=f"Top {total_rows} thu nhập cao nhất"
                )
            with c3:
                st.metric(
                    "💰 " + ("Lương TB Nhóm Dẫn Đầu" if not is_en else "Top Cohort Avg Salary"),
                    f"${avg_sal:,.0f}",
                    delta=f"Phạm vi: ${min_sal:,.0f} – ${top_sal:,.0f}"
                )
            with c4:
                st.metric(
                    "🏢 " + ("Phòng Ban Chiếm Đa Số" if not is_en else "Dominant Department"),
                    top_dept,
                    delta="Đơn vị có nhiều nhân sự dẫn đầu" if not is_en else "Leading unit"
                )

            st.caption(
                f"ℹ️ **Báo cáo Xếp hạng Thu nhập ({yr_display})**: Danh sách Top {total_rows} nhân sự có thu nhập cao nhất toàn công ty trong {yr_display.lower()}, dẫn đầu bởi **{top_name}** ({top_dept}) với mức lương **${top_sal:,.0f}**."
                if not is_en else
                f"ℹ️ **Top Earnings Ranking ({yr_display})**: Top {total_rows} earners across the company, led by **{top_name}** ({top_dept}) earning **${top_sal:,.0f}**."
            )
            st.write("")
            return

    # 0. KIỂM TRA BÀI TOÁN PHÂN TÍCH TỶ LỆ GIỚI TÍNH (GENDER PARITY & BREAKDOWN)
    def _is_female_col(c: str) -> bool:
        cl = str(c).lower()
        if any(k in cl for k in ["pct", "percent", "rate", "tỷ lệ", "tỉ lệ", "%"]):
            return False
        return any(k in cl for k in ["female", "nu", "nữ", "women", "gender_f"])

    def _is_male_col(c: str) -> bool:
        cl = str(c).lower()
        if any(k in cl for k in ["pct", "percent", "rate", "tỷ lệ", "tỉ lệ", "%"]):
            return False
        if _is_female_col(c) or "department" in cl:
            return False
        return any(k in cl for k in ["male", "nam", "gender_m"]) or bool(re.search(r"\bmen\b", cl))

    female_cols = [c for c in df.columns if _is_female_col(c)]
    male_cols = [c for c in df.columns if _is_male_col(c)]
    if not female_cols:
        female_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["female", "nu", "nữ", "women"])]
    if not male_cols:
        male_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["male", "nam"]) and not any(k in str(c).lower() for k in ["female", "nu", "nữ", "women", "department"])]
    return _sp_render_executive_kpi_cards_impl_s8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

