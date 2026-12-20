from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_top_employee_per_year_query(sql: str, user_query: str, schema_context: str = "", dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi: Danh sách nhân viên đạt mức lương / tổng doanh thu lớn nhất qua từng năm."""
    if not user_query:
        return sql
    q_low = user_query.lower()
    schema_low = (schema_context or "").lower()

    is_per_year = (
        any(k in q_low for k in ["qua từng năm", "qua các năm", "theo từng năm", "theo năm", "mỗi năm", "hàng năm", "từng năm", "từng năm đó", "tất cả các năm", "các năm", "per year", "each year", "by year", "all years"])
        or ("1985" in q_low and any(yr in q_low for yr in ["2001", "2002", "đến"]))
        or ("năm từ" in q_low)
        or ("tất cả các năm" in q_low)
    )
    if not is_per_year:
        return sql

    is_top_person = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "salesperson", "sales person", "rep", "danh sách", "tất cả", "năm từ", "2 năm"])
        and any(k in q_low for k in [
            "lương cao nhất", "thu nhập cao nhất", "lương lớn nhất", "thu nhập lớn nhất",
            "doanh thu lớn nhất", "doanh số lớn nhất", "doanh thu cao nhất", "doanh số cao nhất",
            "cao nhất", "lớn nhất", "nhiều nhất", "khủng nhất", "highest", "top 1", "dẫn đầu"
        ])
        and not any(k in q_low for k in ["lương trung bình", "tổng quỹ lương", "tăng trưởng", "bổ nhiệm", "tuyển dụng", "chức danh", "title", "quý", "tháng", "bao nhiêu", "số lượng", "headcount", "active", "làm việc", "công tác"])
    )

    if not is_top_person:
        return sql

    is_choco_db = (
        any(k in schema_low for k in ["spid", "boxes", "people", "salesperson", "geoid", "`sales`", "bảng sales"])
        or (any(k in schema_low for k in ["sales", "products", "geo"]) and not any(k in schema_low for k in ["dept_emp", "salaries", "employees", "titles"]))
    )
    is_sqlite = "sqlite" in (dialect or "").lower() or "sqlite" in schema_low

    if is_choco_db:
        # Chocolates database
        if is_sqlite:
            return """WITH YearlySales AS (
    SELECT 
        pe.SPID,
        pe.Salesperson,
        CAST(strftime('%Y', s.SaleDate) AS INTEGER) AS Year,
        SUM(s.Amount) AS TotalSales,
        ROW_NUMBER() OVER (PARTITION BY strftime('%Y', s.SaleDate) ORDER BY SUM(s.Amount) DESC) AS rn
    FROM people pe
    JOIN sales s ON pe.SPID = s.SPID
    GROUP BY pe.SPID, pe.Salesperson, strftime('%Y', s.SaleDate)
)
SELECT 
    SPID,
    Salesperson,
    Year,
    TotalSales
FROM YearlySales
WHERE rn = 1
ORDER BY Year ASC"""
        else:
            return """WITH YearlySales AS (
    SELECT 
        pe.SPID,
        pe.Salesperson,
        YEAR(s.SaleDate) AS Year,
        SUM(s.Amount) AS TotalSales,
        ROW_NUMBER() OVER (PARTITION BY YEAR(s.SaleDate) ORDER BY SUM(s.Amount) DESC) AS rn
    FROM people pe
    JOIN sales s ON pe.SPID = s.SPID
    GROUP BY pe.SPID, pe.Salesperson, YEAR(s.SaleDate)
)
SELECT 
    SPID,
    Salesperson,
    Year,
    TotalSales
FROM YearlySales
WHERE rn = 1
ORDER BY Year ASC"""
    else:
        # Employees database
        if is_sqlite:
            return """WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        e.first_name || ' ' || e.last_name AS FullName,
        CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
        s.salary AS MaxSalary,
        ROW_NUMBER() OVER (PARTITION BY strftime('%Y', s.from_date) ORDER BY s.salary DESC, e.emp_no ASC) AS rn
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no
)
SELECT 
    emp_no,
    FullName,
    Year,
    MaxSalary
FROM RankedSalaries
WHERE rn = 1
ORDER BY Year ASC"""
        else:
            return """WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        YEAR(s.from_date) AS Year,
        s.salary AS MaxSalary,
        ROW_NUMBER() OVER (PARTITION BY YEAR(s.from_date) ORDER BY s.salary DESC, e.emp_no ASC) AS rn
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no
)
SELECT 
    emp_no,
    FullName,
    Year,
    MaxSalary
