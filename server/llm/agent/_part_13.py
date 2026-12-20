from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_multi_dept_employees_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu truy vấn liệt kê nhân viên từng làm việc ở nhiều phòng ban (>= 2 phòng ban),
    kèm theo chức danh hiện tại và phòng ban hiện tại (nếu có yêu cầu chức danh như Senior Engineer, Engineer, v.v.).
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    if any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many"]):
        return sql

    # Guard: Tuyệt đối không can thiệp nếu câu hỏi so sánh lương hoặc phòng ban đầu tiên
    if any(k in q_low for k in ["lương", "salary", "thu nhập", "thấp hơn", "cao hơn", "đầu tiên", "first dept", "first department"]):
        return sql

    # Nhận diện câu hỏi về nhân viên từng làm việc qua nhiều phòng ban
    has_multi_dept_kw = (
        any(k in q_low for k in [
            "nhiều phòng ban", "nhiều phòng", "ít nhất 2 phòng", "ít nhất 2 phòng ban",
            "từ 2 phòng", "từ 2 phòng ban", "qua 2 phòng", "qua 2 phòng ban",
            "2 phòng ban", "2 phòng ban khác nhau", "2 phòng khác nhau",
            "chuyển phòng ban", "luân chuyển phòng", "luân chuyển công tác",
            "ít nhất hai phòng ban", "nhiều hơn một phòng ban", "nhiều hơn 1 phòng ban"
        ])
        or bool(re.search(r"(?:ít nhất|tối thiểu|từ|qua|hơn)\s*\d+\s*phòng", q_low))
    )
    has_emp_kw = any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "danh sách", "liệt kê", "employee", "employees"])
    has_dept_kw = any(k in q_low for k in ["phòng ban", "phòng", "department"])

    if not (has_multi_dept_kw and has_emp_kw and has_dept_kw):
        return sql

    # Trích xuất số phòng ban tối thiểu (mặc định là 2)
    min_depts = 2
    m_dept = re.search(r"(?:ít nhất|tối thiểu|từ|qua)\s*(\d+)\s*phòng", q_low)
    if m_dept:
        try:
            min_depts = int(m_dept.group(1))
        except ValueError:
            min_depts = 2
    elif any(k in q_low for k in ["nhiều hơn một", "nhiều hơn 1"]):
        min_depts = 2

    # Nhận diện chức danh mục tiêu nếu có
    title_map = [
        (["senior engineer", "kỹ sư cao cấp", "senior dev"], "Senior Engineer"),
        (["senior staff", "nhân viên cao cấp"], "Senior Staff"),
        (["assistant engineer", "trợ lý kỹ sư"], "Assistant Engineer"),
        (["technique leader", "technical leader", "tech lead", "trưởng nhóm kỹ thuật", "trưởng kỹ thuật"], "Technique Leader"),
        (["engineer", "kỹ sư"], "Engineer"),
        (["manager", "trưởng phòng", "quản lý"], "Manager"),
        (["staff", "chuyên viên"], "Staff"),
    ]
    target_title = None
    for kws, t_name in title_map:
        if any(k in q_low for k in kws):
            target_title = t_name
            break

    req_limit = extract_requested_limit(user_query) or 10
    is_sqlite = "sqlite" in (dialect or "").lower()
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

    lowered_sql = (sql or "").lower()
    select_part = lowered_sql.split("from")[0] if "from" in lowered_sql else lowered_sql
    has_necessary_tables = all(tbl in lowered_sql for tbl in ["employees", "titles", "dept_emp", "departments"])
    has_having_dept_count = "having" in lowered_sql and ("count" in lowered_sql)
    has_select_dept_count = any(k in select_part for k in ["departmentcount", "dept_count", "department_count", "count("])
    has_title_filter = (target_title is None) or (target_title.lower() in lowered_sql)
    has_current_filter = "9999-01-01" in lowered_sql
    has_leak = any(k in lowered_sql for k in ["datediff", "yearsofservice", "hireyear"])

    is_broken = (
        not has_necessary_tables 
        or not has_having_dept_count 
        or not has_select_dept_count
        or not has_title_filter 
        or not has_current_filter 
        or has_leak 
        or not sql
    )

    if is_broken:
        title_where = f"WHERE t.title = '{target_title}'\n" if target_title else ""
        return f"""SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    t.title AS CurrentTitle,
    d.dept_name AS CurrentDepartment,
    COUNT(DISTINCT de.dept_no) AS DepartmentCount
FROM employees e
JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
JOIN dept_emp de ON e.emp_no = de.emp_no
JOIN dept_emp de_curr ON e.emp_no = de_curr.emp_no AND de_curr.to_date = '9999-01-01'
JOIN departments d ON de_curr.dept_no = d.dept_no
{title_where}GROUP BY e.emp_no, FullName, t.title, d.dept_name
HAVING COUNT(DISTINCT de.dept_no) >= {min_depts}
ORDER BY DepartmentCount DESC, e.emp_no ASC
LIMIT {req_limit};""".strip()

    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip(";").strip() + f" LIMIT {req_limit};"

    return sql


