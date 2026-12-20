from server.analytics.anomaly._imports import *  # noqa: F401,F403

def format_anomaly_label(val, col_name: str = "") -> str:
    """Chuyển đổi nhãn thời gian hoặc thực thể sang định dạng tự nhiên thân thiện kinh doanh:
    - Loại bỏ triệt để đuôi .0, microsecond timestamps .000000, và 00:00:00
    - Định dạng Tháng 1..12, Quý 1..4, Năm YYYY, hoặc ngày DD/MM/YYYY
    """
    if val is None or (hasattr(pd, "isna") and pd.isna(val) is True):
        return "N/A"
    s = str(val).strip()
    # Loại bỏ triệt để microsecond timestamps và 00:00:00
    s = re.sub(r"\s+00:00:00(?:\.0+)?$", "", s)
    s = re.sub(r"\.000000$", "", s)
    s = re.sub(r"\.0+$", "", s)
    if re.match(r"^-?\d+\.0+$", s):
        s = s.split(".")[0]
    c_low = str(col_name).lower() if col_name else ""
    try:
        f_val = float(val)
        if f_val.is_integer():
            i_val = int(f_val)
            if any(k in c_low for k in ["month", "tháng", "thang"]) and 1 <= i_val <= 12:
                return f"Tháng {i_val}"
            elif any(k in c_low for k in ["quarter", "quý", "quy"]) and 1 <= i_val <= 4:
                return f"Quý {i_val}"
            elif any(k in c_low for k in ["year", "năm", "nam"]) and 1900 <= i_val <= 2100:
                return f"Năm {i_val}"
            elif 1 <= i_val <= 12 and "month" in c_low:
                return f"Tháng {i_val}"
            return str(i_val)
    except Exception:
        pass
    m_ym = re.match(r"^(\d{4})-(\d{1,2})$", s)
    if m_ym:
        return f"Tháng {int(m_ym.group(2))}/{m_ym.group(1)}"
    m_ymd = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", s)
    if m_ymd:
        return f"{int(m_ymd.group(3)):02d}/{int(m_ymd.group(2)):02d}/{m_ymd.group(1)}"
    return s


def detect_outliers(df: pd.DataFrame, y_col: str) -> pd.DataFrame:
    """Phát hiện các điểm bất thường (outlier) theo phương pháp IQR trên cột số được chọn."""
    if df is None or df.empty or y_col not in df.columns:
        return pd.DataFrame()

    try:
        numeric_series = pd.to_numeric(df[y_col], errors="coerce").dropna()
        if len(numeric_series) < 4:
            return df.iloc[0:0]

        q1, q3 = numeric_series.quantile([0.25, 0.75])
        iqr = q3 - q1
        if iqr == 0:
            return df.iloc[0:0]

        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        return df[(df[y_col] < lower) | (df[y_col] > upper)]
    except Exception:
        return df.iloc[0:0]


def parse_time_point_index(val, col_name: str = "") -> tuple:
    """Chuyển đổi mốc thời gian thành chỉ số số học để tính khoảng cách bước nhảy (gap detection).
    Trả về (index, unit) ví dụ: (2005*12 + 5, 'month') hoặc (2005, 'year').
    """
    if val is None or (hasattr(pd, "isna") and pd.isna(val) is True):
        return -1, "unknown"
    s = str(val).strip()
    m_ym = re.match(r"^(\d{4})[-/](\d{1,2})$", s)
    if m_ym:
        return int(m_ym.group(1)) * 12 + int(m_ym.group(2)), "month"
    m_yq = re.match(r"^(\d{4})[-/]?Q(\d)$", s, re.IGNORECASE)
    if m_yq:
        return int(m_yq.group(1)) * 4 + int(m_yq.group(2)), "quarter"
    try:
        f_val = float(s)
        if f_val.is_integer():
            i_val = int(f_val)
            c_low = str(col_name).lower() if col_name else ""
            if any(k in c_low for k in ["year", "năm", "nam"]) or (1900 <= i_val <= 2100):
                return i_val, "year"
            if any(k in c_low for k in ["month", "tháng", "thang"]) or (1 <= i_val <= 12):
                return i_val, "month"
            if any(k in c_low for k in ["quarter", "quý", "quy"]) or (1 <= i_val <= 4):
                return i_val, "quarter"
    except Exception:
        pass
    return -1, "unknown"


