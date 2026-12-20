"""Few-shot SQL examples (part_12)."""

EXAMPLES = [
    {
        "id": "northwind_amount_due_extremes_comparison",
        "domain": "northwind",
        "category": "extremes",
        "tags": [
            "chênh lệch", "sự chênh lệch", "nhóm cao nhất và nhóm thấp nhất", "nhóm cao nhất", "nhóm thấp nhất",
            "khoảng cách", "amount due", "amount_due", "extremes", "spread", "cực trị"
        ],
        "question": "Phân tích sự chênh lệch amount due giữa nhóm cao nhất và nhóm thấp nhất?",
        "question_en": "Analyze the amount due difference between the highest and lowest groups?",
        "intent_explanation": "Nhóm theo khách hàng trên bảng orders JOIN order_details và customers, tính tổng, trung bình, lớn nhất, nhỏ nhất và độ chênh lệch (AmountSpread = MaxAmountDue - MinAmountDue), sắp xếp giảm dần theo TotalAmountDue.",
        "sql_mysql": """WITH CustomerDueSummary AS (
    SELECT 
        COALESCE(c.company, CONCAT(c.first_name, ' ', c.last_name), 'Unknown') AS CustomerGroup,
        COALESCE(c.country_region, 'Unknown') AS Country,
        COUNT(DISTINCT o.id) AS TotalOrders,
        ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
        ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDue,
        ROUND(MAX(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS MaxAmountDue,
        ROUND(MIN(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS MinAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    LEFT JOIN customers c ON o.customer_id = c.id
    GROUP BY c.id, CustomerGroup, c.country_region
)
SELECT 
    CustomerGroup,
    Country,
    TotalOrders,
    TotalAmountDue,
    AvgAmountDue,
    MaxAmountDue,
    MinAmountDue,
    ROUND(MaxAmountDue - MinAmountDue, 2) AS AmountSpread
FROM CustomerDueSummary
ORDER BY TotalAmountDue DESC;""",
        "sql_sqlite": """WITH CustomerDueSummary AS (
    SELECT 
        COALESCE(c.company, c.first_name || ' ' || c.last_name, 'Unknown') AS CustomerGroup,
        COALESCE(c.country_region, 'Unknown') AS Country,
        COUNT(DISTINCT o.id) AS TotalOrders,
        ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
        ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDue,
        ROUND(MAX(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS MaxAmountDue,
        ROUND(MIN(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS MinAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    LEFT JOIN customers c ON o.customer_id = c.id
    GROUP BY c.id, CustomerGroup, c.country_region
)
SELECT 
    CustomerGroup,
    Country,
    TotalOrders,
    TotalAmountDue,
    AvgAmountDue,
    MaxAmountDue,
    MinAmountDue,
    ROUND(MaxAmountDue - MinAmountDue, 2) AS AmountSpread
FROM CustomerDueSummary
ORDER BY TotalAmountDue DESC;"""
    },
    {
        "id": "northwind_job_title_amount_due_above_avg",
        "domain": "northwind",
        "category": "above_average",
        "tags": [
            "vị trí công việc", "vị trí", "chức vụ", "chức danh", "job_title", "job title",
            "amount due", "amount_due", "vượt trên mức trung bình", "mức trung bình", "trung bình", "above average"
        ],
        "question": "Những vị trí công việc nào có amount due vượt trên mức trung bình?",
        "question_en": "Which job titles have an amount due exceeding the average?",
        "intent_explanation": "Trong Northwind, chức vụ/vị trí công việc nằm ở cột employees.job_title (e.job_title), tính amount_due từ orders JOIN order_details. Liên kết employees -> orders -> order_details qua e.id = o.employee_id và o.id = od.order_id, gom nhóm theo e.job_title và lọc HAVING AVG(od.quantity * od.unit_price * (1 - od.discount)) > mức trung bình toàn bộ đơn hàng.",
        "sql_mysql": """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDue,
    (SELECT ROUND(AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))), 2) FROM order_details od2) AS CompanyAvgAmountDue,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) - (SELECT AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))) FROM order_details od2), 2) AS AmountSurplus
FROM employees e
JOIN orders o ON e.id = o.employee_id
JOIN order_details od ON o.id = od.order_id
GROUP BY e.job_title
HAVING AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) > (SELECT AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))) FROM order_details od2)
ORDER BY AvgAmountDue DESC;""",
        "sql_sqlite": """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDue,
    (SELECT ROUND(AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))), 2) FROM order_details od2) AS CompanyAvgAmountDue,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) - (SELECT AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))) FROM order_details od2), 2) AS AmountSurplus
FROM employees e
JOIN orders o ON e.id = o.employee_id
JOIN order_details od ON o.id = od.order_id
GROUP BY e.job_title
HAVING AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) > (SELECT AVG(od2.quantity * od2.unit_price * (1 - COALESCE(od2.discount, 0))) FROM order_details od2)
ORDER BY AvgAmountDue DESC;"""
    },
    {
        "id": "northwind_job_title_headcount_comparison",
        "domain": "northwind",
        "category": "headcount",
        "tags": [
            "so sánh", "employee count", "headcount", "job title", "job_title", "chức danh", "chức vụ",
            "vị trí", "số lượng nhân sự", "số lượng nhân viên", "nhân sự", "nhân viên", "quy mô"
        ],
        "question": "So sánh Employee Count giữa các Job Title hàng đầu?",
        "question_en": "Compare Employee Count across top Job Titles?",
        "intent_explanation": "Trong Northwind, chức danh nằm ở employees.job_title, đếm số lượng nhân viên bằng COUNT(DISTINCT e.id), tính tỷ lệ % trên tổng nhân sự toàn công ty và gom nhóm theo e.job_title, sắp xếp giảm dần.",
        "sql_mysql": """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    ROUND(COUNT(DISTINCT e.id) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees e
GROUP BY e.job_title
ORDER BY EmployeeCount DESC;""",
        "sql_sqlite": """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    ROUND(COUNT(DISTINCT e.id) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees e
GROUP BY e.job_title
ORDER BY EmployeeCount DESC;"""
    },
    {
        "id": "northwind_amount_due_trend_by_lastname",
        "domain": "northwind",
        "category": "monthly_trend",
        "tags": [
            "xu hướng", "amount due", "amount_due", "last name", "lastname", "thay đổi", "theo thời gian", "từng tháng", "hóa đơn", "công nợ"
        ],
        "question": "Xu hướng tổng amount due theo từng last name thay đổi như thế nào?",
        "question_en": "How does the trend of total amount due change across each last name over time?",
        "intent_explanation": "Trong Northwind, tính amount_due từ bảng orders và order_details (od.quantity * od.unit_price * (1 - od.discount)), last_name nằm ở bảng customers (c.last_name) hoặc employees (e.last_name). Liên kết orders o JOIN order_details od ON o.id = od.order_id LEFT JOIN customers c ON o.customer_id = c.id, trích xuất tháng từ order_date, gom nhóm theo Month và LastName.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(o.order_date, '%Y-%m') AS Month,
    COALESCE(c.last_name, e.last_name, 'Unknown') AS LastName,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue
FROM orders o
JOIN order_details od ON o.id = od.order_id
LEFT JOIN customers c ON o.customer_id = c.id
LEFT JOIN employees e ON o.employee_id = e.id
WHERE o.order_date IS NOT NULL
GROUP BY Month, LastName
ORDER BY Month ASC, TotalAmountDue DESC;""",
        "sql_sqlite": """SELECT 
    substr(o.order_date, 1, 7) AS Month,
    COALESCE(c.last_name, e.last_name, 'Unknown') AS LastName,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue
FROM orders o
JOIN order_details od ON o.id = od.order_id
LEFT JOIN customers c ON o.customer_id = c.id
LEFT JOIN employees e ON o.employee_id = e.id
WHERE o.order_date IS NOT NULL
GROUP BY Month, LastName
ORDER BY Month ASC, TotalAmountDue DESC;"""
    },
    {
        "id": "northwind_avg_amount_due_by_city_comparison",
        "domain": "northwind",
        "category": "comparison",
        "tags": [
            "so sánh", "amount due", "amount_due", "trung bình", "thành phố", "city", "giữa các thành phố",
            "doanh thu", "bình quân", "compare", "average"
        ],
        "question": "So sánh amount due trung bình giữa các thành phố",
        "question_en": "Compare average amount due across cities",
        "intent_explanation": "Trong CSDL Northwind, tính amount_due từ bảng orders JOIN order_details (od.quantity * od.unit_price * (1 - od.discount)), thành phố lấy từ COALESCE(o.ship_city, c.city, 'Unknown'). Nhóm theo City và tính TotalOrders, TotalAmountDue, AvgAmountDuePerOrder.",
        "sql_mysql": """SELECT 
    COALESCE(o.ship_city, c.city, 'Unknown') AS City,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) / NULLIF(COUNT(DISTINCT o.id), 0), 2) AS AvgAmountDuePerOrder,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDuePerItem
