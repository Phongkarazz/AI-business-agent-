from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b4(*, c=None, df=None, is_en=None, k=None, label_cols=None, measure_cols=None, r=None, time_col=None, uq_low=None, user_query=None, v=None, **_extra):
    if label_cols or time_col:
        effective_label_cols = label_cols if label_cols else ([time_col] if time_col else [])
        label_name, label_series, consumed_cols = pick_label_column(df, effective_label_cols)
        if label_name is None:
            st.info("Không tìm thấy cột phù hợp để làm nhãn.")
            return (True, (None))

        plot_df = df.copy()
        plot_df[label_name] = label_series.values

        # Lựa chọn measure thông minh bám sát câu hỏi người dùng (loại trừ cột chênh lệch hằng số lặp lại)
        const_diff_hbar = {
            c for c in measure_cols
            if any(k in str(c).lower() for k in ["chenh_lech", "chenhlech", "chênh lệch", "diff", "spread", "gap"])
            and pd.to_numeric(plot_df[c], errors="coerce").dropna().nunique() <= 1
        }
        hbar_cands = [c for c in measure_cols if c not in const_diff_hbar] or measure_cols
        uq_low = (user_query or "").lower()
        chosen_m = hbar_cands[0]
        if any(k in uq_low for k in ["mỗi hộp", "per box", "per_box", "hộp", "boxes", "thùng"]) and any(k in uq_low for k in ["lợi nhuận", "profit", "doanh thu", "sales", "revenue", "chi phí", "cost"]):
            box_curr_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["perbox", "per_box", "mỗi hộp", "moi_hop", "lợi nhuận/hộp", "profit_per_box", "profitperbox", "revenue_per_box", "sales_per_box"])]
            if box_curr_cands:
                chosen_m = box_curr_cands[0]
        elif any(k in uq_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "percent", "percentage", "đóng góp", "tỷ trọng", "tỉ trọng", "cơ cấu", "share", "tỷ suất", "tỉ suất", "margin"]):
            pct_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "contribution", "tỷ trọng", "tỉ trọng", "margin", "%"])]
            if pct_cands:
                chosen_m = pct_cands[0]
        elif any(k in uq_low for k in ["lợi nhuận", "lãi", "profit"]) and not any(k in uq_low for k in ["tỷ suất", "tỉ suất", "margin", "%"]):
            prof_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["lợi nhuận", "profit", "lãi"]) and not any(k in str(c).lower() for k in ["pct", "percent", "margin", "tỷ suất", "tỉ suất", "%"])]
            if prof_cands:
                chosen_m = prof_cands[0]
        elif any(k in uq_low for k in ["chi phí", "giá vốn", "cost", "cogs"]) and not any(k in uq_low for k in ["doanh thu", "lợi nhuận", "profit"]):
            cost_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["chi phí", "giá vốn", "cost", "cogs"])]
            if cost_cands:
                chosen_m = cost_cands[0]
        elif any(k in uq_low for k in ["số tiền", "tiền", "tiền mặt", "tổng số tiền", "doanh thu", "sales", "revenue", "amount", "chi tiêu", "lương", "salary", "giá", "lợi nhuận", "profit"]):
            curr_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["amount", "revenue", "sales", "tiền", "số tiền", "tiền mặt", "salary", "lương", "doanh thu", "doanh_thu", "thanh_tien", "tong_tien", "totalamount", "spent", "cost", "giá", "profit", "lợi nhuận"])]
            if curr_cands:
                chosen_m = curr_cands[0]
        elif any(k in uq_low for k in ["hộp", "thùng", "box", "boxes", "sản lượng"]):
            box_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["box", "thùng", "hộp", "sản lượng"]) and not any(k in str(c).lower() for k in ["pct", "margin", "%"])]
            if box_cands:
                chosen_m = box_cands[0]
        else:
            curr_cands = [c for c in hbar_cands if any(k in str(c).lower() for k in ["amount", "revenue", "sales", "salary", "doanh", "thanh_tien", "tong_tien", "totalamount", "tiền", "số tiền", "tiền mặt", "profit", "lợi nhuận"])]
            if curr_cands:
                chosen_m = curr_cands[0]

        # Kiểm tra độ biến thiên (variance) cho Bar Ngang
        if pd.api.types.is_numeric_dtype(plot_df[chosen_m]) and plot_df[chosen_m].nunique(dropna=True) == 1 and len(plot_df) > 1:
            alt_cands = [
                c for c in plot_df.columns
                if c != chosen_m and pd.api.types.is_numeric_dtype(plot_df[c]) and not is_id_like(c)
                and plot_df[c].nunique(dropna=True) > 1
                and not any(k in str(c).lower() for k in ["totalcohort", "overall", "year", "nam", "hireyear"])
            ]
            if alt_cands:
                sal_cands = [c for c in alt_cands if any(k in c.lower() for k in ["salary", "lương", "thu nhập", "amount", "revenue"])]
                chosen_m = sal_cands[0] if sal_cands else alt_cands[0]

        measure_cols = [chosen_m]

        if len(plot_df) > 30:
            plot_df = plot_df.head(30)

        # Sắp xếp tăng dần theo chosen_m để đối tượng lớn nhất (#1) luôn nằm ở ĐỈNH TRÊN CÙNG của biểu đồ cột ngang Plotly
        plot_df = plot_df.sort_values(by=chosen_m, ascending=True)

        m_lower = str(measure_cols[0]).lower()
        is_years = any(k in m_lower for k in ["year", "thâm niên", "tham_nien", "tenure", "kinh nghiệm", "kinh_nghiem", "service"])
        is_salary = any(k in m_lower for k in ["salary", "lương", "luong", "budget", "quỹ", "tiền", "cost", "revenue", "chi phí", "doanh thu", "sales", "amount", "price", "giá", "đơn giá", "dongia", "giaban", "spread", "delta", "profit", "lợi nhuận", "loi_nhuan", "perbox", "per_box", "$"])
        is_raises = any(k in m_lower for k in ["raise", "tăng lương", "tang_luong", "tăng_lương", "salary_increase", "salaryincrease", "increases", "số lần", "so lan", "lần tăng", "lan tang"])
        is_boxes = any(k in m_lower for k in ["box", "thùng", "hộp", "thung", "hop"]) and not is_salary and not any(k in m_lower for k in ["profit", "lợi nhuận", "loi_nhuan", "perbox", "per_box", "$", "usd", "revenue_per", "cost_per"])
        is_orders = any(k in m_lower for k in ["order", "đơn hàng", "don_hang", "giao dịch", "transaction"])
        is_title_count = any(k in m_lower for k in ["title", "chức danh", "chuc_danh", "titles", "titlecount", "title_count"])
        is_headcount = (
            any(k in m_lower for k in ["headcount", "nhân sự", "nhan_su", "nhân viên", "nhan_vien", "totalemployees", "slngnhnvin", "emp_count", "employee_count", "staff_count", "quy mô nhân sự", "quymo", "người", "nguoi"])
            or (any(k in m_lower for k in ["count", "số lượng", "so_luong"]) and not any(k in m_lower for k in ["box", "thùng", "hộp", "order", "đơn", "raise", "lần", "sản phẩm", "product", "item", "title", "chức danh"]))
        ) and not is_years and not is_salary and not is_raises and not is_boxes and not is_orders and not is_title_count

        is_vnd_hbar = is_vnd_context_dataframe(plot_df, str(measure_cols[0]))
        curr_sym = "" if is_vnd_hbar else ("$" if is_salary else "")
        curr_suf = " đ" if (is_vnd_hbar and is_salary) else ""
        clean_m = format_col_title(measure_cols[0])
        if is_vnd_hbar:
            clean_m = clean_m.replace(" ($)", " (đ)")
        clean_lbl = format_col_title(label_name)

        rank_grp_cols = [
            c for c in plot_df.columns
            if any(k in str(c).lower() for k in ["nhóm xếp hạng", "nhom_xep_hang", "phân nhóm", "rankgroup", "rank_group", "evaluation", "đánh giá", "periodstatus", "trạng thái thời điểm"])
        ]
        has_dual_rank_grp = False
        rank_grp_col = None
        if rank_grp_cols:
            rank_grp_col = rank_grp_cols[0]
            grp_vals_low = " ".join(plot_df[rank_grp_col].astype(str).tolist()).lower()
            if any(k in grp_vals_low for k in ["cao nhất", "top", "🏆"]) and any(k in grp_vals_low for k in ["thấp nhất", "bottom", "📉"]):
                has_dual_rank_grp = True

        hbar_title = f"So Sánh Cực Trị Cao Nhất & Thấp Nhất: {clean_m} theo {clean_lbl}" if has_dual_rank_grp else f"Xếp hạng {clean_m} theo {clean_lbl}"
        extra_hover_cols = [c for c in plot_df.columns if c not in (measure_cols[0], label_name)]
        hbar_hover = extra_hover_cols if extra_hover_cols else ([rank_grp_col] if rank_grp_col else None)

        # Kiểm tra xem có cột so sánh với Mặt Bằng Chung TB không (VD: Tỷ Lệ So Với TB (%), Mặt Bằng Chung TB ($))
        vs_tb_col = next((c for c in plot_df.columns if "tỷ lệ so với tb" in str(c).lower() or "surpluspct" in str(c).lower()), None)
        bench_tb_col = next((c for c in plot_df.columns if "mặt bằng chung tb" in str(c).lower() or "benchmarkavg" in str(c).lower()), None)

        fig = px.bar(
            plot_df,
            x=measure_cols[0],
            y=label_name,
            orientation='h',
            title=hbar_title,
            hover_data=hbar_hover,
            template="plotly_white"
        )
        target_entity = None
        if user_query:
            uq_low = user_query.lower()
            for v in plot_df[label_name]:
                v_str = str(v).strip()
                if len(v_str) >= 3 and v_str.lower() in uq_low:
                    target_entity = v_str
                    break

        is_pct = any(k in m_lower for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "đóng góp", "dong_gop", "%"])

        if has_dual_rank_grp and rank_grp_col:
            # Tô màu phân biệt trực quan: Nhóm Thấp Nhất màu Đỏ San Hô (#F43F5E), Nhóm Cao Nhất màu Zalo Blue (#0068FF), và #1 dẫn đầu màu Vàng Gold (#F59E0B)
            h_colors = [
                '#F43F5E' if any(k in str(g).lower() for k in ["thấp nhất", "bottom", "nhỏ nhất", "ít nhất"]) else '#0068FF'
                for g in plot_df[rank_grp_col]
            ]
            if len(h_colors) > 0:
                h_colors[-1] = '#F59E0B'
        elif target_entity:
            h_colors = ['#F59E0B' if str(v).strip().lower() == (target_entity or "").lower() else '#0068FF' for v in plot_df[label_name]]
        elif vs_tb_col is not None and vs_tb_col in plot_df.columns:
            # Tô màu 3 tầng theo Mặt Bằng Chung: #1 Vàng Gold (#F59E0B), Vượt TB màu Blue (#0068FF), Dưới TB màu Xám Slate (#475569)
            vs_vals = pd.to_numeric(plot_df[vs_tb_col], errors="coerce").fillna(0).tolist()
            h_colors = ['#0068FF' if v >= 0 else '#475569' for v in vs_vals]
            if len(h_colors) > 0:
                h_colors[-1] = '#F59E0B'
        else:
            # Highlight đối tượng #1 (dòng cuối cùng trong ascending plot_df, tức đỉnh trên cùng của biểu đồ) màu Vàng Gold #F59E0B, các đối tượng khác màu Blue #0068FF
            h_colors = ['#0068FF'] * len(plot_df)
            if len(h_colors) > 0:
                h_colors[-1] = '#F59E0B'

        if is_pct:
            h_ttemplate = "%{x:.2f}%"
        elif is_years:
            h_ttemplate = "%{x:.2f} năm" if not is_en else "%{x:.2f} yrs"
        elif is_raises:
            u_raise = " lần" if not is_en else " times"
            h_ttemplate = f"%{{x:,.0f}}{u_raise}"
        elif is_boxes:
            u_box = " hộp" if not is_en else " boxes"
            h_ttemplate = f"%{{x:,.0f}}{u_box}"
        elif is_orders:
            u_order = " đơn" if not is_en else " orders"
            h_ttemplate = f"%{{x:,.0f}}{u_order}"
        elif is_title_count:
            u_title = " chức danh" if not is_en else " titles"
            h_ttemplate = f"%{{x:,.0f}}{u_title}"
        elif is_headcount:
            u_hc = " người" if not is_en else " reps"
            h_ttemplate = f"%{{x:,.0f}}{u_hc}"
        elif any('.' in str(v) for v in plot_df[measure_cols[0]]):
            h_ttemplate = f"{curr_sym}%{{x:,.2f}}{curr_suf}"
        else:
            h_ttemplate = f"{curr_sym}%{{x:,.0f}}{curr_suf}"

        if vs_tb_col is not None and vs_tb_col in plot_df.columns and is_pct:
            custom_texts = [
                f"{float(r[measure_cols[0]]):.2f}% ({float(pd.to_numeric(r[vs_tb_col], errors='coerce') or 0):+.1f}% vs TB)"
                for _, r in plot_df.iterrows()
            ]
            fig.update_traces(
                marker_color=h_colors,
                text=custom_texts,
                texttemplate="%{text}",
                textposition='outside',
                cliponaxis=False,
                width=0.45 if len(plot_df) <= 3 else None
            )
        else:
            fig.update_traces(
                marker_color=h_colors,
                texttemplate=h_ttemplate,
                textposition='outside',
                cliponaxis=False,
                width=0.45 if len(plot_df) <= 3 else None
            )

        # Vẽ đường tham chiếu Mặt Bằng Chung Trung Bình nếu có
        if vs_tb_col is not None and is_pct and len(plot_df) > 1:
            bench_share_x = round(100.0 / len(plot_df), 2)
            fig.add_vline(
                x=bench_share_x,
                line_dash="dash",
                line_color="#F59E0B",
                line_width=2,
                annotation_text=f"Mặt bằng chung TB ({bench_share_x:.2f}%)",
                annotation_position="bottom right",
                annotation_font=dict(color="#F59E0B", size=11),
            )
        elif bench_tb_col is not None and bench_tb_col in plot_df.columns and not is_pct:
            bench_abs_x = float(pd.to_numeric(plot_df[bench_tb_col].iloc[0], errors="coerce") or 0)
            if bench_abs_x > 0:
                fig.add_vline(
                    x=bench_abs_x,
                    line_dash="dash",
                    line_color="#F59E0B",
                    line_width=2,
                    annotation_text=f"Mặt bằng chung TB (${bench_abs_x:,.0f})",
                    annotation_position="bottom right",
                    annotation_font=dict(color="#F59E0B", size=11),
                )

        max_val = float(plot_df[measure_cols[0]].max()) if not plot_df.empty else 0

        # Dành không gian bên phải để nhãn text outside không bị cắt hay chạm biên (kể cả trên mobile 375px)
        if max_val > 0:
            extra_pad = 1.42 if (vs_tb_col is not None and is_pct) else 1.38
            fig.update_xaxes(range=[0, max_val * extra_pad])

        max_name_len = max((len(str(v)) for v in plot_df[label_name]), default=10)
        margin_left = max(130, min(250, max_name_len * 9))
        chart_height = max(400, len(plot_df) * 38 + 100)

        if is_raises:
            unit_str = "Lần" if not is_en else "Times"
            xaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
        elif is_boxes:
            unit_str = "Hộp" if not is_en else "Boxes"
            xaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
        elif is_orders:
            unit_str = "Đơn" if not is_en else "Orders"
            xaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
        elif is_title_count:
            unit_str = "Chức Danh" if not is_en else "Titles"
            xaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
        elif is_headcount:
            unit_str = "Người" if not is_en else "People"
            xaxis_title_str = f"{clean_m} ({unit_str})" if (unit_str.lower() not in clean_m.lower()) else clean_m
        else:
            xaxis_title_str = clean_m

        fig.update_layout(
            yaxis=dict(
                type="category",
                categoryorder="array",
                categoryarray=plot_df[label_name].tolist(),
                automargin=True,
            ),
            xaxis_title=xaxis_title_str,
            yaxis_title="",
            height=chart_height,
            margin=dict(l=margin_left, r=70, t=60, b=50)
        )
    else:
        st.info("Không tìm thấy cột phù hợp để làm nhãn biểu đồ.")
        return (True, (None))
    return (False, (k, v, locals().get("fig")))


def _sp_sp_sp_render_smart_chart_s2_b1_s4(*, df=None, fig=None, turn_id=None, user_query=None, **_extra):
    if fig:
        fig = apply_veraxus_dark_theme(fig)
        return _display_and_register_chart(fig, df, user_query, turn_id)
    return None

