from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_time_to_promotion_by_dept_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi về thời gian để thăng chức giữa các phòng ban."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Không can thiệp nếu là câu hỏi về tỷ lệ thăng chức nam/nữ, hoặc lương
    if any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "tỷ lệ", "tỉ lệ", "lương", "mức lương", "salary", "thu nhập"]):
        return sql

    has_time_kw = any(k in q_low for k in ["thời gian", "bao lâu", "mất bao lâu", "mấy năm", "số năm", "số ngày", "time to", "years to", "khác nhau như thế nào", "khác nhau", "nhanh nhất", "chậm nhất", "lâu nhất"])
    has_promo_kw = any(k in q_low for k in ["thăng chức", "thăng tiến", "đổi chức danh", "chuyển chức danh", "lên chức", "promotion"])
    has_dept_kw = any(k in q_low for k in ["phòng ban", "các phòng ban", "từng phòng ban", "giữa các phòng ban", "department"])

    if not (has_time_kw and has_promo_kw and has_dept_kw):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    if is_sqlite:
        return """WITH RankedTitles AS (
    SELECT 
        emp_no,
        title,
        from_date,
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM titles
),
PromotionTime AS (
    SELECT 
        t1.emp_no,
        t1.title AS InitialTitle,
        t2.title AS PromotedTitle,
        (julianday(t2.from_date) - julianday(t1.from_date)) AS DaysToPromotion,
        ROUND((julianday(t2.from_date) - julianday(t1.from_date)) / 365.25, 2) AS YearsToPromotion
    FROM RankedTitles t1
    JOIN RankedTitles t2 ON t1.emp_no = t2.emp_no AND t1.rn = 1 AND t2.rn = 2
)
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT pt.emp_no) AS PromotedEmployeesCount,
    ROUND(AVG(pt.YearsToPromotion), 2) AS AvgYearsToPromotion,
    ROUND(AVG(pt.DaysToPromotion), 0) AS AvgDaysToPromotion,
    ROUND(MIN(pt.YearsToPromotion), 2) AS MinYearsToPromotion,
    ROUND(MAX(pt.YearsToPromotion), 2) AS MaxYearsToPromotion
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN PromotionTime pt ON de.emp_no = pt.emp_no
GROUP BY d.dept_name
ORDER BY AvgYearsToPromotion ASC;""".strip()
    else:
        return """WITH RankedTitles AS (
    SELECT 
        emp_no,
        title,
        from_date,
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM titles
),
PromotionTime AS (
    SELECT 
        t1.emp_no,
        t1.title AS InitialTitle,
        t2.title AS PromotedTitle,
        DATEDIFF(t2.from_date, t1.from_date) AS DaysToPromotion,
        ROUND(DATEDIFF(t2.from_date, t1.from_date) / 365.25, 2) AS YearsToPromotion
    FROM RankedTitles t1
    JOIN RankedTitles t2 ON t1.emp_no = t2.emp_no AND t1.rn = 1 AND t2.rn = 2
)
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT pt.emp_no) AS PromotedEmployeesCount,
    ROUND(AVG(pt.YearsToPromotion), 2) AS AvgYearsToPromotion,
    ROUND(AVG(pt.DaysToPromotion), 0) AS AvgDaysToPromotion,
    ROUND(MIN(pt.YearsToPromotion), 2) AS MinYearsToPromotion,
    ROUND(MAX(pt.YearsToPromotion), 2) AS MaxYearsToPromotion
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN PromotionTime pt ON de.emp_no = pt.emp_no
GROUP BY d.dept_name
ORDER BY AvgYearsToPromotion ASC;""".strip()


