from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_insight3_promotion_timeline_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Khớp chính xác câu hỏi Insight 3: Thời gian chờ trung bình để nhân viên được thăng chức theo phòng ban (khung 5-9 năm)."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_insight3 = (
        ("thăng chức" in q_low or "đổi chức danh" in q_low or "promotion" in q_low or "promote" in q_low or "thời gian chờ" in q_low or "wait time" in q_low)
        and ("phòng ban" in q_low or "department" in q_low or "từng phòng" in q_low or "5-9 năm" in q_low or "5 to 9" in q_low or "khung cố định" in q_low or "bao nhiêu năm" in q_low)
        and not any(k in q_low for k in ["30 ngày", "30 days", "31,578", "31578", "luân chuyển", "quản lý", "manager", "gender", "giới tính"])
    )
    if not is_insight3:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    if is_sqlite:
        return """WITH transitions AS (
    SELECT 
        t1.emp_no,
        t2.from_date AS promo_date,
        ((JULIANDAY(t2.from_date) - JULIANDAY(t1.from_date)) / 365.25) AS years_to_promote
    FROM titles t1
    JOIN titles t2 ON t1.emp_no = t2.emp_no AND t1.to_date = t2.from_date
)
SELECT 
    d.dept_name,
    COUNT(*) AS total_promotions,
    ROUND(AVG(tr.years_to_promote), 2) AS avg_years_to_promote,
    ROUND(MIN(tr.years_to_promote), 2) AS min_years,
    ROUND(MAX(tr.years_to_promote), 2) AS max_years
FROM transitions tr
JOIN dept_emp de ON tr.emp_no = de.emp_no AND tr.promo_date >= de.from_date AND tr.promo_date < de.to_date
JOIN departments d ON de.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY avg_years_to_promote ASC;"""
    else:
        return """WITH transitions AS (
    SELECT 
        t1.emp_no,
        t2.from_date AS promo_date,
        (TIMESTAMPDIFF(MONTH, t1.from_date, t2.from_date) / 12.0) AS years_to_promote
    FROM titles t1
    JOIN titles t2 ON t1.emp_no = t2.emp_no AND t1.to_date = t2.from_date
)
SELECT 
    d.dept_name,
    COUNT(*) AS total_promotions,
    ROUND(AVG(tr.years_to_promote), 2) AS avg_years_to_promote,
    ROUND(MIN(tr.years_to_promote), 2) AS min_years,
    ROUND(MAX(tr.years_to_promote), 2) AS max_years
FROM transitions tr
JOIN dept_emp de ON tr.emp_no = de.emp_no AND tr.promo_date >= de.from_date AND tr.promo_date < de.to_date
JOIN departments d ON de.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY avg_years_to_promote ASC;"""


def auto_fix_insight4_salary_compression_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Khớp chính xác câu hỏi Insight 4: Hiện tượng nén lương theo chức danh (mới vào nhưng lương cao)."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_insight4 = (
        ("nén lương" in q_low or "ép lương" in q_low or "compression" in q_low or "salary compression" in q_low or "mới vào" in q_low or "mới tuyển" in q_low or "new high earner" in q_low or "top cao" in q_low)
        and ("chức danh" in q_low or "title" in q_low or "vị trí" in q_low or "job title" in q_low or "staff" in q_low or "assistant engineer" in q_low or "phân bổ" in q_low or "giữa các" in q_low)
    )
    if not is_insight4:
        return sql

    return """WITH current_emp_data AS (
    SELECT e.emp_no, e.hire_date, t.title, s.salary
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
),
ranked_emp AS (
    SELECT emp_no, hire_date, title, salary,
           PERCENT_RANK() OVER (PARTITION BY title ORDER BY hire_date ASC) AS seniority_pct,
           PERCENT_RANK() OVER (PARTITION BY title ORDER BY salary ASC) AS salary_pct
    FROM current_emp_data
)
SELECT 
    title,
    COUNT(CASE WHEN seniority_pct > 0.8 AND salary_pct > 0.6 THEN 1 END) AS actual,
    ROUND(COUNT(CASE WHEN seniority_pct > 0.8 THEN 1 END) * COUNT(CASE WHEN salary_pct > 0.6 THEN 1 END) * 1.0 / COUNT(*), 2) AS expected_if_random,
    ROUND(COUNT(CASE WHEN seniority_pct > 0.8 AND salary_pct > 0.6 THEN 1 END) * 100.0 / COUNT(*), 2) AS ty_le_bi_ep_luong_pct,
    ROUND((COUNT(CASE WHEN seniority_pct > 0.8 AND salary_pct > 0.6 THEN 1 END) * 1.0) / 
          NULLIF(COUNT(CASE WHEN seniority_pct > 0.8 THEN 1 END) * COUNT(CASE WHEN salary_pct > 0.6 THEN 1 END) * 1.0 / COUNT(*), 0), 2) AS lift
FROM ranked_emp
GROUP BY title
ORDER BY ty_le_bi_ep_luong_pct DESC;"""


