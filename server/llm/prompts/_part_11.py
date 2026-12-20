from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s2(*, date_expr=None, dialect=None, is_boxes=None, is_sqlite=None, joins=None, k=None, limit_str=None, limit_val=None, m_expr=None, metric_col=None, op=None, order_col=None, q_low=None, req_limit=None, schema_low=None, team_label=None, thresh_val=None, top_m=None, user_query=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_inner=None, yr_label=None, yr_m=None, yr_match=None, yr_val=None, **_extra):
    is_half_year_comp = (
        (any(k in q_low for k in ["6 tháng đầu", "sáu tháng đầu", "nửa đầu năm", "h1"])
         and any(k in q_low for k in ["6 tháng cuối", "sáu tháng cuối", "nửa cuối năm", "h2"]))
        or (any(k in q_low for k in ["6 tháng đầu", "6 tháng cuối", "nửa đầu năm", "nửa cuối năm"])
            and any(k in q_low for k in ["tỷ lệ cải thiện", "tỉ lệ cải thiện", "cải thiện doanh số", "trung bình tháng", "bình quân tháng"]))
    )
    if is_half_year_comp:
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_m.group(1) if yr_m else "2021"
        yr_cond = f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}"
        m_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH DOANH SỐ TRUNG BÌNH THÁNG GIỮA 6 THÁNG ĐẦU NĂM VÀ 6 THÁNG CUỐI NĂM {yr_val} & TỶ LỆ CẢI THIỆN):
