from server.llm.router_planner._imports import *  # noqa: F401,F403

def _sp_decompose_subtasks_s4(*, complexity=None, is_en=None, k=None, q_low=None, yr_str=None, **_extra):
    if any(k in q_low for k in ["tăng trưởng", "phát triển", "mở rộng quy mô"]) and any(k in q_low for k in ["quy mô", "nhân sự", "nhân viên", "headcount"]) and any(k in q_low for k in ["phòng ban", "phòng", "department"]) and not any(k in q_low for k in ["lương", "salary", "thu nhập"]):
        return [
            {
                "step": 1,
                "name": "Xác định quy mô nhân sự mốc ban đầu (Năm 1)" if not is_en else "Compute Baseline Headcount (Year 1)",
                "desc": "Tính số lượng nhân sự active theo từng phòng ban trong năm đầu hoạt động (1985) qua COUNT(DISTINCT CASE WHEN ...)."
                if not is_en else "Count distinct active personnel by department in Year 1."
            },
            {
                "step": 2,
                "name": "Xác định quy mô nhân sự mốc đối chiếu (Năm 3)" if not is_en else "Compute Target Headcount (Year 3)",
                "desc": "Tính số lượng nhân sự active theo từng phòng ban trong năm thứ 3 hoạt động (1987)."
                if not is_en else "Count distinct active personnel by department in Year 3."
            },
            {
                "step": 3,
                "name": "Tính tốc độ tăng trưởng phần trăm & Xếp hạng" if not is_en else "Compute Percentage Growth & Rank",
                "desc": "Tính tỷ lệ tăng trưởng: ((Year3 - Year1) / Year1) * 100%, sắp xếp giảm dần để tìm phòng ban tăng trưởng nhanh nhất."
                if not is_en else "Compute growth rate: ((Year3 - Year1) / Year1) * 100% and order descending."
            }
        ]

    # Mẫu 1: Tăng trưởng lương nhân viên theo thời gian (Salary Growth Rate)
    if any(k in q_low for k in ["tăng trưởng", "mỗi năm", "tốc độ"]) and any(k in q_low for k in ["lương", "salary"]):
        dept_match = "phòng ban mục tiêu"
        for d in ["sales", "marketing", "development", "research", "finance", "human resources", "customer service", "production", "quality management"]:
            if d in q_low:
                dept_match = f"phòng ban {d.title()}"
                break
        return [
            {
                "step": 1,
                "name": "Xác định mốc khởi điểm (Baseline)" if not is_en else "Identify Baseline Starting Salary",
                "desc": f"Trích xuất mức lương khởi điểm từ bảng salaries tại ngày tuyển dụng (s_start.from_date = e.hire_date) của nhân viên {dept_match}."
                if not is_en else f"Extract starting salary from salaries table at hire date (s_start.from_date = e.hire_date) for {dept_match}."
            },
            {
                "step": 2,
                "name": "Xác định mốc hiện hành (Current State)" if not is_en else "Identify Current Compensation",
                "desc": "Lấy mức lương mới nhất đang hưởng (s_curr.to_date = '9999-01-01') và xác thực nhân viên vẫn đang công tác (de.to_date = '9999-01-01')."
                if not is_en else "Retrieve latest salary (s_curr.to_date = '9999-01-01') and verify active employment (de.to_date = '9999-01-01')."
            },
            {
                "step": 3,
                "name": "Tính toán tốc độ tăng trưởng hàng năm (Growth Delta)" if not is_en else "Calculate Annualized Growth Rate",
                "desc": "Tính chênh lệch lương chia cho số năm công tác thực tế: (s_curr.salary - s_start.salary) / (DATEDIFF / 365.25)."
                if not is_en else "Calculate annualized growth: (s_curr.salary - s_start.salary) / (DATEDIFF / 365.25)."
            },
            {
                "step": 4,
                "name": "Xếp hạng & Giới hạn Top N" if not is_en else "Rank & Filter Top N",
                "desc": "Sắp xếp giảm dần theo tốc độ tăng trưởng trung bình mỗi năm (ORDER BY AvgAnnualSalaryGrowth DESC) và giới hạn số lượng kết quả."
                if not is_en else "Order descending by annual growth rate and cap requested limit."
            }
        ]

    # Mẫu 1.99: Nhân viên từng công tác tại ít nhất N phòng ban kèm so sánh lương với phòng ban đầu tiên từng gia nhập
    is_multi_dept_first_dept_sal = (
        any(k in q_low for k in ["nhiều phòng", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "2 phòng ban", "chuyển phòng", "luân chuyển"])
        and any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "first department", "first dept"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if is_multi_dept_first_dept_sal:
        comp_dir = "thấp hơn" if any(k in q_low for k in ["thấp hơn", "nhỏ hơn", "lower", "below", "less"]) else "so sánh với"
        return [
            {
                "step": 1,
                "name": "Xác định phòng ban đầu tiên từng gia nhập (CTE FirstDept)" if not is_en else "Identify First Department (CTE FirstDept)",
                "desc": "Truy vấn bảng dept_emp dùng ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) để xác định phòng ban đầu tiên mà mỗi nhân viên từng gia nhập."
                if not is_en else "Query dept_emp using ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) to find the initial department of each employee.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính mức lương trung bình hiện hành của các phòng ban (CTE DeptAvg)" if not is_en else "Calculate Department Current Average Salary (CTE DeptAvg)",
                "desc": "Tính AVG(salary) của nhân sự đang công tác (to_date = '9999-01-01') cho từng phòng ban."
                if not is_en else "Compute current AVG(salary) where to_date = '9999-01-01' for each department.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Lọc nhân sự từng làm việc tại ít nhất 2 phòng ban (CTE MultiDept)" if not is_en else "Filter Multi-Department Staff (CTE MultiDept)",
                "desc": "Gom nhóm theo emp_no trên dept_emp và áp dụng HAVING COUNT(DISTINCT dept_no) >= 2."
                if not is_en else "Group by emp_no in dept_emp and filter HAVING COUNT(DISTINCT dept_no) >= 2.",
                "status": "done"
            },
            {
                "step": 4,
                "name": f"Đối chiếu lương hiện tại {comp_dir} lương trung bình phòng ban đầu tiên" if not is_en else "Compare Current Salary vs First Dept Average",
                "desc": f"Lọc nhân sự có s_curr.salary < da.AvgSalary, tính mức thâm hụt lương (SalaryDeficit) và sắp xếp giảm dần."
                if not is_en else "Filter active salary vs first department average, compute SalaryDeficit and order descending.",
                "status": "done"
            }
        ]

    # Mẫu 2: Nhân viên từng công tác qua nhiều phòng ban (Multi-department Employees)
    if any(k in q_low for k in ["nhiều phòng", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "2 phòng ban"]) and any(k in q_low for k in ["nhân viên", "nhân sự", "liệt kê"]) and not any(k in q_low for k in ["lương", "salary", "thu nhập", "thấp hơn", "cao hơn", "đầu tiên", "first dept", "first department"]):
        target_title = "chức danh yêu cầu"
        if "senior engineer" in q_low:
            target_title = "Senior Engineer"
        elif "engineer" in q_low:
            target_title = "Engineer"
        elif "manager" in q_low:
            target_title = "Manager"
        elif "staff" in q_low:
            target_title = "Staff"
        return [
            {
                "step": 1,
                "name": "Lọc chức danh hiện hành" if not is_en else "Filter Current Job Title",
                "desc": f"Xác thực nhân viên hiện đang giữ chức danh {target_title} (titles.to_date = '9999-01-01')."
                if not is_en else f"Filter active employees holding title {target_title} (titles.to_date = '9999-01-01')."
            },
            {
                "step": 2,
                "name": "Gom nhóm lịch sử luân chuyển phòng ban" if not is_en else "Aggregate Department History",
                "desc": "Đếm số lượng phòng ban phân biệt mà mỗi nhân viên từng trải qua: COUNT(DISTINCT de.dept_no) >= 2."
                if not is_en else "Count distinct departments worked across entire tenure: COUNT(DISTINCT de.dept_no) >= 2."
            },
            {
                "step": 3,
                "name": "Ánh xạ phòng ban công tác hiện tại" if not is_en else "Map Current Active Department",
                "desc": "Liên kết với hợp đồng phòng ban hiện hành (dept_emp.to_date = '9999-01-01') để lấy tên phòng hiện tại."
                if not is_en else "Join active department assignment (dept_emp.to_date = '9999-01-01') to fetch current department name."
            },
            {
                "step": 4,
                "name": "Xuất danh sách nhân sự đối soát" if not is_en else "Project & Order Final Cohort",
                "desc": "Sắp xếp theo số phòng ban giảm dần và mã nhân viên, giới hạn kết quả trả về."
                if not is_en else "Order by department count descending and employee number, applying requested limit."
            }
        ]

    # Mẫu 3: So sánh Cực trị (Lớn nhất VÀ Nhỏ nhất - Benchmark Extremes)
    if complexity == "BENCHMARK_EXTREMES":
        return [
            {
                "step": 1,
                "name": "Tổng hợp chỉ số theo từng thực thể" if not is_en else "Aggregate Entity Metrics",
                "desc": "Gom nhóm dữ liệu theo từng phòng ban/đơn vị và tính tổng chỉ số đo lường (Headcount / Quỹ lương / Doanh số)."
                if not is_en else "Group by entity and compute aggregated metric (Headcount / Salary / Sales)."
            },
            {
                "step": 2,
                "name": "Xác định 2 giá trị cực trị (Max & Min)" if not is_en else "Identify Extreme Values (Max & Min)",
                "desc": "Sử dụng CTE hoặc Subquery để tìm chính xác giá trị Lớn nhất (MAX) và Nhỏ nhất (MIN) trên toàn bộ danh mục."
                if not is_en else "Use CTE/Subquery to isolate exact Maximum and Minimum values across all entities."
            },
            {
                "step": 3,
                "name": "Lọc đối chiếu song song 2 thực thể cực trị" if not is_en else "Filter Dual Extreme Benchmarks",
                "desc": "Chỉ lấy các đơn vị thỏa mãn điều kiện cực đại HOẶC cực tiểu, loại bỏ các đơn vị trung gian để làm nổi bật khoảng cách."
                if not is_en else "Select only entities matching MAX or MIN, filtering out intermediate records."
            }
        ]

    # Mẫu 4: Quản lý có lương thấp hơn nhân viên cấp dưới (Hierarchical Compensation Inversion)
    if any(k in q_low for k in ["manager", "trưởng phòng", "quản lý"]) and any(k in q_low for k in ["cấp dưới", "nhân viên", "dưới quyền"]) and any(k in q_low for k in ["thấp hơn", "cao hơn", "vượt", "chênh lệch"]):
        return [
            {
                "step": 1,
                "name": "Xác định Trưởng phòng đương nhiệm" if not is_en else "Identify Active Department Managers",
                "desc": "Lấy danh sách các Trưởng phòng hiện tại (dept_manager.to_date = '9999-01-01') kèm mức lương mới nhất."
                if not is_en else "Fetch active managers (dept_manager.to_date = '9999-01-01') and their current salaries."
            },
            {
                "step": 2,
                "name": "Liên kết nhân viên trực thuộc cùng phòng" if not is_en else "Join Direct Department Subordinates",
                "desc": "Liên kết với các nhân viên đang công tác cùng phòng ban (dept_emp.to_date = '9999-01-01') loại trừ chính quản lý."
                if not is_en else "Join active department employees (dept_emp.to_date = '9999-01-01') excluding the manager."
            },
            {
                "step": 3,
                "name": "Lọc điều kiện nghịch đảo thu nhập" if not is_en else "Filter Compensation Inversion",
                "desc": "So khớp điều kiện lương cấp dưới cao hơn lương quản lý (se.salary > sm.salary) và tính khoảng chênh lệch."
                if not is_en else "Apply condition subordinate salary > manager salary (se.salary > sm.salary) and compute delta."
            },
            {
                "step": 4,
                "name": "Tổng hợp đối chiếu chênh lệch" if not is_en else "Synthesize Pay Discrepancy",
                "desc": "Sắp xếp theo độ lệch giảm dần để xác định phòng ban có hiện tượng phân hóa đãi ngộ mạnh nhất."
                if not is_en else "Order by salary gap descending to highlight key compensation inversion areas."
            }
        ]

    # Mẫu 0.88: Xếp hạng sản phẩm theo doanh số trong từng quý và xác định tăng/giảm hạng mạnh nhất, luôn trong top 5
    is_product_quarterly_ranking = (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter"])
        and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
    )
    if is_product_quarterly_ranking:
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_str = f" năm {yr_m.group(1)}" if yr_m else ""
        return [
            {
                "step": 1,
                "name": f"Tổng hợp doanh số sản phẩm theo từng quý{yr_str} (CTE QuarterlyProductSales)" if not is_en else "Aggregate product sales per quarter (CTE QuarterlyProductSales)",
                "desc": "Kết nối bảng sales với products, tính SUM(s.Amount) AS TotalSales nhóm theo pr.Product và Quarter." if not is_en else "Join sales and products, compute quarterly sales per product.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Xếp hạng sản phẩm độc lập trong từng quý (CTE QuarterlyRanks)" if not is_en else "Rank products per quarter independently (CTE QuarterlyRanks)",
                "desc": "Sử dụng DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC) AS ProductRank để đánh số thứ hạng độc lập theo từng quý." if not is_en else "Compute dense rank per quarter independently.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Chuyển ma trận thứ hạng ngang (Pivot) và tính độ biến động (CTE PivotRanks)" if not is_en else "Pivot quarterly ranks and compute rank delta (CTE PivotRanks)",
                "desc": "Pivot Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank và tính RankChange = (CAST(Q1_Rank AS SIGNED) - CAST(Q4_Rank AS SIGNED))." if not is_en else "Pivot ranks across quarters and calculate signed rank delta.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Xác định sản phẩm tăng/giảm hạng mạnh nhất và kiểm tra Top 5 tất cả các quý" if not is_en else "Identify extreme rank movers and Top 5 consistency",
                "desc": "Gắn nhãn phân loại 'Tăng hạng mạnh nhất', 'Giảm hạng mạnh nhất', 'Luôn trong Top 5' và sắp xếp theo độ biến động thứ hạng." if not is_en else "Classify highest gain, highest drop, and Top 5 consistency.",
                "status": "done"
            }
        ]

    # Mẫu 0.89: So sánh tổng doanh số và số lượng hộp bán ra giữa các Team kinh doanh
    is_team_sales_boxes = (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])
    )
    if is_team_sales_boxes:
        return [
            {
                "step": 1,
                "name": "Xác định thực thể Đội ngũ (Team) và liên kết bán hàng (JOIN people)" if not is_en else "Identify sales team entity and link sales (JOIN people)",
                "desc": "Kết nối bảng sales s với people pe qua SPID, lọc bỏ các dòng rỗng (WHERE pe.Team != '' AND pe.Team IS NOT NULL)." if not is_en else "Join sales with people via SPID, filter out blank teams.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tổng hợp đa chỉ số: Doanh số ($) & Số lượng hộp bán ra" if not is_en else "Aggregate multi-metrics: Sales ($) & Boxes Sold",
                "desc": "Tính SUM(s.Amount) AS TotalSales, SUM(s.Boxes) AS TotalBoxesSold và ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS AvgPricePerBox." if not is_en else "Calculate TotalSales, TotalBoxesSold, and AvgPricePerBox.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "So sánh quy mô và sắp xếp thứ bậc hiệu quả giữa các Team" if not is_en else "Compare scale and rank sales teams",
                "desc": "Nhóm theo pe.Team và sắp xếp theo TotalSales DESC để đối chiếu toàn diện giữa các đội ngũ." if not is_en else "Group by pe.Team and order by TotalSales DESC for comprehensive comparison.",
                "status": "done"
            }
        ]

    # Mẫu 5: Chuỗi thời gian theo năm / tháng (Time Series Cohort)
    if complexity == "TIME_SERIES_COHORT":
        return [
            {
                "step": 1,
                "name": "Chuẩn hóa trục thời gian" if not is_en else "Standardize Time Axis",
                "desc": "Trích xuất mốc năm/tháng bằng hàm YEAR/DATE_FORMAT và xác thực tính liên tục của dữ liệu lịch sử."
                if not is_en else "Extract year/month components and verify historical continuity."
            },
            {
                "step": 2,
                "name": "Tính toán chỉ số lũy kế / tổng hợp theo kỳ" if not is_en else "Aggregate Periodic Metrics",
                "desc": "Tính tổng hoặc mức trung bình chỉ số cho từng kỳ thời gian."
                if not is_en else "Compute periodic aggregations (SUM/AVG/COUNT) per time bucket."
            },
            {
                "step": 3,
                "name": "Sắp xếp theo thứ tự thời gian tuần tự" if not is_en else "Chronological Ordering",
                "desc": "Sắp xếp tăng dần theo mốc thời gian (ORDER BY Year ASC) để phục vụ phân tích xu hướng và dự báo."
                if not is_en else "Sort chronologically (ORDER BY Year ASC) to feed trend analysis and forecasting."
            }
        ]

    # Mặc định: Truy vấn trực tiếp đơn giản (Direct SQL Execution)
    return [
        {
            "step": 1,
            "name": "Xác định bảng & trường dữ liệu trọng tâm" if not is_en else "Identify Target Tables & Attributes",
            "desc": "Xác định các bảng liên quan trong CSDL và lọc các trường dữ liệu cần thiết cho câu hỏi."
            if not is_en else "Resolve target database tables and attributes required for the query."
        },
        {
            "step": 2,
            "name": "Thực thi truy vấn & Sắp xếp tối ưu" if not is_en else "Execute Query & Optimize Ordering",
            "desc": "Áp dụng điều kiện WHERE, gom nhóm GROUP BY và giới hạn số bản ghi thích hợp để tối ưu tốc độ."
            if not is_en else "Apply WHERE filters, GROUP BY grouping, and optimal ordering with LIMIT."
        }
    ]

