from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b6(*, date_expr=None, is_sqlite=None, m_expr=None, q_low=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
        m_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG HỘP BÁN RA QUA CÁC THÁNG NĂM {yr_val}):
SELECT 
{m_expr} AS Month,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{yr_filter}
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: TUYỆT ĐỐI CẤM DÙNG `LIMIT 10`! 1 năm có 12 tháng, bắt buộc để đầy đủ các tháng không được giới hạn LIMIT. Dùng {m_expr} AS Month và SUM(s.Boxes) AS TotalBoxesSold!)
"""))
    else:
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG HỘP BÁN RA QUA CÁC THÁNG):
SELECT 
{date_expr} AS Month,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: TUYỆT ĐỐI CẤM DÙNG `LIMIT 10`! Bắt buộc ORDER BY Month ASC!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b7(*, amt_m=None, box_m=None, cond_expr=None, cond_label=None, is_sqlite=None, k=None, q_low=None, raw_val=None, thresh_val=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    box_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|[><]=?)\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)', q_low)
    amt_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|[><]=?)\s*[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:k|triệu|tr|usd|\$|đô)?', q_low)

    if box_m:
        thresh_val = int(box_m.group(1).replace(',', '').replace('.', ''))
        cond_expr = f"s.Boxes > {thresh_val}"
        cond_label = f"TRÊN {thresh_val:,} HỘP"
    elif amt_m:
        raw_val = float(amt_m.group(1).replace(',', '').replace('.', ''))
        if 'k' in q_low:
            raw_val *= 1000
        elif any(k in q_low for k in ['triệu', 'tr']):
            raw_val *= 1000000
        thresh_val = int(raw_val)
        cond_expr = f"s.Amount > {thresh_val}"
        cond_label = f"TRÊN ${thresh_val:,.0f}"
    else:
        cond_expr = "s.Boxes > 1000"
        cond_label = "TRÊN 1,000 HỘP"

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ ĐƠN HÀNG QUY MÔ LỚN {cond_label}{yr_label}):
SELECT 
COUNT(*) AS LargeOrdersCount,
SUM(s.Amount) AS TotalLargeOrdersRevenue,
SUM(s.Boxes) AS TotalBoxesSold,
ROUND(AVG(s.Amount), 2) AS AvgLargeOrderAmount
FROM sales s
WHERE {cond_expr}{yr_filter};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN THỐNG KÊ TỔNG THỂ CÁC ĐƠN HÀNG/GIAO DỊCH QUY MÔ LỚN TRÊN TOÀN BỘ CSDL ({cond_label})!
2. TUYỆT ĐỐI KHÔNG DÙNG GROUP BY THEO NHÂN VIÊN (pe.SPID), SẢN PHẨM (pr.PID) HAY QUỐC GIA (g.GeoID) VÌ NGƯỜI DÙNG KHÔNG HỎI 'THEO TỪNG...'!
3. BẮT BUỘC TRẢ VỀ ĐÚNG 1 DÒNG VỚI CÁC HÀM TỔNG HỢP: COUNT(*) AS LargeOrdersCount, SUM(s.Amount) AS TotalLargeOrdersRevenue, SUM(s.Boxes) AS TotalBoxesSold, ROUND(AVG(s.Amount), 2) AS AvgLargeOrderAmount!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10 HAY LIMIT 25!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b8(*, escaped_pers=None, is_sqlite=None, q_low=None, specific_pers=None, where_clause=None, where_conds=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_pers = match_chocolates_specific_person(q_low)
    specific_geo = match_chocolates_specific_country(q_low)
    escaped_pers = specific_pers.replace("'", "''")

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    where_conds = [f"pe.Salesperson = '{escaped_pers}'"]
    geo_join = ""
    if specific_geo:
        geo_join = "\nJOIN geo g ON s.GeoID = g.GeoID"
        where_conds.append(f"g.Geo = '{specific_geo}'")
    if yr_val:
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")

    where_clause = "WHERE " + " AND ".join(where_conds)
    geo_desc = f" TẠI THỊ TRƯỜNG {specific_geo.upper()}" if specific_geo else ""

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH SỐ VÀ SỐ HỘP CỦA NHÂN VIÊN {specific_pers.upper()}{geo_desc}{yr_label}):
SELECT 
pe.Salesperson AS Salesperson,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID{geo_join}
{where_clause}
GROUP BY pe.SPID, pe.Salesperson;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN THỐNG KÊ DOANH SỐ VÀ SẢN LƯỢNG CỦA RIÊNG MỘT NHÂN VIÊN ({specific_pers.upper()})!
2. BẮT BUỘC lọc đúng nhân sự trong WHERE: pe.Salesperson = '{escaped_pers}'!
3. {f"BẮT BUỘC JOIN geo g VÀ lọc g.Geo = '{specific_geo}'!" if specific_geo else "TUYỆT ĐỐI KHÔNG lọc sai thị trường!"}
4. TUYỆT ĐỐI KHÔNG hiển thị danh sách xếp hạng 25 nhân viên toàn công ty!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b9(*, desc_label=None, desc_parts=None, is_sqlite=None, k=None, q_low=None, seg_cat=None, tm=None, where_clause=None, where_conds=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    seg_team = None
    for tm in ["delish", "yummies", "jucies"]:
        if tm in q_low:
            seg_team = tm.capitalize()
            break

    seg_geo = match_chocolates_specific_country(q_low)

    seg_cat = None
    if any(k in q_low for k in ["bars", "bar"]):
        seg_cat = "Bars"
    elif any(k in q_low for k in ["bites", "bite"]):
        seg_cat = "Bites"
    elif "other" in q_low:
        seg_cat = "Other"

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    where_conds = []
    where_conds.append(f"pe.Team = '{seg_team}'")
    if seg_geo:
        where_conds.append(f"g.Geo = '{seg_geo}'")
    if seg_cat:
        where_conds.append(f"pr.Category = '{seg_cat}'")
    if yr_val:
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")

    where_clause = " AND ".join(where_conds)

    desc_parts = [f"TEAM {seg_team.upper()}"]
    if seg_geo:
        desc_parts.append(f"THỊ TRƯỜNG {seg_geo.upper()}")
    if seg_cat:
        desc_parts.append(f"NHÓM {seg_cat.upper()}")
    desc_label = " • ".join(desc_parts)

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ DOANH SỐ PHÂN KHÚC CHIẾN LƯỢC: {desc_label}{yr_label}):
SELECT 
pr.Product AS Product,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold,
ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2) AS AvgPricePerBox
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN geo g ON s.GeoID = g.GeoID
JOIN products pr ON s.PID = pr.PID
WHERE {where_clause}
GROUP BY pr.PID, pr.Product
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN THỐNG KÊ DOANH SỐ CỦA RIÊNG MỘT PHÂN KHÚC ĐA CHIỀU ({desc_label})!
2. BẮT BUỘC LỌC ĐẦY ĐỦ CÁC ĐIỀU KIỆN TRONG MỆNH ĐỀ WHERE: {where_clause}!
3. TUYỆT ĐỐI KHÔNG ĐƯỢC GROUP BY pe.Team ĐỂ TRẢ VỀ TẤT CẢ CÁC ĐỘI NGŨ KHÁC VÌ NGƯỜI DÙNG CHỈ HỎI 'RIÊNG TEAM {seg_team}'!
4. TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ SÓT BẢNG geo (g.Geo) HAY products (pr.Category) TRONG CÂU TRUY VẤN!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b10(*, is_sqlite=None, **_extra):
    if is_sqlite:
        return (True, ("""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CÓ DOANH SỐ CAO NHẤT QUA TỪNG NĂM):