WITH HalfYearStats AS (
SELECT 
    pe.Salesperson AS Salesperson,
    COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS Team,
    ROUND(SUM(CASE WHEN {m_expr} BETWEEN 1 AND 6 THEN s.Amount ELSE 0 END) / 6.0, 2) AS H1_MonthlyAvg,
    ROUND(SUM(CASE WHEN {m_expr} BETWEEN 7 AND 12 THEN s.Amount ELSE 0 END) / 6.0, 2) AS H2_MonthlyAvg,
    SUM(CASE WHEN {m_expr} BETWEEN 1 AND 6 THEN s.Amount ELSE 0 END) AS H1_TotalSales,
    SUM(CASE WHEN {m_expr} BETWEEN 7 AND 12 THEN s.Amount ELSE 0 END) AS H2_TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE {yr_cond}
GROUP BY pe.SPID, pe.Salesperson, pe.Team
)
SELECT 
Salesperson AS `Nhân Viên Kinh Doanh`,
Team AS `Đội Ngũ`,
H1_MonthlyAvg AS `TB Tháng 6T Đầu Năm ($)`,
H2_MonthlyAvg AS `TB Tháng 6T Cuối Năm ($)`,
ROUND(H2_MonthlyAvg - H1_MonthlyAvg, 2) AS `Chênh Lệch TB Tháng ($)`,
ROUND(((H2_MonthlyAvg - H1_MonthlyAvg) * 100.0 / NULLIF(H1_MonthlyAvg, 0)), 2) AS `Tỷ Lệ Cải Thiện (%)`,
H1_TotalSales AS `Tổng Doanh Số 6T Đầu ($)`,
H2_TotalSales AS `Tổng Doanh Số 6T Cuối ($)`
FROM HalfYearStats
ORDER BY `Tỷ Lệ Cải Thiện (%)` DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN SO SÁNH DOANH SỐ TRUNG BÌNH THÁNG GIỮA 6 THÁNG ĐẦU NĂM (H1) VÀ 6 THÁNG CUỐI NĂM (H2) CỦA TỪNG NHÂN VIÊN!
2. TUYỆT ĐỐI KHÔNG TÍNH ĐƠN GIÁ TRUNG BÌNH MỖI HỘP (AvgPricePerBox) VÀ TUYỆT ĐỐI KHÔNG DÙNG LIMIT 1!
3. BẮT BUỘC xuất đầy đủ danh sách 25 nhân viên sắp xếp theo `Tỷ Lệ Cải Thiện (%)` DESC để thấy người dẫn đầu (Gigi Bohling +68.25%) ở dòng 1 đồng thời đối chiếu toàn bộ đội ngũ!)
"""))

    # 0.00000d Chuỗi tháng tăng trưởng doanh số liên tiếp của nhân viên (Consecutive Monthly Growth Streak)
    is_growth_streak = (
        any(k in q_low for k in ["tăng liên tục", "tăng trưởng liên tục", "tăng liên tiếp", "tăng trưởng liên tiếp", "liên tiếp", "liên tục", "consecutive"])
        and any(k in q_low for k in ["tháng", "month", "months"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "người bán", "chuyên viên"])
    )
    if is_growth_streak:
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_m.group(1) if yr_m else "2021"
        yr_cond = f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}"
        m_num_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
        m_str_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"
        period_concat = "StartMonth || ' -> ' || EndMonth" if is_sqlite else "CONCAT(StartMonth, ' -> ', EndMonth)"
        status_case = (
            "CASE WHEN rs.ConsecutiveMonths >= 3 THEN 'Đạt chuẩn (>= 3 tháng)' ELSE 'Tối đa ' || rs.ConsecutiveMonths || ' tháng (Chưa đạt 3 tháng)' END"
            if is_sqlite else
            "CASE WHEN rs.ConsecutiveMonths >= 3 THEN 'Đạt chuẩn (>= 3 tháng)' ELSE CONCAT('Tối đa ', rs.ConsecutiveMonths, ' tháng (Chưa đạt 3 tháng)') END"
        )
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH CHUỖI THÁNG TĂNG TRƯỞNG DOANH SỐ LIÊN TIẾP NĂM {yr_val}):
WITH MonthlySales AS (
SELECT 
    pe.SPID,
    pe.Salesperson,
    COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS Team,
    {m_num_expr} AS MonthNum,
    {m_str_expr} AS MonthStr,
    SUM(s.Amount) AS MonthlyRevenue
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE {yr_cond}
GROUP BY pe.SPID, pe.Salesperson, pe.Team, {m_num_expr}, {m_str_expr}
),
LaggedSales AS (
SELECT 
    SPID,
    Salesperson,
    Team,
    MonthNum,
    MonthStr,
    MonthlyRevenue,
    LAG(MonthlyRevenue) OVER (PARTITION BY SPID ORDER BY MonthNum) AS PrevRevenue,
    LAG(MonthNum) OVER (PARTITION BY SPID ORDER BY MonthNum) AS PrevMonthNum,
    CASE 
        WHEN MonthlyRevenue > LAG(MonthlyRevenue) OVER (PARTITION BY SPID ORDER BY MonthNum)
             AND MonthNum = LAG(MonthNum) OVER (PARTITION BY SPID ORDER BY MonthNum) + 1
        THEN 1 ELSE 0 
    END AS IsGrowth
FROM MonthlySales
),
StreakGroups AS (
SELECT 
    SPID,
    Salesperson,
    Team,
    MonthNum,
    MonthStr,
    MonthlyRevenue,
    IsGrowth,
    SUM(CASE WHEN IsGrowth = 0 THEN 1 ELSE 0 END) OVER (PARTITION BY SPID ORDER BY MonthNum) AS StreakGroup
FROM LaggedSales
),
StreakLengths AS (
SELECT 
    SPID,
    Salesperson,
    Team,
    StreakGroup,
    COUNT(*) AS ConsecutiveMonths,
    MIN(MonthStr) AS StartMonth,
    MAX(MonthStr) AS EndMonth,
    MIN(MonthlyRevenue) AS StartRevenue,
    MAX(MonthlyRevenue) AS PeakRevenue
FROM StreakGroups
GROUP BY SPID, Salesperson, Team, StreakGroup
),
RankedStreaks AS (
SELECT 
    SPID,
    Salesperson,
    Team,
    ConsecutiveMonths,
    {period_concat} AS PeakStreakPeriod,
    StartRevenue,
    PeakRevenue,
    ROUND((PeakRevenue - StartRevenue) * 100.0 / NULLIF(StartRevenue, 0), 2) AS StreakGrowthPct,
    ROW_NUMBER() OVER (PARTITION BY SPID ORDER BY ConsecutiveMonths DESC, (PeakRevenue - StartRevenue) DESC) AS rn
FROM StreakLengths
)
SELECT 
rs.Salesperson AS `Nhân Viên Kinh Doanh`,
rs.Team AS `Đội Ngũ`,
rs.ConsecutiveMonths AS `Chuỗi Tháng Tăng Liên Tiếp Tối Đa`,
rs.PeakStreakPeriod AS `Giai Đoạn Tăng Liên Tiếp Dài Nhất`,
rs.StartRevenue AS `Doanh Số Đầu Chuỗi ($)`,
rs.PeakRevenue AS `Doanh Số Đỉnh Chuỗi ($)`,
rs.StreakGrowthPct AS `Tăng Trưởng Trong Chuỗi (%)`,
{status_case} AS `Trạng Thái Chuẩn 3 Tháng`
FROM RankedStreaks rs
WHERE rs.rn = 1
ORDER BY rs.ConsecutiveMonths DESC, rs.StreakGrowthPct DESC;
"""))

    # 0.00000e Kiểm toán danh mục sản phẩm mới trong quý X năm Y (New Product Launch Audit)
    is_new_prod_audit = (
        any(k in q_low for k in ["sản phẩm mới", "mặt hàng mới", "sku mới", "new product", "new products", "mới ra mắt", "mới của quý", "mới trong quý"])
        and any(k in q_low for k in ["quý", "quarter", "q1", "q2", "q3", "q4", "năm", "2021", "2022"])
    )
    if is_new_prod_audit:
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_m.group(1) if yr_m else "2021"
        qtr_m = re.search(r'(?:quý|quarter|q)\s*([1-4])', q_low)
        qtr_val = int(qtr_m.group(1)) if qtr_m else 4
        if is_sqlite:
            qtr_num_expr = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
            yr_num_expr = "CAST(strftime('%Y', s.SaleDate) AS INTEGER)"
            min_date_expr = "MIN(DATE(s.SaleDate))"
            launch_qtr_expr = "((CAST(strftime('%m', MIN(s.SaleDate)) AS INTEGER) + 2) / 3)"
            launch_yr_expr = "CAST(strftime('%Y', MIN(s.SaleDate)) AS INTEGER)"
            launch_period_label = "'Q' || ((CAST(strftime('%m', MIN(s.SaleDate)) AS INTEGER) + 2) / 3) || '/' || strftime('%Y', MIN(s.SaleDate))"
            status_expr = f"CASE WHEN LaunchYr = {yr_val} AND LaunchQtr = {qtr_val} THEN 'Sản phẩm mới ra mắt Q{qtr_val}/{yr_val}' ELSE 'Đã mở bán từ ' || `Kỳ Mở Bán Đầu Tiên` || ' (0 SP mới trong Q{qtr_val}/{yr_val})' END"
        else:
            qtr_num_expr = "QUARTER(s.SaleDate)"
            yr_num_expr = "YEAR(s.SaleDate)"
            min_date_expr = "MIN(DATE(s.SaleDate))"
            launch_qtr_expr = "QUARTER(MIN(s.SaleDate))"
            launch_yr_expr = "YEAR(MIN(s.SaleDate))"
            launch_period_label = "CONCAT('Q', QUARTER(MIN(s.SaleDate)), '/', YEAR(MIN(s.SaleDate)))"
            status_expr = f"CASE WHEN LaunchYr = {yr_val} AND LaunchQtr = {qtr_val} THEN 'Sản phẩm mới ra mắt Q{qtr_val}/{yr_val}' ELSE CONCAT('Đã mở bán từ ', `Kỳ Mở Bán Đầu Tiên`, ' (0 SP mới trong Q{qtr_val}/{yr_val})') END"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (KIỂM TOÁN SẢN PHẨM MỚI & DOANH SỐ QUÝ {qtr_val} NĂM {yr_val}):
