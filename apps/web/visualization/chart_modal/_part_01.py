from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

SVG_SLUMP = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#EF4444" stroke-width="2.2" style="vertical-align:-1px;"><polyline points="23 18 13.5 8.5 8.5 13.5 1 6"></polyline><polyline points="17 18 23 18 23 12"></polyline></svg>'


SVG_PEAK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#10B981" stroke-width="2.2" style="vertical-align:-1px;"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline><polyline points="17 6 23 6 23 12"></polyline></svg>'


SVG_TARGET = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" stroke-width="2.2" style="vertical-align:-1px;"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="6"></circle><circle cx="12" cy="12" r="2"></circle></svg>'


SVG_RANK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2.2" style="vertical-align:-1px;"><circle cx="12" cy="8" r="7"></circle><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"></polyline></svg>'


SVG_BOX = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#8B5CF6" stroke-width="2.2" style="vertical-align:-1px;"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>'


SVG_DOLLAR = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#00DF8F" stroke-width="2.2" style="vertical-align:-1px;"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>'


SVG_BALANCE = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#38BDF8" stroke-width="2.2" style="vertical-align:-1px;"><line x1="12" y1="3" x2="12" y2="21"></line><path d="M17 7l4 4-4 4"></path><path d="M7 17l-4-4 4-4"></path></svg>'


SVG_ACTIVITY = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#A855F7" stroke-width="2.2" style="vertical-align:-1px;"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>'


svg_slump = SVG_SLUMP


svg_peak = SVG_PEAK


svg_target = SVG_TARGET


svg_rank = SVG_RANK


svg_box = SVG_BOX


svg_dollar = SVG_DOLLAR


svg_balance = SVG_BALANCE


svg_activity = SVG_ACTIVITY


def _clean_html_text(text: str) -> str:
    """Convert any markdown formatting into clean HTML and eliminate raw asterisks/backticks artifacts."""
    if not text:
        return ""
    t = str(text)
    # 1. Convert bold **text** -> <b>text</b>
    t = re.sub(r"\*\*(.*?)\*\*", lambda m: f"<b>{m.group(1)}</b>", t)
    # 2. Convert italic *text* or _text_ -> <i>\1</i>
    t = re.sub(r"\*(.*?)\*", lambda m: f"<i>{m.group(1)}</i>", t)
    # 3. Convert inline code `text` -> <span style="color: #60A5FA; font-weight: 600;">\1</span>
    t = re.sub(r"`(.*?)`", lambda m: f'<span style="color: #60A5FA; font-weight: 600;">{m.group(1)}</span>', t)
    # 4. Strip any dangling/stray markdown artifacts
    t = t.replace("**", "").replace("*", "").replace("`", "").replace("^", "")
    # 5. Fix spaces before punctuation like " ." -> "."
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return t.strip()