def analyze_data_anomalies(df: pd.DataFrame) -> Dict[str, Any]:
    """Phân tích toàn diện dữ liệu để tìm các dấu hiệu bất thường:
    1. Đột biến giá trị (IQR Outliers)
    2. Tăng/giảm đột ngột theo chuỗi thời gian (Spikes & Drops) kèm phát hiện độ trũng dữ liệu (Sparse Time Series)
    3. Rủi ro tập trung quá mức (Pareto / Concentration Anomaly)
    """
    analysis: Dict[str, Any] = {
        "has_anomaly": False,
        "anomaly_types": [],
        "findings": [],
        "metric_col": None,
        "time_col": None,
        "label_col": None,
        "has_sparsity_gap": False,
        "summary_stats": {},
    }

    if df is None or df.empty or len(df) < 2:
        return analysis

    measure_cols, cat_cols, time_col = get_axis_columns(df)
    if not measure_cols:
        return analysis

    y_col = measure_cols[0]
    analysis["metric_col"] = y_col
    analysis["time_col"] = time_col

    # Tính các chỉ số thống kê cơ bản
    y_series = pd.to_numeric(df[y_col], errors="coerce").dropna()
    if y_series.empty:
        return analysis

    mean_val = float(y_series.mean())
    median_val = float(y_series.median())
    std_val = float(y_series.std()) if len(y_series) > 1 else 0.0
    min_val = float(y_series.min())
    max_val = float(y_series.max())
    total_val = float(y_series.sum())

    analysis["summary_stats"] = {
        "mean": mean_val,
        "median": median_val,
        "std": std_val,
        "min": min_val,
        "max": max_val,
        "total": total_val,
        "count": len(y_series),
    }

    # 1. Quét IQR Outliers
    outliers_df = detect_outliers(df, y_col)
    if not outliers_df.empty:
        analysis["has_anomaly"] = True
        analysis["anomaly_types"].append("Đột biến giá trị (Statistical Outlier)")
        label_col_name = time_col or (cat_cols[0] if cat_cols else "index")
        
        # Sắp xếp và chỉ chọn tối đa 1-2 điểm ngoại lai có mức độ lệch cao nhất
        outlier_records = []
        for _, row in outliers_df.iterrows():
            raw_lbl = row.get(label_col_name, "N/A")
            lbl = format_anomaly_label(raw_lbl, label_col_name)
            val = float(row[y_col])
            diff_pct = ((val - mean_val) / mean_val * 100) if mean_val != 0 else 0
            outlier_records.append((abs(diff_pct), lbl, val, diff_pct))
            
        outlier_records.sort(key=lambda x: x[0], reverse=True)
        top_outliers = outlier_records[:2]
        for _, lbl, val, diff_pct in top_outliers:
            if any(lbl.startswith(k) for k in ["Tháng", "Quý", "Năm"]):
                prefix = lbl
            else:
                prefix = f"Đối tượng '{lbl}'"
            analysis["findings"].append({
                "type": "outlier",
                "label": lbl,
                "value": val,
                "message": f"{prefix} có giá trị {val:,.2f} lệch {diff_pct:+.1f}% so với trung bình ({mean_val:,.2f}).",
            })
        if len(outlier_records) > 2:
            analysis["findings"].append({
                "type": "outlier_summary",
                "label": "Tổng hợp ngoại lai",
                "value": len(outlier_records),
                "message": f"Toàn bộ tập dữ liệu có {len(outlier_records)} điểm ngoại lai vượt ngưỡng chuẩn (đã chọn lọc các mốc có độ phân hóa mạnh nhất).",
            })

    # 2. Phân tích chuỗi thời gian (nếu có time_col)
    if time_col and len(df) >= 2:
        try:
            df_time = df.copy()
            df_time = df_time.sort_values(time_col).reset_index(drop=True)
            y_time = pd.to_numeric(df_time[y_col], errors="coerce").values

            def _fmt_val_clean(v: float) -> str:
                if abs(v - round(v)) < 1e-5:
                    return f"{int(round(v)):,d}"
                return f"{v:,.2f}"

            sparsity_gaps = []
            spikes_list = []
            drops_list = []
            gap_findings = []

            for i in range(len(y_time) - 1):
                prev_raw = df_time[time_col].iloc[i]
                curr_raw = df_time[time_col].iloc[i+1]
                prev_t = format_anomaly_label(prev_raw, time_col)
                curr_t = format_anomaly_label(curr_raw, time_col)
                curr_v = float(y_time[i+1])
                prev_v = float(y_time[i])

                curr_lbl = curr_t if any(curr_t.startswith(k) for k in ["Tháng", "Quý", "Năm"]) else f"Kỳ {curr_t}"
                prev_lbl = prev_t if any(prev_t.startswith(k) for k in ["Tháng", "Quý", "Năm"]) else f"kỳ trước ({prev_t})"

                prev_v_str = _fmt_val_clean(prev_v)
                curr_v_str = _fmt_val_clean(curr_v)

                # Kiểm tra xem giữa 2 kỳ có bị đứt quãng (sparsity gap) không
                prev_idx, prev_unit = parse_time_point_index(prev_raw, time_col)
                curr_idx, curr_unit = parse_time_point_index(curr_raw, time_col)
                is_gap = False
                gap_span = 0
                if prev_unit == curr_unit and prev_unit != "unknown" and prev_idx > 0 and curr_idx > 0:
                    diff_steps = curr_idx - prev_idx
                    if diff_steps > 1:
                        is_gap = True
                        gap_span = diff_steps
                        unit_str = "tháng" if prev_unit == "month" else ("quý" if prev_unit == "quarter" else "năm")
                        sparsity_gaps.append(f"{gap_span} {unit_str} giữa {prev_lbl} và {curr_lbl}")

                # Tính toán tỷ lệ % thay đổi an toàn, loại bỏ triệt để lỗi chia cho 0
                if prev_v == 0:
                    if curr_v > 0:
                        diff_v = curr_v - prev_v
                        diff_v_str = _fmt_val_clean(diff_v)
                        spikes_list.append({
                            "type": "spike",
                            "period": curr_t,
                            "pct_change": 100.0,
                            "message": f"{curr_lbl} tăng từ {prev_v_str} lên {curr_v_str} (+{diff_v_str}) so với {prev_lbl} (kỳ trước ghi nhận 0).",
                        })
                else:
                    pct = (curr_v - prev_v) / prev_v * 100.0
                    if is_gap:
                        analysis["has_anomaly"] = True
                        analysis["has_sparsity_gap"] = True
                        unit_str = "tháng" if prev_unit == "month" else ("quý" if prev_unit == "quarter" else "năm")
                        if "Độ trũng dữ liệu (Sparse Time-Series)" not in analysis["anomaly_types"]:
                            analysis["anomaly_types"].append("Độ trũng dữ liệu (Sparse Time-Series)")

                        if pct <= -50.0:
                            gap_findings.append({
                                "type": "sparsity_drop",
                                "period": curr_t,
                                "gap": gap_span,
                                "pct_change": pct,
                                "message": f"{curr_lbl} ghi nhận {curr_v_str} sau khoảng gián đoạn {gap_span} {unit_str} (so với {prev_lbl}: {prev_v_str}, không phải 2 kỳ liền kề).",
                            })
                        elif pct >= 100.0:
                            gap_findings.append({
                                "type": "sparsity_spike",
                                "period": curr_t,
                                "gap": gap_span,
                                "pct_change": pct,
                                "message": f"{curr_lbl} ghi nhận {curr_v_str} sau khoảng gián đoạn {gap_span} {unit_str} (so với {prev_lbl}: {prev_v_str}).",
                            })
                    else:
                        if pct >= 100.0:  # Tăng gấp đôi trở lên
                            spikes_list.append({
                                "type": "spike",
                                "period": curr_t,
                                "pct_change": pct,
                                "message": f"{curr_lbl} tăng vọt {pct:+.1f}% (từ {prev_v_str} lên {curr_v_str}) so với {prev_lbl}.",
                            })
                        elif pct <= -50.0:  # Giảm hơn 50%
                            drops_list.append({
                                "type": "drop",
                                "period": curr_t,
                                "pct_change": pct,
                                "message": f"{curr_lbl} sụt giảm mạnh {pct:.1f}% (từ {prev_v_str} xuống {curr_v_str}) so với {prev_lbl}.",
                            })

            # Chọn lọc tinh gọn các phát hiện gián đoạn (tối đa 1 mốc tiêu biểu)
            if gap_findings:
                gap_findings.sort(key=lambda x: abs(x["pct_change"]), reverse=True)
                analysis["findings"].append(gap_findings[0])

            # Chọn lọc tinh gọn các phát hiện tăng/giảm mạnh (tối đa 1 đợt tăng mạnh nhất và 1 đợt giảm mạnh nhất)
            if spikes_list:
                analysis["has_anomaly"] = True
                if "Tăng trưởng đột biến (Growth Spike)" not in analysis["anomaly_types"]:
                    analysis["anomaly_types"].append("Tăng trưởng đột biến (Growth Spike)")
                spikes_list.sort(key=lambda x: x["pct_change"], reverse=True)
                analysis["findings"].append(spikes_list[0])  # Đợt tăng đỉnh điểm nhất

            if drops_list:
                analysis["has_anomaly"] = True
                if "Sụt giảm nghiêm trọng (Severe Drop)" not in analysis["anomaly_types"]:
                    analysis["anomaly_types"].append("Sụt giảm nghiêm trọng (Severe Drop)")
                drops_list.sort(key=lambda x: x["pct_change"])  # Đợt giảm sâu nhất
                analysis["findings"].append(drops_list[0])

            if len(spikes_list) + len(drops_list) > 3:
                analysis["findings"].append({
                    "type": "volatility_summary",
                    "period": "Toàn chu kỳ",
                    "pct_change": 0,
                    "message": f"Dữ liệu có độ biến động chu kỳ cao với tổng cộng {len(spikes_list)} đợt tăng vọt và {len(drops_list)} đợt sụt giảm qua các mốc thời gian.",
                })

            if sparsity_gaps:
                analysis["summary_stats"]["is_sparse_time_series"] = True
                analysis["summary_stats"]["sparsity_details"] = "; ".join(sparsity_gaps)
        except Exception:
            pass

    # 3. Phân tích rủi ro tập trung (Concentration Risk / Dominance Anomaly)
    if not time_col and cat_cols and len(df) >= 3 and total_val > 0:
        try:
            label_name, label_series, _ = pick_label_column(df, cat_cols)
            if label_name:
                top_row = df.loc[df[y_col].idxmax()]
                top_name = str(top_row[label_name]) if label_name in df.columns else str(label_series.iloc[0])
                top_val = float(top_row[y_col])
                share = (top_val / total_val) * 100

                if share >= 40.0:  # 1 đối tượng chiếm từ 40% tổng trở lên
                    analysis["has_anomaly"] = True
                    analysis["anomaly_types"].append("Rủi ro tập trung cao (Concentration Anomaly)")
                    analysis["findings"].append({
                        "type": "concentration",
                        "entity": top_name,
                        "share": share,
                        "message": f"Đối tượng '{top_name}' chiếm đến {share:.1f}% tổng {y_col} toàn bộ danh sách ({top_val:,.2f}/{total_val:,.2f}).",
                    })
        except Exception:
            pass

    return analysis