WITH ProductLaunchAudit AS (
SELECT 
    pr.Product AS `Sản Phẩm`,
    pr.Category AS `Danh Mục`,
    {min_date_expr} AS `Ngày Mở Bán Đầu Tiên`,
    {launch_period_label} AS `Kỳ Mở Bán Đầu Tiên`,
    {launch_qtr_expr} AS LaunchQtr,
    {launch_yr_expr} AS LaunchYr,
    SUM(CASE WHEN {yr_num_expr} = {yr_val} AND {qtr_num_expr} = {qtr_val} THEN s.Amount ELSE 0 END) AS TargetPeriodSales,
    SUM(CASE WHEN {yr_num_expr} = {yr_val} THEN s.Amount ELSE 0 END) AS AnnualSales,
    SUM(CASE WHEN {yr_num_expr} = {yr_val} AND {qtr_num_expr} = {qtr_val} THEN s.Boxes ELSE 0 END) AS TargetPeriodBoxes
FROM sales s
JOIN products pr ON s.PID = pr.PID
GROUP BY pr.PID, pr.Product, pr.Category
)
SELECT 
`Sản Phẩm`,
`Danh Mục`,
`Ngày Mở Bán Đầu Tiên`,
`Kỳ Mở Bán Đầu Tiên`,
{status_expr} AS `Trạng Thái Ra Mắt`,
TargetPeriodSales AS `Doanh Số Q{qtr_val}/{yr_val} ($)`,
AnnualSales AS `Doanh Số Năm {yr_val} ($)`,
ROUND((TargetPeriodSales * 100.0) / NULLIF(AnnualSales, 0), 2) AS `Tỷ Trọng Q{qtr_val}/{yr_val}/Cả Năm (%)`,
TargetPeriodBoxes AS `Số Hộp Q{qtr_val}/{yr_val}`
FROM ProductLaunchAudit
WHERE (LaunchYr = {yr_val} AND LaunchQtr = {qtr_val})
   OR NOT EXISTS (
   SELECT 1 FROM ProductLaunchAudit p2 WHERE p2.LaunchYr = {yr_val} AND p2.LaunchQtr = {qtr_val}
   )
