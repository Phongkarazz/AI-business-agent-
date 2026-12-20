from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_low_raises_top_percentile_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi lọc nhân viên có số lần tăng lương ít (< N lần) nhưng lương hiện tại thuộc top cao nhất (top X% hoặc top lương).
    Tránh việc bị auto_fix_raises_query bắt nhầm sang câu hỏi nhân viên được tăng lương nhiều nhất (ORDER BY RaiseCount DESC).
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    if any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises", "ấn tượng", "tỷ lệ tăng lương", "tỉ lệ tăng lương", "đầu tiên", "khởi điểm"]):
        return sql

    has_raise_kw = any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
    has_low_kw = any(k in q_low for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "không quá", "fewer", "less than", "under"])
    has_high_salary = (
        any(k in q_low for k in ["top", "cao nhất", "thuộc top", "mức lương", "lương"])
        and any(k in q_low for k in ["%", "phần trăm", "toàn công ty", "công ty", "cao nhất"])
    )
    has_emp_kw = any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "danh sách", "liệt kê", "employee", "employees"])

    if not (has_raise_kw and has_low_kw and has_high_salary and has_emp_kw):
        return sql

    # Trích xuất số lần tăng lương tối đa (mặc định < 5 lần nếu câu hỏi nói 5 lần)
    m_raises = re.search(r"(?:ít hơn|dưới|nhỏ hơn|chưa quá|không quá|tối đa)\s*(\d+)\s*lần", q_low)
    if not m_raises:
        m_raises = re.search(r"(\d+)\s*lần", q_low)
    max_raises = int(m_raises.group(1)) if m_raises else 5

    # Trích xuất tỷ lệ top % lương (mặc định top 10% -> Percentile >= 0.90)
    m_pct = re.search(r"top\s*(\d+)\s*%", q_low)
    pct_val = int(m_pct.group(1)) if m_pct else 10
    pct_threshold = round((100 - pct_val) / 100.0, 2)

    limit_val = extract_requested_limit(user_query) or 10

    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    return f"""WITH TopPercentileActive AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        s.salary AS CurrentSalary,
        PERCENT_RANK() OVER (ORDER BY s.salary) AS SalaryPercentile
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
)
SELECT 
    t.emp_no,
    t.FullName,
    t.Department,
    t.CurrentSalary,
    COUNT(s_all.salary) AS RaiseCount,
    ROUND(t.SalaryPercentile * 100, 1) AS SalaryPercentile
FROM TopPercentileActive t
JOIN salaries s_all ON t.emp_no = s_all.emp_no
WHERE t.SalaryPercentile >= {pct_threshold}
GROUP BY t.emp_no, t.FullName, t.Department, t.CurrentSalary, t.SalaryPercentile
HAVING COUNT(s_all.salary) < {max_raises}
ORDER BY t.CurrentSalary DESC, RaiseCount ASC
LIMIT {limit_val};""".strip()


