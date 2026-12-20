from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def ___generate_data_grounded_hypotheses_step_3_blk_1_blk_1(*, _format_insight_currency=None, bot_r=None, c=None, cols_str=None, df=None, h1=None, h2=None, is_en=None, k=None, name_col=None, q_low=None, t_col=None, top_r=None, user_query=None, val_col=None, **_extra):
    df_eval = df.copy()
    df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
    sorted_eval = df_eval.sort_values(by=val_col, ascending=False)
    top_r = sorted_eval.iloc[0]
    bot_r = sorted_eval.iloc[-1]
    top_name = format_entity_label(top_r[name_col])
    top_v = float(top_r[val_col])
    bot_name = format_entity_label(bot_r[name_col])
    bot_v = float(bot_r[val_col])
    spread_diff = top_v - bot_v
    gap_vs_top = (spread_diff / top_v * 100) if top_v > 0 else 0
    lead_vs_bot = (spread_diff / bot_v * 100) if bot_v > 0 else 0
    ratio_vs_bot = (top_v / bot_v) if bot_v > 0 else 0
    lead_ent_word = "năm dẫn đầu" if (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100) else "vị trí dẫn đầu"
    lead_ent_word_en = "peak year" if (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100) else "leader"
    if ratio_vs_bot >= 100:
        scale_cmp_vi = f"gấp {ratio_vs_bot:,.0f} lần"
        scale_cmp_en = f"{ratio_vs_bot:,.0f}x higher than"
        gap_safe_vi = f"quy mô {lead_ent_word} gấp {ratio_vs_bot:,.0f} lần"
        gap_safe_en = f"{lead_ent_word_en} scale is {ratio_vs_bot:,.0f}x higher"
    elif ratio_vs_bot >= 10:
        scale_cmp_vi = f"gấp {ratio_vs_bot:,.1f} lần"
        scale_cmp_en = f"{ratio_vs_bot:,.1f}x higher than"
        gap_safe_vi = f"quy mô {lead_ent_word} gấp {ratio_vs_bot:,.1f} lần"
        gap_safe_en = f"{lead_ent_word_en} scale is {ratio_vs_bot:,.1f}x higher"
    elif ratio_vs_bot >= 2:
        scale_cmp_vi = f"gấp {ratio_vs_bot:,.2f} lần (chênh lệch {gap_vs_top:,.1f}%)"
        scale_cmp_en = f"{ratio_vs_bot:,.2f}x higher ({gap_vs_top:,.1f}% spread) than"
        gap_safe_vi = f"thấp hơn {gap_vs_top:,.1f}% so với {lead_ent_word}"
        gap_safe_en = f"{gap_vs_top:,.1f}% lower than {lead_ent_word_en}"
    else:
        scale_cmp_vi = f"cao hơn +{lead_vs_bot:,.1f}% (biên độ {gap_vs_top:,.1f}%)"
        scale_cmp_en = f"+{lead_vs_bot:,.1f}% higher ({gap_vs_top:,.1f}% spread) than"
        gap_safe_vi = f"thấp hơn {gap_vs_top:,.1f}% so với {lead_ent_word}"
        gap_safe_en = f"{gap_vs_top:,.1f}% lower than {lead_ent_word_en}"
    is_single_or_tied = (len(df) == 1 or top_name == bot_name or spread_diff <= 0 or gap_vs_top < 0.01)

    # 3A1. Quản lý & Bình đẳng Giới trong Ban Quản lý / Trưởng phòng (Leadership Diversity & ESG Parity)
    is_mgr_diversity = (
        any(k in q_low for k in ["dept_manager", "manager", "quản lý", "trưởng phòng", "ban quản lý", "lãnh đạo"])
        or any("manager" in str(c).lower() for c in df.columns)
    ) and (
        any(k in cols_str for k in ["gender", "giới tính", "sex", "male", "female", "nam", "nữ"])
        or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
    )
    if is_mgr_diversity:
        if is_en:
            h1 = f"• **Leadership Diversity & ESG Governance Parity**: Gender representation across departmental management cohorts ({top_name}: {_format_insight_currency(top_v, val_col)}) underscores enterprise governance alignment with modern ESG diversity benchmarks and meritocratic promotion pathways."
            h2 = f"• **Historical Appointment Cycles & Succession Pipeline**: Differences across units reflect historical rotational appointment cycles and small managerial cohort sample sizes rather than systemic disparity, emphasizing the strategic value of a balanced leadership succession pipeline."
        else:
            h1 = f"• **Cân bằng Bình đẳng Giới trong Quản lý**: Cơ cấu giới tính trong ban quản lý các phòng ban ({top_name}: {_format_insight_currency(top_v, val_col)}) phản ánh cam kết nhất quán của doanh nghiệp về bình đẳng cơ hội thăng tiến và phát triển nhân sự dựa trên năng lực."
            h2 = f"• **Đặc thù Quy mô Bổ nhiệm Lịch sử & Quy hoạch Kế thừa**: Sự phân bổ tại từng phòng ban bắt nguồn từ số lượng vị trí trưởng phòng hữu hạn qua các nhiệm kỳ lịch sử, khẳng định tầm quan trọng của việc xây dựng đội ngũ kế cận bền vững."
        return (True, (f"{h1}\n\n{h2}"))

    # 3A. Giới tính (Gender)
    is_gender = any(k in cols_str for k in ["gender", "giới tính", "sex"]) or any(k in q_low for k in ["giới tính", "nam", "nữ", "gender", "male", "female"])
    if is_gender:
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Job Family & Seniority Distribution**: The **{top_name}** group recorded at {_format_insight_currency(top_v, val_col)}, reflecting managerial tenure accumulation and specialist grade distribution."
                h2 = f"• **Candidate Pipeline & Pay Equity Governance**: Reflects enterprise commitment to pay parity and career advancement governance."
            else:
                h1 = f"• **Cơ cấu Phân bổ Chức danh & Thâm niên Quản lý**: Nhóm **{top_name}** ghi nhận mức {_format_insight_currency(top_v, val_col)}, phản ánh tỷ lệ phân bổ các cấp bậc chuyên môn và số năm thâm niên tích lũy tại tổ chức."
                h2 = f"• **Đặc thù Nguồn cung Ứng viên & Chính sách Bình đẳng**: Phản ánh cam kết của doanh nghiệp trong việc thúc đẩy công bằng cơ hội phát triển nghề nghiệp và đãi ngộ theo năng lực."
            return (True, (f"{h1}\n\n{h2}"))
        
        is_small_sample = (top_v <= 5 and float(top_v).is_integer()) or bot_v == 0
        if is_en:
            gap_str = f"{_format_insight_currency(bot_v, val_col)} vs {_format_insight_currency(top_v, val_col)}" if is_small_sample else f"{_format_insight_currency(bot_v, val_col)}, {gap_safe_en}"
            h1 = f"• **Job Family & Seniority Distribution**: The variance between **{top_name}** ({_format_insight_currency(top_v, val_col)}) and **{bot_name}** ({gap_str}) stems from historical tenure accumulation and specialist grade distribution."
            h2 = f"• **Candidate Pipeline & Pay Equity Governance**: This distribution reflects external industry talent pools across specialized divisions and active enterprise governance around compensation parity."
        else:
            gap_str = f"ở mức {_format_insight_currency(bot_v, val_col)} so với nhóm dẫn đầu {_format_insight_currency(top_v, val_col)}" if is_small_sample else f"{gap_safe_vi}"
            h1 = f"• **Cơ cấu Phân bổ Chức danh & Thâm niên Quản lý**: Chênh lệch giữa nhóm **{top_name}** ({_format_insight_currency(top_v, val_col)}) và nhóm **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {gap_str}) thường bắt nguồn từ tỷ lệ phân bổ các vị trí chuyên môn cao hoặc số năm thâm niên tích lũy tại tổ chức."
            h2 = f"• **Đặc thù Nguồn cung Ứng viên & Chính sách Bình đẳng**: Tỷ lệ cơ cấu phản ánh nguồn cung ứng viên lịch sử trong từng chuyên ngành và cam kết của doanh nghiệp trong việc thúc đẩy công bằng cơ hội phát triển nghề nghiệp."
        return (True, (f"{h1}\n\n{h2}"))

    # Phân biệt Tổng Quỹ Lương / Định biên (Total Payroll / Headcount Scale) vs Lương Trung Bình (Average Compensation)
    val_col_low = str(val_col).lower()
    is_total_payroll_or_scale = (
        any(k in val_col_low for k in ["total", "tổng", "sum", "quỹ lương", "payroll", "headcount", "số lượng", "count"])
        or any(k in q_low for k in ["tổng quỹ lương", "quỹ lương", "tổng lương", "total payroll", "tổng chi phí lương", "số lượng nhân sự", "định biên"])
        or (top_v >= 1_000_000 and any(k in val_col_low + " " + q_low for k in ["salary", "lương", "payroll", "thu nhập"]))
    ) and not any(k in val_col_low for k in ["avg", "average", "trung bình", "bình quân", "mean", "median"])

    # 3B. Chức danh (Titles / Roles)
    is_title = any(k in cols_str for k in ["title", "chức danh", "position"]) or any(k in q_low for k in ["chức danh", "vị trí", "title"])
    if is_title:
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Accountability Scope & Decision-Making Complexity**: Position **{top_name}** recorded at {_format_insight_currency(top_v, val_col)}, corresponding to specialized execution scope and decision-making complexity."
                h2 = f"• **Merit Progression & Key Talent Retention**: Compensation benchmarks provide key financial incentives for career ladders and leadership retention."
            else:
                h1 = f"• **Phân cấp Trách nhiệm & Biên độ Quyết định Quản lý**: Vị trí **{top_name}** ghi nhận mức {_format_insight_currency(top_v, val_col)}, thể hiện mức độ rủi ro trách nhiệm cao và yêu cầu kinh nghiệm điều hành chuyên sâu."
                h2 = f"• **Đòn bẩy Tài chính & Giữ chân Nhân sự Cốt lõi**: Mức thu nhập đóng vai trò đòn bẩy tài chính quan trọng để tạo động lực thăng tiến nội bộ và giữ chân nhân tài đầu ngành."
            return (True, (f"{h1}\n\n{h2}"))
        if is_total_payroll_or_scale:
            if is_en:
                h1 = f"• **Organizational Pyramid & Core Workforce Concentration**: **{top_name}** accounts for the largest scale ({_format_insight_currency(top_v, val_col)}), reflecting an organizational pyramid heavily concentrated in core senior execution and specialist roles."
                h2 = f"• **Headcount Allocation vs. Lean Management Span**: The scale of **{top_name}** is {scale_cmp_en} **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, net spread of {_format_insight_currency(spread_diff, val_col)}), driven by the structural ratio between a broad specialist workforce and a lean managerial cohort rather than individual pay disparity."
            else:
                h1 = f"• **Cấu trúc Tháp Nhân sự & Trọng tâm Định biên Tổ chức**: Ngạch **{top_name}** chiếm quy mô lớn nhất ({_format_insight_currency(top_v, val_col)}), phản ánh đặc thù cấu trúc tháp nhân sự tập trung đông đảo lực lượng chuyên viên cao cấp trực tiếp vận hành chuyên môn."
                h2 = f"• **Phân bổ Quỹ lương Theo Quy mô Định biên (Headcount Leverage)**: Quy mô của **{top_name}** {scale_cmp_vi} so với **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, chênh lệch tuyệt đối {_format_insight_currency(spread_diff, val_col)}) bắt nguồn từ tỷ lệ định biên nhân sự áp đảo của khối chuyên môn so với số lượng vị trí quản lý tinh gọn (Span of Control), đòi hỏi trọng tâm kiểm soát ngân sách quỹ lương phải đặt tại các ngạch đông nhân sự."
        else:
            if is_en:
                h1 = f"• **Accountability Scope & Job Grading**: **{top_name}** commands the highest average benchmark ({_format_insight_currency(top_v, val_col)}), corresponding to strategic decision accountability and leadership complexity."
                h2 = f"• **Salary Band Progression & Talent Retention**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline), this compensation spread establishes a clear career progression incentive to retain high-performing specialists."
            else:
                h1 = f"• **Phân cấp Trách nhiệm & Giá trị Công việc (Job Grading)**: Vị trí **{top_name}** dẫn đầu mặt bằng đãi ngộ ({_format_insight_currency(top_v, val_col)}), tương xứng với phạm vi trách nhiệm điều hành và độ phức tạp trong ra quyết định."
                h2 = f"• **Biên độ Đãi ngộ & Động lực Thăng tiến Nội bộ**: Khoảng cách thu nhập {scale_cmp_vi} giữa vị trí **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, chênh lệch tuyệt đối {_format_insight_currency(spread_diff, val_col)}) thiết lập phân tầng thang bảng lương rõ nét, tạo động lực tài chính cho lộ trình thăng tiến nghề nghiệp và giữ chân nhân sự cốt lõi."
        return (True, (f"{h1}\n\n{h2}"))

    # 3C. Phòng ban (Departments)
    is_dept = (
        (any(k in cols_str for k in ["dept_name", "department_name", "phòng ban", "bộ phận"]) or any(k in q_low for k in ["phòng ban", "bộ phận"]))
        and not any(k in str(name_col).lower() for k in ["fullname", "full_name", "name", "tên", "họ và tên", "salesperson", "emp_no", "first_name", "last_name", "employee", "nhân sự", "nhân viên"])
        and not any(k in q_low for k in ["nhân viên", "nhân sự", "ai là", "top nhân viên", "thâm niên làm việc", "salesperson", "employee", "người"] if "quy mô nhân sự" not in q_low and "số lượng nhân sự" not in q_low and "số lượng nhân viên" not in q_low and "đông nhân viên" not in q_low and "ít nhân viên" not in q_low)
        and detect_analysis_entity_type(df, user_query=user_query, name_col=name_col) == "department"
    )
    if is_dept:
        is_dept_hc = any(k in str(val_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng", "quy mô"]) and not any(k in str(val_col).lower() for k in ["salary", "lương", "payroll", "quỹ"])
        if len(df) == 1:
            if is_en:
                h1 = f"• **Strategic Breadth & Functional Specialization**: **{top_name}** operates across highly varied job grades ({_format_insight_currency(top_v, val_col)}), reflecting its core functional mandate."
                h2 = f"• **Resource Alignment & Governance**: Departmental scale aligns with approved operating plans and long-term talent retention priorities."
            else:
                h1 = f"• **Đặc thù Chức năng & Quy mô Trọng yếu**: Phòng ban **{top_name}** ghi nhận mức **{_format_insight_currency(top_v, val_col)}**, phản ánh vai trò nòng cốt trong chuỗi vận hành của doanh nghiệp."
                h2 = f"• **Định biên Nguồn lực & Quản trị Hiệu suất**: Cơ cấu phân bổ hiện tại bám sát kế hoạch định biên và mục tiêu tối ưu hóa hiệu suất dài hạn."
            return (True, (f"{h1}\n\n{h2}"))
        if is_dept_hc:
            if is_en:
                h1 = f"• **Value-Chain Staffing Structure (Core R&D/Operations vs. Lean Back-Office)**: Department **{top_name}** holds the largest workforce ({_format_insight_currency(top_v, val_col)}), reflecting high engineering/operational headcount density required for core product delivery."
                h2 = f"• **Process Automation & Lean G&A Governance**: Standing {scale_cmp_en} **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, net difference of {_format_insight_currency(spread_diff, val_col)}), this variance reflects a healthy organizational design where support functions (**{bot_name}**) remain lean and highly automated to minimize corporate overhead."
            else:
                h1 = f"• **Phân bổ Định biên Theo Chuỗi Giá trị (Khối Kỹ thuật Cốt lõi vs. Khối Hỗ trợ Tinh gọn)**: Phòng ban **{top_name}** nắm giữ quy mô nhân sự lớn nhất ({_format_insight_currency(top_v, val_col)}), phản ánh đặc thù khối kỹ thuật – phát triển sản phẩm đòi hỏi lực lượng chuyên viên và kỹ sư đông đảo để trực tiếp vận hành dự án."
                h2 = f"• **Chuẩn hóa Quy trình & Tối ưu Chi phí Quản trị (Lean G&A)**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và phòng **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, quy mô **{top_name}** {scale_cmp_vi}) phản ánh thiết kế tổ chức chuẩn mực: duy trì các phòng ban tham mưu – tài chính (**{bot_name}**) tinh gọn và tự động hóa cao nhằm tối ưu chi phí hành chính (Overhead Cost)."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Strategic Contribution & Market Talent Competition**: **{top_name}** commands the top level ({_format_insight_currency(top_v, val_col)}), reflecting its direct impact on core value creation and strong competition in the external hiring market."
            h2 = f"• **Seniority Mix & Departmental Budget Framework**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline), this variance aligns with differing ratios of senior specialists and approved departmental operating budgets."
        else:
            h1 = f"• **Đóng góp Giá trị Cốt lõi & Tính Cạnh tranh Ngành nghề**: Phòng ban **{top_name}** đạt quy mô dẫn đầu ({_format_insight_currency(top_v, val_col)}), thể hiện vị thế đơn vị trọng yếu và áp lực cạnh tranh thu hút nhân lực chất lượng cao trên thị trường lao động."
            h2 = f"• **Cơ cấu Định biên Cấp bậc & Ngân sách Vận hành**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, quy mô **{top_name}** {scale_cmp_vi}) phản ánh sự khác biệt về định biên nhân sự cao cấp (Senior Mix) và hạn mức ngân sách phê duyệt theo chức năng từng khối."
        return (True, (f"{h1}\n\n{h2}"))

    # 3C1. Nhân sự / Nhân viên (Individual Employees / Salespeople)
    is_employee = (
        any(k in str(name_col).lower() for k in ["fullname", "full_name", "name", "tên", "họ và tên", "salesperson", "emp_no", "first_name", "last_name", "employee", "nhân sự", "nhân viên"])
        or any(k in q_low for k in ["nhân viên", "nhân sự", "ai là", "top nhân viên", "thâm niên làm việc", "salesperson", "employee", "người"])
        or detect_analysis_entity_type(df, user_query=user_query, name_col=name_col) == "employee"
    )
    if is_employee:
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Individual Performance & Role Specialization**: **{top_name}** leads at {_format_insight_currency(top_v, val_col)}, reflecting exceptional individual contribution and specialized competence."
                h2 = f"• **Merit Alignment & Talent Retention**: Performance outcomes reinforce merit-based recognition and professional advancement."
            else:
                h1 = f"• **Năng lực Cá nhân & Hiệu quả Cống hiến Vượt bậc**: Nhân sự **{top_name}** dẫn đầu với mức {_format_insight_currency(top_v, val_col)}, thể hiện năng lực chuyên môn xuất sắc và hiệu quả đóng góp vượt trội."
                h2 = f"• **Cơ chế Đãi ngộ Theo Năng lực & Động lực Phát triển**: Kết quả khẳng định chính sách ghi nhận minh bạch và tạo động lực phát triển bền vững cho nhân sự chủ chốt."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Top Performer Leadership & Work Output**: **{top_name}** leads the cohort ({_format_insight_currency(top_v, val_col)}), reflecting outstanding dedication and specialized execution capability."
            h2 = f"• **Cohort Progression & Talent Balance**: Leading **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) provides clear performance benchmarks across the organizational cohort."
        else:
            h1 = f"• **Vai trò Dẫn dắt & Đóng góp Của Nhân sự Xuất sắc**: Nhân sự **{top_name}** dẫn đầu toàn nhóm ({_format_insight_currency(top_v, val_col)}), thể hiện năng lực chuyên môn vững vàng và hiệu suất thực thi vượt trội."
            h2 = f"• **Cân đối Năng lực & Chuẩn mực Đánh giá Nội bộ**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa **{top_name}** và **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {scale_cmp_vi}) là cơ sở định lượng để thiết lập chuẩn mực hiệu suất và nhân rộng kinh nghiệm thực tế trong tổ chức."
        return (True, (f"{h1}\n\n{h2}"))

    # 3C2. Phân bổ nhân sự theo Team / Khu vực (Sales Team Headcount Distribution)
    is_team_headcount = (
        any(k in cols_str for k in ["team", "đội ngũ", "location", "khu vực"])
        and any(k in cols_str for k in ["số lượng nhân viên", "slngnhnvin", "headcount", "totalemployees", "nhân sự", "nhân viên"])
    ) or (
        any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson"])
        and any(k in q_low for k in ["team", "đội ngũ", "phân bổ", "đội"])
    )
    if is_team_headcount:
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Salesforce Distribution & Team Scale**: **{top_name}** maintains {_format_insight_currency(top_v, val_col)} personnel, establishing dedicated operational capacity."
                h2 = f"• **Workforce Allocation**: Staffing levels are aligned with current territorial account workload and operational targets."
            else:
                h1 = f"• **Quy mô Lực lượng & Năng lực Bao phủ**: Đội ngũ **{top_name}** sở hữu quy mô {_format_insight_currency(top_v, val_col)} nhân sự, bảo đảm năng lực vận hành và bao phủ mạng lưới khách hàng trọng yếu."
                h2 = f"• **Định biên Vận hành & Phân bổ Mục tiêu**: Quy mô nhân lực phù hợp với kế hoạch phân bổ hạn ngạch doanh số và dung lượng thị trường mục tiêu."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Salesforce Distribution & Team Scale**: **{top_name}** maintains the largest headcount with {_format_insight_currency(top_v, val_col)} sales professionals, positioning it as the primary frontline team driving account coverage."
            h2 = f"• **Workforce Allocation & Onboarding Gap**: The spread against **{bot_name}** ({_format_insight_currency(bot_v, val_col)} reps) outlines differing regional workload demands and highlights an opportunity to reassign unallocated personnel to high-growth squads."
        else:
            h1 = f"• **Quy mô Lực lượng & Phân bổ Đội ngũ Kinh doanh**: Đội ngũ **{top_name}** sở hữu quy mô nhân sự lớn nhất với {_format_insight_currency(top_v, val_col)} nhân viên kinh doanh, đóng vai trò mũi nhọn chủ lực phụ trách mạng lưới khách hàng trọng yếu."
            h2 = f"• **Cân đối Định biên & Chuẩn hóa Phân bổ Nhóm**: Khoảng cách so với nhóm **{bot_name}** ({_format_insight_currency(bot_v, val_col)} nhân sự) phản ánh sự phân bố theo quy mô thị trường mục tiêu, đồng thời mở ra cơ hội rà soát và phân nhóm rõ ràng cho các nhân viên chưa được xếp đội để tối ưu hóa năng suất bán hàng."
        return (True, (f"{h1}\n\n{h2}"))

    # 3D1. Phân tích Pareto 80/20 & Tích lũy dồn (Pareto 80/20 Analysis)
    is_pareto = (
        any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"])
        or any(k in cols_str for k in ["cumulative", "tích lũy", "runningtotal", "cumulativepercent", "cumpct"])
    )
    if is_pareto:
        cum_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "running"])), None)
        pct_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ", "share"]) and not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "running"])), None)
        sales_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["totalsales", "total_sales", "sales", "revenue", "amount", "boxes", "doanh thu", "doanh so"])), None) or val_col

        top_pct_val = f"{float(top_r[pct_col]):.2f}%" if (pct_col and pct_col in top_r and pd.notna(top_r[pct_col])) else ""
        bot_pct_val = f"{float(bot_r[pct_col]):.2f}%" if (pct_col and pct_col in bot_r and pd.notna(bot_r[pct_col])) else ""
        cum_total_val = f"{float(bot_r[cum_col]):.2f}%" if (cum_col and cum_col in bot_r and pd.notna(bot_r[cum_col])) else "80%"
        n_items = len(df)

        top_sales_str = _format_insight_currency(top_v, sales_col)
        bot_sales_str = _format_insight_currency(bot_v, sales_col)

        if is_single_or_tied:
            if is_en:
                h1 = f"• **Core Revenue Anchor & Category Demand**: **{top_name}** commands the primary contribution ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}), driven by strong consumer adoption."
                h2 = f"• **Portfolio Focus**: Demonstrates strong performance concentration in key strategic SKUs."
            else:
                h1 = f"• **Trọng tâm Đóng góp Doanh số & Sức hút Thị trường**: Sản phẩm **{top_name}** ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}) giữ vai trò chủ lực nhờ thị hiếu người tiêu dùng ưa chuộng."
                h2 = f"• **Cơ cấu Doanh thu Trụ cột**: Khẳng định vai trò dẫn dắt doanh thu danh mục và sức hút thương hiệu bền vững."
            return (True, (f"{h1}\n\n{h2}"))

        if is_en:
            h1 = f"• **Core Revenue Anchor & Category Demand**: **{top_name}** commands the #1 contribution ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}), driven by widespread consumer taste adoption and consistent retail shelf placement."
            h2 = f"• **Portfolio Spread & Risk Diversification (Pareto 80/20)**: Top {n_items} key products collectively generate {cum_total_val} of total company sales; the balanced individual share from **{top_name}** ({top_pct_val}) to **{bot_name}** ({bot_pct_val}) demonstrates a resilient, well-distributed revenue foundation across core SKUs."
        else:
            h1 = f"• **Trọng tâm Đóng góp Doanh số & Sức hút Thị trường**: Sản phẩm **{top_name}** ({top_sales_str}{f', {top_pct_val}' if top_pct_val else ''}) dẫn đầu doanh thu nhờ thị hiếu người tiêu dùng ưa chuộng và độ phủ kênh bán lẻ vượt trội."
            h2 = f"• **Cơ cấu Doanh thu Nhóm Trụ cột & Phân tán Rủi ro (80/20)**: Danh mục {n_items} sản phẩm trọng điểm đóng góp {cum_total_val} tổng doanh số toàn công ty; khoảng cách tỷ trọng cá nhân từ **{top_name}** ({top_pct_val}) đến **{bot_name}** ({bot_pct_val}) cho thấy cơ cấu doanh thu khá đồng đều, giảm thiểu rủi ro phụ thuộc vào một mặt hàng đơn lẻ."
        return (True, (f"{h1}\n\n{h2}"))

    # 3D2. Tỷ lệ đóng góp / Cơ cấu tỷ trọng (Contribution / Ratio / Share)
    is_contribution = any(k in q_low for k in ["tỉ lệ", "tỷ lệ", "tỉ trọng", "tỷ trọng", "phần trăm", "cơ cấu", "đóng góp", "share", "ratio"])
    if is_contribution:
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Core Revenue Anchor & Contribution Share**: Group **{top_name}** accounts for the primary revenue stream, serving as the strategic growth pillar across business operations."
                h2 = f"• **Portfolio Focus**: Reflects consistent commercial execution and market focus."
            else:
                h1 = f"• **Trọng tâm Đóng góp Doanh thu & Vị thế Trụ cột**: Nhóm **{top_name}** nắm giữ tỷ trọng đóng góp chủ lực, đóng vai trò đầu tàu dẫn dắt dòng tiền toàn hệ thống."
                h2 = f"• **Tập trung Nguồn lực Chiến lược**: Phản ánh sự tập trung nguồn lực hiệu quả vào phân khúc kinh doanh cốt lõi."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Core Revenue Anchor & Portfolio Dominance**: **{top_name}** accounts for the primary revenue stream, serving as the strategic growth pillar across business operations."
            h2 = f"• **Channel Diversification & Secondary Growth Levers**: The contribution variance highlights an opportunity to cross-sell and elevate **{bot_name}** to reduce single-segment dependency."
        else:
            h1 = f"• **Trọng tâm Đóng góp Doanh thu & Vị thế Trụ cột**: Nhóm **{top_name}** nắm giữ tỷ trọng đóng góp chủ lực, đóng vai trò đầu tàu dẫn dắt dòng tiền và tăng trưởng quy mô toàn hệ thống."
            h2 = f"• **Đa dạng hóa Danh mục & Khai phóng Tiềm năng Tăng trưởng**: Khoảng cách tỷ trọng so với nhóm **{bot_name}** cho thấy dư địa lớn để mở rộng chiến dịch xúc tiến bán chéo, giảm thiểu rủi ro phụ thuộc vào một phân khúc đơn lẻ."
        return (True, (f"{h1}\n\n{h2}"))

    # 3E1. Tỷ suất Lợi nhuận / Biên lợi nhuận (Profit Margin / Margin % - Focus on COGS & Pricing Strategy)
    is_margin = (
        any(k in str(val_col).lower() for k in ["margin", "tỷ suất", "tỉ suất", "profit_margin", "profitmargin", "gross_margin", "grossmargin"])
        or (
            any(k in q_low for k in ["tỷ suất lợi nhuận", "tỉ suất lợi nhuận", "biên lợi nhuận", "profit margin", "gross margin"])
            and not any(k in q_low for k in ["doanh thu", "doanh số", "sales", "revenue", "hộp", "boxes", "nhân viên", "nhân sự", "lương"])
            and not is_pareto
        )
    )
    if is_margin:
        cash_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["profitperbox", "profit_per_box", "profit", "lợi nhuận", "lãi"]) 
                         and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"]) 
                         and pd.api.types.is_numeric_dtype(df[c])), None)
        cash_top_name = None
        cash_top_val = None
        cash_top_margin = None
        if cash_col:
            try:
                clean_cash = pd.to_numeric(df[cash_col], errors="coerce").dropna()
                if not clean_cash.empty:
                    top_c_idx = clean_cash.idxmax()
                    cash_top_name = format_entity_label(df.loc[top_c_idx, name_col])
                    cash_top_val = float(df.loc[top_c_idx, cash_col])
                    cash_top_margin = float(df.loc[top_c_idx, val_col])
            except Exception:
                pass

        if is_single_or_tied:
            if is_en:
                h1 = f"• **COGS Structure & Cost Advantage**: The gross margin of **{top_name}** ({_format_insight_currency(top_v, val_col)}) reflects an optimized cost of goods sold (COGS) per unit relative to selling price."
                h2 = f"• **Pricing Discipline & Margin Protection**: Demonstrates robust pricing discipline and strong category margin resilience."
            else:
                h1 = f"• **Cấu trúc Chi phí Vốn (COGS) & Lợi thế Biên Lợi nhuận**: Tỷ suất lợi nhuận của **{top_name}** ({_format_insight_currency(top_v, val_col)}) bắt nguồn từ cấu trúc giá vốn hàng bán (COGS) được tối ưu hóa so với đơn giá niêm yết."
                h2 = f"• **Kỷ luật Định giá & Bảo vệ Biên An toàn**: Phản ánh kỷ luật định giá vững chắc và biên an toàn tài chính cao của danh mục sản phẩm."
            return (True, (f"{h1}\n\n{h2}"))

        if is_en:
            h1 = f"• **COGS Structure & Cost Advantage**: The superior gross margin of **{top_name}** ({_format_insight_currency(top_v, val_col)}) reflects an exceptionally lean manufacturing cost of goods sold (COGS) per unit relative to selling price—representing a structural cost efficiency rather than consumer popularity or promotional pull."
            if cash_top_name and cash_top_name != top_name:
                h2 = f"• **Value Capture & Premium Cash Engine**: While **{top_name}** maximizes percentage margin, **{cash_top_name}** generates the highest absolute net cash profit ({_format_insight_currency(cash_top_val, cash_col)}/box at {cash_top_margin:.2f}% margin), successfully capturing premium customer segments with strong willingness to pay."
            else:
                h2 = f"• **Pricing Discipline & Margin Protection**: The strong spread above {bot_name} ({_format_insight_currency(bot_v, val_col)}) demonstrates robust pricing discipline and limited promotional discounting across top product tiers."
        else:
            h1 = f"• **Cấu trúc Chi phí Vốn (COGS) & Lợi thế Biên Lợi nhuận**: Tỷ suất lợi nhuận vượt trội của **{top_name}** ({_format_insight_currency(top_v, val_col)}) bắt nguồn từ cấu trúc giá vốn hàng bán (COGS) trên mỗi hộp cực thấp so với đơn giá niêm yết, phản ánh ưu thế tối ưu hóa chi phí sản xuất thay vì thị hiếu người tiêu dùng hay tác động từ khuyến mãi."
            if cash_top_name and cash_top_name != top_name:
                h2 = f"• **Định vị Giá trị & Cỗ máy Tạo Tiền Mặt Ròng (Value Capture)**: Trong khi **{top_name}** tối ưu hóa tỷ lệ %, thì **{cash_top_name}** lại là mặt hàng mang về số tiền lời tuyệt đối lớn nhất ({_format_insight_currency(cash_top_val, cash_col)}/hộp với tỷ suất {cash_top_margin:.2f}%), khai thác hiệu quả phân khúc khách hàng cao cấp sẵn sàng chi trả mức giá cao."
            else:
                h2 = f"• **Kỷ luật Định giá & Bảo vệ Biên An toàn**: Khoảng cách so với **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) cho thấy sự phân hóa về tỷ lệ chiết khấu thương mại và định mức chi phí nguyên vật liệu đầu vào giữa các dòng sản phẩm."
        return (True, (f"{h1}\n\n{h2}"))

    # 3E1.5. Thị trường / Quốc gia (Geo / Country / Market), Đội ngũ kinh doanh (Sales Teams), hoặc Nhân sự (Salesperson)
    detected_ent = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)
    return ____generate_data_grounded_hypotheses_step_3_blk_1_blk_1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

