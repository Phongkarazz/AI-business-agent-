"""Few-shot SQL examples (part_10)."""

EXAMPLES = [
    {
        "id": "sakila_monthly_revenue_contribution_percentage",
        "domain": "sakila",
        "category": "contribution_percentage",
        "tags": [
            "tỷ lệ", "phần trăm", "đóng góp", "tỷ trọng", "tỉ lệ", "tỉ trọng", "percentage", "contribution",
            "từng tháng", "theo tháng", "month", "doanh thu", "total revenue", "revenue", "payment", "sakila"
        ],
        "question": "Tỷ lệ phần trăm đóng góp của từng Month vào tổng Total Revenue",
        "question_en": "Percentage contribution of each month to total revenue",
        "intent_explanation": "Dùng CTE tính TotalRevenue = SUM(p.amount) theo DATE_FORMAT(p.payment_date, '%Y-%m') từ bảng payment p, sau đó tính ContributionPercentage = ROUND(TotalRevenue * 100.0 / (SELECT SUM(TotalRevenue) FROM MonthlyRevenue), 2).",
        "sql_mysql": """WITH MonthlyRevenue AS (
    SELECT 
        DATE_FORMAT(p.payment_date, '%Y-%m') AS Month,
        SUM(p.amount) AS TotalRevenue
    FROM payment p
    GROUP BY DATE_FORMAT(p.payment_date, '%Y-%m')
)
SELECT 
    Month,
    TotalRevenue,
    ROUND(TotalRevenue * 100.0 / (SELECT SUM(TotalRevenue) FROM MonthlyRevenue), 2) AS ContributionPercentage
FROM MonthlyRevenue
ORDER BY Month ASC;""",
        "sql_sqlite": """WITH MonthlyRevenue AS (
    SELECT 
        strftime('%Y-%m', p.payment_date) AS Month,
        SUM(p.amount) AS TotalRevenue
    FROM payment p
    GROUP BY strftime('%Y-%m', p.payment_date)
)
SELECT 
    Month,
    TotalRevenue,
    ROUND(TotalRevenue * 100.0 / (SELECT SUM(TotalRevenue) FROM MonthlyRevenue), 2) AS ContributionPercentage
FROM MonthlyRevenue
ORDER BY Month ASC;"""
    },
    {
        "id": "sakila_monthly_revenue_and_rentals",
        "domain": "sakila",
        "category": "monthly_trend",
        "tags": [
            "biến động", "doanh thu", "từng tháng", "qua các tháng", "theo tháng",
            "số lượt thuê", "thuê phim", "payment", "rental", "sakila", "xu hướng",
            "tổng giá trị", "giá trị", "theo thời gian", "thời gian", "total value"
        ],
        "question": "Biến động tổng doanh thu theo từng tháng trong năm (kèm số lượt thuê phim)",
        "question_en": "Monthly total revenue and rental count trend over time",
        "intent_explanation": "Truy vấn bảng payment p của Sakila, định dạng tháng bằng DATE_FORMAT(p.payment_date, '%Y-%m') AS Month, tính SUM(p.amount) AS TotalRevenue và COUNT(p.rental_id) AS TotalRentals, nhóm theo Month và sắp xếp tăng dần.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(p.payment_date, '%Y-%m') AS Month,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.rental_id) AS TotalRentals
FROM payment p
GROUP BY DATE_FORMAT(p.payment_date, '%Y-%m')
ORDER BY Month ASC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y-%m', p.payment_date) AS Month,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.rental_id) AS TotalRentals
FROM payment p
GROUP BY strftime('%Y-%m', p.payment_date)
ORDER BY Month ASC;"""
    },
    {
        "id": "sakila_top_categories_by_revenue",
        "domain": "sakila",
        "category": "category_ranking",
        "tags": [
            "thể loại", "thể loại phim", "category", "doanh thu", "cao nhất", "top 5", "sakila"
        ],
        "question": "Top 5 thể loại phim có tổng doanh thu cho thuê cao nhất là những thể loại nào?",
        "question_en": "Top 5 film categories with the highest rental revenue",
        "intent_explanation": "JOIN category c -> film_category fc -> film f -> inventory i -> rental r -> payment p, tính SUM(p.amount) AS TotalRevenue theo từng c.name và lấy Top 5.",
        "sql_mysql": """SELECT 
    c.name AS Category,
    SUM(p.amount) AS TotalRevenue
FROM category c
JOIN film_category fc ON c.category_id = fc.category_id
JOIN film f ON fc.film_id = f.film_id
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY c.name
ORDER BY TotalRevenue DESC
LIMIT 5;""",
        "sql_sqlite": """SELECT 
    c.name AS Category,
    SUM(p.amount) AS TotalRevenue
FROM category c
JOIN film_category fc ON c.category_id = fc.category_id
JOIN film f ON fc.film_id = f.film_id
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY c.name
ORDER BY TotalRevenue DESC
LIMIT 5;"""
    },
    {
        "id": "sakila_top_films_by_revenue",
        "domain": "sakila",
        "category": "film_ranking",
        "tags": [
            "phim", "bộ phim", "film", "tựa đề", "doanh thu", "tổng số tiền", "tiền cao nhất", "top 10", "sakila"
        ],
        "question": "Top 10 bộ phim có doanh thu cao nhất",
        "question_en": "Top 10 films with the highest total revenue",
        "intent_explanation": "JOIN film f -> inventory i -> rental r -> payment p, tính SUM(p.amount) AS TotalRevenue và COUNT(r.rental_id) AS RentalCount theo từng f.title, sắp xếp giảm dần theo doanh thu LIMIT 10.",
        "sql_mysql": """SELECT 
    f.title AS FilmTitle,
    SUM(p.amount) AS TotalRevenue,
    COUNT(r.rental_id) AS RentalCount
FROM film f
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY f.film_id, f.title
ORDER BY TotalRevenue DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    f.title AS FilmTitle,
    SUM(p.amount) AS TotalRevenue,
    COUNT(r.rental_id) AS RentalCount
FROM film f
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY f.film_id, f.title
ORDER BY TotalRevenue DESC
LIMIT 10;"""
    },
    {
        "id": "sakila_top_actors_by_films",
        "domain": "sakila",
        "category": "actor_ranking",
        "tags": [
            "diễn viên", "actor", "tham gia nhiều phim", "đóng nhiều phim nhất", "top 10", "sakila"
        ],
        "question": "Top 10 diễn viên tham gia nhiều bộ phim nhất",
        "question_en": "Top 10 actors who have appeared in the most films",
        "intent_explanation": "JOIN actor a với film_actor fa ON a.actor_id = fa.actor_id, đếm COUNT(fa.film_id) AS TotalFilms, nhóm theo a.actor_id và CONCAT(a.first_name, ' ', a.last_name) AS ActorName, sắp xếp giảm dần LIMIT 10.",
        "sql_mysql": """SELECT 
    a.actor_id,
    CONCAT(a.first_name, ' ', a.last_name) AS ActorName,
    COUNT(fa.film_id) AS TotalFilms
FROM actor a
JOIN film_actor fa ON a.actor_id = fa.actor_id
GROUP BY a.actor_id, ActorName
ORDER BY TotalFilms DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    a.actor_id,
    a.first_name || ' ' || a.last_name AS ActorName,
    COUNT(fa.film_id) AS TotalFilms
FROM actor a
JOIN film_actor fa ON a.actor_id = fa.actor_id
GROUP BY a.actor_id, ActorName
ORDER BY TotalFilms DESC
LIMIT 10;"""
    },
    {
        "id": "sakila_top_customers_by_spent",
        "domain": "sakila",
        "category": "customer_ranking",
        "tags": [
            "khách hàng", "customer", "chi tiêu", "nhiều tiền nhất", "thuê phim", "top 10", "sakila"
        ],
        "question": "Top 10 khách hàng chi tiêu nhiều tiền nhất cho việc thuê phim",
        "question_en": "Top 10 customers who spent the most money on rentals",
        "intent_explanation": "JOIN customer cu với payment p ON cu.customer_id = p.customer_id, tính SUM(p.amount) AS TotalSpent, nhóm theo cu.customer_id và họ tên, sắp xếp giảm dần LIMIT 10.",
        "sql_mysql": """SELECT 
    cu.customer_id,
    CONCAT(cu.first_name, ' ', cu.last_name) AS CustomerName,
    SUM(p.amount) AS TotalSpent
FROM customer cu
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY cu.customer_id, CustomerName
ORDER BY TotalSpent DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    cu.customer_id,
    cu.first_name || ' ' || cu.last_name AS CustomerName,
    SUM(p.amount) AS TotalSpent
FROM customer cu
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY cu.customer_id, CustomerName
ORDER BY TotalSpent DESC
LIMIT 10;"""
    },
    {
        "id": "sakila_store_comparison",
        "domain": "sakila",
        "category": "store_comparison",
        "tags": [
            "so sánh", "chi nhánh", "cửa hàng", "store", "doanh thu", "giao dịch", "sakila"
        ],
        "question": "So sánh tổng doanh thu và số lượng giao dịch giữa 2 chi nhánh cửa hàng",
        "question_en": "Compare total revenue and transaction counts between the two stores",
        "intent_explanation": "JOIN store st với staff s ON st.store_id = s.store_id và payment p ON s.staff_id = p.staff_id, tính SUM(p.amount) AS TotalRevenue và COUNT(p.payment_id) AS TotalTransactions theo st.store_id.",
        "sql_mysql": """SELECT 
    st.store_id AS StoreID,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.payment_id) AS TotalTransactions
FROM store st
JOIN staff s ON st.store_id = s.store_id
JOIN payment p ON s.staff_id = p.staff_id
GROUP BY st.store_id
ORDER BY st.store_id ASC;""",
        "sql_sqlite": """SELECT 
    st.store_id AS StoreID,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.payment_id) AS TotalTransactions
