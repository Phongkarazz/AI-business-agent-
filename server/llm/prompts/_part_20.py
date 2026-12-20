from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b3(*, has_boxes=None, is_sqlite=None, k=None, limit_clause=None, limit_label=None, order_col=None, q_low=None, qtr_val=None, req_limit=None, specific_team=None, team_label=None, tm=None, top_m=None, where_conds=None, where_str=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_team = None
    for tm in ["yummies", "delish", "jucies"]:
        if tm in q_low:
            specific_team = tm.capitalize()
            break

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None

    # Trích xuất quý nếu có (VD: "Quý 4", "Q4", "quarter 4")
    qtr_match = re.search(r'(?:quý|quarter|q)\s*(\d)', q_low, re.IGNORECASE)
    qtr_val = qtr_match.group(1) if qtr_match else None

    yr_label = ""
    if yr_val and qtr_val:
        yr_label = f" QUÝ {qtr_val} NĂM {yr_val}"
    elif yr_val:
        yr_label = f" NĂM {yr_val}"
    elif qtr_val:
        yr_label = f" QUÝ {qtr_val}"

    where_conds = []
    if specific_team:
        where_conds.append(f"pe.Team = '{specific_team}'")
    if yr_val:
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")
    if qtr_val:
        where_conds.append(f"((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {qtr_val}" if is_sqlite else f"QUARTER(s.SaleDate) = {qtr_val}")

    where_str = ("WHERE " + " AND ".join(where_conds) + "\n") if where_conds else ""
    team_label = f" TRONG NHÓM {specific_team.upper()}" if specific_team else ""

    has_revenue = any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền", "amount"])
    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes"])

    if has_revenue and has_boxes:
        measure_col = "SUM(s.Amount) AS TotalSales,\n    SUM(s.Boxes) AS TotalBoxesSold"
        if any(k in q_low for k in ["sắp xếp người có doanh số", "doanh số cao nhất", "doanh thu cao nhất", "doanh số lên đầu", "doanh thu lên đầu", "theo doanh số", "theo doanh thu"]):
            order_col = "TotalSales"
        elif any(k in q_low for k in ["hộp cao nhất", "số hộp cao nhất", "nhiều hộp nhất", "theo số hộp", "theo hộp"]):
            order_col = "TotalBoxesSold"
        elif has_revenue:
            order_col = "TotalSales"
        else:
            order_col = "TotalBoxesSold"
    elif has_boxes:
        measure_col = "SUM(s.Boxes) AS TotalBoxesSold"
        order_col = "TotalBoxesSold"
    else:
        measure_col = "SUM(s.Amount) AS TotalSales"
        order_col = "TotalSales"

    team_warning = f"Nhóm '{specific_team}' là đội ngũ nhân sự trong bảng people (cột pe.Team)! BẮT BUỘC lọc pe.Team = '{specific_team}'! " if specific_team else ""
    both_metrics_warning = "BẮT BUỘC tính cả 2 chỉ số: Tổng doanh số SUM(s.Amount) AS TotalSales VÀ Số hộp bán ra SUM(s.Boxes) AS TotalBoxesSold! " if (has_revenue and has_boxes) else ""

    is_all_employees = any(k in q_low for k in ["từng nhân viên", "từng người", "mỗi nhân viên", "mỗi người", "tất cả nhân viên", "toàn bộ nhân viên", "danh sách nhân viên"]) and not top_m
    limit_clause = ";" if is_all_employees else f"\nLIMIT {req_limit};"
    limit_label = "DANH SÁCH TẤT CẢ " if is_all_employees else f"TOP {req_limit} "
    limit_warning = "Liệt kê đầy đủ từng nhân viên, TUYỆT ĐỐI KHÔNG DÙNG LIMIT!" if is_all_employees else f"BẮT BUỘC dùng LIMIT {req_limit} theo yêu cầu người dùng!"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI ({limit_label}NHÂN SỰ/NHÂN VIÊN BÁN HÀNG{team_label}{yr_label}):
SELECT 
pe.Salesperson AS Salesperson,
{measure_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_str}GROUP BY pe.SPID, pe.Salesperson
ORDER BY {order_col} DESC{limit_clause}
(CẢNH BÁO BẮT BUỘC: {team_warning}{both_metrics_warning}BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID! Tên nhân sự nằm ở cột pe.Salesperson! {limit_warning} TUYỆT ĐỐI CẤM NHÓM THEO SẢN PHẨM (products) HAY QUỐC GIA (geo)!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b4(*, eff_limit=None, is_singular=None, is_sqlite=None, k=None, q_low=None, top_m=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    # Nhận diện 2 quốc gia / thị trường trong câu hỏi
    geo_candidates = [
        ("India", ["ấn độ", "india"]),
        ("USA", ["mỹ", "usa", "hoa kỳ", "united states"]),
        ("Canada", ["canada"]),
        ("New Zealand", ["new zealand", "newzealand", "nz"]),
        ("Australia", ["úc", "australia", "aus"]),
        ("UK", ["nước anh", "vương quốc anh", "united kingdom", "uk"])
    ]
    detected_geos = []
    for gname, kws in geo_candidates:
        for kw in kws:
            pattern = r'\b' + re.escape(kw) + r'\b'
            m = re.search(pattern, q_low)
            if m:
                detected_geos.append((m.start(), gname))
                break
    detected_geos.sort(key=lambda x: x[0])
    unique_geos = []
    for _, gname in detected_geos:
        if gname not in unique_geos:
            unique_geos.append(gname)

    if len(unique_geos) >= 2:
        pos_good_list = [q_low.find(k) for k in ["bán chạy", "cao nhất", "top", "dẫn đầu", "tốt nhất"] if q_low.find(k) != -1]
        pos_bad_list = [q_low.find(k) for k in ["ế ẩm", "ế nhất", "thấp nhất", "kém nhất", "ế", "tụt hậu"] if q_low.find(k) != -1]
        pos_good = min(pos_good_list) if pos_good_list else 0
        pos_bad = min(pos_bad_list) if pos_bad_list else len(q_low)

        g1, g2 = unique_geos[0], unique_geos[1]
        idx1 = next((pos for pos, gn in detected_geos if gn == g1), 0)
        idx2 = next((pos for pos, gn in detected_geos if gn == g2), len(q_low))

        if abs(idx1 - pos_good) + abs(idx2 - pos_bad) <= abs(idx2 - pos_good) + abs(idx1 - pos_bad):
            c_high, c_low = g1, g2
        else:
            c_high, c_low = g2, g1
    elif len(unique_geos) == 1:
        c_high = unique_geos[0]
        c_low = "USA" if c_high != "USA" else "India"
    else:
        c_high, c_low = "India", "USA"

    alias_high = re.sub(r'[^a-zA-Z0-9]', '', c_high)
    alias_low = re.sub(r'[^a-zA-Z0-9]', '', c_low)

    cast_low_rank = f"CAST(u.{alias_low}Rank AS INTEGER)" if is_sqlite else f"CAST(u.{alias_low}Rank AS SIGNED)"
    cast_high_rank = f"CAST(i.{alias_high}Rank AS INTEGER)" if is_sqlite else f"CAST(i.{alias_high}Rank AS SIGNED)"

    is_singular = any(k in q_low for k in ["sản phẩm nào", "mặt hàng nào", "món nào", "cái nào", "ai", "đâu là"]) and not top_m
    eff_limit = int(top_m.group(1)) if top_m else (5 if is_singular else 10)

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH NGHỊCH LÝ / PHÂN HÓA SẢN PHẨM GIỮA HAI THỊ TRƯỜNG {c_high.upper()} VÀ {c_low.upper()}{yr_label}):
WITH {alias_high}Sales AS (
SELECT 
pr.Product AS Product,
SUM(s.Amount) AS {alias_high}Sales,
DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS {alias_high}Rank
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = '{c_high}'{yr_filter}
GROUP BY pr.PID, pr.Product
),
{alias_low}Sales AS (
SELECT 
pr.Product AS Product,
SUM(s.Amount) AS {alias_low}Sales,
DENSE_RANK() OVER (ORDER BY SUM(s.Amount) DESC) AS {alias_low}Rank
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = '{c_low}'{yr_filter}
GROUP BY pr.PID, pr.Product
)
SELECT 
i.Product AS Product,
i.{alias_high}Sales AS {alias_high}Sales,
i.{alias_high}Rank AS {alias_high}Rank,
u.{alias_low}Sales AS {alias_low}Sales,
u.{alias_low}Rank AS {alias_low}Rank,
({cast_low_rank} - {cast_high_rank}) AS RankDivergence
FROM {alias_high}Sales i
JOIN {alias_low}Sales u ON i.Product = u.Product
ORDER BY RankDivergence DESC, i.{alias_high}Sales DESC
LIMIT {eff_limit};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN ĐỐI CHIẾU NGHỊCH LÝ / PHÂN HÓA THỊ TRƯỜNG GIỮA {c_high} (BÁN CHẠY) VÀ {c_low} (Ế ẨM / DOANH SỐ THẤP)!
2. TUYỆT ĐỐI KHÔNG TRẢ VỀ BẢNG TOP SẢN PHẨM CHUNG CỦA TOÀN CÔNG TY MÀ BỎ QUA YẾU TỐ 2 QUỐC GIA!
3. BẮT BUỘC dùng 2 CTE tính riêng Doanh số và Thứ hạng (DENSE_RANK) tại {c_high} và {c_low}, sau đó INNER JOIN theo Product!
4. Độ lệch thứ hạng RankDivergence = {alias_low}Rank - {alias_high}Rank (thứ hạng tại {c_low} càng cao/kém và thứ hạng tại {c_high} càng thấp/tốt thì độ lệch RankDivergence càng lớn)!
5. BẮT BUỘC ORDER BY RankDivergence DESC, i.{alias_high}Sales DESC LIMIT {eff_limit}!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b5(*, calc_avg=None, is_lowest=None, is_sqlite=None, k=None, limit_clause=None, q_low=None, sort_dir=None, specific_c=None, top_m=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    specific_c = match_chocolates_specific_country(q_low)
    specific_p = match_chocolates_specific_product(q_low)
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_val = yr_match.group(1) if yr_match else None
    yr_label = f" NĂM {yr_val}" if yr_val else ""

    calc_avg = "ROUND(CAST(SUM(s.Amount) AS FLOAT) / NULLIF(SUM(s.Boxes), 0), 2)" if is_sqlite else "ROUND(SUM(s.Amount) / NULLIF(SUM(s.Boxes), 0), 2)"

    if specific_c:
        yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP TẠI THỊ TRƯỜNG {specific_c.upper()}{yr_label}):
SELECT 
g.Geo AS Country,
{calc_avg} AS AvgPricePerBox,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
WHERE g.Geo = '{specific_c}'{yr_filter}
GROUP BY g.Geo;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TÍNH GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP ({specific_c.upper()}), TUYỆT ĐỐI KHÔNG ĐƯỢC CHỈ TÍNH MỖI TỔNG SỐ HỘP (TotalBoxesSold) HAY TỔNG DOANH THU (TotalSales)!
2. BẮT BUỘC tính cột AvgPricePerBox bằng công thức: {calc_avg} AS AvgPricePerBox!
3. BẮT BUỘC trả về đầy đủ 3 chỉ số: AvgPricePerBox (giá bán TB/hộp), TotalRevenue (tổng doanh thu) và TotalBoxesSold (tổng số hộp bán ra) để đối chiếu quy mô!
4. Lọc đúng thị trường g.Geo = '{specific_c}'!)
"""))
    elif specific_p:
        yr_filter = (f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP CỦA SẢN PHẨM {specific_p.upper()}{yr_label}):
SELECT 
pr.Product AS Product,
{calc_avg} AS AvgPricePerBox,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN products pr ON s.PID = pr.PID
WHERE pr.Product = '{specific_p}'{yr_filter}
GROUP BY pr.PID, pr.Product;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC tính cột AvgPricePerBox = {calc_avg}, kèm TotalRevenue và TotalBoxesSold! TUYỆT ĐỐI KHÔNG chỉ tính mỗi TotalBoxesSold!)
"""))
    elif any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "nhóm hàng"]):
        yr_filter = (f" WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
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
    elif any(k in q_low for k in ["quốc gia", "thị trường", "từng nước", "mỗi nước", "countries", "geos"]):
        yr_filter = (f" WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        is_lowest = any(k in q_low for k in ["thấp nhất", "nhỏ nhất", "kém nhất", "lowest", "least", "tệ nhất"])
        sort_dir = "ASC" if is_lowest else "DESC"
        limit_clause = ""
        top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
        if top_m:
            limit_clause = f"\nLIMIT {int(top_m.group(1))}"
        elif any(k in q_low for k in ["nào", "gì", "cao nhất", "thấp nhất", "best", "worst"]) and not any(k in q_low for k in ["các quốc gia", "các nước", "các thị trường", "từng nước", "từng quốc gia", "từng thị trường", "mỗi nước", "mỗi quốc gia", "mỗi thị trường", "so sánh", "tất cả", "danh sách"]):
            limit_clause = "\nLIMIT 1"

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP THEO THỊ TRƯỜNG QUỐC GIA{yr_label}):
SELECT 
g.Geo AS Country,
{calc_avg} AS AvgPricePerBox,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID{yr_filter}
GROUP BY g.Geo
ORDER BY AvgPricePerBox {sort_dir}{limit_clause};
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC tính cột AvgPricePerBox = {calc_avg}, kèm TotalRevenue và TotalBoxesSold! Sắp xếp ORDER BY AvgPricePerBox {sort_dir}{limit_clause}!)
"""))
    else:
        yr_filter = (f" WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(s.SaleDate) = {yr_val}") if yr_val else ""
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ BÁN TRUNG BÌNH TRÊN MỖI HỘP TOÀN HỆ THỐNG{yr_label}):
SELECT 
{calc_avg} AS AvgPricePerBox,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s{yr_filter};
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC tính cột AvgPricePerBox = {calc_avg}, kèm TotalRevenue và TotalBoxesSold! TUYỆT ĐỐI KHÔNG chỉ tính mỗi TotalBoxesSold!)
"""))


def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s8(*, k=None, **_extra):
    return (False, (k,))

