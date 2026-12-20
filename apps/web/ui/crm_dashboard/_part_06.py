from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_sales_dashboard(engine):
    """Dashboard Đa Tầng Cấp Cao chuyên sâu cho CSDL Bán hàng & Thương mại (Awesome Chocolates) - Bilingual."""
    is_en = (get_current_language() == "en")
    current_layer = st.session_state.get("sales_dashboard_layer", "overview")
    min_y, max_y = _get_sales_year_range(engine)

    # 1. Điều hướng Header
    c_hdr1, c_hdr2, c_hdr3 = st.columns([4.6, 2.8, 1.8])
    with c_hdr1:
        st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 4px;">
            <div style="font-size: 1.45rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">{t('sales_dash_title')}</div>
        </div>
        """, unsafe_allow_html=True)

    with c_hdr2:
        if is_en:
            layer_names = {
                "overview": "🏠 Sales Overview",
                "geo": "🌍 Geographic Revenue",
                "people": "👥 Sales Team & Reps",
                "products": "🍫 Product Portfolio",
                "trends": "📈 Revenue & Volume Trends",
                "top_performers": "🏆 Top Sales Performers",
            }
        else:
            layer_names = {
                "overview": "🏠 Trang chủ Doanh số (Overview)",
                "geo": "🌍 Thị trường & Địa lý (Geo & Markets)",
                "people": "👥 Đội ngũ & Team Sales (Sales Teams)",
                "products": "🍫 Danh mục Sản phẩm (Products & Margin)",
                "trends": "📈 Xu hướng & Mùa vụ (Revenue Trends)",
                "top_performers": "🏆 Top Bán hàng & Khách hàng (Top Performers)",
            }
        layer_keys = list(layer_names.keys())
        current_idx = layer_keys.index(current_layer) if current_layer in layer_keys else 0

        selected_l = st.selectbox(
            "Select Sales Layer" if is_en else "Chọn tầng phân tích",
            layer_keys,
            format_func=lambda x: layer_names[x],
            index=current_idx,
            key="sales_layer_selectbox",
            label_visibility="collapsed"
        )
        if selected_l != current_layer:
            st.session_state["sales_dashboard_layer"] = selected_l
            st.rerun()
        current_layer = st.session_state.get("sales_dashboard_layer", "overview")

    with c_hdr3:
        if st.button(t("hr_btn_main_chat"), type="secondary", use_container_width=True, key="btn_sales_header_chat", help=t("hr_main_chat_help")):
            st.session_state["view_mode"] = "chat"
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 2. ROUTING TỚI CÁC LAYER BÁN HÀNG CHUYÊN BIỆT
    if current_layer == "overview":
        _render_sales_layer_overview(engine, min_y, max_y)
    elif current_layer == "geo":
        _render_sales_layer_geo(engine, min_y, max_y)
    elif current_layer == "people":
        _render_sales_layer_people(engine, min_y, max_y)
    elif current_layer == "products":
        _render_sales_layer_products(engine, min_y, max_y)
    elif current_layer == "trends":
        _render_sales_layer_trends(engine, min_y, max_y)
    elif current_layer == "top_performers":
        _render_sales_layer_top_performers(engine, min_y, max_y)


def _render_sales_layer_overview(engine, min_y: int = 2021, max_y: int = 2022):
    """Trang chủ Doanh số & Thương mại: Timeline Slider, 4 KPI Neon, Sóng kép Doanh số & Số hộp, Donut Category, Bar Quốc gia (Bilingual)."""
    is_en = (get_current_language() == "en")

    # 1. THANH TRƯỢT THỜI GIAN
    start_year, end_year = _render_timeline_slider("sales_overview", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_overview_data(engine, start_year=start_year, end_year=end_year)

    # 3. 4 THẺ CHỈ SỐ CHẨN ĐOÁN HIỆU SUẤT ĐỘNG (ĐỒNG ĐỀU KÍCH THƯỚC 100%)
    col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
    with col_kpi1:
        rev_delta = float(data.get("rev_delta_pct", 8.9))
        rev_d_str = f"▲ +{rev_delta:.1f}%" if rev_delta >= 0 else f"▼ {rev_delta:.1f}%"
        rev_tgt_m = float(data.get("rev_target", 40000000.0)) / 1e6
        avg_m_rev_m = float(data.get("avg_monthly_rev", 1815000.0)) / 1e6
        _render_diagnostic_kpi_card(
            color_class="kpi-card-cyan",
            title=t("sales_kpi_revenue"),
            value_html=f"<span>${data['total_revenue']:,.0f}</span><span class='kpi-delta-tag'>{rev_d_str}</span>",
            status_pill="🟢 OPTIMAL" if is_en else "🟢 VƯỢT MỨC",
            bench_label=f"Target ${rev_tgt_m:.1f}M" if is_en else f"Mục tiêu ${rev_tgt_m:.1f}M",
            bench_pct=float(data.get("rev_bench_pct", 108.9)),
            badge_text="Net Sales" if is_en else "Doanh thu",
            sub_text=f"Avg ${avg_m_rev_m:.2f}M/mo" if is_en else f"TB ${avg_m_rev_m:.2f}M/tháng"
        )

    with col_kpi2:
        boxes_unit = "boxes" if is_en else "hộp"
        box_delta = float(data.get("box_delta_pct", 8.1))
        box_d_str = f"▲ +{box_delta:.1f}%" if box_delta >= 0 else f"▼ {box_delta:.1f}%"
        box_tgt_m = float(data.get("box_target", 2680000.0)) / 1e6
        avg_bx_ord = float(data.get("avg_boxes_per_order", 381.0))
        _render_diagnostic_kpi_card(
            color_class="kpi-card-purple",
            title=t("sales_kpi_boxes"),
            value_html=f"<span>{data['total_boxes']:,} <small style='font-size:0.88rem;font-weight:700;'>{boxes_unit}</small></span><span class='kpi-delta-tag'>{box_d_str}</span>",
            status_pill="🟢 HIGH VOL" if is_en else "🟢 TỐI ƯU",
            bench_label=f"Quota {box_tgt_m:.2f}M" if is_en else f"Định mức {box_tgt_m:.2f}M",
            bench_pct=float(data.get("box_bench_pct", 108.1)),
            badge_text="Volume" if is_en else "Sản lượng",
            sub_text=f"Avg {avg_bx_ord:,.0f} boxes/ord" if is_en else f"TB {avg_bx_ord:,.0f} hộp/đơn"
        )

    with col_kpi3:
        cust_delta = float(data.get("cust_delta_pct", 7.0))
        cust_d_str = f"▲ +{cust_delta:.1f}%" if cust_delta >= 0 else f"▼ {cust_delta:.1f}%"
        cust_tgt_m = float(data.get("cust_target", 1150000.0)) / 1e6
        avg_cu_ord = float(data.get("avg_cust_per_order", 162.0))
        _render_diagnostic_kpi_card(
            color_class="kpi-card-emerald",
            title=t("sales_kpi_customers"),
            value_html=f"<span>{data['total_customers']:,}</span><span class='kpi-delta-tag'>{cust_d_str}</span>",
            status_pill="🟢 ACTIVE" if is_en else "🟢 TĂNG TỐC",
            bench_label=f"KPI {cust_tgt_m:.2f}M visits" if is_en else f"Chuẩn {cust_tgt_m:.2f}M lượt",
            bench_pct=float(data.get("cust_bench_pct", 107.0)),
            badge_text="Traffic" if is_en else "Lưu lượng",
            sub_text=f"Avg {avg_cu_ord:,.0f} buyers/ord" if is_en else f"TB {avg_cu_ord:,.0f} khách/đơn"
        )

    with col_kpi4:
        aov_delta = float(data.get("aov_delta_pct", 8.9))
        aov_d_str = f"▲ +{aov_delta:.1f}%" if aov_delta >= 0 else f"▼ {aov_delta:.1f}%"
        aov_tgt = float(data.get("aov_target", 5250.0))
        tot_ords = int(data.get("total_orders", 7617))
        _render_diagnostic_kpi_card(
            color_class="kpi-card-amber",
            title="Avg Order Value (AOV)" if is_en else "GIÁ TRỊ ĐƠN (AOV)",
            value_html=f"<span>${data['avg_order_value']:,.0f}</span><span class='kpi-delta-tag'>{aov_d_str}</span>",
            status_pill="🟢 HIGH YIELD" if is_en else "🟢 VƯỢT MỨC",
            bench_label=f"Industry ${aov_tgt:,.0f}" if is_en else f"Chuẩn ${aov_tgt:,.0f}",
            bench_pct=float(data.get("aov_bench_pct", 108.9)),
            badge_text="AOV",
            sub_text=f"{tot_ords:,} orders" if is_en else f"{tot_ords:,} đơn hàng"
        )

    # Thanh Chẩn Đoán Tương Quan Nhanh (Dynamic Benchmark & Diagnostic Strip)
    top_geo_name, top_geo_vs_avg = ("New Zealand", "+13.7%")
    if not data["geo_df"].empty and "Revenue" in data["geo_df"].columns:
        top_g_row = data["geo_df"].iloc[0]
        mean_g_rev = max(1.0, float(data["geo_df"]["Revenue"].mean()))
        top_geo_name = str(top_g_row["Geo"])
        diff_g = ((float(top_g_row["Revenue"]) - mean_g_rev) / mean_g_rev) * 100.0
        top_geo_vs_avg = f"+{diff_g:.1f}%" if diff_g >= 0 else f"{diff_g:.1f}%"

    top_cat_name, top_cat_share = ("Bars", "49.9%")
    if not data["category_df"].empty and "Revenue" in data["category_df"].columns:
        top_c_row = data["category_df"].iloc[0]
        top_cat_name = str(top_c_row["Category"])
        c_sh = float(top_c_row.get("SharePct", round(float(top_c_row["Revenue"]) / max(1.0, data["total_revenue"]) * 100.0, 1)))
        top_cat_share = f"{c_sh:.1f}%"

    cv_month_pct = 18.4
    peak_m_label = "2022-01"
    if not data["trend_df"].empty and len(data["trend_df"]) >= 2 and "Revenue" in data["trend_df"].columns:
        m_mean = max(1.0, float(data["trend_df"]["Revenue"].mean()))
        m_std = float(data["trend_df"]["Revenue"].std())
        cv_month_pct = round((m_std / m_mean) * 100.0, 1)
        pk_idx = data["trend_df"]["Revenue"].idxmax()
        peak_m_label = str(data["trend_df"].loc[pk_idx, "Month"])

    diag_strip_title = "🩺 LIVE PERFORMANCE DIAGNOSTIC BENCHMARK:" if is_en else "🩺 CHẨN ĐOÁN HIỆU SUẤT TƯƠNG QUAN (LIVE BENCHMARK):"
    diag_p1 = f"🌍 <b>Top Market:</b> {top_geo_name} (<span style='color:#34D399;font-weight:700;'>{top_geo_vs_avg} vs Market Avg</span>)" if is_en else f"🌍 <b>Thị trường dẫn đầu:</b> {top_geo_name} (<span style='color:#34D399;font-weight:700;'>{top_geo_vs_avg} so với TB thị trường</span>)"
    diag_p2 = f"🍫 <b>Core Category:</b> {top_cat_name} accounts for <b style='color:#38BDF8;'>{top_cat_share}</b> of total revenue" if is_en else f"🍫 <b>Trụ cột ngành hàng:</b> Nhóm <b>{top_cat_name}</b> chiếm <b style='color:#38BDF8;'>{top_cat_share}</b> tổng doanh thu"
    diag_p3 = f"📊 <b>Monthly Volatility (CV):</b> <b style='color:#FBBF24;'>{cv_month_pct}%</b> • Peak in <b>{peak_m_label}</b>" if is_en else f"📊 <b>Độ biến thiên tháng (CV):</b> <b style='color:#FBBF24;'>{cv_month_pct}%</b> • Đỉnh điểm tại <b>{peak_m_label}</b>"

    st.markdown(f"""
    <div style="background: #11141C; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 10px 16px; margin-top: 12px; margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; font-size: 0.8rem; color: #E2E8F0;">
        <span style="color: #94A3B8; font-weight: 600; letter-spacing: 0.02em;">{diag_strip_title}</span>
        <span>{diag_p1}</span>
        <span style="color: rgba(255,255,255,0.16);">|</span>
        <span>{diag_p2}</span>
        <span style="color: rgba(255,255,255,0.16);">|</span>
        <span>{diag_p3}</span>
    </div>
    """, unsafe_allow_html=True)

    _render_sql_modal("Sales Overview KPIs" if is_en else "Chỉ Số Tổng Quan Doanh Số", data["sql"], data["exec_time_ms"], "sales_ov_sql")

    # 4. 2 BIỂU ĐỒ CHÍNH: SÓNG KÉP DOANH SỐ & DONUT CATEGORY
    col_c1, col_c2 = st.columns([1.6, 1.0])
    with col_c1:
        fig_dual = build_sales_dual_axis_chart(data["trend_df"], x_col="Month", rev_col="Revenue", box_col="Boxes", height=280)
        dual_title = f"📈 Revenue ($) & Box Volume Trajectory ({start_year} — {end_year})" if is_en else f"📈 Diễn Biến Doanh Số ($) & Sản Lượng Hộp Bán Ra ({start_year} — {end_year})"
        dual_expl = "Dual-axis wave chart showing correlation between revenue generated and physical boxes shipped." if is_en else "Biểu đồ sóng kép đối chiếu tương quan giữa doanh thu tạo ra và số lượng hộp sô-cô-la tiêu thụ theo từng tháng."
        render_zoomable_chart_card(
            title=dual_title,
            fig=fig_dual,
            df=data["trend_df"],
            badge="Revenue & Volume Wave",
            explanation=dual_expl,
            key="sales_dual_wave"
        )

    with col_c2:
        fig_donut = build_donut_chart(data["category_df"], label_col="Category", val_col="Revenue", height=280)
        cat_title = "🍫 Revenue Share by Product Category" if is_en else "🍫 Tỷ Trọng Doanh Số Theo Danh Mục"
        cat_expl = "Revenue contribution between Bars, Bites, and other categories." if is_en else "Cơ cấu đóng góp doanh thu giữa các dòng sản phẩm Bars, Bites và các biến thể khác."
        render_zoomable_chart_card(
            title=cat_title,
            fig=fig_donut,
            df=data["category_df"],
            badge="Category Share",
            explanation=cat_expl,
            key="sales_cat_donut"
        )

    # 5. BIỂU ĐỒ THỊ TRƯỜNG TOÀN CẦU
    if not data["geo_df"].empty:
        fig_geo = build_horizontal_bar_chart(data["geo_df"], y_col="Geo", x_col="Revenue", name="Revenue ($)" if is_en else "Doanh số ($)", height=240)
        geo_title = f"🌍 Revenue Distribution Across Global Markets ({start_year} — {end_year})" if is_en else f"🌍 Phân Bổ Doanh Số Theo Thị Trường Quốc Gia ({start_year} — {end_year})"
        geo_expl = "Revenue rank across 6 key countries: India, USA, UK, Canada, Australia, and New Zealand." if is_en else "Xếp hạng quy mô doanh số chi trả từ 6 quốc gia trọng điểm: Ấn Độ, Mỹ, Anh, Canada, Úc và New Zealand."
        render_zoomable_chart_card(
            title=geo_title,
            fig=fig_geo,
            df=data["geo_df"],
            badge="Geographic Distribution",
            explanation=geo_expl,
            key="sales_geo_bar"
        )

    # 6. LEAD ANALYST ANOMALY & STRATEGIC INTELLIGENCE PANEL
    render_smart_analyst_anomaly_panel(
        layer_id="sales_overview",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_ov"
    )


def _render_sales_layer_geo(engine, min_y: int = 2021, max_y: int = 2022):
    """Layer 1: Phân tích Thị trường & Địa lý (Bilingual)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🌍 {t('sales_layer_geo')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_s_1", use_container_width=True):
            _set_layer("overview", domain_key="sales")

    start_year, end_year = _render_timeline_slider("sales_geo", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_geo_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} — {end_year}"

    card_geo_hdr = f"🌍 Commercial KPI Matrix by Country & Region ({period_str})" if is_en else f"🌍 Bảng Chỉ Tiêu Kinh Doanh Theo Quốc Gia & Khu Vực ({period_str})"
    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{card_geo_hdr}</span>
            <span class="crm-badge-neon">Market Share Matrix</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    if not disp_df.empty:
        box_suf = "boxes" if is_en else "hộp"
        disp_df["Revenue ($)"] = disp_df["TotalRevenue"].apply(lambda x: f"${x:,.0f}")
        disp_df["Boxes"] = disp_df["TotalBoxes"].apply(lambda x: f"{x:,} {box_suf}")
        disp_df["Customers"] = disp_df["TotalCustomers"].apply(lambda x: f"{x:,}")
        disp_df["Market Share (%)"] = disp_df["MarketSharePct"].apply(lambda x: f"{x:.1f}%")
        disp_df["Avg Order ($)"] = disp_df["AvgAmountPerOrder"].apply(lambda x: f"${x:,.0f}")

        show_cols = ["Geo", "Region", "Revenue ($)", "Boxes", "Customers", "Market Share (%)", "Avg Order ($)"]
        st.dataframe(disp_df[show_cols], hide_index=True, use_container_width=True)
    else:
        st.info("No geographic data available for the selected period." if is_en else "Không có dữ liệu thị trường trong khoảng thời gian đã chọn.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Geographic Markets" if is_en else "Thị Trường & Địa Lý", data["sql"], data["exec_time_ms"], "sales_geo_sql")

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        g_bar_df = pd.DataFrame({"WeekDay": df["Geo"], "Total": df["TotalRevenue"]}) if not df.empty and "Geo" in df.columns and "TotalRevenue" in df.columns else pd.DataFrame()
        fig_g = build_weekday_bar_chart(g_bar_df, height=260)
        render_zoomable_chart_card(
            title="💰 Country Revenue Breakdown ($)" if is_en else "💰 Doanh Số Theo Từng Quốc Gia ($)",
            fig=fig_g,
            df=df,
            badge="Country Revenue",
            explanation="Sales comparison among international markets." if is_en else "So sánh doanh thu bán hàng giữa các thị trường quốc tế.",
            key="sales_geo_col1"
        )

    with col_g2:
        fig_reg = build_donut_chart(data["region_df"], label_col="Region", val_col="TotalRevenue", height=260)
        render_zoomable_chart_card(
            title="🌐 Regional Revenue Share (Region)" if is_en else "🌐 Thị Phần Doanh Thu Theo Khu Vực (Region)",
            fig=fig_reg,
            df=data["region_df"],
            badge="Regional Breakdown",
            explanation="Revenue proportion across APAC, Americas, and Europe." if is_en else "Tỷ trọng doanh số giữa 3 vùng chiến lược: APAC, Americas và Europe.",
            key="sales_geo_col2"
        )

    render_smart_analyst_anomaly_panel(
        layer_id="sales_geo",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_geo"
    )

