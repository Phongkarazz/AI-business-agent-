from apps.web.visualization.charts._imports import *  # noqa: F401,F403

def _sp_sp_sp_render_smart_chart_s2_b1_s2(*, bar_texts=None, c=None, chart_override=None, df=None, hover_texts=None, is_en=None, label_cols=None, measure_cols=None, n_time=None, r=None, row_identity_col=None, time_col=None, turn_id=None, user_query=None, v=None, vol_c=None, **_extra):
    if chart_override == "Tự động":
        # 0. QUY TẮC ADAPTIVE VIZ: Chặn vẽ biểu đồ vô nghĩa cho kết quả tổng hợp 1 dòng (Single-row metric aggregate)
        # Khi kết quả chỉ có đúng 1 dòng dữ liệu dạng tổng hợp (Single-row summary với nhiều chỉ số đa đơn vị: $, số lượng đơn, số hộp...),
        # việc gom các biến số khác bản chất và thang đo lên cùng một trục Y sẽ gây biến dạng trực quan nghiêm trọng (Scale Distortion).
        # Nguyên tắc chuẩn BI: Ẩn biểu đồ chính, chỉ tập trung hiển thị hàng thẻ KPI chất lượng cao cùng bảng tóm tắt số liệu.
        if len(df) == 1:
            is_single_pct = (
                len(measure_cols) == 1
                and any(k in str(measure_cols[0]).lower() for k in ["percent", "ratio", "rate", "tỷ lệ", "phan_tram", "%"])
                and not any(k in str(measure_cols[0]).lower() for k in ["revenue", "sales", "amount", "salary", "lương", "boxes", "hộp"])
            )
            is_same_unit_benchmark = False
            if len(measure_cols) == 2:
                m1_low = str(measure_cols[0]).lower()
                m2_low = str(measure_cols[1]).lower()
                is_both_sal = any(k in m1_low for k in ["salary", "lương"]) and any(k in m2_low for k in ["salary", "lương"])
                is_both_rev = any(k in m1_low for k in ["revenue", "sales", "amount"]) and any(k in m2_low for k in ["revenue", "sales", "amount"])
                is_both_boxes = any(k in m1_low for k in ["boxes", "box", "hộp"]) and any(k in m2_low for k in ["boxes", "box", "hộp"])
                if (is_both_sal or is_both_rev or is_both_boxes) and ("team" in m1_low or "team" in m2_low or "avg" in m1_low or "avg" in m2_low):
                    is_same_unit_benchmark = True

            is_team_flagship = any("flagship" in c.lower() or "chủ lực" in c.lower() for c in (label_cols + list(df.columns))) and any("team" in c.lower() for c in (label_cols + list(df.columns)))

            if is_single_pct:
                chosen = "Pie"
            elif is_same_unit_benchmark or is_team_flagship:
                chosen = "Bar"
            else:
                return None

        # 1. Nếu mỗi dòng là một cá nhân/thực thể độc lập (có row_identity_col hoặc có tên người first_name/last_name/FullName, Salesperson, Employee, Manager)
        # -> ĐÂY LÀ BẢNG XẾP HẠNG/SO SÁNH CÁ NHÂN, BẮT BUỘC dùng Bar Chart để so sánh giữa các cá nhân, TUYỆT ĐỐI KHÔNG DÙNG Line Chart!
        lbl_low = [str(c).lower() for c in label_cols]
        has_person_names = (
            ("first_name" in lbl_low and "last_name" in lbl_low)
            or any(k in lbl_low for k in ["fullname", "full_name", "họ và tên", "ho_va_ten", "ten_nhan_vien"])
        )
        is_individual_entity = (
            row_identity_col is not None
            or any(INDIVIDUAL_ENTITY_REGEX.search(str(c)) for c in label_cols)
            or has_person_names
        )

        # 2. Nếu có cột tỷ lệ/phần trăm/cơ cấu và số lượng danh mục từ 2 đến 10
        # CHÚ Ý: CHỈ chọn Pie khi có ĐÚNG 1 cột đo lường phân rã thành phần.
        # 2. Nếu có cột tỷ lệ/phần trăm/cơ cấu và số lượng danh mục từ 2 đến 10
        # CHÚ Ý: CHỈ chọn Pie khi có ĐÚNG 1 cột đo lường phân rã thành phần và KHÔNG PHẢI là chuỗi thời gian (time series).
        # Chuỗi thời gian (có time_col và n_time > 1) TUYỆT ĐỐI dùng Line hoặc Bar Chart!
        pct_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["percent", "percentage", "pct", "tỷ lệ", "tỉ lệ", "tỉ trọng", "tỷ trọng", "phan_tram", "share", "ratio"])]
        has_single_pct_col = len(pct_cols) == 1
        uq_low = (user_query or "").lower()
        
        # Chỉ coi là user hỏi % khi có từ khóa rõ ràng, KHÔNG check bare "%" vì sẽ dính vào tên sản phẩm như "85% Dark Bars", "70% Dark Bites"
        user_asked_pct = any(k in uq_low for k in [
            "tỷ lệ", "tỉ lệ", "phần trăm", "percent", "percentage", "cơ cấu", 
            "tỉ trọng", "tỷ trọng", "đóng góp", "chiếm bao nhiêu", "tỷ phần", "tỉ phần"
        ])
        non_pct_cols = [c for c in measure_cols if c not in pct_cols]
        is_top_ranking = any(k in uq_low for k in ["top", "cao nhất", "thấp nhất", "lâu nhất", "xếp hạng", "danh sách", "liệt kê"])
        user_asked_time_trend = (
            any(k in uq_low for k in [
                "qua các", "qua từng", "theo tháng", "theo từng tháng", "từng tháng", "mỗi tháng", "các tháng", "trong các tháng", "hàng tháng",
                "theo năm", "theo từng năm", "từng năm", "mỗi năm", "các năm", "qua các năm", "hàng năm",
                "theo quý", "theo từng quý", "từng quý", "mỗi quý", "các quý", "qua các quý", "hàng quý",
                "theo ngày", "theo từng ngày", "từng ngày", "mỗi ngày", "hàng ngày",
                "biến động", "xu hướng", "diễn biến", "trend", "thay đổi", "tăng trưởng", "tiến trình", "lịch sử", "timeline",
                "khoảng thời gian", "thời gian nào", "thời điểm nào", "giai đoạn nào", "chu kỳ nào", "mốc thời gian",
                "monthly", "quarterly", "yearly", "annually", "over time", "by month", "by quarter", "by year"
            ])
            or bool(re.search(r"\b(theo|trong|qua)\s+(từng|các|mỗi)?\s*(tháng|quý|năm|ngày|month|quarter|year|date)\b", uq_low))
            or (time_col is not None and any(k in uq_low for k in ["theo", "qua", "trong"]) and any(k in str(time_col).lower() for k in ["month", "tháng", "quarter", "quý", "year", "năm", "date", "ngày"]))
        )

        is_order_benchmark_share_df = (
            any(any(k in str(c).lower() for k in ["nhóm đơn hàng", "ordergroup", "order_group", "phân nhóm đơn"]) for c in df.columns)
            or (
                any(any(k in str(c).lower() for k in ["mức tb chuẩn", "avgbenchmark", "benchmark"]) for c in df.columns)
                and any(any(k in str(c).lower() for k in ["tỷ trọng số đơn", "tỉ trọng số đơn", "ordershare", "order_share"]) for c in df.columns)
            )
        )

        # Kiểm tra xem có cột phần trăm nào có tổng xấp xỉ 100% (cơ cấu thành phần khép kín)
        pct_sum_approx_100 = False
        if pct_cols and 2 <= len(df) <= 10:
            for _pc in pct_cols:
                try:
                    s_val = float(pd.to_numeric(df[_pc], errors="coerce").sum())
                    if abs(s_val - 100.0) <= 3.0:
                        pct_sum_approx_100 = True
                        break
                except Exception:
                    pass

        is_distribution_breakdown = (
            is_order_benchmark_share_df
            or (
                (
                    (len(measure_cols) == 1 and (user_asked_pct or (has_single_pct_col and not non_pct_cols)))
                    or (pct_sum_approx_100 and (user_asked_pct or has_single_pct_col))
                    or (user_asked_pct and len(pct_cols) >= 1 and len(df) <= 10)
                )
                and (2 <= len(df) <= 10)
                and (len(pct_cols) <= 2)
                and (not time_col or n_time <= 1)  # TUYỆT ĐỐI không dùng Pie cho chuỗi thời gian n_time > 1
                and not user_asked_time_trend
                and not is_individual_entity
                and not is_top_ranking
                and not any(k in uq_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "thay đổi chức danh", "promotion", "promoted", "tỷ lệ thăng chức", "tỉ lệ thăng chức"])
                and not any(any(k in str(c).lower() for k in ["promotionrate", "thăng chức", "promoted"]) for c in measure_cols)
                and not (len(measure_cols) == 1 and any(k in str(measure_cols[0]).lower() for k in ["rate", "thăng chức", "promotion"]))
                and not (len(measure_cols) == 1 and not user_asked_pct and any(k in str(measure_cols[0]).lower() for k in ["salary", "lương", "thu nhập", "wage", "pay", "sales", "doanh", "amount", "revenue"]))
            )
        )

        is_gender_compare = (
            any(k in uq_low for k in ["so sánh", "compare", "nam", "nữ", "giới tính", "gender"])
            and any(any(k in str(c).lower() for k in ["male", "nam"]) for c in measure_cols)
            and any(any(k in str(c).lower() for k in ["female", "nu", "nữ"]) for c in measure_cols)
        )
        is_multi_measure_compare = (
            any(k in uq_low for k in ["so sánh", "compare", "đối chiếu"])
            and len(measure_cols) >= 2
            and n_time <= 10
        )

        # Phân biệt rõ: Xếp hạng thời gian cực trị (chỉ khi trả về <= 3 mốc thời gian cực trị) vs Xu hướng thời gian (toàn bộ chuỗi >= 4 mốc thời gian)
        is_top_period = (
            any(k in uq_low for k in ["top", "tháng nào", "quý nào", "năm nào"])
            and any(k in uq_low for k in ["cao nhất", "thấp nhất", "nhiều nhất", "ít nhất", "lớn nhất", "nhỏ nhất"])
            and not user_asked_time_trend
            and n_time <= 3
        )
        is_time_series_data = (
            time_col is not None 
            and measure_cols 
            and n_time > 1 
            and not is_top_period
        )

        has_dual_rank_col = any(
            "cao nhất" in " ".join(df[c].astype(str).tolist()).lower()
            and "thấp nhất" in " ".join(df[c].astype(str).tolist()).lower()
            for c in df.columns
            if any(k in str(c).lower() for k in ["nhóm xếp hạng", "nhom_xep_hang", "nhomxephang", "rankgroup", "rank_group"])
        )

        # 1. QUY TẮC VÀNG CHUỖI THỜI GIAN (TIME-SERIES / TEMPORAL TREND):
        # Nếu dữ liệu có trục thời gian (Month, Quarter, Year, Date) với >= 2 mốc thời gian:
        # - Khi người dùng hỏi xu hướng/diễn biến hoặc bảng là chuỗi thời gian thuần túy (not label_cols):
        #   -> BẮT BUỘC CHỌN LINE CHART (hoặc Combo Multi-Metric Time-Series) để đảm bảo tính liên tục niên đại và biểu diễn đầy đủ các chỉ số!
        if is_time_series_data and (user_asked_time_trend or not label_cols or len(df.columns) <= 3):
            chosen = "Line"
        elif is_distribution_breakdown:
            chosen = "Bar Ngang" if len(df) > 6 else "Pie"
        elif has_dual_rank_col and measure_cols:
            chosen = "Bar Ngang"
        elif (is_gender_compare or is_multi_measure_compare) and measure_cols:
            chosen = "Bar"
        elif (
            is_top_ranking 
            or is_individual_entity 
            or any(k in uq_low for k in ["từng dòng", "từng sản phẩm", "mỗi sản phẩm", "các sản phẩm", "dòng sản phẩm", "theo sản phẩm", "từng nhân viên", "mỗi nhân viên", "từng người", "từng khách hàng", "mỗi khách hàng", "per box", "mỗi hộp", "mỗi đơn"])
        ) and not user_asked_time_trend and measure_cols and len(df) <= 25:
            chosen = "Bar Ngang"
        elif is_top_ranking and not user_asked_time_trend and measure_cols:
            chosen = "Bar"
        elif is_individual_entity and measure_cols:
            chosen = "Bar"
        elif time_col and measure_cols and n_time > 1:
            chosen = "Line"
        elif (is_gender_compare or is_multi_measure_compare) and measure_cols:
            chosen = "Bar"
        elif len(df) == 1 and measure_cols and any(k in str(measure_cols[0]).lower() for k in ["percent", "ratio", "rate", "tỷ lệ", "phan_tram"]):
            chosen = "Pie"
        elif measure_cols:
            chosen = "Bar"
        elif len(measure_cols) >= 2:
            chosen = "Scatter"
        else:
            # Kiểm tra nếu dataframe chỉ có cột danh mục / chuỗi (không có cột số)
            # Nhưng có ít nhất 1 cột có các giá trị lặp lại (1 < nunique < len)
            # -> Tự động tổng hợp đếm tần suất (Frequency count) để vẽ biểu đồ
            cat_candidates = [c for c in df.columns if not is_id_like(c)]
            is_anti_join_chart = any(k in (user_query or "").lower() for k in ["chưa từng", "chưa bao giờ", "không bán", "never", "chưa bán"])
            for c in cat_candidates:
                n_unq = df[c].nunique(dropna=True)
                if 1 < n_unq < len(df):
                    counts_df = df[c].replace("", "Chưa phân đội").value_counts().reset_index()
                    count_col_name = "Số lượng nhân sự" if any(k in (user_query or "").lower() for k in ["nhân viên", "nhân sự", "salesperson", "người"]) else "Số lượng đối tượng"
                    counts_df.columns = [c, count_col_name]
                    if is_anti_join_chart:
                        st.caption(f"ℹ️ Phân bổ nhân sự chưa từng phát sinh doanh số theo `{c}`.")
                    else:
                        st.caption(f"ℹ️ Dữ liệu dạng danh mục — tự động tổng hợp số lượng bản ghi theo `{c}` để trực quan hóa.")
                    return render_smart_chart(counts_df, chart_override="Bar", turn_id=f"{turn_id}_freq", user_query=user_query)

            st.info("Không tìm thấy dạng biểu đồ phù hợp — dữ liệu không có chỉ số đo lường số học rõ ràng (các cột số hiện có đều là mã định danh).")
            return None
    else:
        chosen = chart_override

    # Fallback nếu chọn Line/Area nhưng không có cột thời gian hoặc chỉ có 1 mốc thời gian
    if chosen in ("Line", "Area") and (not time_col or n_time <= 1):
        if measure_cols:
            if n_time == 1 and chart_override in ("Line", "Area"):
                st.caption("ℹ️ Dữ liệu chỉ có 1 mốc thời gian duy nhất — tự động hiển thị dưới dạng Bar Chart để hiển thị rõ số liệu.")
            elif not time_col:
                st.warning(
                    "⚠️ Biểu đồ Line/Area cần một cột thời gian hợp lệ, dữ liệu hiện tại không có. "
                    "Tự động chuyển sang Bar Chart để đảm bảo đúng ý nghĩa thống kê."
                )
            chosen = "Bar"
        else:
            st.info("Không có cột thời gian hợp lệ và không đủ dữ liệu để vẽ Bar/Scatter thay thế.")
            return None

    # Xác định cột phân nhóm màu sắc cho Line/Area (ví dụ: phân loại theo Quốc Gia, Team, Sản Phẩm...)
    # CHÚ Ý QUAN TRỌNG: time_color_col TUYỆT ĐỐI KHÔNG ĐƯỢC TRÙNG VỚI time_col VÀ KHÔNG ĐƯỢC LÀ CỘT THỜI GIAN KHÁC
    time_color_col = None
    if chosen in ("Line", "Area") and label_cols:
        other_labels = [c for c in label_cols if c != time_col]
        if other_labels:
            candidate_col, candidate_series, _ = pick_label_column(df, other_labels)
            if candidate_col and candidate_col != time_col:
                if candidate_col not in df.columns and candidate_series is not None:
                    df = df.copy()
                    df[candidate_col] = candidate_series.values
                if candidate_col in df.columns:
                    c_low = str(candidate_col).lower()
                    is_time_like = any(k in c_low for k in ["year", "date", "month", "quarter", "năm", "tháng", "quý", "kỳ", "time", "period"])
                    max_points_per_group = df.groupby(candidate_col)[time_col].count().max() if candidate_col in df.columns else 0
                    # Chỉ phân nhóm màu nếu không phải cột thời gian giả và mỗi nhóm có >= 2 điểm để nối thành đường liên tục
                    if 1 < df[candidate_col].nunique(dropna=True) <= 25 and not is_time_like and max_points_per_group >= 2:
                        time_color_col = candidate_col
    return _sp_sp_sp_render_smart_chart_s2_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_render_smart_chart_s2_b1_s3(*, bar_texts=None, c=None, chosen=None, df=None, hover_texts=None, is_en=None, is_time_series_data=None, is_top_ranking=None, k=None, label_cols=None, m1_low=None, m2_low=None, measure_cols=None, non_pct_cols=None, pct_cols=None, r=None, row_identity_col=None, s_val=None, time_col=None, time_color_col=None, turn_id=None, uq_low=None, user_asked_pct=None, user_query=None, v=None, vol_c=None, **_extra):
    if chosen == "Line" and time_col and measure_cols:
        _vx_rf, _vx_rv = _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v, fig, clean_time, diff_unit_or_scale = _vx_rv

    elif chosen == "Area" and time_col and measure_cols:
        sorted_df = df.sort_values([time_color_col, time_col]) if time_color_col else df.sort_values(time_col)
        n_time_points = sorted_df[time_col].nunique(dropna=True)
        tick_angle = 0 if n_time_points <= 20 else -45

        if time_color_col:
            fig = px.area(
                sorted_df,
                x=time_col,
                y=measure_cols[0],
                color=time_color_col,
                title=f"Xu hướng (Area) {measure_cols[0]} theo {time_col} (Phân nhóm theo {time_color_col})",
                template="plotly_white"
            )
        else:
            fig = px.area(
                sorted_df,
                x=time_col,
                y=measure_cols if len(measure_cols) > 1 else measure_cols[0],
                title=f"Xu hướng (Area) theo {time_col}",
                template="plotly_white"
            )
        fig.update_layout(
            xaxis=dict(
                type="category" if n_time_points <= 36 else None,
                tickangle=tick_angle,
                automargin=True
            ),
            margin=dict(l=20, r=20, t=50, b=50)
        )

    elif chosen == "Bar" and measure_cols:
        # 0. Trường hợp đặc biệt: Biểu đồ Pareto kết hợp 2 trục Y (Dual-Axis Pareto Combo Chart)
        _vx_rf, _vx_rv = _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v = _vx_rv[:2]
        if len(_vx_rv) >= 3:
            fig = _vx_rv[2]

    elif chosen in ("Pie", "Biểu đồ tròn (Pie)", "Pie (Tròn)") and measure_cols:
        _vx_rf, _vx_rv = _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        (k,) = _vx_rv

    elif chosen in ("Bar Ngang", "Bar Cột Ngang", "Bar Ngang (Xếp hạng)", "Horizontal Bar") and measure_cols:
        _vx_rf, _vx_rv = _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v = _vx_rv[:2]
        if len(_vx_rv) >= 3:
            fig = _vx_rv[2]

    elif chosen == "Scatter" and len(measure_cols) >= 2:
        x_m = measure_cols[0]
        y_m = measure_cols[1]
        hover_name = label_cols[0] if label_cols else None
        fig = px.scatter(
            df, x=x_m, y=y_m,
            hover_name=hover_name,
            title=f"Tương quan giữa {x_m} và {y_m}",
            template="plotly_white"
        )
        fig.update_layout(margin=dict(l=20, r=20, t=50, b=50))
    else:
        st.info("Không thể vẽ biểu đồ với các cột hiện có.")
        return None
    return _sp_sp_sp_render_smart_chart_s2_b1_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1(*, c=None, df=None, hover_texts=None, is_en=None, k=None, m1_low=None, m2_low=None, measure_cols=None, time_col=None, time_color_col=None, turn_id=None, uq_low=None, user_query=None, v=None, vol_c=None, **_extra):
    sorted_df = df.sort_values([time_color_col, time_col]) if time_color_col else df.sort_values(time_col)
    n_time_points = sorted_df[time_col].nunique(dropna=True)
    max_time_str_len = max([len(str(x)) for x in sorted_df[time_col].dropna().head(20)], default=0)
    if n_time_points > 20 or max_time_str_len > 7:
        tick_angle = -35 if max_time_str_len <= 12 else -45
    else:
        tick_angle = 0
    y_range = None
    diff_unit_or_scale = False

    male_cols = [
        c for c in measure_cols
        if any(k in str(c).lower() for k in ["male", "nam", "men", "đàn ông"])
        and not any(g in str(c).lower() for g in ["female", "nữ", "nu", "women", "phụ nữ", "chênh lệch", "chenh lech", "gap", "diff", "difference", "thâm hụt", "vượt", "spread"])
    ]
    female_cols = [
        c for c in measure_cols
        if any(k in str(c).lower() for k in ["female", "nu", "nữ", "women", "phụ nữ"])
        and not any(g in str(c).lower() for g in ["chênh lệch", "chenh lech", "gap", "diff", "difference", "thâm hụt", "vượt", "spread"])
    ]
    gap_cols = [
        c for c in measure_cols
        if any(k in str(c).lower() for k in ["chênh lệch", "chenh lech", "gap", "diff", "difference", "thâm hụt", "vượt", "spread"])
    ]
    is_gender_line = bool(male_cols and female_cols and not time_color_col)
    return _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2(*, c=None, df=None, diff_unit_or_scale=None, female_cols=None, gap_cols=None, hover_texts=None, is_en=None, is_gender_line=None, k=None, m1_low=None, m2_low=None, male_cols=None, measure_cols=None, n_time_points=None, sorted_df=None, tick_angle=None, time_col=None, time_color_col=None, turn_id=None, uq_low=None, user_query=None, v=None, vol_c=None, x=None, y_range=None, **_extra):
    if time_color_col:
        # Nếu có nhiều chỉ số (như P&L gồm Doanh Thu, Chi Phí, Lợi Nhuận, Tỷ Suất LN):
        k, fig, clean_time, diff_unit_or_scale = _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    else:
        _vx_rf, _vx_rv = _sp_sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s2_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        k, v, fig, clean_time, diff_unit_or_scale = _vx_rv
    return _sp_sp_sp_sp_sp_render_smart_chart_s2_b1_s3_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