def _format_metric_val(val: float, metric_name: str = "") -> str:
    """Format numerical values smartly and context-sensitively in both EN and VI."""
    is_en = (get_current_language() == "en")
    m_lower = str(metric_name).lower()
    
    # 0. Streak months count
    if any(k in m_lower for k in ["số tháng", "streak_months", "consecutive_months"]):
        unit = "months" if is_en else "tháng"
        return f"{int(val)} {unit}"

    # 1. Tenure / Duration / Years / Age
    if any(k in m_lower for k in ["year", "năm", "thâm niên", "tham_nien", "tenure", "duration", "kinh nghiệm", "kinh_nghiem", "service", "age", "tuổi"]) and not any(k in m_lower for k in ["sales", "revenue", "salary", "lương", "cost", "doanh", "$"]):
        unit = "years" if is_en else "năm"
        return f"{val:.1f} {unit}" if not val.is_integer() else f"{int(val)} {unit}"
    
    # 2. Percentage (exclude absolute dollar spread columns like 'Biên Độ Thay Đổi ($)')
    if (
        any(k in m_lower for k in ["rate", "pct", "percent", "%", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "margin", "tỷ suất", "tỉ suất", "biên lợi nhuận", "biên ln", "cải thiện"])
        and "$" not in m_lower
        and not any(k in m_lower for k in ["biên độ thay đổi", "biên độ chênh lệch", "biên độ dao động", "mức tăng", "mức chênh"])
    ):
        sign = "+" if val > 0 and any(k in m_lower for k in ["cải thiện", "tăng trưởng", "biến động", "chênh lệch", "growth", "change"]) else ""
        return f"{sign}{val:.2f}%" if abs(val) < 100 else f"{sign}{val:.1f}%"
        
    # 3. Headcount / People / Employees
    if any(k in m_lower for k in ["headcount", "nhân sự", "nhân viên", "employee", "người", "people", "count_emp", "promoted", "thăng chức"]) and not any(k in m_lower for k in ["doanh", "sales", "revenue", "$"]):
        unit = "people" if is_en else "người"
        return f"{int(val):,} {unit}"
        
    # 4. Production boxes / units
    if any(k in m_lower for k in ["boxes", "box", "hộp", "thùng", "sản lượng"]) and "$" not in m_lower:
        unit = "boxes" if is_en else "hộp"
        return f"{int(val):,} {unit}"
        
    # 5. Vietnamese Currency (VND / đ)
    is_vnd = (
        any(k in m_lower for k in [
            "(đ)", " đ", "vnđ", "vnd", "đồng", "doanh_thu", "doanh thu", "doanhthu",
            "thanh_tien", "thành tiền", "thanhtien", "tong_tien", "tổng tiền",
            "tien_nhap", "tiền nhập", "cong_no", "công nợ", "con_no", "còn nợ",
            "da_thanh_toan", "đã thanh toán", "gia_ban", "giá bán", "gia_von", "giá vốn",
            "don_gia", "đơn giá",
        ])
        and "$" not in m_lower
        and "usd" not in m_lower
    )
    if is_vnd:
        return f"{int(round(val)):,} đ"

    # 6. USD / General Currency (Sales, Revenue, Salary, Cost, Profit, Spread $)
    is_currency = any(k in m_lower for k in ["sales", "doanh số", "lương", "salary", "payroll", "amount", "cost", "giá", "$", "tiền", "profit", "lợi nhuận", "budget", "quỹ", "biên độ thay đổi", "tháng cao nhất", "tháng thấp nhất", "mức tăng"])
    prefix = "$" if is_currency and not any(k in m_lower for k in ["vnđ", "đồng", "%"]) else ""
    
    abs_v = abs(val)
    sign_prefix = "-" if val < 0 else ""
    if abs_v < 1e-9:
        return f"{prefix}0"
    elif prefix == "$":
        if abs_v >= 1_000_000_000:
            return f"{sign_prefix}{prefix}{abs_v/1_000_000_000:.2f}B"
        elif abs_v >= 1_000_000:
            return f"{sign_prefix}{prefix}{abs_v/1_000_000:.2f}M"
        elif abs_v >= 1_000:
            return f"{sign_prefix}{prefix}{abs_v/1_000:.1f}k"
        elif isinstance(val, int) or (isinstance(val, float) and val.is_integer()):
            return f"{sign_prefix}{prefix}{int(abs_v):,}"
        else:
            return f"{sign_prefix}{prefix}{abs_v:,.2f}"
    else:
        if isinstance(val, int) or (isinstance(val, float) and abs(val - round(val)) < 1e-6):
            return f"{sign_prefix}{int(round(abs_v)):,}"
        return f"{sign_prefix}{abs_v:,.1f}"


