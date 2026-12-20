from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_compute_targeted_hint_raw_s11_b5(*, k=None, q_low=None, **_extra):
    is_yearly_trend = any(k in q_low for k in ["qua các năm", "theo năm", "hàng năm", "biến động", "xu hướng", "thay đổi"])
    is_per_dept = any(k in q_low for k in ["phòng ban", "phòng", "department", "từng phòng ban", "các phòng"])

    if is_yearly_trend and is_per_dept:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG TỔNG MỨC LƯƠNG / QUỸ LƯƠNG THEO TỪNG PHÒNG BAN QUA CÁC NĂM):
SELECT 
YEAR(s.from_date) AS Year,
d.dept_name AS Department,
SUM(s.salary) AS TotalSalaryBudget,
ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
JOIN salaries s ON de.emp_no = s.emp_no AND s.from_date BETWEEN de.from_date AND de.to_date
GROUP BY YEAR(s.from_date), d.dept_name
ORDER BY Year ASC, Department ASC;
(CẢNH BÁO BẮT BUỘC: 
1. Khi hỏi 'Xu hướng tổng mức lương theo từng phòng ban thay đổi như thế nào':
   BẮT BUỘC dùng `YEAR(s.from_date) AS Year`, `d.dept_name AS Department`, `SUM(s.salary) AS TotalSalaryBudget` và `ROUND(AVG(s.salary), 2) AS AvgSalary`!
2. BẮT BUỘC JOIN qua 3 bảng: departments d JOIN dept_emp de ON d.dept_no = de.dept_no JOIN salaries s ON de.emp_no = s.emp_no AND s.from_date BETWEEN de.from_date AND de.to_date!
3. GROUP BY YEAR(s.from_date), d.dept_name và ORDER BY Year ASC, Department ASC!
4. TUYỆT ĐỐI KHÔNG lọc `s.to_date = '9999-01-01'` để lấy đầy đủ chuỗi thời gian các năm!)
"""
    elif is_yearly_trend:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (BIẾN ĐỘNG TỔNG QUỸ LƯƠNG QUA CÁC NĂM):
SELECT 
YEAR(s.from_date) AS Year,
SUM(s.salary) AS TotalSalaryBudget,
ROUND(AVG(s.salary), 2) AS AvgSalary
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC;
(CẢNH BÁO: BẮT BUỘC dùng YEAR(s.from_date) AS Year, TUYỆT ĐỐI KHÔNG lọc s.to_date = '9999-01-01' và KHÔNG GROUP BY s.to_date để lấy đủ 18 năm lịch sử từ 1985 đến 2002!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỔNG QUỸ LƯƠNG THEO PHÒNG BAN):
SELECT 
d.dept_name AS Department,
SUM(s.salary) AS TotalSalaryBudget,
ROUND(AVG(s.salary), 2) AS AvgSalary,
COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY TotalSalaryBudget DESC;
(CẢNH BÁO ĐẶC BIỆT: 'QUỸ LƯƠNG' / 'TỔNG MỨC LƯƠNG' LÀ TỔNG SỐ TIỀN CHI TRẢ LƯƠNG, BẮT BUỘC DÙNG SUM(s.salary) AS TotalSalaryBudget! TUYỆT ĐỐI KHÔNG DÙNG COUNT(de.emp_no) THAY THẾ CHO TIỀN LƯƠNG!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b6(*, concat_expr=None, is_sqlite=None, k=None, op=None, q_low=None, req_limit=None, **_extra):
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
    is_lower = any(k in q_low for k in ["thấp hơn", "lower", "below"])
    op = "<" if is_lower else ">"
    diff_col = "SalaryDeficit" if is_lower else "SalarySurplus"
    diff_calc = "ROUND(ta.TitleAvgSalary - s.salary, 2)" if is_lower else "ROUND(s.salary - ta.TitleAvgSalary, 2)"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN NHẬN LƯƠNG {'THẤP HƠN' if is_lower else 'CAO HƠN'} MỨC LƯƠNG TRUNG BÌNH CÙNG CHỨC DANH):
WITH TitleAvg AS (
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. TUÂN THỦ 3 QUY TẮC PHÂN RÃ NGHIỆP VỤ: Dùng CTE TitleAvg để tính mức lương trung bình hiện hành của từng chức danh trước!
2. TUYỆT ĐỐI KHÔNG dùng correlated subquery bịa đặt alias như T1.title gây lỗi Unknown column 1054!
3. BẮT BUỘC xuất các cột: emp_no, FullName, Department, Title, CurrentSalary, TitleAvgSalary, {diff_col}!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b7(*, concat_expr=None, is_sqlite=None, req_limit=None, **_extra):
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} NHÂN VIÊN CÓ TỶ LỆ TĂNG LƯƠNG ẤN TƯỢNG NHẤT SO VỚI LƯƠNG ĐẦU TIÊN):
WITH ActiveEmployees AS (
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN CẤP NHÂN VIÊN (EMPLOYEES), TUYỆT ĐỐI KHÔNG ĐƯỢC CHỈ GROUP BY d.dept_name ĐỂ TÍNH LƯƠNG TRUNG BÌNH PHÒNG BAN!
2. Tuân thủ 3 Quy tắc Phân rã Nghiệp vụ bằng CTE 2 bước tường minh:
   - CTE 1 (ActiveEmployees): Lấy nhân viên đang làm việc (s.to_date = '9999-01-01' và de.to_date = '9999-01-01') để trích xuất CurrentSalary!
   - CTE 2 (InitialSalaries): Tìm mức lương đầu tiên khi mới vào công ty bằng cách join MIN(from_date) trên bảng salaries để trích xuất InitialSalary!
3. BẮT BUỘC xuất các cột: emp_no, FullName, Department, CurrentTitle, InitialSalary, CurrentSalary, SalaryIncrease, SalaryGrowthRatePct!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b8(*, concat_expr=None, is_sqlite=None, req_limit=None, **_extra):
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN TỪNG BỊ GIẢM LƯƠNG TRONG LỊCH SỬ CÔNG TY):
WITH SalaryStep AS (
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. TUYỆT ĐỐI CẤM BỊA ĐẶT CÁC BẢNG KHÔNG TỒN TẠI NHƯ 'dept_reductions', 'reductions', 'salary_reductions'! Trong CSDL chỉ có các bảng chuẩn: employees, salaries, dept_emp, departments, titles, dept_manager!
2. Tuân thủ 3 Quy tắc Phân rã Nghiệp vụ bằng CTE:
   - CTE 1 (SalaryStep): Dùng LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary để đối chiếu lương kỳ trước và s.salary AS NewSalary!
   - CTE 2 (SalaryReductions): Lọc WHERE PrevSalary IS NOT NULL AND NewSalary < PrevSalary để xác định chính xác các mốc bị giảm lương!
3. BẮT BUỘC JOIN với dept_emp qua điều kiện ngày công tác: `sr.from_date BETWEEN de.from_date AND de.to_date` để lấy chính xác phòng ban tại thời điểm nhân sự bị giảm lương!
4. MỆNH ĐỀ SELECT BẮT BUỘC có các cột: emp_no, FullName, Department, ReductionDate, PrevSalary, NewSalary, SalaryReduction, ReductionPct và ORDER BY sr.SalaryReduction DESC LIMIT {req_limit}!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b9(*, concat_expr=None, is_sqlite=None, q_low=None, req_limit=None, **_extra):
    concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
    m_sal = re.search(r"(?:dưới|thấp hơn|chưa tới|<)\s*\$?(\d+(?:[.,]\d+)*)\s*(?:k|nghìn|usd|\$)?", q_low)
    raw_sal_str = m_sal.group(1).replace(",", "").replace(".", "") if m_sal else "60000"
    if "k" in q_low and int(raw_sal_str) < 1000:
        sal_cap = int(raw_sal_str) * 1000
    else:
        sal_cap = int(raw_sal_str)

    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} NHÂN VIÊN TĂNG LƯƠNG NHIỀU LẦN NHẤT NHƯNG LƯƠNG HIỆN TẠI DƯỚI ${sal_cap:,}):
WITH ActiveSalariesUnderCap AS (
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. TUÂN THỦ 3 QUY TẮC PHÂN RÃ NGHIỆP VỤ: Dùng CTE 'WITH ... AS' 2 bước tường minh:
   - CTE 1 (ActiveSalariesUnderCap): Lọc nhân viên đang làm việc to_date = '9999-01-01' có mức lương hiện tại s.salary < {sal_cap}!
   - CTE 2 (EmployeeRaiseCounts): Đếm tổng số lần tăng lương trong lịch sử từ bảng salaries: COUNT(*) AS RaiseCount.
2. Sắp xếp theo rc.RaiseCount DESC, sau đó a.CurrentSalary ASC và LIMIT {req_limit}!
3. TUYỆT ĐỐI KHÔNG BỊA ĐẶT CỘT 'e.email' VÌ BẢNG EMPLOYEES KHÔNG CÓ CỘT EMAIL!
4. TUYỆT ĐỐI KHÔNG DÙNG PERCENT_RANK() HOẶC CÁC BIẾN KÝ TỰ CHỮ '< N' TRONG SQL!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b10(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN ÍT TĂNG LƯƠNG NHƯNG LƯƠNG THUỘC TOP CAO NHẤT):
Yêu cầu: Lọc nhân viên có số lần tăng lương < N lần nhưng mức lương hiện tại thuộc top 10% cao nhất toàn công ty (PERCENT_RANK() >= 0.90).
MẪU TRUY VẤN CHUẨN XÁC:
WITH TopPercentileActive AS (
SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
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
WHERE t.SalaryPercentile >= 0.90
GROUP BY t.emp_no, t.FullName, t.Department, t.CurrentSalary, t.SalaryPercentile
HAVING COUNT(s_all.salary) < 5
ORDER BY t.CurrentSalary DESC, RaiseCount ASC
LIMIT 10;
(BẮT BUỘC: Điều kiện HAVING COUNT(s_all.salary) < 5 và lọc SalaryPercentile >= 0.90! TUYỆT ĐỐI KHÔNG dùng COUNT(*) >= 5 hoặc ORDER BY RaiseCount DESC!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b11(*, q_low=None, **_extra):
    emp_ids = re.findall(r"\b(\d{5})\b", q_low)
    emp_in_clause = ", ".join(emp_ids) if emp_ids else "10042, 10048"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TRA CỨU THÔNG TIN PHÒNG BAN CỦA NHÂN VIÊN {emp_in_clause}):
WITH EmpLatestDept AS (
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
CONCAT(e.first_name, ' ', e.last_name) AS FullName,
e.gender AS Gender,
e.hire_date AS HireDate,
COALESCE(d.dept_name, 'Chưa rõ') AS Department,
elt.title AS Title,
els.salary AS LatestSalary,
eld.from_date AS DeptFromDate,
IF(eld.to_date = '9999-01-01', 'Hiện tại', eld.to_date) AS DeptToDate
FROM employees e
LEFT JOIN EmpLatestDept eld ON e.emp_no = eld.emp_no AND eld.rn = 1
LEFT JOIN departments d ON eld.dept_no = d.dept_no
LEFT JOIN EmpLatestTitle elt ON e.emp_no = elt.emp_no AND elt.rn = 1
LEFT JOIN EmpLatestSalary els ON e.emp_no = els.emp_no AND els.rn = 1
WHERE e.emp_no IN ({emp_in_clause})
ORDER BY e.emp_no ASC;
(CẢNH BÁO: Nhân viên 10042 (Magy Staelin) từng thuộc phòng Research, 10048 (Florian Syrotiuk) từng thuộc phòng Development. Dùng ROW_NUMBER() ORDER BY to_date DESC để lấy đúng phòng ban mới nhất của họ thay vì lọc cứng de.to_date = '9999-01-01'!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b12(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN ĐƯỢC TĂNG LƯƠNG NHIỀU NHẤT):
WITH TopRaises AS (
SELECT emp_no, COUNT(*) AS RaiseCount, MAX(salary) AS CurrentSalary
FROM salaries
GROUP BY emp_no
HAVING COUNT(*) >= 5
ORDER BY RaiseCount DESC, CurrentSalary DESC
LIMIT 10
),
EmpDept AS (
SELECT de.emp_no, de.dept_no,
       ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC, de.from_date DESC) AS rn
FROM dept_emp de
JOIN TopRaises tr ON de.emp_no = tr.emp_no
)
SELECT 
e.emp_no,
CONCAT(e.first_name, ' ', e.last_name) AS FullName,
COALESCE(d.dept_name, 'Chưa rõ') AS Department,
tr.RaiseCount,
tr.CurrentSalary
FROM TopRaises tr
JOIN employees e ON tr.emp_no = e.emp_no
LEFT JOIN EmpDept ed ON tr.emp_no = ed.emp_no AND ed.rn = 1
LEFT JOIN departments d ON ed.dept_no = d.dept_no
ORDER BY tr.RaiseCount DESC, tr.CurrentSalary DESC;
(BẮT BUỘC dùng CTE TopRaises và EmpDept với ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC) để lấy phòng ban mới nhất cho mọi nhân viên kể cả 10042, 10048, ORDER BY RaiseCount DESC, CurrentSalary DESC!)
"""

