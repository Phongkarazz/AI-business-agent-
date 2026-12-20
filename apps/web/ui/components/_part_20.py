from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b3(*, _fmt_kpi_val=None, _is_pct_measure=None, _is_raises_measure=None, avg_val=None, c=None, card2_title=None, col1=None, col2=None, col3=None, col4=None, df=None, dim_cols=None, fmt_avg=None, fmt_peak=None, is_comparison_query=None, is_currency=None, is_en=None, is_top_query=None, k=None, label_cols=None, label_series=None, m_clean=None, m_col=None, m_low=None, max_idx=None, min_label=None, min_val=None, peak_label=None, peak_val=None, re=None, scope_suffix=None, sign=None, t_val=None, target_idx=None, target_name=None, total_rows=None, user_query=None, valid_vals=None, **_extra):
    _unassigned_keywords = ["(chưa phân nhóm)", "(chưa xác định)", "(unassigned)", "chưa phân nhóm", "chưa xác định", "unassigned", "(trống)", "none", "n/a", ""]
    _dim_col = label_cols[0] if label_cols else (dim_cols[0] if dim_cols else next((c for c in df.columns if c != m_col), ""))
    if _dim_col and _dim_col in df.columns:
        is_unassigned_mask = df[_dim_col].astype(str).str.strip().str.lower().isin(_unassigned_keywords)
    else:
        is_unassigned_mask = pd.Series([False] * len(df), index=df.index)

    has_unassigned = bool(is_unassigned_mask.any())
    real_rows_count = int((~is_unassigned_mask).sum())
    unassigned_measure_sum = float(valid_vals[is_unassigned_mask].sum()) if has_unassigned else 0

    total_val = valid_vals.sum()
    fmt_total = _fmt_kpi_val(total_val)

    is_hc_measure = any(k in m_low for k in ["employee", "headcount", "nhân sự", "nhân viên", "hires", "tuyển dụng", "quy mô", "slngnhnvin", "totalemployees"]) and not is_currency
    if is_hc_measure:
        fmt_total = f"{int(total_val):,} Người"
        dim_first = str(label_cols[0] if label_cols else "").lower()
        if has_unassigned and real_rows_count > 0:
            real_team_vals = valid_vals[~is_unassigned_mask]
            real_avg = float(real_team_vals.mean()) if not real_team_vals.empty else avg_val
            fmt_avg = f"{real_avg:.1f} Người/Đội" if any(k in dim_first for k in ["team", "đội"]) else f"{real_avg:.1f} Người"
        else:
            fmt_avg = f"{avg_val:.1f} Người/Đội" if any(k in dim_first for k in ["team", "đội"]) else f"{avg_val:.1f} Người"
        peak_delta_val = f"{int(peak_val):,} Người"
    elif _is_raises_measure:
        _u_raise = " Lần" if not is_en else " times"
        fmt_total = f"{int(total_val):,}{_u_raise}"
        fmt_avg = f"{avg_val:.1f}{_u_raise}"
        peak_delta_val = f"{int(peak_val):,}{_u_raise}"
    elif any(k in m_low for k in ["order", "đơn hàng", "đơn"]):
        _u_ord = " Đơn" if not is_en else " Orders"
        fmt_total = f"{int(total_val):,}{_u_ord}"
        dim_first = str(label_cols[0] if label_cols else "").lower()
        dim_unit_str = "/Chức danh" if any(k in dim_first for k in ["title", "chức danh", "job"]) else ("/Đối tượng" if not is_en else "/Entity")
        fmt_avg = f"{avg_val:.1f}{_u_ord}{dim_unit_str}" if not is_en else f"{avg_val:.1f}{_u_ord}/Entity"
        peak_delta_val = f"{int(peak_val):,}{_u_ord}"
    else:
        if has_unassigned and real_rows_count > 0:
            real_vals = valid_vals[~is_unassigned_mask]
            real_avg = float(real_vals.mean()) if not real_vals.empty else avg_val
            fmt_avg = _fmt_kpi_val(real_avg)
        else:
            fmt_avg = _fmt_kpi_val(avg_val)
        peak_delta_val = f"{fmt_peak}"

    # Nếu đối tượng dẫn đầu vô tình là nhóm Chưa phân bổ, ưu tiên lấy đối tượng chính thức dẫn đầu
    if has_unassigned and max_idx in is_unassigned_mask.index and is_unassigned_mask.loc[max_idx]:
        real_valid = valid_vals[~is_unassigned_mask]
        if not real_valid.empty:
            real_max_idx = real_valid.idxmax()
            peak_val = df.loc[real_max_idx, m_col]
            peak_label = format_entity_label(label_series.loc[real_max_idx]) if (label_series is not None and real_max_idx in label_series.index) else format_entity_label(df.loc[real_max_idx, label_cols[0]])
            if is_hc_measure:
                peak_delta_val = f"{int(peak_val):,} Người"
            else:
                peak_delta_val = _fmt_kpi_val(peak_val)

    # Tránh lặp từ "Tổng Total ..."
    prefix = "Tổng " if not is_en else "Total "
    if m_clean.lower().startswith("total ") or m_clean.lower().startswith("tổng ") or m_clean.lower().startswith("số lượng "):
        clean_card_title = m_clean
    else:
        clean_card_title = prefix + m_clean

    # Chọn icon phù hợp theo ngữ cảnh dữ liệu
    if is_currency:
        card_icon = "💰 "
    elif any(k in m_low for k in ["bổ nhiệm", "chức danh", "appointment", "assignment"]):
        card_icon = "🎖️ "
    elif any(k in m_low for k in ["manager", "quản lý", "trưởng phòng"]):
        card_icon = "👔 "
    elif any(k in m_low for k in ["employee", "headcount", "nhân sự", "nhân viên", "hires", "tuyển dụng", "quy mô", "slngnhnvin"]):
        card_icon = "👥 "
    elif any(k in m_low for k in ["raisecount", "lần tăng", "raise"]):
        card_icon = "📈 "
    else:
        card_icon = "📊 "

    if target_idx is not None and target_idx in valid_vals.index:
        t_val = df.loc[target_idx, m_col]
        fmt_t_val = _fmt_kpi_val(t_val)
        rank = int((valid_vals > t_val).sum()) + 1
        diff_vs_avg = float(t_val) - float(avg_val)
        pct_vs_avg = ((float(t_val) - float(avg_val)) / float(avg_val) * 100) if float(avg_val) > 0 else 0
        sign = "+" if diff_vs_avg >= 0 else ""
        delta_vs_avg = f"{sign}{pct_vs_avg:.1f}% vs TB"

        with col1:
            st.metric(f"🎯 {target_name}", fmt_t_val, delta=f"Hạng {rank}/{total_rows}")
        with col2:
            st.metric(f"📈 " + ("Trung bình" if not is_en else "Average"), fmt_avg, delta=delta_vs_avg)
        with col3:
            st.metric(f"{card_icon}{clean_card_title}{scope_suffix}", fmt_total)
        with col4:
            st.metric(f"🏆 " + ("Đỉnh cao nhất" if not is_en else "Peak Record"), peak_label, delta=peak_delta_val)
    else:
        display_rows_count = real_rows_count if (has_unassigned and real_rows_count > 0) else total_rows
        card1_delta = f"+ {int(unassigned_measure_sum):,} chưa phân đội" if (is_hc_measure and unassigned_measure_sum > 0) else (f"+ {int(unassigned_measure_sum):,} chưa phân loại" if (has_unassigned and unassigned_measure_sum > 0) else None)
        _is_db_capped = False
        _req_top_n = None
        _entity_top = ""

        with col1:
            if is_top_query and total_rows <= 30:
                _dim_low = str(_dim_col).lower()
                if any(k in _dim_low for k in ["dept", "phòng", "department"]):
                    _entity_top = " Phòng ban" if not is_en else " Departments"
                elif any(k in _dim_low for k in ["team", "đội ngũ", "đội"]):
                    _entity_top = " Đội ngũ" if not is_en else " Teams"
                elif any(k in _dim_low for k in ["country", "geo", "quốc gia", "thị trường"]):
                    _entity_top = " Quốc gia" if not is_en else " Countries"
                elif any(k in _dim_low for k in ["product", "sản phẩm"]):
                    _entity_top = " Sản phẩm" if not is_en else " Products"
                elif any(k in _dim_low for k in ["customer", "khách hàng"]):
                    _entity_top = " Khách hàng" if not is_en else " Customers"
                elif any(k in _dim_low for k in ["title", "chức danh", "job"]):
                    _entity_top = " Chức danh" if not is_en else " Job Titles"
                elif any(k in _dim_low for k in ["manager", "quản lý"]):
                    _entity_top = " Quản lý" if not is_en else " Managers"
                elif any(k in _dim_low for k in ["employee", "nhân sự", "nhân viên", "name", "tên", "salesperson"]):
                    _entity_top = " Nhân sự" if not is_en else " Employees"
                else:
                    _entity_top = ""
                
                # Tránh nhận nhầm Top N% thành Top N đối tượng
                _pct_in_q2 = bool(re.search(r"top\s*\d+\s*(?:%|phần\s*trăm|percent)", (user_query or "").lower()))
                if not _pct_in_q2:
                    _top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", (user_query or "").lower())
                    _req_top_n = int(_top_m.group(1)) if _top_m else None
                else:
                    _top_m = None
                    _req_top_n = None
                _is_db_capped = bool(_req_top_n and display_rows_count < _req_top_n)
                _card1_top_delta = (f"Toàn bộ {display_rows_count}/{display_rows_count} trong CSDL" if _is_db_capped else card1_delta) if not is_en else (f"All {display_rows_count}/{display_rows_count} in DB" if _is_db_capped else card1_delta)

                if is_comparison_query and total_rows == 2:
                    st.metric("⚖️ " + ("So sánh Đối chiếu" if not is_en else "Min-Max Comparison"), f"2{_entity_top}")
                else:
                    st.metric("🏆 " + ("Xếp hạng" if not is_en else "Ranking"), f"Top {display_rows_count}{_entity_top}", delta=_card1_top_delta, help=f"CSDL có tổng cộng {display_rows_count}{_entity_top.lower()}, đã hiển thị đầy đủ 100% dữ liệu." if _is_db_capped else None)
            else:
                _dim_low = str(_dim_col).lower()
                if any(k in _dim_low for k in ["ngay", "ngày", "date", "day"]):
                    _card1_title = "📅 " + ("Số ngày" if not is_en else "Days")
                    _card1_val = f"{display_rows_count} Ngày" if not is_en else f"{display_rows_count} Days"
                elif any(k in _dim_low for k in ["thang", "tháng", "month"]):
                    _card1_title = "📅 " + ("Số tháng" if not is_en else "Months")
                    _card1_val = f"{display_rows_count} Tháng" if not is_en else f"{display_rows_count} Months"
                elif any(k in _dim_low for k in ["quy", "quý", "quarter"]):
                    _card1_title = "📅 " + ("Số quý" if not is_en else "Quarters")
                    _card1_val = f"{display_rows_count} Quý" if not is_en else f"{display_rows_count} Quarters"
                elif any(k in _dim_low for k in ["dept", "phòng", "department"]):
                    _card1_title = "🏢 " + ("Số phòng ban" if not is_en else "Departments")
                    _card1_val = f"{display_rows_count} Phòng"
                elif any(k in _dim_low for k in ["team", "đội ngũ", "đội"]):
                    _card1_title = "👥 " + ("Số đội ngũ" if not is_en else "Teams")
                    _card1_val = f"{display_rows_count} Đội ngũ"
                elif any(k in _dim_low for k in ["country", "geo", "quốc gia", "thị trường"]):
                    _card1_title = "🌍 " + ("Số thị trường" if not is_en else "Markets")
                    _card1_val = f"{display_rows_count} Quốc gia"
                elif any(k in _dim_low for k in ["city", "thành phố"]):
                    _card1_title = "🏙️ " + ("Số thành phố" if not is_en else "Cities")
                    _card1_val = f"{display_rows_count:,} Thành phố"
                elif any(k in _dim_low for k in ["product", "sản phẩm"]):
                    _card1_title = "🍫 " + ("Số sản phẩm" if not is_en else "Products")
                    _card1_val = f"{display_rows_count} Sản phẩm"
                elif any(k in _dim_low for k in ["customer", "khách hàng"]):
                    _card1_title = "👤 " + ("Số khách hàng" if not is_en else "Customers")
                    _card1_val = f"{display_rows_count} Khách hàng"
                elif any(k in _dim_low for k in ["title", "chức danh", "job"]):
                    _card1_title = "💼 " + ("Số chức danh" if not is_en else "Job Titles")
                    _card1_val = f"{display_rows_count} Chức danh"
                elif any(k in _dim_low for k in ["year", "năm", "hireyear"]):
                    _card1_title = "📅 " + ("Giai đoạn" if not is_en else "Period")
                    _card1_val = f"{display_rows_count} Năm"
                elif any(k in _dim_low for k in ["name", "tên", "employee", "nhân viên", "nhân sự", "salesperson"]):
                    _card1_title = "👥 " + ("Số nhân sự" if not is_en else "Employees")
                    _card1_val = f"{display_rows_count:,} Người"
                else:
                    _card1_title = "📋 " + ("Tổng số đối tượng" if not is_en else "Total Entities")
                    _card1_val = f"{display_rows_count:,}"
                st.metric(_card1_title, _card1_val, delta=card1_delta)
        card2_title = f"{card_icon}{clean_card_title}{scope_suffix}"
        card2_delta = None
        pct_cols_for_c2 = [c for c in df.columns if any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "contribution", "tỷ trọng"])]
        if pct_cols_for_c2:
            try:
                sum_p = float(pd.to_numeric(df[pct_cols_for_c2[0]], errors="coerce").dropna().sum())
                if 0 < sum_p < 95.0:
                    card2_title = f"{card_icon}{clean_card_title} (Top {display_rows_count})"
                    card2_delta = f"Chiếm {sum_p:.2f}% toàn hệ thống" if not is_en else f"{sum_p:.2f}% of system total"
            except Exception:
                pass

        with col2:
            st.metric(card2_title, fmt_total, delta=card2_delta, help=f"Tổng số liệu trên toàn bộ {display_rows_count} đối tượng" if not is_en else f"Total aggregated across all {display_rows_count} records")
        with col3:
            if is_comparison_query and total_rows == 2:
                peak_title = "🥇 " + ("Lớn nhất" if not is_en else "Largest")
                st.metric(peak_title, peak_label, delta=peak_delta_val)
            else:
                st.metric(f"📈 " + ("Trung bình" if not is_en else "Average"), fmt_avg, help=f"Mức trung bình trên mỗi đối tượng" if not is_en else "Average per entity")
        with col4:
            if is_comparison_query and total_rows == 2:
                min_delta_val = f"{int(min_val):,} Người" if is_hc_measure else f"{_fmt_kpi_val(min_val)}"
                min_title = "📉 " + ("Nhỏ nhất" if not is_en else "Smallest")
                st.metric(min_title, min_label, delta=min_delta_val)
            else:
                peak_title = "🏆 " + ("Đội lớn nhất" if (is_hc_measure and any(k in str(label_cols[0] if label_cols else "").lower() for k in ["team", "đội"])) else ("Đỉnh cao nhất" if not is_en else "Peak Record"))
                clean_peak_label = peak_label
                pct_cols_for_peak = [c for c in df.columns if any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "contribution", "tỷ trọng"])]
                if pct_cols_for_peak and max_idx in df.index and not _is_pct_measure:
                    try:
                        peak_pct_val = float(df.loc[max_idx, pct_cols_for_peak[0]])
                        if 0 < peak_pct_val <= 100:
                            peak_delta_val = f"{peak_delta_val} ({peak_pct_val:.2f}%)"
                    except Exception:
                        pass
                st.metric(peak_title, clean_peak_label, delta=peak_delta_val, help=f"Đối tượng dẫn đầu: {peak_label} ({peak_delta_val})" if not is_en else f"Leading record: {peak_label} ({peak_delta_val})")

        if _is_db_capped and _req_top_n:
            _entity_name = _entity_top.strip() or ("đối tượng" if not is_en else "items")
            st.caption(
                f"ℹ️ **Lưu ý dữ liệu**: Yêu cầu xếp hạng **Top {_req_top_n} {_entity_name}**, tuy nhiên toàn bộ cơ sở dữ liệu hiện có tổng cộng **{display_rows_count} {_entity_name}**. Bảng xếp hạng trên đã hiển thị đầy đủ **100% ({display_rows_count}/{display_rows_count})** dữ liệu hiện có trong hệ thống."
                if not is_en else
                f"ℹ️ **Data Notice**: Top {_req_top_n} {_entity_name} requested, but the database contains a total of {display_rows_count} {_entity_name}. The ranking displays all 100% ({display_rows_count}/{display_rows_count}) available records."
            )

        if has_unassigned and unassigned_measure_sum > 0:
            pct_unassigned = (unassigned_measure_sum / total_val * 100.0) if total_val > 0 else 0
            st.caption(
                f"ℹ️ **Lưu ý nhân sự**: Cơ sở dữ liệu ghi nhận có {int(unassigned_measure_sum):,} nhân sự ({pct_unassigned:.1f}%) "
                f"chưa được gán Đội ngũ (trường `Team` đang để trống trong bảng `people`)."
                if not is_en else
                f"ℹ️ **HR Note**: Database records show {int(unassigned_measure_sum):,} employees ({pct_unassigned:.1f}%) "
                f"currently unassigned to any business Team (field `Team` is blank in `people` table)."
            )

        # Đối với tập dữ liệu phân tán cao trên nhiều thực thể (như hàng trăm thành phố)
        pct_cols_cands = [c for c in df.columns if any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "contribution", "tỷ trọng"])]
        if total_rows > 30 and pct_cols_cands and any(k in (user_query or "").lower() for k in ["tỷ lệ", "tỉ lệ", "đóng góp", "tỷ trọng", "tỉ trọng", "phần trăm"]):
            try:
                p_s = pd.to_numeric(df[pct_cols_cands[0]], errors="coerce").dropna()
                if not p_s.empty and float(p_s.max()) < 1.0:
                    top10_share = float(p_s.head(10).sum())
                    top1_name = str(df[label_cols[0]].iloc[0]) if label_cols else "Đối tượng dẫn đầu"
                    st.caption(
                        f"ℹ️ **Đặc tính thị trường**: Cơ sở dữ liệu ghi nhận mức độ phân tán cao trải dài trên **{total_rows:,}** thành phố/thực thể. "
                        f"Thực thể dẫn đầu (**{top1_name}**) đóng góp **{p_s.max():.2f}%**, và Top 10 đóng góp lũy kế **{top10_share:.2f}%** tổng doanh thu. "
                        f"Biểu đồ bên dưới mặc định hiển thị Top 15 để đảm bảo trực quan rõ nét."
                        if not is_en else
                        f"ℹ️ **Market Distribution**: High fragmentation across **{total_rows:,}** entities. "
                        f"The leading entity (**{top1_name}**) accounts for **{p_s.max():.2f}%**, with the Top 10 cumulatively generating **{top10_share:.2f}%**. "
                        f"Chart defaults to Top 15 for optimal visual clarity."
                    )
            except Exception:
                pass
    return (k,)


def _sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s3(*, k=None, v=None, **_extra):
    st.write("")
    return (k, v)


def _sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s3(**_extra):
    return (False, None)

