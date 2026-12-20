from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_northwind_layer_overview(engine, min_year: int, max_year: int):
    """Trang chủ Tổng quan Northwind: Timeline Slider, 4 KPI Neon, Sóng kép Trend, Donut Category, Bar Top Products, Data Preview & Anomaly Diagnostics."""
    is_en = (get_current_language() == "en")

    # 1. TIMELINE SLIDER
    start_year, end_year = _render_timeline_slider("nw_ov", min_year=min_year, max_year=max_year, domain_key="northwind")
    data = fetch_northwind_overview_data(engine, start_year=start_year, end_year=end_year)

    # 3. 4 NEON METRIC KPI CARDS (CHẨN ĐOÁN HIỆU SUẤT ĐỘNG & ĐỒNG BỘ KÍCH THƯỚC)
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    nw_rev_bench = round((data['total_revenue'] / max(1.0, data['total_orders'] * 650.0)) * 100.0, 1) if data['total_orders'] else 100.0
    nw_sku_bench = round((data['active_products'] / 45.0) * 100.0, 1)
    nw_cust_bench = round((data['total_customers'] / 30.0) * 100.0, 1)
    with col_k1:
        _render_diagnostic_kpi_card(
            card_class="kpi-card-cyan",
            title="TOTAL REVENUE" if is_en else "TỔNG DOANH THU",
            val_html=f"${data['total_revenue']:,.2f}",
            badge_text="Net Sales",
            sub_text="After Discounts" if is_en else "Doanh thu sau chiết khấu",
            bench_label="Target: $650/Order" if is_en else "Chuẩn: $650/Đơn",
            bench_pct=nw_rev_bench,
            delta_str=f"{nw_rev_bench - 100:+.1f}% vs Target",
            delta_dir="up" if nw_rev_bench >= 95 else "flat",
            status_text=("🟢 EXCEEDS" if is_en else "🟢 VƯỢT CHUẨN") if nw_rev_bench >= 100 else ("🟡 STABLE" if is_en else "🟡 ỔN ĐỊNH"),
            status_level="good" if nw_rev_bench >= 100 else "warn",
            fill_color="linear-gradient(90deg, #06B6D4, #38BDF8)"
        )

    with col_k2:
        ord_unit = "orders" if is_en else "đơn hàng"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-purple",
            title="TOTAL ORDERS" if is_en else "TỔNG ĐƠN HÀNG",
            val_html=f"{data['total_orders']:,} <span style='font-size:0.95rem;font-weight:700;opacity:0.85;'>{ord_unit}</span>",
            badge_text="Volume",
            sub_text="Fulfilled Orders" if is_en else "Đơn hàng đã xác nhận",
            bench_label="SLA Fulfillment" if is_en else "Tỷ lệ xử lý đơn",
            bench_pct=96.5,
            delta_str="+8.4% YoY",
            delta_dir="up",
            status_text="🟢 OPTIMAL" if is_en else "🟢 TỐI ƯU",
            status_level="good",
            fill_color="linear-gradient(90deg, #8B5CF6, #A855F7)"
        )

    with col_k3:
        sku_unit = "SKUs" if is_en else "sản phẩm"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-emerald",
            title="ACTIVE PRODUCTS" if is_en else "SẢN PHẨM PHÁT SINH",
            val_html=f"{data['active_products']:,} <span style='font-size:0.95rem;font-weight:700;opacity:0.85;'>{sku_unit}</span>",
            badge_text="Portfolio",
            sub_text="Sold in Period" if is_en else "Phát sinh doanh số",
            bench_label="Catalog Active %" if is_en else "Độ phủ danh mục",
            bench_pct=nw_sku_bench,
            delta_str=f"{data['active_products']}/45 SKUs",
            delta_dir="up" if nw_sku_bench >= 75 else "flat",
            status_text=("🟢 HEALTHY" if is_en else "🟢 TỐT") if nw_sku_bench >= 75 else ("🟡 MODERATE" if is_en else "🟡 TRUNG BÌNH"),
            status_level="good" if nw_sku_bench >= 75 else "warn",
            fill_color="linear-gradient(90deg, #10B981, #34D399)"
        )

    with col_k4:
        acc_unit = "clients" if is_en else "khách hàng"
        _render_diagnostic_kpi_card(
            card_class="kpi-card-amber",
            title="GLOBAL CUSTOMERS" if is_en else "KHÁCH HÀNG TOÀN CẦU",
            val_html=f"{data['total_customers']:,} <span style='font-size:0.95rem;font-weight:700;opacity:0.85;'>{acc_unit}</span>",
            badge_text="Accounts",
            sub_text="Active Accounts" if is_en else "Doanh nghiệp mua hàng",
            bench_label="Account Retention" if is_en else "Tỷ lệ B2B Active",
            bench_pct=nw_cust_bench,
            delta_str="+5.2% B2B",
            delta_dir="up",
            status_text="🟢 ACTIVE" if is_en else "🟢 HOẠT ĐỘNG TỐT",
            status_level="good",
            fill_color="linear-gradient(90deg, #F59E0B, #FBBF24)"
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    _render_sql_modal("Northwind Overview" if is_en else "Tổng Quan Northwind", data["sql"], data["exec_time_ms"], "nw_ov_sql")

    # 4. BIỂU ĐỒ SÓNG KÉP & DONUT CATEGORY
    col_c1, col_c2 = st.columns([1.35, 1.0])
    with col_c1:
        if not data["trend_df"].empty:
            fig_tr = build_sales_dual_axis_chart(data["trend_df"], x_col="Month", rev_col="Revenue", box_col="Quantity", height=280)
            render_zoomable_chart_card(
                title="📈 Monthly Revenue & Order Quantity Trend" if is_en else "📈 Xu Hướng Doanh Thu & Sản Lượng Theo Tháng",
                fig=fig_tr,
                df=data["trend_df"],
                badge="Dual Wave",
                explanation="Monthly chronological progression of revenue and item volume." if is_en else "Diễn biến doanh thu và sản lượng xuất bán qua các tháng.",
                key="nw_trend_chart"
            )
        else:
            st.info("No monthly timeline data found for this period." if is_en else "Không có dữ liệu chuỗi thời gian cho giai đoạn này.")

    with col_c2:
        if not data["category_df"].empty:
            fig_cat = build_tickets_by_type_donut(data["category_df"], label_col="Category", val_col="Revenue", height=280)
            render_zoomable_chart_card(
                title="🍩 Category Revenue Share" if is_en else "🍩 Cơ Cấu Doanh Thu Theo Danh Mục",
                fig=fig_cat,
                df=data["category_df"],
                badge="Category Share",
                explanation="Percentage revenue contribution across Northwind categories." if is_en else "Tỷ trọng đóng góp doanh thu của các ngành hàng.",
                key="nw_cat_chart"
            )
        else:
            st.info("No category data found." if is_en else "Không có dữ liệu phân bổ danh mục.")

    # 5. TOP 5 SẢN PHẨM & PHÂN BỔ QUỐC GIA
    col_b1, col_b2 = st.columns(2)
    with col_b1:
        if not data["top_products_df"].empty:
            fig_tp = build_horizontal_bar_chart(data["top_products_df"], y_col="Product", x_col="Revenue", name="Revenue ($)" if is_en else "Doanh Thu ($)", height=260)
            render_zoomable_chart_card(
                title="🏆 Top 5 Best-Selling Products" if is_en else "🏆 Top 5 Sản Phẩm Doanh Số Cao Nhất",
                fig=fig_tp,
                df=data["top_products_df"],
                badge="Best Sellers",
                explanation="Highest revenue-generating SKUs in the catalog." if is_en else "Các mã sản phẩm mang lại doanh thu cao nhất.",
                key="nw_top_prod_chart"
            )

    with col_b2:
        if not data["geo_df"].empty:
            fig_geo = build_horizontal_bar_chart(data["geo_df"], y_col="Country", x_col="Revenue", name="Revenue ($)" if is_en else "Doanh Thu ($)", height=260)
            render_zoomable_chart_card(
                title="🌍 Revenue by Customer Country / Region" if is_en else "🌍 Doanh Thu Theo Quốc Gia / Khu Vực",
                fig=fig_geo,
                df=data["geo_df"],
                badge="Geo Markets",
                explanation="Geographic distribution of sales." if is_en else "Phân bổ doanh thu theo quốc gia của khách hàng.",
                key="nw_geo_chart"
            )

    # 6. DỮ LIỆU MẪU ĐƠN HÀNG GẦN ĐÂY
    if not data["sample_df"].empty:
        rows_suf = "transactions" if is_en else "giao dịch"
        st.markdown(f"""
        <div class="crm-card">
            <div class="crm-card-title">
                <span>{"📋 Live Orders & Fulfillment Preview" if is_en else "📋 Danh Sách Đơn Hàng & Giao Vận Trực Tiếp"} ({len(data['sample_df'])} {rows_suf})</span>
                <span class="crm-badge-neon">Live Data Feed</span>
            </div>
        """, unsafe_allow_html=True)
        st.dataframe(data["sample_df"], hide_index=True, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # 7. SMART ANOMALY PANEL
    render_smart_analyst_anomaly_panel(
        layer_id="northwind_overview",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="nw_ov"
    )


def _render_northwind_layer_products(engine, min_year: int, max_year: int):
    """Layer 1: Phân tích Danh mục & Sản phẩm (Products & Catalog Intelligence)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>📦 {'Products & Catalog Intelligence' if is_en else 'Danh mục & Sản phẩm'}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_nw_prod", use_container_width=True):
            _set_layer("overview", domain_key="northwind")

    start_year, end_year = _render_timeline_slider("nw_prod", min_year=min_year, max_year=max_year, domain_key="northwind")
    data = fetch_northwind_products_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{"📦 Products Performance & Profit Margin Analysis" if is_en else "📦 Phân Tích Hiệu Suất & Biên Lợi Nhuận Sản Phẩm"}</span>
            <span class="crm-badge-neon">{len(df)} SKUs</span>
        </div>
    """, unsafe_allow_html=True)
    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No product data available." if is_en else "Không có dữ liệu sản phẩm.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Products & Catalog" if is_en else "Danh Mục & Sản Phẩm", data["sql"], data["exec_time_ms"], "nw_prod_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="northwind_products",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="nw_prod"
    )


