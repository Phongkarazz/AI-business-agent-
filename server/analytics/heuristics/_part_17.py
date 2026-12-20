from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _generate_data_grounded_action_plan_step_2(*, _format_insight_currency=None, bot_name=None, bot_val=None, c=None, cols=None, cols_str=None, cum_val_str=None, df=None, entity_type=None, gap_vs_top=None, has_max_min=None, is_en=None, is_headcount=None, is_pareto=None, is_salary=None, is_single_or_tied=None, is_sparse_ts=None, is_time_series=None, k=None, longterm=None, max_c=None, max_val=None, mean_val=None, median_val=None, medium=None, min_c=None, min_val=None, name_col=None, q_low=None, top_name=None, top_val=None, urgent=None, val_col=None, **_extra):
    if is_time_series or entity_type == "time_series":
        try:
            from server.analytics.anomaly import parse_time_point_index
            t_col_name = name_col if any(k in str(name_col).lower() for k in ["year", "month", "date", "tháng", "năm"]) else next((c for c in cols if any(k in str(c).lower() for k in ["year", "month", "date", "tháng", "năm"])), None)
            if t_col_name:
                time_vals = df[t_col_name].dropna().tolist()
                indices = [parse_time_point_index(tv, t_col_name) for tv in time_vals]
                valid_indices = [idx for idx, u in indices if idx > 0 and u != "unknown"]
                if len(valid_indices) >= 2:
                    valid_sorted = sorted(valid_indices)
                    if any((valid_sorted[i+1] - valid_sorted[i]) > 1 for i in range(len(valid_sorted)-1)):
                        is_sparse_ts = True
        except Exception:
            pass

    if is_en:
        if is_time_series or entity_type == "time_series":
            if is_sparse_ts:
                urgent = (
                    f"• **[High Priority - Immediate / 0-30 Days]**: Audit operational drivers behind data discontinuity and investigate business activity at {bot_name} ({_format_insight_currency(bot_val, val_col)} vs peak {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"evaluate transactional consistency across recorded periods."
                )
                medium = (
                    f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish continuous period-over-period tracking mechanisms; "
                    f"avoid rigid adherence to the raw average benchmark of {_format_insight_currency(mean_val, val_col)} across sparse intervals and strengthen core product/service capacity."
                )
                longterm = (
                    f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize an end-to-end enterprise data warehouse & BI analytics pipeline, "
                    f"standardize business reporting cycles, and sustain long-term operating resilience."
                )
            else:
                urgent = (
                    f"• **[High Priority - Immediate / 0-30 Days]**: Audit sales cycles and investigate root causes behind the sharpest decline in {bot_name} ({_format_insight_currency(bot_val, val_col)} vs peak {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"deploy targeted promotional campaigns during off-peak periods to protect working capital."
                )
                medium = (
                    f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Formulate inventory buildup and capacity schedules ahead of peak demand periods; "
                    f"standardize operational quotas around the period average of {_format_insight_currency(mean_val, val_col)} units and maintain flexible cross-quarter logistics capacity."
                )
                longterm = (
                    f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize seasonality-adaptive demand forecasting and predictive supply chain planning; "
                    f"align operational batch schedules with channel purchasing cycles to sustainably mitigate cyclical disruptions."
                )
        elif entity_type == "geo":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit local distribution partner networks and optimize shipping lead times in market **{top_name}** ({_format_insight_currency(top_val, val_col)}) to minimize inventory holding costs."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate consumer localization strategies in **{top_name}** and expand shelf coverage across leading retail chains."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish long-term strategic distribution partnerships and reinforce brand equity in **{top_name}**."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit local distribution partner networks and optimize cross-border shipping/logistics lead times in market **{bot_name}** ({_format_insight_currency(bot_val, val_col)}) to minimize inventory holding costs and shorten delivery cycles."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate consumer localization strategies by tailoring packaging sizes and sweetness profiles to local cultural preferences; expand retail shelf coverage across leading supermarket chains in **{bot_name}** toward the benchmark average of {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish strategic regional distribution hubs and long-term joint ventures with prominent international retail conglomerates to solidify premium chocolate brand positioning across key global markets (spearheaded by **{top_name}**: {_format_insight_currency(top_val, val_col)})."
        elif entity_type == "team":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review quarterly quota pacing and sales incentives for squad **{top_name}** ({_format_insight_currency(top_val, val_col)}) to sustain frontline selling momentum."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Optimize territory planning and account allocation for **{top_name}**; deploy consultative selling coaching."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize sales competency frameworks and AI sales enablement tools for **{top_name}**."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy immediate incentive bonuses and sales contests for squad **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); organize a peer-led best-practice transfer workshop with market leader **{top_name}** ({_format_insight_currency(top_val, val_col)}) to replicate top-performing sales pitches across underperforming reps."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Re-evaluate and rebalance territory planning and sales quota allocations based on local market potential; launch targeted sales enablement programs on deal closing and objection handling to lift team averages toward {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize a standardized sales competency framework, implement dynamic performance-tiered compensation plans, and deploy AI-assisted sales coaching tools to maximize long-term quota attainment per representative."
        elif entity_type == "employee" or entity_type == "department" or entity_type == "title" or entity_type == "gender" or is_salary or is_headcount:
            is_salesperson_perf = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
            is_mgr_diversity = (
                any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
                or any("manager" in str(c).lower() for c in df.columns)
            ) and (
                any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
                or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            )
            if is_mgr_diversity:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit managerial appointment criteria and review succession planning pipelines across all departments (spearheaded by {top_name}: {_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish targeted Leadership Development Programs to sustain leadership gender balance and support meritocratic progression."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize an ESG Diversity & Inclusion Governance Framework and transparent executive promotion pathways."
            elif is_headcount:
                if is_single_or_tied:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review workforce staffing capacity for **{top_name}** ({_format_insight_currency(top_val, val_col)} personnel); balance workload distribution across current members."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize headcount planning around operational targets for **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Build dynamic talent mobility models and succession planning for **{top_name}**."
                elif entity_type in ["department", "title", "gender"]:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit workload allocation and span-of-control efficiency in the largest unit (**{top_name}**: {_format_insight_currency(top_val, val_col)} personnel), while preserving the lean staffing structure of **{bot_name}** ({_format_insight_currency(bot_val, val_col)} personnel)."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Accelerate process automation and digital workflow tools for lean support units (**{bot_name}**) to handle enterprise volume without inflating G&A headcount; calibrate role productivity benchmarks in **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize Strategic Workforce Planning (SWP) aligning core engineering/operational headcount growth directly with product roadmap and Human Capital ROI."
                else:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Finalize team allocation for {bot_name} ({_format_insight_currency(bot_val, val_col)} reps); align quarterly sales quotas with squad capacity led by {top_name} ({_format_insight_currency(top_val, val_col)} reps)."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize team sizes around {_format_insight_currency(mean_val, val_col)} reps per squad; conduct uniform enablement training to lift mid-tier rep productivity."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Build dynamic territory rebalancing models and implement AI sales coaching tools to maximize sales output per representative."
            elif is_salesperson_perf and not is_salary:
                if is_single_or_tied:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review priority customer deal pipeline for sales representative **{top_name}** ({_format_insight_currency(top_val, val_col)}); unblock pending high-value accounts."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish sales quotas and expand qualified prospect accounts for **{top_name}**."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy performance-tiered commission incentives and AI sales enablement tools."
                else:
                    urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Organize a deal-closing best-practice transfer workshop from sales leader **{top_name}** ({_format_insight_currency(top_val, val_col)}) to sales representative **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); audit and unblock pending deals across priority accounts."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize sales quotas and rebalance account portfolios around the period average of {_format_insight_currency(mean_val, val_col)}; deploy consultative selling training to uplift underperforming reps."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy tiered commission plans tied to margin contribution and integrate AI sales enablement tools to maximize sales output per representative."
            else:
                if is_single_or_tied:
                    if has_max_min and max_val is not None and min_val is not None:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review internal compensation structure across unit **{top_name}** (peak compensation {_format_insight_currency(max_val, max_c)} vs floor {_format_insight_currency(min_val, min_c)}, spread of {_format_insight_currency(top_val, val_col)}); conduct proactive stay-interviews with key senior specialists."
                    else:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Review compensation structure and retention packages at unit **{top_name}** ({_format_insight_currency(top_val, val_col)}); conduct proactive stay-interviews to protect key talent."
                    medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Benchmark career progression bands and salary budget frameworks for unit **{top_name}** to ensure internal equity."
                    longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions."
                else:
                    is_small_discrete = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0
                    ratio_act = (top_val / bot_val) if bot_val > 0 else 0
                    if is_small_discrete:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}"
                    elif ratio_act >= 100:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, scale {ratio_act:,.0f}x higher"
                    elif ratio_act >= 10:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, scale {ratio_act:,.1f}x higher"
                    else:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} vs {bot_name}: {_format_insight_currency(bot_val, val_col)}, {gap_vs_top:.1f}% lower than leader"
                    if not is_small_discrete and gap_vs_top < 1.0:
                        urgent = f"• **[Maintain Stability / 0-30 Days]**: Acknowledge near-absolute operational parity ({gap_vs_top:.2f}% gap between **{top_name}** and **{bot_name}** represents random statistical noise); continue current policy frameworks, **no costly intervention required**."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Maintain regular monitoring during upcoming performance appraisal cycles; benchmark career progression bands against median of {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Sustain the Total Rewards framework and transparent merit-based promotions to maintain long-term equity."
                    elif not is_small_discrete and gap_vs_top <= 5.0:
                        urgent = f"• **[Routine Monitoring / 0-30 Days]**: Minor variance detected ({gap_vs_top:.1f}% between **{top_name}** and **{bot_name}**), well within acceptable operational thresholds; no immediate emergency action required."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Conduct internal review during the next evaluation cycle; benchmark career progression bands against median baseline of {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions."
                    else:
                        urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit compensation parity and budget allocation across roles with the widest variance ({comp_gap_str}); conduct proactive stay-interviews to curb flight risk among key talent."
                        medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Benchmark career progression bands against the median baseline of {_format_insight_currency(median_val, val_col)}; rebalance departmental salary budget pools and structured hiring plans for internal equity."
                        longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul the Total Rewards framework, combining market-competitive compensation with transparent merit-based promotions and employer branding."
        elif entity_type == "product":
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Prioritize supply chain security and safety stock for key product **{top_name}** ({_format_insight_currency(top_val, val_col)}); control inventory replenishment cycles to meet demand."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Expand prime shelf placement, dynamic pricing, and cross-selling for **{top_name}**; optimize inventory turnover."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Optimize packaging tiering (SKU/Packaging) and develop derivative product lines based on **{top_name}**."
            elif is_pareto:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Prioritize supply chain security and safety stock for top-selling SKU **{top_name}** ({_format_insight_currency(top_val, val_col)}); design promotional bundling combos pairing **{top_name}** with slower-moving products outside the 80/20 Pareto core to stimulate demand and liberate working capital."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Expand prime shelf placement and cross-selling for the top {len(df)} core SKUs (contributing ~80% of total revenue{cum_val_str}); rebalance replenishment orders around the category average of {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Optimize packaging tiering (SKU/Packaging) and develop derivative product lines based on market leader **{top_name}**; establish an agile demand-driven supply chain to continuously protect category margin resilience."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy promotional bundling campaigns (Combos) pairing top-performing SKU **{top_name}** ({_format_insight_currency(top_val, val_col)}) with slower-moving **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); perform an immediate warehouse inventory audit on **{bot_name}** to expedite stock clearance and liberate working capital."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Scale dynamic pricing adjustments and cross-selling initiatives across primary distribution channels; re-align replenishment schedules and demand forecasting around the baseline average of {_format_insight_currency(mean_val, val_col)} to boost inventory turnover."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Re-engineer product packaging and portfolio tiering (SKU/Packaging); establish an agile, demand-driven supply chain to continuously protect category margin resilience."
        else:
            if is_single_or_tied:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Concentrate strategic resources to optimize performance in **{top_name}** ({_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Realign resource allocation frameworks around operational requirements for **{top_name}**."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Expand strategic portfolio initiatives and institutionalize enterprise risk governance."
            else:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Concentrate strategic resources to scale market leader {top_name} ({_format_insight_currency(top_val, val_col)}), while addressing operational bottlenecks in {bot_name} ({_format_insight_currency(bot_val, val_col)})."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Realign resource allocation frameworks around the benchmark average of {_format_insight_currency(mean_val, val_col)}; standardize cross-unit operating protocols."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Expand strategic portfolio initiatives, institutionalize enterprise risk governance, and sustain market leadership."
    else:
        if is_time_series or entity_type == "time_series":
            # Phân loại chuyên sâu theo nghiệp vụ để không bao giờ sinh nhầm thuật ngữ bán hàng cho nghiệp vụ nhân sự/quản lý
            is_hr_mgr_promo = (
                any(k in q_low for k in ["manager", "quản lý", "quản lí", "trưởng phòng", "ban quản lý", "bổ nhiệm", "thăng chức", "thăng tiến", "lãnh đạo", "leadership"])
                or any("manager" in str(c).lower() or "promot" in str(c).lower() for c in df.columns)
            )
            is_hr_hiring = (
                any(k in q_low for k in ["tuyển dụng", "tuyển", "hire", "headcount", "nhân sự vào", "nhân sự ra", "quy mô nhân sự"])
                or any(k in cols_str for k in ["totalhires", "hireyear", "hires"])
            )
            is_hr_salary = (
                any(k in q_low for k in ["lương", "salary", "quỹ lương", "thu nhập", "payroll", "thu nhập"])
                or any(k in cols_str for k in ["salary", "lương", "payroll", "quỹ lương"])
            )

            if is_hr_mgr_promo:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát quy hoạch cán bộ nguồn và lộ trình bổ nhiệm nhân sự cấp Quản lý (Succession Planning) để đảm bảo tính liên tục của bộ máy lãnh đạo, đặc biệt chú trọng các năm có khoảng trũng bổ nhiệm như kỳ {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)})."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình đánh giá năng lực cán bộ và triển khai chương trình đào tạo quản lý kế cận, duy trì cơ cấu giới tính cân bằng và minh bạch trong tiêu chuẩn thăng tiến quanh mức chuẩn {_format_insight_currency(mean_val, val_col)}/kỳ."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện khung quản trị nhân sự minh bạch theo năng lực, xây dựng đội ngũ kế cận chất lượng cao và sẵn sàng đáp ứng nhu cầu mở rộng quy mô doanh nghiệp."
                )
            elif is_hr_hiring:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ổn định quy mô tuyển dụng và thiết lập mức sàn định biên nhân sự tối thiểu để phòng ngừa nguy cơ đứt gãy thế hệ kế thừa (tại kỳ {bot_name}: {_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)})."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên và lộ trình hội nhập, đào tạo nâng cao kỹ năng cho nhân sự mới theo mức chuẩn {_format_insight_currency(mean_val, val_col)}/kỳ."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng thương hiệu nhà tuyển dụng uy tín (Employer Branding) và chương trình phát triển nhân tài trẻ (Management Trainee) dài hạn."
                )
            elif is_hr_salary:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát biến động quỹ lương và các khoản chi trả tại kỳ {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}) để tối ưu hóa chi phí vận hành."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cân bằng cấu trúc quỹ lương quanh mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ, gắn kết chặt chẽ mức tăng lương với hiệu quả công việc (Pay-for-Performance)."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards Framework) đảm bảo tính công bằng nội bộ và cạnh tranh trên thị trường lao động."
                )
            elif is_sparse_ts:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát nguyên nhân gián đoạn chu kỳ và phân tích chất lượng kinh doanh tại kỳ ghi nhận {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"đánh giá mức độ ổn định của luồng giao dịch giữa các mốc phát sinh thực tế."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập cơ chế ghi nhận và theo dõi giao dịch liên tục qua từng tháng; "
                    f"tránh áp dụng máy móc định mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ cho các khoảng trũng dữ liệu, đồng thời củng cố năng lực khai thác các danh mục chủ lực."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện hệ thống quản trị dữ liệu kinh doanh tập trung (BI/Analytics Data Warehouse) đồng bộ xuyên suốt, "
                    f"chuẩn hóa chu kỳ vận hành và nâng cao khả năng giữ chân khách hàng dài hạn."
                )
            else:
                urgent = (
                    f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chu kỳ bán hàng/hoạt động và nguyên nhân sụt giảm tại {bot_name} ({_format_insight_currency(bot_val, val_col)} so với đỉnh {top_name}: {_format_insight_currency(top_val, val_col)}); "
                    f"chủ động triển khai các chương trình kích cầu và tối ưu chi phí trong các kỳ thấp điểm để bảo toàn dòng tiền."
                )
                medium = (
                    f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tối ưu hóa kế hoạch vận hành và cân đối nguồn lực đón đầu các đợt cao điểm; "
                    f"chuẩn hóa định mức quanh mức trung bình {_format_insight_currency(mean_val, val_col)}/kỳ và dự phòng công suất linh hoạt theo quý."
                )
                longterm = (
                    f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình hoạch định dự báo nhu cầu thích ứng theo chu kỳ (Dynamic Demand Forecasting); "
                    f"đồng bộ quy trình từ khâu cung ứng đến các kênh phân phối để chủ động thích ứng với biến động thị trường."
                )
        elif entity_type == "geo":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mạng lưới đối tác phân phối địa phương tại thị trường **{top_name}** ({_format_insight_currency(top_val, val_col)}); tối ưu hóa chuỗi cung ứng và logistics xuất nhập khẩu để giảm thiểu chi phí lưu kho và rút ngắn thời gian giao hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh chiến lược bản địa hóa sản phẩm (Market Localization), điều chỉnh khẩu vị và quy cách đóng gói phù hợp với văn hóa tiêu dùng bản địa tại **{top_name}**; mở rộng độ phủ vào các chuỗi siêu thị/bán lẻ trọng điểm."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng quan hệ đối tác chiến lược dài hạn với các tập đoàn bán lẻ quốc tế lớn, thiết lập trung tâm điều phối kho vận khu vực tại **{top_name}** và củng cố vị thế thương hiệu."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mạng lưới đối tác phân phối địa phương tại thị trường **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); tối ưu hóa chuỗi cung ứng và logistics xuất nhập khẩu để giảm thiểu chi phí lưu kho và rút ngắn thời gian giao hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh chiến lược bản địa hóa sản phẩm (Market Localization), điều chỉnh khẩu vị và quy cách đóng gói phù hợp với văn hóa tiêu dùng bản địa; mở rộng độ phủ vào các chuỗi siêu thị/bán lẻ trọng điểm tại **{bot_name}** hướng tới mức chuẩn {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng quan hệ đối tác chiến lược dài hạn với các tập đoàn bán lẻ quốc tế lớn, thiết lập trung tâm điều phối kho vận khu vực (Regional Hub) và củng cố vị thế thương hiệu sô-cô-la cao cấp toàn cầu (dẫn dắt bởi **{top_name}**: {_format_insight_currency(top_val, val_col)})."
        elif entity_type == "team":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát tiến độ hoàn thành hạn ngạch doanh số của đội ngũ **{top_name}** ({_format_insight_currency(top_val, val_col)}); thiết lập cơ chế thi đua và hoa hồng thưởng nóng để kích hoạt động lực bán hàng của từng đại diện thương mại."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá và tối ưu hóa địa bàn kinh doanh (Territory Planning) cùng danh mục khách hàng phụ trách của **{top_name}**; tổ chức đào tạo chuyên sâu về kỹ năng chốt hợp đồng và mở rộng tài khoản doanh nghiệp."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa khung năng lực bán hàng (Sales Competency Framework), xây dựng chính sách đãi ngộ linh hoạt theo hiệu quả kinh doanh và trang bị công cụ hỗ trợ bán hàng AI."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập cơ chế thi đua và hoa hồng thưởng nóng (Incentive) cho đội ngũ **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); tổ chức ngay buổi chuyển giao kinh nghiệm thực chiến (Best-Practice Sharing) từ team dẫn đầu **{top_name}** ({_format_insight_currency(top_val, val_col)}) sang các thành viên có hiệu suất thấp nhất để kích hoạt năng suất bán hàng ngay trong tháng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá và phân chia lại địa bàn kinh doanh (Territory Planning) cùng hạn ngạch doanh số (Quota Allocation) dựa trên tiềm năng thị trường; triển khai chương trình đào tạo kỹ năng bán hàng và xử lý từ chối chuyên sâu cho các đội ngũ bám sát mức chuẩn {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa khung năng lực bán hàng (Sales Competency Framework), xây dựng chính sách đãi ngộ linh hoạt theo hiệu quả kinh doanh và ứng dụng công cụ hỗ trợ bán hàng (Sales Enablement) bằng AI để nâng cao năng suất doanh thu bền vững trên từng đại diện thương mại."
        elif entity_type == "employee" or entity_type == "department" or entity_type == "title" or entity_type == "gender" or is_salary or is_headcount:
            is_salesperson_perf = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
            is_mgr_diversity = (
                any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
                or any("manager" in str(c).lower() for c in df.columns)
            ) and (
                any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
                or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
            )
            if is_mgr_diversity:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát quy hoạch cán bộ kế thừa (Succession Planning) và chuẩn hóa tiêu chuẩn đánh giá bổ nhiệm cấp quản lý tại các phòng ban (dẫn dắt bởi {top_name}: {_format_insight_currency(top_val, val_col)})."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai chương trình phát triển năng lực lãnh đạo (Leadership Development Program) và duy trì chỉ số cân bằng giới trong quy hoạch nguồn cán bộ."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện khung quản trị nhân sự công bằng và chính sách đề bạt minh bạch nhằm xây dựng đội ngũ lãnh đạo bền vững."
            elif is_headcount:
                if is_single_or_tied:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát mức độ đáp ứng khối lượng công việc của đơn vị **{top_name}** ({_format_insight_currency(top_val, val_col)} nhân sự); cân đối giao chỉ tiêu phù hợp với quy mô lực lượng thực tế."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên nhân sự theo nhu cầu vận hành thực tế của **{top_name}**; triển khai đào tạo nâng cao kỹ năng nhằm gia tăng năng suất lao động bình quân."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng kế hoạch quy hoạch nhân sự dài hạn và cơ chế phát triển nhân tài kế thừa cho **{top_name}**."
                elif entity_type in ["department", "title", "gender"]:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát định mức khối lượng công việc và tầm quản trị (Span of Control) tại đơn vị có quy mô nhân sự lớn nhất (**{top_name}**: {_format_insight_currency(top_val, val_col)} nhân sự), đồng thời duy trì mô hình vận hành tinh gọn tại **{bot_name}** ({_format_insight_currency(bot_val, val_col)} nhân sự)."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh số hóa và tự động hóa quy trình nghiệp vụ cho khối hỗ trợ (**{bot_name}**) nhằm nâng cao năng suất xử lý mà không làm phình to biên chế hành chính (G&A Overhead); chuẩn hóa định mức giao việc theo đặc thù chức năng từng khối."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình Hoạch định Nguồn nhân lực Chiến lược (Strategic Workforce Planning) gắn kết chặt chẽ việc mở rộng nhân sự kỹ thuật/vận hành với hiệu suất đầu tư nhân sự (Human Capital ROI)."
                else:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát danh sách {bot_name} ({_format_insight_currency(bot_val, val_col)} nhân sự) để hoàn tất việc phân bổ đội ngũ chính thức; cân đối chỉ tiêu doanh số phù hợp với quy mô lực lượng bán hàng của từng team (dẫn đầu là {top_name}: {_format_insight_currency(top_val, val_col)} nhân viên)."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa định biên nhân sự quanh mức trung bình {_format_insight_currency(mean_val, val_col)} nhân viên/đội; triển khai chương trình đào tạo kỹ năng bán hàng đồng bộ nhằm thu hẹp khoảng cách năng suất."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Thiết lập cơ chế luân chuyển nhân sự linh hoạt theo mùa vụ và tiềm năng thị trường; ứng dụng hệ thống CRM/AI phân tích hiệu suất cá nhân để tối đa hóa doanh thu trên mỗi đại diện kinh doanh."
            elif is_salesperson_perf and not is_salary:
                if is_single_or_tied:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chi tiết danh mục khách hàng và tiến độ xử lý cơ hội bán hàng của nhân sự **{top_name}** ({_format_insight_currency(top_val, val_col)}); tháo gỡ kịp thời các điểm nghẽn tại các khách hàng trọng điểm để đẩy nhanh tiến độ chốt deal."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập hạn ngạch doanh số mục tiêu và kế hoạch mở rộng tệp khách hàng tiềm năng cho **{top_name}**; tối ưu hóa quy trình tư vấn giải pháp và chăm sóc khách hàng sau bán."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng chính sách hoa hồng lũy tiến gắn liền với hiệu quả kinh doanh và ứng dụng trợ lý AI hỗ trợ bán hàng để duy trì đà tăng trưởng doanh số cá nhân bền vững."
                else:
                    urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tổ chức chương trình chuyển giao kinh nghiệm thực chiến từ nhân sự dẫn đầu **{top_name}** ({_format_insight_currency(top_val, val_col)}) cho nhân sự **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); rà soát và tháo gỡ các vướng mắc tại các khách hàng trọng điểm để cải thiện tỷ lệ chốt deal ngay trong tháng."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa hạn ngạch doanh số và cân đối lại danh mục khách hàng phụ trách quanh mức trung bình {_format_insight_currency(mean_val, val_col)}; triển khai đào tạo kỹ năng tư vấn chuyên sâu và xử lý từ chối cho các nhân sự chưa đạt chỉ tiêu."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng chính sách thưởng hoa hồng lũy tiến gắn với hiệu quả kinh doanh cá nhân; ứng dụng trợ lý AI hỗ trợ bán hàng (Sales Enablement) để nâng cao năng suất doanh thu trên từng nhân sự."
            else:
                if is_single_or_tied:
                    if has_max_min and max_val is not None and min_val is not None:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát cơ cấu phân bổ thu nhập nội bộ tại đơn vị/vị trí **{top_name}** (mức lương cao nhất {_format_insight_currency(max_val, max_c)} so với mức lương sàn {_format_insight_currency(min_val, min_c)}, biên độ {_format_insight_currency(top_val, val_col)}); chủ động phỏng vấn gắn kết (stay-interview) và lắng nghe nguyện vọng nhân sự chủ chốt để phòng ngừa rủi ro biến động nhân tài."
                    else:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chính sách lương thưởng và đãi ngộ tại đơn vị/vị trí **{top_name}** ({_format_insight_currency(top_val, val_col)}); chủ động đối thoại và lắng nghe nguyện vọng nhân sự để phòng ngừa rủi ro biến động nhân tài chủ chốt."
                    medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa khung bậc lương (Salary Bands) và lộ trình thăng tiến nghề nghiệp (Career Progression) theo năng lực cho đơn vị **{top_name}**; cân đối lại quỹ lương nội bộ nhằm đảm bảo tính công bằng và cạnh tranh."
                    longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp chính sách bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) và xây dựng thương hiệu nhà tuyển dụng để thu hút nhân tài cấp cao."
                else:
                    is_small_discrete = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0
                    ratio_act = (top_val / bot_val) if bot_val > 0 else 0
                    if is_small_discrete:
                        comp_gap_str = f"{bot_name}: {_format_insight_currency(bot_val, val_col)} so với {top_name}: {_format_insight_currency(top_val, val_col)}"
                    elif ratio_act >= 100:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} so với {bot_name}: {_format_insight_currency(bot_val, val_col)}, quy mô gấp {ratio_act:,.0f} lần"
                    elif ratio_act >= 10:
                        comp_gap_str = f"{top_name}: {_format_insight_currency(top_val, val_col)} so với {bot_name}: {_format_insight_currency(bot_val, val_col)}, quy mô gấp {ratio_act:,.1f} lần"
                    else:
                        comp_gap_str = f"{bot_name}: {_format_insight_currency(bot_val, val_col)} so với {top_name}: {_format_insight_currency(top_val, val_col)}, biên độ chênh lệch {gap_vs_top:.1f}%"
                    if not is_small_discrete and gap_vs_top < 1.0:
                        urgent = f"• **[Duy Trì Ổn Định / 0 - 30 Ngày]**: Ghi nhận hệ thống vận hành xuất sắc và đạt độ bình đẳng/cân bằng gần như tuyệt đối (Chênh lệch chỉ {gap_vs_top:.2f}%, thuộc sai số thống kê ngẫu nhiên giữa **{bot_name}** và **{top_name}**); tiếp tục duy trì chính sách hiện hành, **không phát sinh hành động can thiệp tốn kém chi phí**."
                        medium = f"• **[Trung Hạn - Giám Sát / 1 - 3 Quý Tới]**: Duy trì cơ chế theo dõi định kỳ trong các kỳ đánh giá tiếp theo; tiếp tục chuẩn hóa lộ trình thăng tiến và khung bậc lương quanh mức trung vị {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tiếp tục phát huy chính sách đãi ngộ tổng thể (Total Rewards) và cơ chế bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) để duy trì tính bình đẳng lâu dài."
                    elif not is_small_discrete and gap_vs_top <= 5.0:
                        urgent = f"• **[Theo Dõi Định Kỳ / 0 - 30 Ngày]**: Ghi nhận mức chênh lệch nhẹ ({gap_vs_top:.1f}% giữa **{bot_name}** và **{top_name}**), nằm hoàn toàn trong biên độ kiểm soát cho phép; chưa cần can thiệp khẩn cấp."
                        medium = f"• **[Trung Hạn - Rà Soát Nội Bộ / 1 - 3 Quý Tới]**: Tiến hành rà soát nội bộ trong kỳ đánh giá tiếp theo; chuẩn hóa lộ trình thăng tiến và cân đối lại quỹ lương quanh mức trung vị {_format_insight_currency(median_val, val_col)}."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp chính sách bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) để đảm bảo tính cạnh tranh và công bằng bền vững."
                    else:
                        urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát định mức phân bổ quỹ lương và chính sách đãi ngộ giữa các ngạch/đơn vị ({comp_gap_str}); kiểm toán hiệu suất chi phí nhân sự (Payroll ROI) và phỏng vấn gắn kết nhân sự chủ chốt."
                        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa lộ trình thăng tiến nghề nghiệp (Career Progression) và định biên nhân sự theo nhu cầu thực tế của từng đơn vị quanh mức trung vị {_format_insight_currency(median_val, val_col)}; tái cân bằng ngân sách quỹ lương để đảm bảo tính hiệu quả và công bằng nội bộ."
                        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards), kết hợp cơ chế bổ nhiệm minh bạch dựa trên năng lực (Merit-based Promotion) và tối ưu hóa tầm quản trị (Span of Control)."
        elif entity_type == "product":
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ưu tiên bảo đảm nguồn cung ứng và duy trì mức tồn kho an toàn cho mặt hàng **{top_name}** ({_format_insight_currency(top_val, val_col)}); kiểm soát chặt chẽ kế hoạch luân chuyển hàng hóa để đáp ứng kịp thời nhu cầu khách hàng."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh trưng bày ưu tiên, định giá linh hoạt và bán kèm cho sản phẩm **{top_name}**; tối ưu tốc độ quay vòng hàng tồn kho."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Cải tiến quy cách đóng gói và nghiên cứu mở rộng dòng sản phẩm từ **{top_name}**; chủ động nguồn nhập hàng để giữ vững biên lợi nhuận."
            elif is_pareto:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Ưu tiên bảo đảm nguồn hàng bán chạy nhất **{top_name}** ({_format_insight_currency(top_val, val_col)}); thiết lập gói bán kèm giữa **{top_name}** với các sản phẩm bán chậm hơn để kích cầu và giải phóng vốn lưu động."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh trưng bày nổi bật và gợi ý mua thêm cho top {len(df)} sản phẩm chủ lực (đóng góp ~80% tổng doanh số{cum_val_str}); cân đối lại kế hoạch nhập hàng quanh mức trung bình {_format_insight_currency(mean_val, val_col)}."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tối ưu quy cách đóng gói và đa dạng hóa lựa chọn từ mặt hàng dẫn đầu **{top_name}**; rút ngắn vòng quay nhập hàng bám sát nhu cầu để bảo vệ lợi nhuận."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập gói ưu đãi bán kèm giữa mặt hàng bán chạy **{top_name}** ({_format_insight_currency(top_val, val_col)}) với sản phẩm bán chậm hơn **{bot_name}** ({_format_insight_currency(bot_val, val_col)}); đồng thời kiểm tra tồn kho / hạn dùng của **{bot_name}** để kịp thời giải phóng vốn."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đẩy mạnh điều chỉnh giá linh hoạt và bán kèm tại các kênh bán hàng; cân đối kế hoạch nhập hàng quanh mức trung bình {_format_insight_currency(mean_val, val_col)} để tăng vòng quay hàng tồn."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Cải tiến quy cách đóng gói, đa dạng phân khúc giá và cơ cấu mặt hàng; điều chỉnh nguồn cung bám sát nhu cầu thực tế để giữ ổn định biên lợi nhuận."
        else:
            if is_single_or_tied:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tập trung nguồn lực bảo vệ và phát huy hiệu quả hoạt động tại **{top_name}** ({_format_insight_currency(top_val, val_col)}); rà soát kịp thời các yếu tố phát sinh ảnh hưởng đến hiệu suất vận hành."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình vận hành và tối ưu hóa phân bổ ngân sách tại **{top_name}** dựa trên nhu cầu thực tế."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng lộ trình phát triển danh mục dài hạn, hoàn thiện hệ thống quản trị rủi ro và củng cố vị thế dẫn dắt."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tập trung nguồn lực bảo vệ và phát huy thế mạnh của {top_name} ({_format_insight_currency(top_val, val_col)}), đồng thời rà soát và khắc phục các điểm nghẽn hiệu quả tại nhóm {bot_name} ({_format_insight_currency(bot_val, val_col)})."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cơ cấu quy trình phân bổ nguồn lực dựa trên mức trung bình {_format_insight_currency(mean_val, val_col)}; thiết lập các chuẩn mực vận hành đồng bộ giữa các đơn vị."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng lộ trình phát triển danh mục dài hạn, hoàn thiện hệ thống quản trị rủi ro và củng cố vị thế dẫn dắt thị trường."

    return f"{urgent}\n\n{medium}\n\n{longterm}"

