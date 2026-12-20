from apps.web.visualization.chart_modal._imports import *  # noqa: F401,F403

def _sp_generate_contextual_action_recommendations_s3(*, bot_fmt=None, bot_name=None, bot_row=None, bot_val=None, ctx=None, df=None, entity_kind=None, is_en=None, k=None, label_col=None, main_metric=None, metric_for_fmt=None, recs=None, sorted_df=None, title=None, top1_fmt=None, top1_name=None, top1_row=None, top1_val=None, unit_plural_vi=None, user_query=None, val_series=None, **_extra):
    if str(main_metric).lower() == "metricsum" and (
        any(k in f"{title} {user_query}".lower() for k in ["doanh thu", "thành tiền", "tiền nhập", "công nợ", "vnđ", "vnd", "(đ)"])
        or (not is_en and float(val_series.max()) >= 10000)
    ):
        metric_for_fmt = "Doanh thu (đ)"

    # -------------------------------------------------------------
    # CASE 6A: SALES & DISTRIBUTION CHANNELS (KÊNH BÁN)
    # -------------------------------------------------------------
    if entity_kind == "channel":
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("Primary Channel" if is_en else "Kênh chủ lực")
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else ("Secondary Channel" if is_en else "Kênh bổ trợ")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        tot_v = float(val_series.sum())
        top1_share = (top1_val / tot_v * 100.0) if tot_v > 0 else 0.0
        bot_share = (bot_val / tot_v * 100.0) if tot_v > 0 else 0.0
        top1_fmt = _format_metric_val(top1_val, metric_for_fmt)
        bot_fmt = _format_metric_val(bot_val, metric_for_fmt)

        if is_en:
            recs.append({
                "icon": svg_peak,
                "title": f"Optimize Service & Basket Value on Leading Channel ({top1_name})",
                "action": f"Maintain service speed and point-of-sale consultation on <b>{top1_name}</b> ({top1_fmt}, <b>{top1_share:.1f}%</b> share) to protect core revenue."
            })
            recs.append({
                "icon": svg_target,
                "title": f"Expand Conversion & Repeat Orders on {bot_name}",
                "action": f"Strengthen repeat-order reminders, quick ordering, and delivery support on <b>{bot_name}</b> ({bot_fmt}, <b>{bot_share:.1f}%</b> share) to balance channel mix."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Synchronize Customer Care Across Channels",
                "action": f"Connect customer profiles from <b>{top1_name}</b> to <b>{bot_name}</b> for convenient re-ordering and higher retention."
            })
        else:
            recs.append({
                "icon": svg_peak,
                "title": f"Tối ưu trải nghiệm & giá trị đơn hàng tại kênh chủ lực ({top1_name})",
                "action": f"Duy trì tốc độ phục vụ và tư vấn bán kèm tại kênh <b>{top1_name}</b> ({top1_fmt}, chiếm <b>{top1_share:.1f}%</b>) để giữ vững nguồn doanh thu trụ cột."
            })
            recs.append({
                "icon": svg_target,
                "title": f"Thúc đẩy tần suất đặt hàng qua kênh {bot_name}",
                "action": f"Đẩy mạnh nhắc lịch mua lại định kỳ, đặt hàng nhanh và giao tận nơi qua kênh <b>{bot_name}</b> ({bot_fmt}, chiếm <b>{bot_share:.1f}%</b>) nhằm mở rộng doanh thu đa kênh."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Đồng bộ chăm sóc khách hàng giữa các kênh bán",
                "action": f"Kết nối tệp khách mua trực tiếp tại <b>{top1_name}</b> sang kênh <b>{bot_name}</b> để tăng tỷ lệ khách quay lại mà không tốn thêm chi phí thu hút mới."
            })
        return recs

    # -------------------------------------------------------------
    # CASE 6B: PAYMENT METHODS (PHƯƠNG THỨC THANH TOÁN)
    # -------------------------------------------------------------
    if entity_kind == "payment":
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else "Top 1"
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else "Bottom"
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        tot_v = float(val_series.sum())
        top1_share = (top1_val / tot_v * 100.0) if tot_v > 0 else 0.0
        top1_fmt = _format_metric_val(top1_val, metric_for_fmt)
        bot_fmt = _format_metric_val(bot_val, metric_for_fmt)

        if is_en:
            recs.append({
                "icon": svg_dollar,
                "title": f"Streamline Reconciliation for {top1_name} ({top1_share:.1f}%)",
                "action": f"Automate daily end-of-shift cashflow reconciliation for <b>{top1_name}</b> ({top1_fmt}) to minimize settlement discrepancies."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Balance Payment Mix with {bot_name}",
                "action": f"Ensure fast QR/digital checkout options alongside <b>{bot_name}</b> ({bot_fmt}) to speed up counter throughput during peak hours."
            })
        else:
            recs.append({
                "icon": svg_dollar,
                "title": f"Chuẩn hóa đối soát dòng tiền qua {top1_name} ({top1_share:.1f}%)",
                "action": f"Thực hiện đối soát tự động cuối mỗi ca cho phương thức <b>{top1_name}</b> ({top1_fmt}) nhằm đảm bảo khớp đúng 100% giữa hóa đơn và thực thu."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Đa dạng hóa tiện ích thanh toán ({bot_name})",
                "action": f"Tích hợp sẵn mã QR động tại quầy cho <b>{bot_name}</b> ({bot_fmt}) để rút ngắn thời gian thanh toán trong khung giờ cao điểm."
            })
        return recs

    # -------------------------------------------------------------
    # CASE 6C: CUSTOMERS / SUPPLIERS / ORDER STATUS
    # -------------------------------------------------------------
    if entity_kind in ("customer", "supplier", "status"):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else "Top 1"
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else "Bottom"
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        tot_v = float(val_series.sum())
        top1_share = (top1_val / tot_v * 100.0) if tot_v > 0 else 0.0
        top1_fmt = _format_metric_val(top1_val, metric_for_fmt)
        bot_fmt = _format_metric_val(bot_val, metric_for_fmt)

        if entity_kind == "customer":
            recs.append({
                "icon": svg_rank,
                "title": f"Chăm sóc & giữ chân khách hàng trọng điểm ({top1_name})" if not is_en else f"Key Account Retention ({top1_name})",
                "action": (
                    f"Thiết lập chính sách chiết khấu bậc thang, hạn mức công nợ linh hoạt và lịch chăm sóc định kỳ cho <b>{top1_name}</b> ({top1_fmt}, chiếm <b>{top1_share:.1f}%</b>)."
                    if not is_en else
                    f"Provide tiered volume rebates and dedicated account support for <b>{top1_name}</b> ({top1_fmt}, <b>{top1_share:.1f}%</b> share)."
                ),
            })
            recs.append({
                "icon": svg_target,
                "title": f"Mở rộng quy mô đơn hàng nhóm {bot_name}" if not is_en else f"Expand Order Volume for {bot_name}",
                "action": (
                    f"Rà soát nhu cầu mua hàng định kỳ của <b>{bot_name}</b> ({bot_fmt}) để chào gói đơn hàng gộp hoặc danh mục mặt hàng bổ sung."
                    if not is_en else
                    f"Review purchasing cadence for <b>{bot_name}</b> ({bot_fmt}) to propose bundled re-orders."
                ),
            })
            return recs

        if entity_kind == "supplier":
            recs.append({
                "icon": svg_box,
                "title": f"Đàm phán giá nhập & chiết khấu với {top1_name}" if not is_en else f"Negotiate Volume Terms with {top1_name}",
                "action": (
                    f"Với tỷ trọng nhập hàng cao nhất tại <b>{top1_name}</b> ({top1_fmt}, chiếm <b>{top1_share:.1f}%</b>), cần đàm phán chiết khấu sản lượng và kỳ hạn thanh toán ưu đãi."
                    if not is_en else
                    f"Leverage top purchasing volume with <b>{top1_name}</b> ({top1_fmt}, <b>{top1_share:.1f}%</b>) for better unit pricing and credit terms."
                ),
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Đa dạng hóa nguồn cung dự phòng ({bot_name})" if not is_en else f"Maintain Backup Supply ({bot_name})",
                "action": (
                    f"Duy trì tỷ lệ đặt hàng hợp lý với <b>{bot_name}</b> ({bot_fmt}) để giảm rủi ro phụ thuộc vào một nhà cung cấp duy nhất."
                    if not is_en else
                    f"Keep active supply lines with <b>{bot_name}</b> ({bot_fmt}) to avoid single-vendor bottlenecks."
                ),
            })
            return recs

        if entity_kind == "status":
            recs.append({
                "icon": svg_activity,
                "title": f"Duy trì tỷ lệ xử lý ở nhóm {top1_name} ({top1_share:.1f}%)" if not is_en else f"Sustain {top1_name} Rate ({top1_share:.1f}%)",
                "action": (
                    f"Giám sát quy trình thực hiện để giữ vững tỷ trọng nhóm <b>{top1_name}</b> ({top1_fmt}) và kiểm soát chặt các trường hợp thuộc nhóm <b>{bot_name}</b> ({bot_fmt})."
                    if not is_en else
                    f"Monitor operational workflows to keep <b>{top1_name}</b> ({top1_fmt}) high while minimizing <b>{bot_name}</b> ({bot_fmt})."
                ),
            })
            return recs

    # -------------------------------------------------------------
    # CASE 7: PRODUCTS & CATEGORIES (ONLY WHEN ENTITY IS TRULY PRODUCT!)
    # -------------------------------------------------------------
    elif entity_kind == "product":
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("Top Product" if is_en else "Top sản phẩm")
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else ("Lowest SKU" if is_en else "Sản phẩm cuối")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        top1_fmt = _format_metric_val(top1_val, metric_for_fmt)
        bot_fmt = _format_metric_val(bot_val, metric_for_fmt)
        
        if is_en:
            recs.append({
                "icon": svg_box,
                "title": f"Cross-Selling & Bundle Strategy with {top1_name}",
                "action": f"Bundle high-performing hero SKU <b>{top1_name}</b> ({top1_fmt}) with slower-moving products (<b>{bot_name}</b>: {bot_fmt}) to maximize Average Order Value (AOV)."
            })
            recs.append({
                "icon": svg_dollar,
                "title": "COGS Optimization & Gross Margin Protection",
                "action": "Review cost breakdowns and supplier contracts for high-volume items; renegotiate purchase rates to expand gross margins."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Velocity-Based Inventory Management",
                "action": f"Adjust safety stock levels according to actual sales velocity; run targeted promotions for slower-moving items ({bot_name})."
            })
        else:
            recs.append({
                "icon": svg_box,
                "title": f"Chiến lược bán kèm & đóng gói combo với {top1_name}",
                "action": f"Kết hợp mặt hàng chủ lực dẫn đầu <b>{top1_name}</b> ({top1_fmt}) với mặt hàng có doanh số thấp hơn (<b>{bot_name}</b>: {bot_fmt}) thành gói ưu đãi nhằm nâng giá trị trung bình mỗi đơn hàng."
            })
            recs.append({
                "icon": svg_dollar,
                "title": "Tối ưu giá nhập & biên lợi nhuận gộp",
                "action": f"Rà soát lại giá vốn nhập hàng của nhóm {unit_plural_vi} bán chạy nhất (<b>{top1_name}</b>); ưu tiên đàm phán chiết khấu theo sản lượng để mở rộng biên lợi nhuận."
            })
            recs.append({
                "icon": svg_balance,
                "title": "Cân đối tồn kho theo tốc độ tiêu thụ",
                "action": f"Đảm bảo đủ định mức tồn kho an toàn cho <b>{top1_name}</b> và rà soát lại vị trí trưng bày hoặc nhu cầu thực tế đối với <b>{bot_name}</b> ({bot_fmt})."
            })

    # -------------------------------------------------------------
    # CASE 8: CUSTOMER SERVICE / TICKETS
    # -------------------------------------------------------------
    elif ctx["topic"] == "customer_service" or (label_col and any(k in str(label_col).lower() for k in ["ticket", "priority", "agent"])):
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("Primary Ticket Type" if is_en else "Loại yêu cầu chính")
        top1_val = float(top1_row[main_metric])
        
        if is_en:
            recs.append({
                "icon": svg_activity,
                "title": f"SLA Optimization & Automated Routing for {top1_name}",
                "action": f"Prioritize fast-track routing workflows and canned responses for the highest volume ticket category (<b>{top1_name}</b>: {_format_metric_val(top1_val, metric_for_fmt)}); expand self-service FAQ portals to deflect call center load."
            })
            recs.append({
                "icon": svg_target,
                "title": "Root Cause Analysis (RCA) Feedback Loop",
                "action": "Route recurring ticket root causes directly to product and operations teams to resolve systemic glitches at the source."
            })
            recs.append({
                "icon": svg_slump,
                "title": "CSAT Monitoring & Early Escalation Alerts",
                "action": "Set automated early escalation alerts for tickets exceeding target resolution SLAs to preserve customer satisfaction."
            })
        else:
            recs.append({
                "icon": svg_activity,
                "title": f"Tối ưu SLA & Phân luồng tiếp nhận tự động cho {top1_name}",
                "action": f"Ưu tiên phân luồng và thiết lập kịch bản phản hồi nhanh đối với nhóm yêu cầu chiếm tỷ trọng cao nhất (<b>{top1_name}</b>: {_format_metric_val(top1_val, metric_for_fmt)}); xây dựng tài liệu trợ giúp tự phục vụ (Self-service/FAQ) để giảm tải cho tổng đài."
            })
            recs.append({
                "icon": svg_target,
                "title": "Xử lý triệt để nguyên nhân gốc rễ (Root Cause Analysis)",
                "action": "Chuyển giao phản hồi khiếu nại định kỳ cho đội ngũ vận hành/sản phẩm để xử lý dứt điểm các lỗi phát sinh thường xuyên, ngăn ngừa phát sinh ticket mới."
            })
            recs.append({
                "icon": svg_slump,
                "title": "Giám sát chỉ số hài lòng khách hàng (CSAT) & Cảnh báo sớm",
                "action": "Thiết lập hệ thống cảnh báo sớm đối với các yêu cầu có thời gian xử lý kéo dài hoặc khiếu nại mức độ nghiêm trọng để can thiệp kịp thời."
            })

    # -------------------------------------------------------------
    # DEFAULT CASE: GENERAL BALANCED DATA PATTERN
    # -------------------------------------------------------------
    else:
        sorted_df = df.sort_values(by=main_metric, ascending=False)
        top1_row = sorted_df.iloc[0]
        bot_row = sorted_df.iloc[-1]
        top1_name = str(top1_row[label_col]) if label_col and label_col in df.columns else ("Leading Segment" if is_en else "Nhóm dẫn đầu")
        bot_name = str(bot_row[label_col]) if label_col and label_col in df.columns else ("Lower Segment" if is_en else "Nhóm thấp hơn")
        top1_val = float(top1_row[main_metric])
        bot_val = float(bot_row[main_metric])
        
        if is_en:
            recs.append({
                "icon": svg_target,
                "title": f"Focus Core Resources on Top Contributors ({top1_name})",
                "action": f"Prioritize operational capacity and strategic investment for <b>{top1_name}</b> ({_format_metric_val(top1_val, metric_for_fmt)}) to reinforce market dominance."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Investigate Divergence & Support {bot_name}",
                "action": f"Conduct in-depth performance reviews into friction points at <b>{bot_name}</b> ({_format_metric_val(bot_val, metric_for_fmt)}) to recalibrate targets or adjust execution."
            })
            recs.append({
                "icon": svg_activity,
                "title": "Early-Warning Thresholds & Ongoing Telemetry",
                "action": "Deploy continuous telemetry with proactive early-warning threshold triggers to address abnormal variations before business impact."
            })
        else:
            recs.append({
                "icon": svg_target,
                "title": f"Tập trung nguồn lực vào nhóm đóng góp chủ đạo ({top1_name})",
                "action": f"Ưu tiên phân bổ nguồn lực và hỗ trợ vận hành cho <b>{top1_name}</b> ({_format_metric_val(top1_val, metric_for_fmt)}) nhằm tối ưu hóa hiệu suất và duy trì vị thế dẫn đầu."
            })
            recs.append({
                "icon": svg_balance,
                "title": f"Rà soát nguyên nhân chênh lệch và hỗ trợ {bot_name}",
                "action": f"Tiến hành đánh giá chuyên sâu các yếu tố cản trở tại <b>{bot_name}</b> ({_format_metric_val(bot_val, metric_for_fmt)}) để có kế hoạch tái phân bổ chỉ tiêu hoặc điều chỉnh phương án triển khai phù hợp."
            })
            recs.append({
                "icon": svg_activity,
                "title": "Thiết lập cơ chế theo dõi định kỳ & Ngưỡng cảnh báo sớm",
                "action": "Xây dựng dashboard giám sát liên tục với ngưỡng cảnh báo sớm (Early-warning Thresholds) khi chỉ số có dấu hiệu suy giảm bất thường để kích hoạt hành động can thiệp kịp thời."
            })

    return recs

