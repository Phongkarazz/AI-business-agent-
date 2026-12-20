from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_get_db_specific_rules_s2_b2(**_extra):
    return """   - QUY TẮC CSDL AWESOME CHOCOLATES:
 + Bảng `products` (Bí danh bắt buộc: `pr`):
   * Cột: `PID` (Khóa chính), `Product` (Tên sản phẩm: 'Mint Chip Choco', 'Milk Bars'...), `Category`, `Size`, `Cost_per_box`.
  + Bảng `people` (Bí danh bắt buộc: `pe`):
    * Cột: `SPID` (Khóa chính), `Salesperson` (Tên nhân viên: 'Ches Bonnell', 'Van Tuxwell'...), `Team` ('Yummies', 'Jucies', 'Delish'..., riêng 'Ches Bonnell' có Team = '' tức Chưa phân loại / Chưa phân đội), `Location`.
  + Bảng `geo` (Bí danh bắt buộc: `g`):
    * Cột: `GeoID` (Khóa chính), `Geo` (Tên quốc gia/thị trường: 'Australia', 'India', 'USA', 'Canada', 'UK', 'New Zealand'), `Region` (Khu vực địa lý lớn: 'APAC', 'Europe', 'Americas').
  + Bảng `sales` (Bí danh bắt buộc: `s`):
    * Cột: `SPID` (liên kết pe.SPID), `PID` (liên kết pr.PID), `GeoID` (liên kết g.GeoID), `SaleDate` (Ngày bán), `Amount` (Doanh số), `Boxes`, `Customers`.
  + Bảng `crm_tickets` (nếu có trong Schema, bí danh `t`):
    * `TicketID`, `CustomerID`, `CustomerType` ('Returned', 'New'), `Channel`, `Type`, `Status` ('Solved', 'Responded', 'Open', 'Created'), `CreatedAt`, `FirstReplyMinutes` (FLOAT phút — dùng `AVG(t.FirstReplyMinutes)`), `FullResolveHours` (FLOAT giờ — dùng `AVG(t.FullResolveHours)`), `SPID`, `GeoID`.
  + QUY TẮC BÍ DANH & TÍNH CHỈ SỐ CỐT LÕI:
    * Luôn dùng: `pe` cho people, `pr` cho products, `s` cho sales, `g` cho geo.
    * Doanh thu trung bình trên mỗi hộp (Revenue per Box): BẮT BUỘC dùng `ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox` (TUYỆT ĐỐI KHÔNG dùng `AVG(s.Amount)` vì đó là TB mỗi giao dịch!).
    * Khi hỏi ĐỒNG THỜI số lượng nhân viên VÀ doanh thu/số hộp theo `Team`: JOIN `people pe` với `sales s ON pe.SPID = s.SPID`, chọn `pe.Team`, `COUNT(DISTINCT pe.SPID) AS EmployeeCount`, `SUM(s.Amount) AS TotalSales`, `SUM(s.Boxes) AS TotalBoxes`, lọc `pe.Team != '' AND pe.Team IS NOT NULL`, `GROUP BY pe.Team`.
    * Khi phân tích theo `Category`/`Size` (`products pr`) VÀ `Region`/`Geo` (`geo g`): BẮT BUỘC JOIN `sales s` với `products pr ON s.PID = pr.PID` và `geo g ON s.GeoID = g.GeoID`, lọc `WHERE g.Region IN (...)` nếu được yêu cầu và `GROUP BY pr.Category, g.Region` (hoặc `pr.Size`). TUYỆT ĐỐI KHÔNG gộp toàn bộ bảng `products` bằng `SUM(pr.Cost_per_box)` thay cho doanh thu `SUM(s.Amount)`!
   + MẪU CHUẨN NHÂN VIÊN CHƯA ĐƯỢC PHÂN LOẠI / CHƯA PHÂN ĐỘI / KHÔNG THUỘC TEAM NÀO / CHES BONNELL:
     * Khi hỏi 'nhân viên nào chưa được phân loại', 'nhân viên chưa phân đội', 'ai chưa có team', 'nhân sự không thuộc team nào', 'Ches Bonnell thuộc team nào':
       SELECT 
           pe.SPID,
           pe.Salesperson,
           COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ`,
           pe.Location AS `Khu Vực`
       FROM people pe
       WHERE pe.Team = '' OR pe.Team IS NULL;
     * Nếu hỏi doanh số / số hộp của nhân viên chưa phân đội / chưa phân loại:
       SELECT 
           pe.Salesperson,
           COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ`,
           pe.Location,
           SUM(s.Amount) AS TotalSales,
           SUM(s.Boxes) AS TotalBoxes
       FROM people pe
       JOIN sales s ON pe.SPID = s.SPID
       WHERE pe.Team = '' OR pe.Team IS NULL
       GROUP BY pe.SPID, pe.Salesperson, pe.Team, pe.Location
       ORDER BY TotalSales DESC;
   + MẪU CHUẨN SỐ LƯỢNG NHÂN VIÊN BÁN HÀNG / HEADCOUNT THEO TEAM HOẶC LOCATION:
     * Khi hỏi 'Số lượng nhân viên bán hàng', 'nhân sự', 'headcount', 'quy mô nhân sự', 'đếm nhân viên' theo từng Đội ngũ (Team) hoặc Khu vực (Location):
       TUYỆT ĐỐI KHÔNG TRUY VẤN BẢNG sales! TUYỆT ĐỐI KHÔNG TÍNH SUM(Boxes) hay SUM(Amount)!
       BẮT BUỘC TRUY VẤN TRỰC TIẾP TỪ BẢNG people BẰNG HÀM COUNT(DISTINCT pe.SPID):
       SELECT 
           pe.Team AS `Đội Ngũ`,
           COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`,
           ROUND(COUNT(DISTINCT pe.SPID) * 100.0 / (SELECT COUNT(*) FROM people WHERE Team != '' AND Team IS NOT NULL), 2) AS `Tỷ Lệ (%)`
       FROM people pe
       WHERE pe.Team != '' AND pe.Team IS NOT NULL
       GROUP BY pe.Team
       ORDER BY `Số Lượng Nhân Viên` DESC;
  + MẪU CHUẨN PHÂN TÍCH CHÊNH LỆCH SỐ TIỀN / DOANH SỐ GIỮA CÁC NHÓM (TEAM) HOẶC GIỮA NHÓM CAO NHẤT VÀ THẤP NHẤT:
    * Khi hỏi 'Phân tích sự chênh lệch số tiền giữa nhóm cao nhất và nhóm thấp nhất', 'sự chênh lệch giữa các nhóm', 'so sánh các nhóm kinh doanh', 'khoảng cách giữa các team':
      TỪ 'NHÓM' / 'ĐỘI NGŨ' / 'TEAM' LÀ CỘT `pe.Team` (BẢNG `people`), TUYỆT ĐỐI KHÔNG TRUY VẤN BẢNG `geo` HAY CỘT `g.Geo` (QUỐC GIA/THỊ TRƯỜNG)!
      SELECT 
          pe.Team AS Team,
          SUM(s.Amount) AS TotalSales,
          SUM(s.Boxes) AS TotalBoxesSold,
          COUNT(s.PID) AS TotalOrders,
          ROUND(AVG(s.Amount), 2) AS AvgOrderValue
      FROM sales s
      JOIN people pe ON s.SPID = pe.SPID
      WHERE pe.Team != '' AND pe.Team IS NOT NULL
      GROUP BY pe.Team
      ORDER BY TotalSales DESC;
  + MẪU CHUẨN TỐC ĐỘ TĂNG TRƯỞNG DOANH SỐ TỪNG QUÝ (Q1 ĐẾN Q4) CỦA TỪNG TEAM / ĐỘI NGŨ (QOQ GROWTH RATE):
    * Khi hỏi 'tốc độ tăng trưởng doanh số của từng team qua từng quý', 'tăng trưởng doanh số từng quý năm 2021 của các team', 'doanh số từng team từ Quý 1 đến Quý 4':
      BẮT BUỘC dùng CTE tính doanh thu từng quý theo Team (`GROUP BY pe.Team, Quarter`), sau đó dùng LAG() OVER (PARTITION BY pe.Team ORDER BY Quarter ASC) để tính Tốc Độ Tăng Trưởng (%):
      WITH QuarterlyTeamSales AS (
          SELECT 
              pe.Team AS `Đội Ngũ`,
              CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate)) AS `Quý`,
              SUM(s.Amount) AS `Doanh Thu ($)`
          FROM sales s
          JOIN people pe ON s.SPID = pe.SPID
          WHERE pe.Team != '' AND pe.Team IS NOT NULL AND YEAR(s.SaleDate) = 2021
          GROUP BY pe.Team, `Quý`
      )
      SELECT 
          `Đội Ngũ`,
          `Quý`,
          `Doanh Thu ($)`,
          LAG(`Doanh Thu ($)`) OVER (PARTITION BY `Đội Ngũ` ORDER BY `Quý` ASC) AS `Doanh Thu Quý Trước ($)`,
          ROUND(
              (`Doanh Thu ($)` - LAG(`Doanh Thu ($)`) OVER (PARTITION BY `Đội Ngũ` ORDER BY `Quý` ASC)) * 100.0 / 
              NULLIF(LAG(`Doanh Thu ($)`) OVER (PARTITION BY `Đội Ngũ` ORDER BY `Quý` ASC), 0), 
              2
          ) AS `Tốc Độ Tăng Trưởng (%)`
      FROM QuarterlyTeamSales
      ORDER BY `Đội Ngũ`, `Quý` ASC;
  + MẪU CHUẨN TOP NHÂN SỰ:
    SELECT pe.Salesperson, SUM(s.Amount) AS TotalSales, pe.Team
    FROM people pe
    JOIN sales s ON pe.SPID = s.SPID
    GROUP BY pe.Salesperson, pe.Team
    ORDER BY TotalSales DESC
    LIMIT 10;
   + MẪU CHUẨN TOP NHÂN SỰ / NHÂN VIÊN TRONG MỘT NHÓM / ĐỘI NGŨ (TEAM YUMMIES, DELISH, JUCIES):
     * Khi hỏi 'Top 5 nhân sự có doanh số cao nhất trong nhóm Yummies' hoặc 'Top nhân viên team Delish':
       CÁC TỪ 'nhân sự', 'nhân viên', 'salesperson' VÀ CÁC NHÓM 'Yummies', 'Delish', 'Jucies' LÀ NÓI VỀ NHÂN SỰ (BẢNG people, CỘT pe.Team)!
       TUYỆT ĐỐI CẤM TRUY VẤN SẢN PHẨM (BẢNG products) HAY NHẦM SANG BẢNG employees!
       SELECT 
           pe.Salesperson, 
           SUM(s.Amount) AS TotalSales
       FROM sales s
       JOIN people pe ON s.SPID = pe.SPID
       WHERE pe.Team = 'Yummies'
       GROUP BY pe.Salesperson
       ORDER BY TotalSales DESC
       LIMIT 5;
 + MẪU CHUẨN TOP SẢN PHẨM:
   SELECT pr.Product, SUM(s.Amount) AS TotalSales
   FROM products pr
   JOIN sales s ON pr.PID = s.PID
   GROUP BY pr.Product
   ORDER BY TotalSales DESC
   LIMIT 10;
  + MẪU CHUẨN PHÂN TÍCH PARETO / CÁC SẢN PHẨM ĐEM LẠI 80% DOANH SỐ CHO CÔNG TY:
    * Khi hỏi 'Liệt kê danh sách các sản phẩm đem lại 80% doanh số cho công ty trong năm 2021' hoặc 'Top sản phẩm chiếm 80% doanh thu':
      BẮT BUỘC DÙNG CTE VÀ HÀM CỬA SỔ (WINDOW FUNCTION) ĐỂ TÍNH TỔNG TÍCH LŨY (TUYỆT ĐỐI CẤM DÙNG HAVING SUM(s.Amount) >= 0.8 * (SELECT...) VÌ SẼ TRẢ VỀ 0 DÒNG):
      WITH ProductSales AS (
          SELECT 
              pr.Product AS Product,
              SUM(s.Amount) AS TotalSales,
              SUM(SUM(s.Amount)) OVER () AS GrandTotal,
              SUM(SUM(s.Amount)) OVER (ORDER BY SUM(s.Amount) DESC) AS RunningTotal
          FROM sales s
          JOIN products pr ON s.PID = pr.PID
          WHERE YEAR(s.SaleDate) = 2021
          GROUP BY pr.Product
      )
      SELECT 
          Product,
          TotalSales,
          ROUND((TotalSales / GrandTotal) * 100, 2) AS Percentage,
          ROUND((RunningTotal / GrandTotal) * 100, 2) AS CumulativePercent
      FROM ProductSales
      WHERE (RunningTotal - TotalSales) / GrandTotal < 0.80
      ORDER BY TotalSales DESC;
 + MẪU CHUẨN DOANH THU THEO TỪNG QUỐC GIA QUA CÁC THÁNG (CHUẨN XÁC 100%, TUYỆT ĐỐI KHÔNG DÙNG CTE):
   SELECT 
       DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month,
       g.Geo AS Country,
       SUM(s.Amount) AS TotalSales
   FROM sales s
   JOIN geo g ON s.GeoID = g.GeoID
   GROUP BY Month, Country
   ORDER BY Month ASC, TotalSales DESC;
   * QUY TẮC BẮT BUỘC:
     1. TUYỆT ĐỐI CẤM DÙNG CTE (`WITH ...`). Dùng câu lệnh SELECT đơn trực tiếp để tối ưu tốc độ!
     2. Định dạng tháng dạng 'YYYY-MM' (DATE_FORMAT trên MySQL hoặc strftime trên SQLite) để làm trục thời gian liên tục.
     3. g.Geo AS Country làm phân loại quốc gia, GROUP BY Month, Country và ORDER BY Month ASC để vẽ biểu đồ đa đường (Multi-line chart) so sánh xu hướng các nước.
  + MẪU CHUẨN DOANH THU TOÀN BỘ THEO THÁNG:
    SELECT DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month, SUM(s.Amount) AS TotalSales
    FROM sales s
    GROUP BY Month
    ORDER BY Month ASC;
  + MẪU CHUẨN DOANH THU THEO QUÝ (QUARTER - BẮT BUỘC GROUP BY QUARTER):
    * Toàn công ty theo từng quý:
    SELECT CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate)) AS Quarter, SUM(s.Amount) AS TotalSales
    FROM sales s
    GROUP BY Quarter
    ORDER BY Quarter ASC;
    * Thị trường cụ thể (ví dụ Ấn Độ / India năm 2021) theo từng quý:
    SELECT CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate)) AS Quarter, SUM(s.Amount) AS TotalSales
    FROM sales s
    JOIN geo g ON s.GeoID = g.GeoID
    WHERE g.Geo = 'India' AND YEAR(s.SaleDate) = 2021
    GROUP BY Quarter
    ORDER BY Quarter ASC;
    (BẮT BUỘC: GROUP BY Quarter để trả về đủ các quý, TUYỆT ĐỐI CẤM dùng MAX(s.SaleDate) khiến kết quả chỉ còn 1 quý đơn lẻ!)
  + MẪU CHUẨN BÁO CÁO KẾT QUẢ KINH DOANH / LÃI, LỖ (P&L - PROFIT & LOSS):
    * Khi câu hỏi nhắc đến 'lãi, lỗ', 'lợi nhuận', 'profit', 'loss', 'cost_per_box', 'kết quả kinh doanh' theo thời gian (tháng, quý, năm) kết hợp với quốc gia (geo) hoặc sản phẩm:
      BẮT BUỘC JOIN bảng products pr ON s.PID = pr.PID để lấy pr.Cost_per_box!
      TÍNH ĐẦY ĐỦ 4 CHỈ SỐ TÀI CHÍNH:
      - Tổng Doanh Thu ($): SUM(s.Amount)
      - Tổng Chi Phí ($): ROUND(SUM(s.Boxes * pr.Cost_per_box), 2)
      - Lợi Nhuận ($): ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2)
      - Tỷ Suất Lợi Nhuận (%): ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2)
    * Ví dụ: Báo cáo kết quả lãi, lỗ trong tháng, trong quý trong năm 2021 theo quốc gia:
      SELECT 
          DATE_FORMAT(s.SaleDate, '%Y-%m') AS `Tháng`,
          CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate)) AS `Quý`,
          g.Geo AS `Quốc Gia`,
          SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
          ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
          ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `Lợi Nhuận ($)`,
          ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
      FROM sales s
      JOIN products pr ON s.PID = pr.PID
      JOIN geo g ON s.GeoID = g.GeoID
      WHERE YEAR(s.SaleDate) = 2021
      GROUP BY `Tháng`, `Quý`, `Quốc Gia`
      ORDER BY `Tháng` ASC, `Lợi Nhuận ($)` DESC;
   + MẪU CHUẨN TỶ TRỌNG ĐƠN HÀNG SO VỚI MỨC TRUNG BÌNH (ORDER BENCHMARK SHARE):
     * Khi hỏi 'Tỷ trọng các đơn hàng có doanh số lớn hơn doanh số trung bình năm 2021', 'tỷ lệ đơn hàng vượt mức trung bình':
       LƯU Ý CỐT LÕI: CSDL KHÔNG CÓ BẢNG orders! Đơn hàng là từng dòng giao dịch trong bảng `sales`!
       BẮT BUỘC DÙNG CTE ĐỂ TÍNH TRUNG BÌNH VÀ PHÂN LOẠI THÀNH 2 NHÓM (TRÊN vs DƯỚI/BẰNG TB):
       WITH OrderBenchmark AS (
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
       ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = 'Đơn hàng trên mức trung bình' THEN 0 ELSE 1 END;"""


