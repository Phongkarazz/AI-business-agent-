"""Adaptive DataFrame renderer with row-count toolbar and fullscreen modal."""

from __future__ import annotations

from typing import Any, Optional

import pandas as pd
import streamlit as st


def compute_dataframe_height(row_count: int, max_visible_rows: int = 15) -> int:
    """Compute a readable Streamlit DataFrame height in px without clipping small tables."""
    safe_rows = max(0, int(row_count or 0))
    if safe_rows <= 0:
        return 120
    visible_rows = min(safe_rows, max(1, int(max_visible_rows)))
    return min(580, 44 + 35 * visible_rows)


def _render_st_dataframe(
    target_df: pd.DataFrame,
    *,
    column_config: Optional[dict[str, Any]] = None,
    hide_index: bool = True,
    height: int = 360,
    key: Optional[str] = None,
) -> None:
    """Render st.dataframe safely across Streamlit versions with full-width stretch."""
    kwargs: dict[str, Any] = {
        "hide_index": hide_index,
        "height": height,
    }
    if column_config:
        kwargs["column_config"] = column_config
    if key:
        kwargs["key"] = key
    try:
        st.dataframe(target_df, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(target_df, use_container_width=True, **kwargs)


@st.dialog("Full Data Table", width="large")
def show_full_table_dialog(
    df: pd.DataFrame,
    display_df: Optional[pd.DataFrame] = None,
    column_config: Optional[dict[str, Any]] = None,
    hide_index: bool = True,
    title: str = "",
    is_en: bool = False,
    turn_id: str = "main",
) -> None:
    """Display the entire dataset in a large interactive modal with CSV download."""
    shown_df = display_df if display_df is not None else df
    total_rows = len(df)
    total_cols = len(shown_df.columns)
    heading = title.strip() or ("Full Table View" if is_en else "Xem toàn bộ bảng dữ liệu")
    st.markdown(
        f'<div style="font-size: 1.05rem; font-weight: 700; color: #F8FAFC; margin-bottom: 4px;">'
        f"{heading}</div>",
        unsafe_allow_html=True,
    )
    meta_txt = (
        f"{total_rows:,} rows · {total_cols} columns"
        if is_en
        else f"{total_rows:,} dòng · {total_cols} cột"
    )
    st.caption(meta_txt)
    modal_height = min(740, max(240, 48 + 35 * min(len(shown_df), 20)))
    _render_st_dataframe(
        shown_df,
        column_config=column_config,
        hide_index=hide_index,
        height=modal_height,
        key=f"dlg_df_{turn_id}",
    )
    st.download_button(
        "Download CSV" if is_en else "Tải CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"table_{turn_id}.csv",
        mime="text/csv",
        key=f"dlg_csv_{turn_id}",
    )


def render_adaptive_dataframe(
    df: pd.DataFrame,
    display_df: Optional[pd.DataFrame] = None,
    *,
    column_config: Optional[dict[str, Any]] = None,
    hide_index: bool = True,
    turn_id: str = "main",
    is_en: bool = False,
    title: str = "",
    max_preview_rows: Optional[int] = None,
    show_expand_button: bool = True,
) -> None:
    """Render DataFrame with explicit row/column summary, dynamic height, and Expand modal."""
    if df is None:
        return
    base_df = display_df if display_df is not None else df
    total_rows = len(df)
    total_cols = len(base_df.columns)

    if max_preview_rows is not None and len(base_df) > max_preview_rows:
        shown_df = base_df.head(max_preview_rows)
    else:
        shown_df = base_df
    shown_rows = len(shown_df)

    if is_en:
        badge_txt = (
            f"Showing {shown_rows:,} / {total_rows:,} rows · {total_cols} cols"
            if shown_rows < total_rows
            else f"{total_rows:,} rows · {total_cols} columns"
        )
        expand_lbl = "Expand table ↗"
        expand_help = "Open full table view in a large window"
    else:
        badge_txt = (
            f"Hiển thị {shown_rows:,} / {total_rows:,} dòng · {total_cols} cột"
            if shown_rows < total_rows
            else f"{total_rows:,} dòng · {total_cols} cột"
        )
        expand_lbl = "Mở rộng bảng ↗"
        expand_help = "Mở rộng toàn bộ bảng dữ liệu để xem đủ dòng và cột"

    expand_clicked = False
    if show_expand_button and total_rows > 0:
        c_info, c_exp = st.columns([4.5, 1.3], vertical_alignment="center")
        with c_info:
            st.markdown(
                f'<div class="vx-table-toolbar"><span class="vx-row-badge">{badge_txt}</span></div>',
                unsafe_allow_html=True,
            )
        with c_exp:
            expand_clicked = st.button(
                expand_lbl,
                key=f"btn_expand_tbl_{turn_id}",
                use_container_width=True,
                help=expand_help,
            )
    else:
        st.markdown(
            f'<div class="vx-table-toolbar"><span class="vx-row-badge">{badge_txt}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)
    _render_st_dataframe(
        shown_df,
        column_config=column_config,
        hide_index=hide_index,
        height=compute_dataframe_height(shown_rows),
        key=f"tbl_main_{turn_id}",
    )

    if expand_clicked:
        show_full_table_dialog(
            df=df,
            display_df=base_df,
            column_config=column_config,
            hide_index=hide_index,
            title=title,
            is_en=is_en,
            turn_id=turn_id,
        )
