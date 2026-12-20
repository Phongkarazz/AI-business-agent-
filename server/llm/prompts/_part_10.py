from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_compute_targeted_hint_raw_s4_b1(*, date_expr=None, dialect=None, is_sqlite=None, k=None, m_expr=None, q_low=None, req_limit=None, schema_low=None, top_m=None, user_query=None, **_extra):
    is_dominant_market_top_prod = (
        any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "khu vực"])
        and any(k in q_low for k in ["chiếm", "đóng góp", "tổng doanh số toàn cầu", "tổng doanh thu toàn cầu", "doanh số toàn cầu", "%", "phần trăm", "tỷ trọng", "tỉ trọng", "tỉ lệ", "tỷ lệ"])
        and any(k in q_low for k in ["sản phẩm bán chạy", "bán chạy nhất", "sản phẩm nào bán chạy", "top product", "best selling", "mặt hàng bán chạy", "sản phẩm bán tốt nhất", "sản phẩm chủ lực"])
    )
    if is_dominant_market_top_prod:
        thresh_m = re.search(r'(?:trên|hơn|>|vượt|từ|đạt|chiếm)\s*(\d+(?:\.\d+)?)\s*%', q_low)
        if not thresh_m:
            thresh_m = re.search(r'(\d+(?:\.\d+)?)\s*%\s*(?:trở lên|trở lại)?', q_low)
        thresh_val = float(thresh_m.group(1)) if thresh_m else 30.0
        op = ">=" if any(k in q_low for k in ["từ", "trở lên", "ít nhất", "tối thiểu", ">="]) else ">"
        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_match.group(1) if yr_match else None
        yr_filter = (f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n    " if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n    ") if yr_val else ""
        yr_inner = (f" WHERE strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(SaleDate) = {yr_val}") if yr_val else ""

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỊ TRƯỜNG CHIẾM {op} {thresh_val}% DOANH SỐ TOÀN CẦU & SẢN PHẨM BÁN CHẠY NHẤT):
WITH MarketSales AS (
SELECT 
    g.GeoID,
    g.Geo AS Market,
    SUM(s.Amount) AS MarketRevenue,
    ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS MarketSharePct
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.GeoID, g.Geo
HAVING (SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner})) {op} {thresh_val}
),
RankedMarketProducts AS (
SELECT 
    ms.Market,
    ms.MarketRevenue,
    ms.MarketSharePct,
    pr.Product AS TopProduct,
    pr.Category AS ProductCategory,
    SUM(s.Amount) AS TopProductRevenue,
    ROW_NUMBER() OVER (PARTITION BY ms.GeoID ORDER BY SUM(s.Amount) DESC) AS rn
FROM MarketSales ms
JOIN sales s ON ms.GeoID = s.GeoID
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY ms.GeoID, ms.Market, ms.MarketRevenue, ms.MarketSharePct, pr.PID, pr.Product, pr.Category
)
SELECT 
Market,
MarketRevenue,
MarketSharePct,
TopProduct,
ProductCategory,
TopProductRevenue
FROM RankedMarketProducts
WHERE rn = 1
ORDER BY MarketRevenue DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN TỔ HỢP 2 BƯỚC: (1) Lọc thị trường chiếm {op} {thresh_val}% tổng doanh số toàn cầu, (2) Tìm DUY NHẤT 1 sản phẩm bán chạy nhất tại thị trường đó!
2. TUYỆT ĐỐI KHÔNG xuất ra toàn bộ danh sách 22 sản phẩm hoặc lặp lại tên thị trường nhiều lần!
3. BẮT BUỘC dùng CTE 1 `MarketSales` để tính tổng doanh số thị trường và tỷ trọng toàn cầu (MarketSharePct = SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales)), lọc HAVING MarketSharePct {op} {thresh_val}.
4. BẮT BUỘC dùng CTE 2 `RankedMarketProducts` với `ROW_NUMBER() OVER (PARTITION BY ms.GeoID ORDER BY SUM(s.Amount) DESC) AS rn` để xếp hạng sản phẩm theo doanh số trong từng thị trường.
5. SELECT cuối cùng BẮT BUỘC lọc `WHERE rn = 1` để chỉ lấy đúng sản phẩm dẫn đầu doanh số tại thị trường đó!)
"""))

    # 0.00000 Customer / Khách hàng trong Awesome Chocolates có số tiền mặt lớn nhất
    is_choco_cust = any(k in q_low for k in ["customer", "customers", "khách hàng"])
    if is_choco_cust and any(k in q_low for k in ["tiền mặt", "tiền", "lớn nhất", "cao nhất", "nhiều nhất", "top", "amount", "doanh số", "doanh thu", "chi tiêu"]):
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_cond = f"WHERE strftime('%Y', s.SaleDate) = '{yr_m.group(1)}'\n" if (yr_m and is_sqlite) else (f"WHERE YEAR(s.SaleDate) = {yr_m.group(1)}\n" if yr_m else "")
        lim_val = req_limit or 10
        is_cust_id_req = any(k in q_low for k in ["customer id", "customer_id", "mã khách hàng", "ma khach hang", "mã customer", "customerid"])
        if is_cust_id_req:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP CUSTOMER ID CÓ TỔNG SỐ TIỀN CAO NHẤT TRONG AWESOME CHOCOLATES):
SELECT 
s.CustomerID,
SUM(s.Amount) AS `Tổng Số Tiền`,
COUNT(s.SaleDate) AS `Số Giao Dịch`
FROM sales s
{yr_cond}GROUP BY s.CustomerID
ORDER BY `Tổng Số Tiền` DESC
LIMIT {lim_val};
(LƯU Ý CSDL AWESOME CHOCOLATES: Bảng `sales` lưu cột `CustomerID` đại diện cho mã định danh khách hàng và `Amount` là giá trị tiền của giao dịch).
"""))
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP GIAO DỊCH / KHÁCH HÀNG CÓ SỐ TIỀN MẶT LỚN NHẤT TRONG AWESOME CHOCOLATES):
SELECT 
s.SaleDate AS `Ngày Bán`,
pe.Salesperson AS `Nhân Viên`,
pr.Product AS `Sản Phẩm`,
g.Geo AS `Thị Trường`,
s.Amount AS `Số Tiền Mặt`,
s.Customers AS `Số Khách Hàng`
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
{yr_cond}ORDER BY s.Amount DESC
LIMIT {lim_val};
(LƯU Ý CSDL AWESOME CHOCOLATES: Bảng `sales` lưu thông tin từng giao dịch gồm `Amount` (số tiền mặt), `Customers` (số lượng khách hàng), liên kết với `people`, `products`, `geo`).
"""))

    # 0.00000 Top N Giao dịch / Đơn hàng cá nhân có giá trị hoặc sản lượng lớn nhất (Top N Individual Transactions / Orders Ranking)
    # Ví dụ: "Cho biết thông tin top 5 giao dịch có giá trị đơn hàng cao nhất tại thị trường India: hiển thị ngày bán, tên nhân viên, tên sản phẩm và số tiền."
    is_top_tx = (
        any(k in q_low for k in ["giao dịch", "đơn hàng", "orders", "transactions"])
        and any(k in q_low for k in ["top", "cao nhất", "lớn nhất", "nhiều nhất", "giá trị nhất", "giá trị đơn hàng cao nhất", "khủng nhất", "đỉnh nhất"])
        and not any(k in q_low for k in [
            "giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình trên mỗi giao dịch", "trung bình mỗi giao dịch", "aov",
            "bao nhiêu đơn", "có bao nhiêu", "đếm số đơn", "số lượng đơn", "tỷ lệ", "tổng doanh thu từ các đơn hàng",
            "từ 500", "từ 1000", "từ 1,000", "từ 500 hộp", "trên 1000 hộp", "trên 500 hộp"
        ])
    )
    if is_top_tx:
        limit_val = req_limit or 5
        tx_geo = match_chocolates_specific_country(q_low)
        tx_team = match_chocolates_specific_team(q_low)

        select_cols = []
        if any(k in q_low for k in ["ngày", "ngày bán", "date", "saledate", "thời gian"]):
            select_cols.append("s.SaleDate AS SaleDate")
        if any(k in q_low for k in ["tên nhân viên", "nhân viên", "người bán", "salesperson", "sales person"]):
            select_cols.append("pe.Salesperson AS Salesperson")
        if any(k in q_low for k in ["tên sản phẩm", "sản phẩm", "mặt hàng", "product", "kẹo", "socola"]):
            select_cols.append("pr.Product AS Product")
        if any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"]) and not tx_geo:
            select_cols.append("g.Geo AS Geo")
        if any(k in q_low for k in ["số tiền", "tiền", "giá trị", "giá trị đơn hàng", "amount", "doanh thu", "doanh số"]):
            select_cols.append("s.Amount AS Amount")
        if any(k in q_low for k in ["số hộp", "hộp", "boxes", "thùng"]):
            select_cols.append("s.Boxes AS Boxes")
        if not select_cols:
            select_cols = ["s.SaleDate AS SaleDate", "pe.Salesperson AS Salesperson", "pr.Product AS Product", "s.Amount AS Amount"]

        joins = ["FROM sales s"]
        if any("pe." in c for c in select_cols) or tx_team:
            joins.append("JOIN people pe ON s.SPID = pe.SPID")
        if any("pr." in c for c in select_cols):
            joins.append("JOIN products pr ON s.PID = pr.PID")
        if any("g." in c for c in select_cols) or tx_geo:
            joins.append("JOIN geo g ON s.GeoID = g.GeoID")

        where_conds = []
        if tx_geo:
            where_conds.append(f"g.Geo = '{tx_geo}'")
        if tx_team:
            where_conds.append(f"pe.Team = '{tx_team}'")
        where_str = ("\nWHERE " + " AND ".join(where_conds)) if where_conds else ""

        order_col = "s.Boxes" if (any(k in q_low for k in ["hộp", "boxes"]) and not any(k in q_low for k in ["giá trị", "số tiền", "tiền", "amount"])) else "s.Amount"
        cols_str = ",\n    ".join(select_cols)
        joins_str = "\n".join(joins)
        geo_title = f" TẠI THỊ TRƯỜNG {tx_geo.upper()}" if tx_geo else ""
        geo_warn = f", thị trường (WHERE g.Geo = '{tx_geo}')" if tx_geo else ""

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {limit_val} GIAO DỊCH/ĐƠN HÀNG CÁ NHÂN{geo_title}):
SELECT 
{cols_str}
{joins_str}{where_str}
ORDER BY {order_col} DESC
LIMIT {limit_val};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN XẾP HẠNG TỪNG GIAO DỊCH / ĐƠN HÀNG CÁ NHÂN (Row-level individual transactions), TUYỆT ĐỐI CẤM DÙNG GROUP BY!
2. TUYỆT ĐỐI KHÔNG NHÓM THEO pe.Salesperson, pr.Product HAY g.Geo! Mỗi dòng là một giao dịch riêng lẻ trong bảng sales s!
3. BẮT BUỘC JOIN các bảng liên quan để lấy đúng các trường chi tiết: ngày bán (s.SaleDate), nhân viên (pe.Salesperson), sản phẩm (pr.Product), số tiền (s.Amount){geo_warn}!
4. Sắp xếp ORDER BY {order_col} DESC LIMIT {limit_val}!)
"""))

    # 0.00000 Phân tích tỷ trọng / số lượng đơn hàng so với mức trung bình (Order Benchmark Share Analysis)
    # Ví dụ: "Tỷ trọng các đơn hàng có doanh số lớn hơn doanh số trung bình năm 2021"
    is_order_benchmark = (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
        and any(k in q_low for k in ["trung bình", "bình quân", "avg", "average", "ngưỡng trung bình", "mức tb"])
        and (
            any(k in q_low for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", "nhiều hơn", ">", ">=", "nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "<", "<=", "vượt mức", "vượt trên"])
            or any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "phần trăm", "percentage", "share", "bao nhiêu", "số lượng"])
        )
    )
    if is_order_benchmark:
        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_match.group(1) if yr_match else None
        
        is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
        metric_col = "s.Boxes" if is_boxes else "s.Amount"
        metric_title = "Số Hộp" if is_boxes else "Doanh Số"
        
        tx_geo = match_chocolates_specific_country(q_low)
        tx_team = match_chocolates_specific_team(q_low)
        
        joins = []
        if tx_geo:
            joins.append("JOIN geo g ON s.GeoID = g.GeoID")
        if tx_team:
            joins.append("JOIN people pe ON s.SPID = pe.SPID")
        joins_str = ("\n" + "\n".join(joins)) if joins else ""
        
        where_conds = []
        if yr_val:
            where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")
        if tx_geo:
            where_conds.append(f"g.Geo = '{tx_geo}'")
        if tx_team:
            where_conds.append(f"pe.Team = '{tx_team}'")
        where_str = ("\n    WHERE " + " AND ".join(where_conds)) if where_conds else ""
        
        yr_label = f" NĂM {yr_val}" if yr_val else ""
        geo_label = f" TẠI {tx_geo.upper()}" if tx_geo else ""
        
        is_less = any(k in q_low for k in ["nhỏ hơn", "nho hon", "thấp hơn", "thap hon", "ít hơn", "dưới", "<", "<="]) and not any(k in q_low for k in ["lớn hơn", "lướn hơn", "lơn hơn", "lon hon", "cao hơn", "vượt", "trên", ">", ">="])
        comp_op = "<" if is_less else ">"
        target_label = "Đơn hàng dưới mức trung bình" if is_less else "Đơn hàng trên mức trung bình"
        other_label = "Đơn hàng từ trung bình trở lên" if is_less else "Đơn hàng dưới hoặc bằng trung bình"

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ TRỌNG ĐƠN HÀNG SO VỚI MỨC TRUNG BÌNH{yr_label}{geo_label}):
WITH OrderBenchmark AS (
SELECT 
    ROUND(AVG({metric_col}), 2) AS AvgBenchmark,
    COUNT(*) AS TotalOrdersCount,
    SUM({metric_col}) AS TotalRevenue
FROM sales s{joins_str}{where_str}
),
ClassifiedOrders AS (
SELECT 
    CASE 
        WHEN {metric_col} {comp_op} b.AvgBenchmark THEN '{target_label}'
        ELSE '{other_label}'
    END AS `Nhóm Đơn Hàng`,
    {metric_col} AS MetricVal
FROM sales s{joins_str}
CROSS JOIN OrderBenchmark b{where_str}
)
SELECT 
co.`Nhóm Đơn Hàng`,
COUNT(*) AS `Số Lượng Đơn`,
ROUND(COUNT(*) * 100.0 / b.TotalOrdersCount, 2) AS `Tỷ Trọng Số Đơn (%)`,
SUM(co.MetricVal) AS `Tổng {metric_title} ($)`,
ROUND(SUM(co.MetricVal) * 100.0 / NULLIF(b.TotalRevenue, 0), 2) AS `Tỷ Trọng {metric_title} (%)`,
b.AvgBenchmark AS `Mức TB Chuẩn ($)`
FROM ClassifiedOrders co
CROSS JOIN OrderBenchmark b
GROUP BY co.`Nhóm Đơn Hàng`, b.TotalOrdersCount, b.TotalRevenue, b.AvgBenchmark
ORDER BY CASE WHEN co.`Nhóm Đơn Hàng` = '{target_label}' THEN 0 ELSE 1 END;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN PHÂN TÍCH TỶ TRỌNG ĐƠN HÀNG SO VỚI MỨC TRUNG BÌNH (ORDER BENCHMARK SHARE ANALYSIS).
2. TRONG CSDL AWESOME CHOCOLATES: Mỗi dòng trong bảng `sales` là một đơn hàng/giao dịch. TUYỆT ĐỐI KHÔNG CÓ BẢNG `orders`!
3. BẮT BUỘC DÙNG CTE ĐỂ TÍNH MỨC TRUNG BÌNH TRƯỚC (TUYỆT ĐỐI KHÔNG DÙNG AVG({metric_col}) TRỰC TIẾP TRONG MỆNH ĐỀ WHERE VÌ SẼ BỊ LỖI MySQL 1111: Invalid use of group function)!
4. BẮT BUỘC PHÂN LOẠI THÀNH 2 NHÓM BẰNG CASE WHEN ĐỂ TRẢ VỀ CẢ 2 NHÓM ({target_label} VÀ {other_label}) GIÚP VẼ BIỂU ĐỒ DONUT TỔNG 100% VÀ TÍNH TỶ TRỌNG CHUẨN XÁC!
5. CUNG CẤP ĐẦY ĐỦ: `Nhóm Đơn Hàng`, `Số Lượng Đơn`, `Tỷ Trọng Số Đơn (%)`, `Tổng {metric_title} ($)`, `Tỷ Trọng {metric_title} (%)`, `Mức TB Chuẩn ($)`!)
"""))

    # 0.00000b Phân tích tỷ trọng đóng góp / so sánh nhân viên với mặt bằng chung trung bình (Salesperson Benchmark Share / Contribution Comparison)
    # Ví dụ: "Tỷ trọng đóng góp của từng nhân viên trong năm 2021 so với mặt bằng chung trung bình"
    is_person_benchmark = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "salesperson", "sales person", "sales rep", "rep", "từng nhân viên", "mỗi nhân viên"])
        and not any(k in q_low for k in [
            "sản phẩm", "product", "mặt hàng", "kẹo", "socola", "đơn hàng", "giao dịch",
            "6 tháng đầu", "6 tháng cuối", "nửa đầu", "nửa cuối", "trung bình tháng",
            "trung bình mỗi tháng", "bình quân tháng", "tỷ lệ cải thiện", "tỉ lệ cải thiện",
            "liên tiếp", "liên tục", "tháng cao nhất", "tháng thấp nhất"
        ])
        and (
            (any(k in q_low for k in ["mặt bằng chung", "trung bình", "bình quân", "avg", "average", "benchmark"])
             and any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "đóng góp", "phần trăm", "percentage", "share", "so với", "đối chiếu", "chênh lệch", "vượt", "cao hơn", "lớn hơn"]))
            or (any(k in q_low for k in ["tỷ trọng", "tỉ trọng", "tỷ lệ", "tỉ lệ", "phần trăm", "đóng góp"])
                and any(k in q_low for k in ["từng nhân viên", "mỗi nhân viên", "các nhân viên", "tất cả nhân viên"]))
        )
    )
    if is_person_benchmark:
        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_val = yr_match.group(1) if yr_match else None
        
        is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
        metric_col = "s.Boxes" if is_boxes else "s.Amount"
        metric_title = "Số Hộp" if is_boxes else "Doanh Số"
        
        tx_team = match_chocolates_specific_team(q_low)
        tx_geo = match_chocolates_specific_country(q_low)
        
        joins = []
        if tx_geo:
            joins.append("JOIN geo g ON s.GeoID = g.GeoID")
        joins_str = ("\n    " + "\n    ".join(joins)) if joins else ""
        
        where_conds = []
        if yr_val:
            where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")
        if tx_team:
            where_conds.append(f"pe.Team = '{tx_team}'")
        if tx_geo:
            where_conds.append(f"g.Geo = '{tx_geo}'")
        where_str = ("\n    WHERE " + " AND ".join(where_conds)) if where_conds else ""
        
        yr_label = f" NĂM {yr_val}" if yr_val else ""
        team_label = f" TEAM {tx_team.upper()}" if tx_team else ""
        geo_label = f" TẠI {tx_geo.upper()}" if tx_geo else ""
        
        limit_val = req_limit if req_limit and req_limit != 10 else None
        limit_str = f"\nLIMIT {limit_val}" if limit_val else ""

        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ TRỌNG ĐÓNG GÓP & SO SÁNH NHÂN VIÊN VỚI MẶT BẰNG CHUNG{yr_label}{team_label}{geo_label}):
WITH PersonSales AS (
SELECT 
    pe.Salesperson AS Salesperson,
    SUM({metric_col}) AS TotalMetric,
    SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID{joins_str}{where_str}
GROUP BY pe.SPID, pe.Salesperson
),
CompanyStats AS (
SELECT 
    SUM(TotalMetric) AS GrandTotal,
    ROUND(AVG(TotalMetric), 2) AS BenchmarkAvg
FROM PersonSales
)
SELECT 
ps.Salesperson,
ps.TotalMetric AS `Tổng {metric_title} ($)`,
ROUND(ps.TotalMetric * 100.0 / cs.GrandTotal, 2) AS `Tỷ Trọng (%)`,
cs.BenchmarkAvg AS `Mặt Bằng Chung TB ($)`,
ROUND(ps.TotalMetric - cs.BenchmarkAvg, 2) AS `Chênh Lệch So Với TB ($)`,
ROUND(((ps.TotalMetric - cs.BenchmarkAvg) * 100.0 / cs.BenchmarkAvg), 2) AS `Tỷ Lệ So Với TB (%)`,
ps.TotalBoxesSold AS `Số Hộp`
FROM PersonSales ps
CROSS JOIN CompanyStats cs
ORDER BY ps.TotalMetric DESC{limit_str};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN PHÂN TÍCH TỶ TRỌNG ĐÓNG GÓP VÀ SO SÁNH TỪNG NHÂN VIÊN VỚI MẶT BẰNG CHUNG TRUNG BÌNH (SALESPERSON BENCHMARK SHARE).
2. BẮT BUỘC JOIN sales s VỚI people pe ON s.SPID = pe.SPID VÀ GROUP BY pe.SPID, pe.Salesperson!
3. DÙNG CTE 2 BƯỚC ĐỂ TÍNH:
   - Tỷ Trọng (%) = ps.TotalMetric * 100.0 / cs.GrandTotal (Tổng = 100%)
   - Mặt Bằng Chung TB ($) = cs.BenchmarkAvg (Mức trung bình doanh số mỗi nhân sự)
   - Chênh Lệch So Với TB ($) = ps.TotalMetric - cs.BenchmarkAvg
   - Tỷ Lệ So Với TB (%) = (ps.TotalMetric - cs.BenchmarkAvg) * 100.0 / cs.BenchmarkAvg!
4. SẮP XẾP ORDER BY ps.TotalMetric DESC!)
"""))
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