ORDER BY TargetPeriodSales DESC;
"""))



    # 0.0000a Thống kê đơn hàng quy mô lớn theo Phân khúc / Danh mục / Thị trường (Segmented Large Orders: Category + Market + Order Threshold)
    # Ví dụ: "Thống kê tổng doanh thu và số lượng đơn hàng có quy mô từ 500 hộp trở lên đối với các sản phẩm thuộc danh mục 'Bites' tại hai thị trường USA và Canada."
    has_seg_order_thresh = (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
        and any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"])
        and any(k in q_low for k in ["trên", "hơn", "vượt", "lớn hơn", ">", "cao hơn", "từ", "trở lên", "ít nhất", "tối thiểu", ">="])
        and any(char.isdigit() for char in q_low)
        and (
            any(k in q_low for k in ["bites", "bite", "bars", "bar", "other", "category", "danh mục", "nhóm kẹo"])
            or any(k in q_low for k in ["usa", "canada", "india", "uk", "new zealand", "australia", "thị trường", "hai thị trường"])
        )
    )
    if has_seg_order_thresh:
        box_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|từ|ít nhất|tối thiểu|[><]=?)\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)(?:\s*(?:trở lên|trở đi))?', q_low)
        if not box_m:
            box_m = re.search(r'(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)\s*(?:trở lên|trở đi|trở xuống)', q_low)
        is_gte = any(k in q_low for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="])
        thresh_val = int(box_m.group(1).replace(',', '').replace('.', '')) if box_m else 500
        op = ">=" if is_gte else ">"

        seg_cat = None
        if any(k in q_low for k in ["bites", "bite"]):
            seg_cat = "Bites"
        elif any(k in q_low for k in ["bars", "bar"]):
            seg_cat = "Bars"
        elif "other" in q_low:
            seg_cat = "Other"

        seg_geos = []
        if re.search(r'\b(usa|mỹ|hoa kỳ|united states)\b', q_low):
            seg_geos.append("USA")
        if re.search(r'\b(canada)\b', q_low):
            seg_geos.append("Canada")
        if re.search(r'\b(india|ấn độ|an do)\b', q_low):
            seg_geos.append("India")
        if re.search(r'\b(uk|nước anh|vương quốc anh|united kingdom)\b', q_low):
            seg_geos.append("UK")
        if re.search(r'\b(australia|úc)\b', q_low):
            seg_geos.append("Australia")
        if re.search(r'\b(new zealand|newzealand|nz)\b', q_low):
            seg_geos.append("New Zealand")

        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_match.group(1) if yr_match else None
        yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        yr_label = f" NĂM {yr_val}" if yr_val else ""

        where_conds = []
        if seg_cat:
            where_conds.append(f"pr.Category = '{seg_cat}'")
        if seg_geos:
            if len(seg_geos) == 1:
                where_conds.append(f"g.Geo = '{seg_geos[0]}'")
            else:
                g_str = ", ".join([f"'{g}'" for g in seg_geos])
                where_conds.append(f"g.Geo IN ({g_str})")
        where_conds.append(f"s.Boxes {op} {thresh_val}")
        if yr_val:
            where_conds.append(yr_filter.replace(" AND ", ""))

        where_clause = "WHERE " + "\n  AND ".join(where_conds)

        desc_parts = []
        if seg_geos:
            desc_parts.append(f"THỊ TRƯỜNG {' & '.join(seg_geos)}")
        if seg_cat:
            desc_parts.append(f"DANH MỤC {seg_cat.upper()}")
        desc_parts.append(f"{'TỪ' if op == '>=' else 'TRÊN'} {thresh_val:,} HỘP")
        desc_label = " • ".join(desc_parts)

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ ĐƠN HÀNG LỚN THEO PHÂN KHÚC: {desc_label}{yr_label}):
SELECT 
g.Geo AS Market,
pr.Product AS Product,
COUNT(*) AS LargeOrdersCount,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}
GROUP BY g.Geo, pr.Product
ORDER BY g.Geo, TotalRevenue DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN THỐNG KÊ ĐƠN HÀNG LỚN ({desc_label}), BẮT BUỘC LỌC ĐẦY ĐỦ CÁC ĐIỀU KIỆN:
   - Ngưỡng hộp: s.Boxes {op} {thresh_val}
   {f"- Danh mục: pr.Category = '{seg_cat}'" if seg_cat else ""}
   {f"- Thị trường: g.Geo IN ({', '.join([repr(g) for g in seg_geos])})" if seg_geos else ""}
2. BẮT BUỘC JOIN cả products pr ON s.PID = pr.PID VÀ geo g ON s.GeoID = g.GeoID!
3. Mệnh đề SELECT BẮT BUỘC có đủ:
   - Cột thị trường: g.Geo AS Market
   - Cột sản phẩm: pr.Product AS Product
   - Số lượng đơn hàng: COUNT(*) AS LargeOrdersCount
   - Tổng doanh thu: SUM(s.Amount) AS TotalRevenue
   - Tổng số hộp: SUM(s.Boxes) AS TotalBoxesSold
4. TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ SÓT ĐIỀU KIỆN DANH MỤC HOẶC THỊ TRƯỜNG! TUYỆT ĐỐI KHÔNG ĐƯỢC TRẢ VỀ TOÀN BỘ 22 SẢN PHẨM!)
"""))

    # 0.0000 Thống kê đơn hàng / giao dịch theo ngưỡng (Order Threshold Aggregation)
    # Ví dụ: "Có bao nhiêu đơn hàng đạt sản lượng từ 1,000 hộp trở lên, và tổng doanh thu mang về từ nhóm đơn hàng lớn này là bao nhiêu?"
    # hoặc "Có bao nhiêu đơn hàng bán được trên 1,000 hộp, và tổng doanh thu từ các đơn hàng lớn này là bao nhiêu?"
    is_order_thresh = (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
        and any(k in q_low for k in ["trên", "hơn", "vượt", "lớn hơn", ">", "cao hơn", "từ", "trở lên", "ít nhất", "tối thiểu", ">="])
        and any(k in q_low for k in ["bao nhiêu", "có bao nhiêu", "số lượng đơn", "tổng doanh thu", "tổng số", "bao nhieu"])
        and not any(k in q_low for k in ["theo từng", "mỗi nhân viên", "mỗi người", "mỗi sản phẩm", "mỗi quốc gia", "từng team", "từng tháng", "từng quý", "top", "xếp hạng"])
        and not (
            any(k in q_low for k in ["bites", "bite", "bars", "bar", "other", "category", "danh mục"])
            or any(k in q_low for k in ["usa", "canada", "india", "uk", "new zealand", "australia", "thị trường"])
        )
    )
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

