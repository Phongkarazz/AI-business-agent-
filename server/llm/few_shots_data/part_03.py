"""Few-shot SQL examples (part_03)."""

EXAMPLES = [
    {
        "id": "emp_dept_manager_female_rank",
        "domain": "employees",
        "category": "manager_gender_rank",
        "tags": [
            "quản lý nữ", "quản lí nữ", "quản lý nam", "quản lí nam", "nhiều quản lý nữ nhất", "nhiều quản lí nữ nhất",
            "nhiều quản lý nam nhất", "nhiều quản lí nam nhất", "trưởng phòng nữ", "trưởng phòng nam", "ban quản lý", "dept_manager"
        ],
        "question": "Phòng ban nào có nhiều quản lí Nữ nhất?",
        "question_en": "Which department has the most female managers?",
        "intent_explanation": "Join departments với dept_manager và employees để thống kê số lượng và tỷ lệ quản lý Nam, Nữ theo từng phòng ban, sắp xếp theo số lượng quản lý Nữ giảm dần.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY FemaleManagers DESC, d.dept_name ASC;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
    SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
    COUNT(*) AS TotalManagers,
    ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct,
    ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY FemaleManagers DESC, d.dept_name ASC;"""
    },
    {
        "id": "emp_recent_manager_gender_promotion",
        "domain": "employees",
        "category": "manager_gender_promotion",
        "tags": [
            "so sánh số lượng nhân sự nam và nữ", "bổ nhiệm lên vị trí quản lý", "trong 5 năm gần nhất",
            "vị trí quản lý trong 5 năm gần nhất", "quản lý nam và nữ trong 5 năm", "bổ nhiệm quản lý",
            "5 năm gần nhất của công ty", "manager promotion recent 5 years"
        ],
        "question": "So sánh số lượng nhân sự nam và nữ được bổ nhiệm lên vị trí Quản lý (Manager) trong 5 năm gần nhất của công ty?",
        "question_en": "Compare the number of male and female personnel appointed to Manager positions in the company's last 5 years?",
        "intent_explanation": "Dùng recursive CTE để tạo danh sách 5 năm liên tục gần nhất so với mốc bổ nhiệm mới nhất trong dept_manager, sau đó LEFT JOIN với thống kê bổ nhiệm nam/nữ để đảm bảo không bị khuyết thiếu các năm có 0 lượt bổ nhiệm.",
        "sql_mysql": """WITH RECURSIVE YearRange AS (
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
ORDER BY yr.Year ASC;""",
        "sql_sqlite": """WITH RECURSIVE YearRange AS (
    SELECT (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) - 4 FROM dept_manager) AS Year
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
    WHERE CAST(strftime('%Y', dm.from_date) AS INTEGER) >= (SELECT MAX(CAST(strftime('%Y', from_date) AS INTEGER)) FROM dept_manager) - 4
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
ORDER BY yr.Year ASC;"""
    },
    {
        "id": "emp_promoted_managers_after_year",
        "domain": "employees",
        "category": "promoted_managers",
        "tags": [
            "những nhân viên nào", "tuyển dụng sau năm 1990", "xuất sắc được thăng chức", "vị trí quản lý",
            "manager", "thăng chức lên vị trí quản lý", "tuyển dụng sau", "bổ nhiệm lên quản lý"
        ],
        "question": "Những nhân viên nào được tuyển dụng sau năm 1990 nhưng đã xuất sắc được thăng chức lên vị trí Quản lý (Manager)?",
        "question_en": "Which employees were hired after 1990 but were promoted to Manager positions?",
        "intent_explanation": "Trích xuất danh sách cá nhân nhân sự có ngày tuyển dụng sau năm 1990 (YEAR(e.hire_date) > 1990), join với bảng titles (title = 'Manager'), dept_manager và departments để lấy thông tin chi tiết về phòng ban quản lý và ngày bổ nhiệm.",
        "sql_mysql": """SELECT 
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
WHERE YEAR(e.hire_date) > 1990
ORDER BY e.hire_date ASC;""",
        "sql_sqlite": """SELECT 
    e.emp_no,
    (e.first_name || ' ' || e.last_name) AS FullName,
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
WHERE CAST(strftime('%Y', e.hire_date) AS INTEGER) > 1990
ORDER BY e.hire_date ASC;"""
    },
    {
        "id": "emp_time_to_promotion_by_dept",
        "domain": "employees",
        "category": "promotion_time_by_dept",
        "tags": [
            "thời gian để thăng chức", "thời gian thăng chức", "thăng chức khác nhau", "giữa các phòng ban",
            "thời gian thăng chức giữa các phòng ban", "thăng tiến", "thời gian thăng tiến", "time to promotion",
            "đổi chức danh", "thời gian chuyển chức danh", "bao lâu để thăng chức"
        ],
        "question": "Thời gian để thăng chức khác nhau như thế nào giữa các phòng ban",
        "question_en": "How does time to promotion differ across departments?",
        "intent_explanation": "Xác định các nhân viên đã được thăng chức (chuyển từ chức danh khởi đầu rn=1 sang chức danh tiếp theo rn=2), tính số ngày/năm thăng chức, sau đó join với dept_emp và departments để tính thời gian thăng chức trung bình theo từng phòng ban.",
        "sql_mysql": """WITH RankedTitles AS (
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
ORDER BY AvgYearsToPromotion ASC;""",
        "sql_sqlite": """WITH RankedTitles AS (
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
        (julianday(t2.from_date) - julianday(t1.from_date)) AS DaysToPromotion,
        ROUND((julianday(t2.from_date) - julianday(t1.from_date)) / 365.25, 2) AS YearsToPromotion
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
ORDER BY AvgYearsToPromotion ASC;"""
    },
    {
        "id": "emp_multiple_titles_progression_detail",
        "domain": "employees",
        "category": "title_progression",
        "tags": [
            "trải qua ít nhất 3 chức danh", "ít nhất 3 chức danh", "nhiều chức danh", "lộ trình chức danh",
            "chức danh đầu tiên", "chức danh hiện tại", "thời gian bắt đầu", "3 titles", "career progression",
            "thay đổi chức danh", "ít nhất ba chức danh"
        ],
        "question": "Liệt kê những nhân viên đã từng trải qua ít nhất 3 chức danh (titles) khác nhau kể từ khi gia nhập công ty, hiển thị thời gian bắt đầu chức danh đầu tiên và chức danh hiện tại.",
        "question_en": "List employees who have held at least 3 distinct titles since joining the company, showing the start date of their initial title and current title.",
        "intent_explanation": "Đếm số chức danh khác nhau của mỗi nhân viên trong bảng titles (HAVING COUNT(DISTINCT title) >= 3), xếp hạng thứ tự thời gian chức danh (rn_first = 1 cho chức danh đầu tiên, rn_last = 1 cho chức danh hiện tại/mới nhất), sau đó kết hợp với bảng employees để lấy thông tin chi tiết.",
        "sql_mysql": """WITH TitleCounts AS (
    SELECT 
        emp_no,
        COUNT(DISTINCT title) AS TitleCount
    FROM titles
    GROUP BY emp_no
    HAVING COUNT(DISTINCT title) >= 3
),
RankedTitles AS (
    SELECT 
        t.emp_no,
        t.title,
        t.from_date,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date ASC) AS rn_first,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date DESC) AS rn_last
    FROM titles t
    JOIN TitleCounts tc ON t.emp_no = tc.emp_no
)
SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
    tc.TitleCount,
    t_first.title AS InitialTitle,
    t_first.from_date AS InitialTitleStartDate,
    t_last.title AS CurrentTitle,
    t_last.from_date AS CurrentTitleStartDate
FROM TitleCounts tc
JOIN employees e ON tc.emp_no = e.emp_no
JOIN RankedTitles t_first ON tc.emp_no = t_first.emp_no AND t_first.rn_first = 1
JOIN RankedTitles t_last ON tc.emp_no = t_last.emp_no AND t_last.rn_last = 1
ORDER BY tc.TitleCount DESC, t_last.from_date DESC
LIMIT 10;""",
        "sql_sqlite": """WITH TitleCounts AS (
    SELECT 
        emp_no,
        COUNT(DISTINCT title) AS TitleCount
    FROM titles
    GROUP BY emp_no
    HAVING COUNT(DISTINCT title) >= 3
),
RankedTitles AS (
    SELECT 
        t.emp_no,
        t.title,
        t.from_date,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date ASC) AS rn_first,
        ROW_NUMBER() OVER (PARTITION BY t.emp_no ORDER BY t.from_date DESC) AS rn_last
    FROM titles t
    JOIN TitleCounts tc ON t.emp_no = tc.emp_no
)
SELECT 
    e.emp_no,
    (e.first_name || ' ' || e.last_name) AS FullName,
    tc.TitleCount,
    t_first.title AS InitialTitle,
    t_first.from_date AS InitialTitleStartDate,
    t_last.title AS CurrentTitle,
    t_last.from_date AS CurrentTitleStartDate
FROM TitleCounts tc
JOIN employees e ON tc.emp_no = e.emp_no
JOIN RankedTitles t_first ON tc.emp_no = t_first.emp_no AND t_first.rn_first = 1
JOIN RankedTitles t_last ON tc.emp_no = t_last.emp_no AND t_last.rn_last = 1
ORDER BY tc.TitleCount DESC, t_last.from_date DESC
LIMIT 10;"""
    },
    {
        "id": "emp_tenure_cohort_salary_dept",
        "domain": "employees",
        "category": "tenure_cohort_comparison",
        "tags": [
            "kỳ cựu", "mới vào", "dưới 2 năm", "trên 7 năm", "nén lương", "thâm niên", "phòng kỹ thuật",
            "development", "so sánh lương", "tenure cohort", "salary compression"
        ],
        "question": "So sánh mức lương trung bình của nhóm nhân viên mới vào dưới 2 năm với nhóm nhân viên kỳ cựu trên 7 năm tại phòng Kỹ thuật (Development) để đánh giá xem có hiện tượng nén lương không?",
        "question_en": "Compare average salaries between new hires (< 2 years) and senior employees (> 7 years) in the Development department to evaluate salary compression.",
        "intent_explanation": "Tính thâm niên nhân viên so với ngày tuyển dụng tối đa (SELECT MAX(hire_date) FROM employees), phân nhóm kỳ cựu (> 7 năm) và mới vào (< 2 năm), lọc chính xác phòng Development và tính chênh lệch lương.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 7 THEN s.salary END), 2) AS SeniorAvgSalary,
    ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS NewHireAvgSalary,
    ROUND(AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 7 THEN s.salary END) - 
          AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS SalaryDifference,
    ROUND((AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 7 THEN s.salary END) - 
           AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END)) * 100.0 / 
           AVG(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN s.salary END), 2) AS DifferencePercentage,
    COUNT(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 > 7 THEN 1 END) AS SeniorCount,
    COUNT(CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25 < 2 THEN 1 END) AS NewHireCount
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE d.dept_name = 'Development'
GROUP BY d.dept_name;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 7 THEN s.salary END), 2) AS SeniorAvgSalary,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS NewHireAvgSalary,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 7 THEN s.salary END) - 
          AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS SalaryDifference,
    ROUND((AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 7 THEN s.salary END) - 
           AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END)) * 100.0 / 
           AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS DifferencePercentage,
    COUNT(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 7 THEN 1 END) AS SeniorCount,
    COUNT(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN 1 END) AS NewHireCount
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE d.dept_name = 'Development'
GROUP BY d.dept_name;"""
    },
]
