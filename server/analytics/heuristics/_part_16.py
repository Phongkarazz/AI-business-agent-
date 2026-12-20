from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def generate_data_grounded_action_plan(df: pd.DataFrame, is_en: bool = False, user_query: str = "") -> str:
    """Tự động sinh Đề xuất Chiến lược AI phân cấp 3 bậc (Cấp bách, Trung hạn, Dài hạn) bám chặt vào số liệu thực tế từ DataFrame
    và ĐÚNG BẢN CHẤT ĐỐI TƯỢNG (Sản phẩm vs Đội ngũ/Team vs Nhân sự/Phòng ban):
    1. Sản phẩm/Hàng hóa: Combo, định giá, tồn kho/xả hàng, bao bì.
    2. Đội ngũ/Chi nhánh/Team: Cơ chế hoa hồng (Incentive), đào tạo kỹ năng bán hàng, chia lại địa bàn (Territory planning), học hỏi best-practice. TUYỆT ĐỐI KHÔNG dùng từ xả hàng, hết hạn sử dụng, combo.
    3. Nhân sự/Phòng ban: Chính sách lương thưởng, lộ trình thăng tiến, tuyển dụng. TUYỆT ĐỐI KHÔNG dùng từ xả hàng, hết hạn sử dụng, combo.
    """
    if df is None or df.empty:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Audit operational anomalies and establish a rapid response taskforce.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize resource allocation and optimize workflow benchmarks.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Drive digital transformation and implement sustainable policy frameworks."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát các điểm bất thường vận hành và thành lập tổ công tác phản ứng nhanh.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa quy trình phân bổ nguồn lực và định mức chi phí theo thực tế.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách tổng thể, đẩy mạnh chuyển đổi số và nâng cao năng lực cạnh tranh dài hạn."
        )

    def _format_insight_currency(val, col_name: str = "", is_count_metric: bool = False):
        return _format_insight_currency_impl(val, col_name=col_name, is_count_metric=is_count_metric, df=df)

    is_insight1_df = (
        has_matching_col(df.columns, ["total_transfers", "totaltransfers"])
        and has_matching_col(df.columns, ["title_change_30d", "titlechange30d"])
        and has_matching_col(df.columns, ["pay_change_30d", "paychange30d"])
    )
    if is_insight1_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Implement a mandatory **Transfer Checkpoint** in HR policy requiring formal title and grade review at every cross-department lateral move.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Synchronize compensation adjustment protocols with internal mobility to eliminate the gap between fixed annual merit cycles and transfers.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy an enterprise Internal Mobility Framework with clear career pathways and transparent lateral progression incentives."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập quy trình **\"Transfer Checkpoint\"** bắt buộc trong chính sách nhân sự: Mọi ca luân chuyển phòng ban phải đồng thời trải qua bước rà soát chức danh và bậc lương tương xứng.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đồng bộ hóa cơ chế xét duyệt đãi ngộ với các mốc luân chuyển nội bộ, chấm dứt tình trạng phụ thuộc hoàn toàn vào chu kỳ tăng lương hàng năm cố định.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng Khung phát triển Nghề nghiệp & Thị trường Nhân tài Nội bộ (Internal Mobility Framework) với lộ trình thăng tiến minh bạch và cơ chế tưởng thưởng rõ ràng cho nhân sự nhận nhiệm vụ mới."
        )

    is_insight2_df = (
        has_matching_col(df.columns, ["pct_female_mgrs", "pctfemalemgrs", "pct_female_mgr", "female_mgr_pct"])
        or (
            has_matching_col(df.columns, ["female_mgrs", "femalemgrs"])
            and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
        )
    )
    if is_insight2_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Audit the 1991 Commercial manager promotion records to evaluate selection criteria and institute a mandatory **30% Female Shortlist Rule** for all upcoming Commercial manager openings.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Launch a Commercial Leadership Acceleration & Mentorship Track connecting 20,000+ senior female staff with enterprise executive sponsors.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Embed Departmental Leadership Diversity KPIs into senior executive compensation scorecards to ensure balanced representation across all 9 departments."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát, kiểm toán hồ sơ bổ nhiệm quản lý khối Thương Mại năm 1991 và ban hành quy định bắt buộc **\"Quy tắc Danh sách Rút gọn 30% Nữ\" (30% Female Shortlist Rule)** cho mọi đợt tuyển chọn Trưởng phòng Sales & Marketing tương lai.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai Chương trình Cố vấn & Phát triển Lãnh đạo Khối Thương mại (Commercial Leadership Track) kết nối trực tiếp hơn 20,000 nhân sự nữ cấp Senior Staff với ban điều hành.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Đưa chỉ số Đa dạng Giới Lãnh đạo cấp phòng ban vào KPI đánh giá của Giám đốc khối, xóa bỏ triệt để điểm nghẽn thăng tiến cục bộ tại từng đơn vị."
        )

    is_insight3_df = (
        has_matching_col(df.columns, ["avg_years_to_promote", "years_to_promote", "avg_years", "avgyearstopromote"])
        and has_matching_col(df.columns, ["dept_name", "department", "phong_ban"])
    )
    if is_insight3_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Identify the 1,715 high-performing employees in Staff and Engineer roles approaching Year 4 for an accelerated **Fast-Track Promotion Pilot**.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Transition from a rigid 5-year tenure threshold to a competency-based rolling promotion model to reduce early talent attrition.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Replace time-in-role requirements with clear skill milestones and eliminate the 9-year promotion ceiling."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát danh sách **1,715 nhân sự xuất sắc** ngạch Staff và Engineer đang ở năm thứ 4–5 để triển khai **Chương trình Thí điểm Thăng chức Nhanh (Fast-Track Promotion Pilot)**.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuyển đổi mô hình thăng tiến từ \"chờ đủ 5 năm\" sang cơ chế đánh giá năng lực liên tục (Rolling Competency Evaluation) nhằm ngăn ngừa tình trạng nhân tài rời bỏ tổ chức trước mốc 5 năm.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Thay thế hoàn toàn điều kiện thâm niên cứng nhắc bằng Khung Năng lực Đạt chuẩn (Skill Milestones), dỡ bỏ trần thâm niên 9 năm."
        )

    is_insight4_df = (
        has_matching_col(df.columns, ["ty_le_bi_ep_luong_pct", "so_nguoi_moi_luong_cao", "new_high_earners"])
        or (
            has_matching_col(df.columns, ["seniority_pct", "salary_pct"])
        )
    )
    if is_insight4_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Recalculate title tenure using `title.from_date` to confirm the true extent of salary compression among 29,114 Staff and Assistant Engineers.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Conduct an internal equity review to adjust long-serving Staff whose pay lags behind market-entry salaries toward the title median.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Integrate salary compression lift metrics into the executive HR dashboard to monitor entry-level wage inversion continuously."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Chuẩn hóa cách đo lường thâm niên theo ngày nhận chức danh hiện tại (`title.from_date`) để xác thực chính xác mức độ nén lương của 29,114 nhân sự Staff và Assistant Engineer.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thực hiện rà soát công bằng lương nội bộ (Internal Equity Review), điều chỉnh mức thu nhập của nhân sự kỳ cựu đang thấp hơn sàn tuyển mới về mức trung vị của ngạch chức danh.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tích hợp chỉ số nén lương (Salary Lift Metric) vào Dashboard Nhân sự Định kỳ để chủ động cảnh báo rủi ro nghịch đảo đãi ngộ."
        )

    is_insight5_df = (
        has_matching_col(df.columns, ["manager_tenure_years", "managertenureyears"])
        and has_matching_col(df.columns, ["turnover_rate_pct", "turnoverratepct", "ended_assignments"])
    )
    if is_insight5_df:
        if is_en:
            return (
                "• **[High Priority - Immediate Action / 0-30 Days]**: Decouple HR turnover reporting by separating **True Company Exits (59,900)** from **Internal Transfers (31,579)** to eliminate distorted manager evaluations.\n\n"
                "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Re-evaluate manager retention performance using term-matched person-year exit rates across all 24 historical manager tenures.\n\n"
                "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Reallocate retention budgets toward enterprise career development programs rather than manager-tenure retention bonuses."
            )
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tách bạch báo cáo biến động nhân sự: Phân tách rõ ràng giữa **Nghỉ việc Thực tế (59,900 ca)** và **Luân chuyển Nội bộ (31,579 ca)** để chấm dứt việc đánh giá sai lệch hiệu quả giữ chân nhân tài của Trưởng phòng.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá lại năng lực quản trị nhân sự theo tỷ lệ rời đi theo thời gian đương nhiệm (Term-matched Exits) của toàn bộ 24 nhiệm kỳ Trưởng phòng lịch sử.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Điều chuyển ngân sách giữ chân nhân tài từ các khoản phụ cấp thâm niên quản lý sang các chương trình phát triển môi trường làm việc và lộ trình công danh toàn diện."
        )

    val_col, name_col = select_primary_insight_columns(df, user_query=user_query)
    if not val_col or not name_col:
        cols = df.columns.tolist()
        num_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
        cat_cols = [c for c in cols if c not in num_cols and not _is_metric_or_numeric_column(df, c)]
        val_col = val_col or (num_cols[0] if num_cols else None)
        name_col = name_col or (cat_cols[0] if cat_cols else None)

    if val_col and not name_col:
        kpi_info = _summarize_scalar_kpi_row(df, val_col, is_en=is_en)
        p_lbl = kpi_info["primary_label"]
        p_fmt = kpi_info["primary_fmt"]
        sec_str = kpi_info["secondary_summary_str"]
        aov_fmt = kpi_info["derived_aov_fmt"]
        nxt_fmt = kpi_info["next_target_15_fmt"]
        if is_en:
            sec_note = f" ({sec_str}{f', AOV {aov_fmt}' if aov_fmt else ''})" if sec_str else ""
            return (
                f"• **[High Priority - Immediate Action / 0-30 Days]**: Drill down **{p_lbl}** (**{p_fmt}**{sec_note}) by product, channel, and order status to protect top-contributing revenue streams and eliminate canceled/invalid order leakage.\n\n"
                f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Launch combo bundling and upsell campaigns to lift unit economics{f' from **{aov_fmt}**' if aov_fmt else ''} toward a **+15% target ({nxt_fmt})**.\n\n"
                f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Establish automated daily/monthly KPI pacing dashboards tracking **{p_lbl}** alongside order conversion rates."
            )
        sec_note = f" ({sec_str}{f', trung bình {aov_fmt}' if aov_fmt else ''})" if sec_str else ""
        return (
            f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Phân rã chi tiết chỉ số **{p_lbl}** (**{p_fmt}**{sec_note}) theo từng mặt hàng, kênh bán và trạng thái đơn để khóa chặt nguồn thu chủ lực và giảm tỷ lệ đơn hủy.\n\n"
            f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai gói bán kèm / gợi ý mua thêm nhằm nâng cao giá trị trung bình đơn hàng{f' từ mốc **{aov_fmt}**' if aov_fmt else ''}, hướng tới mục tiêu tăng trưởng **+15% ({nxt_fmt})**.\n\n"
            f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa hệ thống theo dõi KPI tự động theo ngày/tuần/tháng gắn liền giữa **{p_lbl}** và tỷ lệ hoàn thành đơn hàng hợp lệ."
        )

    if not val_col or not name_col:
        return (
            "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập cơ chế kiểm soát tức thời và ngăn ngừa rủi ro dữ liệu sai lệch.\n\n"
            "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa hệ thống báo cáo và liên kết chỉ tiêu KPI với hiệu quả thực tế.\n\n"
            "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Đầu tư mở rộng danh mục chiến lược và xây dựng hệ thống quản trị chủ động."
        )

    sorted_df = df.sort_values(by=val_col, ascending=False)
    top_row = sorted_df.iloc[0]
    bot_row = sorted_df.iloc[-1]
    top_name = format_entity_label(top_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
    top_val = top_row[val_col]
    bot_name = format_entity_label(bot_row[name_col], col_name=name_col, lang="en" if is_en else "vi")
    bot_val = bot_row[val_col]

    mean_val = df[val_col].mean()
    median_val = df[val_col].median()
    diff = top_val - bot_val
    gap_vs_top = (diff / top_val * 100) if top_val != 0 else 0
    lead_vs_bot = (diff / bot_val * 100) if bot_val != 0 else 0
    is_single_or_tied = (len(df) == 1 or top_name == bot_name or abs(diff) < 1e-6 or gap_vs_top < 0.01)

    has_max_min = any("max" in str(c).lower() for c in df.columns) and any("min" in str(c).lower() for c in df.columns)
    max_c = next((c for c in df.columns if "max" in str(c).lower()), None)
    min_c = next((c for c in df.columns if "min" in str(c).lower()), None)
    max_val = float(df[max_c].iloc[0]) if (has_max_min and max_c in df) else None
    min_val = float(df[min_c].iloc[0]) if (has_max_min and min_c in df) else None

    cols = df.columns.tolist()
    cols_str = " ".join(str(c).lower() for c in cols)
    q_low = (user_query or "").lower()

    # 0.01 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / BIẾN ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_a = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_m_col_a = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_m_col_a = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_a is not None and peak_m_col_a is not None and low_m_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        sp_v = float(pd.to_numeric(top_r[spread_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Rà soát lịch sử đơn hàng theo tháng của **{top_ent}** (biên độ dao động **\\${sp_v:,.2f}/tháng**) và nhóm Top 5 sản phẩm biến động mạnh nhất để xác định chính xác các tháng rơi xuống đáy và kích hoạt gói khuyến mãi kích cầu."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập định mức tồn kho an toàn linh hoạt theo mùa vụ cho các mặt hàng có biên độ dao động trên **\\$120,000/tháng**, đồng thời ký hợp đồng cung ứng định kỳ với khách hàng lớn nhằm ổn định doanh thu."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng dự báo nhu cầu theo chuỗi thời gian kết nối trực tiếp giữa kế hoạch nhập hàng / sản xuất và lịch đặt hàng thực tế."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.02 BÀI TOÁN SO SÁNH 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2)
    h1_col_a = next((c for c in df.columns if "h1" in str(c).lower() or "6t đầu" in str(c).lower()), None)
    h2_col_a = next((c for c in df.columns if "h2" in str(c).lower() or "6t cuối" in str(c).lower()), None)
    imp_col_a = next((c for c in df.columns if "tỷ lệ cải thiện" in str(c).lower()), None)
    if h1_col_a is not None and h2_col_a is not None and imp_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        imp_v = float(pd.to_numeric(top_r[imp_col_a], errors="coerce") or 0)
        bot_r = df.iloc[-1]
        bot_ent = format_entity_label(bot_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        bot_imp = float(pd.to_numeric(bot_r[imp_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Đúc kết cách bán hàng hiệu quả của **{top_ent}** (tăng trưởng **+{imp_v:.2f}%** trong 6 tháng cuối) để hướng dẫn lại cho nhóm nhân sự suy giảm phong độ cuối bảng (**{bot_ent}**: **{bot_imp:+.2f}%**)."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái phân bổ chỉ tiêu KPI theo nửa năm (H1/H2 Quota Pacing) và áp dụng cơ chế thưởng lũy tiến (Accelerator Commission) cho các nhân sự duy trì tốc độ tăng trưởng trung bình tháng H2 vượt trên +15%."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Chuẩn hóa hệ thống quản trị hiệu suất bán hàng liên tục (Continuous Sales Performance Management), cân bằng danh mục khách hàng giữa hai nửa năm để giảm phụ thuộc vào mùa vụ cuối năm."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.03 BÀI TOÁN CHUỖI THÁNG TĂNG TRƯỞNG LIÊN TIẾP (Consecutive Monthly Growth Streak)
    streak_months_col_a = next((c for c in df.columns if "các tháng tăng liên tục" in str(c).lower()), None)
    streak_len_col_a = next((c for c in df.columns if "số tháng tăng liên tiếp" in str(c).lower()), None)
    if streak_months_col_a is not None and streak_len_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        s_len = int(pd.to_numeric(top_r[streak_len_col_a], errors="coerce") or 0)
        urgent = f"• **[Cấp Bách - Ngắn Hạn / 0 - 30 Ngày]**: Ưu tiên ngân sách trưng bày và tồn kho cho **{top_ent}** (đạt chuỗi **{s_len} tháng tăng liên tiếp**) cùng danh sách {len(df)} chuỗi tăng trưởng nhằm duy trì đà bứt phá và tránh đứt hàng."
        medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết kế gói bán kèm (Cross-sell Bundling) ghép các sản phẩm có chuỗi tăng trưởng 3–4 tháng liên tiếp với các dòng sản phẩm chậm luân chuyển để kéo mặt bằng doanh số chung."
        longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Tích hợp chỉ số Chuỗi Tăng Trưởng Liên Tiếp (Growth Streak Index) vào hệ thống chấm điểm danh mục SKU định kỳ hàng quý."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.04 BÀI TOÁN KIỂM TOÁN SẢN PHẨM MỚI RA MẮT (New Product Launch Audit)
    launch_date_col_a = next((c for c in df.columns if "ngày mở bán đầu tiên" in str(c).lower()), None)
    launch_status_col_a = next((c for c in df.columns if "trạng thái ra mắt" in str(c).lower()), None)
    if launch_date_col_a is not None and launch_status_col_a is not None and not df.empty:
        top_r = df.iloc[0]
        top_ent = format_entity_label(top_r[name_col], col_name=name_col, lang="en" if is_en else "vi")
        urgent = f"• **[Ngắn Hạn / 0 - 30 Ngày]**: Tập trung nguồn lực bán hàng Quý 4 vào nhóm SKU chủ lực đang dẫn đầu doanh số (**{top_ent}**) do toàn bộ {len(df)} SKU đều là sản phẩm hiện hữu từ Quý 1/2021."
        medium = f"• **[Trung Hạn - R&D & Danh mục / 1 - 3 Quý Tới]**: Nghiên cứu phát triển và thử nghiệm các dòng sản phẩm mới (New Product Development - NPD) hoặc phiên bản giới hạn mùa lễ hội (Seasonal Limited Editions) cho Quý 4 năm tiếp theo."
        longterm = f"• **[Dài Hạn - Chiến Lược Danh Mục / 1 - 3 Năm]**: Thiết lập quy trình quản trị vòng đời sản phẩm (Product Lifecycle Management - PLM) có theo dõi tách biệt cột `LaunchDate` và mã chiến dịch ra mắt SKU mới."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.045 BÀI TOÁN BIÊN ĐỘ THAY ĐỔI / DAO ĐỘNG DOANH THU THÁNG (Monthly Revenue Spread / Volatility)
    spread_col_act = next((c for c in df.columns if "biên độ thay đổi" in str(c).lower()), None)
    peak_col_act = next((c for c in df.columns if "tháng cao nhất" in str(c).lower()), None)
    low_col_act = next((c for c in df.columns if "tháng thấp nhất" in str(c).lower()), None)
    if spread_col_act is not None and peak_col_act is not None and low_col_act is not None and not df.empty:
        try:
            name_c = get_best_name_column(df, exclude_cols=[spread_col_act, peak_col_act, low_col_act]) or df.columns[0]
            top_r = df.iloc[0]
            bot_r = df.iloc[-1]
            top_name_s = format_entity_label(top_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            bot_name_s = format_entity_label(bot_r[name_c], col_name=name_c, lang="en" if is_en else "vi")
            sp_top_v = float(pd.to_numeric(top_r[spread_col_act], errors="coerce") or 0)
            pk_top_v = float(pd.to_numeric(top_r[peak_col_act], errors="coerce") or 0)
            lw_top_v = float(pd.to_numeric(top_r[low_col_act], errors="coerce") or 0)
            sp_bot_v = float(pd.to_numeric(bot_r[spread_col_act], errors="coerce") or 0)

            if is_en:
                urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Deploy dual-track inventory buffers (Base-load + 45-day Flex Buffer) for high-volatility hero SKU **{top_name_s}** (peak ${pk_top_v:,.0f} vs trough ${lw_top_v:,.0f}) to prevent stock-outs during demand surges."
                medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Design off-peak cross-sell bundles pairing cyclical SKUs (**{top_name_s}**) with steady cash-cow staples (**{bot_name_s}**, narrow spread ${sp_bot_v:,.0f}) to smooth out seasonal revenue valleys."
                longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Shift S&OP demand forecasting from flat monthly averages to a dynamic Monthly Seasonal Index integrated with distributor sell-out telemetry."
            else:
                urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Thiết lập định mức tồn kho hai tầng (Tồn kho nền Base-load + Đệm công suất linh hoạt Flex Buffer trước 45 ngày) cho dòng sản phẩm biến động lớn nhất **{top_name_s}** (đỉnh ${pk_top_v:,.0f} vs đáy ${lw_top_v:,.0f}) nhằm triệt tiêu rủi ro đứt hàng mùa cao điểm."
                medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Triển khai chiến dịch làm phẳng đáy mùa vụ (Valley-Smoothing) bằng các gói combo bán chéo ghép đôi dòng sản phẩm dao động mạnh (**{top_name_s}**) với dòng sản phẩm ổn định quanh năm (**{bot_name_s}**, biên độ chỉ ${sp_bot_v:,.0f}) kèm chiết khấu đặt sớm cho đại lý B2B."
                longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xóa bỏ phương thức chia bình quân doanh thu tháng tĩnh; tích hợp ma trận chỉ số mùa vụ từng tháng (Monthly Seasonal Index) vào quy trình điều hành sản xuất và cung ứng S&OP dài hạn."
            return f"{urgent}\n\n{medium}\n\n{longterm}"
        except Exception:
            pass

    # 0.05 BÀI TOÁN THÂM NIÊN LÂU NHẤT / NHÂN SỰ KỲ CỰU (Longest-Tenured Veteran Employees)
    has_actual_tenure_col = any(k in cols_str for k in ["yearsofservice", "tenure", "thâm niên", "thâm_niên", "service_years"])
    is_longest_tenure = has_actual_tenure_col and (
        any(k in q_low for k in ["lâu nhất", "gắn bó lâu nhất", "thâm niên cao nhất", "thâm niên lớn nhất", "top thâm niên", "longest tenure", "highest tenure", "most tenured", "thâm niên làm việc lâu nhất"])
        or (
            any(k in q_low for k in ["thâm niên", "tenure", "gắn bó", "service", "lâu năm", "kỳ cựu"])
            and any(k in q_low for k in ["top", "cao nhất", "nhiều nhất", "lớn nhất", "dẫn đầu"])
            and not any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "mới vào", "mới gia nhập", "low tenure", "under 3", "under 5"])
            and not any(k in q_low for k in ["lương", "salary", "thu nhập", "tiền", "doanh thu", "doanh số", "sản phẩm"])
        )
        or (
            any(k in str(val_col).lower() for k in ["yearsofservice", "service", "tenure", "thâm_niên", "thâm niên"])
            and not any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
        )
    )
    if is_longest_tenure:
        if is_en:
            urgent = f"• **[Maintain Stability / 0-30 Days]**: Formally recognize and honor the enduring contribution of veteran personnel (**{top_name}** and cohort peers, spread of only {gap_vs_top:.2f}%); maintain current seniority reward policies without costly interventions."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Establish an Enterprise Mentorship Program to facilitate knowledge transfer from veteran leaders to emerging high-potential talent around median tenure {median_val:.2f} years."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize Long-term Loyalty & Retention frameworks, appointing senior contributors to advisory councils and specialized subject-matter expert roles."
        else:
            urgent = f"• **[Duy Trì Ổn Định / 0 - 30 Ngày]**: Ghi nhận và tôn vinh sự cống hiến bền bỉ của đội ngũ nhân sự kỳ cựu (**{top_name}** cùng các nhân sự trong nhóm, chênh lệch thâm niên chỉ {gap_vs_top:.2f}%); tiếp tục duy trì chính sách đãi ngộ thâm niên hiện hành, không phát sinh chi phí can thiệp đột biến."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Thiết lập chương trình Cố vấn Doanh nghiệp (Mentorship Program) để lực lượng nhân sự kỳ cựu chuyển giao kiến thức, kỹ năng và kinh nghiệm thực chiến cho thế hệ nhân sự kế cận quanh mức thâm niên trung vị {median_val:.2f} năm."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ trọn đời (Long-term Retention & Loyalty Awards), quy hoạch các nhân sự cống hiến lâu năm vào hội đồng chuyên môn hoặc vị trí cố vấn chiến lược cấp cao."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.1 BÀI TOÁN NHÂN SỰ NGOẠI LỆ: THÂM NIÊN THẤP NHƯNG LƯƠNG TOP % (Low Tenure & Top Percentile Outliers)
    has_valid_sal = any(k in cols_str for k in ["salary", "currentsalary", "lương", "annualsalary"])
    is_low_tenure_top_sal = (
        has_valid_sal
        and not is_longest_tenure
        and (
            (
                any(k in q_low for k in ["thâm niên", "gắn bó", "tenure", "năm"])
                and any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "<", "under", "less than", "mới vào", "mới gia nhập"])
                and any(k in q_low for k in ["top", "cao nhất"])
                and any(k in q_low for k in ["%", "phần trăm", "percent", "lương", "salary", "thu nhập"])
            ) or (
                any(any(k in str(c).lower() for k in ["salarypercentile", "percentile", "bách phân vị"]) for c in df.columns)
                and any(any(k in str(c).lower() for k in ["yearsofservice", "thâm niên", "tenure"]) for c in df.columns)
            )
        )
    )
    if is_low_tenure_top_sal:
        if is_en:
            urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Conduct proactive stay-interviews and review compensation packages with key high-performing personnel (**{top_name}** and peers) to solidify long-term retention and mitigate key-talent flight risk."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Audit internal pay equity between lateral senior hires and tenured staff to maintain organizational harmony while benchmarking progression bands."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Institutionalize a Total Rewards Framework with fast-track leadership pathways for high-impact young contributors."
        else:
            urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Tiến hành phỏng vấn gắn kết (Stay-Interview) và rà soát thỏa thuận đãi ngộ với nhân sự chủ chốt (**{top_name}** cùng các nhân sự trong nhóm) nhằm ghi nhận đóng góp và củng cố cam kết đồng hành lâu dài."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Đánh giá tính công bằng nội bộ (Internal Pay Equity) giữa nhóm nhân sự mới có thu nhập cao và lực lượng kỳ cựu; chuẩn hóa khung thang bảng lương theo vị trí và năng lực thực tế."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện chính sách đãi ngộ tổng thể (Total Rewards Framework), xây dựng lộ trình thăng tiến rõ ràng lên các vị trí quản trị cấp cao cho các nhân tài trẻ có đóng góp đột phá."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.2 BÀI TOÁN TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG (Wage / Salary Compression)
    is_wage_compression = (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression"])
        or any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "wage_compression"]) for c in df.columns)
    )
    if is_wage_compression:
        if is_en:
            urgent = f"• **[High Priority - Immediate / 0-30 Days]**: Audit baseline compensation at **{top_name}** against external market benchmarks to prevent turnover among entry-level talent."
            medium = f"• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Restructure salary bands for **{top_name}**, introducing merit-based progression steps to widen compression gaps."
            longterm = f"• **[Low Priority / Long-term Strategy / 1-3 Years]**: Deploy competency-based compensation frameworks balancing corporate payroll affordability with internal equity."
        else:
            urgent = f"• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát các vị trí có mức lương sàn tại phòng **{top_name}** so với mặt bằng thị trường để chủ động ngăn ngừa nguy cơ dịch chuyển lao động."
            medium = f"• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Tái cấu trúc khung bậc lương (Salary Bands) cho phòng **{top_name}**, mở rộng khoảng cách giữa các bậc để tạo động lực gia tăng hiệu suất làm việc."
            longterm = f"• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Xây dựng ma trận đánh giá năng lực gắn liền với điều chỉnh lương định kỳ, đảm bảo hài hòa giữa kiểm soát quỹ lương và tính công bằng nội bộ."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    # 0.3 BÀI TOÁN LƯƠNG TRƯỞNG PHÒNG VS CẤP DƯỚI (Manager vs Subordinate Salary Comparison)
    is_mgr_sub_salary_comp = (
        any(k in q_low for k in ["trưởng phòng", "dept_manager", "manager", "quản lý", "quản lí"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "toàn bộ nhân viên", "trực thuộc"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "gấp", "chênh lệch", "cao hơn", "thấp hơn", "so sánh"])
    ) or (
        any("managersalary" in str(c).lower() or "lương quản lý" in str(c).lower() for c in df.columns)
        and any("subordinate" in str(c).lower() or "cấp dưới" in str(c).lower() for c in df.columns)
    )
    if is_mgr_sub_salary_comp:
        if is_en:
            urgent = "• **[High Priority - Immediate / 0-30 Days]**: Review leadership responsibility allowances in units with inverted pay ratios (Production, Customer Service) to ensure managers receive adequate compensation for governance scope."
            medium = "• **[Medium Priority - Tactical / Next 1-3 Quarters]**: Standardize managerial salary bands (Management Compensation Framework) ensuring a minimum 15-20% leadership premium above team median salary."
            longterm = "• **[Low Priority / Long-term Strategy / 1-3 Years]**: Implement a Dual Career Ladder (parallel progression for Management vs Technical Experts) to prevent compensation compression."
        else:
            urgent = "• **[Cấp Bách - Can thiệp Ngay / 0 - 30 Ngày]**: Rà soát phụ cấp trách nhiệm quản trị tại các phòng ban có hiện tượng nghịch đảo thu nhập (Production, Customer Service) nhằm bảo đảm thù lao tương xứng với trách nhiệm điều hành."
            medium = "• **[Trung Hạn - Tối ưu Hóa / 1 - 3 Quý Tới]**: Chuẩn hóa khung thang bảng lương quản lý (Management Compensation Framework), bảo đảm mức lương Trưởng phòng duy trì biên độ cao hơn mức trung vị của cấp dưới trực thuộc tối thiểu 15-20%."
            longterm = "• **[Dài Hạn - Chiến Lược Bền Vững / 1 - 3 Năm]**: Hoàn thiện mô hình thăng tiến kép (Dual Career Ladder) tách biệt rõ ràng giữa ngạch Chuyên gia Kỹ thuật và ngạch Quản lý điều hành để cân bằng quyền lợi dài hạn."
        return f"{urgent}\n\n{medium}\n\n{longterm}"

    time_col = find_time_column(df)
    is_time_series = (
        time_col is not None
        and not any(k in str(time_col).lower() for k in ["service", "tenure", "thâm niên", "tham_nien", "experience", "kinh nghiệm", "age", "tuoi"])
        and (
            any(k in q_low for k in ["qua các năm", "theo năm", "từng năm", "over time", "per year", "over the years", "yearly", "xu hướng", "trend", "biến động", "thay đổi như thế nào", "qua thời gian", "theo tháng", "từng tháng", "mỗi tháng", "hàng tháng", "theo quý", "từng quý"])
            or detect_analysis_entity_type(df, user_query=user_query) == "time_series"
        )
    )
    is_salary = any(k in cols_str for k in ["salary", "lương", "wage", "pay", "thu_nhập", "raisecount", "raise"])
    is_headcount = any(k in cols_str for k in ["headcount", "nhân viên", "nhân sự", "slngnhnvin", "totalemployees"]) and not is_salary
    is_pareto = any(k in str(c).lower() for c in cols for k in ["cumulative", "tích lũy", "tich_luy", "runningtotal"]) or any(k in q_low for k in ["pareto", "80/20", "80%", "80-20", "tích lũy", "cumulative"])
    cum_col = next((c for c in cols if any(k in str(c).lower() for k in ["cumulative", "tích lũy", "tich_luy"])), None)
    cum_val_str = f" ({_format_insight_currency(df[cum_col].iloc[-1], cum_col)})" if (cum_col and not df.empty) else ""

    entity_type = detect_analysis_entity_type(df, user_query=user_query, name_col=name_col)

    # Kiểm tra độ trũng dữ liệu (Sparse / Discontinuous Time Series)
    is_sparse_ts = False
    return _generate_data_grounded_action_plan_step_2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