def auto_fix_raises_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa truy vấn danh sách nhân viên tăng lương nhiều nhất, tránh lỗi cú pháp và tràn dữ liệu."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()

    # Guard: Tuyệt đối không can thiệp nếu là câu hỏi về số lần tăng lương ít hơn/dưới ngưỡng, kết hợp top % lương, hoặc tỷ lệ tăng lương ấn tượng
    if any(k in q_low for k in [
        "ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "không quá", "fewer", "less than", "under",
        "tỷ lệ", "tỉ lệ", "ấn tượng", "đầu tiên", "khởi điểm", "so sánh mức lương", "tăng trưởng", "growth",
        "giảm lương", "hạ lương", "bị giảm", "bị hạ", "salary reduction", "pay cut"
    ]) or "%" in q_low or "phần trăm" in q_low:
        return sql

    is_raises_query = (
        any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in q_low for k in ["nhân viên", "ai", "danh sách", "những", "người", "top", "ai là"])
    )

    if not is_raises_query:
        return sql

    # Trích xuất số lần tăng lương yêu cầu (mặc định 5 lần nếu không nêu rõ)
    match_n = re.search(r"(\d+)\s*lần", q_low)
    min_raises = int(match_n.group(1)) if match_n else 5

    match_limit = re.search(r"top\s*(\d+)", q_low)
    limit_val = int(match_limit.group(1)) if match_limit else 10

    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    # Kiểm tra các lỗi phổ biến mà LLM tạo ra:
    # 1. Lỗi cú pháp dấu ngoặc
    has_paren_mismatch = (sql.count("(") != sql.count(")"))
    # 2. Lỗi nhầm dept_no trong bảng salaries (1054: Unknown column 'dept_no' in 'field list')
    has_bad_dept_no = bool(re.search(r"salaries\b[^)]*dept_no", sql, re.IGNORECASE)) or "s.dept_no" in sql.lower() or ("dept_no" in sql.lower() and "from salaries" in sql.lower())
    # 3. Thiếu JOIN bảng dept_emp hoặc departments
    missing_dept = "dept_emp" not in sql.lower() or "departments" not in sql.lower()
    # 4. Lỗi dùng de.to_date = '9999-01-01' làm mất department của cựu nhân viên (10042, 10048)
    has_rigid_dept_filter = "de.to_date = '9999-01-01'" in sql.lower()
    # 5. Dùng subquery nhưng bị cắt cụt hoặc lỗi alias
    is_broken_subquery = ("from (" in sql.lower() and "join employees" not in sql.lower()) or "totalcount" in sql.lower() or "sagg." in sql.lower()
    # 6. Thiếu aggregated subquery / CTE dẫn tới timeout hoặc lỗi grouping chậm
    not_optimized = "s_agg" not in sql.lower() and "topraises" not in sql.lower()

    if has_paren_mismatch or has_bad_dept_no or missing_dept or has_rigid_dept_filter or is_broken_subquery or not_optimized:
        return f"""WITH TopRaises AS (
    SELECT emp_no, COUNT(*) AS RaiseCount, MAX(salary) AS CurrentSalary
    FROM salaries
    GROUP BY emp_no
    HAVING COUNT(*) >= {min_raises}
    ORDER BY RaiseCount DESC, CurrentSalary DESC
    LIMIT {limit_val}
),
EmpDept AS (
    SELECT de.emp_no, de.dept_no,
           ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC, de.from_date DESC) AS rn
    FROM dept_emp de
    JOIN TopRaises tr ON de.emp_no = tr.emp_no
)
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    COALESCE(d.dept_name, 'Chưa rõ') AS Department,
    tr.RaiseCount,
    tr.CurrentSalary
FROM TopRaises tr
JOIN employees e ON tr.emp_no = e.emp_no
LEFT JOIN EmpDept ed ON tr.emp_no = ed.emp_no AND ed.rn = 1
LEFT JOIN departments d ON ed.dept_no = d.dept_no
ORDER BY tr.RaiseCount DESC, tr.CurrentSalary DESC;""".strip()

    # Nếu truy vấn không có LIMIT, đảm bảo giới hạn số dòng
    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {limit_val};"

    return sql


def auto_fix_specific_employee_lookup_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tra cứu thông tin / phòng ban của nhân viên cụ thể theo mã số (ví dụ: 10042, 10048).
    Tránh việc dùng `de.to_date = '9999-01-01'` làm mất phòng ban của các nhân viên đã chuyển phòng hoặc thôi việc.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Tìm các mã nhân viên dạng 5 chữ số
    emp_ids = re.findall(r"\b(\d{5})\b", q_low)
    has_emp_kw = any(k in q_low for k in ["nhân viên", "emp_no", "mã số", "người", "ai", "thông tin", "department", "phòng ban"]) or bool(re.search(r"\b100\d{2}\b", q_low))
    if not emp_ids or not has_emp_kw:
        return sql

    emp_in_clause = ", ".join(emp_ids)
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    lowered_sql = (sql or "").lower()
    # Bị sai nếu:
    # 1. Lọc cứng de.to_date = '9999-01-01' khiến cựu nhân viên bị NULL / mất phòng ban
    # 2. Không chứa các emp_no được hỏi
    # 3. Không có join bảng departments hoặc dept_emp
    has_rigid_date = "de.to_date = '9999-01-01'" in lowered_sql or "de.to_date='9999-01-01'" in lowered_sql
    missing_emp_id = not any(eid in lowered_sql for eid in emp_ids)
    missing_tables = "employees" not in lowered_sql or "departments" not in lowered_sql
    
    if has_rigid_date or missing_emp_id or missing_tables or not sql:
        return f"""WITH EmpLatestDept AS (
    SELECT de.emp_no, de.dept_no, de.from_date, de.to_date,
           ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC, de.from_date DESC) AS rn
    FROM dept_emp de
    WHERE de.emp_no IN ({emp_in_clause})
),
EmpLatestTitle AS (
    SELECT t.emp_no, t.title,
           ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.to_date DESC, t.from_date DESC) AS rn
    FROM titles t
    WHERE t.emp_no IN ({emp_in_clause})
),
EmpLatestSalary AS (
    SELECT s.emp_no, s.salary,
           ROW_NUMBER() OVER (PARTITION BY s.emp_no ORDER BY s.to_date DESC, s.from_date DESC) AS rn
    FROM salaries s
    WHERE s.emp_no IN ({emp_in_clause})
)
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    e.gender AS Gender,
    e.hire_date AS HireDate,
    COALESCE(d.dept_name, 'Chưa rõ') AS Department,
    elt.title AS Title,
    els.salary AS LatestSalary,
    eld.from_date AS DeptFromDate,
    CASE WHEN eld.to_date = '9999-01-01' THEN 'Hiện tại' ELSE eld.to_date END AS DeptToDate
FROM employees e
LEFT JOIN EmpLatestDept eld ON e.emp_no = eld.emp_no AND eld.rn = 1
LEFT JOIN departments d ON eld.dept_no = d.dept_no
LEFT JOIN EmpLatestTitle elt ON e.emp_no = elt.emp_no AND elt.rn = 1
LEFT JOIN EmpLatestSalary els ON e.emp_no = els.emp_no AND els.rn = 1
WHERE e.emp_no IN ({emp_in_clause})
ORDER BY e.emp_no ASC;""".strip()

    return sql


