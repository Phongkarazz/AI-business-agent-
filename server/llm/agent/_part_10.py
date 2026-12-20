from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_title_total_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi Top N chức danh có TỔNG MỨC LƯƠNG / TỔNG SỐ TIỀN / QUỸ LƯƠNG cao nhất sang SUM(s.salary) thay vì tính AVG."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    is_title_total_salary = (
        any(k in q_low for k in ["chức danh", "title", "vị trí", "chức vụ"])
        and any(k in q_low for k in [
            "tổng mức lương", "tổng lương", "tổng quỹ lương", "tổng thu nhập", "total salary", "total payroll", "quỹ lương",
            "tổng số tiền", "tổng tiền", "số tiền cao nhất", "tiền cao nhất", "nhiều tiền nhất", "lương cao nhất", "mức lương cao nhất",
            "tổng chi phí lương", "thu nhập cao nhất", "số tiền"
        ])
    )
    if not is_title_total_salary:
        return sql

    # Trích xuất số lượng N
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else 10

    # Nếu câu SQL chỉ có AVG(s.salary) mà không có SUM(s.salary) hoặc SQL rỗng/lỗi
    if not sql or "sum(" not in sql.lower() or "totalsalary" not in sql.lower():
        return f"""SELECT 
    t.title AS Title, 
    SUM(s.salary) AS TotalSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT t.emp_no) AS EmployeeCount
FROM salaries s
JOIN titles t ON s.emp_no = t.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY TotalSalary DESC
LIMIT {req_limit};"""

    return sql


def auto_fix_current_manager_salary_query(sql: str, user_query: str) -> str:
    """Tự động đảm bảo câu hỏi danh sách Manager/Trưởng phòng hiện tại của từng phòng ban kèm lương lấy đúng 9 managers hiện tại và mức lương mới nhất."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_subordinate_compare = any(k in q_low for k in [
        "cấp dưới", "dưới quyền", "nhân viên", "thấp hơn", "kém hơn", "cao hơn", 
        "so sánh", "chênh lệch", "thấp hơn cả", "thua", "subordinate", "vượt"
    ])
    if is_subordinate_compare:
        return sql

    is_manager_salary = (
        any(k in q_low for k in ["manager", "trưởng phòng", "ban quản lý", "lãnh đạo phòng"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary"])
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "tỷ lệ"])
    )
    if not is_manager_salary:
        return sql

    lowered_sql = sql.lower()
    has_dept_manager = "dept_manager" in lowered_sql
    has_departments = "departments" in lowered_sql
    has_salaries = "salaries" in lowered_sql
    has_current_filter = bool(re.search(r"dm\.to_date\s*=\s*'9999-01-01'", sql, re.IGNORECASE))
    is_hallucinated = "totalcompanyvalue" in lowered_sql or ("sum(" in lowered_sql and "group by" not in lowered_sql)

    if not (has_dept_manager and has_departments and has_salaries and has_current_filter) or is_hallucinated:
        return """SELECT 
    d.dept_name AS Department,
    CONCAT(e.first_name, ' ', e.last_name) AS ManagerName,
    s.salary AS CurrentSalary
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
JOIN salaries s ON dm.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
ORDER BY CurrentSalary DESC"""

    return sql


def auto_fix_manager_vs_subordinate_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương giữa Quản lý (Manager) và nhân viên cấp dưới trực thuộc cùng phòng ban."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi so sánh nhân viên kỳ cựu vs mới vào
    if any(k in q_low for k in ["kỳ cựu", "mới vào", "nhân viên mới", "dưới 2 năm", "trên 5 năm"]):
        return sql

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi so sánh 2 phòng ban cụ thể
    dept_keywords = ["sales", "marketing", "development", "research", "finance", "production", "customer service", "quality management", "human resources", "kinh doanh", "tiếp thị", "phát triển", "nghiên cứu", "tài chính", "sản xuất", "nhân sự"]
    matched_depts = set()
    for d_kw in dept_keywords:
        if d_kw in q_low:
            matched_depts.add(d_kw)
    if len(matched_depts) >= 2 and any(k in q_low for k in ["so sánh", "đối chiếu", "chênh lệch", "vs", "compare"]):
        return sql

    is_mgr_sub_comp = (
        any(k in q_low for k in ["manager", "trưởng phòng", "ban quản lý", "quản lý", "lãnh đạo phòng"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "trực thuộc", "cùng phòng"])
        and any(k in q_low for k in ["thấp hơn", "kém hơn", "cao hơn", "lớn hơn", "vượt", "so sánh", "chênh lệch", "thấp hơn cả", "thua"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if not is_mgr_sub_comp:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_mgr = "em.first_name || ' ' || em.last_name" if is_sqlite else "CONCAT(em.first_name, ' ', em.last_name)"
    concat_sub = "ee.first_name || ' ' || ee.last_name" if is_sqlite else "CONCAT(ee.first_name, ' ', ee.last_name)"

    is_asking_subordinates = (
        any(k in q_low for k in [
            "nhân viên nào", "ai là những nhân viên", "những nhân viên", "danh sách nhân viên",
            "danh sách các nhân viên", "các nhân viên", "liệt kê các nhân viên", "liệt kê nhân viên",
            "nhân viên hiện tại", "nhân viên có mức lương", "nhân viên có lương", "nhân viên nào có",
            "những ai", "ai có mức lương cao hơn", "ai có lương cao hơn", "subordinate", "subordinates"
        ])
        or (
            any(k in q_low for k in ["nhân viên", "nhân sự", "cấp dưới"])
            and any(k in q_low for k in ["danh sách", "liệt kê", "tìm", "cho biết danh sách", "ai"])
            and any(k in q_low for k in ["cao hơn", "lớn hơn", "vượt", "thấp hơn"])
        )
    ) and not any(k in q_low for k in ["ai là những quản lý", "quản lý nào", "những quản lý", "phòng ban nào", "thống kê theo phòng", "từng phòng ban"])

    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else 10

    is_asking_avg = any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"])

    if is_asking_subordinates:
        return f"""SELECT 
    d.dept_name AS Department,
    {concat_sub} AS SubordinateName,
    se.salary AS SubordinateSalary,
    {concat_mgr} AS ManagerName,
    sm.salary AS ManagerSalary,
    se.salary - sm.salary AS SalaryDifference
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN employees ee ON de.emp_no = ee.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
  AND se.salary > sm.salary
