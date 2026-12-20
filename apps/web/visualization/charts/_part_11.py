from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b1(*, c=None, df=None, fig=None, k=None, label_cols=None, measure_cols=None, user_query=None, **_extra):
    entity_name = None
    if label_cols:
        for c in label_cols:
            if any(k in c.lower() for k in ["title", "chức danh", "job", "dept", "phòng", "department", "salesperson", "nhân viên", "employee", "people", "name", "tên", "group", "khối", "product", "sản phẩm", "item", "team", "đội ngũ", "country", "geo", "quốc gia", "thị trường"]):
                entity_name = str(df[c].iloc[0])
                break

    comp_labels = []
    comp_values = []
    for m in measure_cols:
        try:
            val_num = float(df[m].iloc[0])
        except Exception:
            val_num = 0.0

        m_low = m.lower()
        formatted_name = format_col_title(m)
        if any(k in m_low for k in ["team_total", "teamtotal", "toàn đội"]) or ("team" in m_low and any(k in m_low for k in ["sales", "boxes", "amount"])):
            comp_labels.append(f"Toàn đội ({formatted_name})")
        elif entity_name and any(k in m_low for k in ["sold", "amount", "boxes", "sales", "qty", "hộp", "tiền"]) and not any(k in m_low for k in ["price", "giá"]):
            comp_labels.append(f"{entity_name} ({formatted_name})")
        else:
            comp_labels.append(formatted_name)
        comp_values.append(val_num)

    comp_df = pd.DataFrame({
        "Chỉ số So sánh": comp_labels,
        "Giá trị": comp_values
    })

    is_spread_chart = any("spread" in m.lower() or "chênh lệch" in m.lower() or "biên độ" in m.lower() or "dao động" in m.lower() for m in measure_cols)
    is_price_chart = any(k in "".join(measure_cols).lower() for k in ["price", "giá", "per_box", "cost_per_box", "avgprice"])
    is_team_flagship_chart = any("flagship" in c.lower() or "chủ lực" in c.lower() for c in (label_cols + list(df.columns))) and any("team" in c.lower() for c in (label_cols + list(df.columns)))
    is_gte_query = any(k in (user_query or "").lower() for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="])
    is_large_order_chart = any("largeorder" in c.lower() for c in (label_cols + list(df.columns))) or (
        any(k in (user_query or "").lower() for k in ["đơn hàng", "giao dịch", "order", "đơn"])
        and any(k in (user_query or "").lower() for k in ["trên", "hơn", "vượt", ">", "từ", "trở lên", ">=", "ít nhất", "tối thiểu"])
        and any(k in (user_query or "").lower() for k in ["hộp", "boxes", "1000", "1,000"])
    )
    is_unit_economics_chart = any(k in "".join(measure_cols).lower() for k in ["avgprice", "priceperbox", "avg_price"]) or (
        any(k in (user_query or "").lower() for k in ["mỗi hộp", "từng hộp", "giá bán trung bình", "đơn giá trung bình"])
        and any(k in (user_query or "").lower() for k in ["tiền", "giá", "mang về", "bao nhiêu"])
    )

    if is_large_order_chart:
        sym = "≥" if is_gte_query else ">"
        title_prefix = f"📊 Thống Kê Phân Khúc Đơn Hàng Lớn ({sym}1,000 Hộp) ("
    elif is_unit_economics_chart:
        title_prefix = f"📊 Hiệu Quả Định Giá & Doanh Thu: {entity_name} (" if entity_name else "📊 Hiệu Quả Định Giá & Doanh Thu ("
    elif is_team_flagship_chart:
        t_val = next((str(df[c].iloc[0]) for c in label_cols if "team" in c.lower()), "Team")
        p_val = next((str(df[c].iloc[0]) for c in label_cols if any(k in c.lower() for k in ["flagship", "product", "sản phẩm"])), "")
        title_prefix = f"📊 Phân Tích Đội Ngũ & Sản Phẩm Chủ Lực: Team {t_val}" + (f" - {p_val} (" if p_val else " (")
    elif entity_name and is_spread_chart:
        if is_price_chart:
            title_prefix = f"📊 Phân Tích Biên Độ Giá Bán: {entity_name} ("
        else:
            title_prefix = f"📊 Phân Tích Chênh Lệch Lương: {entity_name} ("
    elif entity_name:
        title_prefix = f"📊 Biểu đồ Phân tích Chỉ số: {entity_name} ("
    else:
        title_prefix = "📊 Biểu đồ So sánh Chỉ số: ("

    fig = px.bar(
        comp_df,
        x="Chỉ số So sánh",
        y="Giá trị",
        color="Chỉ số So sánh",
        text="Giá trị",
        title=title_prefix + (" vs ".join(comp_labels)) + ")",
        template="plotly_white"
    )
    if is_price_chart:
        txt_tmpl = "$%{text:,.2f}"
    elif any(k in "".join(measure_cols).lower() for k in ["salary", "lương", "spread", "chênh lệch", "amount", "sales", "tiền"]):
        txt_tmpl = "$%{text:,.0f}"
    else:
        txt_tmpl = "%{text:,.0f}"
    fig.update_traces(texttemplate=txt_tmpl, textposition='outside')
    fig.update_layout(
        xaxis=dict(type="category", tickangle=0, automargin=True),
        margin=dict(l=20, r=20, t=50, b=50),
        showlegend=False
    )
    return (k,)


def _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2(*, bar_colors=None, bar_texts=None, bench_val=None, c=None, df=None, fig=None, hover_texts=None, is_en=None, is_time_series_data=None, is_top_ranking=None, k=None, label_cols=None, max_p=None, measure_cols=None, non_pct_cols=None, pct_col=None, pct_cols=None, plot_df=None, r=None, row_identity_col=None, s_val=None, tick_angle=None, time_col=None, turn_id=None, uq_low=None, user_asked_pct=None, user_query=None, v=None, x=None, **_extra):
    effective_label_cols = label_cols if label_cols else ([time_col] if time_col else [])

    # Trường hợp đặc biệt: So sánh Quản lý vs Cấp dưới theo từng cá nhân / phòng ban
    is_mgr_sub_context = (
        any(any(k in c.lower() for k in ["managersalary", "manager_salary", "quản lý", "trưởng phòng"]) for c in (measure_cols + list(df.columns)))
        and any(any(k in c.lower() for k in ["subordinate", "cấp dưới"]) for c in (measure_cols + list(df.columns)))
    )
    sub_emp_cand = [
        c for c in effective_label_cols 
        if any(k in c.lower() for k in ["tên nhân viên", "nhân viên cấp dưới", "cấp dưới", "subordinate", "employee", "salesperson", "nhân viên", "first_name", "last_name", "fullname", "name", "tên"]) 
        and not any(k in c.lower() for k in ["manager", "quản lý", "sếp", "trưởng phòng", "department", "dept", "phòng ban", "rank", "xếp hạng", "stt", "id"])
    ]
    dept_label_cand = [c for c in effective_label_cols if any(k in c.lower() for k in ["dept", "phòng ban", "phong_ban", "department"])]
    if is_mgr_sub_context and sub_emp_cand:
        label_name = sub_emp_cand[0]
        label_series = df[label_name].astype(str)
        consumed_cols = [label_name]
        if dept_label_cand:
            consumed_cols.append(dept_label_cand[0])
    elif is_mgr_sub_context and dept_label_cand:
        label_name = dept_label_cand[0]
        label_series = df[label_name].astype(str)
        consumed_cols = [label_name]
    else:
        label_name, label_series, consumed_cols = pick_label_column(df, effective_label_cols)

    if label_name is None:
        candidates = [c for c in df.columns if c not in measure_cols and not is_id_like(c)]
        if not candidates:
            candidates = [c for c in df.columns if c not in measure_cols]
        if not candidates and len(df.columns) > 0:
            candidates = list(df.columns)
        if candidates:
            label_name = candidates[0]
            label_series = df[label_name].astype(str)
            consumed_cols = [label_name]
        else:
            st.info("Không tìm thấy cột phù hợp để làm nhãn trục X.")
            return (True, ((True, (None))))

    plot_df = df.copy()
    plot_df[label_name] = label_series.values

    n_unique_labels = plot_df[label_name].nunique(dropna=True)
    total_rows = len(plot_df)

    color_col = None
    if not is_mgr_sub_context and total_rows > 1:
        candidate_color_cols = [
            c for c in label_cols
            if c not in consumed_cols and c in plot_df.columns and not is_id_like(c)
        ]
        if candidate_color_cols:
            cand = candidate_color_cols[0]
            if plot_df[cand].nunique(dropna=True) <= 20:
                color_col = cand

    # Không tự ý rút gọn measure_cols nếu đang trong bài toán so sánh nhiều biến số (như Manager vs Subordinates, Male vs Female, hoặc query có 'so sánh')
    is_direct_comparison = (
        is_mgr_sub_context
        or any(k in (user_query or "").lower() for k in ["so sánh", "đối chiếu", "compare", "vs"])
        or any(any(m in c.lower() for m in ["male", "female", "nam", "nữ", "manager", "subordinate", "cấp dưới"]) for c in measure_cols)
    )

    zero_var_pivot_info = None
    # Nếu có cột phân nhóm (DepartmentGroup) và người dùng hỏi so sánh một chỉ số cụ thể (VD: Lương, Tăng lương),
    # ưu tiên vẽ chỉ số đó phân nhóm theo color_col thay vì vẽ gộp nhiều chỉ số khác thang đo
    if color_col and len(measure_cols) >= 2 and not is_direct_comparison:
        uq_low = (user_query or "").lower()
        user_asked_raises = any(k in uq_low for k in ["tăng lương", "lần tăng", "số lần", "được tăng"])
        user_asked_salary = any(k in uq_low for k in ["lương", "salary", "thu nhập"]) and not user_asked_raises
        user_asked_headcount = any(k in uq_low for k in ["quy mô", "headcount", "số lượng nhân sự", "số nhân sự", "số lượng nhân viên"])
        if user_asked_raises:
            raises_c = [c for c in measure_cols if any(k in c.lower() for k in ["raisecount", "raise_count", "numberofincreases", "salaryincreases", "salary_increases", "lần tăng", "số lần", "raises", "num_raises"])]
            if raises_c:
                # KIỂM TRA PHƯƠNG SAI (VARIANCE CHECK):
                # Nếu tất cả đối tượng đều có cùng số lần tăng lương (variance = 0),
                # vẽ biểu đồ cho đại lượng này là vô nghĩa (Visual Noise).
                # Chuyển trục Y sang Mức lương hiện tại ($) để thể hiện sự chênh lệch rõ ràng!
                sal_c = [c for c in measure_cols if any(k in c.lower() for k in ["salary", "lương", "thu nhập"])]
                if plot_df[raises_c[0]].nunique() == 1 and sal_c and plot_df[sal_c[0]].nunique() > 1:
                    zero_var_pivot_info = {
                        "orig_col": raises_c[0],
                        "orig_val": plot_df[raises_c[0]].iloc[0],
                        "pivot_col": sal_c[0]
                    }
                    measure_cols = [sal_c[0]]
                else:
                    measure_cols = [raises_c[0]]
        elif user_asked_salary and not user_asked_headcount:
            sal_cols = [c for c in measure_cols if any(k in c.lower() for k in ["salary", "lương", "thu nhập"])]
            if sal_cols:
                measure_cols = [sal_cols[0]]
        elif user_asked_headcount and not user_asked_salary:
            hc_cols = [c for c in measure_cols if any(k in c.lower() for k in ["headcount", "nhân sự", "nhân viên", "quy mô"])]
            if hc_cols:
                measure_cols = [hc_cols[0]]

    # Phát hiện dữ liệu thô chưa GROUP BY cần tổng hợp (chỉ khi không có cột phân nhóm màu)
    needs_aggregation = (
        color_col is None
        and row_identity_col is None
        and n_unique_labels < total_rows
        and (total_rows / max(1, n_unique_labels)) >= 2.0
    )
    return _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2(*, bar_colors=None, bar_texts=None, bench_val=None, c=None, color_col=None, df=None, fig=None, hover_texts=None, is_en=None, is_time_series_data=None, is_top_ranking=None, k=None, label_name=None, m=None, max_p=None, measure_cols=None, n_unique_labels=None, needs_aggregation=None, non_pct_cols=None, pct_col=None, pct_cols=None, plot_df=None, r=None, row_identity_col=None, s_val=None, sal_c=None, tick_angle=None, total_rows=None, turn_id=None, uq_low=None, user_asked_pct=None, user_asked_salary=None, user_query=None, v=None, x=None, zero_var_pivot_info=None, **_extra):
    if needs_aggregation:
        grouped_df = plot_df.groupby(label_name, as_index=False)[measure_cols[0]].sum()
        grouped_df = grouped_df.sort_values(measure_cols[0], ascending=False)
        st.caption(
            f"ℹ️ Dữ liệu thô gồm {total_rows:,} dòng có `{n_unique_labels}` giá trị `{label_name}` lặp lại "
            f"— đã tự động tính tổng `{measure_cols[0]}` theo từng `{label_name}` để biểu đồ trực quan, chính xác."
        )
        plot_df = grouped_df
        total_rows = len(plot_df)

        if total_rows > 30:
            max_display = st.slider(
                f"Số lượng đối tượng hiển thị trên biểu đồ (Tổng: {total_rows:,})",
                min_value=min(10, total_rows),
                max_value=total_rows,
                value=min(total_rows, MAX_BAR_CATEGORIES),
                step=5 if total_rows <= 100 else 10,
                key=f"bar_limit_{turn_id}"
            )
            plot_df = plot_df.head(max_display)

        tick_angle = 0 if len(plot_df) <= 10 else -45
        fig = px.bar(
            plot_df, x=label_name, y=measure_cols[0],
            title=f"{format_col_title(measure_cols[0])} theo {format_col_title(label_name)}",
            template="plotly_white"
        )
        fig.update_layout(
            xaxis=dict(type="category", tickangle=tick_angle, automargin=True),
            margin=dict(l=20, r=20, t=50, b=80 if tick_angle != 0 else 50)
        )

    elif len(measure_cols) >= 2:
        # Lọc các chỉ số có cùng thang đo (tránh vẽ lẫn lộn số lượng 1,2 và phần trăm 100% trên cùng 1 trục)
        _vx_rf, _vx_rv = _sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v = _vx_rv

    else:
        k, v = _sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

