from server.analytics.anomaly._imports import *  # noqa: F401,F403

def scan_dashboard_anomalies_and_strategies(
    layer_id: str,
    data: Dict[str, Any],
    start_year: int,
    end_year: int,
    lang: str = "vi"
) -> Dict[str, Any]:
    """Bộ Quét & Hoạch Định Chiến Lược Toàn Diện Chuẩn Senior Lead Data Analyst:
    1. Quét chuỗi thời gian (suy giảm, đỉnh-đáy, đứt gãy tuyển dụng)
    2. Quét cơ cấu (lệch pha nhân lực, tập trung phòng ban)
    3. Quét đãi ngộ (bất bình đẳng thu nhập, ép lương)
    4. Quét định biên quản trị (quá tải span of control)
    5. Tổng hợp chẩn đoán nguyên nhân gốc rễ (Root Cause) & Tác động lượng hóa (Impact)
    6. Sinh kế hoạch hành động chiến lược 3 tầng sắc bén gắn chặt với số liệu thực tế.
    Hỗ trợ song ngữ Tiếng Việt & English.
    """
    is_en = (lang == "en")
    if start_year is None or end_year is None:
        time_label = "Full Dataset" if is_en else "Toàn bộ dữ liệu"
    elif is_en:
        time_label = f"Year {start_year}" if start_year == end_year else f"Period {start_year} — {end_year}"
    else:
        time_label = f"Năm {start_year}" if start_year == end_year else f"Giai đoạn {start_year} — {end_year}"
    is_multi_year = (start_year is not None and end_year is not None and start_year != end_year)
    
    anomalies: List[Dict[str, Any]] = []
    lid_low = str(layer_id or "").lower()
    is_generic_layer = lid_low.startswith("generic") or lid_low.startswith("table_")
    unit_style = str(data.get("unit_style") or "").lower()

    def _fmt_dash_val(val: float, force_money: bool = False) -> str:
        if unit_style == "vnd":
            return f"{val:,.0f} đ"
        if unit_style == "usd" or force_money:
            return f"${val:,.0f}"
        return f"{val:,.0f}"

    is_sales_layer = (
        any(k in lid_low for k in ["sales", "northwind", "product", "geo", "people", "trend", "top_performer", "order", "customer", "supplier"])
        or isinstance(data.get("geo_df"), pd.DataFrame)
        or isinstance(data.get("category_df"), pd.DataFrame)
        or isinstance(data.get("team_df"), pd.DataFrame)
    )
    
    # -------------------------------------------------------------
    # 1. Quét Chuỗi Thời Gian (Trend Analysis)
    # -------------------------------------------------------------
    trend_df = data.get("trend_df") if isinstance(data.get("trend_df"), pd.DataFrame) else None
    if (trend_df is None or trend_df.empty) and isinstance(data.get("df"), pd.DataFrame) and not data["df"].empty:
        df_cols_l = [str(c).lower() for c in data["df"].columns]
        if any(k in df_cols_l for k in ["month", "yearmonth", "timeperiod"]):
            trend_df = data["df"]
    if trend_df is not None and not trend_df.empty:
        t_col = "TimePeriod" if "TimePeriod" in trend_df.columns else ("YearMonth" if "YearMonth" in trend_df.columns else ("Month" if "Month" in trend_df.columns else trend_df.columns[0]))
        v1_col = (
            "Metric1" if "Metric1" in trend_df.columns else (
                "Revenue" if "Revenue" in trend_df.columns else (
                    "MetricSum" if "MetricSum" in trend_df.columns else (
                        "Headcount" if "Headcount" in trend_df.columns else trend_df.columns[1]
                    )
                )
            )
        )
        is_rev_col = is_sales_layer or any(k in str(v1_col).lower() for k in ["rev", "amount", "sales", "doanh"])
        
        t_res = detect_time_series_inflections(trend_df, t_col, v1_col)
        if t_res.get("has_inflection"):
            drop_pct = abs(t_res['peak_to_trough_drop_pct'])
            severity = "CRITICAL 🚨" if drop_pct >= 50.0 else "WARNING ⚠️"
            peak_p_fmt = format_anomaly_label(t_res['peak_period'], t_col)
            trough_p_fmt = format_anomaly_label(t_res['trough_period'], t_col)
            
            if is_rev_col:
                pk_str = _fmt_dash_val(t_res['peak_val'], force_money=True)
                tr_str = _fmt_dash_val(t_res['trough_val'], force_money=True)
                sp_str = _fmt_dash_val(t_res['peak_val'] - t_res['trough_val'], force_money=True)
                if is_en:
                    anomalies.append({
                        "severity": severity,
                        "category": "Time Series & Commercial Cycle",
                        "title": f"Revenue Cycle Volatility: -{drop_pct:.1f}% pullback from peak to trough",
                        "metrics_summary": f"Revenue peaked at <b>{pk_str}</b> ({peak_p_fmt}) before pulling back to a trough of <b>{tr_str}</b> ({trough_p_fmt}), a <b>-{drop_pct:.1f}%</b> amplitude swing.",
                        "root_cause": "Post-peak seasonal demand cooldown combined with front-loaded distributor order batching during promotional campaigns.",
                        "quantified_impact": f"High monthly cashflow variance ({sp_str} spread) creates inventory buffer pressure and underutilized logistics capacity during off-peak periods.",
                        "raw": t_res,
                        "is_sales": True
                    })
                else:
                    anomalies.append({
                        "severity": severity,
                        "category": "Chuỗi Thời Gian & Chu Kỳ Doanh Số",
                        "title": f"Biến động chu kỳ doanh thu: Chênh lệch -{drop_pct:.1f}% từ đỉnh xuống đáy kỳ",
                        "metrics_summary": f"Doanh thu đạt đỉnh <b>{pk_str}</b> ({peak_p_fmt}) sau đó điều chỉnh về mức đáy <b>{tr_str}</b> ({trough_p_fmt}), tương ứng biên độ giảm <b>-{drop_pct:.1f}%</b>.",
                        "root_cause": "Hiệu ứng dồn đơn hàng đại lý (Front-loading) vào các chiến dịch cao điểm đầu năm, kéo theo nhịp chững lại tự nhiên của sức mua ở các tháng kế tiếp.",
                        "quantified_impact": f"Biên độ dao động dòng tiền tháng lên tới <b>{sp_str}</b>, gây áp lực lên kế hoạch dự trữ tồn kho và công suất chuỗi cung ứng.",
                        "raw": t_res,
                        "is_sales": True
                    })
            elif is_generic_layer:
                pk_str = _fmt_dash_val(t_res['peak_val'], force_money=(unit_style in ("vnd", "usd")))
                tr_str = _fmt_dash_val(t_res['trough_val'], force_money=(unit_style in ("vnd", "usd")))
                sp_str = _fmt_dash_val(t_res['peak_val'] - t_res['trough_val'], force_money=(unit_style in ("vnd", "usd")))
                if is_en:
                    anomalies.append({
                        "severity": severity,
                        "category": "Time Series & Activity Variance",
                        "title": f"Time-series swing: -{drop_pct:.1f}% from peak ({peak_p_fmt}) to trough ({trough_p_fmt})",
                        "metrics_summary": f"Peak activity reached <b>{pk_str}</b> ({peak_p_fmt}) before dropping to a low of <b>{tr_str}</b> ({trough_p_fmt}), a <b>-{drop_pct:.1f}%</b> swing.",
                        "root_cause": "Uneven demand or transaction volume distribution across days/periods in the active dataset.",
                        "quantified_impact": f"Peak-to-trough spread of <b>{sp_str}</b> indicates clear high/low periods worth examining by product or channel.",
                        "raw": t_res,
                        "is_sales": True
                    })
                else:
                    anomalies.append({
                        "severity": severity,
                        "category": "Chuỗi Thời Gian & Biến Động Giao Dịch",
                        "title": f"Biến động theo thời gian: giảm {drop_pct:.1f}% từ đỉnh ({peak_p_fmt}) xuống đáy ({trough_p_fmt})",
                        "metrics_summary": f"Mức cao nhất đạt <b>{pk_str}</b> ({peak_p_fmt}) và xuống thấp nhất ở <b>{tr_str}</b> ({trough_p_fmt}), chênh lệch <b>{sp_str}</b> (<b>-{drop_pct:.1f}%</b>).",
                        "root_cause": "Sức mua hoặc khối lượng giao dịch phân bổ chưa đều giữa các ngày/kỳ trong tập dữ liệu.",
                        "quantified_impact": f"Khoảng chênh đỉnh - đáy đạt <b>{sp_str}</b>, nên kiểm tra nhóm hàng và kênh đóng góp vào các ngày cao điểm/thấp điểm.",
                        "raw": t_res,
                        "is_sales": True
                    })
            else:
                if is_en:
                    anomalies.append({
                        "severity": severity,
                        "category": "Time Series & Hiring Trend",
                        "title": f"Hiring Cliff: -{drop_pct:.1f}% contraction from historical peak",
                        "metrics_summary": f"Hiring peaked at <b>{t_res['peak_val']:,.0f}</b> headcount ({peak_p_fmt}) then plunged down to a trough of <b>{t_res['trough_val']:,.0f}</b> ({trough_p_fmt}), representing a <b>-{drop_pct:.1f}%</b> decline.",
                        "root_cause": "The organization rapidly shifted from 'Hyper-growth Expansion' to 'Lean Operations & Productivity Consolidation'. However, multi-year excessive hiring freezes risk disrupting talent succession.",
                        "quantified_impact": f"Diminished influx of junior staff increases average employee age, elevating mid/senior talent shortage risks when natural retirements begin after {time_label}.",
                        "raw": t_res,
                        "is_sales": False
                    })
                else:
                    anomalies.append({
                        "severity": severity,
                        "category": "Chuỗi Thời Gian & Xu Hướng Tuyển Dụng",
                        "title": f"Đứt gãy tuyển dụng: Co hẹp {drop_pct:.1f}% từ đỉnh lịch sử",
                        "metrics_summary": f"Tuyển dụng đạt đỉnh <b>{t_res['peak_val']:,.0f}</b> nhân sự ({peak_p_fmt}) nhưng lao dốc liên tục xuống đáy <b>{t_res['trough_val']:,.0f}</b> nhân sự ({trough_p_fmt}), tương ứng mức giảm <b>-{drop_pct:.1f}%</b>.",
                        "root_cause": "Doanh nghiệp dịch chuyển mạnh mẽ từ giai đoạn 'Siêu mở rộng quy mô' (Hyper-growth) sang giai đoạn 'Tối ưu hóa năng suất & Vận hành tinh gọn'. Tuy nhiên, việc siết tuyển dụng quá sâu trong nhiều năm liên tiếp dẫn đến nguy cơ đứt gãy thế hệ kế thừa.",
                        "quantified_impact": f"Hụt giảm dòng nhân sự mới khiến độ tuổi bình quân tăng lên, gia tăng rủi ro thiếu hụt nhân lực trung/cao cấp khi làn sóng nghỉ hưu tự nhiên bắt đầu sau {time_label}.",
                        "raw": t_res,
                        "is_sales": False
                    })

    # -------------------------------------------------------------
    # 1b. Quét Phân Hóa Thị Trường, Đội Ngũ & Danh Mục Thương Mại (Sales Layers)
    # -------------------------------------------------------------
    if is_sales_layer:
        cat_src = data.get("category_df") if isinstance(data.get("category_df"), pd.DataFrame) else data.get("cat_df")
        if isinstance(cat_src, pd.DataFrame) and not cat_src.empty and "Category" in cat_src.columns:
            c_rev_col = "TotalRevenue" if "TotalRevenue" in cat_src.columns else ("Revenue" if "Revenue" in cat_src.columns else None)
            if c_rev_col:
                c_sorted = cat_src.sort_values(c_rev_col, ascending=False).reset_index(drop=True)
                c_tot = float(c_sorted[c_rev_col].sum())
                if c_tot > 0 and len(c_sorted) >= 2:
                    top_c = c_sorted.iloc[0]
                    bot_c = c_sorted.iloc[-1]
                    top_c_sh = float(top_c[c_rev_col]) / c_tot * 100.0
                    bot_c_sh = float(bot_c[c_rev_col]) / c_tot * 100.0
                    if top_c_sh >= 40.0:
                        if is_en:
                            anomalies.append({
                                "severity": "WARNING ⚠️",
                                "category": "Portfolio Concentration & Margin Mix",
                                "title": f"Category Dominance: '{top_c['Category']}' drives {top_c_sh:.1f}% of total revenue",
                                "metrics_summary": f"Core category <b>{top_c['Category']}</b> generates <b>${float(top_c[c_rev_col]):,.0f}</b> ({top_c_sh:.1f}% share) vs. <b>{bot_c['Category']}</b> at <b>${float(bot_c[c_rev_col]):,.0f}</b> ({bot_c_sh:.1f}% share).",
                                "root_cause": "Commercial distribution and repeat purchase velocity are heavily concentrated in core chocolate bars while secondary lines lack cross-selling attach rates.",
                                "quantified_impact": f"High portfolio reliance on '{top_c['Category']}'; cross-bundling '{bot_c['Category']}' can unlock an estimated +8–12% incremental basket value.",
                                "raw": {"top_cat": str(top_c["Category"]), "top_share": top_c_sh},
                                "is_sales": True,
                            })
                        else:
                            anomalies.append({
                                "severity": "WARNING ⚠️",
                                "category": "Cơ Cấu Danh Mục & Tỷ Trọng Sản Phẩm",
                                "title": f"Tập trung danh mục cao: Nhóm '{top_c['Category']}' chiếm {top_c_sh:.1f}% tổng doanh thu",
                                "metrics_summary": f"Danh mục chủ lực <b>{top_c['Category']}</b> đạt <b>${float(top_c[c_rev_col]):,.0f}</b> ({top_c_sh:.1f}% tỷ trọng), gấp {float(top_c[c_rev_col])/max(1.0, float(bot_c[c_rev_col])):.2f} lần nhóm <b>{bot_c['Category']}</b> (<b>${float(bot_c[c_rev_col]):,.0f}</b> • {bot_c_sh:.1f}%).",
                                "root_cause": "Độ phủ kệ hàng và tần suất đặt lặp lại của đại lý tập trung mạnh vào dòng chủ lực, trong khi nhóm sản phẩm bổ trợ chưa được gắn vào gói Combo chuẩn.",
                                "quantified_impact": f"Rủi ro phụ thuộc đơn ngành hàng; nếu tích hợp bán chéo '{bot_c['Category']}' cùng '{top_c['Category']}' có thể mở khóa thêm 8–12% giá trị giỏ hàng (AOV).",
                                "raw": {"top_cat": str(top_c["Category"]), "top_share": top_c_sh},
                                "is_sales": True,
                            })

        geo_src = data.get("geo_df") if isinstance(data.get("geo_df"), pd.DataFrame) else (data.get("df") if isinstance(data.get("df"), pd.DataFrame) and "Geo" in data["df"].columns else None)
        if isinstance(geo_src, pd.DataFrame) and not geo_src.empty and len(geo_src) >= 2 and "Geo" in geo_src.columns:
            g_rev_col = "TotalRevenue" if "TotalRevenue" in geo_src.columns else ("Revenue" if "Revenue" in geo_src.columns else None)
            if g_rev_col:
                g_sorted = geo_src.sort_values(g_rev_col, ascending=False).reset_index(drop=True)
                g_mean = float(g_sorted[g_rev_col].mean())
                top_g = g_sorted.iloc[0]
                bot_g = g_sorted.iloc[-1]
                gap_g = float(top_g[g_rev_col]) - float(bot_g[g_rev_col])
                bot_vs_mean = ((float(bot_g[g_rev_col]) - g_mean) / max(1.0, g_mean)) * 100.0
                if is_en:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Regional Market Variance",
                        "title": f"Market Gap: ${gap_g:,.0f} spread between #1 {top_g['Geo']} and {bot_g['Geo']}",
                        "metrics_summary": f"Leading market <b>{top_g['Geo']}</b> reached <b>${float(top_g[g_rev_col]):,.0f}</b> while <b>{bot_g['Geo']}</b> recorded <b>${float(bot_g[g_rev_col]):,.0f}</b> ({bot_vs_mean:+.1f}% vs. company benchmark ${g_mean:,.0f}).",
                        "root_cause": "Differences in B2B distributor reorder frequency and average box volume per shipment across regional territories.",
                        "quantified_impact": f"Lifting under-benchmark markets to the company mean (${g_mean:,.0f}) unlocks immediate regional revenue upside.",
                        "raw": {"top_geo": str(top_g["Geo"]), "bot_geo": str(bot_g["Geo"]), "gap": gap_g},
                        "is_sales": True,
                    })
                else:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Phân Hóa Thị Trường & Vùng Địa Lý",
                        "title": f"Độ lệch thị trường quốc tế: Chênh lệch ${gap_g:,.0f} giữa Top #1 {top_g['Geo']} và {bot_g['Geo']}",
                        "metrics_summary": f"Thị trường dẫn đầu <b>{top_g['Geo']}</b> đạt <b>${float(top_g[g_rev_col]):,.0f}</b> trong khi <b>{bot_g['Geo']}</b> ghi nhận <b>${float(bot_g[g_rev_col]):,.0f}</b> ({bot_vs_mean:+.1f}% so với chuẩn bình quân công ty <b>${g_mean:,.0f}</b>).",
                        "root_cause": "Sự khác biệt về tần suất đặt hàng lặp lại của nhà phân phối B2B và quy mô số hộp bình quân trên mỗi chuyến hàng giữa các vùng.",
                        "quantified_impact": f"Nếu nâng các thị trường dưới chuẩn tiệm cận mức bình quân công ty (<b>${g_mean:,.0f}</b>), doanh nghiệp sẽ thu hẹp ngay khoảng hụt <b>${gap_g:,.0f}</b>.",
                        "raw": {"top_geo": str(top_g["Geo"]), "bot_geo": str(bot_g["Geo"]), "gap": gap_g},
                        "is_sales": True,
                    })

        if not anomalies and isinstance(data.get("anomalies"), list) and data["anomalies"]:
            for raw_a in data["anomalies"]:
                sev_raw = str(raw_a.get("severity", "WARNING"))
                sev_fmt = "CRITICAL 🚨" if "CRITICAL" in sev_raw else "WARNING ⚠️"
                anomalies.append({
                    "severity": sev_fmt,
                    "category": "Chẩn Đoán Thương Mại" if not is_en else "Commercial Diagnostics",
                    "title": raw_a.get("title", ""),
                    "metrics_summary": raw_a.get("metrics_summary", ""),
                    "root_cause": raw_a.get("root_cause", ""),
                    "quantified_impact": raw_a.get("quantified_impact", ""),
                    "raw": {},
                    "is_sales": True,
                })

    # -------------------------------------------------------------
    # 2. Quét Cơ Cấu Phòng Ban & Tỷ Trọng Nhân Sự (Structural Imbalance)
    # -------------------------------------------------------------
    dept_df = data.get("dept_df") if isinstance(data.get("dept_df"), pd.DataFrame) else data.get("df")
    if dept_df is not None and isinstance(dept_df, pd.DataFrame) and not dept_df.empty:
        d_cat_col = "Department" if "Department" in dept_df.columns else dept_df.columns[0]
        d_val_col = "Headcount" if "Headcount" in dept_df.columns else ("ActiveHeadcount" if "ActiveHeadcount" in dept_df.columns else None)
        
        if d_val_col:
            s_res = detect_structural_imbalance(dept_df, d_cat_col, d_val_col)
            if s_res.get("has_imbalance"):
                if is_en:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Org Structure & Staffing Allocation",
                        "title": f"Staffing Skew: Top 2 core units comprise {s_res['top2_share']:.1f}% of total workforce",
                        "metrics_summary": f"Divisions <b>{s_res['top2_names']}</b> account for <b>{s_res['top2_share']:.1f}%</b> of total headcount ({s_res['top2_val']:,.0f}/{s_res['total_val']:,.0f} staff), while governance/support units like <b>{s_res['bottom_names']}</b> represent under 6%.",
                        "root_cause": "Heavy concentration on engineering and production without proportional allocation in quality management (QA) and market commercialization.",
                        "quantified_impact": "Operational Bottleneck risk where high engineering output cannot be adequately absorbed or verified by QA and sales channels.",
                        "raw": s_res
                    })
                else:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Cơ Cấu Tổ Chức & Tỷ Trọng Nhân Sự",
                        "title": f"Lệch pha định biên: 2 khối lõi chiếm {s_res['top2_share']:.1f}% toàn công ty",
                        "metrics_summary": f"Khối <b>{s_res['top2_names']}</b> chiếm <b>{s_res['top2_share']:.1f}%</b> tổng nhân sự ({s_res['top2_val']:,.0f}/{s_res['total_val']:,.0f} người), trong khi các khối kiểm soát/vận hành như <b>{s_res['bottom_names']}</b> chỉ chiếm dưới 6%.",
                        "root_cause": "Mô hình sản xuất phụ thuộc nặng vào lao động thủ công và R&D tập trung, nhưng hệ thống quản trị chất lượng (QA) và tiếp thị chưa được đầu tư tương xứng với quy mô phát triển sản phẩm.",
                        "quantified_impact": "Nguy cơ 'Nghẽn cổ chai vận hành' (Operational Bottleneck) khi khối kỹ thuật/sản xuất tạo ra khối lượng lớn nhưng khối quản lý chất lượng và bán hàng không kịp hấp thụ.",
                        "raw": s_res
                    })

    # -------------------------------------------------------------
    # 3. Quét Bất Bình Đẳng Thu Nhập & Chênh Lệch Lương (Compensation Disparity)
    # -------------------------------------------------------------
    salary_df = data.get("salary_df") if isinstance(data.get("salary_df"), pd.DataFrame) else (dept_df if dept_df is not None and "AvgSalary" in dept_df.columns else None)
    if salary_df is not None and isinstance(salary_df, pd.DataFrame) and not salary_df.empty:
        sal_cat = "Department" if "Department" in salary_df.columns else ("Title" if "Title" in salary_df.columns else salary_df.columns[0])
        sal_val = "AvgSalary" if "AvgSalary" in salary_df.columns else ("avg_salary" if "avg_salary" in salary_df.columns else None)
        
        if sal_val:
            sal_res = detect_compensation_disparity(salary_df, sal_cat, sal_val)
            if sal_res.get("has_disparity"):
                if is_en:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Compensation & Payroll Governance",
                        "title": f"Pay Disparity: {sal_res['gap_ratio']:.2f}x wage gap across divisions",
                        "metrics_summary": f"Highest average salary at <b>{sal_res['highest_entity']} (${sal_res['highest_salary']:,.0f})</b> is <b>{sal_res['gap_ratio']:.2f}x higher</b> than <b>{sal_res['lowest_entity']} (${sal_res['lowest_salary']:,.0f})</b>, representing a net gap of <b>${sal_res['absolute_gap']:,.0f}/person/year</b>.",
                        "root_cause": "Compensation policies skewed heavily toward Sales/Engineering with insufficient internal equity mechanisms for critical support functions like HR and QA.",
                        "quantified_impact": "Demotivation in key support functions, driving higher voluntary attrition among skilled professionals in lower-compensated departments.",
                        "raw": sal_res
                    })
                else:
                    anomalies.append({
                        "severity": "WARNING ⚠️",
                        "category": "Đãi Ngộ & Quản Trị Quỹ Lương",
                        "title": f"Chênh lệch đãi ngộ: Khoảng cách {sal_res['gap_ratio']:.2f}x giữa các khối",
                        "metrics_summary": f"Mức lương bình quân cao nhất tại <b>{sal_res['highest_entity']} (${sal_res['highest_salary']:,.0f})</b> gấp <b>{sal_res['gap_ratio']:.2f} lần</b> so với <b>{sal_res['lowest_entity']} (${sal_res['lowest_salary']:,.0f})</b>, chênh lệch tuyệt đối <b>${sal_res['absolute_gap']:,.0f}/người/năm</b>.",
                        "root_cause": "Chính sách đãi ngộ thiên lệch về phía Bán hàng/Kỹ thuật nhưng thiếu cơ chế cân bằng nội bộ (Internal Equity) cho các khối hỗ trợ trọng yếu như Nhân sự, Quản trị chất lượng.",
                        "quantified_impact": "Gây tâm lý mất động lực làm việc ở các khối hỗ trợ, dẫn đến tỷ lệ nhân viên giỏi tự nguyện nghỉ việc (Voluntary Turnover) tăng cao tại các phòng ban có lương bình quân thấp.",
                        "raw": sal_res
                    })

    # -------------------------------------------------------------
    # 4. Quét Định Biên Quản Trị (Span of Control)
    # -------------------------------------------------------------
    if dept_df is not None and isinstance(dept_df, pd.DataFrame) and "CurrentManager" in dept_df.columns and "ActiveHeadcount" in dept_df.columns:
        top_headcount_dept = dept_df.sort_values("ActiveHeadcount", ascending=False).iloc[0]
        max_hc = float(top_headcount_dept["ActiveHeadcount"])
        dept_n = str(top_headcount_dept["Department"])
        mgr_n = str(top_headcount_dept["CurrentManager"])
        
        if max_hc >= 20000:
            if is_en:
                anomalies.append({
                    "severity": "CRITICAL 🚨",
                    "category": "Organizational Span of Control",
                    "title": f"Span of Control Overload: 1 Manager oversees {max_hc:,.0f} employees",
                    "metrics_summary": f"In department <b>{dept_n}</b>, Manager (<b>{mgr_n}</b>) directly oversees a headcount of <b>{max_hc:,.0f} staff</b>, far exceeding standard governance thresholds (1:15 to 1:25).",
                    "root_cause": "Absence of structured mid-level management hierarchy (Team Leads / Sub-unit Managers) in the system schema, concentrating excessive decision overhead on single department heads.",
                    "quantified_impact": "Significant Key-Person Risk; slower strategic agility and reduced micro-level quality supervision across technical lines.",
                    "raw": {"dept": dept_n, "headcount": max_hc, "manager": mgr_n}
                })
            else:
                anomalies.append({
                    "severity": "CRITICAL 🚨",
                    "category": "Định Biên & Quản Trị Điều Hành",
                    "title": f"Quá tải Span of Control: 1 Quản lý phụ trách {max_hc:,.0f} nhân sự",
                    "metrics_summary": f"Tại phòng ban <b>{dept_n}</b>, Quản lý đương nhiệm (<b>{mgr_n}</b>) đang gánh vác trực tiếp định biên <b>{max_hc:,.0f} nhân viên</b>, vượt xa ngưỡng quản trị hiệu quả (1:15 đến 1:25).",
                    "root_cause": "Thiếu cấu trúc quản lý cấp trung (Team Lead / Sub-unit Managers) được phân bổ chính thức trong hệ thống cơ sở dữ liệu, dẫn đến tình trạng tập trung quyền lực và trách nhiệm quá mức vào cá nhân Trưởng bộ phận.",
                    "quantified_impact": "Rủi ro 'Key-Person Risk' cực lớn; giảm tốc độ ra quyết định và làm suy yếu khả năng giám sát chất lượng vi mô trên từng dây chuyền/nhóm kỹ thuật.",
                    "raw": {"dept": dept_n, "headcount": max_hc, "manager": mgr_n}
                })
    return _scan_dashboard_anomalies_and_strategies_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

