from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b1(*, is_geo=None, is_sqlite=None, is_team=None, k=None, op=None, q_low=None, top_m=None, where_clause=None, yr_match=None, **_extra):
    qtr_matches = re.findall(r'(?:quý|q)\s*([1-4])(?:[/\s]*(?:năm\s*)?(20\d{2}))?', q_low)
    q1_val = int(qtr_matches[0][0]) if len(qtr_matches) >= 1 else 1
    q2_val = int(qtr_matches[1][0]) if len(qtr_matches) >= 2 else 2

    # Nếu câu hỏi dạng "giữa quý 1 và quý 2" hoặc "từ quý 1 đến quý 2" hoặc q1 < q2: quý gốc là q1, quý so sánh là q2
    if any(k in q_low for k in ["giữa", "từ"]) or q1_val < q2_val:
        base_q = min(q1_val, q2_val)
        target_q = max(q1_val, q2_val)
    else:
        target_q = q1_val
        base_q = q2_val

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    target_yr = yr_match.group(1) if yr_match else "2021"
    base_yr = target_yr

    # Top N hoặc Ngưỡng tăng trưởng %
    top_m = re.search(r'top\s*(\d+)', q_low)
    pct_m = re.search(r'(?:trên|hơn|vượt|ít nhất|tối thiểu|>|>=)?\s*(\d+(?:\.\d+)?)\s*%', q_low)
    threshold_val = float(pct_m.group(1)) if pct_m else 20.0

    op = ">"
    if any(k in q_low for k in ["ít nhất", "tối thiểu", ">="]):
        op = ">="
    elif any(k in q_low for k in ["dưới", "thấp hơn", "<"]):
        op = "<"

    # Xác định đối tượng phân tích: Nhân sự (Salesperson), Sản phẩm (Product), Team, hay Quốc gia (Geo)
    is_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "món", "kẹo", "socola"])
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_product
    is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "geo", "country"]) and not is_product and not is_team

    if is_product:
        entity_cols = "pr.Product AS Product, pr.Category AS Category"
        entity_dim = "Product, Category"
        join_clause = "JOIN products pr ON s.PID = pr.PID"
        group_clause = "pr.PID, pr.Product, pr.Category"
        entity_label = "SẢN PHẨM"
    elif is_team:
        entity_cols = "pe.Team AS Team"
        entity_dim = "Team"
        join_clause = "JOIN people pe ON s.SPID = pe.SPID\n    WHERE pe.Team != '' AND pe.Team IS NOT NULL"
        group_clause = "pe.Team"
        entity_label = "TEAM / ĐỘI NGŨ"
    elif is_geo:
        entity_cols = "g.Geo AS Country"
        entity_dim = "Country"
        join_clause = "JOIN geo g ON s.GeoID = g.GeoID"
        group_clause = "g.GeoID, g.Geo"
        entity_label = "THỊ TRƯỜNG / QUỐC GIA"
    else:
        entity_cols = "pe.Salesperson AS Salesperson, pe.Team AS Team"
        entity_dim = "Salesperson, Team"
        join_clause = "JOIN people pe ON s.SPID = pe.SPID"
        group_clause = "pe.SPID, pe.Salesperson, pe.Team"
        entity_label = "NHÂN SỰ BÁN HÀNG"

    q_base_col = f"Q{base_q}_Sales"
    q_target_col = f"Q{target_q}_Sales"

    if is_sqlite:
        base_case = f"ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '{base_yr}' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {base_q} THEN s.Amount ELSE 0 END), 2)"
        target_case = f"ROUND(SUM(CASE WHEN strftime('%Y', s.SaleDate) = '{target_yr}' AND ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {target_q} THEN s.Amount ELSE 0 END), 2)"
    else:
        base_case = f"ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = {base_yr} AND QUARTER(s.SaleDate) = {base_q} THEN s.Amount ELSE 0 END), 2)"
        target_case = f"ROUND(SUM(CASE WHEN YEAR(s.SaleDate) = {target_yr} AND QUARTER(s.SaleDate) = {target_q} THEN s.Amount ELSE 0 END), 2)"

    if top_m:
        limit_num = int(top_m.group(1))
        where_clause = ""
        order_clause = f"ORDER BY GrowthPct DESC LIMIT {limit_num}"
        intent_header = f"TOP {limit_num} {entity_label} CÓ TĂNG TRƯỞNG DOANH SỐ MẠNH NHẤT GIỮA QUÝ {base_q} VÀ QUÝ {target_q} NĂM {target_yr}"
    else:
        where_clause = f"WHERE {q_base_col} > 0 \n  AND (({q_target_col} - {q_base_col}) / {q_base_col}) * 100.0 {op} {threshold_val}\n"
        order_clause = "ORDER BY GrowthPct DESC"
        intent_header = f"{entity_label} CÓ DOANH SỐ QUÝ {target_q}/{target_yr} TĂNG TRƯỞNG {op} {threshold_val}% SO VỚI QUÝ {base_q}/{base_yr}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI ({intent_header}):