def auto_fix_dept_size_min_max_query(sql: str, user_query: str) -> str:
    """Tự động chuẩn hóa câu hỏi về quy mô nhân sự phòng ban lớn nhất và/hoặc nhỏ nhất.
    Khi người dùng hỏi phòng ban có quy mô lớn nhất VÀ nhỏ nhất, BẮT BUỘC chỉ xuất ra đúng 2 phòng ban tương ứng với 2 cực trị (lớn nhất & nhỏ nhất),
    tránh xuất toàn bộ danh sách các phòng ban gây loãng thông tin và sai lệch yêu cầu của người dùng.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    # Guard 1: Tuyệt đối không can thiệp nếu là câu hỏi có ngưỡng số lượng (vd: "ít nhất 2 phòng ban", "từ 2 phòng", "trên 100 người")
    if re.search(r"(?:ít nhất|tối thiểu|từ|trên|nhiều hơn|hơn)\s+\d+", q_low):
        return sql

    # Guard 2: Tuyệt đối không can thiệp nếu là câu hỏi liệt kê danh sách cá nhân nhân viên hoặc chức danh
    if any(k in q_low for k in ["liệt kê", "danh sách", "những nhân viên", "các nhân viên", "nhân viên nào", "ai là", "từng làm", "chức danh", "title", "senior", "engineer", "staff", "manager", "leader"]):
        return sql

    is_min_max_size = (
        any(k in q_low for k in ["quy mô", "nhân sự", "số lượng", "headcount", "đông nhất", "ít nhân sự nhất", "ít nhân viên nhất", "ít người nhất"])
        and any(k in q_low for k in ["lớn nhất", "nhỏ nhất", "cao nhất", "thấp nhất", "đông nhất"])
        and any(k in q_low for k in ["phòng ban", "phòng", "department", "các phòng", "đơn vị"])
        and not any(k in q_low for k in ["lương", "salary", "thu nhập", "chênh lệch lương", "khoảng cách lương"])
    )
    if not is_min_max_size:
        return sql

    has_largest = any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "đông nhất", "largest", "highest", "most"])
    has_smallest = any(k in q_low for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "smallest", "lowest", "least"])

    # 1. Trường hợp hỏi CẢ HAI cực trị (lớn nhất VÀ nhỏ nhất) -> BẮT BUỘC chỉ xuất ra đúng 2 phòng ban!
    if has_largest and has_smallest:
        return """WITH DeptHeadcount AS (
    SELECT 
        d.dept_name AS Department,
        COUNT(DISTINCT de.emp_no) AS Headcount
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department, 
    Headcount
FROM DeptHeadcount
WHERE Headcount = (SELECT MAX(Headcount) FROM DeptHeadcount)
   OR Headcount = (SELECT MIN(Headcount) FROM DeptHeadcount)
ORDER BY Headcount DESC;""".strip()

    # 2. Trường hợp CHỈ hỏi phòng ban lớn nhất / đông nhất
    elif has_largest and not has_smallest:
        return """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount DESC
LIMIT 1;""".strip()

    # 3. Trường hợp CHỈ hỏi phòng ban nhỏ nhất / ít nhất
    elif has_smallest and not has_largest:
        return """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount ASC
LIMIT 1;""".strip()

    return sql

