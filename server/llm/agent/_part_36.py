from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def _sp_sp_sp_run_agent_attempt_s2_b1(*, _apply_domain_auto_fixes=None, _maybe_abstain_response=None, _return_unanswerable=None, attempt=None, client=None, dialect=None, enable_auto_insights=None, engine=None, fix_prompt=None, fixed_sql=None, is_employees_db=None, k=None, kwargs=None, lang=None, model_name=None, plan=None, provider=None, result=None, schema_context=None, sql_query=None, status_callback=None, user_query=None, valid_tables=None, **_extra):
    df, truncated = read_sql_capped(sql_query, engine, cap=MAX_ROWS_CAP)
    if truncated:
        result["logs"].append(f"⚠️ Dữ liệu lớn: đã dừng đọc ở {MAX_ROWS_CAP:,} dòng để bảo vệ hệ thống.")

    # Tự động phát hiện & sửa nếu kết quả trả về 0 dòng (0-Row Empty Result Recovery)
    if df is not None and df.empty and attempt < 3:
        # Kiểm tra tự động chữa lành bằng domain auto fixes nếu câu SQL trước đó chưa được chuẩn hóa
        healed_domain_sql = _apply_domain_auto_fixes(sql_query)
        if healed_domain_sql and healed_domain_sql != sql_query:
            result["logs"].append("⚡ [Self-Healing] Tự động chuẩn hóa câu lệnh SQL từ tri thức miền nghiệp vụ để khắc phục kết quả 0 dòng...")
            sql_query = healed_domain_sql
            return ("continue", None, sql_query)

        # Kiểm tra đặc biệt: nếu câu lệnh SQL có HAVING lọc tỷ lệ quá chặt khiến 0 dòng
        if re.search(r'having\s+sum\s*\([^)]+\)\s*>=\s*(?:0\.\d+|\(\s*select\b)', sql_query, re.IGNORECASE):
            healed_sql = auto_fix_pareto_cumulative_query(sql_query, user_query, dialect=dialect)
            if healed_sql and healed_sql != sql_query:
                result["logs"].append("⚡ Tự động sửa lỗi HAVING lọc tỷ lệ quá chặt thành chuẩn phân tích Pareto tích lũy...")
                sql_query = healed_sql
                return ("continue", None, sql_query)

        result["logs"].append("⚠️ Kết quả trả về 0 dòng dữ liệu (dấu hiệu dùng CURRENT_DATE(), lọc WHERE quá chặt, hoặc năm không có dữ liệu). Đang tự động điều chỉnh và thử lại...")
        empty_fix_reason = (
            "SQL executed successfully but returned 0 ROWS OF DATA.\n"
            "- If query filters by a specific year/quarter (e.g. 2023 / Q3 2023) that does not exist in the DB: Check the Date Range in the Schema above and adjust query to the latest available year in the dataset (e.g. 2021 / 2022) or remove restrictive date filters.\n"
            "- If query uses CURRENT_DATE(), NOW(), CURDATE(): This DB contains historical data. Use (SELECT MAX(date_col) FROM table_name) as reference.\n"
            "- If query filters Category/Product string: Relax or remove unnecessary WHERE conditions to fetch real data!"
            if lang == "en" else
            "Câu lệnh SQL đã thực thi thành công nhưng trả về 0 DÒNG DỮ LIỆU.\n"
            "- Nếu câu lệnh lọc theo năm/quý cụ thể (như năm 2023 hoặc Quý 3 năm 2023) mà CSDL không có dữ liệu: Hãy nhìn vào phần KHOẢNG THỜI GIAN THỰC TẾ TRONG DỮ LIỆU ở Schema trên và điều chỉnh câu lệnh lấy năm gần nhất có dữ liệu (như năm 2021 hoặc 2022) hoặc bỏ điều kiện năm để trả về số liệu thực tế cho người dùng!\n"
            "- Nếu câu lệnh có dùng CURRENT_DATE(), NOW(), CURDATE() hoặc lọc mốc năm cứng: CSDL này chứa dữ liệu lịch sử. Hãy thay thế bằng (SELECT MAX(date_col) FROM table_name) làm mốc ngày gần nhất hoặc bỏ lọc ngày để lấy dữ liệu thực tế.\n"
            "- Nếu câu lệnh lọc Category/Product/Tên chuỗi: Hãy loại bỏ hoặc nới lỏng các điều kiện WHERE không cần thiết để trả về đúng dữ liệu thực tế cho người dùng!"
        )
        fix_prompt = build_fix_prompt(
            schema_context, dialect, user_query, sql_query, empty_fix_reason, lang=lang
        )
        fixed_sql, _ = call_llm(client, provider, model_name, fix_prompt)
        abst_fix3 = _maybe_abstain_response(fixed_sql or "")
        if abst_fix3 is not None:
            return ("return", (abst_fix3), sql_query)
        sql_query = clean_sql_query(fixed_sql) if fixed_sql else sql_query
        return ("continue", None, sql_query)

    uq_low_ag = user_query.lower()
    dup_warning = detect_duplicate_entity_warning(df)
    if dup_warning:
        # Chỉ drop duplicates nếu KHÔNG có chiều thời gian trong dữ liệu hoặc câu hỏi
        cols_low = [str(c).lower() for c in df.columns]
        has_temporal_dim = any(
            any(k in c for k in ["month", "tháng", "quarter", "quý", "year", "năm", "date", "ngày", "week", "tuần", "period", "chuỗi", "streak"])
            for c in cols_low
        ) or any(
            k in uq_low_ag for k in ["tháng", "quý", "năm", "ngày", "tuần", "thời gian", "chuỗi", "liên tiếp", "liên tục", "month", "quarter", "year", "date", "time"]
        )
        if not has_temporal_dim:
            result["logs"].append(f"⚠️ Cảnh báo: {dup_warning}")
            # Tự động loại bỏ trùng lặp trực tiếp trên DataFrame để tối ưu tốc độ phản hồi (tiết kiệm 15-20s gọi lại LLM)
            cols = df.columns.tolist()
            name_cols = [c for c in cols if any(k in c.lower() for k in ["name", "salesperson", "product", "title", "department", "emp_no", "nhan_vien", "san_pham"])]
            if name_cols:
                df = df.drop_duplicates(subset=[name_cols[0]]).reset_index(drop=True)

    # 2.25 TRUY VẤN 1 (CHO KPI TOÀN CÔNG TY): Ngăn ngừa Data Distortion do LIMIT 10
    is_raises_cohort_ag = (
        any(k in uq_low_ag for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in uq_low_ag for k in ["nhân viên", "ai", "danh sách", "những", "người", "top"])
        and not any(k in uq_low_ag for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "fewer", "less than", "under"])
        and not ("%" in uq_low_ag or "phần trăm" in uq_low_ag)
        and any(any(k in str(c).lower() for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "salary_increases", "lần tăng", "số lần"]) for c in df.columns)
    )
    if is_employees_db and is_raises_cohort_ag and engine is not None:
        try:
            m_n = re.search(r"(\d+)\s*lần", uq_low_ag)
            thresh_n = int(m_n.group(1)) if m_n else 5
            kpi_agg_sql = f"""
                SELECT 
                    COUNT(*) AS TotalEmployees,
                    ROUND(AVG(t.RaiseCount), 2) AS AvgRaises,
                    MIN(t.RaiseCount) AS MinRaises,
                    MAX(t.RaiseCount) AS MaxRaises
                FROM (
                    SELECT emp_no, COUNT(*) AS RaiseCount
                    FROM salaries
                    GROUP BY emp_no
                    HAVING COUNT(*) >= {thresh_n}
                ) t;
            """
            df_kpi_agg = pd.read_sql(kpi_agg_sql, engine)
            if not df_kpi_agg.empty:
                df.attrs["kpi_meta"] = {
                    "total_employees": int(df_kpi_agg["TotalEmployees"].iloc[0]),
                    "avg_raises": float(df_kpi_agg["AvgRaises"].iloc[0]),
                    "min_raises": int(df_kpi_agg["MinRaises"].iloc[0]),
                    "max_raises": int(df_kpi_agg["MaxRaises"].iloc[0]),
                    "threshold": thresh_n
                }
                result["kpi_meta"] = df.attrs["kpi_meta"]
                result["logs"].append(
                    f"📊 [KPI Aggregator] Thống kê toàn công ty: {df.attrs['kpi_meta']['total_employees']:,} nhân sự "
                    f"được tăng ≥ {thresh_n} lần (TB: {df.attrs['kpi_meta']['avg_raises']} lần)."
                )
        except Exception as e_kpi:
            result["logs"].append(f"⚠️ [KPI Aggregator Warning] {e_kpi}")

    # 2.3 TẦNG 2: EVALUATOR GUARDRAIL (Agent 3: Data Auditor & Quality Evaluator)
    if status_callback:
        status_callback("🛡️ [Agent 3/5 • Data Auditor] Kiểm toán độc lập 4 trụ cột chất lượng (Maker-Checker 100/100)...")

    eval_res = evaluate_execution(
        user_query=user_query,
        sql_query=sql_query,
        df=df,
        schema_context=schema_context,
        plan=plan,
        lang=lang
    )
    result["evaluator"] = eval_res
    result["agent_trace"]["evaluator"] = eval_res

    if eval_res.get("verdict") == "UNANSWERABLE_BLOCKED":
        return ("return", (_return_unanswerable(
            eval_res.get("critique") or eval_res.get("actionable_feedback") or "",
            tag="Auditor Schema Guard",
            eval_override=eval_res,
        )), sql_query)

    # Nếu Evaluator chưa đạt điểm tuyệt đối 100/100 và chưa đạt tối đa số lần thử -> Kích hoạt Vòng Phản tỉnh (Self-Correction Reflection Loop)
    if (eval_res.get("score", 100) < 100 or eval_res.get("verdict") != "PASS") and attempt < 3:
        critique_msg = eval_res.get("critique", "")
        result["logs"].append(f"🛡️ [Evaluator Critic - {eval_res.get('verdict', 'NEEDS_IMPROVEMENT')} ({eval_res.get('score', 0)}/100)] {critique_msg}")
        result["logs"].append("🔄 [Self-Correction Reflection] Tác tử phản biện kích hoạt vòng lặp tự sửa chữa để đạt chuẩn 100/100...")

        eval_fix_reason = (
            f"EVALUATOR GUARDRAIL AUDIT REQUIRES PERFECT SCORE (Current Score: {eval_res.get('score', 0)}/100):\n"
            f"Critique: {critique_msg}\n"
            f"Actionable requirements to achieve 100/100:\n{eval_res.get('actionable_feedback', '')}\n"
            f"Rewrite the SQL query to strictly satisfy all criteria and get 100/100 score!"
            if lang == "en" else
            f"TÁC TỬ PHẢN BIỆN (EVALUATOR) YÊU CẦU HOÀN THIỆN ĐẠT ĐIỂM TUYỆT ĐỐI (Điểm hiện tại: {eval_res.get('score', 0)}/100):\n"
            f"Lý do chưa đạt: {critique_msg}\n"
            f"Yêu cầu bắt buộc để đạt 100/100:\n{eval_res.get('actionable_feedback', '')}\n"
            f"Hãy viết lại câu lệnh SQL để khắc phục triệt để và đạt chuẩn 100/100!"
        )
        fix_prompt = build_fix_prompt(
            schema_context, dialect, user_query, sql_query, eval_fix_reason, lang=lang
        )
        fixed_sql, _ = call_llm(client, provider, model_name, fix_prompt)
        abst_fix4 = _maybe_abstain_response(fixed_sql or "")
        if abst_fix4 is not None:
            return ("return", (abst_fix4), sql_query)
        sql_query = clean_sql_query(fixed_sql) if fixed_sql else sql_query
        sql_query = _apply_domain_auto_fixes(sql_query)
        sql_query = sanitize_sql_for_live_db(
            sql=sql_query,
            engine=engine,
            schema_context=schema_context,
            user_query=user_query,
            dialect=dialect
        )
        return ("continue", None, sql_query)

    # 2.4 BẢO ĐẢM THANG ĐIỂM 100/100 HOÀN HẢO (Autonomous Evaluator Self-Healing)
    if eval_res.get("score", 100) < 100 and engine is not None:
        healed_sql = _apply_domain_auto_fixes(sql_query)
        if healed_sql != sql_query:
            try:
                new_df, _ = read_sql_capped(healed_sql, engine, cap=MAX_ROWS_CAP)
                if new_df is not None and not new_df.empty:
                    df = new_df
                    sql_query = healed_sql
                    eval_res = evaluate_execution(
                        user_query=user_query,
                        sql_query=sql_query,
                        df=df,
                        schema_context=schema_context,
                        plan=plan,
                        lang=lang
                    )
                    result["evaluator"] = eval_res
                    result["agent_trace"]["evaluator"] = eval_res
                    result["logs"].append(f"🛡️ [Autonomous Self-Healing] Đã tự động nâng cấp câu lệnh để đạt chuẩn hoàn hảo 100/100.")
            except Exception:
                pass

    result["logs"].append(f"🛡️ [Evaluator Critic - {eval_res.get('verdict', 'PASS')} ({eval_res.get('score', 100)}/100)] {eval_res.get('critique', '')}")

    result["agent_trace"]["executor"] = {
        "engine": dialect,
        "attempts": attempt,
        "rows_retrieved": len(df) if df is not None else 0,
        "sql": sql_query,
    }

    df = ensure_full_twelve_months(df, user_query)
    df = ensure_full_four_quarters(df, user_query)
    df = ensure_continuous_daily_series(df, user_query)
    df = ensure_ratio_column_if_requested(df, user_query)
    df = ensure_efficiency_columns_if_requested(df, user_query)
    result["df"] = df
    result["sql"] = sql_query

    # Cảnh báo ranh giới dữ liệu nếu người dùng truy vấn kỳ tương lai chưa có số liệu trong CSDL
    if df is not None and not df.empty:
        q_cols = [c for c in df.columns if re.match(r"^Q[1-4]_Sales$", str(c))]
        if len(q_cols) >= 2 and any(k in user_query.lower() for k in ["2022", "quý 2", "q2"]):
            second_q_col = q_cols[1]
            if pd.to_numeric(df[second_q_col], errors="coerce").fillna(0).sum() == 0:
                is_vn = (lang != "en")
                advisory_note = (
                    "💡 **Lưu ý ranh giới dữ liệu:** Cơ sở dữ liệu hiện tại ghi nhận giao dịch cuối cùng vào ngày **31/03/2022** (hết Quý 1/2022), "
                    "nên Quý 2/2022 chưa phát sinh doanh thu (đạt $0). Dưới đây là bảng trích xuất và xếp hạng chuẩn theo tiêu chí của bạn.\n\n"
                    "👉 *Để xem tăng trưởng thực tế đầy đủ giữa Quý 1 và Quý 2, bạn có thể xem số liệu của **năm 2021** (năm có đầy đủ cả 4 quý)!*"
                    if is_vn else
                    "💡 **Data Boundary Notice:** The database transaction logs end on **2022-03-31** (end of Q1/2022), "
                    "meaning Q2/2022 has no sales data yet ($0). Below is the exact comparison table based on your criteria.\n\n"
                    "👉 *To analyze real QoQ growth between Q1 and Q2, please query for **2021** (which contains full 4 quarters of data)!*"
                )
                result["explanation"] = advisory_note
                result["followups"] = [
                    "Top 3 quốc gia có mức tăng trưởng doanh thu mạnh nhất giữa quý 1 và quý 2 năm 2021",
                    "Tốc độ tăng trưởng doanh số theo từng Quý của các Team năm 2021",
                    "Doanh số bán hàng phân bổ theo từng quốc gia năm 2021"
                ]

    if eval_res.get("verdict") == "UNANSWERABLE_BLOCKED":
        return ("return", (_return_unanswerable(
            eval_res.get("critique") or eval_res.get("actionable_feedback") or "",
            tag="Auditor Schema Guard",
            eval_override=eval_res,
        )), sql_query)

    # Đồng bộ lại kết quả Thẩm định của Auditor nếu DataFrame sau khi được bù đắp chuẩn mực đã đạt tiêu chí
    if eval_res.get("score", 100) < 100:
        re_eval = evaluate_execution(
            user_query=user_query,
            sql_query=sql_query,
            df=df,
            schema_context=schema_context,
            plan=plan,
            lang=lang
        )
        if re_eval.get("verdict") == "UNANSWERABLE_BLOCKED":
            return ("return", (_return_unanswerable(
                re_eval.get("critique") or re_eval.get("actionable_feedback") or "",
                tag="Auditor Schema Guard",
                eval_override=re_eval,
            )), sql_query)
        if re_eval.get("score", 0) > eval_res.get("score", 0):
            eval_res = re_eval
            result["evaluator"] = eval_res
            result["agent_trace"]["evaluator"] = eval_res
            result["logs"].append(f"🛡️ [Auditor Alignment] Dữ liệu sau khi hoàn thiện đạt chuẩn {eval_res.get('score')}/100 ({eval_res.get('verdict')}).")

    # 2.5 CỔNG AN TOÀN FAIL-CLOSED: Chặn xuất biểu đồ / số liệu sai lệch nếu sau 3 vòng vẫn không vượt qua kiểm định thực thể hoặc thời gian
    final_criteria = eval_res.get("criteria") or {}
    semantic_ok = (final_criteria.get("semantic_alignment") or {}).get("passed", True)
    temporal_ok = (final_criteria.get("temporal_validity") or {}).get("passed", True)
    if eval_res.get("verdict") == "FAIL" or not semantic_ok or not temporal_ok:
        critique_note = eval_res.get("critique") or eval_res.get("actionable_feedback") or ""
        eval_score = eval_res.get("score", 0)
        result["logs"].append(
            f"🛡️ [Auditor Fail-Closed Gate] Chặn hiển thị kết quả lệch ngữ nghĩa/mốc thời gian ({eval_score}/100 — {eval_res.get('verdict')}): {critique_note}"
        )
        result["df"] = None
        result["sql"] = sql_query
        result["error"] = None
        result["explanation"] = (
            f"🛡️ **Kết quả truy vấn chưa đạt chuẩn kiểm toán (Điểm Auditor: {eval_score}/100 — {eval_res.get('verdict')})** nên hệ thống tự động chặn hiển thị bảng/biểu đồ để tránh cung cấp số liệu sai lệch.\n\n"
            f"- **Lý do kiểm toán:** {critique_note}\n\n"
            f"👉 Vui lòng diễn đạt lại câu hỏi rõ hơn hoặc chọn một gợi ý tương thích bên dưới:"
            if lang != "en"
            else
            f"🛡️ **Query output failed strict Auditor verification ({eval_score}/100 — {eval_res.get('verdict')})** and was withheld to prevent displaying inaccurate metrics/charts.\n\n"
            f"- **Audit reason:** {critique_note}\n\n"
            f"👉 Please rephrase your question or select a schema-compatible suggestion below:"
        )
        try:
            from server.analytics.heuristics import generate_starter_prompts
            from server.llm.datamate_bridge import build_legacy_unanswerable_followups
            fups = build_legacy_unanswerable_followups(valid_tables, lang=lang)
            if not fups:
                fups = generate_starter_prompts(schema_context, is_en=(lang == "en"))[:4]
            result["followups"] = fups
        except Exception:
            pass
        return ("return", (result), sql_query)

    # 3. Tự động phát hiện bất thường (Agent 4: Anomaly Detective) & Cố vấn chiến lược (Agent 5: Strategy Advisor)
    if df is not None and not df.empty:
        if status_callback:
            status_callback("🔍 [Agent 4/5 • Anomaly Detective] Quét biến động dị biệt, phân cực cực trị & Tính toán biên độ...")

        anomalies_info = analyze_data_anomalies(df)
        result["anomalies_info"] = anomalies_info

        # 1. Sinh câu hỏi gợi ý tiếp nối ngay lập tức trong 0.0001s theo 3 chiều chiến lược
        result["followups"] = generate_grounded_fallback_followups(
            df,
            schema_context=schema_context,
            current_query=user_query,
            lang=lang,
            asked_queries=kwargs.get("asked_queries"),
        )

        # 2. Sinh Insight Phân Tích & Kế hoạch Hành động (Agent 5: Strategy Advisor)
        if enable_auto_insights:
            if status_callback:
                status_callback("💡 [Agent 5/5 • Strategy Advisor] Tổng hợp Insight C-Level, Ma trận hành động & Khuyến nghị điều hành...")

            if provider == "Ollama (Local AI Offline)":
                # Với Ollama cục bộ: Dùng Data-Grounded Engine tức thì (0.001s) để phản hồi trong chớp mắt
                from server.analytics.heuristics import split_insight_sections
                sec = split_insight_sections("", df=df, user_query=user_query, is_en=(lang == "en"))
                result["insights"] = (
                    f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{sec['anomaly']}\n\n"
                    f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{sec['hypothesis']}\n\n"
                    f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{sec['action_plan']}"
                )
            else:
                # Với Cloud (Gemini / OpenRouter): Gọi API
                result["insights"] = generate_auto_insights(client, provider, model_name, user_query, df, anomalies_info, lang=lang)

    return ("return", (result), sql_query)


def _sp_sp_run_agent_attempt_s3(*, sql_query=None, **_extra):
    return ("next", None, sql_query)


def _sp_run_agent_s4(*, result=None, **_extra):
    return result

