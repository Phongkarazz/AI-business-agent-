from server.llm.evaluator._imports import *  # noqa: F401,F403

def _sp_sp_sp_evaluate_execution_s2_b1_s4(*, actionable_feedbacks=None, asked_explicit_yoy=None, c=None, cols_low=None, criteria=None, df=None, fails=None, has_identical_yoy=None, has_yoy_columns=None, is_choco_db=None, is_crm_ticket_eval=None, is_en=None, is_sales_and_crm_eval=None, is_trend_query=None, k=None, msg=None, q_low=None, sql_low=None, v=None, **_extra):
    if (is_trend_query and not asked_explicit_yoy and has_yoy_columns) or has_identical_yoy:
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Phát hiện ảo giác so sánh cùng kỳ (Fake YoY Hallucination): Dữ liệu chứa các cột so sánh giả mạo (Last Year Sales, Current Year Sales, Change In Sales) với giá trị trùng khít nhau hoặc câu hỏi chỉ yêu cầu xem xu hướng đơn thuần mà AI lại tự ý bịa ra các cột so sánh cùng kỳ."
            if not is_en else
            "Detected fake YoY comparison hallucination: Query produced mock comparison columns (Last Year, Current Year, Change) with identical values or split simple time-series into fake YoY."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "Người dùng chỉ yêu cầu xem xu hướng theo thời gian: BẮT BUỘC chỉ SELECT [Cột Ngày/Tháng], SUM([Chỉ số]), COUNT(*), GROUP BY [Cột Ngày/Tháng] và ORDER BY [Cột Ngày/Tháng] ASC! TUYỆT ĐỐI KHÔNG tự bịa ra các cột 'Last Year Sales', 'Current Year Sales', 'Change In Sales'!"
            if not is_en else
            "User requested simple time-series trend: MUST SELECT [Date], SUM([Metric]), COUNT(*) GROUP BY [Date] ORDER BY [Date] ASC! Do NOT fabricate 'Last Year Sales', 'Current Year Sales', 'Change In Sales'!"
        )

    # Kiểm tra 2.11: Người dùng hỏi tỷ lệ phần trăm đóng góp / tỷ trọng nhưng kết quả thiếu cột tỷ lệ %
    asked_ratio_contrib = (
        any(k in q_low for k in ["tỷ lệ phần trăm đóng góp", "tỷ lệ đóng góp", "phần trăm đóng góp", "tỷ trọng", "tỉ trọng", "chiếm bao nhiêu phần trăm", "cơ cấu đóng góp"])
        or (any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm"]) and any(k in q_low for k in ["đóng góp", "vào tổng", "trong tổng", "từng nhóm", "mỗi nhóm"]))
    )
    if asked_ratio_contrib:
        has_ratio_metric = any(any(k in c for k in ["percent", "percentage", "pct", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "share", "ratio", "tyle", "%"]) for c in cols_low)
        if not has_ratio_metric:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu phân tích tỷ lệ phần trăm đóng góp, nhưng kết quả truy vấn hoàn toàn thiếu cột tỷ lệ phần trăm (TyLePhanTram / Percentage)."
                if not is_en else
                "User requested percentage contribution breakdown, but query result completely missed the percentage column (TyLePhanTram / Percentage)."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính cột tỷ lệ phần trăm đóng góp: ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM GroupStats), 2) AS TyLePhanTram!"
                if not is_en else
                "MUST compute percentage contribution column: ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM GroupStats), 2) AS TyLePhanTram!"
            )
    # Kiểm tra 2.12: Người dùng yêu cầu phân tích chuỗi tăng trưởng liên tiếp (Consecutive Growth Streaks) nhưng trả về truy vấn phẳng GROUP BY Month, Product
    asked_consecutive_streaks = (
        any(k in q_low for k in ["tăng liên tiếp", "tăng liên tục", "tăng trưởng liên tiếp", "tăng trưởng liên tục", "chuỗi tăng", "chuỗi tháng tăng", "consecutive growth", "consecutive streak"])
        or (any(k in q_low for k in ["liên tiếp", "liên tục"]) and any(k in q_low for k in ["tháng", "month", "chuỗi"]))
    )
    is_flat_monthly = "group by month, product" in sql_low or "group by month, pr.product" in sql_low or "group by pr.product, month" in sql_low
    if asked_consecutive_streaks:
        has_streak_metric = any(any(k in c for k in ["chuỗi", "streak", "liên tiếp", "liên tục", "tăng trưởng chuỗi", "consecutive"]) for c in cols_low)
        if not has_streak_metric or is_flat_monthly:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu xác định sản phẩm có doanh số tăng liên tục các tháng liên tiếp (Consecutive Growth Streaks), nhưng truy vấn trả về dạng phẳng gom nhóm đơn thuần theo Tháng và Sản phẩm thay vì tính toán các chuỗi tháng tăng trưởng thực sự."
                if not is_en else
                "User requested consecutive monthly growth streaks, but query returned a flat GROUP BY Month, Product without computing consecutive growth streaks."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng CTE 2 bước (MonthlySales và Streak3) kết nối m1, m2, m3 liên tiếp (m2.TotalSales > m1.TotalSales AND m3.TotalSales > m2.TotalSales) và tính tỷ lệ tăng trưởng từng tháng và tổng tăng trưởng chuỗi!"
                if not is_en else
                "MUST use 2-step CTE with self-joins or window functions to identify products with consecutive monthly growth and calculate growth rates!"
            )

    # Kiểm tra 2.13: Người dùng yêu cầu biên độ thay đổi / dao động doanh thu lớn nhất nhưng kết quả trả về truy vấn phẳng
    asked_spread_volatility = (
        any(k in q_low for k in ["thay đổi", "biến động", "dao động", "chênh lệch", "biên độ", "volatility", "spread"])
        and any(k in q_low for k in ["lớn nhất", "nhiều nhất", "mạnh nhất", "cao nhất", "rộng nhất", "largest", "highest", "most"])
        and any(k in q_low for k in ["tháng", "month", "các tháng", "từng tháng"])
        and not (any(k in q_low for k in ["như thế nào", "xu hướng", "diễn biến"]) and not any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "mạnh nhất", "biên độ"]))
    )
    if asked_spread_volatility:
        has_spread_metric = any(any(k in c for k in ["biên độ", "spread", "thay đổi", "biến động", "chênh lệch"]) for c in cols_low)
        if not has_spread_metric or is_flat_monthly:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu tìm đối tượng có sự thay đổi / biến động doanh thu lớn nhất qua các tháng, nhưng truy vấn không tính Biên độ thay đổi (MAX - MIN) mà trả về bảng chi tiết từng tháng."
                if not is_en else
                "User requested largest monthly revenue volatility/spread, but query did not compute MAX - MIN spread."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng CTE 2 bước (MonthlySales và MonthlySpread) tính MAX(MonthlyMetric) - MIN(MonthlyMetric) AS `Biên Độ Thay Đổi ($)` và ORDER BY `Biên Độ Thay Đổi ($)` DESC!"
                if not is_en else
                "MUST compute MAX - MIN as `Biên Độ Thay Đổi ($)` and ORDER BY spread DESC!"
            )

    # Kiểm tra 2.14: Người dùng yêu cầu phân tích theo Quốc gia (Country / Geo) nhưng kết quả lại trả về Sản phẩm hoặc thiếu trường Quốc gia
    asked_geo = is_choco_db and any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo"]) and not any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "nhân viên", "salesperson", "team"])
    has_geo_col = any(any(k in c for k in ["country", "geo", "quốc gia", "thị trường", "market"]) for c in cols_low)
    has_product_col_only = any(any(k in c for k in ["product", "sản phẩm"]) for c in cols_low) and not has_geo_col
    if asked_geo and (not has_geo_col or has_product_col_only or "products" in sql_low):
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Người dùng yêu cầu phân tích theo Quốc gia (Country / Thị trường), nhưng kết quả truy vấn bị nhầm lẫn sang Sản phẩm (Product) hoặc hoàn toàn thiếu trường Quốc gia."
            if not is_en else
            "User requested analysis by Country/Market, but query returned Product entities or lacked Country field."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        if is_sales_and_crm_eval:
            actionable_feedbacks.append(
                "BẮT BUỘC: Tổng hợp `SalesAgg` và `TicketAgg` theo `GeoID` rồi JOIN với `geo g ON g.GeoID = ...`, chọn `g.Geo AS Country`! TUYỆT ĐỐI KHÔNG JOIN bảng `products` hay nhóm theo `pr.Product`!"
                if not is_en else
                "MUST aggregate `SalesAgg` and `TicketAgg` by `GeoID` and JOIN `geo g` selecting `g.Geo AS Country`! Do NOT join `products` or group by `Product`!"
            )
        else:
            actionable_feedbacks.append(
                "BẮT BUỘC: JOIN sales s với geo g ON s.GeoID = g.GeoID và nhóm theo g.Geo AS Country! TUYỆT ĐỐI KHÔNG JOIN bảng products hay nhóm theo pr.Product!"
                if not is_en else
                "MUST JOIN sales s with geo g ON s.GeoID = g.GeoID and GROUP BY g.Geo AS Country! DO NOT group by Product!"
            )

    # Kiểm tra 2.14a: Team & Headcount/Sales trên Awesome Chocolates (không để fallback sang products.Category)
    asked_team_choco = is_choco_db and (
        any(k in q_low for k in ["đội ngũ", "team", "yummies", "delish", "jucies"])
        and not is_crm_ticket_eval
    )
    if asked_team_choco:
        has_team_ref = ("team" in sql_low) or any(any(k in c for k in ["team", "đội ngũ", "đội"]) for c in cols_low)
        wrong_products_only = ("products" in sql_low) and ("people" not in sql_low) and ("sales" not in sql_low)
        asked_headcount_and_rev = (
            any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "nhân sự", "headcount"])
            and any(k in q_low for k in ["doanh thu", "doanh số", "số hộp", "boxes", "sales", "revenue"])
        )
        missing_headcount_or_sales = asked_headcount_and_rev and (
            "count(" not in sql_low or not any(k in sql_low for k in ["amount", "sales", "revenue"])
        )
        if not has_team_ref or wrong_products_only or missing_headcount_or_sales:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Câu hỏi yêu cầu phân tích theo Đội ngũ (`pe.Team`) kèm số nhân viên / doanh thu, nhưng SQL lại thiếu cột Team, dùng nhầm bảng `products`, hoặc thiếu COUNT(nhân viên)/SUM(Amount)."
                if not is_en
                else "User asked for Team breakdown (and headcount/sales), but SQL lacked Team column, queried `products`, or missed headcount/sales."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC JOIN `people pe` với `sales s ON pe.SPID = s.SPID`, lọc `pe.Team != '' AND pe.Team IS NOT NULL`, chọn `pe.Team`, `COUNT(DISTINCT pe.SPID) AS EmployeeCount`, `SUM(s.Amount) AS TotalSales`, `SUM(s.Boxes) AS TotalBoxes`, `GROUP BY pe.Team`!"
                if not is_en
                else "MUST JOIN `people pe` with `sales s ON pe.SPID = s.SPID`, filter non-empty `pe.Team`, select `COUNT(DISTINCT pe.SPID)`, `SUM(s.Amount)`, `SUM(s.Boxes)`, and `GROUP BY pe.Team`!"
            )

    # Kiểm tra 2.14b: Region / Khu vực (APAC, Europe, Americas) trên Awesome Chocolates
    asked_region_choco = is_choco_db and (
        any(k in q_low for k in ["khu vực", "region", "apac", "europe", "americas"])
        and not is_crm_ticket_eval
        and "location" not in q_low
    )
    if asked_region_choco:
        has_region_ref = ("region" in sql_low) or any(any(k in c for k in ["region", "khu vực"]) for c in cols_low)
        asks_sales_rev = any(k in q_low for k in ["doanh thu", "doanh số", "sales", "revenue", "phân bổ"])
        fake_cost_only = asks_sales_rev and ("cost_per_box" in sql_low) and ("amount" not in sql_low)
        if not has_region_ref or fake_cost_only:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Câu hỏi yêu cầu phân tích doanh thu theo Khu vực (`geo.Region`), nhưng SQL thiếu trường `Region` hoặc dùng nhầm `Cost_per_box` thay cho `sales.Amount`."
                if not is_en
                else "User requested sales analysis by `Region`, but SQL missed `geo.Region` or used `Cost_per_box` instead of `sales.Amount`."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC JOIN `sales s` với `geo g ON s.GeoID = g.GeoID` (và `products pr ON s.PID = pr.PID` nếu hỏi Category/Product), tính `SUM(s.Amount) AS TotalSales` và `GROUP BY pr.Category, g.Region` (hoặc `g.Region`)!"
                if not is_en
                else "MUST JOIN `sales s` with `geo g ON s.GeoID = g.GeoID` (and `products pr` if asked), sum `s.Amount`, and group by `g.Region`!"
            )

    # Kiểm tra 2.14c: Kích thước sản phẩm (`Size`) trên Awesome Chocolates
    asked_size_choco = is_choco_db and bool(re.search(r"(?:kích\s+thước|\bsize\b)", q_low))
    if asked_size_choco:
        has_size_ref = ("size" in sql_low) or any(any(k in c for k in ["size", "kích thước"]) for c in cols_low)
        if not has_size_ref:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Câu hỏi yêu cầu phân tích theo kích thước sản phẩm (`pr.Size`), nhưng kết quả thiếu cột `Size`."
                if not is_en
                else "User requested breakdown by product `Size`, but `Size` column is missing."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC JOIN `sales s` với `products pr ON s.PID = pr.PID` và chọn + nhóm theo `pr.Size`!"
                if not is_en
                else "MUST JOIN `sales s` with `products pr ON s.PID = pr.PID` and SELECT + GROUP BY `pr.Size`!"
            )

    # Kiểm tra 2.14d: Doanh thu trung bình trên mỗi hộp phải chia cho Boxes (SUM(s.Amount)/SUM(s.Boxes)), KHÔNG dùng AVG(s.Amount)
    asked_rev_per_box = is_choco_db and any(
        k in q_low for k in ["trên mỗi hộp", "mỗi hộp", "doanh thu mỗi hộp", "giá mỗi hộp", "revenue per box", "per box"]
    )
    if asked_rev_per_box:
        has_div_by_boxes = bool(
            re.search(
                r"/\s*(?:(?:nullif|coalesce|cast|sum|float|real)\s*\(\s*){0,3}(?:[a-z_]+\.)?`?[a-z0-9_]*boxes[a-z0-9_]*`?",
                sql_low,
            )
        )
        if not has_div_by_boxes:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Câu hỏi yêu cầu 'doanh thu trung bình trên mỗi hộp', nhưng SQL không chia doanh thu cho tổng số hộp (`SUM(s.Amount) / SUM(s.Boxes)` — ví dụ dùng nhầm `AVG(s.Amount)` là trung bình mỗi giao dịch)."
                if not is_en
                else "User asked for revenue per box, but SQL did not divide revenue by `Boxes` (e.g., misused transaction `AVG(s.Amount)`)."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính doanh thu trung bình trên mỗi hộp bằng `ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox`! TUYỆT ĐỐI KHÔNG dùng `AVG(s.Amount)`!"
                if not is_en
                else "MUST compute revenue per box as `ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox`, NOT `AVG(s.Amount)`!"
            )

    # Kiểm tra 2.15: Người dùng yêu cầu xu hướng theo thời gian ("như thế nào") nhưng bị nhầm thành tính biên độ (MonthlySpread)
    asked_trend_time = (
        any(k in q_low for k in ["như thế nào", "xu hướng", "diễn biến"])
        and any(k in q_low for k in ["tháng", "month", "các tháng", "từng tháng", "theo tháng", "qua các tháng"])
        and not any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "mạnh nhất", "biên độ", "volatility", "spread"])
    )
    has_spread_cols = any(any(k in c for k in ["biên độ thay đổi", "tháng cao nhất", "tháng thấp nhất", "tỷ lệ biến động"]) for c in cols_low)
    if asked_trend_time and (has_spread_cols or "monthlyspread" in sql_low):
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Người dùng yêu cầu xem xu hướng thay đổi qua các tháng ('như thế nào'), nhưng truy vấn lại tính toán bảng xếp hạng Biên độ dao động (MonthlySpread / MAX - MIN) thay vì dữ liệu chuỗi thời gian liên tục."
            if not is_en else
            "User requested monthly trend over time, but query computed a MonthlySpread volatility ranking table instead of time series data."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC SELECT trực tiếp Month, [Entity nếu có], SUM(s.Amount) AS TotalSales, GROUP BY Month (và Entity nếu có) và ORDER BY Month ASC để vẽ biểu đồ đường Line chart theo dõi xu hướng!"
            if not is_en else
            "MUST SELECT Month, [Entity], SUM(s.Amount) AS TotalSales, GROUP BY Month, [Entity] ORDER BY Month ASC for multi-line trend chart!"
        )

    # Kiểm tra 2.15b: Kết quả tổng hợp trả về 1 ô NULL (do WHERE lọc sai giá trị phân loại/trạng thái)
    if len(df.columns) == 1 and df.iloc[:, 0].isna().all():
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Kết quả tổng hợp trả về NULL (không có dòng nào khớp điều kiện lọc WHERE). Hãy kiểm tra lại giá trị thực tế trong SCHEMA hoặc bỏ điều kiện WHERE quá chặt."
            if not is_en
            else "Aggregated result returned NULL (no rows matched the WHERE filter). Check actual sample values in SCHEMA or remove overly strict WHERE conditions."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "Bỏ điều kiện WHERE không khớp giá trị thực tế trong SCHEMA (hoặc đối chiếu đúng nhãn trong SCHEMA trước khi lọc) rồi chạy lại hàm tổng hợp!"
            if not is_en
            else "Remove overly strict WHERE filters that do not match actual SCHEMA values (or match exact sample values) and re-run the aggregate!"
        )
    # Kiểm tra 2.16: Người dùng hỏi đối tượng gắn với chỉ số (doanh thu, số lượng, lương, công nợ...) nhưng kết quả chỉ trả về 1 cột tên đối tượng mà thiếu cột số liệu
    elif (
        len(df.columns) == 1
        and not df.iloc[:, 0].isna().all()
        and not pd.api.types.is_numeric_dtype(df.iloc[:, 0])
        and any(
            k in q_low
            for k in [
                "doanh thu", "doanh số", "thành tiền", "tổng tiền", "số lượng", "hộp", "boxes",
                "lương", "salary", "revenue", "sales", "amount", "chi phí", "công nợ", "lợi nhuận",
            ]
        )
    ):
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Câu hỏi gắn với chỉ số đo lường (doanh thu / số lượng / lương / công nợ), nhưng câu SQL chỉ trả về 1 cột tên đối tượng mà bỏ sót cột giá trị số liệu đi kèm."
            if not is_en
            else "Query involves a quantitative metric (revenue / quantity / salary / debt), but SQL returned only 1 entity name column without the metric column."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC chọn CẢ cột tên đối tượng VÀ cột chỉ số tổng hợp (`SUM(...)` / `AVG(...)`) trong mệnh đề `SELECT`, đồng thời `GROUP BY` theo đối tượng và sắp xếp `ORDER BY` theo chỉ số!"
            if not is_en
            else "MUST include BOTH the entity name column AND the aggregated metric column (`SUM(...)` / `AVG(...)`) in `SELECT`, grouped by the entity!"
        )
    return (k, v)

