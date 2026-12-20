from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def ensure_efficiency_columns_if_requested(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Tự động tính thêm các cột hiệu quả (AvgOrderValue, RevenuePerBox) nếu người dùng hỏi về hiệu quả bán hàng
    nhưng kết quả DataFrame chỉ mới có các cột tổng (TotalSales, TotalProductsSold, TotalBoxesSold)."""
    if df is None or df.empty:
        return df

    uq_low = (user_query or "").lower()
    is_efficiency = any(k in uq_low for k in [
        "hiệu quả", "efficiency", "effectiveness", "năng suất", 
        "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình mỗi đơn", 
        "trung bình mỗi hộp", "order value", "per box", "profit per box", "performance",
        "lợi nhuận", "profit", "margin", "tỷ suất", "tỉ suất", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"
    ])
    if not is_efficiency:
        return df

    cols_low = {str(c).lower(): c for c in df.columns}
    has_avg_col = any(
        (any(k in c for k in ["avg", "ordervalue", "profit", "margin", "trung bình", "revenueperbox"]) 
         or (any(k in c for k in ["perbox", "per_box"]) and not any(k in c for k in ["cost", "giá vốn", "gia_von"])))
        for c in cols_low.keys()
    )
    if has_avg_col:
        return df

    # Tìm cột sales/doanh thu
    sales_col = None
    for k in ["totalsales", "amount", "sales", "doanh_thu", "doanh_so"]:
        if k in cols_low:
            sales_col = cols_low[k]
            break

    # Tìm cột số lượng giao dịch / đơn hàng / sản phẩm
    count_col = None
    for k in ["totalproductssold", "totalorders", "orders", "count", "soluong"]:
        if k in cols_low:
            count_col = cols_low[k]
            break

    # Tìm cột số lượng thùng / hộp
    boxes_col = None
    for k in ["totalboxessold", "totalboxes", "boxes", "thung", "hop"]:
        if k in cols_low:
            boxes_col = cols_low[k]
            break

    # Tìm cột giá vốn / cost_per_box
    cost_col = None
    for k in ["cost_per_box", "costperbox", "cost"]:
        if k in cols_low:
            cost_col = cols_low[k]
            break

    df_mod = df.copy()
    added = False

    if sales_col and boxes_col and cost_col:
        try:
            s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
            b_val = pd.to_numeric(df_mod[boxes_col], errors="coerce")
            c_val = pd.to_numeric(df_mod[cost_col], errors="coerce")
            profit_val = s_val - b_val * c_val
            df_mod["ProfitMargin"] = ((profit_val * 100.0) / s_val.replace(0, pd.NA)).round(2).fillna(0.0)
            df_mod["ProfitPerBox"] = (profit_val / b_val.replace(0, pd.NA)).round(2).fillna(0.0)
            added = True
            if any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]):
                df_mod = df_mod.sort_values(by="ProfitMargin", ascending=False).reset_index(drop=True)
            elif any(k in uq_low for k in ["lợi nhuận", "profit"]):
                df_mod = df_mod.sort_values(by="ProfitPerBox", ascending=False).reset_index(drop=True)
        except Exception:
            pass

    if not added:
        if sales_col and count_col:
            try:
                s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
                c_val = pd.to_numeric(df_mod[count_col], errors="coerce")
                df_mod["AvgOrderValue"] = (s_val / c_val.replace(0, pd.NA)).round(2).fillna(0.0)
                added = True
            except Exception:
                pass

        if sales_col and boxes_col:
            try:
                s_val = pd.to_numeric(df_mod[sales_col], errors="coerce")
                b_val = pd.to_numeric(df_mod[boxes_col], errors="coerce")
                df_mod["RevenuePerBox"] = (s_val / b_val.replace(0, pd.NA)).round(2).fillna(0.0)
                added = True
            except Exception:
                pass

    if added:
        dim_cols = [c for c in df.columns if c not in (sales_col, count_col, boxes_col, cost_col)]
        first_dim = dim_cols[0] if dim_cols else df.columns[0]
        eff_new = [c for c in ["ProfitMargin", "ProfitPerBox", "AvgOrderValue", "RevenuePerBox"] if c in df_mod.columns]
        other_cols = [c for c in df_mod.columns if c not in eff_new and c != first_dim]
        df_mod = df_mod[[first_dim] + eff_new + other_cols]

    return df_mod


def unify_year_month_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Nếu dataframe chứa riêng biệt 2 cột Year (1900-2100) và Month (1-12),
    tự động hợp nhất thành cột Month chuẩn 'YYYY-MM' để biểu đồ trực quan hóa liền mạch theo thời gian."""
    if df is None or df.empty or len(df.columns) < 2:
        return df

    year_col = None
    month_col = None
    for c in df.columns:
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["year", "nam"]) and not any(k in c_low for k in ["of_service", "service", "experience", "thâm_niên", "kinh_nghiệm"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1900 and vals.max() <= 2100:
                year_col = c
        elif any(k in c_low for k in ["month", "thang", "tháng"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1 and vals.max() <= 12:
                month_col = c

    if year_col and month_col:
        df_copy = df.copy()
        y_series = pd.to_numeric(df_copy[year_col], errors="coerce").fillna(0).astype(int).astype(str)
        m_series = pd.to_numeric(df_copy[month_col], errors="coerce").fillna(0).astype(int).astype(str).str.zfill(2)
        df_copy["Month"] = y_series + "-" + m_series
        drop_cols = [c for c in [month_col, year_col] if c != "Month"]
        if drop_cols:
            df_copy = df_copy.drop(columns=drop_cols)
        return df_copy

    return df


def has_time_dimension(df: pd.DataFrame) -> bool:
    """Kiểm tra dataframe có chiều thời gian không."""
    return find_time_column(df) is not None


def get_axis_columns(df: pd.DataFrame):
    """Phân loại cột:
    - measure_cols: cột số đo lường (đã loại bỏ ID và các cột năm lịch sử/to_date)
    - cat_cols: cột danh mục/text
    - time_col: cột thời gian
    """
    time_col = find_time_column(df)
    all_num_cols = df.select_dtypes(include="number").columns.tolist()
    
    # Loại bỏ ID-like và các cột biểu diễn năm thuần túy (e.g. HireYear, Year, Nam, hoặc cột có toàn giá trị 9999)
    # cũng như cột Month dạng số (1-12)
    measure_cols = []
    for c in all_num_cols:
        if is_id_like(c):
            continue
        c_low = str(c).strip().lower()
        # Loại bỏ các cột năm lịch sử (HireYear, Year, Năm) nhưng TUYỆT ĐỐI không loại bỏ cột Lương/Giới tính Nam (Male salary)
        is_year_col = (
            any(k in c_low for k in ["year", "hireyear", "năm"])
            or (c_low == "nam" or c_low.startswith("nam_") or c_low.endswith("_nam"))
        ) and not any(k in c_low for k in ["of_service", "service", "experience", "thâm_niên", "kinh_nghiệm", "thâm niên", "lương", "salary", "wage", "pay", "avg", "tb", "male", "thu nhập", "$"])
        if is_year_col:
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and ((vals.min() >= 1900 and vals.max() <= 2100) or (vals == 9999).all()):
                continue
        if any(k in c_low for k in ["month", "thang", "tháng"]):
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals.empty and vals.min() >= 1 and vals.max() <= 12:
                continue
        measure_cols.append(c)

    cat_cols = [c for c in df.columns if c not in measure_cols and c != time_col]

    if time_col in measure_cols:
        measure_cols.remove(time_col)
    return measure_cols, cat_cols, time_col


def get_row_identity_column(df: pd.DataFrame):
    """Tìm cột ID có số giá trị duy nhất bằng đúng số dòng của kết quả (mỗi dòng là 1 thực thể)."""
    for c in df.columns:
        if is_id_like(c):
            try:
                if df[c].nunique(dropna=True) == len(df):
                    return c
            except Exception:
                continue
    return None


_METRIC_COL_EXCLUSION_KEYWORDS = [
    "count", "total", "sum", "avg", "average", "mean", "median", "min", "max",
    "pct", "percent", "percentage", "rate", "ratio", "share", "số lượng", "so_luong",
    "slng", "tổng", "tong_", "trung bình", "trung_binh", "bình quân", "tỷ lệ", "tỉ lệ",
    "tỷ trọng", "tỉ trọng", "quỹ lương", "payroll", "salary", "lương", "doanh thu",
    "doanh số", "revenue", "amount", "boxes", "sản lượng", "headcount", "chênh lệch",
    "spread", "diff", "surplus", "deficit"
]


_STATUS_OR_EVAL_COL_KEYWORDS = [
    "evaluation", "đánh giá", "danh_gia", "periodstatus", "period_status",
    "trạng thái thời điểm", "performancestatus", "performance_status",
    "phân loại biến động", "trạng thái ra mắt", "launch_status",
    "nhóm xếp hạng", "nhom_xep_hang", "rankgroup", "rank_group",
    "isgrowth", "is_growth", "nhận xét", "nhan_xet", "ghi chú", "ghi_chu",
    "remark", "cảnh báo", "alert"
]


def _is_status_or_eval_column(df: pd.DataFrame, col_name: str) -> bool:
    """Kiểm tra xem một cột có phải là cột nhãn đánh giá/trạng thái phụ trợ (Evaluation, PeriodStatus, Nhóm Xếp Hạng...) hay không.
    Cột đánh giá phụ trợ KHÔNG ĐƯỢC phép cướp quyền làm trục X / cột định danh chính khi bảng đã có cột Thời gian (Year/Month/Quarter) hoặc cột Thực thể.
    """
    c_low = str(col_name).strip().lower()
    if any(k in c_low for k in _STATUS_OR_EVAL_COL_KEYWORDS):
        return True
    if c_low in ("status", "trạng thái", "trang_thai", "note", "notes"):
        return True
    if df is not None and col_name in df.columns and len(df) >= 3:
        try:
            vals_str = " ".join(df[col_name].dropna().astype(str).unique()[:10]).lower()
            if any(m in vals_str for m in ["🏆", "📉", "bình thường", "mức lương tb cao nhất", "mức lương tb thấp nhất", "cao nhất (peak)", "thấp nhất (valley)"]):
                return True
        except Exception:
            pass
    return False


def _is_metric_or_numeric_column(df: pd.DataFrame, col_name: str) -> bool:
    """Kiểm tra xem một cột có phải là cột số liệu đo lường (numeric / count / sum / avg / salary) hay không.
    Cột số liệu đo lường TUYỆT ĐỐI KHÔNG BAO GIỜ được chọn làm cột tên thực thể (name_col / label_col).
    """
    c_low = str(col_name).strip().lower()
    if any(k in c_low for k in _METRIC_COL_EXCLUSION_KEYWORDS):
        return True
    if df is not None and col_name in df.columns:
        if pd.api.types.is_numeric_dtype(df[col_name]):
            return True
    return False


def get_best_name_column(df: pd.DataFrame, exclude_cols: list = None):
    """Tìm cột tên người/sản phẩm/danh mục/giới tính để làm nhãn hiển thị trực quan.
    Tuyệt đối loại trừ mọi cột kiểu số (numeric), cột thống kê (EmployeeCount, Số Lượng Nhân Sự, TotalPayroll...)
    và các cột đánh giá/trạng thái phụ trợ (Evaluation, PeriodStatus...).
    """
    if df is None or df.empty:
        return None
    exclude = set(exclude_cols or [])
    # Ưu tiên 1: Các cột danh mục / chuỗi khớp NAME_LIKE_REGEX (không phải cột số, không phải cột đánh giá phụ trợ, không phải group/nhóm)
    for c in df.columns:
        c_low = str(c).lower()
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
            and not any(k in c_low for k in ["group", "nhóm", "khối"])
            and NAME_LIKE_REGEX.search(str(c))
        ):
            return c
    # Ưu tiên 2: Các cột danh mục khớp NAME_LIKE_REGEX (kể cả có chữ group/nhóm nhưng không phải cột số hay cột đánh giá phụ trợ)
    for c in df.columns:
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
            and NAME_LIKE_REGEX.search(str(c))
        ):
            return c
    # Ưu tiên 3: Bất kỳ cột text/categorical nào không phải ID, không phải cột số và không phải cột đánh giá phụ trợ
    for c in df.columns:
        if (
            c not in exclude
            and not _is_metric_or_numeric_column(df, c)
            and not _is_status_or_eval_column(df, c)
            and not is_id_like(c)
        ):
            return c
    # Ưu tiên 4: Nếu bảng là chuỗi thời gian (có cột Year/Month/Quarter kể cả dạng số nguyên 1985..2002), chọn cột thời gian trước khi rơi về cột Evaluation
    t_col = find_time_column(df)
    if t_col and t_col not in exclude:
        return t_col
    # Ưu tiên 5: Fallback cuối cùng nếu bảng chỉ có cột trạng thái
    for c in df.columns:
        if c not in exclude and not _is_metric_or_numeric_column(df, c) and not is_id_like(c):
            return c
    return None

