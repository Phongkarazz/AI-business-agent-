from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s3(*, k=None, v=None, **_extra):
    return (False, (k, v))


def _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b3(*, c=None, df=None, fig=None, k=None, measure_cols=None, **_extra):
    val = df[measure_cols[0]].iloc[0]
    val_num = 0 if pd.isna(val) else val
    m_name = str(measure_cols[0])
    m_lower = m_name.lower()
    is_pct = any(k in m_lower for k in ["percent", "ratio", "rate", "tỷ lệ", "phan_tram", "%"]) or (isinstance(val_num, (int, float)) and 0.0 < float(val_num) <= 100.0 and any(k in m_lower for k in ["pct", "share", "portion"]))

    if is_pct and isinstance(val_num, (int, float)) and 0.0 <= float(val_num) <= 100.0:
        pct_val = float(val_num)
        rem_val = max(0.0, 100.0 - pct_val)
        clean_m = format_col_title(m_name)
        donut_title = (
            f"Cơ Cấu {clean_m} ({pct_val:,.2f}%)"
            if any(k in clean_m.lower() for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "cơ cấu"])
            else f"Tỷ Trọng {clean_m} ({pct_val:,.2f}%)"
        )
        donut_title = clean_chart_title(donut_title)
        fig = px.pie(
            names=[f"{clean_m} ({pct_val:,.2f}%)", f"Còn lại ({rem_val:,.2f}%)"],
            values=[pct_val, rem_val],
            hole=0.55,
            title=donut_title,
            template="plotly_white",
            color_discrete_sequence=["#0068FF", "#E2E8F0"]
        )
        fig.update_traces(
            textinfo="percent+label",
            textposition="outside",
            direction="clockwise"
        )
        fig.update_layout(
            margin=dict(l=20, r=20, t=50, b=50),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
    else:
        name_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["fullname", "name", "tên", "employee", "salesperson"])]
        dept_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["dept", "phòng", "department"])]
        if name_cols:
            entity_lbl = str(df[name_cols[0]].iloc[0])
            if dept_cols:
                entity_lbl += f" ({df[dept_cols[0]].iloc[0]})"
            bar_x = [entity_lbl]
            bar_title = f"Thu Nhập: {entity_lbl}" if any(k in m_lower for k in ["salary", "lương", "thu nhập"]) else f"{format_col_title(m_name)}: {entity_lbl}"
        else:
            bar_x = [format_col_title(m_name)]
            bar_title = f"Chỉ số: {format_col_title(m_name)}"

        curr_prefix = "$" if any(k in m_lower for k in ["salary", "lương", "sales", "amount", "budget"]) else ""
        fig = px.bar(
            x=bar_x,
            y=[val_num],
            text=[f"{curr_prefix}{val_num:,.0f}" if isinstance(val_num, (int, float)) else str(val_num)],
            title=bar_title,
            template="plotly_white"
        )
        fig.update_traces(textposition="outside", marker_color="#0068FF", width=0.35)
        fig.update_layout(
            xaxis_title="",
            yaxis_title=format_col_title(m_name),
            margin=dict(l=20, r=20, t=65, b=50),
            yaxis=dict(range=[0, val_num * 1.25] if isinstance(val_num, (int, float)) and val_num > 0 else None)
        )
    return (k,)


def _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s3(*, k=None, v=None, **_extra):
    return (False, (k, v))


