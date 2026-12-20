from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_top_rankings_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và đảm bảo câu truy vấn bảng xếp hạng Top N (Nhân viên, Sản phẩm, Quốc gia, Đội ngũ)
    trên CSDL Awesome Chocolates luôn trả về dữ liệu chuẩn xác 100%, đúng bảng và đúng cú pháp lọc năm."""
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    from server.llm.prompts import parse_top_bottom_extremes
    if parse_top_bottom_extremes(user_query)[0]:
        return auto_fix_chocolates_dual_extreme_query(sql, user_query, dialect=dialect)

    q_low = user_query.lower()
    sql_low = sql.lower()

    # Không can thiệp nếu người dùng hỏi rõ theo Size (Kích thước) hoặc Region (Khu vực địa lý APAC/Europe/Americas)
    if (
        any(k in q_low for k in ["kích thước", "cỡ hộp"])
        or bool(re.search(r"\bsize\b", q_low))
        or bool(re.search(r"\bregion\b", q_low))
        or any(k in q_low for k in ["apac", "europe", "americas"])
        or ("khu vực" in q_low and ("g.region" in sql_low or not any(k in q_low for k in ["quốc gia", "country"])))
    ):
        return sql

    # Không can thiệp nếu là câu hỏi Top N giao dịch / đơn hàng cá nhân (đã có auto_fix_chocolates_top_transactions_query xử lý)
    is_top_tx = (
        any(k in q_low for k in ["giao dịch", "đơn hàng", "orders", "transactions"])
        and any(k in q_low for k in ["top", "cao nhất", "lớn nhất", "nhiều nhất", "giá trị nhất", "giá trị đơn hàng cao nhất", "khủng nhất", "đỉnh nhất", "thông tin top"])
        and not any(k in q_low for k in [
            "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình trên mỗi giao dịch", "trung bình mỗi giao dịch", "aov",
            "bao nhiêu đơn", "có bao nhiêu", "đếm số đơn", "số lượng đơn", "số giao dịch", "tổng số giao dịch",
            "tổng doanh thu", "tổng doanh số", "tỷ lệ", "tổng doanh thu từ các đơn hàng",
            "customerid", "customer_id", "mã khách hàng", "ma khach hang", "mỗi khách hàng", "theo khách hàng",
            "từ 500", "từ 1000", "từ 1,000", "từ 500 hộp", "trên 1000 hộp", "trên 500 hộp"
        ])
    )
    if is_top_tx:
        return sql

    # Không can thiệp nếu là câu hỏi so sánh H1/H2, chuỗi tăng trưởng liên tiếp, kiểm toán sản phẩm mới hoặc biên độ tháng
    if any(k in sql_low for k in ["halfyearstats", "streaksummary", "productlaunchaudit", "monthlyspread"]):
        return sql
    if any(k in q_low for k in ["sản phẩm mới", "mặt hàng mới", "mới ra mắt", "6 tháng đầu", "6 tháng cuối", "liên tiếp", "liên tục"]):
        return sql

    # Không can thiệp nếu là câu hỏi xu hướng theo tháng / quý (đã có auto_fix_chocolates_monthly_sales_query & auto_fix_chocolates_quarterly_sales_query xử lý)
    # NGOẠI TRỪ: khi hỏi Top N nhân viên/sản phẩm TRONG một quý/tháng cụ thể (VD: "Top 3 nhân viên doanh số cao nhất Quý 4 năm 2021")
    is_time_trend = any(k in q_low for k in [
        "tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "xu hướng", 
        "quý", "quarter", "từng quý", "theo quý", "qua các quý", "thay đổi", "biến động", 
        "thời gian", "dòng thời gian", "qua thời gian",
        "tăng trưởng", "tốc độ", "tốc độ tăng trưởng", "growth", "qoq", "mom"
    ])
    is_top_entity_in_period = (
        any(k in q_low for k in ["top", "cao nhất", "nhiều nhất", "lớn nhất", "thấp nhất"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "người bán", "ai", "sản phẩm", "product"])
        and re.search(r'(?:quý|quarter|q)\s*\d', q_low, re.IGNORECASE)
    )
    if is_time_trend and not is_top_entity_in_period:
        return sql

    # Không can thiệp nếu là câu hỏi phân tích Pareto / Tỷ lệ tích lũy (đã có auto_fix_pareto_cumulative_query xử lý)
    if (
        any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"])
        or re.search(r'\b(4\d|5\d|6\d|7\d|8\d|9\d)\s*%', q_low)
        or any(k in sql_low for k in ["runningtotal", "productsales", "cumulativepercent", "grandtotal"])
    ):
        return sql

    # Không can thiệp nếu là câu hỏi báo cáo P&L / Lãi Lỗ / Chi phí / Lợi nhuận (đã có auto_fix_chocolates_pnl_query xử lý)
    if any(k in q_low for k in [
        "lãi lỗ", "p&l", "pnl", "báo cáo tài chính", "kết quả kinh doanh", 
        "lợi nhuận", "chi phí", "giá vốn", "cogs", "doanh thu thuần", 
        "operating profit", "gross profit", "net profit", "operating margin"
    ]):
        return sql

    # Không can thiệp nếu là câu hỏi tỷ lệ đóng góp / cơ cấu doanh thu (đã có auto_fix_contribution_percentage_query xử lý)
    is_contribution_q = (
        any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "đóng góp", "tỷ trọng", "tỉ trọng", "phần trăm", "chiếm", "%", "cơ cấu"])
        and any(k in q_low for k in ["doanh thu", "doanh số", "sales", "tiền"])
    )
    if is_contribution_q:
        return sql

    # Không can thiệp nếu là câu hỏi so sánh hiệu suất bán hàng giữa các thị trường (đã có auto_fix_sales_performance_comparison_query xử lý)
    if (
        any(k in q_low for k in ["so sánh", "hiệu suất", "hiệu quả", "giữa"])
        and any(k in q_low for k in ["mỹ", "usa", "ấn độ", "india", "canada", "úc", "australia", "new zealand", "uk", "anh"])
        and any(k in q_low for k in ["thị trường", "quốc gia"])
    ):
        return sql

    # Không can thiệp nếu là câu hỏi về số lượng nhân sự / Headcount theo Team hoặc Location (đã có auto_fix_sales_headcount_query xử lý)
    is_headcount_q = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson", "sales person", "người bán", "sales rep", "sales reps"])
        and any(k in q_low for k in ["số lượng", "quy mô", "bao nhiêu", "đếm", "phân bổ", "cơ cấu", "phân chia", "mỗi team có", "từng team có", "từng đội có"])
        and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "tháng", "quý"])
    )
    if is_headcount_q:
        return sql

    # Không can thiệp nếu là câu hỏi phân tích chênh lệch / phân hóa giữa các nhóm (Team spread / disparity / gap)
    is_team_spread_q = (
        ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low or "nhóm thấp nhất" in q_low or "giữa nhóm dẫn đầu" in q_low)
        or (
            any(k in q_low for k in ["chênh lệch", "khoảng cách", "phân hóa", "disparity", "spread", "gap", "đối chiếu", "so sánh"])
            and any(k in q_low for k in ["giữa nhóm", "giữa các nhóm", "nhóm", "team", "đội ngũ", "các đội", "các team"])
            and not any(k in q_low for k in ["quốc gia", "country", "thị trường", "sản phẩm", "product", "mặt hàng", "nhân sự", "nhân viên", "salesperson", "khách hàng"])
        )
    )
    if is_team_spread_q:
        return sql

    # Không can thiệp nếu là câu hỏi lọc theo điều kiện ngưỡng (đã có auto_fix_chocolates_threshold_query xử lý)
    has_threshold_filter = any(k in q_low for k in ["vượt", "trên", "dưới", "cao hơn", "lớn hơn", "thấp hơn", "nhỏ hơn", "nhiều hơn", "ít hơn", "từ", "ít nhất", "tối thiểu", "tối đa", ">", "<", ">=", "<="]) and any(char.isdigit() for char in q_low)
    if has_threshold_filter:
        return sql

    # Không can thiệp nếu là câu hỏi vượt/trên/dưới mức trung bình (đã có auto_fix_chocolates_above_average_query xử lý)
    is_above_avg = any(k in q_low for k in [
        "vượt trên mức trung bình", "vượt mức trung bình", "trên mức trung bình",
        "cao hơn mức trung bình", "cao hơn trung bình", "vượt trung bình",
        "above average", "above the average", "vượt ngưỡng trung bình",
        "lớn hơn doanh số trung bình", "lớn hơn mức trung bình", "lớn hơn trung bình",
        "cao hơn doanh số trung bình", "nhiều hơn trung bình", "vượt mức tb", "vượt tb",
        "lớn hơn tb", "cao hơn tb", "trên trung bình", "trên tb",
        "higher than average", "greater than average", "exceeding average", "more than average",
        "dưới mức trung bình", "thấp hơn mức trung bình", "thấp hơn trung bình", "dưới trung bình",
        "below average", "below the average", "thấp hơn tb", "dưới tb"
    ]) or any(k in sql_low for k in ["benchmark", "benchmarkavg", "salessurplus", "surpluspct", "boxessurplus"])
    if is_above_avg:
        return sql

    # Không can thiệp nếu là câu hỏi so sánh doanh số và số lượng hộp giữa các Team kinh doanh (đã có auto_fix_chocolates_team_sales_and_boxes_query xử lý)
    if (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "nhóm", "các nhóm", "giữa các nhóm"])
        and not any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "từng người", "từng nhân viên", "thành viên", "ai", "ai bán", "ai có", "riêng team", "team delish", "team yummies", "team jucies", "delish", "yummies", "jucies"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])
    ):
        return sql

    # Không can thiệp nếu là câu hỏi về một nhân viên cụ thể (Brien Boise, Ches Bonnell...)
    if match_chocolates_specific_person(q_low):
        return sql

    # Không can thiệp nếu là phân tích phân khúc đa chiều (kết hợp từ 2 chiều trở lên giữa Team, Thị trường/Quốc gia, Danh mục/Sản phẩm, hoặc lọc riêng một Team cụ thể)
    from server.llm.prompts import match_chocolates_specific_team, match_chocolates_specific_country
    has_spec_team = (
        match_chocolates_specific_team(q_low) is not None
        or any(k in q_low for k in ["riêng team", "riêng đội", "team delish", "team yummies", "team jucies"])
    )
    has_spec_country = (
        match_chocolates_specific_country(q_low) is not None
        or any(k in q_low for k in ["thị trường", "quốc gia", "country", "canada", "india", "usa", "uk", "new zealand", "australia"])
    )
    has_spec_category_or_prod = any(k in q_low for k in ["bars", "bites", "category", "nhóm hàng", "nhóm sản phẩm", "danh mục", "loại kẹo", "sản phẩm", "product", "mặt hàng"])
    dim_count = sum([1 if has_spec_team else 0, 1 if has_spec_country else 0, 1 if has_spec_category_or_prod else 0])
    if dim_count >= 2 or (has_spec_team and has_spec_category_or_prod):
        return sql

    is_chocolates = any(k in sql_low for k in ["sales", "people", "products", "geo", "spid", "pid", "geoid", "boxes"]) or any(k in q_low for k in ["bán hàng", "doanh số", "doanh thu", "hộp", "thùng", "kẹo", "socola", "chocolate"])
    if not is_chocolates:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất năm đơn lẻ hoặc khoảng năm (VD: 2021, hoặc 2021 đến 2023)
    year_cond, year_val, year_range = _build_saledate_year_cond(q_low, is_sqlite=is_sqlite, alias="s")

    # Trích xuất quý nếu có (VD: "Quý 4", "Q4", "quarter 4")
    qtr_match = re.search(r'(?:quý|quarter|q)\s*(\d)', q_low, re.IGNORECASE)
    qtr_val = qtr_match.group(1) if qtr_match else None

    year_clause = ""
    time_where_parts = []
    if year_cond:
        time_where_parts.append(year_cond)
    if qtr_val:
        time_where_parts.append(f"((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {qtr_val}" if is_sqlite else f"QUARTER(s.SaleDate) = {qtr_val}")
    if time_where_parts:
        year_clause = "WHERE " + " AND ".join(time_where_parts)

    # Xác định chỉ số đo lường: Hộp/Thùng (Boxes), Doanh số (Amount), hoặc CẢ HAI
    has_explicit_sales = any(k in q_low for k in ["tiền mặt", "tiền", "amount", "doanh số", "doanh thu", "sales", "cash", "chi tiêu", "revenue", "dollar", "$", "giá trị"])
    has_explicit_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"]) or (any(k in q_low for k in ["số lượng", "so luong"]) and not any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson", "người bán", "khách hàng", "customer", "ticket"]))
    wants_both_top = has_explicit_sales and has_explicit_boxes
    if has_explicit_sales and not has_explicit_boxes:
        has_boxes = False
    elif has_explicit_boxes:
        has_boxes = True
    else:
        has_boxes = any(k in sql_low for k in ["boxes", "totalboxes", "boxessold"])
    if wants_both_top:
        metric_expr = "SUM(s.Amount) AS TotalSales,\n    SUM(s.Boxes) AS TotalBoxesSold"
        order_col = "TotalSales"
    else:
        metric_expr = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"
        order_col = "TotalBoxesSold" if has_boxes else "TotalSales"

    # Xác định chiều sắp xếp: DESC (cao nhất/nhiều nhất) hay ASC (thấp nhất/ít nhất)
    is_asc = (
        any(k in q_low for k in ["thấp nhất", "ít nhất", "kém nhất", "bottom", "thấp"])
        and not any(k in q_low for k in ["cao nhất", "nhiều nhất", "lớn nhất", "chênh lệch", "so sánh", "giữa", "khoảng cách"])
    )
    order_dir = "ASC" if is_asc else "DESC"

    # Trích xuất LIMIT từ câu hỏi hoặc mặc định 10 nếu là câu hỏi Top N
    limit = extract_requested_limit(user_query)
    if not limit and any(k in q_low for k in ["top", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất", "bán chạy nhất", "xuất sắc nhất", "đỉnh nhất", "giỏi nhất"]):
        limit = 10
    limit_clause = f"LIMIT {limit}" if limit else ""

    # 1. Bảng xếp hạng Nhân viên bán hàng (Salesperson / People)
    mentioned_teams = [tm for tm in ["yummies", "delish", "jucies"] if tm in q_low]
    is_multi_team_group = len(mentioned_teams) >= 2 or any(k in q_low for k in ["mỗi team", "từng team", "theo team", "các team", "mỗi đội", "từng đội", "theo đội"])
    is_asking_team = is_multi_team_group or (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "nhóm", "giữa nhóm", "các nhóm", "giữa các nhóm"])
        and not any(k in q_low for k in ["nhóm kẹo", "nhóm sản phẩm", "nhóm bars", "nhóm bites", "nhóm hàng", "nhóm danh mục", "nhóm khách hàng", "nhóm ticket", "nhóm đơn"])
        and not any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai", "thành viên"])
    )
    is_person = (
        any(k in q_low for k in [
            "nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai bán",
            "ai có doanh số", "ai doanh thu", "nhân sự bán", "sales rep", "thành viên",
            "ai có", "người"
        ])
        or bool(re.search(r"\brep\b", q_low))
        or (len(mentioned_teams) == 1 and not is_multi_team_group)
        or (any(k in sql_low for k in ["salesperson", "employeename", "first_name", "last_name", "sales_person"]) and "pe.team" not in sql_low and not is_asking_team)
    )
    if is_person and not is_asking_team and not is_multi_team_group and not any(k in q_low for k in ["sản phẩm", "product", "quốc gia", "country", "customer", "customers", "khách hàng"]):
        specific_team = None
        for tm in ["yummies", "delish", "jucies"]:
            if tm in q_low:
                specific_team = tm.capitalize()
                break

        has_req_sales = any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền", "amount"])
        has_req_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"])
        wants_both_metrics = has_req_sales and has_req_boxes

        if wants_both_metrics:
            if any(k in q_low for k in ["sắp xếp người có doanh số", "doanh số cao nhất", "doanh thu cao nhất", "doanh số lên đầu", "doanh thu lên đầu", "theo doanh số", "theo doanh thu"]):
                eff_order_col = "TotalSales"
            elif any(k in q_low for k in ["hộp cao nhất", "số hộp cao nhất", "nhiều hộp nhất", "theo số hộp", "theo hộp"]):
                eff_order_col = "TotalBoxesSold"
            elif has_req_sales:
                eff_order_col = "TotalSales"
            else:
                eff_order_col = "TotalBoxesSold"
        else:
            eff_order_col = order_col

        needs_fix = (
            "with " in sql_low
            or "s.salesperson" in sql_low
            or "pe.name" in sql_low
            or "pe.spid" not in sql_low
            or "sales s" not in sql_low
            or ("saledate =" in sql_low and "year(" not in sql_low and "strftime(" not in sql_low)
            or (year_val and (f"{year_val}" not in sql_low or ("where" not in sql_low and "join" not in sql_low)))
            or (year_val and not (("year(" in sql_low or "strftime(" in sql_low) and f"{year_val}" in sql_low))
            or (qtr_val and "quarter" not in sql_low and "strftime" not in sql_low)
            or (limit and f"limit {limit}" not in sql_low)
            or (not limit and not any(k in q_low for k in ["từng nhân viên", "từng người", "mỗi nhân viên", "mỗi người", "tất cả nhân viên", "toàn bộ nhân viên", "danh sách nhân viên"]) and "limit" not in sql_low)
            or "group by" not in sql_low
            or "order by" not in sql_low
            or "pe.salesperson" not in sql_low
            or (specific_team and f"'{specific_team.lower()}'" not in sql_low)
            or ("products" in sql_low and not any(k in q_low for k in ["sản phẩm", "product", "kẹo", "socola"]))
            or (wants_both_metrics and not any(k in sql_low for k in ["totalboxes", "boxes", "sum(s.boxes)"]))
            or (wants_both_metrics and not any(k in sql_low for k in ["totalsales", "amount", "sum(s.amount)"]))
            or "price" in sql_low
            or "pieces" in sql_low
            or "employeename" in sql_low
            or "division" in sql_low
        )
        if needs_fix:
            where_conditions = []
            if specific_team:
                where_conditions.append(f"pe.Team = '{specific_team}'")
            if year_clause:
                where_conditions.append(year_clause.replace("WHERE ", ""))

            is_all_explicit = any(k in q_low for k in ["từng nhân viên", "từng người", "mỗi nhân viên", "mỗi người", "tất cả nhân viên", "toàn bộ nhân viên", "danh sách nhân viên"])
            eff_limit_clause = "" if (is_all_explicit and not extract_requested_limit(user_query)) else limit_clause

            if wants_both_metrics:
                metrics_lines = [
                    "    SUM(s.Amount) AS TotalSales,",
                    "    SUM(s.Boxes) AS TotalBoxesSold"
                ]
            else:
                metrics_lines = [f"    {metric_expr}"]

            lines = [
                "SELECT",
                "    pe.Salesperson,",
            ]
            lines.extend(metrics_lines)
            lines.extend([
                "FROM sales s",
                "JOIN people pe ON s.SPID = pe.SPID",
            ])
            if where_conditions:
                lines.append("WHERE " + " AND ".join(where_conditions))
            lines.append("GROUP BY pe.SPID, pe.Salesperson")
            lines.append(f"ORDER BY {eff_order_col} {order_dir}")
            if eff_limit_clause:
                lines.append(eff_limit_clause)
            return "\n".join(lines)

    # 2. Bảng xếp hạng Danh mục sản phẩm (Category)
    is_category = any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "nhóm hàng"])
    if is_category and not (
        any(k in q_low for k in [
            "nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "quốc gia",
            "country", "yummies", "delish", "jucies", "thành viên", "sales rep",
            "team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "customer", "customers", "khách hàng"
        ])
        or bool(re.search(r"\brep\b", q_low))
    ):
        needs_fix = (
            "with " in sql_low
            or "pr.category" not in sql_low
            or "pr.pid" not in sql_low
            or "sales s" not in sql_low
            or ("saledate =" in sql_low and "year(" not in sql_low and "strftime(" not in sql_low)
            or (year_val and f"{year_val}" not in sql_low)
            or (wants_both_top and ("boxes" not in sql_low or "amount" not in sql_low))
            or "group by" not in sql_low
            or "order by" not in sql_low
        )
        if needs_fix:
            lines = [
                "SELECT",
                "    pr.Category,",
                f"    {metric_expr}",
                "FROM sales s",
                "JOIN products pr ON s.PID = pr.PID",
            ]
            if year_clause:
                lines.append(year_clause)
            lines.append("GROUP BY pr.Category")
            lines.append(f"ORDER BY {order_col} {order_dir}")
            if limit_clause:
                lines.append(limit_clause)
            return "\n".join(lines)

    # 3. Bảng xếp hạng Sản phẩm (Products)
    is_product = (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "loại kẹo", "socola", "chocolate"])
        and not any(k in q_low for k in [
            "category", "danh mục", "nhóm sản phẩm", "nhóm hàng", "customer", "customers", 
            "khách hàng", "nhân viên", "salesperson", "quốc gia", "country", "team", "đội ngũ"
        ])
    )
    return _sp_auto_fix_chocolates_top_rankings_query_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

