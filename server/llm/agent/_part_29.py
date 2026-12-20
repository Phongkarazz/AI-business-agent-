from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def is_conversational_explanation(text_response: str) -> bool:
    """Nhận diện khi mô hình AI trả về câu giải thích tự nhiên thay vì SQL."""
    if not text_response:
        return False

    # Kiểm tra nếu câu trả lời bị lặp từ rác (ví dụ cùng một từ lặp lại >= 4 lần)
    words = text_response.lower().replace(",", " ").replace(";", " ").split()
    if len(words) > 8:
        from collections import Counter
        counts = Counter(words)
        if any(count >= 4 for word, count in counts.items() if len(word) > 3):
            return False  # Bị lặp từ rác -> Không phải explanation hợp lệ, bắt buộc ép sinh SQL

    cleaned = text_response.strip().lower()
    explanation_indicators = [
        "tôi xin lỗi", "xin lỗi", "tôi xin nhận lỗi", "không có bảng", "không tìm thấy bảng",
        "schema không có", "schema không chứa", "không chứa thông tin", "không thể cung cấp câu sql",
        "câu hỏi yêu cầu dữ liệu từ các bảng không tồn tại", "cơ sở dữ liệu không có",
        "sorry", "i apologize", "no table found", "schema does not contain", "cannot write a query"
    ]
    return any(indicator in cleaned for indicator in explanation_indicators)


def detect_duplicate_entity_warning(df: pd.DataFrame) -> str | None:
    """Kiểm tra xem có dấu hiệu nhân bản dữ liệu do JOIN bảng lịch sử hoặc thiếu GROUP BY không."""
    if df is None or df.empty:
        return None

    # Nếu bảng chứa chiều thời gian (Tháng, Quý, Năm, Ngày, Chuỗi...) hoặc có nhiều chiều phân tích,
    # việc 1 thực thể xuất hiện nhiều lần (mỗi lần cho 1 tháng/quý) là hợp lệ, TUYỆT ĐỐI KHÔNG coi là trùng lặp!
    cols_low = [str(c).lower() for c in df.columns]
    has_temporal = any(
        any(k in c for k in ["month", "tháng", "quarter", "quý", "year", "năm", "date", "ngày", "week", "tuần", "period", "chuỗi", "streak"])
        for c in cols_low
    )
    if has_temporal:
        return None

    # 1. Kiểm tra cột định danh hoặc cột thực thể con người / sản phẩm
    check_cols = [c for c in df.columns if is_id_like(c) or INDIVIDUAL_ENTITY_REGEX.search(str(c))]
    for c in check_cols:
        try:
            n_unique = df[c].nunique(dropna=True)
        except Exception:
            continue
        if 0 < n_unique < len(df):
            return (
                f"Cột thực thể `{c}` chỉ có {n_unique} giá trị duy nhất nhưng kết quả trả về "
                f"{len(df)} dòng (bị trùng lặp đối tượng do chọn đơn hàng lẻ thay vì tính tổng SUM & GROUP BY)."
            )
    return None


def self_check_sql(client, provider: str, model_name: str, schema_context: str, user_query: str, sql_query: str, df: pd.DataFrame, lang: str = "vi") -> dict:
    """Thực hiện bước AI QA self-check để kiểm định kết quả SQL."""
    sample = df.head(5).to_string(index=False)
    prompt = build_self_check_prompt(schema_context, user_query, sql_query, sample, lang=lang)
    res, err = call_llm(client, provider, model_name, prompt)

    if not res:
        return {"day_du": True, "ly_do": "Bỏ qua self-check."}

    try:
        cleaned = res.strip().strip("`").replace("json\n", "").strip()
        parsed = json.loads(cleaned)
        ly_do = str(parsed.get("ly_do", ""))
        if len(ly_do) > 200:
            ly_do = ly_do[:200].rsplit(" ", 1)[0] + "..."
        parsed["ly_do"] = ly_do
        return parsed
    except Exception:
        return {"day_du": True, "ly_do": "Không parse được JSON self-check."}


