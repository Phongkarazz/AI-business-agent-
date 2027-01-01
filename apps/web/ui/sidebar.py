"""
Sidebar UI facade for database connection, table preview modal, and Antigravity Projects/Threads sidebar.
"""

from __future__ import annotations

import pathlib
import time

import streamlit as st
import server.database.business_upload as _biz_upload
from apps.web.ui.projects_sidebar import render_antigravity_projects_sidebar
from server.database.project_store import (
    create_project_thread,
    list_project_threads,
    slugify_project_id,
    upsert_project,
)
from server.database.query_runner import sanitize_error
from server.database.schema import (
    auto_extract_schema,
    clear_schema_caches,
    get_table_columns_info,
    get_table_names,
    get_table_sample_df,
)
from server.llm.client import get_llm_client, normalize_model_for_openrouter


def perform_connection(
    use_demo: bool,
    db_host: str,
    db_port: str,
    db_user: str,
    db_pass: str,
    db_name: str,
    use_ssl: bool,
    run_local: bool,
    effective_provider: str,
    clean_api_key: str,
    custom_base_url: str,
    selected_model: str,
    schema_context_input: str,
    custom_workspace_dir: str = "",
) -> tuple[bool, str]:
    """Connect DB & AI provider, register the DB as a persistent Project, and open a fresh Thread."""
    try:
        engine, knowledge, dialect, _db_desc, resolved_is_demo = _biz_upload.resolve_database_connection(
            use_demo=use_demo,
            db_host=db_host,
            db_port=db_port,
            db_user=db_user,
            db_pass=db_pass,
            db_name=db_name,
            use_ssl=use_ssl,
            run_local=run_local,
            custom_workspace_dir=custom_workspace_dir,
        )

        client = get_llm_client(effective_provider, clean_api_key, custom_base_url)
        clear_schema_caches()
        setattr(engine, "_veraxus_cache_epoch", time.time_ns())
        try:
            st.cache_data.clear()
        except Exception:
            pass
        extracted_schema = auto_extract_schema(engine, force_refresh=True)
        final_schema = _biz_upload.compose_connection_schema(
            extracted_schema, schema_context_input, knowledge
        )

        final_model_name = selected_model
        if effective_provider == "OpenRouter":
            final_model_name = normalize_model_for_openrouter(selected_model)

        clean_ws = (custom_workspace_dir or "").strip()
        if clean_ws:
            source_type = "upload"
            proj_name = pathlib.Path(clean_ws).name or db_name or "workspace"
            project_id = slugify_project_id(proj_name)
        elif resolved_is_demo:
            source_type = "demo"
            proj_name = db_name or "demo_chocolate"
            project_id = slugify_project_id(proj_name)
        else:
            source_type = "mysql"
            proj_name = db_name or "mysql_db"
            project_id = slugify_project_id(proj_name)

        tbl_count = 0
        try:
            tbl_count = len(get_table_names(engine))
        except Exception:
            tbl_count = 0

        try:
            upsert_project(
                project_id=project_id,
                name=proj_name,
                source_type=source_type,
                workspace_dir=clean_ws,
                db_name=db_name or proj_name,
                dialect=dialect,
                table_count=tbl_count,
                meta={
                    "db_host": db_host,
                    "db_port": db_port,
                    "db_user": db_user,
                    "use_ssl": bool(use_ssl),
                    "run_local": bool(run_local),
                },
            )
            existing_threads = list_project_threads(project_id, limit=5)
            empty_thread = next(
                (t for t in existing_threads if int(t.get("turn_count") or 0) == 0),
                None,
            )
            if empty_thread is not None:
                active_sid = empty_thread["session_id"]
            else:
                new_thread = create_project_thread(project_id)
                active_sid = new_thread["session_id"]
        except Exception:
            active_sid = None

        st.session_state.update({
            "engine": engine,
            "client": client,
            "provider": effective_provider,
            "model_name": final_model_name,
            "schema_context": final_schema,
            "datamate_knowledge": knowledge,
            "custom_workspace_dir": clean_ws,
            "connected": True,
            "_db_pass_for_sanitize": db_pass,
            "is_demo": resolved_is_demo,
            "db_dialect": dialect,
            "active_project_id": project_id,
            "session_id": active_sid,
            "history": [],
            "query_cache": {},
            "focused_turn_idx": None,
            "pending_prompt": None,
            "generic_dashboard_layer": "overview",
            "northwind_dashboard_layer": "overview",
            "sales_dashboard_layer": "overview",
            "hr_dashboard_layer": "overview",
        })
        for _stale_key in (
            "generic_timeline_years",
            "northwind_timeline_years",
            "sales_timeline_years",
            "sidebar_selected_table",
            "dialog_preview_selected_table",
        ):
            st.session_state.pop(_stale_key, None)
        return True, final_model_name
    except Exception as e:
        st.session_state["connected"] = False
        err_display = sanitize_error(str(e), db_pass)
        return False, err_display


