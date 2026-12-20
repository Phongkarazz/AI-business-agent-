from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def _sp_run_agent_s2(*, _maybe_abstain_response=None, _return_unanswerable=None, client=None, db_pass=None, dialect=None, enable_auto_insights=None, engine=None, err=None, is_chocolates_db=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, k=None, kwargs=None, lang=None, legacy_gap_reason=None, model_name=None, provider=None, result=None, schema_context=None, status_callback=None, t=None, user_query=None, valid_tables=None, **_extra):
    def _apply_domain_auto_fixes(sql_cur: str) -> str:
        sql_cur = sql_cur or ""
        if legacy_gap_reason:
            return sql_cur
        # 0. Global guard: Khắc phục triệt để lỗi tách 2 cột Year1 / Year2 / AvgSalary1
        if bool(re.search(r"\b(year\s*[12]|year_[12]|avgsalary\s*[12]|avg_salary\s*[12]|salary\s*[12]|salary_[12]|salarychange|salary_change)\b", str(sql_cur), re.IGNORECASE)):
            sql_cur = auto_fix_yearly_salary_trend_query(sql_cur, user_query, dialect=dialect)

        # Áp dụng bộ chuẩn hóa bảng và cột tổng quát cho mọi CSDL
        sql_cur = auto_fix_general_schema_entities(sql_cur, schema_context=schema_context)

        if is_employees_db:
            res_insight1 = auto_fix_insight1_department_transfers_query(sql_cur, user_query, dialect=dialect)
            if res_insight1 != sql_cur:
                return res_insight1
            res_insight2 = auto_fix_insight2_female_managers_query(sql_cur, user_query, dialect=dialect)
            if res_insight2 != sql_cur:
                return res_insight2
            res_insight3 = auto_fix_insight3_promotion_timeline_query(sql_cur, user_query, dialect=dialect)
            if res_insight3 != sql_cur:
                return res_insight3
            res_insight4 = auto_fix_insight4_salary_compression_query(sql_cur, user_query, dialect=dialect)
            if res_insight4 != sql_cur:
                return res_insight4
            res_insight5 = auto_fix_insight5_manager_turnover_query(sql_cur, user_query, dialect=dialect)
            if res_insight5 != sql_cur:
                return res_insight5
            sql_cur = auto_fix_department_avg_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_yearly_salary_trend_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_salary_peak_valley_period_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_headcount_growth_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_count_dept_transfer_employees_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_transfers_breakdown_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_salary_bracket_distribution_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_salary_fluctuation_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_top_payroll_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_employee_salary_growth_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_active_headcount_per_year_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_top_employee_per_year_query(sql_cur, user_query, schema_context=schema_context, dialect=dialect)
            sql_cur = auto_fix_salary_compression_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_top_employee_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_promoted_managers_by_hire_date_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_employee_multiple_titles_progression_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_title_assignments_query(sql_cur, user_query)
            sql_cur = auto_fix_title_headcount_distribution_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_title_total_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_title_avg_salary_above_company_avg_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_salary_deficit_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_company_hiring_trend_query(sql_cur, user_query)
            sql_cur = auto_fix_longest_managers_query(sql_cur, user_query)
            sql_cur = auto_fix_top_percentile_salary_low_tenure_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_top_tenured_employees_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_title_tenure_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_tenure_cohort_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_share_in_company_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_avg_salary_threshold_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_payroll_query(sql_cur, user_query)
            sql_cur = auto_fix_gender_promotion_rate_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_gender_salary_comparison_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_gender_salary_gap_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_recent_manager_gender_promotion_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_manager_gender_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_gender_salary_contribution_query(sql_cur, user_query, dialect=dialect)

            sql_cur = auto_fix_gender_ratio_query(sql_cur, user_query)
            sql_cur = auto_fix_employee_salary_growth_rate_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_employee_salary_above_title_avg_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_top_raises_low_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_low_raises_top_percentile_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_employee_salary_reduction_history_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_raises_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_specific_employee_lookup_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_comparison_query(sql_cur, user_query)
            sql_cur = auto_fix_title_gender_salary_query(sql_cur, user_query)
            sql_cur = auto_fix_manager_vs_subordinate_salary_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_current_manager_salary_query(sql_cur, user_query)
            sql_cur = auto_fix_two_departments_comparison_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_department_group_salary_query(sql_cur, user_query)
            sql_cur = auto_fix_department_single_vs_others_salary_query(sql_cur, user_query)
            sql_cur = auto_fix_department_single_vs_others_headcount_query(sql_cur, user_query)
            sql_cur = auto_fix_multi_dept_salary_vs_first_dept_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_multi_dept_employees_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_dept_size_min_max_query(sql_cur, user_query)
            sql_cur = auto_fix_salary_spread_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_pareto_cumulative_query(sql_cur, user_query, dialect=dialect)
        elif is_chocolates_db:
            from server.llm.datamate_bridge import get_ungrounded_headcount_tokens

            if get_ungrounded_headcount_tokens(user_query, schema_context):
                return sql_cur
            if _is_crm_tickets_intent(user_query, sql_cur):
                sql_cur = auto_fix_chocolates_sales_crm_tickets_query(
                    sql_cur, user_query, schema_context=schema_context, dialect=dialect
                )
                sql_cur = auto_fix_datetime_year_filters(sql_cur, dialect=dialect)
                sql_cur = auto_fix_missing_metric_in_having_query(sql_cur, user_query)
            else:
                sql_cur = auto_fix_chocolates_order_benchmark_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_pareto_cumulative_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_top_employee_per_year_query(sql_cur, user_query, schema_context=schema_context, dialect=dialect)
                sql_cur = auto_fix_datetime_year_filters(sql_cur, dialect=dialect)
                sql_cur = auto_fix_chocolates_dual_extreme_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_pnl_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_half_year_comparison_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_consecutive_growth_streak_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_new_products_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_monthly_spread_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_monthly_sales_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_product_quarterly_consistency_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_product_quarterly_rankings_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_quarterly_growth_comparison_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_quarterly_sales_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_dominant_market_top_product_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_contribution_percentage_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_sales_performance_comparison_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_sales_headcount_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_team_spread_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_team_sales_and_boxes_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_segment_large_orders_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_threshold_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_top_transactions_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_top_rankings_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_above_average_query(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_chocolates_unassigned_team_filter(sql_cur, user_query, dialect=dialect)
                sql_cur = auto_fix_missing_metric_in_having_query(sql_cur, user_query)
        elif is_sakila_db:
            sql_cur = auto_fix_sakila_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_pareto_cumulative_query(sql_cur, user_query, dialect=dialect)
            sql_cur = auto_fix_missing_metric_in_having_query(sql_cur, user_query)
        elif is_northwind_db:
            sql_cur = auto_fix_northwind_query(sql_cur, user_query, schema_context=schema_context, dialect=dialect)
        return sql_cur

    # 0.15 TẦNG SCHEMA LINKING & METADATA RAG (Enterprise Schema Pruner & FK Graph Connector)
    if status_callback:
        status_callback("🔍 [Schema Linking & Metadata RAG] Phân tích ngữ nghĩa Metadata, đồ thị Foreign Keys & Tinh gọn Sub-Schema...")

    from server.llm.query_state import extract_query_state, rewrite_followup_query
    _eff_link_q, _ = rewrite_followup_query(
        user_query, extract_query_state((kwargs or {}).get("chat_history")), lang=lang
    )
    linked_schema_meta = link_schema_for_query(_eff_link_q, schema_context)
    result["agent_trace"]["schema_linking"] = {
        "selected_tables": linked_schema_meta.get("selected_tables", []),
        "pruned_tables": linked_schema_meta.get("pruned_tables", []),
        "join_paths": linked_schema_meta.get("join_paths", []),
        "is_pruned": linked_schema_meta.get("is_pruned", False),
        "confidence_score": linked_schema_meta.get("confidence_score", 1.0)
    }
    
    if linked_schema_meta.get("is_pruned"):
        tbls_str = ", ".join(f"`{t}`" for t in linked_schema_meta.get("selected_tables", []))
        result["logs"].append(
            f"🔍 [Schema Linking RAG] Đã lọc {len(linked_schema_meta.get('selected_tables', []))} bảng mục tiêu ({tbls_str}), tinh gọn {len(linked_schema_meta.get('pruned_tables', []))} bảng thừa."
        )
    else:
        tbls_str = ", ".join(f"`{t}`" for t in linked_schema_meta.get("selected_tables", []))
        result["logs"].append(
            f"🔍 [Schema Linking RAG] Đã định vị các bảng dữ liệu cốt lõi: {tbls_str}"
        )

    effective_schema = linked_schema_meta.get("sub_schema", schema_context)

    # 0.2 TẦNG 1: ROUTER & TASK PLANNER (Agent 1: Master Supervisor & Orchestrator)
    if status_callback:
        status_callback("🧭 [Agent 1/5 • Master Supervisor] Phân tích ngữ nghĩa, đánh giá độ phức tạp & Lập kế hoạch luồng dữ liệu...")

    plan = route_and_plan(
        user_query=user_query,
        schema_context=effective_schema,
        dialect=dialect,
        client=client,
        provider=provider,
        model_name=model_name,
        lang=lang
    )
    result["plan"] = plan
    result["agent_trace"]["router"] = {
        "complexity": plan["complexity"],
        "intent": plan["intent"],
        "target_entities": plan["target_entities"],
        "target_metrics": plan["target_metrics"],
        "time_horizon": plan["time_horizon"],
    }
    result["agent_trace"]["planner"] = {
        "num_steps": plan["num_steps"],
        "sub_tasks": plan["sub_tasks"],
        "execution_strategy": plan["execution_strategy"],
    }

    sub_tasks_str = " ➔ ".join(f"[{st['step']}] {st['name']}" for st in plan["sub_tasks"])
    result["logs"].append(f"🧭 [Supervisor & Planner] Độ phức tạp: {plan['complexity']} ({plan['num_steps']} bước): {sub_tasks_str}")

    # 1. Sinh SQL ban đầu (Agent 2: Data Engineer & SQL Architect)
    if status_callback:
        status_callback(f"⚡ [Agent 2/5 • Data Engineer] Kích hoạt In-Context Learning & Sinh truy vấn SQL tối ưu {plan['num_steps']} bước...")

    selected_shots = select_dynamic_few_shots(user_query, schema_context=effective_schema, dialect=dialect, top_k=2)
    if selected_shots:
        shot_summaries = [f"{s.get('id', 'mẫu')} ({s.get('relevance_score', 0)}pts)" for s in selected_shots]
        result["logs"].append(f"🎯 [In-Context Learning] Đã kích hoạt {len(selected_shots)} mẫu truy vấn tương đồng: {', '.join(shot_summaries)}")
        result["agent_trace"]["few_shots"] = [
            {"id": s.get("id"), "goal": s.get("intent_explanation"), "relevance": s.get("relevance_score")}
            for s in selected_shots
        ]

    from server.llm.datamate_bridge import augment_vietnamese_query_with_temporal
    prompt_user_query = augment_vietnamese_query_with_temporal(user_query)
    sys_prompt, usr_prompt = build_sql_prompt_parts(
        effective_schema,
        dialect,
        prompt_user_query,
        lang=lang,
        compact=True,
        chat_history=(kwargs or {}).get("chat_history"),
    )
    is_simple_direct = str((plan or {}).get("complexity", "")).upper() in ("SIMPLE", "DIRECT", "LOW")
    sql_query, err = call_llm(
        client,
        provider,
        model_name,
        usr_prompt,
        max_tokens=2048,
        system_prompt=sys_prompt,
        disable_thinking=is_simple_direct,
    )
    abst_init = _maybe_abstain_response(sql_query or "")
    if abst_init is not None:
        return abst_init
    if sql_query:
        sql_query = clean_sql_query(sql_query)
        sql_query = enforce_top_n_limit(sql_query, user_query)
        sql_query = _apply_domain_auto_fixes(sql_query)
        sql_query = sanitize_sql_for_live_db(
            sql=sql_query,
            engine=engine,
            schema_context=schema_context,
            user_query=user_query,
            dialect=dialect
        )
    else:
        # Thử tổng hợp SQL trực tiếp qua các quy tắc nghiệp vụ domain auto-fixes
        domain_fallback_sql = _apply_domain_auto_fixes("")
        if domain_fallback_sql and is_safe_select(domain_fallback_sql):
            sql_query = domain_fallback_sql
            err = None

    if not sql_query:
        result["error"] = "Could not generate SQL from AI model." if lang == "en" else f"Không thể tạo SQL từ mô hình AI.{' Lý do: ' + err if err else ''}"
        return result
    return _sp_run_agent_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_run_agent_s3(*, _apply_domain_auto_fixes=None, _maybe_abstain_response=None, _return_unanswerable=None, client=None, db_pass=None, dialect=None, enable_auto_insights=None, engine=None, is_chocolates_db=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, k=None, kwargs=None, lang=None, model_name=None, plan=None, provider=None, result=None, schema_context=None, sql_query=None, status_callback=None, user_query=None, valid_tables=None, **_extra):
    for attempt in range(1, 4):
        _vx_act, _vx_val, sql_query = _sp_run_agent_attempt(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_act == "return":
            return _vx_val
        if _vx_act == "break":
            break
    return _sp_run_agent_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_run_agent_attempt(*, _apply_domain_auto_fixes=None, _maybe_abstain_response=None, _return_unanswerable=None, attempt=None, client=None, db_pass=None, dialect=None, enable_auto_insights=None, engine=None, is_chocolates_db=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, k=None, kwargs=None, lang=None, model_name=None, plan=None, provider=None, result=None, schema_context=None, sql_query=None, status_callback=None, user_query=None, valid_tables=None, **_extra):
    result["attempts"] = attempt
    sql_query = enforce_top_n_limit(sql_query, user_query)
    sql_query = _apply_domain_auto_fixes(sql_query)
    sql_query = sanitize_sql_for_live_db(
        sql=sql_query,
        engine=engine,
        schema_context=schema_context,
        user_query=user_query,
        dialect=dialect
    )
    result["logs"].append(f"[Lần {attempt}] SQL: {sql_query}")

    if not is_safe_select(sql_query):
        # Nếu AI trả về câu giải thích hợp lệ tự nhiên
        if is_conversational_explanation(sql_query):
            result["explanation"] = sql_query
            result["df"] = None
            result["sql"] = None
            return ("return", (result), sql_query)

        result["logs"].append("⚠️ Phản hồi chưa phải câu lệnh SQL SELECT/WITH hợp lệ. Đang tự động yêu cầu AI tạo câu lệnh SQL chuẩn xác...")
        if attempt == 3:
            result["error"] = "Unsafe SQL query (Only single SELECT/WITH statements allowed)." if lang == "en" else "Câu lệnh SQL không an toàn hoặc AI từ chối tạo SQL sau 3 lần thử."
            result["sql"] = sql_query
            return ("return", (result), sql_query)

        prev_sql_for_fix = (
            sql_query
            if re.search(r"(?i)\b(?:select|with)\b", sql_query or "")
            else "(Phản hồi trước chưa phải câu lệnh SQL SELECT/WITH)"
        )
        fix_prompt = build_fix_prompt(
            schema_context, dialect, user_query, prev_sql_for_fix,
            "BẮT BUỘC chỉ trả về duy nhất 1 câu lệnh SQL SELECT hoặc WITH ... AS hợp lệ theo 3 Quy tắc Phân rã Nghiệp vụ, TUYỆT ĐỐI KHÔNG xin lỗi, không giải thích, không dùng markdown!" if lang != "en" else "MUST return raw executable SELECT/WITH statement. Do NOT apologize, do NOT explain!",
            lang=lang
        )
        fixed_sql, _ = call_llm(client, provider, model_name, fix_prompt, max_tokens=800)
        abst_fix1 = _maybe_abstain_response(fixed_sql or "")
        if abst_fix1 is not None:
            return ("return", (abst_fix1), sql_query)
        if fixed_sql:
            fixed_sql = clean_sql_query(fixed_sql)
            fixed_sql = _apply_domain_auto_fixes(fixed_sql)
        sql_query = fixed_sql or sql_query
        return ("continue", None, sql_query)

    # 2.1 Kiểm tra cân đối dấu ngoặc trước khi thực thi
    is_balanced, paren_err = check_parentheses_balance(sql_query)
    if not is_balanced:
        result["logs"].append(f"❌ Phát hiện lỗi cú pháp dấu ngoặc: {paren_err}")
        if attempt == 3:
            result["error"] = f"Thử sửa 3 lần thất bại: {paren_err}"
            result["sql"] = sql_query
            return ("return", (result), sql_query)

        fix_prompt = build_fix_prompt(
            schema_context, dialect, user_query, sql_query, paren_err, lang=lang
        )
        fixed_sql, _ = call_llm(client, provider, model_name, fix_prompt)
        abst_fix2 = _maybe_abstain_response(fixed_sql or "")
        if abst_fix2 is not None:
            return ("return", (abst_fix2), sql_query)
        if fixed_sql:
            fixed_sql = clean_sql_query(fixed_sql)
            fixed_sql = _apply_domain_auto_fixes(fixed_sql)
        sql_query = fixed_sql or sql_query
        return ("continue", None, sql_query)

    # 2.2 Thực thi SQL trên Database Engine
    if status_callback:
        status_callback("💾 [Database Engine] Đang thực thi truy vấn & Đọc tập kết quả...")
    return _sp_sp_run_agent_attempt_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

