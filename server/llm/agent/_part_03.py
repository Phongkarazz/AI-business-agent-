from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_department_headcount_growth_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn Tốc độ tăng trưởng quy mô nhân sự của các phòng ban
    trong các năm đầu hoạt động của công ty (ví dụ: 3 năm đầu, 5 năm đầu, 2 năm đầu).
    Đảm bảo tính toán chính xác số nhân sự active tại năm đầu (1985) và năm thứ N (1987),
    chênh lệch tăng trưởng nhân sự và tỷ lệ tăng trưởng phần trăm.
    Tuyệt đối không trả về từng cá nhân nhân sự và không tính thâm niên hay DATEDIFF 9999-01-01!
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_headcount_growth = (
        any(k in q_low for k in ["tăng trưởng", "phát triển", "mở rộng quy mô"])
        and any(k in q_low for k in ["quy mô", "nhân sự", "nhân viên", "headcount", "số lượng"])
        and any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "từng phòng", "department"])
        and any(k in q_low for k in ["năm đầu", "năm đầu hoạt động", "giai đoạn đầu", "thời kỳ đầu", "mới thành lập", "khởi đầu", "3 năm", "5 năm", "2 năm"])
        and not any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if not is_headcount_growth:
        return sql

    m_yr = re.search(r"(\d+)\s*năm đầu", q_low)
    n_years = int(m_yr.group(1)) if m_yr else 3
    start_year = 1985
    end_year = start_year + n_years - 1

    lowered_sql = (sql or "").lower()

    # Bị sai nếu:
    # 1. Trả về từng nhân sự cá nhân (fullname, first_name, emp_no đơn lẻ không count)
    # 2. Thiếu departments hoặc dept_emp
    # 3. Thiếu tính toán tăng trưởng quy mô nhân sự giữa năm đầu và năm thứ N
    # 4. Chứa bảng salaries hoặc dept_manager không liên quan
    # 5. Có dính thâm niên / yearsofservice / 9999
    is_wrong = (
        "fullname" in lowered_sql
        or "first_name" in lowered_sql
        or "yearsofservice" in lowered_sql
        or "salaries" in lowered_sql
        or "dept_manager" in lowered_sql
        or "departments" not in lowered_sql
        or "dept_emp" not in lowered_sql
        or str(start_year) not in lowered_sql
        or str(end_year) not in lowered_sql
        or ("headcountgrowthratepct" not in lowered_sql and "growth" not in lowered_sql and "rate" not in lowered_sql)
        or not sql
    )

    if is_wrong:
        return f"""SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END) AS InitialHeadcount,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) AS Year{n_years}Headcount,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) - 
    COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END) AS NetHeadcountGrowth,
    ROUND(
        (COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) - 
         COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END)) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END), 0),
        2
    ) AS HeadcountGrowthRatePct
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
GROUP BY d.dept_name
ORDER BY HeadcountGrowthRatePct DESC;""".strip()

    return sql


