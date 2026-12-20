from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def render_insight2_female_managers_chart(df: pd.DataFrame, user_query: str = "", turn_id: str = "0", is_en: bool = False) -> go.Figure | None:
    """Vẽ biểu đồ Bar Chart chuyên sâu chuẩn mực Slide 2 Insight 2:
    'The Workforce Is Balanced Everywhere — Except One Place'
    - Cột Magenta (#EC4899): Sales (0%) & Marketing (0%) - Điểm nghẽn bất thường.
    - Cột Cyan (#4DD9E8): Customer Service (75%), HR (100%), Development (50%), v.v.
    - Đường Baseline đứt đoạn tím (#8B5CF6) ở mức Y = 40% (Mặt bằng nữ nhân viên toàn công ty).
    - Nhãn chú thích trực tiếp trên đầu cột: (0/2) 0%, (3/4) 75%, (2/2) 100%...
    """
    dept_col = find_matching_col(df.columns, ["dept_name", "department", "phong_ban", "name"], default=df.columns[0])
    pct_col = find_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct", "pct_female", "percent", "rate", "tỷ_lệ"], default=None)
    female_col = find_matching_col(df.columns, ["female_mgrs", "femalemgrs", "female", "nữ"], default=None)
    male_col = find_matching_col(df.columns, ["male_mgrs", "malemgrs", "male", "nam"], default=None)
    total_col = find_matching_col(df.columns, ["total_managers", "totalmanagers", "n_mgrs", "count", "headcount", "tổng"], default=None)

    plot_df = df.copy()
    if pct_col is None and female_col and total_col:
        plot_df["pct_female_mgrs"] = (pd.to_numeric(plot_df[female_col], errors="coerce").fillna(0) / pd.to_numeric(plot_df[total_col], errors="coerce").replace(0, 1)) * 100.0
        pct_col = "pct_female_mgrs"
    elif pct_col is None and female_col and male_col:
        f_val = pd.to_numeric(plot_df[female_col], errors="coerce").fillna(0)
        m_val = pd.to_numeric(plot_df[male_col], errors="coerce").fillna(0)
        plot_df["pct_female_mgrs"] = (f_val / (f_val + m_val).replace(0, 1)) * 100.0
        pct_col = "pct_female_mgrs"

    if pct_col is None:
        return None

    plot_df[pct_col] = pd.to_numeric(plot_df[pct_col], errors="coerce").fillna(0)
    plot_df = plot_df.sort_values(by=pct_col, ascending=True)

    depts = [str(d) for d in plot_df[dept_col].tolist()]
    pcts = plot_df[pct_col].tolist()

    f_counts = plot_df[female_col].tolist() if female_col and female_col in plot_df else [None] * len(depts)
    tot_counts = plot_df[total_col].tolist() if total_col and total_col in plot_df else [None] * len(depts)

    bar_colors = []
    bar_borders = []
    text_labels = []

    for i, d in enumerate(depts):
        d_lower = d.lower()
        val = pcts[i]
        f_c = f_counts[i]
        t_c = tot_counts[i]

        if f_c is not None and t_c is not None:
            text_labels.append(f"({int(f_c)}/{int(t_c)})<br><b>{val:.0f}%</b>")
        else:
            text_labels.append(f"<b>{val:.1f}%</b>")

        if "sales" in d_lower or "marketing" in d_lower or val == 0:
            bar_colors.append("#EC4899")  # Alert Magenta
            bar_borders.append("#F43F5E")
        else:
            bar_colors.append("#4DD9E8")  # Primary Cyan
            bar_borders.append("#38BDF8")

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=depts,
            y=pcts,
            text=text_labels,
            textposition="outside",
            marker=dict(
                color=bar_colors,
                line=dict(color=bar_borders, width=1.5)
            ),
            hovertemplate="<b>%{x}</b><br>Tỷ lệ nữ quản lý: %{y:.1f}%<extra></extra>" if not is_en else "<b>%{x}</b><br>Female Manager Rate: %{y:.1f}%<extra></extra>",
            name="% Nữ Quản Lý" if not is_en else "% Female Managers"
        )
    )

    # Thêm đường tham chiếu Baseline 40% (Workforce Baseline)
    fig.add_shape(
        type="line",
        x0=-0.5,
        x1=len(depts) - 0.5,
        y0=40,
        y1=40,
        line=dict(
            color="#8B5CF6",
            width=2.5,
            dash="dash",
        )
    )

    baseline_label = "Mặt Bằng Nữ Toàn Công Ty (~40%)" if not is_en else "Workforce Baseline (~40%)"
    fig.add_annotation(
        x=depts[min(2, len(depts) - 1)],
        y=42,
        text=f"<b>--- {baseline_label}</b>",
        showarrow=False,
        font=dict(color="#A78BFA", size=11, family="Inter, Arial, sans-serif"),
        bgcolor="rgba(10, 14, 28, 0.85)",
        bordercolor="#8B5CF6",
        borderwidth=1,
        borderpad=4
    )

    title_text = "The Workforce Is Balanced Everywhere — Except One Place" if is_en else "Cơ Cấu Cân Bằng Ở Mọi Nơi — Ngoại Trừ Khối Thương Mại (Sales & Marketing)"

    fig.update_layout(
        title=dict(
            text=f"<b>{title_text}</b>",
            font=dict(size=17, color="#F5F7FA", family="Inter, Arial, sans-serif"),
            x=0.02,
            y=0.96
        ),
        paper_bgcolor="#0A0E1C",
        plot_bgcolor="#0A0E1C",
        margin=dict(l=40, r=40, t=90, b=60),
        height=540,
        showlegend=False,
    )

    fig.update_xaxes(
        title=dict(text="Phòng Ban (Department)" if not is_en else "Department", font=dict(color="#9AA5B8", size=12)),
        tickfont=dict(color="#F5F7FA", size=11, family="Inter, Arial, sans-serif"),
        gridcolor="rgba(255, 255, 255, 0.05)",
        showline=True,
        linecolor="#1E2640"
    )

    fig.update_yaxes(
        title=dict(text="Tỷ Lệ Nữ Quản Lý (% of managers who are women)" if not is_en else "% of managers who are women", font=dict(color="#4DD9E8", size=12)),
        tickfont=dict(color="#9AA5B8", size=11),
        ticksuffix="%",
        range=[0, 120],
        gridcolor="rgba(255, 255, 255, 0.06)",
        showline=True,
        linecolor="#1E2640"
    )

    return _display_and_register_chart(fig, df, user_query, turn_id)


