from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s2(*, date_expr=None, dialect=None, is_choco_context=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, is_sqlite=None, k=None, q_low=None, req_limit=None, schema_context=None, schema_low=None, top_m=None, user_query=None, **_extra):
    if is_northwind_db:
        is_classic_northwind = any(k in schema_low for k in ["order details", "orderid", "categoryname", "productid"]) and "order_details" not in schema_low
        if is_classic_northwind:
            if any(k in q_low for k in ["danh mục", "category", "categories", "ngành hàng", "nhóm hàng"]):
                return f"""
⚠️ CHỈ DẪN NORTHWIND CLASSIC (SẢN PHẨM & DANH MỤC `Categories`):
SELECT
    cat.CategoryID,
    cat.CategoryName,
    COUNT(DISTINCT p.ProductID) AS ProductCount,
    ROUND(COALESCE(SUM(od.UnitPrice * od.Quantity * (1 - COALESCE(od.Discount, 0))), 0), 2) AS TotalRevenue,
    COALESCE(SUM(od.Quantity), 0) AS TotalQuantity
FROM Categories cat
LEFT JOIN Products p ON cat.CategoryID = p.CategoryID
LEFT JOIN "Order Details" od ON p.ProductID = od.ProductID
GROUP BY cat.CategoryID, cat.CategoryName
ORDER BY TotalRevenue DESC;
"""
            if any(k in q_low for k in ["khách hàng", "customer"]) and any(k in q_low for k in ["mua", "doanh thu", "đơn", "nhiều nhất", "top", "revenue", "orders"]):
                return f"""
⚠️ CHỈ DẪN NORTHWIND CLASSIC (KHÁCH HÀNG & ĐƠN HÀNG - BẮT BUỘC DÙNG `"Order Details"`):
SELECT
    c.CustomerID,
    c.CompanyName,
    COUNT(DISTINCT o.OrderID) AS TotalOrders,
    ROUND(SUM(od.UnitPrice * od.Quantity * (1 - COALESCE(od.Discount, 0))), 2) AS TotalRevenue
FROM Customers c
JOIN Orders o ON c.CustomerID = o.CustomerID
JOIN "Order Details" od ON o.OrderID = od.OrderID
GROUP BY c.CustomerID, c.CompanyName
ORDER BY TotalRevenue DESC
LIMIT {req_limit};
"""
            return ""
        # Xu hướng thay đổi của Total Revenue theo thời gian / tháng
        if (any(k in q_low for k in ["xu hướng", "trend", "thay đổi", "biến động", "theo thời gian", "từng tháng", "mỗi tháng", "qua các tháng", "over time", "monthly"])
            and any(k in q_low for k in ["doanh thu", "revenue", "doanh số", "sales", "total revenue"])):
            m_expr = "substr(o.order_date, 1, 7)" if is_sqlite else "DATE_FORMAT(o.order_date, '%Y-%m')"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG TOTAL REVENUE THEO THỜI GIAN TRONG NORTHWIND):
SELECT 
    {m_expr} AS Month,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
