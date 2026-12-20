from __future__ import annotations
from server.analytics.export_reports._imports import *  # noqa: F401,F403

EMOJI_REGEX = re.compile(
    r"[\U00010000-\U0010ffff]|[\uD800-\uDBFF][\uDC00-\uDFFF]|[\u2600-\u27BF]|[\u2300-\u23FF]|[\u2B50-\u2B55]|[\u200D\uFE0F]|[\uFE00-\uFE0F]",
    flags=re.UNICODE
)


def clean_text_for_pdf(text: str) -> str:
    r"""Loại bỏ triệt để các emoji gây lỗi ô vuông trắng và chuẩn hóa cú pháp XML an toàn cho ReportLab:
    - Loại bỏ toàn bộ emoji và ký tự glyph lạ gây ô vuông tofu.
    - Chuyển đổi Markdown (**bold**, *italic*, `code`, \$) sang thẻ XML ReportLab (<b>, <i>, ...).
    - Bảo vệ các thẻ XML hợp lệ (<b>, <i>, <u>, <font>, <br/>, &bull;) để ReportLab render định dạng thay vì in chữ thô.
    - Tự động cân bằng các thẻ đóng/mở để đảm bảo tài liệu PDF không bị lỗi XML parsing.
    """
    if not text:
        return ""

    text = str(text)

    # 1. Chuyển đổi / gỡ bỏ các biểu tượng ưu tiên, huy chương và ký tự glyph lạ
    for glyph in ["🔴", "🟡", "🟢", "🥇", "🥈", "🥉", "↳", "➔", "➜", "➡", "►", "□", "🚨", "⚠️", "✅", "❌", "📌", "🎯", "⚡", "💡", "📊", "📈", "📉"]:
        text = text.replace(glyph, "")

    # 2. Xóa toàn bộ emoji unicode gây lỗi ô vuông tofu
    text = EMOJI_REGEX.sub("", text)

    # 3. Tách từ viết hoa dính liền với từ tiếng Việt an toàn
    vn_lower = "a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
    vn_upper = "A-ZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ"
    text = re.sub(rf"([{vn_upper}]{{2,}})([{vn_upper}][{vn_lower}])", r"\1 \2", text)
    text = re.sub(rf"([{vn_upper}]{{2,}})([{vn_lower}])", r"\1 \2", text)

    # 4. Thêm khoảng trắng sau dấu hai chấm nếu bị dính số hoặc chữ và sửa lỗi 2 dấu hai chấm
    text = re.sub(r"\]\s*:\s*:\s*", "]: ", text)
    text = re.sub(r"\s*:\s*:\s*", ": ", text)
    text = re.sub(rf"([{vn_upper}{vn_lower}]):(\d)", r"\1: \2", text)
    text = re.sub(rf":([{vn_upper}{vn_lower}])", r": \1", text)

    # 5. Xóa các ký tự markdown header #### dư thừa trong dòng
    text = re.sub(r"#+\s*", "", text)

    # 5.5. Tự động phục hồi hoặc làm sạch dấu ** bị mồ côi (orphaned)
    text = re.sub(r"^(•\s*|&bull;\s*|\-\s*)?(?!\*\*)([^\n\*:]+)\*\*\s*:", r"\1**\2**:", text)

    # 6. Chuyển đổi cú pháp markdown sang thẻ định dạng ReportLab
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"`(.*?)`", r"<b>\1</b>", text)
    # Xóa sạch toàn bộ ký hiệu ** thừa còn sót lại để xuất PDF luôn sạch đẹp
    text = text.replace("**", "").replace("\\$", "$")

    # 7. Bảo vệ các thẻ XML hợp lệ của ReportLab (kể cả thẻ đã bị escape trước đó)
    text = re.sub(r"&lt;(\/?[biu]|font[^&]*|\/font|br\s*\/?)&gt;", r"<\1>", text, flags=re.IGNORECASE)
    text = text.replace("&amp;", "&")

    tokens = []
    def save_tag(m):
        tokens.append(m.group(0))
        return f"__RLTAG_{len(tokens)-1}__"

    tag_pattern = re.compile(r"<\/?(?:b|i|u|font(?:\s+[a-zA-Z0-9_-]+=(?:'[^']*'|\"[^\"]*\"))*|br\s*\/?)>|&bull;", re.IGNORECASE)
    text = tag_pattern.sub(save_tag, text)

    # 8. Thoát các ký tự XML thuần túy còn lại để tránh lỗi vỡ cú pháp ReportLab
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # 9. Khôi phục lại các thẻ ReportLab đã được bảo vệ
    for idx, tag in enumerate(tokens):
        text = text.replace(f"__RLTAG_{idx}__", tag)

    # 10. Đảm bảo khoảng trắng hợp lý quanh thẻ in đậm nếu dính chữ/số tiếng Việt
    text = re.sub(rf"</b>([{vn_upper}{vn_lower}0-9])", r"</b> \1", text)
    text = re.sub(rf"([{vn_upper}{vn_lower}0-9])<b>", r"\1 <b>", text)

    # 11. Tự động cân bằng các thẻ đóng/mở
    open_b = len(re.findall(r"<b>", text, re.IGNORECASE))
    close_b = len(re.findall(r"<\/b>", text, re.IGNORECASE))
    if open_b > close_b:
        text += "</b>" * (open_b - close_b)

    open_i = len(re.findall(r"<i>", text, re.IGNORECASE))
    close_i = len(re.findall(r"<\/i>", text, re.IGNORECASE))
    if open_i > close_i:
        text += "</i>" * (open_i - close_i)

    open_f = len(re.findall(r"<font\b", text, re.IGNORECASE))
    close_f = len(re.findall(r"<\/font>", text, re.IGNORECASE))
    if open_f > close_f:
        text += "</font>" * (open_f - close_f)

    # 12. Dọn dẹp khoảng trắng thừa và ký tự rác đầu mục
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"^\s*[\.\-•]\s*", "", text.strip())

    return text.strip()