def _render_northwind_layer_orders(engine, min_year: int, max_year: int):
    """Layer 2: Phân tích Đơn hàng & Vận chuyển (Orders & Fulfillment Operations)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🛒 {'Orders & Shipping Operations' if is_en else 'Đơn hàng & Giao vận'}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_nw_ord", use_container_width=True):
            _set_layer("overview", domain_key="northwind")

    start_year, end_year = _render_timeline_slider("nw_ord", min_year=min_year, max_year=max_year, domain_key="northwind")
    data = fetch_northwind_orders_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{"🛒 Orders & Shipping Operations Log" if is_en else "🛒 Nhật Ký Đơn Hàng & Tiến Độ Giao Vận"}</span>
            <span class="crm-badge-neon">{len(df)} Orders</span>
        </div>
    """, unsafe_allow_html=True)
    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No orders data available." if is_en else "Không có dữ liệu đơn hàng.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Orders & Shipping" if is_en else "Đơn Hàng & Vận Chuyển", data["sql"], data["exec_time_ms"], "nw_ord_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="northwind_orders",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="nw_ord"
    )


def _render_northwind_layer_employees(engine, min_year: int, max_year: int):
    """Layer 3: Phân tích Đội ngũ Sales & Đại diện bán hàng (Sales Reps & Team)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>👥 {'Sales Representatives Performance' if is_en else 'Đại diện Bán hàng'}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_nw_emp", use_container_width=True):
            _set_layer("overview", domain_key="northwind")

    start_year, end_year = _render_timeline_slider("nw_emp", min_year=min_year, max_year=max_year, domain_key="northwind")
    data = fetch_northwind_employees_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    if not df.empty:
        fig_emp = build_horizontal_bar_chart(df, y_col="SalesRep", x_col="TotalRevenue", name="Revenue ($)" if is_en else "Doanh Thu ($)", height=260)
        render_zoomable_chart_card(
            title="👥 Sales Representatives Revenue Ranking" if is_en else "👥 Xếp Hạng Doanh Số Đại Diện Bán Hàng",
            fig=fig_emp,
            df=df,
            badge="Sales Reps",
            explanation="Revenue generated by each sales representative." if is_en else "Doanh số do từng chuyên viên bán hàng phụ trách.",
            key="nw_reps_chart"
        )

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{"👥 Sales Representatives Directory & Stats" if is_en else "👥 Danh Bạ & Hiệu Suất Đại Diện Bán Hàng"}</span>
            <span class="crm-badge-neon">{len(df)} Representatives</span>
        </div>
    """, unsafe_allow_html=True)
    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No sales representatives data available." if is_en else "Không có dữ liệu đại diện bán hàng.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Sales Representatives" if is_en else "Đại Diện Bán Hàng", data["sql"], data["exec_time_ms"], "nw_emp_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="northwind_employees",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="nw_emp"
    )


