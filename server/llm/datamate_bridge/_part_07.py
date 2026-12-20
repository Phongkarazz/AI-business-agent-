from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _sp_run_datamate_enhanced_turn_s2(*, _try_extreme_fallback=None, analysis=None, as_of=None, asked_queries=None, backend=None, client=None, dm_agent=None, dt_cols=None, effective_query=None, effective_temp_summary=None, enable_auto_insights=None, entities=None, insights_fn=None, knowledge=None, lang=None, last_res=None, last_sem_msg=None, last_sql_text=None, max_retries=None, model_name=None, prefer_py=None, prompt_to_send=None, provider=None, result=None, status_callback=None, sys_p=None, t_start=None, user_query=None, v=None, **_extra):
    for attempt in range(max_retries):
        result["attempts"] = attempt + 1
        if status_callback:
            status_callback(f"⚡ [DataMate SQL • Lần {attempt + 1}/{max_retries}] Sinh & kiểm định truy vấn SQLite an toàn...")

        try:
            raw_reply = backend.generate(
                prompt_to_send,
                system_prompt=sys_p,
                temperature=0.15 if attempt > 0 else 0.0,
                max_tokens=dm_agent.config.sql_max_tokens,
                json_mode=dm_agent.config.use_json_mode,
            )
        except Exception as exc:
            result["error"] = f"Lỗi gọi mô hình AI: {exc}"
            return result

        resolved_fb = False
        obj = extract_json_object(raw_reply)
        if obj and obj.get("status") == "unanswerable":
            reason_raw = str(obj.get("reason") or "")
            false_hint = is_false_llm_unanswerable(
                effective_query,
                reason_raw,
                knowledge,
                had_sql_attempt=(last_res is not None),
            )
            # Do not abort early if the unanswerable claim contradicts existing columns/joins or retries remain
            if (false_hint or (attempt > 0 and last_res is not None and not last_res.ok)) and (attempt + 1 < max_retries):
                result["logs"].append("⚠️ Model từ chối nhầm (`unanswerable`) khi đang suy luận nối bảng — tự động hướng dẫn sửa lại.")
                if last_res is not None and not last_res.ok:
                    prompt_to_send = dm_agent._build_repair_prompt(
                        effective_query,
                        last_sql_text,
                        last_res.error,
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=True,
                        entity_matches=entities,
                    )
                    if false_hint:
                        prompt_to_send = f"{prompt_to_send}\n\n{false_hint}"
                else:
                    prompt_to_send = f"{prompt_to_send}\n\n{false_hint or ''}"
                continue
            fb_out = _try_extreme_fallback(f"Model trả unanswerable ({reason_raw})")
            if fb_out is not None:
                res, last_sql_text, sem_ok, last_sem_msg = fb_out
                resolved_fb = True
            else:
                reason = str(obj.get("reason") or "Dữ liệu hiện có chưa đủ căn cứ để trả lời.")
                result["logs"].append(f"🛡️ [Model Unanswerable] {reason}")
                result["explanation"] = _governance_notice(
                    "Dữ liệu không đủ để kết luận chính xác",
                    "Insufficient data to conclude reliably",
                    reason,
                    lang,
                )
                result["evaluator"] = {
                    "verdict": "UNANSWERABLE_BLOCKED",
                    "score": 100,
                    "critique": reason,
                }
                result["agent_trace"]["evaluator"] = result["evaluator"]
                result["followups"] = build_datamate_suggested_questions(
                    knowledge, lang=lang, user_query=user_query, asked_queries=asked_queries
                )
                return result

        if not resolved_fb:
            py_code = str(obj["python"]) if (obj and isinstance(obj.get("python"), str)) else None
            if py_code:
                res = execute_python_safe(
                    knowledge.workspace.open_connection,
                    py_code,
                    as_of_date=as_of,
                    valid_tables=knowledge.valid_tables,
                    datetime_columns=dt_cols,
                    max_rows=500,
                    timeout_seconds=8.0,
                )
                candidate_sql = res.sql or f"-- [PYTHON_SANDBOX]\n{py_code}"
            else:
                candidate_sql = str(obj["sql"]) if (obj and isinstance(obj.get("sql"), str)) else raw_reply
                candidate_sql = rewrite_ranked_entity_sql(candidate_sql, effective_query, use_round_half_up=True)
                _before_strip = candidate_sql
                candidate_sql = strip_spurious_single_day_filter(candidate_sql, effective_query, analysis)
                if candidate_sql != _before_strip:
                    result["logs"].append("🧹 [Date Guard] Tự động loại bỏ điều kiện lọc 1 ngày không được yêu cầu.")
                _before_sheet_fix = candidate_sql
                candidate_sql = rewrite_misused_source_sheet_date_filter(candidate_sql, knowledge)
                if candidate_sql != _before_sheet_fix:
                    result["logs"].append("🧹 [Date Column Guard] Tự động chuyển điều kiện lọc ngày từ `source_sheet` sang cột ngày chuẩn.")
                _before_signed_fix = candidate_sql
                candidate_sql = rewrite_signed_cashflow_sql(candidate_sql, effective_query, knowledge, analysis)
                if candidate_sql != _before_signed_fix:
                    result["logs"].append("💰 [Signed Cashflow Guard] Tự động chuẩn hóa dấu âm chi phí (`SUM(ABS(...))`) và loại nhóm NULL khỏi xếp hạng.")
                sub_err = _check_subquery_column_capture(candidate_sql, knowledge)
                if sub_err:
                    res = SQLExecutionResult(ok=False, sql=candidate_sql, columns=[], rows=[], error=sub_err)
                else:
                    res = execute_sql_safe(
                        knowledge.workspace.open_connection,
                        candidate_sql,
                        valid_tables=knowledge.valid_tables,
                        datetime_columns=dt_cols,
                        max_rows=500,
                        timeout_seconds=8.0,
                    )
            last_res = res
            last_sql_text = res.sql or candidate_sql
            result["logs"].append(f"[Lần {attempt + 1}] SQL: {last_sql_text}")

            sem_ok = True
            if not res.ok:
                result["logs"].append(f"⚠️ Lỗi thực thi SQLite: {res.error}")
                if attempt + 1 < max_retries:
                    prompt_to_send = dm_agent._build_repair_prompt(
                        effective_query,
                        last_sql_text,
                        res.error,
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=(len(knowledge.schema_prompt or "") <= 5000),
                        escalate_to_python=prefer_py,
                        entity_matches=entities,
                    )
                    continue
                fb_out = _try_extreme_fallback(f"SQL lỗi ({res.error})")
                if fb_out is not None:
                    res, last_sql_text, sem_ok, last_sem_msg = fb_out
                else:
                    result["sql"] = last_sql_text
                    result["explanation"] = _governance_notice(
                        "Không thể tạo truy vấn SQL hợp lệ sau nhiều lần kiểm tra",
                        "Could not build a valid SQL query",
                        f"Đã dừng an toàn để tránh trả về số liệu sai ({res.error}).",
                        lang,
                    )
                    result["followups"] = build_datamate_suggested_questions(
                        knowledge, lang=lang, user_query=user_query, asked_queries=asked_queries
                    )
                    return result
            else:
                sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                    last_sql_text, res, effective_query, knowledge, analysis, entity_matches=entities
                )
                if not sem_ok:
                    last_sem_msg = sem_msg
                    result["logs"].append(f"🛡️ [Semantic Guard] {sem_msg}")
                    if attempt + 1 < max_retries:
                        prompt_to_send = dm_agent._build_repair_prompt(
                            effective_query,
                            last_sql_text,
                            sem_msg,
                            knowledge,
                            temporal_summary=effective_temp_summary,
                            include_full_schema=(len(knowledge.schema_prompt or "") <= 5000),
                            escalate_to_python=prefer_py,
                            entity_matches=entities,
                        )
                        continue
                    if sem_fatal:
                        fb_out = _try_extreme_fallback(sem_msg)
                        if fb_out is not None:
                            res, last_sql_text, sem_ok, last_sem_msg = fb_out
                        else:
                            result["sql"] = last_sql_text
                            result["explanation"] = _governance_notice(
                                "Đã chặn kết quả nghi sai logic nghiệp vụ",
                                "Blocked potentially flawed business logic",
                                f"{sem_msg}. Veraxus từ chối hiển thị số liệu chưa đạt kiểm định để bảo vệ độ chính xác.",
                                lang,
                            )
                            result["followups"] = build_datamate_suggested_questions(
                                knowledge, lang=lang, user_query=user_query, asked_queries=asked_queries
                            )
                            result["evaluator"] = {"verdict": "BLOCKED", "score": 40, "critique": sem_msg}
                            result["agent_trace"]["evaluator"] = result["evaluator"]
                            return result

            is_empty_or_null = (
                res.row_count == 0
                or (res.row_count == 1 and len(res.columns) == 1 and res.rows[0][0] is None)
            )
            if is_empty_or_null:
                msg = "SQL chạy không lỗi nhưng trả về 0 dòng hoặc NULL. Kiểm tra lại filter ngày, trạng thái hoặc dùng NORM_VN(...)."
                result["logs"].append(f"⚠️ [Empty/NULL Guard] {msg}")
                if attempt + 1 < max_retries:
                    prompt_to_send = dm_agent._build_repair_prompt(
                        effective_query,
                        last_sql_text,
                        msg,
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=True,
                        escalate_to_python=prefer_py,
                        entity_matches=entities,
                    )
                    continue
                fb_out = _try_extreme_fallback(msg)
                if fb_out is not None:
                    res, last_sql_text, sem_ok, last_sem_msg = fb_out
                else:
                    result["sql"] = last_sql_text
                    result["explanation"] = _governance_notice(
                        "Không tìm thấy dữ liệu khớp trong kỳ hoặc điều kiện hỏi",
                        "No matching records found",
                        "Truy vấn trả về rỗng/NULL sau khi kiểm định. Vui lòng kiểm tra lại tên mặt hàng/khách hàng hoặc mốc thời gian của shop.",
                        lang,
                    )
                    result["followups"] = build_datamate_suggested_questions(
                        knowledge, lang=lang, user_query=user_query, asked_queries=asked_queries
                    )
                    return result

        # Valid rows returned & passed semantic guard! Build rich DataFrame + UI metadata.
        df = pd.DataFrame(res.rows, columns=res.columns)

        # Fill zero-transaction days across active recorded date range for continuous daily trends
        _tbl_mins: List[str] = []
        _tbl_maxs: List[str] = []
        _sql_low_span = (last_sql_text or "").lower()
        for _tbl_col, _span in (knowledge.table_date_ranges or {}).items():
            _tname_part = _tbl_col.split(".", 1)[0].lower()
            if re.search(rf"\b{re.escape(_tname_part)}\b", _sql_low_span) and _span and len(_span) == 2:
                _tbl_mins.append(str(_span[0]))
                _tbl_maxs.append(str(_span[1]))
        _data_min = min(_tbl_mins) if _tbl_mins else knowledge.data_min_date
        _data_max = max(_tbl_maxs) if _tbl_maxs else knowledge.data_max_date
        _eff_min, _eff_max = _data_min, _data_max
        if analysis.bounded_period is not None:
            _bp_s, _bp_e = analysis.bounded_period
            if _bp_s and _bp_s != "0001-01-01":
                _eff_min = max(_data_min, _bp_s) if _data_min else _bp_s
            if _bp_e:
                _eff_max = min(_data_max, _bp_e) if _data_max else _bp_e

        _orig_day_vals = set(df.iloc[:, 0].astype(str)) if (not df.empty and len(df.columns) >= 1) else set()
        _orig_daily_cnt = len(df)
        df = ensure_continuous_daily_series(df, user_query=user_query, min_date=_eff_min, max_date=_eff_max)
        _daily_fill_note = ""
        if len(df) > _orig_daily_cnt and len(df.columns) >= 1:
            _filled_days = [str(v) for v in df.iloc[:, 0].astype(str).tolist() if str(v) not in _orig_day_vals]
            if _filled_days:
                _days_preview = ", ".join(_filled_days[:10])
                if len(_filled_days) > 10:
                    _days_preview += f" (+{len(_filled_days) - 10})"
                result["logs"].append(
                    f"📅 [Daily Continuity] Đã bổ sung {len(_filled_days)} ngày không phát sinh giao dịch ({_days_preview}) với giá trị 0."
                )
                _span_str = f"{_eff_min or df.iloc[0, 0]} → {_eff_max or df.iloc[-1, 0]}"
                _daily_fill_note = (
                    f"ℹ️ **Continuous Daily Series ({_span_str}):** Days **{_days_preview}** had no qualifying orders for this filter and are displayed as **0** so trends and daily averages remain accurate."
                    if lang == "en" else
                    f"ℹ️ **Chuỗi ngày liên tục ({_span_str}):** Các ngày **{_days_preview}** không phát sinh đơn hợp lệ cho mục này nên được hiển thị **0** để biểu đồ xu hướng và mức trung bình theo ngày phản ánh đúng thực tế."
                )

        if getattr(analysis, "extreme_comparison", None) is not None and not df.empty:
            df = _enrich_extreme_comparison_df(df, analysis, user_query=user_query)
            formatted = {"type": "table", "answer": {"columns": list(df.columns), "rows": df.values.tolist()}}
        elif len(df) > _orig_daily_cnt:
            formatted = {"type": "table", "answer": {"columns": list(df.columns), "rows": df.values.tolist()}}
        else:
            formatted = format_sql_result(res, analysis, user_query)
        banner = _format_answer_banner(formatted, analysis, lang, sql_res=res, df=df)
        if _daily_fill_note:
            banner = f"{banner}\n\n{_daily_fill_note}" if banner else _daily_fill_note

        result["df"] = df
        result["sql"] = last_sql_text
        if banner:
            result["explanation"] = banner
        result["datamate_prediction"] = formatted
        result["execution_time_ms"] = round((time.time() - t_start) * 1000.0, 1)
        result["evaluator"] = {
            "verdict": "PASS" if sem_ok else "PASS_WITH_WARNING",
            "score": 100 if sem_ok else 85,
            "critique": "Đạt kiểm định ngữ nghĩa DataMate (ngày, trạng thái đơn, đơn vị & chống lọc thừa)."
            if sem_ok
            else last_sem_msg,
            "criteria": {
                "Temporal": {"passed": True},
                "StatusFilter": {"passed": sem_ok},
                "MetricGrain": {"passed": True},
                "ZeroFilterLeak": {"passed": True},
            },
        }
        result["agent_trace"]["evaluator"] = result["evaluator"]
        result["agent_trace"]["executor"] = {
            "engine": "SQLite (DataMate Engine)",
            "attempts": attempt + 1,
            "rows_retrieved": len(df),
            "sql": last_sql_text,
        }
        result["followups"] = build_datamate_suggested_questions(
            knowledge,
            lang=lang,
            user_query=user_query,
            df=df,
            sql=last_sql_text,
            asked_queries=asked_queries,
        )

        if not df.empty and len(df) >= 2:
            result["anomalies_info"] = analyze_data_anomalies(df)

        if enable_auto_insights and not df.empty:
            if status_callback:
                status_callback("💡 [Strategy Advisor] Tổng hợp nhận định & đề xuất từ số liệu thực tế...")
            if provider == "Ollama (Local AI Offline)" or insights_fn is None or len(df) == 1:
                sec = split_insight_sections("", df=df, user_query=user_query, is_en=(lang == "en"))
                result["insights"] = (
                    f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{sec['anomaly']}\n\n"
                    f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{sec['hypothesis']}\n\n"
                    f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{sec['action_plan']}"
                )
            else:
                result["insights"] = insights_fn(
                    client,
                    provider,
                    model_name,
                    user_query,
                    df,
                    result.get("anomalies_info"),
                    lang=lang,
                )
        return result

    return result

