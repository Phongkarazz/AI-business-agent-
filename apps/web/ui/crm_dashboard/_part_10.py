from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_generic_layer_overview(engine, schema_meta: dict):
    """Trang chủ Tổng quan cho CSDL mới: 4 KPI nghiệp vụ thực tế, Sóng kép Thời gian, Phân bổ Danh mục/Trạng thái & Ma trận đa bảng."""
    is_en = (get_current_language() == "en")
    min_year = schema_meta.get("min_year", 2020)
    max_year = schema_meta.get("max_year", 2024)
    has_timeline = schema_meta.get("has_timeline", False)
    min_date = schema_meta.get("min_date")
    max_date = schema_meta.get("max_date")

    if has_timeline:
        start_year, end_year = _render_timeline_slider("generic_ov", min_year=min_year, max_year=max_year, domain_key="generic")
        if min_date and max_date and min_year == max_year:
            date_note = f"📅 Daily span detected: {min_date} → {max_date}" if is_en else f"📅 Khoảng dữ liệu thực tế: {min_date} → {max_date}"
            st.markdown(f"<div style='font-size:0.84rem; color:#38BDF8; margin:-8px 0 12px 4px; font-weight:600;'>{date_note}</div>", unsafe_allow_html=True)
    else:
        start_year, end_year = None, None

    data = fetch_generic_overview_data(engine, schema_meta, start_year=start_year, end_year=end_year)
    main_num_col = data.get("main_num_col")
    unit_style = data.get("unit_style", "number")
    sec_num_col = data.get("sec_num_col")
    sec_unit_style = data.get("sec_unit_style", "number")
    qty_col = data.get("qty_col")
    main_cat_col = data.get("main_cat_col")
    top_item_name = data.get("top_item_name")
    top_item_val = data.get("top_item_val", 0.0)
    outstanding_val = data.get("outstanding_val")
    filtered_recs = int(data.get("filtered_records") or 0)
    total_recs = max(1, int(data.get("total_records") or 0))
    main_tbl_disp = data.get("main_table") or "N/A"
    main_num_lbl = _humanize_dashboard_label(main_num_col, is_en=is_en) if main_num_col else ""
    sec_num_lbl = _humanize_dashboard_label(sec_num_col, is_en=is_en) if sec_num_col else ""
    qty_lbl = _humanize_dashboard_label(qty_col, is_en=is_en) if qty_col else ""
    main_cat_lbl = _humanize_dashboard_label(main_cat_col, is_en=is_en) if main_cat_col else ""
    main_tbl_lbl = _humanize_dashboard_label(main_tbl_disp, is_en=is_en) if main_tbl_disp != "N/A" else "N/A"

    excl_cnt = int(data.get("excluded_status_count") or 0)
    recs_delta_txt = (
        (f"{filtered_recs:,} valid (-{excl_cnt} excl.)" if is_en else f"{filtered_recs:,} hợp lệ (-{excl_cnt} hủy/trả)")
        if excl_cnt > 0 else
        (f"{filtered_recs:,} rows" if is_en else f"{filtered_recs:,} dòng")
    )

    # 4 Business KPI Cards
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        if main_num_col:
            avg_txt = _format_generic_metric_val(data.get("avg_val", 0.0), unit_style)
            _render_diagnostic_kpi_card(
                card_class="kpi-card-cyan",
                title=_format_total_kpi_title(main_num_lbl, is_en=is_en),
                val_html=_format_generic_metric_val(data.get("sum_val", 0.0), unit_style),
                badge_text=main_tbl_lbl,
                sub_text=f"Avg/row: {avg_txt}" if is_en else f"TB/dòng: {avg_txt}",
                bench_label="Data Coverage" if is_en else "Độ phủ bản ghi",
                bench_pct=100.0,
                delta_str=recs_delta_txt,
                delta_dir="up",
                status_text="🟢 LIVE SUM" if is_en else "🟢 TỔNG HỢP",
                status_level="good",
                fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
            )
        else:
            tbl_unit = "tables" if is_en else "bảng"
            _render_diagnostic_kpi_card(
                card_class="kpi-card-cyan",
                title="TOTAL TABLES" if is_en else "TỔNG SỐ BẢNG",
                val_html=f"{data['total_tables']} <span style='font-size:0.95rem;font-weight:700;opacity:0.85;'>{tbl_unit}</span>",
                badge_text="Structure" if is_en else "Cấu trúc",
                sub_text="Full Database" if is_en else "Toàn bộ CSDL",
                bench_label="Schema Integrity" if is_en else "Độ toàn vẹn Schema",
                bench_pct=100.0,
                delta_str="100% Indexed",
                delta_dir="up",
                status_text="🟢 HEALTHY" if is_en else "🟢 CHUẨN HÓA",
                status_level="good",
                fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
            )

    with col_k2:
        if outstanding_val is not None:
            billed = max(1.0, float(data.get("total_billed_val") or 0.0))
            paid_v = float(data.get("paid_val") or 0.0)
            coll_pct = round(paid_v / billed * 100.0, 1)
            out_style = "vnd" if unit_style == "vnd" else ("usd" if unit_style == "usd" else "number")
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title="OUTSTANDING RECEIVABLES" if is_en else "CÔNG NỢ CHƯA THU",
                val_html=_format_generic_metric_val(outstanding_val, out_style),
                badge_text="Receivables" if is_en else "Công nợ",
                sub_text=f"Collected: {_format_generic_metric_val(paid_v, out_style)}" if is_en else f"Đã thu: {_format_generic_metric_val(paid_v, out_style)}",
                bench_label="Collection Rate" if is_en else "Tỷ lệ đã thu hồi",
                bench_pct=coll_pct,
                delta_str=f"{coll_pct:.1f}% Paid",
                delta_dir="up" if coll_pct >= 70 else "flat",
                status_text=("🟢 HEALTHY" if is_en else "🟢 TỐT") if coll_pct >= 70 else ("🟡 TRACK" if is_en else "🟡 CẦN THEO DÕI"),
                status_level="good" if coll_pct >= 70 else "warn",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )
        elif qty_col and qty_col != main_num_col:
            avg_qty = data.get("total_qty", 0.0) / max(1, filtered_recs)
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title=_format_total_kpi_title(qty_lbl, is_en=is_en),
                val_html=_format_generic_metric_val(data.get("total_qty", 0.0), "count"),
                badge_text="Volume" if is_en else "Sản lượng",
                sub_text=f"Avg: {avg_qty:,.1f}/row" if is_en else f"TB: {avg_qty:,.1f}/giao dịch",
                bench_label="Active Records" if is_en else "Tỷ lệ dữ liệu chính",
                bench_pct=round(filtered_recs / total_recs * 100.0, 1),
                delta_str=f"{filtered_recs:,} items" if is_en else f"{filtered_recs:,} lượt",
                delta_dir="up",
                status_text="🟢 VERIFIED" if is_en else "🟢 XÁC THỰC",
                status_level="good",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )
        elif sec_num_col:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title=_format_total_kpi_title(sec_num_lbl, is_en=is_en),
                val_html=_format_generic_metric_val(data.get("sec_sum_val", 0.0), sec_unit_style),
                badge_text="Secondary KPI",
                sub_text=f"Table: {main_tbl_lbl}" if is_en else f"Bảng: {main_tbl_lbl}",
                bench_label="Coverage" if is_en else "Độ phủ dữ liệu",
                bench_pct=100.0,
                delta_str=f"{filtered_recs:,} rows",
                delta_dir="up",
                status_text="🟢 READY" if is_en else "🟢 SẴN SÀNG",
                status_level="good",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )
        else:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-purple",
                title="TOTAL RECORDS" if is_en else "TỔNG SỐ BẢN GHI",
                val_html=f"{data['total_records']:,}",
                badge_text="Capacity" if is_en else "Dung lượng",
                sub_text="Total Rows" if is_en else "Tổng số dòng dữ liệu",
                bench_label="Data Readiness" if is_en else "Độ sẵn sàng dữ liệu",
                bench_pct=100.0,
                delta_str="Live Sync",
                delta_dir="up",
                status_text="🟢 READY" if is_en else "🟢 SẴN SÀNG",
                status_level="good",
                fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
            )

    with col_k3:
        if top_item_name:
            import html as _html_ov
            full_top_name = _html_ov.escape(str(top_item_name))
            denom = data.get("sum_val", 0.0) if (main_num_col and data.get("sum_val", 0.0) > 0) else max(1, int(data["cat_dist_df"]["Count"].sum()) if not data["cat_dist_df"].empty else 1)
            share_pct = round(top_item_val / denom * 100.0, 1) if denom > 0 else 0.0
            val_fmt = _format_generic_metric_val(top_item_val, unit_style if main_num_col else "count")
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title=f"TOP {main_cat_lbl.upper()}" if (is_en and main_cat_lbl) else (f"DẪN ĐẦU ({main_cat_lbl.upper()})" if main_cat_lbl else "NHÓM DẪN ĐẦU"),
                val_html=full_top_name,
                badge_text="Top Driver" if is_en else "Đứng đầu",
                sub_text=f"{val_fmt} ({data.get('top_item_cnt', 0):,} dòng)",
                bench_label="Share of Total" if is_en else "Tỷ trọng đóng góp",
                bench_pct=share_pct,
                delta_str=f"{share_pct:.1f}% Share",
                delta_dir="up",
                status_text="🟢 LEADER" if is_en else "🟢 DẪN ĐẦU",
                status_level="good",
                fill_color="linear-gradient(90deg, #10B981, #34D399)"
            )
        else:
            _render_diagnostic_kpi_card(
                card_class="kpi-card-emerald",
                title="PRIMARY TABLE" if is_en else "BẢNG DỮ LIỆU CHÍNH",
                val_html=main_tbl_lbl,
                badge_text="Focus" if is_en else "Trọng tâm",
                sub_text="Largest dataset" if is_en else "Nhiều bản ghi nhất",
                bench_label="Core Coverage" if is_en else "Tỷ trọng dữ liệu lõi",
                bench_pct=round(filtered_recs / total_recs * 100.0, 1),
                delta_str="Primary Fact",
                delta_dir="up",
                status_text="🟢 CORE" if is_en else "🟢 TRỌNG TÂM",
                status_level="good",
                fill_color="linear-gradient(90deg, #10B981, #34D399)"
            )

    with col_k4:
        scope_val = f"{data['total_records']:,} <span style='font-size:0.95rem;font-weight:700;opacity:0.85;'>{'rows' if is_en else 'dòng'} • {data['total_tables']} {'tbls' if is_en else 'bảng'}</span>"
        period_sub = f"{min_date} → {max_date}" if (min_date and max_date) else (f"{start_year} — {end_year}" if has_timeline else ("Snapshot DB" if is_en else "Dữ liệu tĩnh"))
        _render_diagnostic_kpi_card(
            card_class="kpi-card-amber",
            title="DATABASE SCOPE" if is_en else "QUY MÔ & MỐC DỮ LIỆU",
            val_html=scope_val,
            badge_text=main_tbl_lbl,
            sub_text=period_sub,
            bench_label="Core Table Share" if is_en else "Tỷ trọng bảng chính",
            bench_pct=round(filtered_recs / total_recs * 100.0, 1),
            delta_str=f"{data['exec_time_ms']:.0f} ms",
            delta_dir="up",
            status_text="🟢 SYNCED" if is_en else "🟢 ĐỒNG BỘ",
            status_level="good",
            fill_color="linear-gradient(90deg, #F59E0B, #FBBF24)"
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    _render_sql_modal("Database Overview" if is_en else "Tổng Quan CSDL", data["sql"], data["exec_time_ms"], "generic_ov_sql")

    # Charts Row 1: Category Value Ranking + Adaptive Dual-Axis Time Trend
    cat_dist_df = data.get("cat_dist_df", pd.DataFrame())
    trend_df = data.get("trend_df", pd.DataFrame())
    status_df = data.get("status_df", pd.DataFrame())
    table_summary_df = data.get("table_summary_df", pd.DataFrame())

    has_cat = not cat_dist_df.empty
    has_trend = not trend_df.empty

    def _build_generic_zoom_df(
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

    def _render_cat_chart():
        use_metric = bool(main_num_col and "MetricSum" in cat_dist_df.columns and cat_dist_df["MetricSum"].abs().sum() > 0)
        x_field = "MetricSum" if use_metric else "Count"
        metric_lbl = main_num_lbl if use_metric else ("Count" if is_en else "Số lượng")
        fig_cat = build_horizontal_bar_chart(cat_dist_df, y_col="Category", x_col=x_field, name=metric_lbl, height=275)
        cat_col_lbl = main_cat_lbl or ("Category" if is_en else "Danh mục")
        title_txt = (
            f"Top {cat_col_lbl} by {metric_lbl}" if is_en
            else f"Xếp hạng {cat_col_lbl} theo {metric_lbl}"
        )
        expl_txt = (
            f"Aggregated {metric_lbl} across {cat_col_lbl}." if is_en
            else f"Tổng hợp {metric_lbl} và tần suất giao dịch theo {cat_col_lbl}."
        )
        cat_zoom_df = _build_generic_zoom_df(
            cat_dist_df,
            dim_col_src="Category",
            dim_label=cat_col_lbl,
            use_metric_col=use_metric,
            metric_label=metric_lbl,
            u_style=unit_style if use_metric else "count",
        )
        render_zoomable_chart_card(
            title=title_txt,
            fig=fig_cat,
            df=cat_zoom_df,
            badge="Top Ranking",
            explanation=expl_txt,
            key="gen_cat_chart"
        )

    def _render_trend_chart():
        gran = data.get("trend_granularity", "month")
        gran_lbl = ("Daily" if gran == "day" else "Monthly") if is_en else ("theo ngày" if gran == "day" else "theo tháng")
        time_hdr = ("Date" if gran == "day" else "Month") if is_en else ("Ngày" if gran == "day" else "Tháng")
        if main_num_col and "MetricSum" in trend_df.columns:
            box_col = "QtySum" if (qty_col and "QtySum" in trend_df.columns) else "Count"
            box_lbl = qty_lbl if qty_lbl else ("Records" if is_en else "Số giao dịch")
            rev_pref = "$" if unit_style == "usd" else ""
            rev_suf = " đ" if unit_style == "vnd" else ""
            fig_tr = build_sales_dual_axis_chart(
                trend_df,
                x_col="TimePeriod",
                rev_col="MetricSum",
                box_col=box_col,
                height=275,
                rev_name=main_num_lbl,
                box_name=box_lbl,
                rev_prefix=rev_pref,
                rev_suffix=rev_suf,
                box_unit="",
            )
            title_txt = f"{gran_lbl} {main_num_lbl} & {box_lbl}" if is_en else f"Xu hướng {main_num_lbl} & {box_lbl} {gran_lbl}"
            expl_txt = f"Chronological progression ({gran}) of {main_num_lbl} and volume." if is_en else f"Diễn biến {main_num_lbl} và {box_lbl.lower()} {gran_lbl}."
            tr_zoom_df = _build_generic_zoom_df(
                trend_df,
                dim_col_src="TimePeriod",
                dim_label=time_hdr,
                use_metric_col=True,
                metric_label=main_num_lbl,
                u_style=unit_style,
                extra_qty_label=box_lbl,
            )
        else:
            fig_tr = build_weekday_bar_chart(pd.DataFrame({"WeekDay": trend_df["TimePeriod"], "Total": trend_df["Count"]}), height=275)
            title_txt = f"{gran_lbl} Record Volume" if is_en else f"Xu hướng bản ghi {gran_lbl}"
            expl_txt = "Volume of data generated across chronological periods." if is_en else "Khối lượng dữ liệu phát sinh theo từng mốc thời gian."
            tr_zoom_df = _build_generic_zoom_df(
                trend_df,
                dim_col_src="TimePeriod",
                dim_label=time_hdr,
                use_metric_col=False,
                metric_label="Records" if is_en else "Số bản ghi",
                u_style="count",
            )
        render_zoomable_chart_card(
            title=title_txt,
            fig=fig_tr,
            df=tr_zoom_df,
            badge="Daily Series" if gran == "day" else "Monthly Series",
            explanation=expl_txt,
            key="gen_trend_chart"
        )

    if has_cat and has_trend:
        col_gc1, col_gc2 = st.columns([1.15, 1.2])
        with col_gc1:
            _render_trend_chart()
        with col_gc2:
            _render_cat_chart()
    elif has_trend:
        _render_trend_chart()
    elif has_cat:
        _render_cat_chart()

    # Charts Row 2: Status/Channel Donut + Multi-Table Comparison Matrix
    has_status = not status_df.empty
    has_multi_tbl = len(table_summary_df) > 1 or (not has_cat and not has_trend and not table_summary_df.empty)
    if has_status and has_multi_tbl:
        col_s1, col_s2 = st.columns([1.0, 1.35])
        with col_s1:
            st_col_raw = data.get("status_col")
            st_col_lbl = _humanize_dashboard_label(st_col_raw, is_en=is_en) if st_col_raw else ("Status" if is_en else "Phân nhóm")
            use_m = bool(main_num_col and "MetricSum" in status_df.columns and status_df["MetricSum"].abs().sum() > 0)
            st_metric_lbl = main_num_lbl if use_m else ("Count" if is_en else "Số giao dịch")
            fig_st = build_tickets_by_type_donut(status_df, label_col="Category", val_col=("MetricSum" if use_m else "Count"), height=260)
            st_zoom_df = _build_generic_zoom_df(
                status_df,
                dim_col_src="Category",
                dim_label=st_col_lbl,
                use_metric_col=use_m,
                metric_label=st_metric_lbl,
                u_style=unit_style if use_m else "count",
            )
            render_zoomable_chart_card(
                title=f"Breakdown by {st_col_lbl}" if is_en else f"Cơ cấu theo {st_col_lbl}",
                fig=fig_st,
                df=st_zoom_df,
                badge=st_col_lbl,
                explanation=f"Share split across {st_col_lbl}." if is_en else f"Tỷ trọng đóng góp theo {st_col_lbl}.",
                key="gen_status_donut"
            )
        with col_s2:
            st.markdown(f"""
            <div class="crm-card">
                <div class="crm-card-title">
                    <span>{"Database Tables Portfolio" if is_en else "Tổng hợp các bảng dữ liệu"}</span>
                    <span class="crm-badge-neon">{len(table_summary_df)} Tables</span>
                </div>
            """, unsafe_allow_html=True)
            st.dataframe(table_summary_df, hide_index=True, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
    elif has_status:
        st_col_raw = data.get("status_col")
        st_col_lbl = _humanize_dashboard_label(st_col_raw, is_en=is_en) if st_col_raw else ("Status" if is_en else "Phân nhóm")
        use_m = bool(main_num_col and "MetricSum" in status_df.columns and status_df["MetricSum"].abs().sum() > 0)
        st_metric_lbl = main_num_lbl if use_m else ("Count" if is_en else "Số giao dịch")
        fig_st = build_tickets_by_type_donut(status_df, label_col="Category", val_col=("MetricSum" if use_m else "Count"), height=260)
        st_zoom_df = _build_generic_zoom_df(
            status_df,
            dim_col_src="Category",
            dim_label=st_col_lbl,
            use_metric_col=use_m,
            metric_label=st_metric_lbl,
            u_style=unit_style if use_m else "count",
        )
        render_zoomable_chart_card(
            title=f"Breakdown by {st_col_lbl}" if is_en else f"Cơ cấu theo {st_col_lbl}",
            fig=fig_st,
            df=st_zoom_df,
            badge=st_col_lbl,
            explanation=f"Share split across {st_col_lbl}." if is_en else f"Tỷ trọng đóng góp theo {st_col_lbl}.",
            key="gen_status_donut"
        )
    elif has_multi_tbl:
        st.markdown(f"""
        <div class="crm-card">
            <div class="crm-card-title">
                <span>{"Database Tables Portfolio" if is_en else "Tổng hợp các bảng dữ liệu"}</span>
                <span class="crm-badge-neon">{len(table_summary_df)} Tables</span>
            </div>
        """, unsafe_allow_html=True)
        st.dataframe(table_summary_df, hide_index=True, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Hiển thị mẫu dữ liệu bảng chính trong expander đóng sẵn cho gọn Dashboard
    if not data["df"].empty:
        rows_suf = "rows" if is_en else "dòng"
        tbl_prev_hdr = (
            f"Sample Data: {main_tbl_lbl} ({len(data['df'])} {rows_suf})"
            if is_en else
            f"Xem dữ liệu mẫu: {main_tbl_lbl} ({len(data['df'])} dòng)"
        )
        with st.expander(tbl_prev_hdr, expanded=False):
            st.dataframe(data["df"], hide_index=True, use_container_width=True)

    render_smart_analyst_anomaly_panel(
        layer_id="generic_overview",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="generic_ov"
    )

