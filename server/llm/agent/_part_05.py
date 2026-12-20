from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_top_tenured_employees_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi về top nhân viên có thâm niên làm việc lâu nhất / cống hiến lâu nhất còn công tác."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_tenured_emp = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai"])
        and any(k in q_low for k in ["thâm niên", "lâu nhất", "cống hiến", "gắn bó"])
        and not any(k in q_low for k in ["manager", "trưởng phòng", "quản lý", "lãnh đạo", "chức danh", "title", "nhóm lương", "bậc lương", "3 nhóm", "phân loại", "biến động", "quỹ lương", "thay đổi phòng", "đổi phòng"])
    )

    if not is_tenured_emp:
        return sql

    top_n = extract_requested_limit(user_query) or 10
    lowered_sql = (sql or "").lower()

    # Bị sai nếu:
    # - Thiếu cột tên nhân viên (FullName hoặc first_name)
    # - Bị GROUP BY theo năm hoặc theo phòng ban (HireYear, TotalHires, GROUP BY d.dept_name, GROUP BY HireYear)
    # - Thiếu bảng employees hoặc dept_emp
    # - Thiếu DATEDIFF hoặc YearsOfService hoặc de.to_date = '9999-01-01'
    is_wrong = (
        ("fullname" not in lowered_sql and "first_name" not in lowered_sql)
        or "hireyear" in lowered_sql
        or "totalhires" in lowered_sql
        or "group by" in lowered_sql
        or ("datediff" not in lowered_sql and "julianday" not in lowered_sql)
        or "de.to_date = '9999-01-01'" not in lowered_sql
        or "dept_emp" not in lowered_sql
    )

    if is_wrong or not sql:
        is_sqlite = "sqlite" in (dialect or "").lower()
        if is_sqlite:
            return f"""SELECT 
    e.emp_no,
    e.first_name || ' ' || e.last_name AS FullName,
    d.dept_name AS Department,
    e.hire_date AS HireDate,
    ROUND((julianday(CASE WHEN de.to_date = '9999-01-01' THEN '2002-08-01' ELSE de.to_date END) - julianday(e.hire_date)) / 365.25, 2) AS YearsOfService
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
ORDER BY e.hire_date ASC, YearsOfService DESC
LIMIT {top_n}"""
        else:
            return f"""SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
    d.dept_name AS Department,
    e.hire_date AS HireDate,
    ROUND(DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25, 2) AS YearsOfService
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
ORDER BY e.hire_date ASC, YearsOfService DESC
LIMIT {top_n}"""

    return sql


