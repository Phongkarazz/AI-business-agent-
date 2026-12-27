from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def apply_veraxus_dark_theme(fig, min_height: int = 580):
    """
    Áp dụng toàn diện giao diện Dark Mode cao cấp (Neon / Executive Dark) của Veraxus cho biểu đồ Plotly:
    - Kích thước biểu đồ chuẩn cao cấp (Chiều cao mặc định tối ưu 580px - 640px) giúp người dùng quan sát trực quan, rõ ràng, không bị nén chữ.
    - Toàn bộ font chữ, số liệu, data labels thành màu trắng sáng (#FFFFFF) hoặc xám sáng (#CBD5E1) siêu nét.
    - Nền biểu đồ trong suốt (rgba(0,0,0,0)) ăn khớp hoàn hảo với Dark Theme (#0B0E17 / #151A30).
    - Lưới toạ độ mờ tinh tế (rgba(255,255,255,0.08)).
    - Legend, Hover label, Data Labels (inside/outside) được boost độ tương phản tối đa.
    """
    if not fig:
        return fig
    
    # Xác định chiều cao tối ưu cho biểu đồ dựa trên số lượng phần tử dữ liệu
    current_height = getattr(fig.layout, "height", None)
    num_items = 0
    for trace in getattr(fig, "data", []):
        x_data = getattr(trace, "x", None)
        y_data = getattr(trace, "y", None)
        if x_data is not None and hasattr(x_data, "__len__"):
            num_items = max(num_items, len(x_data))
        if y_data is not None and hasattr(y_data, "__len__"):
            num_items = max(num_items, len(y_data))
    
    if num_items >= 20:
        target_height = max(current_height or 0, 640)
    elif num_items >= 12:
        target_height = max(current_height or 0, 600)
    else:
        target_height = max(current_height or 0, min_height)

    margin_b = 85 if num_items >= 10 else 70

    cur_m = getattr(fig.layout, "margin", None)
    cur_t = getattr(cur_m, "t", None) if cur_m else None
    cur_b = getattr(cur_m, "b", None) if cur_m else None
    target_t = max(cur_t or 0, 70)
    target_b = max(cur_b or 0, margin_b)

    layout_updates = dict(
        template="plotly_dark",
        height=target_height,
        font=dict(family="'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif", size=13, color="#FFFFFF"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=45, r=35, t=target_t, b=target_b),
        hoverlabel=dict(
            bgcolor="#151A30",
            font=dict(color="#FFFFFF", family="'Inter', sans-serif", size=13),
            bordercolor="rgba(0, 240, 255, 0.4)"
        )
    )
    cur_leg = getattr(fig.layout, "legend", None)
    if cur_leg and getattr(cur_leg, "y", None) is not None:
        fig.update_layout(legend=dict(
            font=dict(color="#CBD5E1", size=12, family="'Inter', sans-serif"),
            bgcolor="rgba(21, 26, 48, 0.8)",
            bordercolor="rgba(0, 240, 255, 0.2)"
        ))
    else:
        layout_updates["legend"] = dict(
            font=dict(color="#CBD5E1", size=12, family="'Inter', sans-serif"),
            title=dict(font=dict(color="#FFFFFF", size=13, family="'Inter', sans-serif")),
            bgcolor="rgba(21, 26, 48, 0.8)",
            bordercolor="rgba(0, 240, 255, 0.2)"
        )
    fig.update_layout(**layout_updates)
    
    # Cập nhật an toàn cho từng trace tùy theo thuộc tính hỗ trợ (Bar, Scatter, Line, Pie, etc.)
    for trace in fig.data:
        try:
            if hasattr(trace, "textfont"):
                trace.textfont = dict(color="#FFFFFF", size=12, family="'Inter', -apple-system, sans-serif")
        except Exception:
            pass
        try:
            if hasattr(trace, "outsidetextfont"):
                trace.outsidetextfont = dict(color="#FFFFFF", size=12, family="'Inter', -apple-system, sans-serif")
        except Exception:
            pass
        try:
            if hasattr(trace, "insidetextfont"):
                trace.insidetextfont = dict(color="#FFFFFF", size=12, family="'Inter', -apple-system, sans-serif")
        except Exception:
            pass
    
    fig.update_xaxes(
        tickfont=dict(color="#CBD5E1", size=12, family="'Inter', -apple-system, sans-serif"),
        title_font=dict(color="#FFFFFF", size=14, family="'Inter', -apple-system, sans-serif"),
        gridcolor="rgba(255, 255, 255, 0.08)",
        linecolor="rgba(255, 255, 255, 0.15)",
        zerolinecolor="rgba(255, 255, 255, 0.12)"
    )
    
    fig.update_yaxes(
        tickfont=dict(color="#CBD5E1", size=12, family="'Inter', -apple-system, sans-serif"),
        title_font=dict(color="#FFFFFF", size=14, family="'Inter', -apple-system, sans-serif"),
        gridcolor="rgba(255, 255, 255, 0.08)",
        linecolor="rgba(255, 255, 255, 0.15)",
        zerolinecolor="rgba(255, 255, 255, 0.12)"
    )
    return fig


