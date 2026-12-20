from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_generic_layer_table(engine, table_name: str, schema_meta: dict):
    """Hiển thị KPI, biểu đồ & dữ liệu chi tiết một bảng cụ thể trong CSDL mới (Bilingual)."""
    is_en = (get_current_language() == "en")
    min_year = schema_meta.get("min_year", 2020)
    max_year = schema_meta.get("max_year", 2024)
    tbl_meta = schema_meta.get("meta", {}).get(table_name, {})
    has_tbl_date = bool(tbl_meta.get("date_columns")) and schema_meta.get("has_timeline", False)

    c_bc1, c_bc2 = st.columns([6, 1])
    table_lbl = _humanize_dashboard_label(table_name, is_en=is_en)
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        tbl_lbl = "Table" if is_en else "Bảng"
        st.markdown(f"<div class='layer-breadcrumb'><a href='#' style='color:#64748B;'>{bc_home}</a> / <b>{tbl_lbl}: {table_lbl}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "← Home" if is_en else "← Trang Chủ"
        if st.button(back_btn_lbl, key=f"btn_back_gen_{table_name}", use_container_width=True):
            _set_layer("overview", domain_key="generic")

    if has_tbl_date:
        start_year, end_year = _render_timeline_slider(f"gen_tbl_{table_name}", min_year=min_year, max_year=max_year, domain_key="generic")
    else:
        start_year, end_year = None, None

    data = fetch_generic_table_data(engine, table_name, schema_meta, start_year=start_year, end_year=end_year)
    df = data["df"]
    cat_df = data.get("cat_df", pd.DataFrame())
    status_df = data.get("status_df", pd.DataFrame())
    trend_df = data.get("trend_df", pd.DataFrame())
    num_col = data.get("num_col")
    unit_style = data.get("unit_style", "number")
    num_col_lbl = _humanize_dashboard_label(num_col, is_en=is_en) if num_col else ""
    cat_col_raw = data.get("main_cat_col")
    cat_col_lbl = _humanize_dashboard_label(cat_col_raw, is_en=is_en) if cat_col_raw else ""
    st_col_raw = data.get("status_col")
    st_col_lbl = _humanize_dashboard_label(st_col_raw, is_en=is_en) if st_col_raw else ("Group" if is_en else "Nhóm")
    qty_col_raw = data.get("qty_col")
    qty_col_lbl = _humanize_dashboard_label(qty_col_raw, is_en=is_en) if qty_col_raw else ""

    # 3 Table KPI Cards
    excl_cnt_tbl = int(data.get("excluded_status_count") or 0)
    tbl_row_cnt = int(data.get('row_count', len(df)))
    tbl_sub_txt = (
        (f"{len(df.columns)} cols • -{excl_cnt_tbl} excl." if is_en else f"{len(df.columns)} cột • loại {excl_cnt_tbl} hủy/trả")
        if excl_cnt_tbl > 0 else
        (f"{len(df.columns)} columns" if is_en else f"{len(df.columns)} trường dữ liệu")
    )
    tk1, tk2, tk3 = st.columns(3)
    with tk1:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-cyan",
            title="RECORDS" if is_en else "SỐ BẢN GHI",
            val_html=f"{tbl_row_cnt:,}",
            badge_text=table_lbl,
            sub_text=tbl_sub_txt,
            bench_label="Completeness" if is_en else "Sẵn sàng phân tích",
            bench_pct=100.0,
            delta_str=f"{data['exec_time_ms']:.0f} ms",
            delta_dir="up",
            status_text="🟢 LIVE",
            status_level="good",
            fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
        )
    with tk2:
        if num_col:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title=_format_total_kpi_title(num_col_lbl, is_en=is_en),
                val_html=_format_generic_metric_val(data.get("sum_val", 0.0), unit_style),
                badge_text="Metric Sum",
                sub_text=f"Avg: {_format_generic_metric_val(data.get('avg_val', 0.0), unit_style)}",
                bench_label="Coverage" if is_en else "Độ phủ số liệu",
                bench_pct=100.0,
                delta_str=num_col_lbl,
                delta_dir="up",
                status_text="🟢 SUMMED",
                status_level="good",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )
        else:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title="FIELDS" if is_en else "SỐ TRƯỜNG DỮ LIỆU",
                val_html=f"{len(df.columns)}",
                badge_text="Schema",
                sub_text="Attribute Count" if is_en else "Thuộc tính bảng",
                bench_label="Indexed",
                bench_pct=100.0,
                delta_str="SQLite/SQL",
                delta_dir="up",
                status_text="🟢 READY",
                status_level="good",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )
    with tk3:
        if not cat_df.empty:
            import html as _html_tbl
            top_c_name = str(cat_df["Category"].iloc[0])
            top_c_full = _html_tbl.escape(top_c_name)
            top_c_val = float(cat_df["MetricSum"].iloc[0]) if ("MetricSum" in cat_df.columns and num_col) else float(cat_df["Count"].iloc[0])
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title=f"TOP ({cat_col_lbl or 'GROUP'})" if is_en else f"DẪN ĐẦU ({(cat_col_lbl or 'NHÓM').upper()})",
                val_html=top_c_full,
                badge_text="Leader" if is_en else "Dẫn đầu",
                sub_text=_format_generic_metric_val(top_c_val, unit_style if num_col else "count"),
                bench_label="Category Focus" if is_en else "Tâm điểm bảng",
                bench_pct=100.0,
                delta_str=f"{int(cat_df['Count'].iloc[0]):,} rows",
                delta_dir="up",
                status_text="🟢 TOP 1",
                status_level="good",
                fill_color="linear-gradient(90deg, #10B981, #34D399)"
            )
        else:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title="TABLE LAYER" if is_en else "TẦNG DỮ LIỆU",
                val_html=table_lbl,
                badge_text="Active",
                sub_text="Live SQL Inspection" if is_en else "Truy vấn trực tiếp",
                bench_label="Health",
                bench_pct=100.0,
                delta_str="Verified",
                delta_dir="up",
                status_text="🟢 ACTIVE",
                status_level="good",
                fill_color="linear-gradient(90deg, #10B981, #34D399)"
            )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    def _build_tbl_zoom_df(
        src_df: pd.DataFrame,
        dim_col_src: str,
        dim_label: str,
        use_metric_col: bool,
        metric_label: str,
        u_style: str,
        extra_qty_label: str = "",
    ) -> pd.DataFrame:
        if src_df is None or src_df.empty:
            return pd.DataFrame()
        out = pd.DataFrame()
        if dim_col_src in src_df.columns:
            out[dim_label] = src_df[dim_col_src]
        m_hdr = (
            f"{metric_label} (đ)" if (u_style == "vnd" and "đ" not in metric_label.lower())
            else (f"{metric_label} ($)" if (u_style == "usd" and "$" not in metric_label) else metric_label)
        )
        cnt_hdr = "Transactions" if is_en else "Số giao dịch"
        if use_metric_col and "MetricSum" in src_df.columns:
            out[m_hdr] = src_df["MetricSum"]
            if "QtySum" in src_df.columns and extra_qty_label and extra_qty_label != m_hdr:
                out[extra_qty_label] = src_df["QtySum"]
            if "Count" in src_df.columns and cnt_hdr not in out.columns:
                out[cnt_hdr] = src_df["Count"]
        else:
            if "Count" in src_df.columns:
                out[m_hdr if not use_metric_col and metric_label else cnt_hdr] = src_df["Count"]
            if "MetricSum" in src_df.columns and m_hdr not in out.columns:
                out[m_hdr] = src_df["MetricSum"]
        return out if not out.empty else src_df

    # Charts for Table Layer
    if not cat_df.empty and not status_df.empty:
        tc1, tc2 = st.columns([1.2, 1.0])
        with tc1:
            use_m = bool(num_col and "MetricSum" in cat_df.columns and cat_df["MetricSum"].abs().sum() > 0)
            metric_lbl_tbl = num_col_lbl if use_m else ("Count" if is_en else "Số lượng")
            fig_cat = build_horizontal_bar_chart(cat_df, y_col="Category", x_col=("MetricSum" if use_m else "Count"), name=metric_lbl_tbl, height=260)
            cat_tbl_zoom = _build_tbl_zoom_df(
                cat_df,
                dim_col_src="Category",
                dim_label=cat_col_lbl or table_lbl,
                use_metric_col=use_m,
                metric_label=metric_lbl_tbl,
                u_style=unit_style if use_m else "count",
            )
            render_zoomable_chart_card(
                title=f"Top {cat_col_lbl or table_lbl}" if is_en else f"Phân bổ theo {cat_col_lbl or table_lbl}",
                fig=fig_cat,
                df=cat_tbl_zoom,
                badge="Distribution",
                explanation="Value and record breakdown." if is_en else "Phân bổ giá trị và tần suất giao dịch.",
                key=f"gen_tbl_cat_{table_name}"
            )
        with tc2:
            use_ms = bool(num_col and "MetricSum" in status_df.columns and status_df["MetricSum"].abs().sum() > 0)
            st_metric_tbl = num_col_lbl if use_ms else ("Count" if is_en else "Số giao dịch")
            fig_st = build_tickets_by_type_donut(status_df, label_col="Category", val_col=("MetricSum" if use_ms else "Count"), height=260)
            st_tbl_zoom = _build_tbl_zoom_df(
                status_df,
                dim_col_src="Category",
                dim_label=st_col_lbl,
                use_metric_col=use_ms,
                metric_label=st_metric_tbl,
                u_style=unit_style if use_ms else "count",
            )
            render_zoomable_chart_card(
                title=f"{st_col_lbl} Share" if is_en else f"Tỷ trọng theo {st_col_lbl}",
                fig=fig_st,
                df=st_tbl_zoom,
                badge=st_col_lbl,
                explanation="Share breakdown." if is_en else "Tỷ trọng đóng góp theo phân nhóm.",
                key=f"gen_tbl_st_{table_name}"
            )
    elif not cat_df.empty:
        use_m = bool(num_col and "MetricSum" in cat_df.columns and cat_df["MetricSum"].abs().sum() > 0)
        metric_lbl_tbl = num_col_lbl if use_m else ("Count" if is_en else "Số lượng")
        fig_cat = build_horizontal_bar_chart(cat_df, y_col="Category", x_col=("MetricSum" if use_m else "Count"), name=metric_lbl_tbl, height=260)
        cat_tbl_zoom = _build_tbl_zoom_df(
            cat_df,
            dim_col_src="Category",
            dim_label=cat_col_lbl or table_lbl,
            use_metric_col=use_m,
            metric_label=metric_lbl_tbl,
            u_style=unit_style if use_m else "count",
        )
        render_zoomable_chart_card(
            title=f"Category Distribution: {table_lbl}" if is_en else f"Phân bổ theo {cat_col_lbl or 'danh mục'}: {table_lbl}",
            fig=fig_cat,
            df=cat_tbl_zoom,
            badge="Distribution",
            explanation="Distribution of records and metric value." if is_en else "Tần suất và giá trị phân bổ dữ liệu.",
            key=f"gen_tbl_cat_{table_name}"
        )

    if not trend_df.empty:
        gran = data.get("trend_granularity", "month")
        time_hdr_tbl = ("Date" if gran == "day" else "Month") if is_en else ("Ngày" if gran == "day" else "Tháng")
        if num_col and "MetricSum" in trend_df.columns:
            fig_tr = build_sales_dual_axis_chart(
                trend_df,
                x_col="TimePeriod",
                rev_col="MetricSum",
                box_col="QtySum" if (qty_col_raw and "QtySum" in trend_df.columns) else "Count",
                height=260,
                rev_name=num_col_lbl,
                box_name=qty_col_lbl or ("Records" if is_en else "Số dòng"),
                rev_prefix=("$" if unit_style == "usd" else ""),
                rev_suffix=(" đ" if unit_style == "vnd" else ""),
                box_unit="",
            )
            tr_tbl_zoom = _build_tbl_zoom_df(
                trend_df,
                dim_col_src="TimePeriod",
                dim_label=time_hdr_tbl,
                use_metric_col=True,
                metric_label=num_col_lbl,
                u_style=unit_style,
                extra_qty_label=qty_col_lbl or ("Records" if is_en else "Số dòng"),
            )
        else:
            fig_tr = build_weekday_bar_chart(pd.DataFrame({"WeekDay": trend_df["TimePeriod"], "Total": trend_df["Count"]}), height=260)
            tr_tbl_zoom = _build_tbl_zoom_df(
                trend_df,
                dim_col_src="TimePeriod",
                dim_label=time_hdr_tbl,
                use_metric_col=False,
                metric_label="Records" if is_en else "Số bản ghi",
                u_style="count",
            )
        render_zoomable_chart_card(
            title=f"Time Trend ({'Daily' if gran == 'day' else 'Monthly'})" if is_en else f"Xu hướng thời gian ({'theo ngày' if gran == 'day' else 'theo tháng'})",
            fig=fig_tr,
            df=tr_tbl_zoom,
            badge="Timeline",
            explanation="Chronological progression for this table." if is_en else "Diễn biến dữ liệu theo thời gian của bảng.",
            key=f"gen_tbl_tr_{table_name}"
        )

    rows_suf = "rows" if is_en else "dòng"
    cols_suf = "Columns" if is_en else "Cột Dữ Liệu"
    tbl_rec_hdr = f"Records: {table_lbl} ({len(df)} {rows_suf})" if is_en else f"Danh sách bản ghi: {table_lbl} ({len(df)} dòng)"
    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{tbl_rec_hdr}</span>
            <span class="crm-badge-neon">{len(df.columns)} {cols_suf}</span>
        </div>
    """, unsafe_allow_html=True)

    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info(f"Table '{table_lbl}' has no records." if is_en else f"Bảng '{table_lbl}' chưa có dữ liệu.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal(table_lbl, data["sql"], data["exec_time_ms"], f"gen_tbl_sql_{table_name}")

    render_smart_analyst_anomaly_panel(
        layer_id=f"table_{table_name}",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix=f"gen_{table_name}"
    )

