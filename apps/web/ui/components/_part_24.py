from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_render_result_s2(*, anomalies_info=None, c=None, chart_fig=None, col=None, df=None, followups=None, has_anomaly=None, is_en=None, k=None, lang=None, result=None, sql_query=None, tab_data=None, tab_forecast=None, tab_insight=None, turn_id=None, user_query=None, **_extra):
    with tab_data:
        # Ghi chú rõ ràng phạm vi hiển thị nếu là câu hỏi lọc ngưỡng số lần tăng lương (Truy vấn 2)
        uq_low_tab = (user_query or "").lower()
        is_raises_cohort_tbl = (
            any(k in uq_low_tab for k in ["tăng lương", "lần tăng", "được tăng"])
            and any(k in uq_low_tab for k in ["nhân viên", "ai", "danh sách", "những", "người", "top"])
            and not any(k in uq_low_tab for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "fewer", "less than", "under"])
            and not ("%" in uq_low_tab or "phần trăm" in uq_low_tab)
            and any(any(k in str(c).lower() for k in ["raisecount", "raise_count", "lần tăng", "số lần"]) for c in df.columns)
        )
        if is_raises_cohort_tbl:
            top_r_val = int(df['RaiseCount'].iloc[0]) if 'RaiseCount' in df.columns else 18
            st.info(
                f"📋 **Phạm vi hiển thị**: Đang hiển thị **Top {len(df)} nhân sự** có số lần tăng lương nhiều nhất toàn công ty (đạt kỷ lục {top_r_val} lần) và mức thu nhập hiện tại cao nhất."
                if not is_en else
                f"📋 **Display Scope**: Displaying Top {len(df)} employees with the highest raise count company-wide (record {top_r_val} raises) and top current salaries."
            )

        display_df = df.copy()
        try:
            # Sắp xếp lại thứ tự cột cho bài toán Chênh lệch lương / Spread để cột đo lường chính (SalarySpread) đứng ngay sau Thực thể (Department)
            user_asked_spread_tbl = any(k in uq_low_tab for k in ["chênh lệch", "khoảng cách", "phân hóa", "salary spread", "spread", "gap", "biên độ", "nhóm cao nhất và nhóm thấp nhất"])
            spread_cands_tbl = [c for c in display_df.columns if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương", "biên độ chênh lệch", "salarydifference", "salary_difference", "salarygap", "salary_gap"])]
            ratio_cands_tbl = [c for c in display_df.columns if any(k in str(c).lower() for k in ["spreadratiopct", "spread_ratio", "ratio", "tỷ lệ chênh lệch", "tỉ lệ chênh lệch"])]
            label_cands_tbl = [c for c in display_df.columns if any(k in str(c).lower() for k in ["department", "phòng ban", "title", "chức danh", "team", "đội", "salesperson", "nhân viên"])]

            if user_asked_spread_tbl and spread_cands_tbl and label_cands_tbl:
                main_label = label_cands_tbl[0]
                main_spread = spread_cands_tbl[0]
                main_ratio = ratio_cands_tbl[0] if ratio_cands_tbl else None
                reordered = [main_label]
                for c in ["AvgSalary", "MaxSalary", "MinSalary", "Lương Trung Bình", "Lương Cao Nhất", "Lương Thấp Nhất"]:
                    if c in display_df.columns and c not in reordered:
                        reordered.append(c)
                if main_spread in display_df.columns and main_spread not in reordered:
                    reordered.append(main_spread)
                if main_ratio and main_ratio in display_df.columns and main_ratio not in reordered:
                    reordered.append(main_ratio)
                for c in display_df.columns:
                    if c not in reordered:
                        reordered.append(c)
                display_df = display_df[reordered]
            elif label_cands_tbl and not any(k in display_df.columns for k in ["FullName", "emp_no"]):
                # Luôn đưa cột tên thực thể (Department, Title, Team) lên đầu bảng dữ liệu
                main_label = label_cands_tbl[0]
                reordered_label = [main_label] + [c for c in display_df.columns if c != main_label]
                display_df = display_df[reordered_label]

            # Tối ưu thứ tự cột hiển thị danh sách nhân sự cá nhân để tên và mã nhân viên luôn đứng đầu
            emp_key_cols = ["emp_no", "FullName", "Gender", "HireDate", "Department", "InitialTitle", "PromotedTitle", "PromotionDate", "CurrentSalary"]
            if any(k in display_df.columns for k in ["FullName", "emp_no"]) and any(k in display_df.columns for k in ["HireDate", "Department", "PromotedTitle", "InitialTitle"]):
                reordered_emp = [c for c in emp_key_cols if c in display_df.columns]
                for c in display_df.columns:
                    if c not in reordered_emp:
                        reordered_emp.append(c)
                display_df = display_df[reordered_emp]

            # Tự động gắn nhãn huy chương cho bảng xếp hạng Top N / Danh sách nhân sự / Vượt chuẩn
            first_col_name = str(display_df.columns[0]).lower() if len(display_df.columns) > 0 else ""
            is_chronological_ts_table = (
                any(k in first_col_name for k in ["year", "năm", "month", "tháng", "quarter", "quý", "period", "kỳ"])
                and len(display_df) >= 4
                and display_df.iloc[:, 0].astype(str).is_monotonic_increasing
            )
            is_ranking = (
                not is_chronological_ts_table
                and any(k in (user_query or "").lower() for k in [
                    "top", "cao nhất", "thấp nhất", "xếp hạng", "danh sách", "lâu nhất", "nhiều nhất", "chênh lệch",
                    "những nhân viên", "các nhân viên", "nhân viên nào", "ai", "thăng chức", "bổ nhiệm",
                    "những chức danh", "các chức danh", "chức danh nào", "vượt trên", "vượt mức", "vượt", "trên mức trung bình"
                ])
            )
            from server.engine.agent import extract_ordinal_rank

            ord_rank_tbl = extract_ordinal_rank(user_query or "")
            if ord_rank_tbl is not None and len(display_df) == 1:
                rn_tbl = ord_rank_tbl[0]
                medals_ord = {1: "🥇 #1", 2: "🥈 #2", 3: "🥉 #3"}
                display_df.index = [medals_ord.get(rn_tbl, f"#{rn_tbl}")]
                display_df.index.name = "Xếp hạng" if not is_en else "Rank"
            elif is_ranking and len(display_df) <= 50:
                medals = {0: "🥇 #1", 1: "🥈 #2", 2: "🥉 #3"}
                display_df.index = [medals.get(i, f"#{i+1}") for i in range(len(display_df))]
                display_df.index.name = "Xếp hạng" if not is_en else "Rank"
            elif is_chronological_ts_table:
                display_df.index = [f"{i+1}" for i in range(len(display_df))]
                display_df.index.name = "STT" if not is_en else "No."

            for col in display_df.columns:
                if str(col).lower() in ["team", "đội ngũ", "đội"]:
                    display_df[col] = display_df[col].fillna("Chưa phân loại").replace({"": "Chưa phân loại"})

            # Tự động chuẩn hóa định dạng cột ngày tháng (Date/Datetime/Timestamp) để không bao giờ bị hiển thị số mili-giây epoch (e.g. 682387200000)
            for col in display_df.columns:
                c_low = str(col).lower()
                is_date_col = (
                    pd.api.types.is_datetime64_any_dtype(display_df[col])
                    or any(k in c_low for k in ["hire_date", "hiredate", "promotiondate", "promotion_date", "from_date", "to_date", "birth_date", "ngày", "ngay", "reductiondate", "reduction_date"])
                ) and not any(k in c_low for k in ["year", "năm", "month", "tháng", "quarter", "quý", "day", "ngày trong", "count", "số"])

                if is_date_col:
                    try:
                        if pd.api.types.is_numeric_dtype(display_df[col]):
                            non_null = display_df[col].dropna()
                            if not non_null.empty:
                                sample_val = float(non_null.iloc[0])
                                if sample_val > 1e11:
                                    display_df[col] = pd.to_datetime(display_df[col], unit="ms", errors="coerce").dt.strftime("%Y-%m-%d")
                                elif sample_val > 1e8:
                                    display_df[col] = pd.to_datetime(display_df[col], unit="s", errors="coerce").dt.strftime("%Y-%m-%d")
                        else:
                            display_df[col] = pd.to_datetime(display_df[col], errors="coerce").dt.strftime("%Y-%m-%d")
                        display_df[col] = display_df[col].fillna("N/A")
                    except Exception:
                        pass

            # Tự động loại bỏ các cột tỷ lệ phần trăm bị trùng lặp nội dung (e.g. TyLePhanTram & Tỷ Lệ Đóng Góp (%))
            pct_cols_dup = [
                c for c in display_df.columns
                if any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "phần trăm", "share", "tyle", "phantram"])
            ]
            if len(pct_cols_dup) >= 2:
                try:
                    s0 = pd.to_numeric(display_df[pct_cols_dup[0]], errors="coerce")
                    s1 = pd.to_numeric(display_df[pct_cols_dup[1]], errors="coerce")
                    if (s0.round(1) == s1.round(1)).all() or (s0.fillna(0) == s1.fillna(0)).all():
                        display_df = display_df.drop(columns=[pct_cols_dup[1]])
                except Exception:
                    pass

            _sql_ctx_tbl = str(sql_query or "")
            _df_has_money_col = any(
                any(
                    k in str(c).lower()
                    for k in [
                        "salary", "lương", "thu nhập", "budget", "quỹ", "tiền", "tien",
                        "cost", "revenue", "chi phí", "sales", "amount", "profit",
                        "doanh", "gia_", "lợi nhuận", "$"
                    ]
                )
                for c in display_df.columns
            )
            column_config = {}
            for col in display_df.columns:
                c_low = str(col).lower()
                col_label = format_col_title(col) if not is_en else col
                is_num = pd.api.types.is_numeric_dtype(display_df[col])

                is_tenure = any(k in c_low for k in ["thâm niên", "tham_nien", "tenure", "service", "cống hiến", "kinh nghiệm", "yearsofservice", "years_of_service", "avgyears", "avgyearsofservice"])
                is_calendar_year_or_id = (is_id_like(col) or (
                    (c_low in ["nam", "năm", "year", "hire_year", "hiredate_year", "hireyear", "tháng", "month"])
                    and not is_tenure
                    and not any(k in c_low for k in ["salary", "lương", "cost", "revenue", "amount", "profit", "budget", "tiền", "doanh", "$", "%", "cao nhất", "thấp nhất", "tb", "tăng trưởng", "biên độ", "số tháng"])
                )) and not any(k in c_low for k in ["name", "tên", "department", "phòng", "title", "chức"])

                if is_tenure:
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%.2f")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif any(k in c_low for k in ["số tháng tăng", "số tháng liên tiếp", "streak_length", "consecutive_months_count"]):
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%d tháng" if not is_en else "%d months")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif is_calendar_year_or_id:
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%d")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif (
                    any(k in c_low for k in ["pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỷ suất", "tỉ suất", "tỉ trọng", "tỷ trọng", "phần trăm", "share", "rate", "ratio", "margin", "biên lợi nhuận", "biên ln", "%"])
                    and "$" not in c_low
                    and not any(k in c_low for k in ["biên độ thay đổi", "biên độ chênh lệch", "biên độ dao động"])
                ):
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%.2f%%")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif any(k in c_low for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "salary_increases", "lần tăng", "số lần"]):
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%d lần" if not is_en else "%d times")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif any(k in c_low for k in ["subordinateswithhighersalary", "headcount", "hires", "count", "số lượng", "tổng số", "boxes", "thùng", "hộp", "nhân viên", "nhân sự", "slngnhnvin"]) and "$" not in c_low:
                    if is_num:
                        column_config[col] = st.column_config.NumberColumn(col_label, format="%,d")
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif any(k in c_low for k in [
                    "salary", "lương", "thu nhập", "budget", "quỹ", "tiền", "cost", "revenue", "chi phí", "sales",
                    "amount", "profit", "ordervalue", "doanh thu", "doanh số", "doanh", "lợi nhuận", "lãi", "lỗ",
                    "giá vốn", "cogs", "$", "biên độ thay đổi", "tháng cao nhất", "tháng thấp nhất"
                ]) or (_df_has_money_col and any(k in c_low for k in ["chenh_lech", "chenhlech", "chênh lệch"])):
                    if is_num:
                        has_dec = display_df[col].dropna().apply(lambda x: float(x) != int(float(x)) if pd.notna(x) else False).any() if not display_df[col].dropna().empty else False
                        if is_vnd_context_dataframe(df, str(col), sql=_sql_ctx_tbl) or (_df_has_money_col and any(k in c_low for k in ["chenh_lech", "chenhlech", "chênh lệch"]) and is_vnd_context_dataframe(df, "", sql=_sql_ctx_tbl)):
                            if " ($)" in col_label:
                                col_label = col_label.replace(" ($)", " (đ)")
                            elif " (đ)" not in col_label:
                                col_label = f"{col_label} (đ)"
                            column_config[col] = st.column_config.NumberColumn(
                                col_label,
                                format="%,.2f đ" if has_dec else "%,.0f đ"
                            )
                        else:
                            column_config[col] = st.column_config.NumberColumn(
                                col_label,
                                format="$%,.2f" if has_dec else "$%,.0f"
                            )
                    else:
                        column_config[col] = st.column_config.Column(col_label)
                elif is_num:
                    has_dec = display_df[col].dropna().apply(lambda x: float(x) != int(float(x)) if pd.notna(x) else False).any() if not display_df[col].dropna().empty else False
                    column_config[col] = st.column_config.NumberColumn(
                        col_label,
                        format="%,.2f" if has_dec else "%,d"
                    )
                else:
                    column_config[col] = st.column_config.TextColumn(col_label)

            st.dataframe(display_df, column_config=column_config, width='stretch', hide_index=not is_ranking)
        except Exception:
            st.dataframe(df, width='stretch', hide_index=True)

        c_csv, c_excel, c_pdf, _ = st.columns([2, 2.5, 2.5, 3])
        with c_csv:
            st.download_button(
                "⬇️ Tải CSV" if not is_en else "⬇️ Download CSV",
                df.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"result_{turn_id}.csv",
                mime="text/csv",
                key=f"csv_{turn_id}",
                use_container_width=True
            )

        with c_excel:
            excel_bytes = export_to_excel(df, sheet_name=result.get("query", "Data"))
            st.download_button(
                "📊 Xuất Excel (.xlsx)" if not is_en else "📊 Export Excel (.xlsx)",
                excel_bytes,
                file_name=f"report_{turn_id}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"excel_{turn_id}",
                use_container_width=True
            )

        with c_pdf:
            chart_bytes = export_to_png(chart_fig, df=df, user_query=result.get("query", ""))
            pdf_bytes = export_to_pdf(result, df, chart_png_bytes=chart_bytes)
            st.download_button(
                "📄 Xuất Báo cáo PDF" if not is_en else "📄 Export PDF Report",
                pdf_bytes,
                file_name=f"executive_report_{turn_id}.pdf",
                mime="application/pdf",
                key=f"pdf_{turn_id}",
                use_container_width=True
            )

        exp_share_title = "📤 Chia sẻ Báo cáo qua Telegram Bot & Email" if not is_en else "📤 Share Report (Telegram Bot & Email)"
        with st.expander(exp_share_title, expanded=False):
            saved = load_saved_config()
            tab_tg, tab_em = st.tabs(["🚀 Telegram Bot", "📧 Gửi Email (Gmail / SMTP)"] if not is_en else ["🚀 Telegram Bot", "📧 Email (Gmail / SMTP)"])

            with tab_tg:
                st.caption("Gửi trực tiếp file Báo cáo PDF Executive kèm tóm tắt Insight vào nhóm Telegram.")
                tg_token = st.text_input(
                    "Telegram Bot Token",
                    value=st.session_state.get("telegram_bot_token") or saved.get("telegram_bot_token", ""),
                    type="password",
                    placeholder="123456789:ABCdef...",
                    key=f"tg_tok_{turn_id}"
                )
                tg_chat_id = st.text_input(
                    "Telegram Chat ID / Group ID",
                    value=st.session_state.get("telegram_chat_id") or saved.get("telegram_chat_id", ""),
                    placeholder="-100123456789 hoặc @channel_name",
                    key=f"tg_chat_{turn_id}"
                )

                if st.button("🚀 Gửi Báo Cáo vào Telegram", key=f"btn_send_tg_{turn_id}", type="primary", use_container_width=True):
                    if not tg_token or not tg_chat_id:
                        st.error("Vui lòng nhập Bot Token và Chat ID.")
                    else:
                        with st.spinner("Đang gửi file báo cáo PDF vào Telegram..."):
                            insight_summary = result.get("insights", "") or result.get("query", "")
                            clean_cap = re.sub(r"#+\s*", "", insight_summary)
                            clean_cap = clean_cap.replace("###", "").replace("**", "").replace("`", "")[:900]
                            ok, msg = send_telegram_report(
                                tg_token, tg_chat_id, clean_cap, pdf_bytes, filename=f"executive_report_{turn_id}.pdf"
                            )
                            if ok:
                                st.success(f"✅ {msg}")
                                st.toast(f"✅ {msg}", icon="🚀")
                            else:
                                st.error(f"❌ {msg}")

            with tab_em:
                st.caption(
                    "Gửi email báo cáo phân tích cho người nhận (Không cần mật khẩu qua Gmail Web / Ứng dụng Mail, hoặc gửi tự động qua SMTP)."
                    if not is_en else
                    "Send analytical report to stakeholders (Zero-password via Gmail Web / Mail Client, or headless SMTP)."
                )
                default_rec = st.session_state.get("email_receivers") or saved.get("email_receivers", "")
                if not default_rec:
                    default_rec = "huunghi1811@gmail.com"

                em_receivers = st.text_input(
                    "Email Người nhận (cách nhau bằng dấu phẩy)" if not is_en else "Recipient Emails (comma-separated)",
                    value=default_rec,
                    placeholder="huunghi1811@gmail.com, boss@company.com",
                    key=f"em_rec_{turn_id}"
                )
                em_subject = st.text_input(
                    "Tiêu đề Email" if not is_en else "Email Subject",
                    value=f"Báo cáo Điều hành: {result.get('query', 'Tổng quan Doanh nghiệp')}",
                    key=f"em_sub_{turn_id}"
                )

                # Chuẩn bị nội dung tóm tắt insight sạch cho body email
                insight_summary = result.get("insights", "") or result.get("query", "")
                clean_insight = re.sub(r"#+\s*", "", insight_summary)
                clean_insight = clean_insight.replace("**", "").replace("`", "").strip()
                if len(clean_insight) > 1200:
                    clean_insight = clean_insight[:1200] + "..."

                email_body = (
                    f"Kính gửi Anh/Chị,\n\n"
                    f"Hệ thống Trợ lý Dữ liệu Veraxus xin gửi tóm tắt báo cáo phân tích điều hành:\n\n"
                    f"📌 Câu hỏi / Nội dung phân tích: {result.get('query', '')}\n\n"
                    f"💡 Tóm tắt Nhận định & Insight chiến lược:\n"
                    f"{clean_insight}\n\n"
                    f"---\n"
                    f"Trân trọng,\n"
                    f"Hệ thống Báo cáo Trực quan Veraxus Business Agent"
                )

                target_to = em_receivers.strip() if em_receivers.strip() else "huunghi1811@gmail.com"
                first_target = target_to.split(",")[0].strip()
                gmail_url = build_gmail_compose_url(target_to, em_subject, email_body)
                mailto_url = build_mailto_url(target_to, em_subject, email_body)

                st.markdown("---")
                st.markdown(
                    "##### ⚡ Cách 1: Gửi Trực Tiếp Không Cần Mật Khẩu (Khuyên Dùng)"
                    if not is_en else
                    "##### ⚡ Method 1: Send Directly Without Password (Recommended)"
                )
                c_btn_gmail, c_btn_mail = st.columns(2)
                with c_btn_gmail:
                    st.link_button(
                        f"🚀 Mở Gmail Gửi Ngay Cho {first_target}",
                        url=gmail_url,
                        type="primary",
                        use_container_width=True,
                        help="Mở thẳng trình soạn thảo Gmail đã điền sẵn người nhận, tiêu đề và toàn bộ tóm tắt phân tích — Không cần mật khẩu!"
                    )
                with c_btn_mail:
                    st.link_button(
                        "✉️ Mở Ứng Dụng Mail (Apple Mail / Outlook)",
                        url=mailto_url,
                        use_container_width=True,
                        help="Mở ứng dụng thư mặc định trên máy tính của bạn."
                    )

                st.caption(
                    "💡 *Mẹo: Khi mở Gmail, bạn có thể kéo thả file PDF vừa tải ở nút '📄 Xuất Báo cáo PDF' vào email để đính kèm trọn bộ báo cáo.*"
                    if not is_en else
                    "💡 *Tip: In Gmail, you can drag & drop the downloaded PDF report directly into your email as an attachment.*"
                )

                # Tùy chọn gửi ngầm qua SMTP
                with st.expander(
                    "⚙️ Cách 2: Gửi Tự Động Ngầm (Yêu cầu Mật khẩu Ứng dụng SMTP)"
                    if not is_en else
                    "⚙️ Method 2: Headless Background Sending (Requires SMTP Password)",
                    expanded=False
                ):
                    st.caption(
                        "Gửi tự động file PDF đính kèm ngầm dưới nền mà không cần mở trình duyệt."
                        if not is_en else
                        "Automatically send the PDF report in the background via SMTP server."
                    )
                    if st.button("📧 Gửi Báo Cáo Ngầm qua SMTP", key=f"btn_send_em_{turn_id}", use_container_width=True):
                        smtp_server = st.session_state.get("smtp_server") or saved.get("smtp_server", "smtp.gmail.com")
                        smtp_port = st.session_state.get("smtp_port") or saved.get("smtp_port", "587")
                        smtp_user = st.session_state.get("smtp_user") or saved.get("smtp_user", "")
                        smtp_pass = st.session_state.get("smtp_pass") or saved.get("smtp_pass", "")

                        if not smtp_user or not smtp_pass:
                            st.warning(
                                "⚠️ Bạn chưa nhập Mật khẩu Ứng dụng SMTP trong Cài đặt. Hãy sử dụng nút **'🚀 Mở Gmail Gửi Ngay'** ở trên để gửi trực tiếp mà không cần mật khẩu!"
                                if not is_en else
                                "⚠️ SMTP credentials missing. Please use the '🚀 Open Gmail Compose' button above to send password-free!"
                            )
                        elif not em_receivers:
                            st.error("Vui lòng nhập email người nhận.")
                        else:
                            with st.spinner("Đang gửi email đính kèm báo cáo..."):
                                ok, msg = send_email_report(
                                    smtp_server, smtp_port, smtp_user, smtp_pass,
                                    em_receivers, em_subject, insight_summary, pdf_bytes,
                                    filename=f"executive_report_{turn_id}.pdf"
                                )
                                if ok:
                                    st.success(f"✅ {msg}")
                                    st.toast(f"✅ {msg}", icon="📧")
                                else:
                                    st.error(f"❌ {msg}")
    return _sp_render_result_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

