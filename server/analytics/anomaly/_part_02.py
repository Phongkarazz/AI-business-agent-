from server.analytics.anomaly._imports import *  # noqa: F401,F403

def detect_time_series_inflections(trend_df: pd.DataFrame, time_col: str, val_col: str) -> Dict[str, Any]:
    """Phân tích chuỗi thời gian sâu: Tìm đỉnh lịch sử, đáy, đợt suy giảm liên tục, tỷ lệ co hẹp và điểm uốn."""
    if trend_df is None or trend_df.empty or len(trend_df) < 2:
        return {}
    
    if time_col not in trend_df.columns or val_col not in trend_df.columns:
        return {}

    df = trend_df.copy().dropna(subset=[time_col, val_col])
    if len(df) < 2:
        return {}
    
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce").fillna(0)
    df = df.sort_values(time_col).reset_index(drop=True)
    
    peak_idx = df[val_col].idxmax()
    trough_idx = df[val_col].idxmin()
    
    peak_row = df.iloc[peak_idx]
    trough_row = df.iloc[trough_idx]
    
    peak_val = float(peak_row[val_col])
    peak_period = str(peak_row[time_col])
    
    trough_val = float(trough_row[val_col])
    trough_period = str(trough_row[time_col])
    
    first_row = df.iloc[0]
    last_row = df.iloc[-1]
    
    first_val = float(first_row[val_col])
    last_val = float(last_row[val_col])
    
    # Tính tỷ lệ biến động từ đầu đến cuối kỳ và từ đỉnh xuống đáy
    period_change_pct = ((last_val - first_val) / first_val * 100) if first_val > 0 else 0.0
    peak_to_trough_drop_pct = ((trough_val - peak_val) / peak_val * 100) if peak_val > 0 else 0.0
    
    # Kiểm tra xu hướng suy giảm kéo dài
    values = df[val_col].values
    diffs = np.diff(values)
    is_declining_trend = bool(sum(diffs < 0) >= (len(diffs) * 0.65))
    is_severe_contraction = bool(peak_to_trough_drop_pct <= -40.0)
    has_inflection = bool(is_declining_trend or is_severe_contraction or abs(period_change_pct) >= 30.0)
    
    return {
        "has_inflection": has_inflection,
        "peak_period": peak_period,
        "peak_val": peak_val,
        "trough_period": trough_period,
        "trough_val": trough_val,
        "start_period": str(first_row[time_col]),
        "start_val": first_val,
        "end_period": str(last_row[time_col]),
        "end_val": last_val,
        "period_change_pct": float(period_change_pct),
        "peak_to_trough_drop_pct": float(peak_to_trough_drop_pct),
        "is_declining_trend": is_declining_trend,
        "is_severe_contraction": is_severe_contraction,
    }


def detect_structural_imbalance(dept_df: pd.DataFrame, cat_col: str, val_col: str) -> Dict[str, Any]:
    """Phát hiện lệch pha cơ cấu: Top phòng ban chiếm tỷ trọng áp đảo (>40-50%) và các phòng ban teo tóp (<6%)."""
    if dept_df is None or dept_df.empty or len(dept_df) < 2:
        return {}
    if cat_col not in dept_df.columns or val_col not in dept_df.columns:
        return {}
        
    df = dept_df.copy().dropna(subset=[cat_col, val_col])
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce").fillna(0)
    df = df.sort_values(val_col, ascending=False).reset_index(drop=True)
    
    total = float(df[val_col].sum())
    if total <= 0:
        return {}
        
    top1 = df.iloc[0]
    top1_name = str(top1[cat_col])
    top1_val = float(top1[val_col])
    top1_share = (top1_val / total) * 100
    
    top2_share = 0.0
    top2_names = [top1_name]
    top2_val = top1_val
    if len(df) >= 2:
        top2 = df.iloc[1]
        top2_names.append(str(top2[cat_col]))
        top2_val += float(top2[val_col])
        top2_share = (top2_val / total) * 100
        
    bottom_df = df[df[val_col] / total < 0.06]
    bottom_names = [str(r[cat_col]) for _, r in bottom_df.iterrows()]
    
    is_imbalanced = bool(top1_share >= 35.0 or top2_share >= 45.0)
    
    return {
        "has_imbalance": is_imbalanced,
        "top1_name": top1_name,
        "top1_val": top1_val,
        "top1_share": float(top1_share),
        "top2_names": " & ".join(top2_names),
        "top2_val": float(top2_val),
        "top2_share": float(top2_share),
        "bottom_names": ", ".join(bottom_names) if bottom_names else "Không có",
        "total_val": float(total),
    }


def detect_compensation_disparity(df: pd.DataFrame, cat_col: str, salary_col: str) -> Dict[str, Any]:
    """Phát hiện bất bình đẳng lương: Khoảng cách giữa phòng ban/vị trí cao nhất và thấp nhất (Gap Ratio > 1.35x)."""
    if df is None or df.empty or len(df) < 2:
        return {}
    if cat_col not in df.columns or salary_col not in df.columns:
        return {}
        
    d = df.copy().dropna(subset=[cat_col, salary_col])
    d[salary_col] = pd.to_numeric(d[salary_col], errors="coerce").fillna(0)
    d = d[d[salary_col] > 0].sort_values(salary_col, ascending=False).reset_index(drop=True)
    
    if len(d) < 2:
        return {}
        
    highest = d.iloc[0]
    lowest = d.iloc[-1]
    
    max_val = float(highest[salary_col])
    min_val = float(lowest[salary_col])
    
    if min_val <= 0:
        return {}
        
    ratio = max_val / min_val
    gap_val = max_val - min_val
    
    return {
        "has_disparity": bool(ratio >= 1.30),
        "highest_entity": str(highest[cat_col]),
        "highest_salary": max_val,
        "lowest_entity": str(lowest[cat_col]),
        "lowest_salary": min_val,
        "gap_ratio": float(ratio),
        "absolute_gap": float(gap_val),
        "avg_salary": float(d[salary_col].mean()),
    }

