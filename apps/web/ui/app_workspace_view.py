"""Main workspace view (sidebar, dashboard, chat history, starter cards) extracted from app.py."""

import re
import textwrap
import pandas as pd
import streamlit as st
import server.llm.datamate_bridge
from server.shared.i18n import t, get_current_language, set_current_language
from server.database.schema import get_table_names, auto_extract_schema
from server.analytics.heuristics import (
    generate_starter_prompts,
    generate_categorized_starter_prompts,
    generate_dynamic_heuristic_prompts,
    is_non_data_conversational,
)
from apps.web.ui.onboarding import render_onboarding
from apps.web.ui.mobile_nav import render_mobile_bottom_nav
from apps.web.ui.sidebar import perform_connection, render_main_sidebar
from apps.web.ui.components import render_result, render_voice_input_button
from apps.web.ui.crm_dashboard import render_crm_dashboard
from apps.web.ui.app_prompt_runner import execute_prompt_turn


def render_app_workspace() -> None:
    if st.session_state.get("connected") and st.session_state.get("view_mode") == "settings":
        st.session_state["view_mode"] = "chat"
        st.session_state["_open_settings_next"] = True

    if not st.session_state.get("connected"):
        with st.container(key="vx_view_settings"):
            render_onboarding()

    # Đã kết nối: Mọi giao diện & popup giữ trên 1 màn hình làm việc duy nhất như Antigravity
    else:
        # 4.0 Xử lý câu hỏi bằng giọng nói từ Voice Input (nếu chuyển hướng qua URL)
        voice_q = st.query_params.get("voice_q")
        if voice_q:
            st.session_state["pending_prompt"] = str(voice_q)
            try:
                del st.query_params["voice_q"]
            except Exception:
                pass
            st.rerun()

        # 4.1 Hiển thị Sidebar tra cứu Projects (CSDL) & Threads + Mobile Bottom Nav
        render_main_sidebar()
        render_mobile_bottom_nav(connect_fn=perform_connection)
        if st.session_state.pop("_open_create_proj_next", False):
            from apps.web.ui.create_project_modal import show_create_project_dialog

            show_create_project_dialog(connect_fn=perform_connection)
        elif st.session_state.pop("_open_settings_next", False):
            from apps.web.ui.settings_modal import show_settings_dialog

            show_settings_dialog(connect_fn=perform_connection)

        if st.session_state.get("view_mode", "chat") == "chat":
            import html as _html
            from server.database.project_store import create_project_thread, slugify_project_id
            from server.shared.column_labels import clean_vn_display_text

            _is_en_ws = get_current_language() == "en"
            _raw_pid = str(st.session_state.get("active_project_id") or st.session_state.get("db_name") or "workspace")
            _ap_id = _html.escape(_raw_pid)
            _hist_tmp = st.session_state.get("history") or []
            _th_lbl_raw = (
                clean_vn_display_text(str(_hist_tmp[0].get("query") or "").strip())[:48]
                if (_hist_tmp and isinstance(_hist_tmp[0], dict) and _hist_tmp[0].get("query"))
                else ("New thread" if _is_en_ws else "Thread mới")
            )
            _th_lbl = _html.escape(_th_lbl_raw)
            c_crumb, c_new_th = st.columns([0.84, 0.16], vertical_alignment="center")
            with c_crumb:
                st.markdown(
                    f'<div style="min-width:0;padding:2px 0 8px 0;font-size:0.78rem;color:#94A3B8;'
                    f'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">'
                    f'<strong style="color:#E2E8F0;font-weight:600;">{_ap_id}</strong> &nbsp;/&nbsp; {_th_lbl}</div>',
                    unsafe_allow_html=True,
                )
            with c_new_th:
                if st.button(
                    "+ Thread",
                    key="ws_btn_new_thread",
                    type="secondary",
                    use_container_width=True,
                ):
                    _pid_slug = slugify_project_id(_raw_pid)
                    _new_th = create_project_thread(_pid_slug)
                    st.session_state["active_project_id"] = _pid_slug
                    st.session_state["session_id"] = _new_th["session_id"]
                    st.session_state["history"] = []
                    st.session_state["query_cache"] = {}
                    st.session_state["focused_turn_idx"] = None
                    st.session_state["view_mode"] = "chat"
                    st.rerun()
            st.markdown(
                '<hr style="margin: 6px 0 12px 0; border: none; border-top: 1px solid rgba(255,255,255,0.07);" />',
                unsafe_allow_html=True,
            )


        def _format_user_chat_display(query: str) -> str:
            if not query:
                return ""
            q_strip = query.strip()
            if q_strip.startswith("BÁO CÁO CHUYÊN SÂU TỪ SENIOR LEAD DATA ANALYST:"):
                import re
                m = re.search(r"Thời gian khảo sát:\s*([^\n]+)", q_strip)
                t_str = f" ({m.group(1).strip()})" if m else ""
                return f"**Yêu cầu Lập Kế Hoạch & Soạn Thảo Nghị Quyết Chiến Lược Ban Điều Hành{t_str}**"
            return query

        history = st.session_state.get("history", [])
        if history and st.session_state.get("engine") is not None:
            try:
                from server.llm.agent import (
                    auto_fix_chocolates_half_year_comparison_query,
                    auto_fix_chocolates_consecutive_growth_streak_query,
                    auto_fix_chocolates_new_products_query,
                    auto_fix_chocolates_monthly_spread_query,
                    auto_fix_chocolates_quarterly_growth_comparison_query,
                    auto_fix_chocolates_top_rankings_query,
                )
                from server.database.query_runner import read_sql_capped
                from server.analytics.anomaly import analyze_data_anomalies
                from server.analytics.heuristics import split_insight_sections
                _eng = st.session_state.get("engine")
                _dial = st.session_state.get("db_dialect", "MySQL")
                for _turn in history:
                    if not isinstance(_turn, dict):
                        continue
                    if st.session_state.get("datamate_knowledge") is not None or _turn.get("is_datamate_turn"):
                        _dm_know = st.session_state.get("datamate_knowledge")
                        _q_dm = str(_turn.get("query") or "")
                        _sql_dm = str(_turn.get("sql") or "")
                        if _dm_know is not None and _q_dm and _turn.get("df") is not None:
                            from server.engine.agent import check_preflight_unanswerable, classify_expected_type
                            from server.llm.datamate_bridge import _governance_notice, resolve_interactive_as_of_date

                            _as_of_dm = resolve_interactive_as_of_date(_dm_know)
                            _pref_reason = check_preflight_unanswerable(
                                _q_dm,
                                _as_of_dm,
                                _dm_know,
                                classify_expected_type(_q_dm),
                            )
                            if _pref_reason:
                                _turn["df"] = None
                                _turn["sql"] = None
                                _turn["insights"] = None
                                _turn["anomalies_info"] = None
                                _turn["datamate_prediction"] = None
                                _turn["explanation"] = _governance_notice(
                                    "Dữ liệu không đủ thông tin để trả lời chính xác",
                                    "Insufficient data to answer reliably",
                                    _pref_reason,
                                    _turn.get("lang", "vi"),
                                )
                                _turn["evaluator"] = {
                                    "verdict": "UNANSWERABLE_BLOCKED",
                                    "score": 100,
                                    "critique": _pref_reason,
                                }
                                continue
                        if _dm_know is not None and _q_dm and _sql_dm:
                            from server.engine.agent import classify_expected_type, format_sql_result, rewrite_ranked_entity_sql
                            from server.engine.sql_executor import execute_sql_safe
                            from server.llm.datamate_bridge import _format_answer_banner

                            _sql_dm_fixed = rewrite_ranked_entity_sql(_sql_dm, _q_dm, use_round_half_up=True)
                            if _sql_dm_fixed != _sql_dm:
                                _res_dm = execute_sql_safe(
                                    _dm_know.workspace.open_connection,
                                    _sql_dm_fixed,
                                    valid_tables=_dm_know.valid_tables,
                                    max_rows=500,
                                    timeout_seconds=8.0,
                                )
                                if _res_dm.ok and _res_dm.rows:
                                    _df_dm = pd.DataFrame(_res_dm.rows, columns=_res_dm.columns)
                                    _an_dm = classify_expected_type(_q_dm)
                                    _fmt_dm = format_sql_result(_res_dm, _an_dm, _q_dm)
                                    _turn["sql"] = _res_dm.sql or _sql_dm_fixed
                                    _turn["df"] = _df_dm
                                    _turn["datamate_prediction"] = _fmt_dm
                                    _turn["explanation"] = _format_answer_banner(_fmt_dm, _an_dm, _turn.get("lang", "vi"), sql_res=_res_dm)
                                    _sec_dm = split_insight_sections("", df=_df_dm, user_query=_q_dm, is_en=(_turn.get("lang") == "en"))
                                    _turn["insights"] = (
                                        f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{_sec_dm['anomaly']}\n\n"
                                        f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{_sec_dm['hypothesis']}\n\n"
                                        f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{_sec_dm['action_plan']}"
                                    )
                        if _turn.get("df") is not None and len(_turn["df"]) == 1 and "Thực thể Trọng tâm:" in (_turn.get("insights") or ""):
                            _sec_dm = split_insight_sections("", df=_turn["df"], user_query=_q_dm, is_en=(_turn.get("lang") == "en"))
                            _turn["insights"] = (
                                f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{_sec_dm['anomaly']}\n\n"
                                f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{_sec_dm['hypothesis']}\n\n"
                                f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{_sec_dm['action_plan']}"
                            )
                        if _dm_know is not None and _turn.get("df") is not None and not _turn["df"].empty:
                            from server.analytics.heuristics import ensure_continuous_daily_series
                            _df_before_fill = _turn["df"]
                            _df_filled = ensure_continuous_daily_series(
                                _df_before_fill,
                                user_query=_q_dm,
                                min_date=_dm_know.data_min_date,
                                max_date=_dm_know.data_max_date,
                            )
                            if len(_df_filled) > len(_df_before_fill):
                                _turn["df"] = _df_filled
                                _sec_dm = split_insight_sections("", df=_df_filled, user_query=_q_dm, is_en=(_turn.get("lang") == "en"))
                                _turn["insights"] = (
                                    f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{_sec_dm['anomaly']}\n\n"
                                    f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{_sec_dm['hypothesis']}\n\n"
                                    f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{_sec_dm['action_plan']}"
                                )
                        if _dm_know is not None:
                            from server.llm.datamate_bridge import build_datamate_suggested_questions

                            _cur_fups = [str(f).lower() for f in (_turn.get("followups") or [])]
                            _has_legacy_static = any(
                                ("tổng doanh thu và số đơn hợp lệ trong tháng" in f)
                                or ("ngày nào có doanh thu cao nhất trong tháng" in f)
                                for f in _cur_fups
                            )
                            if not _cur_fups or _has_legacy_static:
                                _turn["followups"] = build_datamate_suggested_questions(
                                    _dm_know,
                                    lang=_turn.get("lang", "vi"),
                                    user_query=_q_dm,
                                    df=_turn.get("df"),
                                    sql=str(_turn.get("sql") or ""),
                                    asked_queries=[str(h.get("query") or "") for h in history if isinstance(h, dict) and h.get("query")],
                                )
                        continue
                    _q = str(_turn.get("query") or "")
                    _sql_orig = str(_turn.get("sql") or "")
                    if not _q:
                        continue
                    if is_non_data_conversational(_q):
                        _turn["df"] = None
                        _turn["sql"] = None
                        _turn["insights"] = None
                        _turn["anomalies_info"] = None
                        _turn["agent_trace"] = None
                        continue
                    _sql_new = _sql_orig
                    _sql_new = auto_fix_chocolates_half_year_comparison_query(_sql_new, _q, dialect=_dial)
                    _sql_new = auto_fix_chocolates_consecutive_growth_streak_query(_sql_new, _q, dialect=_dial)
                    _sql_new = auto_fix_chocolates_new_products_query(_sql_new, _q, dialect=_dial)
                    _sql_new = auto_fix_chocolates_monthly_spread_query(_sql_new, _q, dialect=_dial)
                    _sql_new = auto_fix_chocolates_quarterly_growth_comparison_query(_sql_new, _q, dialect=_dial)
                    _sql_new = auto_fix_chocolates_top_rankings_query(_sql_new, _q, dialect=_dial)
                    if _sql_new and _sql_new != _sql_orig:
                        _df_new, _ = read_sql_capped(_sql_new, _eng)
                        if _df_new is not None and not _df_new.empty:
                            _turn["sql"] = _sql_new
                            _turn["df"] = _df_new
                            _turn["explanation"] = None
                            _turn["anomalies_info"] = analyze_data_anomalies(_df_new)
                            _sec = split_insight_sections("", df=_df_new, user_query=_q, is_en=(_turn.get("lang") == "en"))
                            _turn["insights"] = (
                                f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{_sec['anomaly']}\n\n"
                                f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{_sec['hypothesis']}\n\n"
                                f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{_sec['action_plan']}"
                            )
                    else:
                        _ins = _turn.get("insights") or ""
                        if ("Đơn vị/ngạch" in _ins or "cho từng thành viên trong" in _ins) and _turn.get("df") is not None and not _turn["df"].empty:
                            _sec = split_insight_sections("", df=_turn["df"], user_query=_q, is_en=(_turn.get("lang") == "en"))
                            _turn["insights"] = (
                                f"### 2.1. Phát hiện Bất thường & Xu hướng Chính\n{_sec['anomaly']}\n\n"
                                f"### 2.2. Giả thuyết & Nguyên nhân Tiềm năng\n{_sec['hypothesis']}\n\n"
                                f"### 2.3. Kế hoạch Hành động & Đề xuất Ưu tiên\n{_sec['action_plan']}"
                            )
            except Exception:
                pass
        focused_turn_idx = st.session_state.get("focused_turn_idx", None)
        view_mode = st.session_state.get("view_mode", "chat")

        # Tiếp nhận câu hỏi từ Chat Input hoặc Pending Prompt (từ Thẻ Starter / Gợi ý tiếp nối)
        has_active_conversation = bool(history) or (focused_turn_idx is not None)
        pending_prompt = st.session_state.get("pending_prompt") or st.session_state.get("submitted_query")

        # Chỉ hiển thị chat_input ở chân trang khi ĐÃ CÓ lịch sử trò chuyện hoặc đang ở chế độ Chat
        user_input = None
        if has_active_conversation and view_mode == "chat":
            chat_placeholder = "Ask Veraxus..." if st.session_state.get("lang", "vi") == "en" else "Hỏi Veraxus..."
            user_input = st.chat_input(chat_placeholder)

        prompt_to_run = pending_prompt or user_input

        # Khi có câu hỏi mới sắp tính toán, chuyển thẳng sang chế độ Chat & gỡ focus cũ TRƯỚC khi render
        # để tránh hiển thị banner focus cũ hoặc giữ các phần tử thừa của Dashboard/Welcome ở phía dưới.
        execute_prompt_turn(
            prompt_to_run=prompt_to_run,
            format_user_display=_format_user_chat_display,
            history=history,
            focused_turn_idx=focused_turn_idx,
            view_mode=view_mode,
            has_active_conversation=has_active_conversation,
        )
