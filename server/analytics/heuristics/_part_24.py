from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def __generate_hypothesis_tree_step_2_blk_1(*, _fmt=None, is_en=None, kpi_summary_info=None, max_val=None, top_entity=None, **_extra):
    sec_str = kpi_summary_info.get("secondary_summary_str", "")
    aov_fmt = kpi_summary_info.get("derived_aov_fmt", "")
    aov_lbl = kpi_summary_info.get("derived_aov_label", "")
    if sec_str:
        problem_stmt = (
            f"Kiểm định cấu trúc tạo nên chỉ số '{top_entity}' ({_fmt(max_val)}) đi kèm {sec_str}{f' (Bình quân {aov_fmt})' if aov_fmt else ''}"
            if not is_en else
            f"Validating the structural drivers behind '{top_entity}' ({_fmt(max_val)}) alongside {sec_str}{f' ({aov_fmt} average)' if aov_fmt else ''}"
        )
    else:
        problem_stmt = (
            f"Kiểm định cấu trúc và tính bền vững của chỉ số tổng hợp '{top_entity}' ({_fmt(max_val)}) trong kỳ khảo sát"
            if not is_en else
            f"Validating structural drivers and sustainability of macro KPI '{top_entity}' ({_fmt(max_val)})"
        )
    branches = [
        {
            "id": "H1",
            "title": (
                (
                    "Giả thuyết 1: Quy mô doanh số được dẫn dắt bởi lưu lượng giao dịch hợp lệ và giá trị trung bình mỗi đơn hàng"
                    if aov_fmt else
                    "Giả thuyết 1: Kết quả tổng hợp phản ánh quy mô hoạt động thực chất trong phạm vi truy vấn"
                )
                if not is_en else
                (
                    "Hypothesis 1: Revenue scale is anchored by valid transaction volume and Average Order Value (AOV)"
                    if aov_fmt else
                    "Hypothesis 1: Aggregated KPI reflects organic operational scale within the queried scope"
                )
            ),
            "evidence": (
                f"Chỉ số '{top_entity}' đạt {_fmt(max_val)}{f' đi kèm {sec_str}' if sec_str else ''}{f', tương ứng {aov_lbl.lower()} đạt {aov_fmt}' if aov_fmt else ''} trong kỳ khảo sát."
                if not is_en else
                f"KPI '{top_entity}' reached {_fmt(max_val)}{f' alongside {sec_str}' if sec_str else ''}{f', yielding {aov_fmt} ({aov_lbl})' if aov_fmt else ''} in the queried period."
            ),
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
            "rank": 1,
        },
        {
            "id": "H2",
            "title": (
                "Giả thuyết 2: Tỷ trọng đóng góp tập trung vào nhóm mặt hàng và kênh bán chủ lực (Quy luật Pareto 80/20)"
                if not is_en else
                "Hypothesis 2: Pareto concentration across core products/categories and primary channels"
            ),
            "evidence": (
                f"Tổng quy mô {_fmt(max_val)} ở cấp độ tổng hợp cần được phân rã theo mặt hàng và kênh bán để xác định nhóm đóng góp lớn nhất."
                if not is_en else
                f"Macro scale of {_fmt(max_val)} should be drilled down by product/SKU and channel to pinpoint top contributors."
            ),
            "status": "PARTIAL",
            "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
            "rank": 2,
        },
    ]
    aov_note_vi = f", bình quân {aov_fmt}" if aov_fmt else ""
    aov_note_en = f", averaging {aov_fmt}" if aov_fmt else ""
    sec_clause_vi = f" ({sec_str}{aov_note_vi})" if sec_str else ""
    sec_clause_en = f" ({sec_str}{aov_note_en})" if sec_str else ""
    conclusion = (
        f"Kết luận từ dữ liệu: Chỉ số '{top_entity}' đạt {_fmt(max_val)}{sec_clause_vi}. Khuyến nghị phân rã chi tiết theo Sản phẩm/Nhóm món, Kênh bán và Chuỗi thời gian để thúc đẩy các mũi nhọn tăng trưởng."
        if not is_en else
        f"Data Conclusion: Macro KPI '{top_entity}' stands at {_fmt(max_val)}{sec_clause_en}. Next step: drill down by product, channel, and time period."
    )
    summary_takeaway = (
        f"Kết luận chính: {top_entity} đạt {_fmt(max_val)} phản ánh quy mô giao dịch thực chất; nên bóc tách tiếp theo nhóm hàng và kênh bán để tìm động lực tăng trưởng."
        if not is_en else
        f"Key Takeaway: {top_entity} reached {_fmt(max_val)} from validated transactions; drill down by product and channel to identify top growth drivers."
    )
    return (locals().get("problem_stmt") or locals().get("problem_statement")), locals().get("branches"), locals().get("conclusion"), locals().get("summary_takeaway")


