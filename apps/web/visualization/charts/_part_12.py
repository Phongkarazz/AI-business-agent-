from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1(*, bar_colors=None, bar_texts=None, bench_val=None, c=None, color_col=None, df=None, fig=None, hover_texts=None, is_en=None, is_time_series_data=None, k=None, label_name=None, m=None, max_p=None, measure_cols=None, non_pct_cols=None, pct_col=None, pct_cols=None, plot_df=None, r=None, s_val=None, sal_c=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_pct=None, user_asked_salary=None, user_query=None, v=None, x=None, **_extra):
    pct_cols = [c for c in measure_cols if any(k in c.lower() for k in ["pct", "percent", "rate", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "phần trăm", "%"])]
    non_total_cols = [c for c in measure_cols if not any(k in c.lower() for k in ["total", "tổng", "count_all", "all"])]
    non_pct_cols = [c for c in measure_cols if c not in pct_cols]

    # Kiểm tra xem người dùng có thực sự yêu cầu vẽ tỷ lệ/phần trăm, số lượng, hay hiệu quả kinh doanh không
    uq_low = (user_query or "").lower()
    user_asked_pct = any(k in uq_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "percent", "percentage", "cơ cấu", "tỉ trọng", "tỷ trọng", "đóng góp", "chiếm bao nhiêu", "tỷ phần"])
    user_asked_count = any(k in uq_low for k in ["số lượng", "quy mô", "bao nhiêu", "count", "headcount", "nhân viên"])
    user_asked_pnl = any(k in uq_low for k in [
        "lãi", "lỗ", "lãi, lỗ", "lãi lỗ", "chi phí", "cost", "giá vốn", "cogs", 
        "lợi nhuận ròng", "net profit", "kết quả kinh doanh", "p&l", "pnl"
    ]) or (any(k in uq_low for k in ["doanh thu"]) and any(k in uq_low for k in ["chi phí", "giá vốn", "lợi nhuận"]))
    user_asked_efficiency = any(k in uq_low for k in [
        "hiệu quả", "efficiency", "effectiveness", "năng suất", 
        "giá trị trung bình", "trung bình mỗi đơn", "trung bình mỗi hộp", 
        "order value", "per box", "per order", "aov", "performance", "profit per box",
        "lợi nhuận", "profit", "margin", "tỷ suất", "tỉ suất", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"
    ]) and not user_asked_pnl

    # Các biến nhận diện câu hỏi đo lường lương & tài chính
    user_asked_stddev = any(k in uq_low for k in ["độ lệch chuẩn", "stddev", "std", "độ phân tán", "standard deviation"])
    user_asked_spread = any(k in uq_low for k in ["chênh lệch", "biên độ", "khoảng cách", "spread", "gap", "difference", "ép lương", "áp lương", "nén lương", "compression"])
    user_asked_salary = any(k in uq_low for k in ["lương", "salary", "thu nhập", "tiền lương", "wage", "pay", "compensation", "ép lương", "nén lương"])
    user_asked_payroll = any(k in uq_low for k in ["quỹ lương", "tổng lương", "payroll", "total salary", "chi phí lương", "ngân sách lương"])
    user_asked_avg_salary = any(k in uq_low for k in ["lương trung bình", "lương bình quân", "avg salary", "average salary"])

    # Tìm các cột đo lường lương, độ lệch chuẩn, chênh lệch và quỹ lương
    sal_meas = [c for c in measure_cols if any(k in c.lower() for k in ["salary", "lương", "thu nhập", "wage", "pay", "quỹ"])]
    has_stddev_sal = [c for c in measure_cols if any(k in c.lower() for k in ["stddev", "std", "độ lệch chuẩn"])]
    spread_meas = [c for c in measure_cols if any(k in c.lower() for k in ["spread", "chênh lệch", "gap", "diff", "difference", "biên độ", "ratio", "tỷ lệ", "compression", "ép lương", "nén lương"])]
    payroll_cands_meas = [c for c in measure_cols if any(k in c.lower() for k in ["payroll", "tổng lương", "quỹ lương", "totalsalary", "total_salary", "totalsalarybudget"])]

    # Tìm các cột tiền tệ P&L (Doanh thu, Chi phí, Lợi nhuận)
    monetary_pnl_cols = [c for c in measure_cols if any(k in c.lower() for k in [
        "doanh thu", "sales", "revenue", "totalsales", "total_sales", "chi phí", "cost", "giá vốn", "cogs", "totalcost", "lợi nhuận", "profit", "lãi"
    ]) and not any(k in c.lower() for k in ["margin", "tỷ suất", "tỉ suất", "%", "per box", "perbox", "mỗi hộp"])]

    # Tìm các cột đo lường hiệu quả (Efficiency / Average / Margin / Profit) - LOẠI TRỪ các cột chi phí/giá vốn đơn thuần (Cost_per_box)
    eff_cols = [c for c in measure_cols if (any(k in c.lower() for k in [
        "avg", "ordervalue", "order_value", "profit", "margin", "lợi nhuận", "trung bình", "hiệu quả", "revenueperbox", "revenue_per_box"
    ]) or any(k in c.lower() for k in ["perbox", "per_box"])) and not any(k in c.lower() for k in ["cost", "giá vốn", "gia_von"])]

    # Tìm các cặp số lượng nhân sự Nam - Nữ tuyệt đối
    male_emp_cols = [c for c in non_pct_cols if any(k in c.lower() for k in ["maleemployees", "male_emp", "malemanagers", "male", "nam"]) and not any(k in c.lower() for k in ["female", "nu", "nữ", "department"])]
    female_emp_cols = [c for c in non_pct_cols if any(k in c.lower() for k in ["femaleemployees", "female_emp", "femalemanagers", "female", "nu", "nữ"])]

    # Nếu không có cột số lượng Nam/Nữ nhưng có cột Tổng nhân sự và Tỷ lệ Nam/Nữ:
    total_emp_col_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["totalemployees", "total_emp", "headcount", "tổng số", "total", "slngnhnvin", "count"]) and not any(k in c.lower() for k in ["male", "female", "nam", "nữ"])]
    male_pct_cands = [c for c in pct_cols if any(k in c.lower() for k in ["male", "nam"]) and not any(k in c.lower() for k in ["female", "nu", "nữ", "department"])]
    female_pct_cands = [c for c in pct_cols if any(k in c.lower() for k in ["female", "nu", "nữ"])]

    if (not male_emp_cols or not female_emp_cols) and total_emp_col_cands and male_pct_cands and female_pct_cands:
        tot_col_use = total_emp_col_cands[0]
        m_p_col = male_pct_cands[0]
        f_p_col = female_pct_cands[0]
        plot_df["MaleEmployees"] = (plot_df[m_p_col] * plot_df[tot_col_use] / 100.0).round()
        plot_df["FemaleEmployees"] = (plot_df[f_p_col] * plot_df[tot_col_use] / 100.0).round()
        male_emp_cols = ["MaleEmployees"]
        female_emp_cols = ["FemaleEmployees"]

    # Đảm bảo chart_title luôn có giá trị mặc định tránh UnboundLocalError
    chart_title = f"{format_col_title(measure_cols[0])} theo {format_col_title(label_name)}" if (measure_cols and label_name) else "Biểu đồ Cột"

    # 1. Ưu tiên vẽ Dual Axis khi người dùng hỏi so sánh Doanh số ($) và Số lượng hộp bán ra giữa các Team / đối tượng kinh doanh
    if any(k in uq_low for k in ["doanh số", "doanh thu", "sales", "tiền"]) and any(k in uq_low for k in ["hộp", "thùng", "boxes", "số lượng"]) and [c for c in non_pct_cols if any(k in c.lower() for k in ["totalsales", "sales", "amount", "revenue", "doanh thu", "doanh so"])] and [c for c in non_pct_cols if any(k in c.lower() for k in ["totalboxes", "boxes", "hộp", "thùng", "sản lượng"])]:
        sales_c = [c for c in non_pct_cols if any(k in c.lower() for k in ["totalsales", "sales", "amount", "revenue", "doanh thu", "doanh so"])][0]
        boxes_c = [c for c in non_pct_cols if any(k in c.lower() for k in ["totalboxes", "boxes", "hộp", "thùng", "sản lượng"])][0]

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[sales_c],
                name=format_col_title(sales_c),
                marker_color="#1E40AF",
                text=plot_df[sales_c],
                texttemplate="$%{text:,.0f}",
                textposition="inside" if len(plot_df) <= 12 else "none",
                insidetextanchor="middle",
                textfont=dict(color="#FFFFFF", size=11, family="sans-serif"),
                hovertemplate="<b>%{x}</b><br>" + format_col_title(sales_c) + ": <b>$%{y:,.0f}</b><extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=plot_df[label_name],
                y=plot_df[boxes_c],
                name=format_col_title(boxes_c),
                mode="lines+markers+text" if len(plot_df) <= 10 else "lines+markers",
                marker=dict(size=12, color="#FF7A00", line=dict(width=2, color="#FFFFFF")),
                line=dict(width=3.5, color="#FF7A00"),
                text=plot_df[boxes_c],
                texttemplate="%{text:,.0f} hộp",
                textposition="top center",
                cliponaxis=False,
                textfont=dict(color="#B45309", size=13, family="sans-serif"),
                hovertemplate="<b>%{x}</b><br>" + format_col_title(boxes_c) + ": <b>%{y:,.0f} hộp</b><extra></extra>",
            ),
            secondary_y=True,
        )
        try:
            max_s = float(pd.to_numeric(plot_df[sales_c], errors="coerce").max() or 1000)
        except Exception:
            max_s = 1000.0
        try:
            max_b = float(pd.to_numeric(plot_df[boxes_c], errors="coerce").max() or 100)
        except Exception:
            max_b = 100.0

        sales_title = format_col_title(sales_c).replace("($)", "").strip()
        boxes_title = format_col_title(boxes_c).replace("(Hộp)", "").strip()
        fig.update_layout(
            title=f"Biểu đồ Kết Hợp (Dual Axis): {sales_title} ($) & {boxes_title} (Hộp) theo {format_col_title(label_name)}",
            template="plotly_dark",
            xaxis=dict(type="category", automargin=True, title=format_col_title(label_name)),
            yaxis=dict(title=format_col_title(sales_c), tickprefix="$", range=[0, max_s * 1.25]),
            yaxis2=dict(title=format_col_title(boxes_c), ticksuffix=" hộp", range=[0, max_b * 1.45], showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=85, b=50)
        )
        fig = apply_veraxus_dark_theme(fig)
        return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))
    # Ưu tiên vẽ Dual Axis khi có Tổng Quỹ Lương ($) và Lương Trung Bình ($) hoặc Quy Mô Nhân Sự (Người)
    # Giúp hiển thị trực quan cả quy mô quỹ lương lẫn mức thu nhập bình quân/nhân sự mà không bị lệch thang đo (Visual Scale Contradiction)
    elif (
        (user_asked_payroll or not any(k in uq_low for k in ["quy mô", "nhân sự", "headcount", "số lượng", "số nhân viên"]))
        and [c for c in non_pct_cols if any(k in c.lower() for k in ["totalpayroll", "total_payroll", "totalsalarybudget", "total_salary_budget", "totalsalary", "total_salary", "quỹ lương", "tổng quỹ lương", "salarybudget", "salary_budget", "deptsalary", "dept_salary", "tổng chi phí lương", "totalcompanysalary", "total_company_salary", "companytotalsalary", "tổng quỹ"]) and not any(k in c.lower() for k in ["avg", "trung bình", "median", "mean"])]
        and (
            [c for c in non_pct_cols if any(k in c.lower() for k in ["avgsalary", "avg_salary", "averagesalary", "currentavgsalary", "current_avg_salary", "lương trung bình", "trung bình", "titleavgsalary", "title_avg_salary"]) and not any(k in c.lower() for k in ["totalpayroll", "total_payroll", "totalsalarybudget", "total_salary_budget", "totalsalary", "total_salary", "quỹ lương", "tổng quỹ lương", "salarybudget", "salary_budget", "deptsalary", "dept_salary", "tổng chi phí lương"])]
            or [c for c in non_pct_cols if any(k in c.lower() for k in ["headcount", "employeecount", "employee_count", "totalemployees", "total_employees", "số lượng nhân sự", "nhân sự", "quy mô", "total_emp"]) and not any(k in c.lower() for k in ["totalpayroll", "total_payroll", "totalsalarybudget", "total_salary_budget", "totalsalary", "total_salary", "quỹ lương", "tổng quỹ lương", "salarybudget", "salary_budget", "deptsalary", "dept_salary", "tổng chi phí lương"])]
        )
    ):
        p_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["totalpayroll", "total_payroll", "totalsalarybudget", "total_salary_budget", "totalsalary", "total_salary", "quỹ lương", "tổng quỹ lương", "salarybudget", "salary_budget", "deptsalary", "dept_salary", "tổng chi phí lương", "totalcompanysalary", "total_company_salary", "companytotalsalary", "tổng quỹ"]) and not any(k in c.lower() for k in ["avg", "trung bình", "median", "mean"])]
        a_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["avgsalary", "avg_salary", "averagesalary", "currentavgsalary", "current_avg_salary", "lương trung bình", "trung bình", "titleavgsalary", "title_avg_salary"]) and c not in p_cands]
        h_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["headcount", "employeecount", "employee_count", "totalemployees", "total_employees", "số lượng nhân sự", "nhân sự", "quy mô", "total_emp"]) and c not in p_cands and c not in a_cands]

        payroll_c = p_cands[0]
        if a_cands:
            secondary_c = a_cands[0]
            is_sec_sal = True
        else:
            secondary_c = h_cands[0]
            is_sec_sal = False

        if total_rows > 30:
            max_display = st.slider(
                f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                min_value=min(10, total_rows),
                max_value=total_rows,
                value=min(total_rows, MAX_BAR_CATEGORIES),
                step=5 if total_rows <= 100 else 10,
                key=f"bar_limit_{turn_id}"
            )
            plot_df = plot_df.head(max_display)

        max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
        tick_angle = -35 if (max_label_len > 8 or len(plot_df) > 8) else 0

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        bar_texts = []
        for v in plot_df[payroll_c]:
            try:
                val = float(v) if pd.notna(v) else 0.0
            except Exception:
                val = 0.0
            if abs(val) >= 1_000_000_000:
                bar_texts.append(f"${val / 1e9:,.2f}B")
            elif abs(val) >= 1_000_000:
                bar_texts.append(f"${val / 1e6:,.1f}M")
            else:
                bar_texts.append(f"${val:,.0f}")

        hover_bars = [
            f"<b>{r[label_name]}</b><br>{format_col_title(payroll_c)}: <b>${float(r[payroll_c]):,.0f}</b>"
            for _, r in plot_df.iterrows()
        ]

        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[payroll_c],
                name=format_col_title(payroll_c),
                marker_color="#1E40AF",
                text=bar_texts,
                textposition="inside" if len(plot_df) <= 12 else "none",
                insidetextanchor="middle",
                textfont=dict(color="#FFFFFF" if len(plot_df) <= 12 else "#1E40AF", size=12, family="sans-serif"),
                hovertext=hover_bars,
                hovertemplate="%{hovertext}<extra></extra>",
            ),
            secondary_y=False
        )

        if is_sec_sal:
            sec_texts = [f"${float(v):,.0f}" if pd.notna(v) else "N/A" for v in plot_df[secondary_c]]
            hover_sec = [
                f"<b>{r[label_name]}</b><br>{format_col_title(secondary_c)}: <b>${float(r[secondary_c]):,.0f}</b>"
                for _, r in plot_df.iterrows()
            ]
            sec_name = format_col_title(secondary_c)
            sec_axis_title = format_col_title(secondary_c)
            sec_tickprefix = "$"
            sec_ticksuffix = ""
        else:
            sec_texts = [f"{float(v):,.0f} ng" if pd.notna(v) else "N/A" for v in plot_df[secondary_c]]
            hover_sec = [
                f"<b>{r[label_name]}</b><br>{format_col_title(secondary_c)}: <b>{float(r[secondary_c]):,.0f} người</b>"
                for _, r in plot_df.iterrows()
            ]
            sec_name = format_col_title(secondary_c)
            sec_axis_title = format_col_title(secondary_c)
            sec_tickprefix = ""
            sec_ticksuffix = " ng"

        fig.add_trace(
            go.Scatter(
                x=plot_df[label_name],
                y=plot_df[secondary_c],
                name=sec_name,
                mode="lines+markers+text" if len(plot_df) <= 10 else "lines+markers",
                marker=dict(size=12, color="#FF7A00", line=dict(width=2, color="#FFFFFF")),
                line=dict(width=3.5, color="#FF7A00"),
                text=sec_texts,
                textposition="top center",
                hovertext=hover_sec,
                hovertemplate="%{hovertext}<extra></extra>",
                cliponaxis=False,
                textfont=dict(color="#B45309", size=13, family="sans-serif"),
            ),
            secondary_y=True
        )

        try:
            max_p = float(pd.to_numeric(plot_df[payroll_c], errors="coerce").max() or 1000)
        except Exception:
            max_p = 1000.0
        try:
            max_s = float(pd.to_numeric(plot_df[secondary_c], errors="coerce").max() or 100)
        except Exception:
            max_s = 100.0

        fig.update_layout(
            title=f"Biểu đồ Kết Hợp (Dual Axis): {format_col_title(payroll_c)} & {format_col_title(secondary_c)} theo {format_col_title(label_name)}",
            template="plotly_dark",
            xaxis=dict(type="category", tickangle=tick_angle, automargin=True, title=format_col_title(label_name)),
            yaxis=dict(title=format_col_title(payroll_c), tickprefix="$", range=[0, max_p * 1.25]),
            yaxis2=dict(title=sec_axis_title, tickprefix=sec_tickprefix, ticksuffix=sec_ticksuffix, range=[0, max_s * 1.45], showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=85, b=85 if tick_angle != 0 else 50)
        )
        fig = apply_veraxus_dark_theme(fig)
        return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))
    elif user_asked_efficiency and eff_cols:
        # Kiểm tra xem có sự xung đột đơn vị (% và $) giữa các cột hiệu quả không
        has_pct_eff = [c for c in eff_cols if any(k in c.lower() for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "%"])]
        has_non_pct_eff = [c for c in eff_cols if c not in has_pct_eff]
        
        user_asked_both = any(k in uq_low for k in ["cả hai", "cả 2", "và", "vừa", "cùng với", "kết hợp", "song song", "both"]) and (
            any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]) and any(k in uq_low for k in ["mỗi hộp", "per box", "hộp", "thùng", "mỗi đơn", "profit per box", "$"])
        )
        is_margin_focus = any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]) and not user_asked_both
        is_box_focus = any(k in uq_low for k in ["mỗi hộp", "per box", "hộp", "thùng", "perbox", "profit per box"]) and not is_margin_focus and not user_asked_both
        
        if is_box_focus and has_non_pct_eff:
            active_measures = [has_non_pct_eff[0]]
            chart_title = f"{format_col_title(has_non_pct_eff[0])} theo {format_col_title(label_name)}"
        elif is_margin_focus and has_pct_eff:
            active_measures = [has_pct_eff[0]]
            chart_title = f"{format_col_title(has_pct_eff[0])} theo {format_col_title(label_name)}"
        elif (user_asked_both or (not is_box_focus and not is_margin_focus)) and (has_pct_eff and has_non_pct_eff):
            # Biểu đồ 2 trục Y (Dual Axis Combo Chart): Bar cho % và Line cho $
            pct_col = has_pct_eff[0]
            non_pct_col = has_non_pct_eff[0]

            if total_rows > 30:
                max_display = st.slider(
                    f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                    min_value=min(10, total_rows),
                    max_value=total_rows,
                    value=min(total_rows, MAX_BAR_CATEGORIES),
                    step=5 if total_rows <= 100 else 10,
                    key=f"bar_limit_{turn_id}"
                )
                plot_df = plot_df.head(max_display)

            max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
            tick_angle = -35 if (max_label_len > 8 or len(plot_df) > 8) else 0

            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(
                go.Bar(
                    x=plot_df[label_name],
                    y=plot_df[pct_col],
                    name=format_col_title(pct_col),
                    marker_color="#1E40AF",
                    text=plot_df[pct_col],
                    texttemplate="%{text:,.2f}%",
                    textposition="inside" if len(plot_df) <= 12 else "none",
                    insidetextanchor="middle",
                    textfont=dict(color="#FFFFFF", size=11, family="sans-serif"),
                    hovertemplate="<b>%{x}</b><br>" + format_col_title(pct_col) + ": <b>%{y:,.2f}%</b><extra></extra>",
                ),
                secondary_y=False,
            )
            fig.add_trace(
                go.Scatter(
                    x=plot_df[label_name],
                    y=plot_df[non_pct_col],
                    name=format_col_title(non_pct_col),
                    mode="lines+markers+text" if len(plot_df) <= 10 else "lines+markers",
                    marker=dict(size=12, color="#FF7A00", line=dict(width=2, color="#FFFFFF")),
                    line=dict(width=3.5, color="#FF7A00"),
                    text=plot_df[non_pct_col],
                    texttemplate="$%{text:,.2f}",
                    textposition="top center",
                    cliponaxis=False,
                    textfont=dict(color="#B45309", size=13, family="sans-serif"),
                    hovertemplate="<b>%{x}</b><br>" + format_col_title(non_pct_col) + ": <b>$%{y:,.2f}</b><extra></extra>",
                ),
                secondary_y=True,
            )
            try:
                max_pct = float(pd.to_numeric(plot_df[pct_col], errors="coerce").max() or 100)
            except Exception:
                max_pct = 100.0
            try:
                max_non_pct = float(pd.to_numeric(plot_df[non_pct_col], errors="coerce").max() or 10)
            except Exception:
                max_non_pct = 10.0

            fig.update_layout(
                title=f"Biểu đồ Kết Hợp (Dual Axis): {format_col_title(pct_col)} & {format_col_title(non_pct_col)} theo {format_col_title(label_name)}",
                template="plotly_dark",
                xaxis=dict(type="category", tickangle=tick_angle, automargin=True, title=format_col_title(label_name)),
                yaxis=dict(title=format_col_title(pct_col), ticksuffix="%", range=[0, max(100.0, max_pct * 1.25)]),
                yaxis2=dict(title=format_col_title(non_pct_col), tickprefix="$", range=[0, max_non_pct * 1.45], showgrid=False),
                legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
                margin=dict(l=40, r=40, t=85, b=90 if tick_angle != 0 else 50)
            )
            fig = apply_veraxus_dark_theme(fig)
            return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))
        elif has_non_pct_eff:
            active_measures = [has_non_pct_eff[0]]
            chart_title = f"{format_col_title(has_non_pct_eff[0])} theo {format_col_title(label_name)}"
        elif has_pct_eff:
            active_measures = [has_pct_eff[0]]
            chart_title = f"{format_col_title(has_pct_eff[0])} theo {format_col_title(label_name)}"
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

