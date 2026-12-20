"""Few-shot SQL examples (part_11)."""

EXAMPLES = [
    {
        "id": "generic_top_entities_ranking",
        "domain": "generic",
        "category": "ranking",
        "tags": [
            "top", "cao nhất", "lớn nhất", "nhiều nhất", "danh sách", "xếp hạng"
        ],
        "question": "Top 10 thực thể (khách hàng/sản phẩm/danh mục) có giá trị cao nhất",
        "question_en": "Top 10 entities (customers/products/categories) with the highest total value",
        "intent_explanation": "JOIN bảng danh mục/thực thể với bảng giao dịch, tính tổng SUM(amount) theo tên thực thể, sắp xếp giảm dần và lấy LIMIT N.",
        "sql_mysql": """SELECT 
    e.name AS EntityName,
    SUM(t.amount) AS TotalAmount
FROM entities e
JOIN transactions t ON e.id = t.entity_id
GROUP BY e.id, e.name
ORDER BY TotalAmount DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    e.name AS EntityName,
    SUM(t.amount) AS TotalAmount
FROM entities e
JOIN transactions t ON e.id = t.entity_id
GROUP BY e.id, e.name
ORDER BY TotalAmount DESC
LIMIT 10;"""
    },
    {
        "id": "generic_multi_step_cte_benchmark",
        "domain": "generic",
        "category": "benchmark_cte",
        "tags": [
            "cao hơn trung bình", "so với trung bình", "mức bình quân", "chênh lệch", "cte"
        ],
        "question": "Các đối tượng có giá trị cao hơn mức trung bình của toàn hệ thống",
        "question_en": "Items with values higher than the overall system average",
        "intent_explanation": "Sử dụng CTE để tính mức trung bình toàn hệ thống trước, sau đó JOIN/CROSS JOIN với dữ liệu chi tiết và lọc WHERE item_value > AvgValue.",
        "sql_mysql": """WITH SystemAvg AS (
    SELECT AVG(amount) AS AvgAmount
    FROM transactions
)
SELECT 
    t.name AS ItemName,
    t.amount AS ItemAmount,
    sa.AvgAmount AS BenchmarkAvg,
    (t.amount - sa.AvgAmount) AS Difference
FROM transactions t
CROSS JOIN SystemAvg sa
WHERE t.amount > sa.AvgAmount
ORDER BY Difference DESC;""",
        "sql_sqlite": """WITH SystemAvg AS (
    SELECT AVG(amount) AS AvgAmount
    FROM transactions
)
SELECT 
    t.name AS ItemName,
    t.amount AS ItemAmount,
    sa.AvgAmount AS BenchmarkAvg,
    (t.amount - sa.AvgAmount) AS Difference
FROM transactions t
CROSS JOIN SystemAvg sa
WHERE t.amount > sa.AvgAmount
ORDER BY Difference DESC;"""
    },
    {
        "id": "generic_category_distribution_percentage",
        "domain": "generic",
        "category": "distribution",
        "tags": [
            "tỷ lệ", "phân bố", "cơ cấu", "phần trăm", "tỉ trọng", "share"
        ],
        "question": "Tỷ lệ phân bố số lượng và phần trăm đóng góp theo từng danh mục",
        "question_en": "Distribution count and contribution percentage by category",
        "intent_explanation": "Nhóm theo danh mục, tính COUNT(item_id) và tính tỷ lệ phần trăm so với tổng thể bằng Subquery tính tổng toàn bộ bảng.",
        "sql_mysql": """SELECT 
    c.name AS CategoryName,
    COUNT(i.id) AS ItemCount,
    ROUND(COUNT(i.id) * 100.0 / (SELECT COUNT(*) FROM items), 2) AS Percentage
FROM categories c
JOIN items i ON c.id = i.category_id
GROUP BY c.id, c.name
ORDER BY ItemCount DESC;""",
        "sql_sqlite": """SELECT 
    c.name AS CategoryName,
    COUNT(i.id) AS ItemCount,
    ROUND(COUNT(i.id) * 100.0 / (SELECT COUNT(*) FROM items), 2) AS Percentage
FROM categories c
JOIN items i ON c.id = i.category_id
GROUP BY c.id, c.name
ORDER BY ItemCount DESC;"""
    },
    {
        "id": "northwind_top_products_by_revenue",
        "domain": "northwind",
        "category": "ranking",
        "tags": [
            "sản phẩm", "doanh thu", "bán chạy", "doanh số", "cao nhất", "top", "products", "revenue"
        ],
        "question": "Top 5 sản phẩm có doanh thu cao nhất của công ty?",
        "question_en": "Top 5 products by total revenue in the company?",
        "intent_explanation": "JOIN bảng order_details và products qua od.product_id = p.id, tính tổng doanh thu ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2), GROUP BY p.id, p.product_name và ORDER BY TotalRevenue DESC LIMIT 5.",
        "sql_mysql": """SELECT 
    p.product_name AS Product,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM order_details od
JOIN products p ON od.product_id = p.id
GROUP BY p.id, p.product_name
ORDER BY TotalRevenue DESC
LIMIT 5;""",
        "sql_sqlite": """SELECT 
    p.product_name AS Product,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM order_details od
JOIN products p ON od.product_id = p.id
GROUP BY p.id, p.product_name
ORDER BY TotalRevenue DESC
LIMIT 5;"""
    },
    {
        "id": "northwind_top_sales_employees",
        "domain": "northwind",
        "category": "ranking",
        "tags": [
            "nhân viên", "doanh thu", "bán hàng", "doanh số", "nhân sự", "employees", "sales"
        ],
        "question": "Nhân viên nào mang lại nhiều doanh thu nhất qua các năm?",
        "question_en": "Which employees generated the most revenue over the years?",
        "intent_explanation": "JOIN orders, order_details và employees qua o.id = od.order_id và o.employee_id = e.id, tính tổng doanh số và số lượng đơn hàng, sắp xếp giảm dần.",
        "sql_mysql": """SELECT 
    CONCAT(e.first_name, ' ', e.last_name) AS EmployeeName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalSales,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
JOIN employees e ON o.employee_id = e.id
GROUP BY e.id, EmployeeName
ORDER BY TotalSales DESC
LIMIT 5;""",
        "sql_sqlite": """SELECT 
    e.first_name || ' ' || e.last_name AS EmployeeName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalSales,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
JOIN employees e ON o.employee_id = e.id
GROUP BY e.id, EmployeeName
ORDER BY TotalSales DESC
LIMIT 5;"""
    },
    {
        "id": "northwind_country_orders_revenue",
        "domain": "northwind",
        "category": "geo_sales",
        "tags": [
            "quốc gia", "country", "thị trường", "doanh thu", "đơn hàng", "orders"
        ],
        "question": "Tổng doanh thu và số lượng đơn hàng theo từng quốc gia của khách hàng?",
        "question_en": "Total revenue and number of orders by customer country?",
        "intent_explanation": "JOIN customers, orders và order_details, nhóm theo c.country_region, đếm COUNT(DISTINCT o.id) và tính SUM doanh thu.",
        "sql_mysql": """SELECT 
    c.country_region AS Country,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.country_region
ORDER BY TotalRevenue DESC;""",
        "sql_sqlite": """SELECT 
    c.country_region AS Country,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.country_region
ORDER BY TotalRevenue DESC;"""
    },
    {
        "id": "northwind_monthly_revenue_trend",
        "domain": "northwind",
        "category": "time_series",
        "tags": [
            "xu hướng", "trend", "thay đổi", "thời gian", "doanh thu", "revenue", "total revenue", "tháng", "monthly"
        ],
        "question": "Xu hướng thay đổi của Total Revenue theo thời gian?",
        "question_en": "Trend of Total Revenue over time?",
        "intent_explanation": "JOIN orders và order_details, nhóm theo định dạng tháng của order_date, tính tổng doanh thu và số lượng đơn hàng.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(o.order_date, '%Y-%m') AS Month,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;""",
        "sql_sqlite": """SELECT 
    substr(o.order_date, 1, 7) AS Month,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;"""
    },
    {
        "id": "northwind_category_revenue_breakdown",
        "domain": "northwind",
        "category": "category_breakdown",
        "tags": [
            "danh mục", "category", "cơ cấu", "doanh thu", "revenue", "tỷ trọng"
        ],
        "question": "Cơ cấu doanh thu theo từng danh mục sản phẩm của Northwind?",
        "question_en": "Revenue breakdown by product category in Northwind?",
        "intent_explanation": "JOIN products và order_details, nhóm theo p.category và tính tổng doanh thu cùng sản lượng.",
        "sql_mysql": """SELECT 
    COALESCE(p.category, 'Other') AS Category,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    SUM(od.quantity) AS TotalQuantity
FROM products p
JOIN order_details od ON p.id = od.product_id
GROUP BY Category
ORDER BY TotalRevenue DESC;""",
        "sql_sqlite": """SELECT 
    COALESCE(p.category, 'Other') AS Category,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    SUM(od.quantity) AS TotalQuantity
FROM products p
JOIN order_details od ON p.id = od.product_id
GROUP BY Category
ORDER BY TotalRevenue DESC;"""
    },
    {
        "id": "northwind_top_customers_by_spend",
        "domain": "northwind",
        "category": "ranking",
        "tags": [
            "khách hàng", "chi tiêu", "doanh số", "doanh thu", "customers", "spend"
        ],
        "question": "Top 5 khách hàng chi tiêu nhiều tiền nhất?",
        "question_en": "Top 5 customers by total spending?",
        "intent_explanation": "JOIN customers, orders và order_details, nhóm theo khách hàng và tính tổng chi tiêu.",
        "sql_mysql": """SELECT 
    c.company AS Company,
    CONCAT(c.first_name, ' ', c.last_name) AS CustomerName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalSpend,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.id, c.company, CustomerName
ORDER BY TotalSpend DESC
LIMIT 5;""",
        "sql_sqlite": """SELECT 
    c.company AS Company,
    c.first_name || ' ' || c.last_name AS CustomerName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalSpend,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.id, c.company, CustomerName
ORDER BY TotalSpend DESC
LIMIT 5;"""
    },
    {
        "id": "northwind_city_amount_due_contribution",
        "domain": "northwind",
        "category": "contribution_percentage",
        "tags": [
            "tỷ lệ", "đóng góp", "amount due", "amount_due", "thành phố", "city", "tổng số", "tỷ trọng", "phần trăm"
        ],
        "question": "Tỷ lệ đóng góp amount due của từng thành phố vào tổng số?",
        "question_en": "Percentage contribution of amount due by each city to the total?",
        "intent_explanation": "JOIN orders (o.ship_city) và order_details / customers (c.city), tính tổng amount_due từng thành phố bằng CTE, sau đó tính tỷ lệ % đóng góp trên tổng số toàn công ty.",
        "sql_mysql": """WITH CityAmountDue AS (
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
ORDER BY ContributionPercentage DESC;""",
        "sql_sqlite": """WITH CityAmountDue AS (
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
    },
]
