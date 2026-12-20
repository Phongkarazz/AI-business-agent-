from apps.web.ui.components._imports import *  # noqa: F401,F403

def render_insight_cards(insights_raw: str, df: pd.DataFrame = None, is_en: bool = False, user_query: str = "", turn_id: str = "main"):
    """Render 3 Thẻ Giao Diện Độc Lập (Cards) cho Insight:
    1. Phát hiện Bất thường & Xu hướng Chính
    2. Sơ đồ Cây Giả Thuyết & Kiểm định Nguyên nhân Gốc rễ (McKinsey Issue Tree)
    3. Kế hoạch Hành động Phân tầng Đối tượng (CEO/CFO Macro Strategy vs Team Lead/KAM Local Execution)
    """
    if not insights_raw and (df is None or df.empty):
        return

    sections = split_insight_sections(insights_raw or "", df=df, user_query=user_query, is_en=is_en)
    p21 = sections.get("anomaly", "").strip()
    p22 = sections.get("hypothesis", "").strip()
    p23 = sections.get("action_plan", "").strip()

    def format_card_markdown(text: str) -> str:
        if not text:
            return ""
        text = str(text).strip()
        text = re.sub(r"(?<=[^\n])\s*•\s*", "\n\n• ", text)
        text = re.sub(r"(?<=[^\n])\s*(?=[🔴🟡🟢])", "\n\n• ", text)
        raw_lines = [l.strip() for l in text.split("\n") if l.strip()]
        formatted_lines = []
        for l in raw_lines:
            l = re.sub(r"^[•\.\-\s🔴🟡🟢]+", "", l).strip()
            if not l:
                continue
            l = re.sub(r"^(?!\*\*)([^\n\*:]+)\*\*\s*:", r"**\1**:", l)
            l = f"• {l}"
            formatted_lines.append(l)
        return escape_markdown_currency_symbols("\n\n".join(formatted_lines))

    from server.analytics.heuristics import (
        generate_hypothesis_tree,
        generate_persona_action_plan,
        extract_selectable_units,
        generate_data_grounded_action_plan,
    )
    tree_data = generate_hypothesis_tree(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else {}
    branches = tree_data.get("branches", [])

    vn_font_stack = "'Be Vietnam Pro', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    def _clean_md_inline(s_raw):
        s_val = str(s_raw or "")
        s_val = s_val.replace(r"\$", "$").replace(r"\_", "_").replace(r"\*", "*")
        s_val = re.sub(r"\\([#$%&~^])", r"\1", s_val)
        s_val = re.sub(r"\*\*\[([^\]]+)\]\*\*", r"<strong style='color: #F8FAFC; font-weight: 700;'>[\1]</strong>", s_val)
        s_val = re.sub(r"\*\*([^*]+)\*\*", r"<strong style='color: #F8FAFC; font-weight: 700;'>\1</strong>", s_val)
        s_val = re.sub(r"`([^`]+)`", r"<code style='background: rgba(0, 240, 255, 0.12); border: 1px solid rgba(0, 240, 255, 0.3); padding: 1px 6px; border-radius: 5px; color: #67E8F9; font-size: 0.75rem; font-weight: 700; font-family: inherit;'>\1</code>", s_val)
        return s_val

    if not p23 and df is not None and not df.empty:
        p23 = generate_data_grounded_action_plan(df, is_en=is_en, user_query=user_query)

    # TẦNG 1: HIỂN THỊ MẶC ĐỊNH GỌN SẠCH (1. Điểm nổi bật từ số liệu + 2. Việc cần làm ngay)
    # Khối 1: Điểm nổi bật từ số liệu + 1 câu Kết luận chính
    takeaway_raw = tree_data.get("summary_takeaway") or tree_data.get("conclusion") or ""
    if p21 or takeaway_raw:
        with st.container(border=True):
            title_21 = "1. Key Findings & Takeaways" if is_en else "1. Điểm nổi bật từ số liệu"
            st.markdown(f"<h4 style='color: #F87171; margin: 2px 0 10px 0; font-size: 1.06rem; font-weight: 800;'>{title_21}</h4>", unsafe_allow_html=True)
            if p21:
                st.markdown(format_card_markdown(p21))
            takeaway_html = _clean_md_inline(takeaway_raw)
            if takeaway_html:
                st.markdown(
                    f"""<div style="font-family: {vn_font_stack}; background: rgba(16, 185, 129, 0.1); border-left: 3px solid #10B981; border-radius: 6px; padding: 8px 12px; margin-top: 8px; font-size: 0.83rem; color: #ECFDF5; line-height: 1.48;"><b>{takeaway_html}</b></div>""",
                    unsafe_allow_html=True,
                )

    # Khối 2: Việc cần làm ngay (2 dropdown đồng bộ: Góc nhìn | Phạm vi xem)
    with st.container(border=True):
        title_23 = "2. Priority Actions" if is_en else "2. Việc cần làm ngay"
        st.markdown(f"<h4 style='color: #34D399; margin: 2px 0 8px 0; font-size: 1.06rem; font-weight: 800;'>{title_23}</h4>", unsafe_allow_html=True)

        units_info = extract_selectable_units(df, user_query=user_query, is_en=is_en) if (df is not None and not df.empty) else {"has_units": False}
        has_units_chat = bool(units_info.get("has_units"))

        persona_options = [
            "Owner / Executive Overview" if is_en else "Chủ cửa hàng / Quản lý chung",
            "Operations / Unit Manager" if is_en else "Quản lý bán hàng / Phụ trách nhóm hàng",
            "Side-by-Side Dual View" if is_en else "Xem song song 2 góc nhìn",
        ]

        chat_c1, chat_c2 = st.columns([1.25, 1.35])
        with chat_c1:
            sel_persona = st.selectbox(
                "Perspective:" if is_en else "Góc nhìn:",
                options=persona_options,
                index=0,
                key=f"persona_radio_{turn_id}_{abs(hash(user_query or 'q')) % 100000}",
            )

        selected_unit_val = "ALL"
        with chat_c2:
            if has_units_chat:
                unit_opts_list = units_info.get("unit_options", [])
                all_lbl = units_info.get("all_option_label", "ALL")
                label_to_val = {all_lbl: "ALL"}
                for u_item in unit_opts_list:
                    lbl_u = u_item.get("label") or u_item.get("display") or str(u_item.get("value", ""))
                    label_to_val[lbl_u] = u_item.get("value", "")
                select_labels = [all_lbl] + [
                    (u_item.get("label") or u_item.get("display") or str(u_item.get("value", "")))
                    for u_item in unit_opts_list
                ]
                chosen_lbl = st.selectbox(
                    "Scope:" if is_en else "Phạm vi xem:",
                    options=select_labels,
                    index=0,
                    key=f"unit_scope_sel_{turn_id}_{abs(hash(user_query or 'q')) % 100000}",
                )
                selected_unit_val = label_to_val.get(chosen_lbl, "ALL")
            else:
                st.selectbox(
                    "Scope:" if is_en else "Phạm vi xem:",
                    options=["Overall Business Scope" if is_en else "Toàn cửa hàng / Tổng quan"],
                    disabled=True,
                    key=f"unit_scope_macro_{turn_id}_{abs(hash(user_query or 'q')) % 100000}",
                )

        def _render_persona_box(p_code: str, border_col: str, badge_col: str, force_unit: str | None = None):
            u_arg = (force_unit if force_unit is not None else selected_unit_val) if p_code == "lead" else None
            p_data = generate_persona_action_plan(df, persona=p_code, user_query=user_query, is_en=is_en, target_unit=u_arg)
            unit_diag = p_data.get("unit_diagnostic")
            unit_strip_html = ""
            kpis_row_html = ""
            if unit_diag:
                u_stat_col = unit_diag.get("status_color", "#10B981")
                pct_top_bar = max(8.0, min(100.0, float(unit_diag.get("pct_of_top", 50.0))))
                vs_m = float(unit_diag.get("vs_mean_pct", 0.0))
                vs_m_col = "#34D399" if vs_m >= 0 else "#FBBF24"
                sec_m_list = unit_diag.get("secondary_metrics", [])
                sec_m_html = "".join(
                    f"<span style='background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.12); color: #CBD5E1; font-size: 0.71rem; padding: 2px 8px; border-radius: 5px;'>{sm}</span>"
                    for sm in sec_m_list
                )
                sec_row_html = f"<div style='display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;'>{sec_m_html}</div>" if sec_m_html else ""
                u_lbl_vi = unit_diag.get("entity_label_vi", "Đơn vị")
                u_lbl_en = unit_diag.get("entity_label_en", "Unit")
                unit_strip_html = f"""
                <div style="background: rgba(15, 23, 42, 0.85); border: 1px solid {u_stat_col}55; border-left: 3px solid {u_stat_col}; border-radius: 9px; padding: 10px 12px; margin-bottom: 12px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; margin-bottom: 8px;">
                        <span style="font-size: 0.78rem; font-weight: 800; color: #F8FAFC; text-transform: uppercase; letter-spacing: 0.03em;">
                            {f"ĐỐI CHIẾU {u_lbl_vi.upper()}:" if not is_en else f"{u_lbl_en.upper()} SCORECARD:"} <span style="color: #60A5FA;">{unit_diag.get('unit_name')}</span> ({unit_diag.get('rank_str')})
                        </span>
                        <span style="font-size: 0.71rem; font-weight: 700; color: {u_stat_col}; background: {u_stat_col}1F; border: 1px solid {u_stat_col}66; padding: 2px 8px; border-radius: 6px;">
                            {unit_diag.get('status_badge')}
                        </span>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(125px, 1fr)); gap: 8px; margin-bottom: 8px;">
                        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 6px 8px;">
                            <div style="font-size: 0.68rem; color: #94A3B8;">{f"Thực tế {u_lbl_vi}" if not is_en else f"{u_lbl_en} Actual"}</div>
                            <div style="font-size: 0.85rem; font-weight: 800; color: #F8FAFC;">{unit_diag.get('unit_val_fmt')} <span style="font-size: 0.69rem; color: #38BDF8; font-weight: 600;">({unit_diag.get('share_pct'):.1f}%)</span></div>
                        </div>
                        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 6px 8px;">
                            <div style="font-size: 0.68rem; color: #94A3B8;">{'So với trung bình' if not is_en else 'vs. Company Mean'} ({unit_diag.get('mean_val_fmt')})</div>
                            <div style="font-size: 0.85rem; font-weight: 800; color: {vs_m_col};">{vs_m:+.1f}% <span style="font-size: 0.69rem; color: #CBD5E1; font-weight: 500;">({unit_diag.get('pct_of_mean'):.1f}%)</span></div>
                        </div>
                        <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 6px; padding: 6px 8px;">
                            <div style="font-size: 0.68rem; color: #94A3B8;">{'So với Top #1' if not is_en else 'vs. #1 Leader'} ({unit_diag.get('top_name')})</div>
                            <div style="font-size: 0.85rem; font-weight: 800; color: #E2E8F0;">{unit_diag.get('pct_of_top'):.1f}% <span style="font-size: 0.69rem; color: #94A3B8; font-weight: 500;">(Δ {unit_diag.get('gap_to_top_fmt')})</span></div>
                        </div>
                        <div style="background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 6px; padding: 6px 8px;">
                            <div style="font-size: 0.68rem; color: #6EE7B7;">{'Mục tiêu kỳ tới' if not is_en else 'Next-Period Quota'}</div>
                            <div style="font-size: 0.85rem; font-weight: 800; color: #34D399;">{unit_diag.get('next_target_fmt')}</div>
                        </div>
                    </div>
                    <div style="font-size: 0.7rem; color: #94A3B8; display: flex; justify-content: space-between; margin-bottom: 3px;">
                        <span>{'Tỷ lệ so với Top #1 (' if not is_en else 'Ratio vs. #1 ('}{unit_diag.get('top_name')}: {unit_diag.get('top_val_fmt')})</span>
                        <b style="color: #F8FAFC;">{unit_diag.get('pct_of_top'):.1f}%</b>
                    </div>
                    <div style="width: 100%; height: 5px; background: rgba(255,255,255,0.08); border-radius: 3px; overflow: hidden;">
                        <div style="width: {pct_top_bar}%; height: 100%; background: linear-gradient(90deg, {u_stat_col}, #60A5FA); border-radius: 3px;"></div>
                    </div>
                    {sec_row_html}
                </div>
                """
            else:
                kpis_chips = "".join(
                    f"<span style='font-family: {vn_font_stack}; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.14); color: #F8FAFC; font-size: 0.75rem; font-weight: 600; padding: 4px 10px; border-radius: 6px; line-height: 1.35;'>{_clean_md_inline(k)}</span>"
                    for k in p_data.get("kpis", [])
                )
                kpis_row_html = f"<div style='display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px;'>{kpis_chips}</div>"

            micro_list = p_data.get("micro_actions", [])
            if micro_list:
                cards_list_html = []
                for ma in micro_list:
                    p_col = ma.get("priority_color", "#38BDF8")
                    p_lbl = ma.get("priority_label", "")
                    dot_html = f"<span style='display:inline-block;width:8px;height:8px;border-radius:50%;background:{p_col};margin-right:7px;vertical-align:middle;'></span>"
                    hl_html = _clean_md_inline(ma.get("headline", ""))
                    brief_html = _clean_md_inline(ma.get("brief_action", ""))
                    det_html = _clean_md_inline(ma.get("detail_note", ""))
                    t_pill = _clean_md_inline(ma.get("target_pill", ""))
                    l_pill = _clean_md_inline(ma.get("lever_pill", ""))
                    e_pill = _clean_md_inline(ma.get("evidence_pill", ""))
                    det_label = "Xem số liệu đối chiếu & cách thực hiện" if not is_en else "View comparative metrics & execution steps"
                    cards_list_html.append(f"""
                    <div style="background: rgba(15, 23, 42, 0.72); border: 1px solid rgba(255,255,255,0.08); border-left: 3.5px solid {p_col}; border-radius: 9px; padding: 10px 14px; margin-bottom: 8px;">
                        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px; margin-bottom: 4px;">
                            <div style="font-size: 0.87rem; font-weight: 700; color: #F8FAFC; line-height: 1.4;">
                                {dot_html}{hl_html}
                            </div>
                            <span style="font-size: 0.67rem; font-weight: 800; color: {p_col}; background: {p_col}1A; border: 1px solid {p_col}55; padding: 1px 7px; border-radius: 5px; letter-spacing: 0.03em;">
                                {p_lbl}
                            </span>
                        </div>
                        <div style="font-size: 0.81rem; color: #CBD5E1; line-height: 1.48; margin-bottom: 7px;">
                            {brief_html}
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                            <span style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); color: #6EE7B7; font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 5px;">{t_pill}</span>
                            <span style="font-size: 0.72rem; color: #94A3B8; font-weight: 500;">• {l_pill}</span>
                        </div>
                        <details style="margin-top: 6px; font-size: 0.75rem; color: #94A3B8;">
                            <summary style="cursor: pointer; color: #38BDF8; font-weight: 600; outline: none; user-select: none;">{det_label}</summary>
                            <div style="margin-top: 5px; padding: 7px 10px; background: rgba(15, 23, 42, 0.85); border-left: 2px solid #38BDF8; border-radius: 5px; color: #E2E8F0; line-height: 1.52; font-size: 0.79rem;">
                                {det_html}
                                <div style="margin-top: 6px; padding-top: 5px; border-top: 1px dashed rgba(148,163,184,0.22); font-size: 0.71rem; color: #94A3B8;">{e_pill}</div>
                            </div>
                        </details>
                    </div>
                    """)
                acts_html = "".join(cards_list_html)
            else:
                acts_html = "".join(
                    f"<div style='font-family: {vn_font_stack}; font-size: 0.84rem; color: #E2E8F0; margin-bottom: 8px; line-height: 1.55;'>• {_clean_md_inline(act)}</div>"
                    for act in p_data.get("actions", [])
                )

            box_header = f"""
            <div style="font-family: {vn_font_stack}; background: linear-gradient(135deg, rgba(15, 23, 42, 0.94) 0%, rgba(30, 41, 59, 0.9) 100%); border-left: 4px solid {border_col}; border-top: 1px solid {border_col}44; border-right: 1px solid {border_col}44; border-bottom: 1px solid {border_col}44; border-radius: 12px; padding: 14px 16px; margin-top: 6px; margin-bottom: 6px;">
                <div style="font-family: {vn_font_stack}; font-size: 0.9rem; font-weight: 800; color: {badge_col}; margin-bottom: 3px; line-height: 1.4;">
                    {_clean_md_inline(p_data.get('role_title'))}
                </div>
                <div style="font-family: {vn_font_stack}; font-size: 0.78rem; color: #94A3B8; margin-bottom: 10px; font-weight: 500; line-height: 1.45;">
                    {_clean_md_inline(p_data.get('role_focus'))}
                </div>
                {unit_strip_html}
                {kpis_row_html}
                <div>
                    {acts_html}
                </div>
            </div>
            """
            st.markdown(re.sub(r'\n\s*', ' ', box_header).strip(), unsafe_allow_html=True)

        if df is not None and not df.empty:
            if sel_persona == persona_options[2]:
                col_p1, col_p2 = st.columns(2)
                lead_dual_unit = selected_unit_val if (selected_unit_val and selected_unit_val != "ALL") else units_info.get("default_unit")
                with col_p1:
                    _render_persona_box("ceo", "#60A5FA", "#38BDF8", force_unit="ALL")
                with col_p2:
                    _render_persona_box("lead", "#10B981", "#34D399", force_unit=lead_dual_unit)
            elif selected_unit_val and selected_unit_val != "ALL":
                _render_persona_box("lead", "#10B981", "#34D399", force_unit=selected_unit_val)
            elif sel_persona == persona_options[0]:
                _render_persona_box("ceo", "#60A5FA", "#38BDF8", force_unit="ALL")
            else:
                _render_persona_box("lead", "#10B981", "#34D399", force_unit="ALL")
        elif p23:
            st.markdown(format_card_markdown(p23))

    # TẦNG 2: PHÂN TÍCH CHUYÊN SÂU (Mặc định thu gọn, mở 1 click khi cần)
    display_branches = [b for b in (branches or []) if b.get("status") != "REJECTED"]
    if display_branches or p22:
        exp1_title = (
            "Deep Dive: Key Drivers & Quantitative Analysis"
            if is_en else
            "Phân tích chuyên sâu: Nguyên nhân & Cơ sở dữ liệu"
        )
        with st.expander(exp1_title, expanded=False):
            if display_branches:
                confirmed_b = [b for b in display_branches if b.get("status") == "CONFIRMED"]
                partial_b = [b for b in display_branches if b.get("status") == "PARTIAL"]
                top_b = confirmed_b[0] if confirmed_b else display_branches[0]
                sec_b = partial_b[0] if partial_b else (confirmed_b[1] if len(confirmed_b) > 1 else None)
                top_t_clean = _clean_md_inline(re.sub(r"^(?:Giả thuyết\s*\d+|Hypothesis\s*\d+)\s*:\s*", "", str(top_b.get("title", "H1")), flags=re.IGNORECASE))
                sec_badge_html = ""
                if sec_b:
                    sec_id = sec_b.get("id", "H2")
                    sec_lbl = "Yếu tố bổ trợ" if not is_en else "Secondary driver"
                    sec_badge_html = f"<span style='background: rgba(245, 158, 11, 0.14); border: 1px solid rgba(245, 158, 11, 0.38); color: #FBBF24; padding: 2px 8px; border-radius: 5px; font-size: 0.72rem; font-weight: 600;'>{sec_id}: {sec_lbl}</span>"
                gate_html = f"""
                <div style="font-family: {vn_font_stack}; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; background: rgba(6, 78, 59, 0.22); border: 1px solid rgba(16, 185, 129, 0.38); border-left: 3px solid #10B981; border-radius: 8px; padding: 6px 12px; margin-bottom: 10px;">
                    <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
                        <span style="font-size: 0.72rem; font-weight: 800; color: #34D399; text-transform: uppercase;">
                            {'Trọng tâm phân tích:' if not is_en else 'Key Drivers:'}
                        </span>
                        <span style="background: rgba(16, 185, 129, 0.18); border: 1px solid rgba(16, 185, 129, 0.45); color: #6EE7B7; padding: 2px 8px; border-radius: 5px; font-size: 0.73rem; font-weight: 700;">
                            {top_b.get('id', 'H1')}: {top_t_clean}
                        </span>
                        {sec_badge_html}
                    </div>
                </div>
                """
                st.markdown(re.sub(r'\n\s*', ' ', gate_html).strip(), unsafe_allow_html=True)

                prob_stmt = _clean_md_inline(tree_data.get("problem_statement", ""))
                st.markdown(f"""
                <div style="font-family: {vn_font_stack}; background: rgba(15, 23, 42, 0.9); border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 9px; padding: 9px 14px; margin-bottom: 10px;">
                    <span style="font-size: 0.72rem; font-weight: 800; color: #60A5FA; text-transform: uppercase; margin-right: 6px;">
                        {'TRỌNG TÂM ĐỐI CHIẾU:' if not is_en else 'ANALYSIS SCOPE:'}
                    </span>
                    <span style="font-size: 0.86rem; font-weight: 700; color: #F8FAFC;">
                        {prob_stmt}
                    </span>
                </div>
                """, unsafe_allow_html=True)

                b_cards_html = []
                for b in display_branches:
                    status = b.get("status", "PARTIAL")
                    if status == "CONFIRMED":
                        border_c, bg_c, badge_bg, badge_c = "#10B981", "rgba(16, 185, 129, 0.08)", "rgba(16, 185, 129, 0.2)", "#34D399"
                    elif status == "PARTIAL":
                        border_c, bg_c, badge_bg, badge_c = "#F59E0B", "rgba(245, 158, 11, 0.07)", "rgba(245, 158, 11, 0.2)", "#FBBF24"
                    else:
                        border_c, bg_c, badge_bg, badge_c = "#64748B", "rgba(100, 116, 139, 0.06)", "rgba(100, 116, 139, 0.2)", "#94A3B8"

                    b_id = b.get("id", "H1")
                    b_title_clean = _clean_md_inline(b.get("title", ""))
                    b_evid_clean = _clean_md_inline(b.get("evidence", ""))
                    ev_summary_lbl = "Xem số liệu thực tế liên quan" if not is_en else "View supporting data figures"

                    b_cards_html.append(f"""
                    <div style="background: {bg_c}; border: 1px solid {border_c}55; border-top: 3px solid {border_c}; border-radius: 10px; padding: 10px 11px; display: flex; flex-direction: column; justify-content: space-between;">
                        <div>
                            <div style="display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px;">
                                <span style="font-size: 0.69rem; font-weight: 800; color: {badge_c}; background: {badge_bg}; border: 1px solid {border_c}88; padding: 2px 7px; border-radius: 5px;">{b.get('status_label')}</span>
                                <span style="background: rgba(148, 163, 184, 0.12); color: #CBD5E1; border: 1px solid rgba(148, 163, 184, 0.28); padding: 1px 7px; border-radius: 5px; font-size: 0.69rem; font-weight: 700;">{b_id}</span>
                            </div>
                            <div style="font-size: 0.85rem; font-weight: 700; color: #F8FAFC; line-height: 1.42; margin-bottom: 10px;">
                                {b_title_clean}
                            </div>
                        </div>
                        <div>
                            <details style="font-size: 0.74rem; color: #94A3B8;">
                                <summary style="cursor: pointer; color: #7DD3FC; font-weight: 600; outline: none; user-select: none;">{ev_summary_lbl}</summary>
                                <div style="margin-top: 5px; padding: 6px 8px; background: rgba(15, 23, 42, 0.85); border-radius: 5px; color: #CBD5E1; line-height: 1.48; font-size: 0.76rem;">
                                    {b_evid_clean}
                                </div>
                            </details>
                        </div>
                    </div>
                    """)

                grid_tree_html = f"""
                <div style="font-family: {vn_font_stack}; display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 8px; margin-bottom: 10px;">
                    {''.join(b_cards_html)}
                </div>
                """
                st.markdown(re.sub(r'\n\s*', ' ', grid_tree_html).strip(), unsafe_allow_html=True)

                concl = _clean_md_inline(tree_data.get("conclusion", ""))
                if concl:
                    st.markdown(f"""
                    <div style="font-family: {vn_font_stack}; background: rgba(16, 185, 129, 0.1); border-left: 3px solid #10B981; border-radius: 6px; padding: 8px 12px; margin-top: 4px; font-size: 0.81rem; color: #ECFDF5; line-height: 1.45;">
                        <b>{concl}</b>
                    </div>
                    """, unsafe_allow_html=True)

                if p22:
                    p22_html_items = "".join(
                        f"<div style='margin-bottom: 6px;'>{_clean_md_inline(line)}</div>"
                        for line in format_card_markdown(p22).split("\n\n") if line.strip()
                    )
                    ai_notes_lbl = "Xem thêm phân tích ngữ cảnh bổ trợ từ AI" if not is_en else "View Additional AI Contextual Notes"
                    st.markdown(
                        f"<details style='margin-top: 10px; font-family: {vn_font_stack}; font-size: 0.8rem; color: #CBD5E1;'><summary style='cursor: pointer; color: #38BDF8; font-weight: 600;'>{ai_notes_lbl}</summary><div style='margin-top: 6px; padding: 8px 12px; background: rgba(15,23,42,0.7); border-radius: 6px; line-height: 1.5;'>{p22_html_items}</div></details>",
                        unsafe_allow_html=True,
                    )
            elif p22:
                st.markdown(format_card_markdown(p22))

    if p23 and df is not None and not df.empty:
        exp2_title = (
            "3-Horizon Implementation Roadmap (Immediate • Medium • Long-term)"
            if is_en else
            "Lộ trình triển khai 3 giai đoạn (Ngắn hạn • Trung hạn • Dài hạn)"
        )
        with st.expander(exp2_title, expanded=False):
            st.markdown(format_card_markdown(p23))

