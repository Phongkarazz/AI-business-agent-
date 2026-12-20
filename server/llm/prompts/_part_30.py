from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_compute_targeted_hint_raw_s13_b2(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH LƯƠNG/QUỸ LƯƠNG KHỐI KỸ THUẬT VS KHỐI THƯƠNG MẠI / KINH DOANH):
SELECT 
CASE 
    WHEN d.dept_name IN ('Sales', 'Marketing') THEN 'Khối Thương mại (Sales, Marketing)'
    WHEN d.dept_name IN ('Development', 'Research') THEN 'Khối Kỹ thuật (Development, Research)'
END AS DepartmentGroup,
d.dept_name AS Department,
COUNT(DISTINCT de.emp_no) AS Headcount,
ROUND(AVG(s.salary), 2) AS AvgSalary,
MAX(s.salary) AS MaxSalary,
SUM(s.salary) AS TotalPayroll
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE d.dept_name IN ('Development', 'Research', 'Sales', 'Marketing')
GROUP BY DepartmentGroup, d.dept_name
ORDER BY DepartmentGroup, AvgSalary DESC;
(CẢNH BÁO TỐI QUAN TRỌNG: TUYỆT ĐỐI KHÔNG DÙNG LIMIT 1 HAY LIMIT! BẮT BUỘC TRẢ VỀ ĐẦY ĐỦ CẢ 4 PHÒNG BAN THUỘC 2 KHỐI: WHERE d.dept_name IN ('Development', 'Research', 'Sales', 'Marketing') VÀ SELECT ĐỦ CÁC CHỈ SỐ: Headcount, AvgSalary, MaxSalary, TotalPayroll!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b3(*, k=None, q_low=None, **_extra):
    target_dept_hint = ""
    if any(k in q_low for k in ["development", "kỹ thuật", "phát triển"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Development'"
    elif any(k in q_low for k in ["sales", "kinh doanh", "bán hàng"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Sales'"
    elif any(k in q_low for k in ["marketing", "tiếp thị"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Marketing'"
    elif any(k in q_low for k in ["research", "nghiên cứu"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Research'"
    elif any(k in q_low for k in ["finance", "tài chính"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Finance'"
    elif any(k in q_low for k in ["production", "sản xuất"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Production'"
    elif any(k in q_low for k in ["human resources", "nhân sự"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Human Resources'"
    elif any(k in q_low for k in ["quality management", "quản lý chất lượng"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Quality Management'"
    elif any(k in q_low for k in ["customer service", "chăm sóc khách hàng"]):
        target_dept_hint = "\nWHERE d.dept_name = 'Customer Service'"

    order_hint = "" if target_dept_hint else "\nORDER BY SalaryDifference DESC"

    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH LƯƠNG NHÂN VIÊN KỲ CỰU VS NHÂN VIÊN MỚI):
SELECT 
d.dept_name AS Department,
ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 5 THEN s.salary END), 2) AS SeniorAvgSalary,
ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS NewHireAvgSalary,
ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 5 THEN s.salary END) - 
      AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS SalaryDifference,
ROUND((AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 5 THEN s.salary END) - 
       AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END)) * 100.0 / 
       AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS DifferencePercentage,
COUNT(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 5 THEN 1 END) AS SeniorCount,
COUNT(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN 1 END) AS NewHireCount
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'{target_dept_hint}
GROUP BY d.dept_name{order_hint};
(CẢNH BÁO BẮT BUỘC:
1. CSDL employees CHỨA DỮ LIỆU TUYỂN DỤNG LỊCH SỬ (1985 - 2000). TUYỆT ĐỐI KHÔNG DÙNG CURRENT_DATE() HAY NOW() VÌ SẼ KHIẾN NHÓM DƯỚI 2 NĂM BỊ 0 DÒNG! BẮT BUỘC tính thâm niên so với ngày tuyển dụng tối đa của CSDL: (SELECT MAX(hire_date) FROM employees) hoặc '2000-01-28'!
2. Nếu người dùng chỉ đích danh 1 phòng ban (ví dụ phòng Kỹ thuật / Development), BẮT BUỘC có mệnh đề WHERE d.dept_name = 'Development'!
3. Điều chỉnh ngưỡng năm theo đúng câu hỏi người dùng (ví dụ: > 7 năm thì dùng > 7, > 5 năm thì dùng > 5, < 2 năm thì dùng < 2)!
4. TUYỆT ĐỐI KHÔNG JOIN bảng dept_manager! Đây là so sánh nhân sự theo thâm niên, không phải so sánh Trưởng phòng!
5. BẮT BUỘC SELECT cả SeniorAvgSalary và NewHireAvgSalary, cùng SalaryDifference và DifferencePercentage để vẽ Double Bar Chart!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b4(*, has_largest=None, has_smallest=None, k=None, q_low=None, **_extra):
    has_largest = any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "đông nhất", "largest", "highest", "most"])
    has_smallest = any(k in q_low for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "smallest", "lowest", "least"])
    if has_largest and has_smallest:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN QUY MÔ LỚN NHẤT VÀ NHỎ NHẤT):
WITH DeptHeadcount AS (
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
ORDER BY Headcount DESC;
(CẢNH BÁO BẮT BUỘC: Người dùng hỏi phòng ban lớn nhất VÀ nhỏ nhất, BẮT BUỘC dùng CTE và mệnh đề WHERE Headcount = MAX OR MIN để CHỈ XUẤT ĐÚNG 2 PHÒNG BAN tương ứng với 2 cực trị, TUYỆT ĐỐI KHÔNG xuất tất cả các phòng ban!)
"""
    elif has_smallest:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN QUY MÔ NHỎ NHẤT):
SELECT 
d.dept_name AS Department,
COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount ASC
LIMIT 1;
(CẢNH BÁO: BẮT BUỘC ORDER BY Headcount ASC LIMIT 1 để chỉ lấy 1 phòng ban nhỏ nhất!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN QUY MÔ LỚN NHẤT):
SELECT 
d.dept_name AS Department,
COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount DESC
LIMIT 1;
(CẢNH BÁO: BẮT BUỘC ORDER BY Headcount DESC LIMIT 1 để chỉ lấy 1 phòng ban lớn nhất!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b5(*, k=None, q_low=None, **_extra):
    has_dept_in_q = any(k in q_low for k in ["phòng ban", "từng phòng", "mỗi phòng", "department", "bộ phận"])
    if has_dept_in_q:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH BỔ NHIỆM QUẢN LÝ NAM VS NỮ THEO PHÒNG BAN TRONG 5 NĂM GẦN NHẤT):
SELECT 
d.dept_name AS Department,
SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
COUNT(*) AS TotalManagers,
ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4
GROUP BY d.dept_name
ORDER BY TotalManagers DESC, d.dept_name;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC lọc đúng 5 năm gần nhất: WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4 (1992 - 1996).
2. TUYỆT ĐỐI KHÔNG DÙNG CURRENT_DATE() HAY NOW() VÌ SẼ BỊ 0 DÒNG!
3. TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ ĐIỀU KIỆN LỌC THỜI GIAN ĐỂ LẤY TOÀN BỘ 24 LƯỢT BỔ NHIỆM (1985 - 2002)!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH BỔ NHIỆM QUẢN LÝ NAM VS NỮ THEO NĂM TRONG 5 NĂM GẦN NHẤT):
WITH RECURSIVE YearRange AS (
SELECT (SELECT MAX(YEAR(from_date)) - 4 FROM dept_manager) AS Year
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
WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4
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
ORDER BY yr.Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Đề bài yêu cầu 'trong 5 năm gần nhất' và KHÔNG yêu cầu theo phòng ban: BẮT BUỘC dùng WITH RECURSIVE YearRange để tạo đủ chuỗi thời gian 5 năm liên tục (1992, 1993, 1994, 1995, 1996), năm nào không có bổ nhiệm hiển thị 0 thay vì bị khuyết thiếu!
2. BẮT BUỘC lọc đúng 5 năm gần nhất: WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4.
3. TUYỆT ĐỐI KHÔNG DÙNG CURRENT_DATE() HAY NOW() VÌ SẼ BỊ 0 DÒNG!
4. TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ ĐIỀU KIỆN LỌC THỜI GIAN ĐỂ LẤY TOÀN BỘ 24 LƯỢT BỔ NHIỆM TRONG LỊCH SỬ (1985 - 2002)!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b6(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH MỨC LƯƠNG VÀ CHÊNH LỆCH LƯƠNG NAM NỮ THEO TỪNG PHÒNG BAN):
SELECT 
d.dept_name AS Department,
ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS MaleAvgSalary,
ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS FemaleAvgSalary,
ROUND(ABS(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END)), 2) AS SalaryDifference,
ROUND(ABS(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END)) * 100.0 / AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS DifferencePercentage
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY SalaryDifference DESC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC dùng Pivot 2 cột MaleAvgSalary và FemaleAvgSalary bằng AVG(CASE WHEN e.gender = 'M' THEN s.salary END) và AVG(CASE WHEN e.gender = 'F' THEN s.salary END).
2. BẮT BUỘC tính cột SalaryDifference = ABS(...) và DifferencePercentage = ABS(...) * 100.0 / AVG(...).
3. BẮT BUỘC sắp xếp ORDER BY SalaryDifference DESC (hoặc DifferencePercentage DESC) theo yêu cầu chênh lệch lớn nhất xuống thấp!
4. TUYỆT ĐỐI KHÔNG chuyển thành đếm số lượng nhân sự MaleEmployees hay tỷ lệ phần trăm số lượng nhân sự!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b7(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG VÀ TỶ LỆ NAM NỮ THEO PHÒNG BAN):
SELECT 
d.dept_name AS Department,
SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleEmployees,
SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleEmployees,
COUNT(*) AS TotalEmployees,
ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_emp de
JOIN employees e ON de.emp_no = e.emp_no
JOIN departments d ON de.dept_no = d.dept_no
WHERE de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY d.dept_name;
(BẮT BUỘC XUẤT ĐẦY ĐỦ CẢ HAI CỘT TỶ LỆ: MalePct VÀ FemalePct! GROUP BY d.dept_name!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b8(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (BIẾN ĐỘNG MỨC LƯƠNG GIỮA CÁC GIỚI TÍNH QUA CÁC MỐC THỜI GIAN / NĂM):
SELECT 
YEAR(s.from_date) AS `Năm`,
ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS `Lương TB Nam ($)`,
ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS `Lương TB Nữ ($)`,
ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END) - AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS `Chênh Lệch Nam - Nữ ($)`
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no
GROUP BY YEAR(s.from_date)
ORDER BY `Năm` ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC GROUP BY YEAR(s.from_date) AS `Năm` để thấy rõ biến động qua từng năm! TUYỆT ĐỐI KHÔNG lọc to_date = '9999-01-01' vì sẽ làm mất toàn bộ dữ liệu lịch sử!
2. BẮT BUỘC Pivot 2 cột `Lương TB Nam ($)` và `Lương TB Nữ ($)` bằng ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) và ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2).
3. BẮT BUỘC có cột `Chênh Lệch Nam - Nữ ($)`.
4. Sắp xếp ORDER BY `Năm` ASC để vẽ biểu đồ đường xu hướng thời gian!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b9(**_extra):
    return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP MỨC LƯƠNG CỦA TỪNG GIỚI TÍNH VÀO TỔNG SỐ):
SELECT 
CASE WHEN e.gender = 'M' THEN 'Nam (M)' ELSE 'Nữ (F)' END AS `Giới Tính`,
COUNT(DISTINCT e.emp_no) AS `Số Lượng Nhân Sự`,
SUM(s.salary) AS `Tổng Quỹ Lương ($)`,
ROUND(SUM(s.salary) * 100.0 / (SELECT SUM(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS `Tỷ Trọng (%)`,
ROUND(AVG(s.salary), 2) AS `Lương Trung Bình ($)`
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY e.gender
ORDER BY `Tổng Quỹ Lương ($)` DESC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC GROUP BY e.gender (chỉ có đúng 2 dòng: Nam và Nữ)! TUYỆT ĐỐI CẤM GROUP BY first_name, last_name, dept_name hay emp_no!
2. CHỈ DÙNG 1 CỘT DUY NHẤT CHO GIỚI TÍNH (`Giới Tính`), TUYỆT ĐỐI CẤM TẠO THÊM CỘT THỪA `Gender Name` hay `gender_name`!
3. Cột tỷ lệ đóng góp quỹ lương `Tỷ Trọng (%)` = ROUND(SUM(s.salary) * 100.0 / (SELECT SUM(salary) FROM salaries WHERE to_date = '9999-01-01'), 2).
4. Xuất chuẩn 5 cột: `Giới Tính`, `Số Lượng Nhân Sự`, `Tổng Quỹ Lương ($)`, `Tỷ Trọng (%)`, `Lương Trung Bình ($)`!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b10(*, c=None, k=None, metric_col=None, schema_context=None, t_name=None, **_extra):
    tbl_matches = re.findall(r"-\s*Bảng\s+`?([a-zA-Z0-9_]+)`?:\s*([^\n]+)", schema_context, re.IGNORECASE)
    time_tbl = None
    time_col = None
    metric_col = None

    for t_name, c_str in tbl_matches:
        c_list = [re.sub(r"[`'\"]", "", c.strip()) for c in c_str.split(",") if c.strip()]
        date_matches = [c for c in c_list if any(k in c.lower() for k in ["date", "ngay", "time", "created_at"])]
        met_matches = [c for c in c_list if any(k in c.lower() for k in ["tong_tien", "amount", "total", "gia_tri", "doanh_thu", "revenue", "gia_ban", "salary", "tien", "so_tien"])]
        if date_matches and met_matches:
            time_tbl = t_name
            time_col = date_matches[0]
            metric_col = met_matches[0]
            break
        elif date_matches and not time_tbl:
            time_tbl = t_name
            time_col = date_matches[0]

    if time_tbl and time_col:
        m_col_final = metric_col or "tong_tien"
        m_expr_final = f"ROUND(SUM(`{m_col_final}`), 2) AS TongGiaTri" if metric_col else "COUNT(*) AS SoLuongGiaoDich"
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG THEO THỜI GIAN):
SELECT 
`{time_col}` AS Ngay,
{m_expr_final},
COUNT(*) AS SoLuongGiaoDich
FROM `{time_tbl}`
WHERE `{time_col}` IS NOT NULL
GROUP BY `{time_col}`
ORDER BY `{time_col}` ASC;
(CẢNH BÁO ĐẶC BIỆT CHỐNG ẢO GIÁC:
1. Người dùng chỉ hỏi xu hướng theo thời gian đơn thuần: BẮT BUỘC GROUP BY `{time_col}` và ORDER BY `{time_col}` ASC!
2. TUYỆT ĐỐI KHÔNG tự bịa ra các cột so sánh 'Last Year Sales', 'Current Year Sales', 'Change In Sales', 'Percentage Change' hay YoY/MoM!
3. TUYỆT ĐỐI KHÔNG gán cả Last Year và Current Year bằng cùng một giá trị làm mức chênh lệch bằng 0!
4. BẮT BUỘC ORDER BY theo thời gian ASC và TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10 để chuỗi thời gian hiển thị liên tục!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG BIẾN ĐỘNG THEO THỜI GIAN):
- BẮT BUỘC: Nhóm theo cột thời gian (Ngày/Tháng) và tính tổng/trung bình chỉ số đo lường:
  SELECT 
  [Cột Ngày / Tháng] AS ThoiGian,
  ROUND(SUM([Cột Tiền / Giá Trị]), 2) AS TongGiaTri,
  COUNT(*) AS SoGiaoDich
  FROM [Bảng Dữ Liệu]
  WHERE [Cột Ngày / Tháng] IS NOT NULL
  GROUP BY ThoiGian
  ORDER BY ThoiGian ASC;
(CẢNH BÁO ĐẶC BIỆT CHỐNG ẢO GIÁC:
1. TUYỆT ĐỐI KHÔNG tự bịa ra các cột so sánh 'Last Year Sales', 'Current Year Sales', 'Change In Sales', 'Percentage Change'!
2. TUYỆT ĐỐI KHÔNG gán Last Year và Current Year bằng cùng một giá trị làm mức chênh lệch bằng $0 và 0.00%!
3. BẮT BUỘC ORDER BY theo thời gian ASC và TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10!)
"""

