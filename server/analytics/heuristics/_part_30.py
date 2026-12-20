from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def generate_persona_action_plan(
    df: pd.DataFrame,
    persona: str = "ceo",
    user_query: str = "",
    is_en: bool = False,
    target_unit: str = None
) -> dict:
    """Sinh kế hoạch hành động chuyên biệt theo từng đối tượng người đọc (Narrowed Target Persona)
    và ĐÚNG BẢN CHẤT NGHIỆP VỤ (Chuỗi thời gian Năm/Tháng/Quý, Giới tính/ESG, Định biên Phòng ban/Chức danh, Quỹ lương, Sản phẩm SKU, Thị trường, Đội ngũ/Nhân viên):
    - persona='ceo': Góc nhìn CEO / CFO / CHRO (Chiến lược vĩ mô, Phân bổ vốn/định biên ROI, Quản trị chu kỳ & P&L dài hạn).
    - persona='lead': Góc nhìn Trưởng Phòng / HRBP / FP&A / Category Manager / Quản lý Vùng / Team Lead.
      Đặc biệt: Khi truyền `target_unit` (VD: 'USA', 'India', 'Delish', 'Jucies', 'Bars', 'Sales'), hàm sẽ narrow-down
      100% số liệu, Benchmark và 3 khuyến nghị hành động cho DUY NHẤT vùng/đơn vị đó!
    """
    df = normalize_diagnostic_dataframe(df, user_query=user_query)
    tree = generate_hypothesis_tree(df, user_query=user_query, is_en=is_en)
    if persona == "lead" and target_unit and str(target_unit).strip().upper() not in ("", "ALL", "NONE"):
        units_info = extract_selectable_units(df, user_query=user_query, is_en=is_en)
        if units_info.get("has_units"):
            scoped_plan = _generate_unit_scoped_lead_plan(
                df, target_unit=target_unit, tree=tree, units_info=units_info, user_query=user_query, is_en=is_en
            )
            if scoped_plan is not None:
                return scoped_plan

    res_plan = _generate_persona_action_plan_core(df, persona=persona, tree=tree, user_query=user_query, is_en=is_en)
    return _attach_hypothesis_gate_and_tags(res_plan, tree, is_en=is_en)