def _get_effective_metric_and_label(
    df: pd.DataFrame,
    fig: Optional[go.Figure] = None,
    user_query: str = ""
) -> tuple[Optional[str], Optional[str], Optional[pd.Series]]:
    """Determine the primary executive target metric column and corresponding entity/label column."""
    if df is None or df.empty:
        return None, None, None

    valid_num_cols = [c for c in df.select_dtypes(include="number").columns if not is_id_like(c)]

    # 1. Try extracting from Figure data traces if available (including Pie / Donut charts!)
    fig_metric = None
    fig_label = None
    if fig is not None and hasattr(fig, "data") and len(fig.data) > 0:
        try:
            trace = fig.data[0]
            t_type = getattr(trace, "type", "")
            if t_type == "pie" or hasattr(trace, "values"):
                t_vals = getattr(trace, "values", None)
                if t_vals is not None and len(t_vals) == len(df):
                    t_floats = [float(x) for x in t_vals]
                    for nc in valid_num_cols:
                        col_floats = pd.to_numeric(df[nc], errors="coerce").fillna(0.0).tolist()
                        if len(col_floats) == len(t_floats) and all(abs(a - b) < 1e-3 for a, b in zip(t_floats, col_floats)):
                            fig_metric = nc
                            break
                t_lbls = getattr(trace, "labels", None)
                if t_lbls is not None and len(t_lbls) == len(df):
                    t_strs = [str(x) for x in t_lbls]
                    for c in df.columns:
                        if c not in valid_num_cols:
                            col_strs = df[c].astype(str).tolist()
                            if col_strs == t_strs:
                                fig_label = c
                                break
            elif getattr(trace, "orientation", "") == "h":
                cand_x_name = getattr(trace, "name", None)
                if hasattr(trace, "x") and hasattr(trace.x, "name") and trace.x.name in df.columns:
                    fig_metric = trace.x.name
                elif cand_x_name in df.columns:
                    fig_metric = cand_x_name
                if hasattr(trace, "y") and hasattr(trace.y, "name") and trace.y.name in df.columns:
                    fig_label = trace.y.name
            elif getattr(trace, "orientation", "") == "v" or not getattr(trace, "orientation", ""):
                if hasattr(trace, "x") and hasattr(trace.x, "name") and trace.x.name in df.columns:
                    fig_label = trace.x.name
                cand_y_name = getattr(trace, "name", None)
                if hasattr(trace, "y") and hasattr(trace.y, "name") and trace.y.name in df.columns:
                    fig_metric = trace.y.name
                elif cand_y_name in df.columns:
                    fig_metric = cand_y_name
        except Exception:
            pass

    measure_cols, cat_cols, time_col = get_axis_columns(df)
    cand_measures = measure_cols if measure_cols else valid_num_cols

    # 2. High-priority analytical target column resolution
    priority_metric = None
    # 2a. Monthly Revenue Spread / Volatility
    for c in cand_measures:
        c_low = str(c).lower()
        if any(k in c_low for k in ["biên độ thay đổi", "biên độ dao động", "monthly_spread", "spread ($"]):
            priority_metric = c
            break
    # 2b. H1 vs H2 / Period-over-Period Improvement or Consecutive Streak Growth
    if not priority_metric:
        for c in cand_measures:
            c_low = str(c).lower()
            if any(k in c_low for k in ["tỷ lệ cải thiện", "mức độ cải thiện", "improvement_pct", "tổng tăng trưởng chuỗi", "tăng trưởng chuỗi (%"]):
                priority_metric = c
                break
    # 2c. If fig_metric was explicitly matched from the plotted chart trace (e.g. Pie values or Bar trace), trust it!
    if not priority_metric and fig_metric and fig_metric in df.columns and not is_id_like(fig_metric):
        priority_metric = fig_metric
    # 2d. Query-aware primary insight column selector from heuristics (fixed 2-argument call)
    if not priority_metric and cand_measures:
        try:
            prim_col, _ = select_primary_insight_columns(df, user_query=user_query)
            if prim_col and prim_col in df.columns and not is_id_like(prim_col):
                priority_metric = prim_col
        except Exception:
            pass
    # 2e. Prefer non-zero monetary/value columns (MetricSum, Doanh thu, Thành tiền, Revenue) over Count
    if not priority_metric and len(cand_measures) > 1:
        for c in cand_measures:
            c_low = str(c).lower()
            if any(k in c_low for k in ["metricsum", "doanh thu", "doanh_thu", "thành tiền", "thanh_tien", "tổng tiền", "tong_tien", "revenue", "sales", "amount", "lương", "salary", "payroll", "công nợ", "cong_no"]):
                s_num = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
                if s_num.abs().sum() > 0:
                    priority_metric = c
                    break

    if priority_metric and priority_metric in df.columns:
        main_metric = priority_metric
    elif fig_metric and fig_metric in df.columns and not is_id_like(fig_metric):
        main_metric = fig_metric
    elif cand_measures:
        main_metric = cand_measures[0]
    else:
        main_metric = None

    if not main_metric or main_metric not in df.columns:
        return None, None, None

    # 3. Determine label column
    all_non_num = [c for c in df.columns if c != main_metric and not is_id_like(c) and c not in valid_num_cols]
    if len(all_non_num) == 1:
        label_col = all_non_num[0]
    else:
        aux_text_keywords = [
            "xu hướng", "chi tiết", "các tháng", "chuỗi", "đạt đỉnh",
            "chạm đáy", "ngày mở bán", "first_sale", "trend", "note", "ghi chú"
        ]
        entity_keywords = [
            "salesperson", "nhân viên", "employee", "manager", "product", "sản phẩm",
            "thuốc", "món", "vật liệu", "kênh", "channel", "thanh toán", "payment",
            "team", "nhóm", "đội", "country", "quốc gia", "thị trường", "dept",
            "department", "phòng", "title", "chức danh", "customer", "khách hàng",
            "nhà cung cấp", "supplier", "name", "tên"
        ]
        primary_entity_cols = [
            c for c in all_non_num
            if any(k in str(c).lower() for k in entity_keywords)
            and not any(ak in str(c).lower() for ak in aux_text_keywords)
        ]

        if fig_label and fig_label in df.columns and fig_label != main_metric:
            label_col = fig_label
        elif primary_entity_cols:
            label_col = primary_entity_cols[0]
        elif time_col and time_col != main_metric and not any(ak in str(time_col).lower() for ak in aux_text_keywords):
            label_col = time_col
        elif cat_cols:
            clean_cats = [c for c in cat_cols if not any(ak in str(c).lower() for ak in aux_text_keywords)]
            label_col = clean_cats[0] if clean_cats else cat_cols[0]
        else:
            other_cols = [c for c in df.columns if c != main_metric and not is_id_like(c)]
            label_col = other_cols[0] if other_cols else (df.columns[0] if len(df.columns) > 1 else None)

    val_series = pd.to_numeric(df[main_metric], errors="coerce").dropna()
    return main_metric, label_col, val_series