def _display_and_register_chart(fig: go.Figure, df: pd.DataFrame, user_query: str = "", turn_id: str = "0") -> go.Figure:
    """Render biểu đồ thông minh kèm thanh công cụ phóng to & phân tích điểm bất thường."""
    if fig is None:
        return None

    from apps.web.visualization.responsive_plotly import apply_responsive_chart_layout
    from server.shared.i18n import get_current_language
    is_en = get_current_language() == "en"
    apply_responsive_chart_layout(fig)

    c_bar1, c_bar2 = st.columns([5, 1.8], vertical_alignment="center")
    with c_bar1:
        st.caption(
            "Open **Zoom & Analyze** for full-screen view and anomaly details."
            if is_en
            else "Chọn **Phóng to & Phân tích** để xem toàn màn hình và điểm bất thường."
        )
    with c_bar2:
        zoom_clicked = st.button(
            "Zoom & Analyze ↗" if is_en else "Phóng to & Phân tích ↗",
            key=f"btn_zoom_smart_{turn_id}",
            use_container_width=True,
            help="Expand chart and view anomaly insights" if is_en else "Phóng to biểu đồ, xem giải thích nghiệp vụ & điểm bất thường"
        )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=f"chart_render_{turn_id}" if turn_id else None,
        config={
            "responsive": True,
            "displayModeBar": "hover",
            "displaylogo": False,
            "modeBarButtonsToRemove": ["lasso2d", "select2d"],
            "toImageButtonOptions": {"format": "png", "filename": f"chart_{turn_id}", "scale": 2},
        },
    )

    if zoom_clicked:
        from apps.web.visualization.chart_modal import show_chart_zoom_dialog
        title_text = user_query if user_query else "Biểu Đồ Trực Quan Hóa Dữ Liệu"
        show_chart_zoom_dialog(
            title=f"Phân Tích Chi Tiết Dữ Liệu: {title_text}",
            fig=fig,
            df=df,
            badge="AI Smart Viz",
            explanation="",
            user_query=user_query
        )

    return fig