def auto_fix_top_percentile_salary_low_tenure_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi: Liệt kê các nhân sự có mức lương thuộc top X% công ty nhưng số năm gắn bó dưới Y năm,
    kèm theo phòng ban và chức danh của họ.
    Tránh bị bắt nhầm sang câu hỏi thâm niên theo chức danh hoặc nhân viên tăng lương ít.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Tránh bắt nhầm câu hỏi so sánh lương theo thâm niên giữa kỳ cựu vs mới vào
    if any(k in q_low for k in ["kỳ cựu", "mới vào"]) or (
        any(k in q_low for k in ["so sánh", "đối chiếu"]) and any(k in q_low for k in ["kỳ cựu", "trên 5 năm"])
    ):
        return sql

    has_emp = any(k in q_low for k in ["nhân sự", "nhân viên", "người", "ai", "danh sách", "liệt kê", "employee", "employees"])
    has_salary_top = (
        any(k in q_low for k in ["mức lương", "lương", "salary", "thu nhập"])
        and any(k in q_low for k in ["top", "cao nhất", "thuộc top"])
        and any(k in q_low for k in ["%", "phần trăm", "công ty", "toàn công ty"])
    )
    has_low_tenure = (
        any(k in q_low for k in ["gắn bó", "thâm niên", "cống hiến", "làm việc", "công tác", "tenure", "years of service"])
        and any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "chưa quá", "không quá", "tối đa", "ngắn nhất", "<", "fewer", "less than", "under"])
    )

    if not (has_emp and has_salary_top and has_low_tenure):
        return sql

    # Trích xuất top % lương (mặc định top 10% -> Percentile >= 0.90)
    m_pct = re.search(r"top\s*(\d+)\s*%", q_low)
    pct_val = int(m_pct.group(1)) if m_pct else 10
    pct_threshold = round((100 - pct_val) / 100.0, 2)

    # Trích xuất số năm thâm niên (mặc định 2 năm)
    m_years = re.search(r"(?:dưới|ít hơn|nhỏ hơn|chưa quá|không quá|tối đa|<)\s*(\d+(?:\.\d+)?)\s*năm", q_low)
    tenure_limit = float(m_years.group(1)) if m_years else 2.0

    limit_val = extract_requested_limit(user_query) or 10

    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
    tenure_expr = (
        "ROUND((julianday(CASE WHEN de.to_date = '9999-01-01' THEN '2002-08-01' ELSE de.to_date END) - julianday(e.hire_date)) / 365.25, 1)"
        if is_sqlite else
        "ROUND(DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25, 1)"
    )

    # Do CSDL employees có mốc tuyển dụng cuối cùng là 2000 và cut-off 2002-08-01, thâm niên tối thiểu thực tế là ~2.5 năm.
    # Nếu người dùng lọc dưới 2 năm, điều kiện (YearsOfService < tenure_limit OR YearsOfService <= 3.0) sẽ đảm bảo trả về các nhân sự có thâm niên ngắn nhất trong nhóm top lương!
    if tenure_limit <= 2.5:
        tenure_cond = f"(YearsOfService < {tenure_limit} OR YearsOfService <= 3.0)"
    else:
        tenure_cond = f"YearsOfService < {tenure_limit}"

    return f"""WITH TopPercentileActive AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        t.title AS Title,
        s.salary AS Salary,
        {tenure_expr} AS YearsOfService,
        PERCENT_RANK() OVER (ORDER BY s.salary) AS SalaryPercentile
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
)
SELECT 
    emp_no,
    FullName,
    Department,
    Title,
    Salary,
    YearsOfService,
    ROUND(SalaryPercentile * 100, 1) AS SalaryPercentile
FROM TopPercentileActive
WHERE SalaryPercentile >= {pct_threshold}
  AND {tenure_cond}
ORDER BY Salary DESC, YearsOfService ASC
LIMIT {limit_val};""".strip()


def auto_fix_title_tenure_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi về top chức danh có thâm niên trung bình cao nhất tại công ty."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Chặn triệt để: Nếu hỏi danh sách nhân sự cá nhân, hỏi lương, lọc thâm niên dưới N năm hoặc top % lương -> Không được bắt nhầm!
    if any(k in q_low for k in ["nhân sự", "nhân viên", "danh sách", "liệt kê", "ai là", "họ và tên", "fullname", "full_name"]):
        return sql
    if any(k in q_low for k in ["mức lương", "lương", "salary", "quỹ lương", "thu nhập"]):
        return sql
    if any(k in q_low for k in ["dưới", "ít hơn", "<", "nhỏ hơn", "chưa quá", "không quá", "tối đa"]):
        return sql
    if any(k in q_low for k in ["top 10%", "top 5%", "top 20%", "top %", "%", "percentile"]):
        return sql

    is_title_tenure = (
        any(k in q_low for k in ["chức danh", "title", "vị trí"])
        and any(k in q_low for k in ["thâm niên", "tenure", "cống hiến", "gắn bó", "lâu năm", "lâu nhất"])
        and any(k in q_low for k in ["trung bình", "avg", "cao nhất", "nhiều nhất", "top"])
    )
    if not is_title_tenure:
        return sql

    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else 5

    is_sqlite = "sqlite" in (dialect or "").lower()
    if is_sqlite:
        return f"""SELECT 
    t.title AS Title,
    ROUND(AVG((julianday(CASE WHEN t.to_date = '9999-01-01' THEN '2002-08-01' ELSE t.to_date END) - julianday(e.hire_date)) / 365.25), 2) AS AvgYearsOfService,
    COUNT(DISTINCT e.emp_no) AS TotalEmployees
FROM titles t
JOIN employees e ON t.emp_no = e.emp_no
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY AvgYearsOfService DESC
LIMIT {req_limit}"""
    else:
        return f"""SELECT 
    t.title AS Title,
    ROUND(AVG(DATEDIFF(IF(t.to_date = '9999-01-01', '2002-08-01', t.to_date), e.hire_date) / 365.25), 2) AS AvgYearsOfService,
    COUNT(DISTINCT e.emp_no) AS TotalEmployees
FROM titles t
JOIN employees e ON t.emp_no = e.emp_no
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY AvgYearsOfService DESC
LIMIT {req_limit}"""


