from apps.web.ui.components._imports import *  # noqa: F401,F403

def _render_sql_popover(
    sql_query: str = "",
    result: Optional[dict] = None,
    df: Optional[pd.DataFrame] = None,
    turn_id: str = "main",
    is_en: bool = False,
    allow_edit: bool = False,
    user_query: str = "",
    dialect: str = "MySQL",
    evaluator_score: int = 100,
    logs: Optional[list] = None,
):
    """Hiển thị gọn phạm vi dữ liệu, câu lệnh SQL và tùy chọn chỉnh sửa bên trong nút tĩnh `⋯`."""
    help_label = "Inspect calculation & SQL" if is_en else "Xem cách tính & câu lệnh SQL"
    with st.popover("⋯", help=help_label, use_container_width=True):
        scope = _build_query_scope_summary(result, df, sql_query, is_en=is_en)
        tables_txt = ", ".join(scope["tables"]) if scope["tables"] else ("None" if is_en else "Không xác định")
        filters_txt = ", ".join(scope["filters"]) if scope["filters"] else ("None" if is_en else "Không có")
        rec_txt = f"{scope['row_count']:,} {'rows' if is_en else 'bản ghi'}"
        if scope["time_str"]:
            rec_txt += f" · {scope['time_str']}"

        hdr_lbl = "Scope & Filters" if is_en else "Phạm vi dữ liệu & bộ lọc"
        lbl_tbl = "Tables" if is_en else "Bảng dữ liệu"
        lbl_flt = "Filters" if is_en else "Bộ lọc"
        lbl_rec = "Result" if is_en else "Kết quả"

        scope_html = (
            f'<div style="background: #11141C; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 10px 12px; margin-bottom: 10px; font-size: 0.8rem; line-height: 1.5; color: #CBD5E1;">'
            f'<div style="font-weight: 600; color: #F8FAFC; margin-bottom: 4px;">{html_lib.escape(hdr_lbl)}</div>'
            f'<div><span style="color: #64748B;">{html_lib.escape(lbl_tbl)}:</span> {html_lib.escape(tables_txt)}</div>'
            f'<div><span style="color: #64748B;">{html_lib.escape(lbl_flt)}:</span> {html_lib.escape(filters_txt)}</div>'
            f'<div><span style="color: #64748B;">{html_lib.escape(lbl_rec)}:</span> {html_lib.escape(rec_txt)}</div>'
            f'</div>'
        )
        st.markdown(scope_html, unsafe_allow_html=True)

        if scope["audit_warning"]:
            st.warning(scope["audit_warning"])

        if sql_query:
            st.markdown("**SQL Query**" if is_en else "**Câu lệnh SQL**")
            st.code(sql_query, language="sql")

        if logs and not allow_edit:
            with st.expander("Execution logs" if is_en else "Nhật ký xử lý", expanded=False):
                st.code("\n".join(str(line) for line in logs), language="text")

        if allow_edit and sql_query:
            exp_title = "Edit SQL & Re-run" if is_en else "Chỉnh sửa SQL & chạy lại"
            with st.expander(exp_title, expanded=False):
                edited_sql = st.text_area(
                    "SQL",
                    value=sql_query,
                    height=110,
                    key=f"sql_edit_area_{turn_id}",
                    label_visibility="collapsed",
                )
                custom_note = st.text_input(
                    "Business note (optional)" if is_en else "Ghi chú nghiệp vụ (tùy chọn)",
                    placeholder=(
                        "e.g., Calculate monthly SUM(revenue)..."
                        if is_en
                        else "Ví dụ: Tính SUM(doanh_thu) theo từng tháng..."
                    ),
                    key=f"txt_custom_note_{turn_id}",
                )
                c_run, c_save = st.columns(2, gap="small")
                with c_run:
                    if st.button(
                        "Re-run SQL" if is_en else "Chạy lại SQL",
                        key=f"btn_rerun_{turn_id}",
                        use_container_width=True,
                    ):
                        engine = st.session_state.get("engine")
                        if not engine:
                            st.error("Database engine is not connected." if is_en else "Chưa kết nối database để chạy câu lệnh SQL.")
                        else:
                            from server.database.query_runner import read_sql_capped
                            from server.shared.config import MAX_ROWS_CAP
                            try:
                                new_df, _truncated = read_sql_capped(edited_sql, engine, cap=MAX_ROWS_CAP)
                                if new_df is not None and isinstance(result, dict):
                                    result["sql"] = edited_sql
                                    result["df"] = new_df
                                    result.setdefault("logs", []).append("[SQL Editor] Updated with user-edited SQL.")
                                    st.toast("Updated results with edited SQL." if is_en else "Đã cập nhật kết quả theo SQL mới.")
                                    st.rerun()
                            except Exception as e:
                                st.error(f"SQL execution error: {e}" if is_en else f"Lỗi thực thi SQL: {e}")

                with c_save:
                    if st.button(
                        "Save as template" if is_en else "Lưu làm mẫu",
                        key=f"btn_save_finetune_{turn_id}",
                        type="primary",
                        use_container_width=True,
                    ):
                        sql_to_save = (edited_sql or "").strip() or sql_query.strip()
                        if sql_to_save:
                            try:
                                from server.llm.dynamic_memory import save_learned_case
                                save_learned_case(
                                    user_query=user_query,
                                    sql_query=sql_to_save,
                                    intent_explanation=custom_note.strip() or ("Manually refined query template" if is_en else "Mẫu truy vấn hiệu chỉnh thủ công"),
                                    dialect=dialect,
                                    evaluator_score=100,
                                    rating=1,
                                    source="manual_edit",
                                )
                                st.success("Saved as reusable query template." if is_en else "Đã lưu mẫu truy vấn chuẩn.")
                            except ImportError:
                                pass


