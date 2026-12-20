"""Few-shot SQL examples (part_08)."""

EXAMPLES = [
    {
        "id": "choco_team_salespeople_revenue_and_boxes",
        "domain": "awesome_chocolates",
        "category": "team_salespeople",
        "tags": [
            "team delish", "delish", "yummies", "jucies", "từng nhân viên", "từng người",
            "nhân viên", "nhân sự", "salesperson", "doanh số", "số hộp", "hộp bán ra",
            "doanh số cao nhất", "sắp xếp"
        ],
        "question": "Trong Team Delish, liệt kê doanh số và số hộp bán ra của từng nhân viên, sắp xếp người có doanh số cao nhất lên đầu.",
        "question_en": "In Team Delish, list revenue and boxes sold of each salesperson, order by highest revenue first.",
        "intent_explanation": "Lọc nhân sự thuộc đội ngũ Delish (pe.Team = 'Delish'), nhóm theo từng nhân viên (pe.SPID, pe.Salesperson), tính cả SUM(s.Amount) AS TotalSales và SUM(s.Boxes) AS TotalBoxesSold, sắp xếp theo TotalSales giảm dần.",
        "sql_mysql": """SELECT 
    pe.Salesperson,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Delish'
GROUP BY pe.SPID, pe.Salesperson
ORDER BY TotalSales DESC;""",
        "sql_sqlite": """SELECT 
    pe.Salesperson,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team = 'Delish'
GROUP BY pe.SPID, pe.Salesperson
ORDER BY TotalSales DESC;"""
    },
    {
        "id": "choco_team_lowest_boxes_and_flagship_product",
        "domain": "awesome_chocolates",
        "category": "team_flagship_product",
        "tags": [
            "team kinh doanh", "đội ngũ", "nhóm", "thấp nhất", "tổng số lượng hộp bán ra",
            "hộp bán ra", "sản phẩm chủ lực", "mặt hàng chủ lực", "chủ lực của họ là gì",
            "boxes", "flagship product", "hero product"
        ],
        "question": "Team kinh doanh nào có tổng số lượng hộp bán ra thấp nhất và sản phẩm chủ lực của họ là gì?",
        "question_en": "Which sales team has the lowest total boxes sold and what is their flagship product?",
        "intent_explanation": "Dùng 2 CTE: CTE 1 tìm Team có tổng số hộp bán ra thấp nhất (ORDER BY SUM(Boxes) ASC LIMIT 1), CTE 2 xếp hạng sản phẩm của Team đó bằng DENSE_RANK() để lấy sản phẩm bán chạy nhất (ProductRank = 1).",
        "sql_mysql": """WITH TeamSummary AS (
    SELECT 
        pe.Team,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
    GROUP BY pe.Team
    ORDER BY TotalBoxesSold ASC
    LIMIT 1
),
TeamProductSales AS (
    SELECT 
        pe.Team,
        pr.Product,
        SUM(s.Boxes) AS ProductBoxesSold,
        SUM(s.Amount) AS ProductSales,
        DENSE_RANK() OVER (PARTITION BY pe.Team ORDER BY SUM(s.Boxes) DESC) AS ProductRank
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    JOIN products pr ON s.PID = pr.PID
    WHERE pe.Team IN (SELECT Team FROM TeamSummary)
    GROUP BY pe.Team, pr.PID, pr.Product
)
SELECT 
    ts.Team AS Team,
    ts.TotalBoxesSold AS TeamTotalBoxes,
    ts.TotalSales AS TeamTotalSales,
    tps.Product AS FlagshipProduct,
    tps.ProductBoxesSold AS FlagshipBoxesSold,
    tps.ProductSales AS FlagshipSales
FROM TeamSummary ts
JOIN TeamProductSales tps ON ts.Team = tps.Team AND tps.ProductRank = 1;""",
        "sql_sqlite": """WITH TeamSummary AS (
    SELECT 
        pe.Team,
        SUM(s.Boxes) AS TotalBoxesSold,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE pe.Team != '' AND pe.Team IS NOT NULL
    GROUP BY pe.Team
    ORDER BY TotalBoxesSold ASC
    LIMIT 1
),
TeamProductSales AS (
    SELECT 
        pe.Team,
        pr.Product,
        SUM(s.Boxes) AS ProductBoxesSold,
        SUM(s.Amount) AS ProductSales,
        DENSE_RANK() OVER (PARTITION BY pe.Team ORDER BY SUM(s.Boxes) DESC) AS ProductRank
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    JOIN products pr ON s.PID = pr.PID
    WHERE pe.Team IN (SELECT Team FROM TeamSummary)
    GROUP BY pe.Team, pr.PID, pr.Product
)
SELECT 
    ts.Team AS Team,
    ts.TotalBoxesSold AS TeamTotalBoxes,
    ts.TotalSales AS TeamTotalSales,
    tps.Product AS FlagshipProduct,
    tps.ProductBoxesSold AS FlagshipBoxesSold,
    tps.ProductSales AS FlagshipSales
FROM TeamSummary ts
JOIN TeamProductSales tps ON ts.Team = tps.Team AND tps.ProductRank = 1;"""
    },
    {
        "id": "choco_salesperson_quarterly_growth",
        "domain": "awesome_chocolates",
        "category": "quarterly_growth",
        "tags": [
            "nhân sự", "nhân viên", "doanh số", "quý 4/2021", "quý 3/2021",
            "tăng trưởng", "trên 20%", "tăng trưởng trên 20%", "so với quý 3",
            "quarterly growth", "salesperson", "growth rate"
        ],
        "question": "Tìm những nhân sự có doanh số bán hàng quý 4/2021 tăng trưởng trên 20% so với quý 3/2021.",
        "question_en": "Find salespeople whose Q4/2021 sales grew by more than 20% compared to Q3/2021.",
        "intent_explanation": "Dùng CTE tính doanh số Q3/2021 và Q4/2021 theo từng nhân sự bằng SUM(CASE WHEN...), sau đó tính GrowthPct = ((Q4 - Q3)/Q3)*100 và lọc GrowthPct > 20.",
        "sql_mysql": """WITH SalespersonQuarterlySales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        pe.Team AS Team,
        ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = 2021 AND QUARTER(s.SaleDate) = 3 THEN s.Amount ELSE 0 END), 2) AS Q3_Sales,
        ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = 2021 AND QUARTER(s.SaleDate) = 4 THEN s.Amount ELSE 0 END), 2) AS Q4_Sales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE YEAR(s.SaleDate) = 2021
    GROUP BY pe.SPID, pe.Salesperson, pe.Team
)
SELECT 
    Salesperson,
    Team,
    Q3_Sales,
    Q4_Sales,
    ROUND(Q4_Sales - Q3_Sales, 2) AS AbsoluteGrowth,
    ROUND(((Q4_Sales - Q3_Sales) / NULLIF(Q3_Sales, 0)) * 100.0, 2) AS GrowthPct
FROM SalespersonQuarterlySales
WHERE Q3_Sales > 0 
  AND ((Q4_Sales - Q3_Sales) / Q3_Sales) * 100.0 > 20
ORDER BY GrowthPct DESC;""",
        "sql_sqlite": """WITH SalespersonQuarterlySales AS (
    SELECT 
        pe.Salesperson AS Salesperson,
        pe.Team AS Team,
        ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '2021' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 3 THEN s.Amount ELSE 0 END), 2) AS Q3_Sales,
        ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '2021' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 4 THEN s.Amount ELSE 0 END), 2) AS Q4_Sales
    FROM sales s
    JOIN people pe ON s.SPID = pe.SPID
    WHERE strftime('%Y', s.SaleDate) = '2021'
    GROUP BY pe.SPID, pe.Salesperson, pe.Team
)
SELECT 
    Salesperson,
    Team,
    Q3_Sales,
    Q4_Sales,
    ROUND(Q4_Sales - Q3_Sales, 2) AS AbsoluteGrowth,
    ROUND(((Q4_Sales - Q3_Sales) / NULLIF(Q3_Sales, 0)) * 100.0, 2) AS GrowthPct
FROM SalespersonQuarterlySales
WHERE Q3_Sales > 0 
  AND ((Q4_Sales - Q3_Sales) / Q3_Sales) * 100.0 > 20
ORDER BY GrowthPct DESC;"""
    },
    {
        "id": "choco_market_divergence_cross_country",
        "domain": "awesome_chocolates",
        "category": "market_divergence",
        "tags": [
            "thị trường", "ấn độ", "india", "mỹ", "usa", "bán chạy nhất", "ế ẩm", "ế nhất",
            "doanh số thấp nhất", "nghịch lý", "nhưng lại", "phân hóa", "đối lập", "cross-market",
            "divergence", "xếp hạng", "rank", "rank divergence"
        ],
        "question": "Sản phẩm nào bán chạy nhất tại thị trường Ấn Độ (India) nhưng lại ế ẩm nhất (doanh số thấp nhất) tại thị trường Mỹ (USA)?",
        "question_en": "Which product is the best-selling in India but has the lowest sales (slowest-selling) in the USA market?",
        "intent_explanation": "Sử dụng 2 CTE tính tổng doanh số và thứ hạng DENSE_RANK() theo từng thị trường quốc gia (Ấn Độ và Mỹ). Sau đó tính RankDivergence = (USARank - IndiaRank) để tìm sản phẩm có thứ hạng cao tại Ấn Độ nhưng tụt hậu nhiều nhất tại Mỹ.",
        "sql_mysql": """WITH IndiaSales AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS IndiaSales,
        DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS IndiaRank
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE g.Geo = 'India'
    GROUP BY pr.PID, pr.Product
),
USASales AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS USASales,
        DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS USARank
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE g.Geo = 'USA'
    GROUP BY pr.PID, pr.Product
)
SELECT 
    i.Product AS Product,
    i.IndiaSales AS IndiaSales,
    i.IndiaRank AS IndiaRank,
    u.USASales AS USASales,
    u.USARank AS USARank,
    (CAST(u.USARank AS SIGNED) - CAST(i.IndiaRank AS SIGNED)) AS RankDivergence
FROM IndiaSales i
JOIN USASales u ON i.Product = u.Product
ORDER BY RankDivergence DESC, i.IndiaSales DESC
LIMIT 5;""",
        "sql_sqlite": """WITH IndiaSales AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS IndiaSales,
        DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS IndiaRank
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE g.Geo = 'India'
    GROUP BY pr.PID, pr.Product
),
USASales AS (
    SELECT 
        pr.Product AS Product,
        SUM(s.Amount) AS USASales,
        DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS USARank
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE g.Geo = 'USA'
    GROUP BY pr.PID, pr.Product
)
SELECT 
    i.Product AS Product,
    i.IndiaSales AS IndiaSales,
    i.IndiaRank AS IndiaRank,
    u.USASales AS USASales,
    u.USARank AS USARank,
    (CAST(u.USARank AS INTEGER) - CAST(i.IndiaRank AS INTEGER)) AS RankDivergence
FROM IndiaSales i
JOIN USASales u ON i.Product = u.Product
ORDER BY RankDivergence DESC, i.IndiaSales DESC
LIMIT 5;"""
    },
    {
        "id": "choco_salesperson_never_sold_category_in_geo",
        "domain": "awesome_chocolates",
        "category": "anti_join",
        "tags": [
            "chưa từng", "chưa từng bán", "chưa bao giờ", "không bán được", "danh mục", "bars",
            "ấn độ", "india", "thị trường", "nhân viên", "nhân sự", "liệt kê", "anti-join", "not in", "not exists"
        ],
        "question": "Liệt kê những nhân viên kinh doanh chưa từng bán được bất kỳ một hộp sản phẩm nào thuộc danh mục 'Bars' tại thị trường Ấn Độ (India).",
        "question_en": "List salespersons who have never sold any boxes of products belonging to category 'Bars' in the India market.",
        "intent_explanation": "Sử dụng truy vấn phủ định NOT IN hoặc NOT EXISTS để lọc danh sách nhân sự trong bảng people mà mã SPID không xuất hiện trong các giao dịch bảng sales có sản phẩm thuộc Category 'Bars' tại Geo 'India'.",
        "sql_mysql": """SELECT 
    pe.SPID,
    pe.Salesperson,
    pe.Team
FROM people pe
WHERE pe.SPID NOT IN (
    SELECT DISTINCT s.SPID
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE pr.Category = 'Bars' AND g.Geo = 'India'
)
ORDER BY pe.Salesperson ASC;""",
        "sql_sqlite": """SELECT 
    pe.SPID,
    pe.Salesperson,
    pe.Team
FROM people pe
WHERE pe.SPID NOT IN (
    SELECT DISTINCT s.SPID
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE pr.Category = 'Bars' AND g.Geo = 'India'
)
ORDER BY pe.Salesperson ASC;"""
    },
    {
        "id": "choco_salesperson_highest_avg_price_per_box_threshold",
        "domain": "awesome_chocolates",
        "category": "salesperson_avg_price_per_box",
        "tags": [
            "nhân viên", "nhân sự", "salesperson", "đơn giá trung bình", "mỗi hộp", 
            "giá trung bình mỗi hộp", "cao nhất", "500000", "500,000 usd", "ngưỡng doanh số", 
            "avg price per box", "bán ra cao nhất", "hiệu quả"
        ],
        "question": "Nhân viên kinh doanh nào đạt đơn giá trung bình mỗi hộp bán ra cao nhất (chỉ xét những người có tổng doanh số trên 500,000 USD)?",
        "question_en": "Which salesperson achieved the highest average price per box sold (considering only those with total sales over 500,000 USD)?",
        "intent_explanation": "Nhóm theo pe.Salesperson, tính đơn giá trung bình mỗi hộp AvgPricePerBox = ROUND(SUM(s.Amount)/NULLIF(SUM(s.Boxes), 0), 2), lọc điều kiện ngưỡng doanh số HAVING SUM(s.Amount) > 500000, sắp xếp theo AvgPricePerBox giảm dần và LIMIT 1.",
        "sql_mysql": """SELECT 
    pe.Salesperson AS Salesperson,
    ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
GROUP BY pe.Salesperson
HAVING SUM(s.Amount) > 500000
ORDER BY AvgPricePerBox DESC
LIMIT 1;""",
        "sql_sqlite": """SELECT 
    pe.Salesperson AS Salesperson,
    ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
GROUP BY pe.Salesperson
HAVING SUM(s.Amount) > 500000
ORDER BY AvgPricePerBox DESC
LIMIT 1;"""
    },
]
