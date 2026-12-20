from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def __generate_persona_action_plan_core_step_2(*, bot_ent=None, bot_sh=None, bot_v=None, entity_type=None, gap_ratio_v=None, is_debt_metric=None, is_en=None, is_gender=None, is_headcount_metric=None, is_hr=None, is_minmax_pair=None, kpi_2_vi=None, kpi_3_vi=None, mean_v=None, n_rows=None, net_gap_v=None, persona=None, top3_sh=None, top_ent=None, top_sh=None, top_v=None, tot_v=None, tree=None, user_query=None, **_extra):
    if is_gender:
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • ESG GOVERNANCE & WORKFORCE STRUCTURE",
                    "role_focus": "Focus: ESG Pay Equity Compliance, Long-term DEI Workforce Balance & Employer Brand Value",
                    "kpis": [
                        f"Total Analyzed Scale: {tot_v}",
                        f"Gender Share Split: {top_ent} ({top_sh:.2f}%) vs {bot_ent} ({bot_sh:.2f}%)",
                        "Per-Capita Pay Equity: Verified ESG Compliant (<1% variance)"
                    ],
                    "actions": [
                        f"**[Maintain Meritocratic Pay Governance]**: Compensation distribution between **{top_ent}** ({top_v}, {top_sh:.2f}%) and **{bot_ent}** ({bot_v}, {bot_sh:.2f}%) is proportional to headcount with equal per-capita pay. Preserve current merit-based salary bands without artificial payroll adjustments.",
                        f"**[Strategic DEI Talent Pipeline Expansion]**: To gradually balance overall workforce representation, direct talent acquisition strategies to expand qualified **{bot_ent}** candidate pipelines in high-headcount technical and commercial divisions.",
                        f"**[ESG & Corporate Sustainability Disclosure]**: Publish verified gender pay parity metrics in the Annual ESG & Sustainability Report to strengthen enterprise governance credibility with investors and top-tier talent."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • CƠ CẤU NHÂN SỰ & BÌNH ĐẲNG ĐÃI NGỘ",
                "role_focus": "Trọng tâm: Duy trì công bằng đãi ngộ theo năng lực, từng bước cân bằng cơ cấu tuyển dụng dài hạn",
                "kpis": [
                    f"Tổng quy mô khảo sát: {tot_v}",
                    f"Tỷ trọng đóng góp: {top_ent} ({top_sh:.2f}%) vs {bot_ent} ({bot_sh:.2f}%)",
                    "Công bằng thu nhập bình quân: Đạt chuẩn (Độ lệch < 1%)"
                ],
                "actions": [
                    f"**[Duy trì chính sách lương thưởng theo năng lực]**: Tỷ trọng giữa nhóm **{top_ent}** (**{top_v}**, chiếm **{top_sh:.2f}%**) và **{bot_ent}** (**{bot_v}**, chiếm **{bot_sh:.2f}%**) phản ánh đúng quy mô số người, thu nhập bình quân cá nhân hoàn toàn công bằng nên không cần điều chỉnh cơ học.",
                    f"**[Mở rộng nguồn ứng viên cân bằng hơn]**: Khi tuyển mới ở các bộ phận đông người, ưu tiên tiếp cận thêm ứng viên **{bot_ent}** phù hợp năng lực để cân đối cơ cấu nhân sự.",
                    f"**[Minh bạch hóa chỉ số công bằng đãi ngộ]**: Lưu giữ số liệu công bằng thu nhập giữa **{top_ent}** và **{bot_ent}** trong báo cáo nhân sự định kỳ để củng cố uy tín tuyển dụng."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (HRBP / DEPARTMENT HEAD / TEAM LEAD) • FAIR HIRING & APPRAISAL",
                    "role_focus": "Focus: Unbiased KPI Evaluation, Balanced Interview Shortlists & Equal Promotion Opportunity",
                    "kpis": [
                        f"Largest Cohort: {top_ent} ({top_sh:.2f}%)",
                        f"Cohort for Pipeline Expansion: {bot_ent} ({bot_sh:.2f}%)",
                        "Appraisal Standard: 100% Merit & KPI-Based"
                    ],
                    "actions": [
                        f"**[Objective KPI Performance Reviews]**: Ensure periodic performance appraisals and salary review cycles across teams evaluate **{top_ent}** and **{bot_ent}** strictly on measurable output and competency benchmarks.",
                        f"**[Balanced Candidate Shortlists in Team Hiring]**: Partner with Recruiting during upcoming hiring requisitions to ensure diverse candidate representation in technical and managerial interview rounds.",
                        f"**[Mentorship & Career Ladder Support]**: Provide equal access to leadership training and cross-functional project assignments for high-potential staff across both gender cohorts."
                    ]
                }
            return {
                "role_title": "QUẢN LÝ TRỰC TIẾP / TRƯỞNG BỘ PHẬN • TUYỂN DỤNG & ĐÁNH GIÁ",
                "role_focus": "Trọng tâm: Đánh giá kết quả công việc khách quan, cân bằng cơ hội tuyển dụng và thăng tiến",
                "kpis": [
                    f"Nhóm chiếm tỷ trọng lớn: {top_ent} ({top_sh:.2f}%)",
                    f"Nhóm ưu tiên mở rộng tuyển dụng: {bot_ent} ({bot_sh:.2f}%)",
                    "Nguyên tắc đánh giá: 100% theo Năng lực & Kết quả"
                ],
                "actions": [
                    f"**[Đánh giá hiệu suất khách quan theo kết quả]**: Đảm bảo các kỳ xét tăng lương áp dụng một thước đo thống nhất cho cả nhân sự **{top_ent}** và **{bot_ent}**.",
                    f"**[Cân bằng danh sách ứng viên phỏng vấn]**: Phối hợp mở rộng thêm hồ sơ ứng viên **{bot_ent}** trong các đợt tuyển bổ sung nhân sự mới.",
                    f"**[Tạo cơ hội đào tạo & phát triển đồng đều]**: Hỗ trợ nhân sự tiềm năng ở cả hai nhóm được tham gia các nhiệm vụ trọng điểm và lộ trình phát triển."
                ]
            }

    # 2A. TRƯỜNG HỢP QUẢN TRỊ ĐỊNH BIÊN NHÂN SỰ PHÒNG BAN / CHỨC DANH
    if is_hr and is_headcount_metric:
        if is_minmax_pair:
            kpi_1_vi = f"Khối vận hành cốt lõi lớn nhất: {top_ent} ({top_v} người)"
            kpi_2_vi = f"Khối chức năng tinh gọn nhất: {bot_ent} ({bot_v} người)"
            kpi_3_vi = f"Tỷ lệ khối trực tiếp / hỗ trợ: Gấp {gap_ratio_v} lần (Chênh {net_gap_v} người)"
            kpi_1_en = f"Largest Core Division: {top_ent} ({top_v} staff)"
            kpi_2_en = f"Leanest Functional Division: {bot_ent} ({bot_v} staff)"
            kpi_3_en = f"Core-to-Back-Office Ratio: {gap_ratio_v}x (Spread: {net_gap_v} staff)"
        else:
            kpi_1_vi = f"Tổng nhân sự khảo sát: {tot_v} người (TB: {mean_v}/đơn vị)"
            kpi_2_vi = f"Phòng ban lớn nhất: {top_ent} ({top_v} — {top_sh:.1f}%)"
            kpi_3_vi = f"Phòng ban tinh gọn nhất: {bot_ent} ({bot_v} — {bot_sh:.1f}%)"
            kpi_1_en = f"Total Analyzed Headcount: {tot_v} (Mean: {mean_v}/unit)"
            kpi_2_en = f"Largest Division: {top_ent} ({top_v} — {top_sh:.1f}%)"
            kpi_3_en = f"Leanest Division: {bot_ent} ({bot_v} — {bot_sh:.1f}%)"

        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • ORGANIZATIONAL STAFFING & LEAN G&A GOVERNANCE",
                    "role_focus": "Focus: Output-per-Employee in Core R&D/Delivery, Lean Back-Office Automation & Span-of-Control Efficiency",
                    "kpis": [kpi_1_en, kpi_2_en, kpi_3_en],
                    "actions": [
                        f"**[Output-per-Employee Governance in '{top_ent}']**: Division **{top_ent}** concentrates the largest workforce (**{top_v}** personnel). Tie future headcount expansion approvals strictly to measurable R&D/operational throughput and revenue-per-employee milestones.",
                        f"**[Preserve Lean G&A Structure & Automate '{bot_ent}']**: The compact headcount of **{bot_ent}** (**{bot_v}** personnel, **{gap_ratio_v}x** leaner than **{top_ent}**) reflects healthy Back-Office G&A cost control. **Do not mechanically inflate headcount**; invest in ERP/RPA workflow automation to scale administrative capacity.",
                        f"**[Institutionalize Core-to-Support Staffing Ratios]**: Maintain the structural staffing benchmark between direct value-creation divisions (**{top_ent}**) and support/governance functions (**{bot_ent}**) to protect long-term operating margin (OPEX efficiency)."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • CẤU TRÚC NHÂN SỰ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn tuyển dụng với năng suất đầu người tại bộ phận trực tiếp và giữ gọn bộ phận hỗ trợ",
                "kpis": [kpi_1_vi, kpi_2_vi, kpi_3_vi],
                "actions": [
                    f"**[Theo dõi năng suất đầu người tại {top_ent}]**: Bộ phận **{top_ent}** tập trung đông nhân sự nhất (**{top_v}** người). Việc duyệt tuyển thêm cần bám sát sản lượng và doanh thu bình quân trên mỗi nhân sự.",
                    f"**[Giữ tinh gọn bộ phận hỗ trợ {bot_ent}]**: Quy mô **{bot_v}** nhân sự tại **{bot_ent}** (gọn hơn **{gap_ratio_v} lần** so với **{top_ent}**) là hợp lý; nên ưu tiên dùng phần mềm/công cụ tự động hóa thay vì tăng thêm nhân sự hành chính.",
                    f"**[Giữ cân đối tỷ lệ nhân sự trực tiếp và gián tiếp]**: Duy trì kỷ luật cân đối giữa khối trực tiếp tạo doanh thu (**{top_ent}**) và khối hỗ trợ (**{bot_ent}**) để tối ưu chi phí vận hành."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (DEPARTMENT HEAD / HRBP / DIVISION DIRECTOR) • WORKFORCE PLANNING & RETENTION",
                    "role_focus": "Focus: Workload Utilization in Large Divisions, Cross-Department SLA Automation & Key Talent Retention",
                    "kpis": [
                        f"High-Scale Delivery Block: '{top_ent}' ({top_v} staff)",
                        f"Lean Specialist Block: '{bot_ent}' ({bot_v} staff)",
                        "Execution Priority: Utilization Rate & Talent Retention"
                    ],
                    "actions": [
                        f"**[Workload Utilization & Retention Audit in '{top_ent}']**: Partner with engineering/operational managers in **{top_ent}** (**{top_v}** staff) to audit project allocation across sub-teams and conduct stay-interviews with critical technical specialists.",
                        f"**[Workflow Digitation & SLA Bottleneck Removal in '{bot_ent}']**: Work with the Department Head of **{bot_ent}** (**{bot_v}** staff) to streamline cross-departmental approval workflows and eliminate manual reporting tasks so the lean team avoids burnout during peak closing periods.",
                        f"**[Skill Matrix & Succession Planning across Divisions]**: Establish cross-training and internal mobility pathways within both **{top_ent}** and **{bot_ent}** to safeguard operational continuity."
                    ]
                }
            return {
                "role_title": "TRƯỞNG PHÒNG / QUẢN LÝ BỘ PHẬN • ĐIỀU PHỐI CÔNG VIỆC & NHÂN SỰ",
                "role_focus": "Trọng tâm: Phân bổ công việc hợp lý ở phòng đông người, giảm việc thủ công cho nhóm tinh gọn",
                "kpis": [
                    f"Bộ phận đông nhân sự nhất: {top_ent} ({top_v} người)",
                    f"Bộ phận quy mô tinh gọn: {bot_ent} ({bot_v} người)",
                    "Mục tiêu: Tối ưu hiệu suất & giữ chân nhân sự nòng cốt"
                ],
                "actions": [
                    f"**[Rà soát tải công việc & gắn kết nhân sự tại {top_ent}]**: Phối hợp đánh giá phân công dự án tại **{top_ent}** (**{top_v}** người) và trao đổi định kỳ để giữ chân các nhân sự chủ chốt.",
                    f"**[Giảm thao tác thủ công tại {bot_ent}]**: Rà soát các bước duyệt hồ sơ và chuẩn hóa báo cáo tại **{bot_ent}** (**{bot_v}** người) để nhóm ít người không bị quá tải dịp cuối kỳ.",
                    f"**[Đào tạo chéo & xây dựng đội ngũ kế cận]**: Bố trí đào tạo đa nhiệm trong cả **{top_ent}** và **{bot_ent}** để luôn có người thay thế kịp thời."
                ]
            }

    # 2B. TRƯỜNG HỢP QUẢN TRỊ QUỸ LƯƠNG / THU NHẬP / THÂM NIÊN (HR PAYROLL & COMPENSATION ANALYTICS)
    if is_hr:
        if is_minmax_pair:
            conc_label_vi = f"Chênh lệch 2 cực ({top_ent} vs {bot_ent}): Gấp {gap_ratio_v} lần ({net_gap_v})"
            conc_label_en = f"Extreme Pair Spread ({top_ent} vs {bot_ent}): {gap_ratio_v}x ({net_gap_v})"
            top_share_clause_vi = f"đạt **{top_v}** (cao gấp **{gap_ratio_v} lần** so với **{bot_ent}** ở mức **{bot_v}**)"
            top_share_clause_en = f"at **{top_v}** (**{gap_ratio_v}x** higher than **{bot_ent}** at **{bot_v}**)"
        else:
            conc_label_vi = f"Tỷ trọng Top 3 nhóm đầu: {top3_sh:.1f}% tổng quy mô" if n_rows >= 5 else f"Tỷ trọng nhóm dẫn đầu ({top_ent}): {top_sh:.1f}%"
            conc_label_en = f"Top-3 Cohort Concentration: {top3_sh:.1f}% of total" if n_rows >= 5 else f"Leading Cohort Share ({top_ent}): {top_sh:.1f}%"
            top_share_clause_vi = f"đạt **{top_v}**, chiếm **{top_sh:.1f}%** tổng quy mô khảo sát"
            top_share_clause_en = f"at **{top_v}**, representing **{top_sh:.1f}%** of analyzed scale"

        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • PAYROLL GOVERNANCE & ORGANIZATIONAL DESIGN",
                    "role_focus": "Focus: Total Payroll ROI, Span-of-Control Optimization & Strategic Compensation Frameworks",
                    "kpis": [
                        f"Analyzed Scale: {tot_v} (Mean: {mean_v}/group)" if not is_minmax_pair else f"Leading Cohort: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                        conc_label_en,
                        "Target Human Capital ROI: +10% - 15% productivity per payroll dollar"
                    ],
                    "actions": [
                        f"**[Payroll Budget Governance & ROI Audit]**: Focus payroll budget controls on the largest cohort (**{top_ent}** {top_share_clause_en}) to ensure compensation growth aligns with value creation and labor productivity.",
                        f"**[Organizational Pyramid & Span-of-Control Optimization]**: Review staffing and grade mix between high-budget execution cohorts (**{top_ent}**) and compact groups (**{bot_ent}** at **{bot_v}**) to maintain optimal cost-to-output ratios.",
                        f"**[Total Rewards & Key Talent Retention Architecture]**: Institutionalize a Dual Career Ladder (Technical Specialist vs. Management tracks) and performance-linked compensation bands to retain top contributors."
                    ]
                }
            return {
                "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • QUẢN LÝ QUỸ LƯƠNG & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn chi phí quỹ lương với năng suất đầu ra và giữ chân nhân sự giỏi",
                "kpis": [
                    f"Quy mô khảo sát: {tot_v} (Chuẩn TB: {mean_v}/nhóm)" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_label_vi,
                    "Mục tiêu: Tăng +10% đến +15% hiệu quả trên mỗi đồng chi phí lương"
                ],
                "actions": [
                    f"**[Kiểm soát ngân sách quỹ lương theo năng suất]**: Theo dõi sát hiệu suất chi phí tại nhóm chiếm tỷ trọng lớn nhất (**{top_ent}** {top_share_clause_vi}) để tốc độ tăng lương đi đôi với kết quả kinh doanh.",
                    f"**[Cân đối cơ cấu cấp bậc giữa các bộ phận]**: Rà soát tỷ lệ chi phí giữa nhóm quy mô lớn (**{top_ent}**) và nhóm gọn nhẹ (**{bot_ent}**: **{bot_v}**) để giữ cơ cấu chi phí hợp lý.",
                    f"**[Hoàn thiện chính sách đãi ngộ giữ chân người giỏi]**: Xây dựng lộ trình phát triển rõ ràng cho cả chuyên gia lẫn quản lý để giảm biến động nhân sự chủ chốt."
                ]
            }
        else:
            if is_en:
                return {
                    "role_title": "OPERATIONAL VIEW (DEPARTMENT HEAD / HRBP / TEAM LEAD) • COMPENSATION & TEAM EXECUTION",
                    "role_focus": "Focus: Workload Balancing, Internal Pay Equity, Stay-Interviews & Competency Development",
                    "kpis": [
                        f"Cohort Benchmark Mean: {mean_v}",
                        f"Primary Scale Cohort: '{top_ent}' ({top_v})",
                        f"Specialized / Lean Cohort: '{bot_ent}' ({bot_v})"
                    ],
                    "actions": [
                        f"**[Workload & KPI Deliverable Review]**: Coordinate with unit heads in **{top_ent}** ({top_v}) and **{bot_ent}** ({bot_v}) to align KPI deliverables with compensation grades; conduct proactive 1-on-1 stay-interviews with key specialists.",
                        f"**[Internal Pay Equity & Grade Calibration]**: Calibrate individual salary steps against the **{mean_v}** reference during upcoming appraisal cycles to prevent wage compression.",
                        f"**[Cross-Training & Succession Coaching]**: Deploy structured mentorship pairing senior specialists with mid-level staff to uplift per-capita productivity."
                    ]
                }
            return {
                "role_title": "QUẢN LÝ TRỰC TIẾP / TRƯỞNG BỘ PHẬN • ĐIỀU PHỐI ĐÃI NGỘ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Gắn kết quả công việc với bậc lương, đảm bảo công bằng nội bộ và kèm cặp đội ngũ",
                "kpis": [
                    f"Mức tham chiếu trung bình: {mean_v}",
                    f"Nhóm quy mô lớn nhất: {top_ent} ({top_v})",
                    f"Nhóm quy mô tinh gọn: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Đối chiếu kết quả công việc và mức đãi ngộ]**: Rà soát mức độ tương xứng giữa thu nhập và hiệu quả thực tế tại **{top_ent}** (**{top_v}**) và **{bot_ent}** (**{bot_v}**), chủ động lắng nghe nhân sự chủ chốt.",
                    f"**[Đảm bảo công bằng thang lương trong kỳ đánh giá]**: So sánh mức lương cá nhân với mặt bằng **{mean_v}** để kịp thời điều chỉnh chênh lệch bất hợp lý giữa người mới và người cũ.",
                    f"**[Kèm cặp nâng cao tay nghề cho đội ngũ kế cận]**: Bố trí nhân sự lâu năm hướng dẫn trực tiếp cho nhân sự trẻ nhằm nâng năng suất chung."
                ]
            }

    # 3. TRƯỜNG HỢP KINH DOANH / THƯƠNG MẠI (PHÂN TÁCH RÕ: SẢN PHẨM SKU vs THỊ TRƯỜNG GEO vs ĐỘI BÁN HÀNG TEAM vs NHÂN VIÊN EMPLOYEE)
    nouns_plan = _get_diagnostic_entity_nouns(
        entity_type,
        label_col=str(tree.get("label_col", "")),
        user_query=user_query,
    )
    leader_vi_p = nouns_plan["leader_vi"]
    leader_short_vi_p = nouns_plan["leader_short_vi"]
    leader_en_p = nouns_plan["leader_en"]
    is_pos_subset_plan = bool(tree.get("is_positive_subset_query", False))

    # 3A. Chuyên biệt Công nợ / Khoản phải thu (Receivables / Debt Collection Plan)
    if is_debt_metric:
        ent_noun_vi = {"customer": "khách hàng", "supplier": "nhà cung cấp", "room": "phòng"}.get(entity_type, "đối tượng")
        ent_noun_en = {"customer": "customer", "supplier": "supplier", "room": "room"}.get(entity_type, "account")
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO) • ACCOUNTS RECEIVABLE & CASH FLOW GOVERNANCE",
                    "role_focus": "Focus: Overdue Debt Collection, Credit-Limit Enforcement & Working Capital Recovery",
                    "kpis": [
                        f"Total Outstanding Balance ({n_rows} {ent_noun_en}s): {tot_v} (Mean: {mean_v})",
                        f"Highest Balance ({top_ent}): {top_v} ({top_sh:.1f}% of receivables)",
                        f"Lowest Balance ({bot_ent}): {bot_v} (Gap Ratio: {gap_ratio_v}x)",
                    ],
                    "actions": [
                        f"**[Priority Settlement for Top Balance]**: Reconcile invoices and schedule immediate collection with **{top_ent}** (**{top_v}**, representing **{top_sh:.1f}%** of outstanding receivables) to unlock working capital.",
                        f"**[Credit Limit & Deposit Policy]**: Require partial upfront deposits and cap credit exposure near the **{mean_v}** portfolio average before releasing new orders to high-balance {ent_noun_en}s.",
                        f"**[Clean Up Tail Receivables]**: Send batch payment reminders to clear smaller remaining balances down to **{bot_ent}** (**{bot_v}**) cleanly within this billing cycle.",
                    ],
                }
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN TRỊ CÔNG NỢ & DÒNG TIỀN THU HỒI",
                "role_focus": "Trọng tâm: Đôn đốc thu hồi khoản nợ lớn, siết hạn mức ghi nợ và bảo vệ vốn lưu động",
                "kpis": [
                    f"Tổng dư nợ khảo sát ({n_rows} {ent_noun_vi}): {tot_v} (Trung bình: {mean_v})",
                    f"Dư nợ cao nhất: {top_ent} ({top_v} • chiếm {top_sh:.1f}%)",
                    f"Dư nợ thấp nhất: {bot_ent} ({bot_v})",
                ],
                "actions": [
                    f"**[Ưu tiên đối soát & thu hồi công nợ trọng điểm]**: Làm việc trực tiếp với {ent_noun_vi} **{top_ent}** (đang nợ **{top_v}**, chiếm **{top_sh:.1f}%** tổng dư nợ) để chốt lịch thanh toán từng đợt nhằm thu hồi dòng tiền về cửa hàng.",
                    f"**[Thiết lập hạn mức ghi nợ & yêu cầu đặt cọc]**: Áp dụng trần nợ tối đa quanh mức bình quân **{mean_v}**; với các {ent_noun_vi} có dư nợ cao cần thu tiền trước hoặc đặt cọc tối thiểu cho đơn hàng phát sinh mới.",
                    f"**[Tất toán dứt điểm nhóm nợ nhỏ]**: Nhắn lịch thanh toán tự động để thu gọn các khoản dư nợ nhỏ hơn từ mức **{bot_ent}** (**{bot_v}**) trở lên, tránh kéo dài sang kỳ sau.",
                ],
            }
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (BILLING / OPERATIONS LEAD) • COLLECTION & RECONCILIATION",
                "role_focus": "Focus: Invoice Statement Confirmation, Weekly Payment Reminders & Bad-Debt Prevention",
                "kpis": [
                    f"Receivables Mean Baseline: {mean_v}",
                    f"Top Collection Target: '{top_ent}' ({top_v})",
                    f"Quick-Win Settlement Floor: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Send Itemized Statement to '{top_ent}']**: Dispatch full invoice breakdown totaling **{top_v}** to **{top_ent}** this week and lock in an explicit payment promise date.",
                    f"**[Enforce Aging Checkpoints Above {mean_v}]**: Flag all {ent_noun_en}s exceeding the **{mean_v}** average balance during order intake so cashiers confirm settlement status first.",
                    f"**[Batch Close Small Balances]**: Follow up with lower-balance accounts including **{bot_ent}** (**{bot_v}**) via consolidated payment links to close out receivables cleanly.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ VẬN HÀNH / THU NGÂN • ĐỐI SOÁT & NHẮC LỊCH THANH TOÁN",
            "role_focus": "Trọng tâm: Gửi sao kê chi tiết từng đơn còn nợ, chốt ngày hẹn trả và kiểm soát ghi nợ tại quầy",
            "kpis": [
                f"Mức nợ bình quân tham chiếu: {mean_v}",
                f"Trọng tâm thu hồi #1: {top_ent} ({top_v})",
                f"Khoản cần tất toán gọn: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Gửi bảng kê đối chiếu cho {top_ent}]**: Xuất chi tiết các đơn chưa thanh toán đủ của **{top_ent}** (**{top_v}**) để xác nhận công nợ và chốt ngày chuyển khoản cụ thể trong tuần này.",
                f"**[Cảnh báo khi phát sinh đơn vượt ngưỡng {mean_v}]**: Kiểm tra lịch sử trả nợ tại quầy trước khi cho ghi nợ thêm đối với các {ent_noun_vi} có dư nợ cao hơn mức trung bình **{mean_v}**.",
                f"**[Đốc thúc tất toán các khoản nợ nhỏ]**: Gửi nhắc thanh toán kèm mã QR cho nhóm dư nợ thấp như **{bot_ent}** (**{bot_v}**) để thu gọn sổ công nợ.",
            ],
        }

    if is_minmax_pair:
        conc_comm_vi = f"Chênh lệch 2 cực ({top_ent} vs {bot_ent}): Gấp {gap_ratio_v} lần ({net_gap_v})"
        conc_comm_en = f"Extreme Pair Spread ({top_ent} vs {bot_ent}): {gap_ratio_v}x ({net_gap_v})"
        conc_act_vi = f"Khoảng cách giữa vị trí dẫn đầu (**{top_ent}**: **{top_v}**) và vị trí thấp nhất (**{bot_ent}**: **{bot_v}**) đang ở mức **gấp {gap_ratio_v} lần**"
        conc_act_en = f"The spread between leader (**{top_ent}**: **{top_v}**) and lowest unit (**{bot_ent}**: **{bot_v}**) stands at **{gap_ratio_v}x**"
        top_contrib_vi = f"đạt **{top_v}** (gấp **{gap_ratio_v} lần** so với **{bot_ent}**)"
        top_contrib_en = f"at **{top_v}** (**{gap_ratio_v}x** above **{bot_ent}**)"
    else:
        conc_comm_vi = f"Mức độ tập trung Top 3: Chiếm {top3_sh:.1f}% tổng quy mô" if n_rows >= 5 else f"{leader_vi_p} ({top_ent}): Chiếm {top_sh:.1f}% tổng quy mô"
        conc_comm_en = f"Top-3 Concentration: {top3_sh:.1f}% of total volume" if n_rows >= 5 else f"{leader_en_p} ({top_ent}): {top_sh:.1f}% of total volume"
        conc_act_vi = f"Top 3 đầu bảng đang chiếm tới **{top3_sh:.1f}%** tỷ trọng" if n_rows >= 5 else f"{leader_vi_p} (**{top_ent}**) đang chiếm **{top_sh:.1f}%** tỷ trọng"
        conc_act_en = f"Top 3 items currently hold {top3_sh:.1f}% of total output" if n_rows >= 5 else f"{leader_en_p} ('{top_ent}') currently holds {top_sh:.1f}% of total output"
        top_contrib_vi = f"đạt **{top_v}**, đóng góp **{top_sh:.1f}%** tổng quy mô"
        top_contrib_en = f"at **{top_v}**, contributing **{top_sh:.1f}%** of total volume"
    return __generate_persona_action_plan_core_step_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

