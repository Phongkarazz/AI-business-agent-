from server.llm.router_planner._imports import *  # noqa: F401,F403

def _sp_decompose_subtasks_s2(*, complexity=None, is_employees_ctx=None, is_en=None, is_salary_spread_plan=None, k=None, q_low=None, yr_str=None, **_extra):
    if is_salary_spread_plan:
        is_title = any(k in q_low for k in ["chức danh", "title", "vị trí"]) and not any(k in q_low for k in ["phòng ban", "department", "các phòng", "mỗi phòng"])
        entity_label = "chức danh" if is_title else "phòng ban"
        tbl_info = "bảng titles t" if is_title else "bảng departments d và dept_emp de"
        col_group = "t.title" if is_title else "d.dept_name"
        return [
            {
                "step": 1,
                "name": f"Lọc hợp đồng hiệu lực hiện tại theo {entity_label}" if not is_en else f"Filter active contracts by {entity_label}",
                "desc": f"Kết hợp {tbl_info} với bảng salaries với điều kiện to_date = '9999-01-01' để xác định thu nhập hiện hành." if not is_en else f"Join {tbl_info} with salaries where to_date = '9999-01-01'.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính toán mức lương đỉnh, sàn và khoảng chênh lệch" if not is_en else "Compute Max, Min, and Salary Spread",
                "desc": f"Gom nhóm theo {col_group}, tính MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary và SalarySpread = (MAX - MIN)." if not is_en else f"Group by {col_group}, compute MAX, MIN, and SalarySpread = MAX - MIN.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Sắp xếp theo khoảng chênh lệch giảm dần" if not is_en else "Order by SalarySpread descending",
                "desc": "Sắp xếp ORDER BY SalarySpread DESC và áp dụng LIMIT phù hợp để xác định đơn vị có mức chênh lệch cao nhất." if not is_en else "Apply ORDER BY SalarySpread DESC and LIMIT to identify leading disparity.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa và hiển thị bộ thẻ KPI điều hành" if not is_en else "Visualize spread metrics and render KPI cards",
                "desc": "Hiển thị biểu đồ phân tích khoảng cách lương đỉnh - sàn và bộ 4 thẻ KPI phân hóa thu nhập." if not is_en else "Render spread chart and executive KPI cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.096: Phân loại toàn bộ nhân sự hiện tại thành 3 nhóm lương (Salary Tier Distribution)
    is_salary_tier_plan = is_employees_ctx and (
        any(k in q_low for k in ["nhóm lương", "bậc lương", "khoảng lương", "3 nhóm lương", "thu nhập thấp", "thu nhập trung bình", "thu nhập cao", "phân loại toàn bộ", "3 nhóm", "các nhóm lương", "phân loại theo lương"])
        or (
            any(k in q_low for k in ["phân loại", "chia thành", "tier", "bracket"])
            and any(k in q_low for k in ["lương", "thu nhập", "salary"])
            and any(k in q_low for k in ["tỷ lệ", "%", "cơ cấu", "phần trăm", "số lượng"])
        )
    ) and not any(k in q_low for k in ["kỳ cựu", "mới vào", "so sánh", "đối chiếu", "thâm niên"])
    if is_salary_tier_plan:
        return [
            {
                "step": 1,
                "name": "Lọc toàn bộ hợp đồng lương hiện hành" if not is_en else "Filter active salary contracts",
                "desc": "Quét bảng salaries với điều kiện to_date = '9999-01-01' để xác định thu nhập hiện tại của toàn bộ nhân viên." if not is_en else "Scan salaries table where to_date = '9999-01-01' to capture current active income.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Phân loại 3 bậc thu nhập theo ngưỡng chuẩn" if not is_en else "Segment into 3 income tiers",
                "desc": "Sử dụng CASE WHEN để phân chia: Dưới 50k (Thấp), 50k - 80k (Trung bình), Trên 80k (Cao)." if not is_en else "Use CASE WHEN to segment: Under 50k (Low), 50k-80k (Medium), Over 80k (High).",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính toán số lượng và tỷ lệ phần trăm mỗi nhóm" if not is_en else "Calculate headcount and percentage per tier",
                "desc": "Gom nhóm theo bậc lương, tính EmployeeCount và Percentage dựa trên tổng quy mô 240,124 nhân sự." if not is_en else "Group by tier, calculate EmployeeCount and Percentage over active headcount.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa cơ cấu và hiển thị KPI điều hành" if not is_en else "Visualize distribution and render executive KPIs",
                "desc": "Hiển thị biểu đồ phân bổ cơ cấu Donut Chart và bộ thẻ KPI 3 nhóm thu nhập." if not is_en else "Render distribution donut chart and executive KPI tier cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.097: Liệt kê các phòng ban có mức lương phân tán (độ lệch chuẩn - STDDEV) hoặc tỷ lệ biến động lương cao nhất
    is_dept_fluctuation_plan = (
        any(k in q_low for k in ["biến động lương", "tỷ lệ biến động lương", "độ biến động lương", "dao động lương", "độ lệch chuẩn", "stddev", "độ phân tán"])
        or (
            any(k in q_low for k in ["biến động", "fluctuation", "dao động", "phân tán", "độ lệch chuẩn", "stddev"])
            and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"])
            and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        )
    )
    if is_dept_fluctuation_plan:
        is_stddev_focus = any(k in q_low for k in ["độ lệch chuẩn", "stddev", "phân tán", "độ phân tán", "standard deviation"])
        order_name = "Sắp xếp theo độ lệch chuẩn (SalaryStdDev) giảm dần" if is_stddev_focus else "Xác định hệ số biến động lương (Fluctuation Rate)"
        order_desc = "Sắp xếp ORDER BY SalaryStdDev DESC để xác định phòng ban có mức phân tán lương rộng nhất." if is_stddev_focus else "Tính FluctuationRate = ROUND(STDDEV(s.salary) * 100.0 / AVG(s.salary), 2) và sắp xếp giảm dần."
        return [
            {
                "step": 1,
                "name": "Kết hợp dữ liệu lương hiện hành và phòng ban" if not is_en else "Join active salaries and departments",
                "desc": "Kết hợp salaries với dept_emp và departments với điều kiện to_date = '9999-01-01'." if not is_en else "Join salaries with dept_emp and departments where to_date = '9999-01-01'.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính toán độ lệch chuẩn (STDDEV) và lương trung bình từng phòng" if not is_en else "Compute standard deviation (STDDEV) and average salary per department",
                "desc": "Gom nhóm theo d.dept_name, tính CurrentAvgSalary = AVG(s.salary), SalaryStdDev = STDDEV(s.salary) và FluctuationRate." if not is_en else "Group by d.dept_name, calculate CurrentAvgSalary, SalaryStdDev = STDDEV(s.salary), and FluctuationRate.",
                "status": "done"
            },
            {
                "step": 3,
                "name": order_name if not is_en else "Order by Salary Dispersion / Fluctuation",
                "desc": order_desc if not is_en else "Sort descending to determine leading department in salary dispersion.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa mức độ phân tán lương phòng ban" if not is_en else "Visualize salary dispersion across departments",
                "desc": "Xuất bảng đối chiếu độ lệch chuẩn và lương hiện tại kèm biểu đồ cột và KPI điều hành." if not is_en else "Render comparison table, bar chart, and executive KPIs.",
                "status": "done"
            }
        ]

    # Mẫu 0.0962: Đơn giá bán trung bình trên mỗi hộp tại thị trường quốc gia (Avg Price Per Box by Country/Market)
    is_avg_price_per_box_plan = (
        any(k in q_low for k in ["mỗi hộp", "từng hộp", "bình quân mỗi hộp", "trung bình mỗi hộp", "giá bán trung bình", "đơn giá trung bình", "price per box", "avg price per box"])
        and any(k in q_low for k in ["tiền", "giá", "$", "mang về", "bao nhiêu", "thu về"])
        and not any(k in q_low for k in ["biên độ", "dao động", "spread", "lợi nhuận", "profit", "margin"])
    )
    if is_avg_price_per_box_plan:
        c_name = "Australia (Úc)" if any(k in q_low for k in ["úc", "australia"]) else (
            "Ấn Độ (India)" if any(k in q_low for k in ["ấn độ", "india"]) else (
                "Mỹ (USA)" if any(k in q_low for k in ["mỹ", "usa"]) else (
                    "New Zealand" if "new zealand" in q_low else (
                        "Canada" if "canada" in q_low else (
                            "Vương quốc Anh (UK)" if re.search(r'\b(uk|nước anh|vương quốc anh|united kingdom)\b', q_low) else "thị trường mục tiêu"
                        )
                    )
                )
            )
        )
        return [
            {
                "step": 1,
                "name": f"Lọc dữ liệu bán hàng và tính đơn giá bình quân mỗi hộp tại {c_name}" if not is_en else f"Filter sales and compute average price per box in {c_name}",
                "desc": f"Dùng công thức ROUND(SUM(Amount) / NULLIF(SUM(Boxes), 0), 2) AS AvgPricePerBox để tính giá trị thu về trên mỗi hộp sô-cô-la bán ra tại {c_name}." if not is_en else f"Compute AvgPricePerBox = SUM(Amount)/SUM(Boxes) for {c_name}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tổng hợp quy mô doanh thu và tổng sản lượng tiêu thụ" if not is_en else "Aggregate total revenue and boxes sold volume",
                "desc": "Truy xuất đồng thời SUM(Amount) AS TotalRevenue và SUM(Boxes) AS TotalBoxesSold để đối chiếu quy mô thị trường." if not is_en else "Retrieve TotalRevenue and TotalBoxesSold to contextualize market volume.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Trình bày thẻ KPI điều hành hiệu quả định giá và biểu đồ" if not is_en else "Render executive KPI scorecard and unit economics charts",
                "desc": "Hiển thị bộ 4 chỉ số điều hành: Đơn giá bình quân mỗi hộp, Doanh thu toàn thị trường, Sản lượng tiêu thụ và đánh giá hiệu quả định giá." if not is_en else "Display 4 executive KPI cards and pricing charts.",
                "status": "done"
            }
        ]

    # Mẫu 0.0965: Thống kê tổng hợp các đơn hàng lớn vượt ngưỡng (Order Threshold Aggregation)
    is_order_threshold_plan = (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "order"])
        and any(k in q_low for k in ["trên", "hơn", "vượt", ">"])
        and any(k in q_low for k in ["hộp", "boxes", "$", "usd", "doanh thu"])
        and any(c.isdigit() for c in q_low)
        and not any(k in q_low for k in ["theo từng", "mỗi nhân sự", "mỗi sản phẩm", "mỗi quốc gia", "mỗi team", "theo nhân sự", "theo sản phẩm", "theo quốc gia"])
    )
    if is_order_threshold_plan:
        return [
            {
                "step": 1,
                "name": "Lọc các đơn hàng vượt ngưỡng và tổng hợp quy mô (Count, Sum, Avg)" if not is_en else "Filter orders exceeding threshold and aggregate metrics",
                "desc": "Truy vấn bảng sales với điều kiện lọc ngưỡng (WHERE s.Boxes > 1000 hoặc s.Amount > threshold), tính tổng số đơn, tổng doanh thu, tổng số hộp và giá trị trung bình." if not is_en else "Query sales table with threshold filter, computing order count, total revenue, boxes, and average amount.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Trình bày thẻ KPI điều hành phân khúc đơn hàng lớn" if not is_en else "Render executive KPI scorecard for large orders segment",
                "desc": "Hiển thị bộ 4 chỉ số điều hành: Số lượng đơn lớn, Tổng doanh thu phân khúc, Đơn giá trung bình và Tổng sản lượng hộp tiêu thụ." if not is_en else "Display executive KPI scorecard with order count, total revenue, average order value, and total volume.",
                "status": "done"
            }
        ]

    # Mẫu 0.0968: Bài toán nhân sự chưa từng bán sản phẩm thuộc danh mục / thị trường (Anti-Join)
    is_anti_join_plan = any(k in q_low for k in ["chưa từng", "chưa bao giờ", "không bán được", "chưa bán được", "không có đơn", "never"])
    if is_anti_join_plan:
        cat_term = "Bars" if "bars" in q_low or "bar" in q_low else ("Bites" if "bites" in q_low else "được chỉ định")
        geo_term = "Ấn Độ (India)" if any(k in q_low for k in ["ấn độ", "india"]) else ("Mỹ (USA)" if any(k in q_low for k in ["mỹ", "usa"]) else "thị trường mục tiêu")
        return [
            {
                "step": 1,
                "name": f"Xác định tập hợp nhân sự đã bán danh mục '{cat_term}' tại {geo_term}" if not is_en else f"Identify salespersons who sold '{cat_term}' in {geo_term}",
                "desc": f"Truy vấn bảng sales kết hợp products và geo để lấy danh sách SPID đã phát sinh giao dịch cho danh mục '{cat_term}' tại {geo_term}." if not is_en else f"Query sales joined with products and geo to get SPIDs selling '{cat_term}' in {geo_term}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Áp dụng truy vấn phủ định NOT IN / NOT EXISTS trên bảng people" if not is_en else "Apply NOT IN / NOT EXISTS anti-join on people table",
                "desc": "Lọc các nhân sự có mã SPID không nằm trong tập hợp bán hàng trên để tìm nhân sự chưa từng bán." if not is_en else "Filter people records whose SPID is NOT IN the identified seller set.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Trích xuất danh sách nhân sự và phân nhóm theo đội ngũ (Team)" if not is_en else "Extract qualifying salespersons and team affiliations",
                "desc": "Lấy thông tin SPID, Salesperson, Team và sắp xếp theo tên nhân sự." if not is_en else "Select SPID, Salesperson, Team and sort by Salesperson.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Tổng hợp thẻ chỉ số KPI và biểu đồ cơ cấu nhân sự theo đội ngũ" if not is_en else "Summarize KPI scorecards and team breakdown chart",
                "desc": "Thống kê số lượng nhân sự chưa bán, tỷ lệ trên tổng nhân sự toàn công ty và phân bổ theo đội ngũ." if not is_en else "Display count of never-sold staff, percentage of company, and team distribution.",
                "status": "done"
            }
        ]

    # Mẫu 0.0972: Phân tích nghịch lý / phân hóa sản phẩm giữa hai thị trường quốc gia (Cross-Market Divergence)
    is_market_divergence_plan = (
        (sum(1 for g in ["ấn độ", "india", "mỹ", "usa", "hoa kỳ", "canada", "new zealand", "úc", "australia", "nước anh", "uk"] if g in q_low) >= 2
         or any(k in q_low for k in ["hai thị trường", "2 thị trường", "giữa các thị trường", "hai quốc gia", "2 quốc gia"]))
        and any(k in q_low for k in ["sản phẩm", "mặt hàng", "kẹo", "socola", "chocolate", "product"])
        and any(k in q_low for k in ["bán chạy", "cao nhất", "top", "dẫn đầu"])
        and any(k in q_low for k in ["ế ẩm", "ế nhất", "thấp nhất", "kém nhất", "nghịch lý", "nhưng lại", "phân hóa", "divergence", "ngược lại", "chênh lệch bậc"])
    )
    if is_market_divergence_plan:
        return [
            {
                "step": 1,
                "name": "Thống kê doanh số và xếp hạng sản phẩm tại thị trường dẫn đầu" if not is_en else "Compute sales and rank products in primary leading market",
                "desc": "Sử dụng CTE kết hợp DENSE_RANK() OVER (ORDER BY SUM(Amount) DESC) để xác định thứ hạng bán chạy của từng sản phẩm tại thị trường thứ nhất." if not is_en else "Use CTE and DENSE_RANK() to compute product ranks in the first country market.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Thống kê doanh số và xếp hạng sản phẩm tại thị trường đối lập" if not is_en else "Compute sales and rank products in contrasting market",
                "desc": "Sử dụng CTE thứ hai với DENSE_RANK() để xác định thứ hạng sản phẩm tại thị trường thứ hai (thị trường ế ẩm / đối lập)." if not is_en else "Use second CTE with DENSE_RANK() to compute product ranks in the second country market.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính toán độ phân hóa thứ hạng RankDivergence giữa hai thị trường" if not is_en else "Calculate RankDivergence across both markets",
                "desc": "Kết nối hai CTE theo Product và tính toán độ chênh lệch RankDivergence = Rank_ThịTrường2 - Rank_ThịTrường1; sắp xếp giảm dần để tìm sản phẩm nghịch lý nhất." if not is_en else "Join CTEs on Product, calculate RankDivergence = Rank_Market2 - Rank_Market1, and order descending.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa biểu đồ Grouped Bar và trình bày thẻ KPI điều hành" if not is_en else "Render Grouped Bar chart and executive KPI scorecard",
                "desc": "Trực quan hóa doanh số song song giữa hai quốc gia, hiển thị sản phẩm quán quân nghịch lý, doanh số và thứ hạng từng thị trường." if not is_en else "Render dual-market grouped bar chart and scorecard metrics.",
                "status": "done"
            }
        ]

    # Mẫu 0.0975: Biên độ dao động giá bán trung bình trên mỗi hộp giữa các thị trường quốc gia
    is_price_spread_plan = (
        any(k in q_low for k in ["biên độ", "dao động", "chênh lệch", "khoảng cách", "phân hóa", "spread", "fluctuation"])
        and any(k in q_low for k in ["giá", "giá bán", "đơn giá", "price"])
    )
    if is_price_spread_plan:
        return [
            {
                "step": 1,
                "name": "Tính đơn giá bán trung bình trên mỗi hộp theo sản phẩm và quốc gia" if not is_en else "Compute avg price per box by product and country",
                "desc": "Dùng CTE kết nối bảng sales, products và geo; gom nhóm theo pr.Product và g.Geo để tính AvgPricePerBox = SUM(Amount) / SUM(Boxes)." if not is_en else "Join sales, products, geo; group by Product and Country to compute AvgPricePerBox = SUM(Amount)/SUM(Boxes).",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Xác định giá bán TB cao nhất và thấp nhất của từng sản phẩm" if not is_en else "Determine highest and lowest avg price for each product",
                "desc": "Gom nhóm theo Product để tính MAX(AvgPricePerBox) và MIN(AvgPricePerBox) giữa các thị trường quốc gia." if not is_en else "Group by Product to compute MAX(AvgPricePerBox) and MIN(AvgPricePerBox) across countries.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính biên độ dao động giá và xếp hạng tìm sản phẩm biến động lớn nhất" if not is_en else "Compute price spread (MAX - MIN) and rank by highest spread",
                "desc": "Tính PriceSpread = MAX(AvgPricePerBox) - MIN(AvgPricePerBox), sắp xếp ORDER BY PriceSpread DESC để tìm sản phẩm có biên độ lớn nhất." if not is_en else "Calculate PriceSpread = MAX - MIN, order by PriceSpread DESC to find the largest spread product.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trình bày báo cáo biên độ giá và bộ thẻ KPI điều hành" if not is_en else "Present price dispersion report and KPI metrics",
                "desc": "Hiển thị sản phẩm quán quân biên độ, giá trần, giá sàn và mức chênh lệch giữa các thị trường quốc tế." if not is_en else "Display leading spread product, ceiling price, floor price, and spread metrics.",
                "status": "done"
            }
        ]

    # Mẫu 0.0977: Phân khúc đa chiều (Multi-Dimensional Segment: Team + Geo + Category/Product)
    is_multi_dim_segment_plan = (
        any(k in q_low for k in ["delish", "yummies", "jucies", "riêng team", "team"])
        and any(k in q_low for k in ["canada", "india", "usa", "uk", "new zealand", "australia", "thị trường"])
        and any(k in q_low for k in ["bars", "bites", "category", "nhóm", "loại"])
    )
    if is_multi_dim_segment_plan:
        target_team = "Delish" if "delish" in q_low else ("Yummies" if "yummies" in q_low else ("Jucies" if "jucies" in q_low else "Team"))
        target_geo = "Canada" if "canada" in q_low else ("India" if "india" in q_low else ("USA" if "usa" in q_low or "mỹ" in q_low else "Thị trường"))
        target_cat = "Bars" if "bars" in q_low else ("Bites" if "bites" in q_low else "Category")
        return [
            {
                "step": 1,
                "name": f"Liên kết 4 bảng và lọc phân khúc: Team {target_team} × Thị trường {target_geo} × Nhóm {target_cat}" if not is_en else f"Join 4 tables and filter segment: Team {target_team} × Market {target_geo} × Category {target_cat}",
                "desc": f"Kết nối sales với people, geo, products và áp dụng điều kiện lọc nghiêm ngặt WHERE pe.Team = '{target_team}' AND g.Geo = '{target_geo}' AND pr.Category = '{target_cat}'." if not is_en else f"Join sales with people, geo, products and apply WHERE pe.Team = '{target_team}' AND g.Geo = '{target_geo}' AND pr.Category = '{target_cat}'.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tổng hợp doanh thu, sản lượng hộp và đơn giá bình quân theo từng sản phẩm" if not is_en else "Aggregate revenue, box volume, and avg price per box by product",
                "desc": "Nhóm dữ liệu theo pr.PID, pr.Product; tính SUM(s.Amount), SUM(s.Boxes) và ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox, sắp xếp TotalSales giảm dần." if not is_en else "Group by pr.PID, pr.Product; compute SUM(Amount), SUM(Boxes), and AvgPricePerBox, ordered by TotalSales DESC.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Trực quan hóa phân khúc và bộ thẻ điều hành cho Team {target_team} tại {target_geo}" if not is_en else f"Visualize segment and executive KPI scorecard for Team {target_team} in {target_geo}",
                "desc": f"Hiển thị tổng doanh thu phân khúc, tổng sản lượng hộp, đơn giá bình quân và sản phẩm đóng góp lớn nhất trong nhóm {target_cat}." if not is_en else f"Render total segment revenue, total boxes, avg price, and hero product in {target_cat}.",
                "status": "done"
            }
        ]

    # Mẫu 0.0978: Team kinh doanh có tổng sản lượng bán ra thấp nhất/cao nhất và sản phẩm chủ lực
    is_team_flagship_plan = (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm"])
        and any(k in q_low for k in ["sản phẩm chủ lực", "mặt hàng chủ lực", "sản phẩm chính", "sản phẩm bán chạy nhất của họ", "sản phẩm của họ là gì"])
    )
    if is_team_flagship_plan:
        is_lowest = any(k in q_low for k in ["thấp nhất", "ít nhất", "kém nhất", "nhỏ nhất", "lowest", "least", "bottom"])
        team_desc = "thấp nhất" if is_lowest else "cao nhất"
        return [
            {
                "step": 1,
                "name": f"Xác định đội ngũ kinh doanh có tổng sản lượng bán ra {team_desc}" if not is_en else f"Identify sales team with {team_desc} total boxes sold",
                "desc": f"Kết nối bảng sales và people, tổng hợp SUM(Boxes) theo pe.Team và sắp xếp để chọn ra đội ngũ có sản lượng {team_desc}." if not is_en else f"Join sales and people, aggregate SUM(Boxes) by team and find the {team_desc} team.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tổng hợp doanh số và sản lượng từng sản phẩm của đội ngũ mục tiêu" if not is_en else "Aggregate product sales and volume for target team",
                "desc": "Kết nối bổ sung bảng products, nhóm theo từng sản phẩm của team và tính SUM(Boxes) cùng SUM(Amount)." if not is_en else "Join products table, group by product for target team and compute SUM(Boxes) and SUM(Amount).",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Xếp hạng và trích xuất sản phẩm chủ lực (Flagship Product)" if not is_en else "Rank and extract flagship product",
                "desc": "Dùng DENSE_RANK() để xác định mặt hàng đứng đầu về sản lượng bán ra của đội ngũ này." if not is_en else "Use DENSE_RANK() to identify top-selling product for this team.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Tổng hợp báo cáo điều hành và thẻ KPI chiến lược" if not is_en else "Synthesize executive report and KPI cards",
                "desc": "Trình bày đội ngũ mục tiêu, sản lượng hộp, doanh thu và tên sản phẩm chủ lực gánh vác doanh số của team." if not is_en else "Display target team, box volume, revenue, and key hero product.",
                "status": "done"
            }
        ]

    # Mẫu 0.0979: Tăng trưởng doanh số theo quý giữa 2 quý cụ thể
    is_quarterly_growth_plan = (
        any(k in q_low for k in ["tăng trưởng", "tốc độ tăng", "tỷ lệ tăng", "tỉ lệ tăng", "growth", "tăng hơn", "tăng trên", "tăng ít nhất"])
        and any(k in q_low for k in ["quý", "quarter", "q1", "q2", "q3", "q4"])
        and any(k in q_low for k in ["so với", "vs"])
    )
    return _sp_decompose_subtasks_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