def auto_fix_department_avg_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi mức lương trung bình theo từng phòng ban, tránh lỗi cú pháp, mất ngoặc đơn CTE hoặc hallucinate."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Kiểm tra điều kiện câu hỏi mức lương trung bình theo phòng ban
    has_dept = any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "từng phòng", "department", "departments", "dept"])
    has_avg_sal = any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương bình quân", "mức lương", "lương tb", "avg salary", "average salary"])

    # Loại trừ các câu hỏi chuyên sâu khác đã có hàm riêng xử lý
    is_excluded = any(k in q_low for k in [
        "nam", "nữ", "gender", "giới tính",
        "quản lý", "trưởng phòng", "manager",
        "chức danh", "title",
        "thâm niên", "tenure",
        "vượt trên", "trên trung bình công ty", "above average",
        "trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", ">", "<", ">=", "<=",
        "tăng lương", "raise",
        "chênh lệch", "gap", "biến động", "fluctuation",
        "tăng trưởng", "growth",
        "chiếm", "share",
        "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng",
        "quy mô", "headcount", "nhiều nhất", "ít nhất", "top"
    ])

    if not (has_dept and has_avg_sal) or is_excluded:
        return sql

    canonical_sql = """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY AvgSalary DESC;""".strip()

    if not sql:
        return canonical_sql

    sql_low = sql.lower()
    has_paren_mismatch = (sql.count("(") != sql.count(")"))
    has_hallucinated = any(k in sql_low for k in ["raise_amount", "topraises", "empdept", "s.raise_amount", "sagg.", "totalcount", "first_name = 'van'"])
    missing_avg = "avg(" not in sql_low and "avgsalary" not in sql_low
    missing_dept = "departments" not in sql_low or "dept_emp" not in sql_low
    missing_current = "9999-01-01" not in sql_low
    is_broken_cte = "with " in sql_low and ("select" not in sql_low or ")" not in sql_low)
    has_bad_grouping = "group by" in sql_low and "dept_name" not in sql_low and "d.dept_no" not in sql_low

    if (has_paren_mismatch or has_hallucinated or missing_avg or missing_dept or missing_current or is_broken_cte or has_bad_grouping):
        return canonical_sql

    return sql


def auto_fix_department_comparison_query(sql: str, user_query: str) -> str:
    """Tự động phát hiện và sửa lỗi nhầm lẫn sang bảng dept_manager khi hỏi so sánh quy mô nhân sự và mức lương trung bình phòng ban."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_dept_comp = (
        any(k in q_low for k in ["quy mô", "số lượng nhân sự", "số nhân sự", "số lượng nhân viên", "số nhân viên", "headcount"])
        and any(k in q_low for k in ["lương trung bình", "mức lương", "thu nhập", "lương", "salary"])
        and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "giữa các phòng", "phòng"])
        and not any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below"])
    )

    if not is_dept_comp:
        return sql

    has_manager = bool(re.search(r"\b(dept_manager|ManagerName|dm\.)\b", sql, re.IGNORECASE))
    missing_headcount = not bool(re.search(r"\b(Headcount|TotalEmployees|COUNT\s*\()\b", sql, re.IGNORECASE))
    missing_avg = not bool(re.search(r"\b(AVG\s*\(|AvgSalary)\b", sql, re.IGNORECASE))

    if has_manager or missing_headcount or missing_avg:
        return """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount DESC"""

    return sql


def auto_fix_title_gender_salary_query(sql: str, user_query: str) -> str:
    """Tự động chuẩn hóa câu hỏi so sánh mức lương trung bình giữa nam và nữ theo từng chức danh sang dạng Pivot 2 cột."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_title_gender_salary = (
        any(k in q_low for k in ["lương trung bình", "mức lương", "thu nhập"])
        and any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính"])
        and any(k in q_low for k in ["chức danh", "vị trí", "title", "công việc"])
    )

    if not is_title_gender_salary:
        return sql

    has_concat_gender = bool(re.search(r"CONCAT\s*\([^)]*gender[^)]*\)", sql, re.IGNORECASE))
    missing_pivoted_salary = not (
        bool(re.search(r"\bMaleAvgSalary\b", sql, re.IGNORECASE))
        and bool(re.search(r"\bFemaleAvgSalary\b", sql, re.IGNORECASE))
    )

    if has_concat_gender or missing_pivoted_salary:
        return """SELECT 
    t.title AS Title,
    ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS MaleAvgSalary,
    ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS FemaleAvgSalary
FROM titles t
JOIN employees e ON t.emp_no = e.emp_no
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY MaleAvgSalary DESC"""

    return sql

