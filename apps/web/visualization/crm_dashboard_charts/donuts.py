import pandas as pd
import plotly.graph_objects as go
from apps.web.visualization.crm_dashboard_charts.base import *  # noqa: F401,F403


def build_tickets_by_type_donut(df: pd.DataFrame, label_col: str = "Department", val_col: str = "Headcount", height: int = 250, **kwargs) -> go.Figure:
    """Biểu đồ Donut phân loại theo danh mục phòng ban hoặc type với bảng màu Neon siêu nét."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)

    lbl_c = label_col if label_col in df.columns else ("Type" if "Type" in df.columns else df.columns[0])
    val_c = val_col if val_col in df.columns else ("Headcount" if "Headcount" in df.columns else ("Total" if "Total" in df.columns else df.columns[1]))
    
    labels = df[lbl_c].tolist()
    values = df[val_c].tolist()
    
    colors_map = {
        "Development": "#3B82F6",
        "Production": "#6366F1",
        "Sales": "#14B8A6",
        "Customer Service": "#10B981",
        "Research": "#F59E0B",
        "Marketing": "#8B5CF6",
        "Quality Management": "#EC4899",
        "Human Resources": "#0EA5E9",
        "Finance": "#64748B",
        "Senior Engineer": "#3B82F6",
        "Staff": "#6366F1",
        "Engineer": "#14B8A6",
        "Senior Staff": "#10B981",
        "Technique Leader": "#F59E0B",
        "Assistant Engineer": "#8B5CF6",
        "Manager": "#EC4899"
    }
    palette = ["#3B82F6", "#6366F1", "#14B8A6", "#F59E0B", "#EC4899", "#0EA5E9", "#8B5CF6", "#10B981", "#64748B"]
    custom_colors = [colors_map.get(lbl, palette[i % len(palette)]) for i, lbl in enumerate(labels)]

    qty_label = "Quantity: " if is_en else "Số lượng: "
    ratio_label = "Ratio: " if is_en else "Tỷ lệ: "

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.66,
        sort=False,
        marker=dict(colors=custom_colors, line=dict(color="#11141C", width=2.5)),
        textinfo="percent",
        textposition="inside",
        textfont=dict(size=12, color="#FFFFFF", family="Inter", weight=900),
        hovertemplate=f"<b>%{{label}}</b><br>{qty_label}<b>%{{value:,}}</b><br>{ratio_label}<b>%{{percent}}</b><extra></extra>"
    )])

    tot_val = sum(values) if values else 0
    center_text = "TOTAL" if is_en else "TỔNG SỐ"
    fig.add_annotation(
        text=center_text,
        x=0.5, y=0.58,
        showarrow=False,
        font=dict(size=11, color="#94A3B8", family="Inter", weight=800),
        align="center"
    )
    fig.add_annotation(
        text=f"<b>{tot_val:,}</b>",
        x=0.5, y=0.43,
        showarrow=False,
        font=dict(size=20, color="#FFFFFF", family="Inter", weight=900),
        align="center"
    )

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=15, r=15, t=15, b=15),
        height=height,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.02,
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        )
    )
    return fig


def build_new_vs_returned_donut(
    df: pd.DataFrame,
    total_all: int = 1200,
    returned_count: int = 742,
    center_label: str = "Returned Tickets",
    center_val_override: int = None,
    height: int = 250,
    **kwargs
) -> go.Figure:
    """Biểu đồ Concentric Donut: Cơ cấu Giới tính hoặc Khách hàng Mới/Quay lại."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)

    lbl_col = "CustomerType" if "CustomerType" in df.columns else df.columns[0]
    val_col = "Total" if "Total" in df.columns else df.columns[1]

    labels = df[lbl_col].tolist()
    values = df[val_col].tolist()

    colors_map = {
        "Nam (Male)": "#3B82F6",
        "Nữ (Female)": "#8B5CF6",
        "Returned": "#8B5CF6",
        "New": "#3B82F6"
    }
    custom_colors = [colors_map.get(lbl, "#14B8A6") for lbl in labels]

    qty_label = "Quantity: " if is_en else "Số lượng: "
    ratio_label = "Ratio: " if is_en else "Tỷ lệ: "

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.72,
        sort=False,
        marker=dict(colors=custom_colors, line=dict(color="#11141C", width=3)),
        textinfo="percent",
        textposition="inside",
        textfont=dict(size=12, color="#FFFFFF", family="Inter", weight=900),
        hovertemplate=f"<b>%{{label}}</b><br>{qty_label}<b>%{{value:,}}</b><br>{ratio_label}<b>%{{percent}}</b><extra></extra>"
    )])

    disp_val = center_val_override if center_val_override is not None else returned_count
    fig.add_annotation(
        text=str(center_label).upper(),
        x=0.5, y=0.58,
        showarrow=False,
        font=dict(size=11, color="#94A3B8", family="Inter", weight=800),
        align="center"
    )
    fig.add_annotation(
        text=f"<b>{disp_val:,}</b>",
        x=0.5, y=0.43,
        showarrow=False,
        font=dict(size=20, color="#FFFFFF", family="Inter", weight=900),
        align="center"
    )

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=15, r=15, t=15, b=15),
        height=height,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.02,
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        )
    )
    return fig



def build_donut_chart(
    df: pd.DataFrame,
    label_col: str,
    val_col: str,
    colors: list = None,
    height: int = 250
) -> go.Figure:
    """Biểu đồ Donut phát sáng phân tích tỷ trọng theo danh mục/thị phần."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)
    fig = go.Figure()

    default_colors = ["#3B82F6", "#38BDF8", "#8B5CF6", "#F59E0B", "#10B981", "#A855F7", "#EC4899", "#F97316"]
    slice_colors = colors or default_colors
    val_label = "Value: " if is_en else "Giá trị: "

    fig.add_trace(go.Pie(
        labels=df[label_col].tolist(),
        values=df[val_col].tolist(),
        hole=0.55,
        marker=dict(colors=slice_colors, line=dict(color="#11141C", width=2)),
        textinfo="percent+label",
        textfont=dict(color="#FFFFFF", size=11, family="Inter", weight=700),
        hovertemplate=f"<b>%{{label}}</b><br>{val_label}<b>%{{value:,.0f}}</b> (%{{percent}})<extra></extra>"
    ))

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=15, r=15, t=20, b=20),
        height=height,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.15,
            xanchor="center",
            x=0.5,
            font=dict(color="#CBD5E1", size=10, family="Inter", weight=600)
        )
    )
    return fig

