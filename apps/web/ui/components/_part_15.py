from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s14(*, avg_val=None, bench_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_col=None, dim_unit=None, entity_name=None, f_val=None, gap_ext=None, is_en=None, is_salesperson_aov_analysis=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, max_p=None, max_v=None, max_val=None, measure_cols=None, min_idx=None, min_v=None, min_val=None, orders_col=None, p_col=None, prod_name=None, re=None, row0=None, s_series=None, s_val=None, sales_col=None, sign=None, spread_col=None, sql_query=None, t_val=None, target_idx=None, team_col=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    if is_salesperson_aov_analysis:
        sp_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["salesperson", "nhân sự", "nhân viên", "sales person"])), None)
        aov_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["avgordervalue", "avg_order_value", "aov", "giá trị đơn hàng"])), None)
        team_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["team", "đội ngũ"])), None)
        orders_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalorders", "orders", "giao dịch", "đơn hàng"])), None)
        sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalsales", "sales", "doanh số", "amount"])), None)

        if total_rows >= 1:
            row0 = df.iloc[0]
            sp_name = str(row0[sp_col]) if sp_col and sp_col in df.columns else "N/A"
            team_val = str(row0[team_col]) if team_col and team_col in df.columns else ""
            aov_val = float(row0[aov_col]) if aov_col and aov_col in df.columns else 0.0
            ord_val = float(row0[orders_col]) if orders_col and orders_col in df.columns else 0.0
            sales_val = float(row0[sales_col]) if sales_col and sales_col in df.columns else 0.0

            team_suffix = f" (Team {team_val})" if team_val else ""

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán quân AOV" if not is_en else "Top Salesperson AOV"),
                    sp_name,
                    delta="Đơn hàng TB cao nhất" if not is_en else "Highest AOV"
                )
            with c2:
                st.metric(
                    "💵 " + ("Giá trị ĐH Trung bình" if not is_en else "Average Order Value"),
                    f"${aov_val:,.2f}",
                    delta="Trên mỗi giao dịch" if not is_en else "Per transaction"
                )
            with c3:
                st.metric(
                    "🧾 " + ("Tổng số giao dịch" if not is_en else "Total Orders"),
                    f"{ord_val:,.0f} đơn" if not is_en else f"{ord_val:,.0f} orders",
                    delta=f"Team {team_val}" if team_val else "Số đơn hoàn tất"
                )
            with c4:
                st.metric(
                    "📈 " + ("Tổng doanh số" if not is_en else "Total Sales"),
                    f"${sales_val:,.0f}",
                    delta=f"{sp_name}{team_suffix}"
                )

            st.caption(
                f"ℹ️ **Giá trị Đơn hàng Trung bình (AOV)**: Nhân sự **{sp_name}**{team_suffix} dẫn đầu hiệu suất với giá trị đơn hàng trung bình đạt "
                f"**${aov_val:,.2f} / giao dịch**, tích lũy tổng doanh số **${sales_val:,.0f}** qua **{ord_val:,.0f} đơn hàng**."
                if not is_en else
                f"ℹ️ **Salesperson AOV Analysis**: **{sp_name}**{team_suffix} leads with an Average Order Value of "
                f"**${aov_val:,.2f} / order**, generating **${sales_val:,.0f}** across **{ord_val:,.0f} transactions**."
            )
            st.write("")
            return

    # 0.09A_STREAK BÀI TOÁN CHUỖI TĂNG TRƯỞNG DOANH SỐ LIÊN TIẾP (CONSECUTIVE MONTHLY GROWTH STREAKS)
    streak_win_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["các tháng tăng liên tục", "chuỗi tháng tăng", "consecutive_months"])), None)
    streak_len_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["số tháng tăng liên tiếp", "độ dài chuỗi", "streak_length"])), None)
    streak_tot_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["tổng tăng trưởng chuỗi", "streak_total_growth"])), None)
    if (streak_win_col is not None or streak_len_col is not None) and streak_tot_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        len_series = pd.to_numeric(df[streak_len_col], errors="coerce").fillna(3) if streak_len_col else pd.Series([3] * len(df), index=df.index)
        tot_series = pd.to_numeric(df[streak_tot_col], errors="coerce").fillna(0)
        top_row = df.iloc[0]
        top_ent = str(top_row[dim_col])
        top_len = int(len_series.iloc[0])
        top_tot = float(tot_series.iloc[0])
        top_win = str(top_row[streak_win_col]) if streak_win_col else f"{top_len} tháng"
        max_tot_idx = tot_series.idxmax()
        max_tot_row = df.loc[max_tot_idx]
        max_tot_ent = str(max_tot_row[dim_col])
        max_tot_val = float(tot_series.loc[max_tot_idx])
        avg_tot = float(tot_series.mean())

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Chuỗi dài nhất" if not is_en else "Longest Streak"),
                top_ent,
                delta=f"{top_len} tháng ({top_win})"
            )
        with c2:
            st.metric(
                "🚀 " + ("Bứt phá mạnh nhất" if not is_en else "Highest Streak Growth"),
                max_tot_ent,
                delta=f"+{max_tot_val:,.2f}% toàn chuỗi"
            )
        with c3:
            st.metric(
                "📈 " + ("Tăng trưởng TB chuỗi" if not is_en else "Avg Streak Growth"),
                f"+{avg_tot:,.2f}%",
                delta=f"Trên {total_rows} đối tượng đạt chuẩn",
                delta_color="off"
            )
        with c4:
            st.metric(
                "🎯 " + ("Số lượng đạt chuẩn" if not is_en else "Qualified Entities"),
                f"{total_rows}",
                delta="Tăng liên tiếp ≥ 3 tháng",
                delta_color="off"
            )

        st.caption(
            f"ℹ️ **Phân tích Chuỗi Tăng trưởng Doanh số Liên tiếp (≥ 3 tháng)**: Có **{total_rows}** đối tượng xác lập kỷ lục tăng trưởng liên tục không đứt gãy từ 3 tháng trở lên. "
            f"Dẫn đầu tuyệt đối là **{top_ent}** với chuỗi **{top_len} tháng liên tiếp ({top_win})** và tổng mức bứt phá lũy kế đạt **+{top_tot:,.2f}%**."
        )
        st.write("")
        return

    # 0.09A BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / DAO ĐỘNG DOANH THU THÁNG (MONTHLY REVENUE SPREAD / VOLATILITY)
    spread_rev_col = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_col = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_col = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_rev_col is not None and peak_m_col is not None and low_m_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        vol_pct_col = next((c for c in df.columns if "tỷ lệ biến động" in str(c).lower()), None)
        avg_m_col = next((c for c in df.columns if "doanh thu tb/tháng" in str(c).lower() or "tb/tháng" in str(c).lower()), None)
        pk_name_col = next((c for c in df.columns if "tháng đạt đỉnh" in str(c).lower()), None)
        lw_name_col = next((c for c in df.columns if "tháng chạm đáy" in str(c).lower()), None)

        s_series = pd.to_numeric(df[spread_rev_col], errors="coerce").fillna(0)
        max_idx = s_series.idxmax()
        min_idx = s_series.idxmin()

        top_row = df.loc[max_idx]
        bot_row = df.loc[min_idx]
        top_ent = str(top_row[dim_col])
        bot_ent = str(bot_row[dim_col])
        sp_top = float(s_series.loc[max_idx])
        sp_bot = float(s_series.loc[min_idx])
        pk_top = float(pd.to_numeric(top_row[peak_m_col], errors="coerce") or 0)
        lw_top = float(pd.to_numeric(top_row[low_m_col], errors="coerce") or 0)
        vol_top = float(pd.to_numeric(top_row[vol_pct_col], errors="coerce") or 0) if vol_pct_col else ((pk_top - lw_top) / lw_top * 100.0 if lw_top > 0 else 0)
        sp_avg = float(s_series.mean())
        avg_rev_m = float(pd.to_numeric(df[avg_m_col], errors="coerce").mean() or 0) if avg_m_col else 0.0
        pk_m_str = f" ({top_row[pk_name_col]})" if pk_name_col and pd.notna(top_row[pk_name_col]) else ""
        lw_m_str = f" ({top_row[lw_name_col]})" if lw_name_col and pd.notna(top_row[lw_name_col]) else ""

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Biến động lớn nhất" if not is_en else "Highest Volatility"),
                top_ent,
                delta=f"Biên độ: ${sp_top:,.0f} (+{vol_top:.1f}%)"
            )
        with c2:
            st.metric(
                "📈 " + (f"Đỉnh tháng ({top_ent})" if not is_en else f"Peak Month ({top_ent})"),
                f"${pk_top:,.0f}{pk_m_str}",
                delta=f"Tháng đáy: ${lw_top:,.0f}{lw_m_str}",
                delta_color="off"
            )
        with c3:
            st.metric(
                "🛡️ " + ("Ổn định nhất" if not is_en else "Most Stable"),
                bot_ent,
                delta=f"Biên độ: ${sp_bot:,.0f} / tháng",
                delta_color="off"
            )
        with c4:
            st.metric(
                "📊 " + (f"Biên độ TB ({total_rows} SP)" if not is_en else f"Avg Spread ({total_rows} SKUs)"),
                f"${sp_avg:,.0f} / tháng",
                delta=f"Doanh thu TB: ${avg_rev_m:,.0f}/tháng" if avg_rev_m > 0 else f"{total_rows} sản phẩm",
                delta_color="off"
            )

        st.caption(
            f"ℹ️ **Phân tích Biên độ Biến động Doanh thu Tháng (Năm 2021)**: **{top_ent}** là sản phẩm có sự thay đổi doanh thu giữa các tháng lớn nhất với biên độ **\\${sp_top:,.2f}** "
            f"(dao động từ mức đáy **\\${lw_top:,.2f}/tháng**{lw_m_str} lên mức đỉnh **\\${pk_top:,.2f}/tháng**{pk_m_str}, tương đương tỷ lệ biến động **+{vol_top:,.2f}%**). "
            f"Ngược lại, **{bot_ent}** duy trì doanh thu tháng ổn định nhất với biên độ chỉ **\\${sp_bot:,.2f}** (so với mức bình quân toàn danh mục **\\${sp_avg:,.2f}/tháng**)."
        )
        st.write("")
        return

    # 0.09B BÀI TOÁN SO SÁNH DOANH SỐ TRUNG BÌNH THÁNG 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2)
    h1_col = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_col = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_col = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if h1_col is not None and h2_col is not None and imp_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        imp_series = pd.to_numeric(df[imp_col], errors="coerce").fillna(0)
        max_idx = imp_series.idxmax()
        min_idx = imp_series.idxmin()

        top_row = df.loc[max_idx]
        bot_row = df.loc[min_idx]
        top_ent = str(top_row[dim_col])
        bot_ent = str(bot_row[dim_col])
        imp_top = float(imp_series.loc[max_idx])
        imp_bot = float(imp_series.loc[min_idx])
        h1_top = float(pd.to_numeric(top_row[h1_col], errors="coerce") or 0)
        h2_top = float(pd.to_numeric(top_row[h2_col], errors="coerce") or 0)
        h2_bot = float(pd.to_numeric(bot_row[h2_col], errors="coerce") or 0)
        pos_cnt = int((imp_series > 0).sum())
        imp_avg = float(imp_series.mean())

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Cải thiện cao nhất (#1)" if not is_en else "Top Improver (#1)"),
                top_ent,
                delta=f"+{imp_top:.2f}% (H2 vs H1)"
            )
        with c2:
            st.metric(
                "📈 " + (f"TB Tháng ({top_ent})" if not is_en else f"Monthly Avg ({top_ent})"),
                f"${h2_top:,.0f} / tháng",
                delta=f"H1: ${h1_top:,.0f}/tháng (+${h2_top - h1_top:,.0f})"
            )
        with c3:
            st.metric(
                "📊 " + ("Nhân sự tăng trưởng dương" if not is_en else "Positive Growth Reps"),
                f"{pos_cnt}/{total_rows} Nhân viên",
                delta=f"TB toàn đội: {imp_avg:+.2f}%",
                delta_color="normal" if imp_avg >= 0 else "inverse"
            )
        with c4:
            st.metric(
                "📉 " + ("Suy giảm mạnh nhất" if not is_en else "Largest Decline"),
                bot_ent,
                delta=f"{imp_bot:+.2f}% (H2: ${h2_bot:,.0f}/tháng)",
                delta_color="normal"
            )

        st.caption(
            f"ℹ️ **Tổng kết So sánh 6 Tháng Đầu Năm (H1) vs 6 Tháng Cuối Năm (H2) 2021**: Nhân viên có tỷ lệ cải thiện doanh số cao nhất là **{top_ent}** với mức tăng trưởng bứt phá **+{imp_top:.2f}%** "
            f"(doanh số trung bình tháng tăng từ **\\${h1_top:,.2f}/tháng** trong H1 lên **\\${h2_top:,.2f}/tháng** trong H2, tức tăng thêm **+\\${h2_top - h1_top:,.2f}/tháng**). "
            f"Toàn hệ thống ghi nhận **{pos_cnt}/{total_rows} nhân viên** có tốc độ tăng trưởng dương trong nửa cuối năm."
        )
        st.write("")
        return

    # 0.09C BÀI TOÁN TỶ TRỌNG ĐÓNG GÓP SO VỚI MẶT BẰNG CHUNG TRUNG BÌNH (CONTRIBUTION SHARE VS BENCHMARK AVG)
    share_bm_col = next((c for c in df.columns if str(c).strip().lower() in ["tỷ trọng (%)", "tỉ trọng (%)"]), None)
    bench_avg_col = next((c for c in df.columns if "mặt bằng chung tb" in str(c).lower()), None)
    vs_bm_pct_col = next((c for c in df.columns if "tỷ lệ so với tb" in str(c).lower()), None)
    if share_bm_col is not None and bench_avg_col is not None and vs_bm_pct_col is not None and not df.empty:
        dim_col = label_cols[0] if label_cols else df.columns[0]
        sales_bm_col = next((c for c in df.columns if "tổng doanh số" in str(c).lower() or "totalsales" in str(c).lower()), None)
        sh_series = pd.to_numeric(df[share_bm_col], errors="coerce").fillna(0)
        vs_series = pd.to_numeric(df[vs_bm_pct_col], errors="coerce").fillna(0)
        max_idx = sh_series.idxmax()
        min_idx = sh_series.idxmin()

        top_row = df.loc[max_idx]
        bot_row = df.loc[min_idx]
        top_ent = str(top_row[dim_col])
        bot_ent = str(bot_row[dim_col])
        sh_top = float(sh_series.loc[max_idx])
        sh_bot = float(sh_series.loc[min_idx])
        vs_top = float(vs_series.loc[max_idx])
        vs_bot = float(vs_series.loc[min_idx])
        bench_val = float(pd.to_numeric(top_row[bench_avg_col], errors="coerce") or 0)
        sales_top = float(pd.to_numeric(top_row[sales_bm_col], errors="coerce") or 0) if sales_bm_col else 0.0
        sales_bot = float(pd.to_numeric(bot_row[sales_bm_col], errors="coerce") or 0) if sales_bm_col else 0.0
        bench_share = round(100.0 / total_rows, 2) if total_rows > 0 else 4.0
        above_cnt = int((vs_series > 0).sum())
        above_share_sum = float(sh_series[vs_series > 0].sum())

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + (f"Dẫn đầu: {top_ent}" if not is_en else f"Top #1: {top_ent}"),
                f"{sh_top:.2f}%",
                delta=f"{vs_top:+.2f}% vs TB (${sales_top:,.0f})"
            )
        with c2:
            st.metric(
                "⚖️ " + ("Mặt bằng chung TB" if not is_en else "Average Benchmark"),
                f"{bench_share:.2f}% / người",
                delta=f"Doanh số TB: ${bench_val:,.0f}",
                delta_color="off"
            )
        with c3:
            st.metric(
                "📊 " + ("Vượt mặt bằng chung" if not is_en else "Above Benchmark"),
                f"{above_cnt}/{total_rows} Nhân viên",
                delta=f"Chiếm {above_share_sum:.2f}% tổng doanh số",
                delta_color="off"
            )
        with c4:
            st.metric(
                "📉 " + (f"Thấp nhất: {bot_ent}" if not is_en else f"Lowest: {bot_ent}"),
                f"{sh_bot:.2f}%",
                delta=f"{vs_bot:+.2f}% vs TB (${sales_bot:,.0f})",
                delta_color="normal"
            )

        st.caption(
            f"ℹ️ **Đối chiếu Tỷ trọng Đóng góp so với Mặt bằng chung Trung bình (Năm 2021)**: Mặt bằng chuẩn bình quân của {total_rows} nhân sự là **{bench_share:.2f}%/người** (tương đương **\\${bench_val:,.2f}**). "
            f"Có **{above_cnt}/{total_rows} nhân sự** vượt mặt bằng chung (dẫn đầu bởi **{top_ent}** chiếm **{sh_top:.2f}%**, cao hơn chuẩn **+{vs_top:.2f}%**), "
            f"trong khi **{bot_ent}** đứng cuối bảng với tỷ trọng **{sh_bot:.2f}%** (thấp hơn chuẩn **{vs_bot:+.2f}%**)."
        )
        st.write("")
        return

    # 0.09D BÀI TOÁN CHUỖI THÁNG TĂNG TRƯỞNG LIÊN TIẾP (CONSECUTIVE MONTHLY GROWTH STREAK)
    streak_months_col = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_len_col = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    streak_pct_col = next((c for c in df.columns if "tổng tăng trưởng chuỗi" in str(c).lower()), None)
    return _sp_render_executive_kpi_cards_impl_s15(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

