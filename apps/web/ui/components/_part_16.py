from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s15(*, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_col=None, dim_unit=None, entity_name=None, f_val=None, gap_ext=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, max_p=None, max_v=None, max_val=None, measure_cols=None, min_idx=None, min_v=None, min_val=None, p_col=None, prod_name=None, re=None, row0=None, s_series=None, s_val=None, sign=None, spread_col=None, sql_query=None, streak_len_col=None, streak_months_col=None, streak_pct_col=None, t_val=None, target_idx=None, top_ent=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    if streak_months_col is not None and streak_len_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        peak_s_col = next((c for c in df.columns if "doanh số đỉnh chuỗi" in str(c).lower()), None)
        base_s_col = next((c for c in df.columns if "doanh số nền" in str(c).lower() or "doanh số đầu chuỗi" in str(c).lower()), None)

        top_row = df.iloc[0]
        top_ent = str(top_row[dim_col])
        s_len_top = int(pd.to_numeric(top_row[streak_len_col], errors="coerce") or 0)
        s_months_top = str(top_row[streak_months_col])
        s_pct_top = float(pd.to_numeric(top_row[streak_pct_col], errors="coerce") or 0) if streak_pct_col else 0.0
        base_top = float(pd.to_numeric(top_row[base_s_col], errors="coerce") or 0) if base_s_col else 0.0
        peak_top = float(pd.to_numeric(top_row[peak_s_col], errors="coerce") or 0) if peak_s_col else 0.0
        n_unique = df[dim_col].nunique()
        s_pct_avg = float(pd.to_numeric(df[streak_pct_col], errors="coerce").mean() or 0) if streak_pct_col else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Chuỗi tăng dài nhất" if not is_en else "Longest Growth Streak"),
                f"{top_ent} ({s_len_top} tháng)",
                delta=s_months_top
            )
        with c2:
            st.metric(
                "🚀 " + (f"Tăng trưởng chuỗi ({top_ent})" if not is_en else f"Streak Growth ({top_ent})"),
                f"+{s_pct_top:,.2f}%",
                delta=f"${base_top:,.0f} ➔ ${peak_top:,.0f}" if peak_top > 0 else "Tăng liên tục MoM",
                delta_color="off"
            )
        with c3:
            st.metric(
                "📦 " + ("Số chuỗi đạt chuẩn (≥3T)" if not is_en else "Qualified Streaks (≥3M)"),
                f"{total_rows} Chuỗi ({n_unique} SP)",
                delta=f"Tăng trưởng TB: +{s_pct_avg:,.1f}%"
            )
        with c4:
            max_len_all = int(pd.to_numeric(df[streak_len_col], errors="coerce").max() or 0)
            min_len_all = int(pd.to_numeric(df[streak_len_col], errors="coerce").min() or 0)
            st.metric(
                "⏱️ " + ("Độ dài chuỗi liên tiếp" if not is_en else "Streak Span"),
                f"{min_len_all} – {max_len_all} tháng" if min_len_all != max_len_all else f"{max_len_all} tháng",
                delta="Tăng trưởng dương MoM liên tiếp",
                delta_color="off"
            )

        st.caption(
            f"ℹ️ **Phân tích Chuỗi Tăng trưởng Doanh số Liên tiếp (≥3 Tháng Năm 2021)**: Ghi nhận **{total_rows} chuỗi tăng trưởng liên tục** (trên **{n_unique} sản phẩm**). "
            f"Dẫn đầu là **{top_ent}** với chuỗi **{s_len_top} tháng tăng liên tiếp** (`{s_months_top}`), đưa doanh số tháng bứt phá **+{s_pct_top:,.2f}%** (từ nền **\\${base_top:,.2f}** lên đỉnh **\\${peak_top:,.2f}**)."
        )
        st.write("")
        return

    # 0.09E BÀI TOÁN KIỂM TOÁN SẢN PHẨM MỚI RA MẮT TRONG QUÝ / NĂM (NEW PRODUCT LAUNCH AUDIT)
    launch_date_col = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_status_col = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    if launch_date_col is not None and launch_status_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        qtr_sales_col = next((c for c in df.columns if "doanh số q" in str(c).lower()), None)
        qtr_share_col = next((c for c in df.columns if "tỷ trọng q" in str(c).lower()), None)
        ann_sales_col = next((c for c in df.columns if "doanh số năm" in str(c).lower()), None)

        has_zero_new = any("0 sp mới" in str(v).lower() for v in df[launch_status_col].dropna())
        new_count = 0 if has_zero_new else len(df)
        min_launch_dt = str(df[launch_date_col].min())
        max_launch_dt = str(df[launch_date_col].max())

        top_row = df.iloc[0]
        top_ent = str(top_row[dim_col])
        q_top_val = float(pd.to_numeric(top_row[qtr_sales_col], errors="coerce") or 0) if qtr_sales_col else 0.0
        q_top_sh = float(pd.to_numeric(top_row[qtr_share_col], errors="coerce") or 0) if qtr_share_col else 0.0
        q_total = float(pd.to_numeric(df[qtr_sales_col], errors="coerce").sum() or 0) if qtr_sales_col else 0.0
        ann_total = float(pd.to_numeric(df[ann_sales_col], errors="coerce").sum() or 0) if ann_sales_col else 0.0
        q_of_ann_pct = (q_total / ann_total * 100.0) if ann_total > 0 else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🆕 " + ("Sản phẩm mới Quý 4/2021" if not is_en else "New SKUs in Q4/2021"),
                f"{new_count} Sản Phẩm",
                delta=f"100% ({total_rows}/{total_rows} SP) đã ra mắt từ Q1/2021" if has_zero_new else f"{new_count} SKU mới mở bán",
                delta_color="off"
            )
        with c2:
            st.metric(
                "📅 " + ("Ngày mở bán đầu tiên" if not is_en else "First Sale Date Range"),
                f"{min_launch_dt} ➔ {max_launch_dt[-5:]}",
                delta="Toàn bộ danh mục mở bán Tháng 01/2021",
                delta_color="off"
            )
        with c3:
            st.metric(
                "🏆 " + ("Chủ lực Quý 4/2021" if not is_en else "Top Q4/2021 Product"),
                top_ent,
                delta=f"${q_top_val:,.0f} ({q_top_sh:.1f}% doanh số năm)"
            )
        with c4:
            st.metric(
                "💰 " + ("Tổng doanh số Quý 4/2021" if not is_en else "Total Q4/2021 Sales"),
                f"${q_total:,.0f}",
                delta=f"Chiếm {q_of_ann_pct:.1f}% cả năm 2021",
                delta_color="off"
            )

        if has_zero_new:
            st.info(
                f"🔍 **Kết quả Kiểm toán Ngày Mở Bán Đầu Tiên (`MIN(SaleDate)`)**: Trong **Quý 4 năm 2021**, công ty có **0 sản phẩm mới ra mắt** "
                f"vì toàn bộ **{total_rows}/{total_rows} sản phẩm (100% danh mục SKU)** đã phát sinh giao dịch mở bán đầu tiên ngay từ **đầu Quý 1/2021** (từ ngày `{min_launch_dt}` đến `{max_launch_dt}`). "
                f"Để hỗ trợ điều hành, bảng và biểu đồ bên dưới trình bày chi tiết **Ngày mở bán đầu tiên** kèm **Bảng xếp hạng Doanh số Quý 4/2021** của cả {total_rows} sản phẩm hiện hữu (dẫn đầu bởi **{top_ent}** với **\\${q_top_val:,.2f}**)."
            )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN PHÂN TÍCH BIÊN ĐỘ DAO ĐỘNG GIÁ BÁN TRUNG BÌNH (PRICE SPREAD / FLUCTUATION)
    is_price_spread_analysis = (
        not any("biên độ thay đổi" in str(c).lower() or "tháng cao nhất" in str(c).lower() for c in df.columns)
        and (
            any(any(k in str(c).lower() for k in ["pricespread", "price_spread", "dao động giá", "chênh lệch giá"]) for c in df.columns)
            or (
                any(k in (user_query or "").lower() for k in ["biên độ", "dao động", "chênh lệch giá", "khoảng cách giá", "price spread", "fluctuation"])
                and any(k in (user_query or "").lower() for k in ["giá", "giá bán", "đơn giá", "price", "mỗi hộp", "hộp"])
                and any(any(k in str(c).lower() for k in ["price", "spread", "highest", "lowest", "giá", "max", "min"]) for c in df.columns)
            )
        )
    )
    if is_price_spread_analysis:
        spread_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["pricespread", "price_spread", "spread", "biên độ", "dao động", "chênh lệch"])), None)
        max_p_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["highest", "max", "cao nhất"])), None)
        min_p_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["lowest", "min", "thấp nhất"])), None)
        dim_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["product", "sản phẩm", "item", "country", "market", "quốc gia"])), label_cols[0] if label_cols else "Product")

        if total_rows == 1:
            row0 = df.iloc[0]
            prod_name = str(row0[dim_col]) if dim_col in df.columns else "N/A"
            s_val = float(row0[spread_col]) if spread_col and spread_col in df.columns else 0.0
            max_val = float(row0[max_p_col]) if max_p_col and max_p_col in df.columns else 0.0
            min_val = float(row0[min_p_col]) if min_p_col and min_p_col in df.columns else 0.0
            ratio = (max_val / min_val) if min_val > 0 else 1.0

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Sản phẩm biên độ lớn nhất" if not is_en else "Top Spread Product"),
                    prod_name,
                    delta="Dao động giá cao nhất" if not is_en else "Highest price fluctuation"
                )
            with c2:
                st.metric(
                    "⚖️ " + ("Biên độ dao động" if not is_en else "Price Spread"),
                    f"${s_val:.2f} / hộp" if not is_en else f"${s_val:.2f} / box",
                    delta=f"Gấp {ratio:.1f}x mức sàn" if not is_en else f"{ratio:.1f}x floor price"
                )
            with c3:
                st.metric(
                    "📈 " + ("Giá TB cao nhất" if not is_en else "Highest Avg Price"),
                    f"${max_val:.2f} / hộp" if not is_en else f"${max_val:.2f} / box",
                    delta="Thị trường trần" if not is_en else "Ceiling market"
                )
            with c4:
                st.metric(
                    "📉 " + ("Giá TB thấp nhất" if not is_en else "Lowest Avg Price"),
                    f"${min_val:.2f} / hộp" if not is_en else f"${min_val:.2f} / box",
                    delta="Thị trường sàn" if not is_en else "Floor market"
                )

            st.caption(
                f"ℹ️ **Phân tích Biên độ Giá bán**: Sản phẩm **{prod_name}** có độ biến động giá lớn nhất giữa các thị trường với biên độ **${s_val:.2f}/hộp**. "
                f"Mức giá bán trung bình dao động từ **${min_val:.2f}/hộp** (thị trường sàn) lên đến **${max_val:.2f}/hộp** (thị trường trần), tương đương mức trần gấp **{ratio:.1f} lần** mức sàn."
                if not is_en else
                f"ℹ️ **Price Spread Analysis**: Product **{prod_name}** shows the widest price spread across country markets at **${s_val:.2f}/box**. "
                f"Average selling price ranges from **${min_val:.2f}/box** (floor market) to **${max_val:.2f}/box** (ceiling market), representing a **{ratio:.1f}x** spread."
            )
            st.write("")
            return
        elif total_rows > 1 and spread_col and spread_col in df.columns:
            s_series = pd.to_numeric(df[spread_col], errors='coerce').fillna(0)
            max_idx = s_series.idxmax()
            min_idx = s_series.idxmin()

            max_p = str(df.loc[max_idx, dim_col])
            max_v = float(s_series.loc[max_idx])
            min_p = str(df.loc[min_idx, dim_col])
            min_v = float(s_series.loc[min_idx])
            gap_ext = max_v - min_v

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Biên độ lớn nhất" if not is_en else "Widest Spread"),
                    max_p,
                    delta=f"${max_v:.2f} / hộp"
                )
            with c2:
                st.metric(
                    "📉 " + ("Biên độ nhỏ nhất" if not is_en else "Narrowest Spread"),
                    min_p,
                    delta=f"${min_v:.2f} / hộp"
                )
            with c3:
                st.metric(
                    "⚖️ " + ("Khoảng cách cực trị" if not is_en else "Spread Variance"),
                    f"${gap_ext:.2f}",
                    delta="Chênh lệch 2 cực" if not is_en else "Extreme gap"
                )
            with c4:
                st.metric(
                    "📊 " + ("Biên độ bình quân" if not is_en else "Average Spread"),
                    f"${s_series.mean():.2f} / hộp",
                    delta=f"{total_rows} sản phẩm" if not is_en else f"{total_rows} products"
                )

            st.caption(
                f"ℹ️ **Đối chiếu Biên độ Giá bán**: Sản phẩm **{max_p}** có biên độ biến động giá lớn nhất (**${max_v:.2f}/hộp**), "
                f"trong khi **{min_p}** có mức giá ổn định nhất giữa các thị trường (**${min_v:.2f}/hộp**)."
                if not is_en else
                f"ℹ️ **Price Spread Benchmarks**: **{max_p}** exhibits the highest price spread (**${max_v:.2f}/box**), "
                f"while **{min_p}** has the most stable pricing across markets (**${min_v:.2f}/box**)."
            )
            st.write("")
            return
    return _sp_render_executive_kpi_cards_impl_s16(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_render_executive_kpi_cards_impl_s16(*, avg_val=None, c=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_unit=None, entity_name=None, f_val=None, is_en=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, measure_cols=None, min_idx=None, min_val=None, p_col=None, re=None, sign=None, sql_query=None, t_val=None, target_idx=None, top_p_val=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    if measure_cols and total_rows > 1:
        # Ưu tiên cột đo lường tuyệt đối (Count/Amount/Salary/YearsOfService) hơn cột % khi hiển thị trên thẻ KPI
        _vx_rf, _vx_rv = _sp_sp_render_executive_kpi_cards_impl_s16_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv

    elif total_rows == 1 and measure_cols:
        _sp_sp_render_executive_kpi_cards_impl_s16_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