def explain_anomalies_agent(client, provider: str, model_name: str, user_query: str, x_col: str, y_col: str, outliers_df: pd.DataFrame, lang: str = "vi") -> str | None:
    """Gọi LLM giải thích nguyên nhân kinh doanh của các điểm bất thường."""
    points = outliers_df[[x_col, y_col]].to_dict(orient="records")
    prompt = build_anomaly_prompt(user_query, x_col, y_col, points, lang=lang)
    res, _ = call_llm(client, provider, model_name, prompt)
    return res


def generate_auto_insights(client, provider: str, model_name: str, user_query: str, df: pd.DataFrame, anomalies_info: dict, lang: str = "vi") -> str | None:
    """Tự động phân tích và sinh báo cáo Insight Kinh doanh với Gắn Nhãn Mức Độ Ưu Tiên (Priority Tagging)."""
    if df is None or df.empty:
        return None

    df_sample = df.head(12).copy()
    # Chuyển đổi cột Tháng / Quý dạng số sang nhãn chuỗi thân thiện trước khi gửi LLM
    for col in df_sample.columns:
        c_low = str(col).lower()
        if any(k in c_low for k in ["month", "thang", "tháng"]):
            try:
                s_num = pd.to_numeric(df_sample[col], errors="coerce")
                if not s_num.dropna().empty and s_num.dropna().isin(range(1, 13)).all():
                    df_sample[col] = s_num.dropna().astype(int).apply(lambda x: f"Tháng {x}" if lang == "vi" else f"Month {x}")
            except Exception:
                pass
        elif any(k in c_low for k in ["quarter", "quy", "quý"]):
            try:
                s_num = pd.to_numeric(df_sample[col], errors="coerce")
                if not s_num.dropna().empty and s_num.dropna().isin(range(1, 5)).all():
                    df_sample[col] = s_num.dropna().astype(int).apply(lambda x: f"Quý {x}" if lang == "vi" else f"Q{x}")
            except Exception:
                pass

    sample_str = df_sample.to_string(index=False)
    prompt = build_auto_insight_prompt(user_query, sample_str, anomalies_info, lang=lang)
    insight, _ = call_llm(client, provider, model_name, prompt, max_tokens=2048)
    if insight:
        return sanitize_insight_markdown(insight)
    return None


def is_ambiguous_question(q: str) -> bool:
    """Kiểm tra câu hỏi có chứa các đại từ mơ hồ (này, đó, trên, these...) gây lỗi 0 dòng khi chạy độc lập."""
    if not q:
        return True
    q_low = q.lower()
    ambiguous_patterns = [
        r"\b\d+\s*nhân viên này\b", r"\bnhân viên này\b", r"\bsản phẩm này\b",
        r"\bnhóm này\b", r"\bđối tượng này\b", r"\bkhu vực này\b",
        r"\bthị trường này\b", r"\bthese\b", r"\bthis product\b", r"\bthese reps\b"
    ]
    return any(re.search(p, q_low) for p in ambiguous_patterns)


def is_hallucinated_followup(q: str) -> bool:
    """Loại bỏ các câu hỏi chứa thực thể hoặc cấu trúc ảo giác không có trong CSDL."""
    q_low = q.lower()
    # Các quốc gia/địa danh ảo giác không tồn tại trong CSDL
    forbidden_terms = [
        "việt nam", "vietnam", "hà nội", "hcm", "sài gòn", "japan", "tokyo", "china",
        "singapore", "thái lan", "pháp", "đức",
        "đầu tháng và cuối tháng", "đầu tháng", "cuối tháng",
        "milk chips choco"
    ]
    return any(t in q_low for t in forbidden_terms)


