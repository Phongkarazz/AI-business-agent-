from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s3(*, box_m=None, date_expr=None, desc_label=None, desc_parts=None, dialect=None, is_boxes=None, is_gte=None, is_order_thresh=None, is_sqlite=None, joins=None, k=None, limit_str=None, limit_val=None, m_expr=None, metric_col=None, op=None, order_col=None, q_low=None, qtr_num_expr=None, qtr_val=None, req_limit=None, schema_low=None, seg_cat=None, team_label=None, thresh_val=None, top_m=None, user_query=None, where_clause=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    if is_order_thresh:
        box_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|từ|ít nhất|tối thiểu|[><]=?)\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)(?:\s*(?:trở lên|trở đi))?', q_low)
        if not box_m:
            box_m = re.search(r'(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:hộp|hop|thùng|thung|boxes)\s*(?:trở lên|trở đi|trở xuống)', q_low)

        amt_m = re.search(r'(?:trên|hơn|vượt|lớn hơn|cao hơn|từ|ít nhất|tối thiểu|[><]=?)\s*[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)\s*(?:k|triệu|tr|usd|\$|đô)?(?:\s*(?:trở lên|trở đi))?', q_low)

        is_gte = any(k in q_low for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="])

        if box_m:
            thresh_val = int(box_m.group(1).replace(',', '').replace('.', ''))
            op = ">=" if is_gte else ">"
            cond_expr = f"s.Boxes {op} {thresh_val}"
            cond_label = f"{'TỪ' if op == '>=' else 'TRÊN'} {thresh_val:,} HỘP"
        elif amt_m:
            raw_val = float(amt_m.group(1).replace(',', '').replace('.', ''))
            if 'k' in q_low:
                raw_val *= 1000
            elif any(k in q_low for k in ['triệu', 'tr']):
                raw_val *= 1000000
            thresh_val = int(raw_val)
            op = ">=" if is_gte else ">"
            cond_expr = f"s.Amount {op} {thresh_val}"
            cond_label = f"{'TỪ' if op == '>=' else 'TRÊN'} ${thresh_val:,.0f}"
        else:
            op = ">=" if is_gte else ">"
            cond_expr = f"s.Boxes {op} 1000"
            cond_label = f"{'TỪ 1,000 HỘP TRỞ LÊN' if op == '>=' else 'TRÊN 1,000 HỘP'}"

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
2. TUYỆT ĐỐI KHÔNG DÙNG GROUP BY THEO ĐỘI NGŨ (pe.Team), NHÂN VIÊN (pe.SPID), SẢN PHẨM (pr.PID) HAY QUỐC GIA (g.GeoID) VÌ NGƯỜI DÙNG ĐANG HỎI TỔNG THỂ NHÓM ĐƠN HÀNG NÀY!
3. CỤM TỪ 'NHÓM ĐƠN HÀNG' Ở ĐÂY CÓ NGHĨA LÀ TẬP HỢP CÁC ĐƠN HÀNG LỚN ({cond_label}), TUYỆT ĐỐI KHÔNG ĐƯỢC NHẦM SANG ĐỘI NGŨ / TEAM (pe.Team)!
4. BẮT BUỘC TRẢ VỀ ĐÚNG 1 DÒNG VỚI CÁC HÀM TỔNG HỢP: COUNT(*) AS LargeOrdersCount, SUM(s.Amount) AS TotalLargeOrdersRevenue, SUM(s.Boxes) AS TotalBoxesSold, ROUND(AVG(s.Amount), 2) AS AvgLargeOrderAmount!
5. TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10 HAY LIMIT 25!)
"""))

    # 0.0000b Nhân viên kinh doanh đạt đơn giá trung bình mỗi hộp bán ra cao nhất / thấp nhất (có hoặc không kèm ngưỡng doanh số)
    # Ví dụ: "Nhân viên kinh doanh nào đạt đơn giá trung bình mỗi hộp bán ra cao nhất (chỉ xét những người có tổng doanh số trên 500,000 USD)?"
    has_sp_avg_price = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai bán", "ai là", "ai có", "thành viên", "sales rep", "rep"])
        and any(k in q_low for k in ["đơn giá", "đơn giá trung bình", "giá trung bình", "giá mỗi hộp", "bình quân mỗi hộp", "trung bình mỗi hộp", "giá bán trung bình", "avg price per box", "avgpriceperbox", "price per box"])
    )
    if has_sp_avg_price:
        calc_avg = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if is_sqlite else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"

        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_filter = ""
        yr_label = ""
        if yr_match:
            yr_val = yr_match.group(1)
            yr_filter = f"\nWHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"\nWHERE YEAR(s.SaleDate) = {yr_val}"
            yr_label = f" NĂM {yr_val}"

        # Trích xuất điều kiện ngưỡng (HAVING filter)
        having_clause = ""
        thresh_val = None
        thresh_metric = "SUM(s.Amount)"
        thresh_op = ">"
        thresh_name = "Doanh Số"

        # 1. Kiểm tra ngưỡng doanh số / tiền / USD
        m_thresh_amt = re.search(r'(?:doanh số|doanh thu|tiền|amount|sales)\s*(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(?:\$|usd\s*)?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)', q_low)
        if not m_thresh_amt:
            m_thresh_amt = re.search(r'(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(?:\$|usd\s*)?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)\s*(?:usd|\$|đô|vnd|đồng)', q_low)

        if m_thresh_amt:
            raw_val = m_thresh_amt.group(1).replace(',', '').replace('.', '')
            thresh_val = float(raw_val)
            thresh_metric = "SUM(s.Amount)"
            thresh_name = "Doanh Số ($)"
            if any(k in q_low for k in ["ít nhất", "tối thiểu", ">=", "at least"]):
                thresh_op = ">="
            elif any(k in q_low for k in ["dưới", "nhỏ hơn", "thấp hơn", "<", "less than"]):
                thresh_op = "<"
            elif any(k in q_low for k in ["tối đa", "<="]):
                thresh_op = "<="
            else:
                thresh_op = ">"
            having_clause = f"\nHAVING {thresh_metric} {thresh_op} {int(thresh_val) if thresh_val.is_integer() else thresh_val}"
        else:
            # 2. Kiểm tra ngưỡng sản lượng / số hộp
            m_thresh_box = re.search(r'(?:sản lượng|số hộp|boxes)?\s*(?:trên|hơn|vượt|dưới|từ|[><]=?)\s*(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)\s*(?:hộp|hop|thùng|thung|boxes)', q_low)
            if m_thresh_box:
                raw_val = m_thresh_box.group(1).replace(',', '').replace('.', '')
                thresh_val = float(raw_val)
                thresh_metric = "SUM(s.Boxes)"
                thresh_name = "Số Hộp"
                if any(k in q_low for k in ["ít nhất", "tối thiểu", ">=", "at least"]):
                    thresh_op = ">="
                elif any(k in q_low for k in ["dưới", "nhỏ hơn", "thấp hơn", "<"]):
                    thresh_op = "<"
                else:
                    thresh_op = ">"
                having_clause = f"\nHAVING {thresh_metric} {thresh_op} {int(thresh_val) if thresh_val.is_integer() else thresh_val}"

        is_lowest = any(k in q_low for k in ["thấp nhất", "kém nhất", "nhỏ nhất", "lowest", "bottom", "least", "tệ nhất"])
        sort_dir = "ASC" if is_lowest else "DESC"
        sort_label = "THẤP NHẤT" if is_lowest else "CAO NHẤT"

        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        if top_m:
            limit_clause = f"\nLIMIT {int(top_m.group(1))}"
            limit_label = f"TOP {int(top_m.group(1))}"
        elif any(k in q_low for k in ["nào", "ai", "cao nhất", "thấp nhất", "best", "worst"]):
            limit_clause = "\nLIMIT 1"
            limit_label = "1 NGƯỜI DUY NHẤT (LIMIT 1)"
        elif any(k in q_low for k in ["tất cả", "từng", "các"]):
            limit_clause = ""
            limit_label = "TẤT CẢ"
        else:
            limit_clause = "\nLIMIT 10"
            limit_label = "TOP 10"

        having_warning = (
            f"\n3. BẮT BUỘC LỌC ĐIỀU KIỆN NGƯỠNG {thresh_name.upper()} {thresh_op} {int(thresh_val):,}: DÙNG MỆNH ĐỀ {having_clause.strip()}! TUYỆT ĐỐI KHÔNG ĐƯỢC NHẦM LẪN GIỮA DOANH SỐ ($) VÀ SỐ HỘP (BOXES)!"
            if having_clause else ""
        )

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CÓ ĐƠN GIÁ TRUNG BÌNH MỖI HỘP {sort_label} - {limit_label}{yr_label}):
SELECT 
pe.Salesperson AS Salesperson,
{calc_avg} AS AvgPricePerBox,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID{yr_filter}
GROUP BY pe.Salesperson{having_clause}
ORDER BY AvgPricePerBox {sort_dir}{limit_clause};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÌM NHÂN VIÊN KINH DOANH ĐẠT ĐƠN GIÁ TRUNG BÌNH MỖI HỘP (AvgPricePerBox) {sort_label}!
2. BẮT BUỘC tính cột AvgPricePerBox = {calc_avg} AS AvgPricePerBox, kèm SUM(s.Amount) AS TotalSales và SUM(s.Boxes) AS TotalBoxesSold để đối chiếu quy mô!{having_warning}
4. Sắp xếp ORDER BY AvgPricePerBox {sort_dir}{limit_clause}! TUYỆT ĐỐI KHÔNG ĐƯỢC BỎ SÓT LIMIT 1 NẾU HỎI 'AI' HOẶC 'NÀO'!)
"""))

    # 0.0000 Đối tượng có doanh số / số tiền vượt trên mức trung bình (Above-Average Benchmark Comparison)
    # Ví dụ: "Những product nào có số tiền vượt trên mức trung bình?", "Những nhân viên nào có doanh số vượt mức trung bình?"
    is_above_avg = any(k in q_low for k in [
        "vượt trên mức trung bình", "vượt mức trung bình", "trên mức trung bình", 
        "cao hơn mức trung bình", "cao hơn trung bình", "vượt trung bình", 
        "above average", "above the average", "vượt ngưỡng trung bình",
        "lớn hơn doanh số trung bình", "lớn hơn mức trung bình", "lớn hơn trung bình",
        "cao hơn doanh số trung bình", "nhiều hơn trung bình", "vượt mức tb", "vượt tb",
        "lớn hơn tb", "cao hơn tb", "trên trung bình", "trên tb",
        "higher than average", "greater than average", "exceeding average", "more than average"
    ])
    if is_above_avg:
        is_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"]) and not any(k in q_low for k in ["tiền", "amount", "sales", "doanh thu", "doanh số", "số tiền", "dollar", "$"])
        is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "chuyên viên", "chuyên viên bán hàng", "salesperson", "sales person", "người bán", "sales rep", "rep", "thành viên"])
        is_geo = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "khu vực"])
        is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_person
        is_prod = any(k in q_low for k in ["product", "sản phẩm", "mặt hàng", "kẹo", "socola"]) or (not is_person and not is_geo and not is_team)

        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_filter = ""
        yr_label = ""
        if yr_match:
            yr_val = yr_match.group(1)
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
            yr_label = f" NĂM {yr_val}"

        if is_prod:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SẢN PHẨM CÓ DOANH SỐ VƯỢT TRÊN MỨC TRUNG BÌNH{yr_label}):
