from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s5(*, active_measures=None, c=None, chart_title=None, color_col=None, dept_col=None, diff_col=None, diff_val=None, eff_cols=None, female_emp_cols=None, fig=None, has_non_pct_eff=None, has_pct_eff=None, has_stddev_sal=None, is_box_focus=None, is_en=None, is_margin_focus=None, is_pure_pct_only=None, is_time_series_data=None, k=None, label_name=None, m=None, male_emp_cols=None, max_display=None, measure_cols=None, mgr_name_col=None, monetary_pnl_cols=None, non_pct_cols=None, payroll_cands_meas=None, pct_cols=None, plot_df=None, r=None, s_val=None, sal_meas=None, spread_meas=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_avg_salary=None, user_asked_efficiency=None, user_asked_payroll=None, user_asked_pct=None, user_asked_pnl=None, user_asked_salary=None, user_asked_spread=None, user_asked_stddev=None, user_query=None, v=None, x=None, **_extra):
    if male_emp_cols and female_emp_cols and not is_pure_pct_only:
        active_measures = [male_emp_cols[0], female_emp_cols[0]]
        chart_title = f"Quy mô & Cơ cấu Giới tính theo {format_col_title(label_name)} (Stacked Bar)"
    elif user_asked_pnl and len(monetary_pnl_cols) >= 2:
        is_rev_cost_focus = (
            any(k in uq_low for k in ["số tiền", "doanh thu", "doanh số", "sales", "revenue", "amount", "tiền"])
            and any(k in uq_low for k in ["chi phí", "cost", "giá vốn", "cogs"])
            and not any(k in uq_low for k in ["lợi nhuận", "lãi", "profit", "net profit", "ròng"])
        )
        rev_c = [c for c in monetary_pnl_cols if any(k in c.lower() for k in ["doanh thu", "sales", "revenue", "totalsales", "amount", "tiền"])]
        cost_c = [c for c in monetary_pnl_cols if any(k in c.lower() for k in ["chi phí", "cost", "giá vốn", "cogs", "totalcost"])]
        if is_rev_cost_focus and rev_c and cost_c:
            active_measures = [rev_c[0], cost_c[0]]
            chart_title = f"So Sánh Doanh Thu & Chi Phí theo {format_col_title(label_name)} (Grouped Bar)"
        else:
            active_measures = monetary_pnl_cols
            has_rev = any(any(k in c.lower() for k in ["doanh thu", "sales", "revenue", "totalsales", "amount", "tiền"]) for c in active_measures)
            has_cost = any(any(k in c.lower() for k in ["chi phí", "cost", "giá vốn", "cogs", "totalcost"]) for c in active_measures)
            has_prof = any(any(k in c.lower() for k in ["lợi nhuận", "profit", "lãi"]) for c in active_measures)
            if has_rev and has_cost and has_prof:
                chart_title = f"Báo Cáo Doanh Thu - Chi Phí - Lợi Nhuận theo {format_col_title(label_name)} (Grouped Bar)"
            elif has_rev and has_cost:
                chart_title = f"So Sánh Doanh Thu & Chi Phí theo {format_col_title(label_name)} (Grouped Bar)"
            else:
                chart_title = f"Báo Cáo Tài Chính P&L theo {format_col_title(label_name)} (Grouped Bar)"
    elif user_asked_efficiency and eff_cols:
        if is_margin_focus and has_pct_eff:
            active_measures = [has_pct_eff[0]]
            chart_title = f"{format_col_title(has_pct_eff[0])} theo {format_col_title(label_name)}"
        elif is_box_focus and has_non_pct_eff:
            active_measures = [has_non_pct_eff[0]]
            chart_title = f"{format_col_title(has_non_pct_eff[0])} theo {format_col_title(label_name)}"
        else:
            active_measures = [eff_cols[0]]
            chart_title = f"{format_col_title(eff_cols[0])} theo {format_col_title(label_name)}"
    elif user_asked_stddev and has_stddev_sal:
        has_avg_sal = [c for c in sal_meas if any(k in c.lower() for k in ["avg", "trung bình"])]
        if has_avg_sal:
            active_measures = [has_avg_sal[0], has_stddev_sal[0]]
            chart_title = f"So Sánh Lương Trung Bình vs Độ Lệch Chuẩn Lương theo {format_col_title(label_name)} (Grouped Bar)"
        else:
            active_measures = [has_stddev_sal[0]]
            chart_title = f"Độ Lệch Chuẩn Lương ($) theo {format_col_title(label_name)}"
    elif user_asked_spread and spread_meas:
        active_measures = [spread_meas[0]]
        chart_title = f"Chênh Lệch Lương ($) theo {format_col_title(label_name)}"
    elif user_asked_salary and sal_meas:
        has_male_sal = [c for c in sal_meas if any(k in c.lower() for k in ["male", "nam"]) and not any(k in c.lower() for k in ["female", "nu", "nữ"])]
        has_female_sal = [c for c in sal_meas if any(k in c.lower() for k in ["female", "nu", "nữ"])]
        has_mgr_sal = [c for c in sal_meas if any(k in c.lower() for k in ["managersalary", "manager_salary", "quản lý", "trưởng phòng"])]
        has_sub_sal = [c for c in sal_meas if any(k in c.lower() for k in ["subordinate", "cấp dưới"])]
        has_senior_sal = [c for c in sal_meas if any(k in c.lower() for k in ["senior", "ky_cuu", "kỳ cựu", "lâu năm"])]
        has_newhire_sal = [c for c in sal_meas if any(k in c.lower() for k in ["newhire", "new_hire", "moi_vao", "mới vào", "mới", "newbie"])]

        has_init_sal = [c for c in sal_meas if any(k in c.lower() for k in ["initial", "khởi điểm", "đầu tiên", "starting", "first"])]
        has_curr_sal = [c for c in sal_meas if any(k in c.lower() for k in ["current", "hiện tại", "bây giờ"])]
        has_title_avg_sal = [c for c in sal_meas if any(k in c.lower() for k in ["titleavg", "title_avg", "chức danh"])]

        if has_curr_sal and has_title_avg_sal:
            active_measures = [has_curr_sal[0], has_title_avg_sal[0]]
            chart_title = f"So Sánh Lương Hiện Tại vs Lương TB Chức Danh theo {format_col_title(label_name)} (Grouped Bar)"
        elif has_init_sal and has_curr_sal:
            active_measures = [has_init_sal[0], has_curr_sal[0]]
            chart_title = f"So Sánh Lương Khởi Điểm vs Lương Hiện Tại theo {format_col_title(label_name)} (Grouped Bar)"
        elif has_male_sal and has_female_sal:
            active_measures = [has_male_sal[0], has_female_sal[0]]
            chart_title = f"So Sánh Mức Lương Trung Bình Nam vs Nữ theo {format_col_title(label_name)} (Grouped Bar)"
        elif has_mgr_sal and has_sub_sal:
            active_measures = [has_mgr_sal[0], has_sub_sal[0]]
            is_avg_sub = any("avg" in c.lower() for c in has_sub_sal)
            sub_name = "Lương TB Cấp Dưới" if is_avg_sub else "Lương Cấp Dưới Cao Nhất"
            chart_title = f"So Sánh Lương Quản Lý vs {sub_name} theo {format_col_title(label_name)} (Grouped Bar)"
        elif has_senior_sal and has_newhire_sal:
            active_measures = [has_senior_sal[0], has_newhire_sal[0]]
            m_sen_y = re.search(r"(?:kỳ cựu|thâm niên|trên|hơn|>)\s*(\d+(?:\.\d+)?)\s*năm", uq_low)
            sen_yr_str = f">{m_sen_y.group(1)} năm" if m_sen_y else ">5 năm"
            m_new_y = re.search(r"(?:mới|dưới|ít hơn|<)\s*(\d+(?:\.\d+)?)\s*năm", uq_low)
            new_yr_str = f"<{m_new_y.group(1)} năm" if m_new_y else "<2 năm"
            chart_title = f"So Sánh Lương TB Kỳ Cựu ({sen_yr_str}) vs Mới Vào ({new_yr_str}) theo {format_col_title(label_name)} (Grouped Bar)"
        elif any(k in uq_low for k in ["so sánh", "đối chiếu", "compare", "vs"]) and len(sal_meas) >= 2:
            active_measures = sal_meas[:2]
            chart_title = f"So Sánh ({', '.join([format_col_title(c) for c in active_measures])}) theo {format_col_title(label_name)} (Grouped Bar)"
        else:
            avg_sal_c = [c for c in sal_meas if any(k in c.lower() for k in ["avg", "trung bình"])]
            max_sal_c = [c for c in sal_meas if any(k in c.lower() for k in ["max", "cao nhất", "trần"])]
            min_sal_c = [c for c in sal_meas if any(k in c.lower() for k in ["min", "thấp nhất", "sàn"])]
            if avg_sal_c and max_sal_c and min_sal_c and (is_time_series_data or any(k in uq_low for k in ["cao nhất và thấp nhất", "cao nhất", "thấp nhất", "biên độ", "chênh lệch"])):
                active_measures = [avg_sal_c[0], max_sal_c[0], min_sal_c[0]]
                chart_title = f"Đối Chiếu Dải Lương ({', '.join([format_col_title(c) for c in active_measures])}) theo {format_col_title(label_name)}"
            else:
                if user_asked_payroll and payroll_cands_meas:
                    chosen_sal = payroll_cands_meas[0]
                elif user_asked_avg_salary and avg_sal_c:
                    chosen_sal = avg_sal_c[0]
                elif payroll_cands_meas:
                    chosen_sal = payroll_cands_meas[0]
                elif avg_sal_c:
                    chosen_sal = avg_sal_c[0]
                else:
                    chosen_sal = sal_meas[0]
                active_measures = [chosen_sal]
                chart_title = f"{format_col_title(chosen_sal)} theo {format_col_title(label_name)}"
    elif pct_cols and (user_asked_pct or not non_pct_cols):
        # Ưu tiên nếu có cột đo lường tỷ lệ nghiệp vụ cụ thể (như PromotionRate / Tỷ Lệ Thăng Chức)
        prom_cands = [c for c in pct_cols if any(k in c.lower() for k in ["promotion", "thăng chức", "promoted", "doichucdanh", "chucdanh"])]
        growth_cands = [c for c in pct_cols if any(k in c.lower() for k in ["growth", "tăng trưởng"])]
        margin_cands = [c for c in pct_cols if any(k in c.lower() for k in ["margin", "tỷ suất", "tỉ suất"])]
        
        if prom_cands and (any(k in uq_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "promotion", "promoted"]) or len(pct_cols) > 1):
            active_measures = [prom_cands[0]]
            chart_title = clean_chart_title(f"So Sánh Tỷ Lệ Thăng Chức (%) theo {format_col_title(label_name)}")
        elif margin_cands and any(k in uq_low for k in ["margin", "tỷ suất", "tỉ suất", "lợi nhuận"]):
            active_measures = [margin_cands[0]]
            chart_title = clean_chart_title(f"{format_col_title(margin_cands[0])} theo {format_col_title(label_name)}")
        elif growth_cands and any(k in uq_low for k in ["growth", "tăng trưởng", "mức tăng"]):
            active_measures = [growth_cands[0]]
            chart_title = clean_chart_title(f"{format_col_title(growth_cands[0])} theo {format_col_title(label_name)}")
        else:
            active_measures = pct_cols
            pct_labels = [format_col_title(c) for c in pct_cols]
            chart_title = clean_chart_title(f"Tỷ Lệ ({', '.join(pct_labels)}) theo {format_col_title(label_name)}")
    elif non_pct_cols:
        bar_non_pct_cols = [
            c for c in non_pct_cols
            if not (
                any(k in str(c).lower() for k in ["chenh_lech", "chenhlech", "chênh lệch", "diff", "spread", "gap"])
                and pd.to_numeric(plot_df[c], errors="coerce").dropna().nunique() <= 1
            )
        ] or non_pct_cols
        if len(bar_non_pct_cols) >= 2:
            active_measures = bar_non_pct_cols
            meas_labels = [format_col_title(c) for c in bar_non_pct_cols]
            chart_title = clean_chart_title(f"So Sánh ({', '.join(meas_labels)}) theo {format_col_title(label_name)} (Grouped Bar)")
        else:
            active_measures = bar_non_pct_cols
            chart_title = clean_chart_title(f"{format_col_title(bar_non_pct_cols[0])} theo {format_col_title(label_name)}")
    elif pct_cols:
        prom_cands = [c for c in pct_cols if any(k in c.lower() for k in ["promotion", "thăng chức", "promoted", "doichucdanh", "chucdanh"])]
        if prom_cands and (any(k in uq_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "promotion", "promoted"]) or len(pct_cols) > 1):
            active_measures = [prom_cands[0]]
            chart_title = clean_chart_title(f"So Sánh Tỷ Lệ Thăng Chức (%) theo {format_col_title(label_name)}")
        else:
            active_measures = pct_cols
            pct_labels = [format_col_title(c) for c in pct_cols]
            chart_title = clean_chart_title(f"Tỷ Lệ ({', '.join(pct_labels)}) theo {format_col_title(label_name)}")
    else:
        active_measures = measure_cols
        meas_labels = [format_col_title(c) for c in measure_cols]
        chart_title = clean_chart_title(f"So Sánh Các Chỉ Số ({', '.join(meas_labels)}) theo {format_col_title(label_name)}")

    # Kiểm tra độ tương thích về thang đo (tránh vẽ lương 150,000 chung trục với số lần 18)
    if len(active_measures) >= 2:
        numeric_ms = [m for m in active_measures if pd.api.types.is_numeric_dtype(plot_df[m])]
        has_mgr_sal = [c for c in numeric_ms if any(k in c.lower() for k in ["managersalary", "manager_salary"])]
        has_sub_sal = [c for c in numeric_ms if any(k in c.lower() for k in ["maxsubordinatesalary", "max_subordinate_salary", "subordinatesalary", "subordinate_salary"])]
        has_india_sales = [c for c in numeric_ms if any(k in c.lower() for k in ["indiasales", "india_sales"])]
        has_usa_sales = [c for c in numeric_ms if any(k in c.lower() for k in ["usasales", "usa_sales"])]

        if has_mgr_sal and has_sub_sal:
            active_measures = [has_mgr_sal[0], has_sub_sal[0]]
            chart_title = f"So Sánh Lương Quản Lý vs Lương Cấp Dưới Cao Nhất theo {format_col_title(label_name)} (Grouped Bar)"
        elif has_india_sales and has_usa_sales:
            active_measures = [has_india_sales[0], has_usa_sales[0]]
            chart_title = f"So Sánh Doanh Số Thị Trường Ấn Độ vs Mỹ theo {format_col_title(label_name)} (Grouped Bar)"
        else:
            max_vals = [float(plot_df[m].abs().max()) for m in numeric_ms if float(plot_df[m].abs().max()) > 0]
            if len(max_vals) >= 2 and (max(max_vals) / min(max_vals)) > 20 and not user_asked_pnl:
                if user_asked_payroll and any(c in numeric_ms for c in payroll_cands_meas):
                    primary_m = [c for c in numeric_ms if c in payroll_cands_meas][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif user_asked_efficiency and any(c in numeric_ms for c in eff_cols):
                    # Khi hỏi hiệu quả, ưu tiên chọn chỉ số hiệu quả (AvgOrderValue, ProfitMargin, ProfitPerBox...) thay vì rơi về TotalSales
                    candidate_effs = [c for c in eff_cols if c in numeric_ms]
                    if any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]) and any(any(k in c.lower() for k in ["margin", "tỷ suất", "tỉ suất"]) for c in candidate_effs):
                        primary_m = [c for c in candidate_effs if any(k in c.lower() for k in ["margin", "tỷ suất", "tỉ suất"])][0]
                    elif any(k in uq_low for k in ["mỗi hộp", "per box", "hộp", "đơn giá"]) and any(any(k in c.lower() for k in ["perbox", "per_box", "avgprice"]) for c in candidate_effs):
                        primary_m = [c for c in candidate_effs if any(k in c.lower() for k in ["perbox", "per_box", "avgprice"])][0]
                    else:
                        primary_m = candidate_effs[0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(k in uq_low for k in ["tăng trưởng", "tốc độ", "mức tăng"]) and any(any(k in c.lower() for k in ["headcountgrowthratepct", "headcount_growth_rate", "growthratepct"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["headcountgrowthratepct", "headcount_growth_rate", "growthratepct"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(k in uq_low for k in ["tăng trưởng", "tốc độ", "mức tăng", "tăng lương trung bình", "mỗi năm"]) and any(any(k in c.lower() for k in ["avgannualsalarygrowth", "annualgrowth", "growth"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["avgannualsalarygrowth", "annualgrowth", "growth"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(k in uq_low for k in ["tăng lương", "lần tăng", "số lần", "được tăng"]) and any(any(k in c.lower() for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "số lần", "lần tăng"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "số lần", "lần tăng"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(any(k in c.lower() for k in ["salarydeficit", "salary_deficit", "salarysurplus", "salary_surplus", "salarybelowavg"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["salarydeficit", "salary_deficit", "salarysurplus", "salary_surplus", "salarybelowavg"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(k in uq_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa"]) and any(any(k in c.lower() for k in ["salaryspread", "salary_spread", "spread", "chênh lệch"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["salaryspread", "salary_spread", "spread", "chênh lệch"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif (any(k in uq_low for k in ["mức lương", "lương", "salary"]) and any(k in uq_low for k in ["top", "cao nhất", "top 10%", "top %"])) and any(any(k in c.lower() for k in ["salary", "currentsalary", "lương"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["salary", "currentsalary", "lương"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                elif any(k in uq_low for k in ["thâm niên", "tenure", "years of service", "cống hiến", "gắn bó"]) and any(any(k in c.lower() for k in ["yearsofservice", "years_of_service", "avgyears", "tenure"]) for c in numeric_ms):
                    primary_m = [c for c in numeric_ms if any(k in c.lower() for k in ["yearsofservice", "years_of_service", "avgyears", "tenure"])][0]
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"
                else:
                    # Chênh lệch trên 20 lần: Ưu tiên cột có độ lệch chuẩn và giá trị lớn nhất (ví dụ CurrentSalary)
                    primary_m = max(numeric_ms, key=lambda m: (float(plot_df[m].std() or 0), float(plot_df[m].max() or 0)))
                    active_measures = [primary_m]
                    chart_title = f"{format_col_title(primary_m)} theo {format_col_title(label_name)}"


    if total_rows > 30:
        default_val = min(15, total_rows)
        max_display = st.slider(
            f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng kết quả: {total_rows:,} dòng)",
            min_value=min(10, total_rows),
            max_value=total_rows,
            value=default_val,
            step=5 if total_rows <= 100 else 10,
            key=f"bar_limit_{turn_id}"
        )
        plot_df = plot_df.head(max_display)

    category_order = list(dict.fromkeys(plot_df[label_name].tolist()))

    # Kiểm tra xem có phải bài toán Tỷ lệ thành phần / Cơ cấu 100% không
    is_composition_100 = False
    pct_cols_active = [c for c in active_measures if any(k in c.lower() for k in ["pct", "percent", "rate", "tỷ lệ", "%"])]
    if len(pct_cols_active) >= 2 and not any(any(k in c.lower() for k in ["promotion", "thăng chức", "promoted", "salary", "lương", "growth", "tăng trưởng", "margin", "tỷ suất"]) for c in pct_cols_active):
        try:
            row_sums = plot_df[pct_cols_active].sum(axis=1)
            if not row_sums.empty and (row_sums - 100.0).abs().max() <= 3.0:
                is_composition_100 = True
        except Exception:
            pass
    if not is_composition_100 and any("malepct" in c.lower() for c in active_measures) and any("femalepct" in c.lower() for c in active_measures):
        is_composition_100 = True

    # Tùy chỉnh màu sắc chuyên nghiệp cho các phân loại đặc thù (như Giới tính Nam / Nữ, Quản lý / Cấp dưới, P&L)
    color_map = {}
    for col in active_measures:
        cl = col.lower()
        if any(k in cl for k in ["female", "nu", "nữ", "women"]):
            color_map[col] = "#EC4899"  # Hồng/Cam san hô hiện đại cho Nữ
        elif any(k in cl for k in ["male", "nam", "men"]):
            color_map[col] = "#0068FF"  # Xanh Zalo Blue hiện đại cho Nam
        elif any(k in cl for k in ["managersalary", "manager_salary", "manager"]):
            color_map[col] = "#0068FF"  # Xanh Zalo Blue cho Quản lý
        elif any(k in cl for k in ["maxsubordinatesalary", "max_subordinate_salary", "subordinatesalary", "subordinateavgsalary", "subordinate_avg_salary", "avgsubordinatesalary", "subordinate", "cấp dưới"]):
            color_map[col] = "#10B981"  # Xanh lá ngọc cho Nhân viên cấp dưới (nổi bật hơn)
        elif any(k in cl for k in ["senior", "ky_cuu", "kỳ cựu", "lâu năm"]):
            color_map[col] = "#0068FF"  # Xanh Zalo Blue cho Kỳ cựu
        elif any(k in cl for k in ["newhire", "new_hire", "moi_vao", "mới vào", "mới"]):
            color_map[col] = "#10B981"  # Xanh lá ngọc cho Nhân viên mới
        elif any(k in cl for k in ["doanh thu", "sales", "revenue", "totalsales"]):
            color_map[col] = "#0068FF"  # Xanh Zalo Blue cho Doanh Thu
        elif any(k in cl for k in ["chi phí", "cost", "giá vốn", "cogs", "totalcost"]):
            color_map[col] = "#F59E0B"  # Cam Amber cho Chi Phí
        elif any(k in cl for k in ["lợi nhuận", "profit", "lãi"]):
            color_map[col] = "#10B981"  # Xanh Ngọc Emerald cho Lợi Nhuận

    is_salary_measure = any(
        any(k in c.lower() for k in ["salary", "lương", "luong", "pay", "income", "wage", "thu nhập", "budget", "quỹ", "cost", "tiền"])
        for c in active_measures
    ) or any(k in (user_query or "").lower() for k in ["lương", "salary", "thu nhập", "income", "pay"])

    is_gender_salary_comp = (
        len(active_measures) == 2 and
        is_salary_measure and
        any(any(k in c.lower() for k in ["female", "nu", "nữ"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["male", "nam"]) for c in active_measures)
    )

    is_mgr_sub_salary_comp = (
        len(active_measures) == 2 and
        any(any(k in c.lower() for k in ["manager", "quản lý"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["subordinate", "cấp dưới"]) for c in active_measures)
    )

    is_tenure_cohort_salary_comp = (
        len(active_measures) == 2 and
        any(any(k in c.lower() for k in ["senior", "ky_cuu", "kỳ cựu", "lâu năm"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["newhire", "new_hire", "moi_vao", "mới vào", "mới", "newbie"]) for c in active_measures)
    )

    is_stddev_salary_comp = (
        len(active_measures) == 2 and
        any(any(k in c.lower() for k in ["stddev", "salarystddev", "độ lệch chuẩn"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["avg", "currentavg", "trung bình"]) for c in active_measures)
    )

    is_pnl_comp = (
        len(active_measures) >= 2 and
        any(any(k in c.lower() for k in ["doanh thu", "sales", "revenue", "totalsales", "amount", "tiền"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["chi phí", "cost", "giá vốn", "cogs", "totalcost"]) for c in active_measures)
    )

    is_employee_title_salary_comp = (
        len(active_measures) == 2 and
        any(any(k in c.lower() for k in ["current", "hiện tại", "salary", "lương"]) and not any(k in c.lower() for k in ["titleavg", "chức danh", "surplus", "vượt", "stddev", "chuẩn"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["titleavg", "title_avg", "chức danh"]) for c in active_measures)
    )

    is_headcount_salary_comp = (
        len(active_measures) == 2 and
        any(any(k in c.lower() for k in ["headcount", "totalemployees", "số lượng nhân sự", "nhân sự", "nhân viên", "employee"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["salary", "lương", "thu nhập"]) for c in active_measures)
    )

    is_headcount_stack = (
        len(active_measures) == 2 and
        not is_salary_measure and
        any(any(k in c.lower() for k in ["female", "nu", "nữ"]) for c in active_measures) and
        any(any(k in c.lower() for k in ["male", "nam"]) for c in active_measures) and
        not any(any(k in c.lower() for k in ["pct", "percent", "rate", "%"]) for c in active_measures)
    )

    is_compare_query = any(k in (user_query or "").lower() for k in ["so sánh", "đối chiếu", "compare", "vs"])
    barmode_val = "stack" if is_composition_100 else ("group" if is_compare_query else ("stack" if is_headcount_stack else "group"))
    return _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

