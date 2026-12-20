"""Few-shot SQL examples (part_05)."""

EXAMPLES = [
    {
        "id": "choco_product_quarterly_sales_threshold_consistency",
        "domain": "awesome_chocolates",
        "category": "quarterly_consistency",
        "tags": [
            "doanh số trên 50,000", "trên 50000", "tất cả các quý", "luôn đạt doanh số", "sản phẩm",
            "mỗi quý", "ổn định", "nhất quán", "quarterly sales threshold", "năm 2022", "năm 2021"
        ],
        "question": "Tìm các sản phẩm luôn đạt doanh số trên 50,000 USD trong tất cả các quý của năm 2022.",
        "question_en": "Find products that consistently achieved sales over 50,000 USD in all quarters of 2022.",
        "intent_explanation": "Pivot doanh thu từng quý (Q1, Q2, Q3, Q4) của mỗi sản phẩm trong năm 2022, lọc các sản phẩm luôn vượt ngưỡng $50,000 ở tất cả các quý có phát sinh dữ liệu trong năm.",
        "sql_mysql": """WITH ProductQuarterlySales AS (
    SELECT 
        p.PID,
        p.Product,
        p.Category,
        SUM(CASE WHEN QUARTER(s.SaleDate) = 1 THEN s.Amount ELSE 0 END) AS Q1_Revenue,
        SUM(CASE WHEN QUARTER(s.SaleDate) = 2 THEN s.Amount ELSE 0 END) AS Q2_Revenue,
        SUM(CASE WHEN QUARTER(s.SaleDate) = 3 THEN s.Amount ELSE 0 END) AS Q3_Revenue,
        SUM(CASE WHEN QUARTER(s.SaleDate) = 4 THEN s.Amount ELSE 0 END) AS Q4_Revenue,
        SUM(s.Amount) AS TotalAnnualRevenue
    FROM products p
    JOIN sales s ON p.PID = s.PID
    WHERE YEAR(s.SaleDate) = 2022
    GROUP BY p.PID, p.Product, p.Category
)
SELECT 
    Product,
    Category,
    Q1_Revenue,
    Q2_Revenue,
    Q3_Revenue,
    Q4_Revenue,
    TotalAnnualRevenue
FROM ProductQuarterlySales
WHERE Q1_Revenue > 50000
  AND (Q2_Revenue > 50000 OR (SELECT COUNT(DISTINCT QUARTER(SaleDate)) FROM sales WHERE YEAR(SaleDate) = 2022) < 2)
  AND (Q3_Revenue > 50000 OR (SELECT COUNT(DISTINCT QUARTER(SaleDate)) FROM sales WHERE YEAR(SaleDate) = 2022) < 3)
  AND (Q4_Revenue > 50000 OR (SELECT COUNT(DISTINCT QUARTER(SaleDate)) FROM sales WHERE YEAR(SaleDate) = 2022) < 4)
ORDER BY TotalAnnualRevenue DESC;""",
        "sql_sqlite": """WITH ProductQuarterlySales AS (
    SELECT 
        p.PID,
        p.Product,
        p.Category,
        SUM(CASE WHEN ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 1 THEN s.Amount ELSE 0 END) AS Q1_Revenue,
        SUM(CASE WHEN ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 2 THEN s.Amount ELSE 0 END) AS Q2_Revenue,
        SUM(CASE WHEN ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 3 THEN s.Amount ELSE 0 END) AS Q3_Revenue,
        SUM(CASE WHEN ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = 4 THEN s.Amount ELSE 0 END) AS Q4_Revenue,
        SUM(s.Amount) AS TotalAnnualRevenue
    FROM products p
    JOIN sales s ON p.PID = s.PID
    WHERE strftime('%Y', s.SaleDate) = '2022'
    GROUP BY p.PID, p.Product, p.Category
)
SELECT 
    Product,
    Category,
    Q1_Revenue,
    Q2_Revenue,
    Q3_Revenue,
    Q4_Revenue,
    TotalAnnualRevenue
FROM ProductQuarterlySales
WHERE Q1_Revenue > 50000
  AND (Q2_Revenue > 50000 OR (SELECT COUNT(DISTINCT ((CAST(strftime('%m', SaleDate) AS INTEGER) + 2) / 3)) FROM sales WHERE strftime('%Y', SaleDate) = '2022') < 2)
  AND (Q3_Revenue > 50000 OR (SELECT COUNT(DISTINCT ((CAST(strftime('%m', SaleDate) AS INTEGER) + 2) / 3)) FROM sales WHERE strftime('%Y', SaleDate) = '2022') < 3)
  AND (Q4_Revenue > 50000 OR (SELECT COUNT(DISTINCT ((CAST(strftime('%m', SaleDate) AS INTEGER) + 2) / 3)) FROM sales WHERE strftime('%Y', SaleDate) = '2022') < 4)
ORDER BY TotalAnnualRevenue DESC;"""
    },
    {
        "id": "choco_product_margin_pnl",
        "domain": "awesome_chocolates",
        "category": "margin_pnl",
        "tags": ["tỷ suất lợi nhuận", "biên lợi nhuận", "margin", "lợi nhuận", "giá vốn", "cogs", "chi phí", "pnl", "tỉ suất"],
        "question": "Tính tỷ suất lợi nhuận và doanh thu, giá vốn của từng sản phẩm",
        "question_en": "Calculate profit margin %, revenue, and total cost (COGS) for each product",
        "intent_explanation": "Doanh thu = SUM(Amount), Chi phí giá vốn = SUM(Boxes * Cost_per_box), Lợi nhuận = Doanh thu - Chi phí, Margin % = (Lợi nhuận / Doanh thu) * 100.",
        "sql_mysql": """SELECT 
    p.Product,
    SUM(s.Amount) AS TotalRevenue,
    ROUND(SUM(s.Boxes * p.Cost_per_box), 2) AS TotalCost,
    ROUND(SUM(s.Amount) - SUM(s.Boxes * p.Cost_per_box), 2) AS TotalProfit,
    ROUND(((SUM(s.Amount) - SUM(s.Boxes * p.Cost_per_box)) / SUM(s.Amount)) * 100, 2) AS ProfitMarginPct
FROM products p
JOIN sales s ON p.PID = s.PID
GROUP BY p.PID, p.Product
ORDER BY ProfitMarginPct DESC;""",
        "sql_sqlite": """SELECT 
    p.Product,
    SUM(s.Amount) AS TotalRevenue,
    ROUND(SUM(s.Boxes * p.Cost_per_box), 2) AS TotalCost,
    ROUND(SUM(s.Amount) - SUM(s.Boxes * p.Cost_per_box), 2) AS TotalProfit,
    ROUND(((SUM(s.Amount) - SUM(s.Boxes * p.Cost_per_box)) / SUM(s.Amount)) * 100, 2) AS ProfitMarginPct
FROM products p
JOIN sales s ON p.PID = s.PID
GROUP BY p.PID, p.Product
ORDER BY ProfitMarginPct DESC;"""
    },
    {
        "id": "choco_team_revenue_boxes",
        "domain": "awesome_chocolates",
        "category": "team_comparison",
        "tags": ["team", "đội ngũ", "nhóm", "giữa các nhóm", "so sánh", "doanh số", "số lượng hộp", "avg price", "hộp bán ra", "team kinh doanh"],
        "question": "So sánh tổng doanh số và số lượng hộp bán ra giữa các Team kinh doanh",
        "question_en": "Compare total sales revenue and boxes sold across business teams",
        "intent_explanation": "Nhóm theo Team của bảng people, tính SUM(Amount), SUM(Boxes) và đơn giá bình quân SUM(Amount)/SUM(Boxes).",
        "sql_mysql": """SELECT 
    p.Team AS `Đội Ngũ`,
    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
    SUM(s.Boxes) AS `Tổng Số Hộp Bán Ra`,
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS `Avg Price Per Box`
FROM people p
JOIN sales s ON p.SPID = s.SPID
WHERE p.Team IS NOT NULL AND p.Team != ''
GROUP BY p.Team
ORDER BY `Tổng Doanh Thu ($)` DESC;""",
        "sql_sqlite": """SELECT 
    p.Team AS "Đội Ngũ",
    SUM(s.Amount) AS "Tổng Doanh Thu ($)",
    SUM(s.Boxes) AS "Tổng Số Hộp Bán Ra",
    ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS "Avg Price Per Box"
FROM people p
JOIN sales s ON p.SPID = s.SPID
WHERE p.Team IS NOT NULL AND p.Team != ''
GROUP BY p.Team
ORDER BY "Tổng Doanh Thu ($)" DESC;"""
    },
    {
        "id": "choco_team_disparity_spread",
        "domain": "awesome_chocolates",
        "category": "team_comparison",
        "tags": ["nhóm cao nhất", "nhóm thấp nhất", "chênh lệch", "sự chênh lệch", "giữa nhóm", "giữa các nhóm", "team", "đội ngũ", "nhóm bán hàng", "so sánh nhóm"],
        "question": "Phân tích sự chênh lệch số tiền giữa nhóm cao nhất và nhóm thấp nhất",
        "question_en": "Analyze the sales amount disparity between the highest and lowest business teams",
        "intent_explanation": "Nhóm theo Team của bảng people (loại bỏ Team rỗng), tính tổng doanh số SUM(Amount), tổng số hộp SUM(Boxes), số đơn hàng COUNT(PID) và giá trị đơn hàng trung bình AVG(Amount), sắp xếp theo TotalSales DESC để đối chiếu khoảng cách chênh lệch giữa nhóm dẫn đầu và nhóm thấp nhất.",
        "sql_mysql": """SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    COUNT(s.PID) AS TotalOrders,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY TotalSales DESC;""",
        "sql_sqlite": """SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold,
    COUNT(s.PID) AS TotalOrders,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY TotalSales DESC;"""
    },
    {
        "id": "choco_team_headcount",
        "domain": "awesome_chocolates",
        "category": "headcount",
        "tags": ["nhân viên", "nhân sự", "phân bổ", "team", "số lượng nhân viên", "đội ngũ", "headcount"],
        "question": "Số lượng nhân viên bán hàng phân bổ theo từng Team kinh doanh",
        "question_en": "Salesperson headcount distribution across business teams",
        "intent_explanation": "Đếm COUNT(DISTINCT SPID) nhóm theo Team.",
        "sql_mysql": """SELECT 
    Team,
    COUNT(DISTINCT SPID) AS SalespersonCount
FROM people
WHERE Team IS NOT NULL AND Team != ''
GROUP BY Team
ORDER BY SalespersonCount DESC;""",
        "sql_sqlite": """SELECT 
    Team,
    COUNT(DISTINCT SPID) AS SalespersonCount
FROM people
WHERE Team IS NOT NULL AND Team != ''
GROUP BY Team
ORDER BY SalespersonCount DESC;"""
    },
    {
        "id": "choco_product_monthly_spread_2021",
        "domain": "awesome_chocolates",
        "category": "monthly_spread_volatility",
        "tags": [
            "thay đổi doanh thu lớn nhất", "biến động doanh thu lớn nhất", "dao động mạnh nhất",
            "biên độ thay đổi", "chênh lệch tháng lớn nhất", "monthly spread", "revenue volatility",
            "sản phẩm", "sản phẩm có sự thay đổi doanh thu lớn nhất"
        ],
        "question": "Sản phẩm có sự thay đổi doanh thu lớn nhất trong các tháng đối với năm 2021",
        "question_en": "Product with the largest monthly revenue change/spread in 2021",
        "intent_explanation": "Tính doanh thu từng tháng cho mỗi sản phẩm bằng CTE MonthlySales, sau đó dùng MAX(MonthlyRevenue) - MIN(MonthlyRevenue) ở CTE MonthlySpread để xác định biên độ thay đổi doanh thu qua các tháng trong năm 2021, sắp xếp theo biên độ thay đổi giảm dần.",
        "sql_mysql": """WITH MonthlySales AS (
    SELECT 
        pr.Product AS Product,
        DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month,
        SUM(s.Amount) AS MonthlyRevenue
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    WHERE YEAR(s.SaleDate) = 2021
    GROUP BY pr.PID, pr.Product, DATE_FORMAT(s.SaleDate, '%Y-%m')
),
MonthlySpread AS (
    SELECT 
        Product,
        MAX(MonthlyRevenue) AS `Tháng Cao Nhất ($)`,
        MIN(MonthlyRevenue) AS `Tháng Thấp Nhất ($)`,
        ROUND(MAX(MonthlyRevenue) - MIN(MonthlyRevenue), 2) AS `Biên Độ Thay Đổi ($)`,
        ROUND(AVG(MonthlyRevenue), 2) AS `Doanh Thu TB/Tháng ($)`,
        ROUND(((MAX(MonthlyRevenue) - MIN(MonthlyRevenue)) / NULLIF(MIN(MonthlyRevenue), 0)) * 100.0, 2) AS `Tỷ Lệ Biến Động (%)`
    FROM MonthlySales
    GROUP BY Product
)
SELECT 
    Product,
    `Biên Độ Thay Đổi ($)`,
    `Tháng Cao Nhất ($)`,
    `Tháng Thấp Nhất ($)`,
    `Doanh Thu TB/Tháng ($)`,
    `Tỷ Lệ Biến Động (%)`
FROM MonthlySpread
ORDER BY `Biên Độ Thay Đổi ($)` DESC;""",
        "sql_sqlite": """WITH MonthlySales AS (
    SELECT 
        pr.Product AS Product,
        strftime('%Y-%m', s.SaleDate) AS Month,
        SUM(s.Amount) AS MonthlyRevenue
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    WHERE strftime('%Y', s.SaleDate) = '2021'
    GROUP BY pr.PID, pr.Product, strftime('%Y-%m', s.SaleDate)
),
MonthlySpread AS (
    SELECT 
        Product,
        MAX(MonthlyRevenue) AS `Tháng Cao Nhất ($)`,
        MIN(MonthlyRevenue) AS `Tháng Thấp Nhất ($)`,
        ROUND(MAX(MonthlyRevenue) - MIN(MonthlyRevenue), 2) AS `Biên Độ Thay Đổi ($)`,
        ROUND(AVG(MonthlyRevenue), 2) AS `Doanh Thu TB/Tháng ($)`,
        ROUND(((MAX(MonthlyRevenue) - MIN(MonthlyRevenue)) / NULLIF(MIN(MonthlyRevenue), 0)) * 100.0, 2) AS `Tỷ Lệ Biến Động (%)`
    FROM MonthlySales
    GROUP BY Product
)
SELECT 
    Product,
    `Biên Độ Thay Đổi ($)`,
    `Tháng Cao Nhất ($)`,
    `Tháng Thấp Nhất ($)`,
    `Doanh Thu TB/Tháng ($)`,
    `Tỷ Lệ Biến Động (%)`
FROM MonthlySpread
ORDER BY `Biên Độ Thay Đổi ($)` DESC;"""
    },
    {
        "id": "choco_product_top5_bottom5_profit_2021",
        "domain": "awesome_chocolates",
        "category": "window_function",
        "tags": ["top 5 cao nhất và 5 thấp nhất", "lợi nhuận cao nhất và thấp nhất", "top and bottom", "cực trị", "lợi nhuận", "profit", "2021"],
        "question": "Top 5 sản phẩm có lợi nhuận cao nhất và 5 sản phẩm có lợi nhuận thấp nhất trong năm 2021",
        "question_en": "Top 5 highest profit products and 5 lowest profit products in 2021",
        "intent_explanation": "Truy vấn kép 2 đầu cực trị (Top 5 Cao Nhất VÀ Bottom 5 Thấp Nhất): dùng CTE BaseStats tính Lợi Nhuận ($) = SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box), sau đó dùng ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` DESC) AS rn_desc và ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` ASC) AS rn_asc để lọc WHERE rn_desc <= 5 OR rn_asc <= 5 (trả về đủ 10 sản phẩm).",
        "sql_mysql": """WITH BaseStats AS (
    SELECT 
        pr.Product AS `Sản Phẩm`,
        pr.Category AS `Danh Mục`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
        ROUND(SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box), 2) AS `Lợi Nhuận ($)`,
        ROUND(((SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box)) * 100.0) / NULLIF(SUM(s.Amount), 0), 2) AS `Tỷ Suất Lợi Nhuận (%)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`,
        COUNT(*) AS `Số Đơn Hàng`
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    WHERE YEAR(s.SaleDate) = 2021
    GROUP BY pr.PID, pr.Product, pr.Category
),
RankedStats AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` DESC, `Tổng Doanh Thu ($)` DESC) AS rn_desc,
        ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` ASC, `Tổng Doanh Thu ($)` ASC) AS rn_asc
    FROM BaseStats
)
SELECT 
    `Sản Phẩm`,
    CASE WHEN rn_desc <= 5 THEN 'Top 5 Cao Nhất' ELSE 'Top 5 Thấp Nhất' END AS `Nhóm Xếp Hạng`,
    `Danh Mục`,
    `Lợi Nhuận ($)`,
    `Tỷ Suất Lợi Nhuận (%)`,
    `Tổng Doanh Thu ($)`,
    `Tổng Chi Phí ($)`,
    `Tổng Số Hộp`,
    `Số Đơn Hàng`
FROM RankedStats
WHERE rn_desc <= 5 OR rn_asc <= 5
ORDER BY `Lợi Nhuận ($)` DESC;""",
        "sql_sqlite": """WITH BaseStats AS (
    SELECT 
        pr.Product AS `Sản Phẩm`,
        pr.Category AS `Danh Mục`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
        ROUND(SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box), 2) AS `Lợi Nhuận ($)`,
        ROUND(((SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box)) * 100.0) / NULLIF(SUM(s.Amount), 0), 2) AS `Tỷ Suất Lợi Nhuận (%)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`,
        COUNT(*) AS `Số Đơn Hàng`
    FROM sales s
    JOIN products pr ON s.PID = pr.PID
    WHERE strftime('%Y', s.SaleDate) = '2021'
    GROUP BY pr.PID, pr.Product, pr.Category
),
RankedStats AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` DESC, `Tổng Doanh Thu ($)` DESC) AS rn_desc,
        ROW_NUMBER() OVER (ORDER BY `Lợi Nhuận ($)` ASC, `Tổng Doanh Thu ($)` ASC) AS rn_asc
    FROM BaseStats
)
SELECT 
    `Sản Phẩm`,
    CASE WHEN rn_desc <= 5 THEN 'Top 5 Cao Nhất' ELSE 'Top 5 Thấp Nhất' END AS `Nhóm Xếp Hạng`,
    `Danh Mục`,
    `Lợi Nhuận ($)`,
    `Tỷ Suất Lợi Nhuận (%)`,
    `Tổng Doanh Thu ($)`,
    `Tổng Chi Phí ($)`,
    `Tổng Số Hộp`,
    `Số Đơn Hàng`
FROM RankedStats
WHERE rn_desc <= 5 OR rn_asc <= 5
ORDER BY `Lợi Nhuận ($)` DESC;"""
    },
]
