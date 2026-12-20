from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _format_generic_metric_val(val: float, unit_style: str = "number") -> str:
    """Format numeric KPI cleanly according to inferred unit style (vnd, usd, count, number)."""
    try:
        v = float(val or 0.0)
    except Exception:
        return str(val)
    if unit_style == "vnd":
        if abs(v) >= 1_000_000_000:
            return f"{v / 1_000_000_000:,.2f}B đ"
        return f"{v:,.0f} đ"
    if unit_style == "usd":
        if abs(v) >= 1000 and float(v).is_integer():
            return f"${v:,.0f}"
        return f"${v:,.2f}"
    if float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:,.2f}"


def _render_generic_dashboard(engine):
    """Dashboard Đa Tầng Tự Động Sinh Thích Ứng Cho Mọi CSDL Mới Bất Kỳ (Bilingual)."""
    is_en = (get_current_language() == "en")
    schema_meta = discover_generic_database_schema(engine)
    tables = schema_meta.get("tables", [])
    min_year = schema_meta.get("min_year", 2020)
    max_year = schema_meta.get("max_year", 2024)
    has_timeline = schema_meta.get("has_timeline", False)

    current_layer = st.session_state.get("generic_dashboard_layer", "overview")

    layer_names = {"overview": "Executive Overview" if is_en else "Tổng quan CSDL"}
    for t_n in tables:
        r_cnt = schema_meta.get("meta", {}).get(t_n, {}).get("row_count", 0)
        recs_suf = "records" if is_en else "bản ghi"
        tbl_pref = "Table" if is_en else "Bảng"
        t_lbl = _humanize_dashboard_label(t_n, is_en=is_en)
        layer_names[f"tbl_{t_n}"] = f"{tbl_pref}: {t_lbl} ({r_cnt:,} {recs_suf})"

    layer_keys = list(layer_names.keys())
    current_idx = layer_keys.index(current_layer) if current_layer in layer_keys else 0

    c_hdr1, c_hdr2, c_hdr3 = st.columns([4.6, 2.8, 1.8])
    with c_hdr1:
        st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 4px;">
            <div style="font-size: 1.45rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">{"Database Overview Dashboard" if is_en else "Bảng Điều Hành Dữ Liệu"}</div>
        </div>
        """, unsafe_allow_html=True)

    with c_hdr2:
        selected_l = st.selectbox(
            "Select Layer" if is_en else "Chọn tầng phân tích",
            layer_keys,
            format_func=lambda x: layer_names[x],
            index=current_idx,
            key="generic_layer_selectbox",
            label_visibility="collapsed"
        )
        if selected_l != current_layer:
            st.session_state["generic_dashboard_layer"] = selected_l
            st.rerun()
        current_layer = st.session_state.get("generic_dashboard_layer", "overview")

    with c_hdr3:
        if st.button(t("hr_btn_main_chat"), type="secondary", use_container_width=True, key="btn_generic_header_chat", help=t("hr_main_chat_help")):
            st.session_state["view_mode"] = "chat"
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Routing
    if current_layer == "overview":
        _render_generic_layer_overview(engine, schema_meta)
    elif current_layer.startswith("tbl_"):
        tbl_name = current_layer[4:]
        _render_generic_layer_table(engine, tbl_name, schema_meta)

