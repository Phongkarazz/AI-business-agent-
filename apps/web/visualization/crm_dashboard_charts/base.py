"""
High-End Cyber/Neon Multi-Layer Dashboard Plotly Chart Builders.
Styled with glassmorphism aesthetics and glowing gradients.
Fully localized with instant reactive bilingual support (Vietnamese & English).
"""

import plotly.graph_objects as go
import pandas as pd
from server.shared.i18n import get_current_language


def _build_empty_dark_figure(height: int = 250) -> go.Figure:
    """Trả về khung biểu đồ Dark Mode sạch sẽ (ẩn trục tọa độ -1..6) khi không có dữ liệu."""
    is_en = (get_current_language() == "en")
    msg = "No data available for the selected period" if is_en else "Không có dữ liệu trong giai đoạn này"
    fig = go.Figure()
    fig.add_annotation(
        text=f"<b>{msg}</b>",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=12, color="#64748B", family="Inter")
    )
    fig.update_layout(
        paper_bgcolor="#11141C",
        plot_bgcolor="#11141C",
        margin=dict(l=15, r=15, t=15, b=15),
        height=height,
        showlegend=False,
        xaxis=dict(visible=False, showgrid=False, zeroline=False),
        yaxis=dict(visible=False, showgrid=False, zeroline=False)
    )
    return fig


__all__ = [k for k in list(globals()) if not k.startswith("__")]
