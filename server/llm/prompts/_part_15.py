from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b9(*, is_lowest=None, k=None, q_low=None, **_extra):
    is_lowest = any(k in q_low for k in ["thấp nhất", "ít nhất", "kém nhất", "nhỏ nhất", "lowest", "least", "bottom"])
    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    
    order_dir = "ASC" if is_lowest else "DESC"
    team_order_metric = "TotalBoxesSold" if has_boxes else "TotalSales"
    product_rank_metric = "SUM(s.Boxes)" if has_boxes else "SUM(s.Amount)"
    team_desc = "THẤP NHẤT" if is_lowest else "CAO NHẤT"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TEAM KINH DOANH CÓ DOANH SỐ/HỘP {team_desc} VÀ SẢN PHẨM CHỦ LỰC):
WITH TeamSummary AS (
SELECT 
pe.Team,
SUM(s.Boxes) AS TotalBoxesSold,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY {team_order_metric} {order_dir}
LIMIT 1
),
TeamProductSales AS (
SELECT 
pe.Team,
pr.Product,
SUM(s.Boxes) AS ProductBoxesSold,
SUM(s.Amount) AS ProductSales,
DENSE_RANK() OVER (PARTITION BY pe.Team ORDER BY {product_rank_metric} DESC) AS ProductRank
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
JOIN TeamProductSales tps ON ts.Team = tps.Team AND tps.ProductRank = 1;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÌM TEAM KINH DOANH ({team_desc}) KẾT HỢP XÁC ĐỊNH SẢN PHẨM CHỦ LỰC CỦA TEAM ĐÓ!
2. Tuân thủ mô hình 2 CTE:
   - CTE 1 (TeamSummary): Tính tổng số hộp và doanh thu theo pe.Team, ORDER BY {team_order_metric} {order_dir} LIMIT 1 để tìm ra Team mục tiêu!
   - CTE 2 (TeamProductSales): Lấy các sản phẩm mà Team đó đã bán, dùng DENSE_RANK() OVER (PARTITION BY pe.Team ORDER BY {product_rank_metric} DESC) AS ProductRank!
3. Mệnh đề SELECT cuối cùng JOIN giữa TeamSummary và TeamProductSales ON ts.Team = tps.Team AND tps.ProductRank = 1!
4. TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ SÓT CỘT SẢN PHẨM CHỦ LỰC FlagshipProduct!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b10(*, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH TỔNG DOANH SỐ VÀ SỐ LƯỢNG HỘP BÁN RA GIỮA CÁC TEAM KINH DOANH{yr_label}):
SELECT 
pe.Team AS Team,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold,
ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS AvgPricePerBox
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_filter}
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN SO SÁNH GIỮA CÁC TEAM KINH DOANH (BẢNG people, CỘT pe.Team), TUYỆT ĐỐI CẤM NHÓM THEO SẢN PHẨM (products) HAY QUỐC GIA (geo)!
2. BẮT BUỘC JOIN giữa sales s VÀ people pe ON s.SPID = pe.SPID!
3. BẮT BUỘC TÍNH CẢ 2 CHỈ SỐ: Tổng doanh số SUM(s.Amount) AS TotalSales VÀ Số lượng hộp bán ra SUM(s.Boxes) AS TotalBoxesSold!
4. Lọc bỏ các dòng Team rỗng: WHERE pe.Team != '' AND pe.Team IS NOT NULL!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b11(*, k=None, q_low=None, req_limit=None, top_m=None, **_extra):
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else 10
    is_margin_focus = any(k in q_low for k in ["tỷ suất", "tỉ suất", "margin", "%", "phần trăm"])
    order_target = "ProfitMargin" if is_margin_focus else "ProfitPerBox"
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ SUẤT LỢI NHUẬN / LỢI NHUẬN TRUNG BÌNH TRÊN MỖI HỘP):
SELECT 
pr.Product AS Product,
pr.Category AS Category,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS ProfitMargin,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) / SUM(s.Boxes), 2) AS ProfitPerBox,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.Product, pr.Category
ORDER BY {order_target} DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC: 
1. Tỷ suất lợi nhuận % = ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS ProfitMargin.
2. Lợi nhuận mỗi hộp = ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) / SUM(s.Boxes), 2) AS ProfitPerBox.
3. TUYỆT ĐỐI KHÔNG chỉ SELECT cột Cost_per_box và ORDER BY Cost_per_box vì Cost_per_box là GIÁ VỐN chứ không phải lợi nhuận hay tỷ suất lợi nhuận!
4. BẮT BUỘC JOIN giữa sales s và products pr ON s.PID = pr.PID!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b12(*, is_sqlite=None, q_low=None, schema_low=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else "2021"
    is_sqlite_hint = is_sqlite or "sqlite" in schema_low
    qtr_calc = "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite_hint else "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    yr_filter = f"WHERE pe.Team != '' AND pe.Team IS NOT NULL AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite_hint else f"WHERE pe.Team != '' AND pe.Team IS NOT NULL AND YEAR(s.SaleDate) = {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỐC ĐỘ TĂNG TRƯỞNG DOANH SỐ TỪNG TEAM QUA TỪNG QUÝ NĂM {yr_val}):
WITH QuarterlyTeamSales AS (
SELECT 
pe.Team AS `Đội Ngũ`,
{qtr_calc} AS `Quý`,
SUM(s.Amount) AS `Doanh Thu ($)`
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}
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
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÍNH TỐC ĐỘ TĂNG TRƯỞNG DOANH THU THEO TỪNG QUÝ CỦA TỪNG TEAM KINH DOANH TRONG NĂM {yr_val}.
2. TUYỆT ĐỐI KHÔNG TỔNG HỢP GỘP CẢ NĂM (GROUP BY pe.Team đơn thuần) VÌ SẼ BỊ MẤT DỮ LIỆU CÁC QUÝ (Q1 ĐẾN Q4)!
3. TUYỆT ĐỐI KHÔNG BỎ QUÊN MỆNH ĐỀ LỌC pe.Team != '' AND pe.Team IS NOT NULL!
4. BẮT BUỘC dùng CTE tính doanh thu từng quý cho từng Team (`GROUP BY pe.Team, Quý`), sau đó dùng LAG() OVER (PARTITION BY `Đội Ngũ` ORDER BY `Quý` ASC) để tính Tốc Độ Tăng Trưởng (%) so với quý liền trước!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b13(*, is_sqlite=None, q_low=None, thresh_val=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else "2022"
    thresh_match = re.search(r'(?:trên|vượt|tối thiểu|>=|>|đạt)\s*([0-9.,]+)\s*(?:usd|\$|k|nghìn|ngàn|đô)?', q_low)
    thresh_val = 50000
    if thresh_match:
        raw_num = thresh_match.group(1).replace(",", "").replace(".", "")
        try:
            val = float(raw_num)
            if "k" in q_low and val < 1000:
                val *= 1000
            if val > 0:
                thresh_val = int(val)
        except Exception:
            thresh_val = 50000

    yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
    qtr_calc = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(s.SaleDate)"
    sub_yr_filter = f"WHERE strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(SaleDate) = {yr_val}"
    sub_qtr_calc = "((CAST(strftime('%m', SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(SaleDate)"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TÌM SẢN PHẨM LUÔN ĐẠT DOANH SỐ TRÊN {thresh_val:,} USD TẤT CẢ CÁC QUÝ NĂM {yr_val}):
WITH ProductQuarterlySales AS (
SELECT 
p.PID,
p.Product,
p.Category,
SUM(CASE WHEN {qtr_calc} = 1 THEN s.Amount ELSE 0 END) AS Q1_Revenue,
SUM(CASE WHEN {qtr_calc} = 2 THEN s.Amount ELSE 0 END) AS Q2_Revenue,
SUM(CASE WHEN {qtr_calc} = 3 THEN s.Amount ELSE 0 END) AS Q3_Revenue,
SUM(CASE WHEN {qtr_calc} = 4 THEN s.Amount ELSE 0 END) AS Q4_Revenue,
SUM(s.Amount) AS TotalAnnualRevenue
FROM products p
JOIN sales s ON p.PID = s.PID
{yr_filter}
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
WHERE Q1_Revenue > {thresh_val}
  AND (Q2_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales {sub_yr_filter}) < 2)
  AND (Q3_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales {sub_yr_filter}) < 3)
  AND (Q4_Revenue > {thresh_val} OR (SELECT COUNT(DISTINCT {sub_qtr_calc}) FROM sales {sub_yr_filter}) < 4)
