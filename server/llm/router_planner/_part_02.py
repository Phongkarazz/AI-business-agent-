from server.llm.router_planner._imports import *  # noqa: F401,F403

def decompose_subtasks(user_query: str, complexity: str, lang: str = "vi", schema_context: str = "") -> List[Dict[str, Any]]:
    """Phân rã câu hỏi thành chuỗi các nhiệm vụ con (Sub-tasks Decomposition) theo nguyên lý Chia để trị."""
    q_low = (user_query or "").lower()
    is_en = (lang == "en")
    s_low = (schema_context or "").lower()
    is_employees_ctx = (
        any(k in s_low for k in ["dept_emp", "dept_manager", "salaries", "titles"])
        and not any(k in s_low for k in ["san_pham", "khach_hang", "don_hang", "chi_tiet_don_hang", "film_id", "rental_id", "boxes", "cost_per_box"])
    ) if s_low else False

    # Mẫu 0.05: So sánh mức lương trung bình giữa 2 phòng ban cụ thể (VD: Sales vs Marketing, Sales vs Development)
    known_depts_map = {
        "sales": "Sales", "development": "Development", "research": "Research", "marketing": "Marketing",
        "finance": "Finance", "production": "Production", "customer service": "Customer Service",
        "quality management": "Quality Management", "human resources": "Human Resources",
        "kinh doanh": "Sales", "bán hàng": "Sales", "tiếp thị": "Marketing", "phát triển": "Development",
        "kỹ thuật": "Development", "nghiên cứu": "Research", "tài chính": "Finance", "sản xuất": "Production",
        "chăm sóc khách hàng": "Customer Service", "cskh": "Customer Service",
        "quản lý chất lượng": "Quality Management", "qlcl": "Quality Management",
        "nhân sự": "Human Resources", "hr": "Human Resources",
    }
    depts_in_q = []
    dept_positions = []
    for k, v in known_depts_map.items():
        pos = q_low.find(k)
        if pos != -1:
            dept_positions.append((pos, v))

    dept_positions.sort(key=lambda x: x[0])
    for _, v in dept_positions:
        if v not in depts_in_q:
            depts_in_q.append(v)

    if is_employees_ctx and len(depts_in_q) == 2 and any(k in q_low for k in ["lương", "thu nhập", "salary"]) and any(k in q_low for k in ["so sánh", "đối chiếu", "chênh lệch", "khác nhau", "vs", "compare"]):
        d1 = depts_in_q[0]
        d2 = depts_in_q[1]
        return [
            {
                "step": 1,
                "name": f"Lọc nhân sự hiện tại của 2 phòng ban {d1} & {d2}" if not is_en else f"Filter active workforce for {d1} and {d2}",
                "desc": f"Lọc dữ liệu nhân viên đang làm việc (to_date = '9999-01-01') trong 2 phòng ban {d1} và {d2}." if not is_en else f"Filter active contracts for {d1} and {d2}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": f"Tính toán lương trung bình & quy mô từng phòng" if not is_en else "Compute average salary and headcount",
                "desc": f"Tính AVG(salary) và COUNT(emp_no) cho từng phòng ban {d1} và {d2}." if not is_en else f"Compute AVG(salary) and COUNT(emp_no) for {d1} and {d2}.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính chênh lệch tuyệt đối & tỷ lệ phần trăm" if not is_en else "Calculate absolute and percentage differences",
                "desc": "Tính chênh lệch thu nhập ABS(D1 - D2) và tỷ lệ phần trăm chênh lệch tương đối." if not is_en else "Calculate salary delta and relative percentage gap.",
                "status": "done"
            },
            {
                "step": 4,
                "name": f"Đối chiếu benchmark song song giữa {d1} và {d2}" if not is_en else f"Benchmark {d1} vs {d2}",
                "desc": f"Trực quan hóa so sánh mức thu nhập và tỷ lệ chênh lệch giữa 2 phòng ban." if not is_en else f"Visualize compensation and gap between the two departments.",
                "status": "done"
            }
        ]

    # Mẫu 0.06: Tỷ trọng chi phí lương / ngân sách của một phòng ban cụ thể trong tổng chi phí toàn công ty
    is_dept_share_query = is_employees_ctx and (
        any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng", "đóng góp bao nhiêu"])
        and any(k in q_low for k in ["tổng chi phí", "tổng quỹ lương", "tổng lương", "toàn công ty", "trong tổng"])
        and any(k in q_low for k in ["production", "sales", "development", "marketing", "research", "finance", "customer service", "quality management", "human resources", "sản xuất", "kinh doanh", "phát triển", "tiếp thị", "nghiên cứu", "tài chính", "nhân sự"])
    )
    if is_dept_share_query:
        target_dept = "Production"
        for k_d, v_d in [
            ("production", "Production"), ("sản xuất", "Production"),
            ("sales", "Sales"), ("kinh doanh", "Sales"), ("bán hàng", "Sales"),
            ("development", "Development"), ("phát triển", "Development"),
            ("marketing", "Marketing"), ("tiếp thị", "Marketing"),
            ("research", "Research"), ("nghiên cứu", "Research"),
            ("finance", "Finance"), ("tài chính", "Finance"),
            ("customer service", "Customer Service"), ("chăm sóc khách hàng", "Customer Service"),
            ("quality management", "Quality Management"), ("quản lý chất lượng", "Quality Management"),
            ("human resources", "Human Resources"), ("nhân sự", "Human Resources")
        ]:
            if k_d in q_low:
                target_dept = v_d
                break
        return [
            {
                "step": 1,
                "name": f"Tính chi phí lương hiện tại của phòng ban {target_dept}" if not is_en else f"Compute current payroll for {target_dept}",
                "desc": f"Tổng hợp SUM(salary) cho các hợp đồng hiện hành (to_date = '9999-01-01') của phòng {target_dept}." if not is_en else f"Sum active salaries for {target_dept}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính tổng chi phí lương toàn công ty" if not is_en else "Compute total company payroll",
                "desc": "Tính tổng chi phí lương hiện tại trên tất cả các phòng ban trong toàn bộ tổ chức." if not is_en else "Aggregate current salary expenditure across all departments.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Tính tỷ lệ phần trăm đóng góp của {target_dept}" if not is_en else f"Calculate {target_dept} percentage share",
                "desc": f"Tính tỷ trọng: (Chi phí lương {target_dept} / Tổng chi phí lương công ty) * 100%." if not is_en else f"Calculate ({target_dept} payroll / Total company payroll) * 100%.",
                "status": "done"
            },
            {
                "step": 4,
                "name": f"Phân tích cơ cấu và trực quan hóa tỷ trọng {target_dept}" if not is_en else f"Visualize {target_dept} share breakdown",
                "desc": f"Trực quan hóa tỷ trọng phòng {target_dept} so với phần còn lại của công ty (Donut Chart)." if not is_en else f"Render donut chart comparing {target_dept} vs remaining departments.",
                "status": "done"
            }
        ]

    # Mẫu 0.065: So sánh mức lương giữa nhân viên kỳ cựu (> 5 năm) vs nhân viên mới (< 2 năm) theo từng phòng ban
    is_tenure_cohort_salary_comp = (
        any(k in q_low for k in ["kỳ cựu", "thâm niên", "lâu năm", "cống hiến", "trên 5 năm", "vào làm trên", "lâu hơn"])
        and any(k in q_low for k in ["mới", "mới vào", "mới tuyển", "dưới 2 năm", "ít năm"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        and any(k in q_low for k in ["phòng ban", "từng phòng", "department", "dept"])
    )
    if is_tenure_cohort_salary_comp:
        return [
            {
                "step": 1,
                "name": "Lọc nhân sự và hợp đồng lương hiện hành tại các phòng ban" if not is_en else "Filter active employees and current compensation across departments",
                "desc": "Áp dụng điều kiện de.to_date = '9999-01-01' và s.to_date = '9999-01-01' để chỉ khảo sát nhân sự đang làm việc." if not is_en else "Filter active contracts with de.to_date = '9999-01-01' and s.to_date = '9999-01-01'.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Phân nhóm nhân viên kỳ cựu (>5 năm) và nhân viên mới (<2 năm)" if not is_en else "Segment senior (>5 years) and new hire (<2 years) cohorts",
                "desc": "Xác định thâm niên dựa trên ngày tuyển dụng e.hire_date so với mốc tuyển dụng tối đa của hệ thống (SELECT MAX(hire_date) FROM employees): kỳ cựu > 5 năm và mới vào < 2 năm." if not is_en else "Segment cohorts based on hire_date relative to max hire date: senior > 5 years and new hire < 2 years.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính mức lương trung bình và độ chênh lệch lương từng phòng ban" if not is_en else "Compute average salary and salary difference by department",
                "desc": "Tính SeniorAvgSalary, NewHireAvgSalary, SalaryDifference (chênh lệch) và DifferencePercentage (%) gom nhóm theo d.dept_name." if not is_en else "Calculate SeniorAvgSalary, NewHireAvgSalary, and SalaryDifference grouped by department.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Sắp xếp theo độ chênh lệch lương giảm dần và trực quan hóa Double Bar Chart" if not is_en else "Sort by salary difference descending and render Double Bar Chart",
                "desc": "Sắp xếp ORDER BY SalaryDifference DESC và hiển thị biểu đồ cột kép đối chiếu song song giữa hai nhóm nhân sự." if not is_en else "Order by SalaryDifference DESC and render double grouped bar chart.",
                "status": "done"
            }
        ]

    # Mẫu 0.07: Lọc phòng ban theo ngưỡng lương trung bình (VD: lương trung bình trên $70,000)
    is_dept_thresh_query = (
        any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "department"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below", "over"])
        and not any(k in q_low for k in [
            "kỳ cựu", "mới vào", "nhân viên mới", "thâm niên", "năm làm việc", "gắn bó", "so sánh", "đối chiếu", "vs", "giữa",
            "nhân viên", "nhân sự", "người", "employee", "phòng ban đầu tiên", "first department", "ít nhất 2", "nhiều phòng ban"
        ])
    )
    if is_dept_thresh_query:
        thresh_match = re.search(r'[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(?:k|nghìn|ngàn|usd|\$))?', q_low)
        thresh_display = "$70,000"
        if thresh_match:
            raw_t = thresh_match.group(1).replace(",", "").replace(".", "")
            try:
                val_t = float(raw_t)
                if val_t < 1000 and any(k in q_low for k in ["k", "nghìn", "ngàn"]):
                    val_t *= 1000
                thresh_display = f"${val_t:,.0f}"
            except Exception:
                pass
        return [
            {
                "step": 1,
                "name": "Lọc hợp đồng hiện hành của toàn bộ nhân sự và phòng ban" if not is_en else "Filter active employee and department records",
                "desc": "Áp dụng điều kiện s.to_date = '9999-01-01' và de.to_date = '9999-01-01' để đảm bảo chỉ lấy mức lương hiện tại." if not is_en else "Apply s.to_date = '9999-01-01' and de.to_date = '9999-01-01' to filter active compensation.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính toán lương trung bình & quy mô nhân sự từng phòng" if not is_en else "Compute average salary and headcount per department",
                "desc": "Tính ROUND(AVG(s.salary), 2) AS AvgSalary và COUNT(DISTINCT de.emp_no) AS Headcount gom nhóm theo d.dept_name." if not is_en else "Compute ROUND(AVG(s.salary), 2) and COUNT(DISTINCT de.emp_no) grouped by d.dept_name.",
                "status": "done"
            },
            {
                "step": 3,
                "name": f"Áp dụng điều kiện lọc ngưỡng HAVING AvgSalary vượt {thresh_display}" if not is_en else f"Apply HAVING AvgSalary threshold filter ({thresh_display})",
                "desc": "Sử dụng mệnh đề HAVING AvgSalary > [ngưỡng] (TUYỆT ĐỐI KHÔNG dùng WHERE s.salary) để lọc chính xác phòng ban đạt chuẩn." if not is_en else "Use HAVING AvgSalary > threshold to filter qualifying departments.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Sắp xếp theo thứ tự lương giảm dần và trực quan hóa Bar Chart" if not is_en else "Sort by salary descending and visualize Bar Chart",
                "desc": "Sắp xếp ORDER BY AvgSalary DESC và hiển thị biểu đồ đối chiếu cùng thẻ KPI điều hành." if not is_en else "Order by AvgSalary DESC and render comparative bar chart with executive KPIs.",
                "status": "done"
            }
        ]

    # Mẫu 0.08: Bổ nhiệm / Thăng chức Quản lý (Manager) theo giới tính trong N năm gần nhất
    is_recent_mgr_promo_plan = (
        any(k in q_low for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý"])
        and any(k in q_low for k in ["nam", "nữ", "giới tính", "gender"])
        and any(k in q_low for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"])
    )
    if is_recent_mgr_promo_plan:
        m_y = re.search(r"(\d+)\s*năm", q_low)
        y_str = m_y.group(1) if m_y else "5"
        return [
            {
                "step": 1,
                "name": f"Xác định mốc bổ nhiệm Quản lý {y_str} năm gần nhất" if not is_en else f"Isolate {y_str}-year manager appointment window",
                "desc": f"Lọc các lượt bổ nhiệm từ bảng dept_manager trong {y_str} năm gần nhất theo ngày bổ nhiệm: YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - {int(y_str)-1}." if not is_en else f"Filter dept_manager appointments within the {y_str} most recent years: YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - {int(y_str)-1}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Thống kê số lượng bổ nhiệm theo giới tính Nam vs Nữ" if not is_en else "Count appointments by Male vs Female",
                "desc": "Kết hợp với bảng employees để đếm số lượng Quản lý Nam (e.gender = 'M') và Nữ (e.gender = 'F')." if not is_en else "Join employees to aggregate Male (e.gender = 'M') and Female (e.gender = 'F') manager counts.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Tính toán cơ cấu và tỷ lệ % phân bổ" if not is_en else "Compute gender share and appointment ratios",
                "desc": "Tính tổng số lượt bổ nhiệm và tỷ lệ % của từng giới tính (MalePct, FemalePct)." if not is_en else "Compute total appointments and gender percentages (MalePct, FemalePct).",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Đối chiếu và trực quan hóa biểu đồ Double Bar" if not is_en else "Benchmark and visualize Double Bar Chart",
                "desc": "Trực quan hóa diễn biến bổ nhiệm theo thời gian/đơn vị và xuất bộ thẻ KPI điều hành." if not is_en else "Visualize appointment trends and render executive KPI cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.09: Top nhân sự kiếm được nhiều tiền nhất / lương cao nhất trong một năm cụ thể hoặc hiện tại
    m_yr = re.search(r"\b(19\d\d|20\d\d)\b", q_low)
    is_top_earner_plan = (
        any(k in q_low for k in ["kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền nhiều nhất", "kiếm tiền", "thu nhập cao nhất", "lương cao nhất", "mức lương cao nhất", "highest earner", "highest paid", "highest salary", "earned the most"])
        or (
            any(k in q_low for k in ["ai", "ai là", "top", "người", "nhân viên", "nhân sự"])
            and any(k in q_low for k in ["tiền", "lương", "thu nhập", "salary"])
            and any(k in q_low for k in ["nhiều nhất", "cao nhất", "lớn nhất"])
        )
    ) and not any(k in q_low for k in ["tăng trưởng", "tốc độ", "mỗi năm", "bổ nhiệm", "manager", "so sánh", "đối chiếu", "chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "quỹ lương", "tổng quỹ lương", "tổng lương", "chi phí lương"])
    if is_top_earner_plan:
        yr_str = f"năm {m_yr.group(1)}" if m_yr else "thời điểm hiện tại"
        yr_filter_desc = f"Lọc theo YEAR(s.from_date) = {m_yr.group(1)} và thời gian phân công phòng ban trong năm {m_yr.group(1)}." if m_yr else "Lọc theo s.to_date = '9999-01-01' và de.to_date = '9999-01-01'."
        return [
            {
                "step": 1,
                "name": f"Xác định bản ghi thu nhập {yr_str}" if not is_en else f"Isolate compensation records for {yr_str}",
                "desc": f"Truy vấn bảng salaries với điều kiện: {yr_filter_desc}" if not is_en else f"Filter salaries table: {yr_filter_desc}",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Liên kết định danh nhân sự và phòng ban" if not is_en else "Join employee identity and department",
                "desc": "Kết hợp với bảng employees (FullName) và dept_emp + departments để xác định phòng ban công tác." if not is_en else "Join employees (FullName) and dept_emp + departments to identify assignment.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Sắp xếp theo mức thu nhập và xác định quán quân" if not is_en else "Rank by earnings and identify top earner",
                "desc": "Sắp xếp ORDER BY s.salary DESC và áp dụng LIMIT phù hợp theo yêu cầu người dùng." if not is_en else "Apply ORDER BY s.salary DESC with appropriate LIMIT.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Xuất bảng xếp hạng và thẻ KPI điều hành" if not is_en else "Render executive ranking and KPI cards",
                "desc": "Hiển thị thông tin người dẫn đầu, mức lương đạt được và phân tích cơ cấu thu nhập." if not is_en else "Render top earner identity, salary amount, and executive KPI summary.",
                "status": "done"
            }
        ]

    # Mẫu 0.094: Phân tích khoảng thời gian / giai đoạn ghi nhận mức lương/chỉ số cao nhất và thấp nhất (Peak & Valley Period Analysis)
    is_peak_valley_time_plan = (
        (
            any(k in q_low for k in ["khoảng thời gian", "thời gian nào", "thời điểm nào", "giai đoạn nào", "mốc thời gian nào", "giai đoạn đạt đỉnh", "thời điểm đạt đỉnh", "chu kỳ nào"])
            or ("thời gian" in q_low and any(k in q_low for k in ["cao nhất", "thấp nhất", "đỉnh", "đáy"]))
        )
        and any(k in q_low for k in ["cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất", "đạt đỉnh", "chạm đáy", "kỷ lục", "highest", "lowest", "peak"])
    )
    if is_peak_valley_time_plan:
        metric_name = "mức lương" if any(k in q_low for k in ["lương", "thu nhập", "salary", "income"]) else "chỉ số doanh thu/sản lượng"
        metric_en = "salary" if "lương" in metric_name else "revenue/volume"
        return [
            {
                "step": 1,
                "name": "Trích xuất và gom nhóm dữ liệu theo từng chu kỳ thời gian (Năm/Tháng)" if not is_en else "Aggregate data across time periods (Year/Month)",
                "desc": f"Quét bảng dữ liệu theo chuỗi thời gian, nhóm theo Năm/Tháng để tính toán {metric_name} bình quân, cực đại và cực tiểu." if not is_en else f"Group by Year/Month to compute average, max, and min {metric_en}.",
                "status": "done"
            },
            {
                "step": 2,
                "name": "Tính toán các chỉ số thống kê đa chiều (Average, Max, Min)" if not is_en else "Compute statistical metrics (Avg, Max, Min)",
                "desc": "Tính AVG, MAX, MIN và tổng số lượng bản ghi cho từng mốc thời gian để phản ánh độ biến động dữ liệu." if not is_en else "Calculate AVG, MAX, MIN and record counts for each period to reflect variance.",
                "status": "done"
            },
            {
                "step": 3,
                "name": "Nhận diện và gán nhãn giai đoạn đạt đỉnh và giai đoạn chạm đáy" if not is_en else "Identify and tag Peak and Valley periods",
                "desc": "Sử dụng CASE WHEN đối chiếu với giá trị MAX() và MIN() toàn cục để đánh dấu rõ giai đoạn cao nhất 🏆 và thấp nhất 📉." if not is_en else "Use CASE WHEN against global MAX/MIN to tag Peak 🏆 and Valley 📉 periods.",
                "status": "done"
            },
            {
                "step": 4,
                "name": "Trực quan hóa xu hướng chuỗi thời gian và thẻ KPI biến động" if not is_en else "Visualize time series trend and render volatility KPI cards",
                "desc": "Hiển thị biểu đồ đường theo dõi chu kỳ biến động và bộ 4 thẻ KPI ghi nhận các mốc kỷ lục." if not is_en else "Render time-series line chart and executive KPI benchmark cards.",
                "status": "done"
            }
        ]

    # Mẫu 0.095: Mức chênh lệch lương giữa người cao nhất và thấp nhất theo chức danh hoặc phòng ban (Salary Spread)
    is_salary_spread_plan = is_employees_ctx and (
        any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "difference", "disparity"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary", "income"])
        and (
            any(k in q_low for k in ["chức danh", "title", "vị trí"])
            or any(k in q_low for k in ["phòng ban", "phòng", "department", "các phòng", "đơn vị"])
            or any(k in q_low for k in ["nhóm", "các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "giữa nhóm", "nhóm lương", "tier", "phân khúc"])
            or ("cao nhất" in q_low and "thấp nhất" in q_low)
        )
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "gender", "chuẩn", "stddev", "standard deviation", "std("])
    )
    return _sp_decompose_subtasks_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

