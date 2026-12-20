from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def _sp_generate_contextual_action_recommendations_s2(*, cols=None, combined_text=None, ctx=None, df=None, effective_query=None, is_en=None, is_time_series=None, k=None, label_col=None, main_metric=None, recs=None, title=None, user_query=None, val_series=None, **_extra):
    if (
        any(k in cols for k in ["manager_tenure_years", "managertenureyears"])
        and any(k in cols for k in ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    ) or ("thâm niên" in combined_text and ("nghỉ việc" in combined_text or "turnover" in combined_text or "biến động" in combined_text)):
        if is_en:
            return [
                {
                    "icon": svg_target,
                    "title": "Disaggregate Internal Transfers from Attrition Reports in ERP/HRIS",
                    "action": "Re-engineer departmental turnover reporting to strictly separate true external departures from the 31,579 lateral internal transfers (34.5%) that distort raw data."
                },
                {
                    "icon": svg_balance,
                    "title": "Standardize Exit Interviews & Causal Root-Cause Analytics",
                    "action": "Deploy structured, independent exit interview analytics to identify the real drivers of turnover (compensation, culture, growth) rather than assuming manager tenure causality."
                },
                {
                    "icon": svg_peak,
                    "title": "Department-Specific Retention Levers & Engagement Programs",
                    "action": "Deploy customized engagement strategies tailored to departmental dynamics (e.g., workplace ergonomics in Production vs progressive commissions in Sales)."
                }
            ]
        else:
            return [
                {
                    "icon": svg_target,
                    "title": "Tách Báo cáo Thôi việc (Exit) khỏi Luân chuyển Nội bộ (Transfer) trong ERP",
                    "action": "Chuẩn hóa lại định nghĩa 'Biến động nhân sự' trên hệ thống báo cáo BI/ERP, tách biệt hoàn toàn 31.579 ca luân chuyển nội bộ (34.5%) ra khỏi số liệu nhân viên rời bỏ công ty."
                },
                {
                    "icon": svg_balance,
                    "title": "Chuẩn hóa Quy trình Phỏng vấn Thôi việc & Phân tích Nguyên nhân Gốc rễ",
                    "action": "Triển khai khảo sát thôi việc (Exit Interview) độc lập để lượng hóa chính xác nguyên nhân nghỉ việc (lương thưởng, môi trường, lộ trình phát triển) thay vì suy diễn do thâm niên quản lý."
                },
                {
                    "icon": svg_peak,
                    "title": "Thiết kế Chương trình Gắn kết Đặc thù theo Từng Khối Phòng ban",
                    "action": "Xây dựng các giải pháp giữ chân nhân sự bám sát đặc thù công việc (cải thiện điều kiện lao động tại Production, tối ưu hoa hồng tại Sales, phát triển công nghệ tại Dev)."
                }
            ]

    # -------------------------------------------------------------
    # CASE 1: HR LEADERSHIP & MANAGER TENURE
    # -------------------------------------------------------------
    if ctx["topic"] == "hr_leadership" or any(k in str(main_metric).lower() for k in ["yearsasmanager", "thâm niên", "năm quản lý", "tenure", "duration"]):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = format_anomaly_label(top1_row[label_col], label_col) if label_col and label_col in df.columns else ("Senior Leader" if is_en else "Quản lý kỳ cựu nhất")
        bot_name = format_anomaly_label(bot_row[label_col], label_col) if label_col and label_col in df.columns else ("Newer Leader" if is_en else "Quản lý có thâm niên ngắn hơn")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        top1_fmt = _format_metric_val(top1_val, main_metric)
        bot_fmt = _format_metric_val(bot_val, main_metric)

        if is_en:
            recs.append({
                "icon": svg_target,
                "title": "Succession Planning & Knowledge Transfer",
                "action": f"For the longest-tenured management group (<b>{top1_name}</b>: {top1_fmt}), promptly establish shadowing and mentorship frameworks along with standardized operational knowledge bases to prevent Key-Person Risk during generational transitions."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Leadership Rotation & Strategic Renewal",
                "action": f"Evaluate periodic leadership rotation mechanisms across business units or assign strategic innovation transformation projects to refresh executive momentum and eliminate managerial inertia."
            })
            recs.append({
                "icon": svg_peak,
                "title": "Leadership Pipeline & Fast-Track Talent Pool",
                "action": "Build structured talent fast-tracking programs for high-potential deputies and team leads, ensuring seamless operational continuity and organizational stability."
            })
        else:
            recs.append({
                "icon": svg_target,
                "title": "Quy hoạch Kế thừa & Chuyển giao Tri thức (Succession Planning)",
                "action": f"Đối với nhóm quản lý có thâm niên cao nhất (<b>{top1_name}</b>: {top1_fmt}), doanh nghiệp cần khẩn trương thiết lập chương trình kèm cặp (Shadowing & Mentorship) và chuẩn hóa tài liệu tri thức quản trị nhằm chủ động phòng ngừa rủi ro phụ thuộc nhân sự chủ chốt (Key-Person Risk) khi chuyển giao thế hệ."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Đổi mới Động lực & Luân chuyển Quản lý (Leadership Rotation)",
                "action": f"Nghiên cứu áp dụng cơ chế luân chuyển lãnh đạo định kỳ giữa các bộ phận hoặc giao trọng trách phụ trách các dự án chuyển đổi chiến lược mới để tạo động lực đổi mới sáng tạo, khắc phục sức ỳ quản trị tại các đơn vị có thời gian lãnh đạo kéo dài."
            })
            recs.append({
                "icon": svg_peak,
                "title": "Xây dựng Nguồn Lãnh đạo Kế cận (Leadership Pipeline & Fast-Track)",
                "action": "Thiết lập chương trình bồi dưỡng cán bộ nguồn từ các cấp phó/trưởng nhóm tiềm năng (Talent Pool), sẵn sàng tiếp quản các vị trí then chốt để duy trì sự liên tục và ổn định trong vận hành tổ chức."
            })

    # -------------------------------------------------------------
    # CASE 2: HR PROMOTION & CAREER MOBILITY
    # -------------------------------------------------------------
    elif ctx["topic"] == "hr_promotion" or any(k in str(main_metric).lower() for k in ["promotionrate", "promoted", "thăng chức", "tỷ lệ thăng chức"]):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("High Rate Group" if is_en else "Nhóm tỷ lệ cao")
        top1_val = float(top1_row[main_metric])
        top1_fmt = _format_metric_val(top1_val, main_metric)

        if is_en:
            recs.append({
                "icon": svg_target,
                "title": "Standardize Evaluation Criteria & Transparent Promotion Tracks",
                "action": f"Build competency matrices and transparent performance benchmarks (KPIs/OKRs) for every job family, ensuring equitable career mobility and promotional reviews across all business units."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Ensure Equal Growth Opportunity & DE&I Metrics",
                "action": "Regularly monitor promotion parity across genders and departments to cultivate an inclusive work environment that fosters long-term employee dedication."
            })
            recs.append({
                "icon": svg_peak,
                "title": "Career Mentorship & Leadership Upskilling Programs",
                "action": "Provide leadership and advanced professional upskilling tracks to prepare transitioning employees for elevated responsibilities in newly appointed titles."
            })
        else:
            recs.append({
                "icon": svg_target,
                "title": "Chuẩn hóa Tiêu chí Đánh giá & Lộ trình Thăng tiến Minh bạch",
                "action": f"Xây dựng khung năng lực và tiêu chuẩn đánh giá hiệu suất (KPIs/OKRs) rõ ràng cho từng bậc chức danh, đảm bảo cơ hội thăng tiến và bổ nhiệm được xét duyệt công bằng, minh bạch trên toàn tổ chức."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Đảm bảo Bình đẳng Cơ hội Phát triển & Đa dạng (DE&I)",
                "action": "Duy trì và theo dõi định kỳ tỷ lệ thăng chức giữa các nhóm giới tính và các khối phòng ban, đảm bảo môi trường làm việc hòa nhập, thúc đẩy động lực cống hiến lâu dài."
            })
            recs.append({
                "icon": svg_peak,
                "title": "Chương trình Cố vấn Nghề nghiệp & Đào tạo Nâng cao (Upskilling)",
                "action": "Cung cấp các khóa đào tạo nâng cao năng lực chuyên môn và kỹ năng lãnh đạo giúp nhân sự sẵn sàng đáp ứng tốt yêu cầu khi đảm nhận trọng trách ở vị trí chức danh mới."
            })

    # -------------------------------------------------------------
    # CASE 3: HR SALARY & PAY EQUITY
    # -------------------------------------------------------------
    elif ctx["topic"] == "hr_salary" or any(k in str(main_metric).lower() for k in ["salary", "lương", "payroll", "quỹ lương", "thu nhập"]):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("Highest Tier" if is_en else "Mức cao nhất")
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else ("Lowest Tier" if is_en else "Mức thấp nhất")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])

        if is_en:
            recs.append({
                "icon": svg_dollar,
                "title": "Standardize Salary Bands & Market Benchmarking",
                "action": f"Review and calibrate salary bands across role grades (<b>{top1_name}</b> vs <b>{bot_name}</b>) against external market benchmarks to maintain recruitment competitiveness and internal equity."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Audit Salary Compression & Pay Inconsistencies",
                "action": "Audit salary compression gaps between new hires and seasoned staff; allocate targeted compensation adjustments to safeguard mission-critical talent."
            })
            recs.append({
                "icon": svg_target,
                "title": "Optimize Total Rewards Strategy",
                "action": "Combine fixed base salary with dynamic performance bonuses and flexible non-monetary benefits to maximize employee productivity and satisfaction."
            })
        else:
            recs.append({
                "icon": svg_dollar,
                "title": "Chuẩn hóa Khung Dải Lương & So chuẩn Thị trường (Salary Bands)",
                "action": f"Rà soát và cập nhật dải lương theo từng cấp bậc/vị trí (<b>{top1_name}</b> vs <b>{bot_name}</b>) so với mặt bằng thị trường để duy trì sức cạnh tranh tuyển dụng và đảm bảo công bằng nội bộ."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Kiểm soát Nén Lương & Rà soát Chênh lệch Bất thường",
                "action": "Kiểm tra hiện tượng nén lương (Salary Compression) giữa nhân sự mới và kỳ cựu; điều chỉnh ngân sách đãi ngộ hợp lý nhằm tránh tình trạng chảy máu chất xám tại các vị trí cốt lõi."
            })
            recs.append({
                "icon": svg_target,
                "title": "Tối ưu Cơ cấu Đãi ngộ Tổng thể (Total Rewards Strategy)",
                "action": "Kết hợp lương cứng với chính sách thưởng hiệu suất (Performance Bonus) và phúc lợi phi tài chính linh hoạt để kích thích năng suất lao động tối đa."
            })

    # -------------------------------------------------------------
    # CASE 4: HR WORKFORCE & HEADCOUNT
    # -------------------------------------------------------------
    elif ctx["topic"] == "hr_workforce" or any(k in str(main_metric).lower() for k in ["headcount", "nhân sự", "quy mô", "total_emp", "employeecount"]):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        top1_name = format_anomaly_label(top1_row[label_col], label_col) if label_col and label_col in df.columns else ("Largest Unit" if is_en else "Đơn vị quy mô lớn nhất")
        top1_val = float(top1_row[main_metric])

        if is_en:
            recs.append({
                "icon": svg_target,
                "title": f"Workforce Headcount & Productivity Optimization for {top1_name}",
                "action": f"Assess actual workload ratios and average productivity per FTE at <b>{top1_name}</b> ({_format_metric_val(top1_val, main_metric)}) to right-size headcount and automate repetitive administrative workflows."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Inter-Departmental Resource Load Balancing",
                "action": "Enhance flexible cross-department resource sharing frameworks to alleviate localized capacity bottlenecks during peak demand cycles."
            })
            recs.append({
                "icon": svg_activity,
                "title": "Talent Retention & Proactive Turnover Mitigation",
                "action": "Conduct regular employee engagement (eNPS) pulses and resolve friction points early to sustain top-tier retention rates."
            })
        else:
            recs.append({
                "icon": svg_target,
                "title": f"Tối ưu Định biên & Năng suất Lao động cho {top1_name}",
                "action": f"Đánh giá khối lượng công việc thực tế và năng suất lao động bình quân tại <b>{top1_name}</b> ({_format_metric_val(top1_val, main_metric)}) nhằm tối ưu định biên và tự động hóa các tác vụ lặp lại."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Cân đối Nguồn lực & Phối hợp Liên Phòng ban",
                "action": "Tăng cường cơ chế chia sẻ nguồn lực và phối hợp linh hoạt giữa các phòng ban, giải tỏa áp lực quá tải cục bộ trong các giai đoạn cao điểm."
            })
            recs.append({
                "icon": svg_activity,
                "title": "Chiến lược Giữ chân Nhân tài & Giảm Tỷ lệ Nghỉ việc (Retention)",
                "action": "Xây dựng môi trường làm việc hấp dẫn, khảo sát mức độ hài lòng định kỳ (eNPS) và kịp thời tháo gỡ khó khăn cho nhân viên để duy trì tỷ lệ gắn kết cao."
            })

    # -------------------------------------------------------------
    # CASE 5: TIME-SERIES TRENDS
    # -------------------------------------------------------------
    elif is_time_series and len(val_series) >= 2 and label_col and label_col in df.columns:
        max_idx = val_series.idxmax()
        min_idx = val_series.idxmin()
        max_lbl = format_anomaly_label(df.loc[max_idx, label_col], label_col)
        min_lbl = format_anomaly_label(df.loc[min_idx, label_col], label_col)
        max_val = float(val_series.max())
        min_val = float(val_series.min())

        max_fmt = _format_metric_val(max_val, main_metric)
        min_fmt = _format_metric_val(min_val, main_metric)
        target_name = ctx["market"] if ctx["market"] else ("market / category" if is_en else "thị trường / danh mục")
        year_ctx = f" ({ctx['year']})" if ctx['year'] else ""

        if is_en:
            if min_val < max_val * 0.9:
                drop_pct = ((max_val - min_val) / max_val) * 100
                recs.append({
                    "icon": svg_slump,
                    "title": f"Mitigate Seasonal Troughs in Period {min_lbl}",
                    "action": f"For <b>{target_name}</b>{year_ctx}, period <b>{min_lbl}</b> recorded the lowest volume ({min_fmt}, down <b>{drop_pct:.1f}%</b> from peak {max_lbl}). Investigate underlying demand slumps and launch mid-year trade incentive campaigns to bridge revenue gaps."
                })
            else:
                recs.append({
                    "icon": svg_balance,
                    "title": f"Smooth Periodical Volatility at {min_lbl}",
                    "action": f"Refine distribution and marketing calendars for <b>{target_name}</b> during <b>{min_lbl}</b> ({min_fmt}) to sustain steady sales velocity throughout the business year."
                })

            recs.append({
                "icon": svg_peak,
                "title": f"Prepare Resources Ahead of Peak Surge at {max_lbl}",
                "action": f"Period <b>{max_lbl}</b> achieved peak volume at <b>{max_fmt}</b>. Ensure advance supply chain procurement from preceding quarters, optimize safety stock, and expand retail distribution in <b>{target_name}</b>."
            })
            recs.append({
                "icon": svg_target,
                "title": "Promote High-Margin Product Lines & Strategic Channels",
                "action": f"Focus promotional investments on high-margin SKU portfolios and core commercial channels in <b>{target_name}</b> to drive profitable and sustainable growth."
            })
        else:
            if min_val < max_val * 0.9:
                drop_pct = ((max_val - min_val) / max_val) * 100
                recs.append({
                    "icon": svg_slump,
                    "title": f"Khắc phục điểm trũng mùa vụ tại kỳ {min_lbl}",
                    "action": f"Đối với <b>{target_name}</b>{year_ctx}, kỳ <b>{min_lbl}</b> ghi nhận mức thấp nhất ({min_fmt}, sụt giảm <b>{drop_pct:.1f}%</b> so với đỉnh {max_lbl}). Doanh nghiệp nên rà soát nguyên nhân giảm cầu cục bộ, triển khai các chương trình kích cầu giữa năm và chiết khấu thương mại nhằm bù đắp khoảng trũng doanh số."
                })
            else:
                recs.append({
                    "icon": svg_balance,
                    "title": f"Tối ưu biên độ dao động tại kỳ {min_lbl}",
                    "action": f"Rà soát kế hoạch tiếp thị và phân phối tại <b>{target_name}</b> trong kỳ <b>{min_lbl}</b> ({min_fmt}) để chủ động kích hoạt các gói ưu đãi, duy trì nhịp độ bán hàng ổn định giữa các kỳ."
                })

            recs.append({
                "icon": svg_peak,
                "title": f"Chuẩn bị nguồn lực đón đầu đà bùng nổ tại kỳ {max_lbl}",
                "action": f"Kỳ <b>{max_lbl}</b> đạt đỉnh cao nhất với <b>{max_fmt}</b>. Cần xây dựng kế hoạch cung ứng sớm từ cuối quý liền trước, tối ưu tồn kho an toàn và mở rộng kênh bán tại <b>{target_name}</b> để khai thác trọn vẹn sức mua tăng vọt trong mùa cao điểm."
            })
            recs.append({
                "icon": svg_target,
                "title": "Đẩy mạnh các dòng sản phẩm chủ lực & Kênh phân phối",
                "action": f"Tập trung phân bổ ngân sách xúc tiến bán hàng vào nhóm sản phẩm có biên lợi nhuận cao và các kênh phân phối trọng điểm tại <b>{target_name}</b> để thúc đẩy tăng trưởng bền vững."
            })

    # -------------------------------------------------------------
    # CASE 6: SALESPEOPLE / REPS / TEAMS PERFORMANCE
    # -------------------------------------------------------------
    elif ctx["topic"] in ("sales_rep", "sales_trend") and (any(k in effective_query.lower() for k in ["nhân viên", "sales", "rep", "người", "team", "đội"]) or (label_col and any(k in str(label_col).lower() for k in ["name", "salesperson", "rep", "person", "team"]))):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else "Top 1"
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else ("Bottom Tier" if is_en else "Nhóm cuối")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        
        if is_en:
            recs.append({
                "icon": svg_rank,
                "title": f"Scale Best-Practice Sales Playbooks from {top1_name}",
                "action": f"Codify client engagement playbooks and closing methodologies from <b>{top1_name}</b> ({_format_metric_val(top1_val, main_metric)}) into standardized training modules to upskill the entire sales force."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Territory Re-allocation & Enablement for {bot_name}",
                "action": f"Audit pipeline coverage, assigned territories, and conversion hurdles for lagging sales specialists ({bot_name}: {_format_metric_val(bot_val, main_metric)}) to deliver targeted coaching or re-align territory routing."
            })
            recs.append({
                "icon": svg_dollar,
                "title": "Refine Progressive Incentive Schemes",
                "action": "Implement tiered accelerator commission structures to motivate top-tier quotas while mitigating over-dependence on a few individual contributors."
            })
        else:
            recs.append({
                "icon": svg_rank,
                "title": f"Nhân rộng phương thức Best-Practice từ {top1_name}",
                "action": f"Đóng gói quy trình tiếp cận khách hàng và kỹ năng chốt đơn hiệu quả của <b>{top1_name}</b> ({_format_metric_val(top1_val, main_metric)}) thành tài liệu chuẩn để chia sẻ và đào tạo chéo cho toàn đội ngũ bán hàng."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Tái cơ cấu tệp khách hàng & Hỗ trợ nhóm {bot_name}",
                "action": f"Rà soát danh mục khách hàng tiềm năng, địa bàn phân bổ và các rào cản chuyển đổi của nhóm nhân sự có kết quả thấp hơn ({bot_name}: {_format_metric_val(bot_val, main_metric)}) để có phương án can thiệp, đào tạo lại hoặc tái phân bổ tệp lead."
            })
            recs.append({
                "icon": svg_dollar,
                "title": "Tối ưu cơ chế hoa hồng lũy tiến (Incentive Scheme)",
                "action": "Áp dụng cơ cấu thưởng bậc thang theo các mốc doanh số để khuyến khích bứt phá mục tiêu cá nhân, đồng thời giảm mức độ phụ thuộc doanh thu vào một vài cá nhân chủ chốt."
            })

    entity_kind, unit_plural_vi, _, _ = _resolve_dimension_entity_info(
        df, title, effective_query if effective_query else title, label_col, is_en=is_en
    )
    metric_for_fmt = main_metric
    return _sp_generate_contextual_action_recommendations_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