WHERE o.order_date IS NOT NULL
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC CHO NORTHWIND:
1. Doanh thu bán hàng bắt buộc tính từ bảng `orders` (cột `order_date`, `id`) JOIN `order_details` (cột `quantity`, `unit_price`, `discount`, `order_id`).
2. Tuyệt đối KHÔNG DÙNG bảng `inventory_transaction_types`, `inventory_transactions` hay `payment` vì đó không phải bảng doanh thu bán hàng!)
"""

        # Top N sản phẩm doanh thu cao nhất
        if any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"]) and any(k in q_low for k in ["doanh thu", "revenue", "bán chạy", "doanh số", "cao nhất", "top"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} SẢN PHẨM DOANH THU CAO NHẤT TRONG NORTHWIND):
SELECT 
    p.product_name AS Product,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM order_details od
JOIN products p ON od.product_id = p.id
GROUP BY p.id, p.product_name
ORDER BY TotalRevenue DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. Bảng chi tiết đơn hàng là `order_details` (số nhiều) và bảng sản phẩm là `products` (số nhiều)!
2. Khóa chính bảng products là `p.id` (JOIN od.product_id = p.id).
3. Doanh thu = SUM(od.quantity * od.unit_price * (1 - od.discount)).)
"""
        # Nhân viên bán hàng nhiều nhất
        if any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "employee", "salesperson", "staff"]) and any(k in q_low for k in ["doanh thu", "doanh số", "bán hàng", "revenue", "sales", "nhiều nhất", "top"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP NHÂN VIÊN DOANH SỐ CAO NHẤT TRONG NORTHWIND):
SELECT 
    CONCAT(e.first_name, ' ', e.last_name) AS EmployeeName,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalSales,
    COUNT(DISTINCT o.id) AS TotalOrders
FROM orders o
JOIN order_details od ON o.id = od.order_id
JOIN employees e ON o.employee_id = e.id
GROUP BY e.id, EmployeeName
ORDER BY TotalSales DESC
LIMIT {req_limit};
"""
        # Doanh thu theo quốc gia
        if any(k in q_low for k in ["quốc gia", "country", "thị trường", "khu vực"]) and any(k in q_low for k in ["doanh thu", "revenue", "đơn hàng", "orders"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO QUỐC GIA KHÁCH HÀNG TRONG NORTHWIND):
SELECT 
    c.country_region AS Country,
    COUNT(DISTINCT o.id) AS TotalOrders,
    ROUND(SUM(od.quantity * od.unit_price * (1 - od.discount)), 2) AS TotalRevenue
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_details od ON o.id = od.order_id
GROUP BY c.country_region
ORDER BY TotalRevenue DESC;
"""

        # Cơ cấu doanh thu theo danh mục
        if any(k in q_low for k in ["danh mục", "category", "ngành hàng", "nhóm hàng"]) and any(k in q_low for k in ["doanh thu", "revenue", "cơ cấu", "tỷ trọng", "tỉ trọng"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (CƠ CẤU DOANH THU THEO DANH MỤC TRONG NORTHWIND):
SELECT 
    COALESCE(p.category, 'Other') AS Category,
    ROUND(SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))), 2) AS TotalRevenue,
    SUM(od.quantity) AS TotalQuantity
FROM products p
JOIN order_details od ON p.id = od.product_id
GROUP BY Category
ORDER BY TotalRevenue DESC;
"""

        # So sánh amount due / doanh thu trung bình giữa các thành phố hoặc Tỷ lệ đóng góp
        if (any(k in q_low for k in ["thành phố", "city", "quốc gia", "country"])
            and any(k in q_low for k in ["amount due", "amount_due", "doanh thu", "revenue", "công nợ", "tiền phải trả", "bán hàng"])):
            is_contrib = any(k in q_low for k in ["tỷ lệ", "phần trăm", "đóng góp", "tỷ trọng", "tỉ trọng", "tỉ lệ", "cơ cấu", "percentage", "contribution"])
            if is_contrib:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP AMOUNT DUE / DOANH THU THEO THÀNH PHỐ TRONG NORTHWIND):
WITH CityAmountDue AS (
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
ORDER BY ContributionPercentage DESC;
(LƯU Ý QUAN TRỌNG CHO NORTHWIND:
1. Doanh thu/amount due lấy từ `orders` JOIN `order_details` qua `o.id = od.order_id`: `SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0)))`.
2. Thành phố giao hàng ở bảng `orders` là cột `ship_city` (o.ship_city), hoặc ở bảng `customers` là cột `city` (c.city). Bảng orders KHÔNG CÓ cột `city`!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH AMOUNT DUE / DOANH THU TRUNG BÌNH GIỮA CÁC THÀNH PHỐ TRONG NORTHWIND):
SELECT 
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
ORDER BY AvgAmountDuePerOrder DESC;
(LƯU Ý QUAN TRỌNG CHO NORTHWIND:
1. Doanh thu/amount due lấy từ `orders` JOIN `order_details` qua `o.id = od.order_id`: `SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0)))`.
2. Thành phố giao hàng ở bảng `orders` là cột `ship_city` (o.ship_city), hoặc ở bảng `customers` là cột `city` (c.city). Bảng orders KHÔNG CÓ cột `city`!)
"""

        # Chênh lệch amount due / doanh số giữa nhóm cao nhất và nhóm thấp nhất
        if (any(k in q_low for k in ["chênh lệch", "sự chênh lệch", "khoảng cách", "spread", "gap", "difference"])
            and any(k in q_low for k in ["nhóm cao nhất", "cao nhất và thấp nhất", "nhóm thấp nhất", "cực trị", "extremes"])):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH CHÊNH LỆCH AMOUNT DUE / DOANH SỐ TRONG NORTHWIND):
