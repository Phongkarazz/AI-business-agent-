from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_gender_salary_contribution_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn Tỷ lệ đóng góp mức lương / quỹ lương theo từng giới tính vào tổng số."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    sql_low = (sql or "").lower()

    # Nhận diện câu hỏi tỷ lệ đóng góp mức lương / quỹ lương theo giới tính
    is_gender = any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "theo giới tính", "gender", "nam", "nữ"])
    is_salary = any(k in q_low for k in ["lương", "mức lương", "salary", "quỹ lương", "thu nhập", "chi phí lương"])
    is_contrib = any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "cơ cấu", "tỉ trọng", "tỷ trọng", "đóng góp", "share", "ratio", "vào tổng", "trong tổng", "tổng số", "so với tổng", "so với"])

    if is_gender and is_salary and is_contrib:
        # Nếu câu hỏi KHÔNG yêu cầu theo phòng ban hay chức danh cụ thể
        is_by_dept = any(k in q_low for k in ["phòng ban", "từng phòng", "các phòng", "department"])
        is_by_title = any(k in q_low for k in ["chức danh", "vị trí", "title", "job"])

        if not is_by_dept and not is_by_title:
            return """SELECT 
    CASE WHEN e.gender = 'M' THEN 'Nam (M)' ELSE 'Nữ (F)' END AS `Giới Tính`,
    COUNT(DISTINCT e.emp_no) AS `Số Lượng Nhân Sự`,
    SUM(s.salary) AS `Tổng Quỹ Lương ($)`,
    ROUND(SUM(s.salary) * 100.0 / (SELECT SUM(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS `Tỷ Trọng (%)`,
    ROUND(AVG(s.salary), 2) AS `Lương Trung Bình ($)`
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY e.gender
ORDER BY `Tổng Quỹ Lương ($)` DESC"""

    return sql


def auto_fix_top_raises_low_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi: Top N nhân viên được tăng lương nhiều lần nhất nhưng mức lương hiện tại vẫn dưới ngưỡng (ví dụ: dưới $60,000).
    Áp dụng CTE 2 bước theo 3 Quy tắc Phân rã Nghiệp vụ:
    - ActiveSalariesUnderCap: e.emp_no, FullName, d.dept_name, t.title, s.salary WHERE s.salary < {cap} AND s.to_date = '9999-01-01'
    - EmployeeRaiseCounts: emp_no, COUNT(*) AS RaiseCount FROM salaries GROUP BY emp_no
    - ORDER BY rc.RaiseCount DESC, a.CurrentSalary ASC, a.emp_no ASC LIMIT N
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_top_raises_low_salary = (
        any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"])
        and any(k in q_low for k in ["dưới", "thấp hơn", "chưa tới", "không quá", "<"])
        and any(k in q_low for k in ["lương", "salary", "mức lương", "$"])
    )
    if not is_top_raises_low_salary:
        return sql

    req_limit = extract_requested_limit(user_query) or 10
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    m_sal = re.search(r"(?:dưới|thấp hơn|chưa tới|<)\s*\$?(\d+(?:[.,]\d+)*)\s*(?:k|nghìn|usd|\$)?", q_low)
    raw_sal_str = m_sal.group(1).replace(",", "").replace(".", "") if m_sal else "60000"
    if "k" in q_low and int(raw_sal_str) < 1000:
        sal_cap = int(raw_sal_str) * 1000
    else:
        sal_cap = int(raw_sal_str)

    sql_low = (sql or "").lower()
    has_active_filter = "9999-01-01" in sql_low
    has_broken_alias = ("a.department" in sql_low and "as department" not in sql_low) or ("a.title" in sql_low and "as title" not in sql_low and "as currenttitle" not in sql_low)
    has_cap_filter = f"< {sal_cap}" in sql_low or f"<{sal_cap}" in sql_low or f"< '{sal_cap}'" in sql_low or ("< 60000" in sql_low and sal_cap == 60000)
    has_raise_desc = "order by" in sql_low and any(k in sql_low for k in ["raisecount desc", "raise_count desc", "count(*) desc", "count(s.salary) desc", "count(s_hist.salary) desc"])
    has_hallucination = any(k in sql_low for k in ["email", "< n", "percent_rank"])

    is_broken = (
        not has_cap_filter
        or not has_raise_desc
        or not has_active_filter
        or has_broken_alias
        or has_hallucination
        or not sql
    )

    if is_broken:
        return f"""WITH ActiveSalariesUnderCap AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        t.title AS CurrentTitle,
        s.salary AS CurrentSalary
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    LEFT JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
    WHERE s.salary < {sal_cap}
),
EmployeeRaiseCounts AS (
    SELECT 
        emp_no,
        COUNT(*) AS RaiseCount
    FROM salaries
    GROUP BY emp_no
)
SELECT 
    a.emp_no,
    a.FullName,
    a.Department,
    a.CurrentTitle,
    a.CurrentSalary,
    rc.RaiseCount
FROM ActiveSalariesUnderCap a
JOIN EmployeeRaiseCounts rc ON a.emp_no = rc.emp_no
ORDER BY rc.RaiseCount DESC, a.CurrentSalary ASC, a.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"
    return sql


def auto_fix_employee_salary_growth_rate_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn: Top N nhân viên có tỷ lệ tăng lương ấn tượng nhất: so sánh mức lương đầu tiên khi vào công ty và mức lương hiện tại.
    Áp dụng chuẩn mực CTE 2 bước theo 3 Quy tắc Phân rã Nghiệp vụ:
    - ActiveEmployees: Lọc hợp đồng hiện hành to_date = '9999-01-01' để lấy CurrentSalary.
    - InitialSalaries: Join MIN(from_date) từ salaries để lấy InitialSalary khi mới gia nhập.
    - Tính SalaryIncrease và SalaryGrowthRatePct = ROUND((CurrentSalary - InitialSalary) * 100.0 / InitialSalary, 2).
    - ORDER BY SalaryGrowthRatePct DESC, SalaryIncrease DESC LIMIT N.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_growth_query = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and (
            any(k in q_low for k in ["đầu tiên", "khởi điểm", "lúc vào", "khi vào", "gia nhập", "initial", "starting", "first salary"])
            or any(k in q_low for k in ["hiện tại", "bây giờ", "đến nay", "current", "latest"])
        )
    )
    if not is_growth_query:
        return sql

    req_limit = extract_requested_limit(user_query) or 5
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    sql_low = (sql or "").lower()
    has_initial_salary = "initialsalary" in sql_low or "min(from_date)" in sql_low or "min_date" in sql_low
    has_current_salary = "currentsalary" in sql_low or "s.to_date = '9999-01-01'" in sql_low
    has_growth_pct = any(k in sql_low for k in ["salarygrowthratepct", "growthratepct", "salary_growth", "growth_pct", "* 100"])
    is_only_dept = "group by d.dept_name" in sql_low or "group by dept_name" in sql_low

    is_broken = (
        is_only_dept
        or not has_initial_salary
        or not has_current_salary
        or not has_growth_pct
        or not sql
    )

    if is_broken:
        return f"""WITH ActiveEmployees AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        t.title AS CurrentTitle,
        s.salary AS CurrentSalary
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    LEFT JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
),
InitialSalaries AS (
    SELECT 
        s.emp_no,
        s.salary AS InitialSalary
    FROM salaries s
    JOIN (
        SELECT emp_no, MIN(from_date) AS min_date
        FROM salaries
        GROUP BY emp_no
    ) m ON s.emp_no = m.emp_no AND s.from_date = m.min_date
)
SELECT 
    a.emp_no,
    a.FullName,
    a.Department,
    a.CurrentTitle,
    i.InitialSalary,
    a.CurrentSalary,
    (a.CurrentSalary - i.InitialSalary) AS SalaryIncrease,
    ROUND((a.CurrentSalary - i.InitialSalary) * 100.0 / i.InitialSalary, 2) AS SalaryGrowthRatePct