def setup_pdf_fonts() -> tuple[str, str]:
    """Đăng ký phông chữ Unicode tiếng Việt và thiết lập Font Family chuẩn cho ReportLab."""
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    bundled_font = os.path.join(repo_root, "apps", "web", "assets", "fonts", "CustomUnicode.ttf")
    bundled_font_bold = os.path.join(repo_root, "apps", "web", "assets", "fonts", "CustomUnicode-Bold.ttf")

    font_name = "Helvetica"
    font_name_bold = "Helvetica-Bold"

    if os.path.exists(bundled_font):
        try:
            pdfmetrics.registerFont(TTFont("CustomUnicode", bundled_font))
            font_name = "CustomUnicode"
            font_name_bold = "CustomUnicode"
            if os.path.exists(bundled_font_bold):
                pdfmetrics.registerFont(TTFont("CustomUnicodeBold", bundled_font_bold))
                font_name_bold = "CustomUnicodeBold"

            # Đăng ký Font Family để ReportLab tự động ánh xạ thẻ <b>, <i> khi dùng font CustomUnicode
            pdfmetrics.registerFontFamily(
                "CustomUnicode",
                normal="CustomUnicode",
                bold="CustomUnicodeBold" if "CustomUnicodeBold" in pdfmetrics.getRegisteredFontNames() else "CustomUnicode",
                italic="CustomUnicode",
                boldItalic="CustomUnicodeBold" if "CustomUnicodeBold" in pdfmetrics.getRegisteredFontNames() else "CustomUnicode"
            )
        except Exception:
            pass
    else:
        possible_fonts = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
        ]
        for fpath in possible_fonts:
            if os.path.exists(fpath):
                try:
                    pdfmetrics.registerFont(TTFont("CustomUnicode", fpath))
                    font_name = "CustomUnicode"
                    font_name_bold = "CustomUnicode"
                    pdfmetrics.registerFontFamily(
                        "CustomUnicode",
                        normal="CustomUnicode",
                        bold="CustomUnicode",
                        italic="CustomUnicode",
                        boldItalic="CustomUnicode"
                    )
                    break
                except Exception:
                    pass
    return font_name, font_name_bold