WITH YearlySales AS (
SELECT 
pe.SPID,
pe.Salesperson,
CAST(strftime('%Y', s.SaleDate) AS INTEGER) AS Year,
SUM(s.Amount) AS TotalSales,
ROW_NUMBER() OVER (PARTITION BY strftime('%Y', s.SaleDate) ORDER BY SUM(s.Amount) DESC) AS rn
FROM people pe
JOIN sales s ON pe.SPID = s.SPID
GROUP BY pe.SPID, pe.Salesperson, strftime('%Y', s.SaleDate)
)
SELECT 
SPID,
Salesperson,
Year,
TotalSales
FROM YearlySales
WHERE rn = 1
ORDER BY Year ASC;
"""))
    else:
        return (True, ("""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CÓ DOANH SỐ CAO NHẤT QUA TỪNG NĂM):
WITH YearlySales AS (
SELECT 
pe.SPID,
pe.Salesperson,
YEAR(s.SaleDate) AS Year,
SUM(s.Amount) AS TotalSales,
ROW_NUMBER() OVER (PARTITION BY YEAR(s.SaleDate) ORDER BY SUM(s.Amount) DESC) AS rn
FROM people pe
JOIN sales s ON pe.SPID = s.SPID
GROUP BY pe.SPID, pe.Salesperson, YEAR(s.SaleDate)
)
SELECT 
SPID,
Salesperson,
Year,
TotalSales
FROM YearlySales
WHERE rn = 1
ORDER BY Year ASC;
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b11(*, k=None, q_low=None, **_extra):
    has_cat = any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm"])
    sel_cat = "    pr.Category,\n" if has_cat else ""
    grp_cat = "pr.Category, " if has_cat else ""
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH DOANH THU THEO KÍCH THƯỚC SẢN PHẨM `pr.Size`):
SELECT
{sel_cat}    pr.Size,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxes,
ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS AvgRevenuePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY {grp_cat}pr.Size
ORDER BY TotalRevenue DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC nhóm theo `pr.Size` và tính doanh thu trung bình trên mỗi hộp bằng `ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2)` — TUYỆT ĐỐI KHÔNG dùng `AVG(s.Amount)`!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b12(*, k=None, q_low=None, **_extra):
    reg_vals = []
    for r_tok, r_canon in [("apac", "'APAC'"), ("europe", "'Europe'"), ("americas", "'Americas'")]:
        if re.search(rf"\b{r_tok}\b", q_low):
            reg_vals.append(r_canon)
    where_reg = f"\nWHERE g.Region IN ({', '.join(reg_vals)})" if reg_vals else ""
    has_cat_or_prod = any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "sản phẩm", "product"])
    sel_cat = "    pr.Category,\n" if has_cat_or_prod else ""
    join_prod = "\nJOIN products pr ON s.PID = pr.PID" if has_cat_or_prod else ""
    grp_clause = "pr.Category, g.Region" if has_cat_or_prod else "g.Region"
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH DOANH THU / SẢN LƯỢNG THEO KHU VỰC `g.Region`):
SELECT
{sel_cat}    g.Region,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxes
FROM sales s{join_prod}
JOIN geo g ON s.GeoID = g.GeoID{where_reg}
GROUP BY {grp_clause}
ORDER BY TotalRevenue DESC;
(CẢNH BÁO BẮT BUỘC: Bảng địa lý là `geo g` nối qua `s.GeoID = g.GeoID` với cột `g.Region`, TUYỆT ĐỐI KHÔNG bịa bảng `regions`!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b13(*, is_sqlite=None, k=None, q_low=None, yr_cond=None, yr_label=None, yr_match=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_cond = (f" AND strftime('%Y', s.SaleDate) = '{yr_match.group(1)}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_match.group(1)}") if yr_match else ""
    yr_label = f" NĂM {yr_match.group(1)}" if yr_match else ""
    asks_headcount = any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "nhân sự", "headcount"])
    asks_boxes = any(k in q_low for k in ["hộp", "thùng", "boxes"])
    cnt_line = "    COUNT(DISTINCT pe.SPID) AS EmployeeCount,\n" if asks_headcount else ""
    box_line = ",\n    SUM(s.Boxes) AS TotalBoxes" if asks_boxes else ""
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN SỰ, DOANH THU & SẢN LƯỢNG THEO ĐỘI NGŨ / TEAM{yr_label}):
SELECT
pe.Team AS Team,
{cnt_line}    SUM(s.Amount) AS TotalSales{box_line}
FROM people pe
JOIN sales s ON pe.SPID = s.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_cond}
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: Nhóm theo `pe.Team`, giữ đủ các chỉ số nhân sự (`COUNT(DISTINCT pe.SPID)`), doanh thu (`SUM(s.Amount)`) và số hộp (`SUM(s.Boxes)`) nếu được hỏi!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b14(*, eff_limit=None, is_singular=None, is_sqlite=None, k=None, q_low=None, top_m=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f" WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""
    calc_avg_price = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if is_sqlite else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"

    is_singular = any(k in q_low for k in ["sản phẩm nào", "mặt hàng nào", "món nào", "cái nào", "lớn nhất", "cao nhất", "nhất"]) and not top_m
    eff_limit = int(top_m.group(1)) if top_m else (1 if is_singular else 10)

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (BIÊN ĐỘ DAO ĐỘNG GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP GIỮA CÁC THỊ TRƯỜNG QUỐC GIA{yr_label}):
WITH ProductCountryPrice AS (
SELECT 
pr.Product AS Product,
g.Geo AS Country,
{calc_avg_price} AS AvgPricePerBox
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID{yr_filter}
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
LIMIT {eff_limit};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÍNH BIÊN ĐỘ DAO ĐỘNG GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP GIỮA CÁC THỊ TRƯỜNG QUỐC GIA!
2. BẮT BUỘC dùng CTE tính đơn giá bán trung bình trên mỗi hộp theo từng cặp (Product, Country) bằng công thức: SUM(Amount) / NULLIF(SUM(Boxes), 0)! TUYỆT ĐỐI KHÔNG dùng cột Cost_per_box vì đó là giá vốn chi phí!
3. Biên độ dao động PriceSpread = MAX(AvgPricePerBox) - MIN(AvgPricePerBox) tính theo từng sản phẩm qua các quốc gia!
4. BẮT BUỘC ORDER BY PriceSpread DESC LIMIT {eff_limit}! TUYỆT ĐỐI KHÔNG TRẢ VỀ TỔNG SỐ HỘP HOẶC DOANH SỐ BÁN CHẠY NHẤT!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b15(*, has_boxes=None, is_sqlite=None, k=None, order_col=None, q_low=None, req_limit=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"])
    measure_col = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"
    order_col = "TotalBoxesSold" if has_boxes else "TotalSales"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} SẢN PHẨM BÁN CHẠY NHẤT{yr_label}):
SELECT 
pr.Product AS Product,
{measure_col}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}
GROUP BY pr.Product
ORDER BY {order_col} DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và products pr ON s.PID = pr.PID! BẮT BUỘC dùng LIMIT {req_limit} theo yêu cầu người dùng!)
"""))

