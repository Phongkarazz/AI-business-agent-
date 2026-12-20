from __future__ import annotations
from server.analytics.export_reports._imports import *  # noqa: F401,F403

def export_to_png(fig=None, df: pd.DataFrame = None, user_query: str = "") -> bytes | None:
    """Xuất biểu đồ sang ảnh PNG bytes độ nét cao (Ultra-Sharp High Contrast) để nhúng vào Báo cáo PDF.
    - Ưu tiên 1: Chuyển đổi Plotly Figure sang chuẩn White Print Theme và xuất qua kaleido (`scale=2.5`).
    - Ưu tiên 2: Tự động vẽ biểu đồ chuẩn McKinsey Executive (Donut/Bar/Line) bằng Matplotlib với độ phân giải cao 200 DPI.
    """
    # 1. Thử dùng Plotly + Kaleido với Print Theme độ tương phản cao
    if fig is not None:
        try:
            print_fig = prepare_figure_for_print(fig)
            img_bytes = print_fig.to_image(format="png", width=1100, height=480, scale=2.5, engine="kaleido")
            if img_bytes and len(img_bytes) > 500:
                return img_bytes
        except Exception:
            pass

    # 2. Fallback: Tự động vẽ biểu đồ bằng Matplotlib chuẩn Executive (Hỗ trợ Donut, Bar, Line)
    if df is not None and not df.empty:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from server.analytics.heuristics import get_axis_columns, is_id_like, pick_label_column
            from server.shared.column_labels import format_col_title

            measure_cols, label_cols, time_col = get_axis_columns(df)
            if not measure_cols:
                return None

            plot_df = df.copy()
            if len(plot_df) > 20:
                plot_df = plot_df.head(20)

            fig_mpl, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
            fig_mpl.patch.set_facecolor("#FFFFFF")
            ax.set_facecolor("#FFFFFF")

            # Cấu hình phong cách tối giản McKinsey
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color("#CBD5E1")
            ax.spines["bottom"].set_color("#CBD5E1")
            ax.grid(axis="y", linestyle="--", alpha=0.4, color="#E2E8F0")

            q_lower = (user_query or "").lower()
            is_pie_request = any(k in q_lower for k in ["tỷ trọng", "tỉ trọng", "cơ cấu", "pie", "donut", "phần trăm", "%", "share", "proportion"])

            if is_pie_request and label_cols and len(measure_cols) >= 1:
                # Vẽ biểu đồ Donut Chart chuẩn McKinsey độ tương phản cao
                label_col = label_cols[0]
                measure_col = measure_cols[0]
                top_pie_df = plot_df.sort_values(measure_col, ascending=False).head(7)
                pie_labels = [str(v)[:20] for v in top_pie_df[label_col]]
                pie_vals = pd.to_numeric(top_pie_df[measure_col], errors="coerce").fillna(0).tolist()
                
                palette = ["#2563EB", "#059669", "#D97706", "#7C3AED", "#DC2626", "#0891B2", "#475569"]
                wedges, texts, autotexts = ax.pie(
                    pie_vals,
                    labels=pie_labels,
                    autopct="%1.1f%%",
                    pctdistance=0.75,
                    colors=palette[:len(pie_vals)],
                    startangle=140,
                    wedgeprops=dict(width=0.45, edgecolor="#FFFFFF", linewidth=2.5),
                    textprops=dict(color="#0F2042", fontsize=9, fontweight="bold")
                )
                for autotext in autotexts:
                    autotext.set_color("#FFFFFF")
                    autotext.set_fontsize(8.5)
                    autotext.set_fontweight("bold")

                ax.set_title(f"Tỷ Trọng {format_col_title(measure_col)} theo {format_col_title(label_col)}", fontsize=11.5, fontweight="bold", pad=14, color="#0F2042")
            elif time_col and time_col in plot_df.columns:
                # Line Chart xu hướng thời gian
                x_vals = [str(v) for v in plot_df[time_col]]
                colors_list = ["#0068FF", "#DC2626", "#10B981", "#D97706"]
                for idx, m in enumerate(measure_cols[:3]):
                    y_vals = pd.to_numeric(plot_df[m], errors="coerce").fillna(0)
                    ax.plot(x_vals, y_vals, marker="o", linewidth=2.5, markersize=6, label=format_col_title(m), color=colors_list[idx % len(colors_list)])
                if len(measure_cols) > 1:
                    ax.legend(frameon=False, loc="upper right")
                ax.set_title(f"Xu hướng {format_col_title(measure_cols[0])} theo {format_col_title(time_col)}", fontsize=11.5, fontweight="bold", pad=12, color="#0F2042")
                plt.xticks(rotation=35 if len(x_vals) > 6 else 0, ha="right" if len(x_vals) > 6 else "center", fontsize=8.5, color="#0F2042")
            elif label_cols:
                label_col = label_cols[0]
                x_vals = [str(v)[:18] for v in plot_df[label_col]]

                if len(measure_cols) == 1:
                    y_vals = pd.to_numeric(plot_df[measure_cols[0]], errors="coerce").fillna(0)
                    bars = ax.bar(x_vals, y_vals, color="#1E40AF", width=0.55, edgecolor="none")
                    is_curr = any(k in str(measure_cols[0]).lower() for k in ["salary", "sales", "revenue", "amount", "$", "tiền", "lương", "cost", "profit"])
                    max_y = max(y_vals) if len(y_vals) > 0 and max(y_vals) > 0 else 1.0
                    for bar in bars:
                        yval = bar.get_height()
                        txt = f"${yval:,.0f}" if is_curr else (f"{yval:,.0f}" if yval >= 10 else f"{yval:,.1f}")
                        ax.text(bar.get_x() + bar.get_width() / 2.0, yval + max_y * 0.02, txt, ha="center", va="bottom", fontsize=8, color="#0F2042", fontweight="bold")
                    ax.set_title(f"{format_col_title(measure_cols[0])} theo {format_col_title(label_col)}", fontsize=11.5, fontweight="bold", pad=12, color="#0F2042")
                else:
                    import numpy as np
                    pct_cols = [c for c in measure_cols if any(k in c.lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "%"])]
                    non_pct = [c for c in measure_cols if c not in pct_cols] or measure_cols
                    use_m = non_pct[:3] if len(non_pct) >= 2 else measure_cols[:3]
                    n_m = min(len(use_m), 3)
                    width = 0.8 / n_m
                    x_indices = np.arange(len(x_vals))
                    colors_list = ["#1E40AF", "#FF7A00", "#10B981"]
                    for idx, m in enumerate(use_m):
                        y_vals = pd.to_numeric(plot_df[m], errors="coerce").fillna(0)
                        offset = (idx - (n_m - 1) / 2) * width
                        ax.bar(x_indices + offset, y_vals, width=width, label=format_col_title(m), color=colors_list[idx % len(colors_list)])
                    ax.set_xticks(x_indices)
                    ax.set_xticklabels(x_vals, color="#0F2042")
                    ax.legend(frameon=False, loc="upper right")
                    ax.set_title(f"So sánh các chỉ số theo {format_col_title(label_col)}", fontsize=11.5, fontweight="bold", pad=12, color="#0F2042")

                plt.xticks(rotation=30 if len(x_vals) > 6 else 0, ha="right" if len(x_vals) > 6 else "center", fontsize=8.5, color="#0F2042")
            else:
                return None

            plt.tight_layout()
            buf = io.BytesIO()
            plt.savefig(buf, format="png", dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
            plt.close(fig_mpl)
            return buf.getvalue()
        except Exception:
            return None

    return None


try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, HRFlowable
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    HAS_REPORTLAB = True
except ImportError:
    canvas = None
    A4 = None
    colors = None
    getSampleStyleSheet = None
    ParagraphStyle = None
    SimpleDocTemplate = None
    Paragraph = None
    Spacer = None
    Table = None
    TableStyle = None
    PageBreak = None
    Image = None
    HRFlowable = None
    pdfmetrics = None
    TTFont = None
    HAS_REPORTLAB = False


class NumberedCanvas(canvas.Canvas if canvas else object):
    """Hai lượt vẽ (two-pass canvas) để tính tổng số trang chính xác cho Báo Cáo Điều Hành (McKinsey / BCG Style).
    Trang 1 (Trang bìa) được giữ hoàn toàn sạch sẽ, không có running header và running footer.
    Từ trang 2 trở đi, hiển thị Header thanh lịch và Footer chứa số trang động dạng 'Trang X / Y'.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            # Trang bìa: Không vẽ running header/footer để giữ chuẩn ấn phẩm điều hành
            return

        self.saveState()
        reg_fonts = pdfmetrics.getRegisteredFontNames()
        fn = "CustomUnicode" if "CustomUnicode" in reg_fonts else "Helvetica"
        fn_bold = "CustomUnicodeBold" if "CustomUnicodeBold" in reg_fonts else ("CustomUnicode" if "CustomUnicode" in reg_fonts else "Helvetica-Bold")

        # Running Header (Trang 2 trở đi)
        self.setFont(fn, 7.5)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(40, 808, "BÁO CÁO QUẢN TRỊ ĐIỀU HÀNH | STRATEGIC MANAGEMENT REPORT")
        self.setFillColor(colors.HexColor("#0F2042"))
        self.setFont(fn_bold, 7.5)
        self.drawRightString(555, 808, "STRICTLY CONFIDENTIAL")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(40, 801, 555, 801)

        # Running Footer
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(40, 42, 555, 42)
        self.setFont(fn, 7.5)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(40, 30, "© 2026 Awesome Chocolates Strategic Intelligence Practice")
        self.drawRightString(555, 30, f"Trang {self._pageNumber} / {page_count}")
        self.restoreState()


def export_to_pdf(result: dict, df: pd.DataFrame, chart_png_bytes: bytes = None) -> bytes:
    """Tạo tài liệu Báo cáo Điều hành PDF (Executive Report) chuẩn McKinsey / BCG:
    - Trang bìa điều hành chuyên nghiệp (Cover Page) với tiêu đề, tóm tắt điều hành và bảng phân loại bảo mật.
    - Đánh số trang động tự động (Trang X / Y) với Header & Footer tinh tế từ trang 2.
    - Bảng dữ liệu quản trị chuẩn mực: tiêu đề tiếng Việt hóa, căn chỉnh số học kế toán, không đường kẻ dọc, zebra striping và dòng tổng kết.
    - Ma trận khuyến nghị hành động chiến lược phân cấp độ ưu tiên và phụ lục truy vấn dữ liệu gốc.
    """
    if result is None:
        return b""

    buffer = io.BytesIO()
    return _export_to_pdf_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _export_to_pdf_step_2(*, buffer=None, chart_png_bytes=None, df=None, result=None, **_extra):
    try:
        return __export_to_pdf_step_2_try_body(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return b""

