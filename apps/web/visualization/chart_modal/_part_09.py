from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

@st.dialog("Phân Tích Chi Tiết & Khuyến Nghị Điều Hành", width="large")
def show_chart_zoom_dialog(
    title: str,
    fig: Optional[go.Figure],
    df: Optional[pd.DataFrame] = None,
    badge: str = "Zoom High-Res",
    explanation: str = "",
    custom_anomalies: Optional[List[Dict[str, str]]] = None,
    user_query: str = ""
):
    """Render interactive high-resolution chart modal with AI explanations, anomaly detections, and action plans."""
    is_en = (get_current_language() == "en")
    clean_title = _clean_html_text(title)

    # Header
    st.markdown(f"""<div style="display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 10px; margin-bottom: 14px;">
<span style="font-size: 1.1rem; font-weight: 700; color: #F8FAFC; display: flex; align-items: center; gap: 8px;">
<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" stroke-width="2" style="vertical-align:-2px;"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>
{clean_title}
</span>
</div>""", unsafe_allow_html=True)

    # 1. High-resolution expanded chart
    if fig is not None:
        fig_large = copy.deepcopy(fig)
        cur_m = getattr(fig_large.layout, "margin", None)
        cur_l = getattr(cur_m, "l", 0) or 0 if cur_m else 0
        cur_r = getattr(cur_m, "r", 0) or 0 if cur_m else 0
        cur_t = getattr(cur_m, "t", 0) or 0 if cur_m else 0
        cur_b = getattr(cur_m, "b", 0) or 0 if cur_m else 0
        fig_large.update_layout(
            autosize=True,
            height=540,
            margin=dict(
                l=max(int(cur_l), 46),
                r=max(int(cur_r), 30),
                t=max(int(cur_t), 48),
                b=max(int(cur_b), 68)
            ),
            paper_bgcolor="#11141C",
            plot_bgcolor="#11141C",
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.16,
                xanchor="center",
                x=0.5
            )
        )
        st.plotly_chart(
            fig_large,
            use_container_width=True,
            config={
                "responsive": True,
                "displayModeBar": True,
                "displaylogo": False,
                "modeBarButtonsToRemove": ["lasso2d", "select2d"],
                "toImageButtonOptions": {"format": "png", "filename": f"zoom_{title.lower().replace(' ', '_')}", "scale": 2}
            },
            key=f"plotly_zoom_dialog_{abs(hash(str(title)))}"
        )

    # 2. Generate explanations & anomalies
    smart_exp, auto_anomalies, stats = generate_chart_smart_explanation(title, df, fig, explanation, user_query=user_query)
    final_anomalies = custom_anomalies if custom_anomalies else auto_anomalies

    # 3. Business Explanation Section
    exp_header = "Business Interpretation:" if is_en else "Diễn giải số liệu:"
    clean_smart_exp = _clean_html_text(smart_exp)
    st.markdown(f"""<div style="background: #11141C; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-top: 10px; margin-bottom: 14px;">
<div style="font-size: 0.88rem; font-weight: 600; color: #94A3B8; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
<span>{exp_header}</span>
</div>
<div style="font-size: 0.86rem; color: #F8FAFC; line-height: 1.55;">
{clean_smart_exp}
</div>
</div>""", unsafe_allow_html=True)

    # 4. Key Anomalies Section (Only render if there are actual anomalies to display)
    displayed_anomalies = (final_anomalies or [])[:4]
    if displayed_anomalies:
        anom_header = "Key Signals:" if is_en else "Điểm đáng chú ý:"
        st.markdown(f"""<div style="font-size: 0.88rem; font-weight: 600; color: #94A3B8; margin-bottom: 8px;">
<span>{anom_header}</span>
</div>""", unsafe_allow_html=True)

        default_badge = "Signal" if is_en else "Điểm chính"
        for item in displayed_anomalies:
            badge_text = _clean_html_text(item.get("badge", default_badge))
            color = item.get("color", "#60A5FA")
            text = _clean_html_text(item.get("text", ""))
            st.markdown(f"""<div style="background: #11141C; border: 1px solid rgba(255, 255, 255, 0.08); border-left: 3px solid {color}; border-radius: 8px; padding: 9px 12px; margin-bottom: 8px; display: flex; align-items: baseline; gap: 10px;">
<span style="color: {color}; font-size: 0.78rem; font-weight: 600; white-space: nowrap;">
{badge_text}:
</span>
<span style="font-size: 0.84rem; color: #E2E8F0; line-height: 1.45;">
{text}
</span>
</div>""", unsafe_allow_html=True)

    # 4.1 Context-Aware Action Recommendations
    query_for_recs = user_query if user_query else (explanation if "câu hỏi:" in explanation.lower() or "for query:" in explanation.lower() else title)
    recs = generate_contextual_action_recommendations(
        title=title,
        user_query=query_for_recs,
        df=df,
        anomalies=final_anomalies,
        stats_summary=stats,
        fig=fig
    )
    if recs:
        rec_items_html = ""
        for r in recs:
            icon = r.get("icon", SVG_TARGET)
            r_title = _clean_html_text(r.get("title", ""))
            r_act = _clean_html_text(r.get("action", ""))
            rec_items_html += f"""<div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 14px; margin-bottom: 8px;">
<div style="font-size: 0.86rem; font-weight: 600; color: #F8FAFC; margin-bottom: 4px; display: flex; align-items: center; gap: 6px;">
<span>{icon}</span> <span>{r_title}</span>
</div>
<div style="font-size: 0.82rem; color: #94A3B8; line-height: 1.5;">
{r_act}
</div>
</div>"""
        
        plan_header = "Recommended Actions:" if is_en else "Gợi ý hành động:"
        st.markdown(f"""<div style="background: #11141C; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 14px 16px; margin-top: 10px; margin-bottom: 14px;">
<div style="font-size: 0.88rem; font-weight: 600; color: #94A3B8; margin-bottom: 10px;">
<span>{plan_header}</span>
</div>
<div style="display: flex; flex-direction: column;">
{rec_items_html}
</div>
</div>""", unsafe_allow_html=True)

    # 5. Data table & CSV download
    if df is not None and not df.empty:
        tbl_label = f"View Detailed Data Table ({len(df)} rows)" if is_en else f"Xem Bảng Dữ Liệu Chi Tiết ({len(df)} dòng)"
        dl_label = "Download CSV Data" if is_en else "Tải dữ liệu CSV"
        with st.expander(tbl_label, expanded=False):
            st.dataframe(df, use_container_width=True, hide_index=True)
            csv_data = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label=dl_label,
                data=csv_data,
                file_name=f"{title.lower().replace(' ', '_')}.csv",
                mime="text/csv",
                key=f"dl_zoom_csv_{title}"
            )


