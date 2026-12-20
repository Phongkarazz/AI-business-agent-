"""Few-shot SQL examples (part_07)."""

EXAMPLES = [
    {
        "id": "choco_dominant_market_top_product",
        "domain": "awesome_chocolates",
        "category": "market_product_analysis",
        "tags": [
            "thị trường", "quốc gia", "chiếm trên 30%", "30%", "doanh số toàn cầu", 
            "sản phẩm bán chạy nhất", "sản phẩm bán chạy", "top product", "geo", "market share"
        ],
        "question": "Thị trường nào đang chiếm trên 30% tổng doanh số toàn cầu của công ty và sản phẩm bán chạy nhất tại thị trường đó là gì?",
        "question_en": "Which market accounts for over 30% of global total sales and what is the best-selling product in that market?",
        "intent_explanation": "Sử dụng 2 CTE: CTE 1 (MarketSales) tính doanh thu và tỷ trọng toàn cầu SUM(Amount)*100/(SELECT SUM(Amount) FROM sales) của từng thị trường, lọc HAVING tỷ trọng > 30%. CTE 2 (RankedMarketProducts) xếp hạng ROW_NUMBER() các sản phẩm theo doanh số trong từng thị trường. Cuối cùng lọc WHERE rn = 1 để lấy đúng sản phẩm dẫn đầu.",
        "sql_mysql": """WITH MarketSales AS (
    SELECT 
        g.GeoID,
        g.Geo AS Market,
        SUM(s.Amount) AS MarketRevenue,
        ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales), 2) AS MarketSharePct
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID
    GROUP BY g.GeoID, g.Geo
    HAVING (SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales)) > 30
),
RankedMarketProducts AS (
    SELECT 
        ms.Market,
        ms.MarketRevenue,
        ms.MarketSharePct,
        pr.Product AS TopProduct,
        pr.Category AS ProductCategory,
        SUM(s.Amount) AS TopProductRevenue,
        ROW_NUMBER() OVER (PARTITION BY ms.GeoID ORDER BY SUM(s.Amount) DESC) AS rn
    FROM MarketSales ms
    JOIN sales s ON ms.GeoID = s.GeoID
    JOIN products pr ON s.PID = pr.PID
    GROUP BY ms.GeoID, ms.Market, ms.MarketRevenue, ms.MarketSharePct, pr.PID, pr.Product, pr.Category
)
SELECT 
    Market,
    MarketRevenue,
    MarketSharePct,
    TopProduct,
    ProductCategory,
    TopProductRevenue
FROM RankedMarketProducts
WHERE rn = 1
ORDER BY MarketRevenue DESC;""",
        "sql_sqlite": """WITH MarketSales AS (
    SELECT 
        g.GeoID,
        g.Geo AS Market,
        SUM(s.Amount) AS MarketRevenue,
        ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales), 2) AS MarketSharePct
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID
    GROUP BY g.GeoID, g.Geo
    HAVING (SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales)) > 30
),
RankedMarketProducts AS (
    SELECT 
        ms.Market,
        ms.MarketRevenue,
        ms.MarketSharePct,
        pr.Product AS TopProduct,
        pr.Category AS ProductCategory,
        SUM(s.Amount) AS TopProductRevenue,
        ROW_NUMBER() OVER (PARTITION BY ms.GeoID ORDER BY SUM(s.Amount) DESC) AS rn
    FROM MarketSales ms
    JOIN sales s ON ms.GeoID = s.GeoID
    JOIN products pr ON s.PID = pr.PID
    GROUP BY ms.GeoID, ms.Market, ms.MarketRevenue, ms.MarketSharePct, pr.PID, pr.Product, pr.Category
)
SELECT 
    Market,
    MarketRevenue,
    MarketSharePct,
    TopProduct,
    ProductCategory,
    TopProductRevenue
FROM RankedMarketProducts
WHERE rn = 1
ORDER BY MarketRevenue DESC;"""
    },
    {
        "id": "choco_product_price_spread_by_geo",
        "domain": "awesome_chocolates",
        "category": "price_spread",
        "tags": [
            "biên độ", "dao động", "biên độ dao động", "giá bán trung bình", "trên mỗi hộp",
            "thị trường quốc gia", "giữa các quốc gia", "quốc gia", "geo", "chênh lệch giá",
            "price spread", "fluctuation", "country", "market"
        ],
        "question": "Sản phẩm nào có biên độ dao động giá bán trung bình trên mỗi hộp lớn nhất giữa các thị trường quốc gia?",
        "question_en": "Which product has the largest price fluctuation/spread in average selling price per box across country markets?",
        "intent_explanation": "Dùng CTE tính đơn giá bán trung bình SUM(Amount)/SUM(Boxes) theo từng sản phẩm và quốc gia (JOIN sales, products, geo). Sau đó tính MAX(AvgPrice) - MIN(AvgPrice) theo sản phẩm, sắp xếp giảm dần.",
        "sql_mysql": """WITH ProductCountryPrice AS (
    SELECT 
        pr.Product,
        g.Geo AS Country,
        ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    GROUP BY pr.PID, pr.Product, g.GeoID, g.Geo
)
SELECT 
    Product,
    ROUND(MAX(AvgPricePerBox), 2) AS HighestCountryAvgPrice,
    ROUND(MIN(AvgPricePerBox), 2) AS LowestCountryAvgPrice,
    ROUND(MAX(AvgPricePerBox) - MIN(AvgPricePerBox), 2) AS PriceSpread
FROM ProductCountryPrice
GROUP BY Product
ORDER BY PriceSpread DESC
LIMIT 1;""",
        "sql_sqlite": """WITH ProductCountryPrice AS (
    SELECT 
        pr.Product,
        g.Geo AS Country,
        ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    GROUP BY pr.PID, pr.Product, g.GeoID, g.Geo
)
SELECT 
    Product,
    ROUND(MAX(AvgPricePerBox), 2) AS HighestCountryAvgPrice,
    ROUND(MIN(AvgPricePerBox), 2) AS LowestCountryAvgPrice,
    ROUND(MAX(AvgPricePerBox) - MIN(AvgPricePerBox), 2) AS PriceSpread
FROM ProductCountryPrice
GROUP BY Product
ORDER BY PriceSpread DESC
LIMIT 1;"""
    },
    {
        "id": "choco_mom_growth_rate",
        "domain": "awesome_chocolates",
        "category": "growth_rate",
        "tags": ["tăng trưởng", "tháng trước", "mom", "tốc độ tăng trưởng", "doanh thu theo tháng", "lag"],
        "question": "Tốc độ tăng trưởng doanh thu theo từng tháng (MoM Growth Rate)",
        "question_en": "Month-over-month (MoM) revenue growth rate using LAG window function",
        "intent_explanation": "Dùng hàm LAG(Revenue) OVER (ORDER BY Month) trong CTE để tính chênh lệch phần trăm.",
        "sql_mysql": """WITH MonthlySales AS (
    SELECT 
        DATE_FORMAT(SaleDate, '%Y-%m') AS SalesMonth,
        SUM(Amount) AS Revenue
    FROM sales
    GROUP BY DATE_FORMAT(SaleDate, '%Y-%m')
)
SELECT 
    SalesMonth,
    Revenue,
    LAG(Revenue) OVER (ORDER BY SalesMonth) AS PrevMonthRevenue,
    ROUND(((Revenue - LAG(Revenue) OVER (ORDER BY SalesMonth)) / LAG(Revenue) OVER (ORDER BY SalesMonth)) * 100, 2) AS MoMGrowthPct
FROM MonthlySales
ORDER BY SalesMonth ASC;""",
        "sql_sqlite": """WITH MonthlySales AS (
    SELECT 
        strftime('%Y-%m', SaleDate) AS SalesMonth,
        SUM(Amount) AS Revenue
    FROM sales
    GROUP BY strftime('%Y-%m', SaleDate)
)
SELECT 
    SalesMonth,
    Revenue,
    LAG(Revenue) OVER (ORDER BY SalesMonth) AS PrevMonthRevenue,
    ROUND(((Revenue - LAG(Revenue) OVER (ORDER BY SalesMonth)) / LAG(Revenue) OVER (ORDER BY SalesMonth)) * 100, 2) AS MoMGrowthPct
FROM MonthlySales
ORDER BY SalesMonth ASC;"""
    },
    {
        "id": "choco_team_quarterly_sales_growth",
        "domain": "awesome_chocolates",
        "category": "quarterly_growth_rate",
        "tags": ["tăng trưởng", "tốc độ", "tốc độ tăng trưởng", "từng team", "các team", "đội ngũ", "từng quý", "quý", "qoq", "quarterly", "growth"],
        "question": "Cho tôi biết tốc độ tăng trưởng doanh số của từng team bán hàng qua từng quý trong năm 2021",
        "question_en": "Show quarterly sales growth rate for each sales team across quarters in 2021",
        "intent_explanation": "Dùng CTE tính doanh số từng quý theo từng team, sau đó dùng hàm LAG() OVER (PARTITION BY pe.Team ORDER BY Quarter ASC) để tính tốc độ tăng trưởng doanh số QoQ % so với quý liền trước.",
        "sql_mysql": """WITH QuarterlyTeamSales AS (
    SELECT 
        pe.Team AS Team,
        CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate)) AS Quarter,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
      AND YEAR(s.SaleDate) = 2021
    GROUP BY pe.Team, CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))
)
SELECT 
    Team,
    Quarter,
    TotalSales,
    LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC) AS PrevQuarterSales,
    ROUND(
        (TotalSales - LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC)) * 100.0 / 
        NULLIF(LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC), 0), 
        2
    ) AS QoQGrowthPct
FROM QuarterlyTeamSales
ORDER BY Team, Quarter ASC;""",
        "sql_sqlite": """WITH QuarterlyTeamSales AS (
    SELECT 
        pe.Team AS Team,
        strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) AS Quarter,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
      AND strftime('%Y', s.SaleDate) = '2021'
    GROUP BY pe.Team, Quarter
)
SELECT 
    Team,
    Quarter,
    TotalSales,
    LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC) AS PrevQuarterSales,
    ROUND(
        (TotalSales - LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC)) * 100.0 / 
        NULLIF(LAG(TotalSales) OVER (PARTITION BY Team ORDER BY Quarter ASC), 0), 
        2
    ) AS QoQGrowthPct
FROM QuarterlyTeamSales
ORDER BY Team, Quarter ASC;"""
    },
    {
        "id": "choco_category_share_ratio",
        "domain": "awesome_chocolates",
        "category": "ratio_share",
        "tags": ["tỷ lệ", "tỷ trọng", "cơ cấu", "danh mục", "category", "share", "phần trăm"],
        "question": "Tỷ trọng đóng góp doanh thu của từng danh mục sản phẩm (Category Share %)",
        "question_en": "Revenue contribution percentage by product category (Category Share %)",
        "intent_explanation": "Tính doanh thu từng Category và chia cho tổng doanh thu toàn hệ thống.",
        "sql_mysql": """SELECT 
    p.Category,
    SUM(s.Amount) AS CategoryRevenue,
    ROUND((SUM(s.Amount) / (SELECT SUM(Amount) FROM sales)) * 100, 2) AS RevenueSharePct
FROM products p
JOIN sales s ON p.PID = s.PID
GROUP BY p.Category
ORDER BY CategoryRevenue DESC;""",
        "sql_sqlite": """SELECT 
    p.Category,
    SUM(s.Amount) AS CategoryRevenue,
    ROUND((SUM(s.Amount) / (SELECT SUM(Amount) FROM sales)) * 100, 2) AS RevenueSharePct
FROM products p
JOIN sales s ON p.PID = s.PID
GROUP BY p.Category
ORDER BY CategoryRevenue DESC;"""
    },
    {
        "id": "choco_salesperson_highest_aov_by_team",
        "domain": "awesome_chocolates",
        "category": "salesperson_aov",
        "tags": [
            "ai là", "nhân sự bán hàng", "sales person", "salesperson",
            "giá trị đơn hàng trung bình", "trung bình trên mỗi giao dịch", "đơn hàng trung bình", "aov",
            "delish", "yummies", "jucies", "đội ngũ", "team", "cao nhất"
        ],
        "question": "Ai là nhân sự bán hàng (Sales Person) có giá trị đơn hàng trung bình trên mỗi giao dịch cao nhất trong đội ngũ Delish?",
        "question_en": "Who is the salesperson with the highest average order value per transaction in the Delish team?",
        "intent_explanation": "Tính AVG(s.Amount) của từng nhân sự (pe.Salesperson) trong đội ngũ cụ thể (pe.Team = 'Delish'), sắp xếp giảm dần và LIMIT 1.",
        "sql_mysql": """SELECT 
    pe.Salesperson AS Salesperson,
    pe.Team AS Team,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
    COUNT(s.PID) AS TotalOrders,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Delish'
GROUP BY pe.SPID, pe.Salesperson, pe.Team
ORDER BY AvgOrderValue DESC
LIMIT 1;""",
        "sql_sqlite": """SELECT 
    pe.Salesperson AS Salesperson,
    pe.Team AS Team,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
    COUNT(s.PID) AS TotalOrders,
    SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Delish'
GROUP BY pe.SPID, pe.Salesperson, pe.Team
ORDER BY AvgOrderValue DESC
LIMIT 1;"""
    },
    {
        "id": "choco_top_transactions_in_geo",
        "domain": "awesome_chocolates",
        "category": "top_transactions",
        "tags": [
            "giao dịch", "đơn hàng", "giá trị đơn hàng", "cao nhất", "thị trường india",
            "ngày bán", "tên nhân viên", "tên sản phẩm", "số tiền", "top 5 giao dịch",
            "không group by", "chi tiết giao dịch", "transactions", "orders", "india"
        ],
        "question": "Cho biết thông tin top 5 giao dịch có giá trị đơn hàng cao nhất tại thị trường India: hiển thị ngày bán, tên nhân viên, tên sản phẩm và số tiền.",
        "question_en": "Provide information for top 5 transactions with highest order value in India market: display sale date, salesperson name, product name, and amount.",
        "intent_explanation": "Truy vấn chi tiết từng giao dịch đơn lẻ (không dùng GROUP BY). Liên kết sales với people, products, geo; lọc g.Geo = 'India', sắp xếp theo s.Amount giảm dần và lấy LIMIT 5.",
        "sql_mysql": """SELECT 
    s.SaleDate,
    pe.Salesperson,
    pr.Product,
    s.Amount
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = 'India'
ORDER BY s.Amount DESC
LIMIT 5;""",
        "sql_sqlite": """SELECT 
    s.SaleDate,
    pe.Salesperson,
    pr.Product,
    s.Amount
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = 'India'
ORDER BY s.Amount DESC
LIMIT 5;"""
    },
]
