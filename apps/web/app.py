"""
Veraxus — Business Analytics Assistant Entry Point.
Featuring standalone Onboarding & Settings, interactive Table Explorer Sidebar,
direct History Inspection, Schema-Grounded Starter Cards, and Follow-up Suggestions.
"""

import importlib
import os
import pathlib
import re
import sys
import textwrap
import time
import streamlit as st


def _read_git_head_sha() -> str:
    """Read current git HEAD SHA in <0.05ms so Streamlit Cloud auto-purges stale sys.modules after git pull."""
    try:
        git_dir = pathlib.Path(__file__).resolve().parents[2] / ".git"
        head_file = git_dir / "HEAD"
        if not head_file.is_file():
            return "nogit"
        raw = head_file.read_text(encoding="utf-8").strip()
        if raw.startswith("ref:"):
            ref_path = git_dir / raw.split(":", 1)[1].strip()
            if ref_path.is_file():
                return ref_path.read_text(encoding="utf-8").strip()[:12]
        return raw[:12]
    except Exception:
        return "unknown"


CACHE_BUILD_ID = "20270101_antigravity_single_screen_v241"
_DEPLOY_SIG = f"{CACHE_BUILD_ID}:{_read_git_head_sha()}"
_PREV_DEPLOY_SIG = getattr(sys, "_veraxus_deploy_sig", None)
if _PREV_DEPLOY_SIG != _DEPLOY_SIG and (_PREV_DEPLOY_SIG is not None or "unittest" not in sys.modules):
    for _mod_k in list(sys.modules):
        if _mod_k in ("apps", "server") or _mod_k.startswith(("apps.", "server.")):
            sys.modules.pop(_mod_k, None)
    importlib.invalidate_caches()
    try:
        st.cache_data.clear()
    except Exception:
        pass
setattr(sys, "_veraxus_deploy_sig", _DEPLOY_SIG)

from apps.web.ui.branding import render_veraxus_logo_svg

