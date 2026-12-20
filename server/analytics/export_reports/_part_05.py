from __future__ import annotations
from server.analytics.export_reports._imports import *  # noqa: F401,F403

def export_resolution_to_pdf(res: Any, layer_id: str = "overview", time_label: str = "", doc_code: str = None, **kwargs) -> bytes:
    """Xuất văn bản Nghị Quyết Hội Đồng Quản Trị & Ban Điều Hành chuẩn mực sang định dạng PDF:
    - Tiêu đề văn bản, Căn cứ pháp lý & Mã văn bản chính thức
    - Căn cứ vận hành & Chẩn đoán dữ liệu thực tế (Điểm bất thường, lượng hóa rủi ro)
    - Quyết nghị kế hoạch hành động 3 tầng (Cấp bách, Tái cấu trúc, Bền vững)
    - Hệ thống chỉ số OKRs cam kết & Bảng phân công trách nhiệm RACI (Header tương phản cao sắc nét)
    - Điều khoản thi hành & Chữ ký ban hành
    - 100% hỗ trợ tiếng Việt Unicode sắc nét, không lỗi font hay rò rỉ thẻ XML/Markdown.
    """
    if res is None:
        return b""
    if not isinstance(res, dict):
        res = {}

    buffer = io.BytesIO()
    try:
        # 1. Đăng ký Font Unicode Tiếng Việt chuẩn Font Family
        font_name, font_name_bold = setup_pdf_fonts()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=38,
            rightMargin=38,
            topMargin=42,
            bottomMargin=45
        )

        styles = getSampleStyleSheet()

        # Bảng màu sắc chuẩn Executive
        MCK_NAVY = colors.HexColor("#0F2042")      # Deep McKinsey Navy
        MCK_BLUE = colors.HexColor("#1E3A8A")      # Strategic Consulting Blue
        ACCENT_GOLD = colors.HexColor("#C5A059")   # Executive Gold
        TEXT_DARK = colors.HexColor("#1E293B")     # Slate 800
        TEXT_MUTED = colors.HexColor("#64748B")    # Slate 500
        BG_LIGHT = colors.HexColor("#F8FAFC")      # Slate 50
        BORDER_LIGHT = colors.HexColor("#E2E8F0")  # Slate 200

        title_style = ParagraphStyle(
            "ResTitle", parent=styles["Heading1"],
            fontName=font_name_bold, fontSize=15, leading=20,
            textColor=MCK_NAVY, alignment=1, spaceAfter=4,
            keepWithNext=True
        )
        meta_style = ParagraphStyle(
            "ResMeta", parent=styles["Normal"],
            fontName=font_name, fontSize=8.0, leading=12,
            textColor=TEXT_MUTED, alignment=1, spaceAfter=10,
            keepWithNext=True
        )
        section_style = ParagraphStyle(
            "ResSection", parent=styles["Heading2"],
            fontName=font_name_bold, fontSize=10.5, leading=14,
            textColor=MCK_NAVY, spaceBefore=10, spaceAfter=5,
            keepWithNext=True
        )
        subsection_style = ParagraphStyle(
            "ResSubSection", parent=styles["Heading3"],
            fontName=font_name_bold, fontSize=9.0, leading=13,
            textColor=MCK_BLUE, spaceBefore=5, spaceAfter=3,
            keepWithNext=True
        )
        body_style = ParagraphStyle(
            "ResBody", parent=styles["Normal"],
            fontName=font_name, fontSize=8.0, leading=12.5,
            textColor=TEXT_DARK, spaceAfter=3
        )
        bullet_style = ParagraphStyle(
            "ResBullet", parent=styles["Normal"],
            fontName=font_name, fontSize=8.0, leading=12.5,
            textColor=TEXT_DARK, leftIndent=8, spaceAfter=3
        )
        legal_basis_style = ParagraphStyle(
            "ResLegal", parent=styles["Normal"],
            fontName=font_name, fontSize=7.5, leading=11.5,
            textColor=colors.HexColor("#475569"), leftIndent=6, spaceAfter=2
        )
        table_cell = ParagraphStyle(
            "ResCell", parent=styles["Normal"],
            fontName=font_name, fontSize=7.8, leading=11,
            textColor=TEXT_DARK
        )
        table_cell_bold = ParagraphStyle(
            "ResCellBold", parent=styles["Normal"],
            fontName=font_name_bold, fontSize=7.8, leading=11,
            textColor=MCK_NAVY
        )
        table_header_cell = ParagraphStyle(
            "ResHeaderCell", parent=styles["Normal"],
            fontName=font_name_bold, fontSize=8.0, leading=11.5,
            textColor=colors.white, alignment=0
        )
        table_header_cell_center = ParagraphStyle(
            "ResHeaderCellCenter", parent=styles["Normal"],
            fontName=font_name_bold, fontSize=8.0, leading=11.5,
            textColor=colors.white, alignment=1
        )

        story = []

        health_status = res.get("health_status", "OPTIMAL")
        health_score = res.get("health_score", 95)
        anomalies = res.get("anomalies", [])
        immediate_actions = res.get("immediate_actions", [])
        structural_optimizations = res.get("structural_optimizations", [])
        sustainable_strategies = res.get("sustainable_strategies", [])
        okrs = res.get("okrs", [])
        t_label = time_label or res.get("time_label", "")

        layer_names = {
            "hr": "Khối Nhân Sự & Tổ Chức (Human Resources)",
            "sales": "Khối Kinh Doanh & Bán Hàng (Sales Performance)",
            "finance": "Khối Tài Chính & Kế Toán (Finance & Controlling)",
            "operations": "Khối Vận Hành & Chuỗi Cung Ứng (Operations)",
            "overview": "Toàn Diện Doanh Nghiệp (Enterprise Overview)"
        }
        layer_display = layer_names.get(str(layer_id).lower(), "Toàn Diện Doanh Nghiệp (Enterprise Overview)")

        # 1. Header Quốc Hiệu & Tiêu Đề Văn Bản
        story.append(Paragraph("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", ParagraphStyle("VN1", fontName=font_name_bold, fontSize=8.5, alignment=1, textColor=MCK_NAVY)))
        story.append(Paragraph("Độc lập - Tự do - Hạnh phúc", ParagraphStyle("VN2", fontName=font_name, fontSize=8.0, alignment=1, textColor=TEXT_MUTED, spaceAfter=6)))
        story.append(HRFlowable(width="28%", thickness=0.8, color=ACCENT_GOLD, spaceAfter=10, hAlign="CENTER"))

        if doc_code:
            doc_code_meta = f"Mã văn bản: {doc_code} &bull; Ngày ban hành: {datetime.date.today().strftime('%d/%m/%Y')}"
        else:
            clean_t_code = t_label.replace(' ', '').replace('—', '_').replace('-', '_')
            doc_code_meta = f"Mã văn bản: NQ-BĐH/{clean_t_code or 'STRAT'} &bull; Ngày ban hành: {datetime.date.today().strftime('%d/%m/%Y')}"
        story.append(Paragraph(doc_code_meta, meta_style))

        # Khung tóm tắt sức khỏe vận hành & phạm vi quản trị
        clean_health_status = clean_text_for_pdf(health_status)
        health_color = "#DC2626" if "CRITICAL" in health_status else ("#D97706" if "WARNING" in health_status else "#16A34A")
        summary_table_data = [
            [
                Paragraph("<b>Kỳ Khảo Sát & Phạm Vi:</b>", table_cell_bold),
                Paragraph(t_label, table_cell),
                Paragraph("<b>Sức Khỏe Vận Hành:</b>", table_cell_bold),
                Paragraph(f"<font color='{health_color}'><b>{clean_health_status} ({health_score}/100)</b></font>", table_cell)
            ],
            [
                Paragraph("<b>Phân Hệ Quản Trị:</b>", table_cell_bold),
                Paragraph(layer_display, table_cell),
                Paragraph("<b>Cơ Chế Giám Sát:</b>", table_cell_bold),
                Paragraph("Ban Điều Hành &amp; HĐQT Giám Sát Trực Tiếp", table_cell)
            ]
        ]
        summary_table = Table(summary_table_data, colWidths=[115, 145, 115, 144])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.8, BORDER_LIGHT),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_LIGHT),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 6))

        # Căn cứ pháp lý & Quy chế
        story.append(Paragraph("<i>&bull; Căn cứ Điều lệ Tổ chức &amp; Hoạt động của Doanh nghiệp;</i>", legal_basis_style))
        story.append(Paragraph("<i>&bull; Căn cứ Báo cáo Giám sát Vận hành &amp; Phân tích Dị thường Dữ liệu tự động Veraxus;</i>", legal_basis_style))
        story.append(Paragraph("<i>&bull; Căn cứ Biên bản họp thống nhất của Hội đồng Quản trị &amp; Ban Điều hành doanh nghiệp.</i>", legal_basis_style))
        story.append(Spacer(1, 6))

        # ĐIỀU 1. CĂN CỨ VẬN HÀNH & KẾT QUẢ CHẨN ĐOÁN DỮ LIỆU ĐỊNH LƯỢNG
        story.append(Paragraph("ĐIỀU 1. CĂN CỨ VẬN HÀNH & KẾT QUẢ CHẨN ĐOÁN DỮ LIỆU ĐỊNH LƯỢNG", section_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_LIGHT, spaceAfter=5))

        if anomalies:
            for idx, a in enumerate(anomalies, 1):
                clean_title = clean_text_for_pdf(a.get("title", ""))
                clean_sev = clean_text_for_pdf(a.get("severity", ""))
                clean_metrics = clean_text_for_pdf(a.get("metrics_summary", ""))
                clean_rc = clean_text_for_pdf(a.get("root_cause", ""))
                clean_imp = clean_text_for_pdf(a.get("quantified_impact", ""))

                sev_c = "#DC2626" if "CRITICAL" in a.get("severity", "") else "#D97706"

                story.append(Paragraph(f"<b>1.{idx}. {clean_title}</b> [<font color='{sev_c}'><b>{clean_sev}</b></font>]", subsection_style))
                story.append(Paragraph(f"&bull; <b>Số liệu thực tế:</b> {clean_metrics}", bullet_style))
                story.append(Paragraph(f"&bull; <b>Nguyên nhân gốc rễ (Root Cause):</b> {clean_rc}", bullet_style))
                story.append(Paragraph(f"&bull; <b>Lượng hóa rủi ro & tác động:</b> <font color='#DC2626'>{clean_imp}</font>", bullet_style))
                story.append(Spacer(1, 3))
        else:
            story.append(Paragraph(f"&bull; Toàn bộ các chỉ số vận hành duy trì trạng thái ổn định và cân bằng trong {t_label}.", body_style))

        # ĐIỀU 2. QUYẾT NGHỊ KẾ HOẠCH HÀNH ĐỘNG CHIẾN LƯỢC 3 TẦNG
        story.append(Spacer(1, 4))
        story.append(Paragraph("ĐIỀU 2. QUYẾT NGHỊ KẾ HOẠCH HÀNH ĐỘNG CHIẾN LƯỢC 3 TẦNG", section_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_LIGHT, spaceAfter=5))

        story.append(Paragraph("1. TẦNG 1: CAN THIỆP CẤP BÁCH (0 — 30 NGÀY)", subsection_style))
        for act in immediate_actions:
            story.append(Paragraph(f"&bull; {clean_text_for_pdf(act)}", bullet_style))
        story.append(Spacer(1, 3))

        story.append(Paragraph("2. TẦNG 2: TÁI CẤU TRÚC & HOÀN THIỆN CHÍNH SÁCH (1 — 2 QUÝ)", subsection_style))
        for act in structural_optimizations:
            story.append(Paragraph(f"&bull; {clean_text_for_pdf(act)}", bullet_style))
        story.append(Spacer(1, 3))

        story.append(Paragraph("3. TẦNG 3: QUY HOẠCH NGUỒN LỰC & PHÁT TRIỂN BỀN VỮNG (1 — 3 NĂM)", subsection_style))
        for act in sustainable_strategies:
            story.append(Paragraph(f"&bull; {clean_text_for_pdf(act)}", bullet_style))
        story.append(Spacer(1, 5))

        # ĐIỀU 3. HỆ THỐNG CHỈ SỐ CAM KẾT OKRS & PHÂN CÔNG TRÁCH NHIỆM RACI
        story.append(Paragraph("ĐIỀU 3. HỆ THỐNG CHỈ SỐ CAM KẾT OKRS & PHÂN CÔNG TRÁCH NHIỆM RACI", section_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_LIGHT, spaceAfter=5))

        for okr in okrs:
            story.append(Paragraph(f"&bull; <b>Chỉ số cam kết (OKR):</b> {clean_text_for_pdf(okr)}", bullet_style))
        story.append(Spacer(1, 5))

        # Bảng ma trận RACI với Header tương phản cao (chữ trắng trên nền Navy)
        raci_data = [
            [
                Paragraph("<b>Đơn Vị / Vị Trí Phụ Trách</b>", table_header_cell),
                Paragraph("<b>Vai Trò RACI</b>", table_header_cell_center),
                Paragraph("<b>Nội Dung Phụ Trách & Nhiệm Vụ Cốt Lõi</b>", table_header_cell)
            ],
            [
                Paragraph("<b>Ban Tổng Giám Đốc (CEO / Board)</b>", table_cell),
                Paragraph("<font color='#DC2626'><b>A</b> (Accountable)</font>", ParagraphStyle("R1", parent=table_cell, alignment=1)),
                Paragraph("Phê duyệt định biên ngân sách, quyết định tái cơ cấu và ký ban hành nghị quyết.", table_cell)
            ],
            [
                Paragraph("<b>Giám Đốc Nhân Sự (CHRO)</b>", table_cell),
                Paragraph("<font color='#1E40AF'><b>R</b> (Responsible)</font>", ParagraphStyle("R2", parent=table_cell, alignment=1)),
                Paragraph("Chủ trì thực thi Tầng 1 & Tầng 2, chuẩn hóa Salary Banding và lộ trình thăng tiến.", table_cell)
            ],
            [
                Paragraph("<b>Giám Đốc Vận Hành / Kỹ Thuật (COO/CTO)</b>", table_cell),
                Paragraph("<font color='#1E40AF'><b>R</b> (Responsible)</font>", ParagraphStyle("R3", parent=table_cell, alignment=1)),
                Paragraph("Tái bố trí định biên lao động, chuẩn hóa quy trình và kiện toàn đội ngũ Lead cấp trung.", table_cell)
            ],
            [
                Paragraph("<b>Giám Đốc Tài Chính (CFO)</b>", table_cell),
                Paragraph("<font color='#D97706'><b>C</b> (Consulted)</font>", ParagraphStyle("R4", parent=table_cell, alignment=1)),
                Paragraph("Thẩm định quỹ lương, mô phỏng chi phí tối ưu và kiểm soát ngân sách vận hành.", table_cell)
            ],
            [
                Paragraph("<b>Trưởng Bộ Phận / Line Managers</b>", table_cell),
                Paragraph("<font color='#64748B'><b>I</b> (Informed)</font>", ParagraphStyle("R5", parent=table_cell, alignment=1)),
                Paragraph("Tiếp nhận hướng dẫn, truyền thông chính sách mới và giám sát thực thi tại cơ sở.", table_cell)
            ],
        ]
        raci_table = Table(raci_data, colWidths=[135, 95, 289])
        raci_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2042")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 0.8, BORDER_LIGHT),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_LIGHT),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
            ("PADDING", (0, 0), (-1, -1), 4.5),
            ("TOPPADDING", (0, 0), (-1, 0), 5.5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 5.5),
        ]))
        story.append(raci_table)
        story.append(Spacer(1, 6))

        # ĐIỀU 4. ĐIỀU KHOẢN THI HÀNH & HIỆU LỰC ÁP DỤNG
        story.append(Paragraph("ĐIỀU 4. ĐIỀU KHOẢN THI HÀNH & HIỆU LỰC ÁP DỤNG", section_style))
        story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_LIGHT, spaceAfter=5))
        story.append(Paragraph(
            "Nghị quyết này có hiệu lực thi hành kể từ ngày ký. Ban Tổng Giám Đốc, các Giám đốc Khối chức năng và Trưởng các bộ phận "
            "trực thuộc chịu trách nhiệm tổ chức triển khai, định kỳ báo cáo tiến độ thực hiện các mục tiêu OKRs nêu trên về Văn phòng Điều hành.",
            body_style
        ))
        story.append(Spacer(1, 10))

        # Chữ ký / Ban hành
        sig_data = [
            [
                Paragraph("<b>ĐẠI DIỆN HỘI ĐỒNG QUẢN TRỊ</b><br/><font color='#64748B'><i>(Ký và đóng dấu)</i></font>", ParagraphStyle("Sig1", fontName=font_name, fontSize=8.0, alignment=1, leading=11)),
                Paragraph("<b>TỔNG GIÁM ĐỐC ĐIỀU HÀNH (CEO)</b><br/><font color='#64748B'><i>(Ký và ghi rõ họ tên)</i></font>", ParagraphStyle("Sig2", fontName=font_name, fontSize=8.0, alignment=1, leading=11))
            ]
        ]
        sig_table = Table(sig_data, colWidths=[255, 264])
        sig_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(sig_table)

        doc.build(story, canvasmaker=NumberedCanvas)
        return buffer.getvalue()
    except Exception as e:
        import traceback
        traceback.print_exc()
        return b""

