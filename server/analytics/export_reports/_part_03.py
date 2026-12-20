from __future__ import annotations
from server.analytics.export_reports._imports import *  # noqa: F401,F403

def __export_to_pdf_step_2_try_body(*, buffer=None, chart_png_bytes=None, df=None, result=None, **_extra):
    from server.shared.column_labels import format_col_title

    # 1. Đăng ký Font Unicode Tiếng Việt từ thư mục dự án
    font_name, font_name_bold = setup_pdf_fonts()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=45,
        bottomMargin=48
    )

    styles = getSampleStyleSheet()

    # Bảng màu sắc chuẩn McKinsey / BCG
    MCK_NAVY = colors.HexColor("#0F2042")      # Deep McKinsey Navy
    MCK_BLUE = colors.HexColor("#1E3A8A")      # Strategic Consulting Blue
    ACCENT_GOLD = colors.HexColor("#C5A059")   # Executive Gold / Champagne
    TEXT_DARK = colors.HexColor("#1E293B")     # Slate 800
    TEXT_MUTED = colors.HexColor("#64748B")    # Slate 500
    BG_LIGHT = colors.HexColor("#F8FAFC")      # Slate 50
    BORDER_LIGHT = colors.HexColor("#E2E8F0")  # Slate 200

    # Typography Styles - Trang Bìa
    cover_eyebrow = ParagraphStyle(
        "CoverEyebrow", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=8.5, leading=11,
        textColor=TEXT_MUTED, spaceAfter=6
    )
    cover_tag = ParagraphStyle(
        "CoverTag", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=8.5, leading=12,
        textColor=ACCENT_GOLD, spaceAfter=10
    )
    cover_title = ParagraphStyle(
        "CoverTitle", parent=styles["Heading1"],
        fontName=font_name_bold, fontSize=20, leading=26,
        textColor=MCK_NAVY, spaceAfter=8
    )
    cover_subtitle = ParagraphStyle(
        "CoverSubtitle", parent=styles["Normal"],
        fontName=font_name, fontSize=9.5, leading=14.5,
        textColor=colors.HexColor("#475569"), spaceAfter=14
    )
    cover_box_title = ParagraphStyle(
        "CoverBoxTitle", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=10, leading=14,
        textColor=MCK_NAVY, spaceAfter=6
    )
    cover_box_text = ParagraphStyle(
        "CoverBoxText", parent=styles["Normal"],
        fontName=font_name, fontSize=8.5, leading=13.5,
        textColor=colors.HexColor("#334155"), spaceAfter=4
    )
    cover_meta_label = ParagraphStyle(
        "CoverMetaLabel", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=8, leading=12,
        textColor=TEXT_MUTED
    )
    cover_meta_val = ParagraphStyle(
        "CoverMetaVal", parent=styles["Normal"],
        fontName=font_name, fontSize=8, leading=12,
        textColor=TEXT_DARK
    )

    # Typography Styles - Nội Dung Chính
    section_style = ParagraphStyle(
        "SectionHead", parent=styles["Heading2"],
        fontName=font_name_bold, fontSize=11.5, leading=15,
        textColor=MCK_NAVY, spaceBefore=14, spaceAfter=7,
        keepWithNext=True
    )
    sub_section_style = ParagraphStyle(
        "SubSectionHead", parent=styles["Heading3"],
        fontName=font_name_bold, fontSize=9.5, leading=13.5,
        textColor=MCK_BLUE, spaceBefore=8, spaceAfter=4, leftIndent=2,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        "BodyText", parent=styles["Normal"],
        fontName=font_name, fontSize=8.5, leading=12.5,
        textColor=TEXT_DARK, spaceAfter=3
    )
    bullet_style = ParagraphStyle(
        "BulletText", parent=styles["Normal"],
        fontName=font_name, fontSize=8.5, leading=13,
        textColor=TEXT_DARK, leftIndent=12, spaceAfter=3
    )
    kpi_style = ParagraphStyle(
        "KPIStyle", parent=styles["Normal"],
        fontName=font_name, fontSize=8.0, leading=12.0,
        textColor=TEXT_MUTED, leftIndent=18, spaceAfter=4
    )

    table_cell = ParagraphStyle(
        "TableCell", parent=styles["Normal"],
        fontName=font_name, fontSize=7.5, leading=10.5,
        textColor=TEXT_DARK
    )
    table_cell_bold = ParagraphStyle(
        "TableCellBold", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=7.5, leading=10.5,
        textColor=MCK_NAVY
    )
    table_cell_num = ParagraphStyle(
        "TableCellNum", parent=styles["Normal"],
        fontName=font_name, fontSize=7.5, leading=10.5,
        alignment=2, textColor=TEXT_DARK
    )
    table_cell_num_bold = ParagraphStyle(
        "TableCellNumBold", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=7.5, leading=10.5,
        alignment=2, textColor=MCK_NAVY
    )
    table_header = ParagraphStyle(
        "TableHead", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=7.5, leading=10.5,
        textColor=colors.white, alignment=0
    )
    table_header_num = ParagraphStyle(
        "TableHeadNum", parent=styles["Normal"],
        fontName=font_name_bold, fontSize=7.5, leading=10.5,
        textColor=colors.white, alignment=2
    )

    story = []

    # =========================================================
    # TRANG BÌA (EXECUTIVE COVER PAGE) - MCKINSEY / BCG STYLE
    # =========================================================
    story.append(Paragraph("STRATEGIC BUSINESS INTELLIGENCE &amp; EXECUTIVE DECISION REPORT", cover_eyebrow))
    story.append(HRFlowable(width="100%", thickness=2.5, color=MCK_NAVY, spaceBefore=2, spaceAfter=22))

    story.append(Spacer(1, 15))
    story.append(Paragraph("EXECUTIVE BRIEFING &bull; CHIẾN LƯỢC QUẢN TRỊ KINH DOANH", cover_tag))

    raw_query = result.get("query", "")
    clean_q = clean_text_for_pdf(raw_query)
    query_title = clean_q.upper() if clean_q else "BÁO CÁO PHÂN TÍCH HIỆU SUẤT DOANH NGHIỆP"
    story.append(Paragraph(f"BÁO CÁO PHÂN TÍCH:<br/>{query_title}", cover_title))

    story.append(HRFlowable(width="80", thickness=3.0, color=ACCENT_GOLD, hAlign='LEFT', spaceBefore=8, spaceAfter=14))

    story.append(Paragraph(
        "Tài liệu phân tích chiến lược chuyên sâu về cơ cấu kinh doanh, biên lợi nhuận và hiệu quả vận hành, "
        "được tổng hợp từ cơ sở dữ liệu doanh nghiệp toàn diện phục vụ công tác điều hành cấp cao.",
        cover_subtitle
    ))

    story.append(Spacer(1, 20))

    # Executive Summary Callout Box trên trang bìa
    total_rows = len(df) if df is not None else 0
    now_dt = datetime.datetime.now()
    now_str = now_dt.strftime("%d/%m/%Y")
    now_full = now_dt.strftime("%d/%m/%Y - %H:%M")

    summary_box_content = [
        [Paragraph("<b>TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY)</b>", cover_box_title)],
        [Paragraph("&bull; <b>Mục tiêu &amp; Trọng tâm:</b> Phân tích đối sánh chuyên sâu các chỉ số hiệu quả kinh doanh cốt lõi theo thời gian thực.", cover_box_text)],
        [Paragraph(f"&bull; <b>Quy mô Tập dữ liệu:</b> Tổng hợp và xử lý dữ liệu từ {total_rows:,} đối tượng vận hành trên toàn hệ thống.", cover_box_text)],
        [Paragraph("&bull; <b>Giá trị Chiến lược:</b> Cung cấp luận cứ định lượng giúp Hội đồng Quản trị &amp; Ban Điều hành tối ưu hóa nguồn lực và gia tăng biên lợi nhuận.", cover_box_text)]
    ]
    summary_box = Table(summary_box_content, colWidths=[515])
    summary_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
        ("LINELEFT", (0, 0), (0, -1), 3.5, MCK_NAVY),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("PADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
    ]))
    story.append(summary_box)

    story.append(Spacer(1, 40))

    # Metadata Box chân trang bìa
    meta_table_data = [
        [
            Paragraph("<b>Đơn vị thực hiện:</b>", cover_meta_label),
            Paragraph("Ban Phân Tích Dữ Liệu &amp; Tư Vấn Chiến Lược", cover_meta_val),
            Paragraph("<b>Phân loại bảo mật:</b>", cover_meta_label),
            Paragraph("<font color='#DC2626'><b>STRICTLY CONFIDENTIAL</b></font>", cover_meta_val),
        ],
        [
            Paragraph("<b>Cấp tiếp nhận:</b>", cover_meta_label),
            Paragraph("Hội Đồng Quản Trị &amp; Ban Giám Đốc", cover_meta_val),
            Paragraph("<b>Mã báo cáo:</b>", cover_meta_label),
            Paragraph(f"REP-{now_dt.strftime('%Y%m%d%H%M')}", cover_meta_val),
        ],
        [
            Paragraph("<b>Ngày phát hành:</b>", cover_meta_label),
            Paragraph(now_full, cover_meta_val),
            Paragraph("<b>Phiên bản:</b>", cover_meta_label),
            Paragraph("Official Release 1.0 (McKinsey Style)", cover_meta_val),
        ],
    ]
    meta_table = Table(meta_table_data, colWidths=[100, 160, 110, 145])
    meta_table.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(meta_table)

    # NGẮT TRANG BÌA SANG TRANG NỘI DUNG CHÍNH
    story.append(PageBreak())

    # =========================================================
    # TRANG NỘI DUNG (PAGE 2+) - DATA & STRATEGIC INSIGHTS
    # =========================================================

    # 1. BẢNG TỔNG HỢP DỮ LIỆU ĐIỀU HÀNH
    sec_counter = 1
    story.append(Paragraph(f"{sec_counter}. BẢNG TỔNG HỢP DỮ LIỆU ĐIỀU HÀNH (EXECUTIVE PERFORMANCE DATA)", section_style))
    return ___export_to_pdf_step_2_try_body_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

