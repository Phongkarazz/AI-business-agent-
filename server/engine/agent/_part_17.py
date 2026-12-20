from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

class _DataMateAnswerMixin:
    def answer_question(
        self,
        question_record: Dict[str, Any],
        knowledge: WorkspaceKnowledge,
    ) -> AgentResult:
        qid = str(question_record.get("id") or question_record.get("question_id") or "")
        question = str(question_record.get("question", ""))
        as_of_date = str(question_record.get("as_of_date", ""))

        resolved_question, retraction_note = resolve_conversational_retraction(question)
        analysis = classify_expected_type(resolved_question)
        windows, temp_summary, bounded, prior_start = extract_temporal_context(
            resolved_question, as_of_date, self.calendar
        )
        analysis.temporal_windows = windows
        analysis.temporal_summary = temp_summary
        analysis.bounded_period = bounded
        analysis.prior_needed_start = prior_start

        if self.config.enable_preflight_unanswerable:
            unans_reason = check_preflight_unanswerable(resolved_question, as_of_date, knowledge, analysis)
            if unans_reason:
                return self._finalize_prediction(
                    qid,
                    {"type": "unanswerable", "reason": unans_reason},
                    sql_res=None,
                    attempts=0,
                    confidence=0.92,
                )

        entities = ground_query_entities(resolved_question, knowledge, max_matches=12)
        effective_temp_summary = format_effective_temporal_summary(temp_summary, as_of_date, analysis)
        prefer_python = self.config.enable_python_sandbox and should_prefer_python_sandbox(resolved_question, knowledge)
        force_python_first = (
            prefer_python
            and self.config.enable_forced_python_escalation
            and self._allow_extra_stage3_llm_calls()
            and _is_strong_python_first_candidate(resolved_question, knowledge)
        )
        probe_ctx = (
            run_deterministic_probes(resolved_question, knowledge, entities, max_rows_per_probe=4)
            if self.config.enable_auto_probe
            else ""
        )
        sys_p, usr_p = self._build_sql_prompt(
            question=resolved_question,
            as_of_date=as_of_date,
            knowledge=knowledge,
            analysis=analysis,
            temporal_summary=temp_summary,
            entity_matches=entities,
            probe_context=probe_ctx,
            prefer_python=prefer_python,
            force_python_first=force_python_first,
            retraction_note=retraction_note,
        )

        last_sql_res: Optional[SQLExecutionResult] = None
        last_sql_text = ""
        attempts = 0
        probe_budget = max(0, int(self.config.max_probe_steps))
        prompt_to_send = usr_p

        for attempt in range(self.config.max_sql_retries):
            attempts = attempt + 1
            raw_reply = ""
            while True:
                try:
                    raw_reply = self.backend.generate(
                        prompt_to_send,
                        system_prompt=sys_p,
                        temperature=0.15 if attempt > 0 else 0.0,
                        max_tokens=self.config.sql_max_tokens,
                        json_mode=self.config.use_json_mode,
                    )
                except Exception as exc:
                    return AgentResult(
                        question_id=qid,
                        prediction={"id": qid, "type": "abstain"},
                        confidence=0.0,
                        sql=last_sql_text,
                        sql_attempts=attempts,
                        error=f"LLM error: {exc}",
                    )

                obj_probe = extract_json_object(raw_reply)
                probe_sql = (
                    str(obj_probe["probe_sql"])
                    if (obj_probe and isinstance(obj_probe.get("probe_sql"), str))
                    else (
                        str(obj_probe["sql"])
                        if (obj_probe and obj_probe.get("status") == "probe" and isinstance(obj_probe.get("sql"), str))
                        else ""
                    )
                )
                if probe_sql and probe_budget > 0:
                    probe_budget -= 1
                    p_res = execute_sql_safe(
                        knowledge.workspace.open_connection,
                        probe_sql,
                        valid_tables=knowledge.valid_tables,
                        datetime_columns=tuple(knowledge.datetime_columns),
                        max_rows=10,
                        timeout_seconds=min(3.0, self.config.sql_timeout_seconds),
                    )
                    probe_info = (
                        f"Cột: {p_res.columns}\nDòng: {p_res.rows[:10]}"
                        if p_res.ok
                        else f"Lỗi probe: {p_res.error}"
                    )
                    prompt_to_send = (
                        f"{prompt_to_send}\n\n"
                        f"### KẾT QUẢ THÁM HIỂM BẠN VỪA YÊU CẦU (`{probe_sql}`)\n{probe_info}\n\n"
                        "Bây giờ hãy viết truy vấn cuối cùng (`{\"status\": \"ok\", \"sql\": ...}` hoặc `{\"status\": \"ok\", \"python\": ...}`) để trả lời chính xác câu hỏi."
                    )
                    continue
                break

            obj = extract_json_object(raw_reply)
            if (
                isinstance(self.backend, MultiProviderLLMBackend)
                and obj is not None
                and not any(isinstance(obj.get(k), str) and obj.get(k) for k in ("sql", "python", "probe_sql"))
                and obj.get("status") not in ("ok", "unanswerable", "probe")
            ):
                try:
                    raw_rescue = self.backend.generate(
                        f"{prompt_to_send}\n\nCẢNH BÁO: Lần vừa rồi sai định dạng vì in JSON dữ liệu mẫu thay vì truy vấn. "
                        "Chỉ viết DUY NHẤT 1 câu lệnh SQLite SELECT/WITH đúng tên bảng và cột trong lược đồ!",
                        system_prompt="Chỉ viết DUY NHẤT 1 câu lệnh SQLite SELECT/WITH trong khối ```sql ... ```, tuyệt đối không giải thích.",
                        temperature=0.0,
                        max_tokens=min(self.config.sql_max_tokens, 320),
                        json_mode=False,
                    )
                    if raw_rescue and raw_rescue.strip():
                        raw_reply = raw_rescue
                        obj = extract_json_object(raw_reply)
                except Exception:
                    pass

            if obj and obj.get("status") == "unanswerable":
                unans_reason = str(obj.get("reason") or "Dữ liệu không đủ để trả lời.")
                false_hint = is_false_llm_unanswerable(
                    resolved_question,
                    unans_reason,
                    knowledge,
                    had_sql_attempt=bool(last_sql_text),
                )
                if false_hint:
                    if attempt + 1 < self.config.max_sql_retries:
                        if last_sql_res is not None and not last_sql_res.ok:
                            prompt_to_send = (
                                self._build_repair_prompt(
                                    resolved_question,
                                    last_sql_text,
                                    last_sql_res.error,
                                    knowledge,
                                    temporal_summary=effective_temp_summary,
                                    include_full_schema=True,
                                    entity_matches=entities,
                                )
                                + f"\n\n{false_hint}"
                            )
                        else:
                            prompt_to_send = f"{prompt_to_send}\n\n{false_hint}"
                        continue
                    for spec_fn in (
                        lambda: build_extreme_comparison_sql_spec(resolved_question, knowledge, analysis) if analysis.extreme_comparison else None,
                        lambda: build_benchmark_average_entity_sql_spec(resolved_question, knowledge, analysis),
                        lambda: build_entity_and_metric_listing_sql_spec(resolved_question, knowledge, analysis, entities),
                        lambda: build_catalog_listing_sql_spec(resolved_question, knowledge, analysis, entities),
                        lambda: build_time_series_or_period_ranking_sql_spec(resolved_question, knowledge, analysis, entities),
                    ):
                        sp = spec_fn()
                        if not sp or not sp.get("suggested_sql"):
                            continue
                        fb_res = execute_sql_safe(
                            knowledge.workspace.open_connection,
                            sp["suggested_sql"],
                            valid_tables=knowledge.valid_tables,
                            datetime_columns=tuple(knowledge.datetime_columns),
                            max_rows=self.config.max_rows,
                            timeout_seconds=self.config.sql_timeout_seconds,
                        )
                        if fb_res.ok and fb_res.row_count > 0:
                            sem_ok_fb, _, _ = verify_sql_semantics(
                                fb_res.sql or sp["suggested_sql"],
                                fb_res,
                                resolved_question,
                                knowledge,
                                analysis,
                                entity_matches=entities,
                            )
                            if sem_ok_fb:
                                pred_fb = format_sql_result(fb_res, analysis, resolved_question)
                                if pred_fb:
                                    return self._finalize_prediction(
                                        qid,
                                        pred_fb,
                                        sql_res=fb_res,
                                        attempts=attempts,
                                        confidence=0.85,
                                        extra_notes=["Recovered from false LLM unanswerable via deterministic join spec."],
                                    )
                return self._finalize_prediction(
                    qid,
                    {"type": "unanswerable", "reason": unans_reason},
                    sql_res=last_sql_res,
                    attempts=attempts,
                    confidence=0.75,
                )

            py_code = (
                str(obj["python"])
                if (self.config.enable_python_sandbox and obj and isinstance(obj.get("python"), str))
                else (
                    extract_python_from_response(raw_reply)
                    if (self.config.enable_python_sandbox and not (obj and isinstance(obj.get("sql"), str)))
                    else ""
                )
            )
            if py_code:
                res = execute_python_safe(
                    knowledge.workspace.open_connection,
                    py_code,
                    as_of_date=as_of_date,
                    valid_tables=knowledge.valid_tables,
                    datetime_columns=tuple(knowledge.datetime_columns),
                    max_rows=self.config.max_rows,
                    timeout_seconds=self.config.sql_timeout_seconds,
                )
                last_sql_res = res
                last_sql_text = res.sql or py_code
            else:
                candidate_sql = str(obj["sql"]) if (obj and isinstance(obj.get("sql"), str)) else raw_reply
                candidate_sql = rewrite_ranked_entity_sql(candidate_sql, resolved_question, use_round_half_up=True)
                candidate_sql = strip_spurious_single_day_filter(candidate_sql, resolved_question, analysis)
                candidate_sql = rewrite_misused_source_sheet_date_filter(candidate_sql, knowledge)
                candidate_sql = rewrite_signed_cashflow_sql(candidate_sql, resolved_question, knowledge, analysis)
                subq_cap_err = _check_subquery_column_capture(candidate_sql, knowledge)
                if subq_cap_err:
                    res = SQLExecutionResult(
                        ok=False,
                        sql=candidate_sql,
                        columns=[],
                        rows=[],
                        error=subq_cap_err,
                    )
                else:
                    res = execute_sql_safe(
                        knowledge.workspace.open_connection,
                        candidate_sql,
                        valid_tables=knowledge.valid_tables,
                        datetime_columns=tuple(knowledge.datetime_columns),
                        max_rows=self.config.max_rows,
                        timeout_seconds=self.config.sql_timeout_seconds,
                    )
                last_sql_res = res
                last_sql_text = res.sql or candidate_sql

            is_final_repair_next = (attempt + 1 == self.config.max_sql_retries - 1)
            allow_escalation = (
                self.config.enable_python_sandbox
                and self.config.enable_forced_python_escalation
                and self._allow_extra_stage3_llm_calls()
            )

            if not res.ok:
                if attempt + 1 < self.config.max_sql_retries:
                    err_low = (res.error or "").lower()
                    escalate_py = bool(
                        allow_escalation
                        and is_final_repair_next
                        and (prefer_python or "syntax error" in err_low or "no such column" in err_low)
                    )
                    prompt_to_send = self._build_repair_prompt(
                        resolved_question,
                        last_sql_text,
                        res.error,
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=True,
                        escalate_to_python=escalate_py,
                    )
                    continue
                return AgentResult(
                    question_id=qid,
                    prediction={"id": qid, "type": "abstain"},
                    confidence=0.0,
                    sql=last_sql_text,
                    sql_attempts=attempts,
                    error=res.error,
                )

            sem_ok, sem_msg, sem_fatal = verify_sql_semantics(
                last_sql_text, res, resolved_question, knowledge, analysis, entity_matches=entities
            )
            if not sem_ok:
                if attempt + 1 < self.config.max_sql_retries:
                    escalate_py = bool(allow_escalation and is_final_repair_next and prefer_python)
                    prompt_to_send = self._build_repair_prompt(
                        resolved_question,
                        last_sql_text,
                        sem_msg,
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=(len(knowledge.schema_prompt or "") <= 5000),
                        escalate_to_python=escalate_py,
                    )
                    continue
                if sem_fatal:
                    return AgentResult(
                        question_id=qid,
                        prediction={"id": qid, "type": "abstain"},
                        confidence=0.25,
                        sql=last_sql_text,
                        sql_attempts=attempts,
                        notes=[f"Unresolved SQL semantic violation: {sem_msg}"],
                    )

            # Empty/NULL aggregate guard -> allow SQL repair before abstaining
            is_empty_or_null = (
                res.row_count == 0
                or (res.row_count == 1 and len(res.columns) == 1 and res.rows[0][0] is None)
            )
            if is_empty_or_null and analysis.expected_type not in ("list", "table"):
                if attempt + 1 < self.config.max_sql_retries:
                    escalate_py = bool(allow_escalation and is_final_repair_next and prefer_python)
                    prompt_to_send = self._build_repair_prompt(
                        resolved_question,
                        last_sql_text,
                        "Truy vấn chạy không lỗi nhưng trả về 0 dòng hoặc NULL. Kiểm tra lại filter ngày, tên status thực tế hoặc dùng NORM_VN(...) để khớp chuỗi tiếng Việt.",
                        knowledge,
                        temporal_summary=effective_temp_summary,
                        include_full_schema=True,
                        escalate_to_python=escalate_py,
                    )
                    continue
                # Exhausted retries with empty/NULL aggregate -> safer to abstain (0 pts) than guess 0 (-1 pt)
                return AgentResult(
                    question_id=qid,
                    prediction={"id": qid, "type": "abstain"},
                    confidence=0.35,
                    sql=last_sql_text,
                    sql_attempts=attempts,
                    notes=["SQL returned empty or NULL scalar after repair attempts."],
                )

            formatted = format_sql_result(res, analysis, resolved_question)
            if formatted is not None:
                conf = max(0.55, 0.90 - 0.12 * attempt)
                extra_notes: List[str] = []

                # When2Call gate 1: unresolved sanity bound / suspicious 0 warning on final attempt abstains instead of risking -1
                bounds_ok_final, bounds_msg_final, _ = verify_result_sanity_bounds(
                    last_sql_text, res, resolved_question, knowledge, analysis, entity_matches=entities
                )
                if (
                    (not sem_ok and "CẢNH BÁO KẾT QUẢ = 0" in (sem_msg or "") and _coerce_float(formatted.get("answer")) == 0.0)
                    or (not bounds_ok_final)
                ):
                    conf = min(conf, 0.42)
                    extra_notes.append(f"When2Call gate: unresolved sanity warning ({bounds_msg_final or sem_msg})")

                # Selective Dual-Path Consensus (SQL vs independent Python/Pandas check)
                is_primary_py = (last_sql_text or "").lstrip().startswith("-- [PYTHON_SANDBOX]")
                need_consensus = (
                    conf >= self.config.abstain_threshold
                    and self.config.enable_dual_path_consensus
                    and self.config.enable_python_sandbox
                    and self._allow_extra_stage3_llm_calls()
                    and (not is_primary_py)
                    and analysis.expected_type in ("number", "percent")
                    and (
                        attempt > 0
                        or (not sem_ok)
                        or analysis.expected_type == "percent"
                        or (len(knowledge.workspace.tables) >= 4 and "join" in (last_sql_text or "").lower())
                    )
                )
                if need_consensus:
                    c_status, alt_fmt = self._run_dual_path_consensus_check(
                        question=resolved_question,
                        as_of_date=as_of_date,
                        knowledge=knowledge,
                        analysis=analysis,
                        primary_formatted=formatted,
                        temporal_summary=effective_temp_summary,
                        entity_matches=entities,
                    )
                    if c_status == "agree":
                        conf = max(conf, 0.94)
                        extra_notes.append("Dual-path SQL+Python consensus: AGREE")
                    elif c_status == "disagree" and alt_fmt is not None:
                        a_sql = _coerce_float(formatted.get("answer"))
                        a_py = _coerce_float(alt_fmt.get("answer"))
                        extra_notes.append(
                            f"Dual-path SQL+Python disagreement: sql={formatted.get('answer')} vs py={alt_fmt.get('answer')}"
                        )
                        if attempt > 0 or (not sem_ok) or (a_sql is not None and abs(a_sql) <= 1e-9):
                            conf = min(conf, 0.42)
                        elif (
                            analysis.expected_type == "percent"
                            and a_sql is not None
                            and a_py is not None
                            and abs(a_py) > 1e-9
                            and abs(a_sql - a_py) > 5.0
                        ):
                            conf = min(conf, 0.45)

                return self._finalize_prediction(qid, formatted, res, attempts, conf, extra_notes=extra_notes)

            if attempt + 1 < self.config.max_sql_retries:
                prompt_to_send = self._build_repair_prompt(
                    resolved_question,
                    last_sql_text,
                    f"Kết quả trả {res.row_count} dòng x {len(res.columns)} cột không khớp dạng `{analysis.expected_type}` cần trả.",
                    knowledge,
                    temporal_summary=effective_temp_summary,
                    include_full_schema=True,
                    escalate_to_python=bool(allow_escalation and is_final_repair_next),
                )
                continue

            # Exhausted SQL retries -> optional compact LLM formatter fallback
            if self.config.enable_llm_formatter_fallback and res.row_count > 0:
                fallback = self._fallback_llm_format(resolved_question, analysis, res)
                if fallback is not None and fallback.get("type") != "abstain":
                    conf = max(0.50, 0.72 - 0.12 * attempt)
                    return self._finalize_prediction(qid, fallback, res, attempts, conf)

        return AgentResult(
            question_id=qid,
            prediction={"id": qid, "type": "abstain"},
            confidence=0.25,
            sql=last_sql_text,
            sql_attempts=attempts,
            notes=["Could not verify output format confidently; abstained."],
        )

