from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _build_distinct_execution_detail(
    idx: int,
    brief_verdict: str,
    plan_dict: dict,
    tree: dict,
    is_en: bool = False
) -> str:
    """Sinh nội dung 'Số liệu đối chiếu & Hướng dẫn chi tiết' (Progressive Disclosure) ĐỘC LẬP HOÀN TOÀN
    cho từng thẻ Ưu tiên 1, 2, 3 — tuyệt đối không lặp lại câu brief_action phía trên và không trùng nhau giữa 3 thẻ.
    """
    unit_diag = plan_dict.get("unit_diagnostic")
    entity_type = tree.get("entity_type", "general")
    is_ts = tree.get("is_time_series", False)
    is_hr = tree.get("is_hr", False)

    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")
    tot_v = tree.get("total_val_fmt", "0")
    net_gap_v = tree.get("net_gap_fmt", "0")
    gap_ratio_v = tree.get("gap_ratio_fmt", "1.0")
    top_sh = float(tree.get("top_share", 0.0))
    top3_sh = float(tree.get("top3_share", 0.0))

    branches = tree.get("branches", [])
    confirmed_or_partial = [b for b in branches if b.get("status") in ("CONFIRMED", "PARTIAL")]
    confirmed_or_partial.sort(key=lambda x: x.get("rank", 99))
    h1 = confirmed_or_partial[0] if len(confirmed_or_partial) >= 1 else (branches[0] if branches else {})
    h2 = confirmed_or_partial[1] if len(confirmed_or_partial) >= 2 else (branches[1] if len(branches) >= 2 else {})
    h1_id = h1.get("id", "H1")
    h2_id = h2.get("id", "H2")

    if unit_diag:
        u_name = unit_diag.get("unit_name", "")
        u_rank = int(unit_diag.get("rank", 1))
        n_units = int(unit_diag.get("total_units", 1))
        u_fmt = unit_diag.get("unit_val_fmt", "")
        u_mean_fmt = unit_diag.get("mean_val_fmt", mean_v)
        u_top_name = unit_diag.get("top_name", top_ent)
        u_top_fmt = unit_diag.get("top_val_fmt", top_v)
        u_sec_name = unit_diag.get("second_name", "Top 2")
        u_sec_fmt = unit_diag.get("second_val_fmt", "")
        u_lead_sec = unit_diag.get("lead_over_second_fmt", "")
        u_bot_name = unit_diag.get("bot_name", bot_ent)
        u_bot_fmt = unit_diag.get("bot_val_fmt", bot_v)
        u_tot_fmt = unit_diag.get("total_val_fmt", tot_v)
        u_share = float(unit_diag.get("share_pct", 0.0))
        u_vs_mean = float(unit_diag.get("vs_mean_pct", 0.0))
        u_pct_mean = float(unit_diag.get("pct_of_mean", 100.0))
        u_pct_top = float(unit_diag.get("pct_of_top", 100.0))
        u_gap_mean = unit_diag.get("gap_to_mean_fmt", "")
        u_gap_top = unit_diag.get("gap_to_top_fmt", "")
        u_next_fmt = unit_diag.get("next_target_fmt", "")
        u_next_delta = unit_diag.get("next_delta_fmt", "")
        u_weekly_delta = unit_diag.get("weekly_delta_fmt", "")
        u_next_vs_mean_pct = float(unit_diag.get("next_vs_mean_pct", 108.0))
        sec_metrics = unit_diag.get("secondary_metrics", [])
        sec_str = f" • Chỉ số phụ trợ: {', '.join(sec_metrics)}" if (sec_metrics and not is_en) else (f" • Extra metrics: {', '.join(sec_metrics)}" if sec_metrics else "")

        if idx == 0:
            # Thẻ 1: Đối chiếu vị thế thực tế & Hướng dẫn can thiệp trực tiếp (0–14 ngày)
            if is_en:
                if u_rank == 1:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#1/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** of total **{u_tot_fmt}**), outperforming the company mean (**{u_mean_fmt}**) by **{u_vs_mean:+.1f}%** and leading #2 **{u_sec_name}** (**{u_sec_fmt}**) by **+{u_lead_sec}**{sec_str}."
                elif u_vs_mean >= 0:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#{u_rank}/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** share), beating the company mean (**{u_mean_fmt}**) by **{u_vs_mean:+.1f}%**, with a **-{u_gap_top}** gap (**{u_pct_top:.1f}%** ratio) to #1 **{u_top_name}** (**{u_top_fmt}**){sec_str}."
                else:
                    stat_line = f"**Quantitative Benchmark**: **{u_name}** ranks **#{u_rank}/{n_units}** at **{u_fmt}** (**{u_share:.1f}%** share), trailing the company mean (**{u_mean_fmt}**) by **{u_vs_mean:.1f}%** (**-{u_gap_mean}** deficit) and #1 **{u_top_name}** (**{u_top_fmt}**) by **-{u_gap_top}**{sec_str}."
                steps_line = f"**14-Day Execution Steps**: (1) Audit top 20% core accounts/channels driving **{u_name}**; (2) Lock 100% safety stock & fulfillment SLA; (3) Remove immediate conversion bottlenecks aligned with **{h1_id}**."
            else:
                if u_rank == 1:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** đứng **Hạng #1/{n_units}** toàn hệ thống với **{u_fmt}** (chiếm **{u_share:.1f}%** tổng quy mô **{u_tot_fmt}**), vượt chuẩn bình quân (**{u_mean_fmt}**) tới **{u_vs_mean:+.1f}%** và dẫn trước vị trí #2 **{u_sec_name}** (**{u_sec_fmt}**) khoảng cách **+{u_lead_sec}**{sec_str}."
                elif u_vs_mean >= 0:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** xếp **Hạng #{u_rank}/{n_units}** với **{u_fmt}** (đóng góp **{u_share:.1f}%**), vượt chuẩn bình quân công ty (**{u_mean_fmt}**) là **{u_vs_mean:+.1f}%** nhưng còn cách vị trí #1 **{u_top_name}** (**{u_top_fmt}**) đúng **-{u_gap_top}** (đạt **{u_pct_top:.1f}%** quy mô Top 1){sec_str}."
                else:
                    stat_line = f"**Số liệu đối chiếu**: **{u_name}** xếp **Hạng #{u_rank}/{n_units}** với **{u_fmt}** (tỷ trọng **{u_share:.1f}%**), thấp hơn chuẩn bình quân (**{u_mean_fmt}**) là **{u_vs_mean:.1f}%** (hụt **-{u_gap_mean}**) và kém vị trí #1 **{u_top_name}** (**{u_top_fmt}**) tới **-{u_gap_top}**{sec_str}."
                if entity_type == "product":
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Giữ đủ tồn kho an toàn không đứt hàng cho **{u_name}**; (2) Ưu tiên trưng bày ở vị trí dễ thấy tại quầy / kệ; (3) Theo dõi tỷ lệ đáp ứng đơn hàng theo yếu tố **{h1_id}**."
                elif entity_type == "geo":
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Rà soát danh sách đại lý / khách hàng trọng điểm tại **{u_name}**; (2) Đối chiếu độ phủ các mặt hàng chủ lực so với **{u_top_name}**; (3) Khóa lịch đặt hàng đầu kỳ theo yếu tố **{h1_id}**."
                elif entity_type in ("team", "employee"):
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Rà soát 1-1 danh mục báo giá / đơn hàng lớn nhất của **{u_name}** trong tuần này; (2) Ưu tiên nguồn hàng và mức chiết khấu hợp lý cho khách hàng tiềm năng cao; (3) Tháo gỡ vướng mắc chốt đơn theo yếu tố **{h1_id}**."
                else:
                    steps_line = f"**Hướng dẫn triển khai (0–14 ngày)**: (1) Khoanh vùng 20% mặt hàng / khách hàng tạo ra 80% doanh thu tại **{u_name}**; (2) Ưu tiên đủ vốn và nguồn lực vận hành; (3) Xử lý dứt điểm điểm nghẽn theo yếu tố **{h1_id}**."
            return f"{stat_line}<br/>{steps_line}"

        elif idx == 1:
            # Thẻ 2: Lượng hóa chỉ tiêu kỳ tới (Quota Breakdown) & Đòn bẩy thương mại (30–90 ngày)
            if is_en:
                stat_line = (
                    f"**Quota & Uplift Breakdown**: Target lifts **{u_name}** from **{u_fmt}** to **{u_next_fmt}** "
                    f"(net incremental gain of **+{u_next_delta}**, averaging **+{u_weekly_delta}/week**, reaching **{u_next_vs_mean_pct:.1f}%** of the **{u_mean_fmt}** company benchmark)."
                )
                if entity_type == "employee":
                    steps_line = (
                        f"**30–90 Day Execution Steps**: (1) Break down the **+{u_next_delta}** target into weekly sprint quotas (**+{u_weekly_delta}/week**) assigned directly to sales rep **{u_name}**; "
                        f"(2) Deploy upsell and cross-sell scripts on high-conversion products for each deal; "
                        f"(3) Conduct 1-on-1 field coaching aligned with **{h2_id}**."
                    )
                else:
                    steps_line = (
                        f"**30–90 Day Execution Steps**: (1) Break down the **+{u_next_delta}** incremental target into weekly sprint quotas (**+{u_weekly_delta}/week**); "
                        f"(2) Launch tiered volume rebates & cross-sell bundles aligned with **{h2_id}**; "
                        f"(3) Track basket size (AOV) and reorder frequency bi-weekly."
                    )
            else:
                unit_verb_target_vi = {
                    "employee": "giúp nhân sự đạt",
                    "product": "giúp sản phẩm đạt",
                    "geo": "đưa thị trường đạt",
                    "team": "đưa đội ngũ đạt",
                    "department": "đưa phòng ban đạt",
                    "title": "đưa ngạch chức danh đạt",
                }.get(entity_type, "đưa đơn vị đạt")
                stat_line = (
                    f"**Lượng hóa chỉ tiêu kỳ tới**: Lộ trình nâng kết quả của **{u_name}** từ **{u_fmt}** lên mốc **{u_next_fmt}** "
                    f"(tăng trưởng ròng **+{u_next_delta}**, tương đương định mức cuốn chiếu **+{u_weekly_delta}/tuần**, {unit_verb_target_vi} **{u_next_vs_mean_pct:.1f}%** so với chuẩn bình quân **{u_mean_fmt}**)."
                )
                if entity_type == "product":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Thiết kế gói bán kèm ghép **{u_name}** với các mặt hàng biên lợi nhuận cao để nâng giá trị đơn hàng; "
                        f"(2) Áp dụng ưu đãi theo số lượng mua cho khách / đại lý nhập vượt mức **+{u_weekly_delta}/tuần**; "
                        f"(3) Tối ưu khuyến mãi tại điểm bán theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "geo":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Phân bổ mục tiêu tăng thêm **+{u_next_delta}** (**+{u_weekly_delta}/tuần**) xuống từng đại lý / điểm bán tại **{u_name}**; "
                        f"(2) Kích hoạt chương trình ưu đãi đặt hàng sớm và gói bán kèm theo khu vực; "
                        f"(3) Mở rộng độ phủ điểm bán lẻ theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "employee":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Chia nhỏ mục tiêu **+{u_next_delta}** thành định mức tuần (**+{u_weekly_delta}/tuần**) giao trực tiếp cho nhân sự **{u_name}**; "
                        f"(2) Áp dụng cách gợi ý mua thêm / bán kèm các mặt hàng chủ lực trên mỗi đơn hàng; "
                        f"(3) Quản lý kèm cặp thực chiến 1-1 để nâng tỷ lệ chốt đơn theo yếu tố **{h2_id}**."
                    )
                elif entity_type == "team":
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Chia nhỏ mục tiêu **+{u_next_delta}** thành định mức tuần (**+{u_weekly_delta}/tuần**) cho từng thành viên trong đội **{u_name}**; "
                        f"(2) Áp dụng cách gợi ý mua thêm / bán kèm các mặt hàng chủ lực trên mỗi đơn hàng; "
                        f"(3) Kèm cặp thực tế để nâng tỷ lệ chốt đơn theo yếu tố **{h2_id}**."
                    )
                else:
                    steps_line = (
                        f"**Hướng dẫn triển khai (30–90 ngày)**: (1) Phân rã mục tiêu tăng thêm **+{u_next_delta}** thành định mức theo tuần (**+{u_weekly_delta}/tuần**) tại **{u_name}**; "
                        f"(2) Triển khai gói đòn bẩy khuyến khích hiệu suất gắn với yếu tố **{h2_id}**; "
                        f"(3) Đối soát tỷ lệ hoàn thành chỉ tiêu vào cuối mỗi tháng."
                    )
            return f"{stat_line}<br/>{steps_line}"

        else:
            # Thẻ 3: Định chuẩn hệ thống (SOP & Governance) & Kiểm soát biên độ (Dài hạn)
            leader_noun_vi = {
                "employee": "thành tích của nhân sự dẫn đầu",
                "product": "quy mô của sản phẩm dẫn đầu",
                "geo": "quy mô của thị trường dẫn đầu",
                "team": "quy mô của đội ngũ dẫn đầu",
                "department": "quy mô của khối/phòng ban dẫn đầu",
                "title": "quy mô của ngạch chức danh dẫn đầu",
                "time_series": "kỳ dẫn đầu",
            }.get(entity_type, "quy mô của đơn vị dẫn đầu")

            top_ent_desc_vi = {
                "employee": f"nhân sự dẫn đầu **#1 {u_top_name}**",
                "product": f"sản phẩm dẫn đầu **#1 {u_top_name}**",
                "geo": f"thị trường dẫn đầu **#1 {u_top_name}**",
                "team": f"đội ngũ dẫn đầu **#1 {u_top_name}**",
                "department": f"phòng ban dẫn đầu **#1 {u_top_name}**",
                "title": f"ngạch dẫn đầu **#1 {u_top_name}**",
                "time_series": f"kỳ dẫn đầu **#1 {u_top_name}**",
            }.get(entity_type, f"đơn vị dẫn đầu **#1 {u_top_name}**")

            leader_noun_en = {
                "employee": "top performer",
                "product": "hero product",
                "geo": "flagship market",
                "team": "leading squad",
            }.get(entity_type, "leading unit")

            if is_en:
                if u_rank == 1:
                    stat_line = (
                        f"**System Governance Benchmark**: **#1 {u_name}** (**{u_fmt}**) operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**), "
                        f"leading #2 **{u_sec_name}** (**{u_sec_fmt}**) by **+{u_lead_sec}** while the system floor (**{u_bot_name}**) stands at **{u_bot_fmt}**."
                    )
                elif u_rank == n_units:
                    stat_line = (
                        f"**System Governance Benchmark**: **{u_name}** (**{u_fmt}**) operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**) "
                        f"and **{u_pct_top:.1f}%** of {leader_noun_en} **#1 {u_top_name}** (**{u_top_fmt}**), trailing #2 **{u_sec_name}** (**{u_sec_fmt}**)."
                    )
                else:
                    stat_line = (
                        f"**System Governance Benchmark**: **{u_name}** currently operates at **{u_pct_mean:.1f}%** of the company mean (**{u_mean_fmt}**) "
                        f"and **{u_pct_top:.1f}%** of #1 **{u_top_name}** (**{u_top_fmt}**), while the lowest unit (**{u_bot_name}**) stands at **{u_bot_fmt}**."
                    )
                if entity_type == "employee":
                    steps_line = (
                        f"**SOP & Pacing Governance**: (1) Codify best-practice pitch scripts and client handling from **#1 {u_top_name}** into internal sales playbooks; "
                        f"(2) Set an automated weekly pacing alert if **{u_name}** deviates more than **±5%** from the **{u_mean_fmt}** baseline; "
                        f"(3) Conduct monthly 1-on-1 development reviews."
                    )
                else:
                    steps_line = (
                        f"**SOP & Pacing Governance**: (1) Codify best-practice workflows from **#1 {u_top_name}** into a standardized SOP; "
                        f"(2) Set an automated weekly pacing alert if **{u_name}** deviates more than **±5%** from the **{u_mean_fmt}** baseline; "
                        f"(3) Conduct quarterly cross-unit benchmark reviews."
                    )
            else:
                if u_rank == 1:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: Vị trí dẫn đầu **#1 {u_name}** (**{u_fmt}**) hiện đạt **{u_pct_mean:.1f}%** mốc chuẩn trung bình công ty (**{u_mean_fmt}**), "
                        f"tạo khoảng cách **+{u_lead_sec}** so với #2 **{u_sec_name}** (**{u_sec_fmt}**) và bỏ xa mốc sàn hệ thống **{u_bot_name}** (**{u_bot_fmt}**)."
                    )
                elif u_rank == n_units:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: **{u_name}** (**{u_fmt}**) hiện đạt **{u_pct_mean:.1f}%** so với chuẩn trung bình công ty (**{u_mean_fmt}**), "
                        f"bằng **{u_pct_top:.1f}%** {leader_noun_vi} **#1 {u_top_name}** (**{u_top_fmt}**) và kém vị trí #2 **{u_sec_name}** (**{u_sec_fmt}**)."
                    )
                else:
                    stat_line = (
                        f"**Đối chiếu định chuẩn hệ thống**: **{u_name}** hiện đạt **{u_pct_mean:.1f}%** so với mốc chuẩn trung bình công ty (**{u_mean_fmt}**) "
                        f"và bằng **{u_pct_top:.1f}%** {top_ent_desc_vi} (**{u_top_fmt}**), trong khi mốc sàn toàn hệ thống đang ở mức **{u_bot_fmt}** (**{u_bot_name}**)."
                    )
                if entity_type == "employee":
                    steps_line = (
                        f"**Hướng dẫn chuẩn hóa & kiểm soát (Quý/Năm)**: (1) Chuẩn hóa cách tiếp cận khách hàng và danh mục sản phẩm của **#1 {u_top_name}** thành tài liệu hướng dẫn nội bộ; "
                        f"(2) Thiết lập cảnh báo tiến độ hàng tuần nếu kết quả của **{u_name}** lệch quá **±5%** so với đường chuẩn **{u_mean_fmt}**; "
                        f"(3) Đồng bộ tiêu chí đánh giá từ **{h1_id}** & **{h2_id}** vào kế hoạch phát triển cá nhân."
                    )
                else:
                    steps_line = (
                        f"**Hướng dẫn chuẩn hóa & kiểm soát (Quý/Năm)**: (1) Đóng gói quy trình đặt hàng, cơ cấu mặt hàng và tiêu chuẩn xử lý đơn hiệu quả nhất thành quy trình chuẩn; "
                        f"(2) Thiết lập cảnh báo tiến độ hàng tuần nếu kết quả của **{u_name}** lệch quá **±5%** so với đường chuẩn **{u_mean_fmt}**; "
                        f"(3) Đồng bộ quy chuẩn quản lý từ **{h1_id}** & **{h2_id}** sang các kỳ kế hoạch tiếp theo."
                    )
            return f"{stat_line}<br/>{steps_line}"

    # Trường hợp Góc nhìn Vĩ mô (CEO/CFO) hoặc Toàn bộ các đơn vị (Macro / All-Units View)
    is_scalar_summary = tree.get("is_scalar_summary", False)
    is_single_row = tree.get("is_single_row", False)
    if is_scalar_summary or is_single_row or str(top_ent).strip() == str(bot_ent).strip():
        sec_str = tree.get("secondary_summary_str", "")
        aov_fmt = tree.get("derived_aov_fmt", "")
        nxt_15 = tree.get("next_target_15_fmt", mean_v)
        sec_clause_vi = f" (đi kèm **{sec_str}**{f', bình quân **{aov_fmt}**' if aov_fmt else ''})" if sec_str else ""
        sec_clause_en = f" (alongside **{sec_str}**{f', averaging **{aov_fmt}**' if aov_fmt else ''})" if sec_str else ""
        if idx == 0:
            if is_en:
                stat_line = f"**Macro KPI Verification**: **{top_ent}** stands at **{top_v}**{sec_clause_en}, validated across qualifying records."
                steps_line = f"**Execution Steps (0–30 Days)**: (1) Drill down **{top_ent}** (**{top_v}**) by product, channel, and order status; (2) Lock fulfillment SLAs and reduce canceled/invalid orders aligned with **{h1_id}**; (3) Track daily cash-flow & order conversion."
            else:
                stat_line = f"**Số liệu đối chiếu chỉ số tổng hợp**: **{top_ent}** ghi nhận **{top_v}**{sec_clause_vi} trên tập bản ghi hợp lệ."
                steps_line = f"**Hướng dẫn triển khai (0–30 ngày)**: (1) Phân rã **{top_ent}** (**{top_v}**) theo từng Nhóm món/Sản phẩm, Kênh bán và Trạng thái đơn; (2) Khóa quy trình xử lý đơn theo yếu tố **{h1_id}** để giảm tỷ lệ hủy đơn; (3) Theo dõi sát tốc độ thu tiền và hoàn thành đơn hàng."
            return f"{stat_line}<br/>{steps_line}"
        elif idx == 1:
            if is_en:
                stat_line = f"**Unit Economics & Uplift Target**: Current baseline is **{top_v}**{f' at **{aov_fmt}**' if aov_fmt else ''}, targeting a **+15% expansion ({nxt_15})** in the next cycle."
                steps_line = f"**Execution Steps (1–2 Quarters)**: (1) Launch combo bundling and cross-selling to lift average basket size{f' above **{aov_fmt}**' if aov_fmt else ''}; (2) Focus promotional spend on top-performing SKUs/channels per **{h2_id}**; (3) Review weekly conversion pacing."
            else:
                stat_line = f"**Hiệu suất đơn vị & Mục tiêu kỳ tới**: Đường cơ sở hiện tại đạt **{top_v}**{f' với hiệu suất **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu tăng trưởng **+15% ({nxt_15})** trong chu kỳ tới."
                steps_line = f"**Hướng dẫn triển khai (1–2 Quý)**: (1) Triển khai gói bán kèm / gợi ý mua thêm để nâng giá trị trung bình đơn hàng{f' vượt mốc **{aov_fmt}**' if aov_fmt else ''}; (2) Ưu tiên khuyến mãi cho các mặt hàng chủ lực theo yếu tố **{h2_id}**; (3) Đối soát mục tiêu tăng trưởng hàng tuần."
            return f"{stat_line}<br/>{steps_line}"
        else:
            if is_en:
                stat_line = f"**Governance & Pacing Standard**: Benchmark anchored at **{top_v}**{sec_clause_en}, targeting **{nxt_15}** under **{h1_id}** & **{h2_id}** governance."
                steps_line = f"**Execution Steps (Quarterly/Annual)**: (1) Standardize order validation and revenue recognition rules; (2) Build automated multi-dimensional dashboards (by SKU, channel, and date); (3) Set rolling KPI alerts if conversion drops below threshold."
            else:
                stat_line = f"**Định chuẩn kiểm soát & theo dõi**: Mốc chuẩn kỳ hiện tại neo tại **{top_v}**{sec_clause_vi}, lộ trình mở rộng lên **{nxt_15}** theo chuẩn **{h1_id}** & **{h2_id}**."
                steps_line = f"**Hướng dẫn triển khai (Chu kỳ Quý/Năm)**: (1) Chuẩn hóa quy trình ghi nhận doanh thu và đối soát đơn hàng hợp lệ; (2) Thiết lập bảng theo dõi phân rã tự động theo mặt hàng, kênh bán và khung giờ/ngày; (3) Áp dụng cảnh báo sớm khi tỷ lệ đơn hủy vượt ngưỡng."
            return f"{stat_line}<br/>{steps_line}"

    n_rows_tree = int(tree.get("n_rows", 0) or 0)
    nouns = _get_diagnostic_entity_nouns(
        entity_type,
        label_col=str(tree.get("label_col", "")),
        user_query=str(tree.get("user_query", "")),
    )
    leader_vi = nouns["leader_vi"]
    leader_en = nouns["leader_en"]
    is_pos_subset = bool(tree.get("is_positive_subset_query", False))

    if idx == 0:
        if is_en:
            stat_line = f"**Quantitative Benchmark**: {leader_en} **{top_ent}** reaches **{top_v}** (**{top_sh:.1f}%** of total **{tot_v}**), above the group average (**{mean_v}**) and **{gap_ratio_v}x** higher than **{bot_ent}** (**{bot_v}**, difference: **{net_gap_v}**)."
            steps_line = f"**Execution Steps (0–30 Days)**: (1) Maintain safety stock and working capital for **{top_ent}** (**{top_v}**) to prevent stockouts; (2) Prioritize display and quick order fulfillment on primary channels; (3) Track weekly sales velocity and fulfillment rate."
        else:
            stat_line = f"**Số liệu đối chiếu**: {leader_vi} **{top_ent}** đạt **{top_v}** (chiếm **{top_sh:.1f}%** trên tổng **{tot_v}**), cao hơn mức trung bình nhóm (**{mean_v}**) và gấp **{gap_ratio_v} lần** so với **{bot_ent}** (**{bot_v}**, chênh lệch **{net_gap_v}**)."
            steps_line = f"**Hướng dẫn triển khai (0–30 ngày)**: (1) Đảm bảo đủ tồn kho và vốn nhập hàng cho **{top_ent}** (**{top_v}**) để không đứt hàng; (2) Ưu tiên trưng bày hoặc giới thiệu nổi bật trên kênh bán chính; (3) Theo dõi doanh thu và tốc độ bán thực tế hàng tuần."
        return f"{stat_line}<br/>{steps_line}"
    elif idx == 1:
        if is_en:
            conc_clause_en = (
                f"Top 3 items account for **{top3_sh:.1f}%** of total **{tot_v}**"
                if n_rows_tree >= 5
                else f"**{top_ent}** accounts for **{top_sh:.1f}%** of total **{tot_v}**"
            )
            stat_line = f"**Contribution & Spread**: {conc_clause_en}; the difference between highest (**{top_ent}**: **{top_v}**) and lowest in table (**{bot_ent}**: **{bot_v}**) is **{net_gap_v}** (group average: **{mean_v}**)."
            steps_line = f"**Execution Steps (1–2 Quarters)**: (1) Promote cross-selling and combo offers for items near the **{mean_v}** average to diversify revenue; (2) Use basket bundles to lift average order value; (3) Review monthly sales balance across items."
        else:
            conc_clause_vi = (
                f"Top 3 đầu bảng chiếm **{top3_sh:.1f}%** tổng quy mô (**{tot_v}**)"
                if n_rows_tree >= 5
                else f"Riêng **{top_ent}** chiếm **{top_sh:.1f}%** tổng quy mô khảo sát (**{tot_v}**)"
            )
            stat_line = f"**Cơ cấu & độ chênh lệch**: {conc_clause_vi}; khoảng cách giữa mức cao nhất (**{top_ent}**: **{top_v}**) và mức thấp nhất trong bảng (**{bot_ent}**: **{bot_v}**) là **{net_gap_v}** (mức trung bình đạt **{mean_v}**)."
            steps_line = f"**Hướng dẫn triển khai (1–2 Quý)**: (1) Đẩy mạnh bán kèm hoặc gợi ý mua thêm cho các mặt hàng quanh mức trung bình **{mean_v}** để tạo thêm nguồn thu ổn định; (2) Kết hợp gói ưu đãi theo đơn hàng nhằm nâng giá trị mỗi giao dịch; (3) Theo dõi sự đồng đều doanh thu giữa các mã hàng mỗi tháng."
        return f"{stat_line}<br/>{steps_line}"
    else:
        if is_en:
            stat_line = f"**Efficiency & Margin Review**: Group average stands at **{mean_v}** across **{tot_v}** total; review actual margin and turnover of **{bot_ent}** (**{bot_v}**) alongside **{top_ent}** (**{top_v}**)."
            steps_line = f"**Execution Steps (Quarterly/Annual)**: (1) Compare net margin and holding cost of **{bot_ent}** (**{bot_v}**) and **{top_ent}** (**{top_v}**); (2) Apply proven sales practices across the catalog; (3) Adjust restock quantities dynamically by period demand."
        else:
            bot_role_clause = (
                f"mặt hàng cùng nhóm dẫn đầu **{bot_ent}** đạt **{bot_v}**"
                if is_pos_subset
                else f"**{bot_ent}** đạt **{bot_v}**"
            )
            stat_line = f"**Đối chiếu hiệu quả & biên lợi nhuận**: Mức trung bình của tập dữ liệu đang ở **{mean_v}** (trên tổng **{tot_v}**); {bot_role_clause} cần được đối chiếu biên lợi nhuận và tốc độ xoay vòng vốn."
            steps_line = f"**Hướng dẫn triển khai (Chu kỳ Quý/Năm)**: (1) Rà soát giá nhập, biên lợi nhuận và chi phí duy trì của **{bot_ent}** (**{bot_v}**) để tối ưu gói bán kèm hoặc định mức nhập; (2) Áp dụng cách trưng bày và tư vấn hiệu quả từ **{top_ent}** (**{top_v}**) cho các mã hàng khác; (3) Điều chỉnh lượng nhập hàng linh hoạt theo sức mua thực tế từng kỳ."
        return f"{stat_line}<br/>{steps_line}"