def _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b3(*, c=None, df=None, k=None, label_cols=None, measure_cols=None, r=None, time_col=None, turn_id=None, user_query=None, **_extra):
    effective_label_cols = label_cols if label_cols else ([time_col] if time_col else [])
    if effective_label_cols:
        label_name, label_series, consumed_cols = pick_label_column(df, effective_label_cols)
        if label_name is None:
            st.info("Không tìm thấy cột phù hợp để phân loại lát cắt biểu đồ tròn.")
            return (True, (None))

        plot_df = df.copy()
        plot_df[label_name] = label_series.values

        # Kiểm tra đặc biệt: Bài toán Tỷ trọng Đơn hàng Vượt Chuẩn Trung Bình có cả 2 cột Tỷ Trọng Số Đơn (%) và Tỷ Trọng Doanh Số/Số Hộp (%)
        ord_share_col = next((c for c in measure_cols if any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"])), None)
        val_share_col = next((c for c in measure_cols if c != ord_share_col and any(k in str(c).lower() for k in ["tỷ trọng doanh số", "tỉ trọng doanh số", "tỷ trọng doanh thu", "tỷ trọng số hộp", "revenueshare", "salesshare", "boxesshare"])), None)
        if ord_share_col and val_share_col and 2 <= len(plot_df) <= 6:
            ord_cnt_col = next((c for c in df.columns if c != label_name and any(k in str(c).lower() for k in ["số lượng đơn", "soluongdon", "orderscount"]) and not any(x in str(c).lower() for x in ["%", "tỷ trọng", "tỉ trọng"])), None)
            val_tot_col = next((c for c in df.columns if c != label_name and any(k in str(c).lower() for k in ["tổng doanh số", "tổng doanh thu", "totalsales", "totalrevenue", "tổng số hộp", "totalboxes"]) and not any(x in str(c).lower() for x in ["%", "tỷ trọng", "tỉ trọng", "tb chuẩn", "benchmark"])), None)
            bench_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark", "tb chuẩn"])), None)

            is_box_bm = val_tot_col is not None and any(k in str(val_tot_col).lower() for k in ["hộp", "boxes", "thùng"])
            tot_orders_sum = int(pd.to_numeric(plot_df[ord_cnt_col], errors="coerce").sum() or 0) if ord_cnt_col else 0
            tot_val_sum = float(pd.to_numeric(plot_df[val_tot_col], errors="coerce").sum() or 0.0) if val_tot_col else 0.0
            bench_val_num = float(pd.to_numeric(plot_df[bench_col], errors="coerce").dropna().iloc[0]) if bench_col and not pd.to_numeric(plot_df[bench_col], errors="coerce").dropna().empty else 0.0

            slice_colors = []
            for lbl_v in plot_df[label_name]:
                lbl_l = str(lbl_v).lower()
                if any(k in lbl_l for k in ["trên", "vượt", "lớn hơn", "above", "over"]):
                    slice_colors.append("#0068FF")
                elif any(k in lbl_l for k in ["dưới", "nhỏ hơn", "thấp hơn", "below", "under"]):
                    slice_colors.append("#334155")
                else:
                    slice_colors.append("#10B981")

            ord_custom = [
                f"{int(float(r[ord_cnt_col])):,} đơn" if ord_cnt_col and pd.notna(r[ord_cnt_col]) else ""
                for _, r in plot_df.iterrows()
            ]
            val_custom = [
                (f"{int(float(r[val_tot_col])):,} hộp" if is_box_bm else f"${float(r[val_tot_col]):,.0f}")
                if val_tot_col and pd.notna(r[val_tot_col]) else ""
                for _, r in plot_df.iterrows()
            ]

            val_donut_title = "Cơ Cấu Sản Lượng Hộp (%)" if is_box_bm else "Cơ Cấu Tổng Doanh Số (%)"
            fig = make_subplots(
                rows=1,
                cols=2,
                specs=[[{"type": "domain"}, {"type": "domain"}]],
                subplot_titles=["📦 Cơ Cấu Số Lượng Đơn (%)", f"💰 {val_donut_title}"]
            )
            fig.add_trace(
                go.Pie(
                    labels=plot_df[label_name],
                    values=pd.to_numeric(plot_df[ord_share_col], errors="coerce"),
                    customdata=ord_custom,
                    name="Tỷ Trọng Số Đơn",
                    hole=0.56,
                    marker=dict(colors=slice_colors, line=dict(color="#0F172A", width=2.5)),
                    textinfo="percent",
                    textposition="inside",
                    insidetextorientation="horizontal",
                    textfont=dict(size=13, color="#FFFFFF", family="sans-serif"),
                    hovertemplate="<b>%{label}</b><br>Tỷ trọng đơn: <b>%{value:.2f}%</b><br>Quy mô: <b>%{customdata}</b><extra></extra>",
                    sort=False
                ),
                row=1,
                col=1
            )
            right_colors = [("#10B981" if c == "#0068FF" else c) for c in slice_colors]
            fig.add_trace(
                go.Pie(
                    labels=plot_df[label_name],
                    values=pd.to_numeric(plot_df[val_share_col], errors="coerce"),
                    customdata=val_custom,
                    name=format_col_title(val_share_col),
                    hole=0.56,
                    marker=dict(colors=right_colors, line=dict(color="#0F172A", width=2.5)),
                    textinfo="percent",
                    textposition="inside",
                    insidetextorientation="horizontal",
                    textfont=dict(size=13, color="#FFFFFF", family="sans-serif"),
                    hovertemplate="<b>%{label}</b><br>" + format_col_title(val_share_col) + ": <b>%{value:.2f}%</b><br>Giá trị: <b>%{customdata}</b><extra></extra>",
                    sort=False
                ),
                row=1,
                col=2
            )

            left_badge = f"<b>{tot_orders_sum:,}</b><br><span style='font-size:11px;color:#94a3b8'>Tổng số đơn</span>" if tot_orders_sum > 0 else "<b>100%</b><br><span style='font-size:11px;color:#94a3b8'>Số đơn</span>"
            if tot_val_sum > 0:
                right_val_str = f"{tot_val_sum:,.0f} hộp" if is_box_bm else (f"${tot_val_sum/1e6:,.2f}M" if tot_val_sum >= 1e6 else f"${tot_val_sum:,.0f}")
                right_badge = f"<b>{right_val_str}</b><br><span style='font-size:11px;color:#94a3b8'>{'Tổng số hộp' if is_box_bm else 'Tổng doanh số'}</span>"
            else:
                right_badge = "<b>100%</b><br><span style='font-size:11px;color:#94a3b8'>Doanh số</span>"

            bm_suffix = ""
            if bench_val_num > 0:
                bm_suffix = f" (Ngưỡng TB Chuẩn: {bench_val_num:,.1f} hộp/đơn)" if is_box_bm else f" (Ngưỡng TB Chuẩn: ${bench_val_num:,.2f}/đơn)"

            existing_annots = list(fig.layout.annotations) if fig.layout.annotations else []
            existing_annots.extend([
                dict(text=left_badge, x=0.225, y=0.5, font_size=14, showarrow=False, xanchor="center", yanchor="middle"),
                dict(text=right_badge, x=0.775, y=0.5, font_size=14, showarrow=False, xanchor="center", yanchor="middle")
            ])
            fig.update_layout(
                title=clean_chart_title(f"🍩 Phân Tích Tỷ Trọng Đơn Hàng Vượt Ngưỡng Trung Bình{bm_suffix}"),
                template="plotly_dark",
                margin=dict(l=30, r=30, t=80, b=50),
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=-0.12, xanchor="center", x=0.5),
                annotations=existing_annots
            )
            fig = apply_veraxus_dark_theme(fig)
            return (True, (_display_and_register_chart(fig, df, user_query, turn_id)))

        # Tìm cột giá trị tốt nhất cho Pie: Ưu tiên cột phần trăm/tỷ trọng, hoặc cột lương phòng ban
        pie_val_col = measure_cols[0]
        pct_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["percent", "percentage", "pct", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "phan_tram", "share"])]
        if pct_candidates:
            pie_val_col = pct_candidates[0]
        elif any(k in str(c).lower() for k in ["totalsalary", "total_salary", "salary", "lương"] for c in measure_cols) and any(k in (user_query or "").lower() for k in ["lương", "salary", "chi phí"]):
            sal_candidates = [c for c in measure_cols if any(k in str(c).lower() for k in ["totalsalary", "total_salary", "salary", "lương"]) and not any(x in str(c).lower() for x in ["company", "cong_ty"])]
            if sal_candidates:
                pie_val_col = sal_candidates[0]

        # Nếu quá nhiều lát cắt (> 6), giữ top 5 và gộp phần còn lại vào 'Các đối tượng khác'
        # giúp biểu đồ tròn/donut thanh thoát, không bị rối nhãn hay đè vạch chỉ dẫn
        if len(plot_df) > 6:
            top_df = plot_df.sort_values(pie_val_col, ascending=False).head(5)
            other_sum = plot_df.sort_values(pie_val_col, ascending=False).iloc[5:][pie_val_col].sum()
            other_row = pd.DataFrame([{label_name: "Các đối tượng khác", pie_val_col: other_sum}])
            plot_df = pd.concat([top_df, other_row], ignore_index=True)

        is_val_pct = any(k in str(pie_val_col).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "%"])
        clean_pie_val = format_col_title(pie_val_col)
        clean_label = format_col_title(label_name)

        # Khởi tạo tiêu đề mặc định an toàn cho mọi nhánh Pie chart
        if is_val_pct and any(k in (user_query or "").lower() for k in ["lương", "salary", "chi phí"]):
            chart_title = f"Cơ Cấu Chi Phí Lương theo {clean_label}"
        elif is_val_pct or any(k in (user_query or "").lower() for k in ["tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "cơ cấu", "đóng góp", "share", "phần trăm"]):
            chart_title = f"Tỷ Trọng {clean_pie_val} theo {clean_label}"
        else:
            chart_title = f"Cơ Cấu {clean_pie_val} theo {clean_label}"
        # Bảng màu tương phản cao chuyên dụng cho Donut/Pie chart (Distinct Color Palette)
        # Ngăn chặn hoàn toàn hiện tượng 2 màu tương đồng (như cam - đỏ cam) nằm kề nhau
        pie_palette = [
            "#2563EB",  # Xanh dương hoàng gia (Royal Blue)
            "#059669",  # Xanh ngọc lục bảo (Emerald Green)
            "#D97706",  # Vàng hổ phách đậm (Amber)
            "#7C3AED",  # Tím violet rực rỡ (Purple)
            "#DC2626",  # Đỏ tươi (Crimson Red)
            "#0891B2",  # Xanh cyan đậm (Teal Cyan)
            "#EA580C",  # Cam đậm tương phản (Vibrant Orange)
            "#4F46E5",  # Chàm (Indigo)
            "#10B981",  # Xanh bạc hà (Mint Green)
            "#DB2777",  # Hồng đậm (Pink)
            "#475569",  # Xám đá phiến (Slate)
        ]

        chart_title = clean_chart_title(chart_title)
        is_curr_pie = any(k in str(pie_val_col).lower() for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
        
        fig = px.pie(
            plot_df,
            names=label_name,
            values=pie_val_col,
            hole=0.50,
            title=chart_title,
            template="plotly_white",
            color_discrete_sequence=pie_palette
        )
        
        # Cấu hình đường viền trắng phân cách rõ nét giữa các lát cắt và nhãn
        fig.update_traces(
            textposition='outside',
            textinfo='percent+label',
            insidetextorientation='horizontal',
            marker=dict(line=dict(color='#FFFFFF', width=2)),
            hovertemplate="<b>%{label}</b><br>" + f"{clean_pie_val}: " + ("%{value:,.2f}%" if is_val_pct else ("$%{value:,.2f} (%{percent})" if is_curr_pie else "%{value:,.0f} (%{percent})")) + "<extra></extra>"
        )
        # Loại bỏ hoàn toàn hộp legend đè lên tâm donut; đặt huy hiệu tổng quan ở lỗ giữa
        fig.update_layout(
            margin=dict(l=30, r=30, t=50, b=30),
            showlegend=False,
            uniformtext_minsize=9,
            uniformtext_mode='hide',
            annotations=[
                dict(
                    text="<b>100%</b><br><span style='font-size:11px;color:#94a3b8'>Tổng cộng</span>",
                    x=0.5,
                    y=0.5,
                    font_size=16,
                    showarrow=False
                )
            ]
        )
    elif len(df) == 1:
        val = df[measure_cols[0]].iloc[0]
        val_num = 0 if pd.isna(val) else val
        m_name = str(measure_cols[0])
        try:
            pct_val = float(val_num)
        except (ValueError, TypeError):
            pct_val = 0.0

        rem_val = max(0.0, 100.0 - pct_val) if (0.0 <= pct_val <= 100.0) else 0.0
        clean_m = format_col_title(m_name)
        donut_title = (
            f"Cơ Cấu {clean_m} ({pct_val:,.2f}%)"
            if any(k in clean_m.lower() for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "cơ cấu"])
            else f"Tỷ Trọng {clean_m} ({pct_val:,.2f}%)"
        )
        donut_title = clean_chart_title(donut_title)
        fig = px.pie(
            names=[f"{clean_m} ({pct_val:,.2f}%)", f"Còn lại ({rem_val:,.2f}%)"],
            values=[pct_val, rem_val],
            hole=0.55,
            title=donut_title,
            template="plotly_white",
            color_discrete_sequence=["#0068FF", "#E2E8F0"]
        )
        fig.update_traces(
            textinfo="percent+label",
            textposition="outside",
            direction="clockwise"
        )
        fig.update_layout(
            margin=dict(l=20, r=20, t=50, b=50),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
    else:
        st.info("Biểu đồ tròn cần ít nhất một cột phân loại để chia lát cắt.")
        return (True, (None))
    return (False, (k,))

