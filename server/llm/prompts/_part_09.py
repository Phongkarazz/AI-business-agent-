from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s3(*, date_expr=None, dialect=None, is_choco_context=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, is_sqlite=None, k=None, m_expr=None, q_low=None, req_limit=None, schema_context=None, schema_low=None, top_m=None, user_query=None, **_extra):
    if is_sakila_db:
        # Tỷ lệ phần trăm đóng góp của từng tháng vào tổng doanh thu (Monthly revenue percentage contribution)
        if (any(k in q_low for k in ["tỷ lệ", "phần trăm", "đóng góp", "percentage", "contribution", "tỷ trọng", "tỉ trọng", "tỉ lệ", "cơ cấu"])
            and any(k in q_low for k in ["tháng", "month"])
            and any(k in q_low for k in ["doanh thu", "revenue", "sales", "tiền", "amount", "total revenue"])):
            if is_sqlite:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHẦN TRĂM ĐÓNG GÓP DOANH THU THEO THÁNG TRONG CSDL SAKILA):
WITH MonthlyRevenue AS (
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
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Bảng thanh toán doanh thu là `payment` (cột `amount`, `payment_date`), TUYỆT ĐỐI KHÔNG CÓ CỘT `to_date`, KHÔNG DÙNG BẢNG `sales`!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHẦN TRĂM ĐÓNG GÓP DOANH THU THEO THÁNG TRONG CSDL SAKILA):
WITH MonthlyRevenue AS (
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
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Bảng thanh toán doanh thu là `payment` (cột `amount`, `payment_date`), TUYỆT ĐỐI KHÔNG CÓ CỘT `to_date`, KHÔNG DÙNG BẢNG `sales`!)
"""

        # Biến động doanh thu theo tháng / số lượt thuê / xu hướng theo thời gian / tổng giá trị
        if (
            (any(k in q_low for k in ["theo tháng", "từng tháng", "hàng tháng", "qua các tháng", "biến động", "xu hướng", "monthly", "theo thời gian", "qua thời gian", "thời gian", "diễn biến"])
             and any(k in q_low for k in ["doanh thu", "doanh số", "thuê", "rentals", "payment", "tiền", "revenue", "giá trị", "tổng giá trị", "total value", "amount", "giao dịch", "chi tiêu", "thanh toán"]))
            or any(k in q_low for k in ["xu hướng tổng giá trị", "xu hướng giá trị", "tổng giá trị theo thời gian", "giá trị theo thời gian"])
        ):
            if is_sqlite:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU & SỐ LƯỢT THUÊ THEO THÁNG TRONG CSDL SAKILA):
SELECT 
    strftime('%Y-%m', p.payment_date) AS Month,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.rental_id) AS TotalRentals
FROM payment p
GROUP BY strftime('%Y-%m', p.payment_date)
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Bảng thanh toán doanh thu là `payment` (cột `amount`, `payment_date`, `rental_id`), TUYỆT ĐỐI KHÔNG DÙNG BẢNG `sales` hay cột `SaleDate` vì CSDL Sakila không có bảng `sales`!)
"""
            else:
                return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU & SỐ LƯỢT THUÊ THEO THÁNG TRONG CSDL SAKILA):
SELECT 
    DATE_FORMAT(p.payment_date, '%Y-%m') AS Month,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.rental_id) AS TotalRentals
