from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_result_s3(*, anomalies_info=None, df=None, followups=None, has_anomaly=None, is_en=None, k=None, lang=None, result=None, sql_query=None, tab_forecast=None, tab_insight=None, turn_id=None, user_query=None, **_extra):
    with tab_insight:
        title_insight_header = "Business Insights & Action Plan" if is_en else "Phân tích Insight & Kế hoạch Hành động"
        st.subheader(title_insight_header)

        stats = anomalies_info.get("summary_stats", {})
        if stats:
            y_col_stat_raw = str(anomalies_info.get("metric_col") or anomalies_info.get("y_col") or "")
            y_col_stat = y_col_stat_raw.lower()
            is_vnd_money = is_vnd_context_dataframe(df, y_col_stat_raw, sql=str(sql_query or ""))
            is_cur_money = (not is_vnd_money) and any(
                k in y_col_stat
                for k in ["salary", "lương", "revenue", "sales", "cost", "budget", "quỹ", "thu nhập", "amount", "$"]
            )
            prefix = "$" if is_cur_money else ""
            suffix = " đ" if is_vnd_money else ""

            def _fmt_stat(val, is_avg=False):
                if val is None:
                    return "0"
                if not is_avg and abs(val - round(val)) < 1e-5:
                    return f"{prefix}{int(round(val)):,d}{suffix}"
                if is_vnd_money and abs(val) >= 100:
                    return f"{int(round(val)):,d}{suffix}"
                return f"{prefix}{val:,.2f}{suffix}"

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Rows" if is_en else "Số mục", f"{stats.get('count', 0):,}")
            c2.metric("Mean" if is_en else "Trung bình", _fmt_stat(stats.get('mean', 0), is_avg=True))
            c3.metric("Max" if is_en else "Cao nhất", _fmt_stat(stats.get('max', 0)))
            c4.metric("Min" if is_en else "Thấp nhất", _fmt_stat(stats.get('min', 0)))

        if has_anomaly:
            st.markdown("#### Statistical Anomaly Findings:" if is_en else "#### Các phát hiện bất thường từ thuật toán:")
            for f in anomalies_info.get("findings", []):
                st.warning(f"• {f.get('message')}")
        else:
            st.caption(
                "Data distribution is stable with no extreme anomalies detected."
                if is_en else
                "Số liệu phân bổ ổn định, chưa ghi nhận đột biến bất thường."
            )

        insights = result.get("insights", "")
        if insights or (df is not None and not df.empty):
            render_insight_cards(insights, df=df, is_en=is_en, user_query=result.get("query", ""), turn_id=f"tab2_{turn_id}")
        else:
            btn_insight_text = "Generate Executive Insights & Priority Action Plan" if is_en else "Yêu cầu Veraxus phân tích Insight & Đề xuất hành động"
            if st.button(btn_insight_text, key=f"gen_insight_{turn_id}"):
                client = st.session_state.get("client")
                provider = st.session_state.get("provider")
                model_name = st.session_state.get("model_name")
                with st.spinner("Analyzing data and generating executive insights..." if is_en else "Veraxus đang tổng hợp và phân tích dữ liệu chuyên sâu..."):
                    generated = generate_auto_insights(
                        client, provider, model_name, result["query"], df, anomalies_info, lang=lang
                    )
                    if generated:
                        clean_gen = sanitize_insight_markdown(generated)
                        result["insights"] = clean_gen
                        render_insight_cards(clean_gen, df=df, is_en=is_en, user_query=result.get("query", ""), turn_id=f"tab2_gen_{turn_id}")

    # -----------------------------------------------------
    # TAB 3: DỰ BÁO XU HƯỚNG
    # -----------------------------------------------------
    with tab_forecast:
        caption_forecast = (
            "Adaptive time-series forecasting using Holt-Winters & Exponential Smoothing (ETS) with 95% Confidence Interval Ribbon."
            if is_en else
            "Dự báo bằng mô hình thích ứng chuỗi thời gian Holt-Winters & San bằng số mũ (ETS) kèm dải khoảng tin cậy 95%."
        )
        st.caption(caption_forecast)

        periods = st.slider(
            "Forecast Horizon (periods)" if is_en else "Số kỳ dự báo tương lai",
            1, 12, st.session_state.get("forecast_periods", 3),
            key=f"periods_{turn_id}"
        )
        fig_forecast, method = forecast_series(df, periods=periods)
        if fig_forecast is None:
            st.info(method)
        else:
            from apps.web.visualization.responsive_plotly import RESPONSIVE_PLOTLY_CONFIG, apply_responsive_chart_layout
            apply_responsive_chart_layout(fig_forecast)
            col_fc1, col_fc2 = st.columns([5, 1.8])
            with col_fc1:
                st.caption(f"Phương pháp: {method}" if not is_en else f"Method: {method}")
            with col_fc2:
                zoom_fc_clicked = st.button("Phóng to ↗" if not is_en else "Zoom ↗", key=f"btn_zoom_fc_{turn_id}", use_container_width=True, help="Phóng to biểu đồ dự báo & xem phân tích chi tiết" if not is_en else "Expand forecast chart")

            st.plotly_chart(fig_forecast, width='stretch', config=RESPONSIVE_PLOTLY_CONFIG, key=f"forecast_{turn_id}")
            if zoom_fc_clicked:
                from apps.web.visualization.chart_modal import show_chart_zoom_dialog
                show_chart_zoom_dialog(
                    title="Dự Báo Xu Hướng Chuỗi Thời Gian (Time-Series Forecasting)",
                    fig=fig_forecast,
                    df=df,
                    badge=method,
                    explanation="Biểu đồ dự báo chuỗi thời gian dựa trên mô hình thích ứng Holt-Winters / San bằng số mũ (ETS) kèm Dải khoảng tin cậy 95% (Risk Corridor)."
                )

    # 6. Gợi ý Câu hỏi Phân tích Tiếp nối (Follow-up Question Suggestions)
    followups = result.get("followups", [])
    if not followups and df is not None and not df.empty:
        try:
            from server.llm.agent import generate_grounded_fallback_followups
            schema_ctx = st.session_state.get("schema_context", "")
            _hist_qs = [
                str(h.get("query") or "")
                for h in st.session_state.get("history", [])
                if isinstance(h, dict) and h.get("query")
            ]
            followups = generate_grounded_fallback_followups(
                df,
                schema_context=schema_ctx,
                current_query=user_query,
                lang=lang,
                asked_queries=_hist_qs,
            )
            result["followups"] = followups
        except Exception:
            pass

    if followups:
        st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)
        header_fup = "**Gợi ý phân tích tiếp theo** *(Nhấp để chạy ngay):*" if not is_en else "**Suggested Follow-up Questions** *(Click to run):*"
        _render_followup_query_buttons(
            followups,
            turn_id=turn_id,
            header_markdown=header_fup,
            icon="",
            key_prefix="btn_fup",
            max_cols=3,
            is_en=is_en,
        )

    # 7. Đánh giá kết quả & Popover kiểm chứng SQL gọn nhẹ (⋯)
    _user_q = result.get("query", "")
    _sql_q = result.get("sql", "")
    if _user_q and _sql_q:
        render_feedback_learning_bar(
            user_query=_user_q,
            sql_query=_sql_q,
            evaluator_score=result.get("evaluator", {}).get("score", 100) if isinstance(result.get("evaluator"), dict) else 100,
            dialect=st.session_state.get("db_dialect", "MySQL"),
            turn_id=turn_id,
            is_en=is_en,
            result=result,
            df=df,
        )
    elif _sql_q:
        _, c_more_only = st.columns([10.5, 1])
        with c_more_only:
            _render_sql_popover(
                sql_query=_sql_q,
                result=result,
                df=df,
                turn_id=turn_id,
                is_en=is_en,
                allow_edit=False,
            )


