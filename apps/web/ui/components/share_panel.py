"""Report sharing panel (Telegram & Email) extracted from _part_24.py."""

from __future__ import annotations

import re

import streamlit as st

from server.shared.config_store import load_saved_config
from server.analytics.share_report import (
    build_gmail_compose_url,
    build_mailto_url,
    send_email_report,
    send_telegram_report,
)


def render_report_share_panel(
    *,
    result: dict,
    pdf_bytes: bytes,
    turn_id: str,
    is_en: bool = False,
) -> None:
    """Render clean, emoji-free report sharing options without hardcoded recipients."""
    exp_share_title = (
        "Share Report (Telegram & Email)"
        if is_en
        else "Chia sẻ báo cáo qua Telegram & Email"
    )
    with st.expander(exp_share_title, expanded=False):
        saved = load_saved_config()
        tab_tg, tab_em = st.tabs(
            ["Telegram Bot", "Email (Gmail / SMTP)"]
            if is_en
            else ["Telegram Bot", "Gửi Email (Gmail / SMTP)"]
        )

        with tab_tg:
            st.caption(
                "Send the executive PDF report and summary directly to a Telegram chat."
                if is_en
                else "Gửi trực tiếp file báo cáo PDF kèm tóm tắt nhận định vào nhóm Telegram."
            )
            tg_token = st.text_input(
                "Telegram Bot Token",
                value=st.session_state.get("telegram_bot_token") or saved.get("telegram_bot_token", ""),
                type="password",
                placeholder="123456789:ABCdef...",
                key=f"tg_tok_{turn_id}",
            )
            tg_chat_id = st.text_input(
                "Telegram Chat ID / Group ID",
                value=st.session_state.get("telegram_chat_id") or saved.get("telegram_chat_id", ""),
                placeholder="-100123456789 or @channel_name" if is_en else "-100123456789 hoặc @channel_name",
                key=f"tg_chat_{turn_id}",
            )

            btn_tg_lbl = "Send Report to Telegram" if is_en else "Gửi báo cáo vào Telegram"
            if st.button(btn_tg_lbl, key=f"btn_send_tg_{turn_id}", type="primary", use_container_width=True):
                if not tg_token or not tg_chat_id:
                    st.error(
                        "Please enter both Bot Token and Chat ID."
                        if is_en
                        else "Vui lòng nhập Bot Token và Chat ID."
                    )
                else:
                    with st.spinner("Sending PDF report to Telegram..." if is_en else "Đang gửi file báo cáo PDF vào Telegram..."):
                        insight_summary = result.get("insights", "") or result.get("query", "")
                        clean_cap = re.sub(r"#+\s*", "", insight_summary)
                        clean_cap = clean_cap.replace("###", "").replace("**", "").replace("`", "")[:900]
                        ok, msg = send_telegram_report(
                            tg_token,
                            tg_chat_id,
                            clean_cap,
                            pdf_bytes,
                            filename=f"executive_report_{turn_id}.pdf",
                        )
                        if ok:
                            st.success(msg)
                            st.toast(msg)
                        else:
                            st.error(msg)

        with tab_em:
            st.caption(
                "Send analytical report to stakeholders via Gmail Web, default Mail client, or SMTP."
                if is_en
                else "Gửi email báo cáo phân tích qua Gmail Web, ứng dụng Mail hoặc SMTP."
            )
            default_rec = (
                st.session_state.get("email_receivers")
                or saved.get("email_receivers", "")
                or ""
            )

            em_receivers = st.text_input(
                "Recipient Emails (comma-separated)" if is_en else "Email người nhận (cách nhau bằng dấu phẩy)",
                value=default_rec,
                placeholder="stakeholder@company.com, manager@company.com",
                key=f"em_rec_{turn_id}",
            )
            default_subject = (
                f"Executive Report: {result.get('query', 'Business Overview')}"
                if is_en
                else f"Báo cáo điều hành: {result.get('query', 'Tổng quan doanh nghiệp')}"
            )
            em_subject = st.text_input(
                "Email Subject" if is_en else "Tiêu đề Email",
                value=default_subject,
                key=f"em_sub_{turn_id}",
            )

            insight_summary = result.get("insights", "") or result.get("query", "")
            clean_insight = re.sub(r"#+\s*", "", insight_summary)
            clean_insight = clean_insight.replace("**", "").replace("`", "").strip()
            if len(clean_insight) > 1200:
                clean_insight = clean_insight[:1200] + "..."

            if is_en:
                email_body = (
                    "Hello,\n\n"
                    "Here is the executive summary generated by Veraxus:\n\n"
                    f"Question: {result.get('query', '')}\n\n"
                    f"Key Insights:\n{clean_insight}\n\n"
                    "---\n"
                    "Sent from Veraxus Business Analytics Assistant"
                )
            else:
                email_body = (
                    "Kính gửi Anh/Chị,\n\n"
                    "Hệ thống trợ lý dữ liệu Veraxus xin gửi tóm tắt báo cáo phân tích điều hành:\n\n"
                    f"Nội dung phân tích: {result.get('query', '')}\n\n"
                    f"Tóm tắt nhận định chính:\n{clean_insight}\n\n"
                    "---\n"
                    "Trân trọng,\n"
                    "Hệ thống báo cáo Veraxus"
                )

            target_to = em_receivers.strip()
            gmail_url = build_gmail_compose_url(target_to, em_subject, email_body)
            mailto_url = build_mailto_url(target_to, em_subject, email_body)

            st.markdown("---")
            st.markdown(
                "##### Method 1: Send via Mail Client (No Password)"
                if is_en
                else "##### Cách 1: Gửi trực tiếp không cần mật khẩu"
            )
            c_btn_gmail, c_btn_mail = st.columns(2)
            gmail_btn_lbl = (
                f"Open Gmail ({target_to.split(',')[0].strip()})"
                if target_to
                else ("Open Gmail Compose" if is_en else "Mở Gmail soạn email")
            )
            with c_btn_gmail:
                st.link_button(
                    gmail_btn_lbl,
                    url=gmail_url,
                    type="primary",
                    use_container_width=True,
                    help=(
                        "Open Gmail compose pre-filled with subject and insight summary."
                        if is_en
                        else "Mở trình soạn thảo Gmail đã điền sẵn tiêu đề và tóm tắt phân tích."
                    ),
                )
            with c_btn_mail:
                st.link_button(
                    "Open Mail App (Apple Mail / Outlook)" if is_en else "Mở ứng dụng Mail (Apple Mail / Outlook)",
                    url=mailto_url,
                    use_container_width=True,
                    help="Open default mail client." if is_en else "Mở ứng dụng thư mặc định trên thiết bị.",
                )

            st.caption(
                "Tip: Attach the downloaded PDF report directly inside Gmail before sending."
                if is_en
                else "Lưu ý: Khi mở Gmail, bạn có thể đính kèm trực tiếp file PDF vừa tải từ nút Xuất Báo cáo PDF."
            )

            with st.expander(
                "Method 2: Automatic Background Sending (SMTP)"
                if is_en
                else "Cách 2: Gửi tự động ngầm qua SMTP",
                expanded=False,
            ):
                st.caption(
                    "Send the PDF report automatically in the background using configured SMTP credentials."
                    if is_en
                    else "Gửi tự động file PDF đính kèm ngầm qua máy chủ SMTP đã cấu hình."
                )
                if st.button("Send via SMTP" if is_en else "Gửi báo cáo qua SMTP", key=f"btn_send_em_{turn_id}", use_container_width=True):
                    smtp_server = st.session_state.get("smtp_server") or saved.get("smtp_server", "smtp.gmail.com")
                    smtp_port = st.session_state.get("smtp_port") or saved.get("smtp_port", "587")
                    smtp_user = st.session_state.get("smtp_user") or saved.get("smtp_user", "")
                    smtp_pass = st.session_state.get("smtp_pass") or saved.get("smtp_pass", "")

                    if not smtp_user or not smtp_pass:
                        st.warning(
                            "SMTP credentials are missing in Settings. Use 'Open Gmail Compose' above instead."
                            if is_en
                            else "Chưa cấu hình mật khẩu ứng dụng SMTP trong Cài đặt. Vui lòng dùng nút Mở Gmail ở trên."
                        )
                    elif not target_to:
                        st.error(
                            "Please enter at least one recipient email."
                            if is_en
                            else "Vui lòng nhập ít nhất một email người nhận."
                        )
                    else:
                        with st.spinner("Sending email report..." if is_en else "Đang gửi email đính kèm báo cáo..."):
                            ok, msg = send_email_report(
                                smtp_server,
                                smtp_port,
                                smtp_user,
                                smtp_pass,
                                target_to,
                                em_subject,
                                insight_summary,
                                pdf_bytes,
                                filename=f"executive_report_{turn_id}.pdf",
                            )
                            if ok:
                                st.success(msg)
                                st.toast(msg)
                            else:
                                st.error(msg)
