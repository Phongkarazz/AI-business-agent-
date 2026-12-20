import pandas as pd
import plotly.graph_objects as go
from apps.web.visualization.crm_dashboard_charts.base import *  # noqa: F401,F403


def build_weekday_bar_chart(df: pd.DataFrame, height: int = 240, **kwargs) -> go.Figure:
    """Biểu đồ Cột Gradient: Phân bổ số lượng theo danh mục với độ tương phản cao."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)

    days = df["WeekDay"].tolist() if "WeekDay" in df.columns else df.iloc[:, 0].tolist()
    totals = df["Total"].tolist() if "Total" in df.columns else df.iloc[:, 1].tolist()

    bar_colors = [
        "#3B82F6",
        "#38BDF8",
        "#818CF8",
        "#A855F7",
        "#EC4899",
        "#F43F5E",
        "#FB923C",
        "#FBBF24",
        "#34D399"
    ]

    val_label = "Value: " if is_en else "Giá trị: "

    fig = go.Figure(data=[go.Bar(
        x=days,
        y=totals,
        marker=dict(
            color=bar_colors[:len(days)] if len(days) <= len(bar_colors) else [bar_colors[i % len(bar_colors)] for i in range(len(days))],
            line=dict(color="#FFFFFF", width=1.2)
        ),
        text=[f"{v:,.0f}" if isinstance(v, (int, float)) and v >= 100 else (f"{v:,.1f}" if isinstance(v, (int, float)) else f"{v}") for v in totals],
        textposition="outside",
        textfont=dict(color="#FFFFFF", size=11, family="Inter", weight=800),
        hovertemplate=f"<b>%{{x}}</b><br>{val_label}<b>%{{y:,.0f}}</b><extra></extra>"
    )])

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=25, r=15, t=25, b=30),
        height=height,
        showlegend=False,
        xaxis=dict(
            showgrid=False,
            showline=False,
            zeroline=False,
            tickfont=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        ),
        hoverlabel=dict(
            bgcolor="#0E1326",
            font_size=12,
            font_family="Inter",
            bordercolor="#3B82F6"
        )
    )
    return fig


def build_horizontal_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    name: str = "",
    color_hex: str = "rgba(0, 240, 255, 0.9)",
    height: int = 240,
    **kwargs
) -> go.Figure:
    """Biểu đồ Thanh Ngang (Horizontal Bar Chart) tối ưu cho Top phòng ban/sản phẩm/địa lý với độ sắc nét tuyệt đối."""
    if df is None or df.empty:
        return _build_empty_dark_figure(height)

    df_sorted = df.sort_values(x_col, ascending=True) if x_col in df.columns else df
    y_vals = df_sorted[y_col].tolist() if y_col in df_sorted.columns else df_sorted.iloc[:, 0].tolist()
    x_vals = df_sorted[x_col].tolist() if x_col in df_sorted.columns else df_sorted.iloc[:, 1].tolist()

    colors = [
        "#334155",
        "#1E40AF",
        "#1D4ED8",
        "#2563EB",
        "#3B82F6"
    ]

    metric_name = name or x_col

    fig = go.Figure(data=[go.Bar(
        x=x_vals,
        y=y_vals,
        name=metric_name,
        orientation="h",
        marker=dict(
            color=colors[-len(x_vals):] if len(x_vals) <= len(colors) else "#3B82F6",
            line=dict(width=0)
        ),
        text=[f"<b>{v:,.0f}</b>" if isinstance(v, (int, float)) else f"<b>{v}</b>" for v in x_vals],
        textposition="inside",
        textfont=dict(color="#F8FAFC", size=11, family="Inter", weight=700),
        insidetextanchor="middle",
        hovertemplate=f"<b>%{{y}}</b><br>{metric_name}: <b>%{{x:,.0f}}</b><extra></extra>"
    )])

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=20, r=20, t=15, b=15),
        height=height,
        showlegend=False,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            automargin=True,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        ),
        yaxis=dict(
            showgrid=False,
            showline=False,
            zeroline=False,
            automargin=True,
            tickfont=dict(color="#FFFFFF", size=11, family="Inter", weight=800)
        )
    )
    return fig


def build_multi_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_cols: list,
    names: list,
    colors: list = None,
    height: int = 260
) -> go.Figure:
    """Biểu đồ Cột Nhóm Đa Chỉ Số (Grouped Bar Chart) so sánh Min/Avg/Max hoặc nhiều chỉ tiêu."""
    if df is None or df.empty:
        return _build_empty_dark_figure(height)
    fig = go.Figure()

    default_colors = ["#38BDF8", "#3B82F6", "#8B5CF6", "#F59E0B"]
    bar_colors = colors or default_colors

    x_vals = df[x_col].tolist()
    for i, col in enumerate(y_cols):
        if col in df.columns:
            fig.add_trace(go.Bar(
                name=names[i] if i < len(names) else col,
                x=x_vals,
                y=df[col].tolist(),
                marker=dict(
                    color=bar_colors[i % len(bar_colors)],
                    line=dict(color="#FFFFFF", width=1)
                ),
                hovertemplate=f"<b>%{{x}}</b><br>{names[i] if i < len(names) else col}: <b>%{{y:,.0f}}</b><extra></extra>"
            ))

    fig.update_layout(
        barmode="group",
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=25, r=15, t=30, b=30),
        height=height,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        ),
        xaxis=dict(
            showgrid=False,
            showline=False,
            zeroline=False,
            tickfont=dict(color="#FFFFFF", size=10, family="Inter", weight=700)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        )
    )
    return fig


def build_multi_line_chart(
    df: pd.DataFrame,
    x_col: str,
    series_dict: dict,
    height: int = 260
) -> go.Figure:
    """Biểu đồ đa đường Neon Spline hiển thị nhiều chuỗi dữ liệu (ví dụ: tăng trưởng theo phòng ban)."""
    if df is None or df.empty:
        return _build_empty_dark_figure(height)
    fig = go.Figure()

    palette = ["#3B82F6", "#8B5CF6", "#38BDF8", "#F59E0B", "#10B981", "#A855F7", "#EC4899", "#3B82F6", "#F97316"]
    x_vals = [str(x) for x in df[x_col].tolist()]

    for i, (col_name, label) in enumerate(series_dict.items()):
        if col_name in df.columns:
            fig.add_trace(go.Scatter(
                x=x_vals,
                y=df[col_name].tolist(),
                name=label,
                mode="lines+markers",
                line=dict(color=palette[i % len(palette)], width=2.5, shape="spline", smoothing=1.2),
                marker=dict(size=5, color=palette[i % len(palette)]),
                hovertemplate=f"<b>%{{x}}</b><br>{label}: <b>%{{y:,.0f}}</b><extra></extra>"
            ))

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=30, r=15, t=30, b=30),
        height=height,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#FFFFFF", size=10, family="Inter", weight=600)
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter", weight=600)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        )
    )
    return fig



def build_sales_dual_axis_chart(
    df: pd.DataFrame,
    x_col: str = "Month",
    rev_col: str = "Revenue",
    box_col: str = "Boxes",
    height: int = 280,
    rev_name: str = None,
    box_name: str = None,
    rev_prefix: str = "$",
    rev_suffix: str = "",
    box_unit: str = None,
) -> go.Figure:
    """Biểu đồ sóng kép phối hợp Cột (Giá trị chính) và Đường Spline (Sản lượng / Số lượng)."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)
    fig = go.Figure()

    x_vals = df[x_col].tolist()
    rev_name = rev_name or ("Revenue ($)" if is_en else "Doanh Số ($)")
    box_name = box_name or ("Boxes Sold" if is_en else "Số Lượng Hộp")
    box_unit = box_unit if box_unit is not None else ("boxes" if is_en else "hộp")
    box_unit_pad = f" {box_unit}" if box_unit else ""

    # 1. Bar Trace: Primary Metric
    if rev_col in df.columns:
        fig.add_trace(go.Bar(
            x=x_vals,
            y=df[rev_col].tolist(),
            name=rev_name,
            marker=dict(
                color="#3B82F6",
                opacity=0.85,
                line=dict(color="#FFFFFF", width=1)
            ),
            yaxis="y",
            hovertemplate=f"<b>%{{x}}</b><br>{rev_name}: <b>{rev_prefix}%{{y:,.0f}}{rev_suffix}</b><extra></extra>"
        ))

    # 2. Line Trace: Volume / Secondary Metric
    if box_col in df.columns:
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=df[box_col].tolist(),
            name=box_name,
            mode="lines+markers",
            line=dict(color="#8B5CF6", width=3, shape="spline", smoothing=1.3),
            marker=dict(size=7, color="#8B5CF6", line=dict(color="#FFFFFF", width=1.5)),
            yaxis="y2",
            hovertemplate=f"<b>%{{x}}</b><br>{box_name}: <b>%{{y:,.0f}}{box_unit_pad}</b><extra></extra>"
        ))

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=25, r=25, t=30, b=30),
        height=height,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        ),
        xaxis=dict(
            showgrid=False,
            showline=False,
            zeroline=False,
            tickfont=dict(color="#FFFFFF", size=10, family="Inter", weight=700)
        ),
        yaxis=dict(
            title=dict(text=rev_name, font=dict(color="#3B82F6", size=11, family="Inter", weight=700)),
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#3B82F6", size=10, family="Inter")
        ),
        yaxis2=dict(
            title=dict(text=box_name, font=dict(color="#8B5CF6", size=11, family="Inter", weight=700)),
            overlaying="y",
            side="right",
            showgrid=False,
            showline=False,
            zeroline=False,
            tickfont=dict(color="#8B5CF6", size=10, family="Inter")
        )
    )
    return fig
