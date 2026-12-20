from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def _sp_generate_chart_smart_explanation_s3(*, anomalies=None, custom_explanation=None, df=None, explanation=None, fig=None, is_en=None, k=None, label_col=None, stats_summary=None, title=None, user_query=None, **_extra):
    try:
        analysis = analyze_data_anomalies(df)
        stats_summary = analysis.get("summary_stats", {})

        effective_q = user_query if user_query else title
        main_metric, label_col, val_series = _get_effective_metric_and_label(df, fig, user_query=effective_q)
        
        if main_metric and val_series is not None and not val_series.empty:
            max_val = float(val_series.max())
            min_val = float(val_series.min())
            avg_val = float(val_series.mean())
            tot_val = float(val_series.sum())

            sorted_s = val_series.sort_values(ascending=False)
            max_row_idx = sorted_s.index[0]
            sec_row_idx = sorted_s.index[1] if len(sorted_s) > 1 else max_row_idx
            min_row_idx = sorted_s.index[-1]

            max_lbl = format_anomaly_label(df.loc[max_row_idx, label_col], label_col) if label_col and label_col in df.columns else "Top 1"
            sec_lbl = format_anomaly_label(df.loc[sec_row_idx, label_col], label_col) if label_col and label_col in df.columns else "Top 2"
            min_lbl = format_anomaly_label(df.loc[min_row_idx, label_col], label_col) if label_col and label_col in df.columns else "Bottom"
            sec_val = float(sorted_s.iloc[1]) if len(sorted_s) > 1 else max_val
            ratio = (max_val / min_val) if min_val > 0 else 0.0
            max_share = (max_val / tot_val * 100.0) if tot_val > 0 else 0.0
            sec_share = (sec_val / tot_val * 100.0) if tot_val > 0 else 0.0
            min_share = (min_val / tot_val * 100.0) if tot_val > 0 else 0.0
            top3_share = (float(sorted_s.iloc[:min(3, len(sorted_s))].sum()) / tot_val * 100.0) if tot_val > 0 and len(sorted_s) >= 3 else 0.0

            raw_m_str = str(main_metric)
            if raw_m_str.lower() in ("metricsum", "total", "value"):
                trace_name = getattr(fig.data[0], "name", "") if (fig is not None and hasattr(fig, "data") and len(fig.data) > 0) else ""
                if trace_name and str(trace_name).lower() not in ("metricsum", "total", "value", "trace 0"):
                    clean_metric_name = str(trace_name)
                elif "thành tiền" in f"{title} {user_query}".lower():
                    clean_metric_name = "Amount" if is_en else "Thành tiền"
                elif "doanh thu" in f"{title} {user_query}".lower() or (not is_en and max_val >= 10000):
                    clean_metric_name = "Revenue" if is_en else "Doanh thu"
                else:
                    clean_metric_name = "Total Value" if is_en else "Giá trị"
            elif raw_m_str.lower() == "count":
                clean_metric_name = "Transactions" if is_en else "Số giao dịch"
            else:
                clean_metric_name = re.sub(r"\s*\([đ$%]\)\s*$", "", raw_m_str, flags=re.IGNORECASE).strip()
                clean_metric_name = re.sub(r"([a-z])([A-Z])", r"\1 \2", clean_metric_name).replace("_", " ").strip()

            metric_for_fmt = main_metric
            if raw_m_str.lower() == "metricsum" and (
                any(k in f"{title} {user_query} {custom_explanation}".lower() for k in ["doanh thu", "thành tiền", "tiền nhập", "công nợ", "vnđ", "vnd", "(đ)"])
                or (not is_en and max_val >= 10000)
            ):
                metric_for_fmt = f"{clean_metric_name} (đ)"

            entity_kind, unit_plural_vi, unit_singular_vi, unit_plural_en = _resolve_dimension_entity_info(
                df, title, effective_q, label_col, is_en=is_en
            )

            tot_fmt = _format_metric_val(tot_val, metric_for_fmt)
            avg_fmt = _format_metric_val(avg_val, metric_for_fmt)
            max_fmt = _format_metric_val(max_val, metric_for_fmt)
            sec_fmt = _format_metric_val(sec_val, metric_for_fmt)
            min_fmt = _format_metric_val(min_val, metric_for_fmt)
            is_rate_or_avg = any(k in raw_m_str.lower() for k in ["%", "tỷ lệ", "rate", "pct", "tb", "avg"])

            if is_en:
                if entity_kind == "time_series":
                    explanation = (
                        f"Across **{len(df)} {unit_plural_en}**, total **{clean_metric_name}** reached **{tot_fmt}** (average **{avg_fmt}** per period). "
                        f"The peak occurred at **{max_lbl}** (**{max_fmt}**) and the lowest point at **{min_lbl}** (**{min_fmt}**, a **{ratio:.1f}x** ratio)."
                    )
                elif len(df) == 2:
                    explanation = (
                        f"Total **{clean_metric_name}** reached **{tot_fmt}** across **2 {unit_plural_en}**. "
                        f"**{max_lbl}** accounts for the larger share with **{max_fmt}** (**{max_share:.1f}%**), which is **{ratio:.1f}x** higher than **{min_lbl}** (**{min_fmt}**, **{min_share:.1f}%**)."
                    )
                else:
                    tot_clause = f"total **{clean_metric_name}** reached **{tot_fmt}** (average **{avg_fmt}**)" if not is_rate_or_avg else f"average **{clean_metric_name}** stands at **{avg_fmt}**"
                    explanation = (
                        f"Across **{len(df)} {unit_plural_en}**, {tot_clause}. "
                        f"**{max_lbl}** leads with **{max_fmt}** (**{max_share:.1f}%** share), followed by **{sec_lbl}** (**{sec_fmt}**, **{sec_share:.1f}%**), while **{min_lbl}** is lowest at **{min_fmt}** (**{ratio:.1f}x** difference from the leader)."
                    )
            else:
                if entity_kind == "time_series":
                    drop_pct = ((max_val - min_val) / max_val * 100.0) if max_val > 0 else 0.0
                    explanation = (
                        f"Qua **{len(df)} {unit_plural_vi}**, tổng **{clean_metric_name}** đạt **{tot_fmt}** (trung bình **{avg_fmt}**/{unit_singular_vi}). "
                        f"Mức cao nhất ghi nhận tại **{max_lbl}** (**{max_fmt}**) và thấp nhất tại **{min_lbl}** (**{min_fmt}**, biên độ chênh lệch đỉnh – đáy **{drop_pct:.1f}%**)."
                    )
                elif len(df) == 2:
                    explanation = (
                        f"Tổng **{clean_metric_name}** đạt **{tot_fmt}** phân bổ trên **2 {unit_plural_vi}**. "
                        f"**{max_lbl}** chiếm tỷ trọng lớn hơn với **{max_fmt}** (**{max_share:.1f}%**), gấp **{ratio:.1f} lần** so với **{min_lbl}** (**{min_fmt}**, chiếm **{min_share:.1f}%**)."
                    )
                else:
                    tot_clause = (
                        f"tổng **{clean_metric_name}** đạt **{tot_fmt}** (trung bình **{avg_fmt}**/{unit_singular_vi})"
                        if not is_rate_or_avg else
                        f"mức **{clean_metric_name}** trung bình đạt **{avg_fmt}**"
                    )
                    top3_clause = f"; **Top 3** chiếm **{top3_share:.1f}%** tổng quy mô" if (top3_share > 0 and not is_rate_or_avg and len(df) >= 4) else ""
                    explanation = (
                        f"Trên **{len(df)} {unit_plural_vi}**, {tot_clause}{top3_clause}. "
                        f"**{max_lbl}** đứng đầu với **{max_fmt}** (chiếm **{max_share:.1f}%**), tiếp theo là **{sec_lbl}** (**{sec_fmt}**, **{sec_share:.1f}%**); nhóm thấp nhất là **{min_lbl}** (**{min_fmt}**, chênh lệch **{ratio:.1f} lần** so với vị trí dẫn đầu)."
                    )
        else:
            explanation = custom_explanation if custom_explanation and not ("câu hỏi:" in custom_explanation.lower() or "for query:" in custom_explanation.lower()) else (
                f"The **{title}** chart summarizes key distributions across segments." if is_en else
                f"Biểu đồ **{title}** tổng hợp cơ cấu và xu hướng phân bổ dữ liệu."
            )

        # Standard statistical anomalies
        for finding in analysis.get("findings", []):
            msg = finding.get("message", "")
            f_type = finding.get("type", "")
            if "spike" in f_type:
                anomalies.append({"badge": "Spike ↑" if is_en else "Biến Động Tăng ↑", "color": "#10B981", "text": msg})
            elif "drop" in f_type or "sparsity" in f_type:
                anomalies.append({"badge": "Drop ↓" if is_en else "Biến Động Giảm ↓", "color": "#EF4444", "text": msg})
            elif "outlier" in f_type:
                anomalies.append({"badge": "Outlier" if is_en else "Điểm Ngoại Lai", "color": "#F59E0B", "text": msg})
            elif "concentration" in f_type:
                anomalies.append({"badge": "Concentration" if is_en else "Tỷ Trọng Tập Trung", "color": "#8B5CF6", "text": msg})

        if main_metric and val_series is not None and not val_series.empty and len(val_series) >= 2:
            if not any("Chênh lệch" in a["text"] or "Divergence" in a.get("badge", "") or "Dẫn Đầu" in a.get("badge", "") or "Tỷ Trọng" in a.get("badge", "") for a in anomalies):
                if is_en:
                    anomalies.append({"badge": "Leading Share", "color": "#60A5FA", "text": f"<b>{max_lbl}</b> contributes <b>{max_fmt}</b> (<b>{max_share:.1f}%</b> of total), <b>{ratio:.1f}x</b> higher than <b>{min_lbl}</b> ({min_fmt})."})
                else:
                    anomalies.append({"badge": "Tỷ Trọng Cao Nhất", "color": "#60A5FA", "text": f"<b>{max_lbl}</b> đóng góp <b>{max_fmt}</b> (chiếm <b>{max_share:.1f}%</b> tổng {clean_metric_name.lower()}), gấp <b>{ratio:.1f} lần</b> so với <b>{min_lbl}</b> ({min_fmt})."})

    except Exception:
        pass

    return explanation, anomalies, stats_summary

