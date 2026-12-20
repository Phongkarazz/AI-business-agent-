from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s12(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, df=None, dim_col=None, entity_name=None, f_val=None, gap_ext=None, growth_col=None, grp_col=None, hc_col=None, is_en=None, is_hc_sal_comp=None, k=None, label_cols=None, m_c=None, m_col=None, max_idx=None, max_p=None, max_sal_idx=None, max_v=None, max_val=None, measure_cols=None, min_idx=None, min_v=None, min_val=None, p_col=None, re=None, row0=None, s_series=None, s_val=None, sal_cands=None, sal_col=None, sales_col=None, sales_cols=None, sign=None, sorted_df=None, spread_col=None, sql_query=None, top_p_val=None, top_row=None, tot_col=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    if is_hc_sal_comp:
        hc_col = [c for c in measure_cols if any(k in str(c).lower() for k in ["headcount", "totalemployees", "nhân sự", "nhân viên", "emp"])][0]
        sal_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["avg", "trung bình", "salary", "lương", "thu nhập"]) and not any(k in str(c).lower() for k in ["min", "thấp nhất", "lowest", "spread", "diff"])]
        sal_col = sal_cands[0] if sal_cands else [c for c in measure_cols if any(k in str(c).lower() for k in ["salary", "lương", "thu nhập"])][0]
        dim_col = label_cols[0] if label_cols else "Department"
        dim_unit = "Chức danh" if any(k in str(dim_col).lower() for k in ["chức", "title", "job"]) else "Phòng ban"
        dim_unit_en = "Roles" if any(k in str(dim_col).lower() for k in ["chức", "title", "job"]) else "Depts"

        total_hc = int(pd.to_numeric(df[hc_col], errors="coerce").fillna(0).sum())
        avg_sal = float(pd.to_numeric(df[sal_col], errors="coerce").dropna().mean() or 0)

        # Kiểm tra nếu có cột chuẩn toàn công ty
        bench_cands_comp = [c for c in df.columns if any(k in str(c).lower() for k in ["companyavg", "company_avg", "companyaverage", "overallavg", "overall_avg", "toàn công ty", "toan cong ty", "mặt bằng chung", "mat bang chung", "tb chuẩn", "tb toan", "benchmark", "avg_all", "tb chung", "mức trung bình", "mức lương tb chuẩn", "mức lương tb toàn", "overall", "mức tb"]) and c != sal_col and c != hc_col]
        if bench_cands_comp:
            try:
                b_series = pd.to_numeric(df[bench_cands_comp[0]], errors="coerce").dropna()
                if not b_series.empty:
                    avg_sal = float(b_series.iloc[0])
            except Exception:
                pass

        max_hc_idx = pd.to_numeric(df[hc_col], errors="coerce").idxmax()
        max_sal_idx = pd.to_numeric(df[sal_col], errors="coerce").idxmax()

        max_hc_dept = str(df.loc[max_hc_idx, dim_col]) if max_hc_idx in df.index else "N/A"
        max_hc_val = int(df.loc[max_hc_idx, hc_col]) if max_hc_idx in df.index else 0
        hc_pct = (max_hc_val / total_hc * 100.0) if total_hc > 0 else 0.0

        max_sal_dept = str(df.loc[max_sal_idx, dim_col]) if max_sal_idx in df.index else "N/A"
        max_sal_val = float(df.loc[max_sal_idx, sal_col]) if max_sal_idx in df.index else 0
        sal_diff = max_sal_val - avg_sal
        sal_diff_pct = (sal_diff / avg_sal * 100.0) if avg_sal > 0 else 0.0
        sign = "+" if sal_diff >= 0 else ""

        delta_desc = "vs TB toàn cty" if bench_cands_comp else "vs TB"

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "👥 " + ("Tổng quy mô nhân sự" if not is_en else "Total Headcount"),
                f"{total_hc:,} Người",
                delta=f"{total_rows} {dim_unit}" if not is_en else f"{total_rows} {dim_unit_en}"
            )
        with c2:
            st.metric(
                "💰 " + ("Mức lương TB chuẩn" if not is_en else "Benchmark Avg Salary"),
                f"${avg_sal:,.0f}",
                delta="Toàn công ty" if bench_cands_comp else ("Mặt bằng chung" if not is_en else "Company Benchmark")
            )
        with c3:
            st.metric(
                "🏢 " + ("Quy mô lớn nhất" if not is_en else "Largest Category"),
                max_hc_dept,
                delta=f"{max_hc_val:,} người ({hc_pct:.1f}%)"
            )
        with c4:
            st.metric(
                "🏆 " + ("Lương TB cao nhất" if not is_en else "Highest Avg Salary"),
                max_sal_dept,
                delta=f"${max_sal_val:,.0f} ({sign}{sal_diff_pct:.1f}% {delta_desc})"
            )

        tb_desc = "mức lương chuẩn toàn công ty" if bench_cands_comp else "mức lương trung bình"
        st.caption(
            f"ℹ️ **So sánh Đa chiều (Headcount & Salary)**: Đối chiếu giữa quy mô nhân sự ({total_hc:,} người) và {tb_desc} (${avg_sal:,.0f}) trên {total_rows} {dim_unit.lower()} để đánh giá cơ cấu chi phí và phân bổ nguồn lực."
            if not is_en else
            f"ℹ️ **Multi-dimensional Comparison**: Cross-analyzing headcount ({total_hc:,} employees) and average salary (${avg_sal:,.0f}) across {total_rows} {dim_unit_en.lower()}."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN PHỦ ĐỊNH / CHƯA TỪNG BÁN (ANTI-JOIN / NEVER SOLD)
    is_anti_join_analysis = (
        any(k in (user_query or "").lower() for k in ["chưa từng", "chưa bao giờ", "không bán", "chưa bán", "never", "không có"])
        and any(k in (user_query or "").lower() for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "liệt kê", "ai"])
        and any(any(k in str(c).lower() for k in ["salesperson", "nhân sự", "nhân viên"]) for c in df.columns)
    )
    if is_anti_join_analysis and total_rows >= 1:
        team_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["team", "đội", "nhóm"])), None)

        top_team_str = "N/A"
        top_team_count = 0
        if team_col and team_col in df.columns:
            team_counts = df[team_col].replace("", "Chưa phân đội").value_counts()
            if not team_counts.empty:
                top_team_str = str(team_counts.index[0])
                top_team_count = int(team_counts.iloc[0])

        pct_of_total = (total_rows / 33.0) * 100.0

        cat_match = "Bars" if "bars" in (user_query or "").lower() or "bar" in (user_query or "").lower() else ("Bites" if "bites" in (user_query or "").lower() else "")
        geo_match = "Ấn Độ" if any(k in (user_query or "").lower() for k in ["ấn độ", "india"]) else ("Mỹ" if any(k in (user_query or "").lower() for k in ["mỹ", "usa"]) else "")
        scope_str = f"{cat_match} ({geo_match})" if cat_match and geo_match else (cat_match or geo_match or "Mục tiêu")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "👥 " + ("Nhân sự chưa từng bán" if not is_en else "Staff Never Sold"),
                f"{total_rows} Người",
                delta="Cần kích hoạt địa bàn" if not is_en else "Needs Market Activation"
            )
        with c2:
            st.metric(
                "🏢 " + ("Đội ngũ có nhiều nhất" if not is_en else "Top Team Impacted"),
                top_team_str,
                delta=f"{top_team_count} nhân sự" if not is_en else f"{top_team_count} reps"
            )
        with c3:
            st.metric(
                "📊 " + ("Tỷ lệ chưa bán" if not is_en else "Uncovered Rep Rate"),
                f"{pct_of_total:.1f}%",
                delta="Trên tổng 33 nhân sự" if not is_en else "Of 33 total reps",
                delta_color="inverse"
            )
        with c4:
            st.metric(
                "🎯 " + ("Danh mục & Thị trường" if not is_en else "Category & Geo"),
                scope_str,
                delta="Chưa có doanh số" if not is_en else "Zero Sales Recorded"
            )

        st.caption(
            f"ℹ️ **Phân Tích Nhân Sự Chưa Từng Bán ({scope_str})**: Có {total_rows} nhân sự (chiếm {pct_of_total:.1f}% toàn công ty) chưa từng ghi nhận doanh số cho danh mục này. Trong đó đội ngũ **{top_team_str}** chiếm số lượng nhiều nhất ({top_team_count} người)."
            if not is_en else
            f"ℹ️ **Anti-Join Salesperson Analysis ({scope_str})**: {total_rows} salespersons ({pct_of_total:.1f}% of total) have never sold products in this scope, with team **{top_team_str}** having the largest concentration ({top_team_count} reps)."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN NGHỊCH LÝ / PHÂN HÓA THỊ TRƯỜNG (CROSS-MARKET DIVERGENCE)
    is_market_divergence_analysis = (
        any(any(k in str(c).lower() for k in ["rankdivergence", "rank_divergence", "rankdifference", "rank_difference", "phân hóa", "độ lệch"]) for c in df.columns)
        or (
            any(any(k in str(c).lower() for k in ["indiasales", "india_sales", "usasales", "usa_sales"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["indiarank", "india_rank", "usarank", "usa_rank"]) for c in df.columns)
        )
        or (
            any(k in (user_query or "").lower() for k in ["bán chạy", "dẫn đầu", "top"])
            and any(k in (user_query or "").lower() for k in ["ế ẩm", "ế nhất", "thấp nhất", "kém nhất", "nghịch lý", "phân hóa", "divergence"])
            and len([c for c in df.columns if any(k in str(c).lower() for k in ["sales", "doanh số", "rank", "hạng"])]) >= 2
        )
    )
    if is_market_divergence_analysis and total_rows >= 1:
        dim_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["product", "sản phẩm", "item", "mặt hàng"])), label_cols[0] if label_cols else df.columns[0])
        div_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["rankdivergence", "rank_divergence", "rankdifference", "rank_difference", "divergence", "chênh lệch", "độ lệch"])), None)

        # Lọc các cột doanh số và xếp hạng của 2 thị trường
        sales_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["sales", "doanh số", "amount", "revenue"]) and not any(k in str(c).lower() for k in ["rank", "hạng", "divergence", "growth", "spread"])]
        rank_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["rank", "hạng", "thứ hạng"]) and not any(k in str(c).lower() for k in ["divergence", "difference", "độ lệch", "chênh"])]

        top_idx = 0
        if div_col and div_col in df.columns:
            d_series = pd.to_numeric(df[div_col], errors='coerce').fillna(0)
            top_idx = d_series.idxmax()

        top_prod = str(df.loc[top_idx, dim_col]) if dim_col in df.columns else "N/A"
        top_div = int(df.loc[top_idx, div_col]) if div_col and div_col in df.columns and pd.notnull(df.loc[top_idx, div_col]) else 0

        c1_sales_col = sales_cols[0] if len(sales_cols) >= 1 else None
        c2_sales_col = sales_cols[1] if len(sales_cols) >= 2 else None
        c1_rank_col = rank_cols[0] if len(rank_cols) >= 1 else None
        c2_rank_col = rank_cols[1] if len(rank_cols) >= 2 else None

        c1_name = "Ấn Độ" if "india" in str(c1_sales_col or "").lower() else (str(c1_sales_col).replace("Sales", "").replace("doanh số", "").strip() or "Thị trường 1")
        c2_name = "Mỹ" if "usa" in str(c2_sales_col or "").lower() else (str(c2_sales_col).replace("Sales", "").replace("doanh số", "").strip() or "Thị trường 2")

        c1_sales_val = float(df.loc[top_idx, c1_sales_col]) if c1_sales_col and pd.notnull(df.loc[top_idx, c1_sales_col]) else 0.0
        c2_sales_val = float(df.loc[top_idx, c2_sales_col]) if c2_sales_col and pd.notnull(df.loc[top_idx, c2_sales_col]) else 0.0
        c1_rank_val = int(df.loc[top_idx, c1_rank_col]) if c1_rank_col and pd.notnull(df.loc[top_idx, c1_rank_col]) else 1
        c2_rank_val = int(df.loc[top_idx, c2_rank_col]) if c2_rank_col and pd.notnull(df.loc[top_idx, c2_rank_col]) else 1

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Sản phẩm nghịch lý nhất" if not is_en else "Top Divergent Product"),
                top_prod,
                delta=f"Lệch {top_div:+d} bậc xếp hạng" if not is_en else f"{top_div:+d} Rank Spread"
            )
        with c2:
            st.metric(
                f"🇮🇳 {c1_name}" if any(k in c1_name.lower() for k in ["ấn độ", "india"]) else f"📈 {c1_name}",
                f"${c1_sales_val:,.0f}",
                delta=f"Hạng #{c1_rank_val} tại {c1_name}" if not is_en else f"Rank #{c1_rank_val} in {c1_name}"
            )
        with c3:
            st.metric(
                f"🇺🇸 {c2_name}" if any(k in c2_name.lower() for k in ["mỹ", "usa"]) else f"📉 {c2_name}",
                f"${c2_sales_val:,.0f}",
                delta=f"Hạng #{c2_rank_val} tại {c2_name}" if not is_en else f"Rank #{c2_rank_val} in {c2_name}",
                delta_color="inverse"
            )
        with c4:
            st.metric(
                "⚖️ " + ("Độ phân hóa vị thế" if not is_en else "Position Divergence"),
                f"{top_div:+d} bậc" if not is_en else f"{top_div:+d} Ranks",
                delta="Phân hóa 2 cực thị trường" if not is_en else "Extreme Cross-Market Gap"
            )

        st.caption(
            f"ℹ️ **Phân Tích Nghịch Lý Thị Trường ({c1_name} vs {c2_name})**: Sản phẩm **{top_prod}** ghi nhận độ phân hóa mạnh nhất khi đạt thứ hạng cao (#{c1_rank_val}) với doanh số ${c1_sales_val:,.0f} tại {c1_name}, nhưng lại tụt sâu xuống thứ hạng #{c2_rank_val} với doanh số ${c2_sales_val:,.0f} tại {c2_name} (chênh lệch {top_div} bậc thứ hạng)."
            if not is_en else
            f"ℹ️ **Cross-Market Divergence Analysis ({c1_name} vs {c2_name})**: Product **{top_prod}** exhibits the strongest market polarity, ranking #{c1_rank_val} (${c1_sales_val:,.0f}) in {c1_name} while plummeting to #{c2_rank_val} (${c2_sales_val:,.0f}) in {c2_name} (a disparity of {top_div} ranks)."
        )
        st.write("")
        return

    # KIỂM TRA BÀI TOÁN TĂNG TRƯỞNG DOANH SỐ THEO QUÝ (QUARTER-OVER-QUARTER GROWTH)
    is_quarterly_growth_analysis = (
        any(any(k in str(c).lower() for k in ["growthpct", "growth_pct", "tăng trưởng", "tỷ lệ tăng", "growth"]) for c in df.columns)
        and (
            any(re.search(r'q[1-4]_sales', str(c).lower()) for c in df.columns)
            or any(any(k in str(c).lower() for k in ["absolutegrowth", "absolute_growth", "chênh lệch"]) for c in df.columns)
            or any(k in (user_query or "").lower() for k in ["quý", "quarter"])
        )
    )
    if is_quarterly_growth_analysis:
        growth_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["growthpct", "growth_pct", "tăng trưởng", "growth"])), None)
        abs_growth_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["absolutegrowth", "absolute_growth"])), None)
        dim_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["salesperson", "nhân sự", "nhân viên", "product", "sản phẩm", "team", "đội ngũ", "country", "market"])), label_cols[0] if label_cols else "Entity")

        if growth_col and growth_col in df.columns and total_rows >= 1:
            g_series = pd.to_numeric(df[growth_col], errors='coerce').fillna(0)
            best_idx = g_series.idxmax()
            best_name = str(df.loc[best_idx, dim_col]) if dim_col in df.columns else "N/A"
            best_pct = float(g_series.loc[best_idx])
            best_abs = float(df.loc[best_idx, abs_growth_col]) if abs_growth_col and abs_growth_col in df.columns else 0.0
            avg_pct = float(g_series.mean())

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric(
                    "🏆 " + ("Quán quân Tăng trưởng" if not is_en else "Top Growth Performer"),
                    best_name,
                    delta=f"+{best_pct:.1f}% tăng trưởng" if not is_en else f"+{best_pct:.1f}% growth"
                )
            with c2:
                st.metric(
                    "📈 " + ("Số lượng đạt chuẩn" if not is_en else "Qualified Count"),
                    f"{total_rows} đối tượng" if not is_en else f"{total_rows} entities",
                    delta="Vượt ngưỡng yêu cầu" if not is_en else "Above threshold"
                )
            with c3:
                st.metric(
                    "💰 " + ("Tăng trưởng Tuyệt đối Max" if not is_en else "Max Absolute Growth"),
                    f"+${best_abs:,.0f}",
                    delta=best_name
                )
            with c4:
                st.metric(
                    "📊 " + ("Tăng trưởng Bình quân" if not is_en else "Average Growth Rate"),
                    f"+{avg_pct:.1f}%",
                    delta=f"Toàn bộ {total_rows} kết quả" if not is_en else f"Across {total_rows} results"
                )

            st.caption(
                f"ℹ️ **Phân tích Tăng trưởng Doanh số**: Ghi nhận **{total_rows} đối tượng** đạt mức tăng trưởng vượt trội. "
                f"Dẫn đầu là **{best_name}** với mức tăng **+{best_pct:.1f}%** (tăng thêm **+${best_abs:,.0f}**)."
                if not is_en else
                f"ℹ️ **Quarterly Sales Growth**: **{total_rows} entities** exceeded target threshold, led by **{best_name}** at **+{best_pct:.1f}%** (+${best_abs:,.0f})."
            )
            st.write("")
            return

    # KIỂM TRA BÀI TOÁN PHÂN KHÚC ĐA CHIỀU (MULTI-DIMENSIONAL SEGMENT: TEAM × GEO × CATEGORY)
    is_multi_dim_segment_analysis = (
        (
            any(k in (user_query or "").lower() for k in ["delish", "yummies", "jucies", "riêng team", "team"])
            and any(k in (user_query or "").lower() for k in ["canada", "india", "usa", "uk", "new zealand", "australia", "thị trường"])
            and any(k in (user_query or "").lower() for k in ["bars", "bites", "nhóm", "category"])
        )
        or (
            sql_query and any(k in sql_query.lower() for k in ["pe.team", "team ="])
            and any(k in sql_query.lower() for k in ["g.geo", "geo ="])
            and any(k in sql_query.lower() for k in ["pr.category", "category ="])
        )
    ) and any(any(k in str(c).lower() for k in ["product", "sản phẩm"]) for c in df.columns)
    return _sp_render_executive_kpi_cards_impl_s13(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