FROM RankedSalaries
WHERE rn = 1
ORDER BY Year ASC"""


def auto_fix_salary_compression_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa các câu hỏi về Tỷ lệ ép lương / Nén lương / Wage Compression / Pay Compression
    (theo từng phòng ban, theo chức danh hoặc qua các năm lịch sử).
    """
    if not user_query:
        return sql
    q_low = user_query.lower()
    
    is_compression = (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "salary compression", "wage compression", "pay compression"])
        or (any(k in q_low for k in ["tỷ lệ ép", "tỉ lệ ép", "tỷ lệ nén", "tỉ lệ nén"]))
        or (any(k in q_low for k in ["ép", "nén"]) and any(k in q_low for k in ["lương", "salary"]))
    )
    if not is_compression:
        return sql

    # Nếu câu hỏi nhắm vào chức danh / job title / nhân sự mới -> Ép chạy truy vấn Insight 4 chuyên sâu
    if any(k in q_low for k in ["chức danh", "title", "vị trí", "job title", "mới vào", "mới tuyển", "new high earner", "staff", "assistant engineer"]):
        return auto_fix_insight4_salary_compression_query(sql, user_query, dialect=dialect)

    is_sqlite = "sqlite" in (dialect or "").lower()
    is_yearly = any(k in q_low for k in ["năm", "theo năm", "qua các năm", "từng năm", "hàng năm", "year", "thời gian", "lịch sử"]) and not any(k in q_low for k in ["phòng ban", "phòng", "department", "bộ phận", "chức danh", "title"])
    
    if is_yearly:
        if is_sqlite:
            return """SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(CAST(MIN(s.salary) AS FLOAT) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(CAST(MAX(s.salary) AS FLOAT) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY WageCompressionPct DESC;"""
        else:
            return """SELECT 
    YEAR(s.from_date) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(MAX(s.salary) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY WageCompressionPct DESC;"""

    # Mặc định theo phòng ban (Department Scope)
    # Lấy toàn bộ 9 phòng ban để hiển thị đầy đủ ngữ cảnh so sánh cho lãnh đạo và biểu đồ đa chiều
    if is_sqlite:
        return """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS TotalEmployees,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(CAST(MIN(s.salary) AS FLOAT) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(CAST(MAX(s.salary) AS FLOAT) / MIN(s.salary), 2) AS PayRatio
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY WageCompressionPct DESC;"""
    else:
        return """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS TotalEmployees,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(MAX(s.salary) / MIN(s.salary), 2) AS PayRatio
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY WageCompressionPct DESC;"""