def _generate_persona_action_plan_core(df: pd.DataFrame, persona: str = "ceo", tree: dict = None, user_query: str = "", is_en: bool = False) -> dict:
    if tree is None:
        df = normalize_diagnostic_dataframe(df, user_query=user_query)
    tree = generate_hypothesis_tree(df, user_query=user_query, is_en=is_en)
    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")
    tot_v = tree.get("total_val_fmt", "0")
    net_gap_v = tree.get("net_gap_fmt", "0")
    gap_ratio_v = tree.get("gap_ratio_fmt", "1.0")
    top_sh = tree.get("top_share", 0.0)
    bot_sh = tree.get("bot_share", max(0.0, 100.0 - top_sh))
    top3_sh = tree.get("top3_share", 0.0)
    entity_type = tree.get("entity_type", "general")
    is_time_series = tree.get("is_time_series", False)
    is_multi_entity_ts = tree.get("is_multi_entity_time_series", False)
    is_gender = tree.get("is_gender", False)
    is_hr = tree.get("is_hr", False)
    is_headcount_metric = tree.get("is_headcount_metric", False)
    is_minmax_pair = tree.get("is_minmax_pair", False)
    is_scalar_summary = tree.get("is_scalar_summary", False)
    is_single_row = tree.get("is_single_row", False)
    n_rows = len(df) if df is not None else 0

    is_debt_metric = bool(tree.get("is_debt_metric", False))

    # 00. TRƯỜNG HỢP CHỈ SỐ TỔNG HỢP VĨ MÔ / 1 DÒNG (SCALAR / MULTI-KPI SUMMARY) — TUYỆT ĐỐI KHÔNG GỌI CON SỐ LÀ "THỰC THỂ" HAY "VÙNG CẦN NÂNG"
    if is_scalar_summary or is_single_row:
        sec_kpis = tree.get("secondary_kpis", [])
        sec_str = tree.get("secondary_summary_str", "")
        aov_fmt = tree.get("derived_aov_fmt", "")
        aov_lbl = tree.get("derived_aov_label", "")
        nxt_15 = tree.get("next_target_15_fmt", mean_v)

        if is_en:
            kpi_2 = f"Companion KPI: {sec_kpis[0]['label']} = {sec_kpis[0]['fmt']}{f' ({aov_lbl}: {aov_fmt})' if aov_fmt else ''}" if sec_kpis else f"Verified Baseline: {top_v}"
            kpi_3 = f"Next Cycle Growth Target (+15%): {nxt_15}"
            if persona == "ceo":
                return {
                    "role_title": "C-LEVEL VIEW (CEO / CFO) • MACRO KPI GOVERNANCE & GROWTH TARGETING",
                    "role_focus": "Focus: Revenue Quality Verification, Unit Economics (AOV) Expansion & Multi-Dimensional Drill-Down",
                    "kpis": [
                        f"Primary KPI ({top_ent}): {top_v}",
                        kpi_2,
                        kpi_3,
                    ],
                    "actions": [
                        f"**[Protect Core Revenue & Validate Order Quality]**: **{top_ent}** reached **{top_v}**{f' across **{sec_str}**' if sec_str else ''}. Drill down by product category and sales channel to lock in working capital for top revenue drivers and minimize order cancellations.",
                        f"**[Expand Unit Economics (AOV) & Basket Size]**: Deploy combo bundling and tiered cross-selling to lift average transaction value{f' from **{aov_fmt}**' if aov_fmt else ''} toward the **+15% target ({nxt_15})** over the next 1–2 quarters.",
                        f"**[Institutionalize Multi-Dimensional KPI Pacing]**: Establish automated daily/weekly tracking decomposing **{top_ent}** across SKUs, channels, and customer segments to detect growth bottlenecks early.",
                    ],
                }
            return {
                "role_title": "OPERATIONAL VIEW (SALES / STORE / OPERATIONS LEAD) • TRANSACTION & AOV EXECUTION",
                "role_focus": "Focus: Order Fulfillment Rate, Cross-Selling Combo Execution & Daily Channel Pacing",
                "kpis": [
                    f"Recorded {top_ent}: {top_v}",
                    kpi_2,
                    f"Operational Sprint Target (+15%): {nxt_15}",
                ],
                "actions": [
                    f"**[Audit Order Conversion & Eliminate Cancellation Leakage]**: Review all transactions contributing to **{top_ent}** (**{top_v}**{f', {sec_str}' if sec_str else ''}) to ensure 100% fulfillment SLA and prevent invalid/canceled order leakage.",
                    f"**[Activate Frontline Upsell & Combo Scripts]**: Train frontline staff and optimize digital menus to pair hero items with high-margin add-ons, lifting unit value{f' above **{aov_fmt}**' if aov_fmt else ''} toward **{nxt_15}**.",
                    f"**[Weekly SKU & Channel Breakdown Review]**: Track weekly performance by item group and sales channel to reallocate inventory and promotional support dynamically.",
                ],
            }
        else:
            kpi_2_vi = f"Chỉ số đi kèm: {sec_kpis[0]['label']} đạt {sec_kpis[0]['fmt']}{f' ({aov_lbl}: {aov_fmt})' if aov_fmt else ''}" if sec_kpis else f"Đường cơ sở xác thực: {top_v}"
            kpi_3_vi = f"Mục tiêu tăng trưởng kỳ tới (+15%): {nxt_15}"
            if persona == "ceo":
                return {
                    "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • TỔNG QUAN CHỈ SỐ & TĂNG TRƯỞNG",
                    "role_focus": "Trọng tâm: Kiểm soát chất lượng doanh thu, nâng giá trị trung bình mỗi đơn và mở rộng nguồn thu",
                    "kpis": [
                        f"Chỉ số chính ({top_ent}): {top_v}",
                        kpi_2_vi,
                        kpi_3_vi,
                    ],
                    "actions": [
                        f"**[Bảo vệ nguồn thu chính & giảm đơn hủy]**: Chỉ số **{top_ent}** đạt **{top_v}**{f' đi kèm **{sec_str}**' if sec_str else ''}. Cần xem chi tiết theo từng nhóm hàng và kênh bán để giữ nguồn vốn/hàng hóa cho mặt hàng chủ lực và hạn chế đơn bị hủy.",
                        f"**[Nâng giá trị trung bình mỗi đơn hàng]**: Thiết kế các gói bán kèm và gợi ý mua thêm nhằm nâng giá trị mỗi giao dịch{f' từ mốc **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu **+15% ({nxt_15})** trong kỳ tới.",
                        f"**[Theo dõi đều đặn theo mặt hàng & kênh bán]**: Ghi nhận và so sánh **{top_ent}** theo từng nhóm hàng, kênh bán và ngày/tuần để phát hiện sớm mặt hàng bán chậm.",
                    ],
                }
            return {
                "role_title": "QUẢN LÝ CỬA HÀNG / BÁN HÀNG • THỰC THI ĐƠN HÀNG & BÁN KÈM",
                "role_focus": "Trọng tâm: Đảm bảo giao đơn đúng hẹn, gợi ý bán kèm tại quầy và theo dõi tồn kho",
                "kpis": [
                    f"Thực đạt {top_ent}: {top_v}",
                    kpi_2_vi,
                    f"Mục tiêu kỳ tới (+15%): {nxt_15}",
                ],
                "actions": [
                    f"**[Rà soát đơn hàng & giảm tỷ lệ đơn hủy]**: Kiểm tra lại khâu tiếp nhận và xử lý các giao dịch tạo nên **{top_ent}** (**{top_v}**{f', {sec_str}' if sec_str else ''}) để khắc phục nhanh nguyên nhân khách hủy đơn hoặc giao chậm.",
                    f"**[Áp dụng gợi ý mua thêm & gói bán kèm]**: Hướng dẫn nhân viên tư vấn gợi ý thêm sản phẩm phù hợp hoặc gói kết hợp tại các kênh bán chính để tăng giá trị mỗi đơn{f' vượt mốc **{aov_fmt}**' if aov_fmt else ''}, tiến tới **{nxt_15}**.",
                    f"**[Đối chiếu sức bán từng tuần theo nhóm hàng & kênh bán]**: Theo dõi bảng tổng hợp hàng tuần để nhập bù hàng bán chạy và điều chỉnh khuyến mãi kịp thời.",
                ],
            }

    # 0. TRƯỜNG HỢP CHUỖI THỜI GIAN ĐA THỰC THỂ (MULTI-ENTITY TIME SERIES: ĐỘI NGŨ / SẢN PHẨM / THỊ TRƯỜNG THEO QUÝ / NĂM)
    if is_multi_entity_ts:
        ent_label_vi = {"team": "NHÓM / KÊNH BÁN", "geo": "KHU VỰC", "product": "SẢN PHẨM", "employee": "NHÂN SỰ", "customer": "KHÁCH HÀNG", "supplier": "NHÀ CUNG CẤP", "room": "PHÒNG", "department": "PHÒNG BAN", "title": "CHỨC DANH"}.get(entity_type, "ĐƠN VỊ")
        ent_label_en = {"team": "TEAMS", "geo": "MARKETS", "product": "PRODUCTS", "employee": "SALESPEOPLE", "customer": "CUSTOMERS", "supplier": "SUPPLIERS", "room": "ROOMS", "department": "DEPARTMENTS", "title": "JOB TITLES"}.get(entity_type, "OPERATING UNITS")
        if persona == "ceo":
            if is_en:
                return {
                    "role_title": f"C-LEVEL VIEW (CEO / CFO) • {ent_label_en} PERFORMANCE & CYCLE GOVERNANCE",
                    "role_focus": f"Focus: Cross-Period Portfolio Pacing Across {ent_label_en}, Strategic Working Capital Allocation & Trough Uplift",
                    "kpis": [
                        f"Cross-Period Baseline Mean ({n_rows} records): {mean_v}",
                        f"Benchmark High: {top_ent} ({top_v})",
                        f"Intervention Floor: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Capital & Supply Allocation for High-Performing Units]**: Prioritize working capital and inventory buffers for top-performing units like **{top_ent}** ({top_v}) to capture maximum seasonal market demand.",
                        f"**[Targeted Turnaround for Underperforming Intervals]**: For underperforming units such as **{bot_ent}** ({bot_v}), conduct root-cause margin diagnostics and deploy targeted commercial incentives to lift results toward the **{mean_v}** baseline.",
                        f"**[Dynamic Periodic Quota Governance]**: Implement dynamic quotas combining entity performance history with period seasonality instead of static flat targets."
                    ]
                }
            return {
                "role_title": f"CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • HIỆU QUẢ {ent_label_vi} THEO THỜI GIAN",
                "role_focus": f"Trọng tâm: Cân đối vốn và nguồn hàng giữa các {ent_label_vi.lower()} theo chu kỳ, kích cầu nhóm bán chậm",
                "kpis": [
                    f"Mức trung bình ({n_rows} kỳ): {mean_v}",
                    f"Mức cao nhất: {top_ent} ({top_v})",
                    f"Mức thấp nhất: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Ưu tiên vốn & hàng cho nhóm đang bán tốt]**: Chủ động giữ đủ vốn và tồn kho đệm cho các nhóm đạt kết quả cao như **{top_ent}** (**{top_v}**) để đón trọn nhu cầu mùa cao điểm.",
                    f"**[Kích cầu cho nhóm có mức thấp]**: Với nhóm thấp điểm như **{bot_ent}** (**{bot_v}**), triển khai khuyến mãi hoặc ưu đãi lấy hàng để kéo kết quả gần mức trung bình **{mean_v}**.",
                    f"**[Đặt mục tiêu linh hoạt theo mùa vụ]**: Điều chỉnh mục tiêu từng kỳ dựa trên lịch sử sức mua và yếu tố mùa vụ thay vì cào bằng mọi thời điểm."
                ]
            }
        else: # persona == "lead"
            if is_en:
                return {
                    "role_title": f"OPERATIONAL VIEW (DIRECTOR / LEAD) • {ent_label_en} EXECUTION & PACING",
                    "role_focus": f"Focus: Playbook Replication from Top Performers, Coaching & Support for Lagging Units, Periodic Audit",
                    "kpis": [
                        f"Operating Mean Baseline: {mean_v}",
                        f"Benchmark Model: {top_ent} ({top_v})",
                        f"Support Focus: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Operational Playbook Replication]**: Synthesize the key success drivers of **{top_ent}** (**{top_v}**) into standard operating playbooks for team-wide adoption.",
                        f"**[Targeted Account & Route Coaching]**: Provide direct pipeline and key account support to **{bot_ent}** (**{bot_v}**) to elevate conversion rates toward the **{mean_v}** standard.",
                        f"**[Weekly Rolling Milestone Reviews]**: Conduct weekly pacing audits to identify bottleneck accounts and reallocate lead volumes dynamically."
                    ]
                }
            return {
                "role_title": f"QUẢN LÝ BÁN HÀNG • ĐIỀU PHỐI {ent_label_vi} & KỲ HOẠT ĐỘNG",
                "role_focus": f"Trọng tâm: Nhân rộng cách làm hay của nhóm dẫn đầu, hỗ trợ nhóm yếu và theo dõi tiến độ từng tuần",
                "kpis": [
                    f"Mức trung bình: {mean_v}",
                    f"Nhóm làm mẫu tốt nhất: {top_ent} ({top_v})",
                    f"Nhóm cần hỗ trợ: {bot_ent} ({bot_v})"
                ],
                "actions": [
                    f"**[Nhân rộng cách bán hàng hiệu quả]**: Đúc kết cách tư vấn và chăm sóc khách của **{top_ent}** (**{top_v}**) để phổ biến cho các nhóm khác.",
                    f"**[Hỗ trợ trực tiếp nhóm doanh số thấp]**: Rà soát lại tệp khách hàng và gỡ vướng đơn hàng cho **{bot_ent}** (**{bot_v}**) để tiến sát mức trung bình **{mean_v}**.",
                    f"**[Kiểm tra tiến độ hàng tuần]**: Theo dõi doanh số từng tuần để điều chỉnh hỗ trợ kịp thời cho các nhóm chậm tiến độ."
                ]
            }

    # 1. TRƯỜNG HỢP CHUỖI THỜI GIAN THUẦN TÚY (PURE TIME SERIES: QUA CÁC NĂM / THÁNG / QUÝ) — TUYỆT ĐỐI KHÔNG GỌI NĂM/THÁNG LÀ "ĐƠN VỊ" HAY "NHÓM DẪN ĐẦU"
    if is_time_series:
        if is_hr:
            if persona == "ceo":
                if is_en:
                    return {
                        "role_title": "C-LEVEL VIEW (CEO / CFO / CHRO) • MULTI-YEAR BUDGET & CYCLE GOVERNANCE",
                        "role_focus": "Focus: Annual Payroll Pacing (CAGR), Fiscal Period Normalization & Multi-Year Rolling Forecast",
                        "kpis": [
                            f"Period Average ({n_rows} periods): {mean_v}/period",
                            f"Historical Peak Period: {top_ent} ({top_v})",
                            f"Initial / Trough Period: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Fiscal Period Normalization (Annualized Run-Rate)]**: When evaluating the trajectory from **{bot_ent}** ({bot_v}) to the peak in **{top_ent}** ({top_v}), normalize partial-year records (such as Year 2002 covering 8 months through August) to a 12-month annualized run-rate before setting next year's budget ceiling.",
                            f"**[Productivity-Linked Payroll Pacing]**: Anchor annual payroll growth caps around the multi-year cycle mean (**{mean_v}/period**), ensuring per-capita salary increments track enterprise revenue-per-employee growth.",
                            f"**[Multi-Year Rolling Workforce Forecast]**: Implement a 3–5 year rolling compensation model separating headcount expansion budgets from tenure-driven merit drift."
                        ]
                    }
                return {
                    "role_title": "BAN LÃNH ĐẠO / QUẢN LÝ CHUNG • HOẠCH ĐỊNH NGÂN SÁCH & CHU KỲ",
                    "role_focus": "Trọng tâm: Kiểm soát tốc độ tăng chi phí qua các năm, chuẩn hóa dữ liệu kỳ thiếu tháng và dự toán ngân sách",
                    "kpis": [
                        f"Mức trung bình chu kỳ ({n_rows} kỳ): {mean_v}/năm",
                        f"Thời điểm đạt đỉnh: {top_ent} ({top_v})",
                        f"Thời điểm khởi đầu / thấp nhất: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Quy đổi đồng nhất các kỳ kế toán]**: Khi so sánh xu hướng từ **{bot_ent}** (**{bot_v}**) đến đỉnh **{top_ent}** (**{top_v}**), cần quy đổi các năm chưa đủ 12 tháng (như Năm 2002 chỉ có 8 tháng) về mặt bằng chuẩn trước khi chốt ngân sách năm tới.",
                        f"**[Gắn tăng quỹ lương với năng suất]**: Giữ mức tăng chi phí nhân sự bám sát đường cơ sở **{mean_v}/năm**, bảo đảm lương bình quân tăng tương xứng với hiệu quả công việc.",
                        f"**[Lập dự toán nhân sự nhiều kỳ]**: Tách rõ ngân sách tuyển mới và phần tăng định kỳ theo thâm niên để chủ động cân đối dòng tiền."
                    ]
                }
            else:
                if is_en:
                    return {
                        "role_title": "OPERATIONAL VIEW (HRBP / FP&A / C&B LEAD) • ANNUAL PLANNING & PERIOD AUDIT",
                        "role_focus": "Focus: Year-over-Year Variance Reconciliation, Quarterly Hiring Pacing & Payroll Cut-off Control",
                        "kpis": [
                            f"Cycle Baseline Mean: {mean_v}/period",
                            f"Peak Period Reference: {top_ent} ({top_v})",
                            f"Peak-to-Trough Expansion: {gap_ratio_v}x ({net_gap_v})"
                        ],
                        "actions": [
                            f"**[Period Cut-Off & Accounting Reconciliation]**: Coordinate between C&B and FP&A teams to separate full 12-month fiscal periods (such as peak **{top_ent}** at **{top_v}**) from partial-year cutoffs in executive reporting.",
                            f"**[Quarterly Pacing of Merit Reviews & Hiring]**: Distribute annual hiring requisitions and salary review cycles evenly across quarters around the **{mean_v}/period** reference to smooth out cash-flow outlays.",
                            f"**[Longitudinal Wage-Drift Tracking]**: Track per-capita average salary alongside total annual payroll across periods to proactively manage tenure-driven wage drift."
                        ]
                    }
                return {
                    "role_title": "QUẢN LÝ NHÂN SỰ & TÀI CHÍNH • ĐIỀU PHỐI KẾ HOẠCH NĂM & KỲ LƯƠNG",
                    "role_focus": "Trọng tâm: Đối soát chênh lệch giữa các năm, chia đều lịch xét thưởng/tuyển dụng theo quý",
                    "kpis": [
                        f"Mức chuẩn trung bình: {mean_v}/năm",
                        f"Mốc thời gian đạt đỉnh: {top_ent} ({top_v})",
                        f"Biên độ chênh lệch (Đỉnh / Đáy): Gấp {gap_ratio_v} lần ({net_gap_v})"
                    ],
                    "actions": [
                        f"**[Ghi chú rõ kỳ đủ tháng và kỳ cắt kỳ]**: Chú thích minh bạch trong báo cáo giữa năm đủ 12 tháng (như kỳ đỉnh **{top_ent}** đạt **{top_v}**) với kỳ dữ liệu chưa trọn năm.",
                        f"**[Chia đều lịch tuyển dụng & xét lương theo quý]**: Phân bổ kế hoạch tuyển mới và tăng lương đều quanh mốc **{mean_v}/năm** giúp ổn định chi tiêu hàng quý.",
                        f"**[Theo dõi song song tổng quỹ lương & lương bình quân]**: Kiểm tra đồng thời hai chỉ số để dự trù sát ngân sách nhân sự cho kỳ sau."
                    ]
                }
        else:
            if persona == "ceo":
                if is_en:
                    return {
                        "role_title": "C-LEVEL VIEW (CEO / CFO) • BUSINESS CYCLE & SEASONAL CASH-FLOW GOVERNANCE",
                        "role_focus": "Focus: Cyclical Working Capital Planning, S&OP Demand Forecasting & Valley-Smoothing Strategy",
                        "kpis": [
                            f"Cycle Average ({n_rows} periods): {mean_v}/period",
                            f"Peak Period: {top_ent} ({top_v})",
                            f"Trough Period: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Peak-Period Working Capital & Capacity Buffer]**: Pre-allocate working capital and inventory buffers 30–45 days ahead of high-demand periods like **{top_ent}** (**{top_v}**) to capture maximum seasonal revenue.",
                            f"**[Off-Peak Valley-Smoothing Strategy]**: Counteract cyclical lows seen in **{bot_ent}** (**{bot_v}**) and lift off-peak output toward the **{mean_v}/period** baseline via B2B forward-order incentives and off-season bundles.",
                            f"**[Seasonality-Adaptive S&OP Forecasting]**: Replace flat period averages with dynamic Seasonal Index budgeting across production, logistics, and commercial finance."
                        ]
                    }
                return {
                    "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN LÝ DÒNG TIỀN & TỒN KHO THEO MÙA",
                    "role_focus": "Trọng tâm: Chuẩn bị vốn và hàng hóa trước mùa cao điểm, kích cầu ngày/kỳ vắng khách",
                    "kpis": [
                        f"Mức trung bình ({n_rows} kỳ): {mean_v}/kỳ",
                        f"Kỳ cao điểm nhất: {top_ent} ({top_v})",
                        f"Kỳ thấp điểm nhất: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Chuẩn bị vốn & hàng trước kỳ cao điểm]**: Chủ động nhập hàng dự trữ và chuẩn bị vốn lưu động trước các giai đoạn đông khách tương tự **{top_ent}** (**{top_v}**) để không bỏ lỡ đơn hàng.",
                        f"**[Kích cầu cho giai đoạn thấp điểm]**: Vào các kỳ chững lại tương tự **{bot_ent}** (**{bot_v}**), triển khai ưu đãi đặt hàng sớm hoặc gói bán kèm để kéo doanh số gần mức **{mean_v}/kỳ**.",
                        f"**[Lên kế hoạch theo lịch sử mùa vụ]**: Điều chỉnh định mức nhập hàng và chi phí theo từng ngày trong tuần / tháng cao điểm thay vì chia đều cố định."
                    ]
                }
            else:
                if is_en:
                    return {
                        "role_title": "OPERATIONAL VIEW (SALES DIRECTOR / SUPPLY CHAIN / KAM) • PERIODIC PACING & EXECUTION",
                        "role_focus": "Focus: Peak-Season Stock Availability, Off-Peak Promotional Activation & Rolling Pacing",
                        "kpis": [
                            f"Period Target Benchmark: {mean_v}/period",
                            f"Peak Execution Model: {top_ent} ({top_v})",
                            f"Off-Peak Activation Focus: {bot_ent} ({bot_v})"
                        ],
                        "actions": [
                            f"**[Zero-Stockout Preparation for Peak Periods]**: Replicate the inventory replenishment and fulfillment schedule proven during peak period **{top_ent}** (**{top_v}**) ahead of upcoming seasonal surges.",
                            f"**[Off-Peak Promotional Campaigns]**: During historically slow intervals matching **{bot_ent}** (**{bot_v}**), launch cross-selling bundles and distributor volume rebates to close at least 30% of the gap toward **{mean_v}/period**.",
                            f"**[Rolling Period-over-Period Tracking]**: Monitor weekly/monthly order pacing against historical seasonal curves to rebalance stock across channels in real time."
                        ]
                    }
                return {
                    "role_title": "QUẢN LÝ BÁN HÀNG / KHO VẬN • ĐIỀU ĐỘ HÀNG HÓA THEO KỲ",
                    "role_focus": "Trọng tâm: Đủ hàng ngày cao điểm, chạy khuyến mãi ngày thấp điểm & theo dõi bán hàng hàng tuần",
                    "kpis": [
                        f"Mức chuẩn trung bình kỳ: {mean_v}/kỳ",
                        f"Kỳ làm mẫu tốt nhất: {top_ent} ({top_v})",
                        f"Kỳ cần kích cầu: {bot_ent} ({bot_v})"
                    ],
                    "actions": [
                        f"**[Chuẩn bị đủ hàng tránh đứt hàng kỳ cao điểm]**: Áp dụng lịch nhập hàng và sắp xếp giao nhận của kỳ đỉnh **{top_ent}** (**{top_v}**) cho các đợt cao điểm tiếp theo.",
                        f"**[Tung ưu đãi vào kỳ thấp điểm]**: Trong giai đoạn bán chậm tương tự **{bot_ent}** (**{bot_v}**), đẩy mạnh combo ưu đãi và giảm giá theo số lượng để kéo doanh thu về mức **{mean_v}/kỳ**.",
                        f"**[Theo dõi tiến độ bán hàng hàng tuần]**: So sánh doanh thu từng tuần với lịch sử các kỳ trước để điều chỉnh lượng nhập hàng kịp thời."
                    ]
                }
    return __generate_persona_action_plan_core_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

