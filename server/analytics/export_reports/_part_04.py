from __future__ import annotations
from server.analytics.export_reports._imports import *  # noqa: F401,F403

def ___export_to_pdf_step_2_try_body_step_2(*, BG_LIGHT=None, BORDER_LIGHT=None, MCK_NAVY=None, body_style=None, buffer=None, bullet_style=None, chart_png_bytes=None, df=None, doc=None, format_col_title=None, kpi_style=None, result=None, sec_counter=None, section_style=None, story=None, sub_section_style=None, table_cell=None, table_cell_bold=None, table_cell_num=None, table_cell_num_bold=None, table_header=None, table_header_num=None, **_extra):
    if df is not None and not df.empty:
        from server.analytics.heuristics import get_axis_columns, pick_label_column, is_id_like
        measure_cols, label_cols, _ = get_axis_columns(df)
        if not measure_cols:
            measure_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not is_id_like(c)]
            label_cols = [c for c in df.columns if c not in measure_cols]

        if measure_cols and len(df) > 1:
            m_col = measure_cols[0]
            v_series = pd.to_numeric(df[m_col], errors="coerce").dropna()
            if not v_series.empty:
                avg_val = v_series.mean()
                max_idx = v_series.idxmax()
                peak_val = df.loc[max_idx, m_col]

                _, label_series, _ = pick_label_column(df, label_cols)
                peak_label = str(label_series.loc[max_idx]) if (label_series is not None and max_idx in label_series.index) else (str(df.loc[max_idx, label_cols[0]]) if label_cols else "#1")

                m_title = format_col_title(m_col)
                c_low = str(m_col).lower()
                is_pct = any(k in c_low for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ"])
                is_curr = any(k in c_low for k in ["salary", "lương", "cost", "revenue", "sales", "amount", "profit", "budget"]) and not is_pct
                is_count = any(k in c_low for k in ["box", "hộp", "thùng", "headcount", "nhân sự", "nhân viên", "slngnhnvin", "count", "số lượng", "employee", "customer", "đối tượng"])

                def _fmt_val(v):
                    if is_pct:
                        return f"{float(v):.2f}%"
                    if is_count:
                        return f"{round(float(v)):,.0f}"
                    if is_curr:
                        return f"${float(v):,.2f}" if (not float(v).is_integer() and abs(float(v)) < 1000) else f"${float(v):,.0f}"
                    return f"{float(v):,.0f}" if float(v).is_integer() else f"{float(v):,.2f}"

                kpi_box_data = [
                    [
                        Paragraph(f"<b>QUY MÔ / TẬP MẪU</b><br/><font size=12 color='#0F2042'><b>{len(df):,} Đối Tượng</b></font>", body_style),
                        Paragraph(f"<b>BÌNH QUÂN TOP ({m_title})</b><br/><font size=12 color='#0F2042'><b>{_fmt_val(avg_val)}</b></font>", body_style),
                        Paragraph(f"<b>DẪN ĐẦU / KỶ LỤC</b><br/><font size=12 color='#004731'><b>{peak_label} ({_fmt_val(peak_val)})</b></font>", body_style),
                    ]
                ]
                kpi_tbl = Table(kpi_box_data, colWidths=[171, 172, 172])
                kpi_tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                    ("LINEABOVE", (0, 0), (-1, 0), 2.0, MCK_NAVY),
                    ("PADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]))
                story.append(kpi_tbl)
                story.append(Spacer(1, 8))

        # Bảng Dữ Liệu Clean Style McKinsey (No vertical lines, clean typography, localized headers)
        MAX_PDF_ROWS = 100
        is_truncated = len(df) > MAX_PDF_ROWS
        preview_df = df.head(MAX_PDF_ROWS) if is_truncated else df
        n_cols = len(preview_df.columns)
        available_w = 515.0

        # Tính độ rộng cột thông minh
        col_widths = []
        for c in preview_df.columns:
            c_title = format_col_title(c)
            max_len = max(len(c_title), preview_df[c].astype(str).map(len).max() if not preview_df.empty else 0)
            col_widths.append(max(max_len, 4))
        tot_len = sum(col_widths) or 1
        min_col_w = max(35.0, min(65.0, available_w / max(1, n_cols)))
        calc_widths = [max(min_col_w, (w / tot_len) * available_w) for w in col_widths]
        factor = available_w / sum(calc_widths)
        final_widths = [w * factor for w in calc_widths]

        # Header Row
        header_row = []
        for idx, col in enumerate(preview_df.columns):
            is_num = pd.api.types.is_numeric_dtype(preview_df[col])
            col_txt = f"<b>{clean_text_for_pdf(format_col_title(col))}</b>"
            header_row.append(Paragraph(col_txt, table_header_num if is_num else table_header))

        table_rows = [header_row]

        for _, row in preview_df.iterrows():
            row_cells = []
            for col in preview_df.columns:
                val = row[col]
                c_low = str(col).lower()
                if pd.api.types.is_numeric_dtype(preview_df[col]):
                    try:
                        num_v = float(val)
                        # Kiểm tra nếu cột là năm / thời gian / mã ID (không được format dấu phẩy hàng nghìn 1,985)
                        is_year_or_id = is_id_like(col) or (
                            any(k in c_low for k in ["year", "năm", "nam", "hireyear", "hire_date", "tháng", "month", "emp_no", "mã", "id", "spid", "pid", "geoid"])
                            and not any(k in c_low for k in ["salary", "lương", "cost", "revenue", "amount", "profit", "budget", "tiền"])
                        )
                        if is_year_or_id:
                            formatted = str(int(round(num_v))) if (pd.notna(val) and not pd.isna(num_v)) else str(val)
                        elif any(k in c_low for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ"]):
                            formatted = f"{num_v:.2f}%"
                        elif any(k in c_low for k in ["salary", "lương", "cost", "revenue", "sales", "amount", "profit", "budget"]):
                            formatted = f"${num_v:,.2f}" if (not num_v.is_integer() and abs(num_v) < 1000) else f"${num_v:,.0f}"
                        elif any(k in c_low for k in ["boxes", "box", "hộp", "thùng", "count", "số lượng", "headcount", "employees", "slngnhnvin", "đối tượng"]):
                            formatted = f"{round(num_v):,.0f}"
                        elif any(k in c_low for k in ["thâm niên", "service", "tenure"]):
                            formatted = f"{num_v:.1f} năm" if not num_v.is_integer() else f"{int(num_v)} năm"
                        else:
                            formatted = f"{round(num_v):,.0f}" if num_v.is_integer() else f"{num_v:,.2f}"
                    except Exception:
                        formatted = str(val)
                    row_cells.append(Paragraph(formatted, table_cell_num))
                else:
                    row_cells.append(Paragraph(clean_text_for_pdf(str(val)), table_cell))
            table_rows.append(row_cells)

        # Summary Row (Tổng cộng / Bình quân) nếu len(preview_df) >= 2
        if len(preview_df) >= 2:
            summary_cells = []
            for idx, col in enumerate(preview_df.columns):
                c_low = str(col).lower()
                if idx == 0:
                    summary_cells.append(Paragraph("<b>Tổng / Bình quân</b>", table_cell_bold))
                elif pd.api.types.is_numeric_dtype(preview_df[col]):
                    v_col = pd.to_numeric(preview_df[col], errors="coerce").dropna()
                    if not v_col.empty:
                        is_year_col = is_id_like(col) or (
                            any(k in c_low for k in ["year", "năm", "nam", "hireyear", "hire_date", "tháng", "month", "emp_no", "mã", "id", "spid", "pid", "geoid"])
                            and not any(k in c_low for k in ["salary", "lương", "cost", "revenue", "amount", "profit", "budget", "tiền"])
                        )
                        if is_year_col:
                            summary_cells.append(Paragraph("-", table_cell_num_bold))
                        elif any(k in c_low for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "avg", "per_box", "perbox", "cost"]):
                            avg_v = v_col.mean()
                            fmt_s = f"{avg_v:.2f}%" if any(k in c_low for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ"]) else f"${avg_v:,.2f}"
                            summary_cells.append(Paragraph(f"<b>{fmt_s}</b>", table_cell_num_bold))
                        elif any(k in c_low for k in ["boxes", "box", "hộp", "thùng", "count", "số lượng", "headcount", "employees", "slngnhnvin", "đối tượng"]):
                            sum_v = v_col.sum()
                            fmt_s = f"{round(sum_v):,.0f}"
                            summary_cells.append(Paragraph(f"<b>{fmt_s}</b>", table_cell_num_bold))
                        else:
                            sum_v = v_col.sum()
                            fmt_s = f"${sum_v:,.0f}" if any(k in c_low for k in ["salary", "sales", "revenue", "amount", "budget"]) else (f"{round(sum_v):,.0f}" if sum_v.is_integer() else f"{sum_v:,.2f}")
                            summary_cells.append(Paragraph(f"<b>{fmt_s}</b>", table_cell_num_bold))
                    else:
                        summary_cells.append(Paragraph("", table_cell))
                else:
                    summary_cells.append(Paragraph("", table_cell))
            table_rows.append(summary_cells)

        t = Table(table_rows, colWidths=final_widths, repeatRows=1)
        t_style = [
            ("BACKGROUND", (0, 0), (-1, 0), MCK_NAVY),
            ("TOPPADDING", (0, 0), (-1, 0), 5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
            ("LINEABOVE", (0, 0), (-1, 0), 1.5, MCK_NAVY),
            ("LINEBELOW", (0, 0), (-1, 0), 1.2, MCK_NAVY),
            ("TOPPADDING", (0, 1), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 3.5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]
        # Zebra striping
        for r in range(1, len(preview_df) + 1):
            bg = BG_LIGHT if r % 2 == 0 else colors.white
            t_style.append(("BACKGROUND", (0, r), (-1, r), bg))
            t_style.append(("LINEBELOW", (0, r), (-1, r), 0.4, BORDER_LIGHT))

        # Style cho summary row
        if len(preview_df) >= 2:
            sum_idx = len(table_rows) - 1
            t_style.append(("BACKGROUND", (0, sum_idx), (-1, sum_idx), colors.HexColor("#F1F5F9")))
            t_style.append(("LINEABOVE", (0, sum_idx), (-1, sum_idx), 1.0, MCK_NAVY))
            t_style.append(("LINEBELOW", (0, sum_idx), (-1, sum_idx), 1.5, MCK_NAVY))
            t_style.append(("TOPPADDING", (0, sum_idx), (-1, sum_idx), 4))
            t_style.append(("BOTTOMPADDING", (0, sum_idx), (-1, sum_idx), 4))

        t.setStyle(TableStyle(t_style))
        story.append(t)
        if is_truncated:
            story.append(Spacer(1, 4))
            story.append(Paragraph(
                f"<font color='#64748B'><i>* Ghi chú: Bảng PDF hiển thị {MAX_PDF_ROWS} dòng đầu tiên trong tổng số {len(df):,} dòng. Vui lòng tải file Excel (.xlsx) hoặc CSV để xem toàn bộ dữ liệu.</i></font>",
                body_style
            ))
        story.append(Spacer(1, 10))

    # 2. BIỂU ĐỒ TRỰC QUAN HÓA CHIẾN LƯỢC (nếu có ảnh chart hoặc tự động vẽ)
    if chart_png_bytes is None and df is not None and not df.empty:
        chart_png_bytes = export_to_png(None, df=df, user_query=result.get("query", ""))

    if chart_png_bytes:
        try:
            img_buffer = io.BytesIO(chart_png_bytes)
            img_obj = Image(img_buffer, width=515, height=215)
            sec_counter += 1
            story.append(Paragraph(f"{sec_counter}. BIỂU ĐỒ TRỰC QUAN HÓA CHIẾN LƯỢC (STRATEGIC VISUALIZATION)", section_style))
            story.append(img_obj)
            story.append(Spacer(1, 10))
        except Exception:
            pass

    # 3. PHÂN TÍCH INSIGHT CHIẾN LƯỢC & KẾ HOẠCH HÀNH ĐỘNG
    insights = result.get("insights") or ""
    if insights or (df is not None and not df.empty):
        sec_counter += 1
        sec_num = str(sec_counter)
        story.append(Paragraph(f"{sec_num}. PHÂN TÍCH INSIGHT CHIẾN LƯỢC &amp; KẾ HOẠCH HÀNH ĐỘNG", section_style))

        from server.analytics.heuristics import split_insight_sections
        sec_dict = split_insight_sections(insights, df=df, user_query=result.get("query", ""))
        p21 = sec_dict.get("anomaly", "").strip()
        p22 = sec_dict.get("hypothesis", "").strip()
        p23 = sec_dict.get("action_plan", "").strip()

        # 2.1 Phát hiện cốt lõi
        story.append(Paragraph(f"<b>{sec_num}.1. Phát hiện Bất thường &amp; Xu hướng Cốt lõi</b>", sub_section_style))
        if p21:
            for line in p21.split("\n"):
                l_str = re.sub(r"^[•\-\*]\s*", "", line.strip()).strip()
                if not l_str:
                    continue
                l_clean = clean_text_for_pdf(l_str)
                if l_clean:
                    story.append(Paragraph(f"&bull; {l_clean}", bullet_style))
        else:
            story.append(Paragraph("&bull; Dữ liệu vận hành ổn định trong biên độ chuẩn.", bullet_style))
        story.append(Spacer(1, 5))

        # 2.2 Giả thuyết & Nguyên nhân
        story.append(Paragraph(f"<b>{sec_num}.2. Giả thuyết &amp; Nguyên nhân Tiềm năng</b>", sub_section_style))
        if p22:
            for line in p22.split("\n"):
                l_str = re.sub(r"^[•\-\*]\s*", "", line.strip()).strip()
                if not l_str:
                    continue
                l_clean = clean_text_for_pdf(l_str)
                if l_clean:
                    story.append(Paragraph(f"&bull; {l_clean}", bullet_style))
        else:
            story.append(Paragraph("&bull; Cơ cấu doanh thu và sản lượng phản ánh đúng nhu cầu thị trường.", bullet_style))
        story.append(Spacer(1, 5))

        # 2.3 Khuyến nghị hành động phân cấp ưu tiên (McKinsey Action Matrix)
        story.append(Paragraph(f"<b>{sec_num}.3. Ma trận Khuyến nghị &amp; Kế hoạch Thực thi (Action Matrix)</b>", sub_section_style))
        if p23:
            for line in p23.split("\n"):
                clean_item = clean_text_for_pdf(line.strip())
                if not clean_item:
                    continue
                clean_item = re.sub(r"^[•\-\*]\s*", "", clean_item)
                clean_item = re.sub(r"^#+\s*", "", clean_item).strip()
                clean_item = re.sub(r"\]\s*:\s*:\s*", "]: ", clean_item)
                clean_item = re.sub(r"\s*:\s*:\s*", ": ", clean_item)

                if any(p in clean_item for p in ["[Ưu tiên", "[High Priority", "[Medium Priority", "[Low Priority", "[Cấp Bách", "[Trung Hạn", "[Dài Hạn"]):
                    tag_match = re.match(r"^(\[(?:Ưu tiên|High Priority|Medium Priority|Low Priority|Cấp Bách|Trung Hạn|Dài Hạn)[^\]]*\])\s*:?\s*(.*)$", clean_item, flags=re.IGNORECASE)
                    if tag_match:
                        tag_text = tag_match.group(1).strip()
                        body_text = tag_match.group(2).strip()
                        body_text = re.sub(r"^[:\s\-\•\*\.]+", "", body_text).strip()
                        body_text = re.sub(r"^\d+[\.\)]\s*", "", body_text).strip()
                        body_text = re.sub(r"^[:\s\-\•\*\.]+", "", body_text).strip()
                    else:
                        tag_text = clean_item
                        body_text = ""

                    if any(k in tag_text for k in ["Cao", "High", "Cấp Bách"]):
                        tag_color = "#DC2626"
                    elif any(k in tag_text for k in ["Trung bình", "Medium", "Trung Hạn"]):
                        tag_color = "#D97706"
                    else:
                        tag_color = "#16A34A"

                    if body_text:
                        story.append(Paragraph(f"&bull; <font color='{tag_color}'><b>{tag_text}</b></font>: {body_text}", bullet_style))
                    else:
                        story.append(Paragraph(f"&bull; <font color='{tag_color}'><b>{tag_text}</b></font>", bullet_style))

                elif any(k in clean_item.lower() for k in ["kpi", "mục tiêu đo lường", "chỉ số đo lường"]):
                    clean_kpi = re.sub(r"^(?:kpi|mục tiêu đo lường|chỉ số đo lường|kpi đo lường)\s*:\s*", "", clean_item, flags=re.IGNORECASE).strip()
                    story.append(Paragraph(f"&nbsp;&nbsp;&nbsp;&nbsp;&bull; <i><b>Mục tiêu đo lường (KPI):</b> {clean_kpi}</i>", kpi_style))
                else:
                    story.append(Paragraph(f"&bull; {clean_item}", bullet_style))
        else:
            story.append(Paragraph("&bull; Tiếp tục theo dõi chỉ số và định kỳ đánh giá hiệu quả.", bullet_style))
        story.append(Spacer(1, 8))

    # 4. PHỤ LỤC: TRUY VẤN DỮ LIỆU GỐC (SQL AUDIT TRAIL)
    sql_text = result.get("sql")
    if sql_text:
        sec_counter += 1
        sec_sql_num = str(sec_counter)
        story.append(Paragraph(f"{sec_sql_num}. PHỤ LỤC KỸ THUẬT: TRUY VẤN DỮ LIỆU (SQL AUDIT TRAIL)", section_style))
        clean_sql = clean_text_for_pdf(sql_text)
        sql_box = Table([[Paragraph(f"<font color='#334155'>{clean_sql}</font>", table_cell)]], colWidths=[515])
        sql_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(sql_box)

    doc.build(story, canvasmaker=NumberedCanvas)
    return buffer.getvalue()