WITH QuarterlySales AS (
SELECT 
{entity_cols},
{base_case} AS {q_base_col},
{target_case} AS {q_target_col}
FROM sales s
{join_clause}
GROUP BY {group_clause}
)
SELECT 
{entity_dim},
{q_base_col},
{q_target_col},
ROUND({q_target_col} - {q_base_col}, 2) AS AbsoluteGrowth,
ROUND((({q_target_col} - {q_base_col}) / NULLIF({q_base_col}, 0)) * 100.0, 2) AS GrowthPct
FROM QuarterlySales
{where_clause}{order_clause};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÌM {entity_label} CÓ TĂNG TRƯỞNG GIỮA 2 KỲ QUÝ CỤ THỂ, TUYỆT ĐỐI CẤM GROUP BY MỖI CỘT Quarter ĐỂ TÍNH DOANH THU TOÀN CÔNG TY!
2. Tuân thủ CTE tính doanh thu của từng thực thể ở 2 quý: Quý {base_q}/{base_yr} ({q_base_col}) và Quý {target_q}/{target_yr} ({q_target_col})!
3. Tính mức tăng tuyệt đối AbsoluteGrowth = ({q_target_col} - {q_base_col}) và tỷ lệ phần trăm GrowthPct = (({q_target_col} - {q_base_col}) / {q_base_col}) * 100.0!
4. Sắp xếp ORDER BY GrowthPct DESC!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b2(*, is_sqlite=None, q_low=None, qtr_expr=None, qtr_num_expr=None, yr_cond=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else "2021"
    yr_cond = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
    qtr_expr = (
        "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        if is_sqlite else
        "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    )
    qtr_num_expr = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)" if is_sqlite else "QUARTER(s.SaleDate)"
    cast_delta = "CAST(MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS INTEGER) - CAST(MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS INTEGER)" if is_sqlite else "CAST(MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS SIGNED) - CAST(MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS SIGNED)"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XẾP HẠNG SẢN PHẨM THEO DOANH SỐ TỪNG QUÝ NĂM {yr_val} & SO SÁNH THỨ HẠNG):