WITH CustomerDueSummary AS (
    SELECT 
        COALESCE(c.company, CONCAT(COALESCE(c.first_name, ''), ' ', COALESCE(c.last_name, '')), 'Unknown') AS CustomerGroup,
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
ORDER BY TotalAmountDue DESC;
(LƯU Ý QUAN TRỌNG CHO NORTHWIND:
1. Dữ liệu giao dịch thực tế nằm ở `orders` JOIN `order_details`: `SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0)))`.
2. Khóa ngoại: `orders.customer_id = customers.id`. Bảng orders không có cột `amount`, không có bảng `sales` hay `geo`!)
"""

        # Vị trí công việc có amount due / doanh thu vượt trên mức trung bình
        if (any(k in q_low for k in ["vị trí công việc", "vị trí", "chức vụ", "chức danh", "job title", "job_title", "role"])
            and any(k in q_low for k in ["vượt trên", "trung bình", "mức trung bình", "cao hơn trung bình", "above average", "vượt mức", "vượt"])):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (VỊ TRÍ CÔNG VIỆC CÓ AMOUNT DUE / DOANH THU VƯỢT TRÊN MỨC TRUNG BÌNH TRONG NORTHWIND):
WITH EmployeeRevenue AS (
    SELECT 
        COALESCE(e.job_title, 'Unknown') AS JobTitle,
        e.id AS EmployeeId,
        SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))) AS TotalRevenue
    FROM employees e
    JOIN orders o ON e.id = o.employee_id
    JOIN order_details od ON o.id = od.order_id
    GROUP BY e.job_title, e.id
),
JobTitleStats AS (
    SELECT 
        JobTitle,
        COUNT(EmployeeId) AS EmployeeCount,
        ROUND(SUM(TotalRevenue), 2) AS TotalAmountDue,
        ROUND(AVG(TotalRevenue), 2) AS AvgAmountDue
    FROM EmployeeRevenue
    GROUP BY JobTitle
)
SELECT 
    JobTitle,
    EmployeeCount,
    TotalAmountDue,
    AvgAmountDue,
    (SELECT ROUND(AVG(TotalRevenue), 2) FROM EmployeeRevenue) AS CompanyAvgAmountDue,
    ROUND(AvgAmountDue - (SELECT AVG(TotalRevenue) FROM EmployeeRevenue), 2) AS AmountSurplus
FROM JobTitleStats
WHERE AvgAmountDue > (SELECT AVG(TotalRevenue) FROM EmployeeRevenue)
ORDER BY AvgAmountDue DESC;
(CẢNH BÁO BẮT BUỘC CHO CSDL NORTHWIND:
1. Vị trí công việc nằm ở cột `employees.job_title` (e.job_title). CSDL Northwind TUYỆT ĐỐI KHÔNG CÓ các bảng `titles`, `salaries`, `dept_emp`, `departments`!
2. Doanh thu/amount due tính từ `orders` JOIN `order_details` (`od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0))`).)
"""

        # So sánh Employee Count giữa các Job Title hàng đầu (Headcount comparison by Job Title)
        if (any(k in q_low for k in ["chức vụ", "chức danh", "job title", "job_title", "vị trí", "role"])
            and any(k in q_low for k in ["employee count", "headcount", "số lượng nhân sự", "số lượng nhân viên", "số nhân sự", "số nhân viên", "nhân sự", "nhân viên", "quy mô", "tỷ lệ", "tỉ lệ", "cơ cấu", "phân bố", "so sánh"])
            and not any(k in q_low for k in ["vượt trên", "mức trung bình", "cao hơn trung bình", "above average", "amount due", "amount_due", "tiền phải trả", "công nợ"])):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH EMPLOYEE COUNT GIỮA CÁC JOB TITLE TRONG CSDL NORTHWIND):