def generate_grounded_fallback_followups(
    df: pd.DataFrame,
    schema_context: str = "",
    current_query: str = "",
    lang: str = "vi",
    asked_queries: list[str] | None = None,
) -> list[str]:
    """Sinh các câu hỏi đào sâu bám sát 100% vào cấu trúc CSDL theo nhiều góc độ phân tích, tự động loại bỏ câu đã hỏi trước đó."""
    if df is None or df.empty:
        return []

    followups = []
    cols = df.columns.tolist()
    cols_low = [str(c).lower() for c in cols]
    schema_low = (schema_context or "").lower()
    q_low = (current_query or "").lower()

    def _norm_hist_q(text: str) -> str:
        return re.sub(r"[^\w\s]", "", (text or "").lower()).strip()

    prior_norms = {_norm_hist_q(q) for q in ([current_query] + list(asked_queries or [])) if _norm_hist_q(q)}
    prior_list = [str(q).strip() for q in ([current_query] + list(asked_queries or [])) if q and str(q).strip()]

    def _not_asked_before(cand_text: str) -> bool:
        cn = _norm_hist_q(cand_text)
        if not cn or cn in prior_norms:
            return False
        for p in prior_list:
            pn = _norm_hist_q(p)
            if pn and (cn == pn or (len(cn) > 12 and (cn in pn or pn in cn))):
                return False
        return True

    # Nhận diện CSDL
    is_employees_db = "departments" in schema_low or "dept_emp" in schema_low or "salaries" in schema_low or any(c in cols_low for c in ["salary", "avgsalary", "dept_name", "department", "emp_no"])
    is_chocolates_db = "people" in schema_low and "products" in schema_low

    if is_employees_db:
        # Nhận diện thực thể trong kết quả hiện tại
        dept_col = next((c for c in cols if any(k in c.lower() for k in ["dept_name", "department", "phòng"])), None)
        dept_sample = str(df[dept_col].dropna().iloc[0]).strip() if dept_col and not df[dept_col].dropna().empty else None

        tier1_candidates = [
            ("Thống kê số lượng nhân viên được tuyển dụng theo từng năm từ trước đến nay", "Total number of employees hired per year"),
            ("Mức lương trung bình của toàn công ty thay đổi như thế nào qua các năm?", "Average company-wide salary trend across years"),
            ("Xu hướng tuyển dụng của phòng ban Sales qua các năm", "Hiring trend for Sales department over the years"),
            ("Xu hướng tuyển dụng của phòng ban Development qua các năm", "Hiring trend for Development department over the years"),
            ("Số lượng nhân viên được bổ nhiệm chức danh mới qua từng năm", "Number of title assignments per year"),
            ("Biến động tổng quỹ lương toàn công ty qua các năm", "Total company salary expenditure trend over the years")
        ]

        tier2_candidates = [
            ("So sánh mức lương trung bình giữa nhân viên nam và nữ theo từng chức danh", "Compare average salary between male and female employees across job titles"),
            ("Top 10 nhân viên có mức lương cao nhất hiện tại trong toàn công ty", "Top 10 highest paid current employees in the company"),
            ("Mức lương trung bình của nhân viên theo từng phòng ban", "Average salary of employees by department"),
            ("So sánh mức lương trung bình giữa các phòng ban Kỹ thuật (Development, Research) và phòng Kinh doanh (Sales, Marketing)", "Compare average salary between Tech and Commercial departments"),
            ("Phòng ban nào có mức chênh lệch lương giữa người cao nhất và thấp nhất lớn nhất?", "Which department has the largest salary spread between highest and lowest earners?"),
            ("Top 5 chức danh (Title) có mức lương trung bình cao nhất hiện nay", "Top 5 job titles with highest average current salary"),
            ("So sánh quy mô nhân sự và mức lương trung bình giữa các phòng ban", "Compare headcount and average salary across departments"),
            ("Top 10 nhân viên có thâm niên làm việc lâu nhất công ty còn đang công tác", "Top 10 longest tenured active employees")
        ]

        tier3_candidates = [
            ("Tỷ lệ nam và nữ trong ban quản lý (dept_manager) của từng phòng ban", "Gender distribution in management (dept_manager) across departments"),
            ("Danh sách các Manager hiện tại của từng phòng ban kèm mức lương mới nhất", "Current department managers and their latest salary"),
            ("Số lượng nhân viên và tỷ lệ nam nữ trong từng phòng ban", "Total headcount and gender ratio across departments"),
            ("Tỷ lệ phân bổ nhân sự theo từng chức danh (Senior Staff, Engineer, Staff...)", "Headcount distribution by job title"),
            ("Tổng quỹ lương hiện tại mà công ty đang chi trả cho từng phòng ban", "Current total payroll expenditure by department"),
            ("Những ai từng giữ chức vụ Manager lâu nhất trong lịch sử công ty?", "Who served as Manager for the longest duration in company history?"),
            ("Phòng ban nào có quy mô nhân sự lớn nhất và nhỏ nhất hiện nay?", "Which department has the largest and smallest headcount?"),
            ("Những nhân viên có từ 5 lần tăng lương trở lên trong lịch sử công ty", "Employees who received 5 or more salary raises")
        ]

        if dept_sample and dept_sample.lower() not in ["none", "nan", ""]:
            tier2_candidates.insert(0, (f"So sánh mức lương trung bình của phòng ban {dept_sample} so với các phòng ban khác", f"Compare average salary of {dept_sample} department with other departments"))

        idx_pick = 1 if lang == "en" else 0
        avail_t1 = [it for it in tier1_candidates if _not_asked_before(it[idx_pick])] or tier1_candidates
        avail_t2 = [it for it in tier2_candidates if _not_asked_before(it[idx_pick])] or tier2_candidates
        avail_t3 = [it for it in tier3_candidates if _not_asked_before(it[idx_pick])] or tier3_candidates

        rot = len(prior_list)
        selected = [
            avail_t1[rot % len(avail_t1)],
            avail_t2[rot % len(avail_t2)],
            avail_t3[rot % len(avail_t3)],
        ]
        return [item[idx_pick] for item in selected]

    if is_chocolates_db:
        tier1_candidates = [
            ("Doanh thu theo từng quốc gia (Country) thay đổi như thế nào qua các tháng năm 2021?", "Monthly revenue trend across countries in 2021"),
            ("Doanh số toàn công ty theo từng tháng năm 2021", "Monthly company-wide revenue trend in 2021"),
            ("Xu hướng số lượng hộp socola bán ra qua các tháng năm 2021", "Monthly box sales volume trend in 2021"),
            ("Doanh thu của Team Yummies thay đổi như thế nào qua các tháng năm 2021?", "Monthly revenue trend for Yummies team in 2021"),
            ("Doanh số của sản phẩm 85% Dark Bars qua các tháng năm 2021", "Monthly sales of 85% Dark Bars in 2021"),
            ("Doanh thu thị trường Ấn Độ (India) theo từng quý năm 2021", "Quarterly revenue trend in India in 2021")
        ]

        tier2_candidates = [
            ("So sánh tổng doanh số và số lượng hộp bán ra giữa các Team kinh doanh", "Compare total revenue and boxes sold across sales teams"),
            ("Top 10 nhân viên bán hàng có doanh số cao nhất năm 2021", "Top 10 sales representatives by revenue in 2021"),
            ("Mức lợi nhuận trung bình trên mỗi hộp (Profit per box) của từng dòng sản phẩm", "Average profit per box across chocolate products"),
            ("Top 5 sản phẩm có doanh số cao nhất năm 2021", "Top 5 best selling products in 2021"),
            ("So sánh hiệu quả bán hàng giữa thị trường Mỹ (USA) và Ấn Độ (India)", "Compare sales performance between USA and India"),
            ("Team kinh doanh nào có giá trị đơn hàng trung bình cao nhất?", "Which sales team has the highest average order value?"),
            ("Top 5 sản phẩm có tỷ suất lợi nhuận trên mỗi hộp cao nhất", "Top 5 products with highest profit per box"),
            ("So sánh doanh thu giữa các nhóm sản phẩm (Category: Bars, Bites...) trong năm 2021", "Compare revenue across product categories in 2021")
        ]

        tier3_candidates = [
            ("Tỷ lệ đóng góp doanh thu của từng nhóm sản phẩm (Category) vào tổng doanh thu", "Revenue contribution percentage by product category"),
            ("Tỷ lệ phần trăm đóng góp doanh thu của từng quốc gia (Country)", "Revenue contribution share by country"),
            ("Những nhân viên bán hàng có tổng doanh số vượt mức 500,000 USD", "Sales representatives with total sales exceeding 500,000 USD"),
            ("Top 5 nhân sự có doanh số cao nhất trong nhóm Yummies", "Top 5 sales representatives in Yummies team"),
            ("Số lượng nhân viên bán hàng phân bổ theo từng Team kinh doanh", "Number of sales representatives by team"),
            ("Những sản phẩm có số lượng hộp bán ra trên 10,000 hộp năm 2021", "Products with over 10,000 boxes sold in 2021")
        ]

        idx_pick = 1 if lang == "en" else 0
        avail_t1 = [it for it in tier1_candidates if _not_asked_before(it[idx_pick])] or tier1_candidates
        avail_t2 = [it for it in tier2_candidates if _not_asked_before(it[idx_pick])] or tier2_candidates
        avail_t3 = [it for it in tier3_candidates if _not_asked_before(it[idx_pick])] or tier3_candidates

        rot = len(prior_list)
        selected = [
            avail_t1[rot % len(avail_t1)],
            avail_t2[rot % len(avail_t2)],
            avail_t3[rot % len(avail_t3)],
        ]
        return [item[idx_pick] for item in selected]

    # CSDL Tổng quát & Northwind
    from server.analytics.heuristics import get_axis_columns, sanitize_followup_question
    from server.shared.column_labels import format_col_title
    measure_cols, label_cols, _ = get_axis_columns(df)
    if not measure_cols:
        measure_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
        label_cols = [c for c in cols if c not in measure_cols]

    curr_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["amount", "revenue", "sales", "tiền", "salary", "lương", "doanh", "totalamount", "spent"])]
    m_col = curr_cands[0] if curr_cands else (measure_cols[0] if measure_cols else cols[0])
    l_col = label_cols[0] if label_cols else cols[0]

    m_clean = format_col_title(m_col)
    l_clean = format_col_title(l_col)
    m_prep = m_clean if not m_clean.lower().startswith("tổng") else m_clean[4:].strip()

    generic_pool_vi = [
        f"Xu hướng {m_clean} theo thời gian",
        f"So sánh {m_clean} giữa các {l_clean} hàng đầu",
        f"Tỷ lệ phần trăm đóng góp của từng {l_clean} vào tổng {m_prep}",
        f"Giá trị giao dịch trung bình của từng {l_clean}",
        f"{l_clean} nào có {m_clean} cao nhất và thấp nhất?",
        f"Những {l_clean} nào có {m_clean} vượt trên mức trung bình?",
    ]
    generic_pool_en = [
        f"Time-series trend of {m_col}",
        f"Compare {m_col} across top {l_col}",
        f"Percentage contribution of each {l_col} to total {m_col}",
        f"Average transaction value per {l_col}",
        f"Which {l_col} has the highest and lowest {m_col}?",
        f"Which {l_col} exceed average {m_col}?",
    ]
    pool_raw = generic_pool_en if lang == "en" else generic_pool_vi
    pool_clean = [sanitize_followup_question(x) for x in pool_raw]
    filtered = [x for x in pool_clean if _not_asked_before(x)]
    if len(filtered) < 3:
        for x in pool_clean:
            if x not in filtered:
                filtered.append(x)
            if len(filtered) >= 3:
                break
    return filtered[:3]