def render_insight1_department_transfers_chart(df: pd.DataFrame, user_query: str = "", turn_id: str = "0", is_en: bool = False) -> go.Figure | None:
    """Vẽ biểu đồ Dual-Axis Combo Chart chuẩn xác theo Slide 2 Report:
    - Trục Y trái: Cột Cyan (#4DD9E8, opacity=0.35) - Tổng số lượt luân chuyển theo năm.
    - Trục Y phải (Line 1): Magenta (#EC4899) - Tỷ lệ đổi chức danh trong 30 ngày (%).
    - Trục Y phải (Line 2): Purple (#8B5CF6) - Tỷ lệ tăng lương trong 30 ngày (%).
    - Thang đo trục phải: 0 - 30%.
    """
    import numpy as np
    from plotly.subplots import make_subplots

    year_col = find_matching_col(df.columns, ["transfer_year", "transferyear", "year", "nam"], default=df.columns[0])
    trans_col = find_matching_col(df.columns, ["total_transfers", "totaltransfers", "transfers", "so_luong", "count"], default=None)
    title_col = find_matching_col(df.columns, ["title_change_30d", "titlechange30d", "title_change", "chức_danh"], default=None)
    pay_col = find_matching_col(df.columns, ["pay_change_30d", "paychange30d", "pay_change", "tang_luong", "salary_change"], default=None)

    if not trans_col or not title_col or not pay_col:
        return None

    plot_df = df.copy().sort_values(by=year_col, ascending=True)
    years = plot_df[year_col].astype(str).tolist()
    total_trans = pd.to_numeric(plot_df[trans_col], errors="coerce").fillna(0)
    title_cnt = pd.to_numeric(plot_df[title_col], errors="coerce").fillna(0)
    pay_cnt = pd.to_numeric(plot_df[pay_col], errors="coerce").fillna(0)

    title_rate = np.where(total_trans > 0, (title_cnt / total_trans) * 100.0, 0.0)
    pay_rate = np.where(total_trans > 0, (pay_cnt / total_trans) * 100.0, 0.0)

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # 1. Bars (Left Axis): Total Transfers
    bar_name = "Total Transfers (Volume, left axis)" if is_en else "Tổng Lượt Luân Chuyển (Khối lượng, trục trái)"
    fig.add_trace(
        go.Bar(
            x=years,
            y=total_trans,
            name=bar_name,
            marker_color="rgba(77, 217, 232, 0.35)",
            marker_line_color="#4DD9E8",
            marker_line_width=1.2,
            hovertemplate="<b>Năm %{x}</b><br>Tổng luân chuyển: %{y:,.0f} ca<extra></extra>" if not is_en else "<b>Year %{x}</b><br>Total Transfers: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )

    # 2. Line 1 (Right Axis): Title Change Rate within 30 days
    line1_name = "Title-Change Rate within 30d (%)" if is_en else "Tỷ Lệ Đổi Chức Danh Trong 30 Ngày (%)"
    fig.add_trace(
        go.Scatter(
            x=years,
            y=title_rate,
            name=line1_name,
            mode="lines+markers",
            line=dict(color="#EC4899", width=3.5),
            marker=dict(size=7, color="#EC4899", symbol="circle"),
            hovertemplate="<b>Năm %{x}</b><br>Tỷ lệ đổi chức danh: %{y:.1f}%<extra></extra>" if not is_en else "<b>Year %{x}</b><br>Title-Change Rate: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    # 3. Line 2 (Right Axis): Pay Change Rate within 30 days
    line2_name = "Pay-Change Rate within 30d (%)" if is_en else "Tỷ Lệ Tăng Lương Trong 30 Ngày (%)"
    fig.add_trace(
        go.Scatter(
            x=years,
            y=pay_rate,
            name=line2_name,
            mode="lines+markers",
            line=dict(color="#8B5CF6", width=3.5),
            marker=dict(size=7, color="#8B5CF6", symbol="diamond"),
            hovertemplate="<b>Năm %{x}</b><br>Tỷ lệ tăng lương: %{y:.1f}%<extra></extra>" if not is_en else "<b>Year %{x}</b><br>Pay-Change Rate: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    # Annotations on start and end for Title Change Rate
    if len(years) >= 2:
        fig.add_annotation(
            x=years[0],
            y=title_rate[0],
            yref="y2",
            text=f"<b>{title_rate[0]:.1f}%</b>",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowcolor="#EC4899",
            ax=0,
            ay=-30,
            font=dict(color="#EC4899", size=11, family="Inter, Arial, sans-serif"),
            bgcolor="#151A2E",
            bordercolor="#EC4899",
            borderwidth=1,
            borderpad=4
        )
        fig.add_annotation(
            x=years[-1],
            y=title_rate[-1],
            yref="y2",
            text=f"<b>{title_rate[-1]:.1f}%</b>",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowcolor="#EC4899",
            ax=0,
            ay=-30,
            font=dict(color="#EC4899", size=11, family="Inter, Arial, sans-serif"),
            bgcolor="#151A2E",
            bordercolor="#EC4899",
            borderwidth=1,
            borderpad=4
        )

    title_text = "As Transfer Volume Grew 40-Fold, Title Recognition Collapsed" if is_en else "Khối Lượng Luân Chuyển Tăng 40 Lần, Tỷ Lệ Đổi Chức Danh Sụp Đổ Dưới 1%"

    fig.update_layout(
        title=dict(
            text=f"<b>{title_text}</b>",
            font=dict(size=17, color="#F5F7FA", family="Inter, Arial, sans-serif"),
            x=0.02,
            y=0.96
        ),
        paper_bgcolor="#0A0E1C",
        plot_bgcolor="#0A0E1C",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(color="#9AA5B8", size=12),
            bgcolor="rgba(10, 14, 28, 0.7)"
        ),
        margin=dict(l=40, r=40, t=90, b=50),
        height=580,
    )

    fig.update_xaxes(
        title=dict(text="Năm (Year)" if not is_en else "Year", font=dict(color="#9AA5B8", size=12)),
        tickfont=dict(color="#9AA5B8", size=11),
        gridcolor="rgba(255, 255, 255, 0.05)",
        showline=True,
        linecolor="#1E2640"
    )

    fig.update_yaxes(
        title=dict(text="Số lượng luân chuyển (Transfers per year)" if not is_en else "Transfers per year", font=dict(color="#4DD9E8", size=12)),
        tickfont=dict(color="#4DD9E8", size=11),
        gridcolor="rgba(255, 255, 255, 0.06)",
        secondary_y=False
    )

    fig.update_yaxes(
        title=dict(text="Tỷ lệ % trong năm (% of that year's transfers)" if not is_en else "% of that year's transfers", font=dict(color="#EC4899", size=12)),
        tickfont=dict(color="#EC4899", size=11),
        ticksuffix="%",
        range=[0, 30],
        showgrid=False,
        secondary_y=True
    )

    return _display_and_register_chart(fig, df, user_query, turn_id)

