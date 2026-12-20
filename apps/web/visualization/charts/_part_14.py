from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s3(*, active_measures=None, bar_colors=None, bench_val=None, c=None, chart_title=None, color_col=None, df=None, eff_cols=None, female_emp_cols=None, fig=None, has_non_pct_eff=None, has_pct_eff=None, has_stddev_sal=None, hc_cands=None, hover_texts=None, is_box_focus=None, is_en=None, is_margin_focus=None, is_time_series_data=None, k=None, label_name=None, lbl=None, m=None, male_emp_cols=None, max_display=None, max_label_len=None, max_sal_val=None, measure_cols=None, mgr_sal_cands=None, monetary_pnl_cols=None, non_pct_cols=None, payroll_cands_meas=None, pct_cols=None, plot_df=None, r=None, s_val=None, sal_meas=None, spread_meas=None, sub_sal_cands=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_avg_salary=None, user_asked_efficiency=None, user_asked_payroll=None, user_asked_pct=None, user_asked_pnl=None, user_asked_salary=None, user_asked_spread=None, user_asked_stddev=None, user_query=None, v=None, x=None, **_extra):
    if sub_sal_cands and mgr_sal_cands:
        sub_sal_col = sub_sal_cands[0]
        mgr_sal_col = mgr_sal_cands[0]

        diff_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["chênh lệch", "diff", "difference", "gap", "vượt", "salarydifference", "salary_difference", "salarydiff"]) and pd.api.types.is_numeric_dtype(plot_df[c])]
        if diff_cands:
            diff_col = diff_cands[0]
        else:
            plot_df["_CalcDiff"] = pd.to_numeric(plot_df[sub_sal_col], errors="coerce").fillna(0) - pd.to_numeric(plot_df[mgr_sal_col], errors="coerce").fillna(0)
            diff_col = "_CalcDiff"

        mgr_name_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["tên quản lý", "manager", "quản lý", "sếp", "trưởng phòng"]) and c != mgr_sal_col and not pd.api.types.is_numeric_dtype(plot_df[c])]
        dept_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["phòng ban", "department", "dept"]) and c != label_name and not pd.api.types.is_numeric_dtype(plot_df[c])]

        mgr_name_col = mgr_name_cands[0] if mgr_name_cands else None
        dept_col = dept_cands[0] if dept_cands else None

        if total_rows > 30:
            max_display = st.slider(
                f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                min_value=min(10, total_rows),
                max_value=total_rows,
                value=min(total_rows, MAX_BAR_CATEGORIES),
                step=5 if total_rows <= 100 else 10,
                key=f"bar_limit_mgr_sub_{turn_id}"
            )
            plot_df = plot_df.head(max_display)

        max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
        tick_angle = -35 if (max_label_len > 8 or len(plot_df) > 6) else 0

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                f"📊 1. So Sánh Mức Lương: Cấp Dưới vs Quản Lý ($)",
                f"⚖️ 2. Chênh Lệch Lương Vượt Quản Lý ($)"
            ),
            horizontal_spacing=0.12
        )

        hover_sub = []
        hover_mgr = []
        hover_diff = []
        diff_labels = []

        for _, r in plot_df.iterrows():
            sub_val = float(pd.to_numeric(r[sub_sal_col], errors="coerce") or 0)
            mgr_val = float(pd.to_numeric(r[mgr_sal_col], errors="coerce") or 0)
            d_val = float(pd.to_numeric(r[diff_col], errors="coerce") or (sub_val - mgr_val))
            d_pct = (d_val / mgr_val * 100.0) if mgr_val > 0 else 0.0

            emp_n = str(r[label_name])
            mgr_n = str(r[mgr_name_col]) if (mgr_name_col and mgr_name_col in r) else "Quản lý"
            dept_n = str(r[dept_col]) if (dept_col and dept_col in r) else ""
            dept_str = f"<br>🏢 Phòng ban: <b>{dept_n}</b>" if dept_n else ""

            hover_sub.append(
                f"👤 <b>Nhân viên: {emp_n}</b>{dept_str}<br>"
                f"💰 Lương nhân viên: <b>${sub_val:,.0f}</b><br>"
                f"👔 Quản lý trực tiếp ({mgr_n}): <b>${mgr_val:,.0f}</b><br>"
                f"🚀 <b>Cao hơn sếp: +${d_val:,.0f} (+{d_pct:.1f}%)</b>"
            )
            hover_mgr.append(
                f"👔 <b>Quản lý: {mgr_n}</b>{dept_str}<br>"
                f"💰 Lương quản lý: <b>${mgr_val:,.0f}</b><br>"
                f"👤 Nhân viên cấp dưới ({emp_n}): <b>${sub_val:,.0f}</b><br>"
                f"🔻 <b>Thấp hơn nhân viên: -${d_val:,.0f} (-{d_pct:.1f}%)</b>"
            )
            hover_diff.append(
                f"⚖️ <b>{emp_n} vs {mgr_n}</b>{dept_str}<br>"
                f"💵 Chênh lệch lương: <b>+${d_val:,.0f}</b><br>"
                f"📈 Tỷ lệ vượt lương sếp: <b>+{d_pct:.1f}%</b>"
            )
            diff_labels.append(f"+${d_val/1000:,.1f}k (+{d_pct:.0f}%)" if d_val >= 1000 else f"+${d_val:,.0f}")

        sub_texts = [f"${float(pd.to_numeric(v, errors='coerce') or 0):,.0f}" for v in plot_df[sub_sal_col]]
        mgr_texts = [f"${float(pd.to_numeric(v, errors='coerce') or 0):,.0f}" for v in plot_df[mgr_sal_col]]

        # 1. Subplot 1: Lương Cấp Dưới vs Lương Quản Lý (Grouped Bar)
        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[sub_sal_col],
                name="Lương Cấp Dưới ($)",
                marker_color="#10B981",
                text=sub_texts,
                textposition="outside",
                textfont=dict(size=11, color="#6EE7B7"),
                hovertext=hover_sub,
                hoverinfo="text"
            ),
            row=1, col=1
        )
        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[mgr_sal_col],
                name="Lương Quản Lý ($)",
                marker_color="#0068FF",
                text=mgr_texts,
                textposition="outside",
                textfont=dict(size=11, color="#93C5FD"),
                hovertext=hover_mgr,
                hoverinfo="text"
            ),
            row=1, col=1
        )

        # 2. Subplot 2: Chênh Lệch Lương
        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[diff_col],
                name="Chênh Lệch Lương ($)",
                marker_color="#FF7A00",
                text=diff_labels,
                textposition="outside",
                textfont=dict(size=11, color="#FDBA74"),
                hovertext=hover_diff,
                hoverinfo="text"
            ),
            row=1, col=2
        )

        max_sal = max(
            float(pd.to_numeric(plot_df[sub_sal_col], errors="coerce").max() or 1000),
            float(pd.to_numeric(plot_df[mgr_sal_col], errors="coerce").max() or 1000)
        )
        max_d = float(pd.to_numeric(plot_df[diff_col], errors="coerce").max() or 1000)

        fig.update_layout(
            title=f"📊 So Sánh Mức Lương: Nhân Viên Cấp Dưới vs Quản Lý Trực Tiếp & Phân Tích Chênh Lệch",
            template="plotly_dark",
            height=560,
            barmode="group",
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.25 if tick_angle != 0 else -0.18, xanchor="center", x=0.5),
            margin=dict(l=30, r=30, t=75, b=95 if tick_angle != 0 else 55)
        )
        fig.update_xaxes(type="category", tickangle=tick_angle, automargin=True)
        fig.update_yaxes(title="Mức lương ($)", tickprefix="$", range=[0, max_sal * 1.25], row=1, col=1)
        fig.update_yaxes(title="Chênh lệch lương ($)", tickprefix="$", range=[0, max_d * 1.25], row=1, col=2)

        fig = apply_veraxus_dark_theme(fig)
        return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))

    # 3.95 Ưu tiên vẽ bài toán Phân Tích Chênh Lệch Lương / Đối Chiếu Nhóm Cao Nhất vs Thấp Nhất (Salary Spread & Disparity)
    user_asked_spread = (
        any(k in uq_low for k in ["chênh lệch", "khoảng cách", "phân hóa", "salary spread", "spread", "gap", "biên độ", "nhóm cao nhất và nhóm thấp nhất", "cao nhất và thấp nhất", "cao nhất vs thấp nhất"])
        or any(any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương", "biên độ chênh lệch", "salarydifference", "salary_difference", "salarygap", "salary_gap"]) for c in df.columns)
    )
    spread_cols = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương", "biên độ chênh lệch", "salarydifference", "salary_difference", "salarygap", "salary_gap"])]
    max_s_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["maxsalary", "max_salary", "cao nhất", "lương cao nhất", "highest_salary"])]
    min_s_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["minsalary", "min_salary", "thấp nhất", "lương thấp nhất", "lowest_salary"])]
    avg_s_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["avgsalary", "avg_salary", "lương trung bình", "trung bình"]) and not any(k in str(c).lower() for k in ["min", "max", "spread", "diff"])]

    if user_asked_spread and (spread_cols or (max_s_cands and min_s_cands)):
        spread_col = spread_cols[0] if spread_cols else None
        max_s_col = max_s_cands[0] if max_s_cands else None
        min_s_col = min_s_cands[0] if min_s_cands else None
        avg_s_col = avg_s_cands[0] if avg_s_cands else None

        # Nếu chưa có spread_col nhưng có max và min, tạo cột chênh lệch
        if not spread_col and max_s_col and min_s_col:
            plot_df["_CalcSalarySpread"] = pd.to_numeric(plot_df[max_s_col], errors="coerce").fillna(0) - pd.to_numeric(plot_df[min_s_col], errors="coerce").fillna(0)
            spread_col = "_CalcSalarySpread"

        if spread_col:
            plot_df = plot_df.sort_values(spread_col, ascending=False).reset_index(drop=True)

            if total_rows > 30:
                max_display = st.slider(
                    f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                    min_value=min(10, total_rows),
                    max_value=total_rows,
                    value=min(total_rows, MAX_BAR_CATEGORIES),
                    step=5 if total_rows <= 100 else 10,
                    key=f"bar_limit_spread_{turn_id}"
                )
                plot_df = plot_df.head(max_display)

            max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
            tick_angle = -35 if (max_label_len > 7 or len(plot_df) > 6) else 0

            spread_numeric = pd.to_numeric(plot_df[spread_col], errors="coerce").dropna()
            avg_spread_bench = float(spread_numeric.mean() or 0)
            max_spread_val = float(spread_numeric.max() or 1000)

            if max_s_col and min_s_col:
                fig = make_subplots(
                    rows=1, cols=2,
                    subplot_titles=(
                        f"⚖️ 1. Chênh Lệch Lương ({format_col_title(spread_col)})",
                        f"💰 2. Khung Lương Sàn - TB - Trần theo {format_col_title(label_name)}"
                    ),
                    horizontal_spacing=0.12
                )

                bar_colors = ["#EF4444" if idx == 0 else "#0068FF" for idx in range(len(plot_df))]
                hover_spread = []
                for _, r in plot_df.iterrows():
                    v_sp = float(r[spread_col])
                    lbl = str(r[label_name])
                    r_pct = float(r["SpreadRatioPct"]) if "SpreadRatioPct" in r else ((v_sp / float(r[min_s_col]) * 100.0) if min_s_col and float(r[min_s_col]) > 0 else 0.0)
                    hover_spread.append(
                        f"<b>{lbl}</b><br>"
                        f"⚖️ Chênh lệch lương (Spread): <b>${v_sp:,.0f}</b><br>"
                        f"📈 Tỷ lệ chênh lệch: <b>+{r_pct:.1f}%</b> so với sàn<br>"
                        f"🎯 Mức chênh lệch TB toàn công ty: <b>${avg_spread_bench:,.0f}</b>"
                    )

                spread_labels = [f"${float(v)/1000:,.1f}k" if float(v) >= 1000 else f"${float(v):,.0f}" for v in plot_df[spread_col]]
                fig.add_trace(
                    go.Bar(
                        x=plot_df[label_name],
                        y=plot_df[spread_col],
                        name="Chênh Lệch Lương ($)",
                        marker_color=bar_colors,
                        text=spread_labels,
                        textposition="outside",
                        textfont=dict(size=12, color="#FFFFFF", family="Arial, Inter, sans-serif"),
                        hovertext=hover_spread,
                        hoverinfo="text"
                    ),
                    row=1, col=1
                )

                if avg_spread_bench > 0:
                    fig.add_hline(
                        y=avg_spread_bench,
                        line_dash="dash",
                        line_color="#F59E0B",
                        line_width=2.0,
                        annotation_text=f"🎯 Mức TB: ${avg_spread_bench/1000:,.1f}k",
                        annotation_position="top left",
                        annotation_font=dict(size=11, color="#F59E0B"),
                        row=1, col=1
                    )

                min_labels = [f"${float(v)/1000:,.0f}k" for v in plot_df[min_s_col]]
                fig.add_trace(
                    go.Bar(
                        x=plot_df[label_name],
                        y=plot_df[min_s_col],
                        name=f"Lương Sàn ({format_col_title(min_s_col)})",
                        marker_color="#10B981",
                        text=min_labels,
                        textposition="inside",
                        textfont=dict(size=10, color="#FFFFFF"),
                        hovertemplate=f"<b>%{{x}}</b><br>Lương Thấp Nhất (Sàn): <b>$%{{y:,.0f}}</b><extra></extra>"
                    ),
                    row=1, col=2
                )
                if avg_s_col:
                    avg_labels = [f"${float(v)/1000:,.0f}k" for v in plot_df[avg_s_col]]
                    fig.add_trace(
                        go.Bar(
                            x=plot_df[label_name],
                            y=plot_df[avg_s_col],
                            name=f"Lương TB ({format_col_title(avg_s_col)})",
                            marker_color="#F59E0B",
                            text=avg_labels,
                            textposition="inside",
                            textfont=dict(size=10, color="#FFFFFF"),
                            hovertemplate=f"<b>%{{x}}</b><br>Lương Trung Bình: <b>$%{{y:,.0f}}</b><extra></extra>"
                        ),
                        row=1, col=2
                    )
                max_labels = [f"${float(v)/1000:,.0f}k" for v in plot_df[max_s_col]]
                fig.add_trace(
                    go.Bar(
                        x=plot_df[label_name],
                        y=plot_df[max_s_col],
                        name=f"Lương Trần ({format_col_title(max_s_col)})",
                        marker_color="#8B5CF6",
                        text=max_labels,
                        textposition="outside",
                        textfont=dict(size=11, color="#C4B5FD"),
                        hovertemplate=f"<b>%{{x}}</b><br>Lương Cao Nhất (Trần): <b>$%{{y:,.0f}}</b><extra></extra>"
                    ),
                    row=1, col=2
                )

                max_ceiling = float(pd.to_numeric(plot_df[max_s_col], errors="coerce").max() or 1000)

                fig.update_layout(
                    title=f"📊 Phân Tích Chênh Lệch Mức Lương: Biên Độ Phân Hóa & Khung Sàn - Trần theo {format_col_title(label_name)}",
                    template="plotly_dark",
                    height=580,
                    barmode="group",
                    showlegend=True,
                    legend=dict(orientation="h", yanchor="bottom", y=-0.28 if tick_angle != 0 else -0.22, xanchor="center", x=0.5),
                    margin=dict(l=30, r=30, t=75, b=100 if tick_angle != 0 else 60)
                )
                fig.update_xaxes(type="category", tickangle=tick_angle, automargin=True, tickfont=dict(size=11, color="#E2E8F0"))
                fig.update_yaxes(title="Chênh lệch lương ($)", tickprefix="$", range=[0, max_spread_val * 1.2], row=1, col=1)
                fig.update_yaxes(title="Mức lương ($)", tickprefix="$", range=[0, max_ceiling * 1.2], row=1, col=2)

                fig = apply_veraxus_dark_theme(fig)
                return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))

    # 4. Ưu tiên vẽ 2 biểu đồ (Subplots) khi người dùng hỏi/dữ liệu có cả Quy mô Nhân sự (Số lượng) VÀ Mức lương / Doanh thu
    hc_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["headcount", "employeecount", "employee_count", "totalemployees", "total_employees", "số lượng nhân sự", "số nhân sự", "quy mô", "total_emp", "số lượng nhân viên", "số nhân viên", "slngnhnvin", "soluong", "số lượng", "count", "nhân sự", "nhân viên"]) and not any(k in c.lower() for k in ["male", "female", "nam", "nữ", "salary", "lương", "thu nhập"])]
    sal_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["avg", "trung bình", "salary", "lương", "thu nhập", "payroll", "quỹ", "quỹ lương", "sales", "doanh số", "amount", "revenue", "doanh thu"]) and not any(k in c.lower() for k in ["min", "thấp nhất", "diff", "chênh lệch", "gap", "spread", "vượt", "exceed", "mức vượt"]) and c not in hc_cands]
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

