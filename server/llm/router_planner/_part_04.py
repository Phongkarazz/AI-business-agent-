from server.llm.router_planner._imports import *  # noqa: F401,F403

def _sp_decompose_subtasks_s3(*, complexity=None, is_en=None, is_quarterly_growth_plan=None, k=None, q_low=None, yr_str=None, **_extra):
    if is_quarterly_growth_plan:
        qtr_matches = re.findall(r'(?:quý|q)\s*([1-4])(?:[/\s]*(?:năm\s*)?(20\d{2}))?', q_low)
        t_q = qtr_matches[0][0] if len(qtr_matches) >= 1 else "4"
        t_yr = qtr_matches[0][1] if len(qtr_matches) >= 1 and qtr_matches[0][1] else "2021"
        b_q = qtr_matches[1][0] if len(qtr_matches) >= 2 else "3"
        b_yr = qtr_matches[1][1] if len(qtr_matches) >= 2 and qtr_matches[1][1] else t_yr

        is_prod = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_prod
        ent_desc = "sản phẩm" if is_prod else ("đội ngũ kinh doanh" if is_team else "nhân sự bán hàng")

        return [
            {
                "step": 1,
                "name": f"Tính doanh số Quý {b_q}/{b_yr} theo từng {ent_desc}" if not is_en else f"Compute Q{b_q}/{b_yr} sales for each {ent_desc}",
                "desc": f"Dùng biểu thức điều kiện SUM(CASE WHEN...) để tính tổng doanh thu bán được trong Quý {b_q}/{b_yr}." if not is_en else f"Aggregate Q{b_q}/{b_yr} revenue using conditional SUM(CASE WHEN...).",
                "status": "done"
            },
            {
                "step": 2,
                "name": f"Tính doanh số Quý {t_q}/{t_yr} theo từng {ent_desc}" if not is_en else f"Compute Q{t_q}/{t_yr} sales for each {ent_desc}",
                "desc": f"Dùng biểu thức điều kiện SUM(CASE WHEN...) để tính tổng doanh thu bán được trong Quý {t_q}/{t_yr}." if not is_en else f"Aggregate Q{t_q}/{t_yr} revenue using conditional SUM(CASE WHEN...).",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Tính tốc độ tăng trưởng % và lọc điều kiện" if not is_en else "Compute percentage growth and filter criteria",
                "desc": f"Tính GrowthPct = ((Q{t_q} - Q{b_q}) / Q{b_q}) * 100 và lọc các {ent_desc} thỏa mãn ngưỡng tăng trưởng." if not is_en else f"Calculate GrowthPct and filter entities meeting target threshold.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trình bày bảng xếp hạng tăng trưởng và bộ thẻ KPI điều hành" if not is_en else "Present growth rankings and KPI cards",
                "desc": "Hiển thị danh sách các trường hợp vượt trội, doanh số từng quý, mức tăng tuyệt đối và phần trăm." if not is_en else "Display leading growth performers, quarterly sales, and growth rates.",
                "status": "done"
            }
        ]

    # Mẫu 0.098: Top N phòng ban có tổng quỹ lương chi trả cao nhất hiện nay kèm số lượng nhân sự
    is_dept_top_payroll_plan = (
        any(k in q_low for k in ["quỹ lương", "tổng quỹ lương", "tổng chi trả lương", "chi trả quỹ lương", "chi phí lương"])
        or (
            any(k in q_low for k in ["tổng lương", "tổng chi lương", "tổng tiền lương"])
            and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"])
        )
    )
    if is_dept_top_payroll_plan:
        return [
            {
                "step": 1,
                "name": "Liên kết hợp đồng nhân sự và phòng ban hiện tại" if not is_en else "Link active employee contracts and departments",
                "desc": "Kết nối bảng salaries, dept_emp và departments với to_date = '9999-01-01'." if not is_en else "Link salaries, dept_emp, and departments with to_date = '9999-01-01'.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tổng hợp quỹ lương và quy mô nhân sự theo phòng" if not is_en else "Aggregate payroll budget and headcount per department",
                "desc": "Gom nhóm theo d.dept_name, tính TotalPayroll = SUM(s.salary), Headcount = COUNT(DISTINCT de.emp_no) và AvgSalary." if not is_en else "Group by d.dept_name, compute TotalPayroll = SUM(salary), Headcount, and AvgSalary.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Xếp hạng và lọc Top đơn vị chi trả cao nhất" if not is_en else "Rank and filter Top spending departments",
                "desc": "Sắp xếp ORDER BY TotalPayroll DESC và giới hạn Top theo yêu cầu người dùng (LIMIT N)." if not is_en else "Apply ORDER BY TotalPayroll DESC and LIMIT N.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa phân bổ quỹ lương và thẻ KPI" if not is_en else "Visualize payroll allocation and KPI cards",
                "desc": "Hiển thị biểu đồ xếp hạng quỹ lương Top phòng ban và bộ 4 thẻ KPI tài chính nhân sự." if not is_en else "Render payroll ranking chart and 4 executive KPI cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.099: Đếm số lượng nhân viên từng thay đổi phòng ban ít nhất 1 lần
    is_dept_transfer_count_plan = (
        (
            any(k in q_low for k in ["thay đổi phòng ban", "thay đổi phòng", "đổi phòng ban", "đổi phòng", "chuyển phòng ban", "chuyển phòng", "luân chuyển phòng ban", "luân chuyển phòng", "luân chuyển bộ phận"])
            or (any(k in q_low for k in ["thay đổi", "đổi", "chuyển", "luân chuyển"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        )
        and any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many", "mấy"])
        and not any(k in q_low for k in ["danh sách", "liệt kê", "những ai", "top", "ai là", "chuyển đến", "chuyển tới", "chuyển đi", "nào có"])
    )
    if is_dept_transfer_count_plan:
        return [
            {
                "step": 1,
                "name": "Quét toàn bộ lịch sử luân chuyển phòng ban" if not is_en else "Scan complete department assignment history",
                "desc": "Truy vấn bảng dept_emp trên toàn bộ các thời kỳ công tác của nhân sự (không lọc to_date)." if not is_en else "Query dept_emp across all historical tenure without to_date filter.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Lọc nhân viên từng công tác từ 2 phòng ban trở lên" if not is_en else "Filter employees with >= 2 department assignments",
                "desc": "Gom nhóm theo emp_no và lọc điều kiện HAVING COUNT(DISTINCT dept_no) > 1." if not is_en else "Group by emp_no and apply HAVING COUNT(DISTINCT dept_no) > 1.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tổng hợp số lượng và tính tỷ lệ luân chuyển nội bộ" if not is_en else "Aggregate count and calculate transfer rate",
                "desc": "Đếm COUNT(*) số người đổi phòng và tính % so với tổng 300,024 nhân viên toàn lịch sử." if not is_en else "Count transferred employees and compute percentage of all-time 300,024 workforce.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trình bày báo cáo tổng hợp và thẻ KPI tỷ lệ luân chuyển" if not is_en else "Present summary metrics and mobility KPI cards",
                "desc": "Xuất 1 dòng số liệu tổng hợp kèm bộ 4 thẻ KPI đo lường tính linh hoạt nhân sự." if not is_en else "Output 1-row summary and 4 executive internal mobility KPI cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.0995: Xếp hạng phòng ban có nhiều nhân viên chuyển đến / chuyển đi nhất
    if any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang", "chuyển đi", "rời khỏi", "luân chuyển đến", "luân chuyển đi"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]):
        is_in = any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang", "tiếp nhận", "luân chuyển đến"]) or "đến" in q_low
        return [
            {
                "step": 1,
                "name": "Xác định thứ tự phòng ban từng công tác (CTE EmployeeDeptRank)" if not is_en else "Rank historical department assignments (CTE EmployeeDeptRank)",
                "desc": "Sử dụng ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn trên bảng dept_emp." if not is_en else "Use ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn on dept_emp table.",
                "status": "done"
            },
            {
                "step": 2,
                "name": ("Lọc các lượt chuyển đến (rn > 1)" if is_in else "Lọc phòng ban xuất phát (rn = 1) của nhân viên đa phòng ban") if not is_en else ("Filter incoming transfers (rn > 1)" if is_in else "Filter originating department (rn = 1) for multi-dept staff"),
                "desc": ("Lọc các bản ghi phân công sau phòng ban đầu tiên để xác định lượt tiếp nhận." if is_in else "Lọc phòng ban khởi đầu của nhân sự từng làm việc tại từ 2 phòng ban trở lên.") if not is_en else ("Filter assignments after initial dept." if is_in else "Filter initial dept of multi-dept employees."),
                "status": "done"
            },
            {
                "step": 3,
                "name": "Gom nhóm theo phòng ban và đếm số lượng nhân sự" if not is_en else "Group by department and count transferred workforce",
                "desc": "JOIN departments d ON edr.dept_no = d.dept_no, GROUP BY d.dept_no, d.dept_name, ORDER BY DESC." if not is_en else "JOIN departments d, GROUP BY department and ORDER BY count DESC.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa biểu đồ và tổng hợp thông số quản trị" if not is_en else "Visualize transfer breakdown and summarize executive metrics",
                "desc": "Xuất bảng kết quả, biểu đồ cột so sánh và phân tích cơ cấu luân chuyển nhân sự." if not is_en else "Generate ranking table, bar chart comparison, and mobility insights.",
                "status": "done"
            }
        ]

    # Mẫu 0.1: Tỷ lệ thăng chức / đổi chức danh theo giới tính Nam vs Nữ
    if any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh"]) and any(k in q_low for k in ["nam", "nữ", "giới tính"]):
        return [
            {
                "step": 1,
                "name": "Lọc danh sách nhân sự từng được thăng chức" if not is_en else "Isolate promoted employees cohort",
                "desc": "Gom nhóm bảng titles theo emp_no và lọc các nhân viên có từ 2 chức danh trở lên trong lịch sử: HAVING COUNT(*) >= 2." if not is_en else "Group titles by emp_no and filter employees having at least 2 title assignments: HAVING COUNT(*) >= 2.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Thống kê tổng số nhân sự theo từng giới tính" if not is_en else "Count total employees per gender",
                "desc": "Đếm tổng số nhân viên Nam (M) và Nữ (F) từ bảng employees để làm mẫu số tính tỷ lệ." if not is_en else "Count total Male and Female workforce from employees table to serve as calculation denominator.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính toán tỷ lệ phần trăm thăng chức chuẩn hóa" if not is_en else "Compute normalized promotion rate",
                "desc": "Tính tỷ lệ thăng chức riêng cho từng giới: PromotedEmployees * 100.0 / TotalEmployees." if not is_en else "Calculate gender-specific promotion rate: PromotedEmployees * 100.0 / TotalEmployees.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Đối chiếu tỷ lệ thăng chức Nam vs Nữ" if not is_en else "Benchmark Male vs Female promotion rates",
                "desc": "Trích xuất số lượng thăng chức, tổng nhân sự và tỷ lệ % thăng chức của từng giới tính để so sánh bình đẳng." if not is_en else "Output promoted count, total workforce, and promotion rate percentage for gender equity comparison.",
                "status": "done"
            }
        ]

    # Mẫu 0.44: Nhân viên nhận lương cao hơn mức lương trung bình của người cùng chức danh (Title)
    is_employee_above_title_avg = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee"])
        and any(k in q_low for k in ["cao hơn", "vượt", "thấp hơn", "higher", "above", "lower", "below"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "avg salary", "average salary"])
        and any(k in q_low for k in ["cùng chức danh", "chức danh", "title", "same title"])
    )
    if is_employee_above_title_avg:
        m_lim = re.search(r"\b(?:top|đầu)\s*(\d+)\b", q_low)
        lim_str = m_lim.group(1) if m_lim else "10"
        return [
            {
                "step": 1,
                "name": "Tính toán lương trung bình hiện tại theo từng chức danh (CTE TitleAvg)" if not is_en else "Compute current average salary per title (CTE TitleAvg)",
                "desc": "Nhóm theo t.title từ bảng titles và tính ROUND(AVG(s.salary), 2) AS TitleAvgSalary với điều kiện t.to_date = '9999-01-01' và s.to_date = '9999-01-01'." if not is_en else "Group by t.title and compute current average salary.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Lọc hợp đồng và chức danh hiện hành của từng nhân sự" if not is_en else "Filter active employee contract and current title",
                "desc": "Kết nối bảng employees với salaries, dept_emp, departments và titles tại mốc to_date = '9999-01-01'." if not is_en else "Join employees with active salaries, departments, and titles.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Đối chiếu lương cao hơn trung bình chức danh và xếp hạng Top {lim_str}" if not is_en else f"Benchmark salary above title average and rank Top {lim_str}",
                "desc": "Áp dụng điều kiện WHERE s.salary > ta.TitleAvgSalary, tính độ chênh lệch SalarySurplus = ROUND(s.salary - ta.TitleAvgSalary, 2) và sắp xếp giảm dần." if not is_en else "Filter WHERE s.salary > ta.TitleAvgSalary, compute SalarySurplus and sort DESC.",
                "status": "done"
            }
        ]

    # Mẫu 0.45: Top nhân viên có tỷ lệ tăng lương ấn tượng nhất: so sánh mức lương đầu tiên khi vào công ty và mức lương hiện tại
    is_employee_salary_growth = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and (
            any(k in q_low for k in ["đầu tiên", "khởi điểm", "lúc vào", "khi vào", "gia nhập", "initial", "starting", "first salary"])
            or any(k in q_low for k in ["hiện tại", "bây giờ", "đến nay", "current", "latest"])
        )
    )
    if is_employee_salary_growth:
        m_lim = re.search(r"\b(?:top|đầu)\s*(\d+)\b", q_low)
        lim_str = m_lim.group(1) if m_lim else "5"
        return [
            {
                "step": 1,
                "name": "Lọc nhân sự hiện hành và mức lương hiện tại (CTE ActiveEmployees)" if not is_en else "Filter active employees and current compensation (CTE ActiveEmployees)",
                "desc": "Lọc nhân viên đang công tác (s.to_date = '9999-01-01' và de.to_date = '9999-01-01') để lấy FullName, Department, CurrentTitle và CurrentSalary." if not is_en else "Filter active employees with s.to_date = '9999-01-01' and de.to_date = '9999-01-01' for current salary.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Xác định mức lương khởi điểm đầu tiên khi vào công ty (CTE InitialSalaries)" if not is_en else "Determine starting salary at hire date (CTE InitialSalaries)",
                "desc": "Tìm bản ghi lương đầu tiên bằng cách nhóm emp_no lấy MIN(from_date) từ bảng salaries để trích xuất InitialSalary." if not is_en else "Find first salary record per emp_no using MIN(from_date) to extract InitialSalary.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Tính toán tỷ lệ tăng lương phần trăm và xếp hạng Top {lim_str}" if not is_en else f"Compute percentage salary growth and rank Top {lim_str}",
                "desc": "Tính SalaryIncrease = CurrentSalary - InitialSalary và SalaryGrowthRatePct = ROUND((CurrentSalary - InitialSalary) * 100.0 / InitialSalary, 2), sắp xếp ORDER BY SalaryGrowthRatePct DESC." if not is_en else "Compute SalaryIncrease and SalaryGrowthRatePct = ROUND((CurrentSalary - InitialSalary) * 100.0 / InitialSalary, 2), sort DESC.",
                "status": "done"
            }
        ]

    # Mẫu 0.46: Nhân viên từng bị giảm lương trong lịch sử làm việc tại công ty
    is_salary_reduction_query = (
        (
            any(k in q_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in q_low for k in ["lương", "salary"]) and any(k in q_low for k in ["bị giảm", "bị hạ", "tụt lương", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách", "có ai", "có nhân viên nào"])
        and not any(k in q_low for k in ["giảm dần", "tăng dần", "thứ tự", "xếp hạng", "cao nhất", "thấp nhất", "trung bình", "bình quân", "trung vị", "theo phòng ban", "từng phòng", "các phòng ban", "department", "order by", "so sánh"])
    )
    if is_salary_reduction_query:
        m_lim = re.search(r"\b(?:top|đầu)\s*(\d+)\b", q_low)
        lim_str = m_lim.group(1) if m_lim else "10"
        return [
            {
                "step": 1,
                "name": "Truy vết lịch sử thay đổi lương theo từng nhân viên (CTE SalaryStep)" if not is_en else "Track compensation history step per employee (CTE SalaryStep)",
                "desc": "Sử dụng hàm cửa sổ LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary để so sánh mức lương kỳ trước với s.salary AS NewSalary." if not is_en else "Use LAG window function to compare current salary with previous salary step.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Lọc các trường hợp bị giảm lương và tính biên độ giảm (CTE SalaryReductions)" if not is_en else "Filter salary reduction events and calculate reduction delta (CTE SalaryReductions)",
                "desc": "Áp dụng điều kiện WHERE PrevSalary IS NOT NULL AND NewSalary < PrevSalary, tính mức giảm tuyệt đối SalaryReduction = (PrevSalary - NewSalary) và tỷ lệ giảm ReductionPct." if not is_en else "Filter WHERE PrevSalary IS NOT NULL AND NewSalary < PrevSalary, compute SalaryReduction and ReductionPct.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Kết nối thông tin nhân sự, phòng ban tương ứng và xếp hạng Top {lim_str}" if not is_en else f"Join employee profile, department at reduction date and rank Top {lim_str}",
                "desc": "Kết nối bảng employees, dept_emp (với sr.from_date BETWEEN de.from_date AND de.to_date) và departments để lấy FullName, Department, ReductionDate, sắp xếp ORDER BY SalaryReduction DESC." if not is_en else "Join employees, dept_emp, and departments to retrieve FullName, Department, ReductionDate, sort DESC.",
                "status": "done"
            }
        ]

    # Mẫu 0.5: Nhân viên được tăng lương nhiều lần nhất nhưng lương hiện tại dưới ngưỡng (Top Raises with Capped Salary)
    is_top_raises_low_salary = (
        any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"])
        and any(k in q_low for k in ["dưới", "thấp hơn", "chưa tới", "không quá", "<"])
        and any(k in q_low for k in ["lương", "salary", "mức lương", "$"])
    )
    if is_top_raises_low_salary:
        m_sal = re.search(r"(\$?\d+(?:[.,]\d+)*)\s*(?:k|nghìn|usd|\$)?", q_low)
        cap_val_str = m_sal.group(1) if m_sal else "60000"
        return [
            {
                "step": 1,
                "name": f"Lọc nhân sự hiện hành có lương dưới ngưỡng ({cap_val_str})" if not is_en else f"Filter active employees with salary under {cap_val_str}",
                "desc": f"Lọc nhân viên đang công tác (to_date = '9999-01-01') có mức lương hiện tại < {cap_val_str} (CTE ActiveSalariesUnderCap)." if not is_en else f"Filter active contracts with salary < {cap_val_str}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Thống kê số lần tăng lương trong lịch sử" if not is_en else "Count historical salary raises",
                "desc": "Gom nhóm theo emp_no trên bảng salaries và đếm số lần điều chỉnh lương: COUNT(*) AS RaiseCount (CTE EmployeeRaiseCounts)." if not is_en else "Count salary adjustments per employee: COUNT(*) AS RaiseCount.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Đối chiếu giao thoa & Xếp hạng nhân sự theo số lần tăng nhiều nhất" if not is_en else "Join and rank by highest raise count",
                "desc": "Join 2 tập dữ liệu, sắp xếp theo RaiseCount DESC, CurrentSalary ASC và giới hạn Top 10." if not is_en else "Join CTEs, order by RaiseCount DESC, CurrentSalary ASC, LIMIT 10.",
                "status": "done"
            }
        ]

    # Mẫu 0: Nhân viên có số lần tăng lương ít nhưng lương thuộc top cao nhất (Low Raises & Top Percentile Cohort)
    if any(k in q_low for k in ["tăng lương", "lần tăng"]) and any(k in q_low for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "tối đa"]) and not any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"]):
        m_r = re.search(r"(\d+)\s*lần", q_low)
        limit_raises_str = m_r.group(1) if m_r else "5"
        m_p = re.search(r"top\s*(\d+)\s*%", q_low)
        pct_str = m_p.group(1) if m_p else "10"
        return [
            {
                "step": 1,
                "name": "Xác định phân vị lương hiện tại toàn công ty" if not is_en else "Compute company-wide salary percentile",
                "desc": f"Tính toán phân vị PERCENT_RANK() cho nhân viên đang công tác (to_date = '9999-01-01') để định vị nhóm top {pct_str}% cao nhất." if not is_en else f"Compute PERCENT_RANK() for active employees to isolate top {pct_str}% earners.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Thống kê số lần tăng lương trong lịch sử" if not is_en else "Aggregate historical salary raises",
                "desc": f"Đếm số lần điều chỉnh lương trong lịch sử từ bảng salaries và lọc nhóm có số lần tăng lương ít hơn {limit_raises_str} lần: HAVING COUNT(s.salary) < {limit_raises_str}." if not is_en else f"Count distinct salary adjustments and filter: HAVING COUNT(s.salary) < {limit_raises_str}.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Giao thoa đối chiếu 2 điều kiện nghiệp vụ" if not is_en else "Cross-reference cohort conditions",
                "desc": f"Kết hợp nhóm nhân viên thuộc top {pct_str}% lương cao nhất với nhóm nhân viên có số lần tăng lương ít hơn {limit_raises_str} lần." if not is_en else f"Intersect top {pct_str}% salary cohort with employees having fewer than {limit_raises_str} raises.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trích xuất danh sách nhân sự & xếp hạng" if not is_en else "Extract ranked employee roster",
                "desc": "Hiển thị họ tên, phòng ban, mức lương hiện tại, số lần tăng lương và bách phân vị lương, sắp xếp theo mức lương giảm dần." if not is_en else "Display FullName, Department, CurrentSalary, RaiseCount, and Percentile ordered by salary DESC.",
                "status": "done"
            }
        ]
    return _sp_decompose_subtasks_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

