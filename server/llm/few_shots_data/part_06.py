"""Few-shot SQL examples (part_06)."""

EXAMPLES = [
    {
        "id": "choco_top_rep_per_team",
        "domain": "awesome_chocolates",
        "category": "window_function",
        "tags": ["nhân viên xuất sắc nhất", "top 1 mỗi team", "dẫn đầu từng đội", "salesperson", "team"],
        "question": "Tìm nhân viên bán hàng có doanh số cao nhất của từng Team kinh doanh",
        "question_en": "Find the top revenue-generating salesperson for each business team",
        "intent_explanation": "Dùng ROW_NUMBER() OVER (PARTITION BY Team ORDER BY SUM(Amount) DESC) để chọn đúng người đứng đầu mỗi đội.",
        "sql_mysql": """WITH RepSales AS (
    SELECT 
        p.Team,
        p.Salesperson,
        SUM(s.Amount) AS TotalSales,
        ROW_NUMBER() OVER (
            PARTITION BY p.Team 
            ORDER BY SUM(s.Amount) DESC
        ) AS TeamRank
    FROM people p
    JOIN sales s ON p.SPID = s.SPID
    WHERE p.Team IS NOT NULL AND p.Team != ''
    GROUP BY p.Team, p.Salesperson
)
SELECT Team, Salesperson, TotalSales
FROM RepSales
WHERE TeamRank = 1
ORDER BY TotalSales DESC;""",
        "sql_sqlite": """WITH RepSales AS (
    SELECT 
        p.Team,
        p.Salesperson,
        SUM(s.Amount) AS TotalSales,
        ROW_NUMBER() OVER (
            PARTITION BY p.Team 
            ORDER BY SUM(s.Amount) DESC
        ) AS TeamRank
    FROM people p
    JOIN sales s ON p.SPID = s.SPID
    WHERE p.Team IS NOT NULL AND p.Team != ''
    GROUP BY p.Team, p.Salesperson
)
SELECT Team, Salesperson, TotalSales
FROM RepSales
WHERE TeamRank = 1
ORDER BY TotalSales DESC;"""
    },
    {
        "id": "choco_relative_time_12m",
        "domain": "awesome_chocolates",
        "category": "time_series",
        "tags": ["12 tháng gần nhất", "năm gần nhất", "gần đây", "thời gian tương đối", "thời gian lịch sử", "qua các tháng"],
        "question": "Doanh thu theo từng tháng trong 12 tháng gần nhất của dữ liệu",
        "question_en": "Monthly revenue for the last 12 months anchored to latest data date",
        "intent_explanation": "Neo theo mốc (SELECT MAX(SaleDate) FROM sales) và lùi 1 năm, TUYỆT ĐỐI không dùng CURRENT_DATE().",
        "sql_mysql": """SELECT 
    DATE_FORMAT(s.SaleDate, '%Y-%m') AS SalesMonth,
    SUM(s.Amount) AS MonthlyRevenue,
    SUM(s.Boxes) AS TotalBoxes
FROM sales s
WHERE s.SaleDate >= DATE_SUB((SELECT MAX(SaleDate) FROM sales), INTERVAL 1 YEAR)
GROUP BY DATE_FORMAT(s.SaleDate, '%Y-%m')
ORDER BY SalesMonth ASC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y-%m', s.SaleDate) AS SalesMonth,
    SUM(s.Amount) AS MonthlyRevenue,
    SUM(s.Boxes) AS TotalBoxes
FROM sales s
WHERE s.SaleDate >= date((SELECT MAX(SaleDate) FROM sales), '-1 year')
GROUP BY strftime('%Y-%m', s.SaleDate)
ORDER BY SalesMonth ASC;"""
    },
    {
        "id": "choco_large_orders_count_and_revenue",
        "domain": "awesome_chocolates",
        "category": "order_threshold_aggregation",
        "tags": ["đơn hàng lớn", "trên 1000 hộp", "trên 1,000 hộp", "từ 1000 hộp trở lên", "từ 1,000 hộp trở lên", "từ 1,000 hộp", "từ 1000 hộp", "hộp trở lên", "nhóm đơn hàng lớn", "đạt sản lượng từ", "số lượng đơn hàng", "tổng doanh thu đơn hàng lớn", "large orders", "order threshold", "boxes > 1000"],
        "question": "Có bao nhiêu đơn hàng bán được trên 1,000 hộp, và tổng doanh thu từ các đơn hàng lớn này là bao nhiêu?",
        "question_en": "How many orders had over 1,000 boxes sold, and what is the total revenue from these large orders?",
        "intent_explanation": "Truy vấn tổng hợp toàn cục (scalar aggregation) cho các đơn hàng thỏa mãn điều kiện ngưỡng s.Boxes > 1000. KHÔNG dùng GROUP BY, KHÔNG LIMIT vì câu hỏi hỏi toàn bộ tập đơn hàng lớn.",
        "sql_mysql": """SELECT 
    COUNT(*) AS LargeOrdersCount,
    SUM(s.Amount) AS TotalLargeOrdersRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(AVG(s.Amount), 2) AS AvgLargeOrderAmount
FROM sales s
WHERE s.Boxes > 1000;""",
        "sql_sqlite": """SELECT 
    COUNT(*) AS LargeOrdersCount,
    SUM(s.Amount) AS TotalLargeOrdersRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(AVG(s.Amount), 2) AS AvgLargeOrderAmount
FROM sales s
WHERE s.Boxes > 1000;"""
    },
    {
        "id": "choco_country_avg_price_per_box",
        "domain": "awesome_chocolates",
        "category": "avg_price_per_box",
        "tags": ["giá bán trung bình", "mỗi hộp sô-cô-la", "thị trường úc", "australia", "giá trung bình mỗi hộp", "đơn giá", "price per box", "avg price per box", "mỗi hộp mang về bao nhiêu"],
        "question": "Mỗi hộp sô-cô-la bán ra tại thị trường Úc (Australia) mang về giá bán trung bình là bao nhiêu tiền?",
        "question_en": "How much average selling price does each box of chocolate sold in Australia bring in?",
        "intent_explanation": "Tính đơn giá bán trung bình trên mỗi hộp AvgPricePerBox = ROUND(SUM(Amount) / NULLIF(SUM(Boxes), 0), 2) tại thị trường Úc (Australia), kèm TotalRevenue và TotalBoxesSold.",
        "sql_mysql": """SELECT 
    g.Geo AS Country,
    ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = 'Australia'
GROUP BY g.Geo;""",
        "sql_sqlite": """SELECT 
    g.Geo AS Country,
    ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = 'Australia'
GROUP BY g.Geo;"""
    },
    {
        "id": "choco_category_sales_boxes_avg_price",
        "domain": "awesome_chocolates",
        "category": "category_comparison",
        "tags": ["so sánh", "danh mục", "category", "tổng doanh thu", "số hộp bán ra", "đơn giá trung bình", "mỗi hộp", "danh mục sản phẩm", "giữa các danh mục sản phẩm"],
        "question": "So sánh tổng doanh thu, số hộp bán ra và đơn giá trung bình mỗi hộp giữa các danh mục sản phẩm (Category).",
        "question_en": "Compare total revenue, boxes sold, and average price per box across product categories.",
        "intent_explanation": "Nhóm theo pr.Category và tính đầy đủ 3 chỉ số: SUM(Amount) AS TotalRevenue, SUM(Boxes) AS TotalBoxesSold, và đơn giá trung bình AvgPricePerBox = ROUND(SUM(Amount) / NULLIF(SUM(Boxes), 0), 2).",
        "sql_mysql": """SELECT 
    pr.Category AS Category,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Category
ORDER BY TotalRevenue DESC;""",
        "sql_sqlite": """SELECT 
    pr.Category AS Category,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Category
ORDER BY TotalRevenue DESC;"""
    },
    {
        "id": "choco_team_geo_category_segment",
        "domain": "awesome_chocolates",
        "category": "multi_dim_segment",
        "tags": ["riêng team delish", "thị trường canada", "nhóm bars", "team và thị trường", "phân khúc đa chiều", "delish canada bars", "thống kê doanh số bán hàng của riêng team delish"],
        "question": "Thống kê doanh số bán hàng của riêng Team Delish tại thị trường Canada đối với các sản phẩm thuộc nhóm Bars.",
        "question_en": "Sales revenue statistics of only Team Delish in Canada for products in Bars category.",
        "intent_explanation": "Lọc đồng thời 3 điều kiện: pe.Team = 'Delish' AND g.Geo = 'Canada' AND pr.Category = 'Bars'. Nhóm theo từng sản phẩm để phân tích doanh số, sản lượng và đơn giá bình quân.",
        "sql_mysql": """SELECT 
    pr.Product AS Product,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN geo g ON s.GeoID = g.GeoID
JOIN products pr ON s.PID = pr.PID
WHERE pe.Team = 'Delish'
  AND g.Geo = 'Canada'
  AND pr.Category = 'Bars'
GROUP BY pr.PID, pr.Product
ORDER BY TotalSales DESC;""",
        "sql_sqlite": """SELECT 
    pr.Product AS Product,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN geo g ON s.GeoID = g.GeoID
JOIN products pr ON s.PID = pr.PID
WHERE pe.Team = 'Delish'
  AND g.Geo = 'Canada'
  AND pr.Category = 'Bars'
GROUP BY pr.PID, pr.Product
ORDER BY TotalSales DESC;"""
    },
    {
        "id": "choco_segment_large_orders_bites_usa_canada",
        "domain": "awesome_chocolates",
        "category": "multi_dim_segment",
        "tags": [
            "tổng doanh thu", "số lượng đơn hàng", "500 hộp", "500 hộp trở lên", "quy mô từ 500 hộp", 
            "danh mục bites", "bites", "hai thị trường usa và canada", "usa và canada", 
            "thống kê tổng doanh thu và số lượng đơn hàng", "large orders segment"
        ],
        "question": "Thống kê tổng doanh thu và số lượng đơn hàng có quy mô từ 500 hộp trở lên đối với các sản phẩm thuộc danh mục 'Bites' tại hai thị trường USA và Canada.",
        "question_en": "Statistics of total revenue and number of large orders (500+ boxes) for products in 'Bites' category across USA and Canada markets.",
        "intent_explanation": "Lọc các giao dịch đơn hàng lớn s.Boxes >= 500 của các sản phẩm thuộc danh mục pr.Category = 'Bites' tại hai thị trường g.Geo IN ('USA', 'Canada'). Nhóm theo g.Geo và pr.Product, tính COUNT(*) AS LargeOrdersCount, SUM(s.Amount) AS TotalRevenue, SUM(s.Boxes) AS TotalBoxesSold.",
        "sql_mysql": """SELECT 
    g.Geo AS Market,
    pr.Product AS Product,
    COUNT(*) AS LargeOrdersCount,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE pr.Category = 'Bites'
  AND g.Geo IN ('USA', 'Canada')
  AND s.Boxes >= 500
GROUP BY g.Geo, pr.Product
ORDER BY g.Geo, TotalRevenue DESC;""",
        "sql_sqlite": """SELECT 
    g.Geo AS Market,
    pr.Product AS Product,
    COUNT(*) AS LargeOrdersCount,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE pr.Category = 'Bites'
  AND g.Geo IN ('USA', 'Canada')
  AND s.Boxes >= 500
GROUP BY g.Geo, pr.Product
ORDER BY g.Geo, TotalRevenue DESC;"""
    },
    {
        "id": "choco_threshold_reps_above_500k",
        "domain": "awesome_chocolates",
        "category": "threshold",
        "tags": ["trên 500k", "doanh số vượt mức", "ngưỡng", "having", "salesperson", "hơn 500000"],
        "question": "Những nhân viên bán hàng có tổng doanh thu vượt trên $500,000 kèm tổng số hộp",
        "question_en": "Salespersons with total sales exceeding $500,000 along with total boxes sold",
        "intent_explanation": "Mệnh đề SELECT bắt buộc gồm cả tên nhân viên và SUM(Amount), SUM(Boxes), lọc bằng HAVING SUM(Amount) > 500000.",
        "sql_mysql": """SELECT 
    p.Salesperson,
    p.Team,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM people p
JOIN sales s ON p.SPID = s.SPID
GROUP BY p.SPID, p.Salesperson, p.Team
HAVING SUM(s.Amount) > 500000
ORDER BY TotalRevenue DESC;""",
        "sql_sqlite": """SELECT 
    p.Salesperson,
    p.Team,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM people p
JOIN sales s ON p.SPID = s.SPID
GROUP BY p.SPID, p.Salesperson, p.Team
HAVING SUM(s.Amount) > 500000
ORDER BY TotalRevenue DESC;"""
    },
    {
        "id": "choco_geo_threshold_with_transactions",
        "domain": "awesome_chocolates",
        "category": "threshold",
        "tags": [
            "thị trường quốc gia", "quốc gia", "doanh thu trên 7 triệu", "7 triệu usd",
            "số lượng giao dịch", "số đơn hàng", "ngưỡng", "having", "geo", "country", "trên 7 triệu"
        ],
        "question": "Những thị trường quốc gia nào đạt tổng doanh thu trên 7 triệu USD, hiển thị rõ tổng doanh thu và số lượng giao dịch tương ứng?",
        "question_en": "Which country markets achieved total revenue over 7 million USD, clearly display total revenue and corresponding number of transactions?",
        "intent_explanation": "Nhóm theo thị trường quốc gia (g.Geo), tính tổng doanh thu SUM(s.Amount) và số lượng giao dịch COUNT(*), lọc các thị trường đạt tổng doanh thu trên 7,000,000 USD bằng mệnh đề HAVING.",
        "sql_mysql": """SELECT 
    g.Geo AS `Quốc Gia`,
    SUM(s.Amount) AS `Tổng Doanh Số ($)`,
    COUNT(*) AS `Số Lượng Giao Dịch`
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
GROUP BY g.Geo
HAVING SUM(s.Amount) > 7000000
ORDER BY `Tổng Doanh Số ($)` DESC;""",
        "sql_sqlite": """SELECT 
    g.Geo AS "Quốc Gia",
    SUM(s.Amount) AS "Tổng Doanh Số ($)",
    COUNT(*) AS "Số Lượng Giao Dịch"
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
GROUP BY g.Geo
HAVING SUM(s.Amount) > 7000000
ORDER BY "Tổng Doanh Số ($)" DESC;"""
    },
    {
        "id": "choco_geo_product_matrix",
        "domain": "awesome_chocolates",
        "category": "geo_analysis",
        "tags": ["quốc gia", "thị trường", "sản phẩm bán chạy nhất theo nước", "geo", "country"],
        "question": "Sản phẩm bán chạy nhất tại mỗi quốc gia theo doanh thu",
        "question_en": "Best-selling product by revenue in each country/market",
        "intent_explanation": "Dùng ROW_NUMBER() OVER (PARTITION BY Geo ORDER BY SUM(Amount) DESC).",
        "sql_mysql": """WITH GeoProductSales AS (
    SELECT 
        g.Geo AS Country,
        pr.Product,
        SUM(s.Amount) AS TotalRevenue,
        ROW_NUMBER() OVER (
            PARTITION BY g.Geo 
            ORDER BY SUM(s.Amount) DESC
        ) AS CountryRank
    FROM geo g
    JOIN sales s ON g.GeoID = s.GeoID
    JOIN products pr ON s.PID = pr.PID
    GROUP BY g.Geo, pr.Product
)
SELECT Country, Product, TotalRevenue
FROM GeoProductSales
WHERE CountryRank = 1
ORDER BY TotalRevenue DESC;""",
        "sql_sqlite": """WITH GeoProductSales AS (
    SELECT 
        g.Geo AS Country,
        pr.Product,
        SUM(s.Amount) AS TotalRevenue,
        ROW_NUMBER() OVER (
            PARTITION BY g.Geo 
            ORDER BY SUM(s.Amount) DESC
        ) AS CountryRank
    FROM geo g
    JOIN sales s ON g.GeoID = s.GeoID
    JOIN products pr ON s.PID = pr.PID
    GROUP BY g.Geo, pr.Product
)
SELECT Country, Product, TotalRevenue
FROM GeoProductSales
WHERE CountryRank = 1
ORDER BY TotalRevenue DESC;"""
    },
]
