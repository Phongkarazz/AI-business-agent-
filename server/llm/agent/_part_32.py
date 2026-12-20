from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_northwind_query(sql: str, user_query: str, schema_context: str = "", dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và bảo vệ các truy vấn trên CSDL Northwind:
    - Sửa bảng số ít thành số nhiều: product -> products, order_detail -> order_details, order -> orders, customer -> customers, employee -> employees
    - Sửa khóa chính/ngoại: p.product_id -> p.id, o.order_id -> o.id, c.customer_id -> c.id, e.employee_id -> e.id
    - Sửa cột giá/chi phí: o.price / od.price -> od.unit_price, p.price -> p.list_price
    - Sửa cột quốc gia: c.country / o.country -> c.country_region / o.ship_country_region
    - Sửa tên: p.name / p.product -> p.product_name, c.name -> CONCAT(c.first_name, ' ', c.last_name)
    """
    if not sql:
        return sql

    q_low = (user_query or "").lower()
    fixed_sql = sql

    # 1. Bảng số ít sang số nhiều
    fixed_sql = re.sub(r"(?i)\bFROM\s+product\b", "FROM products", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+product\b", "JOIN products", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bFROM\s+`product`\b", "FROM `products`", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+`product`\b", "JOIN `products`", fixed_sql)

    fixed_sql = re.sub(r"(?i)\bFROM\s+order_detail\b", "FROM order_details", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+order_detail\b", "JOIN order_details", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bFROM\s+order_items?\b", "FROM order_details", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+order_items?\b", "JOIN order_details", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bFROM\s+`order_detail`\b", "FROM `order_details`", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+`order_detail`\b", "JOIN `order_details`", fixed_sql)

    fixed_sql = re.sub(r"(?i)\bFROM\s+order\b", "FROM orders", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+order\b", "JOIN orders", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bFROM\s+`order`\b", "FROM `orders`", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+`order`\b", "JOIN `orders`", fixed_sql)

    fixed_sql = re.sub(r"(?i)\bFROM\s+customer\b", "FROM customers", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+customer\b", "JOIN customers", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bFROM\s+employee\b", "FROM employees", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bJOIN\s+employee\b", "JOIN employees", fixed_sql)

    # 2. Sửa cột giá: price -> unit_price trên order_details
    fixed_sql = re.sub(r"(?i)\b([a-z0-9_]+)\.price\b", r"\1.unit_price", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(?<![a-z0-9_])price\b", "unit_price", fixed_sql)

    # 3. Sửa p.product_id -> p.id (khóa chính của bảng products là id)
    fixed_sql = re.sub(r"(?i)\b(p|pr|prod|products)\.product_id\b", r"\1.id", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(c|cust|customers)\.customer_id\b", r"\1.id", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(e|emp|employees)\.employee_id\b", r"\1.id", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(o|ord|orders)\.order_id\b", r"\1.id", fixed_sql)

    # 4. Sửa p.name / p.product -> p.product_name
    fixed_sql = re.sub(r"(?i)\b(p|pr|prod|products)\.name\b", r"\1.product_name", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(p|pr|prod|products)\.product\b", r"\1.product_name", fixed_sql)

    # 5. Sửa c.country -> c.country_region, o.country -> o.ship_country_region, o.city -> o.ship_city, c.region -> c.country_region
    fixed_sql = re.sub(r"(?i)\b(c|cust|customers)\.country\b", r"\1.country_region", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(c|cust|customers)\.region\b", r"\1.country_region", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(o|ord|orders)\.country\b", r"\1.ship_country_region", fixed_sql)
    fixed_sql = re.sub(r"(?i)\b(o|ord|orders)\.city\b", r"\1.ship_city", fixed_sql)
    fixed_sql = re.sub(r"(?i)\bs\.(orderdate|order_date)\b", "o.order_date", fixed_sql)

    # 5.1 Xử lý câu hỏi về thành phố (So sánh amount due / doanh thu / tỷ lệ đóng góp của từng thành phố)
    is_city_query = (
        any(k in q_low for k in ["thành phố", "city", "các thành phố", "từng thành phố", "mỗi thành phố", "giữa các thành phố"])
        and any(k in q_low for k in ["amount due", "amount_due", "doanh thu", "revenue", "tổng số", "total", "trung bình", "so sánh", "đóng góp", "tỷ lệ", "tỉ lệ", "công nợ", "tiền phải trả", "bán hàng"])
    )
    if is_city_query:
        is_contrib = any(k in q_low for k in ["tỷ lệ", "phần trăm", "đóng góp", "tỷ trọng", "tỉ trọng", "tỉ lệ", "cơ cấu", "percentage", "contribution"])
        if is_contrib:
            return """WITH CityAmountDue AS (
    SELECT 
        COALESCE(o.ship_city, c.city, 'Unknown') AS City,
        SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) AS TotalAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    LEFT JOIN customers c ON o.customer_id = c.id
    WHERE o.ship_city IS NOT NULL OR c.city IS NOT NULL
    GROUP BY City
)
SELECT 
    City,
    ROUND(TotalAmountDue, 2) AS TotalAmountDue,
    ROUND(TotalAmountDue * 100.0 / (SELECT SUM(TotalAmountDue) FROM CityAmountDue), 2) AS ContributionPercentage