def auto_fix_gender_promotion_rate_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tính tỷ lệ phần trăm nhân viên nam và nữ được thăng chức (đổi chức danh ít nhất 1 lần)
    so với tổng số nhân viên của từng giới tính tương ứng.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    has_promo_kw = any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "thay đổi chức danh", "nhiều chức danh", "lần đổi chức danh"])
    has_gender_kw = any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "nam", "nữ", "gender"])
    has_rate_kw = any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "%", "tương ứng", "so với"])
    has_mgr_kw = any(k in q_low for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý", "dept_manager"])

    if not (has_promo_kw and has_gender_kw and has_rate_kw) or has_mgr_kw:
        return sql

    return """WITH PromotedEmployees AS (
    SELECT emp_no
    FROM titles
    GROUP BY emp_no
    HAVING COUNT(*) >= 2
),
GenderStats AS (
    SELECT 
        e.gender AS Gender,
        COUNT(p.emp_no) AS PromotedEmployees,
        COUNT(*) AS TotalEmployees,
        ROUND(COUNT(p.emp_no) * 100.0 / COUNT(*), 2) AS PromotionRate
    FROM employees e
    LEFT JOIN PromotedEmployees p ON e.emp_no = p.emp_no
    GROUP BY e.gender
)
SELECT 
    Gender,
    PromotedEmployees,
    TotalEmployees,
    PromotionRate
FROM GenderStats
ORDER BY Gender ASC;""".strip()


def auto_fix_department_gender_salary_gap_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương bình quân hoặc chênh lệch lương giữa nam và nữ theo từng phòng ban."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_dept_gender_salary = (
        any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "nam", "nữ", "gender"])
        and any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "lương bình quân", "lương trung bình"])
        and any(k in q_low for k in ["phòng ban", "từng phòng ban", "các phòng ban", "department", "bộ phận"])
    )
    if not is_dept_gender_salary:
        return sql

    has_male_sal = bool(re.search(r"\b(MaleAvgSalary|male_avg_salary|MaleSalary)\b", sql, re.IGNORECASE))
    has_female_sal = bool(re.search(r"\b(FemaleAvgSalary|female_avg_salary|FemaleSalary)\b", sql, re.IGNORECASE))
    has_sal_table = bool(re.search(r"\bsalaries\b", sql, re.IGNORECASE))
    has_dept_table = bool(re.search(r"\bdepartments\b", sql, re.IGNORECASE))
    has_diff = bool(re.search(r"\b(SalaryDifference|DifferencePercentage|diff|gap)\b", sql, re.IGNORECASE))
    asks_diff = any(k in q_low for k in ["chênh lệch", "tỷ lệ chênh lệch", "tỉ lệ chênh lệch", "khoảng cách", "gap", "pay gap"])

    # Nếu câu lệnh SQL thiếu bảng salaries, hoặc thiếu cột lương theo giới tính, hoặc người dùng hỏi chênh lệch mà thiếu cột chênh lệch
    if not (has_male_sal and has_female_sal and has_sal_table and has_dept_table) or (asks_diff and not has_diff):
        return """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS MaleAvgSalary,
    ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS FemaleAvgSalary,
    ROUND(ABS(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END)), 2) AS SalaryDifference,
    ROUND(ABS(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END)) * 100.0 / AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS DifferencePercentage
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY SalaryDifference DESC"""

    return sql