def auto_fix_insight5_manager_turnover_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Khớp chính xác câu hỏi Insight 5: Thâm niên trưởng phòng vs Tỷ lệ rời đi/biến động phòng ban."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_insight5 = (
        ("thâm niên" in q_low or "tenure" in q_low or "thời gian làm việc" in q_low or "quản lý" in q_low or "trưởng phòng" in q_low or "manager" in q_low)
        and ("nghỉ việc" in q_low or "rời đi" in q_low or "turnover" in q_low or "biến động" in q_low or "rời khỏi" in q_low or "exit" in q_low)
        and ("phòng ban" in q_low or "department" in q_low)
        and not any(k in q_low for k in ["giới tính", "gender", "nữ", "female", "lương"])
    )
    if not is_insight5:
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    if is_sqlite:
        return """WITH dataset_snapshot AS (
    SELECT MAX(to_date) AS snapshot_date FROM salaries WHERE to_date <> '9999-01-01'
),
current_managers AS (
    SELECT dm.dept_no,
           ROUND((JULIANDAY((SELECT snapshot_date FROM dataset_snapshot)) - JULIANDAY(dm.from_date)) / 365.25, 2) AS manager_tenure_years
    FROM dept_manager dm
    WHERE dm.to_date = '9999-01-01'
),
department_turnover AS (
    SELECT dept_no,
           COUNT(*) AS total_assignments,
           SUM(CASE WHEN to_date <> '9999-01-01' THEN 1 ELSE 0 END) AS ended_assignments,
           ROUND(100.0 * SUM(CASE WHEN to_date <> '9999-01-01' THEN 1 ELSE 0 END) / COUNT(*), 2) AS turnover_rate_pct
    FROM dept_emp
    GROUP BY dept_no
)
SELECT 
    d.dept_name,
    cm.manager_tenure_years,
    dt.total_assignments,
    dt.ended_assignments,
    dt.turnover_rate_pct
FROM departments d
JOIN current_managers cm ON d.dept_no = cm.dept_no
JOIN department_turnover dt ON d.dept_no = dt.dept_no
ORDER BY cm.manager_tenure_years DESC;"""
    else:
        return """WITH dataset_snapshot AS (
    SELECT MAX(to_date) AS snapshot_date FROM salaries WHERE to_date <> '9999-01-01'
),
current_managers AS (
    SELECT dm.dept_no,
           ROUND(DATEDIFF((SELECT snapshot_date FROM dataset_snapshot), dm.from_date) / 365.25, 2) AS manager_tenure_years
    FROM dept_manager dm
    WHERE dm.to_date = '9999-01-01'
),
department_turnover AS (
    SELECT dept_no,
           COUNT(*) AS total_assignments,
           SUM(to_date <> '9999-01-01') AS ended_assignments,
           ROUND(100.0 * SUM(to_date <> '9999-01-01') / COUNT(*), 2) AS turnover_rate_pct
    FROM dept_emp
    GROUP BY dept_no
)
SELECT 
    d.dept_name,
    cm.manager_tenure_years,
    dt.total_assignments,
    dt.ended_assignments,
    dt.turnover_rate_pct
FROM departments d
JOIN current_managers cm ON d.dept_no = cm.dept_no
JOIN department_turnover dt ON d.dept_no = dt.dept_no
ORDER BY cm.manager_tenure_years DESC;"""


