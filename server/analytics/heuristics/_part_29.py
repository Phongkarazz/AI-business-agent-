from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _generate_unit_scoped_lead_plan(
    df: pd.DataFrame,
    target_unit: str,
    tree: dict,
    units_info: dict,
    user_query: str = "",
    is_en: bool = False
) -> dict | None:
    """Sinh bản Chẩn đoán Benchmark & Kế hoạch Hành động Cục bộ (Micro-Scoped Action Plan)
    dành riêng cho DUY NHẤT 1 Vùng / Team / Ngành hàng / Phòng ban cụ thể mà Manager đang phụ trách.
    """
    unit_options = units_info.get("unit_options", [])
    if not unit_options:
        return None

    matched_opt = next(
        (u for u in unit_options if str(u["value"]).strip().lower() == str(target_unit).strip().lower()
         or str(u["clean_name"]).strip().lower() == str(target_unit).strip().lower()),
        None
    )
    if not matched_opt:
        return None

    unit_col = units_info.get("unit_col")
    primary_col = units_info.get("primary_col")
    entity_type = units_info.get("entity_type", "general")
    is_hr = tree.get("is_hr", False)
    is_headcount_metric = tree.get("is_headcount_metric", False)

    u_raw = matched_opt["value"]
    u_name = matched_opt["clean_name"]
    u_val = float(matched_opt["metric_val"])
    u_fmt = matched_opt["metric_fmt"]
    u_rank = int(matched_opt["rank"])
    n_units = int(matched_opt["total_units"])
    u_vs_mean_pct = float(matched_opt["vs_mean_pct"])
    u_share_pct = float(matched_opt["share_pct"])

    mean_val = float(units_info.get("mean_val", 0.0))
    mean_fmt = units_info.get("mean_val_fmt", "0")
    total_val = float(units_info.get("total_val", 0.0))
    total_fmt = units_info.get("total_val_fmt", "0")

    top_opt = unit_options[0]
    bot_opt = unit_options[-1]
    second_opt = unit_options[1] if len(unit_options) >= 2 else top_opt

    top_name = top_opt["clean_name"]
    top_val = float(top_opt["metric_val"])
    top_fmt = top_opt["metric_fmt"]

    second_name = second_opt["clean_name"]
    second_val = float(second_opt["metric_val"])
    second_fmt = second_opt["metric_fmt"]

    is_avg_or_rate = any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "tỉ lệ", "rate", "share"])
    is_vnd_primary = is_vnd_context_dataframe(df, primary_col)
    is_money = (not is_avg_or_rate or any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])) and (
        any(k in str(primary_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "quỹ lương", "tiền", "cost", "pay"])
        or is_vnd_primary
    )
    is_count_metric = not is_money and not is_avg_or_rate and any(k in str(primary_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "boxes", "hộp", "orders", "số lượng"])
    prefix = "$" if is_money else ""

    def _fmt(v):
        return _format_diagnostic_metric_value(
            v,
            primary_col=primary_col,
            is_money=is_money,
            is_vnd_primary=is_vnd_primary,
            is_count_metric=is_count_metric,
            is_en=is_en,
        )

    gap_to_mean = abs(u_val - mean_val)
    gap_to_mean_fmt = _fmt(gap_to_mean)
    gap_to_top = max(0.0, top_val - u_val)
    gap_to_top_fmt = _fmt(gap_to_top)
    lead_over_second = max(0.0, u_val - second_val)
    lead_over_second_fmt = _fmt(lead_over_second)
    lead_over_second_pct = ((u_val - second_val) / second_val * 100.0) if second_val > 0 else 0.0

    pct_of_mean = (u_val / mean_val * 100.0) if mean_val > 0 else 100.0
    pct_of_top = (u_val / top_val * 100.0) if top_val > 0 else 100.0

    # Tính chỉ tiêu kỳ tới (Next-Quarter Target Quota) thực tế cho riêng đơn vị này
    if u_rank == 1:
        next_target_val = u_val * 1.08
        next_target_label_vi = f"Mục tiêu giữ ngôi #1 (+8%): {_fmt(next_target_val)}"
        next_target_label_en = f"Target to Defend #1 (+8%): {_fmt(next_target_val)}"
    elif u_val >= mean_val:
        next_target_val = u_val + 0.5 * (top_val - u_val)
        next_target_label_vi = f"Mục tiêu bứt phá Top 1 (Thu hẹp 50% gap): {_fmt(next_target_val)}"
        next_target_label_en = f"Target to Catch #1 (Close 50% gap): {_fmt(next_target_val)}"
    else:
        next_target_val = mean_val
        next_target_label_vi = f"Chỉ tiêu bắt buộc chạm Chuẩn TB: {_fmt(next_target_val)} (+{gap_to_mean_fmt})"
        next_target_label_en = f"Mandatory Target to Hit Mean: {_fmt(next_target_val)} (+{gap_to_mean_fmt})"

    # Trích xuất thêm các chỉ số phụ trợ của riêng đơn vị này trong bảng (nếu có)
    sub_df = df[df[unit_col].astype(str).str.strip().str.lower() == str(u_raw).strip().lower()]
    secondary_metrics = []
    if not sub_df.empty:
        for col in df.columns:
            if col in (unit_col, primary_col) or is_id_like(col):
                continue
            c_low = str(col).lower()
            if pd.api.types.is_numeric_dtype(df[col]):
                s_vals = pd.to_numeric(sub_df[col], errors="coerce").dropna()
                if s_vals.empty:
                    continue
                if any(k in c_low for k in ["pct", "percent", "share", "tỷ trọng", "tỷ lệ", "margin"]):
                    sv = float(s_vals.mean())
                    secondary_metrics.append(f"{col}: {sv:.1f}%")
                elif any(k in c_low for k in ["avg", "average", "trung bình", "bình quân"]):
                    sv = float(s_vals.mean())
                    if is_vnd_context_dataframe(df, col):
                        secondary_metrics.append(f"{col}: {_format_insight_currency_impl(sv, col, force_vnd=True)}")
                    else:
                        p_s = "$" if any(k in c_low for k in ["salary", "lương", "amount", "rev", "sales", "cost", "aov"]) else ""
                        secondary_metrics.append(f"{col}: {p_s}{sv:,.0f}")
                else:
                    sv = float(s_vals.sum())
                    if is_vnd_context_dataframe(df, col):
                        secondary_metrics.append(f"{col}: {_format_insight_currency_impl(sv, col, force_vnd=True)}")
                    else:
                        p_s = "$" if any(k in c_low for k in ["salary", "lương", "amount", "rev", "sales", "cost"]) else ""
                        secondary_metrics.append(f"{col}: {p_s}{sv:,.0f}")
            elif len(sub_df) == 1:
                str_v = str(sub_df[col].iloc[0]).strip()
                if str_v and len(str_v) <= 28:
                    secondary_metrics.append(f"{col}: {str_v}")
    secondary_metrics = secondary_metrics[:3]

    # Phân loại trạng thái sức khỏe của đơn vị phụ trách
    ent_lead_badge_vi = {
        "employee": "NHÂN SỰ DẪN ĐẦU (#1)",
        "product": "SẢN PHẨM DẪN ĐẦU (#1)",
        "geo": "THỊ TRƯỜNG DẪN ĐẦU (#1)",
        "team": "NHÓM / KÊNH DẪN ĐẦU (#1)",
        "department": "PHÒNG BAN DẪN ĐẦU (#1)",
        "title": "NHÓM CHỨC DANH DẪN ĐẦU (#1)",
    }.get(entity_type, "ĐƠN VỊ DẪN ĐẦU (#1)")

    if u_rank == 1:
        status_color = "#10B981"
        status_badge = ent_lead_badge_vi if not is_en else "#1 BENCHMARK LEADER"
    elif u_val >= mean_val:
        status_color = "#38BDF8"
        status_badge = f"VƯỢT MỨC TRUNG BÌNH ({u_vs_mean_pct:+.1f}% vs TB)" if not is_en else f"ABOVE BENCHMARK ({u_vs_mean_pct:+.1f}% vs Mean)"
    elif u_rank == n_units:
        status_color = "#EF4444"
        priority_unit_tag_vi = "NHÂN SỰ CẦN HỖ TRỢ" if entity_type == "employee" else ("SẢN PHẨM CẦN KÍCH CẦU" if entity_type == "product" else ("KHU VỰC CẦN MỞ RỘNG" if entity_type == "geo" else "CẦN ƯU TIÊN CẢI THIỆN"))
        status_badge = f"{priority_unit_tag_vi} (Hạng #{u_rank}/{n_units})" if not is_en else f"PRIORITY TURNAROUND (Rank #{u_rank}/{n_units})"
    else:
        status_color = "#F59E0B"
        status_badge = f"DƯỚI MỨC TRUNG BÌNH ({u_vs_mean_pct:+.1f}% vs TB)" if not is_en else f"BELOW BENCHMARK ({u_vs_mean_pct:+.1f}% vs Mean)"

    role_header_map_vi = {
        "geo": f"KẾ HOẠCH CHO KHU VỰC: {u_name.upper()}",
        "team": f"KẾ HOẠCH CHO NHÓM / KÊNH: {u_name.upper()}",
        "product": f"KẾ HOẠCH CHO MẶT HÀNG: {u_name.upper()}",
        "employee": f"KẾ HOẠCH HỖ TRỢ NHÂN VIÊN: {u_name.upper()}",
        "department": f"KẾ HOẠCH CHO PHÒNG BAN: {u_name.upper()}",
        "title": f"KẾ HOẠCH CHO NHÓM CHỨC DANH: {u_name.upper()}",
        "time_series": f"KẾ HOẠCH ĐIỀU ĐỘ KỲ: {u_name.upper()}",
    }
    role_header_map_en = {
        "geo": f"UNIT-SCOPED ACTION PLAN • MARKET: {u_name.upper()} (REGIONAL DIRECTOR / COUNTRY KAM)",
        "team": f"UNIT-SCOPED ACTION PLAN • SQUAD: {u_name.upper()} (TEAM LEAD / SALES MANAGER)",
        "product": f"UNIT-SCOPED ACTION PLAN • PRODUCT / CATEGORY: {u_name.upper()} (CATEGORY MANAGER / KAM)",
        "employee": f"1-ON-1 COACHING PLAN • SALES REP: {u_name.upper()} (SALES TEAM LEAD)",
        "department": f"DEPARTMENT EXECUTION PLAN • DIVISION: {u_name.upper()} (DEPARTMENT HEAD / HRBP)",
        "title": f"COHORT EXECUTION PLAN • JOB TITLE: {u_name.upper()} (HRBP / C&B LEAD)",
        "time_series": f"PERIOD EXECUTION PLAN • INTERVAL: {u_name.upper()} (OPERATIONS LEAD)",
    }
    col_disp_vi = humanize_name_vi(unit_col) if unit_col else "Đơn Vị"
    col_disp_en = humanize_name_en(unit_col) if unit_col else "Unit"
    role_title = (role_header_map_en if is_en else role_header_map_vi).get(
        entity_type,
        f"UNIT-SCOPED ACTION PLAN • {col_disp_en.upper()}: {u_name.upper()} (OPERATIONAL LEAD)" if is_en else f"KẾ HOẠCH CHO {col_disp_vi.upper()}: {u_name.upper()}"
    )

    if is_en:
        role_focus = (
            f"Scoped exclusively to **{u_name}** (Rank **#{u_rank}/{n_units}** • Share **{u_share_pct:.1f}%** of company total {total_fmt})"
            + (f" • Extra metrics: {', '.join(secondary_metrics)}" if secondary_metrics else "")
        )
        kpis = [
            f"{u_name} Actual: {u_fmt} (Rank #{u_rank}/{n_units} • {u_share_pct:.1f}% share)",
            f"vs. Company Benchmark ({mean_fmt}): {u_vs_mean_pct:+.1f}% ({pct_of_mean:.1f}% of standard)",
            next_target_label_en if u_rank == 1 else f"Gap to #1 {top_name} ({top_fmt}): -{gap_to_top_fmt} ({pct_of_top:.1f}% of #1)",
        ]
    else:
        role_focus = (
            f"Phạm vi lọc riêng cho **{u_name}** (Xếp hạng **#{u_rank}/{n_units}** • Đóng góp **{u_share_pct:.1f}%** trên tổng {total_fmt} toàn hệ thống)"
            + (f" • Chỉ số phụ trợ: {', '.join(secondary_metrics)}" if secondary_metrics else "")
        )
        kpis = [
            f"Số liệu thực tế {u_name}: {u_fmt} (Hạng #{u_rank}/{n_units} • Tỷ trọng {u_share_pct:.1f}%)",
            f"Đối chuẩn TB Công ty ({mean_fmt}): {u_vs_mean_pct:+.1f}% (Đạt {pct_of_mean:.1f}% mốc chuẩn)",
            next_target_label_vi if u_rank == 1 else f"Khoảng cách tới Top #1 {top_name} ({top_fmt}): -{gap_to_top_fmt} (Bằng {pct_of_top:.1f}% Top 1)",
        ]

    # Sinh 3 khuyến nghị hành động cục bộ cho DUY NHẤT đơn vị u_name
    if is_en:
        if u_rank == 1:
            if entity_type == "employee":
                actions = [
                    f"**[Protect #1 Top Performer & Retain Key Talent {u_name}]**: Sales rep **{u_name}** leads the company at **{u_fmt}** (**{u_vs_mean_pct:+.1f}%** above company mean **{mean_fmt}**, **+{lead_over_second_fmt}** ahead of #2 **{second_name}**). Sales management should lock in top-tier incentive bonuses and provide fast-track career progression for **{u_name}**.",
                    f"**[Next Milestone Quota for {u_name}: Reach {_fmt(next_target_val)} (+8%)]**: Set a dedicated high-performance quota for **{u_name}** by driving premium bundles and expanding high-margin client accounts.",
                    f"**[Codify {u_name}'s Winning Playbook as Benchmark Standard]**: Invite **{u_name}** to mentor new sales reps and document their key conversion scripts into standard onboarding playbooks."
                ]
            else:
                actions = [
                    f"**[Defend #1 Leadership & Lock Core Accounts in {u_name}]**: **{u_name}** leads the entire organization at **{u_fmt}** (**{u_vs_mean_pct:+.1f}%** above the **{mean_fmt}** company benchmark and **+{lead_over_second_fmt}** ahead of #2 **{second_name}**). Prioritize 100% stock availability, VIP account retention, and key talent protection within **{u_name}**.",
                    f"**[Expand Margin & Upsell High-Value Portfolio in {u_name}]**: Leverage **{u_name}**'s strong market/operational momentum to pilot premium bundles and raise average output toward the next milestone of **{_fmt(next_target_val)}** (+8%).",
                    f"**[Codify {u_name}'s Winning Playbook as Benchmark Standard]**: Document **{u_name}**'s workflow, conversion mechanics, and resource allocation into a standard SOP for cross-unit replication."
                ]
        elif u_val >= mean_val:
            if entity_type == "employee":
                actions = [
                    f"**[Accelerate Growth for {u_name}: Close -{gap_to_top_fmt} Gap to #1 {top_name}]**: Sales rep **{u_name}** is performing solidly at **{u_fmt}** (Rank **#{u_rank}/{n_units}**, **{u_vs_mean_pct:+.1f}%** above benchmark **{mean_fmt}**), trailing #1 **{top_name}** (**{top_fmt}**) by **{gap_to_top_fmt}**. Conduct 1-on-1 deal coaching and adapt **{top_name}**'s high-conversion playbook to elevate **{u_name}**'s closing rate.",
                    f"**[90-Day Sprint Target for {u_name}: Reach {_fmt(next_target_val)}]**: Assign a dedicated quarterly sprint target for **{u_name}** to close 50% of the gap to #1 (**+{_fmt(0.5 * gap_to_top)}** lift) via targeted upselling.",
                    f"**[High-Value Deal Negotiation & Support for {u_name}]**: Co-pilot major B2B contract negotiations and provide priority discount approvals for **{u_name}**'s key prospective accounts."
                ]
            else:
                actions = [
                    f"**[Close the -{gap_to_top_fmt} Gap Between {u_name} and #1 {top_name}]**: **{u_name}** is performing solidly at **{u_fmt}** (Rank **#{u_rank}/{n_units}**, **{u_vs_mean_pct:+.1f}%** above company benchmark **{mean_fmt}**), but trails #1 **{top_name}** (**{top_fmt}**) by **{gap_to_top_fmt}**. Benchmark **{top_name}**'s top-performing accounts/SKUs to unlock the next growth tier in **{u_name}**.",
                    f"**[90-Day Sprint Target for {u_name}: Reach {_fmt(next_target_val)}]**: Set a dedicated quarterly target for **{u_name}** to close 50% of the gap to #1 (**+{_fmt(0.5 * gap_to_top)}** incremental lift) via high-velocity cross-selling and pipeline acceleration.",
                    f"**[Optimize Local Conversion Efficiency in {u_name}]**: Audit mid-tier accounts/processes inside **{u_name}** to eliminate localized bottlenecks while maintaining above-benchmark momentum."
                ]
        else:
            if entity_type == "employee":
                actions = [
                    f"**[1-on-1 Pipeline Coaching & Recovery Plan for Rep {u_name} (Rank #{u_rank}/{n_units})]**: Sales rep **{u_name}** currently stands at **{u_fmt}**, which is **{u_vs_mean_pct:.1f}%** (**-{gap_to_mean_fmt}**) below the company mean (**{mean_fmt}**) and **-{gap_to_top_fmt}** behind #1 **{top_name}** (**{top_fmt}**). Sales Team Lead must conduct immediate 1-on-1 deal coaching with **{u_name}** to unblock stalled leads and review active opportunities.",
                    f"**[30-to-60 Day Individual Recovery Quota for {u_name}: Hit Mean {mean_fmt}]**: Set weekly sprint micro-quotas for **{u_name}** to add **+{gap_to_mean_fmt}** toward the **{mean_fmt}** baseline, adopting proven deal scripts from **{top_name}**.",
                    f"**[Weekly 1-on-1 Standups & Peer Mentorship for {u_name}]**: Pair **{u_name}** with a senior peer mentor and conduct weekly pipeline reviews until performance consistently exceeds the **{mean_fmt}** baseline."
                ]
            else:
                actions = [
                    f"**[Immediate Turnaround Diagnosis for {u_name} (Rank #{u_rank}/{n_units})]**: **{u_name}** currently stands at **{u_fmt}**, which is **{u_vs_mean_pct:.1f}%** (**-{gap_to_mean_fmt}**) below the company benchmark (**{mean_fmt}**) and **-{gap_to_top_fmt}** behind #1 **{top_name}** (**{top_fmt}**). Immediately audit local bottlenecks (distributor/account coverage, rep conversion, or SKU mix) inside **{u_name}**.",
                    f"**[30-to-60 Day Recovery Quota for {u_name}: Hit Benchmark {mean_fmt}]**: Assign a focused recovery roadmap for **{u_name}** to add **+{gap_to_mean_fmt}** and reach the **{mean_fmt}** company baseline by replicating proven playbooks from **{top_name}**.",
                    f"**[Weekly Pacing & Resource Reallocation Within {u_name}]**: Conduct weekly sprint reviews exclusively for **{u_name}**, concentrating promotional/operational support on top 20% accounts/tasks with the fastest turnaround potential."
                ]
    else:
        if u_rank == 1:
            if entity_type == "geo":
                actions = [
                    f"**[Giữ vững ngôi đầu & đại lý trọng điểm tại {u_name}]**: Khu vực **{u_name}** đang đứng **Top #1/{n_units}** toàn hệ thống với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, bỏ xa khu vực #2 **{second_name}** **+{lead_over_second_fmt}**). Nên ưu tiên đủ hàng tồn kho an toàn và giữ chính sách chăm sóc tốt với các đại lý lớn tại đây.",
                    f"**[Tối ưu lợi nhuận & giá trị đơn hàng tại {u_name}]**: Tận dụng uy tín sẵn có tại **{u_name}** để đẩy mạnh các mặt hàng lãi cao, hướng tới mục tiêu kỳ tới đạt **{_fmt(next_target_val)}** (+8%).",
                    f"**[Nhân rộng cách làm tốt của {u_name}]**: Đúc kết quy trình giao nhận và nhịp đặt hàng tại **{u_name}** làm chuẩn tham chiếu cho các khu vực khác."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Giữ vững vị thế số 1 & tệp khách quen của {u_name}]**: Nhóm / kênh **{u_name}** đang dẫn đầu (**Hạng #1/{n_units}**) với **{u_fmt}** (cao hơn trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%** và dẫn trước **{second_name}** **+{lead_over_second_fmt}**). Cần duy trì nhịp chăm sóc khách hàng quen và giữ ổn định tỷ lệ chốt đơn.",
                    f"**[Nâng mục tiêu kỳ tới của {u_name} lên {_fmt(next_target_val)}]**: Đặt mục tiêu tăng thêm **+8%** cho **{u_name}** bằng cách kết hợp bán kèm các mặt hàng chủ lực trên mỗi đơn.",
                    f"**[Chia sẻ kinh nghiệm tư vấn từ {u_name}]**: Chia sẻ lại cách tiếp cận và chốt đơn hiệu quả của **{u_name}** cho các nhóm / kênh khác cùng áp dụng."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Giữ đủ hàng bán chạy #1 & tránh đứt hàng cho {u_name}]**: Mặt hàng **{u_name}** đang đứng **Top #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, dẫn trước vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Cần luôn đảm bảo sẵn hàng 100% và đặt ở vị trí dễ nhìn nhất tại quầy / kệ.",
                    f"**[Mục tiêu tăng trưởng kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)} (+8%)]**: Ghép gói bán kèm lấy **{u_name}** làm sản phẩm dẫn đường cùng các mặt hàng có biên lợi nhuận tốt để nới rộng doanh thu.",
                    f"**[Chuẩn hóa cách bán của {u_name} làm mẫu chung]**: Ghi nhận lại mức giá bán, khuyến mãi và nhịp nhập hàng hiệu quả của **{u_name}** để áp dụng cho các mặt hàng tương tự."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Giữ chân & khuyến khích nhân viên dẫn đầu {u_name}]**: Nhân viên **{u_name}** đang đứng **Top #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%**, hơn vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Quản lý nên có chế độ thưởng xứng đáng để giữ động lực cho **{u_name}**.",
                    f"**[Mục tiêu kỳ tới cho {u_name}: Chạm mốc {_fmt(next_target_val)} (+8%)]**: Giao mục tiêu tăng trưởng **+8%** cho **{u_name}** thông qua gợi ý mua thêm các mặt hàng chủ lực trên mỗi đơn.",
                    f"**[Chia sẻ kinh nghiệm chốt đơn của {u_name}]**: Nhờ **{u_name}** hướng dẫn lại cách tư vấn và chăm sóc khách cho các nhân viên khác trong cửa hàng / đội ngũ."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Theo dõi năng suất & giữ chân nhân sự tại {dept_or_title_vi} {u_name}]**: {dept_or_title_vi} **{u_name}** đang đứng **#1/{n_units}** với **{u_fmt}** (chiếm **{u_share_pct:.1f}%**, cao hơn mức trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**). Nên gắn ngân sách nhân sự với kết quả đầu ra thực tế và trao đổi định kỳ với nhân sự chủ chốt.",
                    f"**[Cân đối khối lượng công việc trong {u_name}]**: Rà soát phân công giữa các nhóm nhỏ bên trong **{u_name}** để đảm bảo năng suất đồng đều.",
                    f"**[Đào tạo nhân sự kế cận tại {u_name}]**: Chuẩn bị sẵn người kế cận cho các vị trí quan trọng trong **{u_name}** để tránh bị động khi có thay đổi nhân sự."
                ]
            else:
                actions = [
                    f"**[Giữ vững vị trí #1 & nguồn lực cho {u_name}]**: **{u_name}** đang đứng **Hạng #1/{n_units}** với **{u_fmt}** (vượt trung bình **{mean_fmt}** tới **{u_vs_mean_pct:+.1f}%** và dẫn trước vị trí #2 **{second_name}** **+{lead_over_second_fmt}**). Ưu tiên đảm bảo đủ hàng và chăm sóc tốt nhóm khách hàng chủ lực của **{u_name}**.",
                    f"**[Mục tiêu tăng trưởng kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)} (+8%)]**: Đẩy mạnh các sản phẩm lãi cao tại **{u_name}** để tiếp tục tăng trưởng ổn định.",
                    f"**[Chuẩn hóa cách vận hành tốt của {u_name}]**: Áp dụng quy trình bán hàng và phục vụ đang làm tốt tại **{u_name}** làm mẫu cho toàn hệ thống."
                ]
        elif u_val >= mean_val:
            if entity_type == "geo":
                actions = [
                    f"**[Rút ngắn khoảng cách -{gap_to_top_fmt} so với khu vực #1 {top_name}]**: Khu vực **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, còn kém **{top_name}** **-{gap_to_top_fmt}**). Nên kiểm tra lại độ phủ điểm bán để đưa thêm các mặt hàng đang bán chạy tại **{top_name}** vào khu vực này.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Đặt mục tiêu thu hẹp 50% khoảng cách tới vị trí dẫn đầu (tăng thêm **+{_fmt(0.5 * gap_to_top)}**) nhờ ưu đãi theo số lượng mua.",
                    f"**[Tối ưu giao hàng & tồn kho tại {u_name}]**: Rút ngắn thời gian giao hàng cho đơn đặt lại tại **{u_name}** để tăng tần suất quay lại của khách."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Đẩy mạnh chốt đơn cho {u_name} đuổi kịp {top_name}]**: Nhóm / kênh **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, chỉ còn cách **{top_name}** **-{gap_to_top_fmt}**). Nên rà soát các khách hàng tiềm năng để đẩy nhanh tiến độ chốt đơn.",
                    f"**[Mục tiêu quý tới cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Chia nhỏ mục tiêu tăng thêm **+{_fmt(0.5 * gap_to_top)}** theo tuần để từng bước đuổi kịp nhóm #1.",
                    f"**[Tăng giá trị trung bình đơn hàng trong {u_name}]**: Khuyến khích gợi ý mua thêm mặt hàng đi kèm phù hợp để tăng giá trị mỗi hóa đơn."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Thu hẹp khoảng cách -{gap_to_top_fmt} so với mặt hàng #1 {top_name}]**: Mặt hàng **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, kém **{top_name}** **-{gap_to_top_fmt}**). Nên tăng độ hiển thị của **{u_name}** tại những điểm bán / kênh đang tiêu thụ mạnh **{top_name}**.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Đạt {_fmt(next_target_val)}]**: Áp dụng khuyến mãi theo gói hoặc chiết khấu mua nhiều để tăng thêm **+{_fmt(0.5 * gap_to_top)}** cho **{u_name}**.",
                    f"**[Cân đối nhập hàng theo sức bán của {u_name}]**: Theo dõi lượng bán ra thực tế mỗi tuần để điều chỉnh tồn kho **{u_name}** sát với nhu cầu."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Hỗ trợ {u_name} thu hẹp khoảng cách -{gap_to_top_fmt} tới #1 {top_name}]**: Nhân viên **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, còn cách **{top_name}** **-{gap_to_top_fmt}**). Quản lý nên ngồi trao đổi 1-1 giúp **{u_name}** gỡ các đơn khó và học cách tư vấn sản phẩm từ **{top_name}**.",
                    f"**[Mục tiêu 90 ngày cho {u_name}: Chạm mốc {_fmt(next_target_val)}]**: Đặt mục tiêu tăng thêm **+{_fmt(0.5 * gap_to_top)}** cho **{u_name}** bằng cách tư vấn thêm gói combo phù hợp nhu cầu khách.",
                    f"**[Hỗ trợ chốt các đơn giá trị lớn cho {u_name}]**: Cùng hỗ trợ đàm phán và áp dụng chính sách ưu đãi hợp lý cho nhóm khách quen của **{u_name}**."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Tối ưu hiệu suất tại {dept_or_title_vi} {u_name}]**: {dept_or_title_vi} **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**). Nên đối chiếu cách phân bổ công việc từ **{top_name}** để tối ưu thêm.",
                    f"**[Mục tiêu năng suất 90 ngày cho {u_name}]**: Thiết lập lộ trình nâng cao năng suất và đơn giản hóa quy trình làm việc tại **{u_name}**.",
                    f"**[Cân bằng khối lượng việc trong {u_name}]**: Rà soát lại tải công việc giữa các bộ phận trực thuộc để giữ hiệu suất ổn định."
                ]
            else:
                actions = [
                    f"**[Thu hẹp khoảng cách -{gap_to_top_fmt} giữa {u_name} và {top_name}]**: **{u_name}** đạt **{u_fmt}** (**Hạng #{u_rank}/{n_units}**, vượt trung bình **{mean_fmt}** là **{u_vs_mean_pct:+.1f}%**, bằng **{pct_of_top:.1f}%** của **{top_name}**). Nên học hỏi cơ cấu hàng và cách phục vụ từ **{top_name}** để tăng trưởng thêm.",
                    f"**[Mục tiêu kỳ tới cho {u_name}: Đạt {_fmt(next_target_val)}]**: Đặt mục tiêu thu hẹp 50% khoảng cách tới vị trí số 1 (tăng thêm **+{_fmt(0.5 * gap_to_top)}**).",
                    f"**[Gỡ điểm nghẽn vận hành tại {u_name}]**: Kiểm tra các bước xử lý đơn hàng còn chậm để giữ vững phong độ trên mức trung bình."
                ]
        else:
            if entity_type == "geo":
                actions = [
                    f"**[Tìm nguyên nhân & kích cầu cho khu vực {u_name} (Hạng #{u_rank}/{n_units})]**: Khu vực **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (thiếu **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) tới **-{gap_to_top_fmt}**. Cần rà soát lại danh sách khách / điểm bán giảm mua và bổ sung các mặt hàng bán chạy từ **{top_name}**.",
                    f"**[Mục tiêu 30–60 ngày cho {u_name}: Chạm mức trung bình {mean_fmt}]**: Đẩy thêm khuyến mãi và ưu đãi lấy hàng tại riêng **{u_name}** để bù **+{gap_to_mean_fmt}**.",
                    f"**[Theo dõi sát đơn hàng từng tuần tại {u_name}]**: Kiểm tra tỷ lệ quay lại mua hàng mỗi tuần cho tới khi vượt mốc **{mean_fmt}**."
                ]
            elif entity_type == "team":
                actions = [
                    f"**[Rà soát đơn hàng & hỗ trợ trực tiếp cho {u_name} (Hạng #{u_rank}/{n_units})]**: Nhóm / kênh **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Cần kiểm tra lại các đơn còn vướng trong tuần này để hỗ trợ kịp thời.",
                    f"**[Mục tiêu 30 ngày cho {u_name}: Bù +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Áp dụng cách tư vấn và nhóm mặt hàng bán chạy từ **{top_name}** cho **{u_name}**, theo dõi kết quả theo từng tuần.",
                    f"**[Chăm sóc lại nhóm khách hàng quan trọng trong {u_name}]**: Tập trung gọi lại / hỗ trợ nhóm 20% khách hàng có sức mua lớn nhất để kéo doanh số lên nhanh."
                ]
            elif entity_type == "product":
                actions = [
                    f"**[Đẩy mạnh trưng bày & ghép gói bán kèm cho {u_name} (Hạng #{u_rank}/{n_units})]**: Mặt hàng **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém sản phẩm dẫn đầu **{top_name}** (**{top_fmt}**) tới **-{gap_to_top_fmt}**. Nên ghép bán kèm **{u_name}** với mặt hàng bán chạy **{top_name}** để tăng lượt mua.",
                    f"**[Mục tiêu kích cầu cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Điều chỉnh lại giá bán / ưu đãi dùng thử cho **{u_name}** và đưa ra vị trí dễ nhìn hơn ở quầy.",
                    f"**[Kiểm soát tồn kho hợp lý cho {u_name}]**: Cân đối lượng nhập vào theo đúng tốc độ bán ra thực tế để tránh tồn hàng lâu và đọng vốn."
                ]
            elif entity_type == "employee":
                actions = [
                    f"**[Kèm cặp 1-1 & gỡ khó cho nhân viên {u_name} (Hạng #{u_rank}/{n_units})]**: Nhân viên **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và cách **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Quản lý nên ngồi trao đổi 1-1 ngay tuần này để rà lại danh sách khách và hỗ trợ chốt các đơn đang chững.",
                    f"**[Mục tiêu phục hồi cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Chia nhỏ mục tiêu theo tuần và hướng dẫn **{u_name}** áp dụng cách tư vấn các mặt hàng bán chạy từ **{top_name}**.",
                    f"**[Ghép cặp học hỏi thực tế cho {u_name}]**: Cho **{u_name}** đi cùng hoặc học hỏi trực tiếp từ nhân viên bán tốt nhất để cải thiện kỹ năng hàng tuần."
                ]
            elif is_hr:
                dept_or_title_vi = "Nhóm chức danh" if entity_type == "title" else "Phòng ban"
                actions = [
                    f"**[Rà soát định biên & khối lượng việc tại {dept_or_title_vi} {u_name} (Hạng #{u_rank}/{n_units})]**: {dept_or_title_vi} **{u_name}** có quy mô **{u_fmt}** (chiếm **{u_share_pct:.1f}%**, thấp hơn trung bình **{mean_fmt}** là **{u_vs_mean_pct:.1f}%**). Nên đánh giá lại tải công việc thực tế và mức đãi ngộ tại **{u_name}**.",
                    f"**[Đơn giản hóa quy trình cho {dept_or_title_vi} {u_name}]**: Áp dụng công cụ hỗ trợ xử lý công việc nhanh gọn hơn để nhân sự không bị quá tải.",
                    f"**[Đào tạo đa nhiệm & giữ chân nhân sự tại {u_name}]**: Rà soát chế độ lương thưởng và đào tạo chéo kỹ năng cho các vị trí nòng cốt."
                ]
            else:
                actions = [
                    f"**[Kiểm tra & tháo gỡ khó khăn tại {u_name} (Hạng #{u_rank}/{n_units})]**: **{u_name}** hiện đạt **{u_fmt}**, thấp hơn trung bình (**{mean_fmt}**) là **{u_vs_mean_pct:.1f}%** (hụt **-{gap_to_mean_fmt}**) và kém **{top_name}** (**{top_fmt}**) **-{gap_to_top_fmt}**. Quản lý cần kiểm tra ngay nguyên nhân bán chậm tại đây.",
                    f"**[Mục tiêu ngắn hạn cho {u_name}: Tăng +{gap_to_mean_fmt} chạm mức {mean_fmt}]**: Áp dụng cách làm hiệu quả từ **{top_name}** để kéo kết quả của **{u_name}** lên mức trung bình.",
                    f"**[Kiểm tra tiến độ hàng tuần tại {u_name}]**: Theo sát kết quả từng tuần để hỗ trợ kịp thời về hàng hóa hoặc khuyến mãi."
                ]

    next_delta_val = abs(next_target_val - u_val)
    weekly_delta_val = max(1.0, next_delta_val / (12.0 if u_val >= mean_val else 8.0))
    next_vs_mean_pct = (next_target_val / mean_val * 100.0) if mean_val > 0 else 108.0

    unit_plan = {
        "role_title": role_title,
        "role_focus": role_focus,
        "kpis": kpis,
        "actions": actions,
        "unit_diagnostic": {
            "entity_type": entity_type,
            "entity_label_vi": {"employee": "Nhân sự", "product": "Sản phẩm", "geo": "Thị trường", "team": "Đội ngũ", "department": "Phòng ban", "title": "Chức danh", "time_series": "Kỳ"}.get(entity_type, "Đơn vị"),
            "entity_label_en": {"employee": "Sales Rep", "product": "Product", "geo": "Market", "team": "Team", "department": "Department", "title": "Job Title", "time_series": "Period"}.get(entity_type, "Unit"),
            "unit_name": u_name,
            "raw_unit": u_raw,
            "rank": u_rank,
            "total_units": n_units,
            "rank_str": f"Rank #{u_rank}/{n_units}" if is_en else f"Hạng #{u_rank}/{n_units}",
            "status_badge": status_badge,
            "status_color": status_color,
            "unit_val_fmt": u_fmt,
            "mean_val_fmt": mean_fmt,
            "total_val_fmt": total_fmt,
            "top_name": top_name,
            "top_val_fmt": top_fmt,
            "second_name": second_name,
            "second_val_fmt": second_fmt,
            "lead_over_second_fmt": lead_over_second_fmt,
            "bot_name": bot_opt["clean_name"],
            "bot_val_fmt": bot_opt["metric_fmt"],
            "share_pct": u_share_pct,
            "vs_mean_pct": u_vs_mean_pct,
            "pct_of_mean": pct_of_mean,
            "pct_of_top": pct_of_top,
            "gap_to_mean_fmt": gap_to_mean_fmt,
            "gap_to_top_fmt": gap_to_top_fmt,
            "next_target_fmt": _fmt(next_target_val),
            "next_delta_fmt": _fmt(next_delta_val),
            "weekly_delta_fmt": _fmt(weekly_delta_val),
            "next_vs_mean_pct": next_vs_mean_pct,
            "secondary_metrics": secondary_metrics,
        }
    }
    return _attach_hypothesis_gate_and_tags(unit_plan, tree, is_en=is_en)