def export_to_excel(df: pd.DataFrame, sheet_name: str = "Bao_Cao") -> bytes:
    """Tạo file Excel (.xlsx) có sẵn style header màu xanh Navy, viền ô và định dạng số phân cách hàng nghìn."""
    if df is None or df.empty:
        return b""

    output = io.BytesIO()
    try:
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            clean_sheet = "".join(c for c in sheet_name if c.isalnum() or c in (" ", "_"))[:30] or "Data"
            df.to_excel(writer, index=False, sheet_name=clean_sheet)
            ws = writer.sheets[clean_sheet]

            # Style Tiêu đề Header
            header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            border_thin = Border(
                left=Side(style="thin", color="D9D9D9"),
                right=Side(style="thin", color="D9D9D9"),
                top=Side(style="thin", color="D9D9D9"),
                bottom=Side(style="thin", color="D9D9D9")
            )

            for col_idx, col in enumerate(df.columns, 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

                # Tính độ rộng cột tự động
                max_val_len = df[col].astype(str).map(len).max() if not df[col].empty else 0
                max_len = max(max_val_len, len(str(col))) + 4
                col_letter = get_column_letter(col_idx)
                ws.column_dimensions[col_letter].width = max(max_len, 14)

                # Định dạng dữ liệu các dòng
                from server.analytics.heuristics import is_id_like
                is_num = pd.api.types.is_numeric_dtype(df[col])
                c_low = str(col).lower()
                is_year_or_id = is_id_like(col) or (
                    any(k in c_low for k in ["year", "năm", "nam", "hireyear", "hire_date", "tháng", "month", "emp_no", "mã", "id", "spid", "pid", "geoid"])
                    and not any(k in c_low for k in ["salary", "lương", "cost", "revenue", "amount", "profit", "budget", "tiền"])
                )
                for row_idx in range(2, len(df) + 2):
                    c = ws.cell(row=row_idx, column=col_idx)
                    c.border = border_thin
                    if is_year_or_id:
                        c.number_format = "0"
                        c.alignment = Alignment(horizontal="center")
                    elif is_num:
                        c.number_format = "#,##0"
                        c.alignment = Alignment(horizontal="right")
                    else:
                        c.alignment = Alignment(horizontal="left")

        return output.getvalue()
    except Exception:
        output = io.BytesIO()
        df.to_excel(output, index=False)
        return output.getvalue()


def prepare_figure_for_print(fig):
    """Chuyển đổi biểu đồ Plotly sang giao diện in ấn Executive White Theme (McKinsey/BCG) với độ tương phản cực cao.
    Khắc phục triệt để lỗi chữ trắng/mờ trên nền PDF trắng, làm cho tiêu đề, nhãn số liệu, chú thích và trục tọa độ sắc nét 100%.
    """
    if fig is None:
        return None
    import copy
    print_fig = copy.deepcopy(fig)

    # 1. Cấu hình nền trắng tinh và màu chữ xanh đen điều hành (Executive Navy #0F2042)
    print_fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="'Helvetica Neue', 'Helvetica', 'Arial', 'DejaVu Sans', sans-serif",
            size=12,
            color="#0F2042"
        ),
        title=dict(
            font=dict(
                family="'Helvetica Neue', 'Helvetica', 'Arial', 'DejaVu Sans', sans-serif",
                size=14,
                color="#0F2042"
            ),
            x=0.5,
            xanchor="center"
        ),
        legend=dict(
            font=dict(
                color="#0F2042",
                size=10,
                family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif"
            ),
            title=dict(
                font=dict(
                    color="#0F2042",
                    size=10.5,
                    family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif"
                )
            ),
            bgcolor="rgba(255, 255, 255, 0.95)",
            bordercolor="#CBD5E1",
            borderwidth=1,
            orientation="h",
            yanchor="bottom",
            y=-0.25,
            xanchor="center",
            x=0.5
        )
    )

    # 2. Cập nhật từng Trace (Pie, Bar, Line, Scatter...)
    for trace in print_fig.data:
        t_type = getattr(trace, "type", "")
        if t_type == "pie":
            # Donut & Pie Chart: chữ trong lát cắt màu trắng đậm, chữ ngoài lát cắt màu xanh đen đậm #0F2042
            try:
                trace.insidetextfont = dict(color="#FFFFFF", size=11, family="'Helvetica', 'Arial', sans-serif")
            except Exception:
                pass
            try:
                trace.outsidetextfont = dict(color="#0F2042", size=11, family="'Helvetica', 'Arial', sans-serif")
            except Exception:
                pass
            try:
                trace.textfont = dict(color="#0F2042", size=11, family="'Helvetica', 'Arial', sans-serif")
            except Exception:
                pass
            try:
                trace.marker = dict(line=dict(color="#FFFFFF", width=2.5))
            except Exception:
                pass
        else:
            # Bar / Line / Scatter / Histogram...
            try:
                if hasattr(trace, "outsidetextfont"):
                    trace.outsidetextfont = dict(color="#0F2042", size=10.5, family="'Helvetica', 'Arial', sans-serif")
            except Exception:
                pass
            try:
                if hasattr(trace, "textfont"):
                    pos = getattr(trace, "textposition", "")
                    if pos == "inside":
                        trace.textfont = dict(color="#FFFFFF", size=10.5, family="'Helvetica', 'Arial', sans-serif")
                    else:
                        trace.textfont = dict(color="#0F2042", size=10.5, family="'Helvetica', 'Arial', sans-serif")
            except Exception:
                pass

    # 3. Cập nhật toàn bộ các trục X & Y
    print_fig.update_xaxes(
        tickfont=dict(color="#334155", size=10, family="'Helvetica', 'Arial', sans-serif"),
        title_font=dict(color="#0F2042", size=11.5, family="'Helvetica', 'Arial', sans-serif"),
        gridcolor="#E2E8F0",
        linecolor="#94A3B8",
        zerolinecolor="#CBD5E1",
        showgrid=True
    )
    print_fig.update_yaxes(
        tickfont=dict(color="#334155", size=10, family="'Helvetica', 'Arial', sans-serif"),
        title_font=dict(color="#0F2042", size=11.5, family="'Helvetica', 'Arial', sans-serif"),
        gridcolor="#E2E8F0",
        linecolor="#94A3B8",
        zerolinecolor="#CBD5E1",
        showgrid=True
    )

    # 4. Cập nhật các Annotations (chú thích số liệu trên biểu đồ)
    if hasattr(print_fig.layout, "annotations") and print_fig.layout.annotations:
        for ann in print_fig.layout.annotations:
            try:
                if hasattr(ann, "font") and ann.font:
                    ann.font.color = "#0F2042"
                if hasattr(ann, "bgcolor") and ann.bgcolor:
                    ann.bgcolor = "rgba(255, 255, 255, 0.9)"
                if hasattr(ann, "bordercolor") and ann.bordercolor:
                    ann.bordercolor = "#CBD5E1"
            except Exception:
                pass

    return print_fig