FROM payment p
GROUP BY DATE_FORMAT(p.payment_date, '%Y-%m')
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Bảng thanh toán doanh thu là `payment` (cột `amount`, `payment_date`, `rental_id`), TUYỆT ĐỐI KHÔNG DÙNG BẢNG `sales` hay cột `SaleDate` vì CSDL Sakila không có bảng `sales`!)
"""
        elif any(k in q_low for k in ["thể loại", "category", "categories"]) and any(k in q_low for k in ["doanh thu", "cao nhất", "phổ biến", "top"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP THỂ LOẠI PHIM DOANH THU CAO NHẤT TRONG SAKILA):
SELECT 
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
LIMIT {req_limit};
"""
        elif any(k in q_low for k in ["phim", "film", "bộ phim", "tựa đề", "tên phim", "movie"]) and any(k in q_low for k in ["doanh thu", "cao nhất", "nhiều nhất", "top", "thuê nhiều", "tiền"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP BỘ PHIM CÓ DOANH THU CAO NHẤT TRONG SAKILA):
SELECT 
    f.title AS FilmTitle,
    SUM(p.amount) AS TotalRevenue,
    COUNT(r.rental_id) AS RentalCount
FROM film f
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY f.film_id, f.title
ORDER BY TotalRevenue DESC
LIMIT {req_limit};
"""
        elif any(k in q_low for k in ["diễn viên", "actor", "actors"]) and any(k in q_low for k in ["nhiều phim", "tham gia", "đóng nhiều", "top"]):
            name_concat = "a.first_name || ' ' || a.last_name" if is_sqlite else "CONCAT(a.first_name, ' ', a.last_name)"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP DIỄN VIÊN THAM GIA NHIỀU PHIM NHẤT TRONG SAKILA):
SELECT 
    a.actor_id,
    {name_concat} AS ActorName,
    COUNT(fa.film_id) AS TotalFilms
FROM actor a
JOIN film_actor fa ON a.actor_id = fa.actor_id
GROUP BY a.actor_id, ActorName
ORDER BY TotalFilms DESC
LIMIT {req_limit};
"""
        elif any(k in q_low for k in ["khách hàng", "customer", "customers"]) and any(k in q_low for k in ["chi tiêu", "nhiều tiền", "doanh thu", "top"]):
            name_concat = "cu.first_name || ' ' || cu.last_name" if is_sqlite else "CONCAT(cu.first_name, ' ', cu.last_name)"
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP KHÁCH HÀNG CHI TIÊU CAO NHẤT TRONG SAKILA):
SELECT 
    cu.customer_id,
    {name_concat} AS CustomerName,
    SUM(p.amount) AS TotalSpent
FROM customer cu
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY cu.customer_id, CustomerName
ORDER BY TotalSpent DESC
LIMIT {req_limit};
"""
        elif any(k in q_low for k in ["so sánh", "chi nhánh", "cửa hàng", "store"]) and any(k in q_low for k in ["doanh thu", "giao dịch"]):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH CÁC CHI NHÁNH CỬA HÀNG TRONG SAKILA):
SELECT 
    st.store_id AS StoreID,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.payment_id) AS TotalTransactions
FROM store st
JOIN staff s ON st.store_id = s.store_id
JOIN payment p ON s.staff_id = p.staff_id
GROUP BY st.store_id
ORDER BY st.store_id ASC;
"""
        # Tỷ lệ phần trăm đóng góp của từng City vào tổng thanh toán / doanh thu trong Sakila
        elif any(k in q_low for k in ["thành phố", "city"]) and any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "percentage", "contribution", "đóng góp", "tỷ trọng", "tỉ trọng", "cơ cấu"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHẦN TRĂM ĐÓNG GÓP THEO THÀNH PHỐ TRONG CSDL SAKILA):
WITH CityRevenue AS (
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
    TotalAmount,
    TotalPayments,
    ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2) AS ContributionPercentage
FROM CityRevenue
ORDER BY TotalAmount DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC CHO SAKILA:
1. Dùng CTE `CityRevenue` tính `TotalAmount` và `TotalPayments` cho từng City.
2. Cột Tỷ lệ đóng góp: `ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2) AS ContributionPercentage`.
3. BẮT BUỘC sắp xếp theo `TotalAmount DESC` hoặc `ContributionPercentage DESC` để City có đóng góp cao nhất đứng đầu!)
"""
        # So sánh số tiền / doanh thu trung bình giữa các thành phố trong Sakila
        elif any(k in q_low for k in ["thành phố", "city"]) and any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH SỐ TIỀN TRUNG BÌNH GIỮA CÁC THÀNH PHỐ TRONG CSDL SAKILA):
SELECT 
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
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC CHO SAKILA:
1. Thành phố là bảng `city` (ct.city_id, ct.city).
2. Nối tới khách hàng thanh toán qua: `city ct JOIN address addr ON ct.city_id = addr.city_id JOIN customer cu ON addr.address_id = cu.address_id JOIN payment p ON cu.customer_id = p.customer_id`.
3. Số tiền trung bình: `ROUND(AVG(p.amount), 2) AS AvgAmount`.)
"""
        # Top thành phố theo tổng thanh toán / doanh số
        elif any(k in q_low for k in ["thành phố", "city"]) and any(k in q_low for k in ["tổng", "doanh thu", "doanh số", "thanh toán", "payment", "tiền", "số tiền", "cao nhất", "nhiều nhất", "lớn nhất", "top", "so sánh"]):
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP THÀNH PHỐ CÓ TỔNG THANH TOÁN / DOANH THU CAO NHẤT TRONG SAKILA):
SELECT 
    ct.city AS City,
    COUNT(DISTINCT p.payment_id) AS TotalPayments,
    ROUND(SUM(p.amount), 2) AS TotalAmount,
    ROUND(AVG(p.amount), 2) AS AvgAmount
