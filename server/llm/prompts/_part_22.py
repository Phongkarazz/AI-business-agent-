from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s6(*, c=None, desc_label=None, eff_limit=None, is_choco_context=None, is_employees_db=None, is_lowest=None, is_multi_dept_first_dept_sal_q=None, is_single_dept=None, is_singular=None, is_sqlite=None, k=None, kws=None, limit_clause=None, m=None, metric_col=None, op=None, order_col=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, sort_dir=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_str=None, **_extra):
    if is_multi_dept_first_dept_sal_q:
        concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
        is_higher = any(k in q_low for k in ["cao hơn", "lớn hơn", "vượt", "higher", "greater"])
        sal_comp_op = ">" if is_higher else "<"
        diff_expr = "ROUND(s_curr.salary - da.AvgSalary, 2) AS SalarySurplus" if is_higher else "ROUND(da.AvgSalary - s_curr.salary, 2) AS SalaryDeficit"
        order_col = "SalarySurplus" if is_higher else "SalaryDeficit"
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN LÀM VIỆC TẠI ÍT NHẤT 2 PHÒNG BAN NHƯNG LƯƠNG HIỆN TẠI {sal_comp_op} LƯƠNG TB PHÒNG BAN ĐẦU TIÊN):
WITH FirstDept AS (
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC dùng CTE 'WITH ... AS' 3 bước:
   - CTE 1 (FirstDept): Xác định phòng ban đầu tiên của nhân viên bằng ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn.
   - CTE 2 (DeptAvg): Tính mức lương trung bình hiện hành của từng phòng ban ROUND(AVG(s.salary), 2) WHERE de.to_date = '9999-01-01' AND s.to_date = '9999-01-01'.
   - CTE 3 (MultiDept): Lọc nhân viên từng làm việc tại ít nhất 2 phòng ban HAVING COUNT(DISTINCT dept_no) >= 2.
2. BẮT BUỘC có điều kiện WHERE s_curr.salary {sal_comp_op} da.AvgSalary! TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ QUA ĐIỀU KIỆN LƯƠNG!
3. BẮT BUỘC SELECT đầy đủ các trường: e.emp_no, FullName, CurrentDepartment, CurrentSalary, FirstDepartment, FirstDeptAvgSalary, {order_col}, DepartmentCount!
4. ORDER BY {order_col} DESC, e.emp_no ASC LIMIT {req_limit}!)
"""

    # 0.99 Nhân viên từng làm việc ở ít nhất N phòng ban (kèm chức danh nếu có)
    is_multi_dept_q = (
        any(k in q_low for k in [
            "nhiều phòng ban", "nhiều phòng", "ít nhất 2 phòng", "ít nhất 2 phòng ban",
            "từ 2 phòng", "từ 2 phòng ban", "qua 2 phòng", "qua 2 phòng ban",
            "2 phòng ban", "2 phòng ban khác nhau", "2 phòng khác nhau",
            "chuyển phòng ban", "thay đổi phòng ban", "thay đổi phòng", "luân chuyển phòng", "luân chuyển công tác",
            "ít nhất hai phòng ban", "nhiều hơn một phòng ban", "nhiều hơn 1 phòng ban"
        ])
        or bool(re.search(r"(?:ít nhất|tối thiểu|từ|qua|hơn)\s*\d+\s*phòng", q_low))
    ) and any(k in q_low for k in ["phòng ban", "phòng", "department"]) and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "danh sách", "liệt kê", "employee", "employees"]) and not any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many"]) and not any(k in q_low for k in ["lương", "salary", "thu nhập", "thấp hơn", "cao hơn", "đầu tiên", "first dept", "first department"])

    if is_multi_dept_q:
        min_depts = 2
        m_dept = re.search(r"(?:ít nhất|tối thiểu|từ|qua)\s*(\d+)\s*phòng", q_low)
        if m_dept:
            try:
                min_depts = int(m_dept.group(1))
            except ValueError:
                min_depts = 2
        elif any(k in q_low for k in ["nhiều hơn một", "nhiều hơn 1"]):
            min_depts = 2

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

        title_filter = f"WHERE t.title = '{target_title}'\n" if target_title else ""
        title_comment = f"Lọc đúng chức danh t.title = '{target_title}'" if target_title else "Nếu không chỉ định chức danh, lấy chức danh hiện tại của nhân viên"
        concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"

        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN TỪNG LÀM VIỆC Ở ÍT NHẤT {min_depts} PHÒNG BAN KHÁC NHAU):
SELECT 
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
{title_filter}GROUP BY e.emp_no, FullName, t.title, d.dept_name
HAVING COUNT(DISTINCT de.dept_no) >= {min_depts}
ORDER BY DepartmentCount DESC, e.emp_no ASC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. Đếm số lượng phòng ban từng làm việc bằng COUNT(DISTINCT de.dept_no) từ bảng lịch sử dept_emp de và lọc HAVING COUNT(DISTINCT de.dept_no) >= {min_depts}!
2. Lấy chức danh hiện tại từ bảng titles t với điều kiện t.to_date = '9999-01-01'. {title_comment}!
3. Lấy phòng ban hiện tại từ de_curr.to_date = '9999-01-01' và departments d!
4. BẮT BUỘC dùng LIMIT {req_limit} để tối ưu tốc độ truy vấn!)
"""

    # 0.999 Nhân sự có mức lương thuộc top X% công ty nhưng số năm gắn bó dưới Y năm
    is_top_sal_low_tenure_q = (
        any(k in q_low for k in ["nhân sự", "nhân viên", "người", "ai", "danh sách", "liệt kê"])
        and any(k in q_low for k in ["mức lương", "lương", "salary", "thu nhập"])
        and any(k in q_low for k in ["top", "cao nhất", "thuộc top"])
        and any(k in q_low for k in ["%", "phần trăm", "toàn công ty", "công ty"])
        and any(k in q_low for k in ["gắn bó", "thâm niên", "cống hiến", "years of service", "làm việc", "công tác"])
        and any(k in q_low for k in ["dưới", "ít hơn", "nhỏ hơn", "chưa quá", "không quá", "tối đa", "ngắn nhất", "<"])
    )
    if is_top_sal_low_tenure_q:
        concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
        tenure_expr = (
            "ROUND((julianday(CASE WHEN de.to_date = '9999-01-01' THEN '2002-08-01' ELSE de.to_date END) - julianday(e.hire_date)) / 365.25, 1)"
            if is_sqlite else
            "ROUND(DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25, 1)"
        )
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN SỰ LƯƠNG THUỘC TOP % CÔNG TY NHƯNG SỐ NĂM GẮN BÓ DƯỚI N NĂM, KÈM PHÒNG BAN VÀ CHỨC DANH):
WITH TopPercentileActive AS (
    SELECT 
        e.emp_no,
        {concat_expr} AS FullName,
        d.dept_name AS Department,
        t.title AS Title,
        s.salary AS Salary,
        {tenure_expr} AS YearsOfService,
        PERCENT_RANK() OVER (ORDER BY s.salary) AS SalaryPercentile
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
    JOIN departments d ON de.dept_no = d.dept_no
    JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
)
SELECT 
    emp_no,
    FullName,
    Department,
    Title,
    Salary,
    YearsOfService,
    ROUND(SalaryPercentile * 100, 1) AS SalaryPercentile
