from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s4(*, active_measures=None, bar_colors=None, bench_val=None, c=None, chart_title=None, color_col=None, dept_col=None, df=None, diff_col=None, eff_cols=None, female_emp_cols=None, fig=None, has_non_pct_eff=None, has_pct_eff=None, has_stddev_sal=None, hc_cands=None, hover_texts=None, is_box_focus=None, is_en=None, is_margin_focus=None, is_time_series_data=None, k=None, label_name=None, lbl=None, m=None, male_emp_cols=None, max_display=None, max_label_len=None, max_sal_val=None, measure_cols=None, mgr_name_col=None, monetary_pnl_cols=None, non_pct_cols=None, payroll_cands_meas=None, pct_cols=None, plot_df=None, r=None, s_val=None, sal_cands=None, sal_meas=None, spread_meas=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_avg_salary=None, user_asked_efficiency=None, user_asked_payroll=None, user_asked_pct=None, user_asked_pnl=None, user_asked_salary=None, user_asked_spread=None, user_asked_stddev=None, user_query=None, v=None, x=None, **_extra):
    if hc_cands and sal_cands:
        hc_col = hc_cands[0]
        sal_col = sal_cands[0]

        # Kiểm tra xem có cột mức lương chuẩn / trung bình toàn công ty / benchmark không
        bench_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["toàn công ty", "toan cong ty", "mặt bằng chung", "mat bang chung", "tb chuẩn", "tb toan", "benchmark", "company_avg", "overall_avg", "avg_all", "tb chung", "mức trung bình", "mức lương tb chuẩn", "mức lương tb toàn", "overall", "mức tb"]) and c != sal_col and c != hc_col]
        diff_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["vượt", "mức vượt", "exceed", "diff", "chênh lệch", "gap"]) and c != sal_col and c != hc_col]

        bench_val = None
        bench_name = "Lương TB Toàn Công Ty" if not is_en else "Company Benchmark Avg"
        if bench_cands:
            try:
                b_series = pd.to_numeric(plot_df[bench_cands[0]], errors="coerce").dropna()
                if not b_series.empty:
                    bench_val = float(b_series.iloc[0])
                    bench_name = format_col_title(bench_cands[0])
            except Exception:
                bench_val = None

        # Nếu không có cột benchmark riêng nhưng câu hỏi liên quan đến vượt trung bình
        if bench_val is None and any(k in (user_query or "").lower() for k in ["vượt", "trên mức trung bình", "cao hơn trung bình", "mức lương trung bình", "above average", "benchmark"]):
            try:
                s_series = pd.to_numeric(plot_df[sal_col], errors="coerce").dropna()
                h_series = pd.to_numeric(plot_df[hc_col], errors="coerce").dropna()
                if not s_series.empty and not h_series.empty and h_series.sum() > 0:
                    bench_val = float((s_series * h_series).sum() / h_series.sum())
                elif not s_series.empty:
                    bench_val = float(s_series.mean())
                bench_name = "Lương TB Chuẩn" if not is_en else "Benchmark Avg"
            except Exception:
                bench_val = None

        if total_rows > 30:
            max_display = st.slider(
                f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                min_value=min(10, total_rows),
                max_value=total_rows,
                value=min(total_rows, MAX_BAR_CATEGORIES),
                step=5 if total_rows <= 100 else 10,
                key=f"bar_limit_{turn_id}"
            )
        max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
        tick_angle = -35 if (max_label_len > 7 or len(plot_df) > 6) else 0

        # Phân loại bản chất chỉ số đo lường Subplot 2 (Lương / Doanh thu / Thời gian / Số lượng)
        is_duration = any(k in sal_col.lower() for k in ["year", "năm", "day", "ngày", "month", "tháng", "tenure", "thâm niên", "time", "thời gian", "duration", "promotion", "thăng chức"])
        is_salary = (not is_duration) and any(k in sal_col.lower() for k in ["salary", "lương", "thu nhập", "payroll", "quỹ lương"])
        is_curr_sal = (not is_duration) and (is_salary or any(k in sal_col.lower() for k in ["sales", "doanh", "amount", "revenue", "spend", "cost", "chi phí", "tiền", "$"]))
        
        # Nếu là chỉ số thời gian/thâm niên, đảm bảo giá trị luôn dương (tránh lỗi inverted datediff)
        if is_duration:
            try:
                plot_df[sal_col] = pd.to_numeric(plot_df[sal_col], errors="coerce").abs()
                if bench_val is not None:
                    bench_val = abs(bench_val)
            except Exception:
                pass

        if is_duration:
            dur_unit_vn = "năm" if any(k in sal_col.lower() for k in ["year", "năm", "promotion", "tenure", "thâm niên"]) else ("ngày" if any(k in sal_col.lower() for k in ["day", "ngày"]) else ("tháng" if any(k in sal_col.lower() for k in ["month", "tháng"]) else ""))
            dur_unit_en = "years" if any(k in sal_col.lower() for k in ["year", "năm", "promotion", "tenure"]) else ("days" if any(k in sal_col.lower() for k in ["day", "ngày"]) else ("months" if any(k in sal_col.lower() for k in ["month", "tháng"]) else ""))
            unit_suffix = f" {dur_unit_vn}" if not is_en and dur_unit_vn else (f" {dur_unit_en}" if is_en and dur_unit_en else "")
            unit_label = f" ({dur_unit_vn})" if not is_en and dur_unit_vn else (f" ({dur_unit_en})" if is_en and dur_unit_en else "")
            sub2_main_title = f"⏱️ 2. Thời Gian Trung Bình ({format_col_title(sal_col)})" if not is_en else f"⏱️ 2. Average Duration ({format_col_title(sal_col)})"
            bench_suffix = f" (Mốc TB: {bench_val:.2f}{unit_suffix})" if bench_val else ""
        elif is_curr_sal:
            unit_suffix = ""
            unit_label = " ($)"
            sal_title_clean = format_col_title(sal_col)
            if is_salary:
                if any(k in sal_title_clean.lower() for k in ["lương", "salary", "thu nhập"]):
                    sub2_main_title = f"💰 2. {sal_title_clean}"
                else:
                    sub2_main_title = f"💰 2. Mức Lương Trung Bình ({sal_title_clean})" if not is_en else f"💰 2. Average Salary ({sal_title_clean})"
            else:
                sub2_main_title = f"💰 2. {sal_title_clean}"
            bench_suffix = f" (Đường mốc: ${bench_val:,.0f})" if bench_val else ""
        else:
            unit_suffix = ""
            unit_label = ""
            sub2_main_title = f"📊 2. {format_col_title(sal_col)}"
            bench_suffix = f" (Đường mốc: {bench_val:,.2f})" if bench_val else ""

        hc_title_clean = format_col_title(hc_col)
        if any(k in hc_title_clean.lower() for k in ["nhân sự", "nhân viên", "quy mô", "headcount", "số lượng"]):
            sub1_title = f"👥 1. {hc_title_clean}"
        else:
            sub1_title = f"👥 1. Quy mô Nhân sự ({hc_title_clean})" if not is_en else f"👥 1. Headcount ({hc_title_clean})"

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                sub1_title,
                f"{sub2_main_title}{bench_suffix}"
            ),
            horizontal_spacing=0.10
        )

        # 1. Subplot 1: Quy mô nhân sự (Bar chart)
        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[hc_col],
                name=format_col_title(hc_col),
                marker_color="#0068FF",
                text=plot_df[hc_col],
                texttemplate="%{text:,.0f}",
                textposition="outside",
                hovertemplate=f"<b>%{{x}}</b><br>{format_col_title(hc_col)}: <b>%{{y:,.0f}}</b> " + ("người" if not is_en else "people") + "<extra></extra>"
            ),
            row=1, col=1
        )

        # 2. Subplot 2: Chỉ số đo lường thứ 2 (Bar chart với màu sắc làm nổi bật đối tượng vượt mức TB)
        sal_numeric = pd.to_numeric(plot_df[sal_col], errors="coerce").fillna(0)
        if bench_val and bench_val > 0:
            bar_colors = ["#FF7A00" if v >= bench_val else "#64748B" for v in sal_numeric]
        else:
            bar_colors = "#FF7A00" if is_curr_sal else ("#3B82F6" if is_duration else "#10B981")

        # Chuẩn bị hovertemplate và texttemplate phong phú
        if is_duration:
            text_tpl = f"%{{text:.2f}}{unit_suffix}"
        elif is_curr_sal:
            text_tpl = "$%{text:,.0f}"
        else:
            text_tpl = "%{text:,.2f}" if (sal_numeric % 1 != 0).any() else "%{text:,.0f}"

        if bench_val and bench_val > 0:
            hover_texts = []
            for idx_r, row in plot_df.iterrows():
                v_sal = float(pd.to_numeric(row[sal_col], errors="coerce") or 0)
                lbl = str(row[label_name])
                diff_val = v_sal - bench_val
                diff_pct = (diff_val / bench_val * 100.0) if bench_val > 0 else 0.0
                if is_curr_sal:
                    v_fmt = f"${v_sal:,.2f}"
                    b_fmt = f"${bench_val:,.2f}"
                    diff_fmt = f"${diff_val:+,.2f}"
                elif is_duration:
                    v_fmt = f"{v_sal:.2f}{unit_suffix}"
                    b_fmt = f"{bench_val:.2f}{unit_suffix}"
                    diff_fmt = f"{diff_val:+.2f}{unit_suffix}"
                else:
                    v_fmt = f"{v_sal:,.2f}"
                    b_fmt = f"{bench_val:,.2f}"
                    diff_fmt = f"{diff_val:+,.2f}"

                if diff_val >= 0:
                    status_str = f"🚀 <b>" + ("Vượt TB" if not is_en else "Above Avg") + f": {diff_fmt} (+{diff_pct:.1f}%)</b>"
                else:
                    status_str = f"🔻 <b>" + ("Dưới TB" if not is_en else "Below Avg") + f": {diff_fmt} ({diff_pct:.1f}%)</b>"
                hover_texts.append(
                    f"<b>{lbl}</b><br>"
                    f"{format_col_title(sal_col)}: <b>{v_fmt}</b><br>"
                    f"🎯 {bench_name}: <b>{b_fmt}</b><br>"
                    f"{status_str}"
                )
            fig.add_trace(
                go.Bar(
                    x=plot_df[label_name],
                    y=plot_df[sal_col],
                    name=format_col_title(sal_col),
                    marker_color=bar_colors,
                    text=plot_df[sal_col],
                    texttemplate=text_tpl,
                    textposition="outside",
                    hovertext=hover_texts,
                    hoverinfo="text"
                ),
                row=1, col=2
            )
        else:
            fig.add_trace(
                go.Bar(
                    x=plot_df[label_name],
                    y=plot_df[sal_col],
                    name=format_col_title(sal_col),
                    marker_color=bar_colors,
                    text=plot_df[sal_col],
                    texttemplate=text_tpl,
                    textposition="outside",
                    hovertemplate=f"<b>%{{x}}</b><br>{format_col_title(sal_col)}: <b>" + (f"%{{y:.2f}}{unit_suffix}" if is_duration else ("$%{y:,.2f}" if is_curr_sal else "%{y:,.2f}")) + "</b><extra></extra>"
                ),
                row=1, col=2
            )

        # 3. Thêm ĐƯỜNG GIỚI HẠN MỨC TRUNG BÌNH (Reference / Threshold Line) trên Subplot 2
        if bench_val and bench_val > 0:
            if is_curr_sal:
                annot_txt = f"🎯 {bench_name}: ${bench_val:,.0f}"
            elif is_duration:
                annot_txt = f"🎯 {bench_name}: {bench_val:.2f}{unit_suffix}"
            else:
                annot_txt = f"🎯 {bench_name}: {bench_val:,.2f}"
            fig.add_hline(
                y=bench_val,
                line_dash="dash",
                line_color="#EF4444",
                line_width=2.5,
                annotation_text=annot_txt,
                annotation_position="top right",
                annotation_font=dict(size=12, color="#EF4444"),
                row=1, col=2
            )

        try:
            max_hc = float(pd.to_numeric(plot_df[hc_col], errors="coerce").max() or 100)
        except Exception:
            max_hc = 100.0
        
        sal_series = pd.to_numeric(plot_df[sal_col], errors="coerce").dropna()
        min_sal_val = float(sal_series.min() or 0.0) if not sal_series.empty else 0.0
        max_sal_val = float(sal_series.max() or 1000.0) if not sal_series.empty else 1000.0
        if bench_val:
            max_sal_val = max(max_sal_val, bench_val)
            min_sal_val = min(min_sal_val, bench_val)

        # Danh sách đối tượng vượt mức trung bình
        above_titles = []
        if bench_val:
            for idx_r, row in plot_df.iterrows():
                if float(pd.to_numeric(row[sal_col], errors="coerce") or 0) >= bench_val:
                    above_titles.append(str(row[label_name]))
        
        above_sub_str = f" (🚀 Vượt TB: {', '.join(above_titles)})" if above_titles else ""

        fig_main_title = f"📊 So Sánh Đa Chiều: {format_col_title(hc_col)} & {format_col_title(sal_col)} theo {format_col_title(label_name)}{above_sub_str}" if not is_en else f"📊 Multi-Dimensional Analysis: {format_col_title(hc_col)} & {format_col_title(sal_col)} by {format_col_title(label_name)}{above_sub_str}"

        fig.update_layout(
            title=fig_main_title,
            template="plotly_dark",
            height=530,
            showlegend=False,
            margin=dict(l=30, r=30, t=75, b=95 if tick_angle != 0 else 55)
        )
        fig.update_xaxes(type="category", tickangle=tick_angle, automargin=True)
        fig.update_yaxes(title="Số lượng (Người)" if not is_en else "Headcount (People)", range=[0, max_hc * 1.22], row=1, col=1)
        
        # Điều chỉnh dải Y-axis Subplot 2: Nếu là duration và các giá trị sát nhau (độ lệch nhỏ), zoom trục Y để thấy rõ sự khác biệt giữa các phòng ban
        if is_duration and min_sal_val > 0 and ((max_sal_val - min_sal_val) / max_sal_val < 0.25):
            spread = max_sal_val - min_sal_val
            pad = spread * 0.9 if spread > 0 else 0.5
            y_min = max(0.0, min_sal_val - pad)
            y_max = max_sal_val + pad
            fig.update_yaxes(title=format_col_title(sal_col) + unit_label, range=[y_min, y_max], row=1, col=2)
        else:
            if is_salary:
                y2_axis_title = "Mức Lương ($)" if not is_en else "Salary ($)"
            elif is_curr_sal:
                y2_clean = format_col_title(sal_col)
                y2_axis_title = y2_clean if ("$" in y2_clean or "($)" in y2_clean) else f"{y2_clean} ($)"
            else:
                y2_axis_title = format_col_title(sal_col) + unit_label
            fig.update_yaxes(title=y2_axis_title, tickprefix="$" if is_curr_sal else "", range=[0, max_sal_val * 1.25], row=1, col=2)

        fig = apply_veraxus_dark_theme(fig)
        return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))

    # 5. Xác định danh sách chỉ số đo lường (active_measures) và tiêu đề biểu đồ (Grouped / Stacked Bar)
    is_pure_pct_only = any(k in uq_low for k in ["chỉ xem tỷ lệ", "chỉ xem phần trăm", "chỉ tỷ lệ"])
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