FROM city ct
JOIN address addr ON ct.city_id = addr.city_id
JOIN customer cu ON addr.address_id = cu.address_id
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY ct.city_id, ct.city
ORDER BY TotalAmount DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC: Khi hỏi về tổng thanh toán / doanh số, BẮT BUỘC `ORDER BY TotalAmount DESC`!)
"""


    if is_employees_db:
        # Mức lương trung bình của nhân viên theo từng phòng ban
        if (any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "từng phòng", "department", "departments", "dept"])
            and any(k in q_low for k in ["lương trung bình", "mức lương", "lương bình quân", "lương tb", "avg salary", "average salary"])
            and not any(k in q_low for k in [
                "nam", "nữ", "gender", "giới tính", "quản lý", "trưởng phòng", "manager", "chức danh", "title",
                "thâm niên", "tenure", "vượt trên", "trên trung bình công ty", "above average",
                "trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", ">", "<", ">=", "<=",
                "tăng lương", "raise", "chênh lệch", "gap", "biến động", "growth", "tăng trưởng", "chiếm", "share",
                "tỷ lệ", "tỉ lệ", "tỷ trọng", "tỉ trọng", "quy mô", "headcount", "nhiều nhất", "ít nhất", "top"
            ])):
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (MỨC LƯƠNG TRUNG BÌNH CỦA NHÂN VIÊN THEO TỪNG PHÒNG BAN TRONG EMPLOYEES):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_no, d.dept_name
ORDER BY AvgSalary DESC;
(CẢNH BÁO BẮT BUỘC CHO CSDL EMPLOYEES:
1. Khi tính lương hiện tại của nhân sự phòng ban, BẮT BUỘC lọc `de.to_date = '9999-01-01'` và `s.to_date = '9999-01-01'`!
2. Bảng `departments` chỉ có 2 cột: `dept_no`, `dept_name` (TUYỆT ĐỐI KHÔNG CÓ cột to_date).
3. Bảng `salaries` và `employees` KHÔNG CÓ cột dept_no, BẮT BUỘC JOIN qua `dept_emp de`!
4. Đây là câu lệnh SELECT chuẩn, TUYỆT ĐỐI KHÔNG dùng CTE/subquery phức tạp gây lỗi cú pháp ngoặc đơn!).
"""
    return _sp_compute_targeted_hint_raw_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_compute_targeted_hint_raw_s4(*, date_expr=None, dialect=None, is_choco_context=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, is_sqlite=None, k=None, m_expr=None, q_low=None, req_limit=None, schema_context=None, schema_low=None, top_m=None, user_query=None, **_extra):
    if is_choco_context or (not is_employees_db and not is_sakila_db and not is_northwind_db):
        # 0.0000 Dominant Market (> X% Global Revenue) & Best-Selling Product (Thị trường chiếm trên X% doanh số toàn cầu & Sản phẩm bán chạy nhất)
        # Ví dụ: "Thị trường nào đang chiếm trên 30% tổng doanh số toàn cầu của công ty và sản phẩm bán chạy nhất tại thị trường đó là gì?"
        _vx_rf, _vx_rv = _sp_sp_compute_targeted_hint_raw_s4_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
        if _vx_rf:
            return _vx_rv
        (k,) = _vx_rv
    return _sp_compute_targeted_hint_raw_s5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