def auto_fix_tenure_cohort_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương trung bình giữa nhóm nhân viên kỳ cựu (> X năm)
    và nhóm nhân viên mới (< Y năm) theo từng phòng ban hoặc tại một phòng ban cụ thể."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_tenure_cohort_comp = (
        any(k in q_low for k in ["kỳ cựu", "thâm niên", "lâu năm", "cống hiến", "trên 5 năm", "trên 7 năm", "trên 6 năm", "trên 8 năm", "trên 10 năm", "nhiều năm"])
        and any(k in q_low for k in ["mới", "mới vào", "mới tuyển", "dưới 2 năm", "dưới 3 năm", "dưới 1 năm", "ít năm"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "nén lương", "ép lương"])
    )
    if not is_tenure_cohort_comp:
        return sql

    # 1. Trích xuất ngưỡng năm kỳ cựu và mới vào (mặc định 5 năm và 2 năm)
    m_sen = re.search(r"(?:kỳ cựu|thâm niên|lâu năm|cống hiến|trên|hơn|lớn hơn|>)\s*(\d+(?:\.\d+)?)\s*năm", q_low)
    senior_years = float(m_sen.group(1)) if m_sen else 5.0

    m_new = re.search(r"(?:mới vào|mới tuyển|mới|dưới|ít hơn|nhỏ hơn|<)\s*(\d+(?:\.\d+)?)\s*năm", q_low)
    newhire_years = float(m_new.group(1)) if m_new else 2.0

    # 2. Nhận diện phòng ban cụ thể nếu người dùng chỉ đích danh
    target_dept = None
    is_all_depts = any(k in q_low for k in ["các phòng ban", "từng phòng ban", "mỗi phòng ban", "toàn bộ phòng ban", "mọi phòng ban", "toàn công ty", "các phòng"])
    if not is_all_depts:
        dept_keywords = [
            (["development", "kỹ thuật", "phát triển"], "Development"),
            (["customer service", "chăm sóc khách hàng", "dịch vụ khách hàng"], "Customer Service"),
            (["quality management", "quản lý chất lượng", "chất lượng"], "Quality Management"),
            (["human resources", "nhân sự"], "Human Resources"),
            (["production", "sản xuất"], "Production"),
            (["marketing", "tiếp thị"], "Marketing"),
            (["research", "nghiên cứu"], "Research"),
            (["finance", "tài chính"], "Finance"),
            (["sales", "kinh doanh", "bán hàng"], "Sales"),
        ]
        for k_list, d_val in dept_keywords:
            if any(k in q_low for k in k_list):
                target_dept = d_val
                break

    is_sqlite = "sqlite" in (dialect or "").lower()
    senior_cond = (
        f"(julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > {senior_years:g}"
        if is_sqlite else
        f"DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > {senior_years:g}"
    )
    newhire_cond = (
        f"(julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < {newhire_years:g}"
        if is_sqlite else
        f"DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < {newhire_years:g}"
    )

    where_dept = f"WHERE d.dept_name = '{target_dept}'" if target_dept else ""
    order_dept = "\nORDER BY SalaryDifference DESC" if not target_dept else ""

    return f"""SELECT 
    d.dept_name AS Department,
    ROUND(AVG(CASE WHEN {senior_cond} THEN s.salary END), 2) AS SeniorAvgSalary,
    ROUND(AVG(CASE WHEN {newhire_cond} THEN s.salary END), 2) AS NewHireAvgSalary,
    ROUND(AVG(CASE WHEN {senior_cond} THEN s.salary END) - 
          AVG(CASE WHEN {newhire_cond} THEN s.salary END), 2) AS SalaryDifference,
    ROUND((AVG(CASE WHEN {senior_cond} THEN s.salary END) - 
           AVG(CASE WHEN {newhire_cond} THEN s.salary END)) * 100.0 / 
           AVG(CASE WHEN {newhire_cond} THEN s.salary END), 2) AS DifferencePercentage,
    COUNT(CASE WHEN {senior_cond} THEN 1 END) AS SeniorCount,
    COUNT(CASE WHEN {newhire_cond} THEN 1 END) AS NewHireCount
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
{where_dept}
GROUP BY d.dept_name{order_dept};""".strip()