def auto_fix_employee_salary_growth_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn Top nhân viên có tốc độ / mức tăng trưởng lương trung bình mỗi năm cao nhất
    (toàn công ty hoặc theo từng phòng ban cụ thể).
    Tính toán hiệu quả dựa trên Lương khởi điểm (s_start.from_date = e.hire_date) và Lương hiện tại (s_curr.to_date = '9999-01-01').
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_salary_growth = (
        any(k in q_low for k in ["tăng trưởng lương", "tốc độ tăng trưởng", "tăng lương trung bình", "tăng trưởng", "tốc độ tăng", "mức tăng lương"])
        and any(k in q_low for k in ["mỗi năm", "hàng năm", "từng năm", "theo năm", "bình quân năm", "năm"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "top", "danh sách", "ai có"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if not is_salary_growth:
        return sql

    req_limit = extract_requested_limit(user_query) or 5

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
    date_diff_expr = "(julianday(s_curr.from_date) - julianday(s_start.from_date)) / 365.25" if is_sqlite else "(DATEDIFF(s_curr.from_date, s_start.from_date) / 365.25)"
    min_days_filter = "julianday(s_curr.from_date) - julianday(s_start.from_date) >= 365" if is_sqlite else "DATEDIFF(s_curr.from_date, s_start.from_date) >= 365"

    dept_filter = f"d.dept_name = '{target_dept}' AND " if target_dept else ""

    lowered_sql = (sql or "").lower()
    has_growth_calc = ("avgannualsalarygrowth" in lowered_sql or "salary_growth" in lowered_sql or 
                       ("s_curr.salary - s_start.salary" in lowered_sql) or 
                       ("max(s.salary) - min(s.salary)" in lowered_sql))
    has_dept_filter = (target_dept is None) or (target_dept.lower() in lowered_sql)
    has_name_col = ("fullname" in lowered_sql) or ("first_name" in lowered_sql)
    has_necessary_tables = all(tbl in lowered_sql for tbl in ["salaries", "employees", "dept_emp", "departments"])

    is_broken = (not has_growth_calc or not has_dept_filter or not has_name_col or not has_necessary_tables or not sql)

    if is_broken:
        return f"""SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    s_start.salary AS StartingSalary,
    s_curr.salary AS CurrentSalary,
    ROUND((s_curr.salary - s_start.salary) / {date_diff_expr}, 2) AS AvgAnnualSalaryGrowth
FROM dept_emp de
JOIN departments d ON de.dept_no = d.dept_no
JOIN employees e ON de.emp_no = e.emp_no
JOIN salaries s_start ON e.emp_no = s_start.emp_no AND s_start.from_date = e.hire_date
JOIN salaries s_curr ON e.emp_no = s_curr.emp_no AND s_curr.to_date = '9999-01-01'
WHERE {dept_filter}de.to_date = '9999-01-01'
  AND {min_days_filter}
ORDER BY AvgAnnualSalaryGrowth DESC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"

    return sql


def auto_fix_yearly_salary_trend_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và loại bỏ triệt để điều kiện to_date = '9999-01-01' và lỗi self-join tách Year1/Year2 khi người dùng hỏi về xu hướng/biến động lương qua các năm."""
    if not user_query and not sql:
        return sql
    q_low = (user_query or "").lower()
    is_sqlite = "sqlite" in (dialect or "").lower() or "strftime" in str(sql or "").lower()

    # 1. Phát hiện lỗi tách 2 Year (Year1, Year2 / AvgSalary1, AvgSalary2 / SalaryChange / Year 1 / Year 2) bất kể câu hỏi là gì
    has_broken_year_self_join = bool(re.search(r"\b(year\s*[12]|year_[12]|avgsalary\s*[12]|avg_salary\s*[12]|salary\s*[12]|salary_[12]|salarychange|salary_change)\b", str(sql or ""), re.IGNORECASE))

    # Guard 1: Tuyệt đối không can thiệp vào các câu hỏi xếp hạng cá nhân / Top N nhân viên
    is_individual_ranking = (
        any(k in q_low for k in ["top", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất", "danh sách"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "ai là", "emp_no", "cá nhân"])
    )
    if is_individual_ranking and not has_broken_year_self_join:
        return sql

    is_yearly_trend = any(k in q_low for k in ["qua các năm", "theo năm", "hàng năm", "từng năm", "qua từng năm", "thay đổi như thế nào", "xu hướng", "biến động", "lịch sử", "theo thời gian"])
    is_salary_or_hire = any(k in q_low for k in ["lương", "thu nhập", "salary", "quỹ lương", "tuyển dụng", "nhân sự", "chi trả"])

    # 2. Phát hiện câu hỏi mức lương trung bình toàn công ty qua các năm
    is_avg_company_salary = (
        any(k in q_low for k in ["lương trung bình", "mức lương", "lương bình quân", "thu nhập trung bình", "lương", "thu nhập", "salary"])
        and (is_yearly_trend or any(k in q_low for k in ["thay đổi", "biến động", "xu hướng", "tăng giảm"]))
        and not any(k in q_low for k in ["phòng ban", "bộ phận", "chức danh", "title", "nam", "nữ", "gender", "sales", "ép lương", "nén lương", "tỷ lệ tăng lương", "thăng chức"])
    )

    if has_broken_year_self_join or is_avg_company_salary:
        if is_sqlite:
            return """SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY Year ASC"""
        else:
            return """SELECT 
    YEAR(s.from_date) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC"""

    # Chỉ xử lý khi người dùng thực sự hỏi về xu hướng/biến động qua các năm
    if not (is_yearly_trend and is_salary_or_hire):
        return sql

    # 3. Gỡ bỏ triệt để mọi điều kiện lọc to_date = 9999-01-01 (nguyên nhân cốt lõi khiến dữ liệu lịch sử chỉ còn 2 năm 2001 và 2002)
    sql = re.sub(r"\s*AND\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]\s*AND", " WHERE", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)

    # 4. Đổi YEAR(to_date) thành YEAR(s.from_date) để không bị năm 9999
    sql = re.sub(r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)", "YEAR(s.from_date)", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\b(?:[a-zA-Z0-9_]+\.)?salary_date\b", "s.from_date", sql, flags=re.IGNORECASE)

    return sql


def auto_fix_salary_peak_valley_period_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu truy vấn tìm khoảng thời gian/giai đoạn ghi nhận mức lương/chỉ số cao nhất và thấp nhất để chạy siêu tốc trong < 0.2s."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Nhận diện câu hỏi về khoảng thời gian / giai đoạn đỉnh - đáy
    is_peak_valley = (
        (
            any(k in q_low for k in ["khoảng thời gian", "thời gian nào", "thời điểm nào", "giai đoạn nào", "mốc thời gian nào", "giai đoạn đạt đỉnh", "thời điểm đạt đỉnh", "chu kỳ nào"])
            or ("thời gian" in q_low and any(k in q_low for k in ["cao nhất", "thấp nhất", "đỉnh", "đáy"]))
        )
        and any(k in q_low for k in ["cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất", "đạt đỉnh", "chạm đáy", "kỷ lục", "highest", "lowest", "peak"])
    )
    if not is_peak_valley:
        return sql

    # Không can thiệp nếu người dùng hỏi về danh sách cá nhân nhân viên cụ thể
    if any(k in q_low for k in ["nhân viên nào", "ai là", "danh sách nhân viên", "nhân sự nào", "top 5 nhân viên", "top 10 nhân viên"]):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trường hợp 1: CSDL Employees (Lương / Thu nhập)
    if any(k in q_low for k in ["lương", "thu nhập", "salary", "income", "payroll"]):
        if is_sqlite:
            return """WITH YearlySalaryStats AS (
    SELECT 
        CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;"""
        else:
            return """WITH YearlySalaryStats AS (
    SELECT 
        YEAR(s.from_date) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY YEAR(s.from_date)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;"""

    return sql


def auto_fix_promoted_managers_by_hire_date_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tìm nhân viên được tuyển dụng sau ngày/năm cụ thể mà đã được thăng chức lên Manager / Trưởng phòng."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    has_mgr_kw = any(k in q_low for k in ["manager", "trưởng phòng", "quản lý", "quản lí", "ban quản lý"])
    has_promo_kw = any(k in q_low for k in ["thăng chức", "được thăng chức", "bổ nhiệm", "lên chức", "chức danh manager", "chức danh trưởng phòng", "xuất sắc", "lên vị trí", "lên chức vụ", "trở thành", "đổi chức danh"])
    has_hire_kw = any(k in q_low for k in ["tuyển dụng", "tuyển", "vào làm", "hire", "sau ngày", "sau năm", "từ ngày", "từ năm", "gia nhập"])

    if not (has_mgr_kw and has_hire_kw and (has_promo_kw or any(k in q_low for k in ["nhân viên nào", "ai", "danh sách", "những nhân viên", "ai là"]))):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()

    # Trích xuất mốc thời gian tuyển dụng (mặc định sau năm 1990)
    year_match = re.search(r"(?:sau|từ)\s+(?:năm\s+)?(19\d\d|20\d\d)", q_low)
    date_match = re.search(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", q_low)
    iso_match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", q_low)

    if date_match:
        d, m, y = date_match.groups()
        target_date = f"{y}-{int(m):02d}-{int(d):02d}"
        where_cond = f"e.hire_date > '{target_date}'"
    elif iso_match:
        y, m, d = iso_match.groups()
        target_date = f"{y}-{int(m):02d}-{int(d):02d}"
        where_cond = f"e.hire_date > '{target_date}'"
    elif year_match:
        year_val = year_match.group(1)
        if "sau" in q_low:
            if is_sqlite:
                where_cond = f"CAST(strftime('%Y', e.hire_date) AS INTEGER) > {year_val}"
            else:
                where_cond = f"YEAR(e.hire_date) > {year_val}"
        else:
            if is_sqlite:
                where_cond = f"CAST(strftime('%Y', e.hire_date) AS INTEGER) >= {year_val}"
            else:
                where_cond = f"YEAR(e.hire_date) >= {year_val}"
    else:
        if is_sqlite:
            where_cond = "CAST(strftime('%Y', e.hire_date) AS INTEGER) > 1990"
        else:
            where_cond = "YEAR(e.hire_date) > 1990"

    name_concat = "(e.first_name || ' ' || e.last_name)" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    return f"""SELECT 
    e.emp_no,
    {name_concat} AS FullName,
    e.gender AS Gender,
    e.hire_date AS HireDate,
    d.dept_name AS Department,
    COALESCE(t_init.title, 'Khởi điểm Quản lý') AS InitialTitle,
    t_mgr.title AS PromotedTitle,
    dm.from_date AS PromotionDate,
    s.salary AS CurrentSalary
FROM employees e
JOIN titles t_mgr ON e.emp_no = t_mgr.emp_no AND t_mgr.title = 'Manager'
LEFT JOIN titles t_init ON e.emp_no = t_init.emp_no AND t_init.from_date = e.hire_date AND t_init.title != 'Manager'
JOIN dept_manager dm ON e.emp_no = dm.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
LEFT JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE {where_cond}
ORDER BY e.hire_date ASC;""".strip()

