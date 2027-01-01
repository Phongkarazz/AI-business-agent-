from apps.web.ui.components._imports import *  # noqa: F401,F403

def render_agent_workflow_badges(result: dict, turn_id: str):
    """Chỉ hiển thị cảnh báo ngắn gọn khi điểm kiểm định dữ liệu chưa đạt 100/100."""
    lang = result.get("lang", "vi") if isinstance(result, dict) else "vi"
    is_en = (lang == "en")
    evaluator = result.get("evaluator") if isinstance(result, dict) else {}
    evaluator = evaluator or {}
    eval_score = evaluator.get("score", 100) if isinstance(evaluator, dict) else 100
    eval_verdict = str(evaluator.get("verdict", "PASS") if isinstance(evaluator, dict) else "PASS").strip().upper()
    is_fully_verified = (eval_score >= 100 and eval_verdict == "PASS")

    if is_fully_verified:
        return

    seal_title = (
        f"Data verification notice ({eval_score}/100) — Click ⋯ below to inspect calculation & SQL"
        if is_en
        else f"Lưu ý kiểm định dữ liệu ({eval_score}/100) — Bấm ⋯ bên dưới để đối chiếu cách tính & SQL"
    )
    st.markdown(f"""
    <div style="background: rgba(245, 158, 11, 0.08); border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 8px; padding: 8px 14px; margin-bottom: 12px; display: flex; align-items: center; gap: 8px; font-size: 0.82rem; color: #FBBF24;">
        <span style="display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #F59E0B;"></span>
        <span>{html_lib.escape(seal_title)}</span>
    </div>
    """, unsafe_allow_html=True)


def _render_followup_query_buttons(
    followups,
    turn_id: str,
    header_markdown: str,
    icon: str = "",
    key_prefix: str = "btn_fup",
    max_cols: int = 3,
    is_en: bool = False,
) -> bool:
    """Render clickable suggested follow-up buttons wired to st.session_state['pending_prompt']."""
    if not followups or isinstance(followups, (str, bytes)):
        return False

    clean_items: list[str] = []
    seen: set[str] = set()
    for q_raw in followups:
        if isinstance(q_raw, dict):
            q_val = q_raw.get("question") or q_raw.get("prompt") or q_raw.get("query") or ""
        else:
            q_val = str(q_raw or "")
        clean_q = sanitize_followup_question(q_val)
        if clean_q and clean_q not in seen:
            seen.add(clean_q)
            clean_items.append(clean_q)
        if len(clean_items) >= max_cols:
            break

    if not clean_items:
        return False

    if header_markdown:
        st.markdown(header_markdown)

    with st.container(key=f"vx_followup_{key_prefix}_{turn_id}"):
        cols = st.columns(len(clean_items))
        for idx, (col_f, clean_q) in enumerate(zip(cols, clean_items)):
            digest = hashlib.md5(clean_q.encode("utf-8")).hexdigest()[:8]

            def _on_followup_click(q_target: str = clean_q):
                st.session_state["pending_prompt"] = q_target
                st.session_state["submitted_query"] = None
                st.session_state["view_mode"] = "chat"

            with col_f:
                help_text = f'Run query: "{clean_q}"' if is_en else f'Chạy tiếp: "{clean_q}"'
                label_txt = f"{icon} {clean_q}".strip() if icon else clean_q
                st.button(
                    label_txt,
                    key=f"{key_prefix}_{turn_id}_{idx}_{digest}",
                    use_container_width=True,
                    help=help_text,
                    on_click=_on_followup_click,
                )
    return True


