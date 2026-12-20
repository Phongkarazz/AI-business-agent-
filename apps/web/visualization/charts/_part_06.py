from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_render_smart_chart_s2_b1(*, c=None, chart_override=None, df=None, label_cols=None, measure_cols=None, row_identity_col=None, time_col=None, turn_id=None, user_query=None, **_extra):
    is_en = (st.session_state.get("lang") == "en") if hasattr(st, "session_state") else False
    # 💎 Specialized Executive Insight 1: 18-Year Transfer Volume + 30-Day Rewards Combo Chart
    if (
        has_matching_col(df.columns, ["total_transfers", "totaltransfers"])
        and has_matching_col(df.columns, ["title_change_30d", "titlechange30d"])
        and has_matching_col(df.columns, ["pay_change_30d", "paychange30d"])
    ):
        fig_i1 = render_insight1_department_transfers_chart(df, user_query=user_query, turn_id=turn_id, is_en=is_en)
        if fig_i1 is not None:
            return fig_i1

    # 💎 Specialized Executive Insight 2: 9-Department Female Manager Ratio Bar Chart
    if (
        has_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (
            has_matching_col(df.columns, ["female_mgrs", "femalemgrs"])
            and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
        )
    ):
        fig_i2 = render_insight2_female_managers_chart(df, user_query=user_query, turn_id=turn_id, is_en=is_en)
        if fig_i2 is not None:
            return fig_i2

    # 💎 Specialized Executive Insight 3: 9-Department Promotion Wait Time Bar Chart
    if (
        has_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
    ):
        fig_i3 = render_insight3_promotion_wait_chart(df, user_query=user_query, turn_id=turn_id, is_en=is_en)
        if fig_i3 is not None:
            return fig_i3

    # 💎 Specialized Executive Insight 4: Salary Compression by Title Bar Chart
    if (
        has_matching_col(df.columns, ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
    ):
        fig_i4 = render_insight4_salary_compression_chart(df, user_query=user_query, turn_id=turn_id, is_en=is_en)
        if fig_i4 is not None:
            return fig_i4

    # 💎 Specialized Executive Insight 5: Manager Tenure vs Department Turnover Scatter Chart
    if (
        has_matching_col(df.columns, ["manager_tenure_years", "managertenureyears"])
        and has_matching_col(df.columns, ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    ):
        fig_i5 = render_insight5_manager_turnover_chart(df, user_query=user_query, turn_id=turn_id, is_en=is_en)
        if fig_i5 is not None:
            return fig_i5

    # Số mốc thời gian độc lập trong dữ liệu
    n_time = df[time_col].nunique(dropna=True) if time_col and time_col in df.columns else 0

    # 💎 Specialized Executive Chart A: H1 vs H2 Monthly Average Sales & Improvement Rate (Dual-Axis Combo)
    h1_c = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_c = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_c = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if chart_override == "Tự động" and h1_c is not None and h2_c is not None and imp_c is not None and len(df) >= 2:
        lbl_c = label_cols[0] if label_cols else df.columns[0]
        plot_h = df.copy()
        plot_h[h1_c] = pd.to_numeric(plot_h[h1_c], errors="coerce").fillna(0)
        plot_h[h2_c] = pd.to_numeric(plot_h[h2_c], errors="coerce").fillna(0)
        plot_h[imp_c] = pd.to_numeric(plot_h[imp_c], errors="coerce").fillna(0)
        plot_h = plot_h.sort_values(by=imp_c, ascending=False).reset_index(drop=True)

        fig_h12 = make_subplots(specs=[[{"secondary_y": True}]])
        fig_h12.add_trace(
            go.Bar(
                x=plot_h[lbl_c],
                y=plot_h[h1_c],
                name="TB Tháng 6T Đầu Năm (H1)",
                marker_color="#64748B",
                hovertemplate="<b>%{x}</b><br>TB Tháng H1: $%{y:,.2f}<extra></extra>",
            ),
            secondary_y=False,
        )
        h2_colors = ["#F59E0B" if i == 0 else "#0068FF" for i in range(len(plot_h))]
        fig_h12.add_trace(
            go.Bar(
                x=plot_h[lbl_c],
                y=plot_h[h2_c],
                name="TB Tháng 6T Cuối Năm (H2)",
                marker_color=h2_colors,
                hovertemplate="<b>%{x}</b><br>TB Tháng H2: $%{y:,.2f}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig_h12.add_trace(
            go.Scatter(
                x=plot_h[lbl_c],
                y=plot_h[imp_c],
                name="Tỷ Lệ Cải Thiện H2 vs H1 (%)",
                mode="lines+markers+text",
                line=dict(color="#10B981", width=2.8),
                marker=dict(
                    size=[11 if i == 0 else 7 for i in range(len(plot_h))],
                    color=["#F59E0B" if i == 0 else ("#10B981" if v >= 0 else "#F43F5E") for i, v in enumerate(plot_h[imp_c])],
                    line=dict(width=1.5, color="#0F172A"),
                ),
                text=[f"{v:+.1f}%" for v in plot_h[imp_c]],
                textposition="top center",
                textfont=dict(size=10, color="#10B981"),
                hovertemplate="<b>%{x}</b><br>Tỷ lệ cải thiện: %{y:+.2f}%<extra></extra>",
            ),
            secondary_y=True,
        )
        fig_h12.add_hline(y=0, line_dash="dot", line_color="#94A3B8", line_width=1, secondary_y=True)
        fig_h12.update_layout(
            title=f"So Sánh Doanh Số TB Tháng (H1 vs H2) & Tỷ Lệ Cải Thiện (%) theo {format_col_title(lbl_c)}",
            barmode="group",
            template="plotly_white",
            height=500,
            xaxis=dict(tickangle=-35, automargin=True),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=50, r=50, t=80, b=90),
        )
        fig_h12.update_yaxes(title_text="Doanh Số TB Tháng ($)", tickprefix="$", secondary_y=False)
        fig_h12.update_yaxes(title_text="Tỷ Lệ Cải Thiện (%)", ticksuffix="%", showgrid=False, secondary_y=True)
        fig_h12 = apply_veraxus_dark_theme(fig_h12)
        return _display_and_register_chart(fig_h12, df, user_query, turn_id)

    # 💎 Specialized Executive Chart B: Monthly Revenue Spread / Volatility Ranking (Horizontal Bar with Peak-to-Trough Context)
    spread_c = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_c = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_c = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if chart_override in ("Tự động", "Bar") and spread_c is not None and peak_m_c is not None and low_m_c is not None and len(df) >= 2:
        lbl_c = label_cols[0] if label_cols else df.columns[0]
        vol_c = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
        avg_m_c = next((c for c in df.columns if "doanh thu tb/tháng" in str(c).lower() or "tb/tháng" in str(c).lower()), None)
        pk_name_c = next((c for c in df.columns if "tháng đạt đỉnh" in str(c).lower()), None)
        lw_name_c = next((c for c in df.columns if "tháng chạm đáy" in str(c).lower()), None)

        plot_sp = df.copy()
        plot_sp[spread_c] = pd.to_numeric(plot_sp[spread_c], errors="coerce").fillna(0)
        plot_sp[peak_m_c] = pd.to_numeric(plot_sp[peak_m_c], errors="coerce").fillna(0)
        plot_sp[low_m_c] = pd.to_numeric(plot_sp[low_m_c], errors="coerce").fillna(0)
        plot_sp = plot_sp.sort_values(by=spread_c, ascending=True).reset_index(drop=True)

        avg_sp = float(plot_sp[spread_c].mean())
        sp_colors = [
            "#F59E0B" if i == len(plot_sp) - 1 else ("#0068FF" if float(v) >= avg_sp else "#475569")
            for i, v in enumerate(plot_sp[spread_c])
        ]
        bar_texts = []
        hover_texts = []
        for _, r in plot_sp.iterrows():
            sp_v = float(r[spread_c])
            pk_v = float(r[peak_m_c])
            lw_v = float(r[low_m_c])
            vol_v = float(pd.to_numeric(r[vol_c], errors="coerce") or 0) if vol_c else ((pk_v - lw_v) / lw_v * 100.0 if lw_v > 0 else 0)
            avg_v = float(pd.to_numeric(r[avg_m_c], errors="coerce") or 0) if avg_m_c else 0.0
            pk_m_s = f" ({r[pk_name_c]})" if pk_name_c and pd.notna(r[pk_name_c]) else ""
            lw_m_s = f" ({r[lw_name_c]})" if lw_name_c and pd.notna(r[lw_name_c]) else ""
            bar_texts.append(f"${sp_v:,.0f} (+{vol_v:.1f}%)")
            hover_texts.append(
                f"<b>{r[lbl_c]}</b><br>"
                f"• Biên độ thay đổi: <b>${sp_v:,.2f}</b><br>"
                f"• Tháng cao nhất: <b>${pk_v:,.2f}</b>{pk_m_s}<br>"
                f"• Tháng thấp nhất: <b>${lw_v:,.2f}</b>{lw_m_s}<br>"
                + (f"• Doanh thu TB/tháng: <b>${avg_v:,.2f}</b><br>" if avg_v > 0 else "")
                + f"• Tỷ lệ biến động: <b>+{vol_v:,.2f}%</b>"
            )

        fig_sp = go.Figure(
            go.Bar(
                x=plot_sp[spread_c],
                y=plot_sp[lbl_c],
                name=spread_c,
                orientation="h",
                marker_color=sp_colors,
                text=bar_texts,
                textposition="outside",
                textfont=dict(size=11, color="#E2E8F0"),
                cliponaxis=False,
                hovertext=hover_texts,
                hoverinfo="text",
            )
        )
        fig_sp.add_vline(
            x=avg_sp,
            line_dash="dash",
            line_color="#F59E0B",
            line_width=2,
            annotation_text=f"Biên độ TB (${avg_sp:,.0f})",
            annotation_position="bottom right",
            annotation_font=dict(color="#F59E0B", size=11),
        )
        max_sp = float(plot_sp[spread_c].max()) if not plot_sp.empty else 1.0
        fig_sp.update_layout(
            title=f"Xếp Hạng Biên Độ Thay Đổi Doanh Thu Tháng ($) theo {format_col_title(lbl_c)} (Năm 2021)",
            template="plotly_white",
            height=max(540, len(plot_sp) * 34 + 120),
            xaxis=dict(title="Biên Độ Thay Đổi Doanh Thu Tháng ($)", tickprefix="$", range=[0, max_sp * 1.28]),
            yaxis=dict(
                title="",
                type="category",
                categoryorder="array",
                categoryarray=plot_sp[lbl_c].tolist(),
                automargin=True,
            ),
            margin=dict(l=170, r=95, t=70, b=55),
        )
        fig_sp = apply_veraxus_dark_theme(fig_sp)
        return _display_and_register_chart(fig_sp, df, user_query, turn_id)

    # 💎 Specialized Executive Chart C: Consecutive Monthly Growth Streak Ranking
    streak_m_c = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_n_c = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    streak_g_c = next((c for c in df.columns if "tổng tăng trưởng chuỗi" in str(c).lower()), None)
    if chart_override in ("Tự động", "Bar") and streak_m_c is not None and streak_n_c is not None and streak_g_c is not None and not df.empty:
        lbl_c = label_cols[0] if label_cols else df.columns[0]
        detail_c = next((c for c in df.columns if "chi tiết" in str(c).lower()), None)
        avg_g_c = next((c for c in df.columns if "tăng trưởng tb" in str(c).lower()), None)
        plot_st = df.copy()
        plot_st[streak_g_c] = pd.to_numeric(plot_st[streak_g_c], errors="coerce").fillna(0)
        plot_st[streak_n_c] = pd.to_numeric(plot_st[streak_n_c], errors="coerce").fillna(0)
        plot_st["_StreakLabel"] = [
            f"{r[lbl_c]} ({r[streak_m_c]})" for _, r in plot_st.iterrows()
        ]
        plot_st = plot_st.sort_values(by=[streak_n_c, streak_g_c], ascending=[True, True]).reset_index(drop=True)

        st_colors = [
            "#F59E0B" if i == len(plot_st) - 1 else ("#10B981" if int(r[streak_n_c]) >= 4 else "#0068FF")
            for i, (_, r) in enumerate(plot_st.iterrows())
        ]
        st_texts = [
            f"+{float(r[streak_g_c]):,.1f}% ({int(r[streak_n_c])} tháng)"
            for _, r in plot_st.iterrows()
        ]
        st_hovers = []
        for _, r in plot_st.iterrows():
            det_s = f"<br>• Chi tiết từng tháng: {r[detail_c]}" if detail_c and pd.notna(r[detail_c]) else ""
            avg_s = f"<br>• Tăng trưởng TB/tháng: <b>+{float(pd.to_numeric(r[avg_g_c], errors='coerce') or 0):.2f}%</b>" if avg_g_c and pd.notna(r[avg_g_c]) else ""
            st_hovers.append(
                f"<b>{r[lbl_c]}</b><br>"
                f"• Chuỗi tháng tăng: <b>{r[streak_m_c]} ({int(r[streak_n_c])} tháng liên tiếp)</b><br>"
                f"• Tổng tăng trưởng chuỗi: <b>+{float(r[streak_g_c]):,.2f}%</b>"
                f"{avg_s}{det_s}"
            )
        fig_st = go.Figure(
            go.Bar(
                x=plot_st[streak_g_c],
                y=plot_st["_StreakLabel"],
                name=streak_g_c,
                orientation="h",
                marker_color=st_colors,
                text=st_texts,
                textposition="outside",
                textfont=dict(size=11, color="#E2E8F0"),
                cliponaxis=False,
                hovertext=st_hovers,
                hoverinfo="text",
            )
        )
        max_g = float(plot_st[streak_g_c].max()) if not plot_st.empty else 100.0
        fig_st.update_layout(
            title=f"Xếp Hạng Các Chuỗi Tăng Trưởng Doanh Số Liên Tiếp (≥3 Tháng) theo {format_col_title(lbl_c)}",
            template="plotly_white",
            height=max(480, len(plot_st) * 36 + 110),
            xaxis=dict(title="Tổng Tăng Trưởng Doanh Số Trong Chuỗi (%)", ticksuffix="%", range=[0, max_g * 1.28]),
            yaxis=dict(
                title="",
                type="category",
                categoryorder="array",
                categoryarray=plot_st["_StreakLabel"].tolist(),
                automargin=True,
            ),
            margin=dict(l=220, r=95, t=70, b=50),
        )
        fig_st = apply_veraxus_dark_theme(fig_st)
        return _display_and_register_chart(fig_st, df, user_query, turn_id)

    # 💎 Specialized Executive Chart D: New Product Launch Audit & Target Quarter Revenue Ranking
    launch_dt_c = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_st_c = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    qtr_rev_c = next((c for c in df.columns if "doanh số q" in str(c).lower() or "doanh số quý" in str(c).lower()), None)
    if chart_override == "Tự động" and launch_dt_c is not None and launch_st_c is not None and qtr_rev_c is not None and not df.empty:
        lbl_c = label_cols[0] if label_cols else df.columns[0]
        qtr_sh_c = next((c for c in df.columns if "tỷ trọng q" in str(c).lower() or "tỷ trọng quý" in str(c).lower()), None)
        plot_lp = df.copy()
        plot_lp[qtr_rev_c] = pd.to_numeric(plot_lp[qtr_rev_c], errors="coerce").fillna(0)
        plot_lp = plot_lp.sort_values(by=qtr_rev_c, ascending=True).reset_index(drop=True)

        avg_q_rev = float(plot_lp[qtr_rev_c].mean())
        lp_colors = [
            "#F59E0B" if i == len(plot_lp) - 1 else ("#0068FF" if float(v) >= avg_q_rev else "#475569")
            for i, v in enumerate(plot_lp[qtr_rev_c])
        ]
        lp_texts = []
        for _, r in plot_lp.iterrows():
            qv = float(r[qtr_rev_c])
            dt_s = str(r[launch_dt_c])
            sh_v = float(pd.to_numeric(r[qtr_sh_c], errors="coerce") or 0) if qtr_sh_c else 0.0
            lp_texts.append(f"${qv:,.0f} (Mở bán: {dt_s} | {sh_v:.1f}% cả năm)")

        fig_lp = go.Figure(
            go.Bar(
                x=plot_lp[qtr_rev_c],
                y=plot_lp[lbl_c],
                orientation="h",
                marker_color=lp_colors,
                text=lp_texts,
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    f"{qtr_rev_c}: $%{{x:,.2f}}<extra></extra>"
                ),
            )
        )
        fig_lp.add_vline(
            x=avg_q_rev,
            line_dash="dash",
            line_color="#F59E0B",
            line_width=2,
            annotation_text=f"TB Danh mục (${avg_q_rev:,.0f})",
            annotation_position="bottom right",
            annotation_font=dict(color="#F59E0B", size=11),
        )
        max_qv = float(plot_lp[qtr_rev_c].max()) if not plot_lp.empty else 1.0
        fig_lp.update_layout(
            title=f"Kiểm Toán Ngày Mở Bán Đầu Tiên & Xếp Hạng {qtr_rev_c} theo {format_col_title(lbl_c)}",
            template="plotly_white",
            height=max(460, len(plot_lp) * 34 + 110),
            xaxis=dict(title=str(qtr_rev_c), tickprefix="$", range=[0, max_qv * 1.38]),
            yaxis=dict(
                title="",
                type="category",
                categoryorder="array",
                categoryarray=plot_lp[lbl_c].tolist(),
                automargin=True,
            ),
            margin=dict(l=160, r=90, t=70, b=50),
        )
        fig_lp = apply_veraxus_dark_theme(fig_lp)
        return _display_and_register_chart(fig_lp, df, user_query, turn_id)
    return _sp_sp_sp_render_smart_chart_s2_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

