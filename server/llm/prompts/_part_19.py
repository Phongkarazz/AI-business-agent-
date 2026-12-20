from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b16(*, is_lowest=None, k=None, order_dir=None, q_low=None, **_extra):
    target_cat = None
    if any(k in q_low for k in ["bars", "bar"]):
        target_cat = "Bars"
    elif any(k in q_low for k in ["bites", "bite"]):
        target_cat = "Bites"
    elif "other" in q_low:
        target_cat = "Other"

    is_lowest = any(k in q_low for k in ["thấp nhất", "nhỏ nhất", "ít nhất", "lowest"])
    order_dir = "ASC" if is_lowest else "DESC"
    cat_filter = f"WHERE pr.Category = '{target_cat}'\n" if target_cat else ""
    cat_desc = f" DANH MỤC '{target_cat}'" if target_cat else ""

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (ĐƠN GIÁ NIÊM YẾT COST PER BOX{cat_desc}):
SELECT 
pr.Product AS Product,
pr.Category AS Category,
pr.Cost_per_box AS CostPerBox
FROM products pr
{cat_filter}ORDER BY pr.Cost_per_box {order_dir}
LIMIT 1;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TRA CỨU ĐƠN GIÁ NIÊM YẾT (Cost_per_box) TRONG BẢNG products pr!
2. TUYỆT ĐỐI KHÔNG TRUY VẤN BẢNG sales! ĐÂY LÀ DANH MỤC SẢN PHẨM NIÊM YẾT!
3. BẮT BUỘC CHỌN pr.Product, pr.Category, pr.Cost_per_box!
4. {f"Lọc đúng danh mục: WHERE pr.Category = '{target_cat}'! " if target_cat else ""}ORDER BY pr.Cost_per_box {order_dir} LIMIT 1!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b17(*, calc_avg=None, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_label = f" NĂM {yr_val}" if yr_val else ""
    yr_filter = (f" WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    calc_avg = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if is_sqlite else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH DOANH THU, SỐ HỘP VÀ ĐƠN GIÁ TRUNG BÌNH THEO DANH MỤC / CATEGORY{yr_label}):
SELECT 
pr.Category AS Category,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold,
{calc_avg} AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID{yr_filter}
GROUP BY pr.Category
ORDER BY TotalRevenue DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN PHÂN TÍCH THEO DANH MỤC SẢN PHẨM (pr.Category), TUYỆT ĐỐI KHÔNG GROUP BY pr.Product!
2. BẮT BUỘC trả về đầy đủ cả 3 chỉ số theo yêu cầu:
   - TotalRevenue: SUM(s.Amount)
   - TotalBoxesSold: SUM(s.Boxes)
   - AvgPricePerBox: {calc_avg}
3. BẮT BUỘC JOIN giữa sales s VÀ products pr ON s.PID = pr.PID!
4. Nhóm theo pr.Category và sắp xếp ORDER BY TotalRevenue DESC!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b18(*, has_boxes=None, is_sqlite=None, k=None, metric_col=None, q_low=None, specific_c=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_c = match_chocolates_specific_country(q_low)
    has_boxes = any(k in q_low for k in ["bao nhiêu hộp", "số hộp", "số lượng hộp", "mấy hộp", "tổng hộp", "boxes sold"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "sales"])
    metric_col = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE g.Geo = '{specific_c}' AND strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE g.Geo = '{specific_c}' AND YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"
    else:
        yr_filter = f"WHERE g.Geo = '{specific_c}'\n"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THỊ TRƯỜNG {specific_c.upper()}{yr_label}):
SELECT 
g.Geo AS Country,
{metric_col}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.Geo;
(CẢNH BÁO BẮT BUỘC: Lọc đúng thị trường g.Geo = '{specific_c}'! TUYỆT ĐỐI KHÔNG hiển thị các quốc gia khác!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b19(*, is_sqlite=None, q_low=None, req_limit=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} QUỐC GIA DOANH SỐ CAO NHẤT{yr_label}):
SELECT 
g.Geo AS Country,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}
GROUP BY g.Geo
ORDER BY TotalSales DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và geo g ON s.GeoID = g.GeoID! BẮT BUỘC dùng LIMIT {req_limit} theo yêu cầu người dùng!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b20(*, is_sqlite=None, k=None, q_low=None, yr_cond=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_cond = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_cond = f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    asks_headcount = any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "nhân sự", "headcount"])
    asks_boxes = any(k in q_low for k in ["hộp", "thùng", "boxes"])
    if asks_headcount:
        box_line = ",\n    SUM(s.Boxes) AS TotalBoxes" if asks_boxes else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN SỰ, DOANH THU & SẢN LƯỢNG THEO ĐỘI NGŨ / TEAM{yr_label}):
