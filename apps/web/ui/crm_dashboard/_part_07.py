from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_sales_layer_people(engine, min_y: int = 2021, max_y: int = 2022):
    """Layer 2: Phân tích Đội ngũ Sales & Team kinh doanh (Bilingual)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>👥 {t('sales_layer_people')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_s_2", use_container_width=True):
            _set_layer("overview", domain_key="sales")

    start_year, end_year = _render_timeline_slider("sales_people", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_people_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    team_df = data["team_df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} — {end_year}"

    card_ppl_hdr = f"👥 Sales Representatives Roster & Performance ({period_str})" if is_en else f"👥 Danh Bạ & Hiệu Suất Đội Ngũ Nhân Viên Kinh Doanh ({period_str})"
    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{card_ppl_hdr}</span>
            <span class="crm-badge-neon">18 Sales Representatives</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    if not disp_df.empty:
        box_suf = "boxes" if is_en else "hộp"
        disp_df["Revenue ($)"] = disp_df["TotalRevenue"].apply(lambda x: f"${x:,.0f}")
        disp_df["Boxes"] = disp_df["TotalBoxes"].apply(lambda x: f"{x:,} {box_suf}")
        disp_df["Customers"] = disp_df["TotalCustomers"].apply(lambda x: f"{x:,}")
        disp_df["Avg Order ($)"] = disp_df["AvgOrderValue"].apply(lambda x: f"${x:,.0f}")

        show_cols = ["Salesperson", "Team", "Location", "Revenue ($)", "Boxes", "Customers", "Avg Order ($)"]
        st.dataframe(disp_df[show_cols], hide_index=True, use_container_width=True)
    else:
        st.info("No sales representative data available for the selected period." if is_en else "Không có dữ liệu đội ngũ kinh doanh trong khoảng thời gian đã chọn.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Sales Teams" if is_en else "Đội Ngũ & Team Sales", data["sql"], data["exec_time_ms"], "sales_ppl_sql")

    col_p1, col_p2 = st.columns(2)
    with col_p1:
        t_rev_df = pd.DataFrame({"WeekDay": team_df["Team"], "Total": team_df["TotalRevenue"]}) if not team_df.empty and "Team" in team_df.columns and "TotalRevenue" in team_df.columns else pd.DataFrame()
        fig_team_rev = build_weekday_bar_chart(t_rev_df, height=260)
        render_zoomable_chart_card(
            title="🏢 Team Revenue Comparison ($)" if is_en else "🏢 So Sánh Tổng Doanh Số Giữa Các Team ($)",
            fig=fig_team_rev,
            df=team_df,
            badge="Team Revenue",
            explanation="Revenue comparison among Yummies, Delish, Jucies, and independent groups." if is_en else "So sánh tổng doanh thu tạo ra giữa Team Yummies, Delish, Jucies và nhóm độc lập.",
            key="sales_team_rev"
        )

    with col_p2:
        t_avg_df = pd.DataFrame({"WeekDay": team_df["Team"], "Total": team_df["AvgRevenuePerRep"]}) if not team_df.empty and "Team" in team_df.columns and "AvgRevenuePerRep" in team_df.columns else pd.DataFrame()
        fig_team_avg = build_weekday_bar_chart(t_avg_df, height=260)
        render_zoomable_chart_card(
            title="⚡ Average Revenue Productivity per Rep ($/person)" if is_en else "⚡ Năng Suất Doanh Thu Bình Quân Mỗi Nhân Sự ($/người)",
            fig=fig_team_avg,
            df=team_df,
            badge="Productivity",
            explanation="Productivity metric per sales representative by team." if is_en else "Đo lường hiệu suất bình quân mỗi nhân viên trong từng Team.",
            key="sales_team_avg"
        )

    render_smart_analyst_anomaly_panel(
        layer_id="sales_people",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_ppl"
    )


def _render_sales_layer_products(engine, min_y: int = 2021, max_y: int = 2022):
    """Layer 3: Phân tích Danh mục Sản phẩm & Biên lợi nhuận (Bilingual)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🍫 {t('sales_layer_products')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_s_3", use_container_width=True):
            _set_layer("overview", domain_key="sales")

    start_year, end_year = _render_timeline_slider("sales_products", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_products_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]
    period_str = str(start_year) if start_year == end_year else f"{start_year} — {end_year}"

    card_prd_hdr = f"🍫 Product Revenue, Unit Cost & Gross Profit Matrix ({period_str})" if is_en else f"🍫 Ma Trận Doanh Số, Giá Vốn & Lợi Nhuận Gộp Theo Sản Phẩm ({period_str})"
    st.markdown(f"""
    <div class="crm-card">
        <div class="crm-card-title">
            <span>{card_prd_hdr}</span>
            <span class="crm-badge-neon">22 Chocolate SKUs</span>
        </div>
    """, unsafe_allow_html=True)

    disp_df = df.copy()
    box_suf = "boxes" if is_en else "hộp"
    if not disp_df.empty:
        if "CostPerBox" in disp_df.columns:
            disp_df["Cost/Box ($)"] = disp_df["CostPerBox"].apply(lambda x: f"${x:.2f}" if pd.notnull(x) else "$0.00")
        if "TotalRevenue" in disp_df.columns:
            disp_df["Revenue ($)"] = disp_df["TotalRevenue"].apply(lambda x: f"${x:,.0f}" if pd.notnull(x) else "$0")
        if "TotalBoxes" in disp_df.columns:
            disp_df["Boxes"] = disp_df["TotalBoxes"].apply(lambda x: f"{x:,} {box_suf}" if pd.notnull(x) else f"0 {box_suf}")
        if "EstGrossProfit" in disp_df.columns:
            disp_df["Gross Profit ($)"] = disp_df["EstGrossProfit"].apply(lambda x: f"${x:,.0f}" if pd.notnull(x) else "$0")
        if "ProfitMarginPct" in disp_df.columns:
            disp_df["Margin (%)"] = disp_df["ProfitMarginPct"].apply(lambda x: f"{x:.1f}%" if pd.notnull(x) else "0.0%")

        tbl_cols = [c for c in ["Product", "Category", "Size", "Cost/Box ($)", "Revenue ($)", "Boxes", "Gross Profit ($)", "Margin (%)"] if c in disp_df.columns]
        st.dataframe(disp_df[tbl_cols], hide_index=True, use_container_width=True)
    else:
        st.info("No product data available for the selected period." if is_en else "Không có dữ liệu sản phẩm trong khoảng thời gian đã chọn.")
    st.markdown("</div>", unsafe_allow_html=True)

    _render_sql_modal("Product Catalog" if is_en else "Danh Mục Sản Phẩm & Lợi Nhuận", data["sql"], data["exec_time_ms"], "sales_prd_sql")

    col_pr1, col_pr2 = st.columns(2)
    with col_pr1:
        top10_p = df.head(10)
        fig_p = build_horizontal_bar_chart(top10_p, y_col="Product", x_col="TotalRevenue", name="Revenue ($)" if is_en else "Doanh số ($)", height=280)
        render_zoomable_chart_card(
            title="🏆 Top 10 Revenue-Contributing Products ($)" if is_en else "🏆 Top 10 Sản Phẩm Đóng Góp Doanh Thu Cao Nhất ($)",
            fig=fig_p,
            df=top10_p,
            badge="Top Products",
            explanation="Top 10 best-selling chocolate SKUs in the period." if is_en else "Danh mục 10 dòng sản phẩm bán chạy nhất trong kỳ.",
            key="sales_top_prod"
        )

    with col_pr2:
        fig_size = build_donut_chart(data["size_df"], label_col="Size", val_col="TotalRevenue", height=280)
        render_zoomable_chart_card(
            title="📦 Revenue Share by Package Size" if is_en else "📦 Phân Bổ Doanh Số Theo Kích Thước (Size)",
            fig=fig_size,
            df=data["size_df"],
            badge="Package Size",
            explanation="Revenue split across packaging sizes: Large, Medium, Small." if is_en else "Tỷ trọng doanh số giữa các kích cỡ đóng gói: Large, Medium, Small.",
            key="sales_size_donut"
        )

    render_smart_analyst_anomaly_panel(
        layer_id="sales_products",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_prd"
    )


def _render_sales_layer_trends(engine, min_y: int = 2021, max_y: int = 2022):
    """Layer 4: Xu hướng Doanh thu & Mùa vụ (Bilingual)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>📈 {t('sales_layer_trends')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_s_4", use_container_width=True):
            _set_layer("overview", domain_key="sales")

    start_year, end_year = _render_timeline_slider("sales_trends", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_trends_data(engine, start_year=start_year, end_year=end_year)
    df = data["df"]

    # Full Width Dual Axis Wave Chart
    fig_tr = build_sales_dual_axis_chart(df, x_col="Month", rev_col="Revenue", box_col="Boxes", height=320)
    trend_full_title = f"📈 Time Series Revenue ($) & Box Volume ({start_year} — {end_year})" if is_en else f"📈 Chuỗi Thời Gian Doanh Số ($) & Sản Lượng Hộp Bán Ra ({start_year} — {end_year})"
    trend_full_expl = "Detects growth waves and abnormal sales peaks (June 2021 and November 2022)." if is_en else "Phát hiện các đợt sóng tăng trưởng và đỉnh doanh số bất thường (tháng 6/2021 và tháng 11/2022)."
    render_zoomable_chart_card(
        title=trend_full_title,
        fig=fig_tr,
        df=df,
        badge="Seasonality & Trend",
        explanation=trend_full_expl,
        key="sales_trends_full"
    )

    _render_sql_modal("Sales Trends" if is_en else "Xu Hướng & Mùa Vụ", data["sql"], data["exec_time_ms"], "sales_trd_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="sales_trends",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_trd"
    )


def _render_sales_layer_top_performers(engine, min_y: int = 2021, max_y: int = 2022):
    """Layer 5: Top Hiệu suất Bán hàng & Khách hàng (Bilingual)."""
    is_en = (get_current_language() == "en")
    c_bc1, c_bc2 = st.columns([6, 1])
    with c_bc1:
        bc_home = "Home" if is_en else "Trang Chủ"
        st.markdown(f"<div class='layer-breadcrumb'>🏠 <a href='#' style='color:#64748B;'>{bc_home}</a> ➔ <b>🏆 {t('sales_layer_top_performers')}</b></div>", unsafe_allow_html=True)
    with c_bc2:
        back_btn_lbl = "⬅️ Home" if is_en else "⬅️ Trang Chủ"
        if st.button(back_btn_lbl, key="btn_back_s_5", use_container_width=True):
            _set_layer("overview", domain_key="sales")

    start_year, end_year = _render_timeline_slider("sales_top", min_year=min_y, max_year=max_y, domain_key="sales")
    data = fetch_sales_top_performers_data(engine, start_year=start_year, end_year=end_year)
    reps_df = data["df"]
    skus_df = data["top_skus_df"]

    col_tp1, col_tp2 = st.columns(2)
    with col_tp1:
        reps_hdr = "🌟 Top 10 Leading Sales Representatives" if is_en else "🌟 Top 10 Sales Representatives Dẫn Đầu"
        badge_rep = "Personal Revenue" if is_en else "Doanh Số Cá Nhân"
        st.markdown(f"""
        <div class="crm-card">
            <div class="crm-card-title">
                <span>{reps_hdr}</span>
                <span class="crm-badge-neon">{badge_rep}</span>
            </div>
        """, unsafe_allow_html=True)
        disp_reps = reps_df.copy()
        if not disp_reps.empty:
            disp_reps["Revenue ($)"] = disp_reps["TotalRevenue"].apply(lambda x: f"${x:,.0f}")
            disp_reps["Boxes"] = disp_reps["TotalBoxes"].apply(lambda x: f"{x:,}")
            disp_reps["Customers"] = disp_reps["TotalCustomers"].apply(lambda x: f"{x:,}")
            st.dataframe(disp_reps[["Salesperson", "Team", "Location", "Revenue ($)", "Boxes", "Customers"]], hide_index=True, use_container_width=True)
        else:
            st.info("No top sales rep data available for the selected period." if is_en else "Không có dữ liệu Top Sales Reps trong khoảng thời gian đã chọn.")
        st.markdown("</div>", unsafe_allow_html=True)

        fig_reps = build_horizontal_bar_chart(reps_df, y_col="Salesperson", x_col="TotalRevenue", name="Revenue ($)" if is_en else "Doanh số ($)", height=260)
        render_zoomable_chart_card(
            title="🥇 Top 10 Sales Reps Leaderboard" if is_en else "🥇 Bảng Xếp Hạng Top 10 Sales Reps",
            fig=fig_reps,
            df=reps_df,
            badge="Leaderboard",
            explanation="Visual comparison of revenue generated by top 10 specialists." if is_en else "Biểu đồ trực quan doanh số 10 nhân sự xuất sắc nhất.",
            key="sales_top_reps_chart"
        )

    with col_tp2:
        skus_hdr = "🍫 Top 10 Best-Selling Chocolate SKUs" if is_en else "🍫 Top 10 Sản Phẩm Sô-cô-la Bán Chạy Nhất"
        st.markdown(f"""
        <div class="crm-card">
            <div class="crm-card-title">
                <span>{skus_hdr}</span>
                <span class="crm-badge-neon">Best-Selling SKUs</span>
            </div>
        """, unsafe_allow_html=True)
        disp_skus = skus_df.copy()
        if not disp_skus.empty:
            disp_skus["Revenue ($)"] = disp_skus["TotalRevenue"].apply(lambda x: f"${x:,.0f}")
            disp_skus["Boxes"] = disp_skus["TotalBoxes"].apply(lambda x: f"{x:,}")
            st.dataframe(disp_skus[["Product", "Category", "Revenue ($)", "Boxes"]], hide_index=True, use_container_width=True)
        else:
            st.info("No top product data available for the selected period." if is_en else "Không có dữ liệu Top sản phẩm trong khoảng thời gian đã chọn.")
        st.markdown("</div>", unsafe_allow_html=True)

        fig_skus = build_horizontal_bar_chart(skus_df, y_col="Product", x_col="TotalRevenue", name="Revenue ($)" if is_en else "Doanh số ($)", height=260)
        render_zoomable_chart_card(
            title="🥇 Top 10 Chocolate Products" if is_en else "🥇 Bảng Xếp Hạng Top 10 Sản Phẩm",
            fig=fig_skus,
            df=skus_df,
            badge="Top SKUs",
            explanation="Visual comparison of revenue generated by top 10 chocolate products." if is_en else "Biểu đồ trực quan doanh số 10 sản phẩm bán chạy nhất.",
            key="sales_top_skus_chart"
        )

    _render_sql_modal("Top Performers" if is_en else "Top Bán Hàng & Khách Hàng", data["sql"], data["exec_time_ms"], "sales_top_sql")

    render_smart_analyst_anomaly_panel(
        layer_id="sales_top_performers",
        data=data,
        start_year=start_year,
        end_year=end_year,
        key_prefix="sales_top"
    )


def _render_northwind_dashboard(engine):
    """Dashboard Đa Tầng Cấp Cao chuyên sâu cho CSDL Chuỗi Cung Ứng & Bán Hàng (Northwind Traders) - Bilingual."""
    is_en = (get_current_language() == "en")
    current_layer = st.session_state.get("northwind_dashboard_layer", "overview")
    min_year, max_year = _get_northwind_year_range(engine)

    # 1. Header điều hướng
    c_hdr1, c_hdr2, c_hdr3 = st.columns([4.6, 2.8, 1.8])
    with c_hdr1:
        st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 4px;">
            <div style="font-size: 1.45rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em;">{t('northwind_dash_title')}</div>
        </div>
        """, unsafe_allow_html=True)

    with c_hdr2:
        if is_en:
            layer_names = {
                "overview": "🏠 Executive Overview",
                "products": "📦 Products & Inventory",
                "orders": "🛒 Orders & Fulfillment",
                "employees": "👥 Sales Representatives",
                "customers": "🌍 Global Customers",
                "suppliers": "🏭 Suppliers & Purchasing",
            }
        else:
            layer_names = {
                "overview": "🏠 Trang chủ Tổng quan (Overview)",
                "products": "📦 Danh mục & Sản phẩm (Products)",
                "orders": "🛒 Đơn hàng & Vận chuyển (Orders)",
                "employees": "👥 Đại diện Bán hàng (Sales Reps)",
                "customers": "🌍 Khách hàng & Thị trường (Customers)",
                "suppliers": "🏭 Nhà Cung ứng & Nhập hàng (Suppliers)",
            }
        layer_keys = list(layer_names.keys())
        current_idx = layer_keys.index(current_layer) if current_layer in layer_keys else 0

        selected_l = st.selectbox(
            "Select Layer" if is_en else "Chọn tầng phân tích",
            layer_keys,
            format_func=lambda x: layer_names[x],
            index=current_idx,
            key="northwind_layer_selectbox",
            label_visibility="collapsed"
        )
        if selected_l != current_layer:
            st.session_state["northwind_dashboard_layer"] = selected_l
            st.rerun()
        current_layer = st.session_state.get("northwind_dashboard_layer", "overview")

    with c_hdr3:
        if st.button(t("hr_btn_main_chat"), type="secondary", use_container_width=True, key="btn_northwind_header_chat", help=t("hr_main_chat_help")):
            st.session_state["view_mode"] = "chat"
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 2. ROUTING
    if current_layer == "overview":
        _render_northwind_layer_overview(engine, min_year, max_year)
    elif current_layer == "products":
        _render_northwind_layer_products(engine, min_year, max_year)
    elif current_layer == "orders":
        _render_northwind_layer_orders(engine, min_year, max_year)
    elif current_layer == "employees":
        _render_northwind_layer_employees(engine, min_year, max_year)
    elif current_layer == "customers":
        _render_northwind_layer_customers(engine, min_year, max_year)
    elif current_layer == "suppliers":
        _render_northwind_layer_suppliers(engine)