@st.dialog("Cấu trúc & Dữ liệu mẫu", width="large")
def show_table_preview_dialog(engine, tables: list[str], default_table: str = None):
    """Hộp thoại Modal toàn màn hình hiển thị cấu trúc schema và 10 dòng dữ liệu mẫu trực quan."""
    if not tables:
        st.info("Không tìm thấy bảng nào trong cơ sở dữ liệu.")
        return

    c_sel1, c_sel2 = st.columns([3, 1])
    with c_sel1:
        initial_idx = tables.index(default_table) if (default_table and default_table in tables) else 0
        selected_t = st.selectbox(
            "Chọn bảng dữ liệu để xem chi tiết:",
            tables,
            index=initial_idx,
            key="dialog_preview_selected_table",
        )
    with c_sel2:
        st.write("")
        st.write("")
        st.caption(f"Tổng số: **{len(tables)} bảng**")

    cols_info = get_table_columns_info(engine, selected_t)

    with st.expander(f"Cấu trúc bảng `{selected_t}` ({len(cols_info)} cột)", expanded=False):
        import pandas as pd

        col_rows = [
            {
                "STT": idx + 1,
                "Tên Cột": c["name"],
                "Kiểu Dữ Liệu": str(c["type"]),
                "Khóa / Ràng buộc": "Khóa chính" if c.get("pk") else ("Bắt buộc (NOT NULL)" if not c.get("nullable") else "NULL"),
            }
            for idx, c in enumerate(cols_info)
        ]
        if col_rows:
            st.dataframe(pd.DataFrame(col_rows), hide_index=True, use_container_width=True)

    sample_df = get_table_sample_df(engine, selected_t, limit=10)
    if not sample_df.empty:
        st.markdown(f"**10 dòng dữ liệu mẫu bảng `{selected_t}`:**")
        display_sample_df = sample_df.copy()
        for col in display_sample_df.columns:
            if col.lower() == "team":
                display_sample_df[col] = display_sample_df[col].fillna("(Chưa phân loại)").replace({"": "(Chưa phân loại)"})
        st.dataframe(display_sample_df, use_container_width=True)

        c_dl, _ = st.columns([2, 3])
        with c_dl:
            csv_data = sample_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label=f"Tải mẫu `{selected_t}.csv`",
                data=csv_data,
                file_name=f"{selected_t}_sample.csv",
                mime="text/csv",
                key=f"dl_dialog_sample_{selected_table_safe(selected_t)}",
            )
    else:
        st.caption("Bảng này hiện chưa có dữ liệu.")


def selected_table_safe(name: str) -> str:
    return "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(name or "tbl"))


def render_main_sidebar() -> None:
    """Render the Antigravity-style Projects (DB) -> Multi-Threads sidebar."""
    render_antigravity_projects_sidebar(
        engine=st.session_state.get("engine"),
        connect_fn=perform_connection,
        preview_dialog_fn=show_table_preview_dialog,
    )


__all__ = ["perform_connection", "show_table_preview_dialog", "render_main_sidebar"]