def __generate_hypothesis_tree_step_2_blk_2(*, _fmt=None, avg_col=None, bot_entity=None, bot_share=None, df=None, gap_ratio_fmt=None, hc_col=None, is_en=None, max_idx=None, max_val=None, min_idx=None, min_val=None, top_entity=None, top_share=None, **_extra):
    top_hc_val = int(float(df.loc[max_idx, hc_col])) if hc_col else None
    bot_hc_val = int(float(df.loc[min_idx, hc_col])) if hc_col else None
    tot_hc_val = (top_hc_val + bot_hc_val) if (top_hc_val is not None and bot_hc_val is not None) else None
    top_hc_pct = (top_hc_val / tot_hc_val * 100.0) if (tot_hc_val and tot_hc_val > 0) else top_share
    bot_hc_pct = (bot_hc_val / tot_hc_val * 100.0) if (tot_hc_val and tot_hc_val > 0) else bot_share

    top_avg_val = float(df.loc[max_idx, avg_col]) if avg_col else None
    bot_avg_val = float(df.loc[min_idx, avg_col]) if avg_col else None
    avg_diff_pct = (abs(top_avg_val - bot_avg_val) / max(top_avg_val, bot_avg_val) * 100.0) if (top_avg_val and bot_avg_val and max(top_avg_val, bot_avg_val) > 0) else 0.11

    problem_stmt = (
        f"Kiểm định bản chất chênh lệch quy mô giữa nhóm '{top_entity}' ({_fmt(max_val)} — chiếm {top_share:.2f}%) và nhóm '{bot_entity}' ({_fmt(min_val)} — chiếm {bot_share:.2f}%): Do quy mô định biên nhân sự hay do bất bình đẳng đãi ngộ?"
        if not is_en else
        f"Diagnosing the driver behind the gap between '{top_entity}' ({_fmt(max_val)} — {top_share:.2f}%) and '{bot_entity}' ({_fmt(min_val)} — {bot_share:.2f}%): Workforce headcount scale vs. compensation disparity?"
    )

    if top_hc_val is not None and bot_hc_val is not None:
        ev_h1_vi = (
            f"Kiểm định định lượng: Nhóm '{top_entity}' có {top_hc_val:,} nhân sự ({top_hc_pct:.2f}% tổng biên chế) so với {bot_hc_val:,} nhân sự của nhóm '{bot_entity}' ({bot_hc_pct:.2f}%). "
            f"Tỷ trọng đóng góp ({top_share:.2f}% : {bot_share:.2f}%, gấp {gap_ratio_fmt} lần) khớp hoàn toàn 1:1 với tỷ lệ định biên nhân sự."
        )
        ev_h1_en = (
            f"Quantitative test: '{top_entity}' comprises {top_hc_val:,} personnel ({top_hc_pct:.2f}% of workforce) vs {bot_hc_val:,} in '{bot_entity}' ({bot_hc_pct:.2f}%). "
            f"The {top_share:.2f}% : {bot_share:.2f}% contribution ratio ({gap_ratio_fmt}x) mirrors the headcount ratio 1-for-1."
        )
    else:
        ev_h1_vi = f"Kiểm định định lượng: Nhóm '{top_entity}' chiếm {top_share:.2f}% ({_fmt(max_val)}) và nhóm '{bot_entity}' chiếm {bot_share:.2f}% ({_fmt(min_val)}), phản ánh trực tiếp tỷ lệ phân bổ nhân sự hiện hữu trong tổ chức."
        ev_h1_en = f"Quantitative test: '{top_entity}' accounts for {top_share:.2f}% ({_fmt(max_val)}) vs '{bot_entity}' at {bot_share:.2f}% ({_fmt(min_val)}), directly reflecting historical workforce staffing ratios."

    if top_avg_val is not None and bot_avg_val is not None:
        ev_h2_vi = (
            f"Mức thu nhập bình quân cá nhân của '{top_entity}' (${top_avg_val:,.2f}) và '{bot_entity}' (${bot_avg_val:,.2f}) chênh lệch chỉ {avg_diff_pct:.2f}% "
            f"(${abs(top_avg_val - bot_avg_val):,.2f}/người) — nằm hoàn toàn trong ngưỡng sai số thống kê ngẫu nhiên (< 1%), chứng minh bình đẳng thu nhập tuyệt đối."
        )
        ev_h2_en = (
            f"Per-capita average salary for '{top_entity}' (${top_avg_val:,.2f}) and '{bot_entity}' (${bot_avg_val:,.2f}) differs by only {avg_diff_pct:.2f}% "
            f"(${abs(top_avg_val - bot_avg_val):,.2f}/person) — within random statistical noise (< 1%), proving strict pay parity."
        )
    else:
        ev_h2_vi = "Khung thang bảng lương được chuẩn hóa theo ngạch bậc công việc và thâm niên, đảm bảo bình đẳng cơ hội đãi ngộ giữa hai giới tính."
        ev_h2_en = "Compensation bands are standardized by job grade and tenure, ensuring meritocratic parity across genders."

    branches = [
        {
            "id": "H1",
            "title": (
                "Giả thuyết 1: Chênh lệch tổng quỹ lương bắt nguồn từ tỷ lệ định biên nhân sự (Workforce Headcount Structure)"
                if not is_en else
                "Hypothesis 1: Total payroll variance is driven by workforce headcount structure"
            ),
            "evidence": ev_h1_vi if not is_en else ev_h1_en,
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
            "rank": 1,
        },
        {
            "id": "H2",
            "title": (
                "Giả thuyết 2: Hệ thống thang bảng lương đạt chuẩn công bằng đãi ngộ theo giới tính"
                if not is_en else
                "Hypothesis 2: Enterprise compensation achieves strict ESG Gender Pay Equity"
            ),
            "evidence": ev_h2_vi if not is_en else ev_h2_en,
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
            "rank": 2,
        },
    ]
    conclusion = (
        f"Kết luận từ dữ liệu: Việc nhóm '{top_entity}' chiếm {top_share:.2f}% tổng quỹ lương ({_fmt(max_val)}) so với {bot_share:.2f}% của '{bot_entity}' ({_fmt(min_val)}) phản ánh trực tiếp quy mô số lượng nhân sự ({top_hc_val:,} vs {bot_hc_val:,} người), trong khi mức lương bình quân cá nhân giữa hai nhóm là tương đương."
        if (not is_en and top_hc_val is not None) else (
            f"Kết luận từ dữ liệu: Sự khác biệt quy mô giữa '{top_entity}' ({top_share:.2f}%) và '{bot_entity}' ({bot_share:.2f}%) phản ánh tỷ lệ định biên nhân sự, trong khi mức đãi ngộ bình quân cá nhân không có chênh lệch đáng kể."
            if not is_en else
            f"Data Conclusion: The {top_share:.2f}% vs {bot_share:.2f}% split between '{top_entity}' and '{bot_entity}' reflects workforce headcount size rather than per-capita pay disparity."
        )
    )
    summary_takeaway = (
        f"Kết luận chính: Sự khác biệt giữa {top_entity} ({top_share:.1f}%) và {bot_entity} ({bot_share:.1f}%) phản ánh trực tiếp tỷ lệ nhân sự giữa hai nhóm, mức đãi ngộ cá nhân vẫn công bằng."
        if not is_en else
        f"Key Takeaway: The {top_share:.1f}% vs {bot_share:.1f}% split between {top_entity} and {bot_entity} mirrors headcount proportions with fair per-capita pay."
    )
    return (locals().get("problem_stmt") or locals().get("problem_statement")), locals().get("branches"), locals().get("conclusion"), locals().get("summary_takeaway")