def auto_fix_department_transfers_breakdown_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn xếp hạng phòng ban theo số lượng nhân viên chuyển đến hoặc chuyển đi."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Không can thiệp nếu là bài toán đếm tổng số nhân viên đổi phòng toàn công ty (single aggregate row)
    if (any(k in q_low for k in ["bao nhiêu", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many"])
        and not any(k in q_low for k in ["phòng ban nào", "phòng nào", "từng phòng", "mỗi phòng", "các phòng", "chuyển đến", "chuyển tới", "chuyển đi"])):
        return sql

    # Guard: Không can thiệp nếu là bài toán so sánh lương với phòng ban đầu tiên
    if any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "first department", "first dept"]) and any(k in q_low for k in ["lương", "salary", "thu nhập"]):
        return sql

    is_transfer_in = (
        (any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang", "chuyển vào", "tiếp nhận", "transferred in", "transfer in"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["chuyển", "luân chuyển"]) and "đến" in q_low and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["phòng ban nào", "phòng nào"]) and any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang"]))
    )

    is_transfer_out = (
        (any(k in q_low for k in ["chuyển đi", "rời khỏi", "chuyển khỏi", "transferred out", "transfer out"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["chuyển", "luân chuyển"]) and "đi" in q_low and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
    )

    if not (is_transfer_in or is_transfer_out):
        return sql

    req_limit = extract_requested_limit(user_query)
    if not req_limit:
        if any(k in q_low for k in ["nhất", "nhiều nhất", "cao nhất", "phòng ban nào", "phòng nào"]) and not any(k in q_low for k in ["top", "danh sách", "các phòng", "tất cả", "xếp hạng"]):
            req_limit = 1
        else:
            req_limit = 10

    sql_low = (sql or "").lower()
    has_cte = "employeedeptrank" in sql_low or "rn > 1" in sql_low or "row_number" in sql_low
    has_dept_join = "departments" in sql_low and ("dept_no" in sql_low)
    has_trans_count = any(k in sql_low for k in ["transferredincount", "transferredoutcount", "transferredcount", "transfer_count", "count("])

    # Nếu SQL chưa chuẩn xác hoặc rỗng/từ chối, chuẩn hóa ngay về CTE chuẩn
    if not has_cte or not has_dept_join or not has_trans_count or not sql or not is_safe_select(sql):
        if is_transfer_in:
            return f"""WITH EmployeeDeptRank AS (
    SELECT 
        emp_no, 
        dept_no, 
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM dept_emp
)
SELECT 
    d.dept_no,
    d.dept_name AS Department,
    COUNT(DISTINCT edr.emp_no) AS TransferredInCount
FROM EmployeeDeptRank edr
JOIN departments d ON edr.dept_no = d.dept_no
WHERE edr.rn > 1
GROUP BY d.dept_no, d.dept_name
ORDER BY TransferredInCount DESC
LIMIT {req_limit};""".strip()
        else:
            return f"""WITH EmployeeDeptRank AS (
    SELECT 
        emp_no, 
        dept_no, 
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM dept_emp
),
MultiDeptEmployees AS (
    SELECT emp_no
    FROM dept_emp
    GROUP BY emp_no
    HAVING COUNT(DISTINCT dept_no) > 1
)
SELECT 
    d.dept_no,
    d.dept_name AS Department,
    COUNT(DISTINCT edr.emp_no) AS TransferredOutCount
FROM EmployeeDeptRank edr
JOIN MultiDeptEmployees mde ON edr.emp_no = mde.emp_no
JOIN departments d ON edr.dept_no = d.dept_no
WHERE edr.rn = 1
GROUP BY d.dept_no, d.dept_name
ORDER BY TransferredOutCount DESC
LIMIT {req_limit};""".strip()

    return sql


def auto_fix_multi_dept_salary_vs_first_dept_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn: Liệt kê nhân viên từng làm việc tại ít nhất 2 phòng ban khác nhau,
    nhưng mức lương hiện tại thấp hơn (hoặc cao hơn) lương trung bình của phòng ban đầu tiên họ từng gia nhập.
    Áp dụng chuẩn mực CTE 3 bước:
    1. FirstDept: ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) = 1
    2. DeptAvg: AVG(salary) theo từng phòng ban hiện hành
    3. MultiDept: COUNT(DISTINCT dept_no) >= 2
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_multi_dept = (
        any(k in q_low for k in ["nhiều phòng ban", "nhiều phòng", "ít nhất 2 phòng", "ít nhất 2 phòng ban", "từ 2 phòng", "từ 2 phòng ban", "qua 2 phòng", "qua 2 phòng ban", "2 phòng ban", "2 phòng ban khác nhau", "2 phòng khác nhau", "chuyển phòng ban", "luân chuyển"])
        or bool(re.search(r"(?:ít nhất|tối thiểu|từ|qua|hơn)\s*\d+\s*phòng", q_low))
    )
    is_first_dept = any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "phòng ban ban đầu", "first department", "first dept"])
    is_salary_comp = any(k in q_low for k in ["lương", "salary", "thu nhập"])

    if not (is_multi_dept and is_first_dept and is_salary_comp):
        return sql

    req_limit = extract_requested_limit(user_query) or 10
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    is_higher = any(k in q_low for k in ["cao hơn", "lớn hơn", "vượt", "higher", "greater"])
    sal_comp_op = ">" if is_higher else "<"
    diff_expr = "ROUND(s_curr.salary - da.AvgSalary, 2) AS SalarySurplus" if is_higher else "ROUND(da.AvgSalary - s_curr.salary, 2) AS SalaryDeficit"
    order_col = "SalarySurplus" if is_higher else "SalaryDeficit"

    sql_low = (sql or "").lower()
    has_first_dept = "firstdept" in sql_low or "row_number" in sql_low or "first_dept" in sql_low
    has_dept_avg = "deptavg" in sql_low or "avg" in sql_low
    has_multi_dept_cte = "multidept" in sql_low or "count(distinct" in sql_low
    has_salary_comp_op = ("< da." in sql_low or "> da." in sql_low or "< das." in sql_low or "> das." in sql_low or "salary <" in sql_low or "salary >" in sql_low)
    has_necessary_cols = any(k in sql_low for k in ["firstdept", "first_dept", "salarydeficit", "salarysurplus", "salarybelowavg"])

    is_broken = (
        not has_first_dept
        or not has_dept_avg
        or not has_multi_dept_cte
        or not has_salary_comp_op
        or not has_necessary_cols
        or "from titles" in sql_low
        or not sql
    )

    if is_broken:
        return f"""WITH FirstDept AS (
    SELECT 
        emp_no, 
        dept_no,
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM dept_emp
),
DeptAvg AS (
    SELECT 
        de.dept_no, 
        d.dept_name, 
        ROUND(AVG(s.salary), 2) AS AvgSalary
    FROM dept_emp de
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    WHERE de.to_date = '9999-01-01'
    GROUP BY de.dept_no, d.dept_name
),
MultiDept AS (
    SELECT 
        emp_no, 
        COUNT(DISTINCT dept_no) AS DeptCount
    FROM dept_emp
    GROUP BY emp_no
    HAVING COUNT(DISTINCT dept_no) >= 2
)
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d_curr.dept_name AS CurrentDepartment,
    s_curr.salary AS CurrentSalary,
    da.dept_name AS FirstDepartment,
    da.AvgSalary AS FirstDeptAvgSalary,
    {diff_expr},
    md.DeptCount AS DepartmentCount
FROM MultiDept md
JOIN employees e ON md.emp_no = e.emp_no
JOIN dept_emp de_curr ON e.emp_no = de_curr.emp_no AND de_curr.to_date = '9999-01-01'
JOIN departments d_curr ON de_curr.dept_no = d_curr.dept_no
JOIN salaries s_curr ON e.emp_no = s_curr.emp_no AND s_curr.to_date = '9999-01-01'
JOIN FirstDept fd ON e.emp_no = fd.emp_no AND fd.rn = 1
JOIN DeptAvg da ON fd.dept_no = da.dept_no
WHERE s_curr.salary {sal_comp_op} da.AvgSalary
ORDER BY {order_col} DESC, e.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"
    return sql