def _build_query_scope_summary(
    result: Optional[dict],
    df: Optional[pd.DataFrame],
    sql_query: str,
    is_en: bool = False,
) -> dict:
    """Trích xuất phạm vi bảng, bộ lọc, số bản ghi và thời gian thực thi từ truy vấn SQL thực tế."""
    res = result if isinstance(result, dict) else {}
    sql_str = str(sql_query or "").strip()

    trace = res.get("agent_trace") or {}
    schema_link = trace.get("schema_linking") or {} if isinstance(trace, dict) else {}
    raw_selected = schema_link.get("selected_tables") or [] if isinstance(schema_link, dict) else []

    tables: list[str] = []
    for t in raw_selected:
        t_clean = str(t or "").strip()
        if t_clean and t_clean not in tables:
            tables.append(t_clean)

    if not tables and sql_str:
        cte_names: set[str] = set()
        for cte_match in re.finditer(
            r"(?:\bWITH(?:\s+RECURSIVE)?|\)\s*,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(",
            sql_str,
            flags=re.IGNORECASE,
        ):
            cte_names.add(cte_match.group(1).lower())

        for tbl_match in re.finditer(
            r"\b(?:FROM|JOIN)\s+[`\"\[]?([a-zA-Z_][a-zA-Z0-9_.]*)[`\"\]]?",
            sql_str,
            flags=re.IGNORECASE,
        ):
            raw_tbl = tbl_match.group(1).strip()
            bare_tbl = raw_tbl.lower().split(".")[-1]
            if bare_tbl in cte_names or bare_tbl in {"select", "dual"}:
                continue
            if raw_tbl not in tables:
                tables.append(raw_tbl)

    filters: list[str] = []
    if sql_str:
        sql_low = sql_str.lower()
        has_cancel_excl = bool(
            re.search(
                r"(?:!=|<>|\bnot\s+in\b|\bnot\s+like\b)[^;\n]{0,80}(?:hủy|huy|cancel|trả|refund|void)",
                sql_low,
            )
        )
        if has_cancel_excl:
            filters.append("Cancelled/returned excluded" if is_en else "Đã loại đơn hủy/trả")

        if "9999-01-01" in sql_low:
            filters.append("Active records only" if is_en else "Chỉ tính nhân sự đang làm việc")

        sql_no_active = sql_low.replace("9999-01-01", "")
        where_clauses = re.findall(
            r"\bwhere\b([\s\S]*?)(?:\bgroup\s+by\b|\border\s+by\b|\blimit\b|\bhaving\b|\bunion\b|$)",
            sql_no_active,
        )
        where_region = "\n".join(where_clauses)
        has_date_filter = bool(
            where_region
            and re.search(
                r"(?:['\"](?:19|20)\d{2}-\d{2}(?:-\d{2})?['\"]"
                r"|\b(?:year|month|strftime|date_trunc|date_format|datediff)\s*\("
                r"|\b(?:ngay|date|thang|nam|quarter|year|month|hire_date|from_date|to_date)[a-z0-9_]*\s*(?:=|>=|<=|>|<|\bbetween\b|\blike\b))",
                where_region,
            )
        )
        if has_date_filter:
            filters.append("Date filter applied" if is_en else "Có lọc khoảng thời gian")

    row_count = int(len(df)) if df is not None else 0

    time_str = ""
    exec_time_ms_raw = res.get("execution_time_ms")
    if exec_time_ms_raw is not None:
        try:
            exec_time_ms = float(exec_time_ms_raw)
            if exec_time_ms >= 1000.0:
                time_str = f"{exec_time_ms / 1000.0:.1f}s"
            elif exec_time_ms > 0:
                time_str = f"{exec_time_ms:.0f} ms"
        except (TypeError, ValueError):
            time_str = ""

    evaluator = res.get("evaluator") or {}
    eval_score = evaluator.get("score", 100) if isinstance(evaluator, dict) else 100
    eval_verdict = str(evaluator.get("verdict", "PASS") if isinstance(evaluator, dict) else "PASS").strip().upper()
    audit_warning = ""
    if eval_score < 100 or eval_verdict != "PASS":
        critique = str(evaluator.get("critique", "") if isinstance(evaluator, dict) else "").strip()
        if critique:
            audit_warning = (
                f"Verification notice ({eval_score}/100): {critique}"
                if is_en
                else f"Lưu ý đối chiếu ({eval_score}/100): {critique}"
            )
        else:
            audit_warning = (
                f"Verification notice ({eval_score}/100)"
                if is_en
                else f"Lưu ý đối chiếu ({eval_score}/100)"
            )

    summary_parts: list[str] = []
    if tables:
        summary_parts.append(("Tables: " if is_en else "Bảng: ") + ", ".join(tables))
    if filters:
        summary_parts.append(("Filters: " if is_en else "Bộ lọc: ") + ", ".join(filters))
    summary_parts.append(f"{row_count:,} {'rows' if is_en else 'bản ghi'}")
    if time_str:
        summary_parts.append(time_str)

    return {
        "tables": tables,
        "filters": filters,
        "row_count": row_count,
        "time_str": time_str,
        "audit_warning": audit_warning,
        "summary_line": " · ".join(summary_parts),
    }

