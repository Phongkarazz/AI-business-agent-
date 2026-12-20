from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_recent_manager_gender_promotion_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi so sánh số lượng / tỷ lệ nhân sự nam và nữ được thăng chức / bổ nhiệm
    lên các vị trí quản lý (Manager) trong N năm gần nhất (ví dụ 5 năm gần nhất).
    Đảm bảo luôn lọc đúng mốc thời gian tương đối so với MAX(from_date) của dept_manager và không bao giờ
    bị 0 dòng dữ liệu hay lấy toàn bộ 24 quản lý trong lịch sử.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_mgr_promo = (
        any(k in q_low for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý"])
        and any(k in q_low for k in ["nam", "nữ", "giới tính", "gender"])
        and any(k in q_low for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"])
    )
    if not is_mgr_promo:
        return sql

    # Trích xuất số năm gần nhất (mặc định 5 năm -> offset 4)
    m_y = re.search(r"(\d+)\s*năm", q_low)
    n_years = int(m_y.group(1)) if m_y else 5
    year_offset = max(0, n_years - 1)

    has_dept_in_q = any(k in q_low for k in ["phòng ban", "từng phòng", "mỗi phòng", "department", "bộ phận"])

    is_sqlite = "sqlite" in (dialect or "").lower()
    if is_sqlite:
        year_filter = f"CAST(strftime('%Y', dm.from_date) AS INTEGER) >= (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) FROM dept_manager) - {year_offset}"
        year_select = "CAST(strftime('%Y', dm.from_date) AS INTEGER) AS Year"
        year_group = "CAST(strftime('%Y', dm.from_date) AS INTEGER)"
    else:
        year_filter = f"YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - {year_offset}"
        year_select = "YEAR(dm.from_date) AS Year"
        year_group = "YEAR(dm.from_date)"

    if has_dept_in_q:
        return f"""SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
WHERE {year_filter}
GROUP BY d.dept_name
ORDER BY TotalManagers DESC, d.dept_name;""".strip()
    if is_sqlite:
        return f"""WITH RECURSIVE YearRange AS (
    SELECT (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) - {year_offset} FROM dept_manager) AS Year
    UNION ALL
    SELECT Year + 1 FROM YearRange WHERE Year < (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) FROM dept_manager)
),
ManagerPromotions AS (
    SELECT 
        CAST(strftime('%Y', dm.from_date) AS INTEGER) AS PromoYear,
        SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
        SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
        COUNT(*) AS TotalManagers
    FROM dept_manager dm
    JOIN employees e ON dm.emp_no = e.emp_no
    WHERE CAST(strftime('%Y', dm.from_date) AS INTEGER) >= (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) FROM dept_manager) - {year_offset}
    GROUP BY CAST(strftime('%Y', dm.from_date) AS INTEGER)
)
SELECT 
    yr.Year,
    COALESCE(mp.MaleManagers, 0) AS MaleManagers,
    COALESCE(mp.FemaleManagers, 0) AS FemaleManagers,
    COALESCE(mp.TotalManagers, 0) AS TotalManagers,
    COALESCE(ROUND(mp.MaleManagers * 100.0 / NULLIF(mp.TotalManagers, 0), 1), 0.0) AS MalePct,
    COALESCE(ROUND(mp.FemaleManagers * 100.0 / NULLIF(mp.TotalManagers, 0), 1), 0.0) AS FemalePct
FROM YearRange yr
LEFT JOIN ManagerPromotions mp ON yr.Year = mp.PromoYear
ORDER BY yr.Year ASC;""".strip()
    else:
        return f"""WITH RECURSIVE YearRange AS (
    SELECT (SELECT MAX(YEAR(from_date)) - {year_offset} FROM dept_manager) AS Year
    UNION ALL
    SELECT Year + 1 FROM YearRange WHERE Year < (SELECT MAX(YEAR(from_date)) FROM dept_manager)
),
ManagerPromotions AS (
    SELECT 
        YEAR(dm.from_date) AS PromoYear,
        SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
        SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
        COUNT(*) AS TotalManagers
    FROM dept_manager dm
    JOIN employees e ON dm.emp_no = e.emp_no
    WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - {year_offset}
    GROUP BY YEAR(dm.from_date)
)
SELECT 
    yr.Year,
    COALESCE(mp.MaleManagers, 0) AS MaleManagers,
    COALESCE(mp.FemaleManagers, 0) AS FemaleManagers,
    COALESCE(mp.TotalManagers, 0) AS TotalManagers,
    COALESCE(ROUND(mp.MaleManagers * 100.0 / NULLIF(mp.TotalManagers, 0), 1), 0.0) AS MalePct,
    COALESCE(ROUND(mp.FemaleManagers * 100.0 / NULLIF(mp.TotalManagers, 0), 1), 0.0) AS FemalePct
FROM YearRange yr
LEFT JOIN ManagerPromotions mp ON yr.Year = mp.PromoYear
ORDER BY yr.Year ASC;""".strip()


def auto_fix_department_share_in_company_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa câu hỏi tính tổng chi phí lương công ty và tỷ lệ phần trăm một phòng ban cụ thể chiếm trong tổng chi phí đó."""
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_dept_share_query = (
        any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng", "đóng góp bao nhiêu"])
        and any(k in q_low for k in ["tổng chi phí", "tổng quỹ lương", "tổng lương", "toàn công ty", "trong tổng"])
        and any(k in q_low for k in ["production", "sales", "development", "marketing", "research", "finance", "customer service", "quality management", "human resources", "sản xuất", "kinh doanh", "phát triển", "tiếp thị", "nghiên cứu", "tài chính", "nhân sự"])
    )
    if not is_dept_share_query:
        return sql

    target_dept = "Production"
    for k_d, v_d in [
        ("production", "Production"), ("sản xuất", "Production"),
        ("sales", "Sales"), ("kinh doanh", "Sales"), ("bán hàng", "Sales"),
        ("development", "Development"), ("phát triển", "Development"),
        ("marketing", "Marketing"), ("tiếp thị", "Marketing"),
        ("research", "Research"), ("nghiên cứu", "Research"),
        ("finance", "Finance"), ("tài chính", "Finance"),
        ("customer service", "Customer Service"), ("chăm sóc khách hàng", "Customer Service"),
        ("quality management", "Quality Management"), ("quản lý chất lượng", "Quality Management"),
        ("human resources", "Human Resources"), ("nhân sự", "Human Resources")
    ]:
        if k_d in q_low:
            target_dept = v_d
            break

    # Kiểm tra xem SQL đã lọc đúng phòng ban target và có cột Percentage / Tỷ lệ chưa
    sql_low = (sql or "").lower()
    has_target_dept = target_dept.lower() in sql_low
    has_pct = any(k in sql_low for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ"]) and ("*" in sql_low or "/" in sql_low)
    has_tot_sal = any(k in sql_low for k in ["totalcompanysalary", "companytotal", "totalsalarybudget", "total_salary_budget", "totalsalaries"])

    if has_target_dept and has_pct and has_tot_sal and "union all" in sql_low:
        return sql

    return f"""WITH DeptSalaries AS (
    SELECT 
        d.dept_name AS Department,
        COUNT(DISTINCT de.emp_no) AS Headcount,
        SUM(s.salary) AS TotalSalary
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
),
CompanyStats AS (
    SELECT SUM(TotalSalary) AS TotalCompanySalary FROM DeptSalaries
)
SELECT 
    d.Department,
    d.Headcount,
    d.TotalSalary,
    c.TotalCompanySalary,
    ROUND(d.TotalSalary * 100.0 / c.TotalCompanySalary, 2) AS Percentage
FROM DeptSalaries d
CROSS JOIN CompanyStats c
WHERE d.Department = '{target_dept}'
UNION ALL
SELECT 
    'Các phòng ban còn lại' AS Department,
    SUM(d.Headcount) AS Headcount,
    SUM(d.TotalSalary) AS TotalSalary,
    MAX(c.TotalCompanySalary) AS TotalCompanySalary,
    ROUND(SUM(d.TotalSalary) * 100.0 / MAX(c.TotalCompanySalary), 2) AS Percentage
FROM DeptSalaries d
CROSS JOIN CompanyStats c
WHERE d.Department != '{target_dept}';"""


def auto_fix_department_avg_salary_threshold_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động sửa lỗi dùng WHERE s.salary thay vì HAVING AVG(s.salary) khi hỏi lọc phòng ban theo ngưỡng lương trung bình."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()
    is_dept_avg_threshold = (
        any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "department"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", ">=", "<=", "above", "below", "over", "greater than", "less than"])
        and not any(k in q_low for k in ["so sánh", "đối chiếu", "vs", "giữa", "chiếm bao nhiêu", "tỷ trọng", "phần trăm trong tổng"])
    )
    if not is_dept_avg_threshold:
        return sql

    # Trích xuất ngưỡng tiền
    thresh_val = 70000
    thresh_match = re.search(r'[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(?:k|nghìn|ngàn|usd|\$))?', q_low)
    if thresh_match:
        raw_t = thresh_match.group(1).replace(",", "").replace(".", "")
        try:
            val_t = float(raw_t)
            if val_t < 1000 and any(k in q_low for k in ["k", "nghìn", "ngàn"]):
                val_t *= 1000
            thresh_val = int(val_t)
        except Exception:
            pass

    op = "<" if any(k in q_low for k in ["dưới", "thấp hơn", "nhỏ hơn", "<", "<=", "below", "less than", "under"]) else ">"

    sql_low = sql.lower()
    has_wrong_where = bool(re.search(r"where[^\n;]*\bsalary\s*[><=]", sql_low))
    missing_having = "having" not in sql_low
    missing_avg_col = "avgsalary" not in sql_low and "avg(" not in sql_low
    missing_current = "9999-01-01" not in sql_low
    lacks_dept_join = "dept_emp" not in sql_low or "departments" not in sql_low

    if has_wrong_where or missing_having or missing_avg_col or missing_current or lacks_dept_join:
        return f"""SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
HAVING AvgSalary {op} {thresh_val}
ORDER BY AvgSalary DESC;"""

    return sql


def auto_fix_payroll_query(sql: str, user_query: str) -> str:
    """Tự động phát hiện và khắc phục lỗi mô hình AI dùng COUNT thay vì SUM(s.salary) khi người dùng hỏi về quỹ lương phòng ban hoặc theo năm."""
    if not sql or not user_query:
        return sql
    q_low = user_query.lower()

    # Bỏ qua nếu câu hỏi về tỷ trọng của một phòng ban cụ thể trong tổng chi phí
    is_dept_share_query = (
        any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng"])
        and any(k in q_low for k in ["production", "sales", "development", "marketing", "research", "finance", "customer service", "quality management", "human resources", "sản xuất", "kinh doanh", "phát triển", "tiếp thị", "nghiên cứu", "tài chính", "nhân sự"])
    )
    if is_dept_share_query:
        return sql

    is_payroll_query = any(k in q_low for k in ["quỹ lương", "ngân sách lương", "tổng chi trả lương", "chi phí lương", "tổng mức lương", "tổng lương", "tổng thu nhập"]) or (
        any(k in q_low for k in ["mức lương", "lương", "salary", "thu nhập"]) and any(k in q_low for k in ["phòng ban", "phòng", "department"]) and any(k in q_low for k in ["xu hướng", "thay đổi", "biến động", "qua các năm", "theo năm", "hàng năm"])
    )
    if not is_payroll_query:
        return sql

    # Bỏ qua nếu là câu hỏi Top N phòng ban có tổng quỹ lương cao nhất (được auto_fix_department_top_payroll_query xử lý toàn diện)
    if any(k in q_low for k in ["top", "cao nhất", "nhiều nhất"]) and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"]):
        return sql

    # Xử lý trường hợp hỏi xu hướng qua các năm
    is_yearly_trend = any(k in q_low for k in ["qua các năm", "theo năm", "hàng năm", "biến động", "xu hướng", "thay đổi"])
    is_per_dept = any(k in q_low for k in ["phòng ban", "phòng", "department", "từng phòng ban", "các phòng"])

    if is_yearly_trend and is_per_dept:
        lowered_sql = sql.lower()
        # Nếu SQL bị lỗi Past/Current hoặc thiếu Year hoặc lọc to_date = 9999-01-01
        if "year(" not in lowered_sql or "salary change" in lowered_sql or "past" in lowered_sql or "9999-01-01" in lowered_sql:
            sql = """SELECT 
    YEAR(s.from_date) AS Year,
    d.dept_name AS Department,
    SUM(s.salary) AS TotalSalaryBudget,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
JOIN salaries s ON de.emp_no = s.emp_no AND s.from_date BETWEEN de.from_date AND de.to_date
GROUP BY YEAR(s.from_date), d.dept_name
ORDER BY Year ASC, Department ASC"""
            return sql

    elif is_yearly_trend:
        # Gỡ bỏ lọc to_date = 9999-01-01
        sql = re.sub(r"\s*AND\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)
        sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]\s*AND", " WHERE", sql, flags=re.IGNORECASE)
        sql = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", sql, flags=re.IGNORECASE)
        # Đổi YEAR(to_date) thành YEAR(s.from_date)
        sql = re.sub(r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)", "YEAR(s.from_date)", sql, flags=re.IGNORECASE)
        sql = re.sub(r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?from_date\s*\)", "YEAR(s.from_date)", sql, flags=re.IGNORECASE)
        if "from_date" not in sql.lower():
            sql = """SELECT 
    YEAR(s.from_date) AS Year,
    SUM(s.salary) AS TotalSalaryBudget,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC"""
            return sql

    # Kiểm tra xem SQL có bị thiếu SUM(s.salary) hoặc dùng nhầm COUNT(...)
    has_sum_salary = "sum(s.salary)" in sql.lower() or "sum(salary)" in sql.lower()
    if not has_sum_salary:
        # Nếu có COUNT(...) thì thay bằng SUM(s.salary) AS TotalSalaryBudget
        if re.search(r"COUNT\s*\([^)]*\)", sql, re.IGNORECASE):
            sql = re.sub(
                r"COUNT\s*\([^)]*\)\s*(?:AS\s+[a-zA-Z0-9_]+)?",
                "SUM(s.salary) AS TotalSalaryBudget",
                sql,
                count=1,
                flags=re.IGNORECASE
            )
        # Đảm bảo có JOIN salaries s
        if not re.search(r"\b(?:JOIN|FROM)\s+salaries\b", sql, re.IGNORECASE):
            if re.search(r"\bJOIN\s+dept_emp\s+de\b[^\n]*", sql, re.IGNORECASE):
                sql = re.sub(
                    r"(\bJOIN\s+dept_emp\s+de\b[^\n]*)",
                    r"\1\nJOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'",
                    sql,
                    count=1,
                    flags=re.IGNORECASE
                )
            elif re.search(r"\bFROM\s+departments\s+d\b", sql, re.IGNORECASE):
                sql = re.sub(
                    r"(\bFROM\s+departments\s+d\b)",
                    r"\1\nJOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'\nJOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'",
                    sql,
                    count=1,
                    flags=re.IGNORECASE
                )
        # Cập nhật ORDER BY nếu ORDER BY theo alias cũ hoặc count
        if re.search(r"ORDER\s+BY\s+[a-zA-Z0-9_.]+(?:\([^)]*\))?\s+DESC", sql, re.IGNORECASE):
            sql = re.sub(
                r"ORDER\s+BY\s+[a-zA-Z0-9_.]+(?:\([^)]*\))?\s+DESC",
                "ORDER BY TotalSalaryBudget DESC",
                sql,
                flags=re.IGNORECASE
            )
    return sql

