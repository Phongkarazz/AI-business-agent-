from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_title_assignments_query(sql: str, user_query: str) -> str:
    """Tự động phát hiện và khắc phục lỗi mô hình AI truy vấn sai sang bảng salaries hoặc nhầm sang tổng số nhân viên khi người dùng hỏi về số lượng nhân viên bổ nhiệm chức danh mới qua từng năm."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Tuyệt đối không can thiệp nếu là câu hỏi tìm cá nhân nhân viên, manager/trưởng phòng hoặc lọc ngày cụ thể
    if any(k in q_low for k in ["manager", "trưởng phòng", "quản lý", "sau ngày", "sau năm", "tìm", "danh sách", "nhân viên nào", "ai", "liệt kê", "từng giới tính", "nam và nữ"]):
        return sql

    is_annual_trend = any(k in q_low for k in ["qua từng năm", "qua các năm", "theo năm", "hàng năm", "từng năm", "xu hướng", "mỗi năm"])
    is_title_assignment = (
        (any(k in q_low for k in ["bổ nhiệm", "chức danh mới", "bổ nhiệm mới", "nhận chức"]) and is_annual_trend)
        or (any(k in q_low for k in ["chức danh", "title", "vị trí"]) and is_annual_trend)
    )
    if not is_title_assignment:
        return sql

    lowered_sql = (sql or "").lower()
    is_off_topic = "salaries" in lowered_sql or "salary" in lowered_sql or "raisecount" in lowered_sql or not re.search(r"GROUP\s+BY\s+.*(?:YEAR|from_date)", sql or "", re.IGNORECASE)

    if is_off_topic or "titles" not in lowered_sql:
        return """SELECT 
    YEAR(t.from_date) AS Year,
    COUNT(DISTINCT t.emp_no) AS NewTitleAppointments
FROM titles t
GROUP BY YEAR(t.from_date)
ORDER BY Year ASC""".strip()

    # Đảm bảo cột đếm là NewTitleAppointments (thay vì TotalEmployees gây hiểu nhầm sang tổng số nhân viên)
    sql = re.sub(r"COUNT\s*\([^)]*\)\s+AS\s+TotalEmployees\b", "COUNT(DISTINCT t.emp_no) AS NewTitleAppointments", sql, flags=re.IGNORECASE)
    sql = re.sub(r"COUNT\s*\([^)]*\)\s+AS\s+total_employees\b", "COUNT(DISTINCT t.emp_no) AS NewTitleAppointments", sql, flags=re.IGNORECASE)
    sql = re.sub(r"COUNT\s*\([^)]*\)\s+AS\s+`?Tổng\s+Số\s+Nhân\s+Viên`?", "COUNT(DISTINCT t.emp_no) AS NewTitleAppointments", sql, flags=re.IGNORECASE)

    # Đảm bảo bỏ lọc to_date = 9999-01-01 nếu có
    sql = re.sub(r"\s*AND\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]\s*AND", " WHERE", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)", "YEAR(t.from_date)", sql, flags=re.IGNORECASE)

    return sql


def auto_fix_employee_multiple_titles_progression_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi về nhân viên trải qua nhiều chức danh (titles),
    hiển thị chức danh đầu tiên và chức danh hiện tại cùng thời gian bắt đầu.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_multi_title_career = (
        any(k in q_low for k in ["chức danh", "title", "vị trí"])
        and (
            any(k in q_low for k in ["ít nhất", "tối thiểu", "trải qua", "từng giữ", "đổi", "chuyển", "lịch sử", "nhiều chức danh", "lộ trình", "nhiều hơn"])
            or any(k in q_low for k in ["đầu tiên", "hiện tại", "bắt đầu", "gia nhập"])
        )
        and any(k in q_low for k in [
            "ít nhất 3", "ít nhất ba", "tối thiểu 3", ">= 3", ">=3", "3 chức danh", "3 titles", "ba chức danh",
            "nhiều chức danh", "nhiều vị trí", "chức danh khác nhau", "trải qua ít nhất", "lộ trình chức danh",
            "ít nhất 2", "ít nhất hai", "2 chức danh", "ít nhất 4", "4 chức danh"
        ])
    )
    if not is_multi_title_career:
        return sql

    min_count = 3
    match = re.search(r"(?:ít nhất|tối thiểu|>=|>|từ)\s*(\d+)\s*(?:chức danh|title|vị trí)", q_low)
    if match:
        min_count = int(match.group(1))
    elif "ít nhất ba" in q_low or "ba chức danh" in q_low:
        min_count = 3
    elif "ít nhất hai" in q_low or "hai chức danh" in q_low:
        min_count = 2
    elif "ít nhất bốn" in q_low or "bốn chức danh" in q_low:
        min_count = 4

    name_concat = "CONCAT(e.first_name, ' ', e.last_name)" if "sqlite" not in dialect.lower() else "(e.first_name || ' ' || e.last_name)"

    return f"""WITH TitleCounts AS (
    SELECT 
        emp_no,
        COUNT(DISTINCT title) AS TitleCount
    FROM titles
    GROUP BY emp_no
    HAVING COUNT(DISTINCT title) >= {min_count}
),
RankedTitles AS (
    SELECT 
        t.emp_no,
        t.title,
        t.from_date,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date ASC) AS rn_first,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date DESC) AS rn_last
    FROM titles t
    JOIN TitleCounts tc ON t.emp_no = tc.emp_no
)
SELECT 
    e.emp_no,
    {name_concat} AS FullName,
    tc.TitleCount,
    t_first.title AS InitialTitle,
    t_first.from_date AS InitialTitleStartDate,
    t_last.title AS CurrentTitle,
    t_last.from_date AS CurrentTitleStartDate
