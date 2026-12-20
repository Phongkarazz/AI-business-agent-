from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s7(*, c=None, concat_expr=None, desc_label=None, eff_limit=None, is_asking_individual=None, is_choco_context=None, is_employees_db=None, is_lowest=None, is_single_dept=None, is_singular=None, is_sqlite=None, k=None, limit_clause=None, metric_col=None, op=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, sort_dir=None, t_name=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_filter=None, where_str=None, y=None, **_extra):
    if not is_asking_individual and any(k in q_low for k in ["chức danh", "title", "vị trí", "bổ nhiệm", "thăng chức", "thăng tiến", "đổi chức danh", "chuyển chức danh", "senior staff", "senior engineer", "technique leader", "assistant engineer"]):
        # 1.0.0.0 Thời gian để thăng chức khác nhau như thế nào giữa các phòng ban / thời gian thăng chức trung bình
        if any(k in q_low for k in ["thời gian", "bao lâu", "mất bao lâu", "mấy năm", "số năm", "số ngày", "time to", "years to", "khác nhau như thế nào"]) and any(k in q_low for k in ["thăng chức", "thăng tiến", "đổi chức danh", "chuyển chức danh", "lên chức", "promotion"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỜI GIAN ĐỂ THĂNG CHỨC GIỮA CÁC PHÒNG BAN):
WITH RankedTitles AS (
    SELECT 
        emp_no,
        title,
        from_date,
        ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
    FROM titles
),
PromotionTime AS (
    SELECT 
        t1.emp_no,
        t1.title AS InitialTitle,
        t2.title AS PromotedTitle,
        DATEDIFF(t2.from_date, t1.from_date) AS DaysToPromotion,
        ROUND(DATEDIFF(t2.from_date, t1.from_date) / 365.25, 2) AS YearsToPromotion
    FROM RankedTitles t1
    JOIN RankedTitles t2 ON t1.emp_no = t2.emp_no AND t1.rn = 1 AND t2.rn = 2
)
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT pt.emp_no) AS PromotedEmployeesCount,
    ROUND(AVG(pt.YearsToPromotion), 2) AS AvgYearsToPromotion,
    ROUND(AVG(pt.DaysToPromotion), 0) AS AvgDaysToPromotion,
    ROUND(MIN(pt.YearsToPromotion), 2) AS MinYearsToPromotion,
    ROUND(MAX(pt.YearsToPromotion), 2) AS MaxYearsToPromotion
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN PromotionTime pt ON de.emp_no = pt.emp_no
GROUP BY d.dept_name
ORDER BY AvgYearsToPromotion ASC;
(CẢNH BÁO BẮT BUỘC:
1. Thăng chức được xác định khi nhân viên chuyển từ chức danh ban đầu (rn=1) sang chức danh kế tiếp (rn=2) trong bảng titles.
2. Tính khoảng cách thời gian thăng chức: DATEDIFF(t2.from_date, t1.from_date) (hoặc SQLite: julianday(t2.from_date) - julianday(t1.from_date)).
3. Join với bảng dept_emp và departments để nhóm theo từng phòng ban và tính thời gian thăng chức trung bình AvgYearsToPromotion.
4. TUYỆT ĐỐI KHÔNG sinh bảng ratings hay employee_categories không tồn tại trong CSDL!)
"""
        # 1.0.0 Tỷ lệ phần trăm nhân viên nam và nữ được thăng chức (đổi chức danh ít nhất 1 lần)
        elif any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh", "thay đổi chức danh"]) and any(k in q_low for k in ["nam", "nữ", "gender", "giới tính"]) and any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "%", "so với", "tương ứng"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ NHÂN VIÊN NAM VÀ NỮ ĐƯỢC THĂNG CHỨC / ĐỔI CHỨC DANH ÍT NHẤT 1 LẦN):
WITH PromotedEmployees AS (
    SELECT emp_no
    FROM titles
    GROUP BY emp_no
    HAVING COUNT(*) >= 2
),
GenderStats AS (
    SELECT 
        e.gender AS Gender,
        COUNT(p.emp_no) AS PromotedEmployees,
        COUNT(*) AS TotalEmployees,
        ROUND(COUNT(p.emp_no) * 100.0 / COUNT(*), 2) AS PromotionRate
    FROM employees e
    LEFT JOIN PromotedEmployees p ON e.emp_no = p.emp_no
    GROUP BY e.gender
)
SELECT 
    Gender,
    PromotedEmployees,
    TotalEmployees,
    PromotionRate
FROM GenderStats
ORDER BY Gender ASC;
(CẢNH BÁO BẮT BUỘC:
1. Xác định nhân viên thăng chức (đổi chức danh >= 1 lần) bằng COUNT(*) >= 2 trong bảng titles.
2. LEFT JOIN với toàn bộ nhân viên theo giới tính trong bảng employees e để tính tổng số nhân sự từng giới tính.
3. Tính PromotionRate = ROUND(COUNT(p.emp_no) * 100.0 / COUNT(*), 2).
4. TUYỆT ĐỐI KHÔNG chỉ đếm số lượng nhân viên chung chung trong bảng employees mà không xét bảng titles!)
"""
        # 1.0 Số lượng nhân viên được bổ nhiệm chức danh mới qua từng năm
        elif (any(k in q_low for k in ["bổ nhiệm", "chức danh mới", "bổ nhiệm mới", "nhận chức"]) or (
            any(k in q_low for k in ["chức danh", "title", "vị trí", "thăng chức"]) and any(k in q_low for k in ["qua từng năm", "qua các năm", "theo năm", "hàng năm", "từng năm", "xu hướng"])
        )):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN ĐƯỢC BỔ NHIỆM CHỨC DANH MỚI QUA TỪNG NĂM):
