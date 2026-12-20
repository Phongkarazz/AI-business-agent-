from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def ____generate_data_grounded_hypotheses_step_3_blk_1_blk_1_s2(*, _format_insight_currency=None, bot_name=None, bot_v=None, cols_str=None, detected_ent=None, gap_vs_top=None, h1=None, h2=None, is_en=None, is_single_or_tied=None, k=None, name_col=None, q_low=None, scale_cmp_en=None, scale_cmp_vi=None, spread_diff=None, t_col=None, top_name=None, top_v=None, val_col=None, **_extra):
    if detected_ent == "geo":
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Market Scale & Local Purchasing Power**: Market **{top_name}** commands sales volume of {_format_insight_currency(top_v, val_col)}, driven by solid consumer demand and local purchasing power."
                h2 = f"• **Distribution Infrastructure**: Reflects active retail distribution partnerships and established regional logistics operations."
            else:
                h1 = f"• **Quy mô Thị trường & Sức mua Địa phương**: Thị trường **{top_name}** đạt quy mô doanh thu {_format_insight_currency(top_v, val_col)}, nhờ sức mua ổn định và sự đón nhận tích cực của người tiêu dùng bản địa."
                h2 = f"• **Độ Phủ Mạng lưới Phân phối & Hiệu quả Kênh**: Phản ánh năng lực khai thác của hệ thống phân phối và các chuỗi đối tác bán lẻ địa phương."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Market Scale & Local Purchasing Power**: Market **{top_name}** commands the leading sales output ({_format_insight_currency(top_v, val_col)}), driven by high per-capita purchasing power and strong consumer affinity for chocolate confectionery."
            h2 = f"• **Distribution Network & Market Penetration**: The {gap_vs_top:.1f}% variance against **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) stems from differences in local retail network maturity, import-export logistics lead times, and consumer taste preferences, highlighting significant market penetration headroom in **{bot_name}**."
        else:
            h1 = f"• **Quy mô Thị trường & Sức mua Địa phương**: Thị trường **{top_name}** giữ quy mô doanh thu dẫn đầu ({_format_insight_currency(top_v, val_col)}), nhờ sức mua bình quân đầu người cao và mức độ ưa chuộng sô-cô-la vượt trội của người tiêu dùng bản địa."
            h2 = f"• **Độ Phủ Mạng lưới Phân phối & Rào cản Thâm nhập**: Khoảng cách {gap_vs_top:.1f}% so với thị trường **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về độ bao phủ kênh bán lẻ hiện đại (Modern Trade), hạ tầng logistics chuỗi lạnh và khẩu vị tiêu dùng địa phương, mở ra dư địa mở rộng thị phần lớn tại **{bot_name}**."
        return (True, (f"{h1}\n\n{h2}"))
    elif detected_ent == "team":
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Sales Execution & Account Coverage**: Team **{top_name}** achieved {_format_insight_currency(top_v, val_col)}, driven by disciplined commercial execution and pipeline conversion."
                h2 = f"• **Territory Management**: Reflects focused account management and effective sales process discipline."
            else:
                h1 = f"• **Năng lực Bán hàng & Khai thác Địa bàn**: Đội ngũ **{top_name}** đạt doanh số {_format_insight_currency(top_v, val_col)}, khẳng định kỷ luật thực thi kinh doanh và khả năng bao phủ khách hàng hiệu quả."
                h2 = f"• **Quản trị Khách hàng & Kỷ luật Đội ngũ**: Phản ánh sự tập trung khai thác danh mục khách hàng trọng điểm và duy trì nhịp độ bán hàng ổn định."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Sales Execution & Account Coverage**: Team **{top_name}** commands the leading sales output ({_format_insight_currency(top_v, val_col)}), driven by high frontline conversion discipline and superior commercial execution."
            h2 = f"• **Territory Potential & Capability Dispersion**: The {gap_vs_top:.1f}% variance against **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) stems from uneven territory account density and tenure gaps, creating an immediate opportunity for best-practice replication."
        else:
            h1 = f"• **Năng lực Bán hàng & Khai thác Địa bàn**: Đội ngũ **{top_name}** đạt doanh số dẫn đầu ({_format_insight_currency(top_v, val_col)}), khẳng định kỷ luật thực thi kinh doanh vượt trội, kỹ năng chốt hợp đồng sắc bén và khả năng bao phủ khách hàng hiệu quả."
            h2 = f"• **Quy mô Thị trường & Dư địa Chuẩn hóa Năng lực**: Khoảng cách {gap_vs_top:.1f}% so với đội ngũ **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về tiềm năng khách hàng trên địa bàn phụ trách và độ đồng đều kinh nghiệm của nhân sự, mở ra cơ hội nhân rộng phương pháp từ đội ngũ dẫn đầu."
        return (True, (f"{h1}\n\n{h2}"))
    elif detected_ent == "employee":
        is_salesperson_query = any(k in cols_str for k in ["sales", "amount", "boxes", "doanh số", "doanh thu", "hộp"]) or any(k in q_low for k in ["doanh số", "doanh thu", "bán hàng", "sales", "hộp"])
        if is_salesperson_query:
            if is_single_or_tied:
                if is_en:
                    h1 = f"• **Consultative Selling & Deal Conversion**: Sales representative **{top_name}** achieved {_format_insight_currency(top_v, val_col)}, reflecting consultative selling skills and disciplined deal closing."
                    h2 = f"• **Role Impact & Client Relationship**: Reflects strong relationship management and high customer satisfaction."
                else:
                    h1 = f"• **Kỹ năng Bán hàng & Khai thác Khách hàng Trọng điểm**: Nhân sự **{top_name}** đạt doanh số {_format_insight_currency(top_v, val_col)}, thể hiện kỹ năng tư vấn giải pháp sắc bén và kỷ luật chốt đơn hàng hiệu quả."
                    h2 = f"• **Đóng góp Trọng yếu & Gắn kết Khách hàng**: Phản ánh sự tận tâm trong công tác chăm sóc đối tác và duy trì giá trị hợp đồng bền vững."
                return (True, (f"{h1}\n\n{h2}"))
            if is_en:
                h1 = f"• **Consultative Selling & High-Value Account Conversion**: Sales representative **{top_name}** leads performance ({_format_insight_currency(top_v, val_col)}), reflecting exceptional key-account management, consultative selling skills, and disciplined deal closing."
                h2 = f"• **Territory Density & Peer Coaching Opportunities**: The {gap_vs_top:.1f}% variance compared to sales representative **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) highlights differences in account portfolio maturity and sales tenure, creating a high-impact opportunity for peer coaching and best-practice sharing across the sales team."
            else:
                h1 = f"• **Kỹ năng Bán hàng & Khai thác Khách hàng Trọng điểm**: Nhân sự **{top_name}** đạt doanh số dẫn đầu ({_format_insight_currency(top_v, val_col)}), thể hiện kỹ năng tư vấn giải pháp sắc bén, khả năng duy trì quan hệ đối tác bền vững và kỷ luật chốt đơn hàng giá trị cao."
                h2 = f"• **Độ Chín Danh mục Khách hàng & Dư địa Kèm cặp Nội bộ**: Khoảng cách {gap_vs_top:.1f}% so với nhân sự **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân hóa về độ bao phủ tệp khách hàng tiềm năng và kinh nghiệm thực chiến, mở ra cơ hội đẩy mạnh chuyển giao kỹ năng và kèm cặp nội bộ (peer coaching) để nâng cao đồng đều năng suất đội ngũ."
        else:
            if is_single_or_tied:
                if is_en:
                    h1 = f"• **Individual Performance & Role Value**: Personnel **{top_name}** recorded at {_format_insight_currency(top_v, val_col)}, reflecting specialized capabilities and strategic role impact."
                    h2 = f"• **Progression Framework**: Compensation reflects experience maturity and established performance bands."
                else:
                    h1 = f"• **Hiệu quả Cá nhân & Đóng góp Chuyên môn**: Nhân sự **{top_name}** đạt mức {_format_insight_currency(top_v, val_col)}, thể hiện năng lực chuyên môn và đóng góp trọng yếu vào mục tiêu tổ chức."
                    h2 = f"• **Khung Lộ trình Đãi ngộ**: Mức thu nhập phản ánh sự phân tầng theo thâm niên và đóng vai trò đòn bẩy phát triển năng lực."
                return (True, (f"{h1}\n\n{h2}"))
            if is_en:
                h1 = f"• **Individual Performance & Role Value**: Personnel **{top_name}** achieves the highest benchmark ({_format_insight_currency(top_v, val_col)}), reflecting specialized capabilities and strategic role impact."
                h2 = f"• **Compensation Spread & Progression Incentive**: The variance compared to **{bot_name}** ({_format_insight_currency(bot_v, val_col)}, {gap_vs_top:.1f}% lower than leader) aligns with experience maturity and performance-driven progression bands."
            else:
                h1 = f"• **Hiệu quả Cá nhân & Đóng góp Chuyên môn**: Nhân sự **{top_name}** đạt mức cao nhất ({_format_insight_currency(top_v, val_col)}), thể hiện năng lực chuyên môn vượt trội và đóng góp trọng yếu vào mục tiêu tổ chức."
                h2 = f"• **Biên độ Phân hóa & Động lực Phát triển Nghề nghiệp**: Khoảng cách {gap_vs_top:.1f}% so với nhân sự **{bot_name}** ({_format_insight_currency(bot_v, val_col)}) phản ánh sự phân tầng theo mức độ thâm niên và đóng vai trò đòn bẩy tài chính tạo động lực phát triển năng lực cá nhân."
        return (True, (f"{h1}\n\n{h2}"))

    # 3E2. Doanh số / Sản lượng / Bán hàng (Sales Volume / Revenue / Boxes - KHÔNG PHẢI MARGIN)
    is_sales = any(k in cols_str for k in ["product", "sản phẩm", "amount", "revenue", "boxes", "quốc gia", "country", "rep"]) or any(k in q_low for k in ["sản phẩm", "chocolate", "doanh thu", "bán chạy", "sales"])
    if is_sales:
        ent_lbl_en = "Product" if detected_ent == "product" else ("Sales representative" if detected_ent == "employee" else ("Market" if detected_ent == "geo" else "Team"))
        ent_lbl_vi = "Sản phẩm" if detected_ent == "product" else ("Nhân sự" if detected_ent == "employee" else ("Thị trường" if detected_ent == "geo" else "Đội ngũ"))
        if is_single_or_tied:
            if is_en:
                h1 = f"• **Consumer Preference & Market Demand**: {ent_lbl_en} **{top_name}** generated {_format_insight_currency(top_v, val_col)}, proving healthy market demand and consumer adoption."
                h2 = f"• **Channel Execution**: Reflects solid shelf placement and consistent promotional execution across retail points."
            else:
                h1 = f"• **Thị hiếu Tiêu dùng & Sức Hút Thị trường**: {ent_lbl_vi} **{top_name}** đạt quy mô tiêu thụ {_format_insight_currency(top_v, val_col)}, chứng minh sự ưa chuộng và đón nhận tích cực từ thị trường."
                h2 = f"• **Độ Phủ Phân phối & Hiệu quả Kênh**: Phản ánh sự bao phủ tốt trên các điểm bán và chính sách thương mại hiệu quả."
            return (True, (f"{h1}\n\n{h2}"))
        if is_en:
            h1 = f"• **Consumer Preference & Market Demand**: {ent_lbl_en} **{top_name}** commands the leading sales volume ({_format_insight_currency(top_v, val_col)}), proving superior consumer adoption and strong frontline retail pull."
            h2 = f"• **Distribution Penetration & Channel Variance**: Standing {gap_vs_top:.1f}% lower than market leader reflects varying channel distribution intensity, highlighting an opportunity to expand into secondary retail touchpoints."
        else:
            h1 = f"• **Thị hiếu Tiêu dùng & Sức Hút Thị trường**: {ent_lbl_vi} **{top_name}** đạt quy mô tiêu thụ dẫn đầu ({_format_insight_currency(top_v, val_col)}), chứng minh sức hút mạnh mẽ và mức độ chấp nhận cao của người tiêu dùng đối với dòng sản phẩm này."
            h2 = f"• **Độ Phủ Phân phối & Tiềm năng Kênh Thứ cấp**: Mức chênh lệch {gap_vs_top:.1f}% so với đơn vị dẫn đầu phản ánh độ thâm nhập kênh phân phối chưa đồng đều, mở ra dư địa thúc đẩy độ phủ tại các đại lý và điểm bán lẻ thứ cấp."
        return (True, (f"{h1}\n\n{h2}"))

    # 3F. General Ranking
    is_time_e = (
        detected_ent == "time_series"
        or (t_col and (name_col == t_col or any(k in str(name_col).lower() for k in ["year", "năm", "month", "tháng", "quarter", "quý", "date", "ngày", "kỳ"])))
        or any(k in str(top_name).lower() for k in ["năm", "tháng", "quý"])
        or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
        or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
    )
    if is_time_e:
        is_yr = (
            any(k in str(name_col).lower() for k in ["year", "năm"])
            or any(k in str(top_name).lower() for k in ["năm"])
            or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
            or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
        )
        is_mo = any(k in str(name_col).lower() for k in ["month", "tháng"]) or any(k in str(top_name).lower() for k in ["tháng"])
        is_qt = any(k in str(name_col).lower() for k in ["quarter", "quý"]) or any(k in str(top_name).lower() for k in ["quý"])
        ent_pfx_en = "Year" if is_yr else ("Month" if is_mo else ("Quarter" if is_qt else "Period"))
        ent_pfx_vi = "Năm" if is_yr else ("Tháng" if is_mo else ("Quý" if is_qt else "Giai đoạn"))
    else:
        _pfx_map = {
            "employee": ("Nhân sự", "Sales representative"),
            "customer": ("Khách hàng", "Customer"),
            "supplier": ("Nhà cung cấp", "Supplier"),
            "room": ("Phòng", "Room"),
            "product": ("Sản phẩm", "Product"),
            "geo": ("Thị trường", "Market"),
            "team": ("Đội ngũ", "Team"),
            "department": ("Phòng ban", "Department"),
            "title": ("Chức danh", "Job Title"),
        }
        ent_pfx_vi, ent_pfx_en = _pfx_map.get(detected_ent, ("Đơn vị", "Unit"))

    top_disp_en = f"{ent_pfx_en} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_en.lower()) else f"**{top_name}**"
    top_disp_vi = f"{ent_pfx_vi} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_vi.lower()) else f"**{top_name}**"
    bot_disp_en = f"{ent_pfx_en} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_en.lower()) else f"**{bot_name}**"
    bot_disp_vi = f"{ent_pfx_vi} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_vi.lower()) else f"**{bot_name}**"

    if is_single_or_tied:
        if is_en:
            h1 = f"• **Operational Focus & Capacity**: {top_disp_en} recorded {_format_insight_currency(top_v, val_col)}, demonstrating dedicated execution capacity." if not is_time_e else f"• **Period Benchmark**: {top_disp_en} recorded {_format_insight_currency(top_v, val_col)}, establishing operational baseline scale."
            h2 = f"• **Governance & Alignment**: Reflects aligned operating plans and consistent resource dedication."
        else:
            h1 = f"• **Trọng tâm Vận hành & Năng lực Thực thi**: {top_disp_vi} đạt mức {_format_insight_currency(top_v, val_col)}, phản ánh năng lực vận hành và sự tập trung nguồn lực hiệu quả." if not is_time_e else f"• **Điểm Chuẩn Thời gian**: {top_disp_vi} đạt mức {_format_insight_currency(top_v, val_col)}, thiết lập đường cơ sở quy mô ổn định."
            h2 = f"• **Kế hoạch Quản trị & Định hướng Vận hành**: Thể hiện sự nhất quán trong việc thực thi các mục tiêu đã đề ra theo kế hoạch."
        return (True, (f"{h1}\n\n{h2}"))
    if is_en:
        lead_h1 = "Peak Timeline & Historical Capacity" if is_time_e else "Operational Leadership & Execution Focus"
        lead_desc = "demonstrating peak operational scale across recorded periods." if is_time_e else "demonstrating superior operational capacity and resource dedication."
        h1 = f"• **{lead_h1}**: {top_disp_en} achieves the highest benchmark ({_format_insight_currency(top_v, val_col)}), {lead_desc}"
        h2 = f"• **Period Variance & Trajectory Gap**: Leading {bot_disp_en.lower()} ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) highlights cyclical dynamics and expansion capacity over the timeline." if is_time_e else f"• **Performance Variance & Optimization Window**: Leading {bot_disp_en.lower()} ({_format_insight_currency(bot_v, val_col)}) by {_format_insight_currency(spread_diff, val_col)} ({scale_cmp_en} baseline) highlights an operational optimization window to narrow performance dispersion."
    else:
        lead_h1 = "Thời điểm Đạt đỉnh & Quy mô Kỷ lục" if is_time_e else "Vị thế Dẫn đầu & Hiệu quả Thực thi"
        lead_desc = "phản ánh quy mô vận hành đỉnh cao toàn chu kỳ." if is_time_e else "phản ánh năng lực vận hành vượt trội và sự tập trung nguồn lực mạnh mẽ."
        h1 = f"• **{lead_h1}**: {top_disp_vi} đạt mức cao nhất ({_format_insight_currency(top_v, val_col)}), {lead_desc}"
        h2 = f"• **Biên độ Biến động & Chu kỳ Tăng trưởng**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa {top_disp_vi} và {bot_disp_vi} ({_format_insight_currency(bot_v, val_col)}, quy mô đỉnh cao {scale_cmp_vi}) phản ánh tính chu kỳ và xu hướng mở rộng quy mô qua các thời kỳ." if is_time_e else f"• **Biên độ Phân hóa & Tiềm năng Tối ưu**: Khoảng cách chênh lệch {_format_insight_currency(spread_diff, val_col)} giữa {top_disp_vi} và {bot_disp_vi} ({_format_insight_currency(bot_v, val_col)}, quy mô dẫn đầu {scale_cmp_vi}) mở ra cơ hội chuẩn hóa quy trình và thu hẹp khoảng cách hiệu quả."
    return (True, (f"{h1}\n\n{h2}"))


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_s2(**_extra):
    return __generate_data_grounded_hypotheses_step_3_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_step_2(**_extra):
    return _generate_data_grounded_hypotheses_step_4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _generate_data_grounded_hypotheses_step_4(*, is_en=None, **_extra):
    if is_en:
        return (
            "• **Operational Allocation**: Performance figures reflect approved resource plans and current organizational capacity.\n\n"
            "• **Target Alignment**: Departmental outcomes align closely with mid-term strategic governance priorities."
        )
    return (
        "• **Định biên Vận hành & Phân bổ Nguồn lực**: Số liệu phản ánh sự phân bố hiện tại phù hợp với kế hoạch nhân sự và ngân sách đã được phê duyệt.\n\n"
        "• **Cân đối Nhu cầu & Định hướng Phát triển**: Kết quả cho thấy sự tập trung vào các mục tiêu then chốt trong giai đoạn vận hành."
    )