SELECT
pe.Team AS Team,
COUNT(DISTINCT pe.SPID) AS EmployeeCount,
SUM(s.Amount) AS TotalSales{box_line}
FROM people pe
JOIN sales s ON pe.SPID = s.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_cond}
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: Xuất ĐẦY ĐỦ `pe.Team`, `COUNT(DISTINCT pe.SPID) AS EmployeeCount`, `SUM(s.Amount) AS TotalSales`{' và `SUM(s.Boxes) AS TotalBoxes`' if asks_boxes else ''}!)
"""))
    yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if (yr_match and is_sqlite) else (f"WHERE YEAR(s.SaleDate) = {yr_val}" if yr_match else "")
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO ĐỘI NGŨ / TEAM{yr_label}):
SELECT 
pe.Team AS Team,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID! Cột đội ngũ là pe.Team!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b1(*, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f"\n    WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"\n    WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    if is_sqlite:
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SẢN PHẨM CÓ DOANH SỐ TĂNG LIÊN TỤC ÍT NHẤT 3 THÁNG LIÊN TIẾP{yr_label}):
WITH MonthlySales AS (
SELECT 
pr.Product AS Product,
strftime('%Y-%m', s.SaleDate) AS Month,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN products pr ON s.PID = pr.PID{yr_filter}
GROUP BY pr.PID, pr.Product, strftime('%Y-%m', s.SaleDate)
),
Streak3 AS (
SELECT 
m1.Product AS `Sản Phẩm`,
m1.Month || ' -> ' || m2.Month || ' -> ' || m3.Month AS `Các Tháng Tăng Liên Tục`,
m2.Month || ': +' || ROUND(((m2.TotalSales - m1.TotalSales) * 100.0 / m1.TotalSales), 2) || '%, ' ||
m3.Month || ': +' || ROUND(((m3.TotalSales - m2.TotalSales) * 100.0 / m2.TotalSales), 2) || '%' AS `Tỷ Lệ Tăng Trưởng Từng Tháng`,
ROUND(((m3.TotalSales - m1.TotalSales) * 100.0 / m1.TotalSales), 2) AS `Tổng Tăng Trưởng Chuỗi (%)`,
3 AS `Số Tháng Tăng Liên Tiếp`
FROM MonthlySales m1
JOIN MonthlySales m2 ON m1.Product = m2.Product 
AND m2.Month = strftime('%Y-%m', datetime(m1.Month || '-01', '+1 month'))
JOIN MonthlySales m3 ON m2.Product = m3.Product 
AND m3.Month = strftime('%Y-%m', datetime(m2.Month || '-01', '+1 month'))
WHERE m2.TotalSales > m1.TotalSales 
  AND m3.TotalSales > m2.TotalSales
)
SELECT 
`Sản Phẩm`,
`Các Tháng Tăng Liên Tục`,
`Tỷ Lệ Tăng Trưởng Từng Tháng`,
`Tổng Tăng Trưởng Chuỗi (%)`,
`Số Tháng Tăng Liên Tiếp`
FROM Streak3
ORDER BY `Tổng Tăng Trưởng Chuỗi (%)` DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN XÁC ĐỊNH CHUỖI TĂNG TRƯỞNG LIÊN TIẾP (STREAKS), TUYỆT ĐỐI CẤM DÙNG TRUY VẤN PHẲNG GROUP BY Month, Product!
2. BẮT BUỘC DÙNG CTE:
   - Bước 1 (MonthlySales): Tính tổng doanh số theo từng tháng của từng sản phẩm.
   - Bước 2 (Streak3): Kết nối m1, m2, m3 với tháng liền kề và điều kiện tăng trưởng m2.TotalSales > m1.TotalSales VÀ m3.TotalSales > m2.TotalSales.
   - Xuất đầy đủ: Sản Phẩm, Các Tháng Tăng Liên Tục, Tỷ Lệ Tăng Trưởng Từng Tháng, Tổng Tăng Trưởng Chuỗi (%), Số Tháng Tăng Liên Tiếp!)
"""))
    else:
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SẢN PHẨM CÓ DOANH SỐ TĂNG LIÊN TỤC ÍT NHẤT 3 THÁNG LIÊN TIẾP{yr_label}):
WITH MonthlySales AS (
SELECT 
pr.Product AS Product,
DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN products pr ON s.PID = pr.PID{yr_filter}
GROUP BY pr.PID, pr.Product, Month
),
Streak3 AS (
SELECT 
m1.Product AS `Sản Phẩm`,
CONCAT(m1.Month, ' -> ', m2.Month, ' -> ', m3.Month) AS `Các Tháng Tăng Liên Tục`,
CONCAT(
    m2.Month, ': +', ROUND(((m2.TotalSales - m1.TotalSales) / m1.TotalSales) * 100.0, 2), '%, ',
    m3.Month, ': +', ROUND(((m3.TotalSales - m2.TotalSales) / m2.TotalSales) * 100.0, 2), '%'
) AS `Tỷ Lệ Tăng Trưởng Từng Tháng`,
ROUND(((m3.TotalSales - m1.TotalSales) / m1.TotalSales) * 100.0, 2) AS `Tổng Tăng Trưởng Chuỗi (%)`,
3 AS `Số Tháng Tăng Liên Tiếp`
FROM MonthlySales m1
JOIN MonthlySales m2 ON m1.Product = m2.Product 
AND m2.Month = DATE_FORMAT(DATE_ADD(STR_TO_DATE(CONCAT(m1.Month, '-01'), '%Y-%m-%d'), INTERVAL 1 MONTH), '%Y-%m')
JOIN MonthlySales m3 ON m2.Product = m3.Product 
AND m3.Month = DATE_FORMAT(DATE_ADD(STR_TO_DATE(CONCAT(m2.Month, '-01'), '%Y-%m-%d'), INTERVAL 1 MONTH), '%Y-%m')
WHERE m2.TotalSales > m1.TotalSales 
  AND m3.TotalSales > m2.TotalSales
)
SELECT 
`Sản Phẩm`,
`Các Tháng Tăng Liên Tục`,
`Tỷ Lệ Tăng Trưởng Từng Tháng`,
`Tổng Tăng Trưởng Chuỗi (%)`,
`Số Tháng Tăng Liên Tiếp`
FROM Streak3
ORDER BY `Tổng Tăng Trưởng Chuỗi (%)` DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN XÁC ĐỊNH CHUỖI TĂNG TRƯỞNG LIÊN TIẾP (STREAKS), TUYỆT ĐỐI CẤM DÙNG TRUY VẤN PHẲNG GROUP BY Month, Product!
2. BẮT BUỘC DÙNG CTE:
   - Bước 1 (MonthlySales): Tính tổng doanh số theo từng tháng của từng sản phẩm.
   - Bước 2 (Streak3): Kết nối m1, m2, m3 với DATE_ADD INTERVAL 1 MONTH và điều kiện tăng trưởng m2.TotalSales > m1.TotalSales VÀ m3.TotalSales > m2.TotalSales.
   - Xuất đầy đủ: Sản Phẩm, Các Tháng Tăng Liên Tục, Tỷ Lệ Tăng Trưởng Từng Tháng, Tổng Tăng Trưởng Chuỗi (%), Số Tháng Tăng Liên Tiếp!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b2(*, is_sqlite=None, k=None, q_low=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    cat = None
    if "bar" in q_low or "bars" in q_low:
        cat = "Bars"
    elif "bite" in q_low or "bites" in q_low:
        cat = "Bites"
    elif "other" in q_low:
        cat = "Other"

    # Nhận diện thị trường quốc gia nếu có
    geo = None
    if any(k in q_low for k in ["ấn độ", "india"]):
        geo = "India"
    elif any(k in q_low for k in ["mỹ", "usa", "hoa kỳ", "united states"]):
        geo = "USA"
    elif any(k in q_low for k in ["canada"]):
        geo = "Canada"
    elif any(k in q_low for k in ["new zealand", "newzealand", "nz"]):
        geo = "New Zealand"
    elif any(k in q_low for k in ["úc", "australia", "aus"]):
        geo = "Australia"
    elif any(k in q_low for k in ["nước anh", "vương quốc anh", "united kingdom", "uk"]):
        geo = "UK"

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    sub_conds = []
    sub_joins = []
    if cat:
        sub_joins.append("JOIN products pr ON s.PID = pr.PID")
        sub_conds.append(f"pr.Category = '{cat}'")
    if geo:
        sub_joins.append("JOIN geo g ON s.GeoID = g.GeoID")
        sub_conds.append(f"g.Geo = '{geo}'")
    if yr_val:
        sub_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")

    sub_joins_str = ("\n    " + "\n    ".join(sub_joins)) if sub_joins else ""
    sub_conds_str = ("WHERE " + " AND ".join(sub_conds)) if sub_conds else ""

    cat_desc = f" DANH MỤC '{cat.upper()}'" if cat else ""
    geo_desc = f" TẠI THỊ TRƯỜNG {geo.upper()}" if geo else ""

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CHƯA TỪNG BÁN ĐƯỢC HỘP SẢN PHẨM NÀO{cat_desc}{geo_desc}{yr_label}):
SELECT 
pe.SPID,
pe.Salesperson,
pe.Team
FROM people pe
WHERE pe.SPID NOT IN (
SELECT DISTINCT s.SPID
FROM sales s{sub_joins_str}
{sub_conds_str}
)
ORDER BY pe.Salesperson ASC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÌM KIẾM PHỦ ĐỊNH (ANTI-JOIN / NOT IN / NOT EXISTS): Liệt kê nhân sự CHƯA TỪNG bán sản phẩm thỏa mãn điều kiện!
2. BẮT BUỘC chọn từ bảng people pe và dùng điều kiện `pe.SPID NOT IN (SELECT DISTINCT s.SPID FROM sales s{sub_joins_str} {sub_conds_str})`!
3. TUYỆT ĐỐI KHÔNG DÙNG INNER JOIN giữa people và sales vì INNER JOIN sẽ chỉ lấy những người ĐÃ TỪNG BÁN!
4. TUYỆT ĐỐI KHÔNG DÙNG ORDER BY ... DESC LIMIT 10 vì đây là câu hỏi liệt kê toàn bộ nhân sự chưa từng bán!)
"""))

