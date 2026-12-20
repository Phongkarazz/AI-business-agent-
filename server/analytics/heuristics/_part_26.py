from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def extract_selectable_units(df: pd.DataFrame, user_query: str = "", is_en: bool = False) -> dict:
    """Trích xuất danh sách các Đơn vị / Vùng / Team / Ngành hàng / Phòng ban cụ thể từ DataFrame
    để Quản lý Cấp trung (Regional Manager, Team Lead, Category Manager, Department Head)
    có thể Narrow-Down chọn đúng đơn vị mình phụ trách và nhận Benchmark + Action Plan riêng.
    """
    if df is None or df.empty or len(df) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    df = normalize_diagnostic_dataframe(df, user_query=user_query)
    if df is None or df.empty or len(df) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    q_low = (user_query or "").lower()
    primary_col, label_col = select_primary_insight_columns(df, user_query=user_query)
    time_col = find_time_column(df)

    if not primary_col:
        num_cols = [c for c in df.select_dtypes(include="number").columns if not is_id_like(c)]
        primary_col = num_cols[0] if num_cols else None
    if not primary_col:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": "general"}

    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=label_col)

    unit_col = None
    if label_col and label_col in df.columns and label_col != time_col:
        unit_col = label_col
    elif time_col and time_col in df.columns:
        unit_col = time_col
        if entity_type not in ["team", "geo", "product", "employee", "department", "title", "gender"]:
            entity_type = "time_series"
    else:
        non_num = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and not _is_metric_or_numeric_column(df, c)]
        unit_col = non_num[0] if non_num else None

    if not unit_col or unit_col not in df.columns:
        return {"has_units": False, "unit_options": [], "unit_col": None, "entity_type": entity_type}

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

    work_df = df[[unit_col, primary_col]].copy()
    work_df[primary_col] = pd.to_numeric(work_df[primary_col], errors="coerce")
    work_df = work_df.dropna(subset=[unit_col, primary_col])
    if work_df.empty:
        return {"has_units": False, "unit_options": [], "unit_col": unit_col, "entity_type": entity_type}

    work_df["_clean_unit"] = work_df[unit_col].astype(str).str.strip()
    valid_mask = ~work_df["_clean_unit"].str.lower().isin(["", "nan", "none", "null", "(chưa xác định)", "(unassigned)", "chưa phân nhóm", "unassigned"])
    if valid_mask.sum() >= 2:
        work_df = work_df[valid_mask]

    if is_avg_or_rate:
        grouped = work_df.groupby("_clean_unit", as_index=False)[primary_col].mean()
    else:
        grouped = work_df.groupby("_clean_unit", as_index=False)[primary_col].sum()

    if len(grouped) < 2:
        return {"has_units": False, "unit_options": [], "unit_col": unit_col, "entity_type": entity_type}

    grouped = grouped.sort_values(primary_col, ascending=False).reset_index(drop=True)
    # Limit to top 30 selectable units to keep UI dropdown snappy
    if len(grouped) > 30:
        grouped = pd.concat([grouped.head(20), grouped.tail(10)]).drop_duplicates(subset=["_clean_unit"]).reset_index(drop=True)

    total_val = float(grouped[primary_col].sum())
    mean_val = float(grouped[primary_col].mean())
    n_units = len(grouped)
    lang_code = "en" if is_en else "vi"

    selector_map_vi = {
        "geo": "Chọn khu vực / thị trường:",
        "team": "Chọn nhóm / kênh bán hàng:",
        "product": "Chọn mặt hàng / sản phẩm:",
        "employee": "Chọn nhân sự cụ thể:",
        "customer": "Chọn khách hàng:",
        "supplier": "Chọn nhà cung cấp:",
        "room": "Chọn phòng:",
        "department": "Chọn phòng ban / bộ phận:",
        "title": "Chọn nhóm chức danh:",
        "gender": "Chọn nhóm đối tượng:",
        "time_series": "Chọn kỳ thời gian:",
    }
    selector_map_en = {
        "geo": "Select Assigned Region / Market (Regional Manager / Country Lead):",
        "team": "Select Assigned Sales Squad (Team Lead / Sales Manager):",
        "product": "Select Assigned Category / SKU (Category Manager / KAM):",
        "employee": "Select Sales Rep for 1-on-1 Coaching (Sales Team Lead):",
        "customer": "Select Customer Account:",
        "supplier": "Select Supplier Account:",
        "room": "Select Room:",
        "department": "Select Assigned Department / Division (Department Head / HRBP):",
        "title": "Select Assigned Job Title Cohort (HRBP / C&B Lead):",
        "gender": "Select Workforce Cohort (HRBP / DEI Lead):",
        "time_series": "Select Specific Period for Operational Pacing:",
    }
    col_disp_vi = humanize_name_vi(unit_col) if unit_col else "Đơn Vị / Vùng"
    col_disp_en = humanize_name_en(unit_col) if unit_col else "Assigned Unit / Region"
    selector_label = (selector_map_en if is_en else selector_map_vi).get(
        entity_type,
        f"Select Assigned {col_disp_en} (Operational Lead):" if is_en else f"Chọn {col_disp_vi} cụ thể:"
    )

    unit_noun_vi = {
        "employee": "nhân sự",
        "product": "mặt hàng",
        "geo": "khu vực",
        "team": "nhóm / kênh bán",
        "customer": "khách hàng",
        "supplier": "nhà cung cấp",
        "room": "phòng",
        "department": "phòng ban",
        "title": "nhóm chức danh",
        "gender": "nhóm đối tượng",
        "time_series": "kỳ",
    }.get(entity_type, "đơn vị")
    unit_noun_en = {
        "employee": "Salespeople",
        "product": "Products",
        "geo": "Markets",
        "team": "Teams",
        "customer": "Customers",
        "supplier": "Suppliers",
        "room": "Rooms",
        "department": "Departments",
        "title": "Job Titles",
        "gender": "Gender Cohorts",
        "time_series": "Periods",
    }.get(entity_type, "Units")

    all_label = (
        f"All {n_units} {unit_noun_en} Overview (Benchmark Leader #1 vs. Bottom Unit)"
        if is_en else
        f"Tổng quan toàn bộ {n_units} {unit_noun_vi}"
    )

    unit_options = []
    for idx, row in grouped.iterrows():
        raw_u = str(row["_clean_unit"])
        disp_u = format_entity_label(raw_u, col_name=unit_col, lang=lang_code)
        val_u = float(row[primary_col])
        rank_u = idx + 1
        vs_mean_pct = ((val_u - mean_val) / abs(mean_val) * 100.0) if mean_val != 0 else 0.0
        share_pct = (val_u / total_val * 100.0) if total_val > 0 else 0.0

        if rank_u == 1:
            status_tag = "#1 Leader" if is_en else "Dẫn đầu #1"
        elif rank_u == n_units:
            status_tag = f"#{rank_u}/{n_units} Priority" if is_en else f"Hạng #{rank_u}/{n_units} • Cần cải thiện"
        elif val_u >= mean_val:
            status_tag = f"#{rank_u}/{n_units} ({vs_mean_pct:+.1f}% vs Mean)" if is_en else f"Hạng #{rank_u}/{n_units} ({vs_mean_pct:+.1f}% so với TB)"
        else:
            status_tag = f"#{rank_u}/{n_units} ({vs_mean_pct:+.1f}% vs Mean)" if is_en else f"Hạng #{rank_u}/{n_units} ({vs_mean_pct:+.1f}% so với TB)"

        display_str = f"{disp_u} — {_fmt(val_u)} [{status_tag}]"
        unit_options.append({
            "value": raw_u,
            "clean_name": disp_u,
            "label": display_str,
            "display": display_str,
            "rank": rank_u,
            "total_units": n_units,
            "metric_val": val_u,
            "metric_fmt": _fmt(val_u),
            "vs_mean_pct": vs_mean_pct,
            "share_pct": share_pct,
        })

    # Mặc định gợi ý đơn vị cuối bảng (cần can thiệp nhất) hoặc đơn vị đầu bảng để Manager thấy ngay tính năng Narrow-down
    default_unit_val = unit_options[-1]["value"] if unit_options else None

    return {
        "has_units": True,
        "unit_col": unit_col,
        "primary_col": primary_col,
        "entity_type": entity_type,
        "selector_label": selector_label,
        "all_option_label": all_label,
        "unit_options": unit_options,
        "default_unit": default_unit_val,
        "mean_val": mean_val,
        "mean_val_fmt": _fmt(mean_val),
        "total_val": total_val,
        "total_val_fmt": _fmt(total_val),
    }