FROM store st
JOIN staff s ON st.store_id = s.store_id
JOIN payment p ON s.staff_id = p.staff_id
GROUP BY st.store_id
ORDER BY st.store_id ASC;"""
    },
    {
        "id": "sakila_city_amount_comparison",
        "domain": "sakila",
        "category": "city_comparison",
        "tags": [
            "so sánh", "số tiền", "tiền", "trung bình", "thành phố", "city", "giữa các thành phố", "sakila"
        ],
        "question": "So sánh số tiền trung bình giữa các thành phố",
        "question_en": "Compare average payment amount across cities",
        "intent_explanation": "Trong CSDL Sakila, thành phố là bảng city, liên kết qua address -> customer -> payment. Nhóm theo city và tính TotalPayments, TotalAmount, AvgAmount, sắp xếp theo AvgAmount giảm dần LIMIT 10.",
        "sql_mysql": """SELECT 
    ct.city AS City,
    COUNT(DISTINCT p.payment_id) AS TotalPayments,
    ROUND(SUM(p.amount), 2) AS TotalAmount,
    ROUND(AVG(p.amount), 2) AS AvgAmount
FROM city ct
JOIN address addr ON ct.city_id = addr.city_id
JOIN customer cu ON addr.address_id = cu.address_id
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY ct.city_id, ct.city
ORDER BY AvgAmount DESC
LIMIT 10;""",
        "sql_sqlite": """SELECT 
    ct.city AS City,
    COUNT(DISTINCT p.payment_id) AS TotalPayments,
    ROUND(SUM(p.amount), 2) AS TotalAmount,
    ROUND(AVG(p.amount), 2) AS AvgAmount
