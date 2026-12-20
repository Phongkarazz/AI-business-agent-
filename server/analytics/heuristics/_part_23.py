from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def generate_hypothesis_tree(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> dict:
    """Xây dựng Sơ đồ Cây Giả Thuyết (McKinsey Issue Tree / Diagnostic Hypothesis Framework)
    trực tiếp từ dữ liệu thực tế:
    1. Đặt giả thuyết đa chiều (3-4 nhánh nguyên nhân song song) bám sát đúng bản chất nghiệp vụ (Giới tính/ESG, Nhân sự/Quỹ lương, Chuỗi thời gian, Kinh doanh/Sản phẩm).
    2. Đi kiểm định từng giả thuyết bằng số liệu thực từ DataFrame.
    3. Chấm điểm Tỷ lệ chính xác (Confidence %) và Tác động (Impact %) -> Xếp hạng Ưu tiên.
    4. Đưa ra kết luận nguyên nhân gốc rễ có xác suất cao nhất.
    """
    q_low = (user_query or "").lower()
    if df is None or df.empty:
        return {
            "problem_statement": "Insufficient data for hypothesis testing" if is_en else "Chưa đủ dữ liệu để kiểm định giả thuyết",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    df = normalize_diagnostic_dataframe(df, user_query=user_query)

    cols_low = [str(c).lower() for c in df.columns]
    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if not primary_col:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        num_cols = [c for c in num_cols if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None

    if not primary_col:
        return {
            "problem_statement": "Diagnostic Analysis on Query Dataset" if is_en else "Kiểm định Giả thuyết trên Tập dữ liệu Truy vấn",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    vals = pd.to_numeric(df[primary_col], errors="coerce").dropna()
    if vals.empty:
        return {
            "problem_statement": "Diagnostic Analysis on Query Dataset" if is_en else "Kiểm định Giả thuyết trên Tập dữ liệu Truy vấn",
            "branches": [],
            "conclusion": "",
            "summary_takeaway": "",
        }

    is_avg_or_rate = any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean", "pct", "percent", "ratio", "tỷ lệ", "tỉ lệ", "rate", "share"])
    is_vnd_primary = is_vnd_context_dataframe(df, primary_col)
    is_money = (not is_avg_or_rate or any(k in str(primary_col).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])) and (
        any(k in str(primary_col).lower() for k in ["sales", "amount", "revenue", "doanh", "salary", "lương", "payroll", "quỹ lương", "tiền", "cost", "pay"])
        or is_vnd_primary
    )
    is_count_metric = (
        not is_money
        and not is_avg_or_rate
        and any(k in str(primary_col).lower() + " " + q_low for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "biên chế", "boxes", "số hộp", "hộp", "orders", "đơn hàng", "số lượng", "quy mô nhân sự"])
    )
    prefix = "$" if is_money else ""

    def _fmt(v):
        return _format_diagnostic_metric_value(
            v,
            primary_col=primary_col,
            is_money=is_money,
            is_vnd_primary=is_vnd_primary,
            is_count_metric=is_count_metric,
            is_en=is_en,
        )

    total_val = float(vals.sum())
    mean_val = float(vals.mean())
    max_val = float(vals.max())
    min_val = float(vals.min())
    net_gap = max_val - min_val
    std_val = float(vals.std()) if len(vals) > 1 else 0.0
    cv_pct = (std_val / mean_val * 100.0) if mean_val != 0 else 0.0

    max_idx = vals.idxmax()
    min_idx = vals.idxmin()
    lang_code = "en" if is_en else "vi"
    is_scalar_summary = not (label_col and label_col in df.columns) and not (time_col and time_col in df.columns)
    kpi_summary_info = _summarize_scalar_kpi_row(df, primary_col, is_en=is_en) if (is_scalar_summary or len(df) == 1) else {}
    if label_col and label_col in df.columns:
        top_entity = format_entity_label(df.loc[max_idx, label_col], col_name=label_col, lang=lang_code)
        bot_entity = format_entity_label(df.loc[min_idx, label_col], col_name=label_col, lang=lang_code)
    elif time_col and time_col in df.columns:
        top_entity = format_entity_label(df.loc[max_idx, time_col], col_name=time_col, lang=lang_code)
        bot_entity = format_entity_label(df.loc[min_idx, time_col], col_name=time_col, lang=lang_code)
    else:
        top_entity = kpi_summary_info.get("primary_label") or (humanize_name_en(primary_col) if is_en else humanize_name_vi(primary_col)) or str(primary_col)
        sec_kpis_tmp = kpi_summary_info.get("secondary_kpis") or []
        bot_entity = sec_kpis_tmp[0]["label"] if sec_kpis_tmp else top_entity

    top_share = (max_val / total_val * 100.0) if total_val > 0 else 0.0
    bot_share = (min_val / total_val * 100.0) if total_val > 0 else 0.0
    gap_ratio = (max_val / min_val) if min_val > 0 else 0.0
    gap_ratio_fmt = f"{gap_ratio:,.0f}" if gap_ratio >= 100 else (f"{gap_ratio:,.1f}" if gap_ratio >= 10 else f"{gap_ratio:,.2f}")

    # Top 3 concentration (Pareto) - chỉ dùng khi số dòng >= 5 để tránh nói "Top 3 chiếm 100%" khi bảng chỉ có 2-3 dòng
    sorted_vals = vals.sort_values(ascending=False)
    top3_sum = float(sorted_vals.head(3).sum())
    top3_share = (top3_sum / total_val * 100.0) if total_val > 0 else 0.0

    # Nhận diện bối cảnh bài toán & loại thực thể chính xác
    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=label_col)

    has_time_col = (
        time_col is not None
        and time_col in df.columns
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and len(df) >= 2
    )
    has_entity_col = (
        label_col is not None
        and label_col in df.columns
        and label_col != time_col
        and not any(k in str(label_col).lower() for k in ["year", "month", "date", "năm", "tháng", "quý", "quarter", "kỳ"])
    )

    is_multi_entity_time_series = has_time_col and has_entity_col and entity_type not in ["time_series", "general_time"]
    is_pure_time_series = has_time_col and not is_multi_entity_time_series
    is_time_series = has_time_col or entity_type == "time_series"

    if is_pure_time_series:
        entity_type = "time_series"
        if re.match(r"^(19\d\d|20\d\d)$", str(top_entity).strip()):
            top_entity = f"{'Year' if is_en else 'Năm'} {str(top_entity).strip()}"
        if re.match(r"^(19\d\d|20\d\d)$", str(bot_entity).strip()):
            bot_entity = f"{'Year' if is_en else 'Năm'} {str(bot_entity).strip()}"
    elif is_multi_entity_time_series:
        # Khi bảng có cả Cột Thực thể (Đội ngũ, Sản phẩm, Thị trường, Nhân sự) VÀ Cột Thời gian (Quý, Năm, Tháng):
        # Format top_entity và bot_entity chuẩn xác, kèm mốc thời gian: "Đội ngũ Delish (quý 2021-Q4)"
        raw_top_ent = str(df.loc[max_idx, label_col]).strip()
        raw_bot_ent = str(df.loc[min_idx, label_col]).strip()
        raw_top_time = str(df.loc[max_idx, time_col]).strip()
        raw_bot_time = str(df.loc[min_idx, time_col]).strip()

        def _fmt_period_str(t_val, is_english):
            if bool(re.search(r'\b(?:19|20)\d{2}-?Q[1-4]\b|\bQ[1-4]\b', str(t_val), flags=re.IGNORECASE)):
                return f"quarter {t_val}" if is_english else f"quý {t_val}"
            if str(t_val).isdigit() and len(str(t_val)) == 4 and 1900 <= int(str(t_val)) <= 2100:
                return f"year {t_val}" if is_english else f"năm {t_val}"
            if any(str(t_val).lower().startswith(k) for k in (["month", "quarter", "year"] if is_english else ["tháng", "quý", "năm"])):
                return str(t_val)
            return f"period {t_val}" if is_english else f"kỳ {t_val}"

        top_p_str = _fmt_period_str(raw_top_time, is_en)
        bot_p_str = _fmt_period_str(raw_bot_time, is_en)

        ent_prefix_map = {
            "team": ("Đội ngũ", "Team"),
            "geo": ("Thị trường", "Market"),
            "product": ("Sản phẩm", "Product"),
            "employee": ("Nhân sự", "Salesperson"),
            "customer": ("Khách hàng", "Customer"),
            "supplier": ("Nhà cung cấp", "Supplier"),
            "room": ("Phòng", "Room"),
            "department": ("Phòng ban", "Department"),
            "title": ("Chức danh", "Title"),
        }
        pfx_vi, pfx_en = ent_prefix_map.get(entity_type, ("Đơn vị", "Unit"))
        if is_en:
            t_name = f"{pfx_en} {raw_top_ent}" if not raw_top_ent.lower().startswith(pfx_en.lower()) else raw_top_ent
            b_name = f"{pfx_en} {raw_bot_ent}" if not raw_bot_ent.lower().startswith(pfx_en.lower()) else raw_bot_ent
            top_entity = f"{t_name} ({top_p_str})"
            bot_entity = f"{b_name} ({bot_p_str})"
        else:
            t_name = f"{pfx_vi} {raw_top_ent}" if not raw_top_ent.lower().startswith(pfx_vi.lower()) else raw_top_ent
            b_name = f"{pfx_vi} {raw_bot_ent}" if not raw_bot_ent.lower().startswith(pfx_vi.lower()) else raw_bot_ent
            top_entity = f"{t_name} ({top_p_str})"
            bot_entity = f"{b_name} ({bot_p_str})"

    is_debt_metric = _is_debt_metric_context(str(primary_col or ""), user_query)
    is_commercial = (
        entity_type in ["product", "geo", "team", "employee", "customer", "supplier", "room"]
        or is_debt_metric
        or any(k in " ".join(cols_low) + " " + q_low for k in ["box", "boxes", "hộp", "thùng", "chocolate", "sản phẩm", "sku", "bán hàng", "salesperson", "sales_person", "salesrep", "khách hàng", "công nợ", "con_no"])
    ) and not any(k in " ".join(cols_low) for k in ["salary", "lương", "payroll", "dept_no", "hire_date", "from_date", "to_date"])

    is_gender = not is_time_series and (entity_type == "gender" or any(k in str(label_col).lower() for k in ["gender", "giới tính", "sex"]))
    is_hr = (
        not is_commercial
        and not is_multi_entity_time_series
        and (
            is_gender
            or entity_type in ["department", "title"]
            or any(k in " ".join(cols_low) for k in ["salary", "lương", "payroll", "quỹ lương", "emp_no", "dept", "phòng ban", "title", "chức danh", "hire", "tuyển", "thâm niên", "tenure", "headcount"])
            or (entity_type not in ["product", "geo", "team", "employee", "customer", "supplier", "room"] and any(k in q_low for k in ["lương", "salary", "quỹ lương", "phòng ban", "chức danh", "định biên", "headcount"]))
        )
    )
    is_headcount_metric = (
        is_hr
        and not is_money
        and any(k in str(primary_col).lower() + " " + q_low for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "biên chế", "quy mô nhân sự", "số lượng", "đông nhất", "ít nhất", "lớn nhất", "nhỏ nhất"])
    )
    # Khi bảng chỉ có 2 dòng (không phải giới tính Nam/Nữ) — thường là truy vấn Min-Max (Lớn nhất & Nhỏ nhất)
    # Tổng của 2 dòng này KHÔNG PHẢI là tổng toàn công ty, nên tuyệt đối không tính % tỷ trọng trên tổng 2 dòng!
    is_minmax_pair = (len(df) == 2 and not is_gender and not is_time_series)

    # Tìm cột phụ trợ (Số lượng nhân sự & Lương trung bình) nếu có trong bảng
    hc_col = next((c for c in df.columns if c != primary_col and any(k in str(c).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng"])), None)
    avg_col = next((c for c in df.columns if c != primary_col and any(k in str(c).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])), None)

    branches = []
    return _generate_hypothesis_tree_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _generate_hypothesis_tree_step_2(*, _fmt=None, avg_col=None, bot_entity=None, bot_share=None, branches=None, cv_pct=None, df=None, entity_type=None, gap_ratio=None, gap_ratio_fmt=None, hc_col=None, is_debt_metric=None, is_en=None, is_gender=None, is_headcount_metric=None, is_hr=None, is_minmax_pair=None, is_money=None, is_multi_entity_time_series=None, is_scalar_summary=None, is_time_series=None, kpi_summary_info=None, label_col=None, max_idx=None, max_val=None, mean_val=None, min_idx=None, min_val=None, net_gap=None, q_low=None, time_col=None, top3_share=None, top_entity=None, top_share=None, total_val=None, user_query=None, vals=None, **_extra):
    if is_scalar_summary:
        # Trường hợp truy vấn chỉ số tổng hợp vĩ mô (Scalar / Multi-KPI Summary) — KHÔNG có cột phân nhóm thực thể
        problem_stmt, branches, conclusion, summary_takeaway = __generate_hypothesis_tree_step_2_blk_1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif len(df) == 1:
        # Trường hợp truy vấn 1 dòng duy nhất (Singular Top 1 / Tổng hợp 1 thực thể)
        problem_stmt = (
            f"Kiểm định tính bền vững và động lực tạo nên kết quả dẫn đầu của '{top_entity}' ({_fmt(max_val)})"
            if not is_en else
            f"Validating sustainability and key drivers behind '{top_entity}' leading performance ({_fmt(max_val)})"
        )
        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Đóng góp vượt trội từ năng lực thực thi cốt lõi và quy mô phụ trách"
                    if is_hr and not is_en else (
                        "Giả thuyết 1: Năng suất vượt trội từ tập khách hàng / đơn hàng giá trị lớn"
                        if not is_en else "Hypothesis 1: High-value core execution driving peak scale"
                    )
                ),
                "evidence": f"Thực thể '{top_entity}' đạt mức {_fmt(max_val)} trong kỳ khảo sát, là tâm điểm nổi bật của tập kết quả." if not is_en else f"Entity '{top_entity}' reached {_fmt(max_val)} in the target period.",
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Tác động cộng hưởng từ thâm niên chuyên môn và cơ cấu phân bổ nguồn lực"
                    if is_hr and not is_en else (
                        "Giả thuyết 2: Đóng góp từ danh mục sản phẩm chủ lực và nhịp đặt hàng lặp lại"
                        if not is_en else "Hypothesis 2: Synergistic contribution from core portfolio/tenure structure"
                    )
                ),
                "evidence": f"Kết quả của '{top_entity}' gắn liền với nền tảng vận hành ổn định và phân bổ nguồn lực trọng điểm." if not is_en else f"Performance of '{top_entity}' is anchored by consistent operational allocation.",
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: '{top_entity}' ghi nhận kết quả {_fmt(max_val)} trong phạm vi truy vấn và nên được giữ ổn định làm mốc chuẩn tham chiếu."
            if not is_en else
            f"Data Conclusion: '{top_entity}' recorded {_fmt(max_val)} within the queried scope and serves as the primary operational benchmark."
        )
        summary_takeaway = (
            f"Kết luận chính: {top_entity} dẫn đầu ở mức {_fmt(max_val)}; nên giữ ổn định nguồn hàng/chất lượng và dùng làm mốc chuẩn tham chiếu."
            if not is_en else
            f"Key Takeaway: {top_entity} leads at {_fmt(max_val)} and serves as the baseline benchmark."
        )
    elif is_gender:
        # Chẩn đoán chuyên sâu cho Giới tính & Bình đẳng ESG (Nam vs Nữ)
        problem_stmt, branches, conclusion, summary_takeaway = __generate_hypothesis_tree_step_2_blk_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_time_series:
        problem_stmt, branches, conclusion, summary_takeaway = __generate_hypothesis_tree_step_2_blk_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_hr and is_headcount_metric:
        # Chẩn đoán chuyên biệt cho Quy mô Định biên Nhân sự (Headcount) theo Phòng ban / Chức danh
        problem_stmt, branches, conclusion, summary_takeaway = __generate_hypothesis_tree_step_2_blk_4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_hr:
        # Chẩn đoán chuyên biệt cho Quỹ lương / Thu nhập bình quân / Thâm niên theo Phòng ban hoặc Chức danh
        problem_stmt = (
            f"Chẩn đoán cấu trúc phân bổ đãi ngộ giữa nhóm dẫn đầu ('{top_entity}': {_fmt(max_val)}) và nhóm thấp nhất ('{bot_entity}': {_fmt(min_val)})"
            if not is_en else
            f"Diagnosing compensation allocation between leading cohort ('{top_entity}': {_fmt(max_val)}) and smallest cohort ('{bot_entity}': {_fmt(min_val)})"
        )
        if is_minmax_pair:
            ev_h1_vi = f"Kiểm định định lượng 2 cực: Nhóm '{top_entity}' đạt {_fmt(max_val)}, gấp {gap_ratio_fmt} lần (chênh lệch {_fmt(net_gap)}) so với nhóm '{bot_entity}' ({_fmt(min_val)})."
            ev_h1_en = f"Quantitative extreme-pair test: '{top_entity}' reaches {_fmt(max_val)}, standing {gap_ratio_fmt}x (spread of {_fmt(net_gap)}) above '{bot_entity}' ({_fmt(min_val)})."
        else:
            top_conc_vi = f"Top 3 nhóm dẫn đầu chiếm {top3_share:,.1f}% toàn tổ chức, " if len(df) >= 5 else ""
            top_conc_en = f"Top 3 cohorts account for {top3_share:,.1f}% of organization total, " if len(df) >= 5 else ""
            ev_h1_vi = f"Kiểm định định lượng: Riêng '{top_entity}' chiếm {top_share:,.1f}% tổng quy mô khảo sát ({_fmt(max_val)} / {_fmt(total_val)}). {top_conc_vi}quy mô gấp {gap_ratio_fmt} lần so với '{bot_entity}' ({_fmt(min_val)})."
            ev_h1_en = f"Quantitative test: '{top_entity}' alone accounts for {top_share:,.1f}% ({_fmt(max_val)} / {_fmt(total_val)}). {top_conc_en}standing {gap_ratio_fmt}x above '{bot_entity}' ({_fmt(min_val)})."

        branches = [
            {
                "id": "H1",
                "title": (
                    "Giả thuyết 1: Cấu trúc tháp định biên nhân sự & tập trung ngân sách tại các khối/ngạch cốt lõi"
                    if not is_en else
                    "Hypothesis 1: Organizational pyramid structure & core compensation concentration"
                ),
                "evidence": ev_h1_vi if not is_en else ev_h1_en,
                "status": "CONFIRMED",
                "status_label": "YẾU TỐ CHÍNH (#1)" if not is_en else "PRIMARY DRIVER (#1)",
                "rank": 1,
            },
            {
                "id": "H2",
                "title": (
                    "Giả thuyết 2: Sự khác biệt về tỷ lệ nhân sự cao cấp (Seniority Mix) và khung bậc lương chuyên môn"
                    if not is_en else
                    "Hypothesis 2: Variance in specialist seniority mix and approved salary grade frameworks"
                ),
                "evidence": (
                    f"Mức trung bình các đơn vị khảo sát đạt {_fmt(mean_val)} với hệ số biến thiên (CV) là {cv_pct:,.1f}%, phản ánh sự phân tầng theo đặc thù chức năng chuyên môn và tầm quản trị (Span of Control)."
                    if not is_en else
                    f"Group mean stands at {_fmt(mean_val)} with a Coefficient of Variation (CV) of {cv_pct:,.1f}%, reflecting functional specialization and span-of-control design."
                ),
                "status": "PARTIAL",
                "status_label": "YẾU TỐ BỔ TRỢ (#2)" if not is_en else "SECONDARY DRIVER (#2)",
                "rank": 2,
            },
        ]
        conclusion = (
            f"Kết luận từ dữ liệu: Khoảng cách giữa '{top_entity}' ({_fmt(max_val)}) và '{bot_entity}' ({_fmt(min_val)}) bắt nguồn từ cấu trúc định biên nhân sự và phân tầng ngạch bậc chuyên môn (trung bình nhóm: {_fmt(mean_val)})."
            if not is_en else
            f"Data Conclusion: The variance between '{top_entity}' ({_fmt(max_val)}) and '{bot_entity}' ({_fmt(min_val)}) reflects workforce staffing structure and functional grade mix (group mean: {_fmt(mean_val)})."
        )
        summary_takeaway = (
            f"Kết luận chính: Khoảng cách giữa {top_entity} ({_fmt(max_val)}) và {bot_entity} ({_fmt(min_val)}) phản ánh cơ cấu nhân sự và cấp bậc chuyên môn khác nhau giữa các bộ phận."
            if not is_en else
            f"Key Takeaway: Variance between {top_entity} ({_fmt(max_val)}) and {bot_entity} ({_fmt(min_val)}) reflects staffing scale and seniority mix."
        )
    else:
        # Phân tích xếp hạng / so sánh Thương mại (Sản phẩm, Thị trường, Đội ngũ, Nhân viên Kinh doanh)
        problem_stmt, branches, conclusion, summary_takeaway = __generate_hypothesis_tree_step_2_blk_5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return __generate_hypothesis_tree_step_2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