def render_insight3_promotion_wait_chart(df: pd.DataFrame, user_query: str = "", turn_id: str = "0", is_en: bool = False) -> go.Figure | None:
    """Vẽ biểu đồ Insight 3: Thời gian chờ thăng chức theo phòng ban (Progression Timing Barely Moves Across Departments)."""
    dept_col = find_matching_col(df.columns, ["dept_name", "department", "phong_ban", "name"], default=df.columns[0])
    wait_col = find_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"], default=None)
    if not wait_col:
        return None
    plot_df = df.copy()
    plot_df[wait_col] = pd.to_numeric(plot_df[wait_col], errors="coerce").fillna(0)
    plot_df = plot_df.sort_values(by=wait_col, ascending=True)

    # Format department labels with line breaks for 2-word names to keep horizontal alignment
    dept_map = {
        "Quality Management": "Quality<br>Management",
        "Human Resources": "Human<br>Resources",
        "Customer Service": "Customer<br>Service"
    }
    raw_depts = [str(d) for d in plot_df[dept_col].tolist()]
    display_depts = [dept_map.get(d, d) for d in raw_depts]
    waits = plot_df[wait_col].tolist()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=display_depts,
            y=waits,
            text=[f"<b>{w:.2f}</b>" for w in waits],
            textposition="outside",
            textfont=dict(color="#FFFFFF", size=12, family="Inter, Arial, sans-serif"),
            marker=dict(
                color="#40D1DF",
                line=dict(color="#38BDF8", width=1)
            ),
            width=0.55,
            hovertemplate="<b>%{x}</b><br>Thời gian chờ trung bình: %{y:.2f} năm<extra></extra>" if not is_en else "<b>%{x}</b><br>Avg time to next title: %{y:.2f} yrs<extra></extra>",
            name="Avg. Years to Next Title"
        )
    )

    # Baseline line at 7.0 years
    fig.add_shape(
        type="line",
        x0=-0.5,
        x1=len(display_depts) - 0.5,
        y0=7.0,
        y1=7.0,
        line=dict(color="#8B5CF6", width=2.5, dash="dash")
    )

    # Top right annotation for median line: "Median = 7.0 yrs (all departments)"
    median_text = "Median = 7.0 yrs (all departments)" if is_en else "Trung vị = 7.0 năm (tất cả phòng ban)"
    fig.add_annotation(
        x=len(display_depts) - 1,
        y=7.012,
        text=f"<b>{median_text}</b>",
        showarrow=False,
        xanchor="right",
        yanchor="bottom",
        font=dict(color="#A78BFA", size=12, family="Inter, Arial, sans-serif"),
        bgcolor="rgba(0,0,0,0)"
    )

    main_title = "Progression Timing Barely Moves Across Departments" if is_en else "Tiến Trình Thăng Chức Đồng Nhất Tuyệt Đối Giữa Các Phòng Ban"
    subtitle = "Average time to next title, by department • spread of only ~1.3 months across all 9 departments" if is_en else "Thời gian chờ trung bình để thăng chức tiếp theo theo phòng ban • biên độ chênh lệch chỉ ~1.3 tháng giữa cả 9 phòng ban"
    source_note = "Source: dept_transitions query (title-to-title CTE self-join) • n = 143,318 title transitions across all departments"

    fig.update_layout(
        title=dict(
            text=f"<b style='font-size: 19px; color: #FFFFFF;'>{main_title}</b><br><span style='font-size: 12px; color: #94A3B8; font-weight: normal;'>{subtitle}</span>",
            x=0.02,
            y=0.95
        ),
        paper_bgcolor="#0A0E1C",
        plot_bgcolor="#0A0E1C",
        margin=dict(l=60, r=40, t=100, b=95),
        height=540,
        showlegend=False
    )

    fig.update_xaxes(
        tickfont=dict(color="#F8FAFC", size=11, family="Inter, Arial, sans-serif"),
        gridcolor="rgba(255, 255, 255, 0.04)",
        showline=True,
        linecolor="#1E2640"
    )

    fig.update_yaxes(
        title=dict(
            text="Avg. Years to Next Title" if is_en else "Thời Gian Chờ Trung Bình (Năm)",
            font=dict(color="#94A3B8", size=12, family="Inter, Arial, sans-serif")
        ),
        range=[6.6, 7.05],
        dtick=0.1,
        tickformat=".1f",
        tickfont=dict(color="#94A3B8", size=11),
        gridcolor="rgba(255, 255, 255, 0.06)",
        showline=True,
        linecolor="#1E2640"
    )

    # Footer source note annotation at bottom
    fig.add_annotation(
        x=0.5,
        y=-0.24,
        xref="paper",
        yref="paper",
        text=f"<i>{source_note}</i>",
        showarrow=False,
        xanchor="center",
        font=dict(color="#64748B", size=10, family="Inter, Arial, sans-serif")
    )

    return _display_and_register_chart(fig, df, user_query, turn_id)