FROM city ct
JOIN address addr ON ct.city_id = addr.city_id
JOIN customer cu ON addr.address_id = cu.address_id
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY ct.city_id, ct.city
ORDER BY AvgAmount DESC
LIMIT 10;"""
    },
    {
        "id": "sakila_city_contribution_percentage",
        "domain": "sakila",
        "category": "percentage_contribution",
        "tags": [
            "thành phố", "city", "tỷ lệ", "tỉ lệ", "phần trăm", "đóng góp", "tỷ trọng", "tỉ trọng",
            "thanh toán", "payment", "doanh thu", "cao nhất", "nào có", "sakila"
        ],
        "question": "City nào có tỷ lệ phần trăm đóng góp cao nhất vào tổng thanh toán?",
        "question_en": "Which city has the highest percentage contribution to total payments?",
        "intent_explanation": "Trong CSDL Sakila, liên kết city -> address -> customer -> payment. Dùng CTE CityRevenue để tính TotalAmount và TotalPayments cho từng City, sau đó tính ContributionPercentage = ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2). Sắp xếp theo TotalAmount DESC hoặc ContributionPercentage DESC để lấy Top thành phố đóng góp nhiều nhất.",
        "sql_mysql": """WITH CityRevenue AS (
    SELECT 
        ct.city_id,
        ct.city AS City,
        COUNT(DISTINCT p.payment_id) AS TotalPayments,
        ROUND(SUM(p.amount), 2) AS TotalAmount
    FROM city ct
    JOIN address addr ON ct.city_id = addr.city_id
    JOIN customer cu ON addr.address_id = cu.address_id
    JOIN payment p ON cu.customer_id = p.customer_id
    GROUP BY ct.city_id, ct.city
)
SELECT 
    City,
    TotalPayments,
    TotalAmount,
    ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2) AS ContributionPercentage
