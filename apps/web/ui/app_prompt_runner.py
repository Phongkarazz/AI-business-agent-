"""Chat prompt execution runner extracted from app.py."""

import time
import streamlit as st
import server.llm.agent
import server.llm.datamate_bridge
from server.shared.i18n import t, get_current_language
from server.database.schema import auto_extract_schema, get_table_names
from server.analytics.heuristics import (
    is_non_data_conversational,
    generate_categorized_starter_prompts,
    generate_dynamic_heuristic_prompts,
)
from apps.web.ui.branding import render_veraxus_logo_svg
from apps.web.ui.components import (
    render_result,
    render_voice_input_button,
    render_veraxus_loading_html,
    render_loading_stale_guard_css,
)
from apps.web.ui.crm_dashboard import render_crm_dashboard
from apps.web.ui.welcome_view import render_antigravity_welcome


def execute_prompt_turn(
    prompt_to_run,
    format_user_display,
    *,
    history=None,
    focused_turn_idx=None,
    view_mode: str = "chat",
    has_active_conversation: bool = False,
) -> None:
    if history is None:
        history = st.session_state.get("history", [])
    curr_lang = get_current_language()
    if prompt_to_run:
        focused_turn_idx = None
        st.session_state["focused_turn_idx"] = None
        view_mode = "chat"
        st.session_state["view_mode"] = "chat"

    # Mỗi màn hình ngoài Chat (Dashboard / Evolution / Focused / Welcome) được gói trong 1 st.container()
    # duy nhất ở slot main[1], nên khi chuyển sang Chat (st.chat_message ở main[1]), Streamlit thay thế
    # toàn bộ cây DOM cũ ngay lập tức (0ms) thay vì để lại bóng mờ (stale) phía dưới lúc đang tính toán.
    if view_mode == "dashboard" and not prompt_to_run:
        with st.container():
            render_crm_dashboard()
    elif view_mode == "evolution" and not prompt_to_run:
        with st.container():
            from apps.web.ui.evolution_dashboard import render_evolution_dashboard
            render_evolution_dashboard()

    # 4.2 Hiển thị câu hỏi được chọn trực tiếp (Direct Focus View) hoặc toàn bộ hội thoại
    elif focused_turn_idx is not None and 0 <= focused_turn_idx < len(history):
        with st.container():
            turn = history[focused_turn_idx]
            col_focus1, col_focus2 = st.columns([5, 1])
            with col_focus1:
                disp_title = format_user_display(turn['query'])
                st.info(f"**Đang xem câu hỏi số {focused_turn_idx + 1}**: *\"{disp_title}\"*")
            with col_focus2:
                if st.button("Xem tất cả", use_container_width=True, key="btn_exit_focus_top", type="secondary", help="Quay lại xem toàn bộ đoạn hội thoại"):
                    st.session_state["focused_turn_idx"] = None
                    st.rerun()

            st.chat_message("user").markdown(
                f'<div class="vx-user-msg">{format_user_display(turn["query"])}</div>',
                unsafe_allow_html=True,
            )
            with st.chat_message("assistant"):
                try:
                    render_result(turn, turn_id=f"focused_{focused_turn_idx}")
                except Exception as e:
                    st.error(f"Có lỗi khi hiển thị kết quả lượt này: {e}")
                    if st.button("Tải lại lượt này", key=f"retry_focus_{focused_turn_idx}"):
                        st.rerun()
    elif history:
        # Hiển thị toàn bộ lịch sử hội thoại
        for i, turn in enumerate(history):
            st.chat_message("user").markdown(
                f'<div class="vx-user-msg">{format_user_display(turn["query"])}</div>',
                unsafe_allow_html=True,
            )
            with st.chat_message("assistant"):
                try:
                    render_result(turn, turn_id=f"hist{i}")
                except Exception as e:
                    st.error(f"Có lỗi khi hiển thị kết quả lượt này: {e}")
                    if st.button("Tải lại lượt này", key=f"retry_hist_{i}"):
                        st.rerun()

    # 4.3 Màn hình Khám phá Dữ liệu (scoped strictly to vx_welcome_starter)
    if not history and focused_turn_idx is None and not prompt_to_run and view_mode == "chat":
        with st.container(key="vx_welcome_starter"):
            engine = st.session_state.get("engine")
            render_antigravity_welcome(
                engine=engine,
                tables=get_table_names(engine),
                schema_context=st.session_state.get("schema_context", ""),
                provider_name=str(st.session_state.get("provider", "Ollama")),
                model_disp=str(st.session_state.get("model_name", "qwen2.5-coder:3b")),
                curr_lang=get_current_language(),
            )

    # Gắn micro vào chat_input sau cùng khi đang ở chế độ Chat nghỉ (không chặn slot main[1])
    if has_active_conversation and view_mode == "chat" and not prompt_to_run:
        render_voice_input_button(compact=True)

    if prompt_to_run:
        # Xóa pending prompt và reset focus view, chuyển về chế độ chat
        st.session_state["pending_prompt"] = None
        st.session_state["submitted_query"] = None
        st.session_state["focused_turn_idx"] = None
        st.session_state["view_mode"] = "chat"

        cache_key = prompt_to_run.strip().lower()
        cached = st.session_state.get("query_cache", {}).get(cache_key)

        # Nếu là câu hỏi giao tiếp phi dữ liệu hoặc cache cũ vô tình dính df/sql, bỏ qua cache cũ
        if is_non_data_conversational(prompt_to_run) or (cached and is_non_data_conversational(cached.get("query", "")) and cached.get("df") is not None):
            cached = None

        # Bỏ qua cache nếu câu hỏi chạm ngưỡng schema không đủ thông tin nhưng cache cũ lại lưu DataFrame
        if cached and cached.get("df") is not None:
            _dm_know_cur = st.session_state.get("datamate_knowledge")
            if _dm_know_cur is not None:
                from server.engine.agent import check_preflight_unanswerable, classify_expected_type
                if check_preflight_unanswerable(
                    prompt_to_run,
                    server.llm.datamate_bridge.resolve_interactive_as_of_date(_dm_know_cur),
                    _dm_know_cur,
                    classify_expected_type(prompt_to_run),
                ):
                    cached = None
            if cached and server.llm.datamate_bridge.detect_legacy_schema_gap(
                prompt_to_run,
                engine=st.session_state.get("engine"),
                schema_context=st.session_state.get("schema_context", ""),
                lang=get_current_language(),
            ):
                cached = None

        _asked_queries = [
            str(h.get("query") or "").strip()
            for h in st.session_state.get("history", [])
            if isinstance(h, dict) and h.get("query")
        ]

        if st.session_state.get("enable_cache", True) and cached and not cached.get("error"):
            result = dict(cached)
            _dm_know_hit = st.session_state.get("datamate_knowledge")
            if _dm_know_hit is not None:
                result["followups"] = server.llm.datamate_bridge.build_datamate_suggested_questions(
                    _dm_know_hit,
                    lang=result.get("lang") or get_current_language(),
                    user_query=prompt_to_run,
                    df=result.get("df"),
                    sql=str(result.get("sql") or ""),
                    asked_queries=_asked_queries,
                )
            elif result.get("df") is not None and not result["df"].empty:
                result["followups"] = server.llm.agent.generate_grounded_fallback_followups(
                    result["df"],
                    schema_context=st.session_state.get("schema_context", ""),
                    current_query=prompt_to_run,
                    lang=result.get("lang") or get_current_language(),
                    asked_queries=_asked_queries,
                )
            st.session_state["history"].append(result)
            try:
                from server.database.session_store import append_turn, create_session
                _sid = st.session_state.get("session_id")
                _src = str(st.session_state.get("active_project_id") or st.session_state.get("db_name") or "demo_chocolate")
                if not _sid:
                    _sid = create_session(source=_src)["session_id"]
                    st.session_state["session_id"] = _sid
                append_turn(_sid, result, source=_src)
            except Exception:
                pass
            st.chat_message("user").markdown(
                f'<div class="vx-user-msg">{format_user_display(prompt_to_run)}</div>',
                unsafe_allow_html=True,
            )
            with st.chat_message("assistant"):
                render_result(result, turn_id=f"cache_{len(st.session_state['history']) - 1}")
        else:
            from apps.web.ui.stream_renderer import render_streaming_turn

            st.chat_message("user").markdown(
                f'<div class="vx-user-msg">{format_user_display(prompt_to_run)}</div>',
                unsafe_allow_html=True,
            )
            with st.chat_message("assistant"):
                loading_guard_placeholder = st.empty()
                loading_guard_placeholder.markdown(render_loading_stale_guard_css(), unsafe_allow_html=True)
                active_lang = get_current_language()
                current_engine = st.session_state.get("engine")
                current_schema = st.session_state.get("schema_context", "")
                if current_engine and (not current_schema or not current_schema.strip()):
                    current_schema = auto_extract_schema(current_engine)
                    st.session_state["schema_context"] = current_schema

                _req_t0 = time.perf_counter()
                try:
                    result = render_streaming_turn(
                        prompt_to_run=prompt_to_run,
                        format_user_display=format_user_display,
                        current_engine=current_engine,
                        current_schema=current_schema,
                        asked_queries=_asked_queries,
                        active_lang=active_lang,
                        turn_id=f"live_{len(st.session_state.get('history', []))}",
                    )
                    if isinstance(result, dict):
                        _timings = result.setdefault("timings", {})
                        _timings["total_ms"] = round((time.perf_counter() - _req_t0) * 1000, 1)
                        _timings.setdefault("provider", str(st.session_state.get("provider") or ""))
                        _timings.setdefault("model", str(st.session_state.get("model_name") or ""))
                finally:
                    loading_guard_placeholder.empty()
                if not result.get("error"):
                    st.session_state.setdefault("query_cache", {})[cache_key] = result

            st.session_state["history"].append(result)
            try:
                from server.database.session_store import append_turn, create_session
                _sid = st.session_state.get("session_id")
                _src = str(st.session_state.get("active_project_id") or st.session_state.get("db_name") or "demo_chocolate")
                if not _sid:
                    _sid = create_session(source=_src)["session_id"]
                    st.session_state["session_id"] = _sid
                append_turn(_sid, result, source=_src)
            except Exception:
                pass

        # Turn-1 fix: when skipping full-page st.rerun(), mount chat_input once if it wasn't mounted yet
        if not has_active_conversation and view_mode == "chat":
            chat_placeholder = "Ask Veraxus..." if st.session_state.get("lang", "vi") == "en" else "Hỏi Veraxus..."
            follow_input = st.chat_input(chat_placeholder)
            if follow_input and follow_input.strip():
                st.session_state["pending_prompt"] = follow_input.strip()
                st.rerun()

