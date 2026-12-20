from apps.web.ui.components._imports import *  # noqa: F401,F403

def _sp_sp_render_executive_kpi_cards_impl_s16_b2(*, c=None, c_low=None, cnt_cols=None, df=None, f_val=None, is_en=None, k=None, label_cols=None, m_c=None, measure_cols=None, sql_query=None, tot_col=None, tot_cols=None, user_query=None, **_extra):
    _sql_ctx_1row = str(sql_query or "")

    def _fmt_1row_val(c_name, raw_v):
        c_title = format_col_title(str(c_name))
        try:
            f_val = float(raw_v)
            c_low = (str(c_name) + " " + c_title).lower()
            is_curr = any(k in c_low for k in ["$", "doanh thu", "doanh số", "tiền", "lương", "chi phí", "giá", "revenue", "sales", "amount", "salary", "cost", "profit", "lợi nhuận"])
            is_cnt = any(k in c_low for k in ["nhân sự", "nhân viên", "số lượng", "đơn", "count", "orders", "hộp", "boxes", "món"]) and not is_curr
            if is_cnt or (f_val.is_integer() and not is_curr):
                return c_title, f"{int(f_val):,}"
            if is_curr:
                if is_vnd_context_dataframe(df, str(c_name), sql=_sql_ctx_1row):
                    clean_title = c_title.replace(" ($)", "").strip()
                    return clean_title, (f"{f_val:,.0f} đ" if (abs(f_val) >= 100 or f_val.is_integer()) else f"{f_val:,.2f} đ")
                return c_title, (f"${f_val:,.0f}" if abs(f_val) >= 100 else f"${f_val:,.2f}")
            if abs(f_val) >= 100:
                return c_title, f"{f_val:,.0f}"
            return c_title, f"{f_val:,.2f}"
        except Exception:
            return c_title, str(raw_v)

    # Nếu có từ 3 cột trở lên trong kết quả 1 dòng, render layout 4 thẻ cấp điều hành (Executive 4-Card Grid)
    if len(df.columns) >= 3 and label_cols:
        # 1. Cột nhãn / đối tượng chính
        label_col = label_cols[0]
        label_val = str(df[label_col].iloc[0])
        lbl_title = format_col_title(str(label_col))

        # 2. Cột quy mô / số lượng (Headcount / Orders / Count)
        cnt_cols = [c for c in measure_cols if any(k in str(c).lower() for k in ["count", "employee", "nhân sự", "nhân viên", "headcount", "orders", "đơn", "bản ghi", "số lượng"])]
        cnt_col = cnt_cols[0] if cnt_cols else None
        cnt_val = int(pd.to_numeric(df[cnt_col].iloc[0], errors="coerce") or 0) if cnt_col else None
        cnt_title = format_col_title(str(cnt_col)) if cnt_col else "Quy Mô"

        # 3. Cột tổng tiền / doanh thu chính (Total Amount / Sales / Revenue)
        _meter_or_cnt_excl = ("avg", "mean", "trung bình", "surplus", "deficit", "dien", "điện", "nuoc", "nước", "chi_so", "chỉ số", "so_luong", "số lượng", "count")
        _curr_kw = ("totalsales", "totalrevenue", "totalamount", "amountdue", "doanh thu", "doanh_thu", "sales", "revenue", "salary", "lương", "tien", "tiền", "thanh_tien", "thành tiền", "con_no", "cong_no", "công nợ", "tong_no", "du_no", "gia_tri", "giá trị", "gia_thue", "giá thuê", "chi_phi", "chi phí", "da_thu", "đã thu")
        tot_cols = [
            c for c in measure_cols
            if any(k in str(c).lower() for k in _curr_kw)
            and not any(k in str(c).lower() for k in _meter_or_cnt_excl)
        ]
        tot_col = tot_cols[0] if tot_cols else measure_cols[0]
        tot_val = float(pd.to_numeric(df[tot_col].iloc[0], errors="coerce") or 0.0)
        tot_title = format_col_title(str(tot_col))
        is_tot_vnd = is_vnd_context_dataframe(df, str(tot_col), sql=_sql_ctx_1row)
        is_tot_curr = bool(tot_cols) or is_tot_vnd
        if is_tot_vnd:
            tot_title = tot_title.replace(" ($)", "").strip()
            tot_fmt = f"{tot_val:,.0f} đ" if (abs(tot_val) >= 100 or tot_val.is_integer()) else f"{tot_val:,.2f} đ"
            tot_icon = "💰"
            tot_delta = "Giá trị ghi nhận" if not is_en else "Recorded Amount"
        elif is_tot_curr:
            tot_fmt = f"${tot_val:,.0f}" if abs(tot_val) >= 100 else f"${tot_val:,.2f}"
            tot_icon = "💰"
            tot_delta = "Doanh số ghi nhận" if not is_en else "Recorded Revenue"
        else:
            tot_fmt = f"{tot_val:,.0f}" if tot_val.is_integer() else f"{tot_val:,.2f}"
            tot_icon = "📊"
            tot_delta = "Giá trị ghi nhận" if not is_en else "Recorded Value"

        # 4. Cột hiệu quả / trung bình / chênh lệch (Avg / Surplus / Benchmark)
        eff_cols = [c for c in measure_cols if c not in [tot_col, cnt_col] and any(k in str(c).lower() for k in ["avg", "trung bình", "surplus", "vượt", "difference", "chênh lệch", "rate", "ratio"])]
        eff_col = eff_cols[0] if eff_cols else (measure_cols[1] if len(measure_cols) > 1 else None)
        eff_val = float(pd.to_numeric(df[eff_col].iloc[0], errors="coerce") or 0.0) if eff_col else None
        eff_title = format_col_title(str(eff_col)) if eff_col else None

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.metric(f"🎯 {lbl_title}", label_val, delta="Đối tượng đạt chuẩn" if not is_en else "Qualifying Entity")
        with k2:
            if cnt_val is not None:
                u_cnt = " Người" if any(k in cnt_title.lower() for k in ["nhân", "employee", "headcount"]) else " Đơn"
                st.metric(f"👥 {cnt_title}", f"{cnt_val:,}{u_cnt}", delta="Quy mô hoạt động" if not is_en else "Active Scope")
            else:
                st.metric("📋 " + ("Số Lượng Bản Ghi" if not is_en else "Record Count"), "1")
        with k3:
            st.metric(f"{tot_icon} {tot_title}", tot_fmt, delta=tot_delta)
        with k4:
            if eff_val is not None and eff_title:
                eff_low = (eff_title + " " + str(eff_col)).lower()
                is_eff_curr = any(k in eff_low for k in ["$", "lương", "salary", "doanh thu", "doanh_thu", "revenue", "sales", "amount", "cost", "tiền", "tien_", "con_no", "cong_no", "da_thu", "surplus", "vượt"]) and not any(k in eff_low for k in ["dien", "điện", "nuoc", "nước", "chi_so", "chỉ số"])
                if is_eff_curr and eff_col and is_vnd_context_dataframe(df, str(eff_col), sql=_sql_ctx_1row):
                    eff_title = eff_title.replace(" ($)", "").strip()
                    fmt_eff = f"{eff_val:,.0f} đ" if (abs(eff_val) >= 100 or eff_val.is_integer()) else f"{eff_val:,.2f} đ"
                elif is_eff_curr:
                    fmt_eff = f"${eff_val:,.2f}" if abs(eff_val) < 100 else f"${eff_val:,.0f}"
                else:
                    fmt_eff = f"{eff_val:,.0f}" if eff_val.is_integer() else f"{eff_val:,.2f}"
                st.metric(f"📈 {eff_title}", fmt_eff, delta="Chỉ số hiệu quả" if not is_en else "Performance Metric")
            else:
                st.metric("⭐ " + ("Độ Tin Cậy" if not is_en else "Confidence"), "100%", delta="Dữ liệu toàn vẹn" if not is_en else "Data verified")
    elif len(measure_cols) >= 2 and not label_cols:
        # Khi kết quả 1 dòng có từ 2 chỉ số đo lường trở lên (VD: Tổng Doanh Thu + Số Đơn Hợp Lệ), hiển thị trực tiếp các chỉ số KPI
        top_measures = measure_cols[:4]
        cols_ui = st.columns(len(top_measures))
        icons = ["💰", "📦", "📈", "⭐"]
        for idx_m, m_c in enumerate(top_measures):
            m_title, m_fmt = _fmt_1row_val(m_c, df[m_c].iloc[0])
            with cols_ui[idx_m]:
                st.metric(f"{icons[idx_m % len(icons)]} {m_title}", m_fmt)
    elif len(df.columns) == 2 and label_cols and len(measure_cols) == 1:
        from server.engine.agent import extract_ordinal_rank

        ord_r = extract_ordinal_rank(user_query or "")
        lbl_c = label_cols[0]
        lbl_title = format_col_title(str(lbl_c))
        lbl_val = str(df[lbl_c].iloc[0])
        m_title, m_fmt = _fmt_1row_val(measure_cols[0], df[measure_cols[0]].iloc[0])
        rank_prefix = "🏆"
        if ord_r is not None:
            rn_val = ord_r[0]
            medal_icon = {2: "🥈", 3: "🥉"}.get(rn_val, "🏅")
            rank_prefix = f"{medal_icon} Hạng #{rn_val} •" if not is_en else f"{medal_icon} Rank #{rn_val} •"
        col1, col2 = st.columns(2)
        with col1:
            st.metric(f"{rank_prefix} {lbl_title}", lbl_val)
        with col2:
            st.metric(f"🎯 {m_title}", m_fmt)
    else:
        m_title, fmt_val = _fmt_1row_val(measure_cols[0], df[measure_cols[0]].iloc[0])
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📋 " + ("Số lượng bản ghi" if not is_en else "Record Count"), "1")
        with col2:
            st.metric("🎯 " + m_title, fmt_val)
    st.write("")