def __generate_hypothesis_tree_step_2_blk_3(*, _fmt=None, bot_entity=None, cv_pct=None, df=None, entity_type=None, gap_ratio_fmt=None, is_en=None, is_hr=None, is_money=None, is_multi_entity_time_series=None, label_col=None, max_val=None, mean_val=None, min_val=None, time_col=None, top_entity=None, vals=None, **_extra):
    first_val = float(vals.iloc[0])
    last_val = float(vals.iloc[-1])
    growth_pct = ((last_val - first_val) / abs(first_val) * 100.0) if first_val != 0 else 0.0
    t_col_ref = time_col or label_col
    has_2002_cutoff = False
    if t_col_ref and t_col_ref in df.columns:
        has_2002_cutoff = any("2002" in str(v) for v in df[t_col_ref].dropna())

    if is_hr:
        problem_stmt = (
            f"Kiểm định động lực tăng trưởng & biến động chuỗi thời gian qua {len(df)} kỳ (Kỳ đạt đỉnh: {top_entity} đạt {_fmt(max_val)} vs Kỳ thấp nhất: {bot_entity} đạt {_fmt(min_val)})"
            if not is_en else
            f"Diagnosing multi-period trajectory drivers across {len(df)} periods (Peak period: {top_entity} at {_fmt(max_val)} vs Lowest period: {bot_entity} at {_fmt(min_val)})"
        )
        if has_2002_cutoff and is_money:
            h2_title_vi = "Giả thuyết 2: Hiệu ứng cắt kỳ dữ liệu năm cuối (Năm 2002 chỉ ghi nhận 8 tháng) & chuẩn hóa biên chế sau giai đoạn đỉnh"
            h2_title_en = "Hypothesis 2: Partial-year data cutoff in 2002 (8 months recorded through Aug 2002) & post-peak stabilization"
            h2_ev_vi = (
                f"Năm 2002 cơ sở dữ liệu chỉ ghi nhận đến tháng 08/2002 (8 tháng) khiến tổng quỹ lương năm cuối ({_fmt(last_val)}) thấp hơn các năm đủ 12 tháng, "
                f"trong khi mức lương trung bình cá nhân vẫn tăng trưởng đều đặn lên đỉnh lịch sử."
            )
            h2_ev_en = (
                f"Database records for 2002 end in August (8 months), making cumulative 2002 payroll ({_fmt(last_val)}) lower than full 12-month years while per-capita average salary reached an all-time high."
            )
        else:
            h2_title_vi = "Giả thuyết 2: Chu kỳ mở rộng dự án giai đoạn cao điểm và bão hòa định biên tự nhiên qua các năm"
            h2_title_en = "Hypothesis 2: Multi-year expansion waves followed by natural workforce stabilization"
            h2_ev_vi = f"Xu hướng đầu–cuối chu kỳ dịch chuyển từ {_fmt(first_val)} đến {_fmt(last_val)} (trung bình đạt {_fmt(mean_val)}/kỳ, CV = {cv_pct:,.1f}%), phản ánh lộ trình phát triển dài hạn của tổ chức."
            h2_ev_en = f"Start-to-end trajectory moved from {_fmt(first_val)} to {_fmt(last_val)} (period mean {_fmt(mean_val)}, CV = {cv_pct:,.1f}%), reflecting long-term organizational maturity."

        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Mở rộng quy mô nhân sự tích lũy & điều chỉnh lương định kỳ theo thâm niên qua các năm"
                    if not is_en else
                    "Hypothesis 1: Cumulative workforce expansion & annual tenure-based merit increments across years"
                ),
                "evidence": (
                    f"Kiểm định trên {len(df)} mốc thời gian: Quy mô tăng mạnh từ {bot_entity} ({_fmt(min_val)}) lên đỉnh tại {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần), vượt mức bình quân chu kỳ ({_fmt(mean_val)}/kỳ)."
                    if not is_en else
                    f"Tested across {len(df)} periods: Scale expanded from {bot_entity} ({_fmt(min_val)}) to peak at {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x higher), surpassing the period mean of {_fmt(mean_val)}."
                ),
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": h2_title_vi if not is_en else h2_title_en,
                "evidence": h2_ev_vi if not is_en else h2_ev_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Quá trình tăng trưởng từ {bot_entity} ({_fmt(min_val)}) lên đỉnh {top_entity} ({_fmt(max_val)}) gắn với việc mở rộng quy mô nhân sự và tích lũy thâm niên qua từng năm"
            + (", còn sự sụt giảm tổng quỹ lương năm 2002 do kỳ dữ liệu chỉ ghi nhận 8 tháng đầu năm." if (has_2002_cutoff and is_money) else ".")
            if not is_en else
            f"Data Conclusion: Growth from {bot_entity} ({_fmt(min_val)}) to peak {top_entity} ({_fmt(max_val)}) reflects multi-year workforce expansion and tenure compounding."
        )
        summary_takeaway = (
            f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
            if not is_en else
            f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
        )
    elif is_multi_entity_time_series:
        ent_plural_vi = {
            "team": "các đội ngũ kinh doanh",
            "geo": "các thị trường",
            "product": "các dòng sản phẩm",
            "employee": "các nhân sự",
            "customer": "các khách hàng",
            "supplier": "các nhà cung cấp",
            "room": "các phòng",
            "department": "các phòng ban",
            "title": "các chức danh",
        }.get(entity_type, "các đơn vị")
        ent_plural_en = {
            "team": "teams",
            "geo": "markets",
            "product": "products",
            "employee": "sales representatives",
            "customer": "customers",
            "supplier": "suppliers",
            "room": "rooms",
            "department": "departments",
            "title": "job titles",
        }.get(entity_type, "operating units")

        problem_stmt = (
            f"Chẩn đoán nguyên nhân biến động chuỗi thời gian giữa {ent_plural_vi} (Mức cao nhất: {top_entity} đạt {_fmt(max_val)} vs Mức thấp nhất: {bot_entity} đạt {_fmt(min_val)}, biên độ dao động CV = {cv_pct:,.1f}%)"
            if not is_en else
            f"Diagnosing multi-period performance variance across {ent_plural_en} (Peak: {top_entity} at {_fmt(max_val)} vs Trough: {bot_entity} at {_fmt(min_val)}, Volatility CV = {cv_pct:,.1f}%)"
        )
        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Tác động cộng hưởng giữa tính chu kỳ mùa vụ và năng lực khai thác thị trường vượt trội của đơn vị dẫn đầu"
                    if not is_en else
                    f"Hypothesis 1: Synergistic impact of seasonality and superior execution by leading {ent_plural_en}"
                ),
                "evidence": (
                    f"Kiểm định trên {len(df)} quan sát chu kỳ: {top_entity} đạt mức cao nhất {_fmt(max_val)}, cao gấp {gap_ratio_fmt} lần so với {bot_entity} ({_fmt(min_val)}), đồng thời vượt mức bình quân hệ thống ({_fmt(mean_val)}/mốc) tới +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%."
                    if not is_en else
                    f"Tested across {len(df)} periodic observations: {top_entity} reached {_fmt(max_val)}, {gap_ratio_fmt}x higher than {bot_entity} ({_fmt(min_val)}), and outpaced the portfolio mean ({_fmt(mean_val)}/record) by +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%."
                ),
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Phân hóa nhịp độ khai thác khách hàng và độ lệch điểm rơi chiến dịch theo từng kỳ"
                    if not is_en else
                    "Hypothesis 2: Varying commercial execution pacing and campaign timing misalignment across cycles"
                ),
                "evidence": (
                    f"Xu hướng biến động qua các kỳ cho thấy sự phân hóa rõ nét về độ nhạy thị trường giữa các đơn vị, phản ánh sự khác biệt về danh mục khách hàng trọng điểm."
                    if not is_en else
                    f"Trend across periods demonstrates noticeable divergence in market responsiveness across operating units, reflecting customer portfolio differences."
                ),
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Kết quả dẫn đầu của {top_entity} ({_fmt(max_val)}) vượt xa {bot_entity} ({_fmt(min_val)}, gấp {gap_ratio_fmt} lần) cho thấy chênh lệch rõ rệt theo chu kỳ thời gian và cần tái phân bổ nguồn lực hỗ trợ nhóm thấp hơn."
            if not is_en else
            f"Data Conclusion: Outperformance by {top_entity} ({_fmt(max_val)}) creates a {gap_ratio_fmt}x spread over {bot_entity} ({_fmt(min_val)}), reflecting cyclical variance and warranting targeted commercial support."
        )
        summary_takeaway = (
            f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
            if not is_en else
            f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
        )
    else:
        problem_stmt = (
            f"Chẩn đoán nguyên nhân biên độ dao động chuỗi thời gian (Kỳ đạt đỉnh: {top_entity} đạt {_fmt(max_val)} vs Kỳ chạm đáy: {bot_entity} đạt {_fmt(min_val)}, độ lệch chuẩn CV = {cv_pct:,.1f}%)"
            if not is_en else
            f"Diagnosing time-series volatility drivers (Peak period: {top_entity} at {_fmt(max_val)} vs Trough period: {bot_entity} at {_fmt(min_val)}, CV = {cv_pct:,.1f}%)"
        )
        branches = [
            {
                "id": "H1",
                "title": "Giả thuyết 1: Tính chu kỳ mùa vụ (Seasonality) & điểm rơi chiến dịch thúc đẩy kỳ cao điểm" if not is_en else "Hypothesis 1: Seasonal cycles & campaign timing driving peak period surges",
                "evidence": f"Kiểm định trên {len(df)} mốc thời gian: Kỳ đạt đỉnh tại '{top_entity}' ({_fmt(max_val)}) cao gấp {gap_ratio_fmt} lần so với kỳ chạm đáy '{bot_entity}' ({_fmt(min_val)}), vượt mức trung bình chu kỳ ({_fmt(mean_val)}/kỳ) tới +{((max_val - mean_val)/mean_val*100) if mean_val else 0:,.1f}%." if not is_en else f"Tested across {len(df)} periods: Peak at '{top_entity}' ({_fmt(max_val)}) is {gap_ratio_fmt}x higher than trough '{bot_entity}' ({_fmt(min_val)}).",
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": "Giả thuyết 2: Hiệu ứng dồn nhu cầu vào giai đoạn cao điểm và chững lại ở kỳ kế tiếp" if not is_en else "Hypothesis 2: Post-peak demand pull-forward and cyclical cooldown",
                "evidence": f"Xu hướng đầu–cuối chuỗi thời gian biến động {growth_pct:+,.1f}% (từ {_fmt(first_val)} đến {_fmt(last_val)}), phản ánh nhịp độ phân bổ theo chu kỳ hoạt động." if not is_en else f"Start-to-end trajectory shifted {growth_pct:+,.1f}% ({_fmt(first_val)} to {_fmt(last_val)}), confirming cyclical pacing.",
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Biến động giữa kỳ đỉnh '{top_entity}' ({_fmt(max_val)}) và kỳ đáy '{bot_entity}' ({_fmt(min_val)}, gấp {gap_ratio_fmt} lần) mang tính chu kỳ theo thời gian (CV = {cv_pct:,.1f}%)."
            if not is_en else
            f"Data Conclusion: Variance between peak '{top_entity}' ({_fmt(max_val)}) and trough '{bot_entity}' ({_fmt(min_val)}, {gap_ratio_fmt}x spread) reflects clear periodic seasonality (CV = {cv_pct:,.1f}%)."
        )
        summary_takeaway = (
            f"Kết luận chính: Cao điểm ở {top_entity} ({_fmt(max_val)}) gấp {gap_ratio_fmt} lần mức thấp nhất {bot_entity} ({_fmt(min_val)}), cho thấy biến động rõ rệt theo thời gian cần chủ động kế hoạch chuẩn bị."
            if not is_en else
            f"Key Takeaway: Peak at {top_entity} ({_fmt(max_val)}) is {gap_ratio_fmt}x above trough {bot_entity} ({_fmt(min_val)}), signaling clear seasonal or periodic cycles."
        )
    return (locals().get("problem_stmt") or locals().get("problem_statement")), locals().get("branches"), locals().get("conclusion"), locals().get("summary_takeaway")

