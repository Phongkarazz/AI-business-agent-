from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def split_insight_sections(markdown_text: str, df: pd.DataFrame = None, user_query: str = "", is_en: bool = False) -> dict[str, str]:
    """Bóc tách nội dung insight thành 3 phần riêng biệt để hiển thị dạng 3 Card UI chuyên nghiệp."""
    q_low = (user_query or "").lower()
    cols_low_check = " ".join(str(c).lower() for c in df.columns) if (df is not None and not df.empty) else ""
    is_specialized_df = any(
        k in cols_low_check
        for k in [
            "tb tháng 6t", "tỷ lệ cải thiện", "chuỗi tháng tăng liên tiếp", "số tháng tăng liên tiếp",
            "ngày mở bán đầu tiên", "trạng thái ra mắt", "biên độ chênh lệch", "biên độ thay đổi",
            "tháng cao nhất", "tháng thấp nhất", "doanh thu tb/tháng", "tỷ lệ biến động",
            "các tháng tăng liên tục", "tổng tăng trưởng chuỗi", "doanh số 6t", "doanh số tb tháng h1"
        ]
    ) or any(
        k in q_low
        for k in ["biên độ thay đổi", "biên độ biến động", "dao động doanh thu", "tăng liên tiếp", "tăng liên tục", "tăng trưởng liên tục"]
    )
    is_commercial = any(k in cols_low_check for k in ["product", "sản phẩm", "amount", "sales", "doanh thu", "doanh số", "boxes", "hộp", "khách hàng", "customer"])
    has_hr_hallucination = is_commercial and any(k in (markdown_text or "").lower() for k in [
        "nhân sự", "giữ chân", "thâm niên", "môi trường làm việc", "năm công tác", "lương bổng"
    ])
    if not markdown_text or is_specialized_df or has_hr_hallucination:
        # Nếu không có text (chạy Ollama cục bộ hoặc fallback) hoặc thuộc nhóm bảng kiểm toán chuyên sâu, tự động sinh đầy đủ 3 phần từ dữ liệu thực tế bám sát câu hỏi
        part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else ""
        part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else ""
        part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query) if (df is not None and not df.empty) else ""
        return {
            "anomaly": escape_markdown_currency_symbols(part_21),
            "hypothesis": escape_markdown_currency_symbols(part_22),
            "action_plan": escape_markdown_currency_symbols(part_23),
        }

    cleaned = sanitize_insight_markdown(markdown_text)

    # Tìm vị trí các header
    m21 = re.search(r"### 2\.1\.\s*(?:🚨\s*)?[^\n]*\n?", cleaned)
    m22 = re.search(r"### 2\.2\.\s*(?:🔍\s*)?[^\n]*\n?", cleaned)
    m23 = re.search(r"### 2\.3\.\s*(?:🎯\s*)?[^\n]*\n?", cleaned)

    idx21 = m21.start() if m21 else -1
    idx22 = m22.start() if m22 else -1
    idx23 = m23.start() if m23 else -1

    part_21 = ""
    part_22 = ""
    part_23 = ""

    if idx21 != -1:
        end21 = idx22 if idx22 != -1 else (idx23 if idx23 != -1 else len(cleaned))
        part_21 = cleaned[m21.end():end21].strip()

    if idx22 != -1:
        end22 = idx23 if idx23 != -1 else len(cleaned)
        part_22 = cleaned[m22.end():end22].strip()

    if idx23 != -1:
        part_23 = cleaned[m23.end():].strip()

    # 1. Làm sạch mục Phát hiện Bất thường & Xu hướng (part_21)
    noise_keywords = [
        "hiểu lý", "hiệu quả:", "một số thực tế", "nhà hàng", "đặt đơn hàng trực tuyến",
        "đặt hàng trực tuyến", "marketing nội hàng", "giảm chi phí vận hành", "bảo vệ khách hàng", "bán vé",
        "use ai", "machine learning", "tối ưuuize", "giảm giá sản phẩm",
        "thuật ngữ", "dịch không phù hợp", "chỉ số tham khảo", "tiếng anh", "nếu chúng ta tiếp tục",
        "bàn giao", "giả sử là", "tác dụng chính", "khắc chế", "stability", "производ", "trajectory", "fluctuate",
        "avgsalary", "averagesalary", "employee salary overview", "change from prev period", "difference from mean",
        "rank 1:", "difference from", "prev period", "from mean"
    ]

    def is_noise(text_line: str) -> bool:
        low = text_line.lower()
        return any(k in low for k in noise_keywords)

    def is_english_line(text_line: str) -> bool:
        """Kiểm tra nếu dòng văn bản chứa nhiều từ tiếng Anh (khi ngôn ngữ yêu cầu là tiếng Việt)."""
        english_indicators = [
            "department", "sales department", "finance department", "employee benefits",
            "is growing", "difference from", "change from", "average salary", "rank ",
            "out of", "with experience", "risk management", "financial planning",
            "market research", "accounting", "actively adapting", "growing steadily"
        ]
        low = text_line.lower()
        if any(ind in low for ind in english_indicators):
            return True
        words = low.split()
        if len(words) >= 4:
            common_en = {"is", "are", "the", "and", "in", "of", "to", "with", "for", "from", "by", "has", "have", "that"}
            en_matches = sum(1 for w in words if w in common_en)
            if en_matches >= 2:
                return True
        return False

    if part_21:
        lines_21 = [l.strip() for l in part_21.split("\n") if l.strip()]
        cleaned_21 = []
        for l in lines_21:
            if l.startswith("#") or "##" in l:
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if is_noise(clean_check) or is_english_line(clean_check):
                continue
            # Loại bỏ các subheader gây lặp lại "Nguyên nhân tiềm năng" ở Thẻ 1
            if re.search(r"^(?:kỹ thuật\s*&\s*)?nguyên nhân(?:\s*tiềm năng)?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^xu hướng(?:\s*chính)?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:phát hiện bất thường|xu hướng chính|bất thường & xu hướng)", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các dòng đọc vẹt thống kê Min/Max/Mean/Median/Bản ghi
            if re.search(r"tổng\s*(?:thống\s*kê|kết|hợp)?\s*dữ\s*liệu.*(?:mean|median|min|max|bản\s*ghi)", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:hai|các|những)?\s*điểm\s*bất\s*thường\s*(?:nhất)?\s*đã\s*được\s*(?:nhận\s*thấy|phát\s*hiện):?$", clean_check, re.IGNORECASE):
                continue
            if re.search(r"^(?:\d+[\.\)]\s*)?điểm\s+(?:thấp nhất|cao nhất|trung bình|trung vị)\s*\([A-Za-z]+\)\s*:\s*[\d,\.]+\s*-\s*không có dấu hiệu bất thường", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các dòng rời rạc giá trị nhỏ nhất / doanh thu thấp nhất
            if re.search(r"^(?:đơn giá thấp nhất|giá trị nhỏ nhất|doanh thu thấp nhất)\s*:\s*[\d,\.]+", clean_check, re.IGNORECASE):
                continue
            # Làm sạch tiền tố giả thuyết thừa nếu có
            l = re.sub(r"^[•\-\*]?\s*(?:Giả thuyết \d+:?\s*)+", "• ", l)
            if not l.startswith("•"):
                l = "• " + l
            if ":" in l:
                prefix, rest = l.split(":", 1)
                tag = prefix.lstrip("•-* ").strip().replace("**", "")
                body = rest.strip()
                if tag and body and len(tag) <= 150 and len(tag.split()) <= 25:
                    l = f"• **{tag}**: {body}"
            cleaned_21.append(l)
        part_21 = "\n\n".join(cleaned_21)

    # Nếu part_21 rỗng hoặc bị lọc hết rác -> tự động tính toán số liệu thực tế từ DataFrame
    if (not part_21 or len([l for l in part_21.split("\n") if l.strip()]) < 2) and df is not None and not df.empty:
        part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)

    # 2. Làm sạch mục Giả thuyết & Nguyên nhân (part_22)
    if part_22:
        lines_22 = [l.strip() for l in part_22.split("\n") if l.strip()]
        cleaned_22 = []
        for l in lines_22:
            if l.startswith("#") or "##" in l:
                continue
            if re.search(r"^###?\s*2\.2", l, re.IGNORECASE):
                continue
            if is_noise(l) or is_english_line(l):
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if re.search(r"^(?:giả thuyết|nguyên nhân|nguyên nhân tiềm năng)", clean_check, re.IGNORECASE):
                continue
            # Loại bỏ các nhãn ưu tiên rò rỉ vào Card 2
            if re.search(r"\[ưu\s*tiên\s*(?:cao|trung\s*bình|thấp)\]", l, re.IGNORECASE) or any(c in l for c in ["🔴", "🟡", "🟢"]):
                continue
            # Loại bỏ câu tiếng Anh lai tạp hoặc từ bịa đặt
            if re.search(r"\b(?:between|maintained|trajectory|fluctuate|consistent|trajectory)\b", l, re.IGNORECASE):
                continue
            if "kinh thuần" in l.lower() or "mùa thu mới" in l.lower():
                continue

            # Làm sạch triệt để các tiền tố lặp: Giả thuyết 1: Giả thuyết:, Nguyên nhân: Hiểu lý:
            l = re.sub(r"^[•\-\*]?\s*(?:Giả thuyết \d+:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*(?:Nguyên nhân:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*(?:Hiểu lý:?\s*)+", "• ", l)
            l = re.sub(r"^[•\-\*]?\s*Giả thuyết:?\s*", "• ", l)
            l = re.sub(r"^•\s*-\s*", "• ", l)
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            # Loại bỏ các tiêu đề mồ côi (chỉ có tiêu đề không có nội dung phân tích)
            if clean_check.endswith(":") or len(clean_check) < 25 or (len(clean_check) < 35 and ":" not in clean_check):
                continue
            if not l.startswith("•"):
                l = "• " + l
            if ":" in l:
                prefix, rest = l.split(":", 1)
                tag = prefix.lstrip("•-* ").strip().replace("**", "")
                body = rest.strip()
                if tag and body and len(tag) <= 150 and len(tag.split()) <= 25:
                    l = f"• **{tag}**: {body}"
            cleaned_22.append(l)
        part_22 = "\n\n".join(cleaned_22)

    # Nếu part_22 rỗng do bị lọc hết rác/tiếng Anh -> tạo 2 giả thuyết executive bám sát dữ liệu thực tế và yêu cầu câu hỏi
    if not part_22 or len([l for l in part_22.split("\n") if l.strip()]) < 2:
        part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    # 3. Đảm bảo mục Kế hoạch Hành động (part_23) luôn có đủ 3 ý: Cao 🔴, Trung bình 🟡, Thấp 🟢
    if part_23:
        lines_23 = [l.strip() for l in part_23.split("\n") if l.strip()]
        cleaned_23 = []
        for l in lines_23:
            if l.startswith("#") or "##" in l:
                continue
            if is_noise(l):
                continue
            clean_check = l.replace("**", "").replace("*", "").strip("•-* :")
            if re.search(r"^(?:đề xuất|hành động|kế hoạch hành động|action plan)", clean_check, re.IGNORECASE):
                continue
            # Dọn sạch các icon cũ, nhãn cũ và dấu gạch ở đầu câu để định dạng chuẩn
            clean_body = re.sub(r"^[•\-\*]?\s*(?:\*\*)?\s*[🔴🟡🟢]?\s*(?:\*\*)?\s*", "", l).strip()
            # Bóc sạch mọi nhãn trong ngoặc vuông (kể cả lặp lại nhiều lần hoặc lồng nhau như [Cấp Bách...]: [Cấp Bách...]:)
            while re.match(r"^(?:\*\*)?\[[^\]]+\](?:\*\*)?:?\s*", clean_body):
                clean_body = re.sub(r"^(?:\*\*)?\[[^\]]+\](?:\*\*)?:?\s*", "", clean_body).strip()
            clean_body = re.sub(r"^\[?(?:Ưu\s*tiên\s*(?:Cao|Trung\s*bình|Thấp)|High\s*Priority|Medium\s*Priority|Low\s*Priority)[^\]:]*\]?:?\s*", "", clean_body, flags=re.IGNORECASE).strip()
            clean_body = clean_body.lstrip("•-* :").strip()
            clean_body = clean_body.replace("**", "").strip()
            clean_body = repair_truncated_text(clean_body, is_en=is_en)

            clean_low = l.lower()
            if "duy trì ổn định" in clean_low or "bình đẳng tuyệt đối" in clean_low or "maintain stability" in clean_low or "tôn vinh" in clean_low or "ổn định" in clean_low and ("0 - 30" in clean_low or "0-30" in clean_low):
                l = f"• **[{'Maintain Stability / 0-30 Days' if is_en else 'Duy Trì Ổn Định / 0 - 30 Ngày'}]**: {clean_body}"
            elif "theo dõi định kỳ" in clean_low or "theo dõi" in clean_low or "routine monitoring" in clean_low:
                l = f"• **[{'Routine Monitoring / 0-30 Days' if is_en else 'Theo Dõi Định Kỳ / 0 - 30 Ngày'}]**: {clean_body}"
            elif "ưu tiên cao" in clean_low or "cấp bách" in clean_low or "thực hiện ngay" in clean_low or "can thiệp ngay" in clean_low or "high priority" in clean_low or "immediate" in clean_low:
                if any(c in clean_body for c in ["🟡", "🟢"]) or len(clean_body) < 15:
                    clean_body = "Rà soát chính sách đãi ngộ và kiểm soát tức thời các điểm bất thường vận hành." if not is_en else "Review compensation policy and manage operational anomalies immediately."
                l = f"• **[{'High Priority - Immediate / 0-30 Days' if is_en else 'Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày'}]**: {clean_body}"
            elif "ưu tiên trung bình" in clean_low or "trung hạn" in clean_low or "quý tiếp theo" in clean_low or "1 - 3 quý" in clean_low or "1-3 quarters" in clean_low or "medium priority" in clean_low or "tactical" in clean_low or "giám sát" in clean_low or "rà soát nội bộ" in clean_low:
                if any(c in clean_body for c in ["🔴", "🟢"]) or len(clean_body) < 15:
                    clean_body = "Tối ưu hóa quy trình phân bổ nguồn lực và chuẩn hóa định mức ngân sách theo thực tế." if not is_en else "Optimize resource allocation workflows and standardize baseline budgets."
                l = f"• **[{'Medium Priority - Tactical / Next 1-3 Quarters' if is_en else 'Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới'}]**: {clean_body}"
            elif "ưu tiên thấp" in clean_low or "dài hạn" in clean_low or "chiến lược" in clean_low or "1 - 3 năm" in clean_low or "1-3 years" in clean_low or "low priority" in clean_low or "long-term" in clean_low or "bền vững" in clean_low:
                if any(c in clean_body for c in ["🔴", "🟡"]) or len(clean_body) < 15:
                    clean_body = "Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn." if not is_en else "Overhaul total rewards framework and strengthen long-term competitiveness."
                l = f"• **[{'Low Priority / Long-term Strategy / 1-3 Years' if is_en else 'Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm'}]**: {clean_body}"
            elif not l.startswith("•"):
                l = f"• {l}"

            # Sửa câu bị cụt lửng ở đuôi
            l = repair_truncated_text(l, is_en=is_en)
            cleaned_23.append(l)

        # Luôn đảm bảo đúng 3 gạch đầu dòng chuẩn mực theo 3 cấp độ thời gian mà không bị ghi đè lẫn nhau
        if len(cleaned_23) >= 2:
            tier1_match = next((l for l in cleaned_23 if any(tag in l for tag in ["0 - 30 Ngày", "0-30 Days", "Cấp Bách", "Duy Trì Ổn Định", "Theo Dõi", "High Priority", "Maintain Stability", "Routine Monitoring"])), None)
            tier2_match = next((l for l in cleaned_23 if any(tag in l for tag in ["1 - 3 Quý", "1-3 Quarters", "Trung Hạn", "Medium Priority", "Tactical"])), None)
            tier3_match = next((l for l in cleaned_23 if any(tag in l for tag in ["1 - 3 Năm", "1-3 Years", "Dài Hạn", "Low Priority", "Long-term", "Chiến Lược Bền Vững"])), None)

            def_tier1 = "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát chính sách đãi ngộ và kiểm soát tức thời các điểm bất thường vận hành." if not is_en else "• **[High Priority - Immediate / 0-30 Days]**: Review compensation policy and manage operational anomalies immediately."
            def_tier2 = "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tối ưu hóa quy trình phân bổ nguồn lực và chuẩn hóa định mức ngân sách theo thực tế." if not is_en else "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Optimize resource allocation workflows and standardize baseline budgets."
            def_tier3 = "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn." if not is_en else "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Overhaul total rewards framework and strengthen long-term competitiveness."

            tier1 = tier1_match or cleaned_23[0] or def_tier1
            tier2 = tier2_match or (cleaned_23[1] if len(cleaned_23) > 1 and cleaned_23[1] != tier1 else def_tier2)
            tier3 = tier3_match or (cleaned_23[2] if len(cleaned_23) > 2 and cleaned_23[2] not in (tier1, tier2) else def_tier3)
            part_23 = f"{tier1}\n\n{tier2}\n\n{tier3}"
        elif df is not None and not df.empty:
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    if not part_23 and df is not None and not df.empty:
        part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # Kiểm soát kỷ luật phân loại đối tượng (Entity Context Rule & Seasonality Rule):
    cols_str = " ".join(str(c).lower() for c in df.columns) if (df is not None and not df.empty) else ""
    t_col = find_time_column(df) if (df is not None and not df.empty) else None
    if t_col and any(k in str(t_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"]):
        t_col = None
    is_time_series = (
        (t_col is not None or any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý"]))
        and not any(k in q_low for k in ["dưới 3 năm", "thâm niên", "tenure", "5%"])
    )
    entity_type = detect_analysis_entity_type(df, user_query=user_query) if (df is not None and not df.empty) else ("time_series" if is_time_series else None)
    if entity_type == "geo":
        # 1. Regex sửa đổi nhầm lẫn danh xưng: 'đội ngũ New Zealand' -> 'thị trường New Zealand'
        geo_fix_regex = r"(?i)\b(?:đội ngũ|nhóm|team|squad|group)\s+(New Zealand|USA|Canada|India|UK|Australia|Ấn Độ|Mỹ|Vương quốc Anh|Úc)\b"
        part_21 = re.sub(geo_fix_regex, r"thị trường \1", part_21)
        part_22 = re.sub(geo_fix_regex, r"thị trường \1", part_22)
        part_23 = re.sub(geo_fix_regex, r"thị trường \1", part_23)

        # 2. Rà soát từ cấm cho Thị trường / Quốc gia: TUYỆT ĐỐI KHÔNG dùng hoa hồng, thưởng nóng, incentive, coaching, chốt hợp đồng, thi đua, xả hàng
        geo_forbidden_terms = [
            "hoa hồng", "thưởng nóng", "incentive", "chốt hợp đồng", "chốt sales", "kỹ năng chốt",
            "đào tạo kỹ năng", "coaching", "sales contest", "thi đua", "xả hàng", "hết hạn sử dụng",
            "salesperson", "chia sẻ best-practice", "best-practice sharing", "kỷ luật bán hàng"
        ]
        if any(term in part_23.lower() for term in geo_forbidden_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

        geo_hypo_forbidden = ["kỹ năng chốt", "chốt hợp đồng", "chốt sales", "kỷ luật bán hàng của đội ngũ", "kỷ luật thực thi kinh doanh"]
        if any(term in part_22.lower() for term in geo_hypo_forbidden):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)

    elif entity_type in ["team", "employee", "department", "title", "gender"]:
        # TUYỆT ĐỐI KHÔNG dùng từ "xả hàng", "hết hạn sử dụng", "combo", "bao bì", "sáp nhập", "chu kỳ bán hàng" khi đối tượng là Đội ngũ/Nhân sự/Phòng ban
        forbidden_terms = [
            "xả hàng", "hạn sử dụng", "hết hạn", "combo", "đóng gói ưu đãi", "bao bì", "hàng tồn kho", 
            "vòng quay tồn kho", "vòng quay hàng tồn kho", "stock clearance", "expiration date", "shelf life",
            "chu kỳ bán hàng/hoạt động", "sáp nhập các đơn vị lớn", "giai đoạn 2.8",
            "thấp hơn 100.0%", "100.0% lower"
        ]
        if entity_type in ["department", "title", "gender"]:
            forbidden_terms.extend([
                "lực lượng bán hàng", "đào tạo kỹ năng bán hàng", "chỉ tiêu doanh số", "đại diện kinh doanh",
                "kịch bản chốt đơn", "cơ cấu sku", "đơn hàng bị tắc", "nhân viên/đội"
            ])
        if any(term in part_23.lower() for term in forbidden_terms):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)
        if any(term in part_22.lower() for term in ["sáp nhập các đơn vị lớn", "chu kỳ bán hàng", "giai đoạn 2.8", "hoặc vị trí dẫn đầu", "hoặc đơn vị dẫn đầu", "thấp hơn 100.0%", "100.0% lower", "tệp khách hàng/danh mục chủ lực"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
        if any(term in part_21.lower() for term in ["giai đoạn 2.8", "thời điểm đạt đỉnh: giai đoạn", "thấp hơn 100.0%", "100.0% lower", "quy mô trung vị toàn bảng"]):
            part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)

    elif entity_type == "time_series" or is_time_series:
        # 1. Làm sạch nhãn tháng/thời gian thô như "Điểm '3.0'", "Giai đoạn 3", "(8)", "(9)", v.v.
        def clean_time_labels(text: str) -> str:
            if not text:
                return text
            text = re.sub(r"(?i)\bĐiểm\s*['\"]?(\d{1,2})(?:\.0)?['\"]?\b", r"Tháng \1", text)
            text = re.sub(r"(?i)\bGiai đoạn\s+([1-9]|1[0-2])\b", r"Tháng \1", text)
            text = re.sub(r"(?<=\s)\(([1-9]|1[0-2])\)", r"(Tháng \1)", text)
            text = re.sub(r"\b([1-9]|1[0-2])\.0\b", r"\1", text)
            text = re.sub(r"(?i)\bGiai đoạn\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
            text = re.sub(r"(?i)\b(?:nhóm|đơn vị|nhân sự|phòng ban)\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"Năm \1", text)
            text = re.sub(r"(?i)\b(?:nhóm|đơn vị)\s+dẫn\s+đầu\s+(\*?\*?(?:19\d\d|20\d\d)\*?\*?)\b", r"năm dẫn đầu \1", text)
            return text

        part_21 = clean_time_labels(part_21)
        part_22 = clean_time_labels(part_22)
        part_23 = clean_time_labels(part_23)

        # 2. Rà soát từ cấm phi thời gian (gọi năm/tháng/quý là "đơn vị", "nhóm dẫn đầu", "mũi nhọn dẫn đầu", "kèm cặp", "phòng ban")
        ts_forbidden = [
            "đơn vị dẫn đầu", "nhóm dẫn đầu", "mũi nhọn dẫn đầu", "các đơn vị", "từng đơn vị",
            "đơn vị thấp nhất", "đơn vị cuối bảng", "kèm cặp", "chốt đơn", "trưởng bộ phận",
            "sáp nhập các đơn vị", "tổ chức đối thoại với các đơn vị"
        ]
        if df is not None and not df.empty:
            if any(term in part_21.lower() for term in ts_forbidden):
                part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)
            if any(term in part_22.lower() for term in ts_forbidden):
                part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
            if any(term in part_23.lower() for term in ts_forbidden):
                part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # Nếu bất kỳ phần nào trong cache cũ vẫn còn chứa cụm "(hoặc vị trí dẫn đầu...)", "thấp hơn 100.0%", hoặc lỗi nhận nhầm cột số làm tên nhân sự (VD: "Nhân sự 144114") và có DataFrame, tái tạo lại theo chuẩn mới
    if df is not None and not df.empty:
        has_num_emp_bug_21 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_21))
        has_num_emp_bug_22 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_22))
        has_num_emp_bug_23 = bool(re.search(r"(?i)\b(?:nhân sự|nhóm|đơn vị)\s+\*?\*?\d{3,}\b", part_23))
        if has_num_emp_bug_22 or any(k in part_22.lower() for k in ["hoặc vị trí dẫn đầu", "hoặc đơn vị dẫn đầu", "biên độ thấp hơn 100"]):
            part_22 = generate_data_grounded_hypotheses(df, user_query=user_query, is_en=is_en)
        if has_num_emp_bug_21 or any(k in part_21.lower() for k in ["thấp hơn 100.0%", "100.0% lower"]):
            part_21 = generate_data_grounded_anomaly(df, user_query=user_query, is_en=is_en)
        if has_num_emp_bug_23 or any(k in part_23.lower() for k in ["thấp hơn 100.0%", "100.0% lower"]):
            part_23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # 4. Hậu xử lý chuẩn hóa CFO, loại bỏ hoàn toàn các so sánh phần trăm ngô nghê và sửa lỗi danh xưng
    dept_names = ["Sales", "Marketing", "Human Resources", "Production", "Development", "Quality Management", "Research", "Finance", "Customer Service"]
    dept_pattern = r"(?i)\bnhân sự\s+(" + "|".join(dept_names) + r")\b"
    return _split_insight_sections_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

