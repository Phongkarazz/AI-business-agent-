from server.llm.router_planner._imports import *  # noqa: F401,F403

def route_and_plan(
    user_query: str,
    schema_context: str = "",
    dialect: str = "MySQL",
    client: Any = None,
    provider: str = "",
    model_name: str = "",
    lang: str = "vi"
) -> Dict[str, Any]:
    """Tác tử Router & Task Planner:
    1. Phân loại độ phức tạp câu hỏi.
    2. Trích xuất mục tiêu phân tích (Entities, Metrics, Filters, Time Horizon).
    3. Phân rã bài toán thành chuỗi nhiệm vụ con (Sub-tasks Execution Plan).
    4. Sinh chỉ dẫn tối ưu cho bước sinh SQL.
    """
    if not user_query:
        return {
            "complexity": "DIRECT_SQL",
            "intent": "Không xác định",
            "sub_tasks": [],
            "target_entities": [],
            "target_metrics": [],
            "time_horizon": "N/A",
            "execution_strategy": "Direct Query"
        }

    lang = detect_query_language(user_query) if not lang else lang
    is_en = (lang == "en")
    q_low = user_query.lower()

    # 1. Phân loại độ phức tạp
    complexity = classify_query_complexity(user_query)

    # 2. Phân rã nhiệm vụ con (Sub-tasks)
    sub_tasks = decompose_subtasks(user_query, complexity, lang=lang, schema_context=schema_context)

    # 3. Trích xuất thực thể và thước đo mục tiêu
    s_low = (schema_context or "").lower()
    is_employees_ctx = (
        any(k in s_low for k in ["dept_emp", "dept_manager", "salaries", "titles"])
        and not any(k in s_low for k in ["san_pham", "khach_hang", "don_hang", "chi_tiet_don_hang", "film_id", "rental_id", "boxes", "cost_per_box"])
    ) if s_low else False

    entities = []
    if is_employees_ctx:
        if any(k in q_low for k in ["nhân viên", "nhân sự", "người", "employee"]):
            entities.append("employees")
        if any(k in q_low for k in ["phòng ban", "phòng", "department"]):
            entities.append("departments")
        if any(k in q_low for k in ["lương", "thu nhập", "salary", "bảng lương", "tiền", "kiếm tiền"]):
            entities.append("salaries")
        if any(k in q_low for k in ["chức danh", "vị trí", "title"]):
            entities.append("titles")
        if any(k in q_low for k in ["quản lý", "trưởng phòng", "manager"]):
            entities.append("dept_manager")
    else:
        for tbl in ["san_pham", "khach_hang", "don_hang", "chi_tiet_don_hang", "products", "orders", "customers", "order_details", "sales", "category", "categories"]:
            if tbl in s_low:
                entities.append(tbl)
    if any(k in q_low for k in ["sản phẩm", "product", "kẹo", "hộp"]) and "products" not in entities and "san_pham" not in entities:
        entities.append("products" if "products" in s_low else "san_pham")
    if any(k in q_low for k in ["bán hàng", "doanh số", "sales", "đơn hàng", "orders"]):
        if "sales" in s_low:
            entities.append("sales")
        elif "don_hang" in s_low:
            entities.append("don_hang")
        elif "orders" in s_low:
            entities.append("orders")

    metrics = []
    if (
        any(k in q_low for k in ["nhóm lương", "bậc lương", "khoảng lương", "3 nhóm lương", "thu nhập thấp", "thu nhập trung bình", "thu nhập cao"])
        or (any(k in q_low for k in ["phân loại", "chia thành", "nhóm", "tier", "bracket"]) and any(k in q_low for k in ["lương", "thu nhập", "salary"]) and any(k in q_low for k in ["tỷ lệ", "%", "số lượng", "mỗi nhóm"]))
    ) and not any(k in q_low for k in ["kỳ cựu", "mới vào", "so sánh", "đối chiếu", "thâm niên"]):
        metrics.extend(["Số lượng nhân sự theo nhóm lương (EmployeeCount)", "Tỷ lệ cơ cấu thu nhập (Percentage)"])
    elif (
        any(k in q_low for k in ["biến động lương", "tỷ lệ biến động lương", "độ biến động lương", "dao động lương"])
        or (any(k in q_low for k in ["biến động", "fluctuation", "dao động", "phân tán"]) and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"]) and any(k in q_low for k in ["lương", "salary", "thu nhập"]))
    ):
        metrics.extend(["Hệ số biến động lương (FluctuationRate)", "Lương trung bình hiện tại (CurrentAvgSalary)", "Độ lệch chuẩn lương (SalaryStdDev)"])
    elif (
        any(k in q_low for k in ["quỹ lương", "tổng quỹ lương", "tổng chi trả lương", "chi trả quỹ lương", "chi phí lương"])
        or (any(k in q_low for k in ["tổng lương", "tổng chi lương", "tổng tiền lương"]) and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"]))
    ):
        metrics.extend(["Tổng quỹ lương chi trả (TotalPayroll)", "Quy mô nhân sự phòng ban (Headcount)", "Lương trung bình (AvgSalary)"])
    elif (
        (any(k in q_low for k in ["thay đổi phòng ban", "thay đổi phòng", "đổi phòng ban", "đổi phòng", "chuyển phòng ban", "chuyển phòng", "luân chuyển phòng ban", "luân chuyển phòng"])
         or (any(k in q_low for k in ["thay đổi", "đổi", "chuyển", "luân chuyển"]) and any(k in q_low for k in ["phòng ban", "phòng", "department"])))
        and any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many", "mấy"])
    ):
        metrics.extend(["Số nhân viên từng đổi phòng ban (EmployeesChangedDepartment)", "Tổng nhân sự công ty (TotalEmployees)", "Tỷ lệ luân chuyển (PercentageChangedDept)"])
    elif (
        any(k in q_low for k in ["nhiều phòng", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "2 phòng ban", "chuyển phòng", "luân chuyển"])
        and any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "first department", "first dept"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    ):
        metrics.extend(["Lương hiện tại (CurrentSalary)", "Lương TB phòng ban đầu tiên (FirstDeptAvgSalary)", "Mức thâm hụt lương (SalaryDeficit)", "Số phòng ban từng làm (DepartmentCount)"])
    elif any(k in q_low for k in ["manager", "quản lý", "trưởng phòng"]) and any(k in q_low for k in ["nam", "nữ", "giới tính"]) and any(k in q_low for k in ["gần nhất", "5 năm", "thăng chức", "bổ nhiệm"]):
        metrics.append("Số lượng Quản lý bổ nhiệm Nam vs Nữ (MaleManagers & FemaleManagers)")
    elif any(k in q_low for k in ["kỳ cựu", "thâm niên", "trên 5 năm"]) and any(k in q_low for k in ["mới", "mới vào", "dưới 2 năm"]):
        metrics.append("Lương TB Kỳ Cựu vs Mới Vào (SeniorAvgSalary & NewHireAvgSalary)")
    elif any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa"]) and any(k in q_low for k in ["lương", "salary", "thu nhập"]):
        metrics.append("Độ chênh lệch lương nội bộ (SalarySpread = MaxSalary - MinSalary)")
    elif any(k in q_low for k in ["kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền", "thu nhập cao nhất", "lương cao nhất"]):
        metrics.append("Mức thu nhập / Lương cao nhất (Salary)")
    elif any(k in q_low for k in ["quy mô", "nhân sự", "nhân viên", "headcount"]) and any(k in q_low for k in ["tăng trưởng", "growth", "tốc độ"]):
        metrics.append("Tốc độ tăng trưởng quy mô nhân sự (HeadcountGrowthRatePct)")
    elif any(k in q_low for k in ["tăng trưởng", "growth"]):
        metrics.append("Tốc độ tăng trưởng hàng năm (AvgAnnualSalaryGrowth)")
    elif any(k in q_low for k in ["lương trung bình", "avg salary"]):
        metrics.append("Lương trung bình (AvgSalary)")
    elif any(k in q_low for k in ["lương", "salary", "thu nhập"]):
        metrics.append("Mức lương (Salary)")
    if any(k in q_low for k in ["quy mô", "nhân sự", "số lượng", "headcount", "đông nhất"]) and "Tốc độ tăng trưởng quy mô nhân sự (HeadcountGrowthRatePct)" not in metrics:
        metrics.append("Quy mô nhân sự (Headcount)")
    if any(k in q_low for k in ["thâm niên", "tenure", "năm làm việc", "gắn bó", "cống hiến"]):
        metrics.append("Thâm niên công tác (YearsOfService)")
    if any(k in q_low for k in ["lần tăng lương", "số lần tăng"]):
        metrics.append("Số lần tăng lương (RaiseCount)")

    # 4. Xác định mốc thời gian
    s_low = (schema_context or "").lower()
    is_employees_ctx = ("dept_emp" in s_low or "dept_manager" in s_low or "salaries" in s_low or "titles" in s_low) and not any(k in s_low for k in ["film_id", "rental_id", "payment_id", "geoid", "spid", "boxes"])

    m_yr_th = re.search(r"\b(19\d\d|20\d\d)\b", q_low)
    m_yr_op = re.search(r"(\d+)\s*năm đầu", q_low)
    if m_yr_op or any(k in q_low for k in ["năm đầu hoạt động", "giai đoạn đầu", "thời kỳ đầu", "mới thành lập", "khởi đầu"]):
        n_yr = int(m_yr_op.group(1)) if m_yr_op else 3
        time_horizon = f"{n_yr} năm đầu hoạt động công ty (1985 - {1985 + n_yr - 1})" if not is_en else f"First {n_yr} years of operations (1985 - {1985 + n_yr - 1})"
    elif any(k in q_low for k in ["hiện tại", "hiện nay", "đương nhiệm", "current"]) or (any(k in q_low for k in ["đang làm", "đang công tác", "đang giữ", "đang hưởng"]) and not any(k in q_low for k in ["năm đầu", "trước đây", "lịch sử"])):
        time_horizon = ("Thời điểm hiện tại (to_date = '9999-01-01')" if is_employees_ctx else "Thời điểm hiện tại") if not is_en else ("Current active state (to_date = '9999-01-01')" if is_employees_ctx else "Current active state")
    elif m_yr_th and not any(k in q_low for k in ["5 năm", "gần nhất"]):
        time_horizon = f"Năm {m_yr_th.group(1)}" if not is_en else f"Year {m_yr_th.group(1)}"
    elif any(k in q_low for k in ["5 năm gần nhất", "5 năm gần đây", "gần nhất"]):
        time_horizon = "5 năm gần nhất (tương đối theo MAX(from_date) trong CSDL)" if not is_en else "Last 5 years (relative to MAX(from_date))"
    elif any(k in q_low for k in ["2002", "năm 2002"]):
        time_horizon = "Mốc lịch sử 2002 (Cut-off 2002-08-01)" if not is_en else "Historical benchmark year 2002"
    elif any(k in q_low for k in ["toàn bộ lịch sử", "lịch sử", "từng làm", "all time"]):
        time_horizon = "Toàn bộ lịch sử hoạt động" if not is_en else "All-time historical records"
    else:
        time_horizon = "Mặc định theo phạm vi dữ liệu" if not is_en else "Default data boundary"

    # 5. Xác định chiến lược thực thi
    if complexity == "MULTI_STEP_ANALYTIC":
        strategy = "Sử dụng CTE / Index Join tối ưu qua Primary Key để tính toán đa bước trong < 1.0s" if not is_en else "Use optimized index joins / CTE to execute multi-step computation in < 1.0s"
    elif complexity == "BENCHMARK_EXTREMES":
        strategy = "Truy vấn 2 cực trị độc lập và kết hợp đối chiếu song song" if not is_en else "Isolate dual extremes and synthesize side-by-side"
    else:
        strategy = "Truy vấn trực tiếp có chỉ mục và giới hạn kết quả phù hợp" if not is_en else "Direct indexed query with optimal limit"

    intent_summary = f"Phân tích {complexity.lower()}: {user_query}" if not is_en else f"Analyze {complexity.lower()}: {user_query}"

    return {
        "complexity": complexity,
        "intent": intent_summary,
        "sub_tasks": sub_tasks,
        "target_entities": entities,
        "target_metrics": metrics,
        "time_horizon": time_horizon,
        "execution_strategy": strategy,
        "num_steps": len(sub_tasks)
    }

