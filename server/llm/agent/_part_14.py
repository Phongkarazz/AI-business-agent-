from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_salary_spread_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn mức chênh lệch lương giữa người cao nhất và thấp nhất theo chức danh hoặc phòng ban.
    Đảm bảo:
    - Nếu hỏi chức danh / phòng ban lớn nhất -> LIMIT 1 (DESC)
    - Nếu hỏi chức danh / phòng ban nhỏ nhất -> LIMIT 1 (ASC)
    - Nếu hỏi cả lớn nhất và nhỏ nhất -> CTE xuất đúng 2 thực thể cực trị
    - Nếu hỏi chung/so sánh -> ORDER BY SalarySpread DESC
    - Tuyệt đối loại bỏ lỗi tính AVG(salary) thay vì MAX - MIN.
    - Tuyệt đối loại bỏ lỗi xuất hàng nghìn dòng nhân viên cá nhân kèm thâm niên/HireDate.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi so sánh giữa 2 phòng ban cụ thể (VD: Sales vs Development)
    known_depts = ["sales", "development", "research", "marketing", "finance", "production", "customer service", "quality management", "human resources"]
    depts_mentioned = [d for d in known_depts if d in q_low]
    if len(depts_mentioned) >= 2 or (any(k in q_low for k in ["giữa phòng ban", "giữa 2 phòng", "giữa hai phòng"]) and any(k in q_low for k in ["sales", "development", "marketing"])):
        return sql

    # Guard: Tuyệt đối không can thiệp nếu là bài toán so sánh nhóm nhân viên kỳ cựu vs mới vào, hoặc thăng chức quản lý gần đây
    if any(k in q_low for k in ["kỳ cựu", "mới vào", "thâm niên >", "thâm niên <", "vào làm trên", "dưới 2 năm", "5 năm gần nhất", "bổ nhiệm quản lý"]):
        return sql

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi yêu cầu độ lệch chuẩn (STDDEV) hoặc phân tán lương
    if any(k in q_low for k in ["chuẩn", "stddev", "standard deviation", "std(", "độ phân tán", "mức lương phân tán"]):
        return sql

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi hỏi về tỷ lệ ép lương / nén lương (đã được auto_fix_salary_compression_query xử lý)
    if any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "pay compression", "tỷ lệ ép", "tỉ lệ ép", "tỷ lệ nén", "tỉ lệ nén"]):
        return sql

    is_salary_spread = (
        any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "difference", "disparity"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary", "income"])
        and (
            any(k in q_low for k in ["phòng ban", "phòng", "department", "các phòng", "đơn vị"])
            or any(k in q_low for k in ["chức danh", "title", "vị trí"])
            or any(k in q_low for k in ["nhóm", "các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "giữa nhóm", "nhóm lương", "tier", "phân khúc"])
            or ("cao nhất" in q_low and "thấp nhất" in q_low)
        )
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "gender", "kỹ thuật", "tech", "chuẩn", "stddev", "standard deviation", "std("])
    )
    if not is_salary_spread:
        return sql

    is_title = any(k in q_low for k in ["chức danh", "title", "vị trí"]) and not any(k in q_low for k in ["phòng ban", "department", "các phòng", "mỗi phòng"])

    pattern = r"(?:giữa|between)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:cao nhất|thấp nhất|highest|lowest)\s+(?:và|and)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:thấp nhất|cao nhất|lowest|highest)"
    cleaned = re.sub(pattern, "", q_low)
    has_largest = any(k in cleaned for k in ["lớn nhất", "cao nhất", "nhiều nhất", "largest", "highest", "most", "rộng nhất", "dẫn đầu"])
    has_smallest = any(k in cleaned for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "smallest", "lowest", "least", "hẹp nhất"])
    is_all_or_comparison = (
        any(k in cleaned for k in ["từng phòng", "các phòng", "từng chức danh", "các chức danh", "mỗi chức danh", "tất cả", "toàn bộ", "so sánh", "danh sách", "bảng", "mỗi phòng", "all", "each", "compare", "giữa các nhóm", "giữa nhóm", "nhóm cao nhất và nhóm thấp nhất"])
        or not (has_largest or has_smallest)
    )
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else None

    lowered_sql = (sql or "").lower()
    has_spread_calc = ("salaryspread" in lowered_sql or "salary_spread" in lowered_sql or 
                       ("max(s.salary) - min(s.salary)" in lowered_sql) or 
                       ("max(salary) - min(salary)" in lowered_sql))
    has_group = "group by" in lowered_sql and (("t.title" in lowered_sql or "title" in lowered_sql) if is_title else ("dept_name" in lowered_sql or "dept_no" in lowered_sql))
    has_individual_leak = any(k in lowered_sql for k in ["fullname", "first_name", "last_name", "hire_date", "datediff", "yearsofservice", "years_of_service"])
    has_current_filter = "to_date = '9999-01-01'" in lowered_sql or "to_date='9999-01-01'" in lowered_sql
    has_wrong_avg = "avg(" in lowered_sql and not has_spread_calc

    is_broken = (not has_spread_calc or not has_group or has_individual_leak or not has_current_filter or has_wrong_avg or not sql)

    if is_title:
        if req_limit:
            return f"""SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC
LIMIT {req_limit};""".strip()

        elif has_largest and has_smallest and not ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low):
            return """WITH TitleSalarySpread AS (
    SELECT 
        t.title AS Title,
        ROUND(AVG(s.salary), 2) AS AvgSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
    FROM titles t
    JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    WHERE t.to_date = '9999-01-01'
    GROUP BY t.title
)
SELECT 
    Title, 
    AvgSalary,
    MaxSalary, 
    MinSalary, 
    SalarySpread
FROM TitleSalarySpread
WHERE SalarySpread = (SELECT MAX(SalarySpread) FROM TitleSalarySpread)
   OR SalarySpread = (SELECT MIN(SalarySpread) FROM TitleSalarySpread)
ORDER BY SalarySpread DESC;""".strip()

        elif has_smallest and not is_all_or_comparison:
            return """SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread ASC
LIMIT 1;""".strip()

        elif has_largest and not is_all_or_comparison:
            return """SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC
LIMIT 1;""".strip()

        else:
            if is_broken:
                return """SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC;""".strip()
            return sql

    # Department
    if req_limit:
        return f"""SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread DESC
LIMIT {req_limit};""".strip()

    elif has_largest and has_smallest and not ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low):
        return """WITH DeptSalarySpread AS (
    SELECT 
        d.dept_name AS Department,
        ROUND(AVG(s.salary), 2) AS AvgSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department, 
    AvgSalary,
    MaxSalary, 
    MinSalary, 
    SalarySpread
FROM DeptSalarySpread
WHERE SalarySpread = (SELECT MAX(SalarySpread) FROM DeptSalarySpread)
   OR SalarySpread = (SELECT MIN(SalarySpread) FROM DeptSalarySpread)
ORDER BY SalarySpread DESC;""".strip()

    elif has_smallest and not is_all_or_comparison:
        return """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread ASC
LIMIT 1;""".strip()

    elif has_largest and not is_all_or_comparison:
        return """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread DESC
LIMIT 1;""".strip()

    else:
        if is_broken:
            return """WITH DeptSalaryStats AS (
    SELECT 
        d.dept_name AS Department,
        ROUND(AVG(s.salary), 2) AS AvgSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
        COUNT(DISTINCT de.emp_no) AS Headcount
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department,
    AvgSalary,
    MaxSalary,
    MinSalary,
    SalarySpread,
    ROUND((MaxSalary - MinSalary) * 100.0 / MinSalary, 2) AS SpreadRatioPct,
    Headcount
FROM DeptSalaryStats
ORDER BY SalarySpread DESC;""".strip()
        return sql


def _is_crm_tickets_intent(user_query: str = "", sql: str = "") -> bool:
    """Return True when the query or SQL targets CRM support tickets (`crm_tickets`) rather than Chocolates sales/people/products."""
    q_low = (user_query or "").lower()
    sql_low = (sql or "").lower()
    crm_query_kws = [
        "ticket", "crm_tickets", "phiếu hỗ trợ", "kênh hỗ trợ", "độ ưu tiên",
        "phản hồi đầu tiên", "thời gian phản hồi", "thời gian xử lý", "xử lý hoàn tất",
        "firstreply", "fullresolve", "customertype", "loại khách hàng",
        "khách hàng mua lặp lại", "từng gửi ticket",
    ]
    if any(k in q_low for k in crm_query_kws):
        return True
    if "crm_tickets" in sql_low:
        return True
    return False