WITH ProductSummary AS (
SELECT 
    pr.Product AS Product,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.PID, pr.Product
),
Benchmark AS (
SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
FROM ProductSummary
)
SELECT 
ps.Product,
ps.TotalSales,
b.BenchmarkAvg,
ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
ps.TotalBoxesSold
FROM ProductSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC dùng CTE 2 bước: Bước 1 tính tổng theo từng Product (ProductSummary), Bước 2 tính mức trung bình toàn bộ sản phẩm (Benchmark)!
2. SELECT đầy đủ các cột: ps.Product, ps.TotalSales, b.BenchmarkAvg, SalesSurplus, SurplusPct, ps.TotalBoxesSold để hệ thống xác định ngưỡng trung bình và vẽ biểu đồ Dual-Axis kết hợp!
3. Lọc đúng điều kiện vượt mức trung bình: WHERE ps.TotalSales > b.BenchmarkAvg!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT để trả về đầy đủ tất cả sản phẩm vượt chuẩn!)
"""))
        elif is_person:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CÓ DOANH SỐ VƯỢT TRÊN MỨC TRUNG BÌNH{yr_label}):
WITH PersonSummary AS (
SELECT 
    pe.Salesperson AS Salesperson,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}GROUP BY pe.SPID, pe.Salesperson
),
Benchmark AS (
SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
FROM PersonSummary
)
SELECT 
ps.Salesperson,
ps.TotalSales,
b.BenchmarkAvg,
ROUND(ps.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
ROUND(((ps.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
ps.TotalBoxesSold
FROM PersonSummary ps
CROSS JOIN Benchmark b
WHERE ps.TotalSales > b.BenchmarkAvg
ORDER BY ps.TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC dùng CTE 2 bước: Bước 1 gom theo Salesperson (PersonSummary), Bước 2 tính trung bình toàn công ty (Benchmark)!
2. SELECT đầy đủ: ps.Salesperson, ps.TotalSales, b.BenchmarkAvg, SalesSurplus, SurplusPct, ps.TotalBoxesSold!
3. Lọc đúng WHERE ps.TotalSales > b.BenchmarkAvg và KHÔNG DÙNG LIMIT!)
"""))
        elif is_team:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TEAM CÓ DOANH SỐ VƯỢT TRÊN MỨC TRUNG BÌNH{yr_label}):