def auto_fix_gender_salary_comparison_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương trung bình / thu nhập giữa các giới tính (Nam vs Nữ)."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Nhận diện câu hỏi so sánh lương theo giới tính
    is_gender = any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "các giới tính", "theo giới tính", "gender", "nam", "nữ"])
    is_salary = any(k in q_low for k in ["lương", "mức lương", "thu nhập", "salary", "lương trung bình", "lương bình quân"])
    
    # Không phải câu hỏi theo phòng ban hoặc thăng chức/quản lý
    is_by_dept = any(k in q_low for k in ["phòng ban", "từng phòng", "các phòng", "department", "bộ phận"])
    is_promo = any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "bổ nhiệm", "manager", "quản lý", "trưởng phòng"])

    # Nhận diện chuỗi thời gian / biến động qua các mốc thời gian / theo năm
    is_time_series = any(k in q_low for k in [
        "thời gian", "mốc thời gian", "qua các năm", "qua từng năm", "theo năm", "theo từng năm",
        "biến động", "xu hướng", "trend", "trajectory", "lịch sử", "timeline", "evolution",
        "over time", "by year", "across years", "giai đoạn", "hàng năm"
    ])

    if is_gender and is_salary and not is_by_dept and not is_promo:
        if is_time_series:
            d_low = (dialect or "").lower()
            if "sqlite" in d_low:
                year_expr = "CAST(strftime('%Y', s.from_date) AS INTEGER)"
            elif "postgres" in d_low:
                year_expr = "EXTRACT(YEAR FROM s.from_date)"
            else:
                year_expr = "YEAR(s.from_date)"

            return f"""SELECT 
    {year_expr} AS `Năm`,
    ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS `Lương TB Nam ($)`,
    ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS `Lương TB Nữ ($)`,
    ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS `Chênh Lệch Nam - Nữ ($)`
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no
GROUP BY {year_expr}
ORDER BY `Năm` ASC;""".strip()

        return """SELECT 
    CASE WHEN e.gender = 'M' THEN 'Nam (M)' ELSE 'Nữ (F)' END AS `Giới Tính`,
    ROUND(AVG(s.salary), 2) AS `Lương Trung Bình ($)`,
    COUNT(DISTINCT e.emp_no) AS `Số Lượng Nhân Sự`,
    MAX(s.salary) AS `Lương Cao Nhất ($)`,
    MIN(s.salary) AS `Lương Thấp Nhất ($)`
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY e.gender
ORDER BY `Lương Trung Bình ($)` DESC;""".strip()

    return sql


