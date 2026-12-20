from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s11(*, avg_s_cands_ts=None, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_col=None, entity_name=None, f_val=None, growth_col=None, grp_col=None, has_org_entity_col=None, has_salary_signal=None, hc_col=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, max_p=None, max_s_cands=None, max_sal_idx=None, max_v=None, max_val=None, measure_cols=None, min_idx=None, min_s_cands=None, min_val=None, p_col=None, re=None, rec_cands_ts=None, row0=None, sal_cands=None, sal_col=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, spread_col_cands=None, sql_query=None, time_col=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    is_time_peak_valley_salary_kpi = (
        bool(time_col)
        and not has_org_entity_col
        and has_salary_signal
        and total_rows >= 2
        and bool(avg_s_cands_ts or max_s_cands)
        and (
            any(k in (user_query or "").lower() for k in ["khoảng thời gian", "giai đoạn", "thời điểm", "năm nào", "tháng nào", "quý nào", "qua các năm", "theo năm", "từng năm"])
            or any(_is_status_or_eval_column(df, c) for c in df.columns)
            or (bool(avg_s_cands_ts) and bool(max_s_cands) and bool(min_s_cands))
        )
    )

    if is_time_peak_valley_salary_kpi and time_col:
        avg_col_ts = avg_s_cands_ts[0] if avg_s_cands_ts else (max_s_cands[0] if max_s_cands else measure_cols[0])
        max_col_ts = max_s_cands[0] if max_s_cands else None
        min_col_ts = min_s_cands[0] if min_s_cands else None
        rec_col_ts = rec_cands_ts[0] if rec_cands_ts else None

        avg_ser = pd.to_numeric(df[avg_col_ts], errors="coerce").dropna()
        if not avg_ser.empty:
            pk_idx = avg_ser.idxmax()
            tr_idx = avg_ser.idxmin()
            pk_period = str(df.loc[pk_idx, time_col])
            tr_period = str(df.loc[tr_idx, time_col])
            pk_avg = float(avg_ser.loc[pk_idx])
            tr_avg = float(avg_ser.loc[tr_idx])
            growth_abs = pk_avg - tr_avg
            growth_pct = (growth_abs / tr_avg * 100.0) if tr_avg > 0 else 0.0

            t_low = str(time_col).lower()
            p_unit = "Năm" if any(k in t_low for k in ["year", "năm"]) else ("Tháng" if any(k in t_low for k in ["month", "tháng"]) else ("Quý" if any(k in t_low for k in ["quarter", "quý"]) else "Kỳ"))
            pk_disp = f"{p_unit} {pk_period}" if not pk_period.lower().startswith(p_unit.lower()) else pk_period
            tr_disp = f"{p_unit} {tr_period}" if not tr_period.lower().startswith(p_unit.lower()) else tr_period

            abs_max_sal = float(pd.to_numeric(df[max_col_ts], errors="coerce").max()) if max_col_ts else pk_avg
            abs_min_sal = float(pd.to_numeric(df[min_col_ts], errors="coerce").min()) if min_col_ts else tr_avg
            abs_spread = abs_max_sal - abs_min_sal
            tot_records = int(pd.to_numeric(df[rec_col_ts], errors="coerce").sum()) if rec_col_ts else total_rows

            first_p = str(df[time_col].iloc[0])
            last_p = str(df[time_col].iloc[-1])

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + (f"{p_unit} Lương TB Đạt Đỉnh" if not is_en else f"Peak Avg Salary {p_unit}"),
                    pk_disp,
                    delta=f"${pk_avg:,.2f} (+{growth_pct:.1f}% vs đáy)" if not is_en else f"${pk_avg:,.2f} (+{growth_pct:.1f}% vs trough)"
                )
            with c2:
                st.metric(
                    "📉 " + (f"{p_unit} Lương TB Chạm Đáy" if not is_en else f"Lowest Avg Salary {p_unit}"),
                    tr_disp,
                    delta=f"${tr_avg:,.2f} (Mức khởi điểm)" if not is_en else f"${tr_avg:,.2f} (Baseline)"
                )
            with c3:
                st.metric(
                    "🚀 " + ("Biên Độ Lương Cá Nhân (Trần - Sàn)" if not is_en else "Individual Salary Band (Max - Min)"),
                    f"${abs_max_sal:,.0f}",
                    delta=f"Sàn: ${abs_min_sal:,.0f} (Biên độ ${abs_spread:,.0f})" if not is_en else f"Floor: ${abs_min_sal:,.0f} (Spread ${abs_spread:,.0f})"
                )
            with c4:
                st.metric(
                    "🗂️ " + ("Tổng Bản Ghi Kiểm Toán" if not is_en else "Total Audited Records"),
                    f"{tot_records:,}",
                    delta=f"Chu kỳ {total_rows} {p_unit.lower()} ({first_p}–{last_p})" if not is_en else f"{total_rows} periods ({first_p}–{last_p})"
                )

            st.caption(
                f"ℹ️ **Toàn cảnh Chu kỳ Biến động Lương ({first_p}–{last_p} — {total_rows} {p_unit.lower()})**: Mặt bằng lương trung bình tăng trưởng từ mức đáy **${tr_avg:,.2f} ({tr_disp})** "
                f"lên đỉnh **${pk_avg:,.2f} ({pk_disp})** (tăng **+${growth_abs:,.2f}**, tương đương **+{growth_pct:.1f}%**). "
                + (
                    f"Xét trên toàn bộ **{tot_records:,}** bản ghi lương lịch sử, mức lương cá nhân cao nhất đạt đỉnh **${abs_max_sal:,.0f}** và mức sàn thấp nhất là **${abs_min_sal:,.0f}**."
                    if (max_col_ts and min_col_ts) else ""
                )
                if not is_en else
                f"ℹ️ **Historical Salary Cycle Overview ({first_p}–{last_p} — {total_rows} periods)**: Average salary grew from a trough of **${tr_avg:,.2f} ({tr_disp})** "
                f"to a peak of **${pk_avg:,.2f} ({pk_disp})** (**+${growth_abs:,.2f} / +{growth_pct:.1f}%** across **{tot_records:,}** salary records)."
            )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN PHÂN TÍCH CHÊNH LỆCH LƯƠNG NỘI BỘ / ĐỐI CHIẾU CAO NHẤT VS THẤP NHẤT (SALARY SPREAD / DISPARITY)
    is_stddev_in_q = any(k in (user_query or "").lower() for k in ["chuẩn", "stddev", "standard deviation", "độ phân tán", "mức lương phân tán"])
    is_commercial_spread_df = any(
        any(k in str(c).lower() for k in ["biên độ thay đổi", "tháng cao nhất", "tháng thấp nhất", "doanh thu", "doanh số", "product", "sản phẩm", "sales"])
        for c in df.columns
    )
    user_asked_spread_kpi = (
        not is_stddev_in_q
        and not is_commercial_spread_df
        and not is_time_peak_valley_salary_kpi
        and (has_org_entity_col or not time_col)
        and has_salary_signal
        and (
            any(k in (user_query or "").lower() for k in ["chênh lệch", "khoảng cách", "phân hóa", "salary spread", "spread", "gap", "biên độ", "nhóm cao nhất và nhóm thấp nhất", "cao nhất và thấp nhất", "cao nhất vs thấp nhất"]) or
            any(any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương", "biên độ chênh lệch", "salarydifference", "salary_difference", "salarygap", "salary_gap"]) for c in df.columns)
        )
    )
    spread_col_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương", "biên độ chênh lệch", "salarydifference", "salary_difference", "salarygap", "salary_gap", "spread", "diff"])]

    if user_asked_spread_kpi and (spread_col_cands or (max_s_cands and min_s_cands)):
        spread_col = spread_col_cands[0] if spread_col_cands else None
        max_s_col = max_s_cands[0] if max_s_cands else None
        min_s_col = min_s_cands[0] if min_s_cands else None
        dim_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["title", "chức danh", "position", "department", "dept_name", "phòng ban", "phòng"])), label_cols[0] if label_cols else (time_col or "Department"))
        is_title_entity = any(k in str(dim_col).lower() for k in ["title", "chức danh", "position"]) or any(k in (user_query or "").lower() for k in ["chức danh", "title", "vị trí"])
        is_time_entity = bool(time_col and dim_col == time_col)
        entity_type = "Năm" if is_time_entity else ("Chức danh" if is_title_entity else ("Phòng ban" if not is_en else "Department"))
        entity_icon = "📅" if is_time_entity else ("💼" if is_title_entity else "🏢")

        # Nếu không có sẵn cột spread_col nhưng có max_s_col và min_s_col, tính tự động
        if not spread_col and max_s_col and min_s_col:
            s_series = pd.to_numeric(df[max_s_col], errors="coerce").fillna(0) - pd.to_numeric(df[min_s_col], errors="coerce").fillna(0)
        else:
            s_series = pd.to_numeric(df[spread_col], errors="coerce").fillna(0) if spread_col else pd.Series([0]*total_rows)

        if total_rows == 1:
            row0 = df.iloc[0]
            entity_name = str(row0[dim_col]) if dim_col in df.columns else "N/A"
            s_val = float(s_series.iloc[0]) if not s_series.empty else 0.0
            max_val = float(row0[max_s_col]) if max_s_col and max_s_col in df.columns else 0.0
            min_val = float(row0[min_s_col]) if min_s_col and min_s_col in df.columns else 0.0
            ratio_max_min = (max_val / min_val) if min_val > 0 else 1.0

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    f"{entity_icon} " + (f"{entity_type} dẫn đầu" if not is_en else f"Leading {entity_type}"),
                    entity_name,
                    delta="Chênh lệch lớn nhất" if not is_en else "Largest Spread"
                )
            with c2:
                st.metric(
                    "⚖️ " + ("Chênh lệch lương" if not is_en else "Salary Spread"),
                    f"${s_val:,.0f}",
                    delta=f"Gấp {ratio_max_min:.1f} lần mức sàn" if not is_en else f"{ratio_max_min:.1f}x floor salary"
                )
            with c3:
                st.metric(
                    "🏆 " + ("Lương cao nhất" if not is_en else "Max Salary"),
                    f"${max_val:,.0f}",
                    delta=f"Đỉnh {entity_type.lower()} {entity_name}" if not is_en else f"Peak {entity_name}"
                )
            with c4:
                st.metric(
                    "📉 " + ("Lương thấp nhất" if not is_en else "Min Salary"),
                    f"${min_val:,.0f}",
                    delta=f"Sàn {entity_type.lower()} {entity_name}" if not is_en else f"Floor {entity_name}"
                )

            st.caption(
                f"ℹ️ **Phân tích Chênh lệch Lương**: {entity_type} **{entity_name}** có mức chênh lệch lương nội bộ lớn nhất toàn tổ chức là **${s_val:,.0f}** "
                f"(Lương cao nhất **${max_val:,.0f}** gấp **{ratio_max_min:.1f} lần** mức thấp nhất **${min_val:,.0f}**)."
                if not is_en else
                f"ℹ️ **Salary Spread Analysis**: {entity_type} **{entity_name}** exhibits the organization's largest internal salary gap of **${s_val:,.0f}** "
                f"(Max salary of **${max_val:,.0f}** is **{ratio_max_min:.1f}x** the base salary of **${min_val:,.0f}**)."
            )
            st.write("")
            return

        elif total_rows == 2 and not s_series.empty:
            max_idx = s_series.idxmax()
            min_idx = s_series.idxmin()

            max_d = str(df.loc[max_idx, dim_col])
            max_v = float(s_series.loc[max_idx])
            min_d = str(df.loc[min_idx, dim_col])
            min_v = float(s_series.loc[min_idx])
            gap_ext = max_v - min_v
            gap_pct = (gap_ext / min_v * 100.0) if min_v > 0 else 0.0

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Chênh lệch lớn nhất" if not is_en else "Largest Spread"),
                    max_d,
                    delta=f"${max_v:,.0f}"
                )
            with c2:
                st.metric(
                    "📉 " + ("Chênh lệch nhỏ nhất" if not is_en else "Narrowest Spread"),
                    min_d,
                    delta=f"${min_v:,.0f}"
                )
            with c3:
                st.metric(
                    "⚖️ " + ("Khoảng cách cực trị" if not is_en else "Variance Range"),
                    f"${gap_ext:,.0f}",
                    delta=f"+{gap_pct:.1f}% chênh lệch" if not is_en else f"+{gap_pct:.1f}% difference"
                )
            with c4:
                st.metric(
                    "📊 " + ("Chênh lệch bình quân" if not is_en else "Average Spread"),
                    f"${s_series.mean():,.0f}",
                    delta="2 cực trị đối chiếu" if not is_en else "2 extreme benchmarks"
                )

            st.caption(
                f"ℹ️ **Đối chiếu 2 Cực trị Chênh lệch Lương**: {entity_type} **{max_d}** có mức phân hóa lớn nhất (**${max_v:,.0f}**), "
                f"trong khi {entity_type.lower()} **{min_d}** có độ lệch hẹp nhất (**${min_v:,.0f}**, thấp hơn **${gap_ext:,.0f} (-{gap_pct:.1f}%)**)."
                if not is_en else
                f"ℹ️ **Extreme Benchmark Comparison**: {entity_type} **{max_d}** has the widest internal gap (**${max_v:,.0f}**), "
                f"while {entity_type.lower()} **{min_d}** has the narrowest gap (**${min_v:,.0f}**, difference of **${gap_ext:,.0f} (-{gap_pct:.1f}%)**)."
            )
            st.write("")
            return

        elif total_rows > 2 and not s_series.empty:
            max_idx = s_series.idxmax()
            min_idx = s_series.idxmin()
            top_d = str(df.loc[max_idx, dim_col])
            top_v = float(s_series.loc[max_idx])
            bot_d = str(df.loc[min_idx, dim_col])
            bot_v = float(s_series.loc[min_idx])
            avg_spread = float(s_series.mean())
            range_val = top_v - bot_v

            # Tìm tỷ lệ chênh lệch nếu có cột SpreadRatioPct
            ratio_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["spreadratiopct", "spread_ratio", "ratio", "tỷ lệ"])]
            top_ratio_str = ""
            if ratio_cands and max_idx in df.index:
                try:
                    r_val = float(df.loc[max_idx, ratio_cands[0]])
                    top_ratio_str = f" (+{r_val:.1f}% vs sàn)"
                except Exception:
                    pass

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Chênh lệch lớn nhất" if not is_en else "Largest Spread"),
                    top_d,
                    delta=f"${top_v:,.0f}{top_ratio_str}"
                )
            with c2:
                st.metric(
                    "📉 " + ("Chênh lệch nhỏ nhất" if not is_en else "Narrowest Spread"),
                    bot_d,
                    delta=f"${bot_v:,.0f}"
                )
            with c3:
                st.metric(
                    "📊 " + ("Mức chênh lệch TB" if not is_en else "Avg Spread"),
                    f"${avg_spread:,.0f}",
                    delta=f"Mặt bằng {total_rows} {entity_type.lower()}" if not is_en else f"Avg across {total_rows} {entity_type.lower()}s"
                )
            with c4:
                st.metric(
                    "⚖️ " + ("Biên độ phân hóa cực trị" if not is_en else "Spread Dispersion"),
                    f"${range_val:,.0f}",
                    delta="Khoảng cách Max - Min Spread" if not is_en else "Max - Min spread gap"
                )

            st.caption(
                f"ℹ️ **Khảo sát Chênh lệch Lương {total_rows} {entity_type}**: {entity_type} **{top_d}** có độ phân hóa nội bộ lớn nhất (**${top_v:,.0f}**), "
                f"{entity_type.lower()} **{bot_d}** có độ đồng đều cao nhất (**${bot_v:,.0f}**); mức chênh lệch trung bình toàn tổ chức là **${avg_spread:,.0f}** "
                f"(biên độ phân tán cực trị giữa các khối là **${range_val:,.0f}**)."
                if not is_en else
                f"ℹ️ **Salary Spread Overview across {total_rows} {entity_type}s**: **{top_d}** shows greatest disparity (**${top_v:,.0f}**), "
                f"**{bot_d}** shows highest parity (**${bot_v:,.0f}**); average organizational spread is **${avg_spread:,.0f}**."
            )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN SO SÁNH ĐA CHIỀU: QUY MÔ NHÂN SỰ & MỨC LƯƠNG TRUNG BÌNH
    is_hc_sal_comp = (
        not user_asked_spread_kpi and
        any(any(k in str(c).lower() for k in ["headcount", "totalemployees", "số lượng nhân sự", "nhân sự", "nhân viên"]) for c in measure_cols) and
        any(any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"]) for c in measure_cols) and
        total_rows > 1
    )
    return _sp_render_executive_kpi_cards_impl_s12(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