def render_feedback_learning_bar(
    user_query: str,
    sql_query: str,
    evaluator_score: int = 100,
    dialect: str = "MySQL",
    turn_id: str = "main",
    is_en: bool = False,
    result: Optional[dict] = None,
    df: Optional[pd.DataFrame] = None,
):
    """Render thanh Đánh giá kết quả tối giản kèm nút tĩnh `⋯` kiểm chứng cách tính & SQL."""
    if not user_query or not sql_query:
        return

    st.markdown("<hr style='margin: 16px 0 10px 0; border: none; border-top: 1px solid rgba(255, 255, 255, 0.07);' />", unsafe_allow_html=True)

    c_hdr, c_btn1, c_btn2, c_more = st.columns([3.4, 1.15, 1.15, 0.55], gap="small", vertical_alignment="center")
    with c_hdr:
        st.markdown(
            "<span style='font-size: 0.84rem; font-weight: 500; color: #94A3B8;'>Đánh giá kết quả phân tích</span>"
            if not is_en else
            "<span style='font-size: 0.84rem; font-weight: 500; color: #94A3B8;'>Rate this analysis</span>",
            unsafe_allow_html=True,
        )

    try:
        from server.llm.dynamic_memory import save_learned_case, record_evolution_event
    except ImportError:
        save_learned_case = None
        record_evolution_event = None

    with c_btn1:
        btn_up_lbl = "👍 Helpful" if is_en else "👍 Hài lòng"
        btn_up_help = "Save this query as a verified template" if is_en else "Lưu kết quả này làm mẫu truy vấn chuẩn"
        if st.button(btn_up_lbl, key=f"btn_thumb_up_{turn_id}", use_container_width=True, help=btn_up_help):
            if save_learned_case:
                save_learned_case(
                    user_query=user_query,
                    sql_query=sql_query,
                    intent_explanation="Người dùng xác thực hài lòng",
                    dialect=dialect,
                    evaluator_score=evaluator_score,
                    rating=1,
                    source="user_feedback",
                )
            st.toast("Saved positive feedback." if is_en else "Đã lưu đánh giá hài lòng.")

    with c_btn2:
        btn_dn_lbl = "👎 Needs fix" if is_en else "👎 Cần sửa"
        btn_dn_help = "Record feedback to improve future queries" if is_en else "Ghi nhận phản hồi để cải thiện truy vấn"
        if st.button(btn_dn_lbl, key=f"btn_thumb_down_{turn_id}", use_container_width=True, help=btn_dn_help):
            if record_evolution_event:
                record_evolution_event("USER_THUMBS_DOWN", user_query, "Người dùng đánh giá kết quả chưa đạt", score=evaluator_score)
            st.toast("Feedback recorded." if is_en else "Đã ghi nhận phản hồi cần chỉnh sửa.")

    with c_more:
        _render_sql_popover(
            sql_query=sql_query,
            result=result,
            df=df,
            turn_id=turn_id,
            is_en=is_en,
            allow_edit=True,
            user_query=user_query,
            dialect=dialect,
            evaluator_score=evaluator_score,
        )


