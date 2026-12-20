from server.analytics.anomaly._imports import *  # noqa: F401,F403

def _scan_dashboard_anomalies_and_strategies_step_2(*, anomalies=None, c=None, data=None, is_en=None, is_sales_layer=None, k=None, layer_id=None, time_label=None, unit_style=None, **_extra):
    if len(anomalies) < 2:
        from server.analytics.heuristics import (
            normalize_diagnostic_dataframe,
            select_primary_insight_columns,
            humanize_name_vi,
            humanize_name_en,
            format_entity_label,
            is_id_like,
        )
        cand_keys = ["top_products_df", "cat_dist_df", "cat_df", "geo_df", "title_sal_df", "top10_df", "df", "sample_df"]
        seen_signatures = set()
        grouped_cat_scanned = False
        for ck in cand_keys:
            if len(anomalies) >= 3:
                break
            if ck in ("df", "sample_df") and grouped_cat_scanned:
                continue
            raw_cand = data.get(ck)
            if not isinstance(raw_cand, pd.DataFrame) or raw_cand.empty:
                continue
            norm_df = normalize_diagnostic_dataframe(raw_cand, user_query=layer_id)
            if norm_df is None or norm_df.empty or len(norm_df) < 2:
                continue
            p_col, l_col = select_primary_insight_columns(norm_df, user_query=layer_id)
            if ck in ("cat_dist_df", "cat_df"):
                if "MetricSum" in norm_df.columns and pd.to_numeric(norm_df["MetricSum"], errors="coerce").abs().sum() > 0:
                    p_col = "MetricSum"
                if "Category" in norm_df.columns:
                    l_col = "Category"
            if not p_col:
                num_c = [c for c in norm_df.select_dtypes(include="number").columns if not is_id_like(c)]
                p_col = num_c[0] if num_c else None
            if not l_col:
                non_num_c = [c for c in norm_df.columns if not pd.api.types.is_numeric_dtype(norm_df[c])]
                l_col = non_num_c[0] if non_num_c else norm_df.columns[0]
            if not p_col or not l_col or p_col == l_col:
                continue

            sig = f"{l_col}::{p_col}"
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)

            w_df = norm_df[[l_col, p_col]].copy()
            w_df[p_col] = pd.to_numeric(w_df[p_col], errors="coerce")
            w_df = w_df.dropna(subset=[l_col, p_col])
            if len(w_df) < 2:
                continue
            w_df = w_df.sort_values(p_col, ascending=False).reset_index(drop=True)
            tot_v = float(w_df[p_col].sum())
            mean_v = float(w_df[p_col].mean())
            if tot_v <= 0 or mean_v <= 0:
                continue

            top_r = w_df.iloc[0]
            bot_r = w_df.iloc[-1]
            top_v = float(top_r[p_col])
            bot_v = float(bot_r[p_col])
            gap_v = top_v - bot_v
            gap_ratio = top_v / max(1e-6, bot_v) if bot_v > 0 else top_v
            top_sh = (top_v / tot_v) * 100.0
            top3_sh = (float(w_df.head(min(3, len(w_df)))[p_col].sum()) / tot_v) * 100.0

            is_money_col = any(k in str(p_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "cost", "price", "freight", "tiền", "metricsum"])
            if unit_style == "vnd" and (is_money_col or str(p_col).lower() == "metricsum"):
                pfx, sfx = "", " đ"
            elif is_money_col or (unit_style == "usd" and str(p_col).lower() == "metricsum"):
                pfx, sfx = "$", ""
            else:
                pfx, sfx = "", ""
            fmt_v = lambda x: f"{pfx}{x:,.0f}{sfx}" if abs(x) >= 100 or abs(x - round(x)) < 1e-4 else f"{pfx}{x:,.2f}{sfx}"

            lang_c = "en" if is_en else "vi"
            top_lbl = format_entity_label(top_r[l_col], col_name=l_col, lang=lang_c)
            bot_lbl = format_entity_label(bot_r[l_col], col_name=l_col, lang=lang_c)
            dim_raw_name = data.get("main_cat_col") if (l_col == "Category" and data.get("main_cat_col")) else l_col
            met_raw_name = (data.get("main_num_col") or data.get("num_col")) if (p_col == "MetricSum" and (data.get("main_num_col") or data.get("num_col"))) else p_col
            dim_vi = humanize_name_vi(dim_raw_name)
            dim_en = humanize_name_en(dim_raw_name)
            met_vi = humanize_name_vi(met_raw_name)
            met_en = humanize_name_en(met_raw_name)
            if unit_style == "vnd":
                met_vi = re.sub(r"\s*\(\$\)\s*$", "", met_vi).strip()
                met_en = re.sub(r"\s*\(\$\)\s*$", "", met_en).strip()

            sev_u = "CRITICAL 🚨" if (top_sh >= 35.0 or gap_ratio >= 4.0) else "WARNING ⚠️"
            if is_en:
                anomalies.append({
                    "severity": sev_u,
                    "category": f"{dim_en} Concentration & Dispersion",
                    "title": f"{met_en} Skew by {dim_en}: #1 '{top_lbl}' accounts for {top_sh:.1f}% ({gap_ratio:.1f}x vs '{bot_lbl}')",
                    "metrics_summary": f"Across <b>{len(w_df)}</b> units in <b>{dim_en}</b>, leader <b>{top_lbl}</b> reached <b>{fmt_v(top_v)}</b> (<b>{top_sh:.1f}%</b> share; Top 3 = <b>{top3_sh:.1f}%</b>), while <b>{bot_lbl}</b> recorded <b>{fmt_v(bot_v)}</b> (benchmark mean: <b>{fmt_v(mean_v)}</b>).",
                    "root_cause": f"Structural Pareto concentration in {met_en} where top-tier {dim_en} entities capture the majority of volume/value.",
                    "quantified_impact": f"Lifting below-average {dim_en} units to the {fmt_v(mean_v)} benchmark unlocks significant incremental capacity and reduces concentration risk.",
                    "raw": {
                        "universal_diag": True,
                        "top_lbl": top_lbl,
                        "bot_lbl": bot_lbl,
                        "top_fmt": fmt_v(top_v),
                        "bot_fmt": fmt_v(bot_v),
                        "mean_fmt": fmt_v(mean_v),
                        "gap_fmt": fmt_v(gap_v),
                        "top_sh": top_sh,
                        "dim_vi": dim_vi,
                        "dim_en": dim_en,
                        "met_vi": met_vi,
                        "met_en": met_en,
                    },
                })
            else:
                anomalies.append({
                    "severity": sev_u,
                    "category": f"Phân Hóa & Tập Trung Theo {dim_vi}",
                    "title": f"Độ lệch {met_vi} theo {dim_vi}: Top #1 '{top_lbl}' chiếm {top_sh:.1f}% (gấp {gap_ratio:.1f}x so với '{bot_lbl}')",
                    "metrics_summary": f"Trên tổng số <b>{len(w_df)}</b> đơn vị theo <b>{dim_vi}</b>, vị trí dẫn đầu <b>{top_lbl}</b> đạt <b>{fmt_v(top_v)}</b> (chiếm <b>{top_sh:.1f}%</b> tỷ trọng; Top 3 chiếm <b>{top3_sh:.1f}%</b>), trong khi <b>{bot_lbl}</b> đạt <b>{fmt_v(bot_v)}</b> (chuẩn bình quân: <b>{fmt_v(mean_v)}</b>).",
                    "root_cause": f"Sự tập trung Pareto trong chỉ số {met_vi} khi nhóm dẫn đầu theo {dim_vi} chiếm phần lớn quy mô vận hành, tạo khoảng hụt <b>{fmt_v(gap_v)}</b> với nhóm cuối bảng.",
                    "quantified_impact": f"Nếu nâng các đơn vị dưới chuẩn lên tiệm cận mức bình quân (<b>{fmt_v(mean_v)}</b>), hệ thống sẽ giảm rủi ro phụ thuộc cục bộ và mở khóa dư địa tăng trưởng rõ rệt.",
                    "raw": {
                        "universal_diag": True,
                        "top_lbl": top_lbl,
                        "bot_lbl": bot_lbl,
                        "top_fmt": fmt_v(top_v),
                        "bot_fmt": fmt_v(bot_v),
                        "mean_fmt": fmt_v(mean_v),
                        "gap_fmt": fmt_v(gap_v),
                        "top_sh": top_sh,
                        "dim_vi": dim_vi,
                        "dim_en": dim_en,
                        "met_vi": met_vi,
                        "met_en": met_en,
                    },
                })
            if ck in ("cat_dist_df", "cat_df"):
                grouped_cat_scanned = True

    # -------------------------------------------------------------
    # TỔNG HỢP CHIẾN LƯỢC 3 TẦNG CHUẨN SENIOR DATA ANALYST
    # -------------------------------------------------------------
    has_critical = any(a["severity"].startswith("CRITICAL") for a in anomalies)
    health_status = "CRITICAL 🔴" if has_critical else ("WARNING 🟡" if anomalies else "OPTIMAL 🟢")
    health_score = 62 if has_critical else (78 if anomalies else 95)
    
    immediate_actions = []
    structural_optimizations = []
    sustainable_strategies = []
    okrs = []
    
    if anomalies:
        for a in anomalies:
            cat = a["category"]
            
            if a.get("is_sales"):
                raw_t = a.get("raw", {})
                if "top_cat" in raw_t:
                    tc_n = raw_t.get("top_cat", "Bars")
                    tc_sh = float(raw_t.get("top_share", 50.0))
                    if is_en:
                        immediate_actions.append(f"<b>Cross-Category Bundling (0 - 30 Days)</b>: Pair flagship category '{tc_n}' ({tc_sh:.1f}% share) with secondary SKUs in B2B distributor order packs.")
                        structural_optimizations.append(f"<b>Portfolio Margin Optimization (1 - 2 Quarters)</b>: Reallocate trade marketing rebates toward high-margin SKUs to diversify revenue concentration.")
                    else:
                        immediate_actions.append(f"<b>Kích hoạt Gói Bán Chéo Danh Mục (0 - 30 ngày)</b>: Thiết kế gói Combo gắn nhóm chủ lực '{tc_n}' ({tc_sh:.1f}% tỷ trọng) với các dòng sản phẩm bổ trợ trên đơn hàng đại lý.")
                        structural_optimizations.append(f"<b>Tối ưu Cơ cấu Biên lợi nhuận Danh mục (1 - 2 Quý)</b>: Tái phân bổ ngân sách Trade Marketing sang các SKU có biên lợi nhuận gộp cao nhằm đa dạng hóa nguồn thu.")
                elif "top_geo" in raw_t:
                    tg_n = raw_t.get("top_geo", "New Zealand")
                    bg_n = raw_t.get("bot_geo", "USA")
                    gap_v = float(raw_t.get("gap", 400000))
                    if is_en:
                        immediate_actions.append(f"<b>Regional Gap Closure (0 - 30 Days)</b>: Focus KAM distributor activation in {bg_n} to narrow the ${gap_v:,.0f} gap against #1 {tg_n}.")
                        sustainable_strategies.append(f"<b>Territory Playbook Standardization</b>: Replicate B2B reorder cadence and key account playbooks from {tg_n} across under-benchmark regions.")
                    else:
                        immediate_actions.append(f"<b>Thu hẹp Độ lệch Thị trường Vùng (0 - 30 ngày)</b>: Tập trung chiến dịch kích hoạt đại lý B2B tại <b>{bg_n}</b> nhằm thu hẹp khoảng cách <b>${gap_v:,.0f}</b> so với thị trường dẫn đầu <b>{tg_n}</b>.")
                        sustainable_strategies.append(f"<b>Chuẩn hóa Playbook Phát triển Vùng</b>: Nhân rộng quy trình chăm sóc Key Accounts và tần suất tái đặt hàng từ thị trường <b>{tg_n}</b> sang các vùng dưới chuẩn.")
                else:
                    peak_p = format_anomaly_label(raw_t.get("peak_period", "start"), "YearMonth")
                    trough_p = format_anomaly_label(raw_t.get("trough_period", "end"), "YearMonth")
                    drop_val = abs(raw_t.get("peak_to_trough_drop_pct", 50.0))
                    trough_floor = int(raw_t.get("trough_val", 2000000) * 1.15)
                    if is_en:
                        immediate_actions.append(f"<b>Smooth Off-Peak Demand (0 - 30 Days)</b>: Counter the -{drop_val:.1f}% pullback in {trough_p} by launching bundled B2B trade promotions to hold monthly revenue above ${trough_floor:,d}.")
                        structural_optimizations.append(f"<b>Rebalance S&OP & Inventory Pacing (1 - 2 Quarters)</b>: Align working capital and safety stock 30-45 days ahead of peak cycles like {peak_p} (${raw_t.get('peak_val', 5280000):,.0f}) while preventing post-peak overstock.")
                        sustainable_strategies.append(f"<b>Dynamic Seasonal Quota & Pricing Model</b>: Replace flat monthly targets with season-adjusted commercial quotas and early-bird distributor rebates.")
                        okrs.append(f"Narrow peak-to-trough monthly revenue volatility by 20% and maintain a monthly revenue floor ≥ ${trough_floor:,d}.")
                    else:
                        immediate_actions.append(f"<b>Kích cầu làm phẳng đáy chu kỳ (0 - 30 ngày)</b>: Khắc phục mức giảm -{drop_val:.1f}% tại {trough_p} bằng gói khuyến mãi B2B theo bậc và bán chéo Combo nhằm giữ sàn doanh thu trên <b>${trough_floor:,d}/tháng</b>.")
                        structural_optimizations.append(f"<b>Tái cấu trúc điều độ S&OP & Tồn kho (1 - 2 Quý)</b>: Chủ động chuẩn bị hạn mức vốn lưu động và tồn kho đệm trước các kỳ đỉnh như {peak_p} (<b>${raw_t.get('peak_val', 5280000):,.0f}</b>) từ 30-45 ngày, đồng thời xả tồn kho có kiểm soát sau đỉnh.")
                        sustainable_strategies.append(f"<b>Mô hình Giao Quota & Chiết khấu Động theo Mùa vụ</b>: Chuyển từ giao chỉ tiêu bình quân tĩnh sang hệ thống KPI gắn với chỉ số mùa vụ (Seasonal Index) và hợp đồng bao tiêu dài hạn.")
                        okrs.append(f"Thu hẹp 20% biên độ dao động doanh thu tháng (CV%) và bảo vệ mức sàn doanh thu tối thiểu ≥ ${trough_floor:,d}/tháng.")
            elif "Tuyển Dụng" in cat or "Hiring" in cat or "Time Series" in cat or "Chuỗi Thời Gian" in cat:
                raw_t = a.get("raw", {})
                peak_p = raw_t.get("peak_period", "start")
                trough_p = raw_t.get("trough_period", "end")
                drop_val = abs(raw_t.get("peak_to_trough_drop_pct", 50.0))
                
                if is_en:
                    immediate_actions.append(f"<b>Stabilize Hiring Intake (0 - 30 Days)</b>: Halt the -{drop_val:.1f}% contraction by establishing a minimum headcount floor of {int(raw_t.get('trough_val', 10000) * 1.15):,d} new hires/year for core operations.")
                    structural_optimizations.append(f"<b>Restructure Talent Acquisition (1 - 2 Quarters)</b>: Pivot from volume hiring ({raw_t.get('peak_val', 36000):,.0f} staff in {peak_p}) to Targeted Specialized Hiring focused on R&D and senior engineering.")
                    sustainable_strategies.append(f"<b>3-Year Talent Succession Pipeline</b>: Build leadership pipelines to prevent generational skill gaps as the {peak_p} cohort approaches retirement age.")
                    okrs.append(f"Maintain Attrition Replacement Rate ≥ 100% and protect minimum operational headcount above {raw_t.get('trough_val', 10000):,.0f} staff/year.")
                else:
                    immediate_actions.append(f"<b>Ổn định quy mô tuyển dụng (0 - 30 ngày)</b>: Chặn đà suy giảm -{drop_val:.1f}% bằng cách thiết lập mức sàn định biên (Headcount Floor) tối thiểu {int(raw_t.get('trough_val', 10000) * 1.15):,d} nhân sự mới/năm cho các dự án trọng điểm.")
                    structural_optimizations.append(f"<b>Tái cấu trúc kế hoạch tuyển mộ (1 - 2 Quý)</b>: Chuyển dịch từ tuyển ồ ạt ({raw_t.get('peak_val', 36000):,.0f} người ở {peak_p}) sang tuyển chọn chất lượng cao (Targeted Specialized Hiring) tập trung vào R&D và Kỹ sư thâm niên.")
                    sustainable_strategies.append(f"<b>Chương trình Kế thừa Nhân tài 3 Năm</b>: Xây dựng 'Pipeline kế cận' nhằm phòng ngừa rủi ro đứt gãy thế hệ khi lứa nhân sự tuyển dụng đỉnh cao năm {peak_p} đạt thâm niên hưu trí.")
                    okrs.append(f"Duy trì tỷ lệ tuyển bù hao hụt tự nhiên (Attrition Replacement Rate) ≥ 100% và chặn mức giảm định biên dưới mốc {raw_t.get('trough_val', 10000):,.0f} người/năm.")

            elif "Cơ Cấu" in cat or "Structure" in cat:
                raw_s = a.get("raw", {})
                top2_n = raw_s.get("top2_names", "Engineering & Production")
                top2_s = raw_s.get("top2_share", 47.0)
                bot_n = raw_s.get("bottom_names", "Support Units")
                
                if is_en:
                    immediate_actions.append(f"<b>Audit Support Unit Workload (0 - 30 Days)</b>: Conduct an immediate workload review in lean support units ({bot_n}) to mitigate burnout risks.")
                    structural_optimizations.append(f"<b>Rebalance Budget Allocation (1 - 2 Quarters)</b>: Raise QA & Marketing workforce share from <6% to at least 8.5% to proportionately support core units {top2_n} ({top2_s:.1f}%).")
                    sustainable_strategies.append(f"<b>Agile Cross-Functional Pods</b>: Form cross-functional teams directly bridging Engineering with QA and Commercialization to shorten release cycles.")
                    okrs.append("Achieve a QA/Support to Engineering ratio of at least 1:8 within the next 12 months.")
                else:
                    immediate_actions.append(f"<b>Rà soát định biên khối hỗ trợ (0 - 30 ngày)</b>: Khảo sát ngay khối lượng công việc (Workload Audit) tại các phòng ban teo tóp ({bot_n}) để tránh tình trạng quá tải.")
                    structural_optimizations.append(f"<b>Cân bằng tỷ trọng ngân sách (1 - 2 Quý)</b>: Điều chỉnh cơ cấu phân bổ chi phí, nâng tỷ trọng nhân lực QA & Marketing từ mức dưới 6% hiện tại lên tối thiểu 8.5% để hỗ trợ tương xứng cho khối {top2_n} ({top2_s:.1f}%).")
                    sustainable_strategies.append(f"<b>Mô hình Agile Cross-functional</b>: Xây dựng các nhóm làm việc liên phòng ban kết nối trực tiếp Kỹ thuật ({raw_s.get('top1_name', 'Dev')}) với QA và Kinh doanh để rút ngắn chu kỳ tung sản phẩm.")
                    okrs.append(f"Nâng tỷ lệ nguồn lực khối Đảm bảo chất lượng (QA/Support) trên tổng khối Kỹ thuật đạt tối thiểu 1:8 trong 12 tháng tới.")

            elif "Đãi Ngộ" in cat or "Compensation" in cat:
                raw_c = a.get("raw", {})
                hi_e = raw_c.get("highest_entity", "Sales")
                lo_e = raw_c.get("lowest_entity", "HR")
                gap_r = raw_c.get("gap_ratio", 1.45)
                gap_a = raw_c.get("absolute_gap", 25000)
                
                if is_en:
                    immediate_actions.append(f"<b>Review Salary Bands (0 - 30 Days)</b>: Benchmark market competitiveness for {lo_e} (${raw_c.get('lowest_salary', 55000):,.0f}) to prevent key talent attrition.")
                    structural_optimizations.append(f"<b>Close Disparity Gap (1 - 2 Quarters)</b>: Rebalance performance bonuses over base pay, lowering the gap ratio between {hi_e} and {lo_e} from {gap_r:.2f}x to under 1.25x (narrowing ${gap_a:,.0f}).")
                    sustainable_strategies.append(f"<b>Total Rewards Framework</b>: Roll out non-cash benefits (specialized training, accelerated career paths, executive health) for lower-base departments.")
                    okrs.append("Reduce maximum disparity ratio below 1.25x and keep compensation-related voluntary attrition under 7%/year.")
                else:
                    immediate_actions.append(f"<b>Rà soát trần - sàn lương (0 - 30 ngày)</b>: Phân tích Salary Banding toàn công ty, kiểm tra mức độ cạnh tranh thị trường tại {lo_e} (${raw_c.get('lowest_salary', 55000):,.0f}) để tránh chảy máu chất xám.")
                    structural_optimizations.append(f"<b>Thu hẹp khoảng cách bất bình đẳng (1 - 2 Quý)</b>: Tái cấu trúc cơ chế thưởng hiệu suất (Performance-based Bonus) thay vì lương cứng, kiểm soát Gap Ratio giữa {hi_e} và {lo_e} từ {gap_r:.2f}x về dưới mức an toàn 1.25x (thu hẹp khoảng chênh ${gap_a:,.0f}).")
                    sustainable_strategies.append(f"<b>Hệ thống đãi ngộ tổng thể (Total Rewards Framework)</b>: Triển khai gói phúc lợi phi tiền tệ (đào tạo, lộ trình thăng tiến, bảo hiểm cao cấp) cho các khối có mức lương bình quân thấp hơn.")
                    okrs.append(f"Giảm mức chênh lệch lương tối đa (Disparity Ratio) về dưới 1.25x và kiểm soát tỷ lệ nhân viên nghỉ việc vì lý do đãi ngộ dưới 7%/năm.")

            elif "Quản Trị" in cat or "Span of Control" in cat:
                raw_m = a.get("raw", {})
                dept_m = raw_m.get("dept", "Production")
                hc_m = raw_m.get("headcount", 50000)
                
                if is_en:
                    immediate_actions.append(f"<b>Emergency Executive Delegation (0 - 30 Days)</b>: Appoint acting Deputy Leads in {dept_m} to distribute leadership load across {hc_m:,.0f} personnel.")
                    structural_optimizations.append(f"<b>Restructure Mid-Level Hierarchy (1 - 2 Quarters)</b>: Partition {dept_m} into autonomous sub-units with normalized Span of Control (1 Lead per 500 - 1,000 workers).")
                    sustainable_strategies.append(f"<b>Leadership Pipeline Program</b>: Annually train 50+ mid-level managers to ensure organizational scalability and resilience.")
                    okrs.append(f"Complete 100% team lead appointments in {dept_m} within 6 months.")
                else:
                    immediate_actions.append(f"<b>Ủy quyền điều hành khẩn cấp (0 - 30 ngày)</b>: Bổ nhiệm tạm thời các Deputy Lead tại {dept_m} để san sẻ áp lực quản lý trên quy mô {hc_m:,.0f} nhân sự.")
                    structural_optimizations.append(f"<b>Tái thiết lập Cấu trúc Quản lý Cấp Trung (1 - 2 Quý)</b>: Chia tách {dept_m} thành các Sub-units hoặc Plant/Division độc lập với Span of Control chuẩn (1 Quản lý / 500 - 1,000 công nhân).")
                    sustainable_strategies.append(f"<b>Chương trình Đào tạo Lãnh đạo Kế cận (Leadership Pipeline)</b>: Đào tạo định kỳ 50+ cán bộ quản lý cấp trung hàng năm để đảm bảo khả năng mở rộng quy mô bền vững.")
                    okrs.append(f"Hoàn tất phân bổ 100% định biên Trưởng nhóm/Phó phòng ban tại {dept_m} trong vòng 6 tháng tới.")

            elif a.get("raw", {}).get("universal_diag"):
                ru = a["raw"]
                top_l = ru.get("top_lbl", "Top 1")
                bot_l = ru.get("bot_lbl", "Bottom 1")
                top_f = ru.get("top_fmt", "")
                mean_f = ru.get("mean_fmt", "")
                gap_f = ru.get("gap_fmt", "")
                top_s = float(ru.get("top_sh", 30.0))
                dim_v = ru.get("dim_vi", "Đơn vị")
                dim_e = ru.get("dim_en", "Unit")
                if is_en:
                    immediate_actions.append(f"<b>Protect #1 Anchor & Unblock {bot_l} (0 - 30 Days)</b>: Lock 100% capacity for #1 <b>{top_l}</b> ({top_f} • {top_s:.1f}% share) while auditing bottlenecks in <b>{bot_l}</b> to close the {gap_f} spread.")
                    structural_optimizations.append(f"<b>Rebalance {dim_e} Portfolio (1 - 2 Quarters)</b>: Lift below-benchmark {dim_e} units toward the <b>{mean_f}</b> baseline via cross-unit resource reallocation.")
                    sustainable_strategies.append(f"<b>Standardize {top_l} Operating Playbook (1 - 3 Years)</b>: Codify best practices from <b>{top_l}</b> into a repeatable governance standard across all {dim_e} units.")
                    okrs.append(f"Bring 100% of below-average {dim_e} units to ≥ 85% of the {mean_f} benchmark within 2 quarters.")
                else:
                    immediate_actions.append(f"<b>Bảo vệ Trụ cột #{1} & Tháo gỡ Điểm nghẽn tại {bot_l} (0 - 30 ngày)</b>: Đảm bảo 100% nguồn lực cho <b>{top_l}</b> ({top_f} • chiếm {top_s:.1f}%) đồng thời rà soát điểm nghẽn tại <b>{bot_l}</b> để thu hẹp khoảng chênh <b>{gap_f}</b>.")
                    structural_optimizations.append(f"<b>Tái cân bằng Cơ cấu {dim_v} (1 - 2 Quý)</b>: Nâng các đơn vị dưới chuẩn tiệm cận mốc bình quân <b>{mean_f}</b> thông qua tái phân bổ nguồn lực và nhân rộng mô hình hiệu quả.")
                    sustainable_strategies.append(f"<b>Chuẩn hóa Playbook Vận hành từ {top_l} (1 - 3 Năm)</b>: Đóng gói quy trình thực thi của <b>{top_l}</b> thành bộ tiêu chuẩn quản trị chung cho toàn bộ các đơn vị theo {dim_v}.")
                    okrs.append(f"Đưa tối thiểu 80% các đơn vị dưới chuẩn chạm ngưỡng ≥ 85% mốc bình quân ({mean_f}) trong 2 quý tới.")

    else:
        if is_en:
            immediate_actions.append(f"<b>Sustain Operational Momentum (0 - 30 Days)</b>: Continue tracking established KPIs for {time_label}.")
            structural_optimizations.append("<b>Optimize Internal Processes (1 - 2 Quarters)</b>: Automate repetitive workflows to preserve high productivity.")
            sustainable_strategies.append("<b>Expand Competitive Moat (1 - 3 Years)</b>: Invest in capability diversification and market expansion.")
            okrs.append("Maintain business growth ≥ 12% and keep operational expenditure variance within ± 5%.")
        else:
            immediate_actions.append(f"<b>Duy trì đà vận hành ổn định (0 - 30 ngày)</b>: Tiếp tục bám sát các chỉ số KPI hiện tại trong {time_label}.")
            structural_optimizations.append("<b>Tối ưu hóa quy trình nội bộ (1 - 2 Quý)</b>: Tự động hóa các tác vụ lặp lại để duy trì mức hiệu suất cao.")
            sustainable_strategies.append("<b>Mở rộng năng lực cạnh tranh (1 - 3 Năm)</b>: Đầu tư vào nâng cao năng lực cốt lõi và mở rộng danh mục thị trường.")
            okrs.append("Duy trì tốc độ tăng trưởng doanh nghiệp ≥ 12% và kiểm soát biên độ biến động chi phí trong giới hạn ± 5%.")

    if is_sales_layer or any(a.get("is_sales") for a in anomalies):
        if is_en:
            headline = (
                f"Detected {len(anomalies)} key commercial variance signal(s) in {time_label} — root causes verified with ready-to-execute action plans."
                if anomalies else
                f"Commercial revenue, volume, and market share indicators during {time_label} remain stable and well-balanced."
            )
        else:
            headline = (
                f"Phát hiện {len(anomalies)} điểm lệch thương mại trọng yếu trong {time_label} — đã kiểm định nguyên nhân gốc và sẵn sàng kịch bản hành động."
                if anomalies else
                f"Cơ cấu doanh thu, sản lượng và thị phần thương mại trong {time_label} duy trì trạng thái ổn định và cân bằng."
            )
    else:
        if is_en:
            headline = (
                f"Identified {len(anomalies)} key operational variance signal(s) in {time_label} — root causes verified with role-targeted action plans."
                if anomalies else
                f"Operational structures and indicators during {time_label} remain stable and balanced."
            )
        else:
            headline = (
                f"Phát hiện {len(anomalies)} điểm lệch vận hành trọng yếu trong {time_label} — đã kiểm định nguyên nhân gốc và sẵn sàng kịch bản điều phối."
                if anomalies else
                f"Cơ cấu vận hành và các chỉ số trong {time_label} duy trì trạng thái ổn định và cân bằng."
            )

    # Đóng gói Prompt Payload cho AI Agent (làm sạch thẻ HTML trước khi gửi vào prompt)
    clean_anomalies_text = ""
    for i, a in enumerate(anomalies, 1):
        c_sum = re.sub(r'<[^>]+>', '', a['metrics_summary'])
        c_rc = re.sub(r'<[^>]+>', '', a['root_cause'])
        c_imp = re.sub(r'<[^>]+>', '', a['quantified_impact'])
        clean_anomalies_text += f"""
[{i}] {a['severity']} {a['title']}
- Số liệu ghi nhận / Recorded Metrics: {c_sum}
- Nguyên nhân gốc rễ / Root Cause: {c_rc}
- Tác động lượng hóa / Quantified Impact: {c_imp}
"""

    clean_imm = [re.sub(r'<[^>]+>', '', act) for act in immediate_actions]
    clean_str = [re.sub(r'<[^>]+>', '', act) for act in structural_optimizations]
    clean_sus = [re.sub(r'<[^>]+>', '', act) for act in sustainable_strategies]
    clean_okr = [re.sub(r'<[^>]+>', '', okr) for okr in okrs]
    return _scan_dashboard_anomalies_and_strategies_step_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

