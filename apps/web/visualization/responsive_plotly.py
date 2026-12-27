"""Responsive Plotly layout helpers for desktop wide canvas and mobile viewports."""

from __future__ import annotations

from typing import Any, Optional

import plotly.graph_objects as go

RESPONSIVE_PLOTLY_CONFIG: dict[str, Any] = {
    "responsive": True,
    "displayModeBar": "hover",
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}

CARD_PLOTLY_CONFIG: dict[str, Any] = {
    "responsive": True,
    "displayModeBar": False,
}


def apply_responsive_chart_layout(
    fig: Optional[go.Figure],
    *,
    is_compact: bool = False,
) -> Optional[go.Figure]:
    """Apply autosizing, balanced margins, and collision-free legends to a Plotly figure."""
    if fig is None:
        return None

    cur_margin = getattr(fig.layout, "margin", None)
    cur_l = int(getattr(cur_margin, "l", 0) or 0) if cur_margin else 0
    cur_r = int(getattr(cur_margin, "r", 0) or 0) if cur_margin else 0
    cur_t = int(getattr(cur_margin, "t", 0) or 0) if cur_margin else 0
    cur_b = int(getattr(cur_margin, "b", 0) or 0) if cur_margin else 0

    trace_count = len(getattr(fig, "data", []) or [])
    layout_kwargs: dict[str, Any] = {
        "autosize": True,
        "margin": dict(
            l=max(cur_l, 42 if not is_compact else 36),
            r=max(cur_r, 20 if not is_compact else 16),
            t=max(cur_t, 44 if not is_compact else 38),
            b=max(cur_b, 64 if trace_count > 1 else 52),
        ),
        "hoverlabel": dict(
            bgcolor="#11141C",
            bordercolor="rgba(255, 255, 255, 0.16)",
            font=dict(color="#F8FAFC", size=12),
        ),
    }

    # Place multi-trace legends horizontally below plot area so narrow screens never clip labels
    if trace_count <= 8:
        layout_kwargs["legend"] = dict(
            orientation="h",
            yanchor="top",
            y=-0.18 if not is_compact else -0.22,
            xanchor="center",
            x=0.5,
            font=dict(size=11, color="#CBD5E1"),
        )

    fig.update_layout(**layout_kwargs)
    return fig