WITH QuarterlyProductSales AS (
SELECT 
pr.Product,
{qtr_expr} AS Quarter,
{qtr_num_expr} AS QtrNum,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_cond}
GROUP BY pr.Product, Quarter, QtrNum
),
QuarterlyRanks AS (
SELECT 
Product,
Quarter,
QtrNum,
TotalSales,
DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC) AS ProductRank
FROM QuarterlyProductSales
),
PivotRanks AS (
SELECT 
Product,
MAX(CASE WHEN QtrNum = 1 THEN ProductRank END) AS Q1_Rank,
MAX(CASE WHEN QtrNum = 2 THEN ProductRank END) AS Q2_Rank,
MAX(CASE WHEN QtrNum = 3 THEN ProductRank END) AS Q3_Rank,
MAX(CASE WHEN QtrNum = 4 THEN ProductRank END) AS Q4_Rank,
MAX(CASE WHEN QtrNum = 1 THEN TotalSales END) AS Q1_Sales,
MAX(CASE WHEN QtrNum = 2 THEN TotalSales END) AS Q2_Sales,
MAX(CASE WHEN QtrNum = 3 THEN TotalSales END) AS Q3_Sales,
MAX(CASE WHEN QtrNum = 4 THEN TotalSales END) AS Q4_Sales,
SUM(TotalSales) AS TotalAnnualSales,
({cast_delta}) AS RankDelta
FROM QuarterlyRanks
GROUP BY Product
),
RankExtremes AS (
SELECT 
MAX(RankDelta) AS MaxGain,
MIN(RankDelta) AS MaxDrop
FROM PivotRanks
)
SELECT 
p.Product,
p.Q1_Rank,
p.Q2_Rank,
p.Q3_Rank,
p.Q4_Rank,
p.RankDelta AS RankChange,
CASE 
WHEN p.RankDelta = e.MaxGain THEN 'Tăng hạng mạnh nhất'
WHEN p.RankDelta = e.MaxDrop THEN 'Giảm hạng mạnh nhất'
WHEN p.Q1_Rank <= 5 AND p.Q2_Rank <= 5 AND p.Q3_Rank <= 5 AND p.Q4_Rank <= 5 THEN 'Luôn trong Top 5'
ELSE 'Bình thường'
END AS PerformanceStatus,
p.TotalAnnualSales
FROM PivotRanks p
CROSS JOIN RankExtremes e
ORDER BY p.RankDelta DESC, p.TotalAnnualSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN XẾP HẠNG TỪNG SẢN PHẨM QUA CÁC QUÝ, TUYỆT ĐỐI CẤM GROUP BY MỖI CỘT Quarter ĐỂ TÍNH DOANH THU TOÀN CÔNG TY!
2. Tuân thủ 3 Quy tắc Phân rã Nghiệp vụ bằng CTE:
   - CTE 1 (QuarterlyProductSales): Tính SUM(s.Amount) AS TotalSales theo pr.Product và từng quý năm {yr_val}!
   - CTE 2 (QuarterlyRanks): Dùng DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC) AS ProductRank để xếp hạng độc lập từng quý!
   - CTE 3 (PivotRanks): Pivot Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank và tính độ lệch thứ hạng! LƯU Ý: Trong MySQL BẮT BUỘC dùng CAST(... AS SIGNED) để không bị lỗi unsigned underflow 1690!
   - CTE 4 (RankExtremes): Xác định mức tăng hạng tối đa (MaxGain) và giảm hạng tối đa (MaxDrop)!
3. MỆNH ĐỀ SELECT BẮT BUỘC xuất các cột: Product, Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank, RankChange, PerformanceStatus, TotalAnnualSales!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b3(*, is_sqlite=None, k=None, metric_col=None, q_low=None, qtr_expr=None, team_label=None, where_clause=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, yr_where=None, **_extra):
    specific_country = match_chocolates_specific_country(q_low)

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_where = (f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""
    qtr_expr = (
        "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        if is_sqlite else
        "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
    )

    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    metric_col = "SUM(s.Boxes) AS TotalBoxesSold" if has_boxes else "SUM(s.Amount) AS TotalSales"

    if specific_country and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson"]):
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THỊ TRƯỜNG {specific_country.upper()} THEO TỪNG QUÝ{yr_label}):
SELECT 
{qtr_expr} AS Quarter,
{metric_col}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = '{specific_country}'{yr_filter}
GROUP BY Quarter
ORDER BY Quarter ASC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC dùng {qtr_expr} AS Quarter! Lọc quốc gia bằng g.Geo = '{specific_country}'! GROUP BY Quarter và ORDER BY Quarter ASC để trả về đầy đủ các quý và vẽ biểu đồ đường Line chart! TUYỆT ĐỐI KHÔNG dùng MAX(s.SaleDate)!)
"""))
    elif any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and any(k in q_low for k in ["từng quốc gia", "từng thị trường", "các quốc gia", "mỗi quốc gia"]):
        where_clause = f"{yr_where}\n" if yr_where else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO TỪNG QUỐC GIA QUA CÁC QUÝ{yr_label}):
SELECT 
{qtr_expr} AS Quarter,
g.Geo AS Country,
{metric_col}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY Quarter, Country
ORDER BY Quarter ASC, TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC dùng {qtr_expr} AS Quarter và g.Geo AS Country! GROUP BY Quarter, Country!)
"""))
    elif any(k in q_low for k in ["team", "đội ngũ", "yummies", "delish", "jucies"]):
        specific_team = "Yummies" if "yummies" in q_low else ("Delish" if "delish" in q_low else ("Jucies" if "jucies" in q_low else None))
        if specific_team:
            team_filter = f"WHERE pe.Team = '{specific_team}'{yr_filter}"
            team_label = f"TEAM {specific_team.upper()}"
        else:
            team_filter = f"WHERE pe.Team != ''{yr_filter}"
            team_label = "TỪNG TEAM"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU {team_label} THEO TỪNG QUÝ{yr_label}):
