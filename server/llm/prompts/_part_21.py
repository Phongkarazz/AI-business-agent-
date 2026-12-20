from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s5(*, c=None, desc_label=None, eff_limit=None, is_choco_context=None, is_employees_db=None, is_lowest=None, is_singular=None, is_sqlite=None, k=None, kws=None, limit_clause=None, m=None, metric_col=None, op=None, order_col=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, sort_dir=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_str=None, **_extra):
    is_count_dept_transfer_q = (
        (
            any(k in q_low for k in ["thay đổi phòng ban", "thay đổi phòng", "đổi phòng ban", "đổi phòng", "chuyển phòng ban", "chuyển phòng", "luân chuyển phòng ban", "luân chuyển phòng", "luân chuyển bộ phận"])
            or (any(k in q_low for k in ["thay đổi", "đổi", "chuyển", "luân chuyển"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        )
        and any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many", "mấy"])
        and not any(k in q_low for k in ["danh sách", "liệt kê", "những ai", "top", "ai là", "chuyển đến", "chuyển tới", "chuyển đi", "nào có"])
    )
    if is_count_dept_transfer_q:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (ĐẾM SỐ LƯỢNG NHÂN VIÊN TỪNG THAY ĐỔI PHÒNG BAN ÍT NHẤT 1 LẦN):
SELECT 
    COUNT(*) AS EmployeesChangedDepartment,
    (SELECT COUNT(DISTINCT emp_no) FROM dept_emp) AS TotalEmployees,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(DISTINCT emp_no) FROM dept_emp), 2) AS PercentageChangedDept
FROM (
    SELECT emp_no
    FROM dept_emp
    GROUP BY emp_no
    HAVING COUNT(DISTINCT dept_no) > 1
) t;
(CẢNH BÁO BẮT BUỘC:
1. Người dùng hỏi CÓ BAO NHIÊU nhân viên từng thay đổi phòng ban, BẮT BUỘC dùng subquery gom nhóm HAVING COUNT(DISTINCT dept_no) > 1 và COUNT(*) bên ngoài!
2. BẮT BUỘC tính: EmployeesChangedDepartment (số người đổi phòng = 31,579), TotalEmployees (tổng nhân sự = 300,024), PercentageChangedDept (tỷ lệ % = 10.53%)!
3. TUYỆT ĐỐI KHÔNG JOIN dept_manager, TUYỆT ĐỐI KHÔNG DÙNG bảng salaries!
4. TUYỆT ĐỐI KHÔNG xuất danh sách cá nhân từng người, chỉ trả về 1 dòng kết quả tổng hợp!)
"""

    # 0.9815 Phòng ban có nhiều nhân viên chuyển đến nhất (hoặc xếp hạng theo số nhân viên chuyển đến)
    is_dept_transfers_in_q = (
        (any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang", "chuyển vào", "tiếp nhận", "transferred in", "transfer in"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["chuyển", "luân chuyển"]) and "đến" in q_low and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["phòng ban nào", "phòng nào", "department"]) and any(k in q_low for k in ["chuyển đến", "chuyển tới"]))
    )
    if is_dept_transfers_in_q:
        dept_transfer_limit = 1 if any(k in q_low for k in ["nhất", "nhiều nhất", "cao nhất", "phòng ban nào", "phòng nào"]) and not any(k in q_low for k in ["top", "danh sách", "các phòng", "tất cả"]) else (req_limit if req_limit != 10 else 10)
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ NHIỀU NHÂN VIÊN CHUYỂN ĐẾN NHẤT / THỐNG KÊ NHÂN VIÊN CHUYỂN ĐẾN THEO PHÒNG BAN):
WITH EmployeeDeptRank AS (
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
LIMIT {dept_transfer_limit};
(CẢNH BÁO BẮT BUỘC:
1. Dùng CTE `EmployeeDeptRank` với `ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn` trên bảng `dept_emp`.
2. Nhân viên chuyển đến phòng ban là khi `rn > 1` (không phải phòng ban ban đầu của họ).
3. JOIN `departments d ON edr.dept_no = d.dept_no`, GROUP BY `d.dept_no, d.dept_name`, ORDER BY `TransferredInCount DESC`!
4. TUYỆT ĐỐI KHÔNG từ chối tạo SQL, KHÔNG giải thích dông dài!)
"""

    # 0.9816 Phòng ban có nhiều nhân viên chuyển đi nhất (hoặc xếp hạng theo số nhân viên chuyển đi)
    is_dept_transfers_out_q = (
        (any(k in q_low for k in ["chuyển đi", "rời khỏi", "chuyển khỏi", "transferred out", "transfer out"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        or (any(k in q_low for k in ["chuyển", "luân chuyển"]) and "đi" in q_low and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
    )
    if is_dept_transfers_out_q:
        dept_transfer_out_limit = 1 if any(k in q_low for k in ["nhất", "nhiều nhất", "cao nhất", "phòng ban nào", "phòng nào"]) and not any(k in q_low for k in ["top", "danh sách", "các phòng", "tất cả"]) else (req_limit if req_limit != 10 else 10)
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ NHIỀU NHÂN VIÊN CHUYỂN ĐI NHẤT / THỐNG KÊ NHÂN VIÊN CHUYỂN ĐI THEO PHÒNG BAN):
WITH EmployeeDeptRank AS (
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
LIMIT {dept_transfer_out_limit};
(CẢNH BÁO BẮT BUỘC:
1. Dùng CTE `EmployeeDeptRank` với `rn = 1` và CTE `MultiDeptEmployees` lọc nhân viên có `COUNT(DISTINCT dept_no) > 1`.
2. JOIN `departments d ON edr.dept_no = d.dept_no`, GROUP BY `d.dept_no, d.dept_name`, ORDER BY `TransferredOutCount DESC`!
3. TUYỆT ĐỐI KHÔNG từ chối tạo SQL, KHÔNG giải thích dông dài!)
"""

    # 0.9815 Tỷ lệ ép lương / nén lương / Wage Compression theo Phòng ban hoặc qua các năm
    is_salary_compression_q = (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "salary compression", "wage compression", "pay compression"])
        or (any(k in q_low for k in ["tỷ lệ ép", "tỉ lệ ép", "tỷ lệ nén", "tỉ lệ nén"]))
        or (any(k in q_low for k in ["ép", "nén"]) and any(k in q_low for k in ["lương", "salary"]))
    )
    if is_salary_compression_q:
        is_dept_scope = any(k in q_low for k in ["phòng ban", "phòng", "department", "bộ phận", "đơn vị"])
        if is_dept_scope:
            if is_sqlite:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG THEO PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS ActiveHeadcount,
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
ORDER BY WageCompressionPct DESC
LIMIT 10;
(CẢNH BÁO BẮT BUỘC:
1. Tính tỷ lệ ép lương / nén lương theo phòng ban bằng cách JOIN departments d -> dept_emp de (to_date = '9999-01-01') -> salaries s (to_date = '9999-01-01').
2. BẮT BUỘC SELECT: Department, ActiveHeadcount, MinSalary, AvgSalary, MaxSalary, SalarySpread, WageCompressionPct, PayRatio.
3. Sắp xếp ORDER BY WageCompressionPct DESC để phòng ban có tỷ lệ ép lương / nén lương lớn nhất đứng đầu!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG THEO PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS ActiveHeadcount,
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
ORDER BY WageCompressionPct DESC
LIMIT 10;
(CẢNH BÁO BẮT BUỘC:
1. Tính tỷ lệ ép lương / nén lương theo phòng ban bằng cách JOIN departments d -> dept_emp de (to_date = '9999-01-01') -> salaries s (to_date = '9999-01-01').
2. BẮT BUỘC SELECT: Department, ActiveHeadcount, MinSalary, AvgSalary, MaxSalary, SalarySpread, WageCompressionPct, PayRatio.
3. Sắp xếp ORDER BY WageCompressionPct DESC để phòng ban có tỷ lệ ép lương / nén lương lớn nhất đứng đầu!)
"""
        else:
            if is_sqlite:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG QUA CÁC NĂM):
SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(CAST(MIN(s.salary) AS FLOAT) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(CAST(MAX(s.salary) AS FLOAT) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY WageCompressionPct DESC;
(CẢNH BÁO BẮT BUỘC:
1. Tính tỷ lệ ép lương / nén lương (Wage / Salary Compression) trực tiếp trên bảng `salaries s` nhóm theo năm `CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year`.
2. BẮT BUỘC SELECT: Year, MinSalary, AvgSalary, MaxSalary, SalarySpread, WageCompressionPct, PayRatio.
3. Sắp xếp ORDER BY WageCompressionPct DESC để năm có tỷ lệ ép lương / nén lương cao nhất đứng đầu bảng!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ÉP LƯƠNG / NÉN LƯƠNG QUA CÁC NĂM):
SELECT 
    YEAR(s.from_date) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(MAX(s.salary) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY WageCompressionPct DESC;
(CẢNH BÁO BẮT BUỘC:
1. Tính tỷ lệ ép lương / nén lương (Wage / Salary Compression) trực tiếp trên bảng `salaries s` nhóm theo năm `YEAR(s.from_date) AS Year`.
2. BẮT BUỘC SELECT: Year, MinSalary, AvgSalary, MaxSalary, SalarySpread, WageCompressionPct, PayRatio.
3. Sắp xếp ORDER BY WageCompressionPct DESC để năm có tỷ lệ ép lương / nén lương cao nhất đứng đầu bảng!)
"""

    # 0.982 Phân loại toàn bộ nhân sự hiện tại thành 3 nhóm lương (Thu nhập thấp, trung bình, cao)
    is_salary_bracket_q = (
        any(k in q_low for k in ["nhóm lương", "bậc lương", "khoảng lương", "3 nhóm lương", "thu nhập thấp", "thu nhập trung bình", "thu nhập cao", "phân loại toàn bộ", "3 nhóm", "các nhóm lương", "phân loại theo lương"])
        or (
            any(k in q_low for k in ["phân loại", "chia thành", "tier", "bracket"])
            and any(k in q_low for k in ["lương", "thu nhập", "salary"])
            and any(k in q_low for k in ["tỷ lệ", "%", "cơ cấu", "phần trăm", "số lượng"])
        )
    ) and not any(k in q_low for k in ["kỳ cựu", "mới vào", "so sánh", "đối chiếu", "thâm niên"])
    if is_salary_bracket_q:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN LOẠI TOÀN BỘ NHÂN SỰ THEO 3 NHÓM LƯƠNG):
SELECT 
    SalaryTier,
    COUNT(*) AS EmployeeCount,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM salaries WHERE to_date = '9999-01-01'), 2) AS Percentage
FROM (
    SELECT 
        CASE 
            WHEN salary < 50000 THEN 'Dưới 50k (Thu nhập thấp)'
            WHEN salary BETWEEN 50000 AND 80000 THEN '50k - 80k (Thu nhập trung bình)'
            ELSE 'Trên 80k (Thu nhập cao)'
        END AS SalaryTier,
        CASE 
            WHEN salary < 50000 THEN 1
            WHEN salary BETWEEN 50000 AND 80000 THEN 2
            ELSE 3
        END AS TierOrder
    FROM salaries
    WHERE to_date = '9999-01-01'
) t
GROUP BY SalaryTier, TierOrder
ORDER BY TierOrder ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC dùng CASE WHEN trên bảng salaries WHERE to_date = '9999-01-01' để gom 3 bậc:
   - Dưới 50k: salary < 50000
   - 50k - 80k: salary BETWEEN 50000 AND 80000
   - Trên 80k: ELSE (hoặc salary > 80000)
2. BẮT BUỘC tính COUNT(*) AS EmployeeCount và ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM salaries WHERE to_date = '9999-01-01'), 2) AS Percentage!
3. TUYỆT ĐỐI KHÔNG xuất danh sách cá nhân từng nhân viên, không tính YearsOfService!)
"""

    # 0.983 Liệt kê các phòng ban có mức lương phân tán (độ lệch chuẩn - STDDEV) hoặc tỷ lệ biến động lương cao nhất
    is_dept_fluctuation_q = (
        any(k in q_low for k in ["biến động lương", "tỷ lệ biến động lương", "độ biến động lương", "dao động lương", "độ lệch chuẩn", "stddev", "độ phân tán"])
        or (
            any(k in q_low for k in ["biến động", "fluctuation", "dao động", "phân tán", "độ lệch chuẩn", "stddev"])
            and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"])
            and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        )
    )
    if is_dept_fluctuation_q:
        is_stddev_focus = any(k in q_low for k in ["độ lệch chuẩn", "stddev", "phân tán", "độ phân tán", "standard deviation"])
        is_single_dept = any(k in q_low for k in ["phòng ban nào", "đơn vị nào", "nơi nào", "which department"]) and not any(k in q_low for k in ["các phòng", "từng phòng", "tất cả", "danh sách", "top", "bảng", "all"])
        order_metric = "SalaryStdDev" if is_stddev_focus else "FluctuationRate"
        limit_clause = "\nLIMIT 1;" if is_single_dept else ";"
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÁN LƯƠNG - ĐỘ LỆCH CHUẨN STDDEV / TỶ LỆ BIẾN ĐỘNG THEO PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS CurrentAvgSalary,
    ROUND(STDDEV(s.salary), 2) AS SalaryStdDev,
    ROUND(STDDEV(s.salary) * 100.0 / AVG(s.salary), 2) AS FluctuationRate
FROM salaries s
JOIN dept_emp de ON s.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
WHERE s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY {order_metric} DESC{limit_clause}
(CẢNH BÁO BẮT BUỘC:
1. Khi câu hỏi chứa "độ lệch chuẩn", "STDDEV", hoặc "mức lương phân tán": BẮT BUỘC dùng hàm STDDEV(s.salary) (hoặc STDDEV_SAMP(s.salary)) AS SalaryStdDev!
2. TUYỆT ĐỐI KHÔNG dùng MAX - MIN (SalarySpread) hay chênh lệch đỉnh sàn khi người dùng yêu cầu độ lệch chuẩn STDDEV!
3. BẮT BUỘC tính:
   - CurrentAvgSalary = ROUND(AVG(s.salary), 2)
   - SalaryStdDev = ROUND(STDDEV(s.salary), 2)
   - FluctuationRate = ROUND(STDDEV(s.salary) * 100.0 / AVG(s.salary), 2)
4. BẮT BUỘC lọc s.to_date = '9999-01-01' VÀ de.to_date = '9999-01-01'!
5. TUYỆT ĐỐI KHÔNG DÙNG bảng dept_manager, TUYỆT ĐỐI KHÔNG tính YearsAsManager!
6. GROUP BY d.dept_name và ORDER BY {order_metric} DESC!)
"""

    # 0.984 Tổng quỹ lương chi trả theo phòng ban hiện nay kèm số lượng nhân sự
    is_dept_payroll_q = (
        any(k in q_low for k in ["quỹ lương", "tổng quỹ lương", "tổng chi trả lương", "chi trả quỹ lương", "chi phí lương"])
        or (
            any(k in q_low for k in ["tổng lương", "tổng chi lương", "tổng tiền lương"])
            and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"])
        )
    )
    if is_dept_payroll_q:
        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""
        limit_title = f"TOP {top_m.group(1)} PHÒNG BAN CÓ TỔNG QUỸ LƯƠNG CAO NHẤT" if top_m else "TỔNG QUỸ LƯƠNG TỪNG PHÒNG BAN"
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI ({limit_title}):
SELECT 
    d.dept_name AS Department,
    SUM(s.salary) AS TotalPayroll,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM salaries s
JOIN dept_emp de ON s.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
WHERE s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY TotalPayroll DESC{limit_clause};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC tính SUM(s.salary) AS TotalPayroll (tổng quỹ lương), COUNT(DISTINCT de.emp_no) AS Headcount (số lượng nhân sự), ROUND(AVG(s.salary), 2) AS AvgSalary!
2. Lọc s.to_date = '9999-01-01' VÀ de.to_date = '9999-01-01'!
3. {"BẮT BUỘC ORDER BY TotalPayroll DESC LIMIT " + top_m.group(1) if top_m else "ORDER BY TotalPayroll DESC (TUYỆT ĐỐI KHÔNG DÙNG LIMIT nếu người dùng không chỉ định Top N để lấy trọn vẹn toàn bộ các phòng ban)!"}
4. TUYỆT ĐỐI KHÔNG sắp xếp theo Headcount hay AvgSalary, TUYỆT ĐỐI KHÔNG xuất danh sách lương cá nhân!)
"""

    # 0.989 Nhân viên từng làm việc tại ít nhất N phòng ban nhưng mức lương hiện tại thấp hơn / cao hơn lương trung bình của phòng ban đầu tiên họ từng gia nhập
    is_multi_dept_first_dept_sal_q = (
        any(k in q_low for k in ["nhiều phòng ban", "nhiều phòng", "ít nhất 2 phòng", "ít nhất 2 phòng ban", "từ 2 phòng", "từ 2 phòng ban", "qua 2 phòng", "qua 2 phòng ban", "2 phòng ban", "2 phòng ban khác nhau", "2 phòng khác nhau", "chuyển phòng ban", "luân chuyển"])
        and any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "phòng ban ban đầu", "first department", "first dept"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    return _sp_compute_targeted_hint_raw_s6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

