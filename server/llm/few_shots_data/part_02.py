"""Few-shot SQL examples (part_02)."""

EXAMPLES = [
    {
        "id": "emp_top10_percent_salary",
        "domain": "employees",
        "category": "window_function",
        "tags": ["top 10%", "phân vị", "percentile", "thu nhập cao nhất", "window function", "ntile", "xếp hạng"],
        "question": "Danh sách nhân viên thuộc top 10% có thu nhập cao nhất hiện tại",
        "question_en": "List employees who fall into the top 10% highest salaries currently",
        "intent_explanation": "Sử dụng hàm phân vị NTILE(10) OVER (ORDER BY s.salary DESC) trên bảng lương hiện tại và lọc nhóm 1.",
        "sql_mysql": """WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        s.salary AS CurrentSalary,
        NTILE(10) OVER (ORDER BY s.salary DESC) AS SalaryDecile
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
)
SELECT emp_no, FullName, CurrentSalary
FROM RankedSalaries
WHERE SalaryDecile = 1
ORDER BY CurrentSalary DESC
LIMIT 10;""",
        "sql_sqlite": """WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        (e.first_name || ' ' || e.last_name) AS FullName,
        s.salary AS CurrentSalary,
        NTILE(10) OVER (ORDER BY s.salary DESC) AS SalaryDecile
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
)
SELECT emp_no, FullName, CurrentSalary
FROM RankedSalaries
WHERE SalaryDecile = 1
ORDER BY CurrentSalary DESC
LIMIT 10;"""
    },
    {
        "id": "emp_dept_avg_above_company",
        "domain": "employees",
        "category": "benchmark_comparison",
        "tags": ["cao hơn trung bình", "trung bình toàn công ty", "benchmark", "so sánh", "phòng ban", "lương", "lớn hơn trung bình"],
        "question": "Những phòng ban nào có mức lương trung bình cao hơn mức lương trung bình của toàn công ty?",
        "question_en": "Which departments have an average salary higher than the overall company average?",
        "intent_explanation": "So sánh AVG(salary) theo từng phòng ban với subquery tính lương bình quân toàn công ty.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS DeptAvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
HAVING AVG(s.salary) > (
    SELECT AVG(salary) 
    FROM salaries 
    WHERE to_date = '9999-01-01'
)
ORDER BY DeptAvgSalary DESC;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS DeptAvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
HAVING AVG(s.salary) > (
    SELECT AVG(salary) 
    FROM salaries 
    WHERE to_date = '9999-01-01'
)
ORDER BY DeptAvgSalary DESC;"""
    },
    {
        "id": "emp_raise_count_tenure",
        "domain": "employees",
        "category": "aggregation",
        "tags": ["số lần tăng lương", "tăng lương", "thâm niên", "nhiều lần nhất", "raisecount", "lần tăng"],
        "question": "Top 10 nhân viên được tăng lương nhiều lần nhất trong lịch sử",
        "question_en": "Top 10 employees who received the highest number of salary raises in history",
        "intent_explanation": "Đếm số bản ghi trong bảng salaries cho mỗi nhân viên trừ đi 1 (mức lương khởi điểm không tính là lần tăng).",
        "sql_mysql": """SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
    (COUNT(s.salary) - 1) AS RaiseCount,
    MAX(s.salary) AS CurrentSalary
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no
GROUP BY e.emp_no, e.first_name, e.last_name
HAVING COUNT(s.salary) > 1
ORDER BY RaiseCount DESC, CurrentSalary DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    e.emp_no,
    (e.first_name || ' ' || e.last_name) AS FullName,
    (COUNT(s.salary) - 1) AS RaiseCount,
    MAX(s.salary) AS CurrentSalary
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no
GROUP BY e.emp_no, e.first_name, e.last_name
HAVING COUNT(s.salary) > 1
ORDER BY RaiseCount DESC, CurrentSalary DESC
LIMIT 10;"""
    },
    {
        "id": "emp_gender_salary_by_dept",
        "domain": "employees",
        "category": "comparison",
        "tags": ["giới tính", "nam", "nữ", "lương bình quân", "phòng ban", "gender", "so sánh"],
        "question": "So sánh mức lương trung bình giữa nam và nữ theo từng phòng ban",
        "question_en": "Compare average salary between male and female employees by department",
        "intent_explanation": "Nhóm theo phòng ban và giới tính, tính AVG(salary) hiện tại.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    e.gender AS Gender,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT e.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN employees e ON de.emp_no = e.emp_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name, e.gender
ORDER BY d.dept_name, e.gender;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    e.gender AS Gender,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT e.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN employees e ON de.emp_no = e.emp_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name, e.gender
ORDER BY d.dept_name, e.gender;"""
    },
    {
        "id": "emp_title_salary_above_company_avg",
        "domain": "employees",
        "category": "salary_comparison",
        "tags": ["chức danh", "title", "mức lương", "lương trung bình", "vượt mức trung bình", "trên mức trung bình", "cao hơn trung bình", "salary", "avg salary"],
        "question": "Những chức danh nào có mức lương vượt trên mức trung bình?",
        "question_en": "Which job titles have an average salary above the overall company average?",
        "intent_explanation": "Tính mức lương trung bình của từng chức danh hiện tại (TitleAvgSalary) và so sánh với mức lương trung bình toàn công ty (CompanyAvgSalary), chỉ lấy những chức danh có TitleAvgSalary > CompanyAvgSalary.",
        "sql_mysql": """SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS TitleAvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SalarySurplus,
    ROUND((AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SurplusPct,
    COUNT(DISTINCT t.emp_no) AS Headcount
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
HAVING AVG(s.salary) > (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')
ORDER BY TitleAvgSalary DESC;""",
        "sql_sqlite": """SELECT 
    t.title AS Title,
    ROUND(AVG(s.salary), 2) AS TitleAvgSalary,
    (SELECT ROUND(AVG(salary), 2) FROM salaries WHERE to_date = '9999-01-01') AS CompanyAvgSalary,
    ROUND(AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SalarySurplus,
    ROUND((AVG(s.salary) - (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')) * 100.0 / (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01'), 2) AS SurplusPct,
    COUNT(DISTINCT t.emp_no) AS Headcount
FROM titles t
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
HAVING AVG(s.salary) > (SELECT AVG(salary) FROM salaries WHERE to_date = '9999-01-01')
ORDER BY TitleAvgSalary DESC;"""
    },
    {
        "id": "emp_top_titles_by_total_salary",
        "domain": "employees",
        "category": "ranking",
        "tags": ["top 10", "chức danh", "tổng số tiền", "tổng lương", "tổng mức lương", "tổng quỹ lương", "quỹ lương", "title", "total salary", "cao nhất", "nhiều tiền nhất"],
        "question": "Top 10 chức danh có tổng số tiền cao nhất",
        "question_en": "Top 10 job titles with highest total salary amount",
        "intent_explanation": "Tính tổng mức lương/quỹ lương SUM(s.salary) cho từng chức danh hiện tại (s.to_date = '9999-01-01' và t.to_date = '9999-01-01'), kèm theo mức lương trung bình và số lượng nhân viên, sắp xếp giảm dần theo tổng tiền.",
        "sql_mysql": """SELECT 
    t.title AS Title, 
    SUM(s.salary) AS TotalSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT t.emp_no) AS EmployeeCount
FROM salaries s
JOIN titles t ON s.emp_no = t.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY TotalSalary DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    t.title AS Title, 
    SUM(s.salary) AS TotalSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    COUNT(DISTINCT t.emp_no) AS EmployeeCount
FROM salaries s
JOIN titles t ON s.emp_no = t.emp_no
WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY TotalSalary DESC
LIMIT 10;"""
    },
    {
        "id": "emp_title_progression",
        "domain": "employees",
        "category": "progression",
        "tags": ["chức danh", "chuyển vị trí", "thăng chức", "số lần đổi chức danh", "titles", "bổ nhiệm"],
        "question": "Những nhân viên nào đã từng đảm nhiệm từ 3 chức danh trở lên trong công ty?",
        "question_en": "Which employees have held 3 or more distinct titles in the company?",
        "intent_explanation": "Đếm COUNT(DISTINCT title) trên bảng titles kèm danh sách chức danh hiện tại.",
        "sql_mysql": """SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
    COUNT(DISTINCT t.title) AS DistinctTitleCount
FROM employees e
JOIN titles t ON e.emp_no = t.emp_no
GROUP BY e.emp_no, e.first_name, e.last_name
HAVING COUNT(DISTINCT t.title) >= 3
ORDER BY DistinctTitleCount DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    e.emp_no,
    (e.first_name || ' ' || e.last_name) AS FullName,
    COUNT(DISTINCT t.title) AS DistinctTitleCount
FROM employees e
JOIN titles t ON e.emp_no = t.emp_no
GROUP BY e.emp_no, e.first_name, e.last_name
HAVING COUNT(DISTINCT t.title) >= 3
ORDER BY DistinctTitleCount DESC
LIMIT 10;"""
    },
    {
        "id": "emp_hiring_trend_by_year",
        "domain": "employees",
        "category": "time_series",
        "tags": ["tuyển dụng", "theo năm", "qua các năm", "số lượng tuyển", "hire_date", "xu hướng"],
        "question": "Số lượng nhân viên được tuyển dụng qua từng năm và xu hướng biến động",
        "question_en": "Number of employees hired each year and historical recruitment trend",
        "intent_explanation": "Trích xuất YEAR từ hire_date và GROUP BY theo năm tăng dần, không dùng LIMIT 10.",
        "sql_mysql": """SELECT 
    YEAR(hire_date) AS HireYear,
    COUNT(*) AS NewHiresCount
FROM employees
GROUP BY YEAR(hire_date)
ORDER BY HireYear ASC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y', hire_date) AS HireYear,
    COUNT(*) AS NewHiresCount
FROM employees
GROUP BY strftime('%Y', hire_date)
ORDER BY HireYear ASC;"""
    },
    {
        "id": "emp_dept_transfers_in_top",
        "domain": "employees",
        "category": "mobility",
        "tags": ["chuyển đến", "chuyển tới", "luân chuyển đến", "phòng ban", "nhiều nhân viên chuyển đến nhất", "transfer in", "transferred in"],
        "question": "Phòng ban nào có nhiều nhân viên chuyển đến nhất?",
        "question_en": "Which department has received the most transferred employees?",
        "intent_explanation": "Xác định các lượt chuyển phòng ban không phải là phòng ban đầu tiên (rn > 1) và gom nhóm theo phòng ban tiếp nhận.",
        "sql_mysql": """WITH EmployeeDeptRank AS (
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
LIMIT 1;""",
        "sql_sqlite": """WITH EmployeeDeptRank AS (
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
LIMIT 1;"""
    },
    {
        "id": "emp_dept_transfers_out_top",
        "domain": "employees",
        "category": "mobility",
        "tags": ["chuyển đi", "rời khỏi", "luân chuyển đi", "phòng ban", "nhiều nhân viên chuyển đi nhất", "transfer out", "transferred out"],
        "question": "Phòng ban nào có nhiều nhân viên chuyển đi nhất?",
        "question_en": "Which department had the most employees transfer out?",
        "intent_explanation": "Xác định phòng ban khởi đầu (rn = 1) của các nhân viên từng làm việc ở >= 2 phòng ban.",
        "sql_mysql": """WITH EmployeeDeptRank AS (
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
LIMIT 1;""",
        "sql_sqlite": """WITH EmployeeDeptRank AS (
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
LIMIT 1;"""
    },
]
