from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1(*, _is_pct_measure=None, _m_col_lower=None, avg_val=None, c=None, card2_title=None, curr_suffix=None, curr_symbol=None, df=None, dim_unit=None, entity_name=None, is_comparison_query=None, is_currency=None, is_en=None, is_top_query=None, k=None, label_cols=None, m_clean=None, m_col=None, m_low=None, max_idx=None, measure_cols=None, min_idx=None, min_val=None, re=None, scope_suffix=None, sign=None, t_val=None, target_idx=None, total_rows=None, uq_low=None, user_query=None, v=None, valid_vals=None, **_extra):
    avg_val = valid_vals.mean()
    max_idx = valid_vals.idxmax()
    min_idx = valid_vals.idxmin()
    peak_val = df.loc[max_idx, m_col]
    min_val = df.loc[min_idx, m_col]

    # Lấy nhãn đối tượng đầy đủ
    _, label_series, _ = pick_label_column(df, label_cols)
    if label_series is None:
        # Nếu không có cột nhãn text/danh mục, tìm cột thời gian/chiều còn lại (Year, Date...)
        other_cols = [c for c in df.columns if c != m_col]
        if other_cols:
            label_series = df[other_cols[0]]

    if label_series is not None and max_idx in label_series.index:
        peak_label = format_entity_label(label_series.loc[max_idx])
    elif label_cols:
        peak_label = format_entity_label(df.loc[max_idx, label_cols[0]])
    else:
        peak_label = f"#{max_idx + 1}"

    if label_series is not None and min_idx in label_series.index:
        min_label = format_entity_label(label_series.loc[min_idx])
    elif label_cols:
        min_label = format_entity_label(df.loc[min_idx, label_cols[0]])
    else:
        min_label = f"#{min_idx + 1}"

    def _fmt_kpi_val(v, compact=True):
        try:
            fv = float(v)
            if _is_pct_measure:
                return f"{fv:,.2f}%"
            if compact:
                if abs(fv) >= 1_000_000_000:
                    unit = " Tỷ" if not is_en else "B"
                    return f"{curr_symbol}{fv / 1_000_000_000:,.2f}{unit}{curr_suffix}"
                elif abs(fv) >= 10_000_000 or (abs(fv) >= 1_000_000 and is_currency):
                    unit = " Tr" if not is_en else "M"
                    return f"{curr_symbol}{fv / 1_000_000:,.2f}{unit}{curr_suffix}"
            if fv.is_integer() or fv > 100:
                return f"{curr_symbol}{fv:,.0f}{curr_suffix}"
            return f"{curr_symbol}{fv:,.2f}{curr_suffix}"
        except Exception:
            return str(v)

    def _fmt_kpi_val_full(v):
        try:
            fv = float(v)
            if _is_pct_measure:
                return f"{fv:,.2f}%"
            if fv.is_integer() or fv > 100:
                return f"{curr_symbol}{fv:,.0f}{curr_suffix}"
            return f"{curr_symbol}{fv:,.2f}{curr_suffix}"
        except Exception:
            return str(v)

    # Phát hiện measure là duration (years/tenure/thâm niên) để thêm đơn vị " Năm"
    _is_years_measure = any(k in _m_col_lower for k in [
        "years", "year_as", "yearsas", "tenure", "thâm niên", "tham_nien",
        "service", "thamnien", "promotion", "thăng chức"
    ])
    _is_raises_measure = any(k in _m_col_lower for k in [
        "raisecount", "raise_count", "numberofincreases", "salaryincreases", "salary_increases",
        "lần tăng", "số lần", "raises", "num_raises",
    ])
    _is_appointment_measure = any(k in _m_col_lower for k in [
        "newtitleappointments", "new_title_appointments", "titleappointments", "title_appointments",
        "titleassignments", "title_assignments", "appointedemployees", "appointed_employees",
        "bổ nhiệm", "chức danh mới",
    ])
    _is_dept_count_measure = any(k in _m_col_lower for k in [
        "departmentcount", "department_count", "dept_count", "deptcount", "phòng ban"
    ])
    _year_unit = (" Năm" if not is_en else " Years") if _is_years_measure else (
        (" Lần" if not is_en else " times") if _is_raises_measure else (
            (" Lượt" if not is_en else " turns") if _is_appointment_measure else (
                (" Phòng" if not is_en else " Depts") if _is_dept_count_measure else ""
            )
        )
    )

    fmt_avg = _fmt_kpi_val(avg_val) + _year_unit
    fmt_peak = _fmt_kpi_val(peak_val) + _year_unit
    fmt_min = _fmt_kpi_val(min_val) + _year_unit

    # Kiểm tra xem m_col có phải là giá trị trung bình/tỷ lệ/min/max hoặc duration (để tránh lỗi cộng dồn thống kê)
    is_avg_or_rate = any(k in m_col.lower() for k in [
        "avg", "average", "mean", "trung_bình", "trung bình", "rate", "ratio", "pct", "percent",
        "tỷ_lệ", "tỷ lệ", "tỉ_lệ", "tỉ lệ", "tỉ_trọng", "tỉ trọng", "tỷ_trọng", "tỷ trọng",
        "phần trăm", "phan_tram", "share", "contribution", "max", "min",
        "profitmargin", "profit_margin", "profitperbox", "profit_per_box", "margin", "revenueperbox",
        # Duration/Tenure/Count per person measures — KHÔNG nên cộng tổng
        "years", "yearsas", "year_as", "tenure", "thâm niên", "tham_nien",
        "service", "duration", "thamnien", "departmentcount", "department_count", "dept_count", "promotion"
    ])

    # Kiểm tra xem có phải là chuỗi thời gian (Time-series: Year, Month, Date...)
    dim_cols = [c for c in label_cols if c != m_col] if label_cols else [c for c in df.columns if c != m_col and c not in measure_cols]
    # Các cột phụ trợ ngày tháng (StartDate, EndDate, from_date, to_date...) KHÔNG nên trigger time-series
    _auxiliary_date_keywords = {"startdate", "enddate", "start_date", "end_date",
                                "fromdate", "from_date", "todate", "to_date",
                                "hire_date", "hiredate", "birth_date", "birthdate",
                                "termination_date", "terminationdate"}
    # Các cột tên/nhãn cũng KHÔNG nên trigger time-series
    _name_like_keywords = {"managername", "manager_name", "fullname", "full_name",
                           "empname", "emp_name", "employeename", "employee_name",
                           "deptname", "dept_name", "departmentname", "department_name",
                           "department", "gender", "title", "empno", "emp_no"}
    _exclude_keywords = _auxiliary_date_keywords | _name_like_keywords
    # Từ khoá thời gian dài (an toàn cho substring match)
    _time_long_keywords = ["year", "thang", "tháng", "month", "quarter", "date", "thời gian", "thoi gian", "ngày"]
    # Từ khoá thời gian ngắn (cần exact match hoặc word-boundary để tránh false positive)
    _time_exact_keywords = {"nam", "năm", "quy", "quý"}
    is_time_dim = False
    for c in dim_cols:
        c_lower = str(c).lower().replace(" ", "")
        c_norm = re.sub(r"[^a-z0-9]", "", c_lower)
        # Bỏ qua các cột phụ trợ ngày tháng và cột tên/nhãn
        if c_norm in _exclude_keywords or c_lower in _exclude_keywords:
            continue
        # Check từ khoá dài (substring match OK)
        if any(k in c_lower for k in _time_long_keywords):
            is_time_dim = True
            break
        # Check từ khoá ngắn (exact match trên c_norm)
        if c_norm in _time_exact_keywords:
            is_time_dim = True
            break

    # Nếu tất cả các nhãn trong df là categorical (Phòng ban, Chức danh, Team, Tên nhân viên...), KHÔNG phải chuỗi thời gian
    has_categorical_entity = any(any(k in str(c).lower() for k in ["dept", "department", "phòng", "title", "chức danh", "team", "salesperson", "emp", "name", "tên", "product", "sản phẩm"]) for c in (label_cols or []))
    if has_categorical_entity:
        is_time_dim = False

    # Nếu measure là duration/thâm niên/tenure VÀ truy vấn là ranking → KHÔNG phải time-series
    _is_duration_measure = any(k in str(m_col).lower() for k in [
        "years", "year_as", "yearsas", "tenure", "thâm niên", "tham_nien",
        "service", "duration", "months_as", "monthsas", "promotion"
    ])
    if _is_duration_measure and (is_top_query or total_rows <= 30 or has_categorical_entity):
        is_time_dim = False

    # Kiểm tra xem người dùng có hỏi về một đối tượng cụ thể (ví dụ Customer Service) không
    target_idx = None
    target_name = None
    if user_query and label_series is not None:
        uq_low = user_query.lower()
        for idx, lbl in label_series.items():
            lbl_str = str(lbl).strip()
            if len(lbl_str) >= 3 and lbl_str.lower() in uq_low:
                target_idx = idx
                target_name = lbl_str
                break

    _has_dual_rank_col = any(
        any(k in str(c).lower() for k in ["nhom_xep_hang", "nhóm xếp hạng", "nhomxephang", "rank_group", "rankgroup"])
        for c in df.columns
    )

    col1, col2, col3, col4 = st.columns(4)
    return _sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2(*, _fmt_kpi_val=None, _fmt_kpi_val_full=None, _has_dual_rank_col=None, _is_appointment_measure=None, _is_pct_measure=None, _is_raises_measure=None, _year_unit=None, avg_val=None, c=None, card2_title=None, col1=None, col2=None, col3=None, col4=None, df=None, dim_cols=None, dim_unit=None, entity_name=None, fmt_avg=None, fmt_min=None, fmt_peak=None, is_avg_or_rate=None, is_comparison_query=None, is_currency=None, is_en=None, is_time_dim=None, is_top_query=None, k=None, label_cols=None, label_series=None, m_clean=None, m_col=None, m_low=None, max_idx=None, min_idx=None, min_label=None, min_val=None, peak_label=None, peak_val=None, re=None, scope_suffix=None, sign=None, t_val=None, target_idx=None, target_name=None, total_rows=None, user_query=None, v=None, valid_vals=None, **_extra):
    if ((is_comparison_query and (total_rows <= 3 or (_has_dual_rank_col and total_rows <= 20))) or (_has_dual_rank_col and total_rows <= 20)) and not is_time_dim:
        # Chọn icon phù hợp theo ngữ cảnh
        if is_currency:
            _cmp_icon = "💰"
        elif any(k in m_low for k in ["manager", "quản lý"]):
            _cmp_icon = "👔"
        elif any(k in m_low for k in ["employee", "headcount", "nhân sự", "nhân viên", "quy mô"]):
            _cmp_icon = "👥"
        else:
            _cmp_icon = "📊"

        # Tính chênh lệch
        try:
            _diff = float(peak_val) - float(min_val)
            _ratio = float(peak_val) / float(min_val) if float(min_val) > 0 else 0
            _fmt_diff = _fmt_kpi_val(_diff) + _year_unit
            _fmt_ratio = f"{_ratio:.1f}x"
        except Exception:
            _fmt_diff = "N/A"
            _fmt_ratio = "N/A"

        with col1:
            st.metric(f"🏆 " + ("Lớn nhất" if not is_en else "Largest"), peak_label, delta=fmt_peak)
        with col2:
            st.metric(f"📉 " + ("Nhỏ nhất" if not is_en else "Smallest"), min_label, delta=fmt_min)
        with col3:
            st.metric(f"📊 " + ("Chênh lệch" if not is_en else "Difference"), _fmt_diff, delta=_fmt_ratio)
        with col4:
            st.metric(f"{_cmp_icon} " + (f"TB {m_clean}" if not is_en else f"Avg {m_clean}"), fmt_avg)

    elif is_time_dim:
        # CHUỖI THỜI GIAN THEO NĂM/THÁNG:
        k, v = _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    elif is_avg_or_rate:
        # CỘT TRUNG BÌNH/TỶ LỆ/DURATION: Hiển thị Thống kê tổng hợp khoa học, KHÔNG cộng dồn!
        (k,) = _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    else:
        # CỘT SỐ LƯỢNG/TỔNG QUỸ/TIỀN TỆ TUYỆT ĐỐI: Hiển thị Tổng cộng
        (k,) = _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b1(*, _fmt_kpi_val_full=None, _is_appointment_measure=None, _year_unit=None, avg_val=None, c=None, col1=None, col2=None, col3=None, col4=None, df=None, dim_cols=None, dim_unit=None, fmt_avg=None, fmt_min=None, fmt_peak=None, is_en=None, k=None, m_col=None, m_low=None, max_idx=None, min_idx=None, min_label=None, min_val=None, peak_label=None, peak_val=None, total_rows=None, v=None, **_extra):
    dim_c = dim_cols[0] if dim_cols else "Year"
    dim_vals = df[dim_c].dropna()
    min_dim = str(dim_vals.min()) if not dim_vals.empty else ""
    max_dim = str(dim_vals.max()) if not dim_vals.empty else ""
    is_year_unit = any(k in str(dim_c).lower() for k in ["year", "nam"])
    is_month_unit = any(k in str(dim_c).lower() for k in ["month", "thang", "tháng"])
    dim_unit = ("Năm" if not is_en else "Years") if is_year_unit else (("Tháng" if not is_en else "Months") if is_month_unit else ("Kỳ" if not is_en else "Periods"))
    n_periods = dim_vals.nunique()
    period_display = f"{n_periods} {dim_unit}" if (n_periods < total_rows and n_periods > 0) else f"{total_rows} {dim_unit}"
    range_str = f"{min_dim} – {max_dim}" if min_dim != max_dim else min_dim
    with col1:
        st.metric(
            "📅 " + ("Giai đoạn theo dõi" if not is_en else "Tracking Period"),
            f"{period_display}",
            help=f"Khung thời gian ghi nhận: {range_str}" if range_str else None
        )
    with col2:
        st.metric("📈 " + ("Mức trung bình chuẩn" if not is_en else "Benchmark Average"), fmt_avg, help=_fmt_kpi_val_full(avg_val))
    time_c = None
    for c in df.columns:
        if c != m_col and any(k in str(c).lower() for k in ["tháng", "thang", "month", "năm", "nam", "year", "quý", "quy", "quarter", "ngày", "date"]):
            time_c = c
            break

    entity_col = None
    for c in df.columns:
        if c != m_col and c != time_c and not pd.api.types.is_numeric_dtype(df[c]):
            entity_col = c
            break

    if time_c and entity_col and max_idx in df.index:
        ent_p = str(df.loc[max_idx, entity_col]).strip()
        t_p = str(df.loc[max_idx, time_c]).strip()
        p_disp = f"{ent_p} - {t_p}" if ent_p != t_p else t_p
    else:
        p_str = str(peak_label).strip()
        if p_str.lower().startswith(dim_unit.lower()) or len(p_str) == 4 or "-" in p_str:
            p_disp = p_str
        else:
            p_disp = f"{dim_unit} {p_str}"

    if time_c and entity_col and min_idx in df.index:
        ent_m = str(df.loc[min_idx, entity_col]).strip()
        t_m = str(df.loc[min_idx, time_c]).strip()
        m_disp = f"{ent_m} - {t_m}" if ent_m != t_m else t_m
    else:
        m_str = str(min_label).strip()
        if m_str.lower().startswith(dim_unit.lower()) or len(m_str) == 4 or "-" in m_str:
            m_disp = m_str
        else:
            m_disp = f"{dim_unit} {m_str}"

    with col3:
        full_p = _fmt_kpi_val_full(peak_val) + _year_unit
        st.metric(f"🏆 " + (f"Đỉnh cao nhất ({p_disp})" if not is_en else f"Peak ({p_disp})"), fmt_peak, help=full_p if fmt_peak != full_p else None)
    with col4:
        full_m = _fmt_kpi_val_full(min_val) + _year_unit
        st.metric(f"📉 " + (f"Thấp nhất ({m_disp})" if not is_en else f"Lowest ({m_disp})"), fmt_min, help=full_m if fmt_min != full_m else None)

    # Kiểm tra năm 2002 có bị sụt giảm tự nhiên do dữ liệu ghi nhận 8 tháng không
    if any(str(v) == "2002" for v in dim_vals):
        try:
            row_2002 = df[df[dim_c].astype(str) == "2002"]
            row_2001 = df[df[dim_c].astype(str) == "2001"]
            if not row_2002.empty and not row_2001.empty:
                v02 = float(row_2002[m_col].iloc[0])
                v01 = float(row_2001[m_col].iloc[0])
                if v01 > 0 and v02 < v01 * 0.8:
                    if _is_appointment_measure:
                        note_msg = (
                            "ℹ️ **Lưu ý dữ liệu**: Năm 2002 cơ sở dữ liệu chỉ ghi nhận đến tháng 08/2002 (8 tháng) "
                            "nên số lượt bổ nhiệm ghi nhận thấp hơn tự nhiên so với các năm đủ 12 tháng, không phản ánh sự suy thoái vận hành."
                            if not is_en else
                            "ℹ️ **Data Note**: Year 2002 records only contain data up to August 2002 (8 months), "
                            "causing recorded appointments to appear lower than full 12-month years, not an operational decline."
                        )
                    elif any(k in m_low for k in ["salary", "lương", "budget", "quỹ"]):
                        note_msg = (
                            "ℹ️ **Lưu ý dữ liệu tài chính**: Năm 2002 cơ sở dữ liệu chỉ ghi nhận đến tháng 08/2002 (8 tháng) "
                            "nên tổng quỹ lương bị hụt tự nhiên so với các năm đủ 12 tháng, không phản ánh sự suy thoái kinh doanh."
                            if not is_en else
                            "ℹ️ **Financial Data Note**: Year 2002 records only contain data up to August 2002 (8 months), "
                            "causing an apparent drop compared to full 12-month years, not an actual operational decline."
                        )
                    else:
                        note_msg = (
                            "ℹ️ **Lưu ý dữ liệu**: Năm 2002 cơ sở dữ liệu chỉ ghi nhận đến tháng 08/2002 (8 tháng) "
                            "nên chỉ số ghi nhận bị hụt tự nhiên so với các năm đủ 12 tháng, không phản ánh sự suy thoái vận hành."
                            if not is_en else
                            "ℹ️ **Data Note**: Year 2002 records only contain data up to August 2002 (8 months), "
                            "causing recorded metrics to appear lower than full 12-month years, not an operational decline."
                        )
                    st.caption(note_msg)
        except Exception:
            pass
    return (k, v)