FROM orders o
JOIN order_details od ON o.id = od.order_id
LEFT JOIN customers c ON o.customer_id = c.id
WHERE o.ship_city IS NOT NULL OR c.city IS NOT NULL
GROUP BY City
ORDER BY AvgAmountDuePerOrder DESC;""",
        "sql_sqlite": """SELECT 
    COALESCE(o.ship_city, c.city, 'Unknown') AS City,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) / NULLIF(COUNT(DISTINCT o.id), 0), 2) AS AvgAmountDuePerOrder,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDuePerItem
FROM orders o
JOIN order_details od ON o.id = od.order_id
LEFT JOIN customers c ON o.customer_id = c.id
WHERE o.ship_city IS NOT NULL OR c.city IS NOT NULL
GROUP BY City
ORDER BY AvgAmountDuePerOrder DESC;"""
    },
    {
        "id": "northwind_monthly_amount_due_peak_valley",
        "domain": "northwind",
        "category": "extremes",
        "tags": [
            "khoảng thời gian", "thời gian", "tháng nào", "thời điểm", "cao nhất và thấp nhất", "đỉnh và đáy",
            "peak and valley", "amount due", "amount_due", "doanh thu", "ghi nhận"
        ],
        "question": "Khoảng thời gian nào ghi nhận amount due cao nhất và thấp nhất?",
        "question_en": "Which time period recorded the highest and lowest amount due?",
        "intent_explanation": "Trong CSDL Northwind, tổng hợp amount_due theo từng tháng từ orders JOIN order_details, sau đó dùng CTE Extremes để tìm tháng có doanh thu cao nhất (Peak) và thấp nhất (Valley).",
        "sql_mysql": """WITH MonthlyAmountDue AS (
    SELECT 
        DATE_FORMAT(o.order_date, '%Y-%m') AS Month,
        COUNT(DISTINCT o.id) AS TotalOrders,
        ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    WHERE o.order_date IS NOT NULL
    GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
),
Extremes AS (
    SELECT 
        MAX(TotalAmountDue) AS MaxAmountDue,
        MIN(TotalAmountDue) AS MinAmountDue
    FROM MonthlyAmountDue
)
SELECT 
    m.Month,
    m.TotalOrders,
    m.TotalAmountDue,
    CASE 
        WHEN m.TotalAmountDue = e.MaxAmountDue THEN 'Cao nhất (Peak)'
        WHEN m.TotalAmountDue = e.MinAmountDue THEN 'Thấp nhất (Valley)'
    END AS PeriodStatus
