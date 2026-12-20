from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def _generate_data_grounded_hypotheses_step_2(*, _format_insight_currency=None, bot_r=None, c=None, cat_cols=None, cols=None, cols_str=None, df=None, h1=None, h2=None, is_en=None, is_time_series=None, k=None, name_col=None, q_low=None, t_col=None, top_r=None, user_query=None, val_col=None, **_extra):
    if is_time_series and t_col and t_col != val_col:
        try:
            df_sorted = df.copy()
            df_sorted[val_col] = pd.to_numeric(df_sorted[val_col], errors="coerce").fillna(0)
            try:
                df_sorted = df_sorted.sort_values(by=t_col)
            except Exception:
                pass

            peak_row = df_sorted.loc[df_sorted[val_col].idxmax()]
            min_row = df_sorted.loc[df_sorted[val_col].idxmin()]
            peak_t = format_entity_label(peak_row[t_col], t_col, lang="en" if is_en else "vi")
            peak_v = float(peak_row[val_col])
            min_t = format_entity_label(min_row[t_col], t_col, lang="en" if is_en else "vi")
            min_v = float(min_row[val_col])

            # Tính bước nhảy vọt (spike) lớn nhất giữa các kỳ liên tiếp
            spike_t = peak_t
            spike_v = peak_v
            spike_pct = ((peak_v - min_v) / min_v * 100) if min_v > 0 else 0

            if len(df_sorted) >= 2:
                pct_changes = df_sorted[val_col].pct_change() * 100
                valid_pcts = pct_changes.dropna()
                if not valid_pcts.empty:
                    max_jump_idx = valid_pcts.idxmax()
                    if valid_pcts.loc[max_jump_idx] > 15:
                        spike_t = format_entity_label(df_sorted.loc[max_jump_idx, t_col], t_col, lang="en" if is_en else "vi")
                        spike_pct = float(valid_pcts.loc[max_jump_idx])
                        spike_v = float(df_sorted.loc[max_jump_idx, val_col])

            mean_val = float(df_sorted[val_col].mean())

            is_payroll = any(k in q_low or k in cols_str for k in ["salary", "lương", "quỹ", "expenditure", "budget", "chi phí"])
            is_title_appointment = any(k in q_low or k in cols_str for k in ["appointment", "bổ nhiệm", "chức danh", "title", "newtitleappointments"])
            is_hiring = not is_title_appointment and any(k in q_low or k in cols_str for k in ["tuyển", "hire", "headcount", "nhân viên"])

            if is_en:
                if is_payroll:
                    h1 = f"• **Workforce Ramp-up & Budget Expansion in {spike_t}**: The significant jump of +{spike_pct:.1f}% (reaching {_format_insight_currency(spike_v, val_col)}) highlights aggressive hiring and corporate scaling during this period, establishing a larger baseline payroll expenditure."
                    h2 = f"• **Tenure Compounding & Budget Stabilization**: Total payroll peaked in {peak_t} ({_format_insight_currency(peak_v, val_col)}) and sustained around the mean of {_format_insight_currency(mean_val, val_col)}, driven by recurring merit increments for tenured talent paired with organizational salary caps."
                elif is_title_appointment:
                    h1 = f"• **Peak Organizational Restructuring & Title Promotion Wave ({spike_t})**: New title appointments surged to {peak_v:,.0f} promotions in {peak_t}, reflecting a major corporate restructuring, role reclassification, or accelerated internal mobility."
                    h2 = f"• **Career Path Stabilization & Succession Planning**: Post-peak title appointments normalized to {min_v:,.0f} promotions in {min_t} around an annual baseline of {mean_val:,.0f} promotions/year, indicating structured merit-based career progression rather than ad-hoc job title expansions."
                elif is_hiring:
                    h1 = f"• **Peak Recruitment Wave ({spike_t})**: New hiring surged to {peak_v:,.0f} employees in {peak_t}, aligning with corporate capacity expansion and critical project rollouts."
                    h2 = f"• **Headcount Stabilization & Selective Hiring**: Post-peak recruitment normalized to {min_v:,.0f} hires in {min_t} around a historical baseline of {mean_val:,.0f} hires/year, reflecting a strategic shift from rapid scaling to talent retention and internal productivity."
                else:
                    h1 = f"• **Growth Acceleration Phase ({spike_t})**: The performance surge of +{spike_pct:.1f}% to {_format_insight_currency(spike_v, val_col)} reflects synergistic execution of core strategic initiatives during this operational period."
                    h2 = f"• **Market Normalization & Operational Ceiling**: Trajectory from baseline {_format_insight_currency(min_v, val_col)} ({min_t}) to peak {_format_insight_currency(peak_v, val_col)} ({peak_t}) outlines typical industry demand cycles, settling around the mean of {_format_insight_currency(mean_val, val_col)}."
            else:
                if is_payroll:
                    h1 = f"• **Mở rộng Quy mô Tuyển dụng & Bước nhảy Quỹ lương Giai đoạn {spike_t}**: Mức tăng vọt +{spike_pct:.1f}% (đạt {_format_insight_currency(spike_v, val_col)}) phản ánh giai đoạn doanh nghiệp đẩy mạnh tuyển dụng mở rộng biên chế và nâng khung đãi ngộ theo lộ trình phát triển."
                    h2 = f"• **Tích lũy Thâm niên Dài hạn & Chu kỳ Hạch toán Năm**: Tổng quỹ lương đạt đỉnh tại kỳ {peak_t} ({_format_insight_currency(peak_v, val_col)}) với mức trung bình toàn chu kỳ đạt {_format_insight_currency(mean_val, val_col)}/năm, xuất phát từ cơ chế tăng lương định kỳ theo thâm niên kết hợp kiểm soát trần ngân sách hàng năm."
                elif is_title_appointment:
                    h1 = f"• **Làn sóng Bổ nhiệm & Tái cơ cấu Chức danh Giai đoạn {spike_t}**: Số lượng nhân sự được bổ nhiệm chức danh mới đạt đỉnh {peak_v:,.0f} lượt vào năm {peak_t}, gắn liền với đợt chuẩn hóa chức danh, tái cơ cấu sơ đồ tổ chức hoặc luân chuyển cán bộ quy mô lớn."
                    h2 = f"• **Chuẩn hóa Lộ trình Thăng tiến & Ổn định Bộ máy**: Sau giai đoạn bổ nhiệm ồ ạt, hoạt động bổ nhiệm duy trì ổn định quanh mức bình quân {mean_val:,.0f} lượt/năm ({min_v:,.0f} lượt năm {min_t}), phản ánh quy trình đánh giá và thăng tiến chức danh đã đi vào nền nếp theo chu kỳ thẩm định định kỳ."
                elif is_hiring:
                    h1 = f"• **Làn sóng Tuyển dụng & Đột phá Quy mô ({spike_t})**: Số lượng nhân sự mới đạt đỉnh {peak_v:,.0f} người vào năm {peak_t}, gắn liền với giai đoạn mở rộng sản xuất kinh doanh và bổ sung nhân lực cho các dự án trọng điểm."
                    h2 = f"• **Tối ưu Định biên & Tinh gọn Bộ máy**: Sau giai đoạn cao điểm, quy mô tuyển dụng hạ nhiệt về {min_v:,.0f} nhân sự (năm {min_t}) và duy trì quanh mức bình quân {mean_val:,.0f} người/năm, phản ánh bước chuyển từ tuyển ồ ạt sang nâng cao chất lượng và ổn định đội ngũ."
                else:
                    h1 = f"• **Đột phá Tăng trưởng & Mở rộng Thị phần ({spike_t})**: Mức tăng trưởng +{spike_pct:.1f}% (đạt {_format_insight_currency(spike_v, val_col)}) chứng minh hiệu quả cộng hưởng từ các sáng kiến trọng tâm và mở rộng quy mô hoạt động trong giai đoạn này."
                    h2 = f"• **Chu kỳ Biến động & Ổn định Dài hạn**: Sự dịch chuyển từ mức sàn {_format_insight_currency(min_v, val_col)} ({min_t}) lên đỉnh {_format_insight_currency(peak_v, val_col)} ({peak_t}) phản ánh chu kỳ thị trường đặc thù, định hình mức nền tảng ổn định quanh giá trị trung bình {_format_insight_currency(mean_val, val_col)}."

            return f"{h1}\n\n{h2}"
        except Exception:
            pass

    # 2. SO SÁNH KHỐI / NHÓM PHÒNG BAN (Department Group: Tech vs Business)
    is_dept_group = (
        "departmentgroup" in cols_str
        or any(k in q_low for k in ["kỹ thuật", "kinh doanh", "technical", "business", "sales, marketing", "development, research"])
    )
    grp_col = next((c for c in cols if "departmentgroup" in str(c).lower() or "group" in str(c).lower()), None)
    if is_dept_group and grp_col and grp_col != val_col:
        try:
            grp_stats = df.groupby(grp_col)[val_col].mean().sort_values(ascending=False)
            if len(grp_stats) >= 2:
                top_grp = format_entity_label(grp_stats.index[0])
                top_grp_v = float(grp_stats.iloc[0])
                bot_grp = format_entity_label(grp_stats.index[1])
                bot_grp_v = float(grp_stats.iloc[1])
                diff_grp = top_grp_v - bot_grp_v
                pct_grp = (diff_grp / bot_grp_v * 100) if bot_grp_v > 0 else 0

                if is_en:
                    h1 = f"• **Revenue Target Pressure & Performance Incentives**: The **{top_grp}** cluster commands a higher compensation level ({top_grp_v:,.2f} vs {bot_grp_v:,.2f} for **{bot_grp}**, a +{pct_grp:.1f}% spread), driven by direct quota accountability, commercial risk, and performance commissions."
                    h2 = f"• **Talent Scarcity & Technical Compensation Models**: The gap of {diff_grp:,.2f} reflects distinct talent structures: commercial roles leverage commission-based market incentives, whereas engineering and research prioritize long-term salary stability and expert technical retention."
                else:
                    h1 = f"• **Áp lực Chỉ tiêu Doanh số & Cơ chế Thưởng Thương mại**: Khối **{top_grp}** đạt mức thu nhập trung bình cao hơn ({top_grp_v:,.2f} so với {bot_grp_v:,.2f} của khối **{bot_grp}**, chênh lệch +{pct_grp:.1f}%), bắt nguồn từ đặc thù gắn liền với chỉ tiêu tăng trưởng doanh thu trực tiếp và chính sách thưởng hoa hồng theo hiệu suất kinh doanh."
                    h2 = f"• **Chi phí Cơ hội & Độ Khan hiếm Kỹ năng Chuyên môn**: Khoảng cách {diff_grp:,.2f} phản ánh chiến lược cân đối nguồn lực: khối thương mại yêu cầu gói đãi ngộ linh hoạt theo thị trường, trong khi khối kỹ thuật/nghiên cứu ưu tiên tính ổn định lâu dài và bảo toàn năng lực công nghệ cốt lõi."
                return f"{h1}\n\n{h2}"
        except Exception:
            pass

    # 3. SO SÁNH PHÒNG BAN, CHỨC DANH, GIỚI TÍNH, SẢN PHẨM HOẶC XẾP HẠNG
    if not name_col:
        name_candidates = [c for c in cat_cols if c != val_col and not _is_metric_or_numeric_column(df, c)]
        name_col = name_candidates[0] if name_candidates else None

    if val_col and not name_col:
        kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
        p_lbl = kpi_info["primary_label"]
        p_fmt = kpi_info["primary_fmt"]
        sec_str = kpi_info["secondary_summary_str"]
        aov_fmt = kpi_info["derived_aov_fmt"]
        aov_lbl = kpi_info["derived_aov_label"]
        if is_en:
            sec_clause = f" across **{sec_str}**" if sec_str else ""
            aov_clause = f" (corresponding to **{aov_lbl}** of **{aov_fmt}**)" if aov_fmt else ""
            h1 = f"• **Macro KPI Composition & Unit Economics**: **{p_lbl}** reached **{p_fmt}**{sec_clause}{aov_clause}, driven by validated transactions meeting the inquiry's filter conditions."
            h2 = f"• **Multi-Dimensional Drill-Down Opportunity**: Because this result is a macro scalar summary, decomposing **{p_fmt}** by product/category, sales channel, and daily/monthly timeline will pinpoint the top revenue drivers."
        else:
            sec_clause = f" đi kèm **{sec_str}**" if sec_str else ""
            aov_clause = f" (tương ứng **{aov_lbl}** đạt **{aov_fmt}**)" if aov_fmt else ""
            h1 = f"• **Cấu trúc Chỉ số Tổng hợp & Hiệu suất Đơn vị**: **{p_lbl}** đạt **{p_fmt}**{sec_clause}{aov_clause}, phản ánh quy mô giao dịch thực chất thỏa mãn điều kiện lọc của truy vấn."
            h2 = f"• **Dư địa Phân rã Đa chiều (Drill-down Analysis)**: Do kết quả đang ở mức tổng hợp vĩ mô, việc bóc tách tiếp **{p_fmt}** theo từng Nhóm món/Sản phẩm, Kênh bán và Chuỗi thời gian sẽ giúp xác định chính xác mũi nhọn đóng góp lớn nhất."
        return f"{h1}\n\n{h2}"
    return _generate_data_grounded_hypotheses_step_3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _generate_data_grounded_hypotheses_step_3(*, _format_insight_currency=None, bot_r=None, c=None, cols_str=None, df=None, h1=None, h2=None, is_en=None, k=None, name_col=None, q_low=None, t_col=None, top_r=None, user_query=None, val_col=None, **_extra):
    if name_col and val_col:
        _vx_rf, _vx_rv = __generate_data_grounded_hypotheses_step_3_blk_1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
    return __generate_data_grounded_hypotheses_step_3_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def __generate_data_grounded_hypotheses_step_3_blk_1(*, _format_insight_currency=None, bot_r=None, c=None, cols_str=None, df=None, h1=None, h2=None, is_en=None, k=None, name_col=None, q_low=None, t_col=None, top_r=None, user_query=None, val_col=None, **_extra):
    try:
        return ___generate_data_grounded_hypotheses_step_3_blk_1_blk_1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    except Exception:
        pass
    return (False, None)