FROM CityRevenue
ORDER BY TotalAmount DESC
LIMIT 10;""",
        "sql_sqlite": """WITH CityRevenue AS (
    SELECT 
        ct.city_id,
        ct.city AS City,
        COUNT(DISTINCT p.payment_id) AS TotalPayments,
        ROUND(SUM(p.amount), 2) AS TotalAmount
    FROM city ct
    JOIN address addr ON ct.city_id = addr.city_id
    JOIN customer cu ON addr.address_id = cu.address_id
    JOIN payment p ON cu.customer_id = p.customer_id
    GROUP BY ct.city_id, ct.city
)
SELECT 
    City,
    TotalPayments,
    TotalAmount,
    ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2) AS ContributionPercentage
FROM CityRevenue
ORDER BY TotalAmount DESC
LIMIT 10;"""
    },
    {
        "id": "generic_monthly_trend",
        "domain": "generic",
        "category": "monthly_trend",
        "tags": [
            "tháng", "từng tháng", "qua các tháng", "xu hướng", "biến động", "doanh thu", "số lượng"
        ],
        "question": "Biến động tổng doanh thu hoặc số lượng giao dịch theo từng tháng trong năm",
        "question_en": "Monthly total revenue and transaction volume trend over time",
        "intent_explanation": "Định dạng tháng (DATE_FORMAT hoặc strftime '%Y-%m') làm trục thời gian liên tục, tính tổng số tiền SUM(amount) và đếm số lượng COUNT(id), nhóm theo Month và sắp xếp tăng dần.",
        "sql_mysql": """SELECT 
    DATE_FORMAT(t.transaction_date, '%Y-%m') AS Month,
    SUM(t.amount) AS TotalRevenue,
    COUNT(t.id) AS TotalCount
FROM transactions t
GROUP BY DATE_FORMAT(t.transaction_date, '%Y-%m')
ORDER BY Month ASC;""",
        "sql_sqlite": """SELECT 
    strftime('%Y-%m', t.transaction_date) AS Month,
    SUM(t.amount) AS TotalRevenue,
    COUNT(t.id) AS TotalCount
FROM transactions t
GROUP BY strftime('%Y-%m', t.transaction_date)
ORDER BY Month ASC;"""
    },
]
