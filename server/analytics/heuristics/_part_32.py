from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def __generate_persona_action_plan_core_step_3(*, bot_ent=None, bot_v=None, conc_act_en=None, conc_act_vi=None, conc_comm_en=None, conc_comm_vi=None, entity_type=None, is_en=None, is_minmax_pair=None, is_pos_subset_plan=None, leader_short_vi_p=None, mean_v=None, n_rows=None, persona=None, top_contrib_en=None, top_contrib_vi=None, top_ent=None, top_v=None, tot_v=None, **_extra):
    if persona == "ceo":
        if is_en:
            return {
                "role_title": "C-LEVEL VIEW (CEO / CFO) • MACRO STRATEGY & CAPITAL ALLOCATION",
                "role_focus": "Focus: Portfolio ROI, Total P&L Optimization, Concentration Risk & Long-term Resource Reallocation",
                "kpis": [
                    f"Analyzed Scale: {tot_v} (Benchmark Mean: {mean_v})" if not is_minmax_pair else f"Extreme Spread: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_en,
                    "Target ROI Improvement: +12% - 18% via portfolio optimization"
                ],
                "actions": [
                    f"**[Capital & Working Capital Prioritization]**: Protect inventory buffer and commercial budget for the top-performing core (**{top_ent}** {top_contrib_en}) to lock in primary cash flow.",
                    f"**[Portfolio Concentration De-risking]**: {conc_act_en}. Reallocate growth investments toward mid-tier segments near the **{mean_v}** benchmark to reduce single-point dependency.",
                    f"**[Structural ROI & Margin Audit]**: Conduct a profitability and channel-cost audit on **{bot_ent}** (**{bot_v}**) to optimize bundling, pricing, and inventory turnover."
                ]
            }
        if entity_type == "customer":
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • QUẢN TRỊ KHÁCH HÀNG & DÒNG TIỀN",
                "role_focus": "Trọng tâm: Giữ chân khách hàng trọng điểm, kích thích mua lặp lại và tối ưu giá trị đơn",
                "kpis": [
                    f"Tổng giá trị khảo sát ({n_rows} khách hàng): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Tăng tần suất quay lại +15% ở nhóm khách hàng phổ thông",
                ],
                "actions": [
                    f"**[Chăm sóc & giữ chân khách hàng trọng điểm]**: Thiết lập chính sách ưu đãi hoặc tích điểm riêng cho khách hàng **{top_ent}** ({top_contrib_vi}) nhằm duy trì nguồn thu bền vững.",
                    f"**[Giảm rủi ro phụ thuộc tệp khách nhỏ]**: {conc_act_vi}. Chủ động triển khai khuyến mãi mua lặp lại để kéo chi tiêu nhóm khách quanh mức **{mean_v}** đi lên.",
                    f"**[Kích hoạt lại nhóm khách hàng chi tiêu thấp]**: Rà soát nhu cầu của khách hàng như **{bot_ent}** (hiện đạt **{bot_v}**) để gửi ưu đãi gói trải nghiệm hoặc gợi ý sản phẩm phù hợp.",
                ],
            }
        if entity_type == "employee":
            return {
                "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • PHÂN BỔ NHÂN SỰ & HIỆU SUẤT",
                "role_focus": "Trọng tâm: Tối ưu lịch ca làm việc, nhân rộng tay nghề cao và giữ chân nhân sự chủ chốt",
                "kpis": [
                    f"Tổng quy mô khảo sát ({n_rows} nhân sự): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Thu hẹp khoảng cách hiệu suất ít nhất 20%",
                ],
                "actions": [
                    f"**[Thưởng hiệu suất & giữ chân nhân sự nòng cốt]**: Ghi nhận đóng góp của nhân sự dẫn đầu (**{top_ent}** {top_contrib_vi}) bằng cơ chế thưởng hợp lý và giao phụ trách các lượt khách quan trọng.",
                    f"**[Cân đối phân ca & chia sẻ khách hợp lý]**: {conc_act_vi}. Đánh giá lại cách chia ca và phân bổ lượt phục vụ so với mặt bằng **{mean_v}** để tạo cơ hội đồng đều hơn.",
                    f"**[Kèm cặp nâng tay nghề cho {bot_ent}]**: Bố trí đào tạo kỹ năng tư vấn, phục vụ giữa **{top_ent}** và **{bot_ent}** (đạt **{bot_v}**) nhằm nâng doanh thu bình quân đầu người.",
                ],
            }
        if entity_type == "room":
            return {
                "role_title": "CHỦ CƠ SỞ / QUẢN LÝ PHÒNG • VẬN HÀNH & TỐI ƯU DOANH THU PHÒNG",
                "role_focus": "Trọng tâm: Duy trì tỷ lệ lấp đầy, kiểm soát chỉ số điện nước và thu phí đúng hạn",
                "kpis": [
                    f"Quy mô khảo sát ({n_rows} phòng): {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                    conc_comm_vi,
                    "Mục tiêu: Tối ưu công suất phòng & kiểm soát chi phí vận hành",
                ],
                "actions": [
                    f"**[Theo dõi sát nhóm phòng giá trị cao]**: Kiểm tra định kỳ tình trạng thiết bị và lịch thu phí của **{top_ent}** ({top_contrib_vi}) để duy trì nguồn thu ổn định.",
                    f"**[Đối chiếu mặt bằng phòng quanh mức {mean_v}]**: {conc_act_vi}. Rà soát lại đơn giá thuê và mức tiêu thụ điện/nước bất thường giữa các phòng.",
                    f"**[Cải thiện khai thác phòng {bot_ent}]**: Kiểm tra nguyên nhân doanh thu thấp tại **{bot_ent}** (đạt **{bot_v}**) do trống phòng hay thời gian thuê ngắn để có phương án chỉnh giá/quảng bá.",
                ],
            }
        act3_ceo_vi = (
            f"**[Tối ưu biên lợi nhuận & định mức nhập hàng]**: Đối chiếu giá nhập, tiền lãi thực tế và tốc độ xoay vòng vốn của **{bot_ent}** (**{bot_v}**) cùng nhóm bán chạy để tối ưu chính sách nhập hàng và gói bán kèm."
            if is_pos_subset_plan
            else f"**[Đánh giá lãi ròng & cơ cấu lại danh mục]**: Kiểm tra lại tiền lãi thực tế và chi phí duy trì của **{bot_ent}** (đạt **{bot_v}**) để điều chỉnh giá, ghép gói bán kèm hoặc cơ cấu lại lượng nhập."
        )
        return {
            "role_title": "CHỦ CỬA HÀNG / QUẢN LÝ CHUNG • TỔNG QUAN & PHÂN BỔ NGUỒN LỰC",
            "role_focus": "Trọng tâm: Giữ nguồn thu ổn định, giảm rủi ro phụ thuộc một mã hàng và tối ưu biên lợi nhuận",
            "kpis": [
                f"Quy mô khảo sát: {tot_v} (Trung bình: {mean_v})" if not is_minmax_pair else f"Biên độ 2 cực: {top_ent} ({top_v}) vs {bot_ent} ({bot_v})",
                conc_comm_vi,
                "Mục tiêu: Tối ưu biên lợi nhuận thêm +12% đến +18%"
            ],
            "actions": [
                f"**[Giữ đủ hàng & vốn cho mặt hàng chủ lực]**: Ưu tiên đảm bảo tồn kho và vốn lưu động cho {leader_short_vi_p} (**{top_ent}** {top_contrib_vi}) để giữ vững dòng tiền chính của cửa hàng.",
                f"**[Phát triển đồng đều các nguồn thu chủ lực]**: {conc_act_vi}. Chủ cửa hàng / quản lý nên đẩy mạnh bán kèm cho các mặt hàng quanh mức trung bình **{mean_v}** để tạo thêm nguồn thu ổn định.",
                act3_ceo_vi,
            ]
        }

    # Góc nhìn Quản lý Trực tiếp (persona == "lead") được cá nhân hóa chuẩn xác theo từng loại thực thể Thương mại:
    if entity_type == "product":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (CATEGORY MANAGER / TRADE MARKETING / KAM) • SKU PORTFOLIO EXECUTION",
                "role_focus": "Focus: Combo Bundling, Shelf Planogram Visibility, Safety Stock & Promotional ROI",
                "kpis": [
                    f"Category Benchmark Mean: {mean_v}",
                    f"Hero SKU Anchor: '{top_ent}' ({top_v})",
                    f"SKU for Bundling / Repositioning: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Combo Bundling & Cross-Selling Activation]**: Design promotional combo packs pairing slow-moving SKU **'{bot_ent}'** ({bot_v}) with hero SKU **'{top_ent}'** ({top_v}), and upgrade shelf placement (planogram visibility) across key accounts.",
                    f"**[Safety Stock & Inventory Turnover Calibration]**: Lock in 100% stock availability for **'{top_ent}'** to prevent stockouts, while calibrating reorder points for **'{bot_ent}'** to match actual sell-through velocity.",
                    f"**[Trade Promotion & Pricing Optimization]**: Reallocate trade marketing spend toward high-conversion SKUs and test targeted trial sampling for products below the **{mean_v}** category benchmark."
                ]
            }
        return {
            "role_title": "QUẢN LÝ BÁN HÀNG / NGÀNH HÀNG • TỐI ƯU DANH MỤC SẢN PHẨM",
            "role_focus": "Trọng tâm: Ghép gói bán kèm, sắp xếp trưng bày dễ thấy tại quầy và giữ đủ tồn kho hàng bán chạy",
            "kpis": [
                f"Mức trung bình danh mục: {mean_v}",
                f"Sản phẩm chủ lực: {top_ent} ({top_v})",
                f"Sản phẩm cần đẩy thêm / bán kèm: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Ghép gói bán kèm & ưu tiên trưng bày tại quầy]**: Ghép mặt hàng bán chậm **{bot_ent}** (hiện đạt **{bot_v}**) đi cùng sản phẩm bán chạy **{top_ent}** (**{top_v}**) theo gói ưu đãi, đồng thời đưa lên vị trí dễ nhìn nhất tại cửa hàng.",
                f"**[Giữ đủ hàng bán chạy & cân đối nhập hàng]**: Luôn đảm bảo sẵn hàng 100% cho **{top_ent}** để tránh mất khách; đồng thời điều chỉnh lượng nhập **{bot_ent}** vừa với tốc độ bán thực tế.",
                f"**[Tối ưu khuyến mãi & giá bán nhóm dưới chuẩn]**: Rà soát hiệu quả giảm giá cho các mặt hàng dưới mức trung bình (**{mean_v}**), tập trung khuyến mãi vào nhóm có khả năng xoay vòng vốn nhanh."
            ]
        }

    if entity_type == "geo":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (REGIONAL DIRECTOR / COUNTRY MANAGER / KAM) • MARKET EXPANSION",
                "role_focus": "Focus: Distributor Coverage, Regional Supply Chain Lead-Time & Localized Channel Execution",
                "kpis": [
                    f"Regional Benchmark Mean: {mean_v}",
                    f"Flagship Market Model: '{top_ent}' ({top_v})",
                    f"Market for Channel Expansion: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Regional Distributor & Key Account Audit in '{bot_ent}']**: Work with regional KAMs and local distributors in market **'{bot_ent}'** ({bot_v}) to expand active retail coverage and adapt the winning channel playbook from flagship market **'{top_ent}'** ({top_v}).",
                    f"**[Regional Fulfillment & Assortment Localization]**: Review shipment lead-times and localize the top-selling SKU assortment for markets below the **{mean_v}** benchmark, targeting a 25%–30% gap reduction over the next quarter.",
                    f"**[Targeted Regional Trade Activation]**: Focus local promotional budgets on high-density urban accounts and top-tier retail chains in each territory."
                ]
            }
        return {
            "role_title": "QUẢN LÝ KHU VỰC • MỞ RỘNG ĐIỂM BÁN & NGUỒN HÀNG",
            "role_focus": "Trọng tâm: Mở rộng độ phủ đại lý, rút ngắn thời gian giao hàng và điều chỉnh mặt hàng hợp thị hiếu khu vực",
            "kpis": [
                f"Mức trung bình khu vực: {mean_v}",
                f"Khu vực làm mẫu dẫn đầu: {top_ent} ({top_v})",
                f"Khu vực cần mở rộng độ phủ: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Mở rộng điểm bán & đưa hàng chủ lực vào {bot_ent}]**: Phối hợp với các điểm bán / đại lý tại **{bot_ent}** (hiện đạt **{bot_v}**) để bổ sung nhóm mặt hàng đang bán chạy tại khu vực dẫn đầu **{top_ent}** (**{top_v}**).",
                f"**[Rút ngắn giao hàng & chọn hàng hợp thị hiếu vùng]**: Rà soát thời gian giao hàng và cơ cấu mặt hàng tại các khu vực dưới chuẩn (**{mean_v}**), đặt mục tiêu thu hẹp 25%–30% khoảng cách trong quý tới.",
                f"**[Tập trung khuyến mãi tại các điểm bán đông khách]**: Dồn ngân sách ưu đãi vào các điểm bán và đại lý có lượng khách qua lại lớn nhất từng khu vực."
            ]
        }

    if entity_type == "team":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (SALES DIRECTOR / TEAM LEAD / KAM) • SQUAD EXECUTION & PIPELINE",
                "role_focus": "Focus: Cross-Team Playbook Sharing, Weekly Squad Quota Pacing & Account Allocation",
                "kpis": [
                    f"Team Benchmark Mean: {mean_v}",
                    f"Benchmark Squad: Team '{top_ent}' ({top_v})",
                    f"Priority Support Squad: Team '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Cross-Squad Playbook Workshop & Pipeline Review]**: Convene the Team Lead and members of squad **'{bot_ent}'** ({bot_v}) to unblock stalled B2B deals and adopt the winning pitch playbook and SKU mix of leading squad **'{top_ent}'** ({top_v}).",
                    f"**[30-Day Weekly Squad Quota Pacing]**: Break down monthly targets into weekly sprint milestones for teams below the **{mean_v}** benchmark, aiming to close at least 30% of the gap within 4 weeks.",
                    f"**[Account Territory & Basket Size Optimization]**: Rebalance key account assignments and incentivize high-margin cross-selling across all sales squads."
                ]
            }
        return {
            "role_title": "QUẢN LÝ NHÓM / KÊNH BÁN • ĐIỀU PHỐI BÁN HÀNG",
            "role_focus": "Trọng tâm: Chia sẻ cách bán hiệu quả, theo dõi đơn hàng theo tuần và phân bổ tệp khách hợp lý",
            "kpis": [
                f"Mức trung bình nhóm / kênh: {mean_v}",
                f"Nhóm làm mẫu tốt nhất: {top_ent} ({top_v})",
                f"Nhóm cần hỗ trợ thêm: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Rà soát đơn hàng & chia sẻ cách bán từ {top_ent}]**: Kiểm tra các đơn đang vướng của nhóm **{bot_ent}** (hiện đạt **{bot_v}**) và áp dụng cách tư vấn bán chạy từ nhóm **{top_ent}** (**{top_v}**).",
                f"**[Chia mục tiêu tháng thành mốc từng tuần]**: Với các nhóm dưới mức trung bình (**{mean_v}**), theo dõi kết quả mỗi tuần để thu hẹp tối thiểu 30% khoảng cách trong 30 ngày.",
                f"**[Phân bổ lại tệp khách & tăng giá trị mỗi đơn]**: Rà soát danh sách khách quen và đẩy mạnh gợi ý mua kèm các mặt hàng chủ lực."
            ]
        }

    if entity_type == "customer":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (CRM / CUSTOMER SUCCESS LEAD) • RETENTION & UPSELL",
                "role_focus": "Focus: VIP Account Care, Loyalty Incentives & Reactivating Lower-Spend Customers",
                "kpis": [
                    f"Customer Spend Mean: {mean_v}",
                    f"Top Customer Anchor: '{top_ent}' ({top_v})",
                    f"Growth Opportunity Account: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[VIP Follow-Up for '{top_ent}']**: Lock in dedicated service perks and priority booking for **{top_ent}** (**{top_v}**) to maximize lifetime retention.",
                    f"**[Lift Mid-Tier Repeat Orders]**: Run bundled membership promotions for accounts near **{mean_v}** to increase visit/order frequency.",
                    f"**[Targeted Outreach for '{bot_ent}']**: Follow up with lower-spend customers such as **{bot_ent}** (**{bot_v}**) using tailored add-on recommendations.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ CHĂM SÓC KHÁCH HÀNG • GIỮ CHÂN & TĂNG TẦN SUẤT MUA",
            "role_focus": "Trọng tâm: Chăm sóc khách hàng thân thiết, gợi ý mua thêm và kích hoạt khách chi tiêu thấp",
            "kpis": [
                f"Mức chi tiêu bình quân: {mean_v}",
                f"Khách hàng trọng điểm #1: {top_ent} ({top_v})",
                f"Khách hàng cần kích cầu thêm: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Chăm sóc đặc biệt khách hàng {top_ent}]**: Ghi nhận lịch sử mua/sử dụng dịch vụ của **{top_ent}** (**{top_v}**) để áp dụng ưu đãi thành viên hoặc lịch nhắc chăm sóc định kỳ.",
                f"**[Gợi ý combo nâng giá trị đơn quanh mức {mean_v}]**: Thiết kế gói ưu đãi mua kèm hoặc thẻ tích điểm cho khách hàng quanh mức bình quân **{mean_v}**.",
                f"**[Nhắn ưu đãi quay lại cho {bot_ent}]**: Liên hệ nhóm khách chi tiêu thấp như **{bot_ent}** (**{bot_v}**) bằng mã giảm giá cho lần giao dịch kế tiếp.",
            ],
        }

    if entity_type == "room":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (PROPERTY / FACILITY LEAD) • ROOM BILLING & METER AUDIT",
                "role_focus": "Focus: Meter Reading Verification, Occupancy Management & Timely Rent Collection",
                "kpis": [
                    f"Room Benchmark Mean: {mean_v}",
                    f"Highest Room Figure: '{top_ent}' ({top_v})",
                    f"Lowest Room Figure: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Verify Meter & Billing Logs for '{top_ent}']**: Cross-check utility readings and service charges for **{top_ent}** (**{top_v}**) before issuing monthly notices.",
                    f"**[Audit Maintenance & Occupancy Rate]**: Inspect rooms near the **{mean_v}** baseline and review tenant turnover in **{bot_ent}** (**{bot_v}**).",
                    f"**[Automate Periodic Payment Reminders]**: Standardize cutoff dates for electric/water index recording across all rooms.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ PHÒNG & VẬN HÀNH • ĐỐI SOÁT CHỈ SỐ & LẤP ĐẦY PHÒNG",
            "role_focus": "Trọng tâm: Đối chiếu điện/nước định kỳ, bảo trì phòng trống và thu tiền đúng hạn",
            "kpis": [
                f"Mức bình quân mỗi phòng: {mean_v}",
                f"Phòng dẫn đầu: {top_ent} ({top_v})",
                f"Phòng mức thấp / cần rà soát: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Đối chiếu hóa đơn & chỉ số phòng {top_ent}]**: Kiểm tra chốt chỉ số điện, nước và phí dịch vụ của **{top_ent}** (**{top_v}**) trước khi gửi thông báo thu tiền.",
                f"**[Rà soát nguyên nhân chênh lệch tại {bot_ent}]**: Kiểm tra lịch sử trống phòng hoặc ngày dọn vào của **{bot_ent}** (**{bot_v}**) so với mức bình quân **{mean_v}**.",
                f"**[Chuẩn hóa lịch chốt sổ từng kỳ]**: Ghi nhận đầy đủ chỉ số đầu kỳ/cuối kỳ và trạng thái đã thu tiền cho tất cả các phòng.",
            ],
        }

    if entity_type == "supplier":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (PROCUREMENT / SUPPLY LEAD) • VENDOR MANAGEMENT",
                "role_focus": "Focus: Volume Rebates, Delivery SLA & Secondary Supplier Backup",
                "kpis": [
                    f"Vendor Spend Mean: {mean_v}",
                    f"Primary Vendor: '{top_ent}' ({top_v})",
                    f"Secondary Vendor: '{bot_ent}' ({bot_v})",
                ],
                "actions": [
                    f"**[Negotiate Volume Rebates with '{top_ent}']**: Leverage **{top_v}** volume with **{top_ent}** to request better payment terms or tier discounts.",
                    f"**[Benchmark Unit Cost Near {mean_v}]**: Compare unit pricing and defect rates across suppliers around **{mean_v}**.",
                    f"**[Diversify Supply Risk Beyond '{bot_ent}']**: Qualify backup supply capacity from **{bot_ent}** (**{bot_v}**) to avoid single-vendor bottlenecks.",
                ],
            }
        return {
            "role_title": "QUẢN LÝ NHẬP HÀNG / CUNG ỨNG • ĐỐI SOÁT NHÀ CUNG CẤP",
            "role_focus": "Trọng tâm: Đàm phán chiết khấu theo sản lượng, kiểm tra công nợ nhập và nguồn hàng dự phòng",
            "kpis": [
                f"Mức nhập bình quân mỗi NCC: {mean_v}",
                f"Nhà cung cấp chính: {top_ent} ({top_v})",
                f"Nhà cung cấp quy mô nhỏ: {bot_ent} ({bot_v})",
            ],
            "actions": [
                f"**[Đàm phán chiết khấu với {top_ent}]**: Dựa trên quy mô giao dịch **{top_v}** với **{top_ent}** để thương lượng thêm chiết khấu hoặc giãn hạn thanh toán.",
                f"**[So sánh đơn giá nhập quanh mốc {mean_v}]**: Đối chiếu giá nhập cùng mặt hàng giữa các nhà cung cấp để tối ưu giá vốn.",
                f"**[Duy trì nguồn dự phòng từ {bot_ent}]**: Giữ kết nối ổn định với **{bot_ent}** (**{bot_v}**) để chủ động thay thế khi nguồn chính thiếu hàng.",
            ],
        }

    if entity_type == "employee":
        if is_en:
            return {
                "role_title": "OPERATIONAL VIEW (SALES TEAM LEAD / REGIONAL MANAGER) • 1-ON-1 REP COACHING",
                "role_focus": "Focus: 1-on-1 Rep Coaching, Weekly Pipeline Unblocking & Best-Practice Replication",
                "kpis": [
                    f"Benchmark to Beat (Rep Mean): {mean_v}",
                    f"Role Model Rep: '{top_ent}' ({top_v})",
                    f"1-on-1 Coaching Focus: '{bot_ent}' ({bot_v})"
                ],
                "actions": [
                    f"**[Immediate Weekly Action — 1-on-1 Coaching & Playbook]**: Conduct a 1-on-1 pipeline review with sales rep **'{bot_ent}'** ({bot_v}) this week and pair them with top performer **'{top_ent}'** ({top_v}) to replicate winning pitch scripts and account handling.",
                    f"**[30-Day Individual Quota & Conversion Fix]**: Set weekly micro-targets for reps below the **{mean_v}** benchmark to close at least 30% of the performance gap within 4 weeks.",
                    f"**[Key Account & High-Velocity SKU Focus]**: Focus daily standups on high-conversion products and priority accounts proven by **'{top_ent}'**."
                ]
            }
        return {
            "role_title": "QUẢN LÝ TRỰC TIẾP • HỖ TRỢ & KÈM CẶP NHÂN VIÊN",
            "role_focus": "Trọng tâm: Trao đổi 1-1 cùng nhân viên, tháo gỡ đơn khó trong tuần và chia sẻ cách tư vấn tốt",
            "kpis": [
                f"Mức trung bình cần vượt: {mean_v}",
                f"Nhân sự làm mẫu tốt nhất: {top_ent} ({top_v})",
                f"Nhân sự cần kèm cặp 1-1: {bot_ent} ({bot_v})"
            ],
            "actions": [
                f"**[Trao đổi 1-1 & hướng dẫn cách tư vấn tốt]**: Quản lý ngồi làm việc 1-1 cùng **{bot_ent}** (hiện đạt **{bot_v}**) để rà soát đơn hàng chậm và học hỏi cách giới thiệu sản phẩm hiệu quả của **{top_ent}** (**{top_v}**).",
                f"**[Mục tiêu 30 ngày — Kéo kết quả lên mức trung bình]**: Chia nhỏ mục tiêu theo tuần cho nhân sự dưới mức **{mean_v}** và hỗ trợ chốt các khách quan trọng để thu hẹp 30% khoảng cách.",
                f"**[Tối ưu giỏ hàng & chăm sóc khách quen]**: Theo dõi tỷ lệ chốt đơn và tập trung giới thiệu các mặt hàng có sức mua cao nhất."
            ]
        }

    # Mặc định an toàn cho entity_type == "general" (không gắn nhãn sai thành nhân viên hoặc mặt hàng)
    if is_en:
        return {
            "role_title": "OPERATIONAL VIEW (OPERATIONS LEAD) • BENCHMARK & EXECUTION",
            "role_focus": "Focus: Replicating Top-Unit Practices, Closing Gaps & Periodic Monitoring",
            "kpis": [
                f"Portfolio Mean Baseline: {mean_v}",
                f"Top Unit Benchmark: '{top_ent}' ({top_v})",
                f"Priority Improvement Unit: '{bot_ent}' ({bot_v})",
            ],
            "actions": [
                f"**[Replicate Best Practices from '{top_ent}']**: Audit drivers behind **{top_ent}** (**{top_v}**) and adapt proven workflows for lower-performing units.",
                f"**[Target Lift Toward {mean_v}]**: Set weekly tracking milestones for **{bot_ent}** (**{bot_v}**) to narrow the gap toward the **{mean_v}** baseline.",
                f"**[Standardize Weekly Breakdown Checks]**: Monitor performance consistency across all units in upcoming cycles.",
            ],
        }
    return {
        "role_title": "QUẢN LÝ VẬN HÀNH • TỐI ƯU HIỆU SUẤT THEO ĐƠN VỊ",
        "role_focus": "Trọng tâm: Nhân rộng cách làm hiệu quả từ nhóm đầu bảng và nâng nhóm dưới chuẩn",
        "kpis": [
            f"Mức bình quân tham chiếu: {mean_v}",
            f"Đơn vị dẫn đầu: {top_ent} ({top_v})",
            f"Đơn vị cần cải thiện: {bot_ent} ({bot_v})",
        ],
        "actions": [
            f"**[Nhân rộng quy trình tốt từ {top_ent}]**: Đối chiếu yếu tố giúp **{top_ent}** đạt **{top_v}** để áp dụng sang các nhóm có mức đóng góp thấp hơn.",
            f"**[Thu hẹp khoảng cách về mốc {mean_v}]**: Đặt mục tiêu cải thiện theo tuần cho **{bot_ent}** (hiện đạt **{bot_v}**) để tiến gần mức trung bình **{mean_v}**.",
            f"**[Theo dõi phân hóa định kỳ]**: Rà soát dữ liệu chi tiết theo từng đơn vị mỗi kỳ để điều phối nguồn lực hợp lý.",
        ],
    }

