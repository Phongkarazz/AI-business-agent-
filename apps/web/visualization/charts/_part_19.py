from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b2(*, c=None, color_col=None, fig=None, is_en=None, is_top_ranking=None, k=None, label_name=None, measure_cols=None, n_unique_labels=None, plot_df=None, row_identity_col=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_query=None, v=None, zero_var_pivot_info=None, **_extra):
    has_duplicate_labels = n_unique_labels < total_rows
    if has_duplicate_labels and not color_col:
        if row_identity_col and row_identity_col != label_name:
            plot_df[label_name] = (
                plot_df[label_name].astype(str) + " (#" + plot_df[row_identity_col].astype(str) + ")"
            )
            st.caption(
                f"ℹ️ Một số dòng trùng nhãn `{label_name}` nhưng là các thực thể khác nhau "
                f"(khác `{row_identity_col}`) — đã gắn thêm mã `{row_identity_col}` vào nhãn để phân biệt rõ."
            )
        else:
            plot_df = plot_df.groupby([label_name], as_index=False)[measure_cols[0]].sum()
            plot_df = plot_df.sort_values(measure_cols[0], ascending=False)
            total_rows = len(plot_df)

    if total_rows > 30:
        default_val = min(15, total_rows)
        max_display = st.slider(
            f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng kết quả: {total_rows:,} dòng)",
            min_value=min(10, total_rows),
            max_value=total_rows,
            value=default_val,
            step=5 if total_rows <= 100 else 10,
            key=f"bar_limit_{turn_id}"
        )
        plot_df = plot_df.head(max_display)

    # Tự động sắp xếp biểu đồ cột giảm dần khi câu hỏi là bài toán xếp hạng / top / đóng góp / cao nhất
    uq_low = (user_query or "").lower()
    if not color_col and measure_cols and any(k in uq_low for k in ["cao nhất", "lớn nhất", "nhiều nhất", "top", "highest", "best", "xếp hạng", "đóng góp", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng"]):
        try:
            plot_df = plot_df.sort_values(by=measure_cols[0], ascending=False)
        except Exception:
            pass

    category_order = list(dict.fromkeys(plot_df[label_name].tolist()))

    # Tự động đo độ dài tên lớn nhất để quyết định góc xoay nghiêng chống đè chữ
    max_label_len = max((len(str(v)) for v in plot_df[label_name]), default=0)
    if len(plot_df) <= 6:
        tick_angle = 0
    else:
        tick_angle = -35 if (max_label_len > 8 or len(plot_df) > 8) else 0

    zero_var_optimized = False
    zero_var_orig_col = None
    zero_var_val = None
    if zero_var_pivot_info:
        zero_var_optimized = True
        zero_var_orig_col = zero_var_pivot_info["orig_col"]
        zero_var_val = zero_var_pivot_info["orig_val"]
        clean_orig_m = re.sub(r"\s*\(\$?\)\s*", "", format_col_title(zero_var_orig_col)).strip()
        pivot_col_name = re.sub(r"\s*\(\$?\)\s*", "", format_col_title(zero_var_pivot_info['pivot_col'])).strip()
        is_currency_pivot = any(k in str(zero_var_pivot_info['pivot_col']).lower() for k in ["salary", "lương", "thu nhập", "amount", "revenue", "cost", "price", "sales"])
        pivot_display_md = f"{pivot_col_name} (\\$)" if is_currency_pivot else pivot_col_name
        st.caption(
            f"ℹ️ **Tối ưu trực quan hóa**: Do tất cả {len(plot_df)} đối tượng hiển thị đều có cùng {clean_orig_m} = {int(zero_var_val):,} lần (phương sai = 0), "
            f"biểu đồ tự động chuyển trục Y sang **{pivot_display_md}** để so sánh sự phân hóa thu nhập thực tế giữa các cá nhân xuất sắc này."
            if not is_en else
            f"ℹ️ **Visualization Optimization**: Because all {len(plot_df)} subjects have identical {clean_orig_m} = {int(zero_var_val):,} (zero variance), "
            f"the chart automatically sets Y-axis to **{pivot_display_md}** to highlight comparative compensation."
        )
    elif pd.api.types.is_numeric_dtype(plot_df[measure_cols[0]]) and plot_df[measure_cols[0]].nunique(dropna=True) == 1 and len(plot_df) > 1:
        val_num = plot_df[measure_cols[0]].iloc[0]
        orig_m_col = measure_cols[0]
        clean_orig_m = re.sub(r"\s*\(\$?\)\s*", "", format_col_title(orig_m_col)).strip()

        # Kiểm tra xem có cột đo lường khác có độ biến thiên (variance > 0) để chuyển trục Y
        alt_candidates = [
            c for c in plot_df.columns
            if c != orig_m_col and pd.api.types.is_numeric_dtype(plot_df[c]) and not is_id_like(c)
            and plot_df[c].nunique(dropna=True) > 1
            and not any(k in str(c).lower() for k in ["totalcohort", "overall", "year", "nam", "hireyear"])
        ]

        if alt_candidates:
            sal_cands = [c for c in alt_candidates if any(k in c.lower() for k in ["salary", "lương", "thu nhập", "amount", "revenue"])]
            chosen_alt = sal_cands[0] if sal_cands else alt_candidates[0]
            zero_var_orig_col = orig_m_col
            zero_var_val = val_num
            measure_cols = [chosen_alt]
            zero_var_optimized = True

            clean_alt_name = re.sub(r"\s*\(\$?\)\s*", "", format_col_title(chosen_alt)).strip()
            is_currency_alt = any(k in str(chosen_alt).lower() for k in ["salary", "lương", "thu nhập", "amount", "revenue", "cost", "price", "sales"])
            alt_display_md = f"{clean_alt_name} (\\$)" if is_currency_alt else clean_alt_name
            st.caption(
                f"ℹ️ **Tối ưu trực quan hóa**: Do tất cả {len(plot_df)} đối tượng hiển thị đều có cùng {clean_orig_m} = {int(val_num):,} lần (phương sai = 0), "
                f"biểu đồ tự động chuyển trục Y sang **{alt_display_md}** để so sánh sự phân hóa thu nhập thực tế giữa các cá nhân xuất sắc này."
                if not is_en else
                f"ℹ️ **Visualization Optimization**: Because all {len(plot_df)} subjects have identical {clean_orig_m} = {int(val_num):,} (zero variance), "
                f"the chart automatically sets Y-axis to **{alt_display_md}** to highlight comparative compensation."
            )
        else:
            m_low = str(measure_cols[0]).lower()
            is_r = any(k in m_low for k in ["raise", "tăng lương", "tang_luong", "salary_increase", "salaryincrease", "increases", "số lần", "lần tăng"])
            is_b = any(k in m_low for k in ["box", "thùng", "hộp"])
            is_o = any(k in m_low for k in ["order", "đơn hàng"])
            is_hc_val = any(k in m_low for k in ["headcount", "nhân viên", "nhan_vien", "nhân sự", "người", "slngnhnvin", "totalemployees"]) and not is_r
            is_sal_val = any(k in m_low for k in ["salary", "lương", "budget", "cost", "revenue", "sales", "$"])
            if is_r:
                val_str = f"{val_num:,} Lần" if not is_en else f"{val_num:,} times"
            elif is_b:
                val_str = f"{val_num:,} Hộp" if not is_en else f"{val_num:,} boxes"
            elif is_o:
                val_str = f"{val_num:,} Đơn" if not is_en else f"{val_num:,} orders"
            elif is_hc_val:
                val_str = f"{val_num:,} Người" if not is_en else f"{val_num:,} reps"
            elif is_sal_val:
                val_str = f"${val_num:,}"
            else:
                val_str = f"{val_num:,}"
            clean_m_name = format_col_title(measure_cols[0])
            st.caption(f"ℹ️ Lưu ý: Tất cả {len(plot_df)} đối tượng hiển thị đều có cùng {clean_m_name} = {val_str}.")

    m_lower = str(measure_cols[0]).lower()
    is_years = any(k in m_lower for k in ["year", "thâm niên", "tham_nien", "tenure", "kinh nghiệm", "kinh_nghiem", "service"])
    is_salary = any(k in m_lower for k in ["salary", "lương", "luong", "budget", "quỹ", "tiền", "cost", "revenue", "chi phí", "doanh thu", "doanh số", "doanh so", "sales", "amount", "$", "usd", "price", "giá", "đơn giá", "dongia", "giaban", "spread", "delta", "profit", "lợi nhuận", "loi_nhuan", "perbox", "per_box"])
    is_raises = any(k in m_lower for k in ["raise", "tăng lương", "tang_luong", "tăng_lương", "salary_increase", "salaryincrease", "increases", "số lần", "so lan", "lần tăng", "lan tang"])
    is_boxes = any(k in m_lower for k in ["box", "thùng", "hộp", "thung", "hop"]) and not is_salary and not any(k in m_lower for k in ["profit", "lợi nhuận", "loi_nhuan", "perbox", "per_box", "$", "usd", "revenue_per", "cost_per"])
    is_orders = any(k in m_lower for k in ["order", "đơn hàng", "don_hang", "giao dịch", "transaction"])
    is_title_count = any(k in m_lower for k in ["title", "chức danh", "chuc_danh", "titles", "titlecount", "title_count"])
    is_headcount = (
        any(k in m_lower for k in ["headcount", "nhân sự", "nhan_su", "nhân viên", "nhan_vien", "totalemployees", "slngnhnvin", "emp_count", "employee_count", "staff_count", "quy mô nhân sự", "quymo", "người", "nguoi"])
        or (any(k in m_lower for k in ["count", "số lượng", "so_luong"]) and not any(k in m_lower for k in ["box", "thùng", "hộp", "order", "đơn", "raise", "lần", "sản phẩm", "product", "item", "title", "chức danh"]))
    ) and not is_years and not is_salary and not is_raises and not is_boxes and not is_orders and not is_title_count

    curr_sym = "$" if is_salary else ""
    clean_m = format_col_title(measure_cols[0])
    clean_lbl = format_col_title(label_name)

    bar_title = f"{clean_m} theo {clean_lbl}" + (f" (Phân loại theo {format_col_title(color_col)})" if color_col else "")
    if zero_var_optimized and zero_var_orig_col:
        u_orig = "Lần Tăng Lương" if any(k in str(zero_var_orig_col).lower() for k in ["raise", "tăng"]) else format_col_title(zero_var_orig_col)
        bar_title = f"{clean_m} của Top {len(plot_df)} Nhân Sự (Cùng Đạt {int(zero_var_val):,} {u_orig})" + (f" (Phân loại theo {format_col_title(color_col)})" if color_col else "")

    hover_data_dict = {measure_cols[0]: ":,.0f" if is_salary else True}
    if zero_var_orig_col and zero_var_orig_col in plot_df.columns:
        hover_data_dict[zero_var_orig_col] = True
    if color_col and color_col in plot_df.columns:
        hover_data_dict[color_col] = True

    bar_kwargs = dict(
        data_frame=plot_df, x=label_name, y=measure_cols[0],
        color=color_col,
        barmode="group" if color_col else "relative",
        title=bar_title,
        category_orders={label_name: category_order},
        hover_data=hover_data_dict,
        template="plotly_white"
    )

    # Nếu phân nhóm theo Khối / Nhóm phòng ban, sử dụng bảng màu tương phản trực quan
    if color_col and any(k in color_col.lower() for k in ["group", "nhóm", "khối"]):
        group_color_map = {}
        for g in plot_df[color_col].dropna().unique():
            g_str = str(g).lower()
            if any(k in g_str for k in ["kinh doanh", "sales", "commercial"]):
                group_color_map[g] = "#0068FF"  # Xanh Zalo Blue cho Kinh doanh
            elif any(k in g_str for k in ["kỹ thuật", "tech", "development", "research", "engineering"]):
                group_color_map[g] = "#8B5CF6"  # Tím Violet hiện đại cho Kỹ thuật
        if group_color_map:
            bar_kwargs["color_discrete_map"] = group_color_map
        else:
            bar_kwargs["color_discrete_sequence"] = ["#0068FF", "#8B5CF6", "#10B981", "#F59E0B", "#EC4899"]

    fig = px.bar(**bar_kwargs)

    # Kiểm tra xem có cần format rút gọn tiền tệ (Tỷ / Tr) trên nhãn cột để không bị tràn chữ không
    max_numeric_val = 0.0
    try:
        max_numeric_val = float(pd.to_numeric(plot_df[measure_cols[0]], errors="coerce").max() or 0)
    except Exception:
        pass

    use_compact_currency = is_salary and max_numeric_val >= 10_000_000

    is_pct = any(k in m_lower for k in ["pct", "percent", "percentage", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "%", "share", "ratio"])
    if is_pct:
        ttemplate = "%{y:.2f}%"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif is_years:
        ttemplate = "%{y:.1f} năm" if not is_en else "%{y:.1f} yrs"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif is_raises:
        u_raise = " lần" if not is_en else " times"
        ttemplate = f"%{{y:,.0f}}{u_raise}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif is_boxes:
        u_box = " hộp" if not is_en else " boxes"
        ttemplate = f"%{{y:,.0f}}{u_box}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif is_orders:
        u_order = " đơn" if not is_en else " orders"
        ttemplate = f"%{{y:,.0f}}{u_order}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif is_headcount:
        u_hc = " người" if not is_en else " reps"
        ttemplate = f"%{{y:,.0f}}{u_hc}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    elif use_compact_currency:
        def _compact_currency_str(v):
            try:
                fv = float(v)
                if abs(fv) >= 1_000_000_000:
                    return f"${fv / 1_000_000_000:,.2f} Tỷ"
                elif abs(fv) >= 1_000_000:
                    return f"${fv / 1_000_000:,.2f} Tr"
                return f"${fv:,.0f}"
            except Exception:
                return str(v)
        compact_labels = [_compact_currency_str(v) for v in plot_df[measure_cols[0]]]
        trace_kwargs = {
            "text": compact_labels,
            "textposition": "outside",
            "hovertemplate": "%{x}<br><b>" + clean_m + "</b>: " + curr_sym + "%{y:,.2f}<extra></extra>",
        }
    elif is_salary and max_numeric_val >= 100:
        # Mức lương/ngân sách trên $100: làm tròn số nguyên trên nhãn cột để giao diện gọn gàng, chi tiết lẻ xem khi hover
        ttemplate = f"{curr_sym}%{{y:,.0f}}"
        trace_kwargs = {
            "texttemplate": ttemplate,
            "textposition": "outside",
            "hovertemplate": "%{x}<br><b>" + clean_m + "</b>: " + curr_sym + "%{y:,.2f}<extra></extra>",
        }
    elif any('.' in str(v) for v in plot_df[measure_cols[0]]):
        ttemplate = f"{curr_sym}%{{y:,.2f}}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}
    else:
        ttemplate = f"{curr_sym}%{{y:,.0f}}"
        trace_kwargs = {"texttemplate": ttemplate, "textposition": "outside"}

    target_entity = None
    if not color_col:
        # Kiểm tra xem người dùng có hỏi về một thực thể cụ thể không (Target Entity Accent Color)
        if user_query:
            uq_low = user_query.lower()
            for v in plot_df[label_name]:
                v_str = str(v).strip()
                if len(v_str) >= 3 and v_str.lower() in uq_low:
                    target_entity = v_str
                    break

        _unassigned_labels = {"(chưa phân nhóm)", "(chưa xác định)", "(unassigned)", "chưa phân nhóm", "chưa xác định", "unassigned", "(trống)", "none", "n/a", ""}
        if target_entity:
            # Tô màu nổi bật Cam Đậm #F59E0B cho đối tượng được hỏi, màu Xanh #3B82F6 cho các đối tượng khác, màu xám cho nhóm chưa phân nhóm
            colors = ['#F59E0B' if str(v).strip().lower() == target_entity.lower() else ('#94A3B8' if str(v).strip().lower() in _unassigned_labels else '#3B82F6') for v in plot_df[label_name]]
            trace_kwargs["marker_color"] = colors
        else:
            # Kiểm tra xem có phải truy vấn xếp hạng Top N không
            uq_low = (user_query or "").lower()
            is_top_ranking = any(k in uq_low for k in ["top", "cao nhất", "thấp nhất", "lâu nhất", "xếp hạng", "dẫn đầu", "nhiều nhất", "ít nhất"])
            has_unassigned_cat = any(str(v).strip().lower() in _unassigned_labels for v in plot_df[label_name])

            if has_unassigned_cat:
                colors = ['#94A3B8' if str(v).strip().lower() in _unassigned_labels else '#0068FF' for v in plot_df[label_name]]
                trace_kwargs["marker_color"] = colors
            elif is_top_ranking and 2 <= len(plot_df) <= 15:
                # Highlight đối tượng dẫn đầu #1 bằng màu Vàng Gold #F59E0B, các đối tượng còn lại màu Zalo Blue #0068FF
                colors = ['#F59E0B'] + ['#0068FF'] * (len(plot_df) - 1)
                trace_kwargs["marker_color"] = colors
            else:
                trace_kwargs["marker_color"] = "#0068FF"

    if len(plot_df) <= 2:
        trace_kwargs["width"] = 0.35

    fig.update_traces(**trace_kwargs)

    # Đảm bảo không gian phía trên để nhãn ngoài (textposition='outside') không bị che
    if not color_col and len(plot_df) >= 1 and pd.api.types.is_numeric_dtype(plot_df[measure_cols[0]]):
        max_y = float(plot_df[measure_cols[0]].max())
        if max_y > 0:
            fig.update_yaxes(range=[0, max_y * 1.18])

    # Thêm đường mốc ngưỡng chuẩn nếu người dùng có yêu cầu lọc theo ngưỡng hoặc có cột benchmark
    uq_thresh_low = (user_query or "").lower()
    bench_cands_single = [c for c in plot_df.columns if any(k in str(c).lower() for k in ["toàn công ty", "toan cong ty", "mặt bằng chung", "mat bang chung", "tb chuẩn", "tb toan", "benchmark", "company_avg", "overall_avg", "avg_all", "tb chung", "mức trung bình", "mức lương tb chuẩn", "mức lương tb toàn", "overall", "mức tb"]) and c != measure_cols[0]]
    
    if is_salary and bench_cands_single:
        try:
            b_val = float(pd.to_numeric(plot_df[bench_cands_single[0]], errors="coerce").dropna().iloc[0])
            if b_val > 0:
                b_title = format_col_title(bench_cands_single[0])
                fig.add_hline(
                    y=b_val,
                    line_dash="dash",
                    line_color="#EF4444",
                    line_width=2.5,
                    annotation_text=f"🎯 {b_title}: ${b_val:,.0f}",
                    annotation_position="top right",
                    annotation_font=dict(size=12, color="#EF4444")
                )
                max_val_th = max(float(plot_df[measure_cols[0]].max()), b_val)
                fig.update_yaxes(range=[0, max_val_th * 1.22])
        except Exception:
            pass
    elif is_salary and any(k in uq_thresh_low for k in ["lương", "salary", "thu nhập", "mức lương", "payroll", "đãi ngộ", "$"]):
        # Trích xuất ngưỡng tiền lương thực sự, loại trừ các số thuộc về thâm niên (dưới X năm), phần trăm (top X%), tuổi
        th_m = re.search(r'(?:lương|salary|thu nhập|mức lương|tiền|payroll)\s*(?:trên|dưới|vượt|hơn|cao hơn|thấp hơn|lớn hơn|nhỏ hơn|>|<|>=|<=)\s*[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(k|nghìn|ngàn|triệu|m|usd|\$))?', uq_thresh_low)
        if not th_m:
            th_m = re.search(r'[\$]\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(k|nghìn|ngàn|triệu|m))?|(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(k|nghìn|ngàn|triệu|usd|\$)', uq_thresh_low)
        if th_m:
            try:
                matched_num_str = th_m.group(1) or th_m.group(3)
                if matched_num_str:
                    raw_th = matched_num_str.replace(",", "").replace(".", "")
                    v_th = float(raw_th)
                    unit_str = (th_m.group(2) or th_m.group(4) or "").lower()
                    if unit_str in ["k", "nghìn", "ngàn"] or (v_th < 1000 and any(k in uq_thresh_low for k in ["k", "nghìn", "ngàn"])):
                        v_th *= 1000
                    elif unit_str in ["triệu", "m"]:
                        v_th *= 1000000
                    if v_th >= 1000:  # Ngưỡng lương thực tế phải có giá trị hợp lý (>= 1,000)
                        fig.add_hline(
                            y=v_th,
                            line_dash="dash",
                            line_color="#EF4444",
                            line_width=2.5,
                            annotation_text=f"Ngưỡng ${v_th:,.0f}" if not is_en else f"Threshold ${v_th:,.0f}",
                            annotation_position="top right",
                            annotation_font=dict(size=12, color="#EF4444")
                        )
                        if not color_col and len(plot_df) >= 1 and pd.api.types.is_numeric_dtype(plot_df[measure_cols[0]]):
                            max_val_th = max(float(plot_df[measure_cols[0]].max()), v_th)
                            fig.update_yaxes(range=[0, max_val_th * 1.22])
            except Exception:
                pass

    if len(plot_df) == 1 and label_name:
        entity_name = str(plot_df[label_name].iloc[0])
        dept_cands = [c for c in plot_df.columns if any(k in c.lower() for k in ["dept", "phòng", "department"]) and c != label_name]
        dept_suffix = f" ({plot_df[dept_cands[0]].iloc[0]})" if dept_cands else ""
        dyn_title = f"🏆 {clean_m}: {entity_name}{dept_suffix}"
    elif target_entity and any(k in (user_query or "").lower() for k in ["so sánh", "so voi", "so với", "đối chiếu", "compare", "vs"]):
        dyn_title = f"📊 So Sánh {clean_m}: {target_entity} vs Các {clean_lbl} Khác"
    elif target_entity:
        dyn_title = f"{clean_m} theo {clean_lbl} (Làm nổi bật: {target_entity})"
    elif color_col and any(k in (user_query or "").lower() for k in ["so sánh", "so voi", "so với", "đối chiếu", "compare", "vs"]):
        unique_groups = [str(g) for g in plot_df[color_col].unique() if pd.notna(g)]
        if len(unique_groups) == 2:
            g1_clean = unique_groups[0].split("(")[0].strip()
            g2_clean = unique_groups[1].split("(")[0].strip()
            dyn_title = f"📊 So Sánh {clean_m}: {g1_clean} vs {g2_clean}"
        else:
            dyn_title = f"📊 So Sánh {clean_m} theo {clean_lbl} (Phân loại theo {format_col_title(color_col)})"
    else:
        dyn_title = f"{clean_m} theo {clean_lbl}" + (f" (Phân loại theo {format_col_title(color_col)})" if color_col else "")
    if zero_var_optimized and zero_var_orig_col:
        u_orig = "Lần Tăng Lương" if any(k in str(zero_var_orig_col).lower() for k in ["raise", "tăng"]) else format_col_title(zero_var_orig_col)
        dyn_title = f"{clean_m} của Top {len(plot_df)} Nhân Sự (Cùng Đạt {int(zero_var_val):,} {u_orig})" + (f" (Phân loại theo {format_col_title(color_col)})" if color_col else "")
    if is_raises:
        unit_str = "Lần" if not is_en else "Times"
        yaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
    elif is_boxes:
        unit_str = "Hộp" if not is_en else "Boxes"
        yaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
    elif is_orders:
        unit_str = "Đơn" if not is_en else "Orders"
        yaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
    elif is_title_count:
        unit_str = "Chức Danh" if not is_en else "Titles"
        yaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
    elif is_headcount:
        unit_str = "Người" if not is_en else "People"
        yaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
    else:
        yaxis_title_str = clean_m
    layout_updates = dict(
        title=dyn_title,
        xaxis=dict(type="category", tickangle=tick_angle, automargin=True),
        xaxis_title=clean_lbl,
        yaxis_title=yaxis_title_str,
        margin=dict(l=40, r=25, t=50, b=90 if tick_angle != 0 else 50)
    )
    if color_col:
        layout_updates["legend"] = dict(
            title=None, orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        )
        try:
            max_val = float(pd.to_numeric(plot_df[measure_cols[0]], errors="coerce").max() or 0)
            if max_val > 0:
                layout_updates["yaxis"] = dict(title=clean_m, range=[0, max_val * 1.18])
        except Exception:
            pass
    fig.update_layout(**layout_updates)
    return (k, v)