def auto_fix_department_manager_gender_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:

    """Tự động chuẩn hóa câu hỏi thống kê hoặc tìm phòng ban có nhiều/ít quản lý Nam hoặc Nữ nhất."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Không can thiệp nếu hỏi về lương / thăng chức / 5 năm gần nhất
    if any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "chênh lệch", "gap", "pay gap", "thăng chức", "đổi chức danh", "gần nhất", "5 năm", "gần đây"]):
        return sql

    is_manager = any(k in q_low for k in ["quản lý", "quản lí", "ban quản lý", "trưởng phòng", "manager", "dept_manager"])
    has_gender = any(k in q_low for k in ["nữ", "nam", "female", "male", "giới tính", "nam và nữ", "nam nữ"])

    if not (is_manager and has_gender):
        return sql

    has_dept_manager = bool(re.search(r"\bdept_manager\b", sql, re.IGNORECASE))
    has_dept_table = bool(re.search(r"\bdepartments\b", sql, re.IGNORECASE))
    has_emp_table = bool(re.search(r"\bemployees\b", sql, re.IGNORECASE))
    has_unknown_emp_col = bool(re.search(r"\b(employee_id|gender\s*=\s*['\"]female['\"]|gender\s*=\s*['\"]male['\"])\b", sql, re.IGNORECASE))
    uses_dept_emp_only = bool(re.search(r"\bdept_emp\b", sql, re.IGNORECASE)) and not has_dept_manager
    has_syntax_errors = bool(re.search(r"\b(CONVERT\s*\(|NVARCHAR|IIF\s*\()\b", sql, re.IGNORECASE))

    asks_female_rank = any(k in q_low for k in ["nhiều quản lý nữ", "nhiều quản lí nữ", "nhiều nữ", "quản lý nữ nhất", "quản lí nữ nhất", "quản lý nữ", "quản lí nữ"]) and any(k in q_low for k in ["nhiều", "nhất", "top", "cao nhất", "phòng ban nào"])
    asks_male_rank = any(k in q_low for k in ["nhiều quản lý nam", "nhiều quản lí nam", "nhiều nam", "quản lý nam nhất", "quản lí nam nhất", "quản lý nam", "quản lí nam"]) and any(k in q_low for k in ["nhiều", "nhất", "top", "cao nhất", "phòng ban nào"])

    if not (has_dept_manager and has_dept_table and has_emp_table) or has_unknown_emp_col or uses_dept_emp_only or has_syntax_errors:
        if asks_female_rank and not any(k in q_low for k in ["nam và nữ", "nam nữ"]):
            return """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY FemaleManagers DESC, d.dept_name ASC"""
        elif asks_male_rank and not any(k in q_low for k in ["nam và nữ", "nam nữ"]):
            return """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY MaleManagers DESC, d.dept_name ASC"""
        else:
            return """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY d.dept_name ASC"""

    return sql


def auto_fix_gender_ratio_query(sql: str, user_query: str) -> str:
    """Tự động phát hiện và sửa lỗi thiếu tỷ lệ Nam khi câu hỏi yêu cầu tỷ lệ Nam và Nữ trong ban quản lý, phòng ban hoặc toàn công ty."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    sql_low = sql.lower()

    # Guard: Tuyệt đối không can thiệp nếu là câu hỏi về lương / thu nhập / chênh lệch / thăng chức / thời gian gần đây theo giới tính
    if any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "chênh lệch", "gap", "pay gap", "thăng chức", "đổi chức danh", "chuyển chức danh", "nhiều chức danh", "gần nhất", "5 năm", "gần đây"]):
        return sql

    asks_both_genders = any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "tỷ lệ nam", "tỉ lệ nam", "tỉ lệ nam nữ", "tỷ lệ nam nữ"])

    if not asks_both_genders:
        return sql

    is_dept_manager = any(k in q_low for k in ["ban quản lý", "dept_manager", "manager", "quản lý", "quản lí", "trưởng phòng"])
    if is_dept_manager:
        uses_cte = bool(re.search(r"\bWITH\b", sql, re.IGNORECASE))
        has_female = bool(re.search(r"\b(PercentageFemale|FemalePct|female)\b", sql, re.IGNORECASE))
        has_male = bool(re.search(r"\b(PercentageMale|MalePct|male)\b", sql, re.IGNORECASE))
        missing_emp = not bool(re.search(r"\bemployees\b", sql, re.IGNORECASE))
        if uses_cte or missing_emp or not (has_female and has_male):
            return """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY d.dept_name"""

    is_dept_employees = any(k in q_low for k in ["từng phòng ban", "các phòng ban", "phòng ban"])
    if is_dept_employees and not is_dept_manager:
        uses_cte = bool(re.search(r"\bWITH\b", sql, re.IGNORECASE))
        has_female_pct = bool(re.search(r"\b(PercentageFemale|FemalePct)\b", sql, re.IGNORECASE))
        has_male_pct = bool(re.search(r"\b(PercentageMale|MalePct)\b", sql, re.IGNORECASE))
        has_female_count = bool(re.search(r"\b(FemaleEmployees|FemaleCount|female_emp)\b", sql, re.IGNORECASE))
        has_male_count = bool(re.search(r"\b(MaleEmployees|MaleCount|male_emp)\b", sql, re.IGNORECASE))
        missing_counts_or_pcts = not (has_female_pct and has_male_pct and has_female_count and has_male_count)
        if uses_cte or missing_counts_or_pcts:
            return """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleEmployees,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleEmployees,
    COUNT(*) AS TotalEmployees,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_emp de
JOIN employees e ON de.emp_no = e.emp_no
JOIN departments d ON de.dept_no = d.dept_no
WHERE de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY TotalEmployees DESC"""

    is_company = any(k in q_low for k in ["công ty", "toàn công ty", "company", "toàn bộ", "từng giới tính", "theo giới tính", "tổng số", "tổng"]) or "employees" in sql_low
    if is_company or any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "cơ cấu", "đóng góp"]):
        has_first_name_leak = any(k in sql_low for k in ["first_name", "fullname", "last_name"])
        has_female = bool(re.search(r"\b(PercentageFemale|FemalePct|female)\b", sql, re.IGNORECASE))
        has_male = bool(re.search(r"\b(PercentageMale|MalePct|male)\b", sql, re.IGNORECASE))
        has_percentage = bool(re.search(r"\b(percentage|percent|pct|tỷ lệ|tỉ lệ)\b", sql, re.IGNORECASE))
        if has_first_name_leak or (not (has_female and has_male) and not has_percentage):
            return """SELECT 
    gender AS Gender,
    COUNT(*) AS EmployeeCount,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees
GROUP BY gender
ORDER BY EmployeeCount DESC"""

    return sql

