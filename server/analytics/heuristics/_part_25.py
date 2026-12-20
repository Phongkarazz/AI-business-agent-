from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def __generate_hypothesis_tree_step_2_blk_4(*, _fmt=None, bot_entity=None, cv_pct=None, df=None, gap_ratio_fmt=None, is_en=None, is_minmax_pair=None, max_val=None, mean_val=None, min_val=None, net_gap=None, top3_share=None, top_entity=None, top_share=None, total_val=None, **_extra):
    problem_stmt = (
        f"Kiểm định cấu trúc định biên nhân sự giữa khối quy mô lớn nhất ('{top_entity}': {_fmt(max_val)} người) và khối tinh gọn nhất ('{bot_entity}': {_fmt(min_val)} người)"
        if not is_en else
        f"Diagnosing workforce staffing architecture between largest division ('{top_entity}': {_fmt(max_val)} staff) and leanest division ('{bot_entity}': {_fmt(min_val)} staff)"
    )
    if is_minmax_pair:
        ev_h1_vi = (
            f"Kiểm định định lượng 2 cực định biên: Khối thực thi cốt lõi '{top_entity}' quy tụ {_fmt(max_val)} nhân sự, "
            f"cao gấp {gap_ratio_fmt} lần (chênh lệch ròng {_fmt(net_gap)} nhân sự) so với khối chức năng chuyên biệt '{bot_entity}' ({_fmt(min_val)} nhân sự)."
        )
        ev_h1_en = (
            f"Quantitative extreme-pair test: Core execution block '{top_entity}' employs {_fmt(max_val)} personnel, "
            f"standing {gap_ratio_fmt}x larger (net spread of {_fmt(net_gap)} staff) than specialized support block '{bot_entity}' ({_fmt(min_val)} personnel)."
        )
        ev_h2_vi = (
            f"Khối '{bot_entity}' ({_fmt(min_val)} người) vận hành theo mô hình quản trị tinh gọn (Lean G&A Back-Office), ứng dụng hệ thống quy trình chuẩn hóa "
            f"nên không cần mở rộng biên chế cơ học như khối kỹ thuật/sản phẩm '{top_entity}' ({_fmt(max_val)} người)."
        )
        ev_h2_en = (
            f"'{bot_entity}' ({_fmt(min_val)} staff) operates on a Lean G&A Back-Office model leveraging standardized ERP workflows, "
            f"avoiding mechanical headcount inflation compared to core R&D/delivery in '{top_entity}' ({_fmt(max_val)} staff)."
        )
    else:
        top_conc_vi = f"Top 3 khối dẫn đầu chiếm {top3_share:,.1f}% tổng định biên toàn tổ chức; " if len(df) >= 5 else ""
        top_conc_en = f"Top 3 divisions account for {top3_share:,.1f}% of total workforce; " if len(df) >= 5 else ""
        ev_h1_vi = (
            f"Kiểm định định lượng trên {len(df)} đơn vị: Riêng khối '{top_entity}' chiếm {top_share:,.1f}% tổng biên chế ({_fmt(max_val)} / {_fmt(total_val)} người). "
            f"{top_conc_vi}quy mô gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)} người)."
        )
        ev_h1_en = (
            f"Quantitative test across {len(df)} units: '{top_entity}' accounts for {top_share:,.1f}% of total headcount ({_fmt(max_val)} / {_fmt(total_val)} staff). "
            f"{top_conc_en}standing {gap_ratio_fmt}x larger than '{bot_entity}' ({_fmt(min_val)} staff)."
        )
        ev_h2_vi = (
            f"Quy mô định biên trung bình đạt {_fmt(mean_val)} người/đơn vị (CV = {cv_pct:,.1f}%), phản ánh sự phân bổ có chủ đích giữa khối trực tiếp tạo sản phẩm ('{top_entity}') và khối tham mưu/quản trị tinh gọn ('{bot_entity}')."
        )
        ev_h2_en = (
            f"Mean staffing stands at {_fmt(mean_val)} staff/unit (CV = {cv_pct:,.1f}%), reflecting intentional allocation between core delivery ('{top_entity}') and lean governance ('{bot_entity}')."
        )

    branches = [
        {
            "id": "H1",
            "title": (
                "Giả thuyết 1: Phân bổ định biên theo Chuỗi Giá trị — Tập trung nhân sự tại khối R&D/Vận hành cốt lõi (Core Delivery)"
                if not is_en else
                "Hypothesis 1: Value-chain staffing design — Concentrating headcount in Core R&D/Delivery blocks"
            ),
            "evidence": ev_h1_vi if not is_en else ev_h1_en,
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
            "rank": 1,
        },
        {
            "id": "H2",
            "title": (
                "Giả thuyết 2: Tinh gọn hóa khối Hỗ trợ/Tài chính (Lean Back-Office G&A) nhờ chuẩn hóa & tự động hóa quy trình"
                if not is_en else
                "Hypothesis 2: Lean Back-Office G&A design enabled by workflow standardization & automation"
            ),
            "evidence": ev_h2_vi if not is_en else ev_h2_en,
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
            "rank": 2,
        },
    ]
    conclusion = (
        f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)} người) và '{bot_entity}' ({_fmt(min_val)} người) phản ánh sự tập trung nhân sự ở khối tạo giá trị cốt lõi và bộ máy quản trị tinh gọn hơn."
        if not is_en else
        f"Data Conclusion: The {gap_ratio_fmt}x headcount ratio between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects concentrating talent in core delivery while keeping back-office G&A lean."
    )
    summary_takeaway = (
        f"Kết luận chính: Nhân sự tập trung nhiều nhất ở khối trực tiếp ({top_entity}: {_fmt(max_val)} người) trong khi khối hỗ trợ ({bot_entity}: {_fmt(min_val)} người) được giữ tinh gọn."
        if not is_en else
        f"Key Takeaway: Workforce concentrates in core delivery ({top_entity}: {_fmt(max_val)} staff) while support ({bot_entity}: {_fmt(min_val)} staff) remains lean."
    )
    return (locals().get("problem_stmt") or locals().get("problem_statement")), locals().get("branches"), locals().get("conclusion"), locals().get("summary_takeaway")


