"""Few-shot SQL examples (part_01)."""

EXAMPLES = [
    {
        "id": "emp_department_avg_salary",
        "domain": "employees",
        "category": "department_salary",
        "tags": [
            "mức lương trung bình của nhân viên theo từng phòng ban",
            "mức lương trung bình theo từng phòng ban",
            "mức lương trung bình của nhân viên",
            "lương trung bình theo phòng ban",
            "lương trung bình của nhân viên theo phòng ban",
            "mức lương trung bình",
            "theo từng phòng ban",
            "average salary of employees by department",
            "average salary by department"
        ],
        "question": "Mức lương trung bình của nhân viên theo từng phòng ban",
        "question_en": "Average salary of employees by department",
        "intent_explanation": "Join departments với dept_emp và salaries (lọc to_date = '9999-01-01' cho cả hai bảng để tính nhân sự và mức lương hiện tại), nhóm theo phòng ban để tính quy mô (Headcount) và mức lương trung bình (AvgSalary), sắp xếp giảm dần theo mức lương trung bình.",
        "sql_mysql": """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY AvgSalary DESC;""",
        "sql_sqlite": """SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY AvgSalary DESC;"""
    },
    {
        "id": "emp_salary_spread_dept",
        "domain": "employees",
        "category": "salary_spread",
        "tags": ["chênh lệch lương", "khoảng cách lương", "salary spread", "phòng ban", "cte", "biên độ", "chênh lệch"],
        "question": "Phòng ban nào có mức chênh lệch lương lớn nhất giữa nhân viên cao nhất và thấp nhất?",
        "question_en": "Which department has the largest salary spread between its highest and lowest paid employee?",
        "intent_explanation": "Dùng CTE nhóm theo phòng ban, tính MAX(salary) - MIN(salary) của nhân sự đang làm việc (to_date = '9999-01-01'), sau đó ORDER BY DESC LIMIT 1.",
        "sql_mysql": """WITH DeptSalarySpread AS (
    SELECT 
        d.dept_name AS Department,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT Department, MaxSalary, MinSalary, SalarySpread
FROM DeptSalarySpread
ORDER BY SalarySpread DESC
LIMIT 1;""",
        "sql_sqlite": """WITH DeptSalarySpread AS (
    SELECT 
        d.dept_name AS Department,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT Department, MaxSalary, MinSalary, SalarySpread
FROM DeptSalarySpread
ORDER BY SalarySpread DESC
LIMIT 1;"""
    },
    {
        "id": "emp_salary_spread_group_comparison",
        "domain": "employees",
        "category": "salary_spread",
        "tags": [
            "chênh lệch mức lương", "chênh lệch lương", "nhóm cao nhất và nhóm thấp nhất",
            "nhóm cao nhất", "nhóm thấp nhất", "giữa nhóm cao nhất", "giữa nhóm", "khoảng cách lương",
            "phân tích sự chênh lệch", "salary spread", "phòng ban", "so sánh nhóm", "các nhóm"
        ],
        "question": "Phân tích sự chênh lệch mức lương giữa nhóm cao nhất và nhóm thấp nhất",
        "question_en": "Analyze the salary difference between the highest and lowest group",
        "intent_explanation": "Nhóm theo từng phòng ban (nhóm nhân sự), tính mức lương cao nhất, thấp nhất, trung bình và khoảng chênh lệch lương (SalarySpread = MAX - MIN), sau đó sắp xếp theo mức độ chênh lệch giảm dần để đối chiếu rõ nhóm cao nhất vs nhóm thấp nhất.",
        "sql_mysql": """WITH DeptSalaryStats AS (
    SELECT 
        d.dept_name AS Department,
        ROUND(AVG(s.salary), 2) AS AvgSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
        COUNT(DISTINCT de.emp_no) AS Headcount
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department,
    AvgSalary,
    MaxSalary,
    MinSalary,
    SalarySpread,
    ROUND((MaxSalary - MinSalary) * 100.0 / MinSalary, 2) AS SpreadRatioPct,
    Headcount
FROM DeptSalaryStats
ORDER BY SalarySpread DESC;""",
        "sql_sqlite": """WITH DeptSalaryStats AS (
    SELECT 
        d.dept_name AS Department,
        ROUND(AVG(s.salary), 2) AS AvgSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
        COUNT(DISTINCT de.emp_no) AS Headcount
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
)
SELECT 
    Department,
    AvgSalary,
    MaxSalary,
    MinSalary,
    SalarySpread,
    ROUND((MaxSalary - MinSalary) * 100.0 / MinSalary, 2) AS SpreadRatioPct,
    Headcount
FROM DeptSalaryStats
ORDER BY SalarySpread DESC;"""
    },
    {
        "id": "emp_salary_peak_valley_period",
        "domain": "employees",
        "category": "time_peak_valley",
        "tags": ["khoảng thời gian", "thời gian nào", "thời điểm nào", "giai đoạn", "giai đoạn đạt đỉnh", "mức lương cao nhất và thấp nhất", "cao nhất và thấp nhất", "peak period", "chu kỳ lương", "năm đạt đỉnh", "đỉnh và đáy", "highest and lowest period"],
        "question": "Khoảng thời gian nào ghi nhận mức lương cao nhất và thấp nhất?",
        "question_en": "Which time period recorded the highest and lowest salary?",
        "intent_explanation": "Dùng CTE nhóm theo từng năm `YEAR(from_date)` trên bảng salaries để tính mức lương bình quân, cao nhất, thấp nhất và gán nhãn cực trị đỉnh - đáy qua các năm.",
        "sql_mysql": """WITH YearlySalaryStats AS (
    SELECT 
        YEAR(s.from_date) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY YEAR(s.from_date)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;""",
        "sql_sqlite": """WITH YearlySalaryStats AS (
    SELECT 
        CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;"""
    },
    {
        "id": "emp_active_headcount_by_year_history",
        "domain": "employees",
        "category": "active_headcount_history",
        "tags": ["từ năm 1985 đến 2002 có bao nhiêu nhân viên còn đang làm việc", "từ năm 1985 đến năm 2002", "có bao nhiêu nhân viên còn đang làm việc", "nhân viên còn đang làm việc qua từng năm", "số lượng nhân viên đang làm việc theo từng năm", "headcount qua các năm", "active headcount by year", "làm việc từ năm 1985 đến 2002"],
        "question": "Từ năm 1985 đến năm 2002 có bao nhiêu nhân viên còn đang làm việc?",
        "question_en": "From 1985 to 2002, how many employees were active/working each year?",
        "intent_explanation": "Sử dụng CTE đệ quy tạo danh sách các năm từ 1985 đến 2002 rồi JOIN với bảng `dept_emp` với điều kiện năm bắt đầu làm việc `<= year` và ngày kết thúc `de.to_date = '9999-01-01' OR YEAR(de.to_date) >= year`. Trả về 2 cột: `year` và `active_headcount` sắp xếp tăng dần theo `year`.",
        "sql_mysql": """WITH RECURSIVE Years AS (
    SELECT 1985 AS year
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < 2002
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON YEAR(de.from_date) <= y.year 
    AND (de.to_date = '9999-01-01' OR YEAR(de.to_date) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;""",
        "sql_sqlite": """WITH RECURSIVE Years(year) AS (
    SELECT 1985
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < 2002
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON CAST(strftime('%Y', de.from_date) AS INTEGER) <= y.year 
    AND (de.to_date = '9999-01-01' OR CAST(strftime('%Y', de.to_date) AS INTEGER) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;"""
    },
    {
        "id": "emp_company_salary_trend_yearly",
        "domain": "employees",
        "category": "salary_trend",
        "tags": ["thay đổi như thế nào qua các năm", "mức lương trung bình của toàn công ty thay đổi như thế nào", "lương trung bình qua các năm", "lương thay đổi như thế nào qua các năm", "xu hướng lương qua các năm", "mức lương trung bình", "thay đổi như thế nào", "toàn công ty qua các năm", "average salary trend across years"],
        "question": "Mức lương trung bình của toàn công ty thay đổi như thế nào qua các năm?",
        "question_en": "How did the average salary of the entire company change over the years?",
        "intent_explanation": "Nhóm theo năm trên bảng salaries để tính mức lương trung bình (AverageSalary) của toàn công ty theo từng năm theo đúng thứ tự thời gian tuần tự từ 1985 đến 2002. TUYỆT ĐỐI KHÔNG TỰ JOIN BẢNG tạo cột Year1/Year2.",
        "sql_mysql": """SELECT 
    YEAR(s.from_date) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC;""",
        "sql_sqlite": """SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY Year ASC;"""
    },
    {
        "id": "emp_salary_compression_yearly",
        "domain": "employees",
        "category": "salary_compression",
        "tags": ["ép lương", "tỷ lệ ép lương", "nén lương", "tỷ lệ nén lương", "salary compression", "wage compression", "năm nào", "cao nhất", "pay compression", "biên độ lương"],
        "question": "Năm nào thể hiện tỷ lệ ép lương cao nhất?",
        "question_en": "Which year exhibits the highest wage/salary compression ratio?",
        "intent_explanation": "Nhóm theo năm trên bảng salaries để tính mức lương tối thiểu (MinSalary), trung bình (AvgSalary), tối đa (MaxSalary), khoảng chênh lệch (SalarySpread = MAX - MIN), tỷ lệ nén lương (WageCompressionPct = MIN * 100 / AVG) và tỷ số lương (PayRatio = MAX / MIN), sau đó ORDER BY WageCompressionPct DESC.",
        "sql_mysql": """SELECT 
    YEAR(s.from_date) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(MAX(s.salary) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY WageCompressionPct DESC;""",
        "sql_sqlite": """SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    MIN(s.salary) AS MinSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    ROUND(CAST(MIN(s.salary) AS FLOAT) * 100.0 / AVG(s.salary), 2) AS WageCompressionPct,
    ROUND(CAST(MAX(s.salary) AS FLOAT) / MIN(s.salary), 2) AS PayRatio
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY WageCompressionPct DESC;"""
    },
    {
        "id": "emp_salary_compression_dept",
        "domain": "employees",
        "category": "salary_compression",
        "tags": ["ép lương", "tỷ lệ ép lương", "tỉ lệ ép lương", "bị ép lương", "nén lương", "tỷ lệ nén lương", "salary compression", "wage compression", "phòng ban", "phòng ban nào", "lớn nhất", "cao nhất", "pay compression"],
        "question": "Phòng ban nào có tỉ lệ bị ép lương lớn nhất?",
        "question_en": "Which department has the highest wage/salary compression ratio?",
        "intent_explanation": "Nhóm theo phòng ban trên bảng departments JOIN dept_emp và salaries với to_date = '9999-01-01' để tính quy mô (ActiveHeadcount), mức lương tối thiểu (MinSalary), trung bình (AvgSalary), tối đa (MaxSalary), khoảng chênh lệch (SalarySpread = MAX - MIN), tỷ lệ nén lương (WageCompressionPct = MIN * 100 / AVG) và tỷ số lương (PayRatio = MAX / MIN), sau đó ORDER BY WageCompressionPct DESC LIMIT 10.",
        "sql_mysql": """SELECT 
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
LIMIT 10;""",
        "sql_sqlite": """SELECT 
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
LIMIT 10;"""
    },
]
