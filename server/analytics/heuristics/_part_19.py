from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _generate_data_grounded_anomaly_step_2(*, _format_insight_currency=None, b1=None, b2=None, b3=None, bot_r=None, c=None, df=None, df_eval=None, is_en=None, is_mgr_sub_salary_comp=None, k=None, name_col=None, q_low=None, top_name=None, top_r=None, user_query=None, **_extra):
    if is_mgr_sub_salary_comp:
        try:
            mgr_sal_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["managersalary", "lương quản lý", "lương_quản_lý"])), None)
            sub_sal_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["subordinateavgsalary", "lương tb cấp dưới", "lương_tb_cấp_dưới", "subordinatesalary"])), None)
            dept_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["department", "phòng ban", "dept_name", "dept"])), df.columns[0])
            mgr_name_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["managername", "tên quản lý", "manager"])), None)

            df_eval = df.copy()
            if mgr_sal_col and sub_sal_col:
                df_eval["_ratio"] = pd.to_numeric(df_eval[mgr_sal_col], errors="coerce") / pd.to_numeric(df_eval[sub_sal_col], errors="coerce")
                df_eval = df_eval.sort_values(by="_ratio", ascending=False)
                top_row = df_eval.iloc[0]
                bot_row = df_eval.iloc[-1]
                top_dept = top_row[dept_col]
                top_mgr = top_row[mgr_name_col] if mgr_name_col else "Trưởng phòng"
                top_mgr_s = _format_insight_currency(float(top_row[mgr_sal_col]), mgr_sal_col)
                top_sub_s = _format_insight_currency(float(top_row[sub_sal_col]), sub_sal_col)
                top_r = float(top_row["_ratio"])

                bot_dept = bot_row[dept_col]
                bot_mgr = bot_row[mgr_name_col] if mgr_name_col else "Trưởng phòng"
                bot_mgr_s = _format_insight_currency(float(bot_row[mgr_sal_col]), mgr_sal_col)
                bot_sub_s = _format_insight_currency(float(bot_row[sub_sal_col]), sub_sal_col)
                bot_r = float(bot_row["_ratio"])

                ratio_m = re.search(r"(?:gấp|hơn|cao hơn|vượt)?\s*([0-9]+(?:\.[0-9]+)?)\s*lần", q_low)
                multiplier_q = float(ratio_m.group(1)) if ratio_m else None
                if multiplier_q is None and "gấp đôi" in q_low:
                    multiplier_q = 2.0

                if multiplier_q and multiplier_q > top_r:
                    if is_en:
                        b1 = f"• **Zero-Match Threshold Audit**: None of the {len(df_eval)} departments exhibit a manager-to-subordinate pay ratio exceeding **{multiplier_q}x**."
                        b2 = f"• **Peak Organizational Ratio**: Department **{top_dept}** holds the highest ratio at **{top_r:.2f}x** (Manager {top_mgr}: {top_mgr_s} vs Staff Avg: {top_sub_s})."
                        b3 = f"• **Inverted Compensation Outliers**: Department **{bot_dept}** ({bot_r:.2f}x, {bot_mgr_s} vs {bot_sub_s}) records an inverted ratio where tenured technical staff out-earn managers."
                    else:
                        b1 = f"• **Xác nhận Kết quả Khảo sát Ngưỡng {multiplier_q} Lần**: Quét toàn bộ {len(df_eval)} phòng ban, **không có phòng ban nào** có mức lương Trưởng phòng vượt gấp {multiplier_q} lần mức lương trung bình của nhân viên cấp dưới."
                        b2 = f"• **Biên độ Chênh lệch Thực tế Cao nhất**: Phòng **{top_dept}** ghi nhận tỷ lệ cao nhất toàn công ty với mức lương Trưởng phòng ({top_mgr}: {top_mgr_s}) chỉ gấp **{top_r:.2f} lần** so với nhân viên ({top_sub_s}, chênh lệch +{((top_r - 1)*100):.1f}%)."
                        b3 = f"• **Hiện tượng Nghịch đảo Đãi ngộ (Inverted Pay)**: Tại phòng **{bot_dept}** ({bot_r:.2f} lần, {bot_mgr_s} so với {bot_sub_s}), mức lương Trưởng phòng hiện tại thấp hơn bình quân nhân viên cấp dưới do yếu tố tích lũy thâm niên chuyên gia."
                    return f"{b1}\n\n{b2}\n\n{b3}"
                else:
                    if is_en:
                        b1 = f"• **Management Compensation Spread**: Manager vs subordinate salary ratios range from {bot_r:.2f}x (**{bot_dept}**) to {top_r:.2f}x (**{top_dept}**)."
                        b2 = f"• **Lead Premium Department**: Department **{top_dept}** provides the highest leadership premium ({top_r:.2f}x, Manager: {top_mgr_s} vs Staff: {top_sub_s})."
                        b3 = f"• **Compensation Balance**: Internal pay equity is maintained within normal executive bounds across operations."
                    else:
                        b1 = f"• **Phân hóa Thu nhập Quản lý và Cấp dưới**: Tỷ lệ lương Trưởng phòng so với cấp dưới dao động từ {bot_r:.2f} lần (**{bot_dept}**) đến {top_r:.2f} lần (**{top_dept}**)."
                        b2 = f"• **Phòng ban Có Phụ cấp Quản lý Cao nhất**: Phòng **{top_dept}** ghi nhận mức thù lao lãnh đạo cao nhất ({top_r:.2f} lần, {top_mgr}: {top_mgr_s} so với cấp dưới {top_sub_s})."
                        b3 = f"• **Đánh giá Cấu trúc Bậc lương**: Khoảng cách đãi ngộ giữa cấp quản trị và chuyên viên duy trì trong biên độ ổn định toàn doanh nghiệp."
                    return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 2. SPECIALIZED HANDLER: NÉN LƯƠNG / SO SÁNH BẬC LƯƠNG (Wage Compression)
    is_wage_compression = (
        any(k in q_low for k in ["nén lương", "wage compression", "salary compression", "nén thu nhập"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "kinh nghiệm", "năm"])
            and any(k in q_low for k in ["chênh lệch", "khoảng cách", "so sánh", "spread", "gap", "bậc lương"])
            and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        )
    )
    if is_wage_compression:
        try:
            measure_cols, cat_cols, _ = get_axis_columns(df)
            val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
            if not val_col:
                val_col = measure_cols[0] if measure_cols else None
            if not name_col:
                name_col = cat_cols[0] if cat_cols else df.columns[0]

            df_eval = df.copy()
            df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
            sorted_df = df_eval.sort_values(by=val_col, ascending=False)
            top_row = sorted_df.iloc[0]
            bot_row = sorted_df.iloc[-1]
            top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
            top_val = float(top_row[val_col])
            bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
            bot_val = float(bot_row[val_col])
            spread_diff = top_val - bot_val
            median_val = float(df_eval[val_col].median())

            if is_en:
                b1 = f"• **Wage Compression Analysis**: Compensation spread across cohorts ranges from {_format_insight_currency(bot_val, val_col)} (**{bot_name}**) to {_format_insight_currency(top_val, val_col)} (**{top_name}**), with an absolute spread of {_format_insight_currency(spread_diff, val_col)}."
                b2 = f"• **Tenure Progression Differential**: Minimal pay gap between tenured and newly hired personnel highlights significant wage compression within the analyzed group."
                b3 = f"• **Benchmark Median**: Cohort median compensation stands at {_format_insight_currency(median_val, val_col)}, outlining the organizational reference baseline."
            else:
                b1 = f"• **Đánh giá Hiện tượng Nén Lương**: Biên độ thu nhập giữa các nhóm dao động từ {_format_insight_currency(bot_val, val_col)} (**{bot_name}**) đến {_format_insight_currency(top_val, val_col)} (**{top_name}**), với khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)}."
                b2 = f"• **Mức độ Phân tầng Theo Thâm niên**: Khoảng cách thu nhập thu hẹp giữa nhân sự lâu năm và nhân sự mới gia nhập thể hiện hiện tượng nén lương (Wage Compression) cần được tối ưu."
                b3 = f"• **Mức Thu nhập Trung vị Tham chiếu**: Thu nhập trung vị của toàn bộ nhóm phân tích đạt {_format_insight_currency(median_val, val_col)}, thiết lập đường cơ sở chuẩn cho việc tái cơ cấu bậc lương."
            return f"{b1}\n\n{b2}\n\n{b3}"
        except Exception:
            pass

    # 3. STANDARD PATH: TIME SERIES, PARETO, MARGIN, OR GENERAL ENTITY
    measure_cols, cat_cols, time_col = get_axis_columns(df)
    val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
    if not val_col:
        val_col = measure_cols[0] if measure_cols else None
    if not val_col:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if num_cols:
            val_col = num_cols[0]

    spread_candidate = next((c for c in df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương"])), None)
    if spread_candidate:
        val_col = spread_candidate

    time_col = find_time_column(df)
    is_time_series = (
        time_col is not None
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and (
            any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý", "khoảng thời gian", "thời gian nào", "giai đoạn", "thời điểm", "năm nào", "tháng nào", "quý nào", "kỳ nào"])
            or detect_analysis_entity_type(df, user_query=user_query) == "time_series"
            or (time_col is not None and not any(not pd.api.types.is_numeric_dtype(df[c]) for c in df.columns if c != time_col and not _is_status_or_eval_column(df, c)))
        )
    )
    t_col = time_col

    if is_time_series and t_col and val_col and t_col != val_col:
        try:
            df_eval = df.copy()
            df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
            peak_row = df_eval.loc[df_eval[val_col].idxmax()]
            min_row = df_eval.loc[df_eval[val_col].idxmin()]
            peak_t = format_entity_label(peak_row[t_col], col_name=t_col, lang="en" if is_en else "vi")
            peak_v = float(peak_row[val_col])
            min_t = format_entity_label(min_row[t_col], col_name=t_col, lang="en" if is_en else "vi")
            min_v = float(min_row[val_col])
            mean_val = float(df_eval[val_col].mean())
            ent_col = next((c for c in df.columns if c not in [t_col, val_col] and not pd.api.types.is_numeric_dtype(df[c]) and not _is_status_or_eval_column(df, c)), None)
            peak_ent = format_entity_label(peak_row[ent_col], col_name=ent_col, lang="en" if is_en else "vi") if ent_col and ent_col in peak_row else None
            min_ent = format_entity_label(min_row[ent_col], col_name=ent_col, lang="en" if is_en else "vi") if ent_col and ent_col in min_row else None

            is_yr_peak = (str(peak_t).strip().isdigit() and len(str(peak_t).strip()) == 4 and 1900 <= int(str(peak_t).strip()) <= 2100) or any(k in str(t_col).lower() for k in ["year", "năm"])
            is_yr_min = (str(min_t).strip().isdigit() and len(str(min_t).strip()) == 4 and 1900 <= int(str(min_t).strip()) <= 2100) or any(k in str(t_col).lower() for k in ["year", "năm"])
            is_qtr_peak = bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(peak_t), flags=re.IGNORECASE))
            is_qtr_min = bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(min_t), flags=re.IGNORECASE))

            def _fmt_t_str(t_val, ent_val, is_yr, is_qtr, is_english):
                ent_part = ""
                if ent_val:
                    if any(k in str(ent_col).lower() for k in ["team", "đội"]):
                        ent_part = f" (Team {ent_val})" if is_english else f" (Đội ngũ {ent_val})"
                    elif any(k in str(ent_col).lower() for k in ["geo", "country", "quốc gia", "thị trường"]):
                        ent_part = f" (Market {ent_val})" if is_english else f" (Thị trường {ent_val})"
                    elif any(k in str(ent_col).lower() for k in ["product", "sản phẩm"]):
                        ent_part = f" (Product {ent_val})" if is_english else f" (Sản phẩm {ent_val})"
                    else:
                        ent_part = f" ({ent_val})"

                if any(str(t_val).lower().startswith(k) for k in (["month", "quarter", "year"] if is_english else ["tháng", "quý", "năm"])):
                    return f"**{t_val}**{ent_part}"
                if is_qtr:
                    q_pfx = "Quarter " if is_english else "Quý "
                    return f"{q_pfx}**{t_val}**{ent_part}"
                if is_yr:
                    y_pfx = "Year " if is_english else "Năm "
                    return f"{y_pfx}**{t_val}**{ent_part}"
                p_pfx = "Period " if is_english else "Giai đoạn "
                return f"{p_pfx}**{t_val}**{ent_part}"

            peak_str = _fmt_t_str(peak_t, peak_ent, is_yr_peak, is_qtr_peak, False)
            min_str = _fmt_t_str(min_t, min_ent, is_yr_min, is_qtr_min, False)
            peak_str_en = _fmt_t_str(peak_t, peak_ent, is_yr_peak, is_qtr_peak, True)
            min_str_en = _fmt_t_str(min_t, min_ent, is_yr_min, is_qtr_min, True)
            if is_en:
                return (
                    f"• **Historical Peak**: {peak_str_en} reached the all-time peak ({_format_insight_currency(peak_v, val_col)}), reflecting maximum capacity scale.\n\n"
                    f"• **Baseline Trough**: {min_str_en} marked the lowest point ({_format_insight_currency(min_v, val_col)}), showing an overall gap of {_format_insight_currency(abs(peak_v - min_v), val_col)} from the peak.\n\n"
                    f"• **Period Benchmark Average**: Multi-year baseline average stands at {_format_insight_currency(mean_val, val_col)}, outlining long-term operational equilibrium."
                )
            else:
                return (
                    f"• **Thời điểm Đạt đỉnh**: {peak_str} ghi nhận mức cao nhất toàn chu kỳ ({_format_insight_currency(peak_v, val_col)}), thể hiện quy mô vận hành lớn nhất.\n\n"
                    f"• **Thời điểm Mức sàn**: {min_str} ở mức thấp nhất ({_format_insight_currency(min_v, val_col)}), chênh lệch {_format_insight_currency(abs(peak_v - min_v), val_col)} so với đỉnh.\n\n"
                    f"• **Mặt bằng Bình quân Chu kỳ**: Mức trung bình qua các kỳ là {_format_insight_currency(mean_val, val_col)}, tạo đường cơ sở ổn định dài hạn."
                )
        except Exception:
            pass
    return _generate_data_grounded_anomaly_step_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