def render_multi_agent_pipeline_ribbon(result: dict, is_en: bool = False):
    """Chỉ hiển thị cảnh báo gọn khi kết quả kiểm định chưa đạt 100/100; ẩn hoàn toàn khi đạt chuẩn."""
    if not result:
        return

    evaluator = result.get("evaluator") or {}
    score = evaluator.get("score", 100) if isinstance(evaluator, dict) else 100
    verdict = str(evaluator.get("verdict", "PASS") if isinstance(evaluator, dict) else "PASS").strip().upper()
    if score >= 100 and verdict == "PASS":
        return

    warn_label = (
        f"Verification notice ({score}/100) — Click ⋯ below to inspect calculation & SQL"
        if is_en
        else f"Lưu ý kiểm định ({score}/100) — Bấm ⋯ bên dưới để đối chiếu cách tính & SQL"
    )
    try:
        raw_ribbon_html = (
            f'<div style="background: rgba(245, 158, 11, 0.08); border: 1px solid rgba(245, 158, 11, 0.25); '
            f'border-radius: 8px; padding: 8px 14px; margin: 2px 0 12px 0; display: flex; align-items: center; '
            f'gap: 8px; font-size: 0.82rem; color: #FBBF24;">'
            f'<span style="display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #F59E0B;"></span>'
            f'<span>{html_lib.escape(warn_label)}</span>'
            f'</div>'
        )
        st.markdown(raw_ribbon_html, unsafe_allow_html=True)
    except Exception:
        pass


def render_veraxus_loading_html(text: str, is_en: Optional[bool] = None) -> str:
    """Hiển thị chỉ báo đang xử lý tối giản (3 chấm xoay vòng + 1 dòng nghiệp vụ tự nhiên)."""
    clean_text = str(text or "").strip()
    low_t = clean_text.lower()

    if is_en is None:
        has_vi = bool(re.search(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", clean_text, re.IGNORECASE))
        has_en_kw = any(
            w in low_t
            for w in (
                "analyzing", "reading", "calculating", "executing", "verifying",
                "checking", "summarizing", "generating", "query", "schema",
                "database", "data", "metrics", "audit", "insights", "pattern",
                "supervisor", "engineer", "advisor", "router", "plan",
            )
        )
        use_en = bool(has_en_kw and not has_vi)
    else:
        use_en = bool(is_en)

    if any(k in low_t for k in ("agent 4", "anomaly", "detective", "dị biệt", "outlier", "forensics", "checking key patterns", "điểm bất thường")):
        display_msg = "Checking key patterns..." if use_en else "Đang kiểm tra điểm bất thường..."
    elif any(k in low_t for k in ("agent 5", "strategy", "advisor", "insight", "khuyến nghị", "tổng hợp", "trực quan", "summarizing")):
        display_msg = "Summarizing insights..." if use_en else "Đang tổng hợp nhận định..."
    elif any(k in low_t for k in ("agent 2", "data engineer", "database engine", "datamate sql", "in-context", "sql", "thực thi", "sinh truy vấn", "calculating", "executing")):
        display_msg = "Calculating metrics..." if use_en else "Đang tính toán số liệu..."
    elif any(k in low_t for k in ("agent 3", "auditor", "evaluator", "kiểm định", "kiểm toán", "audit", "verifying", "đối chiếu")):
        display_msg = "Verifying accuracy..." if use_en else "Đang đối chiếu độ chính xác..."
    elif any(k in low_t for k in ("agent 1", "guard", "schema", "supervisor", "router", "plan", "kế hoạch", "đọc dữ liệu", "phân tích câu hỏi", "reading")):
        display_msg = "Reading your data..." if use_en else "Đang đọc dữ liệu..."
    else:
        display_msg = "Analyzing data..." if use_en else "Đang phân tích dữ liệu..."

    return (
        f'<div class="vx-loading-bar">'
        f'<span class="vx-orbit-dots" aria-hidden="true"><span></span><span></span><span></span></span>'
        f'<span class="vx-loading-text">{display_msg}</span>'
        f'</div>'
    )


def render_loading_stale_guard_css() -> str:
    """Scoped CSS guard mounted strictly while Veraxus is computing a query.

    Hides any stale ghost elements (`data-stale="true"`) and pure-stale layout wrappers
    left behind in the main viewport from a previous view (e.g., Dashboard charts/sliders,
    Welcome cards, or a focused turn) without ever affecting the Sidebar or fresh elements.
    """
    return """<style data-vx-loading-guard="1">
    section[data-testid="stMain"] [data-testid="stElementContainer"][data-stale="true"],
    section[data-testid="stMain"] .element-container[data-stale="true"],
    [data-testid="stMainBlockContainer"] [data-testid="stElementContainer"][data-stale="true"],
    [data-testid="stMainBlockContainer"] .element-container[data-stale="true"] {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
    }
    section[data-testid="stMain"] [data-testid="stLayoutWrapper"]:has([data-stale="true"]):not(:has([data-stale="false"])),
    section[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([data-stale="true"]):not(:has([data-stale="false"])),
    section[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:has([data-stale="true"]):not(:has([data-stale="false"])),
    section[data-testid="stMain"] [data-testid="stChatMessage"]:has([data-stale="true"]):not(:has([data-stale="false"])) {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        border: none !important;
    }
    </style>"""

