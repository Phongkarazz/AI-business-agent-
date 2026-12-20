from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s2(*, active_measures=None, bar_colors=None, bench_val=None, c=None, chart_title=None, color_col=None, df=None, eff_cols=None, female_emp_cols=None, fig=None, has_non_pct_eff=None, has_pct_eff=None, has_stddev_sal=None, hover_texts=None, is_box_focus=None, is_en=None, is_margin_focus=None, is_time_series_data=None, k=None, label_name=None, m=None, male_emp_cols=None, max_display=None, max_label_len=None, measure_cols=None, monetary_pnl_cols=None, non_pct_cols=None, payroll_cands_meas=None, pct_cols=None, plot_df=None, r=None, s_val=None, sal_c=None, sal_meas=None, spread_meas=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_avg_salary=None, user_asked_efficiency=None, user_asked_payroll=None, user_asked_pct=None, user_asked_pnl=None, user_asked_salary=None, user_asked_spread=None, user_asked_stddev=None, user_query=None, v=None, x=None, **_extra):
    user_asked_outlier_tenure = (
        (
            any(k in uq_low for k in ["thâm niên", "gắn bó", "tenure"])
            and any(k in uq_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "under", "less than"])
            and any(k in uq_low for k in ["top", "cao nhất"])
            and any(k in uq_low for k in ["%", "phần trăm", "percentile"])
        ) or (
            any(any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure"]) for c in df.columns)
        )
    )
    sal_cols_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"]) and not any(k in str(c).lower() for k in ["percentile", "bách phân vị", "%"])]
    tenure_cols_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure", "years"])]
    pct_cols_cands = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"])]

    if user_asked_outlier_tenure and sal_cols_cands and tenure_cols_cands:
        sal_c = sal_cols_cands[0]
        ten_c = tenure_cols_cands[0]
        pct_c = pct_cols_cands[0] if pct_cols_cands else None

        plot_df = plot_df.sort_values(sal_c, ascending=False).reset_index(drop=True)

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                f"💰 1. Mức Lương & Bách Phân Vị Top % ({format_col_title(sal_c)})",
                f"⏱️ 2. Thâm Niên Thực Tế ({format_col_title(ten_c)})"
            ),
            horizontal_spacing=0.12
        )

        # Subplot 1: Mức Lương ($)
        hover_sal = []
        for _, r in plot_df.iterrows():
            v_s = float(pd.to_numeric(r[sal_c], errors="coerce") or 0)
            v_p = float(pd.to_numeric(r[pct_c], errors="coerce") or 0) if pct_c else 0
            lbl = str(r[label_name])
            dept_val = str(r.get("Department", r.get("Phòng Ban", "N/A")))
            title_val = str(r.get("Title", r.get("Chức Danh", "N/A")))
            hover_sal.append(
                f"<b>{lbl}</b> ({dept_val} - {title_val})<br>"
                f"💰 Mức lương: <b>${v_s:,.0f}</b><br>"
                + (f"📈 Bách phân vị: <b>Top {100.0 - v_p:.1f}% toàn công ty</b> ({v_p:.1f}%)" if pct_c else "")
            )

        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[sal_c],
                name="Mức Lương ($)",
                marker_color="#8B5CF6",
                text=plot_df[sal_c],
                texttemplate="$%{text:,.0f}",
                textposition="outside",
                hovertext=hover_sal,
                hoverinfo="text"
            ),
            row=1, col=1
        )

        max_sal_val = float(pd.to_numeric(plot_df[sal_c], errors="coerce").max() or 120000)
        fig.add_hline(
            y=100000,
            line_dash="dash",
            line_color="#10B981",
            line_width=2.0,
            annotation_text="🎯 Ngưỡng Top 5% Cty ($100,000+)",
            annotation_position="top left",
            annotation_font=dict(size=11, color="#10B981"),
            row=1, col=1
        )

        # Subplot 2: Thâm niên công tác (Năm)
        hover_ten = []
        for _, r in plot_df.iterrows():
            v_t = float(pd.to_numeric(r[ten_c], errors="coerce") or 0)
            lbl = str(r[label_name])
            hover_ten.append(
                f"<b>{lbl}</b><br>"
                f"⏱️ Thâm niên: <b>{v_t:.2f} năm</b><br>"
                f"🎯 Điều kiện lọc: <b>Dưới 3.0 năm</b>"
            )

        fig.add_trace(
            go.Bar(
                x=plot_df[label_name],
                y=plot_df[ten_c],
                name="Thâm Niên (Năm)",
                marker_color="#3B82F6",
                text=plot_df[ten_c],
                texttemplate="%{text:.2f} năm",
                textposition="outside",
                hovertext=hover_ten,
                hoverinfo="text"
            ),
            row=1, col=2
        )

        fig.add_hline(
            y=3.0,
            line_dash="dash",
            line_color="#EF4444",
            line_width=2.0,
            annotation_text="⚠️ Mốc Trần: < 3.0 Năm",
            annotation_position="top right",
            annotation_font=dict(size=11, color="#EF4444"),
            row=1, col=2
        )

        max_ten_val = float(pd.to_numeric(plot_df[ten_c], errors="coerce").max() or 3.0)

        fig.update_layout(
            title=f"📊 Hồ Sơ Nhân Sự Ngoại Lệ: Mức Lương Top % & Thâm Niên theo {format_col_title(label_name)}",
            template="plotly_dark",
            height=530,
            showlegend=False,
            margin=dict(l=30, r=30, t=75, b=60)
        )
        fig.update_xaxes(type="category", automargin=True)
        fig.update_yaxes(title="Mức Lương ($)", tickprefix="$", range=[0, max_sal_val * 1.25], row=1, col=1)
        fig.update_yaxes(title="Thâm Niên (Năm)", ticksuffix=" năm", range=[0, max(4.0, max_ten_val * 1.35)], row=1, col=2)

        fig = apply_veraxus_dark_theme(fig)
        return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))

    # 3.9 Ưu tiên vẽ bài toán Ép Lương / Nén Lương (Wage / Salary Compression)
    user_asked_compression = (
        any(k in uq_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression", "pay compression"])
        or any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "ép lương", "nén lương"]) for c in df.columns)
    )
    compression_cols = [c for c in pct_cols if any(k in str(c).lower() for k in ["compression", "nén", "ép", "wage_compression", "wagecompressionpct"])]
    if user_asked_compression and compression_cols:
        comp_col = compression_cols[0]
        user_asked_spread_in_comp = any(k in uq_low for k in ["chênh lệch", "spread", "gap", "biên độ", "khoảng cách", "cao nhất", "thấp nhất"])
        spread_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["salaryspread", "salary_spread", "spread", "chênh lệch"])]
        sal_avg_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["avg", "trung bình", "salary", "lương"]) and not any(k in c.lower() for k in ["min", "max", "thấp nhất", "cao nhất", "spread", "diff"])]
        
        if user_asked_spread_in_comp and spread_cands:
            sec_col = spread_cands[0]
            sec_title_prefix = "⚖️ 2. Chênh Lệch Lương"
        elif sal_avg_cands:
            sec_col = sal_avg_cands[0]
            sec_title_prefix = f"💰 2. {format_col_title(sec_col)}"
        elif spread_cands:
            sec_col = spread_cands[0]
            sec_title_prefix = "⚖️ 2. Chênh Lệch Lương"
        else:
            hc_cands = [c for c in non_pct_cols if any(k in c.lower() for k in ["headcount", "nhân sự", "quy mô", "employees"])]
            sec_col = hc_cands[0] if hc_cands else None
            sec_title_prefix = f"👥 2. {format_col_title(sec_col)}" if sec_col else ""

        if sec_col:
            max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
            tick_angle = -35 if (max_label_len > 7 or len(plot_df) > 6) else 0

            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=(
                    f"📊 1. Tỷ Lệ Ép Lương ({format_col_title(comp_col)})",
                    f"{sec_title_prefix} ({format_col_title(sec_col)})" if sec_title_prefix.startswith("⚖️") else sec_title_prefix
                ),
                horizontal_spacing=0.12
            )

            # Subplot 1: Tỷ lệ ép lương (Bar chart % with Alert Red/Orange)
            fig.add_trace(
                go.Bar(
                    x=plot_df[label_name],
                    y=plot_df[comp_col],
                    name=format_col_title(comp_col),
                    marker_color="#EF4444",
                    text=plot_df[comp_col],
                    texttemplate="%{text:.2f}%",
                    textposition="outside",
                    hovertemplate=f"<b>%{{x}}</b><br>{format_col_title(comp_col)}: <b>%{{y:.2f}}%</b><extra></extra>"
                ),
                row=1, col=1
            )

            # Subplot 2: Lương trung bình / Chênh lệch lương / Quy mô
            is_curr_sec = any(k in sec_col.lower() for k in ["salary", "lương", "thu nhập", "payroll", "quỹ", "sales", "doanh", "amount", "revenue", "spread", "$"])
            fig.add_trace(
                go.Bar(
                    x=plot_df[label_name],
                    y=plot_df[sec_col],
                    name=format_col_title(sec_col),
                    marker_color="#0068FF" if is_curr_sec else "#10B981",
                    text=plot_df[sec_col],
                    texttemplate="$%{text:,.0f}" if is_curr_sec else "%{text:,.0f}",
                    textposition="outside",
                    hovertemplate=f"<b>%{{x}}</b><br>{format_col_title(sec_col)}: <b>" + ("$%{y:,.2f}" if is_curr_sec else "%{y:,.0f}") + "</b><extra></extra>"
                ),
                row=1, col=2
            )

            try:
                max_comp = float(pd.to_numeric(plot_df[comp_col], errors="coerce").max() or 100)
            except Exception:
                max_comp = 100.0
            try:
                max_sec = float(pd.to_numeric(plot_df[sec_col], errors="coerce").max() or 1000)
            except Exception:
                max_sec = 1000.0

            fig.update_layout(
                title=f"📊 So Sánh Đa Chiều: Tỷ Lệ Ép Lương & {format_col_title(sec_col)} theo {format_col_title(label_name)}",
                template="plotly_dark",
                height=530,
                showlegend=False,
                margin=dict(l=30, r=30, t=75, b=95 if tick_angle != 0 else 55)
            )
            fig.update_xaxes(type="category", tickangle=tick_angle, automargin=True)
            fig.update_yaxes(title="Tỷ lệ ép lương (%)", ticksuffix="%", range=[0, min(100.0, max_comp * 1.25)], row=1, col=1)
            fig.update_yaxes(title="Mức lương ($)" if is_curr_sec else format_col_title(sec_col), tickprefix="$" if is_curr_sec else "", range=[0, max_sec * 1.22], row=1, col=2)

            fig = apply_veraxus_dark_theme(fig)
            return (True, ((True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))))

    # 3.94 Ưu tiên vẽ bài toán So Sánh Lương Quản Lý vs Lương Nhân Viên Cấp Dưới (Manager vs Subordinate Salary Comparison)
    sub_sal_cands = [
        c for c in plot_df.columns 
        if any(k in str(c).lower() for k in ["subordinatesalary", "subordinate_salary", "lương cấp dưới", "lương nhân viên", "luong cap duoi", "maxsubordinatesalary", "max_subordinate_salary", "avgsubordinatesalary", "subordinateavgsalary", "subordinate", "cấp dưới"])
        and any(k in str(c).lower() for k in ["salary", "lương", "$", "thu nhập", "pay"])
        and not any(k in str(c).lower() for k in ["manager", "quản lý", "sếp", "trưởng phòng", "diff", "difference", "chênh lệch", "gap", "vượt", "ratio", "pct", "percent", "%"])
        and pd.api.types.is_numeric_dtype(plot_df[c])
    ]
    mgr_sal_cands = [
        c for c in plot_df.columns 
        if any(k in str(c).lower() for k in ["managersalary", "manager_salary", "lương quản lý", "lương trưởng phòng", "luong quan ly", "luong truong phong", "manager", "quản lý", "trưởng phòng", "sếp"])
        and any(k in str(c).lower() for k in ["salary", "lương", "$", "thu nhập", "pay"])
        and not any(k in str(c).lower() for k in ["subordinate", "cấp dưới", "nhân viên", "diff", "difference", "chênh lệch", "gap", "vượt", "ratio", "pct", "percent", "%"])
        and pd.api.types.is_numeric_dtype(plot_df[c])
    ]
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