SELECT 
    COALESCE(e.job_title, 'Unknown') AS JobTitle,
    COUNT(DISTINCT e.id) AS EmployeeCount,
    ROUND(COUNT(DISTINCT e.id) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees e
GROUP BY e.job_title
ORDER BY EmployeeCount DESC;
(CẢNH BÁO BẮT BUỘC CHO CSDL NORTHWIND:
1. Bảng nhân viên là `employees` (e), chức danh là `e.job_title`.
2. Đếm số lượng nhân sự: `COUNT(DISTINCT e.id) AS EmployeeCount`.
3. TUYỆT ĐỐI KHÔNG JOIN bảng `orders` hay lọc ngày tháng năm (2016-2020) vì đây là câu hỏi thống kê quy mô nhân sự theo chức danh!)
"""

        # Xu hướng amount due theo Last Name / Khách hàng theo thời gian
        if (any(k in q_low for k in ["amount due", "amount_due", "công nợ", "tiền phải trả", "hóa đơn", "invoice"])
            and any(k in q_low for k in ["xu hướng", "trend", "thay đổi", "biến động", "theo thời gian", "từng tháng", "mỗi tháng", "qua các tháng", "over time", "monthly"])):
            m_expr = "substr(o.order_date, 1, 7)" if is_sqlite else "DATE_FORMAT(o.order_date, '%Y-%m')"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG AMOUNT DUE THEO LAST NAME TRONG NORTHWIND):
SELECT 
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
ORDER BY Month ASC, TotalAmountDue DESC;
(CẢNH BÁO BẮT BUỘC CHO NORTHWIND:
1. Dữ liệu bán hàng/amount due nằm ở `orders` JOIN `order_details` (`SUM(od.quantity * od.unit_price * (1 - COALESCE(od.discount, 0)))`).
2. Trích xuất thời gian tháng từ `o.order_date`.
3. Khách hàng/Nhân sự liên kết qua `orders`: `o.customer_id = c.id` và `o.employee_id = e.id`.)
"""

        # Khoảng thời gian nào ghi nhận amount due / doanh thu cao nhất và thấp nhất (Peak & Valley Period)
        if (any(k in q_low for k in ["khoảng thời gian", "thời gian", "tháng nào", "thời điểm", "giai đoạn", "period"])
            and any(k in q_low for k in ["cao nhất và thấp nhất", "lớn nhất và nhỏ nhất", "đỉnh và đáy", "peak and valley", "cao nhất", "thấp nhất", "đỉnh điểm", "đáy"])
            and any(k in q_low for k in ["amount due", "amount_due", "doanh thu", "revenue", "công nợ", "tiền", "ghi nhận"])):
            m_expr = "substr(o.order_date, 1, 7)" if is_sqlite else "DATE_FORMAT(o.order_date, '%Y-%m')"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (KHOẢNG THỜI GIAN GHI NHẬN AMOUNT DUE / DOANH THU CAO NHẤT VÀ THẤP NHẤT TRONG NORTHWIND):
WITH MonthlyAmountDue AS (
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
ORDER BY m.TotalAmountDue DESC;
(CẢNH BÁO BẮT BUỘC CHO NORTHWIND:
1. Dữ liệu bán hàng nằm ở `orders` JOIN `order_details`.
2. Phân rã 2 CTE: CTE MonthlyAmountDue tính theo Tháng, CTE Extremes lấy MAX và MIN, SELECT kết nối lấy đúng điểm đỉnh và đáy.)
"""
    return _sp_compute_targeted_hint_raw_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

