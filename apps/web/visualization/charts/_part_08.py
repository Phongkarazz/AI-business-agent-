from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b1(*, c=None, is_en=None, k=None, measure_cols=None, sorted_df=None, time_col=None, time_color_col=None, turn_id=None, uq_low=None, user_query=None, **_extra):
    if len(measure_cols) == 1:
        active_measure = measure_cols[0]
    else:
        uq_low = (user_query or "").lower()
        target_m = None
        if any(k in uq_low for k in ["lãi", "lỗ", "lợi nhuận", "profit", "net profit", "net_profit"]):
            p_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi", "netprofit", "net_profit"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
            if p_cols:
                target_m = p_cols[0]
        elif any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%", "biên lợi nhuận"]):
            m_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
            if m_cols:
                target_m = m_cols[0]
        elif any(k in uq_low for k in ["chi phí", "giá vốn", "cost", "cogs"]):
            c_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["chi phí", "cost", "giá vốn", "cogs"])]
            if c_cols:
                target_m = c_cols[0]
        elif any(k in uq_low for k in ["hộp", "thùng", "boxes"]):
            b_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["boxes", "hộp", "thùng"])]
            if b_cols:
                target_m = b_cols[0]

        if not target_m:
            p_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["lợi nhuận", "profit"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "%"])]
            if p_cols:
                target_m = p_cols[0]
            else:
                s_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["doanh thu", "sales", "amount", "tiền", "số tiền", "tiền mặt"])]
                target_m = s_cols[0] if s_cols else measure_cols[0]

        options = [format_col_title(c) for c in measure_cols]
        def_idx = measure_cols.index(target_m) if target_m in measure_cols else 0
        sel_title = st.selectbox(
            "Chọn chỉ số hiển thị trên biểu đồ xu hướng:" if not is_en else "Select metric to visualize:",
            options=options,
            index=def_idx,
            key=f"metric_select_{turn_id}"
        )
        title_to_c = {format_col_title(c): c for c in measure_cols}
        active_measure = title_to_c.get(sel_title, target_m)

    clean_m = format_col_title(active_measure)
    clean_time = format_col_title(time_col)
    clean_group = format_col_title(time_color_col)
    palette = ["#0068FF", "#DC2626", "#10B981", "#D97706", "#8B5CF6", "#EC4899", "#06B6D4", "#F97316"]
    fig = px.line(
        sorted_df,
        x=time_col,
        y=active_measure,
        color=time_color_col,
        markers=True,
        title=f"Xu hướng {clean_m} theo {clean_time} (Phân loại theo {clean_group})",
        template="plotly_white",
        color_discrete_sequence=palette
    )
    m_low = str(active_measure).lower()
    is_pct = any(k in m_low for k in ["margin", "tỷ suất", "tỉ suất", "%", "pct", "percent"])
    is_curr = (not is_pct) and any(k in m_low for k in ["sales", "amount", "salary", "budget", "revenue", "lương", "doanh", "lợi nhuận", "profit", "chi phí", "cost", "$"])

    DASH_STYLES = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
    MARKER_SYMBOLS = ["circle", "diamond", "square", "triangle-up", "star", "cross", "hexagon"]

    for idx, trace in enumerate(fig.data):
        c = palette[idx % len(palette)]
        d = DASH_STYLES[idx % len(DASH_STYLES)]
        s = MARKER_SYMBOLS[idx % len(MARKER_SYMBOLS)]
        trace.line.color = c
        trace.line.width = 3
        trace.line.dash = d
        trace.marker.color = c
        trace.marker.symbol = s
        trace.marker.size = 8
        trace.marker.line = dict(width=1.5, color="#ffffff")
        trace.connectgaps = True
        if is_pct:
            trace.hovertemplate = f"<b>%{{fullData.name}}</b><br>{clean_time}: %{{x}}<br>{clean_m}: %{{y:,.2f}}%<extra></extra>"
        else:
            curr_sym = "$" if is_curr else ""
            trace.hovertemplate = f"<b>%{{fullData.name}}</b><br>{clean_time}: %{{x}}<br>{clean_m}: {curr_sym}%{{y:,.2f}}<extra></extra>"

    # Dynamic Y-axis auto-zoom: nếu min > 0 và span nhỏ so với max (ví dụ lương 50k-70k, chênh lệch M/F chỉ vài chục $), tự động zoom trục Y để thấy rõ độ tách biệt
    y_clean = pd.to_numeric(sorted_df[active_measure], errors='coerce').dropna()
    if not y_clean.empty:
        y_min = float(y_clean.min())
        y_max = float(y_clean.max())
        y_span = y_max - y_min
        if y_min > 0 and (y_span / max(y_max, 1e-6) < 0.7 or y_min >= 1000):
            pad = max(y_span * 0.15, (y_max - y_min) * 0.08, y_max * 0.03)
            y_lower = max(0.0, y_min - pad)
            y_upper = y_max + pad
            y_range = [y_lower, y_upper]
    return (k, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale"))


def _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2(*, c=None, df=None, diff_unit_or_scale=None, female_cols=None, gap_cols=None, hover_texts=None, is_gender_line=None, k=None, m1_low=None, m2_low=None, male_cols=None, measure_cols=None, n_time_points=None, sorted_df=None, tick_angle=None, time_col=None, turn_id=None, user_query=None, v=None, vol_c=None, x=None, y_range=None, **_extra):
    clean_time = format_col_title(time_col)
    min_t = str(sorted_df[time_col].min())
    max_t = str(sorted_df[time_col].max())
    time_range_str = f" ({min_t} – {max_t})" if min_t != max_t else ""

    if is_gender_line:
        return _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    elif len(measure_cols) == 1:
        k, fig, clean_time, diff_unit_or_scale = _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    elif len(measure_cols) == 2:
        k, fig, clean_time, diff_unit_or_scale = _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    else:
        # Phân tách nhóm chỉ số tiền tệ ($: Avg / Max / Min Salary) và nhóm chỉ số quy mô/bản ghi (TotalRecords / Headcount)
        k, fig, clean_time, diff_unit_or_scale = _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return (False, (k, v, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale")))


def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b1(*, df=None, female_cols=None, gap_cols=None, k=None, male_cols=None, max_t=None, min_t=None, n_time_points=None, sorted_df=None, time_col=None, turn_id=None, user_query=None, v=None, y_range=None, **_extra):
    m_male = male_cols[0]
    m_female = female_cols[0]
    m_gap = gap_cols[0] if gap_cols else None
    clean_male = format_col_title(m_male)
    clean_female = format_col_title(m_female)
    clean_gap = format_col_title(m_gap) if m_gap else "Chênh Lệch Nam - Nữ"

    m_name = "Mức Lương" if any(k in str(m_male).lower() for k in ["lương", "salary", "wage", "pay"]) else "Chỉ Số"
    chart_title = f"📊 Phân Tích Đa Chiều: Xu Hướng Mức Lương & Khoảng Cách Giới Tính ({min_t} – {max_t})"

    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=(
            "📈 1. Xu Hướng Mức Lương Nam vs Nữ",
            "⚖️ 2. Khoảng Cách Chênh Lệch (Nam - Nữ)"
        ),
        horizontal_spacing=0.14
    )

    is_curr_m = any(k in str(m_male).lower() for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
    curr_sym = "$" if is_curr_m else ""

    hover_texts_male = []
    hover_texts_female = []
    gap_values = []
    for _, row in sorted_df.iterrows():
        v_m = float(row[m_male]) if pd.notna(row[m_male]) else 0
        v_f = float(row[m_female]) if pd.notna(row[m_female]) else 0
        gap_val = float(row[m_gap]) if (m_gap and pd.notna(row[m_gap])) else (v_m - v_f)
        gap_values.append(gap_val)

        hover_texts_male.append(f"<b>Năm {row[time_col]}</b><br>👨 Lương TB Nam: <b>${v_m:,.2f}</b><br><i>(Chênh lệch: +${gap_val:,.2f})</i>")
        hover_texts_female.append(f"<b>Năm {row[time_col]}</b><br>👩 Lương TB Nữ: <b>${v_f:,.2f}</b><br><i>(Thấp hơn Nam: -${gap_val:,.2f})</i>")

    # Subplot 1 - Trace 1: Nam / Male (Blue #0068FF, Solid line, Diamond markers)
    fig.add_trace(
        go.Scatter(
            x=sorted_df[time_col],
            y=sorted_df[m_male],
            name="Lương TB Nam ($)",
            mode="lines+markers",
            line=dict(width=3.5, color="#0068FF"),
            marker=dict(size=8, symbol="diamond", color="#0068FF", line=dict(width=1.5, color="#ffffff")),
            text=hover_texts_male,
            hovertemplate="%{text}<extra></extra>"
        ),
        row=1, col=1
    )

    # Subplot 1 - Trace 2: Nữ / Female (Pink #EC4899, Dashed line, Circle markers)
    fig.add_trace(
        go.Scatter(
            x=sorted_df[time_col],
            y=sorted_df[m_female],
            name="Lương TB Nữ ($)",
            mode="lines+markers",
            line=dict(width=3.5, color="#EC4899", dash="dash"),
            marker=dict(size=8, symbol="circle", color="#EC4899", line=dict(width=1.5, color="#ffffff")),
            text=hover_texts_female,
            hovertemplate="%{text}<extra></extra>"
        ),
        row=1, col=1
    )

    # Subplot 2 - Trace 3: Bar chart chênh lệch ($) với Highlight Đỉnh (Max) & Đáy (Min)
    max_gap_val = max(gap_values) if gap_values else 150.0
    min_gap_val = min(gap_values) if gap_values else 0.0
    avg_gap_val = sum(gap_values) / len(gap_values) if gap_values else 71.0

    bar_colors = []
    gap_texts = []
    for v in gap_values:
        if v == max_gap_val:
            bar_colors.append("#EF4444")  # Đỏ/Cam san hô cho Đỉnh khoảng cách
            gap_texts.append(f"Max: +${v:,.0f}")
        elif v == min_gap_val:
            bar_colors.append("#10B981")  # Xanh ngọc cho Đáy khoảng cách
            gap_texts.append(f"Min: +${v:,.0f}")
        else:
            bar_colors.append("#FF7A00")  # Cam cho các năm bình thường
            gap_texts.append("" if len(sorted_df) > 8 else f"+${v:,.0f}")

    hover_gap = [
        f"<b>Năm {row[time_col]}</b><br>"
        f"⚖️ Chênh lệch (Nam > Nữ): <b>+${v:,.2f}</b><br>"
        f"👨 Lương Nam: <b>${float(row[m_male]):,.2f}</b><br>"
        f"👩 Lương Nữ: <b>${float(row[m_female]):,.2f}</b><br>"
        f"🎯 So với mốc TB (+${avg_gap_val:,.0f}): <b>{v - avg_gap_val:+,.2f}</b>"
        for v, (_, row) in zip(gap_values, sorted_df.iterrows())
    ]

    fig.add_trace(
        go.Bar(
            x=sorted_df[time_col],
            y=gap_values,
            name="Chênh Lệch ($)",
            marker_color=bar_colors,
            text=gap_texts,
            textposition="outside",
            textfont=dict(color="#FFFFFF", size=11, family="sans-serif"),
            hovertext=hover_gap,
            hoverinfo="text"
        ),
        row=1, col=2
    )

    # Dynamic Y-axis auto-zoom cho Subplot 1
    m_vals = pd.concat([pd.to_numeric(sorted_df[m_male], errors='coerce'), pd.to_numeric(sorted_df[m_female], errors='coerce')]).dropna()
    y_range = None
    if not m_vals.empty:
        y_min = float(m_vals.min())
        y_max = float(m_vals.max())
        y_span = y_max - y_min
        pad = max(y_span * 0.15, (y_max - y_min) * 0.08, 2000.0 if is_curr_m else y_max * 0.05)
        y_lower = max(0.0, y_min - pad)
        y_upper = y_max + pad
        y_range = [y_lower, y_upper]

    fig.add_hline(
        y=avg_gap_val,
        line_dash="dash",
        line_color="#00F0FF",
        line_width=2.0,
        annotation_text=f"🎯 Chênh Lệch TB: +${avg_gap_val:,.0f}/năm",
        annotation_position="top left",
        annotation_font=dict(size=11, color="#00F0FF"),
        row=1, col=2
    )

    subplot_tick_angle = -45 if n_time_points >= 6 else 0

    fig.update_layout(
        title=dict(text=chart_title, font=dict(size=15, color="#FFFFFF")),
        height=580,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22 if subplot_tick_angle != 0 else -0.16,
            xanchor="center",
            x=0.5,
            font=dict(size=12, color="#E2E8F0"),
            bgcolor="rgba(15, 23, 42, 0.8)",
            bordercolor="rgba(255, 255, 255, 0.15)"
        ),
        margin=dict(l=35, r=35, t=85, b=95 if subplot_tick_angle != 0 else 65)
    )
    fig.update_xaxes(type="category", tickangle=subplot_tick_angle, automargin=True, tickfont=dict(size=11, color="#CBD5E1"), row=1, col=1)
    fig.update_xaxes(type="category", tickangle=subplot_tick_angle, automargin=True, tickfont=dict(size=11, color="#CBD5E1"), row=1, col=2)
    fig.update_yaxes(title=f"{m_name} ($)" if is_curr_m else m_name, tickprefix=curr_sym, range=y_range, tickfont=dict(size=11, color="#CBD5E1"), row=1, col=1)
    fig.update_yaxes(title="Chênh Lệch ($)", tickprefix=curr_sym, range=[0, max(50.0, max_gap_val * 1.35)], tickfont=dict(size=11, color="#CBD5E1"), row=1, col=2)

    fig = apply_veraxus_dark_theme(fig)
    return (True, ((True, (_display_and_register_chart(fig, df, user_query, turn_id)))))


def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2_b2(*, clean_time=None, hover_texts=None, k=None, measure_cols=None, sorted_df=None, time_col=None, time_range_str=None, x=None, **_extra):
    clean_m = format_col_title(measure_cols[0])
    chart_title = f"Xu hướng {clean_m} qua từng {clean_time}{time_range_str}"
    labels_map = {time_col: clean_time, measure_cols[0]: clean_m}
    fig = px.line(
        sorted_df,
        x=time_col,
        y=measure_cols[0],
        markers=True,
        title=chart_title,
        template="plotly_white",
        labels=labels_map
    )
    trace_kwargs = dict(
        line=dict(width=3, color="#0068FF"),
        marker=dict(size=8, color="#0068FF")
    )

    # Tính toán % tăng trưởng và Hover text chuyên sâu nếu là chuỗi thời gian 1 chỉ số
    if pd.api.types.is_numeric_dtype(sorted_df[measure_cols[0]]):
        m_c = measure_cols[0]
        yoy_series = sorted_df[m_c].pct_change() * 100.0
        m_low = str(m_c).lower()
        is_curr = any(k in m_low for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
        is_vnd_line = is_curr and is_vnd_context_dataframe(sorted_df, str(m_c))
        is_daily = any(k in str(time_col).lower() for k in ["ngay", "ngày", "day", "date"]) or any(
            re.match(r"^\d{4}[-/]\d{2}[-/]\d{2}$", str(x).strip())
            for x in sorted_df[time_col].dropna().head(3)
        )
        is_monthly = (not is_daily) and (
            any(k in str(time_col).lower() for k in ["month", "tháng", "thang"])
            or any(re.match(r"^\d{4}-\d{2}$", str(x)) for x in sorted_df[time_col].dropna().head(3))
        )
        growth_label = "DoD" if is_daily else ("MoM" if is_monthly else "YoY")
        hover_texts = []
        for idx, (_, row) in enumerate(sorted_df.iterrows()):
            val = float(row[m_c])
            yoy_val = yoy_series.iloc[idx]
            if pd.notna(yoy_val) and math.isfinite(float(yoy_val)):
                yoy_str = f" ({yoy_val:+.1f}% {growth_label})"
            elif idx > 0 and pd.notna(yoy_val):
                yoy_str = " (Tăng từ 0)"
            else:
                yoy_str = " (Khởi đầu)"
            if is_vnd_line:
                if abs(val) >= 1_000_000_000:
                    fmt_compact = f"{val / 1e9:,.2f} Tỷ đ"
                elif abs(val) >= 1_000_000:
                    fmt_compact = f"{val / 1e6:,.2f} Tr đ"
                else:
                    fmt_compact = f"{val:,.0f} đ"
                val_detail = f" ({val:,.0f} đ)" if abs(val) >= 1_000_000 else ""
            elif is_curr:
                if abs(val) >= 1_000_000_000:
                    fmt_compact = f"${val / 1e9:,.2f} Tỷ"
                elif abs(val) >= 1_000_000:
                    fmt_compact = f"${val / 1e6:,.2f} Tr"
                else:
                    fmt_compact = f"${val:,.0f}"
                val_detail = f" (${val:,.0f})" if abs(val) >= 1_000_000 else ""
            else:
                fmt_compact = f"{val:,.0f}"
                val_detail = ""
            hover_texts.append(f"<b>{clean_time} {row[time_col]}</b><br>{clean_m}: {fmt_compact}{val_detail}{yoy_str}")

        trace_kwargs["text"] = hover_texts
        trace_kwargs["hovertemplate"] = "%{text}<extra></extra>"

    fig.update_traces(**trace_kwargs)
    return (k, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale"))

