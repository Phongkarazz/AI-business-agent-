from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b3(*, c=None, clean_time=None, diff_unit_or_scale=None, k=None, m1_low=None, m2_low=None, measure_cols=None, sorted_df=None, time_col=None, time_range_str=None, **_extra):
    m1, m2 = measure_cols[0], measure_cols[1]
    clean_m1 = format_col_title(m1)
    clean_m2 = format_col_title(m2)
    m1_low = str(m1).lower()
    m2_low = str(m2).lower()
    is_curr1 = any(k in m1_low for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
    is_curr2 = any(k in m2_low for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
    is_vnd1 = is_curr1 and is_vnd_context_dataframe(sorted_df, str(m1))
    is_vnd2 = is_curr2 and is_vnd_context_dataframe(sorted_df, str(m2))
    is_pct1 = any(k in m1_low for k in ["margin", "tỷ suất", "tỉ suất", "%", "pct", "percent", "rate", "ratio"])
    is_pct2 = any(k in m2_low for k in ["margin", "tỷ suất", "tỉ suất", "%", "pct", "percent", "rate", "ratio"])

    max1 = sorted_df[m1].abs().max() if pd.api.types.is_numeric_dtype(sorted_df[m1]) and not sorted_df[m1].dropna().empty else 1
    max2 = sorted_df[m2].abs().max() if pd.api.types.is_numeric_dtype(sorted_df[m2]) and not sorted_df[m2].dropna().empty else 1
    scale_ratio = (max1 / max2) if (max1 and max2 and max2 > 0) else 1

    diff_unit_or_scale = (is_curr1 != is_curr2) or (is_pct1 != is_pct2) or (scale_ratio > 2.5 or scale_ratio < 0.4)

    if diff_unit_or_scale:
        chart_title = f"Xu hướng {clean_m1} & {clean_m2} qua từng {clean_time}{time_range_str}"
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        ht1 = "%{y:,.0f} đ" if is_vnd1 else ("$%{y:,.2f}" if is_curr1 else ("%{y:.1f}%" if is_pct1 else "%{y:,.0f}"))
        ht2 = "%{y:,.0f} đ" if is_vnd2 else ("$%{y:,.2f}" if is_curr2 else ("%{y:.1f}%" if is_pct2 else "%{y:,.0f}"))
        fig.add_trace(
            go.Scatter(
                x=sorted_df[time_col],
                y=sorted_df[m1],
                name=clean_m1,
                mode="lines+markers",
                line=dict(width=3, color="#0068FF"),
                marker=dict(size=8, color="#0068FF"),
                hovertemplate=f"<b>{clean_time} %{{x}}</b><br>{clean_m1}: {ht1}<extra></extra>"
            ),
            secondary_y=False
        )
        fig.add_trace(
            go.Scatter(
                x=sorted_df[time_col],
                y=sorted_df[m2],
                name=clean_m2,
                mode="lines+markers",
                line=dict(width=3, color="#FF7A00"),
                marker=dict(size=8, color="#FF7A00"),
                hovertemplate=f"<b>{clean_time} %{{x}}</b><br>{clean_m2}: {ht2}<extra></extra>"
            ),
            secondary_y=True
        )
        fig.update_layout(
            title=chart_title,
            template="plotly_white",
            yaxis=dict(
                title=clean_m1,
                tickprefix="" if is_vnd1 else ("$" if is_curr1 else ""),
                ticksuffix=" đ" if is_vnd1 else ("%" if is_pct1 else ""),
                showgrid=True
            ),
            yaxis2=dict(
                title=clean_m2,
                tickprefix="" if is_vnd2 else ("$" if is_curr2 else ""),
                ticksuffix=" đ" if is_vnd2 else ("%" if is_pct2 else ""),
                showgrid=False
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="right", x=1),
            margin=dict(l=30, r=30, t=75, b=60)
        )
    else:
        chart_title = f"Xu hướng qua từng {clean_time}{time_range_str}"
        labels_map = {c: format_col_title(c) for c in measure_cols}
        fig = px.line(
            sorted_df,
            x=time_col,
            y=measure_cols,
            markers=True,
            title=chart_title,
            template="plotly_white",
            color_discrete_sequence=["#0068FF", "#FF7A00"],
            labels=labels_map
        )
        fig.update_traces(line=dict(width=3), marker=dict(size=8))
        fig.for_each_trace(lambda t: t.update(name=format_col_title(t.name)))
        fig.update_layout(legend_title_text="")
    return (k, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale"))


def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b4(*, c=None, clean_time=None, k=None, measure_cols=None, sorted_df=None, tick_angle=None, time_col=None, time_range_str=None, vol_c=None, **_extra):
    curr_cols = [
        c for c in measure_cols
        if any(k in str(c).lower() for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
    ]
    vol_cols = [
        c for c in measure_cols
        if c not in curr_cols and any(k in str(c).lower() for k in ["record", "bản ghi", "count", "headcount", "employees", "nhân sự", "nhân viên", "số lượng", "orders", "boxes", "giao dịch"])
    ]
    avg_band_c = next((c for c in curr_cols if any(k in str(c).lower() for k in ["avg", "average", "trung bình", "bình quân"])), None)
    max_band_c = next((c for c in curr_cols if any(k in str(c).lower() for k in ["max", "cao nhất", "đỉnh", "trần"])), None)
    min_band_c = next((c for c in curr_cols if any(k in str(c).lower() for k in ["min", "thấp nhất", "đáy", "sàn"])), None)

    if avg_band_c and max_band_c and min_band_c:
        diff_unit_or_scale = True
        has_vol_axis = len(vol_cols) > 0
        vol_c = vol_cols[0] if has_vol_axis else None
        eval_c = next((c for c in sorted_df.columns if _is_status_or_eval_column(sorted_df, c)), None)

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        # Xác định xem time_col có phải là năm (Year dạng số 1900..2100) để dùng trục linear chuẩn xác, tránh lỗi nén category
        time_numeric = pd.to_numeric(sorted_df[time_col], errors="coerce")
        is_year_numeric = bool(
            time_numeric.notna().all()
            and (time_numeric.min() >= 1900)
            and (time_numeric.max() <= 2100)
            and (time_numeric.nunique() == len(sorted_df))
        )

        if is_year_numeric:
            x_vals = time_numeric.astype(int).tolist()
            min_yr = int(min(x_vals))
            max_yr = int(max(x_vals))
        else:
            x_vals = sorted_df[time_col].astype(str).tolist()
            min_yr, max_yr = None, None

        # 1. Vẽ cột Quy mô bản ghi / Nhân sự trên trục Y phụ (nền mờ tinh tế) để phản ánh đủ 100% các cột dữ liệu
        if has_vol_axis and vol_c:
            clean_vol = format_col_title(vol_c)
            fig.add_trace(
                go.Bar(
                    x=x_vals,
                    y=sorted_df[vol_c],
                    name=f"📊 {clean_vol} (Trục phải)",
                    marker_color="rgba(148, 163, 184, 0.16)",
                    marker_line=dict(color="rgba(148, 163, 184, 0.35)", width=1),
                    hovertemplate=f"{clean_vol}: <b>%{{y:,.0f}}</b><extra></extra>",
                    width=0.45 if is_year_numeric else None,
                    opacity=0.85
                ),
                secondary_y=True
            )

        # 2. Vẽ Dải biên độ Lương Thấp Nhất (Sàn) -> Lương Cao Nhất (Trần) với vùng tô mờ (Shaded Band)
        clean_min = format_col_title(min_band_c)
        clean_max = format_col_title(max_band_c)
        clean_avg = format_col_title(avg_band_c)

        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=sorted_df[min_band_c],
                name=f"🟢 {clean_min} (Sàn)",
                mode="lines+markers",
                line=dict(width=2.2, color="#34D399", dash="dot"),
                marker=dict(size=6, color="#34D399", symbol="circle-open"),
                hovertemplate=f"{clean_min} (Sàn): <b>$%{{y:,.0f}}</b><extra></extra>"
            ),
            secondary_y=False
        )
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=sorted_df[max_band_c],
                name=f"🟣 {clean_max} (Trần)",
                mode="lines+markers",
                line=dict(width=2.2, color="#C084FC", dash="dash"),
                marker=dict(size=6, color="#C084FC", symbol="diamond-open"),
                fill="tonexty",
                fillcolor="rgba(0, 240, 255, 0.05)",
                hovertemplate=f"{clean_max} (Trần): <b>$%{{y:,.0f}}</b><extra></extra>"
            ),
            secondary_y=False
        )

        # 3. Vẽ đường Trọng tâm Lương Trung Bình + Highlight Điểm Đỉnh (Peak 🏆) & Điểm Đáy (Trough 📉)
        avg_series = pd.to_numeric(sorted_df[avg_band_c], errors="coerce")
        peak_idx = avg_series.idxmax() if not avg_series.dropna().empty else None
        trough_idx = avg_series.idxmin() if not avg_series.dropna().empty else None

        pt_colors = []
        pt_sizes = []
        pt_symbols = []
        avg_hover_texts = []

        for r_idx, row in sorted_df.iterrows():
            v_avg = float(row[avg_band_c]) if pd.notna(row[avg_band_c]) else 0.0
            v_max = float(row[max_band_c]) if pd.notna(row[max_band_c]) else 0.0
            v_min = float(row[min_band_c]) if pd.notna(row[min_band_c]) else 0.0
            v_spread = v_max - v_min
            eval_str = f"<br>Đánh giá: <b>{row[eval_c]}</b>" if (eval_c and pd.notna(row[eval_c])) else ""
            p_val_str = f"Năm {int(row[time_col])}" if is_year_numeric else f"{clean_time} {row[time_col]}"

            if r_idx == peak_idx:
                pt_colors.append("#F59E0B")
                pt_sizes.append(14)
                pt_symbols.append("star")
            elif r_idx == trough_idx:
                pt_colors.append("#F43F5E")
                pt_sizes.append(13)
                pt_symbols.append("diamond")
            else:
                pt_colors.append("#00F0FF")
                pt_sizes.append(8)
                pt_symbols.append("circle")

            avg_hover_texts.append(
                f"<b>{p_val_str}</b>"
                f"<br>⭐ {clean_avg}: <b>${v_avg:,.2f}</b>"
                f"<br>📐 Biên độ Trần - Sàn: ${v_spread:,.0f}"
                f"{eval_str}"
            )

        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=sorted_df[avg_band_c],
                name=f"🌟 {clean_avg} (Trọng tâm)",
                mode="lines+markers",
                line=dict(width=3.8, color="#00F0FF"),
                marker=dict(
                    size=pt_sizes,
                    color=pt_colors,
                    symbol=pt_symbols,
                    line=dict(width=2, color="#FFFFFF")
                ),
                text=avg_hover_texts,
                hovertemplate="%{text}<extra></extra>"
            ),
            secondary_y=False
        )

        # Gắn nhãn chú thích trực tiếp (Callout Annotations) cho Năm Đạt Đỉnh & Năm Chạm Đáy
        if peak_idx is not None and peak_idx in sorted_df.index:
            pk_row = sorted_df.loc[peak_idx]
            pk_x = int(pk_row[time_col]) if is_year_numeric else str(pk_row[time_col])
            pk_y = float(pk_row[avg_band_c])
            fig.add_annotation(
                x=pk_x,
                y=pk_y,
                text=f"🏆 Đỉnh {pk_x}: ${pk_y:,.0f}",
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1.8,
                arrowcolor="#F59E0B",
                ax=0,
                ay=-36,
                bgcolor="rgba(245, 158, 11, 0.95)",
                bordercolor="#FFFFFF",
                borderwidth=1.5,
                borderpad=4,
                font=dict(size=11, color="#000000", family="'Inter', sans-serif")
            )
        if trough_idx is not None and trough_idx in sorted_df.index and trough_idx != peak_idx:
            tr_row = sorted_df.loc[trough_idx]
            tr_x = int(tr_row[time_col]) if is_year_numeric else str(tr_row[time_col])
            tr_y = float(tr_row[avg_band_c])
            fig.add_annotation(
                x=tr_x,
                y=tr_y,
                text=f"📉 Đáy {tr_x}: ${tr_y:,.0f}",
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1.8,
                arrowcolor="#F43F5E",
                ax=0,
                ay=36,
                bgcolor="rgba(244, 63, 94, 0.95)",
                bordercolor="#FFFFFF",
                borderwidth=1.5,
                borderpad=4,
                font=dict(size=11, color="#FFFFFF", family="'Inter', sans-serif")
            )

        chart_title = f"Biến Động Dải Lương (TB, Trần, Sàn) & Quy Mô Bản Ghi qua từng {clean_time}{time_range_str}" if has_vol_axis else f"Biến Động Dải Lương (TB, Trần, Sàn) qua từng {clean_time}{time_range_str}"

        # Cấu hình trục hoành X chuẩn xác: Nếu là năm số nguyên thì dùng linear dtick=1 để hiển thị từng năm đều đẹp
        if is_year_numeric:
            xaxis_cfg = dict(
                type="linear",
                tickmode="linear",
                tick0=min_yr,
                dtick=1,
                range=[min_yr - 0.6, max_yr + 0.6],
                tickangle=-45 if len(x_vals) > 10 else 0,
                automargin=True,
                title=clean_time
            )
        else:
            xaxis_cfg = dict(
                type="category",
                categoryorder="array",
                categoryarray=x_vals,
                tickangle=tick_angle,
                automargin=True,
                title=clean_time
            )

        fig.update_layout(
            title=dict(
                text=chart_title,
                font=dict(size=15, color="#FFFFFF"),
                x=0.02,
                y=0.98,
                xanchor="left",
                yanchor="top"
            ),
            template="plotly_white",
            xaxis=xaxis_cfg,
            yaxis=dict(
                title="Mức Lương ($)",
                tickprefix="$",
                showgrid=True,
                automargin=True
            ),
            yaxis2=dict(
                title=format_col_title(vol_c) if (has_vol_axis and vol_c) else "",
                showgrid=False,
                automargin=True,
                rangemode="tozero"
            ),
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.18 if (is_year_numeric or tick_angle != 0) else -0.14,
                xanchor="center",
                x=0.5,
                font=dict(size=11, color="#CBD5E1"),
                bgcolor="rgba(21, 26, 48, 0.75)",
                bordercolor="rgba(0, 240, 255, 0.25)"
            ),
            height=560,
            margin=dict(l=45, r=45, t=75, b=95 if (is_year_numeric or tick_angle != 0) else 75)
        )
    else:
        diff_unit_or_scale = False
        plot_m_cols = curr_cols if (curr_cols and vol_cols) else measure_cols
        chart_title = f"Xu hướng qua từng {clean_time}{time_range_str}"
        labels_map = {c: format_col_title(c) for c in plot_m_cols}
        palette = ["#0068FF", "#FF7A00", "#10B981", "#8B5CF6", "#EC4899", "#F59E0B", "#3B82F6", "#14B8A6"]
        fig = px.line(
            sorted_df,
            x=time_col,
            y=plot_m_cols,
            markers=True,
            title=chart_title,
            template="plotly_white",
            color_discrete_sequence=palette,
            labels=labels_map
        )
        fig.update_traces(line=dict(width=3), marker=dict(size=8))
        fig.for_each_trace(lambda t: t.update(name=format_col_title(t.name)))
        fig.update_layout(legend_title_text="")
    return (k, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale"))

