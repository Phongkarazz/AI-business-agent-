from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s6(*, active_measures=None, barmode_val=None, c=None, category_order=None, chart_title=None, color_col=None, color_map=None, dept_col=None, diff_col=None, diff_val=None, fig=None, is_compare_query=None, is_composition_100=None, is_employee_title_salary_comp=None, is_en=None, is_gender_salary_comp=None, is_headcount_salary_comp=None, is_headcount_stack=None, is_mgr_sub_salary_comp=None, is_pnl_comp=None, is_stddev_salary_comp=None, is_tenure_cohort_salary_comp=None, k=None, label_name=None, m_new_y=None, m_sen_y=None, meas_labels=None, mgr_name_col=None, new_yr_str=None, plot_df=None, r=None, s_val=None, sen_yr_str=None, tick_angle=None, user_query=None, v=None, x=None, **_extra):
    if is_composition_100:
        meas_labels = [format_col_title(c) for c in active_measures]
        chart_title = f"Cơ Cấu Tỷ Lệ ({', '.join(meas_labels)}) theo {format_col_title(label_name)} (100% Stacked Bar)"
    elif is_headcount_stack:
        chart_type = "Grouped Bar" if barmode_val == "group" else "Stacked Bar"
        chart_title = f"So Sánh Số Lượng Nam vs Nữ theo {format_col_title(label_name)} ({chart_type})" if is_compare_query else f"Quy mô & Cơ cấu Giới tính theo {format_col_title(label_name)} (Stacked Bar)"
    elif is_stddev_salary_comp:
        chart_title = f"So Sánh Lương Trung Bình vs Độ Lệch Chuẩn Lương theo {format_col_title(label_name)} (Grouped Bar)"
    elif is_employee_title_salary_comp:
        chart_title = f"So Sánh Lương Hiện Tại vs Lương TB Chức Danh theo {format_col_title(label_name)} (Grouped Bar)"
    elif any(any(k in c.lower() for k in ["initial", "khởi điểm", "đầu tiên"]) for c in active_measures) and any(any(k in c.lower() for k in ["current", "hiện tại"]) for c in active_measures):
        chart_title = f"So Sánh Lương Khởi Điểm vs Lương Hiện Tại theo {format_col_title(label_name)} (Grouped Bar)"
    elif is_gender_salary_comp:
        chart_title = f"So Sánh Mức Lương Trung Bình Nam vs Nữ theo {format_col_title(label_name)} (Grouped Bar)"
    elif is_mgr_sub_salary_comp:
        is_sub_avg = any(any(k in c.lower() for k in ["avg", "trung bình", "tb"]) for c in active_measures) or any(k in (user_query or "").lower() for k in ["trung bình", "avg"])
        sub_term = "Lương TB Cấp Dưới" if is_sub_avg else "Lương Cấp Dưới Cao Nhất"
        chart_title = f"So Sánh Lương Quản Lý vs {sub_term} theo {format_col_title(label_name)} (Grouped Bar)"
    elif is_tenure_cohort_salary_comp:
        m_sen_y = re.search(r"(?:kỳ cựu|thâm niên|trên|hơn|>)\s*(\d+(?:\.\d+)?)\s*năm", (user_query or "").lower())
        sen_yr_str = f">{m_sen_y.group(1)} năm" if m_sen_y else ">5 năm"
        m_new_y = re.search(r"(?:mới|dưới|ít hơn|<)\s*(\d+(?:\.\d+)?)\s*năm", (user_query or "").lower())
        new_yr_str = f"<{m_new_y.group(1)} năm" if m_new_y else "<2 năm"
        chart_title = f"So Sánh Lương TB Kỳ Cựu ({sen_yr_str}) vs Mới Vào ({new_yr_str}) theo {format_col_title(label_name)} (Grouped Bar)"
    elif is_headcount_salary_comp:
        chart_title = f"So Sánh Quy Mô Nhân Sự & Mức Lương Trung Bình theo {format_col_title(label_name)} (Grouped Bar)"
    elif any(any(k in c.lower() for k in ["indiasales", "india_sales"]) for c in active_measures) and any(any(k in c.lower() for k in ["usasales", "usa_sales"]) for c in active_measures):
        chart_title = f"So Sánh Doanh Số Thị Trường Ấn Độ vs Mỹ theo {format_col_title(label_name)} (Grouped Bar)"

    chart_title = clean_chart_title(chart_title)

    # Tự động tính góc nghiêng nhãn trục X nếu nhãn dài để không bao giờ bị cắt chữ
    max_lbl_len = max([len(str(x)) for x in plot_df[label_name]] or [0])
    if len(plot_df) <= 9 and max_lbl_len <= 18:
        tick_angle = -25 if max_lbl_len > 12 else 0
    elif max_lbl_len > 10:
        tick_angle = -30 if len(plot_df) <= 10 else -45
    else:
        tick_angle = 0 if len(plot_df) <= 8 else -45

    bar_kwargs = {
        "data_frame": plot_df,
        "x": label_name,
        "y": active_measures if len(active_measures) > 1 or not color_col else active_measures[0],
        "barmode": barmode_val,
        "title": chart_title,
        "category_orders": {label_name: category_order},
        "template": "plotly_white",
    }
    if color_col and len(active_measures) == 1:
        bar_kwargs["color"] = color_col
        if any(k in color_col.lower() for k in ["group", "nhóm", "khối"]):
            group_color_map = {}
            for g in plot_df[color_col].dropna().unique():
                g_str = str(g).lower()
                if any(k in g_str for k in ["kinh doanh", "sales", "commercial"]):
                    group_color_map[g] = "#0068FF"
                elif any(k in g_str for k in ["kỹ thuật", "tech", "development", "research", "engineering"]):
                    group_color_map[g] = "#8B5CF6"
            if group_color_map:
                bar_kwargs["color_discrete_map"] = group_color_map
    elif color_map and len(color_map) == len(active_measures):
        bar_kwargs["color_discrete_map"] = color_map

    fig = px.bar(**bar_kwargs)
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s7(*, active_measures=None, barmode_val=None, c=None, color_col=None, dept_col=None, diff_col=None, diff_val=None, fig=None, is_composition_100=None, is_employee_title_salary_comp=None, is_en=None, is_gender_salary_comp=None, is_headcount_salary_comp=None, is_headcount_stack=None, is_mgr_sub_salary_comp=None, is_pnl_comp=None, is_stddev_salary_comp=None, is_sub_avg=None, is_tenure_cohort_salary_comp=None, k=None, label_name=None, m_new_y=None, m_sen_y=None, mgr_name_col=None, new_yr_str=None, plot_df=None, r=None, s_val=None, sen_yr_str=None, tick_angle=None, user_query=None, v=None, x=None, **_extra):
    if is_composition_100 or is_headcount_stack:
        # Đổi tên hiển thị trên Legend cho thân thiện (kiểm tra Nữ trước Nam vì 'female' chứa 'male')
        for tr in fig.data:
            tr_l = str(tr.name).lower()
            if any(k in tr_l for k in ["female", "nu", "nữ", "women"]):
                tr.name = "Nữ (Female %)" if is_composition_100 else "Nữ (Female)"
            elif any(k in tr_l for k in ["male", "nam", "men"]):
                tr.name = "Nam (Male %)" if is_composition_100 else "Nam (Male)"

        # Hiển thị nhãn trực tiếp bên trong từng phân đoạn (hoặc bên ngoài nếu Grouped Bar)
        txt_tmpl = "%{y:.0f}%" if is_composition_100 else "%{y:,.0f}"
        txt_pos = "inside" if barmode_val == "stack" else "outside"
        fig.update_traces(texttemplate=txt_tmpl, textposition=txt_pos)
        layout_kwargs = dict(
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.05 if barmode_val == "group" else 1.02, xanchor="right", x=1)
        )
        if is_composition_100:
            layout_kwargs["yaxis"] = dict(range=[0, 100], ticksuffix="%", title="Tỷ lệ (%)")
        else:
            try:
                max_val = float(plot_df[active_measures].max().max() or 0)
            except Exception:
                max_val = 10.0
            y_range = [0, max(5.0, max_val * 1.25)] if barmode_val == "group" else None
            layout_kwargs["yaxis"] = dict(title="Số Lượng Nhân Sự", range=y_range)
        fig.update_layout(**layout_kwargs)

    elif is_gender_salary_comp:
        diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["salarydifference", "salary_difference", "diff", "gap"])), None)
        pct_diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["differencepercentage", "difference_percentage", "diffpct", "pct_diff"])), None)

        for tr in fig.data:
            tr_l = str(tr.name).lower()
            is_f = any(k in tr_l for k in ["female", "nu", "nữ", "women"])
            gender_label = "Nữ (Female)" if is_f else "Nam (Male)"
            tr.name = gender_label
            if diff_col and pct_diff_col:
                m_col = next((c for c in active_measures if (("female" in c.lower() or "nữ" in c.lower()) if is_f else ("male" in c.lower() or "nam" in c.lower()))), None)
                if m_col:
                    hovers = []
                    for _, r in plot_df.iterrows():
                        hovers.append(f"<b>{r[label_name]}</b><br>{gender_label}: ${float(r[m_col]):,.0f}<br>Chênh lệch: ${float(r[diff_col]):,.0f} ({float(r[pct_diff_col]):.2f}%)")
                    tr.hovertext = hovers
                    tr.hovertemplate = "%{hovertext}<extra></extra>"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 100000.0
        layout_kwargs = dict(
            yaxis=dict(title="Mức Lương Trung Bình ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        fig.update_layout(**layout_kwargs)

    elif is_mgr_sub_salary_comp:
        diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["salarydifference", "salary_difference", "diff", "gap", "chenh_lech", "chênh lệch"])), None)
        pct_diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["differencepercentage", "difference_percentage", "diffpct", "pct_diff", "tỷ lệ"])), None)
        mgr_name_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["managername", "manager_name", "quản lý", "trưởng phòng"])), None)

        is_sub_avg = any(any(k in c.lower() for k in ["avg", "trung bình", "tb"]) for c in active_measures) or any(k in (user_query or "").lower() for k in ["trung bình", "avg"])
        sub_display = "Lương TB Cấp Dưới ($)" if is_sub_avg else "Lương Cấp Dưới Cao Nhất ($)"

        for tr in fig.data:
            tr_l = str(tr.name).lower()
            is_mgr = any(k in tr_l for k in ["manager", "quản lý"])
            tr.name = "Lương Quản Lý ($)" if is_mgr else sub_display
            tr.marker.color = "#0068FF" if is_mgr else "#10B981"

            hovers = []
            m_col = next((c for c in active_measures if (any(k in c.lower() for k in ["manager", "quản lý"]) if is_mgr else any(k in c.lower() for k in ["subordinate", "cấp dưới"]))), None)
            if m_col:
                for _, r in plot_df.iterrows():
                    mgr_info = f"<br>Trưởng phòng: <b>{r[mgr_name_col]}</b>" if (mgr_name_col and mgr_name_col in r) else ""
                    gap_info = ""
                    if diff_col and diff_col in r:
                        try:
                            diff_val = float(r[diff_col])
                            pct_val = float(r[pct_diff_col]) if (pct_diff_col and pct_diff_col in r) else 0.0
                            sign = "+" if diff_val > 0 else ""
                            gap_info = f"<br>Chênh lệch: <b>{sign}${diff_val:,.0f} ({sign}{pct_val:.1f}%)</b>"
                        except Exception:
                            pass
                    val_str = f"${float(r[m_col]):,.0f}" if pd.notna(r[m_col]) else "N/A"
                    hovers.append(f"<b>{r[label_name]}</b>{mgr_info}<br>{tr.name}: {val_str}{gap_info}")
                tr.hovertext = hovers
                tr.hovertemplate = "%{hovertext}<extra></extra>"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 120000.0
        b_margin = 90 if tick_angle != 0 else 50
        layout_kwargs = dict(
            yaxis=dict(title="Mức Lương ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1.0),
            margin=dict(l=40, r=25, t=85, b=b_margin)
        )
        fig.update_layout(**layout_kwargs)

    elif is_tenure_cohort_salary_comp:
        diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["salarydifference", "salary_difference", "diff", "gap", "chenh_lech", "chênh lệch"])), None)
        pct_diff_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["differencepercentage", "difference_percentage", "diffpct", "pct_diff", "tỷ lệ"])), None)
        senior_cnt_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["seniorcount", "senior_count", "sl_ky_cuu"])), None)
        newhire_cnt_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["newhirecount", "newhire_count", "sl_moi_vao"])), None)

        m_sen_y = re.search(r"(?:kỳ cựu|thâm niên|trên|hơn|>)\s*(\d+(?:\.\d+)?)\s*năm", (user_query or "").lower())
        sen_yr_str = f">{m_sen_y.group(1)} năm" if m_sen_y else ">5 năm"
        m_new_y = re.search(r"(?:mới|dưới|ít hơn|<)\s*(\d+(?:\.\d+)?)\s*năm", (user_query or "").lower())
        new_yr_str = f"<{m_new_y.group(1)} năm" if m_new_y else "<2 năm"

        for tr in fig.data:
            tr_l = str(tr.name).lower()
            is_senior = any(k in tr_l for k in ["senior", "kỳ cựu", "ky_cuu", "cựu"])
            tr.name = f"Lương TB Kỳ Cựu ({sen_yr_str}) ($)" if is_senior else f"Lương TB Mới Vào ({new_yr_str}) ($)"
            tr.marker.color = "#0068FF" if is_senior else "#10B981"

            hovers = []
            m_col = next((c for c in active_measures if (any(k in c.lower() for k in ["senior", "kỳ cựu", "ky_cuu"]) if is_senior else any(k in c.lower() for k in ["newhire", "mới", "moi"]))), None)
            if m_col:
                for _, r in plot_df.iterrows():
                    cnt_str = ""
                    if is_senior and senior_cnt_col and senior_cnt_col in r:
                        try:
                            cnt_str = f"<br>Quy mô: <b>{int(r[senior_cnt_col]):,} người</b>"
                        except Exception:
                            pass
                    elif not is_senior and newhire_cnt_col and newhire_cnt_col in r:
                        try:
                            cnt_str = f"<br>Quy mô: <b>{int(r[newhire_cnt_col]):,} người</b>"
                        except Exception:
                            pass

                    gap_info = ""
                    if not is_senior and diff_col and diff_col in r:
                        try:
                            diff_val = float(r[diff_col])
                            pct_val = float(r[pct_diff_col]) if (pct_diff_col and pct_diff_col in r) else 0.0
                            sign = "+" if diff_val > 0 else ""
                            gap_info = f"<br>Kỳ cựu cao hơn: <b>{sign}${diff_val:,.0f} ({sign}{pct_val:.1f}%)</b>"
                        except Exception:
                            pass

                    val_str = f"${float(r[m_col]):,.0f}" if pd.notna(r[m_col]) else "N/A"
                    hovers.append(f"<b>{r[label_name]}</b><br>{tr.name}: <b>{val_str}</b>{cnt_str}{gap_info}")
                tr.hovertext = hovers
                tr.hovertemplate = "%{hovertext}<extra></extra>"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 100000.0
        b_margin = 90 if tick_angle != 0 else 50
        layout_kwargs = dict(
            yaxis=dict(title="Mức Lương Trung Bình ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1.0),
            margin=dict(l=40, r=25, t=85, b=b_margin)
        )
        fig.update_layout(**layout_kwargs)

    elif is_employee_title_salary_comp:
        surplus_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["salarysurplus", "salary_surplus", "surplus", "chênh lệch", "vượt"])), None)
        title_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["title", "chức danh"])), None)
        dept_col = next((c for c in plot_df.columns if any(k in c.lower() for k in ["dept", "department", "phòng"])), None)

        for tr in fig.data:
            tr_l = str(tr.name).lower()
            is_emp_sal = any(k in tr_l for k in ["current", "hiện tại"]) or not any(k in tr_l for k in ["title", "tb", "chức danh", "avg"])
            tr.name = "Lương Hiện Tại ($)" if is_emp_sal else "Lương TB Chức Danh ($)"
            tr.marker.color = "#0068FF" if is_emp_sal else "#10B981"

            hovers = []
            m_col = next((c for c in active_measures if (("current" in c.lower() or "hiện tại" in c.lower()) if is_emp_sal else ("title" in c.lower() or "tb" in c.lower() or "chức danh" in c.lower()))), None)
            if not m_col:
                m_col = active_measures[0] if is_emp_sal else active_measures[1]

            for _, r in plot_df.iterrows():
                title_info = f"<br>Chức danh: <b>{r[title_col]}</b>" if (title_col and title_col in r) else ""
                dept_info = f" ({r[dept_col]})" if (dept_col and dept_col in r) else ""
                gap_info = ""
                if is_emp_sal and surplus_col and surplus_col in r:
                    try:
                        s_val = float(r[surplus_col])
                        gap_info = f"<br>Vượt chuẩn: <b>+${s_val:,.0f}</b>"
                    except Exception:
                        pass
                val_str = f"${float(r[m_col]):,.0f}" if pd.notna(r[m_col]) else "N/A"
                hovers.append(f"<b>{r[label_name]}</b>{dept_info}{title_info}<br>{tr.name}: <b>{val_str}</b>{gap_info}")
            tr.hovertext = hovers
            tr.hovertemplate = "%{hovertext}<extra></extra>"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 150000.0
        b_margin = 90 if tick_angle != 0 else 50
        layout_kwargs = dict(
            yaxis=dict(title="Mức Lương ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1.0),
            margin=dict(l=40, r=25, t=85, b=b_margin)
        )
        fig.update_layout(**layout_kwargs)

    elif is_stddev_salary_comp:
        for tr in fig.data:
            tr_l = str(tr.name).lower()
            is_std = any(k in tr_l for k in ["std", "chuẩn", "độ lệch", "phân tán"])
            tr.name = "Độ Lệch Chuẩn Lương ($)" if is_std else "Lương Trung Bình ($)"
            tr.marker.color = "#EC4899" if is_std else "#0068FF"

            m_col = next((c for c in active_measures if (("std" in c.lower() or "chuẩn" in c.lower()) if is_std else ("avg" in c.lower() or "trung bình" in c.lower()))), None)
            if m_col:
                hovers = []
                for _, r in plot_df.iterrows():
                    val_str = f"${float(r[m_col]):,.0f}" if pd.notna(r[m_col]) else "N/A"
                    hovers.append(f"<b>{r[label_name]}</b><br>{tr.name}: <b>{val_str}</b>")
                tr.hovertext = hovers
                tr.hovertemplate = "%{hovertext}<extra></extra>"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 100000.0
        b_margin = 90 if tick_angle != 0 else 50
        layout_kwargs = dict(
            title=dict(x=0.01, xanchor="left", y=0.98, yanchor="top"),
            yaxis=dict(title="Mức Lương ($)", range=[0, max_val * 1.22]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.06, xanchor="right", x=1.0),
            margin=dict(l=40, r=25, t=95, b=b_margin)
        )
        fig.update_layout(**layout_kwargs)

    elif is_headcount_salary_comp:
        for tr in fig.data:
            tr_l = str(tr.name).lower()
            if any(k in tr_l for k in ["headcount", "nhân sự", "nhân viên", "employee", "totalemployees"]):
                tr.name = "Quy Mô Nhân Sự (Người)"
                tr.marker.color = "#0068FF"
                tr.texttemplate = "%{y:,.0f} ng"
                tr.textposition = "outside"
            elif any(k in tr_l for k in ["salary", "lương", "thu nhập"]):
                tr.name = "Lương Trung Bình ($)"
                tr.marker.color = "#10B981"
                tr.texttemplate = "$%{y:,.0f}"
                tr.textposition = "outside"

        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 100000.0
        layout_kwargs = dict(
            yaxis=dict(title="Quy Mô (Người) / Mức Lương ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        fig.update_layout(**layout_kwargs)

    elif is_pnl_comp:
        for tr in fig.data:
            tr_l = str(tr.name).lower()
            if any(k in tr_l for k in ["doanh thu", "sales", "revenue", "totalsales", "amount", "tiền"]):
                tr.name = "Doanh Thu ($)" if not is_en else "Revenue ($)"
                tr.marker.color = "#0068FF"
            elif any(k in tr_l for k in ["chi phí", "cost", "giá vốn", "cogs", "totalcost"]):
                tr.name = "Chi Phí ($)" if not is_en else "Cost ($)"
                tr.marker.color = "#F59E0B"
            elif any(k in tr_l for k in ["lợi nhuận", "profit", "lãi"]):
                tr.name = "Lợi Nhuận Ròng ($)" if any(k in tr_l for k in ["ròng", "net"]) else ("Lợi Nhuận ($)" if not is_en else "Net Profit ($)")
                tr.marker.color = "#10B981"

        fig.update_traces(texttemplate="$%{y:,.0f}", textposition="outside")
        try:
            max_val = float(plot_df[active_measures].max().max())
        except Exception:
            max_val = 1000000.0
        b_margin = 90 if tick_angle != 0 else 50
        layout_kwargs = dict(
            yaxis=dict(title="Số Tiền ($)", range=[0, max_val * 1.18]),
            legend=dict(title=None, orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1.0),
            margin=dict(l=40, r=25, t=85, b=b_margin)
        )
        fig.update_layout(**layout_kwargs)
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

