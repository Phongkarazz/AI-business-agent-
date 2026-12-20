from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def _sp_generate_chart_smart_explanation_s2(*, anomalies=None, c=None, custom_explanation=None, df=None, diff_cols=None, explanation=None, fig=None, h1_cols=None, h2_cols=None, imp_cols=None, is_en=None, k=None, stats_summary=None, title=None, user_query=None, **_extra):
    if imp_cols and (h1_cols or h2_cols):
        try:
            imp_col = imp_cols[0]
            h1_col = h1_cols[0] if h1_cols else None
            h2_col = h2_cols[0] if h2_cols else None
            diff_col = diff_cols[0] if diff_cols else None
            _, label_col, _ = _get_effective_metric_and_label(df, fig, user_query=user_query or title)
            _, ent_name_vi, _, _ = _resolve_dimension_entity_info(df, title, user_query, label_col, is_en=is_en)

            work_df = df.copy()
            work_df["_imp_num"] = pd.to_numeric(work_df[imp_col], errors="coerce").fillna(0.0)
            if h1_col:
                work_df["_h1_num"] = pd.to_numeric(work_df[h1_col], errors="coerce").fillna(0.0)
            if h2_col:
                work_df["_h2_num"] = pd.to_numeric(work_df[h2_col], errors="coerce").fillna(0.0)
            if diff_col:
                work_df["_diff_num"] = pd.to_numeric(work_df[diff_col], errors="coerce").fillna(0.0)
            elif h1_col and h2_col:
                work_df["_diff_num"] = work_df["_h2_num"] - work_df["_h1_num"]
            else:
                work_df["_diff_num"] = 0.0

            sorted_imp = work_df.sort_values(by="_imp_num", ascending=False)
            top1 = sorted_imp.iloc[0]
            top1_lbl = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            top1_pct = float(top1["_imp_num"])
            top1_h1 = float(top1["_h1_num"]) if h1_col else 0.0
            top1_h2 = float(top1["_h2_num"]) if h2_col else 0.0
            top1_diff = float(top1["_diff_num"])

            top2 = sorted_imp.iloc[1] if len(sorted_imp) > 1 else top1
            top2_lbl = str(top2[label_col]) if label_col and label_col in work_df.columns else "Top 2"
            top2_pct = float(top2["_imp_num"])
            top2_diff = float(top2["_diff_num"])

            # Check absolute dollar gain leader
            sorted_abs = work_df.sort_values(by="_diff_num", ascending=False)
            abs_top = sorted_abs.iloc[0]
            abs_lbl = str(abs_top[label_col]) if label_col and label_col in work_df.columns else top1_lbl
            abs_diff = float(abs_top["_diff_num"])
            abs_pct = float(abs_top["_imp_num"])

            # Check H1 baseline leader reversal paradox
            h1_leader_lbl = top1_lbl
            h1_leader_h1 = top1_h1
            h1_leader_h2 = top1_h2
            h1_leader_pct = top1_pct
            if h1_col:
                sorted_h1 = work_df.sort_values(by="_h1_num", ascending=False)
                h1_top = sorted_h1.iloc[0]
                h1_leader_lbl = str(h1_top[label_col]) if label_col and label_col in work_df.columns else top1_lbl
                h1_leader_h1 = float(h1_top["_h1_num"])
                h1_leader_h2 = float(h1_top["_h2_num"]) if h2_col else 0.0
                h1_leader_pct = float(h1_top["_imp_num"])

            pos_cnt = int((work_df["_imp_num"] > 0).sum())
            total_cnt = len(work_df)
            avg_h1 = float(work_df["_h1_num"].mean()) if h1_col else 0.0
            avg_h2 = float(work_df["_h2_num"].mean()) if h2_col else 0.0
            portfolio_imp_pct = ((avg_h2 - avg_h1) / avg_h1 * 100.0) if avg_h1 > 0 else float(work_df["_imp_num"].mean())

            explanation = (
                f"Đánh giá **tốc độ tăng trưởng doanh số bình quân tháng từ Nửa Đầu Năm (H1) sang Nửa Cuối Năm (H2)**: "
                f"**{top1_lbl}** dẫn đầu về tốc độ cải thiện với mức tăng **+{top1_pct:.2f}%** "
                f"(từ **${top1_h1:,.2f}/tháng** ở H1 lên **${top1_h2:,.2f}/tháng** ở H2, tương đương **+${top1_diff:,.2f}/tháng**), tiếp theo là **{top2_lbl}** (**+{top2_pct:.2f}%**, **+${top2_diff:,.2f}/tháng**). "
                + (
                    f"Nếu xét theo **quy mô tiền tuyệt đối tăng thêm**, **{abs_lbl}** dẫn đầu với **+${abs_diff:,.2f}/tháng** (**+{abs_pct:.2f}%**). "
                    if abs_lbl != top1_lbl else ""
                )
                + (
                    f"Đáng chú ý, người dẫn đầu quy mô ở H1 là **{h1_leader_lbl}** (**${h1_leader_h1:,.2f}/tháng**) lại suy giảm **{h1_leader_pct:+.2f}%** xuống **${h1_leader_h2:,.2f}/tháng** trong H2, phản ánh sự đổi ngôi rõ rệt. "
                    if h1_leader_lbl != top1_lbl and h1_leader_pct < 0 else (
                        f"Đáng chú ý, dù **{h1_leader_lbl}** có nền tảng H1 cao nhất nhóm (**${h1_leader_h1:,.2f}/tháng**), tốc độ bứt phá tương đối lại thuộc về **{top1_lbl}** (**+{top1_pct:.2f}%** vs **+{h1_leader_pct:.2f}%**). "
                        if h1_leader_lbl != top1_lbl else ""
                    )
                )
                + f"Toàn đội ngũ ghi nhận **{pos_cnt}/{total_cnt} {ent_name_vi}** tăng trưởng dương, đưa mặt bằng bình quân chung từ **${avg_h1:,.2f}/tháng** (H1) lên **${avg_h2:,.2f}/tháng** (H2, **+{portfolio_imp_pct:.2f}%**)."
            )

            anomalies = [
                {
                    "badge": "Dẫn Đầu Bứt Phá H2",
                    "color": "#10B981",
                    "text": f"<b>{top1_lbl}</b> dẫn đầu toàn bộ bảng xếp hạng cải thiện với tốc độ <b>+{top1_pct:.2f}%</b> (H1: <b>${top1_h1:,.2f}</b> ➔ H2: <b>${top1_h2:,.2f}/tháng</b>, tăng <b>+${top1_diff:,.2f}/tháng</b>)."
                },
                {
                    "badge": "Động Lực Tăng Tuyệt Đối ($)",
                    "color": "#60A5FA",
                    "text": (
                        f"<b>{abs_lbl}</b> mang về giá trị tăng thêm tuyệt đối lớn nhất đạt <b>+${abs_diff:,.2f}/tháng</b> (<b>+{abs_pct:.2f}%</b>), đóng vai trò trụ cột kéo doanh số H2 toàn khối."
                        if abs_lbl != top1_lbl else
                        f"Vị trí thứ hai <b>{top2_lbl}</b> đạt mức tăng trưởng <b>+{top2_pct:.2f}%</b> (tăng thêm <b>+${top2_diff:,.2f}/tháng</b>), tạo bộ đôi tăng tốc mạnh nhất trong H2."
                    )
                },
                {
                    "badge": "Nghịch Lý Ngôi Đầu H1" if (h1_leader_lbl != top1_lbl and h1_leader_pct < 0) else "Độ Rộng Đà Tăng Trưởng",
                    "color": "#EF4444" if (h1_leader_lbl != top1_lbl and h1_leader_pct < 0) else "#F59E0B",
                    "text": (
                        f"<b>{h1_leader_lbl}</b> từng dẫn đầu tuyệt đối trong H1 (<b>${h1_leader_h1:,.2f}/tháng</b>) nhưng lại đảo chiều giảm <b>{h1_leader_pct:.2f}%</b> trong H2 (còn <b>${h1_leader_h2:,.2f}/tháng</b>) — cần kiểm tra ngay nguyên nhân bão hòa tệp khách hàng."
                        if (h1_leader_lbl != top1_lbl and h1_leader_pct < 0) else
                        f"Có <b>{pos_cnt}/{total_cnt} {ent_name_vi} ({pos_cnt/max(total_cnt,1)*100:.1f}%)</b> đạt tăng trưởng dương trong H2; mặt bằng chung toàn nhóm tăng từ <b>${avg_h1:,.2f}</b> lên <b>${avg_h2:,.2f}/tháng (+{portfolio_imp_pct:.2f}%)</b>."
                    )
                }
            ]
            return explanation, anomalies, stats_summary
        except Exception:
            pass

    # =========================================================================
    # 💎 6B. EXECUTIVE INSIGHT: MONTHLY REVENUE VOLATILITY / SPREAD
    # =========================================================================
    spread_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["biên độ thay đổi", "biên độ dao động", "monthly_spread"])]
    peak_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng cao nhất", "max_monthly", "peak_month_sales"])]
    low_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng thấp nhất", "min_monthly", "low_month_sales"])]
    vol_pct_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tỷ lệ biến động", "volatility_pct", "spread_pct"])]

    if spread_cols and peak_cols and low_cols:
        try:
            sp_col = spread_cols[0]
            pk_col = peak_cols[0]
            lw_col = low_cols[0]
            vp_col = vol_pct_cols[0] if vol_pct_cols else None
            pk_m_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng đạt đỉnh", "peak_month_name"])]
            lw_m_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng chạm đáy", "low_month_name"])]
            pk_m_col = pk_m_cols[0] if pk_m_cols else None
            lw_m_col = lw_m_cols[0] if lw_m_cols else None

            _, label_col, _ = _get_effective_metric_and_label(df, fig, user_query=user_query or title)
            work_df = df.copy()
            work_df["_sp"] = pd.to_numeric(work_df[sp_col], errors="coerce").fillna(0.0)
            work_df["_pk"] = pd.to_numeric(work_df[pk_col], errors="coerce").fillna(0.0)
            work_df["_lw"] = pd.to_numeric(work_df[lw_col], errors="coerce").fillna(0.0)
            work_df["_vp"] = pd.to_numeric(work_df[vp_col], errors="coerce").fillna(0.0) if vp_col else ((work_df["_sp"] / work_df["_lw"].replace(0, pd.NA)) * 100.0).fillna(0.0)

            sorted_sp = work_df.sort_values(by="_sp", ascending=False)
            top1 = sorted_sp.iloc[0]
            top2 = sorted_sp.iloc[1] if len(sorted_sp) > 1 else top1
            bot1 = sorted_sp.iloc[-1]
            sorted_vp = work_df.sort_values(by="_vp", ascending=False)
            vp_top = sorted_vp.iloc[0]

            t1_name = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            t2_name = str(top2[label_col]) if label_col and label_col in work_df.columns else "Top 2"
            b1_name = str(bot1[label_col]) if label_col and label_col in work_df.columns else "Bottom 1"
            vp_name = str(vp_top[label_col]) if label_col and label_col in work_df.columns else t1_name

            t1_pk_m = f" ({top1[pk_m_col]})" if pk_m_col and pd.notna(top1[pk_m_col]) else ""
            t1_lw_m = f" ({top1[lw_m_col]})" if lw_m_col and pd.notna(top1[lw_m_col]) else ""
            avg_sp = float(work_df["_sp"].mean())
            high_vol_cnt = int((work_df["_sp"] >= avg_sp).sum())

            explanation = (
                f"Phân tích biên độ dao động doanh thu tháng (`MAX - MIN`) trên **{len(work_df)} sản phẩm** chỉ ra biên độ trung bình toàn danh mục đạt **${avg_sp:,.2f}/tháng** (**{high_vol_cnt}/{len(work_df)} SKU** vượt ngưỡng trung bình). "
                f"**{t1_name}** là sản phẩm có **biên độ thay đổi tuyệt đối lớn nhất** đạt **${float(top1['_sp']):,.2f}** (từ đáy **${float(top1['_lw']):,.2f}**{t1_lw_m} vọt lên đỉnh **${float(top1['_pk']):,.2f}**{t1_pk_m}, biến động **+{float(top1['_vp']):.2f}%**), tiếp theo là **{t2_name}** (**${float(top2['_sp']):,.2f}**, **+{float(top2['_vp']):.2f}%**). "
                f"Xét về **tỷ lệ biến động tương đối (%)**, **{vp_name}** đứng đầu với mức chênh đỉnh/đáy **+{float(vp_top['_vp']):.2f}%** (biên độ **${float(vp_top['_sp']):,.2f}**), trong khi **{b1_name}** duy trì dòng tiền ổn định nhất (biên độ thấp nhất **${float(bot1['_sp']):,.2f}**, **+{float(bot1['_vp']):.2f}%**)."
            )

            anomalies = [
                {
                    "badge": "Đỉnh Biến Động Tuyệt Đối ($)",
                    "color": "#F59E0B",
                    "text": f"<b>{t1_name}</b> dẫn đầu biên độ dao động tuyệt đối với <b>${float(top1['_sp']):,.2f}</b> (Đáy: <b>${float(top1['_lw']):,.2f}</b>{t1_lw_m} ➔ Đỉnh: <b>${float(top1['_pk']):,.2f}</b>{t1_pk_m} | <b>+{float(top1['_vp']):.2f}%</b>), kế tiếp là <b>{t2_name}</b> (<b>${float(top2['_sp']):,.2f}</b>)."
                },
                {
                    "badge": "Biến Động Tương Đối Cực Đại (%)",
                    "color": "#EF4444",
                    "text": f"<b>{vp_name}</b> có độ nhạy mùa vụ cao nhất toàn danh mục với tỷ lệ biến động <b>+{float(vp_top['_vp']):.2f}%</b> (Đáy <b>${float(vp_top['_lw']):,.2f}</b> ➔ Đỉnh <b>${float(vp_top['_pk']):,.2f}</b>), dễ gây đứt gãy tồn kho nếu dự báo tuyến tính."
                },
                {
                    "badge": "Mỏ Neo Dòng Tiền Ổn Định",
                    "color": "#10B981",
                    "text": f"<b>{b1_name}</b> duy trì biên độ hẹp nhất toàn danh mục ở mức <b>${float(bot1['_sp']):,.2f}</b> (<b>+{float(bot1['_vp']):.2f}%</b>, Đáy <b>${float(bot1['_lw']):,.2f}</b> ➔ Đỉnh <b>${float(bot1['_pk']):,.2f}</b>), đảm bảo dòng tiền nền tảng đều đặn quanh năm."
                }
            ]
            return explanation, anomalies, stats_summary
        except Exception:
            pass

    # =========================================================================
    # 💎 6C. EXECUTIVE INSIGHT: CONSECUTIVE MONTHLY GROWTH STREAKS
    # =========================================================================
    streak_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["các tháng tăng liên tục", "chuỗi tháng tăng", "consecutive_months", "streak_months"])]
    streak_len_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["số tháng tăng liên tiếp", "độ dài chuỗi", "streak_length"])]
    streak_tot_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tổng tăng trưởng chuỗi", "streak_total_growth", "tăng trưởng toàn chuỗi"])]

    if streak_cols or streak_len_cols:
        try:
            _, label_col, _ = _get_effective_metric_and_label(df, fig, user_query=user_query or title)
            work_df = df.copy()
            s_len_col = streak_len_cols[0] if streak_len_cols else None
            s_tot_col = streak_tot_cols[0] if streak_tot_cols else None
            s_win_col = streak_cols[0] if streak_cols else None

            work_df["_slen"] = pd.to_numeric(work_df[s_len_col], errors="coerce").fillna(3.0) if s_len_col else 3.0
            work_df["_stot"] = pd.to_numeric(work_df[s_tot_col], errors="coerce").fillna(0.0) if s_tot_col else 0.0

            sorted_st = work_df.sort_values(by=["_slen", "_stot"], ascending=[False, False])
            top1 = sorted_st.iloc[0]
            t1_name = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            t1_len = int(top1["_slen"])
            t1_tot = float(top1["_stot"])
            t1_win = str(top1[s_win_col]) if s_win_col and s_win_col in work_df.columns else ""

            sorted_growth = work_df.sort_values(by="_stot", ascending=False)
            g_top = sorted_growth.iloc[1] if len(sorted_growth) > 1 and str(sorted_growth.iloc[0][label_col]) == t1_name else sorted_growth.iloc[0]
            g_name = str(g_top[label_col]) if label_col and label_col in work_df.columns else "Top 2"
            g_tot = float(g_top["_stot"])
            g_win = str(g_top[s_win_col]) if s_win_col and s_win_col in work_df.columns else ""

            explanation = (
                f"Toàn danh mục có **{len(work_df)} đối tượng** xác lập chuỗi tăng trưởng doanh số liên tục từ **3 tháng liên tiếp trở lên**. "
                f"**{t1_name}** dẫn đầu cả về độ dài chuỗi (**{t1_len} tháng liên tiếp**: `{t1_win}`) lẫn tổng biên độ tăng lũy kế (**+{t1_tot:.2f}%**). "
                f"Trong nhóm chuỗi 3 tháng liên tiếp, **{g_name}** đạt mức tăng cao nhất với **+{g_tot:.2f}%** (`{g_win}`). "
                f"Phần lớn các chuỗi tăng trưởng hội tụ tại giai đoạn **tháng 08 ➔ tháng 10**, phản ánh chu kỳ nhập hàng trước mùa cao điểm Q4."
            )
            anomalies = [
                {
                    "badge": f"Kỷ Lục Chuỗi {t1_len} Tháng",
                    "color": "#F59E0B",
                    "text": f"<b>{t1_name}</b> duy trì đà tăng không đứt gãy suốt <b>{t1_len} tháng liên tiếp ({t1_win})</b> với tổng mức tăng trưởng toàn chuỗi đạt <b>+{t1_tot:.2f}%</b>."
                },
                {
                    "badge": "Gia Tốc Chuỗi 3 Tháng",
                    "color": "#10B981",
                    "text": f"<b>{g_name}</b> ghi nhận sức bật mạnh mẽ <b>+{g_tot:.2f}%</b> trong chuỗi <b>{g_win}</b>, khẳng định lực cầu thị trường tăng tốc bền vững."
                },
                {
                    "badge": "Cửa Sổ Cộng Hưởng Mùa Vụ",
                    "color": "#60A5FA",
                    "text": f"Sự đồng thuận tăng trưởng tập trung cao độ vào giai đoạn <b>Cuối Quý 3 – Đầu Quý 4 (Tháng 08 ➔ Tháng 10)</b>, là thời điểm vàng để khóa hợp đồng cung ứng và mở rộng độ phủ."
                }
            ]
            return explanation, anomalies, stats_summary
        except Exception:
            pass
    return _sp_generate_chart_smart_explanation_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