SELECT 
{qtr_expr} AS Quarter,
{metric_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{team_filter}
GROUP BY Quarter
ORDER BY Quarter ASC;
"""))
    else:
        where_clause = f"{yr_where}\n" if yr_where else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU TOÀN CÔNG TY THEO TỪNG QUÝ{yr_label}):
SELECT 
{qtr_expr} AS Quarter,
{metric_col}
FROM sales s
{where_clause}GROUP BY Quarter
ORDER BY Quarter ASC;
(CẢNH BÁO BẮT BUỘC: Dùng {qtr_expr} AS Quarter! GROUP BY Quarter và ORDER BY Quarter ASC!)
"""))


def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s6(*, amt_m=None, box_m=None, calc_avg=None, cond_expr=None, cond_label=None, date_expr=None, desc_label=None, desc_parts=None, eff_limit=None, escaped_pers=None, has_boxes=None, has_sales=None, is_boxes=None, is_geo=None, is_lowest=None, is_person=None, is_singular=None, is_sqlite=None, is_team=None, joins=None, k=None, limit_clause=None, limit_label=None, limit_str=None, limit_val=None, m_expr=None, metric_col=None, order_col=None, order_dir=None, q_low=None, qtr_val=None, raw_val=None, req_limit=None, seg_cat=None, sort_dir=None, specific_c=None, specific_pers=None, specific_team=None, team_label=None, thresh_val=None, tm=None, top_m=None, where_clause=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    is_monthly_spread_q = (
        any(k in q_low for k in ["tháng", "month", "các tháng", "từng tháng", "giữa các tháng"])
        and any(k in q_low for k in ["thay đổi", "biến động", "dao động", "chênh lệch", "biên độ", "volatility", "spread", "fluctuation"])
        and any(k in q_low for k in ["lớn nhất", "nhiều nhất", "mạnh nhất", "cao nhất", "rộng nhất", "largest", "highest", "most"])
        and not (any(k in q_low for k in ["như thế nào", "xu hướng", "diễn biến"]) and not any(k in q_low for k in ["lớn nhất", "cao nhất", "nhiều nhất", "mạnh nhất", "biên độ"]))
    )
    if is_monthly_spread_q:
        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_match.group(1) if yr_match else None
        yr_filter = (f"\n    WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"\n    WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        yr_label = f" NĂM {yr_val}" if yr_val else ""

        is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
        metric_col = "s.Boxes" if is_boxes else "s.Amount"
        metric_title = "Số Hộp" if is_boxes else "Doanh Thu"

        is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "salesperson", "rep"])
        is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"])
        is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_person

        limit_val = req_limit if req_limit and req_limit != 10 else None
        limit_str = f"\nLIMIT {limit_val}" if limit_val else ""

        if is_person:
            ent_col = "pe.Salesperson AS Salesperson"
            ent_name = "Salesperson"
            ent_grp = "pe.SPID, pe.Salesperson"
            joins = "JOIN people pe ON s.SPID = pe.SPID"
            ent_title = "NHÂN VIÊN"
        elif is_geo:
            ent_col = "g.Geo AS Market"
            ent_name = "Market"
            ent_grp = "g.GeoID, g.Geo"
            joins = "JOIN geo g ON s.GeoID = g.GeoID"
            ent_title = "THỊ TRƯỜNG"
        elif is_team:
            ent_col = "pe.Team AS Team"
            ent_name = "Team"
            ent_grp = "pe.Team"
            joins = "JOIN people pe ON s.SPID = pe.SPID"
            yr_w = f" AND {yr_filter.replace('WHERE ', '').strip()}" if yr_filter else ""
            yr_filter = f"\n    WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_w}"
            ent_title = "ĐỘI NGŨ"
        else:
            ent_col = "pr.Product AS Product"
            ent_name = "Product"
            ent_grp = "pr.PID, pr.Product"
            joins = "JOIN products pr ON s.PID = pr.PID"
            ent_title = "SẢN PHẨM"

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI ({ent_title} CÓ SỰ THAY ĐỔI / BIẾN ĐỘNG DOANH THU LỚN NHẤT QUA CÁC THÁNG{yr_label}):
WITH MonthlySales AS (
SELECT 
    {ent_col},
    {date_expr} AS Month,
    SUM({metric_col}) AS MonthlyMetric
FROM sales s
{joins}{yr_filter}
GROUP BY {ent_grp}, Month
),
MonthlySpread AS (
SELECT 
    {ent_name},
    MAX(MonthlyMetric) AS `Tháng Cao Nhất ($)`,
    MIN(MonthlyMetric) AS `Tháng Thấp Nhất ($)`,
    ROUND(MAX(MonthlyMetric) - MIN(MonthlyMetric), 2) AS `Biên Độ Thay Đổi ($)`,
    ROUND(AVG(MonthlyMetric), 2) AS `Doanh Thu TB/Tháng ($)`,
    ROUND(((MAX(MonthlyMetric) - MIN(MonthlyMetric)) / NULLIF(MIN(MonthlyMetric), 0)) * 100.0, 2) AS `Tỷ Lệ Biến Động (%)`
FROM MonthlySales
GROUP BY {ent_name}
)
SELECT 
{ent_name},
`Biên Độ Thay Đổi ($)`,
`Tháng Cao Nhất ($)`,
`Tháng Thấp Nhất ($)`,
`Doanh Thu TB/Tháng ($)`,
`Tỷ Lệ Biến Động (%)`
FROM MonthlySpread
ORDER BY `Biên Độ Thay Đổi ($)` DESC{limit_str};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÍNH BIÊN ĐỘ THAY ĐỔI / BIẾN ĐỘNG DOANH THU QUA CÁC THÁNG, TUYỆT ĐỐI CẤM DÙNG SELECT ĐƠN GROUP BY Month, Product!
2. BẮT BUỘC DÙNG CTE 2 BƯỚC:
   - Bước 1 (MonthlySales): Tính tổng doanh thu theo từng tháng của từng đối tượng ({ent_name}).
   - Bước 2 (MonthlySpread): Tính MAX(MonthlyMetric), MIN(MonthlyMetric), và (MAX - MIN) làm `Biên Độ Thay Đổi ($)`!
3. SẮP XẾP ORDER BY `Biên Độ Thay Đổi ($)` DESC ĐỂ ĐỐI TƯỢNG CÓ SỰ THAY ĐỔI LỚN NHẤT NẰM Ở HÀNG ĐẦU TIÊN!)
"""))

    # 0.19B Chuỗi tăng trưởng doanh số liên tục ít nhất N tháng (Consecutive Monthly Growth Streaks)
    # Ví dụ: "Xác định các sản phẩm có doanh số tăng liên tục ít nhất 3 tháng liên tiếp trong năm 2021"
    is_streak_q = (
        any(k in q_low for k in ["tăng liên tiếp", "tăng liên tục", "tăng trưởng liên tiếp", "tăng trưởng liên tục", "chuỗi tăng", "chuỗi tháng tăng", "consecutive growth", "consecutive streak"])
        or (any(k in q_low for k in ["liên tiếp", "liên tục"]) and any(k in q_low for k in ["tháng", "month", "chuỗi"]))
    )
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