WITH TeamSummary AS (
SELECT 
    pe.Team AS Team,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
),
Benchmark AS (
SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
FROM TeamSummary
)
SELECT 
ts.Team,
ts.TotalSales,
b.BenchmarkAvg,
ROUND(ts.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
ROUND(((ts.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
ts.TotalBoxesSold
FROM TeamSummary ts
CROSS JOIN Benchmark b
WHERE ts.TotalSales > b.BenchmarkAvg
ORDER BY ts.TotalSales DESC;
"""))
        elif is_geo:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (QUỐC GIA CÓ DOANH SỐ VƯỢT TRÊN MỨC TRUNG BÌNH{yr_label}):
WITH GeoSummary AS (
SELECT 
    g.Geo AS Country,
    SUM(s.Amount) AS TotalSales,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.GeoID, g.Geo
),
Benchmark AS (
SELECT ROUND(AVG(TotalSales), 2) AS BenchmarkAvg
FROM GeoSummary
)
SELECT 
gs.Country,
gs.TotalSales,
b.BenchmarkAvg,
ROUND(gs.TotalSales - b.BenchmarkAvg, 2) AS SalesSurplus,
ROUND(((gs.TotalSales - b.BenchmarkAvg) / b.BenchmarkAvg) * 100.0, 2) AS SurplusPct,
gs.TotalBoxesSold
FROM GeoSummary gs
CROSS JOIN Benchmark b
WHERE gs.TotalSales > b.BenchmarkAvg
ORDER BY gs.TotalSales DESC;
"""))

    # 0.000 Câu hỏi lọc theo điều kiện ngưỡng (Threshold Condition Queries):
    thresh_info = parse_threshold_query_info(q_low)
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

