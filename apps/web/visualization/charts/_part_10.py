from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s3(*, active_measure=None, clean_m=None, clean_time=None, diff_unit_or_scale=None, fig=None, is_curr_m=None, is_gender_line=None, k=None, m_name=None, male_cols=None, measure_cols=None, n_time_points=None, sorted_df=None, tick_angle=None, time_color_col=None, v=None, y_range=None, **_extra):
    if not (len(measure_cols) >= 2 and not time_color_col and not is_gender_line and diff_unit_or_scale):
        if is_gender_line:
            curr_metric_name = male_cols[0]
            m_title = f"{m_name} ($)" if is_curr_m else m_name
        else:
            curr_metric_name = measure_cols[0] if (not time_color_col and len(measure_cols) == 1) else (active_measure if time_color_col else "")
            m_title = clean_m if (len(measure_cols) == 1 or time_color_col) else None
        
        is_curr_m = any(k in str(curr_metric_name).lower() for k in ["salary", "budget", "lương", "quỹ", "tiền", "sales", "amount", "revenue", "doanh", "cost", "profit", "$", "spent", "payment"])
        is_vnd_m_line = is_curr_m and is_vnd_context_dataframe(sorted_df, str(curr_metric_name))
        if is_vnd_m_line and m_title and "($)" in str(m_title):
            m_title = str(m_title).replace("($)", "(đ)")
        yaxis_cfg = dict(
            title=m_title,
            tickprefix="" if is_vnd_m_line else ("$" if is_curr_m else ""),
            ticksuffix=" đ" if is_vnd_m_line else "",
            automargin=True
        )
        if y_range is not None:
            yaxis_cfg["range"] = y_range
            yaxis_cfg["autorange"] = False

        fig.update_layout(
            xaxis=dict(
                type="category" if n_time_points <= 36 else None,
                tickangle=tick_angle,
                automargin=True,
                title=clean_time
            ),
            yaxis=yaxis_cfg,
            hovermode="x unified" if (time_color_col or len(measure_cols) > 1 or is_gender_line) else None,
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1) if (time_color_col or len(measure_cols) > 1 or is_gender_line) else None,
            height=520,
            margin=dict(l=40, r=30, t=85, b=75 if tick_angle != 0 else 60)
        )
    return (False, (k, v, locals().get("fig"), locals().get("clean_time"), locals().get("diff_unit_or_scale")))