ORDER BY TotalAnnualRevenue DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÌM SẢN PHẨM (Product) DUY TRÌ DOANH SỐ THEO QUÝ, TUYỆT ĐỐI CẤM GROUP BY MỖI CỘT Quarter ĐỂ TÍNH DOANH THU TOÀN CÔNG TY!
2. BẮT BUỘC SELECT đầy đủ các cột: Product, Category, Q1_Revenue, Q2_Revenue, Q3_Revenue, Q4_Revenue, TotalAnnualRevenue!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b14(*, date_expr=None, is_sqlite=None, k=None, metric_col=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_c = match_chocolates_specific_country(q_low)
    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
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
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THỊ TRƯỜNG {specific_c.upper()} QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
{metric_col}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Lọc đúng thị trường g.Geo = '{specific_c}'! GROUP BY Month và ORDER BY Month ASC để trả về đúng 12 tháng liên tục của riêng thị trường này và vẽ biểu đồ đường Line chart! TUYỆT ĐỐI KHÔNG GROUP BY Country hoặc trả về các quốc gia khác!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b15(*, date_expr=None, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO TỪNG QUỐC GIA QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
g.Geo AS Country,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY Month, Country
ORDER BY Month ASC, TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: TUYỆT ĐỐI CẤM DÙNG CTE `WITH ...`! BẮT BUỘC dùng SELECT trực tiếp JOIN giữa sales s và geo g ON s.GeoID = g.GeoID! Dùng {date_expr} AS Month làm trục thời gian và g.Geo AS Country để vẽ biểu đồ đa đường so sánh!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b16(*, date_expr=None, is_sqlite=None, k=None, metric_col=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_prod = match_chocolates_specific_product(q_low)
    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    metric_col = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"
    escaped_prod = specific_prod.replace("'", "''")
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE pr.Product = '{escaped_prod}' AND strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE pr.Product = '{escaped_prod}' AND YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"
    else:
        yr_filter = f"WHERE pr.Product = '{escaped_prod}'\n"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH SỐ SẢN PHẨM {specific_prod.upper()} QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
{metric_col}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Lọc đúng sản phẩm bằng pr.Product = '{escaped_prod}'! BẮT BUỘC CHỈ GROUP BY Month, TUYỆT ĐỐI KHÔNG GROUP BY Product! ORDER BY Month ASC để trả về đúng 12 tháng liên tục của sản phẩm này và vẽ biểu đồ đường Line chart!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b17(*, date_expr=None, is_sqlite=None, k=None, metric_col=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_pers = match_chocolates_specific_person(q_low)
    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    metric_col = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"
    escaped_pers = specific_pers.replace("'", "''")
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE pe.Salesperson = '{escaped_pers}' AND strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE pe.Salesperson = '{escaped_pers}' AND YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"
    else:
        yr_filter = f"WHERE pe.Salesperson = '{escaped_pers}'\n"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH SỐ CỦA NHÂN VIÊN {specific_pers.upper()} QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
{metric_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: Lọc đúng nhân viên bằng pe.Salesperson = '{escaped_pers}'! BẮT BUỘC CHỈ GROUP BY Month, TUYỆT ĐỐI KHÔNG GROUP BY Salesperson! ORDER BY Month ASC để trả về đúng 12 tháng liên tục của nhân viên này và vẽ biểu đồ đường Line chart!)
"""))

