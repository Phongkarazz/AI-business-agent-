import pandas as pd
import plotly.graph_objects as go
from apps.web.visualization.crm_dashboard_charts.base import *  # noqa: F401,F403


def build_latency_wave_chart(
    df: pd.DataFrame,
    name_1: str = "First Reply (h)",
    name_2: str = "Full Resolve (h)",
    peak_text: str = "04 October<br><b>2.5 hours</b>"
) -> go.Figure:
    """Biểu đồ sóng kép (Top Right Wave Chart) hỗ trợ đa lĩnh vực."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(180)
    fig = go.Figure()
    x_vals = df["DayLabel"].tolist() if "DayLabel" in df else [f"D{i+1}" for i in range(len(df))]
    
    # 1. Curve 1 (Cyan Wave)
    if "ReplyHours" in df:
        y_rep = df["ReplyHours"].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_rep,
            name=name_1,
            mode="lines",
            line=dict(color="#3B82F6", width=3, shape="spline", smoothing=1.3),
            fill="tozeroy",
            fillcolor="rgba(0, 240, 255, 0.22)",
            hoverinfo="x+y"
        ))
    
    # 2. Curve 2 (Purple / Pink Wave)
    if "ResolveHours" in df:
        y_res = df["ResolveHours"].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_res,
            name=name_2,
            mode="lines",
            line=dict(color="#B347EB", width=3, shape="spline", smoothing=1.3),
            fill="tonexty",
            fillcolor="rgba(179, 71, 235, 0.25)",
            hoverinfo="x+y"
        ))

    # Highlight Marker Peak
    if len(x_vals) >= 1:
        idx = len(x_vals) - 1 if len(x_vals) <= 4 else min(3, len(x_vals) - 1)
        if "ReplyHours" in df and len(df["ReplyHours"]) > 0:
            idx = int(df["ReplyHours"].tolist().index(max(df["ReplyHours"])))
        pk_x = x_vals[idx]
        pk_y = df["ReplyHours"].iloc[idx] if "ReplyHours" in df else 2.5
        fig.add_trace(go.Scatter(
            x=[pk_x],
            y=[pk_y],
            mode="markers+text",
            marker=dict(size=12, color="#3B82F6", line=dict(color="#FFFFFF", width=2)),
            showlegend=False,
            hoverinfo="skip"
        ))
        
        peak_prefix = "Peak: " if is_en else "Đỉnh: "
        display_peak = peak_text if ("<br>" in peak_text or "<b>" in peak_text) else f"{peak_prefix}<b>{peak_text}</b>"
        fig.add_annotation(
            x=pk_x,
            y=pk_y * 1.05 if pk_y > 10 else pk_y + 0.6,
            text=display_peak,
            showarrow=True,
            arrowhead=2,
            arrowcolor="#3B82F6",
            arrowsize=0.8,
            ax=0,
            ay=-36,
            bgcolor="rgba(0, 240, 255, 0.85)",
            font=dict(color="#0A0E23", size=10, family="Inter", weight=700),
            borderpad=4,
            bordercolor="#3B82F6"
        )

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=10, r=10, t=25, b=25),
        height=180,
        showlegend=False,
        xaxis=dict(
            showgrid=False,
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter", weight=600)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            showticklabels=False
        )
    )
    return fig


def build_created_vs_solved_chart(
    df: pd.DataFrame,
    max_point: dict = None,
    name_solved: str = "Tickets Solved",
    name_created: str = "Tickets Created"
) -> go.Figure:
    """Biểu đồ chính Wave Line & Area với Peak Max annotation."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(240)
    fig = go.Figure()
    x_vals = df["MonthName"].tolist() if "MonthName" in df else df.iloc[:, 0].tolist()
    
    # 1. Primary Solid Cyan Line
    if "Tickets_Solved" in df:
        y_solved = df["Tickets_Solved"].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_solved,
            name=name_solved,
            mode="lines+markers",
            line=dict(color="#3B82F6", width=3.5, shape="spline", smoothing=1.2),
            marker=dict(size=7, color="#3B82F6"),
            fill="tozeroy",
            fillcolor="rgba(0, 240, 255, 0.12)",
            hovertemplate=f"<b>%{{x}}</b><br>{name_solved}: <b>%{{y:,.0f}}</b><extra></extra>"
        ))

    # 2. Secondary Dashed Magenta Line
    if "Tickets_Created" in df:
        y_created = df["Tickets_Created"].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y_created,
            name=name_created,
            mode="lines+markers",
            line=dict(color="#8B5CF6", width=2.5, dash="dot", shape="spline", smoothing=1.2),
            marker=dict(size=6, color="#8B5CF6"),
            hovertemplate=f"<b>%{{x}}</b><br>{name_created}: <b>%{{y:,.0f}}</b><extra></extra>"
        ))

    # Peak Max Annotation
    if max_point and "month" in max_point and "val" in max_point:
        m_x = max_point["month"]
        m_y = max_point["val"]
        fig.add_trace(go.Scatter(
            x=[m_x],
            y=[m_y],
            mode="markers",
            marker=dict(size=14, color="#3B82F6", line=dict(color="#FFFFFF", width=2.5)),
            showlegend=False,
            hoverinfo="skip"
        ))
        fig.add_annotation(
            x=m_x,
            y=m_y,
            text=f"<b>Max = {m_y:,}</b>",
            showarrow=True,
            arrowhead=2,
            arrowcolor="#8B5CF6",
            arrowsize=0.8,
            ax=-25,
            ay=-30,
            bgcolor="#8B5CF6",
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=800),
            borderpad=5,
            bordercolor="#8B5CF6"
        )

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=35, r=20, t=30, b=30),
        height=240,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#FFFFFF", size=11, family="Inter", weight=700)
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=11, family="Inter", weight=600)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        ),
        hoverlabel=dict(
            bgcolor="#0F1424",
            font_size=12,
            font_family="Inter",
            bordercolor="#3B82F6"
        )
    )
    return fig