def _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2(*, bar_texts=None, c=None, df=None, hover_texts=None, is_en=None, is_time_series_data=None, is_top_ranking=None, k=None, label_cols=None, measure_cols=None, non_pct_cols=None, pct_cols=None, r=None, row_identity_col=None, s_val=None, time_col=None, turn_id=None, uq_low=None, user_asked_pct=None, user_query=None, v=None, **_extra):
    cum_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])]
    main_meas_cols = [c for c in measure_cols if c not in cum_cols and not any(k in str(c).lower() for k in ["pct", "percent", "tỷ lệ", "tỉ lệ", "%"])]
    if cum_cols and main_meas_cols and label_cols:
        cum_col = cum_cols[0]
        val_col = main_meas_cols[0]
        lbl_col = label_cols[0]
        plot_df = df.copy()

        if len(plot_df) > 30:
            plot_df = plot_df.head(30)

        tick_angle = 0 if len(plot_df) <= 8 else -35

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(
                x=plot_df[lbl_col],
                y=plot_df[val_col],
                name=format_col_title(val_col),
                marker_color="#0068FF",
                text=plot_df[val_col],
                texttemplate="$%{text:,.0f}" if any(k in val_col.lower() for k in ["sales", "salary", "amount", "budget"]) else "%{text:,.0f}",
                textposition="outside" if len(plot_df) <= 12 else "none",
                hovertemplate="<b>%{x}</b><br>" + format_col_title(val_col) + ": " + ("$%{y:,.0f}" if any(k in val_col.lower() for k in ["sales", "salary", "amount", "budget"]) else "%{y:,.0f}") + "<extra></extra>"
            ),
            secondary_y=False
        )
        fig.add_trace(
            go.Scatter(
                x=plot_df[lbl_col],
                y=plot_df[cum_col],
                name=format_col_title(cum_col),
                mode="lines+markers+text" if len(plot_df) <= 10 else "lines+markers",
                marker=dict(size=8, color="#D97706"),
                line=dict(width=3, color="#D97706"),
                text=plot_df[cum_col],
                texttemplate="%{text:.1f}%",
                textposition="top center",
                hovertemplate="<b>%{x}</b><br>" + format_col_title(cum_col) + ": <b>%{y:.1f}%</b><extra></extra>"
            ),
            secondary_y=True
        )
        fig.add_hline(
            y=80,
            line_dash="dash",
            line_color="#EF4444",
            annotation_text="Ngưỡng 80% Pareto",
            annotation_position="bottom right",
            secondary_y=True
        )
        fig.update_layout(
            title=f"📊 Biểu Đồ Phân Tích Pareto 80/20: {format_col_title(val_col)} & {format_col_title(cum_col)} theo {format_col_title(lbl_col)}",
            template="plotly_dark",
            xaxis=dict(type="category", tickangle=tick_angle, automargin=True, title=format_col_title(lbl_col)),
            yaxis=dict(title=format_col_title(val_col), tickprefix="$" if any(k in val_col.lower() for k in ["sales", "salary", "amount", "budget"]) else ""),
            yaxis2=dict(title=format_col_title(cum_col), ticksuffix="%", range=[0, 105], showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=85, b=85 if tick_angle != 0 else 50)
        )
        fig = apply_veraxus_dark_theme(fig)
        return (True, (_display_and_register_chart(fig, df, user_query, turn_id)))

    # 0.08 Trường hợp đặc biệt: Phân Tích Tỷ Trọng Đơn Hàng So Với Ngưỡng Trung Bình (Order Benchmark Share Grouped Bar)
    is_order_bm_bar = (
        any(any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "phân nhóm đơn"]) for c in df.columns)
        or (
            any(any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark"]) for c in df.columns)
            and any(any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"]) for c in df.columns)
        )
    )
    if is_order_bm_bar and label_cols and len(df) >= 2:
        lbl_col = label_cols[0]
        plot_df = df.copy()
        ord_pct_c = next((c for c in df.columns if any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"])), None)
        val_pct_c = next((c for c in df.columns if c != ord_pct_c and any(k in str(c).lower() for k in ["tỷ trọng doanh số", "tỉ trọng doanh số", "tỷ trọng doanh thu", "tỷ trọng số hộp", "revenueshare", "salesshare", "boxesshare"])), None)
        ord_cnt_c = next((c for c in df.columns if c != lbl_col and any(k in str(c).lower() for k in ["số lượng đơn", "soluongdon", "orderscount"]) and not any(x in str(c).lower() for x in ["%", "tỷ trọng", "tỉ trọng"])), None)
        val_tot_c = next((c for c in df.columns if c != lbl_col and any(k in str(c).lower() for k in ["tổng doanh số", "tổng doanh thu", "totalsales", "totalrevenue", "tổng số hộp", "totalboxes"]) and not any(x in str(c).lower() for x in ["%", "tỷ trọng", "tỉ trọng", "tb chuẩn", "benchmark"])), None)
        bench_c = next((c for c in df.columns if any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark", "tb chuẩn"])), None)

        if ord_pct_c and val_pct_c:
            fig = go.Figure()
            ord_texts = [
                f"{float(r[ord_pct_c]):.2f}% ({int(float(r[ord_cnt_c])):,} đơn)" if ord_cnt_c and pd.notna(r[ord_cnt_c]) else f"{float(r[ord_pct_c]):.2f}%"
                for _, r in plot_df.iterrows()
            ]
            is_box_bm = val_tot_c is not None and any(k in str(val_tot_c).lower() for k in ["hộp", "boxes", "thùng"])
            val_texts = [
                (f"{float(r[val_pct_c]):.2f}% ({int(float(r[val_tot_c])):,} hộp)" if is_box_bm else f"{float(r[val_pct_c]):.2f}% (${float(r[val_tot_c])/1e6:,.2f}M)")
                if val_tot_c and pd.notna(r[val_tot_c]) else f"{float(r[val_pct_c]):.2f}%"
                for _, r in plot_df.iterrows()
            ]
            fig.add_trace(go.Bar(
                x=plot_df[lbl_col],
                y=pd.to_numeric(plot_df[ord_pct_c], errors="coerce"),
                name=format_col_title(ord_pct_c),
                marker_color="#0068FF",
                text=ord_texts,
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>" + format_col_title(ord_pct_c) + ": <b>%{y:.2f}%</b><extra></extra>"
            ))
            fig.add_trace(go.Bar(
                x=plot_df[lbl_col],
                y=pd.to_numeric(plot_df[val_pct_c], errors="coerce"),
                name=format_col_title(val_pct_c),
                marker_color="#10B981",
                text=val_texts,
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>" + format_col_title(val_pct_c) + ": <b>%{y:.2f}%</b><extra></extra>"
            ))
            bm_note = ""
            if bench_c:
                try:
                    bv = float(pd.to_numeric(plot_df[bench_c], errors="coerce").dropna().iloc[0])
                    bm_note = f" (Ngưỡng TB Chuẩn: {bv:,.1f} hộp/đơn)" if is_box_bm else f" (Ngưỡng TB Chuẩn: ${bv:,.2f}/đơn)"
                except Exception:
                    pass
            fig.update_layout(
                barmode="group",
                title=f"📊 Đối Chiếu Tỷ Trọng Số Đơn (%) & {format_col_title(val_pct_c)} theo {format_col_title(lbl_col)}{bm_note}",
                template="plotly_dark",
                xaxis=dict(type="category", title=format_col_title(lbl_col)),
                yaxis=dict(title="Tỷ Trọng (%)", ticksuffix="%", range=[0, 105]),
                legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
                margin=dict(l=40, r=40, t=85, b=50)
            )
            fig = apply_veraxus_dark_theme(fig)
            return (True, (_display_and_register_chart(fig, df, user_query, turn_id)))

    # 0.1 Trường hợp đặc biệt: Biểu đồ Dual-Axis Phân Tích Vượt Ngưỡng Trung Bình (Benchmark & Above-Average Combo Chart)
    bench_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["benchmark", "companyavg", "company_avg", "companyaverage", "avgbenchmark", "benchmarkavg", "overall_avg", "overallavg", "mức trung bình chuẩn", "tb chuẩn", "tb toan"])]
    surplus_pct_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["surpluspct", "surplus_pct", "pctsurplus", "growthpct", "growth_pct", "% vượt", "vượt (%)", "tyle_vuot", "tỷ lệ vượt", "phần trăm vượt"])]
    surplus_val_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["salessurplus", "salarysurplus", "surplus", "mức vượt", "chênh lệch", "diff"]) and c not in surplus_pct_cols]

    if not is_order_bm_bar and (bench_cols or surplus_pct_cols) and label_cols and len(df) >= 2:
        lbl_col = label_cols[0]
        plot_df = df.copy()

        # Xác định cột giá trị chính cùng đơn vị đo lường với cột Benchmark (TotalSales, AvgSalary, Amount, Boxes...)
        non_bench_meas = [
            c for c in measure_cols
            if c not in bench_cols and c not in surplus_pct_cols and c not in surplus_val_cols
            and not any(k in str(c).lower() for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "percent", "pct", "share", "%"])
        ]
        if bench_cols and any(k in str(bench_cols[0]).lower() for k in ["$", "doanh", "sales", "revenue", "salary", "lương", "amount", "tiền"]):
            curr_bench_meas = [c for c in non_bench_meas if any(k in str(c).lower() for k in ["$", "doanh", "sales", "revenue", "salary", "lương", "amount", "tiền"])]
            if curr_bench_meas:
                non_bench_meas = curr_bench_meas
        val_col = non_bench_meas[0] if non_bench_meas else measure_cols[0]

        # Xác định giá trị benchmark thực tế từ CSDL
        bench_val = None
        bench_title = "Ngưỡng Trung Bình Chuẩn Toàn Công Ty"
        if bench_cols:
            try:
                b_cand = pd.to_numeric(plot_df[bench_cols[0]], errors="coerce").dropna()
                if not b_cand.empty:
                    bench_val = float(b_cand.iloc[0])
                    bench_title = format_col_title(bench_cols[0])
            except Exception:
                bench_val = None

        # Xác định cột tỷ lệ % vượt
        pct_col = surplus_pct_cols[0] if surplus_pct_cols else None
        if not pct_col and bench_val and bench_val > 0:
            plot_df["_SurplusPct"] = ((pd.to_numeric(plot_df[val_col], errors="coerce") - bench_val) / bench_val * 100.0).round(2)
            pct_col = "_SurplusPct"

        if len(plot_df) > 30:
            plot_df = plot_df.head(30)

        tick_angle = 0 if len(plot_df) <= 6 else (-35 if len(plot_df) <= 18 else -45)

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        # Định dạng tiền tệ hoặc số nguyên
        is_currency = any(k in val_col.lower() for k in ["sales", "salary", "amount", "budget", "tiền", "doanh", "lương", "revenue", "price"])
        prefix_str = "$" if is_currency else ""
        suffix_str = " hộp" if any(k in val_col.lower() for k in ["boxes", "hộp", "thùng"]) else ""

        # Màu sắc cột (Bar Colors): Xanh Cyan/Neon #00F0FF nếu vượt trung bình, Xám #64748B nếu dưới trung bình
        bar_colors = []
        bar_texts = []
        for _, r in plot_df.iterrows():
            try:
                v = float(r[val_col]) if pd.notna(r[val_col]) else 0.0
            except Exception:
                v = 0.0
            if bench_val is not None and v >= bench_val:
                bar_colors.append("#00F0FF")
            else:
                bar_colors.append("#3B82F6" if bench_val is None else "#64748B")
            
            if abs(v) >= 1_000_000:
                bar_texts.append(f"{prefix_str}{v/1e6:,.2f}M{suffix_str}")
            elif abs(v) >= 1_000:
                bar_texts.append(f"{prefix_str}{v:,.0f}{suffix_str}")
            else:
                bar_texts.append(f"{prefix_str}{v:,.2f}{suffix_str}")

        # 1. Trục Y chính (Primary Y-axis: Bar Chart)
        fig.add_trace(
            go.Bar(
                x=plot_df[lbl_col],
                y=plot_df[val_col],
                name=format_col_title(val_col),
                marker_color=bar_colors,
                text=bar_texts,
                textposition="inside" if len(plot_df) <= 12 else "none",
                insidetextanchor="middle",
                textfont=dict(color="#000000" if len(plot_df) <= 12 else "#FFFFFF", size=11, family="sans-serif"),
                hovertemplate="<b>%{x}</b><br>" + format_col_title(val_col) + ": <b>" + prefix_str + "%{y:,.2f}" + suffix_str + "</b><extra></extra>"
            ),
            secondary_y=False
        )

        # 2. Trục Y thứ 2 (Secondary Y-axis: Line + Markers Chart cho % Vượt Trội)
        if pct_col and pct_col in plot_df.columns:
            pct_texts = [f"+{float(v):.1f}%" if float(v) > 0 else f"{float(v):.1f}%" for v in plot_df[pct_col]]
            fig.add_trace(
                go.Scatter(
                    x=plot_df[lbl_col],
                    y=plot_df[pct_col],
                    name="% Vượt Trội So Với TB (Surplus %)",
                    mode="lines+markers+text" if len(plot_df) <= 10 else "lines+markers",
                    marker=dict(size=10, color="#FF7A00", line=dict(width=2, color="#FFFFFF")),
                    line=dict(width=3, color="#FF7A00"),
                    text=pct_texts,
                    texttemplate="%{text}",
                    textposition="top center",
                    cliponaxis=False,
                    textfont=dict(color="#FF7A00", size=12, family="sans-serif"),
                    hovertemplate="<b>%{x}</b><br>% Vượt Trội: <b>%{y:.1f}%</b><extra></extra>"
                ),
                secondary_y=True
            )

        # 3. Đường Ngưỡng Trung Bình Chuẩn (Horizontal Reference Line)
        if bench_val is not None and bench_val > 0:
            fig.add_hline(
                y=bench_val,
                line_dash="dash",
                line_color="#EF4444",
                line_width=2.5,
                annotation_text=f"🎯 {bench_title}: {prefix_str}{bench_val:,.0f}{suffix_str}",
                annotation_position="top right",
                annotation_font=dict(size=12, color="#EF4444", family="sans-serif"),
                secondary_y=False
            )

        try:
            max_v = float(pd.to_numeric(plot_df[val_col], errors="coerce").max() or 100)
        except Exception:
            max_v = 100.0
        upper_bound = max(max_v, (bench_val or 0)) * 1.25

        y2_dict = dict(title="% Vượt Trội (Surplus %)", ticksuffix="%", showgrid=False)
        if pct_col:
            try:
                max_p = float(pd.to_numeric(plot_df[pct_col], errors="coerce").max() or 10)
                min_p = float(pd.to_numeric(plot_df[pct_col], errors="coerce").min() or 0)
                y2_dict["range"] = [min(0, min_p * 1.3), max(10, max_p * 1.45)]
            except Exception:
                pass

        fig.update_layout(
            title=f"🎯 Biểu Đồ Phân Tích Vượt Ngưỡng Trung Bình (Dual-Axis): {format_col_title(val_col)} theo {format_col_title(lbl_col)}",
            template="plotly_dark",
            xaxis=dict(type="category", tickangle=tick_angle, automargin=True, title=format_col_title(lbl_col)),
            yaxis=dict(title=format_col_title(val_col), tickprefix=prefix_str, range=[0, upper_bound]),
            yaxis2=y2_dict,
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=85, b=85 if tick_angle != 0 else 50)
        )
        fig = apply_veraxus_dark_theme(fig)
        return (True, (_display_and_register_chart(fig, df, user_query, turn_id)))
    return _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2(*, bar_colors=None, bar_texts=None, bench_val=None, c=None, df=None, fig=None, hover_texts=None, is_en=None, is_time_series_data=None, is_top_ranking=None, k=None, label_cols=None, max_p=None, measure_cols=None, non_pct_cols=None, pct_col=None, pct_cols=None, plot_df=None, r=None, row_identity_col=None, s_val=None, tick_angle=None, time_col=None, turn_id=None, uq_low=None, user_asked_pct=None, user_query=None, v=None, x=None, **_extra):
    if len(df) == 1 and len(measure_cols) >= 2:
        (k,) = _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    elif label_cols or time_col:
        _vx_rf, _vx_rv = _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v = _vx_rv
    elif len(df) == 1 and len(measure_cols) == 1:
        (k,) = _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    else:
        candidates = [c for c in df.columns if c not in measure_cols and not is_id_like(c)]
        if not candidates:
            candidates = [c for c in df.columns if c not in measure_cols]
        if not candidates and len(df.columns) > 0:
            candidates = list(df.columns)
        if candidates and measure_cols:
            label_name = candidates[0]
            fig = px.bar(
                df,
                x=label_name,
                y=measure_cols[0],
                title=f"{format_col_title(measure_cols[0])} theo {format_col_title(label_name)}",
                template="plotly_white"
            )
            fig.update_layout(margin=dict(l=20, r=20, t=50, b=50))
        else:
            st.info("Không tìm thấy cột phù hợp để làm nhãn trục X.")
            return (True, (None))
    return _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