FROM MonthlyAmountDue m
CROSS JOIN Extremes e
WHERE m.TotalAmountDue = e.MaxAmountDue OR m.TotalAmountDue = e.MinAmountDue
ORDER BY m.TotalAmountDue DESC;""",
        "sql_sqlite": """WITH MonthlyAmountDue AS (
    SELECT 
        substr(o.order_date, 1, 7) AS Month,
        COUNT(DISTINCT o.id) AS TotalOrders,
        ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    WHERE o.order_date IS NOT NULL
    GROUP BY substr(o.order_date, 1, 7)
),
Extremes AS (
    SELECT 
        MAX(TotalAmountDue) AS MaxAmountDue,
        MIN(TotalAmountDue) AS MinAmountDue
    FROM MonthlyAmountDue
)
SELECT 
    m.Month,
    m.TotalOrders,
    m.TotalAmountDue,
    CASE 
        WHEN m.TotalAmountDue = e.MaxAmountDue THEN 'Cao nhất (Peak)'
        WHEN m.TotalAmountDue = e.MinAmountDue THEN 'Thấp nhất (Valley)'
    END AS PeriodStatus
FROM MonthlyAmountDue m
CROSS JOIN Extremes e
WHERE m.TotalAmountDue = e.MaxAmountDue OR m.TotalAmountDue = e.MinAmountDue
ORDER BY m.TotalAmountDue DESC;"""
    },
    {
        "id": "choco_crm_ticket_latency_by_dimension",
        "domain": "awesome_chocolates",
        "category": "crm_support",
        "tags": [
            "ticket", "crm_tickets", "phiếu hỗ trợ", "kênh hỗ trợ", "channel",
            "status", "trạng thái", "firstreplyminutes", "phản hồi đầu tiên"
        ],
        "question": "Thống kê số lượng ticket theo Kênh hỗ trợ (Channel) và Trạng thái (Status), kèm thời gian phản hồi đầu tiên trung bình (FirstReplyMinutes)",
        "question_en": "Summarize ticket counts by Channel and Status with average FirstReplyMinutes",
        "intent_explanation": "Truy vấn trực tiếp bảng crm_tickets. Cột FirstReplyMinutes đã là số phút (FLOAT), dùng AVG(t.FirstReplyMinutes), tuyệt đối không dùng TIMESTAMPDIFF.",
        "sql_mysql": """SELECT
    t.Channel,
    t.Status,
    COUNT(*) AS TicketCount,
    ROUND(AVG(t.FirstReplyMinutes), 2) AS AvgFirstReplyMinutes