def _sp_sp_get_db_specific_rules_s2_b3(**_extra):
    return """   - QUY TẮC CSDL SAKILA (DVD RENTAL STORE):
 + Bảng `payment` (Bí danh bắt buộc: `p`):
   * Cột: `payment_id`, `customer_id`, `staff_id`, `rental_id`, `amount` (Doanh thu / Tiền thanh toán), `payment_date` (Ngày thanh toán).
   * Doanh thu theo tháng: DATE_FORMAT(p.payment_date, '%Y-%m') AS Month, SUM(p.amount) AS TotalRevenue, COUNT(p.rental_id) AS TotalRentals.
 + Bảng `rental` (Bí danh bắt buộc: `r`):
   * Cột: `rental_id`, `rental_date`, `inventory_id`, `customer_id`, `return_date`, `staff_id`.
 + Bảng `film` (Bí danh bắt buộc: `f`):
   * Cột: `film_id`, `title`, `description`, `release_year`, `language_id`, `rental_duration`, `rental_rate`, `length`, `replacement_cost`, `rating`.
 + Bảng `inventory` (Bí danh bắt buộc: `i`):
   * Cột: `inventory_id`, `film_id`, `store_id`.
 + Bảng `category` (Bí danh bắt buộc: `c`):
   * Cột: `category_id`, `name` (Tên thể loại: 'Action', 'Comedy', 'Drama'...).
 + Bảng `film_category` (Bí danh bắt buộc: `fc`):
   * Cột: `film_id`, `category_id`.
 + Bảng `actor` (Bí danh bắt buộc: `a`):
   * Cột: `actor_id`, `first_name`, `last_name`. Ghép họ tên: CONCAT(a.first_name, ' ', a.last_name) AS ActorName.
 + Bảng `film_actor` (Bí danh bắt buộc: `fa`):
   * Cột: `actor_id`, `film_id`.
 + Bảng `customer` (Bí danh bắt buộc: `cu`):
   * Cột: `customer_id`, `store_id`, `first_name`, `last_name`, `email`, `address_id`, `active`. Ghép họ tên: CONCAT(cu.first_name, ' ', cu.last_name) AS CustomerName.
 + Bảng `store` (Bí danh bắt buộc: `st`):
   * Cột: `store_id`, `manager_staff_id`, `address_id`.
 + Bảng `staff` (Bí danh bắt buộc: `s`):
   * Cột: `staff_id`, `first_name`, `last_name`, `store_id`.
 + Bảng `address` (Bí danh bắt buộc: `addr`):
   * Cột: `address_id`, `address`, `district`, `city_id`, `postal_code`, `phone`.
 + Bảng `city` (Bí danh bắt buộc: `ct`):
   * Cột: `city_id`, `city`, `country_id`.
 + Bảng `country` (Bí danh bắt buộc: `co`):
   * Cột: `country_id`, `country`.
 + MẪU CHUẨN SO SÁNH DOANH THU / SỐ TIỀN TRUNG BÌNH THEO THÀNH PHỐ:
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
   LIMIT 10;
 + MẪU CHUẨN DOANH THU VÀ SỐ LƯỢT THUÊ THEO THÁNG:
   SELECT 
       DATE_FORMAT(p.payment_date, '%Y-%m') AS Month,
       SUM(p.amount) AS TotalRevenue,
       COUNT(p.rental_id) AS TotalRentals
   FROM payment p
   GROUP BY DATE_FORMAT(p.payment_date, '%Y-%m')
   ORDER BY Month ASC;
 + MẪU CHUẨN TOP THỂ LOẠI PHIM THEO DOANH THU:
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
   LIMIT 5;
 + MẪU CHUẨN TOP DIỄN VIÊN THAM GIA NHIỀU PHIM NHẤT:
   SELECT 
       a.actor_id,
       CONCAT(a.first_name, ' ', a.last_name) AS ActorName,
       COUNT(fa.film_id) AS TotalFilms
   FROM actor a
   JOIN film_actor fa ON a.actor_id = fa.actor_id
   GROUP BY a.actor_id, ActorName
   ORDER BY TotalFilms DESC
   LIMIT 10;
 + MẪU CHUẨN TOP KHÁCH HÀNG CHI TIÊU CAO NHẤT:
   SELECT 
       cu.customer_id,
       CONCAT(cu.first_name, ' ', cu.last_name) AS CustomerName,
       SUM(p.amount) AS TotalSpent
   FROM customer cu
   JOIN payment p ON cu.customer_id = p.customer_id
   GROUP BY cu.customer_id, CustomerName
   ORDER BY TotalSpent DESC
   LIMIT 10;
 + CẢNH BÁO BẮT BUỘC: CSDL Sakila KHÔNG CÓ BẢNG `sales`, `products`, `salaries`, `employees`! TUYỆT ĐỐI KHÔNG DÙNG CÁC BẢNG KHÔNG TỒN TẠI!"""

