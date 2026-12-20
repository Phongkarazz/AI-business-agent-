from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2_s2_b2_s2_b1_s8(*, active_measures=None, color_col=None, fig=None, is_composition_100=None, is_en=None, is_gender_salary_comp=None, is_headcount_salary_comp=None, is_headcount_stack=None, is_mgr_sub_salary_comp=None, is_pnl_comp=None, is_tenure_cohort_salary_comp=None, k=None, label_name=None, max_val=None, plot_df=None, tick_angle=None, v=None, x=None, **_extra):
    if len(active_measures) == 1:
        meas = active_measures[0]
        meas_lower = str(meas).lower()
        is_pct = any(k in meas_lower for k in ["margin", "pct", "percent", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "%", "share", "ratio"])
        is_curr = any(k in meas_lower for k in ["salary", "lương", "cost", "revenue", "sales", "amount", "profit", "ordervalue", "tiền", "price", "giá", "đơn giá", "dongia", "giaban", "spread", "delta"])
        is_raises = any(k in meas_lower for k in ["raise", "tăng lương", "tang_luong", "tăng_lương", "salary_increase", "salaryincrease", "increases", "số lần", "so lan", "lần tăng", "lan tang"])
        is_boxes = any(k in meas_lower for k in ["box", "thùng", "hộp", "thung", "hop"]) and not is_curr
        is_orders = any(k in meas_lower for k in ["order", "đơn hàng", "don_hang", "giao dịch", "transaction"])
        is_title_count = any(k in meas_lower for k in ["title", "chức danh", "chuc_danh", "titles", "titlecount", "title_count"])
        is_hc = (
            any(k in meas_lower for k in ["headcount", "nhân sự", "nhan_su", "nhân viên", "nhan_vien", "totalemployees", "slngnhnvin", "emp_count", "employee_count", "staff_count", "quy mô nhân sự", "quymo", "người", "nguoi"])
            or (any(k in meas_lower for k in ["count", "số lượng", "so_luong"]) and not any(k in meas_lower for k in ["box", "thùng", "hộp", "order", "đơn", "raise", "lần", "sản phẩm", "product", "item", "title", "chức danh"]))
        ) and not is_curr and not is_raises and not is_boxes and not is_orders and not is_title_count

        trace_up = {"textposition": "outside"}
        if not color_col:
            # Tự động gán màu sắc trực quan nếu phân loại theo Giới tính (Nam Xanh #0068FF, Nữ Hồng #EC4899)
            is_gender_label = any(k in str(label_name).lower() for k in ["gender", "giới tính", "gioi_tinh", "sex"]) or (set(plot_df[label_name].astype(str).str.strip().str.upper().unique()).issubset({"M", "F", "NAM", "NỮ", "MALE", "FEMALE"}))
            if is_gender_label and len(plot_df) <= 4:
                gender_colors = ["#0068FF" if str(x).strip().upper() in ["M", "NAM", "MALE"] else "#EC4899" for x in plot_df[label_name]]
                trace_up["marker_color"] = gender_colors
            else:
                trace_up["marker_color"] = "#0068FF"

        if is_pct:
            trace_up["texttemplate"] = "%{y:.2f}%"
            fig.update_traces(**trace_up)
            try:
                max_val = float(plot_df[meas].max() or 0)
            except Exception:
                max_val = 100.0
            y_max_bound = min(100.0, max_val * 1.25) if max_val > 0 else 10.0
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas), ticksuffix="%", range=[0, y_max_bound])
            )
        elif is_curr:
            trace_up["texttemplate"] = "$%{y:,.2f}" if any('.' in str(v) for v in plot_df[meas]) else "$%{y:,.0f}"
            fig.update_traces(**trace_up)
            try:
                max_val = float(plot_df[meas].max() or 0)
            except Exception:
                max_val = 100.0
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas), range=[0, max_val * 1.15])
            )
        elif is_raises:
            u_r = " lần" if not is_en else " times"
            trace_up["texttemplate"] = f"%{{y:,.0f}}{u_r}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )
        elif is_boxes:
            u_b = " hộp" if not is_en else " boxes"
            trace_up["texttemplate"] = f"%{{y:,.0f}}{u_b}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )
        elif is_orders:
            u_o = " đơn" if not is_en else " orders"
            trace_up["texttemplate"] = f"%{{y:,.0f}}{u_o}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )
        elif is_title_count:
            u_t = " chức danh" if not is_en else " titles"
            trace_up["texttemplate"] = f"%{{y:,.0f}}{u_t}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )
        elif is_hc:
            u_h = " người" if not is_en else " reps"
            trace_up["texttemplate"] = f"%{{y:,.0f}}{u_h}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )
        else:
            trace_up["texttemplate"] = "%{y:,.0f}"
            fig.update_traces(**trace_up)
            fig.update_layout(
                showlegend=bool(color_col),
                yaxis=dict(title=format_col_title(meas))
            )

    t_margin = 85 if (is_pnl_comp or is_mgr_sub_salary_comp or is_tenure_cohort_salary_comp or is_gender_salary_comp or is_headcount_salary_comp or is_composition_100 or is_headcount_stack) else 50
    fig.update_layout(
        xaxis=dict(title=format_col_title(label_name), type="category", tickangle=tick_angle, automargin=True),
        margin=dict(l=40, r=25, t=t_margin, b=90 if tick_angle != 0 else 50)
    )
    return (False, (k, v))

