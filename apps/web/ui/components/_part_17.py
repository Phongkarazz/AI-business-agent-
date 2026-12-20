from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_sp_render_executive_kpi_cards_impl_s16_b1(*, avg_val=None, c=None, card2_title=None, df=None, dim_unit=None, entity_name=None, is_en=None, k=None, label_cols=None, m_col=None, max_idx=None, measure_cols=None, min_idx=None, min_val=None, p_col=None, re=None, sign=None, sql_query=None, t_val=None, target_idx=None, top_p_val=None, total_rows=None, uq_low=None, user_query=None, v=None, **_extra):
    _uq_low = (user_query or "").lower()

    # KIỂM TRA ĐẶC BIỆT: Báo cáo P&L (Doanh thu - Chi phí - Lợi nhuận)
    rev_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["tổng doanh thu", "doanh thu", "totalsales", "total_sales", "revenue"])]
    cost_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["tổng chi phí", "chi phí", "cost", "giá vốn", "cogs", "totalcost"])]
    profit_cands = [c for c in measure_cols if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%", "per box", "hộp"])]

    if rev_cands and cost_cands and profit_cands:
        r_col = rev_cands[0]
        c_col = cost_cands[0]
        p_col = profit_cands[0]
        
        tot_rev = float(pd.to_numeric(df[r_col], errors="coerce").sum() or 0)
        tot_cost = float(pd.to_numeric(df[c_col], errors="coerce").sum() or 0)
        tot_profit = float(pd.to_numeric(df[p_col], errors="coerce").sum() or 0)
        avg_margin = (tot_profit * 100.0 / tot_rev) if tot_rev > 0 else 0.0

        p_vals = pd.to_numeric(df[p_col], errors="coerce")
        top_p_idx = p_vals.idxmax() if not p_vals.dropna().empty else df.index[0]
        min_p_idx = p_vals.idxmin() if not p_vals.dropna().empty else df.index[-1]
        
        p_label_col = next((c for c in label_cols if "nhóm xếp hạng" not in str(c).lower() and "rankgroup" not in str(c).lower()), label_cols[0] if label_cols else (df.columns[0] if not df.empty else "Sản Phẩm"))
        top_p_name = str(df.loc[top_p_idx, p_label_col])
        top_p_val = float(p_vals.loc[top_p_idx]) if not p_vals.dropna().empty else 0.0
        min_p_name = str(df.loc[min_p_idx, p_label_col])
        min_p_val = float(p_vals.loc[min_p_idx]) if not p_vals.dropna().empty else 0.0

        has_rank_group = any("nhóm xếp hạng" in str(c).lower() or "rankgroup" in str(c).lower() for c in df.columns)
        is_dual_pnl = has_rank_group or (
            any(k in _uq_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "highest", "top"])
            and any(k in _uq_low for k in ["thấp nhất", "nhỏ nhất", "ít nhất", "lowest", "bottom"])
        )

        entity_lbl = "sản phẩm" if any(k in _uq_low for k in ["sản phẩm", "product"]) else ("quốc gia" if any(k in _uq_low for k in ["quốc gia", "country", "thị trường"]) else ("đội ngũ" if any(k in _uq_low for k in ["team", "đội"]) else ("nhân viên" if any(k in _uq_low for k in ["nhân viên", "salesperson"]) else "đối tượng")))

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.metric(
                "💰 " + ("Tổng Doanh Thu" if not is_en else "Total Revenue"),
                f"${tot_rev:,.0f}",
                delta=f"{total_rows} {entity_lbl}"
            )
        with k2:
            st.metric(
                "💵 " + ("Lợi Nhuận Ròng" if not is_en else "Net Profit"),
                f"${tot_profit:,.0f}",
                delta=f"{avg_margin:.1f}% " + ("biên LN" if not is_en else "margin")
            )
        with k3:
            st.metric(
                "🏆 " + ("Dẫn Đầu Lợi Nhuận" if not is_en else "Highest Profit"),
                top_p_name,
                delta=f"${top_p_val:,.0f}"
            )
        with k4:
            if is_dual_pnl and total_rows >= 2:
                st.metric(
                    "🔻 " + ("Thấp Nhất Nhóm" if not is_en else "Lowest Profit"),
                    min_p_name,
                    delta=f"${min_p_val:,.0f}",
                    delta_color="inverse"
                )
            else:
                st.metric(
                    "📉 " + ("Tổng Chi Phí" if not is_en else "Total Cost"),
                    f"${tot_cost:,.0f}",
                    delta=f"{(tot_cost * 100.0 / tot_rev):.1f}% " + ("doanh thu" if not is_en else "of rev"),
                    delta_color="inverse"
                )
        if is_dual_pnl and total_rows >= 2:
            st.caption(
                f"ℹ️ **Đối chiếu 2 đầu cực trị ({total_rows} {entity_lbl})**: Dẫn đầu lợi nhuận là **{top_p_name}** (**\\${top_p_val:,.0f}**) và thấp nhất là **{min_p_name}** (**\\${min_p_val:,.0f}**, chênh lệch **\\${(top_p_val - min_p_val):,.0f}**). Tổng lợi nhuận ròng của {total_rows} {entity_lbl} đạt **\\${tot_profit:,.0f}** trên doanh thu **\\${tot_rev:,.0f}** (Biên LN bình quân **{avg_margin:.1f}%**)."
                if not is_en else
                f"ℹ️ **Dual-Extreme Comparison ({total_rows} entities)**: Highest profit is **{top_p_name}** (**\\${top_p_val:,.0f}**) and lowest is **{min_p_name}** (**\\${min_p_val:,.0f}**, spread **\\${(top_p_val - min_p_val):,.0f}**). Combined net profit is **\\${tot_profit:,.0f}** on **\\${tot_rev:,.0f}** revenue (Avg Margin **{avg_margin:.1f}%**)."
            )
        else:
            st.caption(
                f"ℹ️ **Tổng quan P&L {total_rows} {entity_lbl}**: Tổng doanh thu **\\${tot_rev:,.0f}**, tổng chi phí **\\${tot_cost:,.0f}**, mang lại tổng lợi nhuận ròng **\\${tot_profit:,.0f}** (Biên LN bình quân **{avg_margin:.1f}%**). Đối tượng dẫn đầu lợi nhuận là **{top_p_name}** (**\\${top_p_val:,.0f}**)."
                if not is_en else
                f"ℹ️ **P&L Summary across {total_rows} entities**: Total revenue **\\${tot_rev:,.0f}**, total cost **\\${tot_cost:,.0f}**, yielding net profit of **\\${tot_profit:,.0f}** (Avg Margin **{avg_margin:.1f}%**). Top contributor is **{top_p_name}** (**\\${top_p_val:,.0f}**)."
            )
        st.write("")
        return (True, None)

    user_asked_efficiency = any(k in _uq_low for k in [
        "hiệu quả", "efficiency", "effectiveness", "năng suất", 
        "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình mỗi đơn", 
        "trung bình mỗi hộp", "order value", "per box", "per order", "aov", "performance", "profit per box",
        "lợi nhuận", "profit", "margin", "tỷ suất", "tỉ suất", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"
    ])
    eff_like_cols = [c for c in measure_cols if (any(k in str(c).lower() for k in [
        "avg", "ordervalue", "order_value", "profit", "margin", "lợi nhuận", "trung bình", "hiệu quả", "revenueperbox", "revenue_per_box"
    ]) or any(k in str(c).lower() for k in ["perbox", "per_box"])) and not any(k in str(c).lower() for k in ["cost", "giá vốn", "gia_von"])]

    user_asked_margin = any(k in _uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%", "phần trăm", "tỷ trọng", "tỉ trọng"])
    user_asked_perbox = any(k in _uq_low for k in ["mỗi hộp", "per box", "trên mỗi hộp", "perbox", "mỗi thùng", "per carton"]) and not user_asked_margin
    user_asked_pnl = any(k in _uq_low for k in ["lãi", "lỗ", "lãi, lỗ", "lãi lỗ", "lợi nhuận", "profit", "p&l", "pnl", "cost_per_box"])

    if user_asked_margin:
        margin_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
        if margin_candidates:
            m_col = margin_candidates[0]
        elif eff_like_cols:
            m_col = eff_like_cols[0]
        else:
            m_col = measure_cols[0]
    elif user_asked_perbox:
        box_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["perbox", "per_box", "mỗi hộp"])]
        if box_candidates:
            m_col = box_candidates[0]
        elif eff_like_cols:
            m_col = eff_like_cols[0]
        else:
            m_col = measure_cols[0]
    elif user_asked_pnl:
        p_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi"]) and not any(k in str(c).lower() for k in ["margin", "tỷ suất", "tỉ suất", "%"])]
        if p_candidates:
            m_col = p_candidates[0]
        elif eff_like_cols:
            m_col = eff_like_cols[0]
        else:
            m_col = measure_cols[0]
    elif user_asked_efficiency and eff_like_cols:
        m_col = eff_like_cols[0]
    elif any(k in _uq_low for k in ["thời gian", "bao lâu", "mấy năm", "thâm niên", "duration", "how long", "speed", "nhanh nhất", "chậm nhất", "lâu nhất", "thăng chức", "promotion", "promoted"]) and any(any(k in str(c).lower() for k in ["year", "day", "month", "năm", "ngày", "tháng", "tenure", "thâm niên", "duration", "time", "thời gian", "promotion"]) for c in measure_cols):
        dur_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["avgyearstopromotion", "avg_years_to_promotion", "yearstopromotion", "avgdaystopromotion", "thời gian thăng chức", "promotiontime", "timetopromotion", "year", "day", "tenure", "thâm niên", "duration"])]
        m_col = dur_candidates[0] if dur_candidates else measure_cols[0]
    elif any(k in _uq_low for k in ["tăng trưởng", "tốc độ", "mức tăng", "tăng lương trung bình", "mỗi năm"]) and any(any(k in str(c).lower() for k in ["avgannualsalarygrowth", "annualgrowth", "growth"]) for c in measure_cols):
        growth_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["avgannualsalarygrowth", "annualgrowth", "growth"])]
        m_col = growth_candidates[0]
    elif any(k in _uq_low for k in ["tăng lương", "lần tăng", "số lần", "được tăng"]):
        is_top_salary_cohort = (
            any(k in _uq_low for k in ["top", "cao nhất", "mức lương", "lương"])
            and any(k in _uq_low for k in ["%", "phần trăm", "toàn công ty", "công ty"])
            and any(k in _uq_low for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "tối đa"])
        )
        salary_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "salary", "mức lương", "lương"])]
        raises_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "salary_increases", "lần tăng", "số lần", "raises", "num_raises"])]

        if is_top_salary_cohort and salary_candidates:
            m_col = salary_candidates[0]
        elif raises_candidates:
            m_col = raises_candidates[0]
        else:
            count_like_cols = [c for c in measure_cols if not any(k in str(c).lower() for k in ["percent", "percentage", "pct", "tỷ lệ", "phan_tram", "rate", "ratio"])]
            total_like_cols = [c for c in count_like_cols if any(k in str(c).lower() for k in ["total", "tổng", "count_all", "all"])]
            m_col = total_like_cols[0] if total_like_cols else (count_like_cols[0] if count_like_cols else measure_cols[0])
    elif any(k in _uq_low for k in ["amount due", "amount_due", "công nợ", "tiền phải trả", "doanh thu", "revenue", "doanh số", "sales", "tiền", "số tiền", "tiền mặt", "tổng số tiền", "giá trị", "spend", "chi tiêu", "amount"]) and any(any(k in str(c).lower() for k in ["amountdue", "amount_due", "totalrevenue", "totalsales", "totalamountdue", "revenue", "sales", "doanh", "spend", "tiền", "amount"]) for c in measure_cols):
        rev_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["amountdue", "amount_due", "totalrevenue", "totalsales", "totalamountdue", "revenue", "sales", "doanh", "spend", "tiền", "amount"])]
        m_col = rev_candidates[0]
    elif any(k in _uq_low for k in ["đơn hàng", "orders", "số đơn", "lượt mua", "giao dịch"]) and any(any(k in str(c).lower() for k in ["order", "đơn"]) for c in measure_cols):
        ord_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["order", "đơn"])]
        m_col = ord_candidates[0]
    elif any(k in _uq_low for k in ["nhân sự", "nhân viên", "employee", "headcount", "quy mô", "số lượng"]) and any(any(k in str(c).lower() for k in ["employee", "headcount", "nhân sự", "nhân viên", "emp_count", "employeecount"]) for c in measure_cols):
        hc_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["employee", "headcount", "nhân sự", "nhân viên", "emp_count", "employeecount"])]
        m_col = hc_candidates[0]
    else:
        non_diff_ms = [
            c for c in measure_cols
            if not (
                any(k in str(c).lower() for k in ["chenh_lech", "chenhlech", "chênh lệch", "diff", "spread", "gap"])
                and pd.to_numeric(df[c], errors="coerce").dropna().nunique() <= 1
            )
        ] or measure_cols
        curr_like_cols = [c for c in non_diff_ms if any(k in str(c).lower() for k in ["revenue", "sales", "amount", "salary", "lương", "doanh", "cost", "profit", "quỹ", "tiền", "thanh_tien", "tong_tien", "tien_nhap", "cong_no"])]
        count_like_cols = [c for c in non_diff_ms if not any(k in str(c).lower() for k in ["percent", "percentage", "pct", "tỷ lệ", "phan_tram", "rate", "ratio"])]
        total_like_cols = [c for c in count_like_cols if any(k in str(c).lower() for k in ["total", "tổng", "tong_", "count_all", "all"])]
        total_curr_cols = [c for c in total_like_cols if c in curr_like_cols]
        if total_curr_cols:
            m_col = total_curr_cols[0]
        elif total_like_cols:
            m_col = total_like_cols[0]
        elif curr_like_cols:
            m_col = curr_like_cols[0]
        elif count_like_cols:
            m_col = count_like_cols[0]
        else:
            m_col = non_diff_ms[0]
    
    # Tách camelCase và chuẩn hóa tên chỉ số hiển thị chuyên nghiệp
    try:
        import re
        raw_m = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(m_col)).replace("_", " ").strip()
    except Exception:
        raw_m = str(m_col).replace("_", " ").strip()
    m_low = raw_m.lower()

    col_mapped = format_col_title(m_col) if not is_en else ""
    if not is_en and col_mapped and col_mapped != str(m_col) and not col_mapped.lower().startswith("col"):
        m_clean = col_mapped.replace(" ($)", "").replace(" (Người)", "").replace(" (Hộp)", "").replace(" (Năm)", "").strip()
    else:
        if not is_en:
            if any(k in m_low for k in ["avg years to promotion", "avgyearstopromotion", "years to promotion", "yearstopromotion", "thời gian thăng chức"]):
                m_clean = "Thời Gian Thăng Chức TB"
            elif any(k in m_low for k in ["avg annual salary growth", "avgannualsalarygrowth", "tăng trưởng lương"]):
                m_clean = "Tăng Trưởng Lương TB/Năm"
            elif any(k in m_low for k in ["lợi nhuận", "profit", "net profit", "netprofit", "lãi"]) and not any(k in m_low for k in ["margin", "tỷ suất", "tỉ suất"]):
                m_clean = "Lợi Nhuận"
            elif any(k in m_low for k in ["chi phí", "cost", "tổng chi phí", "giá vốn", "cogs"]):
                m_clean = "Tổng Chi Phí"
            elif any(k in m_low for k in ["totalsalarybudget", "total salary budget", "total_salary_budget", "salarybudget", "salary_budget", "quỹ lương"]):
                m_clean = "Quỹ Lương"
            elif any(k in m_low for k in ["current salary", "currentsalary", "lương mới nhất", "lương hiện tại"]):
                m_clean = "Lương Hiện Tại"
            elif any(k in m_low for k in ["avg order value", "avgordervalue", "order value", "ordervalue", "giá trị đơn hàng"]):
                m_clean = "Giá Trị Đơn Hàng TB"
            elif any(k in m_low for k in ["revenue per box", "revenueperbox", "sales per box", "salesperbox"]):
                m_clean = "Doanh Thu Mỗi Thùng"
            elif any(k in m_low for k in ["profit per box", "profitperbox"]):
                m_clean = "Lợi Nhuận Mỗi Hộp"
            elif any(k in m_low for k in ["profit margin", "profitmargin"]):
                m_clean = "Tỷ Suất Lợi Nhuận"
            elif any(k in m_low for k in ["avg salary", "avgsalary", "average salary"]):
                m_clean = "Lương Trung Bình"
            elif "salary" in m_low or "lương" in m_low:
                m_clean = "Mức Lương"
            elif any(k in m_low for k in ["newtitleappointments", "new title appointments", "new_title_appointments", "titleappointments", "title appointments", "title_appointments", "titleassignments", "title assignments", "bổ nhiệm", "chức danh mới", "appointedemployees", "appointed employees"]):
                m_clean = "Số Lượng Bổ Nhiệm Chức Danh Mới"
            elif any(k in m_low for k in ["headcount", "head count", "totalemployees", "total employees", "emp count", "empcount", "employee count", "employeecount", "số lượng nhân sự", "quy mô nhân sự", "số lượng nhân viên", "slngnhnvin", "soluongnhanvien"]):
                m_clean = "Số Lượng Nhân Viên"
            elif any(k in m_low for k in ["totalorders", "total orders", "total_orders", "orders", "đơn hàng", "số đơn"]):
                m_clean = "Số Lượng Đơn Hàng"
            elif any(k in m_low for k in ["totalamountdue", "total amount due", "amount due", "amountdue", "công nợ"]):
                m_clean = "Tổng Doanh Thu"
            elif any(k in m_low for k in ["totalrevenue", "total revenue", "total sales", "totalsales", "doanh thu", "doanh số"]):
                m_clean = "Tổng Doanh Thu"
            elif any(k in m_low for k in ["totalmanagers", "total managers", "quản lý"]):
                m_clean = "Số Lượng Quản Lý"
            elif any(k in m_low for k in ["years as manager", "yearsasmanager", "manager tenure", "managertenure", "manager years", "manageryears"]):
                m_clean = "Thâm Niên Quản Lý (Năm)"
            elif any(k in m_low for k in ["yearsofservice", "years of service", "thâm niên", "tenure"]):
                m_clean = "Thâm Niên (Năm)"
            elif any(k in m_low for k in ["boxes", "boxessold", "totalboxessold", "total_boxes", "hộp", "thùng"]):
                m_clean = "Tổng Số Hộp"
            elif any(k in m_low for k in ["departmentcount", "department count", "dept count", "số phòng ban"]):
                m_clean = "Số Phòng Ban Từng Công Tác"
            elif any(k in m_low for k in ["raisecount", "raise count", "numberofincreases", "salaryincreases", "salary increases", "lần tăng", "số lần", "num raises"]):
                m_clean = "Số Lần Tăng Lương"
            else:
                m_clean = raw_m.title()
        else:
            m_clean = raw_m.title()

    # Kiểm tra truy vấn xếp hạng Top N / Ranking / So sánh
    is_top_query = any(k in (user_query or "").lower() for k in [
        "top", "danh sách", "hàng đầu", "cao nhất", "thấp nhất",
        "lâu nhất", "lịch sử", "xếp hạng", "nhiều nhất", "ít nhất",
        "dẫn đầu", "nổi bật", "ranking", "longest", "shortest",
        "lớn nhất", "nhỏ nhất", "so sánh", "bao nhiêu", "xuất sắc",
        "xuất sắc nhất", "bán chạy", "bán chạy nhất", "quán quân", "ai là", "người nào", "ai có"
    ])
    # Phát hiện truy vấn so sánh cực trị (lớn nhất VÀ nhỏ nhất, highest AND lowest)
    _uq_low = (user_query or "").lower()
    is_comparison_query = (
        (any(k in _uq_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "bán chạy nhất", "dẫn đầu", "đứng đầu", "highest", "largest", "most"])
         and any(k in _uq_low for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "bán chậm nhất", "kém nhất", "cuối bảng", "lowest", "smallest", "least"]))
        or ("và" in _uq_low and any(k in _uq_low for k in ["lớn nhất", "nhỏ nhất", "cao nhất", "thấp nhất"]))
    )
    if is_comparison_query and total_rows == 2:
        scope_suffix = " (2 đơn vị)" if not is_en else " (2 entities)"
    elif is_top_query and total_rows <= 30:
        # Card 1 đã hiển thị Top N, không nối thêm vào Card 2 để giữ tiêu đề ngắn gọn, tránh tràn chữ (...)
        scope_suffix = ""
    else:
        scope_suffix = ""

    # Ký hiệu tiền tệ và tỷ lệ phần trăm
    _m_col_lower = str(m_col).lower()
    _is_pct_measure = any(k in _m_col_lower for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "phần trăm"])
    is_currency = (not _is_pct_measure) and (any(k in _m_col_lower for k in ["salary", "lương", "budget", "quỹ", "tiền", "thanh_tien", "tong_tien", "tien_nhap", "cong_no", "cost", "revenue", "sales", "doanh", "amount", "chi phí", "thu nhập", "spend"]) or "profitperbox" in _m_col_lower or "ordervalue" in _m_col_lower)
    _sql_ctx = str(sql_query or "")
    is_vnd_currency = is_currency and is_vnd_context_dataframe(df, str(m_col), sql=_sql_ctx)
    curr_symbol = "" if is_vnd_currency else ("$" if is_currency else "")
    curr_suffix = " đ" if is_vnd_currency else ""

    valid_vals = pd.to_numeric(df[m_col], errors="coerce").dropna()
    return _sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2(*, _is_pct_measure=None, _m_col_lower=None, avg_val=None, c=None, card2_title=None, curr_suffix=None, curr_symbol=None, df=None, dim_unit=None, entity_name=None, is_comparison_query=None, is_currency=None, is_en=None, is_top_query=None, k=None, label_cols=None, m_clean=None, m_col=None, m_low=None, max_idx=None, measure_cols=None, min_idx=None, min_val=None, re=None, scope_suffix=None, sign=None, t_val=None, target_idx=None, total_rows=None, uq_low=None, user_query=None, v=None, valid_vals=None, **_extra):
    if not valid_vals.empty:
        k, v = _sp_sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_sp_sp_render_executive_kpi_cards_impl_s16_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