def build_hr_trend_chart(
    df: pd.DataFrame,
    x_col: str = "TimePeriod",
    y1_col: str = "Metric1",
    y2_col: str = "Metric2",
    name_1: str = "Tuyển dụng mới",
    name_2: str = "Nhân sự Nam",
    unit: str = "người",
    max_point: dict = None,
    height: int = 280
) -> go.Figure:
    """Biểu đồ Trend đa đường Neon Spline/Wave đồng bộ trực tiếp với Time Filter."""
    is_en = (get_current_language() == "en")
    if df is None or df.empty:
        return _build_empty_dark_figure(height)
    fig = go.Figure()

    xc = x_col if x_col in df.columns else df.columns[0]
    x_vals = [str(x) for x in df[xc].tolist()]
    peak_label = "Peak" if is_en else "Đỉnh"

    # 1. Primary Solid Cyan Line with Area Gradient Fill
    if y1_col in df.columns:
        y1_vals = df[y1_col].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y1_vals,
            name=name_1,
            mode="lines+markers",
            line=dict(color="#3B82F6", width=3.5, shape="spline", smoothing=1.3),
            marker=dict(size=7, color="#3B82F6", line=dict(color="#FFFFFF", width=1.5)),
            fill="tozeroy",
            fillcolor="rgba(0, 240, 255, 0.16)",
            hovertemplate=f"<b>%{{x}}</b><br>{name_1}: <b>%{{y:,.0f}} {unit}</b><extra></extra>"
        ))

    # 2. Secondary Glowing Magenta/Purple Line
    if y2_col in df.columns:
        y2_vals = df[y2_col].tolist()
        fig.add_trace(go.Scatter(
            x=x_vals,
            y=y2_vals,
            name=name_2,
            mode="lines+markers",
            line=dict(color="#8B5CF6", width=2.8, dash="dot", shape="spline", smoothing=1.3),
            marker=dict(size=6, color="#8B5CF6"),
            fill="tonexty" if y1_col in df.columns else "tozeroy",
            fillcolor="rgba(232, 121, 249, 0.12)",
            hovertemplate=f"<b>%{{x}}</b><br>{name_2}: <b>%{{y:,.0f}} {unit}</b><extra></extra>"
        ))

    # Highlight Peak Max Callout Badge
    if max_point and "x" in max_point and "y" in max_point:
        m_x = str(max_point["x"])
        m_y = max_point["y"]
        fig.add_trace(go.Scatter(
            x=[m_x],
            y=[m_y],
            mode="markers",
            marker=dict(size=14, color="#3B82F6", line=dict(color="#FFFFFF", width=2.5)),
            showlegend=False,
            hoverinfo="skip"
        ))
        fig.add_annotation(
            x=m_x,
            y=m_y,
            text=f"<b>{peak_label}: {m_y:,.0f} {unit}</b>",
            showarrow=True,
            arrowhead=2,
            arrowcolor="#3B82F6",
            arrowsize=0.8,
            ax=-25,
            ay=-32,
            bgcolor="#3B82F6",
            font=dict(color="#0A0E23", size=11, family="Inter", weight=900),
            borderpad=5,
            bordercolor="#3B82F6"
        )
    elif y1_col in df.columns and len(df[y1_col]) > 0:
        max_idx = int(df[y1_col].tolist().index(max(df[y1_col])))
        m_x = x_vals[max_idx]
        m_y = df[y1_col].iloc[max_idx]
        fig.add_trace(go.Scatter(
            x=[m_x],
            y=[m_y],
            mode="markers",
            marker=dict(size=14, color="#3B82F6", line=dict(color="#FFFFFF", width=2.5)),
            showlegend=False,
            hoverinfo="skip"
        ))
        fig.add_annotation(
            x=m_x,
            y=m_y,
            text=f"<b>{peak_label}: {m_y:,.0f} {unit}</b>",
            showarrow=True,
            arrowhead=2,
            arrowcolor="#3B82F6",
            arrowsize=0.8,
            ax=-25,
            ay=-32,
            bgcolor="#3B82F6",
            font=dict(color="#0A0E23", size=11, family="Inter", weight=900),
            borderpad=5,
            bordercolor="#3B82F6"
        )

    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=35, r=20, t=30, b=30),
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
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=11, family="Inter", weight=600)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.08)",
            showline=False,
            zeroline=False,
            tickfont=dict(color="#CBD5E1", size=10, family="Inter")
        ),
        hoverlabel=dict(
            bgcolor="#0F1424",
            font_size=12,
            font_family="Inter",
            bordercolor="#3B82F6"
        )
    )
    return fig

