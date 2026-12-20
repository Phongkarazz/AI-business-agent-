from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

class _DataMateConsensusMixin:
    def _fallback_llm_format(
        self,
        question: str,
        analysis: QuestionAnalysis,
        sql_res: SQLExecutionResult,
    ) -> Optional[Dict[str, Any]]:
        preview_rows = sql_res.rows[:25]
        prompt = (
            f"Câu hỏi: {question}\n"
            f"Kiểu đáp án yêu cầu: {analysis.expected_type}\n"
            f"Cột kết quả SQL: {sql_res.columns}\n"
            f"Dữ liệu (tối đa 25 dòng đầu / tổng {sql_res.row_count} dòng):\n{preview_rows}\n\n"
            "Chuyển kết quả trên thành JSON đúng chuẩn DataMate:\n"
            '{"type": "...", "answer": ...} hoặc {"type": "abstain"} nếu kết quả SQL chưa đủ căn cứ.\n'
            "Quy tắc: number/percent phải là số JSON thuần (không đơn vị, tiền tròn đồng, % tròn 2 số thập phân); "
            "boolean là true/false; date là YYYY-MM-DD hoặc YYYY-MM; table có keys columns & rows."
        )
        raw = self.backend.generate(
            prompt,
            temperature=0.0,
            max_tokens=256,
            json_mode=self.config.use_json_mode,
        )
        obj = extract_json_object(raw)
        if not obj or "type" not in obj:
            return None
        return obj

    def _run_dual_path_consensus_check(
        self,
        question: str,
        as_of_date: str,
        knowledge: WorkspaceKnowledge,
        analysis: QuestionAnalysis,
        primary_formatted: Dict[str, Any],
        temporal_summary: str,
        entity_matches: Sequence[Tuple[str, str, str]],
    ) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        Independently verify a high-risk scalar numeric/percent answer via Python/Pandas Sandbox
        without leaking the SQL numeric value (avoids anchoring bias).
        Returns (status in {'agree', 'disagree', 'inconclusive'}, formatted_python_result).
        """
        focused_schema = build_focused_schema_prompt(question, knowledge, entity_matches, max_full_tables=6)
        ent_text = (
            "\n".join(f"- {t}.{c} = {v!r}" for t, c, v in entity_matches)
            if entity_matches
            else "(không có)"
        )
        rule_hint = _RULE_CORE
        if analysis.expected_type == "percent":
            rule_hint += "\n- CHÚ Ý TỶ LỆ (%): Trả số % nhân 100.0 làm tròn 2 chữ số (VD 12.45). Nếu đếm tỷ lệ đơn huỷ/trả trên bảng chi tiết nhiều dòng/đơn, phải đếm theo số ĐƠN DUY NHẤT (`nunique`), KHÔNG cộng tiền vào tử số."
        elif re.search(r"\b(?:trung\s+binh|binh\s+quan)\b.*?\bdon\b", normalize_vn_question(question)):
            rule_hint += "\n- CHÚ Ý TRUNG BÌNH TRÊN ĐƠN: Chia tổng tiền cho số ĐƠN DUY NHẤT (`nunique(ma_don)`), KHÔNG chia số dòng chi tiết."

        verify_prompt = (
            "Hãy KIỂM CHỨNG ĐỘC LẬP câu hỏi sau bằng Python/Pandas (`query_df` + `pandas`) trên CSDL SQLite.\n"
            f"Câu hỏi: {question}\n"
            f"Kiểu đáp án: `{analysis.expected_type}`\n"
            f"Mốc thời gian:\n{temporal_summary}\n"
            f"Giá trị khớp trong CSDL:\n{ent_text}\n"
            f"{rule_hint}\n\n"
            f"Lược đồ tóm tắt:\n{focused_schema}\n\n"
            'Trả JSON DUY NHẤT: `{"status": "ok", "python": "df = query_df(...)\\n...\\nresult = ..."}`.\n'
            "Dùng sẵn: `query_df(sql)`, `pd`, `parse_vn_num`, `sum_compound_vn_nums`, `round_half_up`, `norm_vn`."
        )
        try:
            raw_py = self.backend.generate(
                verify_prompt,
                system_prompt="Chỉ trả JSON {\"status\": \"ok\", \"python\": \"...\"} dùng query_df + pandas tính kết quả độc lập, gán vào biến `result`.",
                temperature=0.0,
                max_tokens=min(self.config.sql_max_tokens, 420),
                json_mode=self.config.use_json_mode,
            )
        except Exception:
            return "inconclusive", None

        py_code = extract_python_from_response(raw_py)
        if not py_code:
            return "inconclusive", None

        py_res = execute_python_safe(
            knowledge.workspace.open_connection,
            py_code,
            as_of_date=as_of_date,
            valid_tables=knowledge.valid_tables,
            datetime_columns=tuple(knowledge.datetime_columns),
            max_rows=self.config.max_rows,
            timeout_seconds=min(5.0, self.config.sql_timeout_seconds),
        )
        if not py_res.ok or py_res.row_count == 0:
            return "inconclusive", None

        bounds_ok, _, _ = verify_result_sanity_bounds(
            py_res.sql, py_res, question, knowledge, analysis, entity_matches=entity_matches
        )
        if not bounds_ok:
            return "inconclusive", None

        alt_fmt = format_sql_result(py_res, analysis, question)
        if not alt_fmt or alt_fmt.get("type") != analysis.expected_type:
            return "inconclusive", None

        a1 = _coerce_float(primary_formatted.get("answer"))
        a2 = _coerce_float(alt_fmt.get("answer"))
        if a1 is None or a2 is None:
            return "inconclusive", None

        if (
            abs(a1 - a2) <= 1e-6
            or (analysis.expected_type == "percent" and abs(a1 - a2) <= 0.02)
            or (analysis.expected_type == "number" and max(abs(a1), abs(a2)) >= 1000 and abs(a1 - a2) <= 1.0)
        ):
            return "agree", alt_fmt
        return "disagree", alt_fmt

    def _finalize_prediction(
        self,
        qid: str,
        candidate: Dict[str, Any],
        sql_res: Optional[SQLExecutionResult],
        attempts: int,
        confidence: float,
        extra_notes: Optional[Sequence[str]] = None,
    ) -> AgentResult:
        pred = dict(candidate)
        pred["id"] = qid
        ptype = pred.get("type")
        notes_list = list(extra_notes or ())

        if ptype == "unanswerable":
            reason = pred.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                pred["reason"] = "Dữ liệu không đủ thông tin để kết luận."
            if not is_valid_submission_record(pred):
                return AgentResult(qid, {"id": qid, "type": "abstain"}, 0.0, sql_res.sql if sql_res else "", attempts, "Invalid unanswerable format", notes=notes_list)
            return AgentResult(qid, pred, confidence, sql_res.sql if sql_res else "", attempts, notes=notes_list)

        if ptype == "abstain" or confidence < self.config.abstain_threshold:
            notes_list.insert(0, f"Abstained (confidence={confidence:.2f} < {self.config.abstain_threshold:.2f})")
            return AgentResult(
                question_id=qid,
                prediction={"id": qid, "type": "abstain"},
                confidence=confidence,
                sql=sql_res.sql if sql_res else "",
                sql_attempts=attempts,
                notes=notes_list,
            )

        if not is_valid_submission_record(pred):
            return AgentResult(
                question_id=qid,
                prediction={"id": qid, "type": "abstain"},
                confidence=0.0,
                sql=sql_res.sql if sql_res else "",
                sql_attempts=attempts,
                error="Prediction failed strict DataMate schema check; abstained.",
                notes=notes_list,
            )

        return AgentResult(
            question_id=qid,
            prediction=pred,
            confidence=confidence,
            sql=sql_res.sql if sql_res else "",
            sql_attempts=attempts,
            notes=notes_list,
        )

