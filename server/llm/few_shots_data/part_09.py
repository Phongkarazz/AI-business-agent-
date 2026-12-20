"""Few-shot SQL examples (part_09)."""

EXAMPLES = [
    {
        "id": "choco_country_highest_avg_price_per_box",
        "domain": "awesome_chocolates",
        "category": "avg_price_per_box",
        "tags": [
            "thị trường", "quốc gia", "country", "đơn giá trung bình", "mỗi hộp", 
            "giá trung bình mỗi hộp", "cao nhất", "nào", "avg price per box", "giá bán trung bình", "hiệu quả"
        ],
        "question": "Thị trường quốc gia nào có đơn giá trung bình mỗi hộp bán ra cao nhất?",
        "question_en": "Which country market has the highest average price per box sold?",
        "intent_explanation": "Nhóm theo g.Geo, tính AvgPricePerBox = ROUND(SUM(s.Amount)/NULLIF(SUM(s.Boxes), 0), 2), sắp xếp ORDER BY AvgPricePerBox DESC LIMIT 1.",
        "sql_mysql": """SELECT 
    g.Geo AS Country,
    ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
GROUP BY g.Geo
ORDER BY AvgPricePerBox DESC
LIMIT 1;""",
        "sql_sqlite": """SELECT 
    g.Geo AS Country,
    ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
GROUP BY g.Geo
ORDER BY AvgPricePerBox DESC
LIMIT 1;"""
    },
    {
        "id": "choco_monthly_revenue_and_boxes_trend_2021",
        "domain": "awesome_chocolates",
        "category": "monthly_trend",
        "tags": [
            "xu hướng", "doanh thu", "số hộp", "theo từng tháng", "năm 2021", "tổng doanh thu", "hộp bán ra", "tháng",
            "biến động", "doanh số", "số lượng hộp"
        ],
        "question": "Xu hướng tổng doanh thu và số hộp bán ra theo từng tháng trong năm 2021 thay đổi như thế nào?",
        "question_en": "How did total revenue and boxes sold change by month in 2021?",
        "intent_explanation": "Tính xu hướng theo từng tháng trong năm 2021 cho cả 2 chỉ số: SUM(s.Amount) AS TotalRevenue và SUM(s.Boxes) AS TotalBoxesSold, lọc WHERE YEAR(s.SaleDate) = 2021, nhóm theo Month và sắp xếp tăng dần.",
        "sql_mysql": """SELECT 
    MONTH(s.SaleDate) AS Month,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
WHERE YEAR(s.SaleDate) = 2021
GROUP BY Month
ORDER BY Month ASC;""",
        "sql_sqlite": """SELECT 
    CAST(strftime('%m', s.SaleDate) AS INTEGER) AS Month,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
WHERE strftime('%Y', s.SaleDate) = '2021'
GROUP BY Month
ORDER BY Month ASC;"""
    },
    {
        "id": "choco_team_monthly_revenue_trend_2021",
        "domain": "awesome_chocolates",
        "category": "monthly_trend",
        "tags": [
            "team yummies", "yummies", "delish", "jucies", "doanh thu", "qua các tháng", "năm 2021",
            "thay đổi như thế nào", "xu hướng", "tháng", "đội ngũ", "team"
        ],
        "question": "Doanh thu của Team Yummies thay đổi như thế nào qua các tháng năm 2021?",
        "question_en": "How did revenue for Team Yummies change across months in 2021?",
        "intent_explanation": "Tính xu hướng doanh thu theo từng tháng trong năm 2021 của riêng Team Yummies. Liên kết sales s với people pe ON s.SPID = pe.SPID, lọc pe.Team = 'Yummies' VÀ YEAR(s.SaleDate) = 2021, nhóm theo Month và sắp xếp theo Month tăng dần.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Yummies' AND YEAR(s.SaleDate) = 2021
GROUP BY Month
ORDER BY Month ASC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y-%m', s.SaleDate) AS Month,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Yummies' AND strftime('%Y', s.SaleDate) = '2021'
GROUP BY Month
ORDER BY Month ASC;"""
    },
    {
        "id": "choco_country_monthly_revenue_trend_2021",
        "domain": "awesome_chocolates",
        "category": "monthly_trend",
        "tags": [
            "quốc gia", "country", "thị trường", "doanh thu theo từng quốc gia",
            "qua các tháng", "năm 2021", "thay đổi như thế nào", "xu hướng theo tháng", "geo"
        ],
        "question": "Doanh thu theo từng quốc gia (Country) thay đổi như thế nào qua các tháng năm 2021?",
        "question_en": "How did revenue change by country across months in 2021?",
        "intent_explanation": "Truy vấn xu hướng doanh thu theo từng tháng và từng quốc gia trong năm 2021. BẮT BUỘC dùng SELECT trực tiếp JOIN sales s với geo g ON s.GeoID = g.GeoID, lọc YEAR(s.SaleDate) = 2021, nhóm GROUP BY Month, Country và ORDER BY Month ASC, TotalSales DESC để vẽ biểu đồ đa đường (Multi-line chart) theo dõi xu hướng.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month,
    g.Geo AS Country,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE YEAR(s.SaleDate) = 2021
GROUP BY Month, Country
ORDER BY Month ASC, TotalSales DESC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y-%m', s.SaleDate) AS Month,
    g.Geo AS Country,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE strftime('%Y', s.SaleDate) = '2021'
GROUP BY Month, Country
ORDER BY Month ASC, TotalSales DESC;"""
    },
    {
        "id": "choco_order_benchmark_above_avg_share_2021",
        "domain": "awesome_chocolates",
        "category": "order_benchmark_share",
        "tags": [
            "tỷ trọng các đơn hàng", "doanh số lớn hơn doanh số trung bình", "năm 2021",
            "đơn hàng lớn hơn trung bình", "vượt mức trung bình", "tỷ lệ đơn hàng",
            "đơn hàng", "orders", "trung bình", "benchmark", "tỷ trọng", "phần trăm"
        ],
        "question": "Tỷ trọng các đơn hàng có doanh số lớn hơn doanh số trung bình năm 2021",
        "question_en": "Share of orders with sales greater than average order sales in 2021",
        "intent_explanation": "Phân tích tỷ trọng và số lượng đơn hàng có doanh số lớn hơn mức trung bình năm 2021. Trong CSDL Awesome Chocolates, đơn hàng là từng dòng giao dịch trong bảng sales (không có bảng orders). Dùng CTE OrderBenchmark tính ngưỡng doanh số trung bình (AvgBenchmark) và tổng số đơn (TotalOrdersCount) năm 2021, dùng CTE ClassifiedOrders phân loại đơn hàng thành 2 nhóm ('Đơn hàng trên mức trung bình' vs 'Đơn hàng dưới hoặc bằng trung bình'), sau đó tính Số Lượng Đơn, Tỷ Trọng Số Đơn (%), Tổng Doanh Số ($) và Tỷ Trọng Doanh Số (%) để vẽ biểu đồ cơ cấu Donut chuẩn 100%.",
        "sql_mysql": """WITH OrderBenchmark AS (
    SELECT 
        ROUND(AVG(s.Amount), 2) AS AvgBenchmark,
        COUNT(*) AS TotalOrdersCount,
        SUM(s.Amount) AS TotalRevenue
    FROM sales s
    WHERE YEAR(s.SaleDate) = 2021
),
ClassifiedOrders AS (
    SELECT 
        CASE 
            WHEN s.Amount > b.AvgBenchmark THEN 'Đơn hàng trên mức trung bình'
            ELSE 'Đơn hàng dưới hoặc bằng trung bình'
        END AS `Nhóm Đơn Hàng`,
        s.Amount
    FROM sales s
    CROSS JOIN OrderBenchmark b
    WHERE YEAR(s.SaleDate) = 2021
)
SELECT 
    co.`Nhóm Đơn Hàng`,
    COUNT(*) AS `Số Lượng Đơn`,
    ROUND(COUNT(*) * 100.0 / b.TotalOrdersCount, 2) AS `Tỷ Trọng Số Đơn (%)`,
    SUM(co.Amount) AS `Tổng Doanh Số ($)`,
    ROUND(SUM(co.Amount) * 100.0 / NULLIF(b.TotalRevenue, 0), 2) AS `Tỷ Trọng Doanh Số (%)`,
    b.AvgBenchmark AS `Mức TB Chuẩn ($)`
FROM ClassifiedOrders co
CROSS JOIN OrderBenchmark b
GROUP BY co.`Nhóm Đơn Hàng`, b.TotalOrdersCount, b.TotalRevenue, b.AvgBenchmark
ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = 'Đơn hàng trên mức trung bình' THEN 0 ELSE 1 END;""",
        "sql_sqlite": """WITH OrderBenchmark AS (
    SELECT 
        ROUND(AVG(s.Amount), 2) AS AvgBenchmark,
        COUNT(*) AS TotalOrdersCount,
        SUM(s.Amount) AS TotalRevenue
    FROM sales s
    WHERE strftime('%Y', s.SaleDate) = '2021'
),
ClassifiedOrders AS (
    SELECT 
        CASE 
            WHEN s.Amount > b.AvgBenchmark THEN 'Đơn hàng trên mức trung bình'
            ELSE 'Đơn hàng dưới hoặc bằng trung bình'
        END AS `Nhóm Đơn Hàng`,
        s.Amount
    FROM sales s
    CROSS JOIN OrderBenchmark b
    WHERE strftime('%Y', s.SaleDate) = '2021'
)
SELECT 
    co.`Nhóm Đơn Hàng`,
    COUNT(*) AS `Số Lượng Đơn`,
    ROUND(COUNT(*) * 100.0 / b.TotalOrdersCount, 2) AS `Tỷ Trọng Số Đơn (%)`,
    SUM(co.Amount) AS `Tổng Doanh Số ($)`,
    ROUND(SUM(co.Amount) * 100.0 / NULLIF(b.TotalRevenue, 0), 2) AS `Tỷ Trọng Doanh Số (%)`,
    b.AvgBenchmark AS `Mức TB Chuẩn ($)`
FROM ClassifiedOrders co
CROSS JOIN OrderBenchmark b
GROUP BY co.`Nhóm Đơn Hàng`, b.TotalOrdersCount, b.TotalRevenue, b.AvgBenchmark
ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = 'Đơn hàng trên mức trung bình' THEN 0 ELSE 1 END;"""
    },
    {
        "id": "choco_salesperson_benchmark_share_2021",
        "domain": "awesome_chocolates",
        "category": "benchmark_comparison",
        "tags": [
            "tỷ trọng đóng góp của từng nhân viên", "năm 2021", "mặt bằng chung", "trung bình",
            "nhân viên", "salesperson", "đóng góp", "tỷ trọng", "so với mặt bằng chung trung bình"
        ],
        "question": "Tỷ trọng đóng góp của từng nhân viên trong năm 2021 so với mặt bằng chung trung bình",
        "question_en": "Contribution share of each salesperson in 2021 compared to the benchmark average",
        "intent_explanation": "Phân tích tỷ trọng đóng góp và so sánh hiệu quả bán hàng của từng nhân viên kinh doanh so với mức trung bình của toàn công ty trong năm 2021. Liên kết sales s với people pe ON s.SPID = pe.SPID, lọc năm 2021, dùng CTE PersonSales tính doanh số từng người, CTE CompanyStats tính tổng doanh thu toàn bộ và mức trung bình chuẩn, sau đó tính Tỷ Trọng (%), Mặt Bằng Chung TB ($), Chênh Lệch So Với TB ($) và Tỷ Lệ So Với TB (%).",
        "sql_mysql": """WITH PersonSales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE YEAR(s.SaleDate) = 2021
    GROUP BY pe.SPID, pe.Salesperson
),
CompanyStats AS (
    SELECT 
        SUM(TotalSales) AS GrandTotal,
        ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM PersonSales
)
SELECT 
    ps.Salesperson,
    ps.TotalSales AS `Tổng Doanh Số ($)`,
    ROUND(ps.TotalSales * 100.0 / cs.GrandTotal, 2) AS `Tỷ Trọng (%)`,
    cs.BenchmarkAvg AS `Mặt Bằng Chung TB ($)`,
    ROUND(ps.TotalSales - cs.BenchmarkAvg, 2) AS `Chênh Lệch So Với TB ($)`,
    ROUND(((ps.TotalSales - cs.BenchmarkAvg) * 100.0 / cs.BenchmarkAvg), 2) AS `Tỷ Lệ So Với TB (%)`,
    ps.TotalBoxesSold AS `Số Hộp`
FROM PersonSales ps
CROSS JOIN CompanyStats cs
ORDER BY ps.TotalSales DESC;""",
        "sql_sqlite": """WITH PersonSales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE strftime('%Y', s.SaleDate) = '2021'
    GROUP BY pe.SPID, pe.Salesperson
),
CompanyStats AS (
    SELECT 
        SUM(TotalSales) AS GrandTotal,
        ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM PersonSales
)
SELECT 
    ps.Salesperson,
    ps.TotalSales AS `Tổng Doanh Số ($)`,
    ROUND(ps.TotalSales * 100.0 / cs.GrandTotal, 2) AS `Tỷ Trọng (%)`,
    cs.BenchmarkAvg AS `Mặt Bằng Chung TB ($)`,
    ROUND(ps.TotalSales - cs.BenchmarkAvg, 2) AS `Chênh Lệch So Với TB ($)`,
    ROUND(((ps.TotalSales - cs.BenchmarkAvg) * 100.0 / cs.BenchmarkAvg), 2) AS `Tỷ Lệ So Với TB (%)`,
    ps.TotalBoxesSold AS `Số Hộp`
FROM PersonSales ps
CROSS JOIN CompanyStats cs
ORDER BY ps.TotalSales DESC;"""
    },
    {
        "id": "choco_product_above_average_sales",
        "domain": "awesome_chocolates",
        "category": "above_average",
        "tags": [
            "những product nào có số tiền vượt trên mức trung bình", "vượt trên mức trung bình",
            "vượt mức trung bình", "trên mức trung bình", "sản phẩm vượt trung bình",
            "product", "sản phẩm", "doanh số vượt trung bình", "số tiền vượt trung bình",
            "above average", "above the average"
        ],
        "question": "Những product nào có số tiền vượt trên mức trung bình?",
        "question_en": "Which products have sales amount exceeding above the average?",
        "intent_explanation": "Tìm danh sách các sản phẩm (Product) có tổng doanh số (Amount) vượt trên mức trung bình của toàn bộ các sản phẩm. Sử dụng 2 bước CTE: CTE 1 (ProductSummary) tính tổng doanh số và số hộp của từng sản phẩm từ sales JOIN products; CTE 2 (Benchmark) tính giá trị trung bình chuẩn (ROUND(AVG(TotalSales), 2)) trên toàn bộ sản phẩm. Sau đó CROSS JOIN và lọc điều kiện ps.TotalSales > b.BenchmarkAvg để chỉ giữ lại các sản phẩm vượt trên mức trung bình.",
        "sql_mysql": """WITH ProductSummary AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    GROUP BY pr.PID, pr.Product
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM ProductSummary
)
SELECT 
    ps.Product,
    ps.TotalSales,
    b.BenchmarkAvg,
    ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalBoxesSold
FROM ProductSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;""",
        "sql_sqlite": """WITH ProductSummary AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS TotalSales,
        SUM(s.Boxes) AS TotalBoxesSold
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    GROUP BY pr.PID, pr.Product
),
Benchmark AS (
    SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
    FROM ProductSummary
)
SELECT 
    ps.Product,
    ps.TotalSales,
    b.BenchmarkAvg,
    ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
    ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
    ps.TotalBoxesSold
FROM ProductSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;"""
    },
]
