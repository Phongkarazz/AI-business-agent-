from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def select_primary_insight_columns(df: pd.DataFrame, user_query: str = "") -> tuple:
    """Chọn cột giá trị đo lường chính (val_col) và cột tên/nhãn (name_col) chính xác nhất cho bài toán phân tích insight,
    đặc biệt loại trừ các cột tích lũy dồn (CumulativePercent, RunningTotal) khỏi việc làm val_col."""
    if df is None or df.empty:
        return None, None
    cols = df.columns.tolist()
    measure_cols, cat_cols, time_col = get_axis_columns(df)

    # Loại bỏ các cột cộng dồn / tích lũy Pareto và các cột hằng số tham chiếu (Benchmark) khỏi danh sách cột số đo lường chính
    non_cum_measures = [
        c for c in measure_cols
        if not any(k in str(c).lower() for k in [
            "cumulative", "tích lũy", "tich_luy", "runningtotal", "running_total", "cumpct",
            "benchmark", "mức tb chuẩn", "tb chuẩn", "companyavg", "company_avg", "overallavg"
        ])
    ]
    const_diff_cols = [
        c for c in non_cum_measures
        if any(k in str(c).lower() for k in ["chenh_lech", "chenhlech", "chênh lệch", "diff", "spread", "gap"])
        and c in df.columns
        and pd.to_numeric(df[c], errors="coerce").dropna().nunique() <= 1
    ]
    if const_diff_cols and any(c not in const_diff_cols for c in non_cum_measures):
        non_cum_measures = [c for c in non_cum_measures if c not in const_diff_cols]

    q_low = (user_query or "").lower()

    # 1. Tìm val_col phù hợp
    val_col = None
    if non_cum_measures:
        # Nếu người dùng hỏi tiền tệ / lợi nhuận / chi phí / sản lượng / quy mô cụ thể:
        if any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin"]):
            margin_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất"])]
            if margin_c:
                val_col = margin_c[0]
        elif any(k in q_low for k in ["lợi nhuận", "lãi", "profit"]) and not any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin"]):
            prof_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
            if prof_c:
                val_col = prof_c[0]
        elif any(k in q_low for k in ["chi phí", "giá vốn", "cost", "cogs"]) and not any(k in q_low for k in ["doanh thu", "lợi nhuận", "profit"]):
            cost_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["chi phí", "giá vốn", "cost", "cogs"])]
            if cost_c:
                val_col = cost_c[0]
        elif any(k in q_low for k in ["doanh số", "doanh thu", "sales", "revenue", "tiền"]):
            sales_c = [
                c for c in non_cum_measures
                if any(k in str(c).lower() for k in ["sales", "revenue", "amount", "doanh thu", "doanh_thu", "doanhthu", "doanh số", "doanh so", "thanh_tien", "thanhtien", "tong_tien"])
                and not any(k in str(c).lower() for k in ["pct", "percent", "%", "tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "share"])
            ]
            if not sales_c:
                sales_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["sales", "revenue", "amount", "doanh thu", "doanh_thu", "doanhthu", "doanh số", "doanh so", "thanh_tien", "thanhtien", "tong_tien"])]
            if sales_c:
                val_col = sales_c[0]
        elif any(k in q_low for k in ["hộp", "thùng", "boxes", "sản lượng"]):
            box_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["boxes", "hộp", "thùng", "sản lượng"])]
            if box_c:
                val_col = box_c[0]
        elif any(k in q_low for k in ["lương", "salary", "thu nhập", "quỹ lương"]):
            sal_c = [
                c for c in non_cum_measures
                if any(k in str(c).lower() for k in ["payroll", "quỹ lương", "totalsalary", "total_salary", "salary", "lương", "thu nhập"])
                and not any(k in str(c).lower() for k in ["pct", "percent", "%", "tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ"])
            ]
            if not sal_c:
                sal_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["payroll", "quỹ lương", "salary", "lương", "thu nhập"])]
            if sal_c:
                val_col = sal_c[0]
        elif any(k in q_low for k in ["nghỉ việc", "thôi việc", "turnover", "attrition", "rời đi", "rời khỏi"]):
            turnover_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["turnover", "resigned", "left", "nghi_viec", "nghỉ", "rate"])]
            if turnover_c:
                val_col = turnover_c[0]

        elif any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "kinh nghiệm", "năm công tác"]):
            tenure_c = [c for c in non_cum_measures if any(k in str(c).lower() for k in ["yearsofservice", "service_year", "tenure", "thâm_niên", "thâm niên", "năm_công_tác", "năm công tác"])]
            if tenure_c:
                val_col = tenure_c[0]

        if not val_col:
            spread_candidate = next((c for c in non_cum_measures if any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "chênh lệch lương", "khoảng cách lương"])), None)
            if spread_candidate:
                val_col = spread_candidate
            else:
                # Ưu tiên cột giá trị tiền tệ (MetricSum, doanh thu, lương...) trước cột đếm số lượng (Count, số lượng)
                non_ratio = [
                    c for c in non_cum_measures
                    if not any(k in str(c).lower() for k in ["pct", "percent", "%", "margin", "rate", "share", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng"])
                ]
                money_cols = [
                    c for c in non_ratio
                    if any(k in str(c).lower() for k in [
                        "sales", "revenue", "amount", "metricsum", "doanh thu", "doanh_thu", "doanhthu",
                        "doanh số", "thanh_tien", "thanhtien", "tong_tien", "tien_nhap", "cong_no",
                        "payroll", "quỹ lương", "salary", "lương", "cost", "profit", "lợi nhuận"
                    ])
                ]
                vol_cols = [
                    c for c in non_ratio
                    if any(k in str(c).lower() for k in [
                        "boxes", "hộp", "headcount", "nhân viên", "nhân sự", "count",
                        "số lượng", "so_luong", "yearsofservice", "tenure"
                    ])
                ]
                if money_cols:
                    val_col = money_cols[0]
                elif vol_cols:
                    val_col = vol_cols[0]
                else:
                    val_col = non_cum_measures[0]
    elif measure_cols:
        val_col = measure_cols[0]
    else:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        num_non_cum = [c for c in num_cols if not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal", "running_total"])]
        val_col = num_non_cum[0] if num_non_cum else (num_cols[0] if num_cols else None)

    # 2. Tìm name_col (Loại trừ TOÀN BỘ các cột đo lường measure_cols, cột số học và các cột đánh giá phụ trợ Evaluation/PeriodStatus)
    excl_for_name = list(set((measure_cols or []) + ([val_col] if val_col else [])))
    best_name = get_best_name_column(df, exclude_cols=excl_for_name)
    if best_name and not _is_metric_or_numeric_column(df, best_name):
        name_col = best_name
    elif time_col and time_col not in excl_for_name and not _is_metric_or_numeric_column(df, time_col):
        name_col = time_col
    else:
        name_candidates = [
            c for c in cat_cols
            if c not in excl_for_name
            and not is_id_like(c)
            and not _is_status_or_eval_column(df, c)
            and not _is_metric_or_numeric_column(df, c)
        ]
        if not name_candidates:
            name_candidates = [
                c for c in cols
                if c not in excl_for_name
                and not is_id_like(c)
                and not _is_status_or_eval_column(df, c)
                and not _is_metric_or_numeric_column(df, c)
                and not pd.api.types.is_numeric_dtype(df[c])
            ]
        if not name_candidates:
            name_candidates = [
                c for c in cat_cols
                if c not in excl_for_name
                and not is_id_like(c)
                and not _is_metric_or_numeric_column(df, c)
            ]
        name_col = name_candidates[0] if name_candidates else None

    return val_col, name_col


def _summarize_scalar_kpi_row(df: pd.DataFrame, val_col: str = None, is_en: bool = False) -> dict:
    """Tổng hợp thông tin cho bảng chỉ số vĩ mô / 1 dòng (Scalar / Multi-KPI Summary) không có cột phân nhóm thực thể."""
    if df is None or df.empty:
        return {
            "primary_col": val_col,
            "primary_label": "Primary Metric" if is_en else "Chỉ Số Trọng Tâm",
            "primary_val": 0.0,
            "primary_fmt": "0",
            "secondary_kpis": [],
            "secondary_summary_str": "",
            "derived_aov_fmt": "",
            "derived_aov_label": "",
            "next_target_15_fmt": "0",
        }
    if not val_col or val_col not in df.columns:
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not is_id_like(c)]
        val_col = num_cols[0] if num_cols else df.columns[0]

    primary_label = (humanize_name_en(val_col) if is_en else humanize_name_vi(val_col)) or str(val_col)
    vals = pd.to_numeric(df[val_col], errors="coerce").dropna()
    primary_val = float(vals.iloc[0]) if len(vals) == 1 else (float(vals.sum()) if not vals.empty else 0.0)
    is_vnd_df = is_vnd_context_dataframe(df, val_col)
    primary_fmt = _format_insight_currency_impl(primary_val, val_col, df=df, force_vnd=is_vnd_df)
    next_target_15_fmt = _format_insight_currency_impl(primary_val * 1.15, val_col, df=df, force_vnd=is_vnd_df)

    secondary_kpis = []
    for c in df.columns:
        if c == val_col or is_id_like(c):
            continue
        s_vals = pd.to_numeric(df[c], errors="coerce").dropna()
        if not s_vals.empty:
            sv = float(s_vals.iloc[0]) if len(s_vals) == 1 else float(s_vals.sum())
            s_lbl = (humanize_name_en(c) if is_en else humanize_name_vi(c)) or str(c)
            s_fmt = _format_insight_currency_impl(sv, c, df=df, force_vnd=is_vnd_context_dataframe(df, c))
            secondary_kpis.append({"col": c, "label": s_lbl, "val": sv, "fmt": s_fmt})

    secondary_summary_str = ", ".join(f"{item['label']}: {item['fmt']}" for item in secondary_kpis[:3])

    derived_aov_fmt = ""
    derived_aov_label = ""
    v_low = str(val_col).lower()
    is_rev_or_amt = any(k in v_low for k in ["doanh_thu", "doanhthu", "doanh_so", "doanhso", "revenue", "sales", "amount", "thanh_tien", "thanhtien", "tong_tien", "tongtien", "tien_nhap", "tiennhap"])
    if is_rev_or_amt and primary_val > 0 and secondary_kpis:
        for sec in secondary_kpis:
            sc_low = str(sec["col"]).lower()
            if sec["val"] > 0 and any(k in sc_low for k in ["don", "order", "giao_dich", "giaodich", "invoice", "hoa_don", "luot", "khach", "mon", "box", "hop", "so_luong", "soluong", "count", "qty"]):
                aov_val = primary_val / sec["val"]
                is_order_cnt = any(k in sc_low for k in ["don", "order", "invoice", "hoa_don", "giao_dich", "giaodich"])
                unit_word = ("order" if is_en else "đơn") if is_order_cnt else ("unit" if is_en else "đơn vị")
                aov_num_fmt = _format_insight_currency_impl(aov_val, val_col, df=df, force_vnd=is_vnd_df)
                derived_aov_fmt = f"{aov_num_fmt}/{unit_word}"
                derived_aov_label = (
                    ("Average Order Value (AOV)" if is_order_cnt else "Average Unit Value")
                    if is_en else
                    ("Giá trị trung bình mỗi đơn (AOV)" if is_order_cnt else "Giá trị bình quân đơn vị")
                )
                break

    return {
        "primary_col": val_col,
        "primary_label": primary_label,
        "primary_val": primary_val,
        "primary_fmt": primary_fmt,
        "secondary_kpis": secondary_kpis,
        "secondary_summary_str": secondary_summary_str,
        "derived_aov_fmt": derived_aov_fmt,
        "derived_aov_label": derived_aov_label,
        "next_target_15_fmt": next_target_15_fmt,
    }


def pick_label_column(df: pd.DataFrame, label_cols: list = None) -> tuple:
    """Chọn cột nhãn tốt nhất cho trục X:
    - Loại trừ các cột trạng thái/đánh giá phụ trợ (Evaluation, PeriodStatus, Nhóm Xếp Hạng...) nếu bảng có cột Thời gian hoặc Thực thể chính.
    - Nếu có cả first_name và last_name, ưu tiên ghép lại làm nhãn 'Họ và Tên'.
    - Nếu có cột name-like (Product, Country, Quốc gia, Gender...), ưu tiên chọn.
    - Nếu có nhiều cột text, ưu tiên cột có độ phân biệt (unique) cao hơn làm trục X.
    - Trả về (label_name, label_series, consumed_cols).
    """
    if df is None or df.empty:
        return None, None, []
    if label_cols is None:
        _, label_cols, _ = get_axis_columns(df)

    # Lọc bỏ các cột đánh giá / trạng thái phụ trợ (Evaluation, PeriodStatus...)
    non_eval_labels = [c for c in (label_cols or []) if not _is_status_or_eval_column(df, c)]
    if non_eval_labels:
        label_cols = non_eval_labels
    else:
        t_col = find_time_column(df)
        if t_col and t_col in df.columns:
            return t_col, df[t_col].astype(str), [t_col]

    if not label_cols:
        return None, None, []

    # 0. Nếu có cả first_name và last_name, ưu tiên ghép lại làm nhãn đầy đủ
    c_low_map = {c.lower(): c for c in label_cols}
    if "first_name" in c_low_map and "last_name" in c_low_map:
        f_col = c_low_map["first_name"]
        l_col = c_low_map["last_name"]
        full_name_series = df[f_col].astype(str) + " " + df[l_col].astype(str)
        return "Họ và Tên", full_name_series, [f_col, l_col]

    _non_date_varying = (
        sorted(
            [
                c
                for c in label_cols
                if df[c].nunique(dropna=True) >= 2
                and not re.search(
                    r"(?:^|[\s_])(?:ngay|ngày|date|han_?tra|hen_?tra|hẹn\s*trả|hạn\s*trả|lay|lấy|đặt)(?:$|[\s_])",
                    str(c),
                    flags=re.IGNORECASE,
                )
            ],
            key=lambda c: df[c].nunique(dropna=True),
            reverse=True,
        )
        if len(df) >= 2
        else []
    )

    # 0.1 Nếu có cột thuộc về thực thể cá nhân (Salesperson, Product, Employee, Customer...)
    # BẮT BUỘC loại trừ các cột thống kê số lượng (EmployeeCount, Số Lượng Nhân Sự...)
    individual_candidates = [
        c for c in label_cols
        if INDIVIDUAL_ENTITY_REGEX.search(str(c)) and not _is_metric_or_numeric_column(df, c) and not _is_status_or_eval_column(df, c)
    ]
    if individual_candidates:
        chosen_ind = sorted(individual_candidates, key=lambda c: df[c].nunique(dropna=True), reverse=True)[0]
        if not (_non_date_varying and df[chosen_ind].nunique(dropna=True) <= 1):
            return chosen_ind, df[chosen_ind].astype(str), [chosen_ind]

    # 1. Tìm cột khớp pattern name-like
    best_name = get_best_name_column(df, exclude_cols=[])
    if best_name and best_name in label_cols:
        if not (_non_date_varying and df[best_name].nunique(dropna=True) <= 1):
            return best_name, df[best_name].astype(str), [best_name]

    # 2. Sắp xếp theo số lượng giá trị duy nhất giảm dần (cột chi tiết hơn làm trục X)
    try:
        sorted_by_unique = sorted(label_cols, key=lambda c: df[c].nunique(dropna=True), reverse=True)
        chosen_col = sorted_by_unique[0]
    except Exception:
        chosen_col = label_cols[0]

    return chosen_col, df[chosen_col].astype(str), [chosen_col]


_DYNAMIC_STARTER_CACHE = {}