SELECT 
    YEAR(t.from_date) AS Year,
    COUNT(DISTINCT t.emp_no) AS NewTitleAppointments
FROM titles t
GROUP BY YEAR(t.from_date)
ORDER BY Year ASC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC dùng bảng titles t, nhóm theo YEAR(t.from_date) AS Year, đếm COUNT(DISTINCT t.emp_no) AS NewTitleAppointments! TUYỆT ĐỐI CẤM đặt tên cột là TotalEmployees hay Tổng Số Nhân Viên! TUYỆT ĐỐI KHÔNG lọc to_date = '9999-01-01', TUYỆT ĐỐI KHÔNG JOIN bảng salaries s hay employees e hay departments!)
"""
        elif any(k in q_low for k in ["nam", "nữ", "gender", "giới tính"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH LƯƠNG NAM NỮ THEO CHỨC DANH):
SELECT t.title AS Title, e.gender AS Gender, ROUND(AVG(s.salary), 2) AS AvgSalary
FROM employees e
JOIN titles t ON e.emp_no = t.emp_no
JOIN salaries s ON e.emp_no = s.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title, e.gender
ORDER BY t.title, e.gender;
(BẮT BUỘC dùng bảng titles t, TUYỆT ĐỐI KHÔNG JOIN departments hay dept_emp!)
"""
        elif any(k in q_low for k in ["phân bổ", "phân bố", "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "phần trăm", "%", "cơ cấu", "số lượng", "bao nhiêu nhân sự", "nhân viên theo", "nhân sự theo"]) and not any(k in q_low for k in ["qua từng năm", "qua các năm", "theo năm", "hàng năm", "từng năm", "bổ nhiệm"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHÂN BỔ NHÂN SỰ THEO TỪNG CHỨC DANH):
SELECT 
    t.title AS JobTitle,
    COUNT(t.emp_no) AS EmployeeCount,
    ROUND(COUNT(t.emp_no) * 100.0 / (SELECT COUNT(*) FROM titles WHERE to_date = '9999-01-01'), 2) AS Percentage
FROM titles t
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY EmployeeCount DESC;
(BẮT BUỘC dùng bảng titles t, đếm EmployeeCount và tính Percentage = ROUND(COUNT(t.emp_no) * 100.0 / (SELECT COUNT(*) FROM titles WHERE to_date = '9999-01-01'), 2), TUYỆT ĐỐI KHÔNG JOIN salaries hay departments, KHÔNG LỌC THEO PHÒNG BAN SALES!)
"""
        # 1.0.3 Mức chênh lệch lương giữa người cao nhất và thấp nhất theo chức danh (Title Salary Spread / Gap)
        elif any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "difference"]) and any(k in q_low for k in ["lương", "thu nhập", "salary", "income"]) and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "gender", "chuẩn", "stddev", "standard deviation", "std("]):
            pattern = r"(?:giữa|between)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:cao nhất|thấp nhất|highest|lowest)\s+(?:và|and)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:thấp nhất|cao nhất|lowest|highest)"
            cleaned = re.sub(pattern, "", q_low)
            has_largest = any(k in cleaned for k in ["lớn nhất", "cao nhất", "nhiều nhất", "largest", "highest", "most", "rộng nhất", "dẫn đầu"])
            has_smallest = any(k in cleaned for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "smallest", "lowest", "least", "hẹp nhất"])
            is_all_or_comparison = (
                any(k in cleaned for k in ["từng chức danh", "các chức danh", "mỗi chức danh", "tất cả", "toàn bộ", "so sánh", "danh sách", "bảng", "all", "each", "compare"])
                or not (has_largest or has_smallest)
            )
            top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
            req_limit = int(top_m.group(1)) if top_m else None

            if req_limit:
                return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} CHỨC DANH CHÊNH LỆCH LƯƠNG LỚN NHẤT):
SELECT 
    t.title AS Title,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC tính MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary, (MAX(s.salary) - MIN(s.salary)) AS SalarySpread!
2. TUYỆT ĐỐI KHÔNG DÙNG AVG(s.salary) LƯƠNG TRUNG BÌNH!
3. BẮT BUỘC lọc t.to_date = '9999-01-01' VÀ s.to_date = '9999-01-01'!
4. GROUP BY t.title và ORDER BY SalarySpread DESC LIMIT {req_limit}!
5. TUYỆT ĐỐI KHÔNG JOIN departments hay dept_emp!)
"""
            elif has_largest and has_smallest:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (CHỨC DANH CHÊNH LỆCH LƯƠNG LỚN NHẤT VÀ NHỎ NHẤT):
WITH TitleSalarySpread AS (
    SELECT 
        t.title AS Title,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
    FROM titles t
    JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    WHERE t.to_date = '9999-01-01'
    GROUP BY t.title
)
SELECT 
    Title, 
    MaxSalary, 
    MinSalary, 
    SalarySpread
FROM TitleSalarySpread
WHERE SalarySpread = (SELECT MAX(SalarySpread) FROM TitleSalarySpread)
   OR SalarySpread = (SELECT MIN(SalarySpread) FROM TitleSalarySpread)
ORDER BY SalarySpread DESC;
(CẢNH BÁO BẮT BUỘC: Người dùng hỏi cả 2 cực trị LỚN NHẤT VÀ NHỎ NHẤT, BẮT BUỘC dùng CTE và mệnh đề WHERE SalarySpread = MAX OR MIN để CHỈ XUẤT ĐÚNG 2 CHỨC DANH tương ứng!)
"""
            elif has_smallest and not is_all_or_comparison:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (CHỨC DANH CÓ CHÊNH LỆCH LƯƠNG NHỎ NHẤT):
SELECT 
    t.title AS Title,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread ASC
LIMIT 1;
(CẢNH BÁO: BẮT BUỘC ORDER BY SalarySpread ASC LIMIT 1 để chỉ lấy 1 chức danh có mức chênh lệch nhỏ nhất!)
"""
            elif has_largest and not is_all_or_comparison:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (CHỨC DANH CÓ CHÊNH LỆCH LƯƠNG LỚN NHẤT):
SELECT 
    t.title AS Title,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC
LIMIT 1;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC tính MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary, (MAX(s.salary) - MIN(s.salary)) AS SalarySpread!
2. TUYỆT ĐỐI KHÔNG DÙNG AVG(s.salary) LƯƠNG TRUNG BÌNH!
3. BẮT BUỘC ORDER BY SalarySpread DESC LIMIT 1 để chỉ lấy 1 chức danh có mức chênh lệch lớn nhất!
4. TUYỆT ĐỐI KHÔNG JOIN departments hay dept_emp!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (MỨC CHÊNH LỆCH LƯƠNG THEO TỪNG CHỨC DANH):
SELECT 
    t.title AS Title,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY SalarySpread DESC;
(CẢNH BÁO: Lấy đầy đủ các chức danh để so sánh khoảng cách phân hóa lương, sắp xếp theo SalarySpread DESC!)
"""
        # 1.0.4 Top N chức danh có tổng mức lương / quỹ lương / tổng số tiền cao nhất (Total Salary by Title)
        elif any(k in q_low for k in [
            "tổng mức lương", "tổng lương", "tổng quỹ lương", "tổng thu nhập", "total salary", "total payroll", "quỹ lương",
            "tổng số tiền", "tổng tiền", "số tiền cao nhất", "tiền cao nhất", "nhiều tiền nhất", "lương cao nhất", "mức lương cao nhất",
            "tổng chi phí lương", "thu nhập cao nhất", "số tiền"
        ]) and any(k in q_low for k in ["chức danh", "title", "vị trí", "chức vụ"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP CHỨC DANH CÓ TỔNG MỨC LƯƠNG / QUỸ LƯƠNG CAO NHẤT):
SELECT 
    t.title AS Title, 
    SUM(s.salary) AS TotalSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT t.emp_no) AS EmployeeCount
FROM salaries s
JOIN titles t ON s.emp_no = t.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY TotalSalary DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. Người dùng hỏi TỔNG MỨC LƯƠNG, BẮT BUỘC tính SUM(s.salary) AS TotalSalary và sắp xếp ORDER BY TotalSalary DESC!
2. Kèm theo ROUND(AVG(s.salary), 2) AS AvgSalary và COUNT(DISTINCT t.emp_no) AS EmployeeCount để phân tích đa chiều!
3. Dùng bảng titles t và salaries s với điều kiện s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'!
4. BẮT BUỘC dùng LIMIT {req_limit} theo đúng yêu cầu người dùng! (Lưu ý: Toàn bộ CSDL hiện có 7 chức danh nên trả về đầy đủ 7/7 chức danh))
"""
        # 1.0.5 Những chức danh có mức lương vượt trên mức trung bình (Title Average Salary vs Company Average)
        elif any(k in q_low for k in ["vượt trên mức trung bình", "vượt mức trung bình", "trên mức trung bình", "cao hơn mức trung bình", "cao hơn trung bình", "above average", "above the average", "higher than average", "greater than average", "salary above average"]) and any(k in q_low for k in ["chức danh", "title", "vị trí", "job title", "role"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (CHỨC DANH CÓ MỨC LƯƠNG VƯỢT TRÊN MỨC TRUNG BÌNH TOÀN CÔNG TY):
SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS TitleAvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SalarySurplus,
    COUNT(DISTINCT t.emp_no) AS Headcount
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
HAVING AVG(s.salary) > (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')
ORDER BY TitleAvgSalary DESC;
(BẮT BUỘC dùng bảng titles t và salaries s với to_date = '9999-01-01'! TUYỆT ĐỐI KHÔNG đếm nhầm sang phòng ban hay chỉ đếm số lượng nhân sự! Phải tính TitleAvgSalary, CompanyAvgSalary và lọc HAVING AVG(s.salary) > (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')!)
"""
        # 1.0.6 Phòng ban có mức thâm hụt lương (hoặc thặng dư lương) so với trung bình công ty
        elif any(k in q_low for k in ["thâm hụt", "deficit", "thấp hơn trung bình", "thấp hơn mức trung bình", "hụt lương", "thiệt thòi", "thặng dư", "surplus"]) and any(k in q_low for k in ["phòng ban", "phòng", "department", "đơn vị"]):
            is_single_dept = any(k in q_low for k in ["phòng ban nào", "phòng nào", "đơn vị nào", "nơi nào", "lớn nhất", "cao nhất", "nhiều nhất"]) and not any(k in q_low for k in ["top", "danh sách", "các phòng", "tất cả", "từng phòng", "mỗi phòng", "toàn bộ", "bảng"])
            limit_clause = "LIMIT 1" if is_single_dept else f"LIMIT {req_limit}"
            if any(k in q_low for k in ["thâm hụt", "deficit", "thấp hơn trung bình", "thấp hơn mức trung bình", "hụt lương", "thiệt thòi"]):
                return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ MỨC THÂM HỤT LƯƠNG LỚN NHẤT SO VỚI TRUNG BÌNH CÔNG TY):
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary), 2) AS SalaryDeficit,
    ROUND(((SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01') - AVG(s.salary)) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS DeficitPercentage,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY SalaryDeficit DESC
{limit_clause};
(LƯU Ý CỰC KỲ QUAN TRỌNG:
1. Thâm hụt lương (Salary Deficit) = Lương TB Công Ty - Lương TB Phòng Ban = `(SELECT AVG(salary)...) - AVG(s.salary)`.
2. Mức thâm hụt LỚN NHẤT phải sắp xếp ORDER BY SalaryDeficit DESC để phòng ban có mức lương thấp nhất so với trung bình công ty (Human Resources) đứng đầu #1!
3. TUYỆT ĐỐI CẤM ORDER BY AvgSalary DESC vì sẽ làm Sales (phòng ban thặng dư lớn nhất) bị nhầm thành thâm hụt lớn nhất!)
"""
            else:
                return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ MỨC THẶNG DƯ LƯƠNG LỚN NHẤT SO VỚI TRUNG BÌNH CÔNG TY):
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SalarySurplus,
    ROUND((AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SurplusPercentage,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY SalarySurplus DESC
{limit_clause};
"""
        elif any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"]) and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương bình quân", "mức lương", "avg salary", "average salary"]) and any(k in q_low for k in ["xếp hạng", "thứ tự", "cao nhất", "thấp nhất", "từ cao đến thấp", "từ thấp đến cao", "giảm dần", "tăng dần", "danh sách", "top"]):
            sort_dir = "ASC" if any(k in q_low for k in ["thấp nhất đến cao nhất", "từ thấp đến cao", "tăng dần", "thấp nhất"]) and not any(k in q_low for k in ["cao nhất đến thấp nhất", "từ cao đến thấp", "giảm dần", "cao nhất"]) else "DESC"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XẾP HẠNG PHÒNG BAN THEO MỨC LƯƠNG TRUNG BÌNH):
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY AvgSalary {sort_dir}
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. Nhóm theo d.dept_no, d.dept_name và tính ROUND(AVG(s.salary), 2) AS AvgSalary!
2. Lọc nhân viên đang làm việc (de.to_date = '9999-01-01' AND s.to_date = '9999-01-01') để tính đúng mức lương thực tế hiện hành!
3. Sắp xếp ORDER BY AvgSalary {sort_dir}!)
"""
        elif (any(k in q_low for k in ["lương trung bình", "lương bình quân"]) or (
            any(k in q_low for k in ["top", "cao nhất"]) and any(k in q_low for k in ["lương", "salary"])
        )) and not any(k in q_low for k in ["nhân sự", "nhân viên", "danh sách", "liệt kê", "%", "phần trăm", "chênh lệch", "khoảng cách", "spread", "gap", "thấp nhất"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP CHỨC DANH LƯƠNG CAO NHẤT):
SELECT t.title AS Title, ROUND(AVG(s.salary), 2) AS AvgSalary
FROM salaries s
JOIN titles t ON s.emp_no = t.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY AvgSalary DESC
LIMIT {req_limit};
(BẮT BUỘC dùng bảng titles t, TUYỆT ĐỐI KHÔNG JOIN departments hay dept_emp! BẮT BUỘC dùng đúng LIMIT {req_limit} theo yêu cầu người dùng! Lưu ý: Toàn bộ CSDL hiện có 7 chức danh nên sẽ trả về 7 dòng))
"""
    return _sp_compute_targeted_hint_raw_s8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

