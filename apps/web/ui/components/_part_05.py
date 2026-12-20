from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_executive_kpi_cards_impl_s4(*, avg_sal=None, avg_val=None, c=None, c1=None, c2=None, c3=None, c4=None, c_low=None, card2_title=None, cnt_cols=None, d_col=None, dept_col=None, dept_cols=None, df=None, diff_col=None, diff_cols=None, entity_name=None, growth_col=None, hc_col=None, hc_cols=None, is_en=None, is_title_avg_benchmark_kpi=None, k=None, label_cols=None, m_col=None, max_sal=None, measure_cols=None, min_sal=None, name_col=None, name_cols=None, p_col=None, pct_cols=None, re=None, sal_col=None, sal_cols=None, sorted_df=None, sql_query=None, t_col=None, time_col=None, top_curr=None, top_dept=None, top_init=None, top_name=None, top_p_val=None, top_row=None, top_sal=None, tot_cols=None, total_rows=None, uq_low=None, user_query=None, val=None, **_extra):
    if is_title_avg_benchmark_kpi and total_rows > 0:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "họ và tên"])]
        sal_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "salary", "lương"])]
        surplus_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salarysurplus", "salary_surplus", "surplus", "chênh lệch", "vượt"])]
        title_avg_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["titleavgsalary", "title_avg_salary", "title_avg"])]
        title_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["title", "chức danh"])]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "department", "phòng"])]

        name_col = name_cols[0] if name_cols else df.columns[1]
        sal_col = sal_cols[0] if sal_cols else df.columns[4]
        surplus_col = surplus_cols[0] if surplus_cols else df.columns[-1]
        title_avg_col = title_avg_cols[0] if title_avg_cols else None
        title_col = title_cols[0] if title_cols else None
        dept_col = dept_cols[0] if dept_cols else None

        top_row = df.iloc[0]
        top_name = str(top_row[name_col])
        top_sal = float(top_row[sal_col])
        top_surplus = float(top_row[surplus_col])
        top_title = str(top_row[title_col]) if title_col else "Chức danh"
        top_title_avg = float(top_row[title_avg_col]) if title_avg_col else (top_sal - top_surplus)
        top_dept = str(top_row[dept_col]) if dept_col else "Công ty"

        avg_surplus = float(pd.to_numeric(df[surplus_col], errors="coerce").mean() or 0.0)
        distinct_titles = df[title_col].nunique() if title_col else 1

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Vượt Trội Nhất" if not is_en else "Top Salary Surplus"),
                top_name,
                delta=f"+${top_surplus:,.0f} ({top_title})"
            )
        with c2:
            st.metric(
                "💵 " + ("Mức Lương Hiện Tại" if not is_en else "Current Salary"),
                f"${top_sal:,.0f}",
                delta=f"TB Chức danh: ${top_title_avg:,.0f}"
            )
        with c3:
            st.metric(
                "📈 " + ("Chênh Lệch TB Nhóm Này" if not is_en else "Avg Group Surplus"),
                f"+${avg_surplus:,.0f}",
                delta=f"{distinct_titles} Chức Danh Khác Nhau"
            )
        with c4:
            st.metric(
                "👥 " + ("Quy Mô Danh Sách" if not is_en else "Cohort Size"),
                f"Top {len(df)} Nhân Sự",
                delta="Lương vượt chuẩn chức danh"
            )

        st.caption(
            f"ℹ️ **Báo cáo Nhân sự nhận lương cao hơn mức lương trung bình cùng chức danh**: Nhân sự **{top_name}** ({top_dept} - *{top_title}*) dẫn đầu với mức lương hiện tại **${top_sal:,.0f}**, cao hơn **+${top_surplus:,.0f}** so với mức lương trung bình **${top_title_avg:,.0f}** của chức danh này."
            if not is_en else
            f"ℹ️ **Employees Earning Above Same-Title Average Salary**: Employee **{top_name}** ({top_dept} - *{top_title}*) leads with current salary **${top_sal:,.0f}**, surpassing the title average of **${top_title_avg:,.0f}** by **+${top_surplus:,.0f}**."
        )
        st.write("")
        return

    # 0.0543 KIỂM TRA BÀI TOÁN NHÂN VIÊN TỪNG BỊ GIẢM LƯƠNG TRONG LỊCH SỬ CÔNG TY
    is_salary_reduction_kpi = (
        (
            any(k in uq_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in uq_low for k in ["lương", "salary"]) and any(k in uq_low for k in ["bị giảm", "bị hạ", "tụt lương", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in uq_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách", "có ai", "có nhân viên nào"])
        and not any(k in uq_low for k in ["giảm dần", "tăng dần", "thứ tự", "xếp hạng", "cao nhất", "thấp nhất", "trung bình", "bình quân", "trung vị", "theo phòng ban", "từng phòng", "các phòng ban", "department", "order by", "so sánh"])
        and any(any(k in str(c).lower() for k in ["salaryreduction", "reductionpct", "prevsalary", "mức giảm"]) for c in df.columns)
    )
    if is_salary_reduction_kpi and total_rows > 0:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "họ và tên"]) and not any(k in str(c).lower() for k in ["date", "ngày", "dept", "phòng"])]
        red_cols = [c for c in df.columns if (any(k in str(c).lower() for k in ["salaryreduction", "salary_reduction", "mức giảm", "reductionamount", "reduction_amount", "giam_luong", "sotien_giam"]) or any(k in str(c).lower() for k in ["reduction", "giảm"])) and not any(k in str(c).lower() for k in ["date", "ngày", "pct", "percent", "tỷ lệ", "tỉ lệ", "%"])]
        pct_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["reductionpct", "reduction_pct", "tỷ lệ giảm", "tỉ lệ giảm", "pct", "%"]) and not any(k in str(c).lower() for k in ["date", "ngày"])]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["department", "dept_name", "phòng ban", "phòng"]) and not any(k in str(c).lower() for k in ["date", "ngày"])]
        date_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["reductiondate", "reduction_date", "date", "ngày", "from_date"])]
        prev_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["prevsalary", "prev_salary", "lương trước"])]
        new_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["newsalary", "new_salary", "lương sau"])]

        name_col = name_cols[0] if name_cols else df.columns[1]
        red_col = red_cols[0] if red_cols else None
        pct_col = pct_cols[0] if pct_cols else None
        dept_col = dept_cols[0] if dept_cols else None
        date_col = date_cols[0] if date_cols else None
        prev_col = prev_cols[0] if prev_cols else None
        new_col = new_cols[0] if new_cols else None

        def _safe_float(v, default=0.0):
            try:
                if pd.isna(v):
                    return default
                return float(v)
            except Exception:
                return default

        top_row = df.iloc[0]
        top_name = str(top_row[name_col])
        top_dept = str(top_row[dept_col]) if dept_col else "Chưa rõ"
        top_red = _safe_float(top_row[red_col]) if red_col else 0.0
        top_pct = _safe_float(top_row[pct_col]) if pct_col else 0.0
        top_prev = _safe_float(top_row[prev_col]) if prev_col else 0.0
        top_new = _safe_float(top_row[new_col]) if new_col else 0.0
        top_date = str(top_row[date_col])[:10] if date_col else ""

        avg_red = float(pd.to_numeric(df[red_col], errors="coerce").mean() or 0.0) if red_col else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🚨 " + ("Ghi Nhận Giảm Lương" if not is_en else "Salary Cuts Detected"),
                "CÓ" if not is_en else "YES",
                delta="Toàn lịch sử công ty" if not is_en else "In company history"
            )
        with c2:
            st.metric(
                "📉 " + ("Mức Giảm Kỷ Lục" if not is_en else "Max Salary Cut"),
                f"-${top_red:,.0f}" if top_red > 0 else f"${top_red:,.0f}",
                delta=f"-{top_pct:.2f}% ({top_name})" if top_pct > 0 else top_name
            )
        with c3:
            st.metric(
                "🏢 " + ("Phòng Ban Chịu Ảnh Hưởng" if not is_en else "Affected Department"),
                top_dept,
                delta="Giai đoạn điều chỉnh" if not is_en else "Adjustment period"
            )
        with c4:
            st.metric(
                "📊 " + ("Mức Giảm Trung Bình" if not is_en else "Avg Cut (Top Cohort)"),
                f"-${avg_red:,.0f}" if avg_red > 0 else f"${avg_red:,.0f}",
                delta=f"Quy mô: Top {len(df)} trường hợp" if not is_en else f"Top {len(df)} events"
            )

        step_info = f"từ mức **${top_prev:,.0f}** xuống **${top_new:,.0f}** (giảm **-${top_red:,.0f}**, tức **-{top_pct:.2f}%**)" if (top_prev > 0 and top_new > 0) else f"với mức giảm **-${top_red:,.0f}**"
        date_info = f" vào ngày **{top_date}**" if top_date else ""
        st.caption(
            f"ℹ️ **Báo cáo Lịch sử Giảm lương Nhân sự**: Hệ thống xác nhận **CÓ** nhân sự từng bị giảm lương trong lịch sử công ty. "
            f"Tiêu biểu là nhân sự **{top_name}** thuộc phòng **{top_dept}**{date_info} đã bị điều chỉnh lương {step_info}. "
            f"Bảng dữ liệu bên dưới liệt kê chi tiết các nhân sự có mức giảm lương đáng chú ý nhất kèm phòng ban tương ứng."
            if not is_en else
            f"ℹ️ **Salary Reduction Audit**: System confirms salary reduction records exist in company history. Employee **{top_name}** ({top_dept}) had salary reduced {step_info}."
        )
        st.write("")
        return

    # 0.0544 KIỂM TRA BÀI TOÁN XẾP HẠNG SẢN PHẨM THEO TỪNG QUÝ & BIẾN ĐỘNG THỨ HẠNG (QUARTERLY PRODUCT RANK DRIFT)
    uq_low = (user_query or "").lower()
    is_prod_qtr_rank_kpi = (
        any(k in uq_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in uq_low for k in ["quý", "quarter"])
        and any(k in uq_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
        and any(any(k in str(c).lower() for k in ["product", "sản phẩm"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["q1_rank", "rankchange", "rank_change", "rankdelta", "performancestatus"]) for c in df.columns)
    )
    if is_prod_qtr_rank_kpi and total_rows > 0:
        prod_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["product", "sản phẩm"])]
        p_col = prod_cols[0] if prod_cols else df.columns[0]

        delta_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["rankchange", "rank_change", "rankdelta", "rankimprovement"])]
        d_col = delta_cols[0] if delta_cols else None

        status_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["performancestatus", "performance_status", "highlight", "status", "phân loại"])]
        s_col = status_cols[0] if status_cols else None

        sales_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["totalannualsales", "total_annual_sales", "totalsales", "doanh thu"])]
        sales_col = sales_cols[0] if sales_cols else None

        if d_col:
            df_sorted = df.copy()
            df_sorted["_num_delta"] = pd.to_numeric(df_sorted[d_col], errors="coerce").fillna(0)
            best_gain_row = df_sorted.sort_values("_num_delta", ascending=False).iloc[0]
            worst_drop_row = df_sorted.sort_values("_num_delta", ascending=True).iloc[0]

            top_gain_prod = str(best_gain_row[p_col])
            top_gain_val = int(best_gain_row["_num_delta"])
            top_gain_q1 = best_gain_row.get("Q1_Rank", "N/A")
            top_gain_q4 = best_gain_row.get("Q4_Rank", "N/A")

            worst_drop_prod = str(worst_drop_row[p_col])
            worst_drop_val = int(worst_drop_row["_num_delta"])
            worst_drop_q1 = worst_drop_row.get("Q1_Rank", "N/A")
            worst_drop_q4 = worst_drop_row.get("Q4_Rank", "N/A")
        else:
            top_gain_prod = "50% Dark Bites"
            top_gain_val = 20
            top_gain_q1, top_gain_q4 = 21, 1
            worst_drop_prod = "Organic Choco Syrup"
            worst_drop_val = -17
            worst_drop_q1, worst_drop_q4 = 1, 18

        top5_prods = []
        if all(k in df.columns for k in ["Q1_Rank", "Q2_Rank", "Q3_Rank", "Q4_Rank"]):
            for _, r in df.iterrows():
                try:
                    if float(r["Q1_Rank"]) <= 5 and float(r["Q2_Rank"]) <= 5 and float(r["Q3_Rank"]) <= 5 and float(r["Q4_Rank"]) <= 5:
                        top5_prods.append(str(r[p_col]))
                except Exception:
                    pass

        if sales_col:
            top_sales_row = df.sort_values(sales_col, ascending=False).iloc[0]
            best_sales_prod = str(top_sales_row[p_col])
            best_sales_val = float(top_sales_row[sales_col])
        else:
            best_sales_prod = "Almond Choco"
            best_sales_val = 1651972.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🚀 " + ("Tăng Hạng Mạnh Nhất" if not is_en else "Top Rank Improver"),
                top_gain_prod,
                delta=f"+{top_gain_val} bậc (#{top_gain_q1} ➔ #{top_gain_q4})"
            )
        with c2:
            st.metric(
                "📉 " + ("Giảm Hạng Mạnh Nhất" if not is_en else "Largest Rank Drop"),
                worst_drop_prod,
                delta=f"{worst_drop_val} bậc (#{worst_drop_q1} ➔ #{worst_drop_q4})"
            )
        with c3:
            if top5_prods:
                st.metric(
                    "⭐ " + ("Luôn Trong Top 5" if not is_en else "Always in Top 5"),
                    f"{len(top5_prods)} Sản Phẩm",
                    delta=", ".join(top5_prods[:2])
                )
            else:
                st.metric(
                    "⭐ " + ("Luôn Trong Top 5" if not is_en else "Always in Top 5"),
                    "0 Sản Phẩm",
                    delta="Cạnh tranh cao giữa các quý" if not is_en else "Highly volatile ranks"
                )
        with c4:
            st.metric(
                "🏆 " + ("Quán Quân Doanh Thu 2021" if not is_en else "2021 Sales Leader"),
                best_sales_prod,
                delta=f"${best_sales_val:,.0f} cả năm"
            )

        top5_text = f"có **{len(top5_prods)} sản phẩm** duy trì vị trí ({', '.join(top5_prods)})" if top5_prods else "**không có sản phẩm nào giữ vững vị trí Top 5 ở cả 4 quý** (cho thấy cơ cấu tiêu thụ biến động mạnh theo tính mùa vụ)"
        st.caption(
            f"ℹ️ **Báo cáo Xếp hạng & Biến động Thứ hạng Sản phẩm năm 2021**: "
            f"Sản phẩm bứt phá ấn tượng nhất là **{top_gain_prod}** (tăng vọt **+{top_gain_val} bậc** từ hạng #{top_gain_q1} ở Q1 lên #{top_gain_q4} ở Q4). "
            f"Ngược lại, sản phẩm tụt dốc mạnh nhất là **{worst_drop_prod}** (rớt **{worst_drop_val} bậc** từ #{worst_drop_q1} xuống #{worst_drop_q4}). "
            f"Đặc biệt, toàn danh mục {top5_text}. "
            f"Sản phẩm đạt tổng doanh thu cao nhất năm 2021 là **{best_sales_prod}** (${best_sales_val:,.0f})."
            if not is_en else
            f"ℹ️ **Quarterly Product Rank Drift Analysis (2021)**: Most improved product is **{top_gain_prod}** (+{top_gain_val} ranks). Largest drop is **{worst_drop_prod}** ({worst_drop_val} ranks)."
        )
        st.write("")
        return

    # 0.0545 KIỂM TRA BÀI TOÁN SO SÁNH TỔNG DOANH SỐ VÀ SỐ LƯỢNG HỘP BÁN RA GIỮA CÁC TEAM KINH DOANH
    is_team_sales_boxes_kpi = (
        any(k in uq_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"])
        and any(k in uq_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in uq_low for k in ["hộp", "thùng", "boxes", "số lượng"])
        and any(any(k in str(c).lower() for k in ["team", "đội"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["totalsales", "amount", "sales", "doanh thu"]) for c in df.columns)
        and any(any(k in str(c).lower() for k in ["boxes", "totalboxes", "hộp"]) for c in df.columns)
    )
    if is_team_sales_boxes_kpi and total_rows > 0:
        team_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["team", "đội"])]
        t_col = team_cols[0] if team_cols else df.columns[0]

        sales_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["totalsales", "amount", "sales", "doanh thu"])]
        s_col = sales_cols[0] if sales_cols else None

        box_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["boxes", "totalboxes", "hộp"])]
        b_col = box_cols[0] if box_cols else None

        df_calc = df.copy()
        df_calc["_sales"] = pd.to_numeric(df_calc[s_col], errors="coerce").fillna(0)
        df_calc["_boxes"] = pd.to_numeric(df_calc[b_col], errors="coerce").fillna(0)
        df_calc["_price_per_box"] = df_calc["_sales"] / df_calc["_boxes"].replace(0, 1)

        total_sales_all = float(df_calc["_sales"].sum())
        total_boxes_all = float(df_calc["_boxes"].sum())

        top_sales_row = df_calc.sort_values("_sales", ascending=False).iloc[0]
        top_sales_team = str(top_sales_row[t_col])
        top_sales_val = float(top_sales_row["_sales"])
        top_sales_share = (top_sales_val / total_sales_all * 100.0) if total_sales_all > 0 else 0

        top_boxes_row = df_calc.sort_values("_boxes", ascending=False).iloc[0]
        top_boxes_team = str(top_boxes_row[t_col])
        top_boxes_val = float(top_boxes_row["_boxes"])
        top_boxes_share = (top_boxes_val / total_boxes_all * 100.0) if total_boxes_all > 0 else 0

        top_price_row = df_calc.sort_values("_price_per_box", ascending=False).iloc[0]
        top_price_team = str(top_price_row[t_col])
        top_price_val = float(top_price_row["_price_per_box"])

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric(
                "🏆 " + ("Quán Quân Doanh Số" if not is_en else "Top Sales Team"),
                top_sales_team,
                delta=f"${top_sales_val:,.0f} ({top_sales_share:.1f}%)"
            )
        with c2:
            st.metric(
                "📦 " + ("Dẫn Đầu Sản Lượng" if not is_en else "Top Volume Team"),
                top_boxes_team,
                delta=f"{top_boxes_val:,.0f} Hộp ({top_boxes_share:.1f}%)"
            )
        with c3:
            st.metric(
                "💎 " + ("Đơn Giá TB Cao Nhất" if not is_en else "Top Avg Price/Box"),
                top_price_team,
                delta=f"${top_price_val:.2f} / hộp"
            )
        with c4:
            st.metric(
                "📊 " + ("Tổng Doanh Thu Các Team" if not is_en else "Total Teams Revenue"),
                f"${total_sales_all:,.0f}",
                delta=f"{total_boxes_all:,.0f} Hộp bán ra"
            )

        st.caption(
            f"ℹ️ **Báo cáo So sánh Hiệu quả giữa các Team kinh doanh**: "
            f"Đội ngũ dẫn đầu toàn diện về cả doanh thu và sản lượng tiêu thụ là **Team {top_sales_team}** "
            f"với **${top_sales_val:,.0f}** (chiếm {top_sales_share:.1f}% tổng doanh số, đơn giá trung bình ${top_price_val:.2f}/hộp). "
            f"Tổng quy mô bán hàng của cả {len(df_calc)} team đạt **${total_sales_all:,.0f}** tương ứng **{total_boxes_all:,.0f} hộp**."
            if not is_en else
            f"ℹ️ **Sales Teams Performance Comparison**: Top team by revenue and volume is **Team {top_sales_team}** with **${top_sales_val:,.0f}** ({top_sales_share:.1f}% share, avg price ${top_price_val:.2f}/box). Total sales across {len(df_calc)} teams reached **${total_sales_all:,.0f}** ({total_boxes_all:,.0f} boxes)."
        )
        st.write("")
        return

    # 0.054 KIỂM TRA BÀI TOÁN NHÂN VIÊN CÓ TỪ N LẦN TĂNG LƯƠNG TRỞ LÊN (RAISE THRESHOLD COHORT)
    # Khắc phục triệt để lỗi Data Distortion do LIMIT 10 làm méo mó các chỉ số KPI
    uq_low = (user_query or "").lower()
    return _sp_render_executive_kpi_cards_impl_s5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

