from server.llm.evaluator._imports import *  # noqa: F401,F403

def evaluate_execution(
    user_query: str,
    sql_query: str,
    df: Optional[pd.DataFrame],
    schema_context: str = "",
    plan: Optional[Dict[str, Any]] = None,
    lang: str = "vi"
) -> Dict[str, Any]:
    """Kiểm định chất lượng toàn diện của kết quả truy vấn SQL:
    Trả về đánh giá chi tiết theo 4 tiêu chí, kết luận PASS / FAIL, điểm chất lượng (0 - 100),
    lời bình luận chuyên môn (critique) và hướng dẫn sửa đổi có định hướng (actionable_feedback).
    """
    is_en = (lang == "en")
    q_low = (user_query or "").lower()
    sql_low = (sql_query or "").lower()
    schema_low = (schema_context or "").lower()
    is_employees_db = (
        any(k in schema_low for k in ["dept_emp", "dept_manager", "departments", "employees", "titles", "salaries", "hire_date"])
        and not any(k in schema_low for k in ["san_pham", "khach_hang", "don_hang", "chi_tiet_don_hang", "film_id", "rental_id", "boxes", "cost_per_box"])
    )
    is_choco_db = (
        any(k in schema_low for k in ["spid", "geoid", "cost_per_box", "salesperson", "boxes"])
        and not any(k in schema_low for k in ["san_pham", "khach_hang", "don_hang", "chi_tiet_don_hang"])
    )

    criteria = {
        "semantic_alignment": {"passed": True, "detail": "Đã trả về đúng thực thể và thuộc tính mục tiêu." if not is_en else "Entities and target attributes correctly matched."},
        "temporal_validity": {"passed": True, "detail": "Mốc thời gian và trạng thái công tác hợp lệ." if not is_en else "Timeframe and active employment status valid."},
        "comparative_sufficiency": {"passed": True, "detail": "Đầy đủ các vế đối chiếu và cực trị." if not is_en else "All comparison dimensions and extreme benchmarks satisfied."},
        "data_health": {"passed": True, "detail": "Dữ liệu trả về lành mạnh, không rỗng." if not is_en else "Returned data healthy and non-empty."}
    }

    fails = []
    actionable_feedbacks = []

    try:
        from server.llm.datamate_bridge import detect_legacy_schema_gap
        schema_gap = detect_legacy_schema_gap(
            user_query=user_query,
            engine=None,
            schema_context=schema_context,
            lang=lang,
        )
    except Exception:
        schema_gap = None

    if schema_gap:
        criteria["semantic_alignment"]["passed"] = False
        criteria["semantic_alignment"]["detail"] = schema_gap
        return {
            "verdict": "UNANSWERABLE_BLOCKED",
            "score": 0,
            "criteria": criteria,
            "critique": schema_gap,
            "actionable_feedback": f"UNANSWERABLE: {schema_gap}",
            "fails_count": 1,
        }

    from server.engine.sql_executor import norm_vn as _ev_norm_vn

    _ev_qn_ascii = _ev_norm_vn(user_query or "")
    _asked_hr_lifecycle = bool(
        re.search(
            r"\b(?:nghi\s+viec|thoi\s+viec|nghi\s+huu|sa\s+thai|nghi\s+phep|thu\s+viec|thuc\s+tap|hop\s+dong\s+lao\s+dong|resign(?:ed|ation)?|attrition|turnover|terminat(?:ed|ion)|layoff|probation|intern(?:ship)?)\b",
            _ev_qn_ascii,
        )
    )
    if _asked_hr_lifecycle:
        _ev_sql_low = (sql_query or "").lower()
        _has_hr_filter_sql = any(
            tok in _ev_sql_low
            for tok in (
                "to_date",
                "end_date",
                "leave_date",
                "resign",
                "terminat",
                "attrition",
                "status",
                "active",
                "contract",
                "probation",
                "nghi_viec",
                "thoi_viec",
                "trang_thai",
            )
        )
        if not _has_hr_filter_sql:
            from server.llm.datamate_bridge import _collect_schema_tables_and_cols

            _tbls = _collect_schema_tables_and_cols(schema_context=schema_context)
            _non_tkt = {c for t, cols in _tbls.items() if "ticket" not in t for c in cols}
            _hr_tbl_cols = {
                c
                for t, cols in _tbls.items()
                if re.search(r"(?:emp|staff|people|hr|nhan|salari|salary|dept|title|cham_?cong)", t)
                and "ticket" not in t
                for c in cols
            }
            _schema_supports_hr = any(
                re.search(
                    r"(?:to_?date|end_?date|leave_?date|resign|terminat|attrition|nghi_?viec|thoi_?viec|is_?active|probation|contract|employment_?status)",
                    c,
                )
                for c in _non_tkt
            ) or any(re.search(r"(?:status|trang_?thai|tinh_?trang|active)", c) for c in _hr_tbl_cols)
            if not _schema_supports_hr:
                msg = (
                    "Data schema lacks employee attrition/status/contract columns required to answer this HR lifecycle question."
                    if lang == "en"
                    else "CSDL hiện tại không có cột trạng thái/ngày nghỉ việc, thử việc hay hợp đồng nhân sự để trả lời chính xác câu hỏi này."
                )
                criteria["semantic_alignment"]["passed"] = False
                criteria["semantic_alignment"]["detail"] = msg
                return {
                    "verdict": "UNANSWERABLE_BLOCKED",
                    "score": 0,
                    "criteria": criteria,
                    "critique": msg,
                    "actionable_feedback": f"UNANSWERABLE: {msg}",
                    "fails_count": 1,
                }
            msg = (
                "SQL dropped the required HR status/end-date filter (e.g., to_date/resignation/probation) from the WHERE clause."
                if lang == "en"
                else "Câu SQL đã bỏ sót điều kiện lọc trạng thái nhân sự (ví dụ: to_date/nghỉ việc/thử việc) trong mệnh đề WHERE."
            )
            criteria["semantic_alignment"]["passed"] = False
            criteria["semantic_alignment"]["detail"] = msg
            return {
                "verdict": "FAIL",
                "score": 30,
                "criteria": criteria,
                "critique": msg,
                "actionable_feedback": msg,
                "fails_count": 1,
            }

    from server.llm.datamate_bridge import get_ungrounded_headcount_tokens

    _ungrounded_hr = get_ungrounded_headcount_tokens(user_query, schema_context)
    if _ungrounded_hr:
        _sql_low_chk = (sql_query or "").lower()
        _sql_norm = _ev_norm_vn(sql_query or "")
        _has_extra_join = " join " in _sql_low_chk
        _sql_no_empty_team = re.sub(r"\b[a-z_]*\.?team\s*(?:!=|<>)\s*''|\b[a-z_]*\.?team\s+is\s+not\s+null", "", _sql_low_chk)
        _has_literal_filter = bool(re.search(r"(?:=|like\b|in\s*\(|>=|<=|>|<|between\b)", _sql_no_empty_team))
        if (not any(tok in _sql_norm for tok in _ungrounded_hr)) and (not _has_extra_join) and (not _has_literal_filter):
            tokens_disp = ", ".join(sorted(_ungrounded_hr)[:4])
            msg = (
                f"Data schema contains no columns or values for requested staff attribute ({tokens_disp})."
                if lang == "en"
                else f"CSDL hiện tại không ghi nhận thông tin về thuộc tính nhân sự được hỏi ({tokens_disp}) nên không thể thống kê chính xác."
            )
            criteria["semantic_alignment"]["passed"] = False
            criteria["semantic_alignment"]["detail"] = msg
            return {
                "verdict": "UNANSWERABLE_BLOCKED",
                "score": 0,
                "criteria": criteria,
                "critique": msg,
                "actionable_feedback": f"UNANSWERABLE: {msg}",
                "fails_count": 1,
            }

    # -------------------------------------------------------------
    # PILLAR 1: DATA HEALTH & CARDINALITY (TÍNH LÀNH MẠNH CỦA DỮ LIỆU)
    # -------------------------------------------------------------
    if df is None or df.empty:
        criteria["data_health"]["passed"] = False
        msg = "Kết quả truy vấn rỗng (0 dòng dữ liệu)." if not is_en else "Query returned 0 rows of data."
        criteria["data_health"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "Câu lệnh SQL trả về 0 dòng. Cần kiểm tra lại điều kiện WHERE (nới lỏng chuỗi lọc, thay CURRENT_DATE() bằng mốc lịch sử tối đa, bỏ điều kiện năm không tồn tại)."
            if not is_en else "Query returned 0 rows. Check WHERE clause, replace CURRENT_DATE() with MAX(date), and relax strict string equality."
        )
    return _sp_evaluate_execution_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_evaluate_execution_s2(*, actionable_feedbacks=None, c=None, criteria=None, df=None, fails=None, is_choco_db=None, is_employees_db=None, is_en=None, k=None, msg=None, q_low=None, schema_low=None, sql_low=None, sql_query=None, user_query=None, **_extra):
    if df is not None and not df.empty:
        k, v = _sp_sp_evaluate_execution_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_evaluate_execution_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