FROM TopPercentileActive
WHERE SalaryPercentile >= 0.90
  AND (YearsOfService < 2.0 OR YearsOfService <= 3.0)
ORDER BY YearsOfService ASC, Salary DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC lấy danh sách cá nhân nhân sự (emp_no, FullName), kèm phòng ban (Department) và chức danh (Title).
2. Dùng PERCENT_RANK() OVER (ORDER BY s.salary) >= 0.90 để lọc top 10% lương cao nhất.
3. Tính thâm niên gắn bó bằng DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25.
4. TUYỆT ĐỐI CẤM GROUP BY t.title để tính trung bình thâm niên chức danh! Phải trả về từng nhân sự cụ thể!)
"""

    # 1.0.0.1 Nhân viên tuyển dụng sau ngày/năm cụ thể được thăng chức lên Manager / Trưởng phòng
    if any(k in q_low for k in ["manager", "trưởng phòng", "quản lý", "quản lí", "ban quản lý"]) \
       and any(k in q_low for k in ["thăng chức", "bổ nhiệm", "đổi chức danh", "lên chức", "lên vị trí", "lên chức vụ", "xuất sắc", "trở thành"]) \
       and any(k in q_low for k in ["tuyển dụng", "tuyển", "vào làm", "hire", "sau ngày", "sau năm", "từ ngày", "từ năm", "gia nhập"]):
        date_match = re.search(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", q_low)
        iso_match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", q_low)
        year_match = re.search(r"(?:sau|từ)\s+(?:năm\s+)?(19\d\d|20\d\d)", q_low)

        if date_match:
            d, m, y = date_match.groups()
            target_date = f"{y}-{int(m):02d}-{int(d):02d}"
            where_filter = f"e.hire_date > '{target_date}'"
        elif iso_match:
            y, m, d = iso_match.groups()
            target_date = f"{y}-{int(m):02d}-{int(d):02d}"
            where_filter = f"e.hire_date > '{target_date}'"
        elif year_match:
            y_val = year_match.group(1)
            if "sau" in q_low:
                where_filter = f"YEAR(e.hire_date) > {y_val}"
            else:
                where_filter = f"YEAR(e.hire_date) >= {y_val}"
        else:
            where_filter = "YEAR(e.hire_date) > 1990"

        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN TUYỂN DỤNG SAU MỐC THỜI GIAN ĐƯỢC THĂNG CHỨC LÊN MANAGER / TRƯỞNG PHÒNG):
SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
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
WHERE {where_filter}
ORDER BY e.hire_date ASC;
(CẢNH BÁO BẮT BUỘC:
1. Lấy thông tin cá nhân nhân viên từ employees e (emp_no, FullName, Gender, HireDate).
2. JOIN titles t_mgr với điều kiện t_mgr.title = 'Manager' để xác định chức vụ Manager.
3. JOIN dept_manager dm và departments d để lấy tên phòng ban.
4. Lọc ngày tuyển dụng: WHERE {where_filter}.
5. TUYỆT ĐỐI KHÔNG GROUP BY theo năm hay chuyển thành câu hỏi xu hướng bổ nhiệm/tuyển dụng chung!)
"""

    # 1. Câu hỏi liên quan đến chức danh (Title)
    is_asking_individual = (
        any(k in q_low for k in ["danh sách", "liệt kê", "ai là", "họ và tên", "từng nhân viên", "những nhân viên", "các nhân viên", "list", "nhân viên nào"])
        and not any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "phân bổ", "phân bố", "cơ cấu", "số lượng nhân sự theo", "nhân sự theo", "nhân viên theo", "bổ nhiệm"])
    )
    return _sp_compute_targeted_hint_raw_s7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