FROM TitleCounts tc
JOIN employees e ON tc.emp_no = e.emp_no
JOIN RankedTitles t_first ON tc.emp_no = t_first.emp_no AND t_first.rn_first = 1
JOIN RankedTitles t_last ON tc.emp_no = t_last.emp_no AND t_last.rn_last = 1
ORDER BY tc.TitleCount DESC, t_last.from_date DESC
LIMIT 10;"""


def auto_fix_title_headcount_distribution_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tỷ lệ phân bổ nhân sự theo từng chức danh (Senior Staff, Engineer, Staff...).
    Đảm bảo:
    - Lấy đúng bảng titles t với t.to_date = '9999-01-01'
    - Đếm COUNT(t.emp_no) AS EmployeeCount (hoặc TotalEmployees)
    - Tính đúng Percentage = ROUND(COUNT(t.emp_no) * 100.0 / (SELECT COUNT(*) FROM titles WHERE to_date = '9999-01-01'), 2)
    - Tuyệt đối không để xảy ra lỗi tính COUNT(*) / COUNT(*) = 1.00% cho tất cả chức danh!
    """
    if not user_query:
        return sql
    q_low = user_query.lower()
    is_title_dist = (
        any(k in q_low for k in ["chức danh", "title", "job title", "vị trí", "senior staff", "senior engineer", "technique leader", "assistant engineer"])
        and any(k in q_low for k in ["phân bổ", "phân bố", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "cơ cấu", "phần trăm", "%", "nhân sự theo", "nhân viên theo"])
        and not any(k in q_low for k in ["nam", "nữ", "gender", "giới tính", "lương", "salary", "thu nhập", "thâm niên", "bổ nhiệm", "thăng chức", "qua từng năm", "qua các năm", "theo năm", "chênh lệch", "gap", "spread", "lớn nhất", "nhỏ nhất"])
    )
    if not is_title_dist:
        return sql

    return """SELECT 
    t.title AS JobTitle,
    COUNT(t.emp_no) AS EmployeeCount,
    ROUND(COUNT(t.emp_no) * 100.0 / (SELECT COUNT(*) FROM titles WHERE to_date = '9999-01-01'), 2) AS Percentage
FROM titles t
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY EmployeeCount DESC"""