# ---------------------------------------------------------
# 1. Cấu hình Trang Streamlit (BẮT BUỘC là lệnh Streamlit đầu tiên)
# ---------------------------------------------------------
st.set_page_config(
    page_title="Veraxus — Trợ lý Phân tích Dữ liệu",
    page_icon=render_veraxus_logo_svg(size=64, prefix="fav"),
    layout="wide",
    initial_sidebar_state="auto"
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


from apps.web.ui.i18n_ui import bind_streamlit_i18n
from server.shared.config_store import register_secrets_provider
from server.llm.client import register_session_llm_resolver
bind_streamlit_i18n()
register_secrets_provider(lambda: getattr(st, 'secrets', None))
register_session_llm_resolver(lambda: (st.session_state.get('client'), st.session_state.get('provider', ''), st.session_state.get('model_name', '')))

import importlib


def _purge_pkg_tree(*pkg_names: str) -> None:
    """Purge modularized package subtrees from sys.modules to recover from partial Streamlit reloads."""
    for pkg_name in pkg_names:
        prefix = pkg_name + "."
        for key in list(sys.modules):
            if key == pkg_name or key.startswith(prefix):
                sys.modules.pop(key, None)
    importlib.invalidate_caches()


import server.shared.i18n
import server.database.crm_queries
import server.database.business_upload
import server.analytics.heuristics
import server.analytics.anomaly
import apps.web.ui.branding
import apps.web.ui.components
import apps.web.ui.sidebar
try:
    import apps.web.ui.crm_dashboard
except ImportError:
    _purge_pkg_tree("server.database.crm_queries", "apps.web.ui.crm_dashboard", "apps.web.visualization")
    import server.database.crm_queries  # noqa: F811
    import apps.web.ui.crm_dashboard  # noqa: F811
import server.llm.prompts
import server.llm.few_shot_selector
import server.llm.router_planner
import server.llm.evaluator
import server.llm.datamate_bridge
import server.llm.agent
import server.llm

# Tự động xóa sạch query cache cũ & hot-reload các submodule khi cập nhật code mới
def _compute_backend_mtime_sig() -> str:
    """Compute a lightweight mtime signature across backend Python modules."""
    root = pathlib.Path(__file__).resolve().parents[2]
    latest_ns = 0
    file_count = 0
    for pkg_dir in ("server", "apps", "ml"):
        base = root / pkg_dir
        if not base.exists():
            continue
        for py_file in base.rglob("*.py"):
            if "__pycache__" in py_file.parts:
                continue
            try:
                st_res = py_file.stat()
                file_count += 1
                if st_res.st_mtime_ns > latest_ns:
                    latest_ns = st_res.st_mtime_ns
            except OSError:
                continue
    return f"{file_count}:{latest_ns}"


CACHE_BUILD_ID = "20261119_datamate_veraxus_v237"
_DEV_HOT_RELOAD = os.environ.get("VERAXUS_DEV_RELOAD", "").strip().lower() in ("1", "true", "yes")
_EFFECTIVE_BUILD_ID = (
    f"{CACHE_BUILD_ID}:{_compute_backend_mtime_sig()}" if _DEV_HOT_RELOAD else CACHE_BUILD_ID
)
_HOT_RELOAD_ORDER = (
    "server.shared.i18n",
    "server.shared.config",
    "server.shared.config_store",
    "server.database.connection",
    "server.database.schema",
    "server.database.query_runner",
    "server.database.demo_data",
    "server.database.crm_queries",
    "server.database.business_upload",
    "server.analytics.heuristics",
    "server.analytics.anomaly",
    "server.analytics.forecasting",
    "server.analytics.export_reports",
    "server.analytics.share_report",
    "apps.web.visualization.charts",
    "apps.web.visualization.crm_dashboard_charts",
    "apps.web.visualization.chart_modal",
    "apps.web.visualization",
    "server.engine.temporal",
    "server.engine.loader",
    "server.engine.schema_context",
    "server.engine.knowledge_store",
    "server.engine.sql_executor",
    "ml.eval.evaluator_pa",
    "ml.eval.splits",
    "server.engine.llm_backend",
    "server.engine.agent",
    "server.engine",
    "server.llm.client",
    "server.llm.sql_sanitizer",
    "server.llm.schema_linker",
    "server.llm.few_shots_data",
    "server.llm.prompts",
    "server.llm.few_shot_selector",
    "server.llm.dynamic_memory",
    "server.llm.router_planner",
    "server.llm.datamate_bridge",
    "server.llm.evaluator",
    "server.llm.agent",
    "server.llm",
    "apps.web.ui.branding",
    "apps.web.ui.state",
    "apps.web.ui.components",
    "apps.web.ui.connection_dialog",
    "apps.web.ui.onboarding",
    "apps.web.ui.sidebar",
    "apps.web.ui.evolution_dashboard",
    "apps.web.ui.crm_dashboard",
)
if _DEV_HOT_RELOAD and getattr(sys, "_veraxus_loaded_build_id", None) != _EFFECTIVE_BUILD_ID:
    for _mod_name in _HOT_RELOAD_ORDER:
        _mod_obj = sys.modules.get(_mod_name)
        if _mod_obj is not None:
            importlib.reload(_mod_obj)
    try:
        st.cache_data.clear()
    except Exception:
        pass
    setattr(sys, "_veraxus_loaded_build_id", _EFFECTIVE_BUILD_ID)

from server.shared.i18n import t, get_current_language, set_current_language
from server.shared.config_store import load_saved_config
from server.database.schema import get_table_names, auto_extract_schema
from server.analytics.heuristics import (
    generate_starter_prompts,
    generate_categorized_starter_prompts,
    is_non_data_conversational
)
from apps.web.ui.state import init_session_state
from apps.web.ui.onboarding import render_onboarding
from apps.web.ui.sidebar import perform_connection, render_main_sidebar
from apps.web.ui.components import (
    render_result,
    render_voice_input_button,
    render_veraxus_loading_html,
    render_loading_stale_guard_css,
)
from apps.web.ui.crm_dashboard import render_crm_dashboard
from server.llm.agent import run_agent

if st.session_state.get("_cache_build_id") != _EFFECTIVE_BUILD_ID:
    st.session_state["_cache_build_id"] = _EFFECTIVE_BUILD_ID
    st.session_state["query_cache"] = {}
    st.session_state["_needs_history_heal"] = True

    # Tự động chữa lành các lượt hội thoại phi dữ liệu trong history (xóa bỏ bảng, biểu đồ, SQL ảo)
    if "history" in st.session_state and st.session_state["history"]:
        cleaned_history = []
        for h in st.session_state["history"]:
            if not isinstance(h, dict):
                continue
            q_text = str(h.get("query", ""))
            if is_non_data_conversational(q_text):
                h["df"] = None
                h["sql"] = None
                h["insights"] = None
                h["anomalies_info"] = None
                h["agent_trace"] = None
                q_low = q_text.lower()
                if any(k in q_low for k in ["ốm", "sốt", "mệt", "đau", "bệnh", "sick", "tired"]):
                    h["explanation"] = (
                        "Tôi rất tiếc khi biết bạn không được khỏe! Bạn hãy nghỉ ngơi nhiều, giữ ấm và uống đủ nước ấm để mau hồi phục nhé. "
                        "Tôi là Trợ lý Dữ liệu Kinh doanh Veraxus — khi nào bạn khỏe lại và cần tra cứu, phân tích số liệu, tôi luôn sẵn sàng hỗ trợ bạn!"
                    )
                elif any(k in q_low for k in ["chào", "xin chào", "hello", "hi", "hey"]):
                    h["explanation"] = "Xin chào bạn! Tôi là Trợ lý Dữ liệu Kinh doanh Veraxus. Bạn cần tra cứu, phân tích hay lập báo cáo số liệu nào hôm nay?"
                elif any(k in q_low for k in ["bạn là ai", "tên gì", "who are you"]):
                    h["explanation"] = "Tôi là Veraxus — AI Data Analyst & Trợ lý Dữ liệu Kinh doanh. Tôi có thể hỗ trợ bạn truy vấn tự động, vẽ biểu đồ và phân tích chuyên sâu các số liệu từ cơ sở dữ liệu doanh nghiệp!"
                else:
                    h["explanation"] = (
                        "**Thông báo từ Trợ lý:** Câu hỏi của bạn nằm ngoài phạm vi cơ sở dữ liệu doanh nghiệp hiện tại. "
                        "Tôi là Trợ lý Dữ liệu Kinh doanh, chuyên hỗ trợ phân tích các thông tin về bán hàng, sản phẩm, nhân sự, đơn hàng và khách hàng.\n\n"
                        "Bạn có thể thử các câu hỏi về doanh số, sản phẩm hoặc thị trường để tôi hỗ trợ nhé!"
                    )
            cleaned_history.append(h)
        st.session_state["history"] = cleaned_history

    try:
        st.cache_data.clear()
    except Exception:
        pass

from apps.web.ui.app_styles import APP_MAIN_CSS
st.markdown(APP_MAIN_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------
# 2. Khởi tạo Session State
# ---------------------------------------------------------
init_session_state()

# ---------------------------------------------------------
# 3. Tự động Kết nối (Auto-Connect on Startup)
# ---------------------------------------------------------
if (
    not st.session_state.get("connected")
    and not st.session_state.get("_auto_connect_attempted", False)
    and not st.session_state.get("_auto_connect_error")
):
    st.session_state["_auto_connect_attempted"] = True
    saved = load_saved_config()

    if saved.get("auto_connect", True):
        provider = saved.get("provider", "OpenRouter")
        if provider == "OpenRouter":
            api_key = saved.get("api_key_openrouter", "")
        elif provider == "Gemini (Google)":
            api_key = saved.get("api_key_gemini", "")
        elif provider == "Ollama (Local AI Offline)":
            api_key = saved.get("api_key_ollama", "") or "ollama"
        else:
            api_key = saved.get("api_key_qwen", "")

        clean_api_key = api_key.strip()
        is_openrouter_key = clean_api_key.startswith("sk-or-v1-")
        effective_provider = "OpenRouter" if is_openrouter_key else provider

        saved_mode_idx = saved.get("data_mode_index", 0)
        custom_workspace_dir = (saved.get("custom_workspace_dir", "") or "").strip() if saved_mode_idx == 2 else ""
        has_custom_ws = bool(custom_workspace_dir and pathlib.Path(custom_workspace_dir).is_dir())
        use_demo = (saved_mode_idx == 0)
        is_mysql_mode = (not use_demo) and (not has_custom_ws)

        db_host = (saved.get("db_host", "") or "").strip()
        db_user = (saved.get("db_user", "") or "").strip()
        db_name = (saved.get("db_name", "") or "").strip()
        run_local = saved.get("run_local", True) or (db_host in ("localhost", "127.0.0.1", ""))

        if is_mysql_mode and run_local and not db_host:
            db_host = "localhost"

        if effective_provider == "Ollama (Local AI Offline)" and not clean_api_key:
            clean_api_key = "ollama"
        has_provider_auth = bool(clean_api_key) or (effective_provider == "Ollama (Local AI Offline)")
        can_connect = has_provider_auth and (use_demo or has_custom_ws or bool(db_user and db_name and (db_host or run_local)))

        if can_connect:
            if effective_provider == "OpenRouter":
                custom_base_url = saved.get("openrouter_base_url", "")
                default_model_for_p = "deepseek/deepseek-chat"
            elif effective_provider == "Gemini (Google)":
                custom_base_url = ""
                default_model_for_p = "gemini-3.7-flash"
            elif effective_provider == "Ollama (Local AI Offline)":
                custom_base_url = saved.get("ollama_base_url", "")
                default_model_for_p = "qwen2.5-coder:3b"
            else:
                custom_base_url = saved.get("qwen_base_url", "")
                default_model_for_p = "qwen-plus"

            target_model = saved.get("model_name") or default_model_for_p
            if effective_provider == "Gemini (Google)" and "deepseek" in target_model.lower():
                target_model = "gemini-3.7-flash"

            mode_label = "Dữ liệu doanh nghiệp" if has_custom_ws else ("SQLite Demo" if use_demo else "MySQL")
            with st.spinner(f"Đang tự động kết nối lại {effective_provider} & {mode_label}..."):
                success, detail = perform_connection(
                    use_demo=use_demo,
                    db_host=db_host if is_mysql_mode else "",
                    db_port=saved.get("db_port", "3306"),
                    db_user=db_user if is_mysql_mode else "",
                    db_pass=saved.get("db_pass", "") if is_mysql_mode else "",
                    db_name=db_name,
                    use_ssl=saved.get("use_ssl", False) if (is_mysql_mode and not run_local) else False,
                    run_local=run_local if is_mysql_mode else False,
                    effective_provider=effective_provider,
                    clean_api_key=clean_api_key,
                    custom_base_url=custom_base_url,
                    selected_model=target_model,
                    schema_context_input="",
                    custom_workspace_dir=custom_workspace_dir,
                )
                if success:
                    st.session_state["view_mode"] = "chat"
                    st.toast(f"Đã tự động kết nối {effective_provider} ({mode_label})")
                    st.rerun()
                else:
                    st.session_state["_auto_connect_error"] = detail
                    st.session_state["view_mode"] = "chat"
                    st.session_state["_open_settings_next"] = True
                    st.rerun()

# Zero-2nd-screen guarantee: if still disconnected on fresh boot, connect default local workspace/demo automatically
if not st.session_state.get("connected") and not st.session_state.get("_fallback_demo_attempted", False):
    st.session_state["_fallback_demo_attempted"] = True
    ok_fb, _ = perform_connection(
        use_demo=True,
        db_host="",
        db_port="3306",
        db_user="",
        db_pass="",
        db_name="demo_chocolate",
        use_ssl=False,
        run_local=False,
        effective_provider="Ollama (Local AI Offline)",
        clean_api_key="ollama",
        custom_base_url="http://localhost:11434/v1",
        selected_model="qwen2.5-coder:3b",
        schema_context_input="",
    )
    if ok_fb:
        st.session_state["view_mode"] = "chat"
        st.rerun()

# ---------------------------------------------------------
# 4. Điều hướng Giao diện (Routing)
# ---------------------------------------------------------
# Nếu chưa kết nối, kết nối thất bại hoặc người dùng đang ở Cài đặt: Hiển thị ngay màn hình Onboarding / Settings để chỉnh sửa

from apps.web.ui.app_workspace_view import render_app_workspace
render_app_workspace()