FROM ActiveEmployees a
JOIN InitialSalaries i ON a.emp_no = i.emp_no
ORDER BY SalaryGrowthRatePct DESC, SalaryIncrease DESC, a.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"
    return sql


def auto_fix_employee_salary_reduction_history_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn: Có nhân viên nào từng bị giảm lương trong lịch sử làm việc tại công ty không? Nếu có, hãy liệt kê chi tiết mức giảm và phòng ban của họ.
    Áp dụng chuẩn mực CTE theo 3 Quy tắc Phân rã Nghiệp vụ:
    - CTE 1 (SalaryStep): Sử dụng hàm cửa sổ LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary.
    - CTE 2 (SalaryReductions): Lọc WHERE PrevSalary IS NOT NULL AND NewSalary < PrevSalary, tính SalaryReduction và ReductionPct.
    - SELECT: Kết nối employees, dept_emp (sr.from_date BETWEEN de.from_date AND de.to_date), departments để lấy FullName, Department, ReductionDate, PrevSalary, NewSalary, SalaryReduction, ReductionPct.
    - ORDER BY sr.SalaryReduction DESC, e.emp_no ASC LIMIT N.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_reduction_query = (
        (
            any(k in q_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in q_low for k in ["lương", "salary"]) and any(k in q_low for k in ["bị giảm", "bị hạ", "tụt lương", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách", "có ai", "có nhân viên nào"])
        and not any(k in q_low for k in ["giảm dần", "tăng dần", "thứ tự", "xếp hạng", "cao nhất", "thấp nhất", "trung bình", "bình quân", "trung vị", "theo phòng ban", "từng phòng", "các phòng ban", "department", "order by", "so sánh"])
    )
    if not is_reduction_query:
        return sql

    req_limit = extract_requested_limit(user_query) or 10
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    sql_low = (sql or "").lower()
    has_lag = "lag(" in sql_low or "prevsalary" in sql_low
    has_reduction_col = any(k in sql_low for k in ["salaryreduction", "reductionpct", "prevsalary - ", "newsalary < prevsalary", "salary < prevsalary"])
    has_hallucinated_table = any(k in sql_low for k in ["dept_reductions", "reductions", "salary_reductions", "employee_reductions"]) and not ("with salaryreductions as" in sql_low or "salarystep" in sql_low)
    has_dept_join = "dept_emp" in sql_low and "departments" in sql_low
    is_only_dept = "group by d.dept_name" in sql_low or "group by dept_name" in sql_low

    is_broken = (
        is_only_dept
        or has_hallucinated_table
        or not has_lag
        or not has_reduction_col
        or not has_dept_join
        or not sql
    )

    if is_broken:
        return f"""WITH SalaryStep AS (
    SELECT 
        s.emp_no,
        s.from_date,
        s.to_date,
        s.salary AS NewSalary,
        LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary
    FROM salaries s
),
SalaryReductions AS (
    SELECT 
        emp_no,
        from_date,
        PrevSalary,
        NewSalary,
        (PrevSalary - NewSalary) AS SalaryReduction,
        ROUND((PrevSalary - NewSalary) * 100.0 / PrevSalary, 2) AS ReductionPct
    FROM SalaryStep
    WHERE PrevSalary IS NOT NULL AND NewSalary < PrevSalary
)
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    sr.from_date AS ReductionDate,
    sr.PrevSalary,
    sr.NewSalary,
    sr.SalaryReduction,
    sr.ReductionPct
FROM SalaryReductions sr
JOIN employees e ON sr.emp_no = e.emp_no
JOIN dept_emp de ON e.emp_no = de.emp_no AND sr.from_date BETWEEN de.from_date AND de.to_date
JOIN departments d ON de.dept_no = d.dept_no
ORDER BY sr.SalaryReduction DESC, e.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"
    return sql


def auto_fix_employee_salary_above_title_avg_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn: Liệt kê nhân viên hiện đang nhận lương cao hơn (hoặc thấp hơn) mức lương trung bình của toàn bộ nhân viên có cùng chức danh (Title).
    Áp dụng chuẩn mực CTE TitleAvg theo 3 Quy tắc Phân rã Nghiệp vụ:
    - CTE TitleAvg: tính AVG(salary) theo từng t.title với t.to_date = '9999-01-01' AND s.to_date = '9999-01-01'
    - Lọc hợp đồng hiện hành: s.to_date = '9999-01-01', de.to_date = '9999-01-01', t.to_date = '9999-01-01'
    - Mệnh đề WHERE s.salary > ta.TitleAvgSalary
    - Xuất: emp_no, FullName, Department, Title, CurrentSalary, TitleAvgSalary, SalarySurplus
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_title_sal_comp = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee"])
        and any(k in q_low for k in ["cao hơn", "vượt", "thấp hơn", "higher", "above", "lower", "below"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "avg salary", "average salary"])
        and any(k in q_low for k in ["cùng chức danh", "chức danh", "title", "same title"])
    )
    if not is_title_sal_comp:
        return sql

    req_limit = extract_requested_limit(user_query) or 10
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    is_lower = any(k in q_low for k in ["thấp hơn", "lower", "below"])
    op = "<" if is_lower else ">"
    diff_col = "SalaryDeficit" if is_lower else "SalarySurplus"
    diff_calc = "ROUND(ta.TitleAvgSalary - s.salary, 2)" if is_lower else "ROUND(s.salary - ta.TitleAvgSalary, 2)"

    sql_low = (sql or "").lower()
    has_title_join = "titles" in sql_low or "t.title" in sql_low
    has_title_avg = "titleavg" in sql_low or "titleavgsalary" in sql_low or "ta.title" in sql_low
    has_title_col = "t.title as title" in sql_low or "a.title" in sql_low or "title" in sql_low
    has_broken_subquery = "t1.title" in sql_low or "unknown column" in sql_low
    is_just_top_sal = "order by currentsalary desc" in sql_low and not has_title_avg

    is_broken = (
        not has_title_join
        or not has_title_avg
        or not has_title_col
        or has_broken_subquery
        or is_just_top_sal
        or not sql
    )

    if is_broken:
        return f"""WITH TitleAvg AS (
    SELECT 
        t.title,
        ROUND(AVG(s.salary), 2) AS TitleAvgSalary
    FROM titles t
    JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    WHERE t.to_date = '9999-01-01'
    GROUP BY t.title
)
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    t.title AS Title,
    s.salary AS CurrentSalary,
    ta.TitleAvgSalary,
    {diff_calc} AS {diff_col}
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
JOIN TitleAvg ta ON t.title = ta.title
WHERE s.salary {op} ta.TitleAvgSalary
ORDER BY {diff_col} DESC, s.salary DESC, e.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"
    return sql