ORDER BY SalaryDifference DESC
LIMIT {req_limit}"""
    elif is_asking_avg:
        ratio_m = re.search(r"(?:gấp|hơn|cao hơn|vượt|gấp hơn)?\s*([0-9]+(?:\.[0-9]+)?)\s*lần", q_low)
        multiplier = float(ratio_m.group(1)) if ratio_m else None
        if multiplier is None and "gấp đôi" in q_low:
            multiplier = 2.0
        elif multiplier is None and "gấp ba" in q_low:
            multiplier = 3.0

        is_asking_lower = any(k in q_low for k in ["thấp hơn", "kém hơn", "nhỏ hơn", "thua"]) and multiplier is None
        is_strict_find = any(k in q_low for k in ["tìm các", "có phòng ban nào", "liệt kê các phòng ban", "phòng ban nào có", "danh sách phòng ban"]) and not any(k in q_low for k in ["so sánh", "đối chiếu", "thống kê toàn bộ", "tất cả phòng ban"])

        having_clause = ""
        if multiplier is not None:
            if is_asking_lower:
                having_clause = f"\nHAVING sm.salary <= {multiplier} * AVG(se.salary)"
            else:
                having_clause = f"\nHAVING sm.salary >= {multiplier} * AVG(se.salary)"
        elif is_strict_find:
            if is_asking_lower:
                having_clause = "\nHAVING sm.salary < AVG(se.salary)"
            else:
                having_clause = "\nHAVING sm.salary > AVG(se.salary)"

        return f"""SELECT 
    d.dept_name AS Department,
    {concat_mgr} AS ManagerName,
    sm.salary AS ManagerSalary,
    ROUND(AVG(se.salary), 2) AS SubordinateAvgSalary,
    ROUND(sm.salary / AVG(se.salary), 2) AS SalaryRatio,
    ROUND(sm.salary - AVG(se.salary), 2) AS SalaryDifference,
    ROUND((sm.salary - AVG(se.salary)) * 100.0 / AVG(se.salary), 2) AS DifferencePercentage
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
GROUP BY d.dept_name, ManagerName, sm.salary{having_clause}
ORDER BY sm.salary DESC"""
    else:
        return f"""SELECT 
    d.dept_name AS Department,
    {concat_mgr} AS ManagerName,
    sm.salary AS ManagerSalary,
    MAX(se.salary) AS MaxSubordinateSalary,
    MAX(se.salary) - sm.salary AS SalaryGap,
    COUNT(DISTINCT de.emp_no) AS SubordinatesWithHigherSalary
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
  AND se.salary > sm.salary