FROM CityAmountDue
ORDER BY ContributionPercentage DESC;"""
        else:
            return """SELECT 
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

    # 5.15 Xử lý câu hỏi Khoảng thời gian nào ghi nhận amount due / doanh thu cao nhất và thấp nhất (Peak & Valley Period)
    is_time_peak_valley = (
        any(k in q_low for k in ["khoảng thời gian", "thời gian", "tháng nào", "thời điểm", "giai đoạn", "period", "month"])
        and any(k in q_low for k in ["cao nhất và thấp nhất", "lớn nhất và nhỏ nhất", "đỉnh và đáy", "peak and valley", "cao nhất", "thấp nhất", "đỉnh điểm", "đáy"])
        and any(k in q_low for k in ["amount due", "amount_due", "doanh thu", "revenue", "công nợ", "tiền", "ghi nhận"])
    )
    if is_time_peak_valley:
        is_sqlite = "sqlite" in (dialect or "").lower()
        m_expr = "substr(o.order_date, 1, 7)" if is_sqlite else "DATE_FORMAT(o.order_date, '%Y-%m')"
        return f"""WITH MonthlyAmountDue AS (
    SELECT 
        {m_expr} AS Month,
        COUNT(DISTINCT o.id) AS TotalOrders,
        ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue
    FROM orders o
    JOIN order_details od ON o.id = od.order_id
    WHERE o.order_date IS NOT NULL
    GROUP BY Month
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

    # 5.2 Xử lý câu hỏi phân tích sự chênh lệch amount due / doanh số giữa nhóm cao nhất và nhóm thấp nhất
    is_extremes_amount_due = (
        any(k in q_low for k in ["chênh lệch", "sự chênh lệch", "khoảng cách", "spread", "gap", "difference"])
        and any(k in q_low for k in ["nhóm cao nhất", "cao nhất và thấp nhất", "nhóm thấp nhất", "cực trị", "extremes"])
    )
    if is_extremes_amount_due:
        return """WITH CustomerDueSummary AS (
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
ORDER BY TotalAmountDue DESC;"""

    # 5.3 Xử lý câu hỏi vị trí công việc có amount due / doanh thu vượt trên mức trung bình
    is_job_title_above_avg = (
        any(k in q_low for k in ["vị trí công việc", "vị trí", "chức vụ", "chức danh", "job title", "job_title", "role"])
        and any(k in q_low for k in ["vượt trên", "trung bình", "mức trung bình", "cao hơn trung bình", "above average", "greater than average", "vượt mức", "vượt"])
    )
    if is_job_title_above_avg:
        return """SELECT 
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

    # 5.35 Xử lý câu hỏi So sánh Employee Count giữa các Job Title / chức danh hàng đầu
    is_job_title_headcount = (
        any(k in q_low for k in ["chức vụ", "chức danh", "job title", "job_title", "vị trí", "role"])
        and any(k in q_low for k in ["employee count", "headcount", "số lượng nhân sự", "số lượng nhân viên", "số nhân sự", "số nhân viên", "nhân sự", "nhân viên", "quy mô", "tỷ lệ", "tỉ lệ", "cơ cấu", "phân bố", "so sánh"])
        and not any(k in q_low for k in ["vượt trên", "mức trung bình", "cao hơn trung bình", "above average", "amount due", "amount_due", "tiền phải trả", "công nợ"])
    )
    if is_job_title_headcount:
        return """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    ROUND(COUNT(DISTINCT e.id) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees e
GROUP BY e.job_title
ORDER BY EmployeeCount DESC;"""

    # 5.36 Xử lý câu hỏi Job Title kết hợp Doanh số / Doanh thu
    is_job_title_sales = (
        any(k in q_low for k in ["chức vụ", "chức danh", "job title", "job_title", "vị trí"])
        and any(k in q_low for k in ["doanh thu", "doanh số", "revenue", "sales", "bán hàng", "total sales", "total revenue"])
        and not is_job_title_above_avg
    )
    if is_job_title_sales:
        return """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) / NULLIF(COUNT(DISTINCT o.id), 0), 2) AS AvgDealSize
FROM employees e
LEFT JOIN orders o ON e.id = o.employee_id
LEFT JOIN order_details od ON o.id = od.order_id
GROUP BY e.job_title
ORDER BY TotalRevenue DESC;"""

    # 5.4 Phát hiện và sửa ảo giác bảng từ các CSDL khác (titles, salaries, dept_emp, departments, sales, geo, payment)
    if any(t in fixed_sql.lower() for t in ["titles", "salaries", "dept_emp", "departments"]):
        return """SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    ROUND(COALESCE(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 0) / NULLIF(COUNT(DISTINCT o.id), 0), 2) AS AvgDealSize
FROM employees e
LEFT JOIN orders o ON e.id = o.employee_id
LEFT JOIN order_details od ON o.id = od.order_id
GROUP BY e.job_title
ORDER BY TotalRevenue DESC;"""

    # 6. Chuẩn hóa Top N sản phẩm doanh thu cao nhất
    is_top_products = (
        any(k in q_low for k in ["sản phẩm", "product", "products", "mặt hàng"])
        and any(k in q_low for k in ["doanh thu", "revenue", "bán chạy", "doanh số", "cao nhất", "top"])
    )
    if is_top_products:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 5
        # Nếu có cả order_details và products
        if "order_details" in fixed_sql.lower() and "products" in fixed_sql.lower():
            fixed_sql = re.sub(r"(?i)GROUP\s+BY\s+[a-z0-9_]+\.id", "GROUP BY p.id, p.product_name", fixed_sql)
            fixed_sql = re.sub(r"(?i)GROUP\s+BY\s+[a-z0-9_]+\.product_id", "GROUP BY p.id, p.product_name", fixed_sql)
            fixed_sql = re.sub(r"(?i)GROUP\s+BY\s+product", "GROUP BY p.id, p.product_name", fixed_sql)
        else:
            return f"""SELECT 
    p.product_name AS Product,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM order_details od
JOIN products p ON od.product_id = p.id
GROUP BY p.id, p.product_name
ORDER BY TotalRevenue DESC
LIMIT {lim_val};"""

    # 7. Chuẩn hóa Doanh thu theo Nhân viên
    is_emp_sales = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "employee", "salesperson", "staff"])
        and any(k in q_low for k in ["doanh thu", "doanh số", "bán hàng", "doanh thu cao", "revenue", "sales", "nhiều nhất", "top"])
    )
    if is_emp_sales and not is_top_products:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 5
        return f"""SELECT 
    CONCAT(e.first_name, ' ', e.last_name) AS EmployeeName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalSales,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
JOIN employees e ON o.employee_id = e.id
GROUP BY e.id, EmployeeName
ORDER BY TotalSales DESC
LIMIT {lim_val};"""

    # 8. Chuẩn hóa Doanh thu theo Quốc gia
    is_country_sales = (
        any(k in q_low for k in ["quốc gia", "country", "thị trường", "khu vực"])
        and any(k in q_low for k in ["doanh thu", "revenue", "đơn hàng", "orders", "bán hàng"])
    )
    if is_country_sales:
        return f"""SELECT 
    c.country_region AS Country,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.country_region
ORDER BY TotalRevenue DESC;"""

    # 8.5 Chuẩn hóa Xu hướng Amount Due theo Last Name / Khách hàng theo Thời gian
    is_amount_due_trend = (
        any(k in q_low for k in ["amount due", "amount_due", "công nợ", "tiền phải trả", "hóa đơn", "invoice"])
        and any(k in q_low for k in ["xu hướng", "trend", "thay đổi", "biến động", "theo thời gian", "từng tháng", "mỗi tháng", "qua các tháng", "over time", "monthly"])
    )
    if is_amount_due_trend:
        is_sq = (dialect.lower() == "sqlite")
        m_expr = "substr(o.order_date, 1, 7)" if is_sq else "DATE_FORMAT(o.order_date, '%Y-%m')"
        if any(k in q_low for k in ["last name", "lastname", "họ", "tên", "khách hàng", "customer", "nhân viên", "employee"]):
            return f"""SELECT 
    {m_expr} AS Month,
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
        else:
            return f"""SELECT 
    {m_expr} AS Month,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalAmountDue,
    ROUND(AVG(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS AvgAmountDue
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;"""

    # 9. Chuẩn hóa Xu hướng Total Revenue theo Thời gian
    is_rev_trend = (
        any(k in q_low for k in ["xu hướng", "trend", "thay đổi", "biến động", "theo thời gian", "từng tháng", "mỗi tháng", "qua các tháng", "over time", "monthly"])
        and any(k in q_low for k in ["doanh thu", "revenue", "doanh số", "sales", "total revenue"])
    )
    if is_rev_trend and not is_top_products and not is_emp_sales and not is_country_sales:
        is_sq = (dialect.lower() == "sqlite")
        m_expr = "substr(o.order_date, 1, 7)" if is_sq else "DATE_FORMAT(o.order_date, '%Y-%m')"
        return f"""SELECT 
    {m_expr} AS Month,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;"""

    # 10. Chuẩn hóa Cơ cấu Doanh thu theo Danh mục
    is_cat_rev = (
        any(k in q_low for k in ["danh mục", "category", "ngành hàng", "nhóm hàng"])
        and any(k in q_low for k in ["doanh thu", "revenue", "cơ cấu", "tỷ trọng", "tỉ trọng"])
    )
    if is_cat_rev and not is_top_products:
        return f"""SELECT 
    COALESCE(p.category, 'Other') AS Category,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    SUM(od.quantity) AS TotalQuantity
FROM products p
JOIN order_details od ON p.id = od.product_id
GROUP BY Category
ORDER BY TotalRevenue DESC;"""

    # 11. Xóa bỏ bảng ảo hoặc nhầm lẫn payment / inventory_transactions khi hỏi về doanh số
    if any(k in fixed_sql.lower() for k in ["payment", "inventory_transactions", "inventory_transaction_types"]) and any(k in q_low for k in ["doanh thu", "revenue", "doanh số", "sales", "total revenue"]):
        is_sq = (dialect.lower() == "sqlite")
        m_expr = "substr(o.order_date, 1, 7)" if is_sq else "DATE_FORMAT(o.order_date, '%Y-%m')"
        return f"""SELECT 
    {m_expr} AS Month,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;"""

    return fixed_sql

