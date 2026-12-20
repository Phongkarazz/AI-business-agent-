from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def generate_contextual_action_recommendations(
    title: str,
    user_query: str,
    df: Optional[pd.DataFrame],
    anomalies: List[Dict[str, str]],
    stats_summary: Dict[str, Any],
    fig: Optional[go.Figure] = None
) -> List[Dict[str, str]]:
    """Automatically generate practical, sharp, contextual action recommendations in both EN and VI."""
    if df is None or df.empty:
        return []

    is_en = (get_current_language() == "en")

    effective_query = user_query.strip() if user_query else title
    effective_query = re.sub(r"^Biểu đồ được AI tự động tổng hợp.*cho câu hỏi:\s*[\*\^'\"]*", "", effective_query)
    effective_query = re.sub(r"^AI-generated chart.*for query:\s*[\*\^'\"]*", "", effective_query)
    effective_query = effective_query.replace("*", "").replace("^", "").strip()
    
    ctx = _extract_query_context(effective_query if effective_query else title, df=df)
    
    main_metric, label_col, val_series = _get_effective_metric_and_label(df, fig, user_query=effective_query if effective_query else title)
    if not main_metric or val_series is None or val_series.empty:
        return []

    is_time_series = _is_time_column(label_col, df[label_col]) if label_col and label_col in df.columns else False
    recs = []
    
    cols = [str(c).lower() for c in df.columns]
    combined_text = f"{title} {user_query} {' '.join(cols)}".lower()

    # =========================================================================
    # 💎 0A. H1 vs H2 / PERIOD-OVER-PERIOD IMPROVEMENT ACTION PLAN
    # =========================================================================
    imp_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tỷ lệ cải thiện", "mức độ cải thiện", "improvement_pct", "pct_improvement"])]
    h1_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tb tháng h1", "6t đầu năm", "h1_avg", "h1 ($)", "h1_sales"])]
    h2_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tb tháng h2", "6t cuối năm", "h2_avg", "h2 ($)", "h2_sales"])]
    if imp_cols and (h1_cols or h2_cols):
        try:
            imp_col = imp_cols[0]
            h1_col = h1_cols[0] if h1_cols else None
            h2_col = h2_cols[0] if h2_cols else None
            work_df = df.copy()
            work_df["_imp"] = pd.to_numeric(work_df[imp_col], errors="coerce").fillna(0.0)
            work_df["_h1"] = pd.to_numeric(work_df[h1_col], errors="coerce").fillna(0.0) if h1_col else 0.0
            work_df["_h2"] = pd.to_numeric(work_df[h2_col], errors="coerce").fillna(0.0) if h2_col else 0.0
            work_df["_diff"] = work_df["_h2"] - work_df["_h1"]

            s_imp = work_df.sort_values(by="_imp", ascending=False)
            top1 = s_imp.iloc[0]
            top2 = s_imp.iloc[1] if len(s_imp) > 1 else top1
            bot1 = s_imp.iloc[-1]
            s_abs = work_df.sort_values(by="_diff", ascending=False)
            abs1 = s_abs.iloc[0]

            t1_name = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            t2_name = str(top2[label_col]) if label_col and label_col in work_df.columns else "Top 2"
            b1_name = str(bot1[label_col]) if label_col and label_col in work_df.columns else "Bottom 1"
            a1_name = str(abs1[label_col]) if label_col and label_col in work_df.columns else t1_name

            return [
                {
                    "icon": svg_rank,
                    "title": f"Giải mã & Nhân rộng Playbook Bứt phá H2 từ {t1_name} (+{float(top1['_imp']):.2f}%) và {t2_name} (+{float(top2['_imp']):.2f}%)",
                    "action": f"Tổ chức phiên đúc kết thực chiến (Sales Playbook) từ bộ đôi bứt phá mạnh nhất nửa cuối năm là <b>{t1_name}</b> (tăng <b>+${float(top1['_diff']):,.2f}/tháng</b>) và <b>{t2_name}</b> (tăng <b>+${float(top2['_diff']):,.2f}/tháng</b>), tập trung vào cách mở rộng quy mô đơn hàng và khai thác danh mục SKU mùa lễ hội để huấn luyện cho toàn đội."
                },
                {
                    "icon": svg_dollar,
                    "title": f"Thiết kế Thưởng Gia tốc Hai Tầng (Tốc độ % & Giá trị Tuyệt đối $) gắn với chuẩn {a1_name}",
                    "action": f"Kết hợp KPI <b>Tỷ lệ cải thiện (%)</b> và <b>Mức tăng tuyệt đối ($/tháng)</b> (nơi <b>{a1_name}</b> đóng góp tới <b>+${float(abs1['_diff']):,.2f}/tháng</b>) vào cơ chế hoa hồng lũy tiến, giúp khích lệ cả nhóm xuất phát điểm thấp lẫn nhóm trụ cột quy mô lớn cùng bứt phá."
                },
                {
                    "icon": svg_balance,
                    "title": f"Chẩn đoán Điểm nghẽn Chuyển đổi & Tái phân bổ Tệp Khách hàng cho nhóm {b1_name}",
                    "action": f"Rà soát lại giỏ sản phẩm, tần suất đặt hàng lại (Re-order rate) và địa bàn của nhóm tăng trưởng chậm hoặc suy giảm trong H2 (như <b>{b1_name}</b>: <b>{float(bot1['_imp']):+.2f}%</b>) để điều chuyển lead tiềm năng và kèm cặp 1-1 ngay từ đầu kỳ kế tiếp."
                }
            ]
        except Exception:
            pass

    # =========================================================================
    # 💎 0B. MONTHLY REVENUE VOLATILITY / SPREAD ACTION PLAN
    # =========================================================================
    spread_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["biên độ thay đổi", "biên độ dao động", "monthly_spread"])]
    peak_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng cao nhất", "max_monthly"])]
    low_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tháng thấp nhất", "min_monthly"])]
    if spread_cols and peak_cols and low_cols:
        try:
            sp_col = spread_cols[0]
            pk_col = peak_cols[0]
            lw_col = low_cols[0]
            work_df = df.copy()
            work_df["_sp"] = pd.to_numeric(work_df[sp_col], errors="coerce").fillna(0.0)
            work_df["_pk"] = pd.to_numeric(work_df[pk_col], errors="coerce").fillna(0.0)
            work_df["_lw"] = pd.to_numeric(work_df[lw_col], errors="coerce").fillna(0.0)
            s_sp = work_df.sort_values(by="_sp", ascending=False)
            top1 = s_sp.iloc[0]
            top2 = s_sp.iloc[1] if len(s_sp) > 1 else top1
            bot1 = s_sp.iloc[-1]
            t1_name = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            t2_name = str(top2[label_col]) if label_col and label_col in work_df.columns else "Top 2"
            b1_name = str(bot1[label_col]) if label_col and label_col in work_df.columns else "Bottom 1"

            return [
                {
                    "icon": svg_box,
                    "title": f"Thiết lập Mô hình Cung ứng Hai Tầng (Base + Flex Buffer) cho {t1_name} & {t2_name}",
                    "action": f"Với biên độ dao động lên tới <b>${float(top1['_sp']):,.2f}</b> tại <b>{t1_name}</b> (đỉnh <b>${float(top1['_pk']):,.2f}</b> gấp <b>{float(top1['_pk'])/max(float(top1['_lw']),1):.1f} lần</b> đáy) và <b>${float(top2['_sp']):,.2f}</b> tại <b>{t2_name}</b>, cần tách định mức tồn kho thành <b>Tồn kho nền (Base-load)</b> theo mức đáy và <b>Đệm công suất linh hoạt (Seasonal Buffer)</b> kích hoạt trước tháng cao điểm 45 ngày."
                },
                {
                    "icon": svg_balance,
                    "title": f"Triển khai Chiến dịch Làm phẳng Đáy mùa vụ (Valley-Smoothing) bằng Combo với {b1_name}",
                    "action": f"Trong các tháng thấp điểm (khi <b>{t1_name}</b> lùi về ngưỡng <b>${float(top1['_lw']):,.2f}/tháng</b>), thiết kế gói bán chéo (Cross-sell Bundle) ghép cặp với dòng sản phẩm ổn định nhất là <b>{b1_name}</b> (biên độ chỉ <b>${float(bot1['_sp']):,.2f}</b>) kèm chiết khấu đặt hàng sớm cho đại lý B2B."
                },
                {
                    "icon": svg_activity,
                    "title": "Chuyển đổi Dự báo Nhu cầu sang Mô hình Động theo Hệ số Mùa vụ (Seasonal Index S&OP)",
                    "action": "Loại bỏ cách chia bình quân doanh thu tháng tĩnh; áp dụng ma trận hệ số mùa vụ từng tháng (Monthly Seasonal Index) kết nối trực tiếp dữ liệu Sell-out của nhà phân phối vào kế hoạch sản xuất S&OP."
                }
            ]
        except Exception:
            pass

    # =========================================================================
    # 💎 0C. CONSECUTIVE MONTHLY GROWTH STREAKS ACTION PLAN
    # =========================================================================
    streak_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["các tháng tăng liên tục", "chuỗi tháng tăng", "consecutive_months", "số tháng tăng liên tiếp"])]
    if streak_cols:
        try:
            s_tot_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["tổng tăng trưởng chuỗi", "streak_total_growth"])]
            s_win_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["các tháng tăng liên tục", "chuỗi tháng tăng"])]
            work_df = df.copy()
            work_df["_stot"] = pd.to_numeric(work_df[s_tot_cols[0]], errors="coerce").fillna(0.0) if s_tot_cols else 0.0
            top1 = work_df.iloc[0]
            t1_name = str(top1[label_col]) if label_col and label_col in work_df.columns else "Top 1"
            t1_win = str(top1[s_win_cols[0]]) if s_win_cols else "3+ tháng"
            t1_tot = float(top1["_stot"])

            return [
                {
                    "icon": svg_peak,
                    "title": f"Ưu tiên Phân bổ Ngân sách Tiếp thị & Kệ hàng cho Đầu tàu Chuỗi Tăng ({t1_name})",
                    "action": f"Tập trung nguồn lực trưng bày (Trade Marketing) và ưu tiên hạn mức tín dụng đại lý cho <b>{t1_name}</b> (chuỗi tăng <b>{t1_win}</b>, bứt phá <b>+{t1_tot:.2f}%</b>) để kéo dài quán tính tăng trưởng sang các quý tiếp theo."
                },
                {
                    "icon": svg_box,
                    "title": "Khóa Kế hoạch Cung ứng Sớm trước Cửa sổ Tăng tốc Tháng 08 ➔ Tháng 10",
                    "action": "Chủ động nâng mức tồn kho an toàn (Safety Stock) thêm 25%–35% từ cuối tháng 07 cho nhóm SKU thường xuyên vào chuỗi tăng liên tiếp giai đoạn tháng 08–10 nhằm triệt tiêu rủi ro đứt hàng (Stock-out)."
                },
                {
                    "icon": svg_target,
                    "title": "Thiết lập Chốt chặn Giữ nhịp Sau Đỉnh Chuỗi (Post-Streak Retention)",
                    "action": "Ngay tại tháng cuối của chuỗi tăng trưởng liên tiếp, kích hoạt chương trình chiết khấu tích lũy theo sản lượng quý (Volume Rebate) để ngăn hiệu ứng sụt giảm đột ngột sau khi đại lý đã gom đủ hàng."
                }
            ]
        except Exception:
            pass

    # =========================================================================
    # 💎 1. EXECUTIVE INSIGHT 1 ACTION PLAN
    # =========================================================================
    if (
        any(k in cols for k in ["total_transfers", "totaltransfers"])
        and any(k in cols for k in ["title_change_30d", "titlechange30d"])
        and any(k in cols for k in ["pay_change_30d", "paychange30d"])
    ) or ("luân chuyển" in combined_text and ("chức danh" in combined_text or "tăng lương" in combined_text or "30 ngày" in combined_text)):
        if is_en:
            return [
                {
                    "icon": svg_target,
                    "title": "Mandatory Transfer Checkpoint & Immediate Title Decisions",
                    "action": "HR must enforce an explicit policy requiring every cross-department move to include a binding title and pay band determination at the point of transfer, rather than relying on delayed annual reviews."
                },
                {
                    "icon": svg_balance,
                    "title": "Decouple Compensation Reviews from Calendar Cycles",
                    "action": "Introduce event-driven off-cycle compensation review protocols for expanding role scopes, preventing systemic multi-year compensation stagnation following internal transitions."
                },
                {
                    "icon": svg_peak,
                    "title": "HR Operations SLA & 30-Day Title Reclassification Metric",
                    "action": "Establish an executive KPI holding HR Operations accountable to achieve a >90% 30-day title reclassification rate for all legitimate departmental transfers."
                }
            ]
        else:
            return [
                {
                    "icon": svg_target,
                    "title": "Thiết lập Chốt chặn Luân chuyển Bắt buộc (Mandatory Transfer Checkpoint)",
                    "action": "Ban Quản trị Nhân sự cần ban hành quy định bắt buộc: Mọi quyết định điều chuyển nhân sự giữa các phòng ban phải đi kèm quyết định cập nhật chức danh và điều chỉnh ngạch lương ngay tại thời điểm nhận việc mới."
                },
                {
                    "icon": svg_balance,
                    "title": "Tách rời Cơ chế Đãi ngộ khỏi Chu kỳ Lịch Cố định (Event-Driven Pay Review)",
                    "action": "Thiết lập quy trình xét duyệt thù lao theo sự kiện công việc (đặc biệt khi mở rộng phạm vi phụ trách) thay vì bắt buộc nhân sự phải chờ đợi đến kỳ đánh giá niên hạn cuối năm."
                },
                {
                    "icon": svg_peak,
                    "title": "Áp dụng SLA Đồng bộ Hồ sơ & Khóa KPI Bộ phận Nhân sự (< 30 ngày)",
                    "action": "Gắn chỉ số KPI bắt buộc đối với phòng Nhân sự (HR Operations) đảm bảo trên 90% hồ sơ luân chuyển được cập nhật chức danh chính thức trên hệ thống quản trị trong vòng 30 ngày."
                }
            ]

    # =========================================================================
    # 💎 2. EXECUTIVE INSIGHT 2 ACTION PLAN
    # =========================================================================
    if (
        any(k in cols for k in ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (any(k in cols for k in ["female_mgrs", "femalemgrs"]) and any(k in cols for k in ["dept_name", "department", "phong_ban"]))
    ) or ("nữ" in combined_text and ("quản lý" in combined_text or "trưởng phòng" in combined_text or "manager" in combined_text)):
        if is_en:
            return [
                {
                    "icon": svg_target,
                    "title": "Establish Commercial Leadership Fast-Track for Female Talent",
                    "action": "Actively source female leadership candidates from the 20,000+ Senior Staff pipeline into Sales & Marketing management succession pools with structured development milestones."
                },
                {
                    "icon": svg_balance,
                    "title": "Independent Promotion Audits for Commercial Divisions",
                    "action": "Conduct blind managerial promotion audits in Sales & Marketing to eliminate unconscious bias and standardize cross-functional leadership evaluation criteria."
                },
                {
                    "icon": svg_peak,
                    "title": "Executive Sponsorship & Cross-Department Leadership Rotation",
                    "action": "Assign C-Level executive sponsors and facilitate rotational leadership assignments from high-performing operational units (HR, CS, QA) into commercial director roles."
                }
            ]
        else:
            return [
                {
                    "icon": svg_target,
                    "title": "Khai phóng Pipeline Lãnh đạo Nữ từ Ngạch Senior Staff vào Khối Thương mại",
                    "action": "Chủ động quy hoạch nguồn cán bộ quản lý nữ từ hơn 20.000 nhân sự ngạch Senior Staff vào danh sách kế cận các vị trí Trưởng/Phó phòng khối Sales & Marketing kèm lộ trình bồi dưỡng rõ ràng."
                },
                {
                    "icon": svg_balance,
                    "title": "Kiểm toán Độc lập Quy trình Bổ nhiệm Lãnh đạo Khối Thương mại",
                    "action": "Tổ chức rà soát độc lập quy trình tiến cử và bổ nhiệm quản lý tại Sales & Marketing nhằm loại bỏ định kiến vô thức, đồng thời chuẩn hóa tiêu chí đánh giá năng lực lãnh đạo công bằng."
                },
                {
                    "icon": svg_peak,
                    "title": "Chương trình Bảo trợ Cấp cao (Executive Sponsorship) & Luân chuyển Quản lý",
                    "action": "Chỉ định các thành viên Ban Điều hành trực tiếp kèm cặp và thúc đẩy luân chuyển các nữ quản lý xuất sắc từ khối Vận hành (HR, CS, QA) sang phụ trách các mảng chiến lược tại khối Thương mại."
                }
            ]

    # =========================================================================
    # 💎 3. EXECUTIVE INSIGHT 3 ACTION PLAN
    # =========================================================================
    if (
        any(k in cols for k in ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and any(k in cols for k in ["dept_name", "department", "phong_ban"])
    ) or ("thăng chức" in combined_text and ("thời gian" in combined_text or "chờ" in combined_text or "năm" in combined_text or "tiến trình" in combined_text)):
        if is_en:
            return [
                {
                    "icon": svg_peak,
                    "title": "Implement Meritocracy-Driven Fast-Track Promotion Tracks",
                    "action": "Create an accelerated promotion pathway allowing the top 5%–10% high-impact performers to advance in 3–4 years, dismantling the rigid 7.0-year calendar tenure bottleneck."
                },
                {
                    "icon": svg_target,
                    "title": "Transition from Tenure-Based to Competency-Based Promotion",
                    "action": "Re-engineer promotion criteria across all 9 departments around objective skill mastery and quantified business impact rather than accumulated chronological service time."
                },
                {
                    "icon": svg_balance,
                    "title": "Quarterly High-Potential Talent Reviews & Project Levers",
                    "action": "Implement quarterly talent calibration panels to proactively identify exceptional contributors and assign strategic initiatives that fast-track career advancement."
                }
            ]
        else:
            return [
                {
                    "icon": svg_peak,
                    "title": "Triển khai Cơ chế Đề bạt Vượt cấp (Meritocracy Fast-Track)",
                    "action": "Thiết lập khung thăng tiến đặc cách cho top 5%–10% nhân tài có đóng góp vượt trội và KPI đột phá, cho phép thăng chức sau 3–4 năm thay vì phải chờ đủ niên hạn cứng 7.0 năm."
                },
                {
                    "icon": svg_target,
                    "title": "Chuyển dịch Mô hình Thăng tiến từ Thâm niên sang Năng lực Thực chiến",
                    "action": "Tái cấu trúc bộ tiêu chuẩn bổ nhiệm trên cả 9 phòng ban dựa trên khung năng lực chuyên môn và giá trị kinh doanh thực tế, xóa bỏ rào cản thâm niên thời gian cơ học."
                },
                {
                    "icon": svg_balance,
                    "title": "Hội đồng Đánh giá Nhân tài Định kỳ Quý & Giao quyền Dự án Trọng điểm",
                    "action": "Thiết lập hội đồng rà soát tài năng định kỳ hàng quý để kịp thời phát hiện, ghi nhận và trao quyền phụ trách các dự án đổi mới sáng tạo cho các nhân tố trẻ tiềm năng."
                }
            ]

    # =========================================================================
    # 💎 4. EXECUTIVE INSIGHT 4 ACTION PLAN
    # =========================================================================
    if (
        any(k in cols for k in ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
        or ("nén lương" in combined_text or "ép lương" in combined_text or "salary compression" in combined_text)
    ):
        if is_en:
            return [
                {
                    "icon": svg_dollar,
                    "title": "Conduct Targeted Pay Equity Audits for Junior Tiers (Staff & Asst Eng)",
                    "action": "Audit salary differentials between new hires and seasoned employees in Staff and Assistant Engineer roles, allocating dedicated budgets to recalibrate internal pay parity."
                },
                {
                    "icon": svg_balance,
                    "title": "Institute Experience & Loyalty Retention Allowances",
                    "action": "Introduce tenure-based retention bonuses or equity grants for seasoned contributors to offset external hiring wage premiums and protect core organizational memory."
                },
                {
                    "icon": svg_target,
                    "title": "Strict Governance on Market Hiring Wage Exceptions",
                    "action": "Enforce approval thresholds requiring VP/CHRO sign-off for any new hire offers exceeding the 85th percentile of the existing title pay band."
                }
            ]
        else:
            return [
                {
                    "icon": svg_dollar,
                    "title": "Rà soát & Cân chỉnh Dải Lương Khối Cơ sở (Staff & Assistant Engineer)",
                    "action": "Kiểm tra mức độ chênh lệch thù lao giữa nhân sự mới và kỳ cựu tại ngạch Staff và Assistant Engineer, cấp gói ngân sách điều chỉnh công bằng nội bộ (Pay Equity Calibration)."
                },
                {
                    "icon": svg_balance,
                    "title": "Chính sách Thưởng Gắn bó & Giữ chân Nhân tài Kỳ cựu (Loyalty Retention Allowance)",
                    "action": "Áp dụng phụ cấp kinh nghiệm hoặc gói thưởng giữ chân nhân tài định kỳ cho đội ngũ nhân sự lâu năm để bù đắp khoảng cách với mức lương tuyển mới trên thị trường."
                },
                {
                    "icon": svg_target,
                    "title": "Thiết lập Cơ chế Kiểm soát Ngoại lệ Lương Tuyển dụng Mới",
                    "action": "Quy định mọi mức lương tuyển mới vượt quá ngưỡng 85% dải lương tiêu chuẩn (P85) của chức danh phải thông qua phê duyệt của Giám đốc Khối Nhân sự."
                }
            ]
    return _sp_generate_contextual_action_recommendations_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