GROUP BY d.dept_name, ManagerName, sm.salary
ORDER BY SalaryGap DESC"""


def auto_fix_two_departments_comparison_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương trung bình giữa 2 phòng ban cụ thể (VD: Sales vs Marketing, Sales vs Development)
    đồng thời tính khoảng chênh lệch tuyệt đối và tỷ lệ phần trăm chênh lệch giữa hai phòng ban này.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Danh sách chuẩn 9 phòng ban trong CSDL (hỗ trợ cả tiếng Anh và tiếng Việt đồng nghĩa)
    known_depts = {
        # Tiếng Anh chuẩn
        "sales": "Sales",
        "development": "Development",
        "research": "Research",
        "marketing": "Marketing",
        "finance": "Finance",
        "production": "Production",
        "customer service": "Customer Service",
        "quality management": "Quality Management",
        "human resources": "Human Resources",
        # Tiếng Việt đồng nghĩa
        "kinh doanh": "Sales",
        "bán hàng": "Sales",
        "tiếp thị": "Marketing",
        "phát triển": "Development",
        "nghiên cứu": "Research",
        "tài chính": "Finance",
        "sản xuất": "Production",
        "chăm sóc khách hàng": "Customer Service",
        "cskh": "Customer Service",
        "quản lý chất lượng": "Quality Management",
        "qlcl": "Quality Management",
        "nhân sự": "Human Resources",
        "hr": "Human Resources",
    }

    found_depts = []
    dept_positions = []
    for k, v in known_depts.items():
        pos = q_low.find(k)
        if pos != -1:
            dept_positions.append((pos, v))

    dept_positions.sort(key=lambda x: x[0])
    for _, v in dept_positions:
        if v not in found_depts:
            found_depts.append(v)

    if len(found_depts) != 2:
        return sql

    is_comparison = any(k in q_low for k in ["so sánh", "đối chiếu", "chênh lệch", "khác nhau", "cao hơn", "thấp hơn", "tỷ lệ", "tỉ lệ", "vs", "compare"])
    is_salary = any(k in q_low for k in ["lương", "thu nhập", "salary", "thu nhap"])

    if not (is_comparison and is_salary):
        return sql

    d1, d2 = found_depts[0], found_depts[1]

    return f"""WITH DeptStats AS (
    SELECT 
        d.dept_name AS Department,
        COUNT(DISTINCT de.emp_no) AS Headcount,
        ROUND(AVG(s.salary), 2) AS AvgSalary
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    WHERE d.dept_name IN ('{d1}', '{d2}')
    GROUP BY d.dept_name
),
DiffCalc AS (
    SELECT 
        MAX(CASE WHEN Department = '{d1}' THEN AvgSalary END) AS D1Salary,
        MAX(CASE WHEN Department = '{d2}' THEN AvgSalary END) AS D2Salary
    FROM DeptStats
)
SELECT 
    d.Department,
    d.Headcount,
    d.AvgSalary,
    ROUND(ABS(c.D1Salary - c.D2Salary), 2) AS SalaryDifference,
    ROUND(ABS(c.D1Salary - c.D2Salary) * 100.0 / LEAST(c.D1Salary, c.D2Salary), 2) AS DifferencePercentage
FROM DeptStats d
CROSS JOIN DiffCalc c
ORDER BY d.AvgSalary DESC;""".strip()


def auto_fix_department_group_salary_query(sql: str, user_query: str) -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương, lương cao nhất, tổng quỹ lương giữa các phòng ban Kỹ thuật (Development, Research) và phòng Kinh doanh / Thương mại (Sales, Marketing)."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi chỉ so sánh đúng 2 phòng ban cụ thể (không chứa từ khóa khối/nhóm/kỹ thuật/kinh doanh/thương mại)
    known_depts = ["sales", "development", "research", "marketing", "finance", "production", "customer service", "quality management", "human resources"]
    depts_mentioned = [d for d in known_depts if d in q_low]
    if len(depts_mentioned) == 2 and not any(k in q_low for k in ["kỹ thuật", "kinh doanh", "thương mại", "khối", "nhóm", "group", "block", "cả hai", "các phòng", "từng khối"]):
        return sql

    is_tech_vs_comm = (
        (
            any(k in q_low for k in ["kỹ thuật", "tech", "development", "research"])
            and any(k in q_low for k in ["kinh doanh", "commercial", "thương mại", "sales", "marketing"])
            and any(k in q_low for k in ["so sánh", "đối chiếu", "compare", "vs", "lương", "salary", "quỹ lương", "thu nhập"])
        ) or (
            ("development" in q_low or "research" in q_low)
            and ("sales" in q_low or "marketing" in q_low)
            and any(k in q_low for k in ["so sánh", "đối chiếu", "compare", "vs", "lương", "salary", "quỹ lương"])
        )
    )
    if not is_tech_vs_comm:
        return sql

    # Nhãn tên nhóm linh hoạt theo câu hỏi người dùng (ví dụ: Khối Thương mại vs Khối Kinh doanh)
    comm_label = "Khối Thương mại (Sales, Marketing)" if any(k in q_low for k in ["thương mại", "commercial"]) else "Khối Kinh doanh (Sales, Marketing)"
    tech_label = "Khối Kỹ thuật (Development, Research)"

    return f"""SELECT 
    CASE 
        WHEN d.dept_name IN ('Sales', 'Marketing') THEN '{comm_label}'
        WHEN d.dept_name IN ('Development', 'Research') THEN '{tech_label}'
    END AS DepartmentGroup,
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    SUM(s.salary) AS TotalPayroll
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE d.dept_name IN ('Development', 'Research', 'Sales', 'Marketing')
GROUP BY DepartmentGroup, d.dept_name
ORDER BY DepartmentGroup, AvgSalary DESC;""".strip()

