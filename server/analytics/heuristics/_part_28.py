from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _attach_hypothesis_gate_and_tags(plan_dict: dict, tree: dict, is_en: bool = False) -> dict:
    """Đính kèm Cổng Kiểm chứng Giả thuyết (Hypothesis Verification Gate), nhãn nguồn gốc giả thuyết
    và cấu trúc Micro-Action Cards (tối giản theo nguyên lý Vương Quang Khải: Tách bạch Số liệu & Hành động).
    """
    branches = tree.get("branches", [])
    confirmed_or_partial = [b for b in branches if b.get("status") in ("CONFIRMED", "PARTIAL")]
    confirmed_or_partial.sort(key=lambda x: x.get("rank", 99))

    h1 = confirmed_or_partial[0] if len(confirmed_or_partial) >= 1 else (branches[0] if branches else {})
    h2 = confirmed_or_partial[1] if len(confirmed_or_partial) >= 2 else (branches[1] if len(branches) >= 2 else {})

    h1_id = h1.get("id", "H1")
    h1_title = re.sub(r"^(?:Giả thuyết\s*\d+|Hypothesis\s*\d+)\s*:\s*", "", str(h1.get("title", "")), flags=re.IGNORECASE).strip()

    h2_id = h2.get("id", "H2")
    h2_title = re.sub(r"^(?:Giả thuyết\s*\d+|Hypothesis\s*\d+)\s*:\s*", "", str(h2.get("title", "")), flags=re.IGNORECASE).strip()

    if is_en:
        gate_badge = f"DATA-GROUNDED STRATEGY • Focus: {h1_id} & {h2_id}"
        gate_summary = (
            f"Recommendations below are anchored to observed data patterns in **{h1_id}** ({h1_title}) "
            f"and secondary driver **{h2_id}**."
        )
        tag_h1 = f" `[Basis: {h1_id}]`"
        tag_h2 = f" `[Basis: {h2_id}]`"
        tag_sys = f" `[Data Summary • {h1_id} & {h2_id}]`"
        evid_pills = [
            f"Basis: {h1_id} (Primary driver)",
            f"Basis: {h2_id} (Secondary driver)",
            f"Basis: Data summary ({h1_id} & {h2_id})",
        ]
    else:
        gate_badge = f"CĂN CỨ PHÂN TÍCH DỮ LIỆU • Trọng tâm: {h1_id} & {h2_id}"
        gate_summary = (
            f"Khuyến nghị bên dưới dựa trên dữ liệu thực tế ghi nhận từ **{h1_id}** (*{h1_title}*) "
            f"và yếu tố bổ trợ **{h2_id}**."
        )
        tag_h1 = f" `[Căn cứ: {h1_id}]`"
        tag_h2 = f" `[Căn cứ: {h2_id}]`"
        tag_sys = f" `[Tổng hợp dữ liệu • {h1_id} & {h2_id}]`"
        evid_pills = [
            f"Căn cứ: {h1_id} (Yếu tố chính)",
            f"Căn cứ: {h2_id} (Yếu tố bổ trợ)",
            f"Căn cứ: Tổng hợp dữ liệu ({h1_id} & {h2_id})",
        ]

    # Xây dựng bộ nhãn Mục tiêu (Target Pill) & Đòn bẩy (Lever Pill) tách biệt khỏi câu văn
    unit_diag = plan_dict.get("unit_diagnostic")
    entity_type = tree.get("entity_type", "general")
    is_ts = tree.get("is_time_series", False)
    is_hr = tree.get("is_hr", False)
    top_ent = tree.get("top_entity", "Top 1")
    bot_ent = tree.get("bot_entity", "Bottom 1")
    top_v = tree.get("top_val_fmt", "0")
    bot_v = tree.get("bot_val_fmt", "0")
    mean_v = tree.get("mean_val_fmt", "0")

    if unit_diag:
        u_rank = int(unit_diag.get("rank", 1))
        u_val_fmt = unit_diag.get("unit_val_fmt", "")
        u_mean_fmt = unit_diag.get("mean_val_fmt", mean_v)
        u_gap_mean = unit_diag.get("gap_to_mean_fmt", "")
        u_gap_top = unit_diag.get("gap_to_top_fmt", "")
        u_top_name = unit_diag.get("top_name", top_ent)
        u_next_target = unit_diag.get("next_target_fmt", "")
        u_vs_mean = float(unit_diag.get("vs_mean_pct", 0.0))
        if is_en:
            t_p0 = f"Goal: Defend #1 ({u_val_fmt})" if u_rank == 1 else (f"Goal: Close -{u_gap_top} gap vs #1 {u_top_name}" if u_vs_mean >= 0 else f"Goal: Recover +{u_gap_mean} to Mean")
            t_p1 = f"Next Quota: {u_next_target}"
            t_p2 = f"Benchmark: Standardize #1 SOP" if u_rank == 1 else f"Pacing: Beat Mean ({u_mean_fmt})"
        else:
            t_p0 = f"Mục tiêu: Giữ vững #1 ({u_val_fmt})" if u_rank == 1 else (f"Mục tiêu: Thu hẹp -{u_gap_top} vs #1 {u_top_name}" if u_vs_mean >= 0 else f"Mục tiêu: Bù đắp +{u_gap_mean} chạm TB")
            t_p1 = f"Chỉ tiêu kỳ tới: {u_next_target}"
            t_p2 = f"Chuẩn hóa: Nhân bản mẫu #1" if u_rank == 1 else f"Nhịp kiểm soát: Vượt mốc {u_mean_fmt}"
        target_pills = [t_p0, t_p1, t_p2]
    elif tree.get("is_scalar_summary") or tree.get("is_single_row") or str(top_ent).strip() == str(bot_ent).strip():
        sec_kpis_gate = tree.get("secondary_kpis", [])
        aov_gate = tree.get("derived_aov_fmt", "")
        nxt_15_gate = tree.get("next_target_15_fmt", mean_v)
        if is_en:
            mid_pill = f"Unit Economics: {aov_gate}" if aov_gate else (f"{sec_kpis_gate[0]['label']}: {sec_kpis_gate[0]['fmt']}" if sec_kpis_gate else f"Baseline: {top_v}")
            target_pills = [
                f"Primary KPI: {top_ent} ({top_v})",
                mid_pill,
                f"Uplift Target (+15%): {nxt_15_gate}",
            ]
        else:
            mid_pill = f"Hiệu suất: {aov_gate}" if aov_gate else (f"{sec_kpis_gate[0]['label']}: {sec_kpis_gate[0]['fmt']}" if sec_kpis_gate else f"Mốc chuẩn: {top_v}")
            target_pills = [
                f"Chỉ số chính: {top_ent} ({top_v})",
                mid_pill,
                f"Mục tiêu (+15%): {nxt_15_gate}",
            ]
    else:
        is_pos_subset_pill = bool(tree.get("is_positive_subset_query", False))
        if is_en:
            target_pills = [
                f"Leader #1: {top_ent} ({top_v})",
                f"Group Mean: {mean_v}",
                f"Peer Benchmark: {bot_ent} ({bot_v})" if is_pos_subset_pill else f"Focus Floor: {bot_ent} ({bot_v})",
            ]
        else:
            target_pills = [
                f"Đứng đầu #1: {top_ent} ({top_v})",
                f"Trung bình nhóm: {mean_v}",
                f"Đối chiếu: {bot_ent} ({bot_v})" if is_pos_subset_pill else f"Cần cải thiện: {bot_ent} ({bot_v})",
            ]

    if is_ts:
        lever_pills = (
            ["Lever: Peak Working Capital & Buffer", "Lever: Off-Peak Early-Bird Rebates", "Lever: Seasonal Index Budgeting"]
            if is_en else
            ["Hướng xử lý: Chủ động vốn & hàng mùa cao điểm", "Hướng xử lý: Khuyến mãi kích cầu kỳ thấp điểm", "Hướng xử lý: Lập kế hoạch nhập hàng theo mùa"]
        )
    elif entity_type == "employee":
        lever_pills = (
            ["Lever: 1-on-1 Coaching & Pipeline", "Lever: Weekly Sprint Quota & Upsell", "Lever: Peer Mentorship & Skills"]
            if is_en else
            ["Hướng xử lý: Kèm cặp 1-1 & hỗ trợ chốt đơn", "Hướng xử lý: Chia mục tiêu tuần & bán kèm", "Hướng xử lý: Đào tạo kỹ năng tư vấn"]
        )
    elif entity_type == "team":
        lever_pills = (
            ["Lever: Squad Pipeline & Playbook", "Lever: Weekly Sprint Quota & Upsell", "Lever: Key Account Reallocation"]
            if is_en else
            ["Hướng xử lý: Rà soát đơn theo nhóm/kênh", "Hướng xử lý: Chia mục tiêu tuần & bán kèm", "Hướng xử lý: Phân bổ lại tệp khách hàng"]
        )
    elif entity_type == "geo":
        lever_pills = (
            ["Lever: B2B Distributor & Hero SKU", "Lever: Tiered Rebate & Assortment", "Lever: Weekly Pacing & Regional SLA"]
            if is_en else
            ["Hướng xử lý: Mở rộng điểm bán & hàng chủ lực", "Hướng xử lý: Ưu đãi nhập hàng theo bậc", "Hướng xử lý: Rút ngắn thời gian giao hàng"]
        )
    elif entity_type == "product":
        if unit_diag:
            u_rank_p = int(unit_diag.get("rank", 1))
            u_vs_mean_p = float(unit_diag.get("vs_mean_pct", 0.0))
            if u_rank_p == 1:
                lever_pills = (
                    ["Lever: 100% Fill-Rate & Hero Display", "Lever: Combo Bundling & Upsell", "Lever: Standardize Pricing & Restock"]
                    if is_en else
                    ["Hướng xử lý: Giữ đủ tồn kho & trưng bày nổi bật", "Hướng xử lý: Ghép gói bán kèm nâng doanh thu", "Hướng xử lý: Chuẩn hóa giá & nhịp nhập hàng"]
                )
            elif u_vs_mean_p >= 0:
                lever_pills = (
                    ["Lever: Expand Display at Top Outlets", "Lever: Volume Promo & Bundling", "Lever: Demand-Driven Inventory"]
                    if is_en else
                    ["Hướng xử lý: Mở rộng trưng bày theo nhóm bán chạy", "Hướng xử lý: Ưu đãi mua nhiều & bán kèm", "Hướng xử lý: Cân đối tồn kho theo sức bán"]
                )
            else:
                lever_pills = (
                    ["Lever: Combo Bundling & Hero Display", "Lever: Trial Promo & Price Optimization", "Lever: Demand-Driven Inventory"]
                    if is_en else
                    ["Hướng xử lý: Ghép gói bán kèm & trưng bày nổi bật", "Hướng xử lý: Điều chỉnh giá bán & ưu đãi kích cầu", "Hướng xử lý: Cân đối tồn kho theo sức bán"]
                )
        else:
            lever_pills = (
                ["Lever: Combo Bundling & Planogram", "Lever: 100% Fill-Rate & Safety Stock", "Lever: Trade Spend & Price Elasticity"]
                if is_en else
                ["Hướng xử lý: Ghép gói bán kèm & trưng bày nổi bật", "Hướng xử lý: Đảm bảo đủ tồn kho hàng bán chạy", "Hướng xử lý: Tối ưu khuyến mãi & giá bán"]
            )
    elif is_hr:
        lever_pills = (
            ["Lever: Output/Employee & Retention", "Lever: Workflow Automation & Equity", "Lever: Cross-Skilling & Succession"]
            if is_en else
            ["Hướng xử lý: Cân đối năng suất & giữ chân nhân sự", "Hướng xử lý: Tối ưu quy trình & công bằng lương", "Hướng xử lý: Đào tạo chéo & kế cận"]
        )
    else:
        lever_pills = (
            ["Lever: Capital & Buffer Prioritization", "Lever: Portfolio De-risking", "Lever: Margin & ROI Rationalization"]
            if is_en else
            ["Hướng xử lý: Giữ đủ hàng & vốn cho nhóm chủ lực", "Hướng xử lý: Phát triển thêm nguồn thu phụ", "Hướng xử lý: Rà soát lãi ròng & cơ cấu hàng"]
        )

    prio_meta = [
        ("", "PRIORITY 1 • IMMEDIATE" if is_en else "ƯU TIÊN 1 • LÀM NGAY", "#EF4444"),
        ("", "PRIORITY 2 • CORE LEVER" if is_en else "ƯU TIÊN 2 • TRỌNG TÂM", "#F59E0B"),
        ("", "PRIORITY 3 • GOVERNANCE" if is_en else "ƯU TIÊN 3 • DUY TRÌ", "#10B981"),
    ]

    raw_actions = plan_dict.get("actions", [])
    tagged_actions = []
    micro_actions = []

    for idx, act in enumerate(raw_actions):
        raw_str = str(act).strip()
        # Tách tiêu đề trong **[...]** và phần thân
        m_title = re.search(r"\*\*\[([^\]]+)\]\*\*", raw_str)
        if m_title:
            clean_headline = m_title.group(1).strip()
            body_part = raw_str[m_title.end():].lstrip(": ").strip()
        else:
            clean_headline = re.sub(r"^[🔴🟡🟢\s•]+", "", raw_str).split(":")[0].replace("**", "").strip()
            body_part = ":".join(raw_str.split(":")[1:]).strip() if ":" in raw_str else raw_str

        body_untagged = re.sub(r"`\[(?:Kiểm chứng từ|Verified by|Chuẩn hóa Quản trị|Governance Standard|Căn cứ|Basis|Tổng hợp dữ liệu|Data Summary)[^\]]+\]`\s*:?\s*", "", body_part).strip()
        brief_verdict = _extract_clean_brief_action(body_untagged)
        distinct_detail = _build_distinct_execution_detail(
            idx=idx,
            brief_verdict=brief_verdict,
            plan_dict=plan_dict,
            tree=tree,
            is_en=is_en,
        )

        p_icon, p_lbl, p_col = prio_meta[min(idx, 2)]
        micro_actions.append({
            "priority_icon": p_icon,
            "priority_label": p_lbl,
            "priority_color": p_col,
            "headline": clean_headline,
            "brief_action": brief_verdict,
            "target_pill": target_pills[min(idx, len(target_pills) - 1)],
            "lever_pill": lever_pills[min(idx, len(lever_pills) - 1)],
            "evidence_pill": evid_pills[min(idx, len(evid_pills) - 1)],
            "detail_note": distinct_detail,
        })

        if "Kiểm chứng từ H" in raw_str or "Verified by H" in raw_str or "Chuẩn hóa Quản trị" in raw_str or "Căn cứ: H" in raw_str or "Basis: H" in raw_str:
            tagged_actions.append(raw_str)
            continue
        tag_to_insert = tag_h1 if idx == 0 else (tag_h2 if idx == 1 else tag_sys)
        if "**:" in raw_str:
            tagged_act = raw_str.replace("**:", f"**{tag_to_insert}:", 1)
        else:
            tagged_act = f"{raw_str}{tag_to_insert}"
        tagged_actions.append(tagged_act)

    plan_dict["actions"] = tagged_actions
    plan_dict["micro_actions"] = micro_actions
    plan_dict["hypothesis_gate"] = {
        "gate_badge": gate_badge,
        "gate_summary": gate_summary,
        "h1_id": h1_id,
        "h1_title": h1_title,
        "h2_id": h2_id,
        "h2_title": h2_title,
    }
    return plan_dict