def auto_fix_top_employee_salary_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi Top N nhân viên có mức lương cao nhất / thấp nhất (toàn công ty hoặc theo từng phòng ban).
    Đảm bảo luôn lọc đúng s.to_date = '9999-01-01' và de.to_date = '9999-01-01' để lấy lương hiện tại duy nhất, tránh trùng lặp năm lịch sử gây hao hụt hoặc sai lệch số dòng.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()
    
    # Bỏ qua nếu câu hỏi thuộc nhóm phân tích nâng cao: ép lương, nén lương, biên độ lương, phân phối lương, v.v.
    if any(k in q_low for k in [
        "ép lương", "áp lương", "nén lương", "compression", "salary compression", "wage compression", "pay compression",
        "tỷ lệ ép", "tỉ lệ ép", "tỷ lệ nén", "tỉ lệ nén", "biên độ", "độ giãn", "độ lệch", "stddev", "phân tán", 
        "bất bình đẳng", "chênh lệch", "gap", "spread", "phân loại", "nhóm lương", "bậc lương", "vượt mức trung bình"
    ]):
        return sql

    is_yearly = any(k in q_low for k in ["qua các năm", "theo năm", "hàng năm", "từng năm", "qua từng năm", "thay đổi như thế nào", "xu hướng", "biến động", "lịch sử", "theo thời gian"])
    if is_yearly:
        return sql

    m_yr = re.search(r"\b(19\d\d|20\d\d)\b", q_low)
    target_year = m_yr.group(1) if m_yr else None

    is_top_salary = (
        any(k in q_low for k in [
            "kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền nhiều nhất", "kiếm tiền",
            "lương cao nhất", "thu nhập cao nhất", "mức lương cao nhất", "lương thấp nhất", "thu nhập thấp nhất", 
            "mức lương thấp nhất", "lương cao", "lương khủng", "highest paid", "highest salary", "highest earner", "earned the most"
        ])
        or (
            any(k in q_low for k in ["top", "danh sách", "những", "ai", "ai là", "xếp hạng", "người nào"])
            and any(k in q_low for k in ["lương", "thu nhập", "salary", "tiền"])
            and any(k in q_low for k in ["cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất", "cao", "nhiều nhất", "khủng nhất"])
        )
    ) and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "sales", "phòng", "công ty", "toàn công ty", "emp", "employee", "employees"]) and not any(k in q_low for k in ["chức danh", "title", "nam và nữ", "quỹ lương", "chênh lệch lương", "so sánh", "manager", "trưởng phòng", "giám đốc", "lãnh đạo", "tăng lương", "thâm niên", "lâu nhất", "gắn bó", "tăng trưởng", "tốc độ", "mỗi năm", "tăng lương trung bình"])

    if not is_top_salary:
        return sql

    is_singular = any(k in q_low for k in ["ai là người", "ai là", "ai kiếm", "ai có", "người nào", "nhân viên nào", "who is", "who earned"]) and not any(k in q_low for k in ["top", "danh sách", "những", "các"])
    req_limit = extract_requested_limit(user_query) or (1 if is_singular else 10)
    is_lowest = any(k in q_low for k in ["thấp nhất", "ít nhất", "nhỏ nhất", "lowest"])
    order_dir = "ASC" if is_lowest else "DESC"

    # Nhận diện phòng ban mục tiêu
    dept_map = [
        (["sales", "kinh doanh", "bán hàng"], "Sales"),
        (["marketing", "tiếp thị"], "Marketing"),
        (["development", "phát triển", "lập trình", "dev"], "Development"),
        (["research", "nghiên cứu", "r&d"], "Research"),
        (["finance", "tài chính", "kế toán"], "Finance"),
        (["production", "sản xuất"], "Production"),
        (["human resources", "nhân sự", "hr", "tuyển dụng"], "Human Resources"),
        (["quality management", "quản lý chất lượng", "qa", "qc", "chất lượng"], "Quality Management"),
        (["customer service", "chăm sóc khách hàng", "cskh", "dịch vụ khách hàng"], "Customer Service"),
    ]
    target_dept = None
    for keywords, dept_name in dept_map:
        if any(k in q_low for k in keywords):
            target_dept = dept_name
            break

    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    from server.llm.prompts import parse_top_bottom_extremes
    is_dual_emp, top_n_emp, bot_n_emp = parse_top_bottom_extremes(user_query)
    if is_dual_emp:
        dept_clause = f"WHERE d.dept_name = '{target_dept}'" if target_dept else ""
        top_lbl = f"Top {top_n_emp} Cao Nhất" if top_n_emp > 1 else "Cao Nhất (#1)"
        bot_lbl = f"Top {bot_n_emp} Thấp Nhất" if bot_n_emp > 1 else "Thấp Nhất (#1)"
        return f"""WITH BaseStats AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        s.salary AS CurrentSalary
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    {dept_clause}
),
RankedStats AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (ORDER BY CurrentSalary DESC) AS rn_high,
        ROW_NUMBER() OVER (ORDER BY CurrentSalary ASC) AS rn_low
    FROM BaseStats
)
SELECT 
    emp_no,
    FullName,
    CASE WHEN rn_high <= {top_n_emp} THEN '{top_lbl}' ELSE '{bot_lbl}' END AS `Nhóm Xếp Hạng`,
    Department,
    CurrentSalary
FROM RankedStats
WHERE rn_high <= {top_n_emp} OR rn_low <= {bot_n_emp}
ORDER BY CurrentSalary DESC;""".strip()

    lowered_sql = (sql or "").lower()
    # Kiểm tra xem SQL hiện tại có hợp lệ và đầy đủ thông tin không:
    has_necessary_tables = all(tbl in lowered_sql for tbl in ["salaries", "employees", "dept_emp", "departments"])
    if target_year:
        has_time_filter = target_year in lowered_sql
    else:
        has_time_filter = "s.to_date = '9999-01-01'" in lowered_sql or "s.to_date='9999-01-01'" in lowered_sql
    has_dept_filter = (target_dept is None) or (target_dept.lower() in lowered_sql)
    has_name_col = ("fullname" in lowered_sql) or ("first_name" in lowered_sql)
    has_wrong_group = bool(re.search(r"GROUP\s+BY\s+.*(?:year|from_date|hire_date)", lowered_sql))
    has_amount_err = "s.amount" in lowered_sql or "amount" in lowered_sql
    has_dept_emp_err = "dept_employee" in lowered_sql

    if not has_necessary_tables or not has_time_filter or not has_dept_filter or not has_name_col or has_wrong_group or has_amount_err or has_dept_emp_err or not sql:
        if target_year:
            dept_clause = f" AND d.dept_name = '{target_dept}'" if target_dept else ""
            return f"""SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    s.salary AS Salary,
    s.from_date AS FromDate,
    s.to_date AS ToDate
FROM salaries s
JOIN employees e ON s.emp_no = e.emp_no
JOIN dept_emp de ON e.emp_no = de.emp_no 
    AND de.from_date <= '{target_year}-12-31' 
    AND de.to_date >= '{target_year}-01-01'
JOIN departments d ON de.dept_no = d.dept_no
WHERE YEAR(s.from_date) = {target_year}{dept_clause}
ORDER BY s.salary {order_dir}
LIMIT {req_limit}""".strip()
        else:
            dept_clause = f"WHERE d.dept_name = '{target_dept}'" if target_dept else ""
            return f"""SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    s.salary AS CurrentSalary
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
{dept_clause}
ORDER BY CurrentSalary {order_dir}
LIMIT {req_limit}""".strip()

    # Nếu câu SQL đã có đủ cấu trúc, đảm bảo LIMIT đúng theo yêu cầu
    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit}"

    return sql