def _extract_clean_brief_action(body_text: str) -> str:
    """Rút gọn phần thân khuyến nghị thành 1 câu chỉ dẫn hành động trực diện (<22 từ),
    tách bỏ các cụm liệt kê số liệu rườm rà trong ngoặc đơn theo nguyên lý Tối giản của Vương Quang Khải.
    """
    if not body_text:
        return ""
    s = str(body_text).strip()
    s = re.sub(r"`\[(?:Kiểm chứng từ|Verified by|Chuẩn hóa Quản trị|Governance Standard)[^\]]+\]`\s*:?\s*", "", s).strip()
    # Nếu có từ 2 câu trở lên và câu đầu chỉ nhắc lại thực trạng số liệu, ưu tiên lấy câu mệnh lệnh hành động phía sau
    sentences = [seg.strip() for seg in re.split(r"(?<=\.)\s+(?=[A-ZĐÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ])", s) if seg.strip()]
    if len(sentences) >= 2:
        s0_low = sentences[0].lower()
        metric_recap_starters = (
            "thị trường ", "đội ngũ ", "đơn vị ", "khu vực ", "mặt hàng", "khối ", "tỷ trọng ",
            "quy mô ", "khoảng cách giữa ", "nhóm top ", "thực thể dẫn đầu",
            "the spread between", "top 3 entities", "leading entity", "division ", "compensation distribution"
        )
        if any(s0_low.startswith(p) for p in metric_recap_starters) or ("hiện đạt" in s0_low) or ("hiện chỉ đạt" in s0_low) or ("đang giữ vị trí" in s0_low) or ("đang dẫn đầu" in s0_low) or ("đang đứng" in s0_low) or ("currently stands at" in s0_low) or ("leads the entire" in s0_low) or ("is performing solidly" in s0_low):
            s = " ".join(sentences[1:]).strip()
    # Lược bỏ các cụm ngoặc đơn chứa số liệu lặp lại (VD: (**$7,012,523**), (540,000 đ))
    s = re.sub(r"\s*\([^()]*\*\*[^()]*\*\*[^()]*\)", "", s)
    s = re.sub(r"\s*\([^()]*(?:\$[\d,\.]+|[\d,\.]+\s*đ)[^()]*\)", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s

