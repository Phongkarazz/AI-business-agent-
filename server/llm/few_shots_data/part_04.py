"""Few-shot SQL examples (part_04)."""

EXAMPLES = [
    {
        "id": "emp_tenure_cohort_salary_all",
        "domain": "employees",
        "category": "tenure_cohort_comparison",
        "tags": [
            "kỳ cựu", "mới vào", "dưới 2 năm", "trên 5 năm", "thâm niên", "từng phòng ban",
            "so sánh lương", "tenure cohort", "nén lương"
        ],
        "question": "So sánh mức lương trung bình giữa nhân viên kỳ cựu trên 5 năm và nhân viên mới vào dưới 2 năm theo từng phòng ban",
        "question_en": "Compare average salary between senior employees (> 5 years) and new hires (< 2 years) across departments.",
        "intent_explanation": "Tính thâm niên nhân viên so với ngày tuyển dụng tối đa (SELECT MAX(hire_date) FROM employees), phân nhóm kỳ cựu (> 5 năm) và mới vào (< 2 năm) theo từng phòng ban, sắp xếp theo độ chênh lệch lương giảm dần.",
        "sql_mysql": """SELECT 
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
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalaryDifference DESC;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 5 THEN s.salary END), 2) AS SeniorAvgSalary,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS NewHireAvgSalary,
    ROUND(AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 5 THEN s.salary END) - 
          AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS SalaryDifference,
    ROUND((AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 5 THEN s.salary END) - 
           AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END)) * 100.0 / 
           AVG(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN s.salary END), 2) AS DifferencePercentage,
    COUNT(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 > 5 THEN 1 END) AS SeniorCount,
    COUNT(CASE WHEN (julianday((SELECT MAX(hire_date) FROM employees)) - julianday(e.hire_date)) / 365.25 < 2 THEN 1 END) AS NewHireCount
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalaryDifference DESC;"""
    },
    {
        "id": "emp_department_group_salary_comparison",
        "domain": "employees",
        "category": "department_group_comparison",
        "tags": [
            "khối kỹ thuật", "khối thương mại", "khối kinh doanh", "development, research", "sales, marketing",
            "so sánh mức lương trung bình", "lương cao nhất", "tổng quỹ lương", "quỹ lương", "departmentgroup",
            "giữa khối kỹ thuật và khối thương mại", "so sánh giữa hai khối"
        ],
        "question": "So sánh mức lương trung bình, lương cao nhất và tổng quỹ lương giữa Khối Kỹ thuật (Development, Research) và Khối Thương mại (Sales, Marketing).",
        "question_en": "Compare average salary, maximum salary, and total payroll between Technical Block (Development, Research) and Commercial Block (Sales, Marketing).",
        "intent_explanation": "Phân loại 4 phòng ban vào 2 Khối (DepartmentGroup) bằng CASE WHEN, kết hợp bảng dept_emp và salaries với to_date = '9999-01-01' để tính Quy mô nhân sự (Headcount), Lương trung bình (AvgSalary), Lương cao nhất (MaxSalary) và Tổng quỹ lương (TotalPayroll).",
        "sql_mysql": """SELECT 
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
ORDER BY DepartmentGroup, AvgSalary DESC;""",
        "sql_sqlite": """SELECT 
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
ORDER BY DepartmentGroup, AvgSalary DESC;"""
    },
    {
        "id": "emp_inflow_outflow_yearly",
        "domain": "employees",
        "category": "headcount_movement",
        "tags": ["nhân sự vào", "nhân sự ra", "vào và ra", "tuyển dụng", "rời đi", "biến động", "inflow", "outflow", "tăng giảm", "net change"],
        "question": "Thống kê nhân sự vào và nhân sự ra năm 1999 và năm 2000",
        "question_en": "Statistics of joined (hires) and left (departures) employees in 1999 and 2000",
        "intent_explanation": "Nhân sự vào (JoinedCount) tính từ hire_date trong bảng employees. Nhân sự ra (LeftCount) tính từ to_date != '9999-01-01' trong bảng dept_emp. Kết hợp qua CTE và lọc chính xác các năm được yêu cầu bằng WHERE ay.Year IN (1999, 2000).",
        "sql_mysql": """WITH YearlyJoined AS (
    SELECT 
        YEAR(e.hire_date) AS Year,
        COUNT(DISTINCT e.emp_no) AS JoinedCount
    FROM employees e
    GROUP BY YEAR(e.hire_date)
),
YearlyLeft AS (
    SELECT 
        YEAR(de.to_date) AS Year,
        COUNT(DISTINCT de.emp_no) AS LeftCount
    FROM dept_emp de
    WHERE de.to_date != '9999-01-01'
    GROUP BY YEAR(de.to_date)
),
AllYears AS (
    SELECT Year FROM YearlyJoined
    UNION
    SELECT Year FROM YearlyLeft
)
SELECT 
    ay.Year,
    COALESCE(yj.JoinedCount, 0) AS JoinedCount,
    COALESCE(yl.LeftCount, 0) AS LeftCount,
    (COALESCE(yj.JoinedCount, 0) - COALESCE(yl.LeftCount, 0)) AS NetChange
FROM AllYears ay
LEFT JOIN YearlyJoined yj ON ay.Year = yj.Year
LEFT JOIN YearlyLeft yl ON ay.Year = yl.Year
WHERE ay.Year IN (1999, 2000)
ORDER BY ay.Year ASC;""",
        "sql_sqlite": """WITH YearlyJoined AS (
    SELECT 
        CAST(strftime('%Y', e.hire_date) AS INTEGER) AS Year,
        COUNT(DISTINCT e.emp_no) AS JoinedCount
    FROM employees e
    GROUP BY CAST(strftime('%Y', e.hire_date) AS INTEGER)
),
YearlyLeft AS (
    SELECT 
        CAST(strftime('%Y', de.to_date) AS INTEGER) AS Year,
        COUNT(DISTINCT de.emp_no) AS LeftCount
    FROM dept_emp de
    WHERE de.to_date != '9999-01-01'
    GROUP BY CAST(strftime('%Y', de.to_date) AS INTEGER)
),
AllYears AS (
    SELECT Year FROM YearlyJoined
    UNION
    SELECT Year FROM YearlyLeft
)
SELECT 
    ay.Year,
    COALESCE(yj.JoinedCount, 0) AS JoinedCount,
    COALESCE(yl.LeftCount, 0) AS LeftCount,
    (COALESCE(yj.JoinedCount, 0) - COALESCE(yl.LeftCount, 0)) AS NetChange
FROM AllYears ay
LEFT JOIN YearlyJoined yj ON ay.Year = yj.Year
LEFT JOIN YearlyLeft yl ON ay.Year = yl.Year
WHERE ay.Year IN (1999, 2000)
ORDER BY ay.Year ASC;"""
    },
    {
        "id": "emp_manager_tenure_vs_turnover",
        "domain": "employees",
        "category": "manager_tenure_turnover",
        "tags": [
            "thâm niên của quản lý", "thâm niên quản lý", "tác động đến tỷ lệ", "ảnh hưởng đến tỷ lệ",
            "tỷ lệ nhân sự nghỉ việc", "tỉ lệ nhân sự nghỉ việc", "tỷ lệ nghỉ việc", "tỉ lệ nghỉ việc",
            "nghỉ việc", "rời đi", "rời khỏi", "turnover rate", "attrition rate", "resignation rate",
            "thâm niên quản lý và nghỉ việc", "tác động của thâm niên", "mối quan hệ giữa thâm niên và nghỉ việc"
        ],
        "question": "thâm niên của quản lý có tác động đến tỷ lệ nhân sự nghỉ việc không",
        "question_en": "Does manager tenure impact employee turnover rate across departments?",
        "intent_explanation": "Thống kê thâm niên của từng Trưởng phòng hiện tại (ManagerTenureYears) và tỷ lệ nhân sự nghỉ việc theo từng phòng ban (TurnoverRatePercent = ResignedEmployees / TotalEmployees * 100) để phân tích mối tương quan và tác động điều hành.",
        "sql_mysql": """WITH DeptTurnover AS (
    SELECT 
        de.dept_no,
        COUNT(DISTINCT de.emp_no) AS TotalEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
        ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
    FROM dept_emp de
    GROUP BY de.dept_no
),
CurrentManager AS (
    SELECT 
        dm.dept_no,
        CONCAT(em.first_name, ' ', em.last_name) AS ManagerName,
        ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), dm.from_date) / 365.25, 2) AS ManagerTenureYears,
        ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), em.hire_date) / 365.25, 2) AS ManagerTotalTenureYears
    FROM dept_manager dm
    JOIN employees em ON dm.emp_no = em.emp_no
    WHERE dm.to_date = '9999-01-01'
)
SELECT 
    d.dept_name AS Department,
    cm.ManagerName,
    cm.ManagerTenureYears,
    dt.TotalEmployees,
    dt.ResignedEmployees,
    dt.ActiveEmployees,
    dt.TurnoverRatePercent
FROM departments d
JOIN DeptTurnover dt ON d.dept_no = dt.dept_no
JOIN CurrentManager cm ON d.dept_no = cm.dept_no
ORDER BY dt.TurnoverRatePercent DESC;""",
        "sql_sqlite": """WITH DeptTurnover AS (
    SELECT 
        de.dept_no,
        COUNT(DISTINCT de.emp_no) AS TotalEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
        ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
    FROM dept_emp de
    GROUP BY de.dept_no
),
CurrentManager AS (
    SELECT 
        dm.dept_no,
        em.first_name || ' ' || em.last_name AS ManagerName,
        ROUND((julianday(CASE WHEN dm.to_date = '9999-01-01' THEN '2002-08-01' ELSE dm.to_date END) - julianday(dm.from_date)) / 365.25, 2) AS ManagerTenureYears,
        ROUND((julianday(CASE WHEN dm.to_date = '9999-01-01' THEN '2002-08-01' ELSE dm.to_date END) - julianday(em.hire_date)) / 365.25, 2) AS ManagerTotalTenureYears
    FROM dept_manager dm
    JOIN employees em ON dm.emp_no = em.emp_no
    WHERE dm.to_date = '9999-01-01'
)
SELECT 
    d.dept_name AS Department,
    cm.ManagerName,
    cm.ManagerTenureYears,
    dt.TotalEmployees,
    dt.ResignedEmployees,
    dt.ActiveEmployees,
    dt.TurnoverRatePercent
FROM departments d
JOIN DeptTurnover dt ON d.dept_no = dt.dept_no
JOIN CurrentManager cm ON d.dept_no = cm.dept_no
ORDER BY dt.TurnoverRatePercent DESC;"""
    },
    {
        "id": "emp_dept_turnover_rate",
        "domain": "employees",
        "category": "dept_turnover_rate",
        "tags": [
            "tỷ lệ nghỉ việc", "tỉ lệ nghỉ việc", "tỷ lệ nhân sự nghỉ việc", "tỉ lệ nhân sự nghỉ việc",
            "tỷ lệ rời đi", "tỉ lệ rời đi", "turnover rate", "attrition rate", "resignation rate",
            "phòng ban có tỷ lệ nghỉ việc cao nhất", "tỷ lệ nghỉ việc theo phòng ban"
        ],
        "question": "Tỷ lệ nhân sự nghỉ việc theo từng phòng ban là bao nhiêu?",
        "question_en": "What is the employee turnover rate by department?",
        "intent_explanation": "Join departments với dept_emp để đếm tổng số nhân sự từng thuộc phòng ban và số nhân sự đã rời đi (to_date != '9999-01-01'), từ đó tính tỷ lệ nghỉ việc (%) theo từng phòng ban.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS TotalEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
    ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
GROUP BY d.dept_no, d.dept_name
ORDER BY TurnoverRatePercent DESC;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS TotalEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
    ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
GROUP BY d.dept_no, d.dept_name
ORDER BY TurnoverRatePercent DESC;"""
    },
    {
        "id": "choco_quarterly_top5_consistency",
        "domain": "awesome_chocolates",
        "category": "quarterly_consistency",
        "tags": ["top 5", "tất cả các quý", "4 quý", "quý", "sản phẩm", "ổn định", "nhất quán", "quarterly", "luôn nằm trong top 5"],
        "question": "Xác định sản phẩm luôn nằm trong top 5 ở tất cả các quý trong năm 2022",
        "question_en": "Identify products that consistently ranked in the top 5 across all 4 quarters of 2022",
        "intent_explanation": "Tính doanh số theo từng quý cho mỗi sản phẩm, dùng DENSE_RANK() để xếp hạng trong mỗi quý, sau đó lọc các sản phẩm có Rank <= 5 ở đủ cả 4 quý.",
        "sql_mysql": """WITH QuarterlyProductSales AS (
    SELECT 
        p.PID,
        p.Product,
        QUARTER(s.SaleDate) AS SalesQuarter,
        SUM(s.Amount) AS TotalRevenue,
        DENSE_RANK() OVER (
            PARTITION BY QUARTER(s.SaleDate) 
            ORDER BY SUM(s.Amount) DESC
        ) AS QtrRank
    FROM products p
    JOIN sales s ON p.PID = s.PID
    WHERE YEAR(s.SaleDate) = 2022
    GROUP BY p.PID, p.Product, QUARTER(s.SaleDate)
),
Top5Quarterly AS (
    SELECT PID, Product, SalesQuarter
    FROM QuarterlyProductSales
    WHERE QtrRank <= 5
)
SELECT 
    Product,
    COUNT(DISTINCT SalesQuarter) AS QuartersInTop5
FROM Top5Quarterly
GROUP BY PID, Product
HAVING COUNT(DISTINCT SalesQuarter) = 4;""",
        "sql_sqlite": """WITH QuarterlyProductSales AS (
    SELECT 
        p.PID,
        p.Product,
        CAST((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3 AS INTEGER) AS SalesQuarter,
        SUM(s.Amount) AS TotalRevenue,
        DENSE_RANK() OVER (
            PARTITION BY CAST((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3 AS INTEGER) 
            ORDER BY SUM(s.Amount) DESC
        ) AS QtrRank
    FROM products p
    JOIN sales s ON p.PID = s.PID
    WHERE strftime('%Y', s.SaleDate) = '2022'
    GROUP BY p.PID, p.Product, SalesQuarter
),
Top5Quarterly AS (
    SELECT PID, Product, SalesQuarter
    FROM QuarterlyProductSales
    WHERE QtrRank <= 5
)
SELECT 
    Product,
    COUNT(DISTINCT SalesQuarter) AS QuartersInTop5
FROM Top5Quarterly
GROUP BY PID, Product
HAVING COUNT(DISTINCT SalesQuarter) = 4;"""
    },
]