FROM crm_tickets t
GROUP BY t.Channel, t.Status
ORDER BY t.Channel ASC, TicketCount DESC;""",
        "sql_sqlite": """SELECT
    t.Channel,
    t.Status,
    COUNT(*) AS TicketCount,
    ROUND(AVG(t.FirstReplyMinutes), 2) AS AvgFirstReplyMinutes
FROM crm_tickets t
GROUP BY t.Channel, t.Status
ORDER BY t.Channel ASC, TicketCount DESC;"""
    },
    {
        "id": "choco_crm_ticket_solved_rate_by_customer_type",
        "domain": "awesome_chocolates",
        "category": "crm_support",
        "tags": [
            "ticket", "crm_tickets", "customertype", "loại khách hàng", "new", "returned",
            "solved", "giải quyết xong", "fullresolvehours", "thời gian xử lý"
        ],
        "question": "So sánh tỷ lệ giải quyết xong (Status = 'Solved') và thời gian xử lý trung bình (FullResolveHours) giữa nhóm khách hàng mới (New) và khách hàng quay lại (Returned)",
        "question_en": "Compare Solved ticket rate and average FullResolveHours between New and Returned CustomerType",
        "intent_explanation": "Truy vấn trực tiếp bảng crm_tickets, nhóm theo CustomerType. Tính SolvedRatePct bằng SUM(CASE WHEN Status='Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) và AVG(FullResolveHours).",
        "sql_mysql": """SELECT
    t.CustomerType,
    COUNT(*) AS TotalTickets,
    SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) AS SolvedTickets,
    ROUND(SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS SolvedRatePct,
    ROUND(AVG(t.FullResolveHours), 2) AS AvgFullResolveHours
FROM crm_tickets t
GROUP BY t.CustomerType
ORDER BY SolvedRatePct DESC;""",
        "sql_sqlite": """SELECT
    t.CustomerType,
    COUNT(*) AS TotalTickets,
    SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) AS SolvedTickets,
    ROUND(SUM(CASE WHEN t.Status = 'Solved' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS SolvedRatePct,
    ROUND(AVG(t.FullResolveHours), 2) AS AvgFullResolveHours
FROM crm_tickets t
GROUP BY t.CustomerType
ORDER BY SolvedRatePct DESC;"""
    },
]