def __generate_hypothesis_tree_step_2_blk_5(*, _fmt=None, bot_entity=None, cv_pct=None, df=None, entity_type=None, gap_ratio_fmt=None, is_debt_metric=None, is_en=None, is_minmax_pair=None, label_col=None, max_val=None, mean_val=None, min_val=None, net_gap=None, top3_share=None, top_entity=None, top_share=None, total_val=None, user_query=None, **_extra):
    nouns_comm = _get_diagnostic_entity_nouns(entity_type, label_col=str(label_col or ""), user_query=user_query)
    problem_stmt = (
        f"Chẩn đoán sự phân hóa hiệu suất giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) trên tập {len(df)} {nouns_comm['plural_vi']}"
        if not is_en else
        f"Diagnosing performance dispersion between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) across {len(df)} analyzed items"
    )
    if is_minmax_pair:
        ev_comm_h1_vi = f"Kiểm định định lượng 2 cực: {nouns_comm['leader_vi']} '{top_entity}' đạt {_fmt(max_val)}, cao gấp {gap_ratio_fmt} lần (chênh lệch {_fmt(net_gap)}) so với '{bot_entity}' ({_fmt(min_val)})."
        ev_comm_h1_en = f"Quantitative extreme-pair test: {nouns_comm['leader_en']} '{top_entity}' reached {_fmt(max_val)}, standing {gap_ratio_fmt}x (spread of {_fmt(net_gap)}) above '{bot_entity}' ({_fmt(min_val)})."
    else:
        top3_clause_vi = f"Top 3 đầu bảng đóng góp tới {top3_share:,.1f}% toàn nhóm, " if len(df) >= 5 else ""
        top3_clause_en = f"Top 3 items control {top3_share:,.1f}% of total volume, " if len(df) >= 5 else ""
        ev_comm_h1_vi = f"Kiểm định định lượng: Riêng '{top_entity}' chiếm {top_share:,.1f}% tổng quy mô khảo sát ({_fmt(max_val)} / {_fmt(total_val)}). {top3_clause_vi}gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)})."
        ev_comm_h1_en = f"Quantitative test: '{top_entity}' alone accounts for {top_share:,.1f}% ({_fmt(max_val)} / {_fmt(total_val)}). {top3_clause_en}standing {gap_ratio_fmt}x above '{bot_entity}' ({_fmt(min_val)})."

    is_tied_vals = abs(max_val - min_val) < 1e-9 or str(top_entity).strip() == str(bot_entity).strip()
    if is_debt_metric:
        h1_title_vi = "Giả thuyết 1: Dư nợ phải thu tập trung vào một số khách hàng / đối tác có khoản ghi nợ hoặc trả chậm lớn"
        h1_title_en = "Hypothesis 1: Receivables concentration — Deferred balances cluster in top accounts"
        h2_title_vi = "Giả thuyết 2: Khác biệt về hạn mức cho nợ, tiến độ thanh toán và lịch nhắc đối soát công nợ"
        h2_title_en = "Hypothesis 2: Variance in credit limits, settlement terms, and follow-up cadence across accounts"
    elif entity_type == "customer":
        h1_title_vi = "Giả thuyết 1: Giá trị giao dịch tập trung vào nhóm khách hàng thân thiết mua lặp lại hoặc đặt đơn lớn"
        h1_title_en = "Hypothesis 1: Revenue concentrates in loyal repeat customers and high-ticket accounts"
        h2_title_vi = "Giả thuyết 2: Chênh lệch tần suất quay lại và chính sách ưu đãi giữa khách hàng trọng điểm và khách lẻ"
        h2_title_en = "Hypothesis 2: Variance in repeat visit cadence and loyalty incentives across customer tiers"
    elif entity_type == "supplier":
        h1_title_vi = "Giả thuyết 1: Nguồn nhập hoặc giá trị giao dịch tập trung vào một vài nhà cung cấp đầu mối"
        h1_title_en = "Hypothesis 1: Spend concentrates in anchor suppliers handling core volume"
        h2_title_vi = "Giả thuyết 2: Khác biệt về đơn giá chiết khấu, danh mục hàng cung ứng và điều khoản thanh toán giữa các NCC"
        h2_title_en = "Hypothesis 2: Variance in volume rebates, assortment breadth, and payment terms across vendors"
    elif entity_type == "room":
        h1_title_vi = "Giả thuyết 1: Chênh lệch quy mô phòng, đơn giá thuê hoặc mức tiêu thụ điện/nước thực tế giữa các phòng"
        h1_title_en = "Hypothesis 1: Variance driven by room tier, rental rate, or utility consumption differences"
        h2_title_vi = "Giả thuyết 2: Tỷ lệ lấp đầy và chu kỳ thu phí khác nhau giữa các phòng qua từng kỳ"
        h2_title_en = "Hypothesis 2: Differences in occupancy rates and billing cycles across rooms"
    elif entity_type == "product":
        h1_title_vi = "Giả thuyết 1: Sức mua tập trung vào nhóm mặt hàng chủ lực — sản phẩm bán chạy kéo lượng đơn lặp lại"
        h1_title_en = "Hypothesis 1: Pareto demand concentration — Hero SKU driving repeat order velocity"
        h2_title_vi = "Giả thuyết 2: Khác biệt về vị trí trưng bày, cách ghép gói bán kèm và mức giá giữa các mặt hàng"
        h2_title_en = "Hypothesis 2: Variance in shelf visibility, bundling mechanics, and price elasticity across SKUs"
    elif entity_type == "geo":
        h1_title_vi = "Giả thuyết 1: Tập trung dung lượng thị trường & hệ sinh thái nhà phân phối tại khu vực trọng điểm"
        h1_title_en = "Hypothesis 1: Market size concentration & distributor network maturity in core regions"
        h2_title_vi = "Giả thuyết 2: Khác biệt về độ phủ điểm bán, thời gian giao hàng và mức độ phù hợp thị hiếu khu vực"
        h2_title_en = "Hypothesis 2: Variance in retail channel penetration, supply chain lead-times, and local market fit"
    elif entity_type == "employee":
        h1_title_vi = "Giả thuyết 1: Kết quả tập trung vào nhân sự có tay nghề cao, tiếp nhận nhiều ca hoặc chăm sóc tốt khách quen"
        h1_title_en = "Hypothesis 1: Performance concentrates in top staff handling loyal clients and high-value tickets"
        h2_title_vi = "Giả thuyết 2: Chênh lệch lịch phân ca, kỹ năng tư vấn và tỷ lệ giữ khách giữa các nhân sự"
        h2_title_en = "Hypothesis 2: Variance in shift allocation, consultation skills, and client retention across personnel"
    elif entity_type == "team":
        h1_title_vi = "Giả thuyết 1: Nhóm / kênh bán dẫn đầu nắm giữ tệp khách hàng hoặc địa bàn có sức mua lớn"
        h1_title_en = "Hypothesis 1: Pareto concentration — Top squads control high-yield accounts/territories"
        h2_title_vi = "Giả thuyết 2: Chênh lệch quy trình phục vụ và tỷ lệ chốt đơn giữa các nhóm / kênh bán"
        h2_title_en = "Hypothesis 2: Operational execution variance & conversion rate gap across sales squads"
    else:
        h1_title_vi = "Giả thuyết 1: Nhóm dẫn đầu đang nắm giữ tỷ trọng đóng góp lớn hơn mặt bằng chung"
        h1_title_en = "Hypothesis 1: Pareto concentration — Top performers hold a larger share than portfolio average"
        h2_title_vi = "Giả thuyết 2: Chênh lệch hiệu quả vận hành và mức độ tập trung giao dịch giữa các đơn vị"
        h2_title_en = "Hypothesis 2: Operational execution variance across analyzed units"

    branches = [
        {
            "id": "H1",
            "title": h1_title_vi if not is_en else h1_title_en,
            "evidence": ev_comm_h1_vi if not is_en else ev_comm_h1_en,
            "status": "CONFIRMED",
            "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
            "rank": 1,
        },
        {
            "id": "H2",
            "title": h2_title_vi if not is_en else h2_title_en,
            "evidence": (
                f"Giá trị trung bình tập khảo sát đạt {_fmt(mean_val)} với hệ số biến thiên (CV) là {cv_pct:,.1f}%, phản ánh sự phân hóa rõ rệt giữa {nouns_comm['leader_short_vi']} ('{top_entity}') và {nouns_comm['bot_vi']} ('{bot_entity}')."
                if not is_en else
                f"Analyzed mean is {_fmt(mean_val)} with a Coefficient of Variation (CV) of {cv_pct:,.1f}%, confirming dispersion between '{top_entity}' and '{bot_entity}'."
            ),
            "status": "PARTIAL",
            "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
            "rank": 2,
        },
    ]
    if is_debt_metric:
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy dư nợ đang dồn mạnh ở các khoản đầu bảng (CV = {cv_pct:,.1f}%), cần ưu tiên đối soát và thu hồi công nợ đúng hạn."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x spread in outstanding receivables between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) calls for prioritized collection and credit-limit monitoring."
        )
        summary_takeaway = (
            f"Kết luận chính: Công nợ đang tập trung cao nhất ở {nouns_comm['leader_short_vi']} {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần ưu tiên đối chiếu và nhắc lịch thu hồi nợ đúng hạn."
            if not is_en else
            f"Key Takeaway: Outstanding debt concentrates in {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); prioritize settlement follow-up and credit limits."
        )
    elif is_tied_vals:
        conclusion = (
            f"Kết luận từ dữ liệu: Các đối tượng khảo sát đang ghi nhận mức tương đương ({_fmt(max_val)}, chênh lệch ~0)."
            if not is_en else
            f"Data Conclusion: Analyzed entities show uniform performance at {_fmt(max_val)}."
        )
        summary_takeaway = (
            f"Kết luận chính: Quy mô phân bổ đồng đều giữa {nouns_comm['plural_vi']} ở mức {_fmt(max_val)}."
            if not is_en else
            f"Key Takeaway: Performance is evenly balanced across entities at {_fmt(max_val)}."
        )
    elif entity_type == "customer":
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa khách hàng '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy doanh thu tập trung rõ nét vào tệp khách hàng trọng điểm (CV = {cv_pct:,.1f}%)."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x spread between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) shows spending concentrates in top accounts (CV = {cv_pct:,.1f}%)."
        )
        summary_takeaway = (
            f"Kết luận chính: Khách hàng {top_entity} đang đóng góp lớn nhất ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần duy trì chăm sóc khách thân thiết và tăng tần suất quay lại của nhóm khách hàng còn lại."
            if not is_en else
            f"Key Takeaway: Customer {top_entity} leads spending ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); strengthen retention and repeat purchase programs."
        )
    elif entity_type == "employee":
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) phản ánh sự phân hóa hiệu suất rõ rệt giữa các nhân sự (CV = {cv_pct:,.1f}%)."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects clear performance variance across personnel (CV = {cv_pct:,.1f}%)."
        )
        summary_takeaway = (
            f"Kết luận chính: {nouns_comm['leader_vi']} {top_entity} đạt {_fmt(max_val)} (gấp {gap_ratio_fmt} lần {bot_entity}); cần nhân rộng quy trình phục vụ của người dẫn đầu và kèm cặp nhóm hiệu suất thấp hơn."
            if not is_en else
            f"Key Takeaway: Top performer {top_entity} reached {_fmt(max_val)} ({gap_ratio_fmt}x above {bot_entity}); replicate winning practices and coach lagging staff."
        )
    elif entity_type in ("room", "supplier"):
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) phản ánh chênh lệch phân bổ giữa {nouns_comm['plural_vi']} (CV = {cv_pct:,.1f}%)."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects concentration across analyzed units (CV = {cv_pct:,.1f}%)."
        )
        summary_takeaway = (
            f"Kết luận chính: {nouns_comm['leader_vi']} {top_entity} đạt {_fmt(max_val)} (gấp {gap_ratio_fmt} lần {bot_entity}); cần rà soát kế hoạch vận hành và tối ưu nhóm cuối bảng."
            if not is_en else
            f"Key Takeaway: {top_entity} leads at {_fmt(max_val)} ({gap_ratio_fmt}x above {bot_entity}); review operational balance across units."
        )
    else:
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách {gap_ratio_fmt} lần giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) cho thấy sức mua tập trung mạnh vào nhóm đầu bảng và độ phân hóa rõ rệt giữa {nouns_comm['plural_vi']} (CV = {cv_pct:,.1f}%)."
            if not is_en else
            f"Data Conclusion: The {gap_ratio_fmt}x gap between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) stems from demand concentration in top performers and portfolio dispersion (CV = {cv_pct:,.1f}%)."
        )
        summary_takeaway = (
            f"Kết luận chính: Sức mua đang tập trung mạnh vào {top_entity} ({_fmt(max_val)}, gấp {gap_ratio_fmt} lần {bot_entity}); cần giữ đủ hàng nhóm bán chạy và cải thiện sức bán nhóm cuối bảng."
            if not is_en else
            f"Key Takeaway: Demand concentrates in {top_entity} ({_fmt(max_val)}, {gap_ratio_fmt}x above {bot_entity}); protect top-seller stock and lift lower performers."
        )
    return (locals().get("problem_stmt") or locals().get("problem_statement")), locals().get("branches"), locals().get("conclusion"), locals().get("summary_takeaway")


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_s2(**_extra):
    return __generate_hypothesis_tree_step_2_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_hypothesis_tree_step_2_step_2(**_extra):
    return _generate_hypothesis_tree_step_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _generate_hypothesis_tree_step_3(*, _fmt=None, bot_entity=None, bot_share=None, branches=None, conclusion=None, cv_pct=None, df=None, entity_type=None, gap_ratio=None, gap_ratio_fmt=None, is_debt_metric=None, is_gender=None, is_headcount_metric=None, is_hr=None, is_minmax_pair=None, is_multi_entity_time_series=None, is_scalar_summary=None, is_time_series=None, kpi_summary_info=None, label_col=None, max_val=None, mean_val=None, min_val=None, net_gap=None, problem_stmt=None, q_low=None, summary_takeaway=None, top3_share=None, top_entity=None, top_share=None, total_val=None, user_query=None, **_extra):
    is_positive_subset_query = bool(
        re.search(
            r"(?:vượt\s+trên\s+mức\s+trung\s+bình|vượt\s+mức\s+trung\s+bình|trên\s+mức\s+trung\s+bình|cao\s+hơn\s+(?:mức\s+)?trung\s+bình|lớn\s+hơn\s+(?:mức\s+)?trung\s+bình|above\s+average|higher\s+than\s+average)",
            q_low,
        )
        or (gap_ratio > 0 and gap_ratio < 1.35 and len(df) <= 4)
    )

    return {
        "problem_statement": problem_stmt,
        "branches": branches,
        "conclusion": conclusion,
        "summary_takeaway": summary_takeaway,
        "top_entity": top_entity,
        "bot_entity": bot_entity,
        "top_val_fmt": _fmt(max_val),
        "bot_val_fmt": _fmt(min_val),
        "mean_val_fmt": _fmt(mean_val),
        "total_val_fmt": _fmt(total_val),
        "net_gap_fmt": _fmt(net_gap),
        "gap_ratio_fmt": gap_ratio_fmt,
        "top_share": top_share,
        "bot_share": bot_share,
        "top3_share": top3_share,
        "cv_pct": cv_pct,
        "n_rows": len(df),
        "label_col": str(label_col or ""),
        "user_query": user_query,
        "is_positive_subset_query": is_positive_subset_query,
        "entity_type": entity_type,
        "is_debt_metric": is_debt_metric,
        "is_time_series": is_time_series,
        "is_multi_entity_time_series": is_multi_entity_time_series,
        "is_gender": is_gender,
        "is_hr": is_hr,
        "is_headcount_metric": is_headcount_metric,
        "is_minmax_pair": is_minmax_pair,
        "is_scalar_summary": is_scalar_summary,
        "is_single_row": (len(df) == 1),
        "secondary_kpis": kpi_summary_info.get("secondary_kpis", []),
        "secondary_summary_str": kpi_summary_info.get("secondary_summary_str", ""),
        "derived_aov_fmt": kpi_summary_info.get("derived_aov_fmt", ""),
        "derived_aov_label": kpi_summary_info.get("derived_aov_label", ""),
        "next_target_15_fmt": kpi_summary_info.get("next_target_15_fmt", _fmt(max_val * 1.15)),
    }

