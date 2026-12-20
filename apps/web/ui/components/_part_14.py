from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s13(*, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_col=None, dim_unit=None, entity_name=None, f_val=None, gap_ext=None, grp_col=None, is_en=None, is_multi_dim_segment_analysis=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, max_p=None, max_v=None, max_val=None, measure_cols=None, min_idx=None, min_v=None, min_val=None, p_col=None, re=None, row0=None, s_series=None, s_val=None, sales_col=None, sign=None, sorted_df=None, spread_col=None, sql_query=None, team_col=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    if is_multi_dim_segment_analysis and total_rows >= 1:
        prod_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["product", "sản phẩm"])), None)
        sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalsales", "sales", "amount", "doanh số", "doanh thu"])), None)
        boxes_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalboxessold", "totalboxes", "boxes", "hộp", "thùng"])), None)
        price_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["avgpriceperbox", "avgprice", "price", "giá"])), None)

        tot_sales = float(pd.to_numeric(df[sales_col], errors="coerce").sum()) if sales_col else 0.0
        tot_boxes = float(pd.to_numeric(df[boxes_col], errors="coerce").sum()) if boxes_col else 0.0
        avg_price = (tot_sales / tot_boxes) if tot_boxes > 0 else (float(pd.to_numeric(df[price_col], errors="coerce").mean()) if price_col else 0.0)

        # Tìm sản phẩm dẫn đầu
        sorted_df = df.sort_values(sales_col, ascending=False) if sales_col else df
        top_row = sorted_df.iloc[0]
        top_prod_name = str(top_row[prod_col]) if prod_col else "N/A"
        top_prod_sales = float(top_row[sales_col]) if sales_col else 0.0
        top_prod_boxes = float(top_row[boxes_col]) if boxes_col else 0.0

        # Xác định ngữ cảnh phân khúc
        t_name = "Delish" if "delish" in (user_query or "").lower() or (sql_query and "delish" in sql_query.lower()) else (
            "Yummies" if "yummies" in (user_query or "").lower() or (sql_query and "yummies" in sql_query.lower()) else (
                "Jucies" if "jucies" in (user_query or "").lower() or (sql_query and "jucies" in sql_query.lower()) else "Team Mục Tiêu"
            )
        )
        g_name = "Canada" if "canada" in (user_query or "").lower() or (sql_query and "canada" in sql_query.lower()) else (
            "India" if "india" in (user_query or "").lower() or (sql_query and "india" in sql_query.lower()) else (
                "USA" if "usa" in (user_query or "").lower() or "mỹ" in (user_query or "").lower() or (sql_query and "usa" in sql_query.lower()) else "Thị Trường"
            )
        )
        cat_name = "Bars" if "bars" in (user_query or "").lower() or (sql_query and "bars" in sql_query.lower()) else (
            "Bites" if "bites" in (user_query or "").lower() or (sql_query and "bites" in sql_query.lower()) else "Category"
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "💰 " + ("Tổng Doanh Thu Phân Khúc" if not is_en else "Total Segment Revenue"),
                f"${tot_sales:,.0f}",
                delta=f"Team {t_name} tại {g_name}" if not is_en else f"Team {t_name} in {g_name}"
            )
        with c2:
            st.metric(
                "📦 " + ("Tổng Sản Lượng Hộp" if not is_en else "Total Boxes Sold"),
                f"{tot_boxes:,.0f} hộp" if not is_en else f"{tot_boxes:,.0f} boxes",
                delta=f"{total_rows} sản phẩm nhóm {cat_name}" if not is_en else f"{total_rows} {cat_name} items"
            )
        with c3:
            st.metric(
                "🏷️ " + ("Đơn Giá Bình Quân" if not is_en else "Avg Price per Box"),
                f"${avg_price:,.2f} / hộp" if not is_en else f"${avg_price:,.2f} / box",
                delta="Giá bán thực tế phân khúc" if not is_en else "Segment effective price"
            )
        with c4:
            st.metric(
                "🏆 " + ("Sản Phẩm Dẫn Đầu" if not is_en else "Top Contributor"),
                top_prod_name,
                delta=f"${top_prod_sales:,.0f} ({top_prod_boxes:,.0f} hộp)" if not is_en else f"${top_prod_sales:,.0f} ({top_prod_boxes:,.0f} boxes)"
            )

        st.caption(
            f"ℹ️ **Phân tích Phân khúc Đa chiều (Multi-Dimensional Segment Analysis)**: Đội ngũ **Team {t_name}** tại thị trường **{g_name}** "
            f"đối với nhóm sản phẩm **{cat_name}** ghi nhận tổng doanh thu **${tot_sales:,.0f}** và sản lượng **{tot_boxes:,.0f} hộp** trên toàn bộ {total_rows} mặt hàng. "
            f"Đơn giá bán trung bình phân khúc đạt **${avg_price:,.2f}/hộp**, với **{top_prod_name}** là sản phẩm chủ lực dẫn đầu doanh số."
            if not is_en else
            f"ℹ️ **Multi-Dimensional Segment Analysis**: Team {t_name} in {g_name} for {cat_name} generated ${tot_sales:,.0f} across {tot_boxes:,.0f} boxes "
            f"({total_rows} products) at an average of ${avg_price:,.2f}/box, led by {top_prod_name}."
        )
        st.write("")
    # KIỂM TRA BÀI TOÁN PHÂN TÍCH TỶ TRỌNG ĐƠN HÀNG SO VỚI MỨC TRUNG BÌNH (ORDER BENCHMARK SHARE ANALYSIS)
    is_order_benchmark_share_analysis = (
        any(any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "phân nhóm đơn"]) for c in df.columns)
        or (
            any(any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"]) for c in df.columns)
        )
    )
    if is_order_benchmark_share_analysis and total_rows >= 1:
        grp_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "nhóm"])), df.columns[0])
        orders_col = next((c for c in df.columns if c != grp_col and any(k in str(c).lower() for k in ["số lượng đơn", "soluongdon", "orderscount", "order_count", "totalorders"]) and not any(x in str(c).lower() for x in ["tỷ trọng", "tỉ trọng", "%", "pct", "share"])), None)
        order_share_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"]) or ("đơn" in str(c).lower() and "%" in str(c).lower())), None)
        val_col = next((c for c in df.columns if c != grp_col and any(k in str(c).lower() for k in ["tổng doanh số", "tổng doanh thu", "totalsales", "totalrevenue", "tổng số hộp", "totalboxes", "doanh số", "doanh thu"]) and not any(x in str(c).lower() for x in ["tỷ trọng", "tỉ trọng", "%", "pct", "share", "tb chuẩn", "benchmark"])), None)
        val_share_col = next((c for c in df.columns if c != order_share_col and any(k in str(c).lower() for k in ["tỷ trọng doanh số", "tỉ trọng doanh số", "tỷ trọng doanh thu", "tỷ trọng số hộp", "revenueshare", "salesshare", "boxesshare"]) or (any(k in str(c).lower() for k in ["doanh số", "doanh thu", "hộp"]) and "%" in str(c).lower())), None)
        bench_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark", "tb chuẩn"])), None)

        uq_low_bm = (user_query or "").lower()
        wants_below = any(k in uq_low_bm for k in ["nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "duoi", "<"]) and not any(k in uq_low_bm for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", ">"])

        target_idx = 0
        other_idx = 1 if total_rows > 1 else 0
        for idx_i, r_i in df.iterrows():
            lbl_i = str(r_i[grp_col]).lower()
            if wants_below and any(k in lbl_i for k in ["dưới", "nhỏ hơn", "thấp hơn", "below", "under"]):
                target_idx = idx_i
                break
            elif not wants_below and any(k in lbl_i for k in ["trên", "vượt", "lớn hơn", "above", "over"]):
                target_idx = idx_i
                break
        if total_rows > 1:
            other_indices = [i for i in df.index if i != target_idx]
            if other_indices:
                other_idx = other_indices[0]

        t_row = df.loc[target_idx]
        o_row = df.loc[other_idx]

        tot_orders_all = int(pd.to_numeric(df[orders_col], errors="coerce").sum() or 0) if orders_col else 0
        tot_val_all = float(pd.to_numeric(df[val_col], errors="coerce").sum() or 0.0) if val_col else 0.0

        t_orders = int(pd.to_numeric(t_row[orders_col], errors="coerce") or 0) if orders_col else 0
        o_orders = int(pd.to_numeric(o_row[orders_col], errors="coerce") or 0) if orders_col else 0
        t_order_pct = float(pd.to_numeric(t_row[order_share_col], errors="coerce") or 0.0) if order_share_col else ((t_orders * 100.0 / tot_orders_all) if tot_orders_all > 0 else 0.0)
        o_order_pct = float(pd.to_numeric(o_row[order_share_col], errors="coerce") or 0.0) if order_share_col else ((o_orders * 100.0 / tot_orders_all) if tot_orders_all > 0 else 0.0)

        t_val = float(pd.to_numeric(t_row[val_col], errors="coerce") or 0.0) if val_col else 0.0
        o_val = float(pd.to_numeric(o_row[val_col], errors="coerce") or 0.0) if val_col else 0.0
        t_val_pct = float(pd.to_numeric(t_row[val_share_col], errors="coerce") or 0.0) if val_share_col else ((t_val * 100.0 / tot_val_all) if tot_val_all > 0 else 0.0)
        o_val_pct = float(pd.to_numeric(o_row[val_share_col], errors="coerce") or 0.0) if val_share_col else ((o_val * 100.0 / tot_val_all) if tot_val_all > 0 else 0.0)

        bench_val = float(pd.to_numeric(t_row[bench_col], errors="coerce") or 0.0) if bench_col else ((tot_val_all / tot_orders_all) if tot_orders_all > 0 else 0.0)
        t_avg_order = (t_val / t_orders) if t_orders > 0 else 0.0

        is_box_bm = val_col is not None and any(k in str(val_col).lower() for k in ["hộp", "boxes", "thùng"])
        val_fmt_t = f"{t_val:,.0f} hộp" if is_box_bm else f"${t_val:,.0f}"
        val_fmt_all = f"{tot_val_all:,.0f} hộp" if is_box_bm else f"${tot_val_all:,.0f}"
        val_fmt_o = f"{o_val:,.0f} hộp" if is_box_bm else f"${o_val:,.0f}"
        bench_fmt = f"{bench_val:,.1f} hộp/đơn" if is_box_bm else f"${bench_val:,.2f}/đơn"
        t_avg_fmt = f"{t_avg_order:,.1f} hộp/đơn" if is_box_bm else f"${t_avg_order:,.0f}/đơn"

        target_short = ("Dưới TB" if wants_below else "Vượt TB") if not is_en else ("Below Avg" if wants_below else "Above Avg")
        other_short = ("Từ TB Trở Lên" if wants_below else "Dưới/Bằng TB") if not is_en else ("At/Above Avg" if wants_below else "Below/At Avg")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "📊 " + (f"Tỷ Trọng Đơn {target_short}" if not is_en else f"Order Share ({target_short})"),
                f"{t_order_pct:.2f}%",
                delta=f"{t_orders:,} / {tot_orders_all:,} đơn hàng" if not is_en else f"{t_orders:,} / {tot_orders_all:,} orders"
            )
        with c2:
            st.metric(
                "💰 " + (f"Tỷ Trọng Doanh Số ({target_short})" if not is_en else f"Revenue Share ({target_short})"),
                f"{t_val_pct:.2f}%",
                delta=f"{val_fmt_t} / {val_fmt_all}"
            )
        with c3:
            st.metric(
                "🎯 " + ("Mức Trung Bình Chuẩn" if not is_en else "Benchmark Average"),
                bench_fmt,
                delta=(f"TB nhóm {target_short.lower()}: {t_avg_fmt}" if not is_en else f"{target_short} avg: {t_avg_fmt}")
            )
        with c4:
            st.metric(
                "⚖️ " + (f"Nhóm {other_short}" if not is_en else f"{other_short} Group"),
                f"{o_order_pct:.2f}% số đơn" if not is_en else f"{o_order_pct:.2f}% orders",
                delta=f"{o_orders:,} đơn ({val_fmt_o} • {o_val_pct:.2f}%)" if not is_en else f"{o_orders:,} orders ({val_fmt_o} • {o_val_pct:.2f}%)",
                delta_color="off"
            )

        st.caption(
            f"ℹ️ **Phân tích Tỷ trọng Đơn hàng So với Ngưỡng Trung bình ({bench_fmt})**: "
            f"Nhóm **{t_row[grp_col]}** ghi nhận **{t_orders:,} đơn hàng** (chiếm **{t_order_pct:.2f}%** trên tổng số **{tot_orders_all:,} đơn**), "
            f"nhưng đóng góp tới **{val_fmt_t}** (chiếm **{t_val_pct:.2f}%** tổng quy mô **{val_fmt_all}**, trung bình đạt **{t_avg_fmt}**). "
            f"Ngược lại, nhóm **{o_row[grp_col]}** chiếm **{o_order_pct:.2f}%** số đơn (**{o_orders:,} đơn**) với quy mô **{val_fmt_o}** (**{o_val_pct:.2f}%**)."
            if not is_en else
            f"ℹ️ **Order Benchmark Share Analysis ({bench_fmt})**: "
            f"**{t_row[grp_col]}** accounts for **{t_orders:,} orders** (**{t_order_pct:.2f}%** of **{tot_orders_all:,} total orders**) "
            f"while contributing **{val_fmt_t}** (**{t_val_pct:.2f}%** of **{val_fmt_all}** total, averaging **{t_avg_fmt}**). "
            f"Conversely, **{o_row[grp_col]}** represents **{o_order_pct:.2f}%** of orders (**{o_orders:,} orders**) and **{o_val_pct:.2f}%** of volume (**{val_fmt_o}**)."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN PHÂN TÍCH ĐƠN HÀNG LỚN THEO PHÂN KHÚC (SEGMENT LARGE ORDERS: GEO × CATEGORY/PRODUCT)
    is_segment_large_orders_analysis = (
        not is_order_benchmark_share_analysis
        and any(any(k in str(c).lower() for k in ["largeorderscount", "largeorder", "soluongdon", "số lượng đơn"]) for c in measure_cols)
        and any(any(k in str(c).lower() for k in ["totalrevenue", "totalsales", "doanh thu", "doanh số"]) for c in measure_cols)
        and any(any(k in str(c).lower() for k in ["product", "sản phẩm", "market", "geo", "country", "quốc gia", "thị trường", "category", "nhóm hàng", "danh mục"]) for c in df.columns)
        and (
            any(k in (user_query or "").lower() for k in ["đơn hàng", "orders", "giao dịch", "quy mô"])
            and any(char.isdigit() for char in (user_query or ""))
        )
    )
    if is_segment_large_orders_analysis and total_rows >= 1:
        orders_col = next((c for c in measure_cols if any(k in str(c).lower() for k in ["largeorderscount", "largeorder", "count", "soluongdon", "số lượng đơn", "đơn"]) and not any(x in str(c).lower() for x in ["tỷ trọng", "tỉ trọng", "%", "pct", "share"])), None)
        sales_col = next((c for c in measure_cols if any(k in str(c).lower() for k in ["totalrevenue", "totalsales", "sales", "amount", "doanh thu", "doanh số"]) and not any(x in str(c).lower() for x in ["tỷ trọng", "tỉ trọng", "%", "pct", "share", "tb chuẩn", "benchmark"])), None)
        boxes_col = next((c for c in measure_cols if any(k in str(c).lower() for k in ["totalboxessold", "totalboxes", "boxes", "hộp", "thùng"])), None)
        prod_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["product", "sản phẩm"])), None)
        market_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["market", "geo", "country", "quốc gia", "thị trường"])), None)

        tot_orders = int(pd.to_numeric(df[orders_col], errors="coerce").sum()) if orders_col else 0
        tot_sales = float(pd.to_numeric(df[sales_col], errors="coerce").sum()) if sales_col else 0.0
        tot_boxes = int(pd.to_numeric(df[boxes_col], errors="coerce").sum()) if boxes_col else 0
        avg_order_val = (tot_sales / tot_orders) if tot_orders > 0 else 0.0

        sorted_df = df.sort_values(sales_col, ascending=False) if sales_col else df
        top_row = sorted_df.iloc[0]
        top_name_parts = []
        if prod_col and str(top_row[prod_col]) != "N/A":
            top_name_parts.append(str(top_row[prod_col]))
        if market_col and str(top_row[market_col]) != "N/A":
            top_name_parts.append(f"({top_row[market_col]})")
        top_label = " ".join(top_name_parts) if top_name_parts else "N/A"
        top_sales = float(top_row[sales_col]) if sales_col else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "📦 " + ("Tổng Số Đơn Lớn" if not is_en else "Total Large Orders"),
                f"{tot_orders:,} đơn" if not is_en else f"{tot_orders:,} orders",
                delta=f"Đơn quy mô sỉ phân khúc" if not is_en else "Segment wholesale orders"
            )
        with c2:
            st.metric(
                "💰 " + ("Tổng Doanh Thu Đơn Lớn" if not is_en else "Total Large Orders Revenue"),
                f"${tot_sales:,.0f}",
                delta=f"Toàn bộ {total_rows} nhóm bản ghi" if not is_en else f"Across {total_rows} records"
            )
        with c3:
            st.metric(
                "🚚 " + ("Tổng Sản Lượng Tiêu Thụ" if not is_en else "Total Volume Sold"),
                f"{tot_boxes:,} hộp" if not is_en else f"{tot_boxes:,} boxes",
                delta=f"TB: ${avg_order_val:,.0f}/đơn" if not is_en else f"Avg ticket: ${avg_order_val:,.0f}"
            )
        with c4:
            st.metric(
                "🏆 " + ("Mặt Hàng Dẫn Đầu" if not is_en else "Top Contributor"),
                top_label,
                delta=f"${top_sales:,.0f} doanh thu" if not is_en else f"${top_sales:,.0f} sales"
            )

        st.caption(
            f"ℹ️ **Thống kê Phân khúc Đơn hàng Lớn (Segment Large Orders Analysis)**: Ghi nhận tổng cộng **{tot_orders:,} đơn hàng lớn**, mang về **${tot_sales:,.0f}** doanh thu và **{tot_boxes:,} hộp** sản lượng tiêu thụ. "
            f"Mặt hàng đóng góp lớn nhất trong phân khúc là **{top_label}** với doanh thu đạt **${top_sales:,.0f}**."
            if not is_en else
            f"ℹ️ **Segment Large Orders Analysis**: Total {tot_orders:,} large orders delivered ${tot_sales:,.0f} revenue and {tot_boxes:,} boxes, led by {top_label} at ${top_sales:,.0f}."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN TEAM KINH DOANH KẾT HỢP SẢN PHẨM CHỦ LỰC (TEAM & FLAGSHIP PRODUCT)
    is_team_flagship_analysis = (
        any(any(k in str(c).lower() for k in ["flagshipproduct", "flagship_product", "sản phẩm chủ lực", "flagship"]) for c in df.columns)
        or (
            any(any(k in str(c).lower() for k in ["team", "đội ngũ"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["product", "sản phẩm"]) for c in df.columns)
            and any(k in (user_query or "").lower() for k in ["sản phẩm chủ lực", "mặt hàng chủ lực", "chủ lực"])
        )
    )
    if is_team_flagship_analysis:
        team_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["team", "đội ngũ", "nhóm"])), None)
        prod_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["flagship", "product", "sản phẩm"])), None)
        boxes_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["teamboxes", "totalboxes", "boxes", "hộp", "thùng"])), None)
        sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["teamsales", "totalsales", "sales", "doanh thu", "tiền"])), None)
        prod_boxes_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["flagshipboxes", "productboxes"])), None)
        prod_sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["flagshipsales", "productsales"])), None)

        if total_rows >= 1:
            row0 = df.iloc[0]
            team_name = str(row0[team_col]) if team_col and team_col in df.columns else "N/A"
            prod_name = str(row0[prod_col]) if prod_col and prod_col in df.columns else "N/A"
            t_boxes = float(row0[boxes_col]) if boxes_col and boxes_col in df.columns else 0.0
            t_sales = float(row0[sales_col]) if sales_col and sales_col in df.columns else 0.0
            p_boxes = float(row0[prod_boxes_col]) if prod_boxes_col and prod_boxes_col in df.columns else 0.0
            p_sales = float(row0[prod_sales_col]) if prod_sales_col and prod_sales_col in df.columns else 0.0

            is_lowest_q = any(k in (user_query or "").lower() for k in ["thấp nhất", "ít nhất", "lowest", "least", "bottom"])
            team_badge = "Đội ngũ thấp nhất" if is_lowest_q else "Đội ngũ dẫn đầu"
            share_pct = (p_boxes / t_boxes * 100.0) if t_boxes > 0 else 0.0

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏢 " + ("Team mục tiêu" if not is_en else "Target Team"),
                    team_name,
                    delta=team_badge if not is_en else ("Lowest Team" if is_lowest_q else "Leading Team")
                )
            with c2:
                st.metric(
                    "📦 " + ("Tổng số hộp của Team" if not is_en else "Team Total Boxes"),
                    f"{t_boxes:,.0f} hộp" if not is_en else f"{t_boxes:,.0f} boxes",
                    delta=f"${t_sales:,.0f} doanh số" if not is_en else f"${t_sales:,.0f} sales"
                )
            with c3:
                st.metric(
                    "🌟 " + ("Sản phẩm chủ lực" if not is_en else "Flagship Product"),
                    prod_name,
                    delta=f"Đóng góp {share_pct:.1f}% số hộp" if not is_en else f"{share_pct:.1f}% box share"
                )
            with c4:
                st.metric(
                    "💰 " + ("Doanh số SP chủ lực" if not is_en else "Flagship Sales"),
                    f"${p_sales:,.0f}",
                    delta=f"{p_boxes:,.0f} hộp bán ra" if not is_en else f"{p_boxes:,.0f} boxes sold"
                )

            st.caption(
                f"ℹ️ **Phân tích Đội ngũ & Sản phẩm chủ lực**: Đội ngũ **{team_name}** ghi nhận tổng sản lượng **{t_boxes:,.0f} hộp** "
                f"(doanh số **${t_sales:,.0f}**). Trong đó, **{prod_name}** là sản phẩm chủ lực gánh vác hoạt động của team với "
                f"**{p_boxes:,.0f} hộp** (đóng góp **{share_pct:.1f}%** tổng sản lượng của đội ngũ này)."
                if not is_en else
                f"ℹ️ **Team & Flagship Product Analysis**: Team **{team_name}** achieved **{t_boxes:,.0f} boxes** (${t_sales:,.0f} sales). "
                f"Its hero product is **{prod_name}**, contributing **{p_boxes:,.0f} boxes** ({share_pct:.1f}% of team volume)."
            )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN GIÁ TRỊ ĐƠN HÀNG TRUNG BÌNH CỦA NHÂN SỰ (SALESPERSON AOV)
    is_salesperson_aov_analysis = (
        any(any(k in str(c).lower() for k in ["avgordervalue", "avg_order_value", "giá trị đơn hàng", "aov"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["salesperson", "nhân sự", "nhân viên", "sales person"]) for c in df.columns)
    )
    return _sp_render_executive_kpi_cards_impl_s14(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

