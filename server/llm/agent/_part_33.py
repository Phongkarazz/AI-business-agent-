from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def run_agent(
    user_query: str,
    client,
    provider: str,
    model_name: str,
    engine,
    schema_context: str,
    dialect: str = "SQLite",
    db_pass: str = "",
    enable_self_check: bool = True,
    enable_auto_insights: bool = True,
    status_callback=None,
    lang: str = None,
    datamate_knowledge=None,
    **kwargs
) -> dict:
    """Điều phối toàn bộ chu trình Text-to-SQL, tự sửa lỗi âm thầm (bao gồm cứu kết quả 0 dòng) và tự động khám phá Insight."""
    # 0. Tự động nhận diện ngôn ngữ của câu hỏi (vi / en) hoặc sử dụng ngôn ngữ chỉ định
    if not lang or lang not in ("vi", "en"):
        lang = detect_query_language(user_query)

    result = {
        "query": user_query,
        "lang": lang,
        "df": None,
        "sql": None,
        "logs": [],
        "attempts": 0,
        "error": None,
        "explanation": None,
        "anomalies_info": None,
        "insights": None,
        "followups": [],
        "plan": None,
        "evaluator": None,
        "agent_trace": {
            "router": None,
            "planner": None,
            "executor": None,
            "evaluator": None,
        },
    }

    # 0.0 Nhận diện yêu cầu phân tích chiến lược chuyên sâu / Báo cáo Senior Lead / Nghị quyết Ban điều hành
    user_query_clean = user_query.strip()
    user_query_low = user_query_clean.lower()
    if (
        user_query_clean.startswith("BÁO CÁO CHUYÊN SÂU TỪ SENIOR LEAD DATA ANALYST:")
        or any(k in user_query_low for k in ["nghị quyết chiến lược", "tham mưu chiến lược", "kế hoạch hành động ban điều hành", "executive board memo"])
    ):
        strat_prompt = f"""Bạn là Senior Principal Lead Data Analyst & Strategic Consultant hàng đầu.
Người dùng yêu cầu phân tích sâu và lập kế hoạch chiến lược hành động dựa trên báo cáo dữ liệu và các điểm bất thường sau:

{user_query}

HƯỚNG DẪN TRÌNH BÀY CHUẨN MỰC BAN ĐIỀU HÀNH (EXECUTIVE BOARD MEMO):
1. 🎯 TÓM TẮT ĐIỀU HÀNH (Executive Summary): Đánh giá tổng quan sức khỏe vận hành và các rủi ro cốt lõi.
2. 🔬 PHÂN TÍCH CHUYÊN SÂU & NGUYÊN NHÂN GỐC RỄ (Deep Root-Cause Diagnostics):
   - Mổ xẻ từng điểm bất thường đã nêu trong báo cáo, trích dẫn CHÍNH XÁC mọi số liệu, tỷ lệ %, mốc năm và phòng ban.
   - Đối chiếu chéo giữa các chỉ số (Tuyển dụng x Lương x Cơ cấu phòng ban x Quản lý).
3. 💥 LƯỢNG HÓA TÁC ĐỘNG TÀI CHÍNH & VẬN HÀNH (Quantified Business Impact):
   - Phân tích rủi ro hao hụt nhân tài, áp lực ngân sách quỹ lương và nghẽn cổ chai vận hành.
4. 🚀 LỘ TRÌNH HÀNH ĐỘNG CHIẾN LƯỢC 3 TẦNG (3-Tier Action Plan):
   - Tầng 1: Can thiệp khẩn cấp (0 - 30 ngày)
   - Tầng 2: Tái cấu trúc & Chính sách (1 - 2 quý)
   - Tầng 3: Tái phân bổ nguồn lực & Bền vững (1 - 3 năm)
5. 📊 BẢNG CHỈ SỐ OKRs & MILESTONES ĐO LƯỜNG:
   - Các mục tiêu định lượng cụ thể để Ban Điều Hành nghiệm thu kết quả.

Yêu cầu: Viết sắc sảo, ngôn từ chuẩn mực tư vấn chiến lược cao cấp, lập luận chặt chẽ, tuyệt đối không chung chung và bám sát 100% dữ liệu thực tế."""
        report_text, err = call_llm(client, provider, model_name, strat_prompt)
        if report_text:
            result["explanation"] = report_text
            result["insights"] = report_text
            result["is_strategic_report"] = True
            return result

    # 0.1 Kiểm tra sự tương thích giữa câu hỏi và CSDL hiện tại (Domain Mismatch Pre-check)
    valid_tables = get_table_names(engine)
    valid_tbls_low = [t.lower() for t in valid_tables]
    is_northwind_db = False
    is_employees_db = False
    is_chocolates_db = False
    is_sakila_db = False

    # 0.08 Nhận diện lời chào / sức khỏe cá nhân rõ ràng trước khi vào DataMate hoặc legacy agent
    personal_health_keys = [
        "ốm", "bị ốm", "sốt", "bị sốt", "mệt", "đau đầu", "đau bụng", "đau họng",
        "bệnh", "không khỏe", "buồn ngủ", "buồn quá", "vui quá", "uống thuốc", "sick", "ill", "tired", "headache", "fever", "unwell"
    ]
    if any(re.search(rf"\b{k}\b", user_query_low) for k in personal_health_keys):
        result["explanation"] = (
            "Tôi rất tiếc khi biết bạn không được khỏe! Bạn hãy nghỉ ngơi nhiều, giữ ấm và uống đủ nước ấm để mau hồi phục nhé. "
            "Tôi là Trợ lý Dữ liệu Kinh doanh Veraxus — khi nào bạn khỏe lại và cần tra cứu, phân tích số liệu, tôi luôn sẵn sàng hỗ trợ bạn!"
            if lang != "en" else
            "I'm sorry to hear that you are not feeling well! Please take some rest, stay hydrated, and get well soon. "
            "I am your Veraxus Business Data Assistant — whenever you feel better and need data analysis, I'm always here to help!"
        )
        result["df"] = None
        result["sql"] = None
        return result
    if any(re.search(rf"\b{k}\b", user_query_low) for k in ["chào", "xin chào", "hello", "hi", "hey"]) and len(user_query_low.split()) <= 5:
        result["explanation"] = (
            "Xin chào bạn! Tôi là Trợ lý Dữ liệu Kinh doanh Veraxus. Bạn cần tra cứu, phân tích hay lập báo cáo số liệu nào hôm nay?"
            if lang != "en" else
            "Hello! I am Veraxus, your Business Data Assistant. What business metrics or reports would you like to explore today?"
        )
        result["df"] = None
        result["sql"] = None
        return result
    if any(re.search(rf"\b{k}\b", user_query_low) for k in ["bạn là ai", "tên gì", "who are you", "what is your name"]) and len(user_query_low.split()) <= 6:
        result["explanation"] = (
            "Tôi là Veraxus — AI Data Analyst & Trợ lý Dữ liệu Kinh doanh. Tôi có thể hỗ trợ bạn truy vấn tự động, vẽ biểu đồ và phân tích chuyên sâu các số liệu từ cơ sở dữ liệu doanh nghiệp!"
            if lang != "en" else
            "I am Veraxus — your AI Data Analyst & Business Intelligence Assistant, ready to help you analyze and visualize enterprise data!"
        )
        result["df"] = None
        result["sql"] = None
        return result

    # 0.09 Chế độ DataMate Hardened Engine (cho dữ liệu doanh nghiệp CSV/Excel/SQLite & chống ảo giác số liệu)
    dm_know = datamate_knowledge if datamate_knowledge is not None else kwargs.get("datamate_knowledge")
    if dm_know is not None:
        from server.llm.datamate_bridge import run_datamate_enhanced_turn
        return run_datamate_enhanced_turn(
            user_query=user_query,
            client=client,
            provider=provider,
            model_name=model_name,
            knowledge=dm_know,
            enable_self_check=enable_self_check,
            enable_auto_insights=enable_auto_insights,
            status_callback=status_callback,
            lang=lang,
            as_of_date=kwargs.get("as_of_date"),
            insights_fn=generate_auto_insights,
            asked_queries=kwargs.get("asked_queries"),
        )

    # 0.09b Bộ lọc câu nói ngoài phạm vi cho chế độ Legacy (không có DataMate knowledge)
    if not kwargs.get("chat_history") and is_non_data_conversational(user_query, schema_context=schema_context):
        result["explanation"] = (
            "💡 **Thông báo từ Trợ lý:** Câu hỏi của bạn nằm ngoài phạm vi cơ sở dữ liệu doanh nghiệp hiện tại. "
            "Tôi là Trợ lý Dữ liệu Kinh doanh, chuyên hỗ trợ phân tích các thông tin về bán hàng, sản phẩm, nhân sự, đơn hàng và khách hàng.\n\n"
            "👉 Bạn có thể thử các câu hỏi về doanh số, sản phẩm hoặc thị trường để tôi hỗ trợ nhé!"
            if lang != "en" else
            "💡 **Notice:** Your query is outside the scope of this business database. "
            "Please ask questions related to sales, products, employees, or customers!"
        )
        result["df"] = None
        result["sql"] = None
        result["evaluator"] = {
            "verdict": "UNANSWERABLE_BLOCKED",
            "score": 100,
            "critique": "Câu hỏi ngoài phạm vi cơ sở dữ liệu kinh doanh.",
        }
        result["agent_trace"]["evaluator"] = result["evaluator"]
        return result

    if any(k in valid_tbls_low for k in ["order_details", "orders_status", "inventory_transactions", "purchase_orders"]) or (("products" in valid_tbls_low or "product" in valid_tbls_low) and ("orders" in valid_tbls_low or "customers" in valid_tbls_low)):
        is_northwind_db = True
    elif "departments" in valid_tbls_low and ("salaries" in valid_tbls_low or "dept_emp" in valid_tbls_low):
        is_employees_db = True
    elif "people" in valid_tbls_low and "products" in valid_tbls_low and "sales" in valid_tbls_low:
        is_chocolates_db = True
    elif any(k in valid_tbls_low for k in ["film", "rental", "actor"]):
        is_sakila_db = True
    else:
        # Fallback dựa trên schema_context chỉ khi không có engine thực tế
        schema_low = (schema_context or "").lower()
        is_northwind_db = any(k in schema_low for k in ["order_details", "`order_details`", "orders_status", "inventory_transactions", "purchase_orders"]) or (("products" in schema_low or "`products`" in schema_low) and ("orders" in schema_low or "`orders`" in schema_low) and not any(k in schema_low for k in ["geoid", "spid", "boxes", "`film`", "`rental`"]))
        is_sakila_db = any(k in schema_low for k in ["`film`", "`rental`", "film_id", "rental_id", "`actor`", "actor_id", "film_actor", "film_category", "rental_date"]) and not is_northwind_db
        is_employees_db = (
            any(k in schema_low for k in ["dept_emp", "dept_manager", "salaries"])
            and not any(k in schema_low for k in ["geoid", "spid", "boxes", "order_details"])
            and not is_sakila_db
            and not is_northwind_db
        )
        is_chocolates_db = (
            any(k in schema_low for k in ["geoid", "spid", "boxes", "people"])
            and not any(k in schema_low for k in ["dept_emp", "dept_manager", "order_details"])
            and not is_sakila_db
            and not is_northwind_db
        )

    # Nếu đang ở DB employees mà người dùng hỏi sản phẩm / bán hàng / chocolate
    if is_employees_db and any(k in user_query_low for k in ["sản phẩm", "bán chạy", "chocolate", "cost per box", "hộp kẹo", "khách hàng mua", "thị trường úc", "thị trường ấn độ"]):
        result["explanation"] = (
            "💡 **Thông báo từ Trợ lý:** Cơ sở dữ liệu hiện tại (**`employees`**) là cơ sở dữ liệu về **Nhân sự, Tiền lương và Phòng ban** (gồm các bảng `employees`, `salaries`, `departments`, `dept_emp`, `titles`), không chứa bảng sản phẩm hay doanh số bán hàng.\n\n"
            "👉 **Gợi ý:** Nếu bạn muốn truy vấn về **Sản phẩm bán chạy** hoặc **Doanh số kinh doanh**, vui lòng chọn cơ sở dữ liệu **`awesome chocolates`** hoặc **`northwind`** ở thanh menu bên trái (Sidebar) nhé!"
            if lang != "en" else
            "💡 **Notice:** The current database (**`employees`**) is for **HR, Salaries, and Departments**, and does not contain product or sales tables.\n\n"
            "👉 Please switch to the **`awesome chocolates`** or **`northwind`** database in the Sidebar to query product sales!"
        )
        return result

    # Nếu đang ở DB awesome chocolates mà người dùng hỏi chức danh / chức vụ / mức lương / salary / phòng ban
    if is_chocolates_db and any(k in user_query_low for k in [
        "chức danh", "chức vụ", "mức lương", "bảng lương", "lương trung bình", "tiền lương", 
        "salary", "salaries", "tổng lương", "quỹ lương", "tổng quỹ lương", "tăng lương", 
        "phòng ban", "bộ phận", "department", "departments", "hệ số lương"
    ]):
        result["explanation"] = (
            "💡 **Thông báo từ Trợ lý:** Cơ sở dữ liệu hiện tại (**`awesome chocolates`**) là cơ sở dữ liệu về **Sản phẩm, Nhân viên kinh doanh và Doanh số bán hàng** (gồm các bảng `sales`, `products`, `people`, `geo`), không chứa bảng chức danh hay tiền lương nhân viên.\n\n"
            "👉 **Gợi ý:** Nếu bạn muốn truy vấn về **Chức danh & Tiền lương nhân viên**, vui lòng chọn cơ sở dữ liệu **`employees`** ở thanh menu bên trái (Sidebar) nhé!"
            if lang != "en" else
            "💡 **Notice:** The current database (**`awesome chocolates`**) is for **Products and Sales**, and does not contain job titles or salary tables.\n\n"
            "👉 Please switch to the **`employees`** database in the Sidebar to query job titles and employee salaries!"
        )
        return result

    # Nếu đang ở DB sakila mà người dùng hỏi chức danh / chức vụ / mức lương / salary / phòng ban
    if is_sakila_db and any(k in user_query_low for k in [
        "chức danh", "chức vụ", "mức lương", "bảng lương", "lương trung bình", "tiền lương", 
        "salary", "salaries", "tổng lương", "quỹ lương", "tổng quỹ lương", "tăng lương", 
        "phòng ban", "bộ phận", "department", "departments", "hệ số lương"
    ]):
        result["explanation"] = (
            "💡 **Thông báo từ Trợ lý:** Cơ sở dữ liệu hiện tại (**`sakila`**) là cơ sở dữ liệu về **Cho thuê phim (DVD Rentals)** (gồm các bảng `film`, `actor`, `rental`, `payment`, `customer`, `category`), không chứa bảng chức danh hay tiền lương nhân viên.\n\n"
            "👉 **Gợi ý:** Nếu bạn muốn truy vấn về **Chức danh & Tiền lương nhân viên**, vui lòng chọn cơ sở dữ liệu **`employees`** ở thanh menu bên trái (Sidebar) nhé!\n\n"
            "*(Nếu bạn đang muốn tìm các **bộ phim (Film Titles)** có doanh thu cao nhất trên Sakila, vui lòng hỏi: 'Top 10 bộ phim có doanh thu cao nhất')*"
            if lang != "en" else
            "💡 **Notice:** The current database (**`sakila`**) is for **Movie Rentals**, and does not contain job titles or employee salary tables.\n\n"
            "👉 Please switch to the **`employees`** database in the Sidebar to query job titles and salaries!\n\n"
            "*(If you meant the highest-grossing **films (movie titles)** in Sakila, please ask: 'Top 10 films with highest revenue')*"
        )
        return result

    # 0.1b Kiểm tra năng lực lược đồ tổng quát (chống bịa số khi câu hỏi yêu cầu cột/thuộc tính không tồn tại)
    from server.llm.datamate_bridge import build_legacy_unanswerable_result, detect_legacy_schema_gap

    def _extract_unanswerable_reason(raw_text: str) -> Optional[str]:
        if not raw_text:
            return None
        cleaned_raw = re.sub(r"<think>[\s\S]*?</think>", "", str(raw_text), flags=re.IGNORECASE).strip()
        cleaned_raw = cleaned_raw.strip("`\"' \n")
        if re.match(r"^(?:SELECT|WITH)\b", cleaned_raw, re.IGNORECASE):
            return None
        m_unans = re.search(r"(?:^|\n)\s*UNANSWERABLE\s*[:\-]?\s*(.+)", cleaned_raw, flags=re.IGNORECASE)
        if m_unans:
            return m_unans.group(1).strip().splitlines()[0].strip()
        if is_conversational_explanation(cleaned_raw):
            return cleaned_raw.splitlines()[0].strip()
        return None

    def _return_unanswerable(
        reason_text: str,
        tag: str = "Model Abstention",
        eval_override: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        clean_reason = (reason_text or "").strip() or (
            "CSDL hiện tại không có đủ cột/dữ liệu để trả lời chính xác câu hỏi này."
            if lang != "en"
            else "Current database schema lacks required columns to answer this question accurately."
        )
        res_abs = build_legacy_unanswerable_result(
            user_query=user_query,
            reason=clean_reason,
            valid_tables=valid_tables,
            lang=lang,
            source_tag=tag,
        )
        res_abs["logs"] = list(result.get("logs", [])) + res_abs["logs"]
        res_abs["plan"] = result.get("plan")
        res_abs["agent_trace"]["router"] = result["agent_trace"].get("router")
        res_abs["agent_trace"]["planner"] = result["agent_trace"].get("planner")
        if eval_override:
            res_abs["evaluator"] = eval_override
            res_abs["agent_trace"]["evaluator"] = eval_override
        return res_abs

    def _maybe_abstain_response(raw_text: str, tag: str = "Model Abstention") -> Optional[Dict[str, Any]]:
        abst = _extract_unanswerable_reason(raw_text)
        if not abst:
            return None
        return _return_unanswerable(abst, tag=tag)

    legacy_gap_reason = detect_legacy_schema_gap(
        user_query=user_query,
        engine=engine,
        schema_context=schema_context,
        lang=lang,
    )
    if legacy_gap_reason:
        return build_legacy_unanswerable_result(
            user_query=user_query,
            reason=legacy_gap_reason,
            valid_tables=valid_tables,
            lang=lang,
            source_tag="Schema Capability Guard",
        )
    return _sp_run_agent_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

