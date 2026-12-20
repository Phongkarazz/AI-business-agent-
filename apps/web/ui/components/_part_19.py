from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1_s2_b2(*, _fmt_kpi_val=None, _year_unit=None, avg_val=None, c=None, col1=None, col2=None, col3=None, col4=None, df=None, dim_cols=None, entity_name=None, fmt_avg=None, fmt_min=None, fmt_peak=None, is_en=None, is_top_query=None, k=None, label_cols=None, m_col=None, min_label=None, min_val=None, peak_label=None, peak_val=None, re=None, sign=None, t_val=None, target_idx=None, target_name=None, total_rows=None, user_query=None, valid_vals=None, **_extra):
    if is_top_query and total_rows <= 30:
        # --- LAYOUT ĐẶC BIỆT: XẾP HẠNG TOP N (Chức danh / Quản lý / Phòng ban / Nhân sự) ---
        _dim_col = label_cols[0] if label_cols else (dim_cols[0] if dim_cols else "")
        _dim_low = str(_dim_col).lower()
        if any(k in _dim_low for k in ["title", "chức danh", "job"]):
            entity_name = "Chức danh" if not is_en else "Job Titles"
        elif any(k in _dim_low for k in ["dept", "phòng", "department"]):
            entity_name = "Phòng ban" if not is_en else "Departments"
        elif any(k in _dim_low for k in ["manager", "quản lý", "trưởng phòng"]):
            entity_name = "Quản lý" if not is_en else "Managers"
        elif any(k in _dim_low for k in ["customer", "khách hàng"]):
            entity_name = "Khách hàng" if not is_en else "Customers"
        elif any(k in _dim_low for k in ["employee", "nhân sự", "nhân viên", "emp", "name", "salesperson"]):
            entity_name = "Nhân sự" if not is_en else "Employees"
        elif any(k in _dim_low for k in ["product", "sản phẩm", "item"]):
            entity_name = "Sản phẩm" if not is_en else "Products"
        elif any(k in _dim_low for k in ["team", "đội ngũ", "đội"]):
            entity_name = "Đội ngũ" if not is_en else "Teams"
        elif any(k in _dim_low for k in ["country", "geo", "quốc gia", "thị trường"]):
            entity_name = "Quốc gia" if not is_en else "Countries"
        else:
            entity_name = ""

        # Tránh nhận nhầm Top N% thành Top N đối tượng
        _pct_in_q = bool(re.search(r"top\s*\d+\s*(?:%|phần\s*trăm|percent)", (user_query or "").lower()))
        if not _pct_in_q:
            _top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", (user_query or "").lower())
            _req_top_n = int(_top_m.group(1)) if _top_m else None
        else:
            _top_m = None
            _req_top_n = None
        _is_db_capped = bool(_req_top_n and total_rows < _req_top_n)

        card1_title = "🏆 " + ("Xếp hạng" if not is_en else "Ranking")
        card1_val = f"Top {total_rows}" + (f" {entity_name}" if entity_name else "")
        card1_delta = (f"Toàn bộ {total_rows}/{total_rows} trong CSDL" if _is_db_capped else None) if not is_en else (f"All {total_rows}/{total_rows} in DB" if _is_db_capped else None)

        # Tính delta so với giá trị trung bình chuẩn của Top N
        try:
            diff_peak = float(peak_val) - float(avg_val)
            pct_peak = (diff_peak / float(avg_val) * 100) if float(avg_val) > 0 else 0
            sign_p = "+" if diff_peak >= 0 else ""
            delta_peak = f"{sign_p}{pct_peak:.1f}% vs TB"
        except Exception:
            delta_peak = None

        try:
            diff_min = float(min_val) - float(avg_val)
            pct_min = (diff_min / float(avg_val) * 100) if float(avg_val) > 0 else 0
            sign_m = "+" if diff_min >= 0 else ""
            delta_min = f"{sign_m}{pct_min:.1f}% vs TB"
        except Exception:
            delta_min = None

        with col1:
            st.metric(card1_title, card1_val, delta=card1_delta, help=f"CSDL có tổng cộng {total_rows} {entity_name.lower()}, đã hiển thị đầy đủ 100% dữ liệu." if _is_db_capped else None)
        with col2:
            st.metric("📊 " + (f"TB Top {total_rows}" if not is_en else f"Avg Top {total_rows}"), fmt_avg)
        with col3:
            st.metric(f"🥇 " + (f"#1 {peak_label}" if not is_en else f"#1 {peak_label}"), fmt_peak, delta=delta_peak)
        with col4:
            st.metric(f"🏅 " + (f"#{total_rows} {min_label}" if not is_en else f"#{total_rows} {min_label}"), fmt_min, delta=delta_min)
    elif target_idx is not None and target_idx in valid_vals.index:
        # --- LAYOUT ĐẶC BIỆT: ĐỐI TƯỢNG MỤC TIÊU VS CÁC ĐỐI TƯỢNG KHÁC ---
        t_val = df.loc[target_idx, m_col]
        fmt_t_val = _fmt_kpi_val(t_val) + _year_unit
        rank = int((valid_vals > t_val).sum()) + 1
        diff_vs_avg = float(t_val) - float(avg_val)
        pct_vs_avg = ((float(t_val) - float(avg_val)) / float(avg_val) * 100) if float(avg_val) > 0 else 0
        sign = "+" if diff_vs_avg >= 0 else ""
        delta_vs_avg = f"{sign}{pct_vs_avg:.1f}% vs TB"

        with col1:
            st.metric(f"🎯 {target_name}", fmt_t_val, delta=f"Hạng {rank}/{total_rows}")
        with col2:
            st.metric(f"📈 " + ("Mức trung bình chuẩn" if not is_en else "Benchmark Average"), fmt_avg, delta=delta_vs_avg)
        with col3:
            st.metric(f"🏆 " + ("Dẫn đầu (Cao nhất)" if not is_en else "Highest"), peak_label, delta=f"{fmt_peak}")
        with col4:
            st.metric(f"📉 " + ("Thấp nhất" if not is_en else "Lowest"), min_label, delta=f"{fmt_min}", delta_color="off")
    else:
        _dim_col = label_cols[0] if label_cols else (dim_cols[0] if dim_cols else next((c for c in df.columns if c != m_col), ""))
        _dim_low = str(_dim_col).lower()
        if any(k in _dim_low for k in ["ngay", "ngày", "date", "day"]):
            _card1_title = "📅 " + ("Số ngày" if not is_en else "Days")
            _card1_val = f"{total_rows} Ngày" if not is_en else f"{total_rows} Days"
        elif any(k in _dim_low for k in ["thang", "tháng", "month"]):
            _card1_title = "📅 " + ("Số tháng" if not is_en else "Months")
            _card1_val = f"{total_rows} Tháng" if not is_en else f"{total_rows} Months"
        elif any(k in _dim_low for k in ["quy", "quý", "quarter"]):
            _card1_title = "📅 " + ("Số quý" if not is_en else "Quarters")
            _card1_val = f"{total_rows} Quý" if not is_en else f"{total_rows} Quarters"
        elif any(k in _dim_low for k in ["dept", "phòng", "department"]):
            _card1_title = "🏢 " + ("Số phòng ban" if not is_en else "Departments")
            _card1_val = f"{total_rows} Phòng"
        elif any(k in _dim_low for k in ["title", "chức danh", "job"]):
            _card1_title = "💼 " + ("Số chức danh" if not is_en else "Job Titles")
            _card1_val = f"{total_rows} Chức danh"
        elif any(k in _dim_low for k in ["manager", "quản lý", "trưởng phòng"]):
            _card1_title = "👔 " + ("Số quản lý" if not is_en else "Managers")
            _card1_val = f"{total_rows:,} Người"
        elif any(k in _dim_low for k in ["employee", "nhân sự", "nhân viên", "emp", "name"]):
            _card1_title = "👥 " + ("Số nhân sự" if not is_en else "Employees")
            _card1_val = f"{total_rows:,} Người"
        else:
            _card1_title = "📋 " + ("Số đối tượng so sánh" if not is_en else "Comparing Entities")
            _card1_val = f"{total_rows:,}"

        _b_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["benchmark", "companyavg", "company_avg", "companyaverage", "overall_avg", "overallavg"])]
        if _b_cols:
            try:
                _b_val = float(df[_b_cols[0]].dropna().iloc[0])
                _fmt_bench = _fmt_kpi_val(_b_val)
                _bench_label = "Ngưỡng chuẩn toàn công ty" if not is_en else "Company Benchmark"
            except Exception:
                _fmt_bench = fmt_avg
                _bench_label = "Mức trung bình" if not is_en else "Average"
        else:
            _fmt_bench = fmt_avg
            _bench_label = "Mức trung bình" if not is_en else "Average"

        with col1:
            st.metric(_card1_title, _card1_val)
        with col2:
            st.metric(f"📈 {_bench_label}", _fmt_bench)
        with col3:
            st.metric(f"🏆 " + ("Dẫn đầu (Cao nhất)" if not is_en else "Highest"), peak_label, delta=f"{fmt_peak}")
        with col4:
            st.metric(f"📉 " + ("Thấp nhất" if not is_en else "Lowest"), min_label, delta=f"{fmt_min}", delta_color="off")
    return (k,)

