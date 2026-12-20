from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def ensure_full_four_quarters(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Tự động đảm bảo đủ 4 quý (từ Q1 đến Q4) khi người dùng truy vấn theo các quý trong năm.
    Nếu dữ liệu thực tế bị thiếu một số quý do quý đó chưa có dữ liệu bán hàng,
    tự động bù đắp các quý còn thiếu với giá trị 0 để biểu đồ và bảng hiển thị trọn vẹn 4 quý."""
    if df is None or df.empty:
        return df

    # 1. Tìm cột Quarter (hoặc quy)
    qtr_col = None
    for c in df.columns:
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["quarter", "quarteryear", "quy", "quý", "qtr"]):
            qtr_col = c
            break

    if not qtr_col:
        return df

    # Tìm cột Year nếu có
    year_col = None
    for c in df.columns:
        if c == qtr_col:
            continue
        c_low = str(c).strip().lower()
        if any(k in c_low for k in ["year", "nam"]) and not any(k in c_low for k in ["service", "tenure", "experience"]):
            vals_yr = pd.to_numeric(df[c], errors="coerce").dropna()
            if not vals_yr.empty and vals_yr.min() >= 1900 and vals_yr.max() <= 2100 and vals_yr.nunique() == 1:
                year_col = c
                break

    non_time_cols = [c for c in df.columns if c not in (qtr_col, year_col)]
    num_cols = df[non_time_cols].select_dtypes(include="number").columns.tolist()

    # Chỉ áp dụng khi là chuỗi thời gian đơn (không có cột phân loại thứ 2)
    if len(num_cols) != len(non_time_cols) or len(non_time_cols) == 0:
        return df

    q_low = (user_query or "").lower()
    is_qtr_query = any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "năm", "xu hướng"]) or not user_query
    if not is_qtr_query:
        return df

    # Trường hợp A: Cột Quarter là số nguyên 1..4
    vals_num = pd.to_numeric(df[qtr_col], errors="coerce")
    if vals_num.notna().all() and (vals_num >= 1).all() and (vals_num <= 4).all() and len(df) < 4:
        df_temp = df.copy()
        df_temp[qtr_col] = vals_num.astype(int)
        all_qtrs_df = pd.DataFrame({qtr_col: [1, 2, 3, 4]})
        merged_df = pd.merge(all_qtrs_df, df_temp, on=qtr_col, how="left")
        
        if year_col:
            fixed_year = int(pd.to_numeric(df[year_col], errors="coerce").dropna().iloc[0])
            merged_df[year_col] = merged_df[year_col].fillna(fixed_year).astype(int)

        for c in num_cols:
            merged_df[c] = merged_df[c].fillna(0)
            if pd.api.types.is_integer_dtype(df[c]):
                merged_df[c] = merged_df[c].astype(int)
        return merged_df[df.columns]

    # Trường hợp B: Cột Quarter là chuỗi 'YYYY-Q1'..'YYYY-Q4'
    sample_vals = df[qtr_col].astype(str).str.strip().tolist()
    yq_matches = [re.match(r"^(\d{4})[-_ ]?[Qq]([1-4])$", s) for s in sample_vals]
    if all(m is not None for m in yq_matches) and len(df) < 4:
        years = {m.group(1) for m in yq_matches}
        if len(years) == 1:
            yr = list(years)[0]
            all_yqs = [f"{yr}-Q{q}" for q in range(1, 5)]
            all_qtrs_df = pd.DataFrame({qtr_col: all_yqs})
            merged_df = pd.merge(all_qtrs_df, df, on=qtr_col, how="left")
            
            if year_col:
                merged_df[year_col] = merged_df[year_col].fillna(int(yr)).astype(int)

            for c in num_cols:
                merged_df[c] = merged_df[c].fillna(0)
                if pd.api.types.is_integer_dtype(df[c]):
                    merged_df[c] = merged_df[c].astype(int)
            return merged_df[df.columns]

    return df


def ensure_continuous_daily_series(
    df: pd.DataFrame,
    user_query: str = "",
    min_date: str | None = None,
    max_date: str | None = None,
) -> pd.DataFrame:
    """Bổ sung các ngày không phát sinh giao dịch (giá trị 0) cho chuỗi thời gian theo ngày,
    giúp biểu đồ xu hướng và mức trung bình theo ngày phản ánh đúng toàn bộ khoảng ngày hoạt động.
    """
    if df is None or df.empty or pd is None:
        return df

    import unicodedata as _ud

    def _ascii_low(text: str) -> str:
        s = _ud.normalize("NFD", str(text or "")).lower().replace("đ", "d")
        return re.sub(r"[\u0300-\u036f]", "", s)

    q_norm = _ascii_low(user_query or "")
    # Không điền ngày 0 cho câu hỏi tìm ngày đỉnh/đáy đơn lẻ hoặc Top N ngày
    if q_norm and any(
        re.search(p, q_norm)
        for p in (
            r"\b(?:ngay\s+nao|hom\s+nao|bua\s+nao)\b",
            r"\b(?:cao\s+nhat\s+va\s+thap\s+nhat|highest\s+and\s+lowest)\b",
            r"\btop\s*\d+\b",
        )
    ):
        return df

    if q_norm and not any(
        k in q_norm
        for k in (
            "theo tung ngay", "tung ngay", "theo ngay", "hang ngay", "qua cac ngay",
            "moi ngay", "xu huong", "bien dong", "daily", "per day", "by day", "trend",
        )
    ):
        return df

    def _parse_strict_date_series(series: pd.Series) -> pd.Series | None:
        if pd.api.types.is_datetime64_any_dtype(series):
            return series.dt.normalize()
        non_null = series.dropna().astype(str).str.strip()
        if non_null.empty:
            return None
        iso_ok = non_null.str.match(r"^\d{4}[-/]\d{2}[-/]\d{2}$").all()
        dmy_ok = non_null.str.match(r"^\d{1,2}/\d{1,2}/\d{4}$").all()
        if not (iso_ok or dmy_ok):
            return None
        parsed = pd.to_datetime(
            series.astype(str).str.strip(),
            format="%Y-%m-%d" if iso_ok else "%d/%m/%Y",
            errors="coerce",
        )
        if parsed.notna().all():
            return parsed.dt.normalize()
        parsed_mix = pd.to_datetime(series, dayfirst=bool(dmy_ok), errors="coerce")
        return parsed_mix.dt.normalize() if parsed_mix.notna().all() else None

    date_col = None
    parsed_dates = None
    for c in df.columns:
        c_ascii = _ascii_low(c)
        is_date_name = any(k in c_ascii for k in ("ngay", "date", "day")) and not any(
            bad in c_ascii for bad in ("birth", "sinh", "year", "month", "quarter")
        )
        cand_parsed = _parse_strict_date_series(df[c])
        if cand_parsed is not None and (is_date_name or len(df.columns) >= 2):
            date_col = c
            parsed_dates = cand_parsed
            if is_date_name:
                break

    if date_col is None or parsed_dates is None:
        return df

    non_time_cols = [c for c in df.columns if c != date_col]
    num_cols = df[non_time_cols].select_dtypes(include="number").columns.tolist()
    # Chỉ điền 0 cho bảng tổng hợp 1 chiều theo ngày (tránh đụng bảng liệt kê hóa đơn thô)
    if len(num_cols) != len(non_time_cols) or len(non_time_cols) == 0:
        return df
    if parsed_dates.nunique() != len(df):
        return df

    df_min = parsed_dates.min()
    df_max = parsed_dates.max()

    def _parse_bound(val: str | None) -> pd.Timestamp | None:
        if not val or not str(val).strip():
            return None
        try:
            ts = pd.to_datetime(str(val).strip()[:10], errors="coerce")
            return ts.normalize() if pd.notna(ts) else None
        except Exception:
            return None

    b_min = _parse_bound(min_date)
    b_max = _parse_bound(max_date)
    start_dt = min(df_min, b_min) if b_min is not None else df_min
    end_dt = max(df_max, b_max) if b_max is not None else df_max

    if start_dt >= end_dt or (end_dt - start_dt).days > 366:
        return df

    expected_days = (end_dt - start_dt).days + 1
    if len(df) >= expected_days:
        return df

    all_dates_iso = [d.strftime("%Y-%m-%d") for d in pd.date_range(start_dt, end_dt, freq="D")]
    work = df.copy()
    work["_iso_date_key"] = parsed_dates.dt.strftime("%Y-%m-%d")
    int_cols = [c for c in num_cols if pd.api.types.is_integer_dtype(work[c])]

    spine = pd.DataFrame({"_iso_date_key": all_dates_iso})
    merged = pd.merge(spine, work, on="_iso_date_key", how="left")
    merged[date_col] = merged["_iso_date_key"]
    merged = merged.drop(columns=["_iso_date_key"])

    for c in num_cols:
        merged[c] = merged[c].fillna(0)
        if c in int_cols:
            merged[c] = merged[c].astype(int)

    return merged[df.columns]


def ensure_ratio_column_if_requested(df: pd.DataFrame, user_query: str = "") -> pd.DataFrame:
    """Đảm bảo kết quả DataFrame luôn có cột tỷ lệ / phần trăm khi người dùng yêu cầu bài toán tỷ lệ, tỷ trọng, cơ cấu.
    Nếu SQL chỉ trả về các số đo tuyệt đối (TotalSales, Headcount...), hàm này tự động bổ sung cột Tỷ lệ (%) chuẩn xác."""
    if df is None or df.empty or len(df) <= 1:
        return df

    q_low = (user_query or "").lower()
    # Không tự động chèn cột Tỷ Lệ Đóng Góp (%) nếu "tỷ lệ" trong câu hỏi là tỷ lệ tăng trưởng / cải thiện / biến động / thay đổi
    non_share_rate_phrases = [
        "tỷ lệ tăng trưởng", "tỉ lệ tăng trưởng", "tỷ lệ cải thiện", "tỉ lệ cải thiện",
        "tỷ lệ biến động", "tỉ lệ biến động", "tỷ lệ thay đổi", "tỉ lệ thay đổi",
        "tỷ lệ chênh lệch", "tỉ lệ chênh lệch", "tỷ lệ thăng chức", "tỉ lệ thăng chức",
        "tỷ lệ nghỉ việc", "tỉ lệ nghỉ việc", "tỷ lệ nén lương", "tỉ lệ nén lương",
        "liên tiếp", "liên tục", "6 tháng đầu", "6 tháng cuối"
    ]
    if any(p in q_low for p in non_share_rate_phrases) and not any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "đóng góp", "cơ cấu"]):
        return df

    ratio_keywords = [
        "tỉ lệ", "tỷ lệ", "phần trăm", "percentage", "percent", "tỷ trọng", "tỉ trọng", 
        "cơ cấu", "share", "ratio", "đóng góp"
    ]
    asks_ratio = any(k in q_low for k in ratio_keywords)
    if not asks_ratio:
        return df

    # Kiểm tra xem DataFrame đã có cột tỷ lệ/phần trăm chưa (hỗ trợ cả có dấu và không dấu: tyle, phantram...)
    has_pct_col = any(
        any(k in str(c).lower() for k in [
            "pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "share", "ratio", "%",
            "tyle", "ty_le", "phantram", "phan_tram", "tytrong", "ty_trong", "contribution"
        ])
        for c in df.columns
    )
    if has_pct_col:
        # Nếu là bảng Phân tích Tỷ trọng Đơn hàng So với Trung bình (Order Benchmark Share), luôn ưu tiên xếp nhóm mục tiêu lên dòng đầu
        order_grp_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "phân nhóm đơn"])), None)
        if order_grp_col is not None and len(df) >= 2:
            wants_below = any(k in q_low for k in ["nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "duoi", "<"]) and not any(k in q_low for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", ">"])
            try:
                df = df.copy()
                df["_bm_sort"] = df[order_grp_col].apply(
                    lambda v: 0 if (
                        (wants_below and any(k in str(v).lower() for k in ["dưới", "nhỏ hơn", "thấp hơn", "below", "under"]))
                        or (not wants_below and any(k in str(v).lower() for k in ["trên", "vượt", "lớn hơn", "above", "over"]))
                    ) else 1
                )
                df = df.sort_values(by="_bm_sort", ascending=True).drop(columns=["_bm_sort"]).reset_index(drop=True)
            except Exception:
                pass
            return df

        # Nếu đã có từ 2 cột phần trăm trở lên có giá trị trùng lặp -> loại bỏ cột thừa để bảng gọn gàng
        pct_existing = [
            c for c in df.columns
            if any(k in str(c).lower() for k in [
                "pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "share", "ratio", "%",
                "tyle", "ty_le", "phantram", "phan_tram"
            ])
        ]
        if len(pct_existing) >= 2:
            try:
                s0 = pd.to_numeric(df[pct_existing[0]], errors="coerce")
                s1 = pd.to_numeric(df[pct_existing[1]], errors="coerce")
                if (s0.round(1) == s1.round(1)).all() or (s0.fillna(0) == s1.fillna(0)).all():
                    df = df.drop(columns=[pct_existing[1]])
            except Exception:
                pass
        if pct_existing and any(k in q_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "top", "highest", "best", "xếp hạng", "đóng góp cao nhất", "dẫn đầu", "nào có"]):
            try:
                df = df.sort_values(by=pct_existing[0], ascending=False).reset_index(drop=True)
            except Exception:
                pass
        return df

    # Tìm các cột số hợp lệ (loại bỏ id-like, năm, tháng...)
    candidate_cols = []
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            continue
        c_low = str(c).lower()
        if any(k in c_low for k in ["id", "emp_no", "year", "nam", "month", "thang", "hireyear"]):
            continue
        candidate_cols.append(c)

    if not candidate_cols:
        return df

    # Ưu tiên cột đo lường chính (sales, amount, total, tong, gia_tri, doanh, revenue, boxes, headcount...)
    # Ưu tiên cột tiền tệ / giá trị / doanh thu trước cột số lượng
    primary_col = None
    for c in candidate_cols:
        c_low = str(c).lower()
        if any(k in c_low for k in ["sales", "amount", "total", "tong", "gia_tri", "doanh", "revenue", "gia_von", "gia_ban", "tien", "salary", "lương", "cost", "profit"]):
            primary_col = c
            break
    if not primary_col:
        for c in candidate_cols:
            c_low = str(c).lower()
            if any(k in c_low for k in ["count", "boxes", "headcount", "employees", "so_luong", "soluong", "qty"]):
                primary_col = c
                break
    if not primary_col:
        primary_col = candidate_cols[0]

    try:
        s_numeric = pd.to_numeric(df[primary_col], errors="coerce").fillna(0)
        col_sum = float(s_numeric.sum())
        if col_sum > 0:
            df = df.copy()
            pct_col_name = "Tỷ Lệ Đóng Góp (%)"
            df[pct_col_name] = ((s_numeric / col_sum) * 100.0).round(2)
            if any(k in q_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "top", "highest", "best", "xếp hạng", "đóng góp cao nhất", "dẫn đầu", "nào có"]):
                df = df.sort_values(by=pct_col_name, ascending=False).reset_index(drop=True)
    except Exception:
        pass

    return df

