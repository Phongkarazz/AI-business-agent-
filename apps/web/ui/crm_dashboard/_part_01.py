from apps.web.ui.crm_dashboard._imports import *  # noqa: F401,F403

def _render_diagnostic_kpi_card(
    color_class: str = "",
    title: str = "",
    value_html: str = "",
    status_pill: str = "",
    bench_label: str = "",
    bench_pct: float = 100.0,
    badge_text: str = "",
    sub_text: str = "",
    extra_style: str = "",
    card_class: str = "",
    val_html: str = "",
    delta_str: str = "",
    delta_dir: str = "up",
    status_text: str = "",
    status_level: str = "",
    fill_color: str = ""
):
    """Render thẻ KPI chẩn đoán hiệu suất động theo chuẩn Enterprise Dark-Mode (Phương án 1):
    viền nhấn & ánh nhẹ phân màu theo nhóm chỉ số, huy hiệu delta & thanh chuẩn mang ngữ nghĩa."""
    import html as _html
    import re
    resolved_class = color_class or card_class or "kpi-card-cyan"
    resolved_val = value_html or val_html or ""

    # Tách riêng thẻ delta (▲ +X.X%) ra khỏi dòng số lớn để cả con số chính lẫn huy hiệu tăng trưởng đều hiển thị trọn vẹn 100%
    delta_match = re.search(r"<span\s+class=['\"]kpi-delta-tag['\"][^>]*>(.*?)</span>", resolved_val)
    extracted_delta = ""
    if delta_match:
        extracted_delta = delta_match.group(1).strip()
        resolved_val = re.sub(r"<span\s+class=['\"]kpi-delta-tag['\"][^>]*>.*?</span>", "", resolved_val).strip()
    elif delta_str:
        arrow = "▲ " if delta_dir == "up" and not delta_str.startswith(("▲", "▼")) else ("▼ " if delta_dir == "down" and not delta_str.startswith(("▲", "▼")) else "")
        extracted_delta = f"{arrow}{delta_str}"

    plain_val_text = _html.unescape(re.sub(r"<[^>]+>", "", str(resolved_val or ""))).strip()
    plain_len = len(plain_val_text)
    if plain_len <= 13:
        val_size_cls = "kpi-val kpi-val-lg"
    elif plain_len <= 22:
        val_size_cls = "kpi-val kpi-val-md"
    else:
        val_size_cls = "kpi-val kpi-val-sm"

    if not resolved_val.strip().startswith("<span"):
        resolved_val = f"<span>{resolved_val}</span>"

    clean_bench_lbl = re.sub(r"^[\s🎯]+", "", str(bench_label or "")).strip()
    safe_attr_title = _html.escape(re.sub(r"<[^>]+>", "", str(title or "")), quote=True)
    safe_attr_val = _html.escape(plain_val_text, quote=True)
    safe_attr_sub = _html.escape(re.sub(r"<[^>]+>", "", str(sub_text or "")), quote=True)
    safe_attr_bench = _html.escape(clean_bench_lbl, quote=True)

    fill_w = min(100.0, max(8.0, float(bench_pct)))
    norm_status = str(status_level or "").strip().lower()

    # Palette theo nhóm thẻ khi caller truyền fill_color tường minh (Universal/SME)
    _accent_palette = {
        "kpi-card-cyan": ("#38BDF8", "rgba(56, 189, 248, 0.38)"),
        "kpi-card-purple": ("#C084FC", "rgba(168, 85, 247, 0.38)"),
        "kpi-card-emerald": ("#34D399", "rgba(16, 185, 129, 0.38)"),
        "kpi-card-amber": ("#FBBF24", "rgba(245, 158, 11, 0.38)"),
    }
    accent_pct, accent_glow = _accent_palette.get(resolved_class, ("#34D399", "rgba(16, 185, 129, 0.38)"))

    if norm_status in ("bad", "danger", "alert") or (not norm_status and float(bench_pct) < 85.0):
        default_bar_bg = "linear-gradient(90deg, #DC2626, #F87171)"
        pct_color = "#F87171"
        bar_glow = "rgba(239, 68, 68, 0.40)"
    elif norm_status == "warn" or (not norm_status and float(bench_pct) < 98.0):
        default_bar_bg = "linear-gradient(90deg, #D97706, #FBBF24)"
        pct_color = "#FBBF24"
        bar_glow = "rgba(245, 158, 11, 0.40)"
    else:
        default_bar_bg = "linear-gradient(90deg, #059669, #34D399)"
        pct_color = accent_pct if fill_color else "#34D399"
        bar_glow = accent_glow if fill_color else "rgba(16, 185, 129, 0.38)"

    bar_bg = fill_color or default_bar_bg

    # Phân loại ngữ nghĩa màu sắc cho huy hiệu delta (tăng=xanh, giảm=đỏ, cảnh báo=vàng, trung tính=theo màu thẻ)
    delta_badge_html = ""
    if extracted_delta:
        d_strip = extracted_delta.strip()
        d_upper = d_strip.upper()
        if (
            "▼" in d_strip
            or "🔴" in d_strip
            or delta_dir == "down"
            or norm_status in ("bad", "danger", "alert")
            or bool(re.match(r"^-\d", d_strip))
        ):
            delta_cls = "kpi-delta-tag kpi-delta-down"
        elif "🟡" in d_strip or "⚠" in d_strip or norm_status == "warn":
            delta_cls = "kpi-delta-tag kpi-delta-warn"
        elif (
            "▲" in d_strip
            or "🟢" in d_strip
            or "+" in d_strip
            or "ACTIVE" in d_upper
            or "OPTIMAL" in d_upper
        ):
            delta_cls = "kpi-delta-tag kpi-delta-up"
        else:
            delta_cls = "kpi-delta-tag kpi-delta-neutral"
        delta_badge_html = f"<span class='{delta_cls}'>{extracted_delta}</span>"

    st.markdown(f"""
    <div class="{resolved_class}" style="{extra_style}">
        <div class="kpi-title" title="{safe_attr_title}">
            <span class="kpi-accent-dot"></span>
            <span class="kpi-title-text">{title}</span>
        </div>
        <div class="{val_size_cls}" title="{safe_attr_val}">{resolved_val}</div>
        <div class="kpi-sub">
            {delta_badge_html}
            <span class="kpi-sub-text" title="{safe_attr_sub}">{sub_text}</span>
        </div>
        <div class="kpi-bench-wrap">
            <div class="kpi-bench-header">
                <span class="kpi-bench-lbl" title="{safe_attr_bench}">{clean_bench_lbl}</span>
                <span class="kpi-bench-pct" style="color: {pct_color};"><b>{bench_pct:.1f}%</b></span>
            </div>
            <div class="kpi-bench-track">
                <div class="kpi-bench-fill" style="width: {fill_w:.1f}%; background: {bar_bg}; box-shadow: 0 0 8px {bar_glow};"></div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


_DASH_LABEL_MAP = {
    "hoa_don_ban": ("Hóa đơn bán", "Sales Invoices"),
    "phieu_nhap_thuoc": ("Phiếu nhập thuốc", "Stock-In Vouchers"),
    "donhang": ("Đơn hàng", "Orders"),
    "don_hang": ("Đơn hàng", "Orders"),
    "danhmucmon": ("Danh mục món", "Menu Items"),
    "danh_muc_mon": ("Danh mục món", "Menu Items"),
    "congnobanhang": ("Công nợ bán hàng", "Sales Receivables"),
    "cong_no_ban_hang": ("Công nợ bán hàng", "Sales Receivables"),
    "san_pham": ("Sản phẩm", "Products"),
    "khach_hang": ("Khách hàng", "Customers"),
    "ten_khach_hang": ("Khách hàng", "Customer"),
    "nhan_vien": ("Nhân viên", "Employees"),
    "nha_cung_cap": ("Nhà cung cấp", "Suppliers"),
    "kho_hang": ("Kho hàng", "Inventory"),
    "ton_kho": ("Tồn kho", "Inventory"),
    "chi_phi": ("Chi phí", "Expenses"),
    "doanh_thu": ("Doanh thu", "Revenue"),
    "thanh_tien": ("Thành tiền", "Total Amount"),
    "tong_tien": ("Tổng tiền", "Total Amount"),
    "da_thanh_toan": ("Đã thanh toán", "Paid Amount"),
    "cong_no": ("Công nợ", "Receivables"),
    "so_luong": ("Số lượng", "Quantity"),
    "so_luong_nhap": ("Số lượng nhập", "Import Quantity"),
    "don_gia": ("Đơn giá", "Unit Price"),
    "gia_nhap": ("Giá nhập", "Import Price"),
    "gia_ban": ("Giá bán", "Selling Price"),
    "loi_nhuan": ("Lợi nhuận", "Profit"),
    "ten_thuoc": ("Tên thuốc", "Medicine"),
    "ten_mon": ("Tên món", "Menu Item"),
    "nhom_mon": ("Nhóm món", "Category"),
    "vat_lieu": ("Vật liệu", "Material"),
    "kenh_ban": ("Kênh bán", "Sales Channel"),
    "trang_thai": ("Trạng thái", "Status"),
    "don_vi": ("Đơn vị", "Unit"),
    "ngay_gd": ("Ngày giao dịch", "Transaction Date"),
    "ngay_ban": ("Ngày bán", "Sale Date"),
    "ngay_nhap": ("Ngày nhập", "Import Date"),
    "ma_hd": ("Mã hóa đơn", "Invoice ID"),
    "ma_don": ("Mã đơn", "Order ID"),
    "ma_phieu": ("Mã phiếu", "Voucher ID"),
    "ti_le_quy_doi": ("Tỷ lệ quy đổi", "Conversion Ratio"),
    "ty_le_quy_doi": ("Tỷ lệ quy đổi", "Conversion Ratio"),
    "so_luong_san_pham": ("Số lượng sản phẩm", "Product Quantity"),
    "ten_san_pham": ("Tên sản phẩm", "Product Name"),
    "ngay_dat": ("Ngày đặt hàng", "Order Date"),
    "donhang_chitiet": ("Đơn hàng chi tiết", "Order Details"),
    "danhsachquydoi": ("Danh sách quy đổi", "Conversion Table"),
}


def _humanize_dashboard_label(raw_name: str, is_en: bool = False) -> str:
    """Convert raw snake_case/camelCase column or table names into clean display labels."""
    import re
    if not raw_name:
        return ""
    s = str(raw_name).strip()
    key = re.sub(r"[^a-zA-Z0-9_]", "", s).lower()
    if key in _DASH_LABEL_MAP:
        return _DASH_LABEL_MAP[key][1] if is_en else _DASH_LABEL_MAP[key][0]
    norm_compact = key.replace("_", "")
    for k, vals in _DASH_LABEL_MAP.items():
        if k.replace("_", "") == norm_compact:
            return vals[1] if is_en else vals[0]
    if is_en:
        cleaned = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).replace("_", " ").strip()
        return cleaned.title() if cleaned.islower() or "_" in s else cleaned
    if any(c in s for c in "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựíìỉĩịđÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÍÌỈĨỊĐ"):
        return s
    try:
        from apps.web.visualization.charts import format_col_title
        formatted = format_col_title(s)
        formatted = re.sub(r"\s*\(\$\)\s*$", "", formatted).strip()
        return formatted or s
    except Exception:
        return s.replace("_", " ").strip().title()


def _format_total_kpi_title(metric_label: str, is_en: bool = False) -> str:
    """Build an uppercase TOTAL/TỔNG KPI title without duplicating an existing prefix."""
    import unicodedata as _ud
    clean = _ud.normalize("NFC", str(metric_label or "").strip())
    if not clean:
        return "TOTAL" if is_en else "TỔNG"
    up = clean.upper()
    if is_en:
        return up if (up == "TOTAL" or up.startswith("TOTAL ")) else f"TOTAL {up}"
    return up if (up == "TỔNG" or up.startswith("TỔNG ")) else f"TỔNG {up}"


def _build_dashboard_deep_dive_prompt(layer_id: str, data: Dict[str, Any], anomalies: list, is_en: bool) -> str:
    """Build a schema-compatible follow-up prompt so clicking Analyze in Chat answers directly."""
    lid = str(layer_id or "").lower()
    if lid.startswith("generic") or lid.startswith("table_"):
        met_raw = data.get("main_num_col") or data.get("num_col") or ""
        cat_raw = data.get("main_cat_col") or data.get("status_col") or ""
        tbl_raw = data.get("main_table") or (lid[6:] if lid.startswith("table_") else "")
        met_lbl = _humanize_dashboard_label(met_raw, is_en=is_en) if met_raw else ""
        cat_lbl = _humanize_dashboard_label(cat_raw, is_en=is_en) if cat_raw else ""
        tbl_lbl = _humanize_dashboard_label(tbl_raw, is_en=is_en) if tbl_raw else ""
        if met_lbl and cat_lbl:
            return (
                f"Compare the highest and lowest {cat_lbl} by {met_lbl} and show the gap"
                if is_en else
                f"Phân tích chênh lệch {met_lbl} theo {cat_lbl} giữa nhóm cao nhất và thấp nhất"
            )
        if met_lbl:
            return (
                f"Analyze {met_lbl} trends and distribution over time"
                if is_en else
                f"Phân tích xu hướng và biến động {met_lbl} theo thời gian"
            )
        target = tbl_lbl or ("current database" if is_en else "dữ liệu hiện tại")
        return (
            f"Summarize key drivers and variances in {target}"
            if is_en else
            f"Phân tích các điểm biến động chính trong {target}"
        )

    if any(k in lid for k in ("sales", "northwind", "geo", "product", "people", "trend", "top_performer", "order", "customer", "supplier")):
        if "geo" in lid:
            return "Compare highest and lowest regions by revenue and explain the gap" if is_en else "Phân tích chênh lệch doanh số giữa các khu vực cao nhất và thấp nhất"
        if "people" in lid or "employee" in lid:
            return "Compare top and bottom sales representatives by revenue" if is_en else "So sánh doanh số giữa nhân viên bán hàng cao nhất và thấp nhất"
        if "customer" in lid:
            return "Identify top revenue customers and concentration risk" if is_en else "Phân tích nhóm khách hàng mang lại doanh thu cao nhất và mức độ tập trung"
        if "product" in lid:
            return "Compare top-selling and lowest-selling products by revenue" if is_en else "Phân tích chênh lệch doanh thu giữa sản phẩm bán chạy nhất và thấp nhất"
        return "Analyze revenue concentration and top vs bottom performers" if is_en else "Phân tích chênh lệch doanh thu giữa nhóm cao nhất và thấp nhất"

    if "salary" in lid or "title" in lid:
        return "Compare average salary across departments and job titles" if is_en else "So sánh mức lương bình quân giữa các phòng ban và chức danh"
    return "Analyze headcount distribution and gaps across departments" if is_en else "Phân tích cơ cấu nhân sự và chênh lệch giữa các phòng ban"


def render_smart_analyst_anomaly_panel(
    layer_id: str,
    data: Dict[str, Any],
    start_year: int,
    end_year: int,
    key_prefix: str = "analyst"
):
    """Render a compact 1-line anomaly signal strip with a direct bridge button to Main Chat."""
    import html
    import re
    lang = get_current_language()
    is_en = (lang == "en")
    res = scan_dashboard_anomalies_and_strategies(layer_id, data, start_year, end_year, lang=lang)
    health_status = str(res.get("health_status") or "")
    anomalies = res.get("anomalies") or []

    def _clean_signal_txt(txt: Any) -> str:
        s = re.sub(r"<[^>]+>", "", str(txt or ""))
        s = re.sub(r"[🚨⚠️🔴🟡🟢📊🔥💡🧠🎯⚡🏆📈🍩📋🗂️]+", "", s)
        return re.sub(r"\s+", " ", s).strip()

    titles = [_clean_signal_txt(a.get("title", "")) for a in anomalies[:2] if _clean_signal_txt(a.get("title", ""))]
    if titles:
        summary_line = "  •  ".join(titles)
    else:
        summary_line = (
            "No unusual variance detected in this period."
            if is_en else
            "Các chỉ số trong kỳ đang ổn định, chưa ghi nhận biến động bất thường."
        )

    if "CRITICAL" in health_status:
        dot_color = "#EF4444"
    elif "WARNING" in health_status:
        dot_color = "#F59E0B"
    else:
        dot_color = "#22C55E"

    signal_label = "Key Signals" if is_en else "Điểm cần chú ý"
    deep_dive_prompt = _build_dashboard_deep_dive_prompt(layer_id, data, anomalies, is_en=is_en)
    btn_label = "Analyze in Chat →" if is_en else "Phân tích trong Chat →"

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    c_sig, c_btn = st.columns([4.6, 1.4], vertical_alignment="center")
    with c_sig:
        safe_summary = html.escape(summary_line)
        strip_html = (
            "<div style='background: #11141C; border: 1px solid rgba(255,255,255,0.08); "
            "border-radius: 10px; padding: 11px 16px; display: flex; align-items: center; "
            "gap: 10px; font-size: 0.86rem; line-height: 1.45;'>"
            f"<span style='width: 8px; height: 8px; border-radius: 50%; background: {dot_color}; flex-shrink: 0;'></span>"
            f"<span style='color: #E2E8F0;'><strong style='color: #FFFFFF; font-weight: 700;'>{signal_label}:</strong> "
            f"{safe_summary}</span>"
            "</div>"
        )
        st.markdown(strip_html, unsafe_allow_html=True)
    with c_btn:
        if st.button(
            btn_label,
            key=f"btn_dash_to_chat_{key_prefix}_{layer_id}",
            type="primary",
            use_container_width=True,
        ):
            _trigger_ai_deep_dive(deep_dive_prompt)


def _render_sql_modal(title: str, sql: str, exec_time_ms: float, key: str):
    """Hiển thị câu lệnh SQL đằng sau widget trong nút tĩnh `⋯` gọn gàng (Bilingual)."""
    is_en = (get_current_language() == "en")
    help_txt = f"Inspect SQL ({title})" if is_en else f"Xem câu lệnh SQL ({title})"
    _, c_pop = st.columns([10.5, 1])
    with c_pop:
        with st.popover("⋯", help=help_txt, use_container_width=True):
            st.caption(f"{title} · {exec_time_ms} ms")
            st.code(sql, language="sql")


def _trigger_ai_deep_dive(prompt_text: str):
    """Chuyển hướng sang chế độ Chat để tác tử AI giải thích sâu và phân tích nguyên nhân gốc rễ."""
    st.session_state["pending_prompt"] = prompt_text
    st.session_state["view_mode"] = "chat"
    st.rerun()


def _set_layer(layer_name: str, domain_key: str = "hr"):
    """Chuyển đổi tầng/layer hiển thị trên Dashboard."""
    st.session_state[f"{domain_key}_dashboard_layer"] = layer_name
    st.rerun()