def render_result(result: dict, turn_id: str):
    """Hiển thị kết quả truy vấn sạch sẽ (Silent Fix) với thẻ KPI, bảng, biểu đồ, insight, dự báo và bộ xuất báo cáo đa định dạng."""
    lang = result.get("lang", "vi")
    is_en = (lang == "en")

    # Minimal Veraxus assistant header (Claude / Antigravity flat canvas)
    from apps.web.ui.branding import render_veraxus_logo_svg
    mini_logo = render_veraxus_logo_svg(size=15, prefix=f"res_{turn_id}")
    st.markdown(
        f'<div class="vx-agent-hdr">{mini_logo}'
        f'<span class="vx-agent-hdr-name">Veraxus</span>'
        f'<span>· {"Analytics" if is_en else "Phân tích"}</span></div>',
        unsafe_allow_html=True,
    )

    # 0.5 Hiển thị Báo Cáo Tham Mưu Chiến Lược / Nghị Quyết Ban Điều Hành (Executive Strategic Memo)
    if result.get("is_strategic_report"):
        memo_content = result.get("insights") or result.get("explanation", "")
        st.markdown("""
        <div style="background: #11141C; border: 1px solid rgba(255, 255, 255, 0.09); border-radius: 12px; padding: 16px 20px; margin-bottom: 14px;">
            <div style="display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 10px; margin-bottom: 12px;">
                <span style="font-size: 1.02rem; font-weight: 700; color: #F8FAFC; letter-spacing: -0.01em;">
                    Văn bản Tham mưu Chiến lược Ban Điều hành
                </span>
                <span class="crm-badge-neon">Executive Memo</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(memo_content)

        c_d1, _ = st.columns([2, 4])
        with c_d1:
            st.download_button(
                label="Tải Báo Cáo Chiến Lược (.md)" if not is_en else "Download Strategic Memo (.md)",
                data=memo_content.encode("utf-8"),
                file_name="executive_strategic_memo.md",
                mime="text/markdown",
                key=f"dl_memo_{turn_id}",
                use_container_width=True
            )
        return

    # 1. Hiển thị câu trả lời trực tiếp dạng Markdown phẳng (không hộp xanh rườm rà, không lặp bài phân tích)
    has_df = result.get("df") is not None and not result.get("df").empty
    if result.get("explanation"):
        exp_text = re.sub(r"^[💡🛡️⚠️\s]+", "", str(result["explanation"]).strip())
        ins_text = str(result.get("insights") or "").strip()
        is_dup_insight = has_df and bool(ins_text) and (exp_text.strip() == ins_text.strip())
        if not is_dup_insight:
            st.markdown(exp_text)

        # Chỉ hiển thị gợi ý tiếp theo và dừng lại nếu KHÔNG có dữ liệu bảng để vẽ biểu đồ
        if not has_df:
            followups = result.get("followups", [])
            if followups:
                header_compat = "##### " + ("Follow-up" if is_en else "Gợi ý tiếp theo")
                _render_followup_query_buttons(
                    followups,
                    turn_id=turn_id,
                    header_markdown=header_compat,
                    icon="",
                    key_prefix="btn_exp_followup",
                    max_cols=4,
                    is_en=is_en,
                )

            if result.get("sql") or result.get("logs"):
                _, c_more = st.columns([10.5, 1])
                with c_more:
                    _render_sql_popover(
                        sql_query=result.get("sql", ""),
                        result=result,
                        df=None,
                        turn_id=f"{turn_id}_exp",
                        is_en=is_en,
                        allow_edit=False,
                        logs=result.get("logs", []),
                    )
            return

    # 2. Hiển thị lỗi nếu có kèm Khung Sao chép Lỗi 1-Click (Copy to Clipboard)
    if result.get("error"):
        err_msg = result['error']
        st.error(err_msg)

        # Nút hành động nhanh khi hết số dư / quota
        if any(k in err_msg.lower() for k in ["hết số dư", "quota", "402", "429", "api key"]):
            c_e1, c_e2 = st.columns([1.5, 1.5])
            with c_e1:
                if st.button("Mở Cài đặt (Đổi sang Gemini Miễn phí / Cập nhật Key)" if not is_en else "Open Settings (Switch Provider / Update Key)", key=f"btn_err_settings_{turn_id}", type="primary", use_container_width=True):
                    st.session_state["view_mode"] = "chat"
                    st.session_state["_open_settings_next"] = True
                    st.rerun()
            with c_e2:
                if "openrouter" in err_msg.lower():
                    st.link_button("Nạp thêm credit OpenRouter ($5)" if not is_en else "Top up OpenRouter credits ($5)", "https://openrouter.ai/settings/credits", use_container_width=True)

        # Chuẩn bị văn bản báo lỗi chuẩn chỉnh để 1-click copy
        logs = result.get("logs", [])
        logs_str = "\n".join(f"  • {l}" for l in logs) if logs else "  • Không có nhật ký thử lại."
        debug_copy_text = (
            f"=== THÔNG TIN LỖI TRUY VẤN VERAXUS FOR SQL ===\n"
            f"• Câu hỏi gốc: {result.get('query', '')}\n"
            f"• Thông báo lỗi: {result.get('error', '')}\n\n"
            f"• Câu lệnh SQL / Phản hồi cuối cùng:\n{result.get('sql', 'N/A')}\n\n"
            f"• Nhật ký các lần tự sửa lỗi:\n{logs_str}\n"
            f"================================================"
        )

        caption_copy = "**Copy full error log** *(Use Copy button at top right)*:" if is_en else "**Sao chép toàn bộ thông tin lỗi** *(Bấm nút Copy ở góc trên bên phải khung)*:"
        st.caption(caption_copy)
        st.code(debug_copy_text, language="markdown")

        expander_title = "Technical Details & Debug Logs" if is_en else "Chi tiết kỹ thuật & Nhật ký lỗi"
        with st.expander(expander_title, expanded=False):
            if result.get("sql"):
                st.markdown("**Final SQL Query:**" if is_en else "**Câu lệnh SQL cuối cùng:**")
                st.code(result["sql"], language="sql")
            st.markdown("**Execution Logs:**" if is_en else "**Nhật ký các lần thử:**")
            for log in logs:
                st.text(f"• {log}")
        return

    df = result.get("df")
    sql_query = result.get("sql")

    if df is None or df.empty:
        st.warning("No data returned for this query." if is_en else "Không có dữ liệu nào trả về cho câu hỏi này.")
        followups = result.get("followups", [])
        if followups:
            header_compat = "##### " + ("Follow-up" if is_en else "Gợi ý tiếp theo")
            _render_followup_query_buttons(
                followups,
                turn_id=turn_id,
                header_markdown=header_compat,
                icon="",
                key_prefix="btn_empty_followup",
                max_cols=4,
                is_en=is_en,
            )
        if sql_query:
            _, c_more = st.columns([10.5, 1])
            with c_more:
                _render_sql_popover(
                    sql_query=sql_query,
                    result=result,
                    df=df,
                    turn_id=f"{turn_id}_empty",
                    is_en=is_en,
                    allow_edit=False,
                )
        return

    # Tự động thay thế các ô chuỗi rỗng / khoảng trắng / NaN trong cột text bằng nhãn rõ ràng
    cleaned_df = df.copy()
    user_query = result.get("query", "")
    uq_low = (user_query or "").lower()
    is_explicit_unassigned_q = any(k in uq_low for k in [
        "chưa phân loại", "chưa được phân loại", "chưa phân đội", "chưa có team", "chưa có đội", 
        "không thuộc team", "không có team", "không thuộc đội", "không có đội", "chưa phân nhóm", 
        "unassigned team", "no team", "unassigned"
    ]) or ("ches bonnell" in uq_low and any(k in uq_low for k in ["team nào", "đội nào", "chưa phân"]))

    # Nếu người dùng hỏi về so sánh/tỷ trọng/thống kê giữa các team/đội ngũ và KHÔNG hỏi về nhóm chưa phân loại:
    # Lọc bỏ các dòng Team rỗng / Chưa xác định để đảm bảo 100% không bị nhiễm bẩn dữ liệu
    is_team_query = any(k in uq_low for k in ["team", "đội ngũ", "nhóm kinh doanh", "các team", "từng team", "giữa các team"])
    if is_team_query and not is_explicit_unassigned_q:
        for col in cleaned_df.columns:
            if any(k in str(col).lower() for k in ["team", "đội ngũ", "đội"]):
                cleaned_df = cleaned_df[
                    cleaned_df[col].notna() 
                    & (cleaned_df[col].astype(str).str.strip() != "")
                    & (~cleaned_df[col].astype(str).str.strip().str.lower().isin(["(chưa xác định)", "(unassigned)", "chưa phân nhóm", "chưa xác định", "unassigned", "none", "nan", "null"]))
                ].copy()
                # Tái chuẩn hóa cột phần trăm / tỷ trọng nếu có
                pct_cols = [c for c in cleaned_df.columns if any(k in str(c).lower() for k in ["percentage", "percent", "tỷ trọng", "tỷ lệ", "tỉ trọng", "tỉ lệ", "%"])]
                val_cols = [c for c in cleaned_df.columns if pd.api.types.is_numeric_dtype(cleaned_df[c]) and c not in pct_cols]
                if pct_cols and val_cols and not cleaned_df.empty:
                    p_col = pct_cols[0]
                    v_col = val_cols[0]
                    total_v = cleaned_df[v_col].sum()
                    if total_v > 0:
                        cleaned_df[p_col] = (cleaned_df[v_col] / total_v * 100.0).round(2)
                break

    # Deduplicate redundant gender columns (e.g. if both 'Giới Tính' and 'Gender Name' exist)
    gender_cols = [c for c in cleaned_df.columns if any(k == str(c).strip().lower() for k in ["gender", "giới tính", "gioi tinh", "gender name", "gender_name", "gendername"])]
    if len(gender_cols) >= 2:
        redundant = [c for c in gender_cols if any(k in str(c).strip().lower() for k in ["gender name", "gender_name", "gendername"])]
        if redundant:
            cleaned_df = cleaned_df.drop(columns=redundant).copy()

    for col in cleaned_df.columns:
        if not pd.api.types.is_numeric_dtype(cleaned_df[col]):
            unassigned_label = "(Unassigned)" if is_en else "(Chưa xác định)"
            cleaned_df[col] = cleaned_df[col].apply(
                lambda val: unassigned_label if pd.isna(val) or (isinstance(val, str) and not val.strip()) else val
            )
    df = cleaned_df

    # 3. Thẻ Tóm tắt Chỉ số Điều hành (Executive KPI Summary Cards)
    render_executive_kpi_cards(df, is_en=is_en, user_query=user_query, sql_query=sql_query)


    # 4. Biểu đồ Trực quan Trung tâm (Visual-First Hero Chart)
    # QUY TẮC ADAPTIVE VIZ: Nếu kết quả truy vấn chỉ có đúng 1 dòng dữ liệu (Single-row metric aggregate),
    # ẩn biểu đồ chính và chỉ tập trung hiển thị hàng thẻ KPI chất lượng cao cùng bảng tóm tắt số liệu.
    from apps.web.visualization.charts import get_axis_columns
    m_cols_chk, _, _ = get_axis_columns(df)
    is_single_pct_chk = (
        len(df) == 1
        and len(m_cols_chk) == 1
        and any(k in str(m_cols_chk[0]).lower() for k in ["percent", "ratio", "rate", "tỷ lệ", "phan_tram", "%"])
        and not any(k in str(m_cols_chk[0]).lower() for k in ["revenue", "sales", "amount", "salary", "lương", "boxes", "hộp"])
    )
    is_same_unit_bm_chk = False
    if len(df) == 1 and len(m_cols_chk) == 2:
        m1_l = str(m_cols_chk[0]).lower()
        m2_l = str(m_cols_chk[1]).lower()
        is_both_s = any(k in m1_l for k in ["salary", "lương"]) and any(k in m2_l for k in ["salary", "lương"])
        is_both_r = any(k in m1_l for k in ["revenue", "sales", "amount"]) and any(k in m2_l for k in ["revenue", "sales", "amount"])
        is_both_b = any(k in m1_l for k in ["boxes", "box", "hộp"]) and any(k in m2_l for k in ["boxes", "box", "hộp"])
        if (is_both_s or is_both_r or is_both_b) and ("team" in m1_l or "team" in m2_l or "avg" in m1_l or "avg" in m2_l):
            is_same_unit_bm_chk = True

    is_team_flagship_chk = (
        len(df) == 1
        and any("flagship" in str(c).lower() or "chủ lực" in str(c).lower() for c in df.columns)
        and any("team" in str(c).lower() for c in df.columns)
    )

    is_suppressed_single_row = (
        (len(df) == 1 and not is_single_pct_chk and not is_same_unit_bm_chk and not is_team_flagship_chk)
        or (not m_cols_chk)
    )

    chart_fig = None
    if not is_suppressed_single_row:
        chart_options = (
            ["Automatic", "Bar (Vertical)", "Bar (Horizontal Ranking)", "Line", "Pie", "Area", "Scatter"]
            if is_en else
            ["Tự động", "Bar (Cột đứng)", "Bar (Cột ngang xếp hạng)", "Line (Đường)", "Pie (Tròn)", "Area (Miền)", "Scatter (Phân tán)"]
        )
        c_ch_space, c_ch_sel = st.columns([4, 1.3])
        with c_ch_sel:
            chart_override = st.selectbox(
                "Loại biểu đồ" if not is_en else "Chart Type",
                chart_options,
                key=f"charttype_{turn_id}",
                label_visibility="collapsed"
            )

        if "ngang" in chart_override.lower() or "horizontal" in chart_override.lower():
            norm_override = "Bar Ngang"
        elif "Bar" in chart_override:
            norm_override = "Bar"
        elif "Line" in chart_override:
            norm_override = "Line"
        elif "Pie" in chart_override:
            norm_override = "Pie"
        elif "Area" in chart_override:
            norm_override = "Area"
        elif "Scatter" in chart_override:
            norm_override = "Scatter"
        else:
            norm_override = "Tự động"

        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        chart_fig = render_smart_chart(df, norm_override, turn_id, user_query=user_query)

    anomalies_info = result.get("anomalies_info") or analyze_data_anomalies(df)
    has_anomaly = anomalies_info.get("has_anomaly", False)

    if chart_fig and has_anomaly:
        n_findings = len(anomalies_info.get("findings", []))
        caption_anom = f"**Detected {n_findings} statistical anomalies/trends**. See details in **'Insights & Analysis'** tab." if is_en else f"**Phát hiện {n_findings} điểm/xu hướng bất thường** trên dữ liệu. Xem chi tiết tại tab **'Insight & Hành động'**."
        st.caption(caption_anom)

    # Dải tiến trình Tác tử Tự chủ (Autonomous Agent Trace Badges)
    render_agent_workflow_badges(result, turn_id)

    # 5. Cụm Tab Phân loại Thông tin (Progressive Disclosure Tabs)
    tab_data_label = "Bảng số liệu & Báo cáo" if not is_en else "Data Table & Reports"
    tab_insight_label = "Insight & Hành động (Có cảnh báo)" if (has_anomaly and not is_en) else ("Insight & Phân tích" if not is_en else ("Insights & Action Plan (Alert)" if has_anomaly else "Insights & Analysis"))
    tab_forecast_label = "Dự báo xu hướng" if not is_en else "Forecast"

    tab_data, tab_insight, tab_forecast = st.tabs([tab_data_label, tab_insight_label, tab_forecast_label])
    return _sp_render_result_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

