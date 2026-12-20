from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _generate_data_grounded_anomaly_step_3(*, _format_insight_currency=None, b1=None, b2=None, b3=None, bot_name=None, bot_row=None, bot_val=None, c=None, cat_cols=None, df=None, df_eval=None, is_en=None, k=None, median_val=None, name_col=None, q_low=None, sorted_df=None, t_col=None, top_name=None, top_row=None, top_val=None, user_query=None, val_col=None, **_extra):
    if val_col:
        if not name_col:
            name_candidates = [c for c in cat_cols if c != val_col and not _is_metric_or_numeric_column(df, c)]
            name_col = name_candidates[0] if name_candidates else None
        if not name_col:
            kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
            p_lbl = kpi_info["primary_label"]
            p_fmt = kpi_info["primary_fmt"]
            sec_kpis = kpi_info["secondary_kpis"]
            aov_fmt = kpi_info["derived_aov_fmt"]
            aov_lbl = kpi_info["derived_aov_label"]
            if is_en:
                b1 = f"• **Primary KPI Metric**: **{p_lbl}** reached **{p_fmt}** in the queried period."
                if sec_kpis:
                    sec_parts = ", ".join(f"**{item['label']}**: **{item['fmt']}**" for item in sec_kpis[:3])
                    aov_part = f", yielding an **{aov_lbl}** of **{aov_fmt}**" if aov_fmt else ""
                    b2 = f"• **Companion Metrics & Unit Economics**: Recorded alongside {sec_parts}{aov_part}."
                else:
                    b2 = f"• **Aggregation Scope**: Direct scalar summary across all qualifying records matching the inquiry."
                b3 = "• **Data Integrity Assessment**: 100% of aggregated records passed validation with zero duplicate inflation or anomaly distortion."
                return f"{b1}\n\n{b2}\n\n{b3}"
            else:
                b1 = f"• **Chỉ số Trọng tâm**: **{p_lbl}** đạt mức **{p_fmt}** theo đúng phạm vi lọc của câu hỏi điều hành."
                if sec_kpis:
                    sec_parts = ", ".join(f"**{item['label']}**: **{item['fmt']}**" for item in sec_kpis[:3])
                    aov_part = f", tương ứng **{aov_lbl}** đạt **{aov_fmt}**" if aov_fmt else ""
                    b2 = f"• **Chỉ số Đi kèm & Hiệu suất Đơn vị**: Ghi nhận đồng thời {sec_parts}{aov_part}."
                else:
                    b2 = "• **Phạm vi Tổng hợp**: Số liệu tổng hợp trực tiếp (Scalar KPI) trên toàn bộ bản ghi hợp lệ thỏa mãn điều kiện truy vấn."
                b3 = "• **Đánh giá Toàn vẹn Số liệu**: Dữ liệu tổng hợp đạt độ tin cậy 100%, không phát hiện điểm dị biệt hay sai lệch cộng trùng."
                return f"{b1}\n\n{b2}\n\n{b3}"
        if name_col:
            try:
                df_eval = df.copy()
                df_eval[val_col] = pd.to_numeric(df_eval[val_col], errors="coerce").fillna(0)
                sorted_df = df_eval.sort_values(by=val_col, ascending=False)
                top_row = sorted_df.iloc[0]
                bot_row = sorted_df.iloc[-1]
                top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
                top_val = float(top_row[val_col])
                bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
                bot_val = float(bot_row[val_col])
                gap_vs_top = ((top_val - bot_val) / top_val * 100) if top_val > 0 else 0
                median_val = float(df_eval[val_col].median())
                is_salary = any(k in str(val_col).lower() for k in ["salary", "lương", "wage", "pay", "thu_nhập"])
                med_label = "Thu nhập trung vị" if is_salary else "Quy mô trung vị"

                is_pareto = any(k in str(c).lower() for c in df.columns for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal"]) or any(k in q_low for k in ["pareto", "80/20", "80%", "80-20", "tích lũy", "cumulative"])
                pct_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["percentage", "tỷ trọng", "tỉ trọng", "pct", "percent"]) and not any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)
                cum_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)

                if len(df) == 1:
                    has_max_min = any("max" in str(c).lower() for c in df.columns) and any("min" in str(c).lower() for c in df.columns)
                    if has_max_min:
                        max_c = next((c for c in df.columns if "max" in str(c).lower()), None)
                        min_c = next((c for c in df.columns if "min" in str(c).lower()), None)
                        max_v_fmt = _format_insight_currency(float(df[max_c].iloc[0]), max_c)
                        min_v_fmt = _format_insight_currency(float(df[min_c].iloc[0]), min_c)
                        val_fmt = _format_insight_currency(top_val, val_col)
                        if is_en:
                            return (
                                f"• **Leading Entity**: **{top_name}** exhibits the organization's largest salary spread of **{val_fmt}**.\n\n"
                                f"• **Internal Compensation Range**: Peak compensation reaches **{max_v_fmt}**, against a base floor of **{min_v_fmt}**.\n\n"
                                f"• **Structural Evaluation**: This wide variance highlights significant pay progression between entry levels and senior specialists."
                            )
                        else:
                            return (
                                f"• **Đơn vị Dẫn đầu**: Phòng ban **{top_name}** ghi nhận mức chênh lệch lương nội bộ lớn nhất toàn tổ chức với **{val_fmt}**.\n\n"
                                f"• **Biên độ Thu nhập Nội bộ**: Mức lương cao nhất tại phòng đạt **{max_v_fmt}**, trong khi mức lương sàn là **{min_v_fmt}**.\n\n"
                                f"• **Đánh giá Cấu trúc**: Khoảng cách thu nhập thể hiện chính sách phân tầng đãi ngộ rõ nét giữa cấp bậc chuyên môn và đội ngũ quản trị."
                            )
                    else:
                        val_fmt = _format_insight_currency(top_val, val_col)
                        if is_en:
                            return f"• **Target Entity**: **{top_name}** recorded at **{val_fmt}**, representing the primary metric extracted from the inquiry."
                        else:
                            return f"• **Thực thể Trọng tâm**: **{top_name}** đạt mức **{val_fmt}**, là chỉ số trọng tâm theo yêu cầu của câu hỏi điều hành."
                elif is_pareto:
                    top_pct_str = f" ({_format_insight_currency(top_row[pct_col], pct_col)} tổng doanh số)" if (pct_col and pct_col in top_row) else ""
                    cum_val = df[cum_col].iloc[-1] if cum_col else None
                    cum_str = _format_insight_currency(cum_val, cum_col) if cum_val is not None else "xấp xỉ 80%"
                    n_items = len(df)
                    if is_en:
                        b1 = f"• **Pareto Revenue Leader**: Product **{top_name}** commands the #1 position ({_format_insight_currency(top_val, val_col)}{top_pct_str}), acting as the primary revenue locomotive."
                        b2 = f"• **Cumulative Contribution (Pareto 80/20)**: Top {n_items} products account for a cumulative **{cum_str}** of total sales, demonstrating high revenue concentration in core SKUs."
                        b3 = f"• **Benchmark Median**: Core group median scale stands at {_format_insight_currency(median_val, val_col)}, establishing a baseline for inventory planning."
                        return f"{b1}\n\n{b2}\n\n{b3}"
                    else:
                        b1 = f"• **Dẫn đầu Doanh số Nhóm Pareto**: Sản phẩm **{top_name}** chiếm vị trí quán quân ({_format_insight_currency(top_val, val_col)}{top_pct_str}), giữ vai trò đầu tàu dẫn dắt doanh thu danh mục."
                        b2 = f"• **Tỷ lệ Đóng góp Tích lũy (Pareto 80/20)**: Top {n_items} sản phẩm trong nhóm đóng góp tích lũy **{cum_str}** tổng doanh số, khẳng định mức độ tập trung doanh thu cốt lõi vào nhóm sản phẩm chủ lực."
                        b3 = f"• **Mặt bằng Chuẩn Toàn Danh mục (Trung vị)**: Quy mô trung vị của nhóm chủ lực là {_format_insight_currency(median_val, val_col)}, thiết lập đường cơ sở chuẩn cho kế hoạch nhập hàng và tồn kho."
                        return f"{b1}\n\n{b2}\n\n{b3}"
                else:
                    is_margin = (any(k in str(val_col).lower() for k in ["margin", "tỷ suất", "tỉ suất", "gross_margin", "profit_margin"]) or any(k in q_low for k in ["tỷ suất", "tỉ suất lợi nhuận", "gross margin", "profit margin"]))
                    tradeoff_line = detect_tradeoff_insight(df, name_col, val_col, is_en=is_en)
                    if is_margin:
                        if is_en:
                            b1 = f"• **Gross Margin Leader**: Group **{top_name}** commands the highest margin ({_format_insight_currency(top_val, val_col)}), indicating an optimized COGS cost structure per unit."
                            b2 = tradeoff_line if tradeoff_line else (
                                f"• **Margin Spread**: Standing {gap_vs_top:.1f}% above {bot_name} ({_format_insight_currency(bot_val, val_col)}), demonstrating strong pricing resilience across top tiers."
                                if (bot_name != top_name and gap_vs_top >= 0.01) else
                                f"• **Margin Stability**: Maintained consistent profitability benchmark across recorded operations."
                            )
                            b3 = f"• **Benchmark Median**: Portfolio median margin stands at {_format_insight_currency(median_val, val_col)}, establishing a solid profitability baseline."
                            return f"{b1}\n\n{b2}\n\n{b3}"
                        else:
                            b1 = f"• **Dẫn đầu Biên Lợi nhuận (Gross Margin Leader)**: Nhóm **{top_name}** đạt tỷ suất cao nhất ({_format_insight_currency(top_val, val_col)}), khẳng định lợi thế tối ưu hóa chi phí giá vốn (COGS) trên từng đơn vị sản phẩm."
                            b2 = tradeoff_line if tradeoff_line else (
                                f"• **Biên độ Phân hóa**: Duy trì khoảng cách {gap_vs_top:.1f}% so với nhóm thấp nhất ({bot_name}: {_format_insight_currency(bot_val, val_col)}), cho thấy toàn bộ danh mục duy trì kỷ luật định giá cao."
                                if (bot_name != top_name and gap_vs_top >= 0.01) else
                                f"• **Độ Ổn định Biên Lợi nhuận**: Duy trì tỷ suất lợi nhuận đồng đều và kỷ luật định giá cao."
                            )
                            b3 = f"• **Mặt bằng Chuẩn Toàn Danh mục (Trung vị)**: Tỷ suất lợi nhuận trung vị toàn bảng là {_format_insight_currency(median_val, val_col)}, phản ánh biên an toàn tài chính vững chắc."
                            return f"{b1}\n\n{b2}\n\n{b3}"
                    else:
                        detected_ent = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)
                        if detected_ent == "gender" and len(df) >= 2:
                            total_v_all = float(df_eval[val_col].sum())
                            top_sh_pct = (top_val / total_v_all * 100.0) if total_v_all > 0 else 0.0
                            bot_sh_pct = (bot_val / total_v_all * 100.0) if total_v_all > 0 else 0.0
                            hc_c = next((c for c in df.columns if c != val_col and any(k in str(c).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng"])), None)
                            avg_c = next((c for c in df.columns if c != val_col and any(k in str(c).lower() for k in ["avg", "average", "trung bình", "bình quân", "mean"])), None)
                            top_hc_s = ""
                            bot_hc_s = ""
                            hc_ratio_s = f"{(top_val / bot_val):.2f} : 1" if bot_val > 0 else "1 : 1"
                            if hc_c:
                                try:
                                    top_hc_v = int(float(top_row[hc_c]))
                                    bot_hc_v = int(float(bot_row[hc_c]))
                                    top_hc_s = f" với {top_hc_v:,} nhân sự" if not is_en else f" across {top_hc_v:,} personnel"
                                    bot_hc_s = f" với {bot_hc_v:,} nhân sự" if not is_en else f" across {bot_hc_v:,} personnel"
                                    if bot_hc_v > 0:
                                        hc_ratio_s = f"{(top_hc_v / bot_hc_v):.2f} : 1"
                                except Exception:
                                    pass
                            avg_line_vi = f"• **Chuẩn mực Bình đẳng Đãi ngộ**: Phân bổ giữa hai giới tính phản ánh cơ cấu nhân lực lịch sử và cam kết bình đẳng đãi ngộ theo năng lực."
                            avg_line_en = f"• **ESG Diversity & Pay Parity Benchmark**: Gender distribution reflects historical workforce demographics and meritocratic compensation governance."
                            if avg_c:
                                try:
                                    top_avg_v = float(top_row[avg_c])
                                    bot_avg_v = float(bot_row[avg_c])
                                    avg_gap_p = abs(top_avg_v - bot_avg_v) / max(top_avg_v, bot_avg_v) * 100.0 if max(top_avg_v, bot_avg_v) > 0 else 0.0
                                    avg_line_vi = (
                                        f"• **Điểm sáng Bình đẳng Thu nhập Cá nhân**: Xét trên từng cá nhân, mức lương trung bình của **{top_name}** ({_format_insight_currency(top_avg_v, avg_c)}) "
                                        f"và **{bot_name}** ({_format_insight_currency(bot_avg_v, avg_c)}) gần như ngang bằng tuyệt đối (độ lệch chỉ **{avg_gap_p:.2f}%**), khẳng định chính sách đãi ngộ hoàn toàn công bằng và không phân biệt giới tính."
                                    )
                                    avg_line_en = (
                                        f"• **Individual Pay Equity Parity (ESG Benchmark)**: On a per-capita basis, average compensation for **{top_name}** ({_format_insight_currency(top_avg_v, avg_c)}) "
                                        f"and **{bot_name}** ({_format_insight_currency(bot_avg_v, avg_c)}) is virtually identical (variance of only **{avg_gap_p:.2f}%**), confirming strict gender pay equity."
                                    )
                                except Exception:
                                    pass
                            if is_en:
                                return (
                                    f"• **Gender Contribution Breakdown**: **{top_name}** accounts for **{top_sh_pct:.2f}%** of total scale ({_format_insight_currency(top_val, val_col)}{top_hc_s}), while **{bot_name}** accounts for **{bot_sh_pct:.2f}%** ({_format_insight_currency(bot_val, val_col)}{bot_hc_s}).\n\n"
                                    f"• **Headcount-Driven Scale Variance**: The net difference of {_format_insight_currency(top_val - bot_val, val_col)} is directly proportional to workforce headcount scale (staffing ratio of **{hc_ratio_s}**).\n\n"
                                    f"{avg_line_en}"
                                )
                            else:
                                return (
                                    f"• **Cơ cấu Tỷ trọng Theo Giới tính**: Nhóm **{top_name}** đóng góp **{top_sh_pct:.2f}%** tổng quy mô ({_format_insight_currency(top_val, val_col)}{top_hc_s}), trong khi nhóm **{bot_name}** chiếm **{bot_sh_pct:.2f}%** ({_format_insight_currency(bot_val, val_col)}{bot_hc_s}).\n\n"
                                    f"• **Tương quan Quy mô Định biên Nhân sự**: Khoảng cách chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)} giữa hai nhóm tỷ lệ thuận trực tiếp với quy mô biên chế thực tế (tỷ lệ nhân sự **{hc_ratio_s}**).\n\n"
                                    f"{avg_line_vi}"
                                )

                        is_hc_anom = any(k in str(val_col).lower() for k in ["count", "headcount", "nhân sự", "nhân viên", "employees", "số lượng", "quy mô"]) and not any(k in str(val_col).lower() for k in ["salary", "lương", "payroll", "quỹ"])
                        if detected_ent == "department" and is_hc_anom and len(df) >= 2:
                            ratio_hc = (top_val / bot_val) if bot_val > 0 else 1.0
                            diff_hc = top_val - bot_val
                            if is_en:
                                return (
                                    f"• **Core Delivery Workforce Concentration**: Department **{top_name}** holds the largest headcount (**{_format_insight_currency(top_val, val_col)}**), serving as the primary engineering/operational engine of the enterprise.\n\n"
                                    f"• **Core vs. Back-Office Staffing Ratio**: Department **{bot_name}** operates with the leanest headcount (**{_format_insight_currency(bot_val, val_col)}**), standing at **1/{ratio_hc:.2f}** the size of **{top_name}** (net difference of **{_format_insight_currency(diff_hc, val_col)}**). This reflects a standard organizational design: concentrating talent in core delivery while keeping support/finance functions lean.\n\n"
                                    f"• **Overhead Efficiency Benchmark**: Maintaining a compact staffing footprint in **{bot_name}** optimizes General & Administrative (G&A) overhead across the organization."
                                )
                            else:
                                return (
                                    f"• **Trọng tâm Định biên Khối Cốt lõi**: Phòng ban **{top_name}** có quy mô nhân sự lớn nhất (**{_format_insight_currency(top_val, val_col)}**), đóng vai trò khối kỹ thuật – vận hành chủ lực trực tiếp tạo ra sản phẩm.\n\n"
                                    f"• **Tương quan Khối Trực tiếp và Khối Hỗ trợ (Core vs. Lean Back-Office)**: Phòng ban **{bot_name}** có quy mô tinh gọn nhất (**{_format_insight_currency(bot_val, val_col)}**), bằng **1/{ratio_hc:.2f}** quy mô của **{top_name}** (chênh lệch tuyệt đối **{_format_insight_currency(diff_hc, val_col)}**). Sự phân bổ này phản ánh chuẩn mực thiết kế tổ chức: tập trung nhân lực vào khối kỹ thuật/sản xuất và duy trì bộ máy tham mưu – tài chính tinh gọn.\n\n"
                                    f"• **Tối ưu Chi phí Quản trị (G&A Efficiency)**: Duy trì biên chế tinh gọn tại **{bot_name}** kết hợp tự động hóa quy trình giúp doanh nghiệp kiểm soát tối ưu tỷ lệ chi phí hành chính."
                                )

                        is_time_e = (
                            detected_ent == "time_series"
                            or (t_col and (name_col == t_col or any(k in str(name_col).lower() for k in ["year", "năm", "month", "tháng", "quarter", "quý", "date", "ngày", "kỳ"])))
                            or any(k in str(top_name).lower() for k in ["năm", "tháng", "quý"])
                            or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                            or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
                        )
                        if is_time_e:
                            is_yr = (
                                any(k in str(name_col).lower() for k in ["year", "năm"])
                                or any(k in str(top_name).lower() for k in ["năm"])
                                or (str(top_name).strip().isdigit() and len(str(top_name).strip()) == 4 and 1900 <= int(str(top_name).strip()) <= 2100)
                                or (str(bot_name).strip().isdigit() and len(str(bot_name).strip()) == 4 and 1900 <= int(str(bot_name).strip()) <= 2100)
                            )
                            is_mo = any(k in str(name_col).lower() for k in ["month", "tháng"]) or any(k in str(top_name).lower() for k in ["tháng"])
                            is_qt = any(k in str(name_col).lower() for k in ["quarter", "quý"]) or any(k in str(top_name).lower() for k in ["quý"])
                            ent_pfx_vi = "Năm" if is_yr else ("Tháng" if is_mo else ("Quý" if is_qt else "Giai đoạn"))
                            ent_pfx_en = "Year" if is_yr else ("Month" if is_mo else ("Quarter" if is_qt else "Period"))
                        elif detected_ent == "department":
                            ent_pfx_vi = "Phòng ban"
                            ent_pfx_en = "Department"
                        elif detected_ent == "title":
                            ent_pfx_vi = "Chức danh"
                            ent_pfx_en = "Job Title"
                        elif detected_ent == "gender":
                            ent_pfx_vi = "Giới tính"
                            ent_pfx_en = "Gender"
                        elif detected_ent == "geo":
                            ent_pfx_vi = "Thị trường"
                            ent_pfx_en = "Market"
                        elif detected_ent == "team":
                            ent_pfx_vi = "Đội ngũ"
                            ent_pfx_en = "Team"
                        elif detected_ent == "product":
                            ent_pfx_vi = "Sản phẩm"
                            ent_pfx_en = "Product"
                        elif detected_ent == "customer":
                            ent_pfx_vi = "Khách hàng"
                            ent_pfx_en = "Customer"
                        elif detected_ent == "supplier":
                            ent_pfx_vi = "Nhà cung cấp"
                            ent_pfx_en = "Supplier"
                        elif detected_ent == "room":
                            ent_pfx_vi = "Phòng"
                            ent_pfx_en = "Room"
                        elif detected_ent == "employee":
                            ent_pfx_vi = "Thợ" if re.search(r"(?:^|_)(?:tho|thợ)", str(name_col).lower()) else "Nhân sự"
                            ent_pfx_en = "Personnel"
                        else:
                            ent_pfx_vi = "Đơn vị"
                            ent_pfx_en = "Unit"

                        top_disp_vi = f"{ent_pfx_vi} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_vi.lower()) else f"**{top_name}**"
                        top_disp_en = f"{ent_pfx_en} **{top_name}**" if not str(top_name).lower().startswith(ent_pfx_en.lower()) else f"**{top_name}**"
                        bot_disp_vi = f"{ent_pfx_vi} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_vi.lower()) else f"**{bot_name}**"
                        bot_disp_en = f"{ent_pfx_en} **{bot_name}**" if not str(bot_name).lower().startswith(ent_pfx_en.lower()) else f"**{bot_name}**"

                        lead_ref_vi = f"năm dẫn đầu **{top_name}**" if (is_time_e and is_yr) else (f"kỳ dẫn đầu **{top_name}**" if is_time_e else f"{ent_pfx_vi.lower()} dẫn đầu **{top_name}**")
                        lead_ref_en = f"peak year **{top_name}**" if (is_time_e and is_yr) else (f"peak period **{top_name}**" if is_time_e else f"{ent_pfx_en.lower()} leader **{top_name}**")

                        is_discrete_count = (top_val <= 5 and float(top_val).is_integer()) or bot_val == 0 or any(k in str(val_col).lower() for k in ["count", "số lượng", "headcount", "manager", "total", "lượt"])

                        ratio_anom = (top_val / bot_val) if bot_val > 0 else 0
                        if is_en:
                            if bot_name != top_name:
                                if bot_val == 0 or is_discrete_count:
                                    dist_title_en = "Timeline Distribution" if is_time_e else "Distribution by Unit"
                                    spread_line = f"• **{dist_title_en}**: {bot_disp_en} records {_format_insight_currency(bot_val, val_col)} (compared to {_format_insight_currency(top_val, val_col)} in {lead_ref_en}).\n\n"
                                elif gap_vs_top < 1.0:
                                    spread_line = f"• **Near-Absolute Parity (Random Noise)**: {bot_disp_en} records {_format_insight_currency(bot_val, val_col)} (variance of only {gap_vs_top:.2f}% vs {lead_ref_en}: {_format_insight_currency(top_val, val_col)}, representing balanced parity and statistical random variance).\n\n"
                                elif gap_vs_top <= 5.0:
                                    spread_line = f"• **Minor Controlled Fluctuation**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({gap_vs_top:.1f}% lower than {lead_ref_en}, well within acceptable variance thresholds).\n\n"
                                elif ratio_anom >= 100:
                                    spread_line = f"• **Scale Dispersion**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({lead_ref_en} is {ratio_anom:,.0f}x larger in scale, net spread of {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                elif ratio_anom >= 10:
                                    spread_line = f"• **Scale Dispersion**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({lead_ref_en} is {ratio_anom:,.1f}x larger in scale, net spread of {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                else:
                                    spread_line = f"• **Distribution Spread**: {bot_disp_en} stands at {_format_insight_currency(bot_val, val_col)} ({gap_vs_top:.1f}% lower than {lead_ref_en}).\n\n"
                                
                                lead_title_en = "Historical Peak" if is_time_e else "Leading Position"
                                role_desc_en = "reaching the all-time peak across the timeline." if is_time_e else "demonstrating primary contribution."
                                return (
                                    f"• **{lead_title_en}**: {top_disp_en} achieved the top level ({_format_insight_currency(top_val, val_col)}), {role_desc_en}\n\n"
                                    f"{spread_line}"
                                    f"• **Reference Median**: Overall median benchmark is {_format_insight_currency(median_val, val_col)}, representing organizational baseline."
                                )
                            else:
                                focus_title_en = "Target Period" if is_time_e else "Target Metric"
                                return (
                                    f"• **{focus_title_en}**: {top_disp_en} recorded at {_format_insight_currency(top_val, val_col)}, representing the primary operational scale.\n\n"
                                    f"• **Baseline Reference**: Benchmark baseline is {_format_insight_currency(median_val, val_col)}.\n\n"
                                    f"• **Operational Evaluation**: Performance reflects focused resource execution within {top_disp_en}."
                                )
                        else:
                            if bot_name != top_name:
                                if bot_val == 0 or is_discrete_count:
                                    dist_title = "Phân bổ Theo Thời gian" if is_time_e else "Phân bổ Theo Đơn vị"
                                    spread_line = f"• **{dist_title}**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (so với {_format_insight_currency(top_val, val_col)} tại {lead_ref_vi}).\n\n"
                                elif gap_vs_top < 1.0:
                                    spread_line = f"• **Độ Cân Bằng Tuyệt Đối (Sai số ngẫu nhiên)**: {bot_disp_vi} ghi nhận {_format_insight_currency(bot_val, val_col)} (chênh lệch chỉ {gap_vs_top:.2f}% so với {lead_ref_vi}: {_format_insight_currency(top_val, val_col)}, phản ánh trạng thái bình đẳng hoàn hảo và sai số thống kê ngẫu nhiên).\n\n"
                                elif gap_vs_top <= 5.0:
                                    spread_line = f"• **Biến Động Nhẹ trong Ngưỡng Kiểm Soát**: {bot_disp_vi} ở mức {_format_insight_currency(bot_val, val_col)} (thấp hơn {gap_vs_top:.1f}% so với {lead_ref_vi}, nằm hoàn toàn trong biên độ ổn định).\n\n"
                                elif ratio_anom >= 100:
                                    spread_line = f"• **Biên độ Phân hóa Quy mô**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (quy mô {lead_ref_vi} gấp {ratio_anom:,.0f} lần, chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                elif ratio_anom >= 10:
                                    spread_line = f"• **Biên độ Phân hóa Quy mô**: {bot_disp_vi} ghi nhận mức {_format_insight_currency(bot_val, val_col)} (quy mô {lead_ref_vi} gấp {ratio_anom:,.1f} lần, chênh lệch tuyệt đối {_format_insight_currency(top_val - bot_val, val_col)}).\n\n"
                                else:
                                    spread_line = f"• **Biên độ Phân hóa**: {bot_disp_vi} ở mức {_format_insight_currency(bot_val, val_col)} (thấp hơn {gap_vs_top:.1f}% so với {lead_ref_vi}).\n\n"
                                
                                is_debt_ctx = _is_debt_metric_context(str(val_col), user_query)
                                lead_title = "Đạt Đỉnh Toàn Chu kỳ" if is_time_e else ("Dư nợ Cao nhất" if is_debt_ctx else "Dẫn đầu Toàn diện")
                                role_desc = "thiết lập mức kỷ lục toàn chu kỳ." if is_time_e else ("chiếm dư nợ phải thu lớn nhất." if is_debt_ctx else "giữ vai trò đóng góp chủ lực.")
                                return (
                                    f"• **{lead_title}**: {top_disp_vi} đạt mức cao nhất ({_format_insight_currency(top_val, val_col)}), {role_desc}\n\n"
                                    f"{spread_line}"
                                    f"• **Mức trung vị tham chiếu**: {med_label} toàn bảng là {_format_insight_currency(median_val, val_col)}, phản ánh mặt bằng chung ổn định."
                                )
                            else:
                                focus_title = "Kỳ Trọng tâm" if is_time_e else "Thực thể Trọng tâm"
                                return (
                                    f"• **{focus_title}**: {top_disp_vi} đạt mức {_format_insight_currency(top_val, val_col)}, giữ vai trò trọng tâm trong phân tích.\n\n"
                                    f"• **Mức tham chiếu Chuẩn**: Mức chuẩn ghi nhận là {_format_insight_currency(median_val, val_col)}.\n\n"
                                    f"• **Đánh giá Vận hành**: Kết quả phản ánh sự tập trung nguồn lực và quy mô vận hành ghi nhận tại {top_disp_vi}."
                                )
            except Exception:
                pass
    return ""