def render_zoomable_chart_card(
    title: str,
    fig: go.Figure,
    df: Optional[pd.DataFrame] = None,
    badge: str = "Chart",
    explanation: str = "",
    custom_anomalies: Optional[List[Dict[str, str]]] = None,
    key: str = "chart_zoom",
    height: Optional[int] = None,
    user_query: str = ""
):
    """Render a complete cyber chart card with interactive Zoom & Analyze button and bilingual modal."""
    is_en = (get_current_language() == "en")
    zoom_label = "Zoom ↗" if is_en else "Phóng to ↗"
    zoom_help = "Zoom chart & view anomaly analysis" if is_en else "Phóng to biểu đồ & xem phân tích điểm bất thường"

    # Header bar of chart card (wider right share + auto-fit button prevents "Phón..." truncation in narrow Donut columns)
    c_head1, c_head2 = st.columns([2.7, 1.5], vertical_alignment="center")
    with c_head1:
        st.markdown(f"""<div style="padding: 4px 0;">
<span style="font-size: 0.94rem; font-weight: 600; color: #F8FAFC; letter-spacing: -0.01em;">{title}</span>
</div>""", unsafe_allow_html=True)
    with c_head2:
        zoom_clicked = st.button(zoom_label, key=f"btn_zoom_{key}", use_container_width=False, help=zoom_help)

    # Render Plotly chart
    if height:
        fig.update_layout(autosize=True, height=height)
    else:
        fig.update_layout(autosize=True)
    st.plotly_chart(fig, use_container_width=True, config={"responsive": True, "displayModeBar": False}, key=f"plotly_card_{key}")

    # Trigger zoom dialog on click
    if zoom_clicked:
        show_chart_zoom_dialog(
            title=title,
            fig=fig,
            df=df,
            badge=badge,
            explanation=explanation,
            custom_anomalies=custom_anomalies,
            user_query=user_query if user_query else title
        )