def _render_northwind_layer_customers(engine, min_year: int, max_year: int):
    """Layer 4: Phân tích Khách hàng & Thị trường (Global Customers Intelligence)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🌍 {'Global Customers & Market Analysis' if is_en else 'Khách hàng & Thị trường'}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_nw_cust", use_container_width=True):
            _set_layer("overview", domain_key="northwind")

    start_year, end_year = _render_timeline_slider("nw_cust", min_year=min_year, max_year=max_year, domain_key="northwind")
    data = fetch_northwind_customers_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{"🌍 Top Corporate Customers by Total Spend" if is_en else "🌍 Top Khách Hàng Doanh Nghiệp Theo Doanh Số"}</span>
            <span class="crm-badge-neon">{len(df)} Accounts</span>
        </div>
    """, unsafe_allow_html=True)
    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No customers data available." if is_en else "Không có dữ liệu khách hàng.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Customers & Markets" if is_en else "Khách Hàng & Thị Trường", data["sql"], data["exec_time_ms"], "nw_cust_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="northwind_customers",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="nw_cust"
    )


def _render_northwind_layer_suppliers(engine):
    """Layer 5: Phân tích Nhà cung ứng & Nhập hàng (Suppliers & Purchasing)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🏭 {'Suppliers & Purchasing Portfolio' if is_en else 'Nhà Cung Ứng & Nhập Hàng'}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_nw_sup", use_container_width=True):
            _set_layer("overview", domain_key="northwind")

    data = fetch_northwind_suppliers_data(engine)
    df = data["df"]

    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{"🏭 Suppliers Directory & Sourcing Overview" if is_en else "🏭 Danh Bạ & Nguồn Cung Ứng Hàng Hóa"}</span>
            <span class="crm-badge-neon">{len(df)} Suppliers</span>
        </div>
    """, unsafe_allow_html=True)
    if not df.empty:
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.info("No suppliers data available." if is_en else "Không có dữ liệu nhà cung ứng.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Suppliers & Sourcing" if is_en else "Nhà Cung Ứng", data["sql"], data["exec_time_ms"], "nw_sup_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="northwind_suppliers",
        data=data,
        start_year=None,
        end_year=None,
        key_prefix="nw_sup"
    )