def auto_fix_title_avg_salary_above_company_avg_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi: 'Những chức danh nào có mức lương vượt trên mức trung bình?'
    hoặc các câu hỏi so sánh mức lương trung bình của từng chức danh (Job Title) với mức lương trung bình toàn công ty.
    
    Chuẩn mực nghiệp vụ:
    - Nhóm theo t.title (Chức Danh), lọc hợp đồng hiện tại (t.to_date = '9999-01-01' AND s.to_date = '9999-01-01')
    - Tính TitleAvgSalary = ROUND(AVG(s.salary), 2)
    - Tính CompanyAvgSalary = (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01')
    - Tính SalarySurplus = ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2)
    - Đếm Headcount = COUNT(DISTINCT t.emp_no)
    - Mệnh đề HAVING AVG(s.salary) > (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')
    - Sắp xếp: ORDER BY TitleAvgSalary DESC
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Nhận diện câu hỏi về chức danh có mức lương vượt/cao hơn/thấp hơn mức trung bình
    is_title_query = any(k in q_low for k in ["chức danh", "title", "job title", "vị trí"])
    is_salary_query = any(k in q_low for k in ["lương", "salary", "thu nhập", "mức lương"])
    is_above_avg = (
        any(k in q_low for k in ["vượt", "trên", "cao hơn", "thấp hơn", "dưới", "above", "higher", "below", "lower"])
        and any(k in q_low for k in ["mức trung bình", "trung bình", "bình quân", "avg", "average"])
    )
    
    # Guard: Không can thiệp nếu là câu hỏi tìm cá nhân nhân viên cụ thể (có "ai", "nhân viên nào", "danh sách nhân viên")
    is_individual_emp = any(k in q_low for k in ["nhân viên nào", "ai", "danh sách nhân viên", "những nhân viên", "cá nhân", "emp_no", "họ và tên"])
    if is_individual_emp:
        return sql

    matches = (is_title_query and is_salary_query and is_above_avg) or (
        is_title_query and any(k in q_low for k in ["vượt mức trung bình", "trên mức trung bình", "cao hơn mức trung bình", "vượt trung bình"])
    )
    if not matches:
        return sql

    is_below = any(k in q_low for k in ["thấp hơn", "dưới", "below", "lower"])
    op = "<" if is_below else ">"
    diff_col = "SalaryDeficit" if is_below else "SalarySurplus"
    diff_calc = (
        "ROUND((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary), 2)"
        if is_below else
        "ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2)"
    )
    diff_pct_calc = (
        "ROUND(((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary)) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2)"
        if is_below else
        "ROUND((AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2)"
    )

    return f"""SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS TitleAvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    {diff_calc} AS {diff_col},
    {diff_pct_calc} AS SurplusPct,
    COUNT(DISTINCT t.emp_no) AS Headcount
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
HAVING AVG(s.salary) {op} (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')
ORDER BY TitleAvgSalary DESC;""".strip()


def auto_fix_department_salary_deficit_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi phòng ban có mức thâm hụt lương (hoặc thặng dư lương) so với trung bình công ty."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    
    is_dept = any(k in q_low for k in ["phòng ban", "phòng", "department", "đơn vị"])
    is_deficit = any(k in q_low for k in ["thâm hụt", "deficit", "thấp hơn trung bình", "thấp hơn mức trung bình", "hụt lương", "thiệt thòi"])
    is_surplus = any(k in q_low for k in ["thặng dư", "surplus", "vượt trung bình", "vượt mức trung bình", "cao hơn trung bình", "cao hơn mức trung bình"])
    
    if not (is_dept and (is_deficit or is_surplus)):
        return sql
        
    is_single_dept = any(k in q_low for k in ["phòng ban nào", "phòng nào", "đơn vị nào", "nơi nào", "lớn nhất", "cao nhất", "nhiều nhất"]) and not any(k in q_low for k in ["top", "danh sách", "các phòng", "tất cả", "từng phòng", "mỗi phòng", "toàn bộ", "bảng"])
    
    req_n = extract_requested_limit(user_query)
    limit_clause = f"LIMIT {req_n}" if req_n else ("LIMIT 1" if is_single_dept else "")
    
    sql_low = (sql or "").lower()
    # Kiểm tra xem SQL hiện tại có bị lỗi ORDER BY AvgSalary DESC hoặc thiếu cột thâm hụt/thặng dư không
    has_wrong_order = is_deficit and ("order by avgsalary desc" in sql_low or "order by `avgsalary` desc" in sql_low or "order by differencefromcompanyaverage desc" in sql_low)
    lacks_dept = "departments" not in sql_low or "dept_emp" not in sql_low
    lacks_deficit_col = is_deficit and "salarydeficit" not in sql_low and "differencefromcompanyaverage" not in sql_low
    
    if has_wrong_order or lacks_dept or lacks_deficit_col or not sql:
        if is_deficit:
            return f"""SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary), 2) AS SalaryDeficit,
    ROUND(((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary)) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS DeficitPercentage,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY SalaryDeficit DESC
{limit_clause};""".strip()
        else:
            return f"""SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SalarySurplus,
    ROUND((AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SurplusPercentage,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY SalarySurplus DESC
{limit_clause};""".strip()

    return sql


def auto_fix_company_hiring_trend_query(sql: str, user_query: str) -> str:
    """Tự động sửa câu hỏi thống kê số lượng nhân viên tuyển dụng theo từng năm từ trước đến nay."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()

    # Guard tuyệt đối: Không can thiệp nếu là câu hỏi tìm cá nhân nhân viên, manager, thăng chức, phòng ban, lương, chức danh...
    if any(k in q_low for k in [
        "manager", "trưởng phòng", "quản lý", "quản lí", "thăng chức", "bổ nhiệm", "đổi chức danh", "lên chức", "xuất sắc",
        "nhân viên nào", "những nhân viên", "danh sách", "liệt kê", "ai là", "ai", "họ và tên", "cá nhân",
        "sau năm", "sau ngày", "từ năm", "từ ngày", "lương", "salary", "thu nhập", "kỳ cựu", "mới vào",
        "thâm niên", "chức danh", "title", "phòng ban", "phòng", "department", "sales", "development", "marketing"
    ]):
        return sql

    is_company_hiring = (
        any(k in q_low for k in ["tuyển dụng", "tuyển"])
        and any(k in q_low for k in ["từng năm", "qua các năm", "theo từng năm", "theo năm", "hàng năm", "từ trước đến nay", "biến động tuyển dụng", "xu hướng tuyển dụng"])
    )
    if not is_company_hiring:
        return sql

    lowered_sql = sql.lower()
    if "hire_date" not in lowered_sql or not re.search(r"GROUP\s+BY\s+.*YEAR", sql, re.IGNORECASE):
        return """SELECT 
    YEAR(hire_date) AS HireYear, 
    COUNT(*) AS TotalHires
FROM employees
GROUP BY HireYear
ORDER BY HireYear ASC"""

    return sql


def auto_fix_longest_managers_query(sql: str, user_query: str) -> str:
    """Tự động sửa truy vấn ai từng giữ chức vụ Manager lâu nhất trong lịch sử công ty."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_longest_mgr = (
        any(k in q_low for k in ["manager", "trưởng phòng", "quản lý"])
        and any(k in q_low for k in ["lâu nhất", "dài nhất", "thâm niên nhất"])
        and any(k in q_low for k in ["lịch sử", "từng giữ", "từng làm", "trước đến nay"])
        and not any(k in q_low for k in ["biến động", "quỹ lương", "nhóm lương", "thay đổi phòng", "đổi phòng"])
    )
    if not is_longest_mgr:
        return sql

    lowered_sql = sql.lower()
    if "dept_manager" not in lowered_sql or "datediff" not in lowered_sql or "to_date = '9999-01-01'" in lowered_sql:
        top_n = extract_requested_limit(user_query) or 10
        return f"""SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS ManagerName,
    d.dept_name AS Department,
    dm.from_date AS StartDate,
    dm.to_date AS EndDate,
    ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), dm.from_date) / 365.25, 1) AS YearsAsManager
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
ORDER BY YearsAsManager DESC
LIMIT {top_n}"""

    return sql

