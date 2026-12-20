from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s4(*, amt_m=None, box_m=None, calc_avg=None, cond_expr=None, cond_label=None, date_expr=None, desc_label=None, desc_parts=None, dialect=None, is_boxes=None, is_geo=None, is_lowest=None, is_person=None, is_sqlite=None, is_team=None, joins=None, k=None, limit_clause=None, limit_label=None, limit_str=None, limit_val=None, m_expr=None, metric_col=None, op=None, order_col=None, q_low=None, qtr_num_expr=None, qtr_val=None, raw_val=None, req_limit=None, schema_low=None, seg_cat=None, sort_dir=None, team_label=None, thresh_info=None, thresh_val=None, top_m=None, user_query=None, where_clause=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    if thresh_info:
        t_val = thresh_info['val']
        t_op = thresh_info['op']
        t_boxes = thresh_info['has_boxes']
        t_entity = thresh_info['entity_type']

        if t_boxes:
            m_col = "TotalBoxesSold"
            m_expr = "SUM(s.Boxes) AS TotalBoxesSold"
            m_having = f"SUM(s.Boxes) {t_op} {t_val}"
        else:
            m_col = "TotalSales"
            m_expr = "SUM(s.Amount) AS TotalSales"
            m_having = f"SUM(s.Amount) {t_op} {t_val}"

        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_filter = ""
        yr_label = ""
        if yr_match:
            yr_val = yr_match.group(1)
            yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
            yr_label = f" NĂM {yr_val}"

        has_orders = any(k in q_low for k in ["đơn hàng", "số đơn", "orders", "giao dịch"])
        orders_col = ",\n    COUNT(*) AS TotalOrders" if has_orders else ""
        orders_warn = "\n5. BẮT BUỘC có cột COUNT(*) AS TotalOrders theo yêu cầu kèm số lượng đơn hàng!" if has_orders else ""

        if t_entity == 'person':
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN BÁN HÀNG CÓ {m_col.upper()} {t_op} {t_val:,}{yr_label}):
SELECT 
pe.Salesperson AS Salesperson,
{m_expr}{orders_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}GROUP BY pe.Salesperson
HAVING {m_having}
ORDER BY {m_col} DESC;
(CẢNH BÁO BẮT BUỘC:
1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CẢ 2 CỘT: pe.Salesperson AS Salesperson VÀ {m_expr}! TUYỆT ĐỐI KHÔNG ĐƯỢC CHỈ SELECT MỖI CỘT Salesperson MÀ BỎ SÓT CHỈ SỐ ĐO LƯỜNG VÌ HỆ THỐNG CẦN NÓ ĐỂ VẼ BIỂU ĐỒ VÀ PHÂN TÍCH!
2. BẮT BUỘC dùng HAVING {m_having}!
3. BẮT BUỘC ORDER BY {m_col} DESC!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT NẾU NGƯỜI DÙNG KHÔNG YÊU CẦU TOP N!{orders_warn})
"""))
        elif t_entity == 'product':
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SẢN PHẨM CÓ {m_col.upper()} {t_op} {t_val:,}{yr_label}):
SELECT 
pr.Product AS Product,
{m_expr}{orders_col}
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.Product
HAVING {m_having}
ORDER BY {m_col} DESC;
(CẢNH BÁO BẮT BUỘC:
1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CÁC CỘT: pr.Product AS Product VÀ {m_expr}!
2. BẮT BUỘC dùng HAVING {m_having}!
3. BẮT BUỘC ORDER BY {m_col} DESC!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT NẾU NGƯỜI DÙNG KHÔNG YÊU CẦU TOP N!{orders_warn})
"""))
        elif t_entity == 'geo':
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (QUỐC GIA CÓ {m_col.upper()} {t_op} {t_val:,}{yr_label}):
SELECT 
g.Geo AS Country,
{m_expr}{orders_col}
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.Geo
HAVING {m_having}
ORDER BY {m_col} DESC;
(CẢNH BÁO BẮT BUỘC:
1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CÁC CỘT: g.Geo AS Country VÀ {m_expr}!
2. BẮT BUỘC dùng HAVING {m_having}!
3. BẮT BUỘC ORDER BY {m_col} DESC!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT NẾU NGƯỜI DÙNG KHÔNG YÊU CẦU TOP N!{orders_warn})
"""))
        elif t_entity == 'team':
            team_where = "WHERE pe.Team != '' AND pe.Team IS NOT NULL"
            if yr_match:
                yr_val = yr_match.group(1)
                team_where += f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}"
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (ĐỘI NGŨ / TEAM CÓ {m_col.upper()} {t_op} {t_val:,}{yr_label}):
SELECT 
pe.Team AS Team,
{m_expr}{orders_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{team_where}
GROUP BY pe.Team
HAVING {m_having}
ORDER BY {m_col} DESC;
(CẢNH BÁO BẮT BUỘC:
1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CÁC CỘT: pe.Team AS Team VÀ {m_expr}!
2. BẮT BUỘC dùng HAVING {m_having}!
3. BẮT BUỘC ORDER BY {m_col} DESC!
4. TUYỆT ĐỐI KHÔNG DÙNG LIMIT NẾU NGƯỜI DÙNG KHÔNG YÊU CẦU TOP N!{orders_warn})
"""))

    # 0.0001 Nhân viên chưa được phân loại / chưa phân đội / không thuộc team nào / Ches Bonnell
    is_unassigned_salesperson_q = (
        any(k in q_low for k in ["chưa phân loại", "chưa được phân loại", "chưa phân đội", "chưa có team", "chưa có đội", "không thuộc team", "không có team", "không thuộc đội", "không có đội", "chưa phân nhóm", "unassigned team", "no team", "unassigned"])
        or ("ches bonnell" in q_low and any(k in q_low for k in ["team nào", "đội nào", "nhóm nào", "chưa phân", "phân loại", "thuộc team", "ở team", "thông tin"]))
    )
    if is_unassigned_salesperson_q:
        has_sales = any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền", "bán được", "hộp", "boxes"])
        if has_sales:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH SỐ / SỐ HỘP CỦA NHÂN VIÊN CHƯA ĐƯỢC PHÂN LOẠI / CHƯA PHÂN ĐỘI):
SELECT 
pe.Salesperson AS Salesperson,
pe.Location AS `Khu Vực`,
COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ`,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM people pe
JOIN sales s ON pe.SPID = s.SPID
WHERE pe.Team = '' OR pe.Team IS NULL
GROUP BY pe.SPID, pe.Salesperson, pe.Location, pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. Nhân viên chưa được phân loại là những người có pe.Team = '' HOẶC pe.Team IS NULL (trong CSDL Chocolates là Ches Bonnell)!
2. Dùng COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ` để hiển thị rõ ràng!)
"""))
        else:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DANH SÁCH NHÂN VIÊN CHƯA ĐƯỢC PHÂN LOẠI / CHƯA PHÂN ĐỘI / CHES BONNELL):
SELECT 
pe.SPID,
pe.Salesperson,
COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ`,
pe.Location AS `Khu Vực`
FROM people pe
WHERE pe.Team = '' OR pe.Team IS NULL;
(CẢNH BÁO BẮT BUỘC:
1. Trong CSDL Chocolates, nhân viên chưa được phân loại vào Team nào là Ches Bonnell (SP08, Location: Hyderabad, Team: '')!
2. Lọc chính xác bằng: WHERE pe.Team = '' OR pe.Team IS NULL (hoặc tìm Ches Bonnell nếu hỏi đích danh)!
3. Dùng COALESCE(NULLIF(pe.Team, ''), 'Chưa phân loại') AS `Đội Ngũ`!)
"""))

    from server.llm.datamate_bridge import has_headcount_qualifier_conflict

    # 0.00 Số lượng nhân viên bán hàng / Headcount theo từng Đội ngũ (Team) hoặc Khu vực (Location)
    is_headcount_q = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "headcount", "salesperson", "sales person", "người bán", "sales rep", "sales reps"])
        and any(k in q_low for k in ["số lượng", "quy mô", "bao nhiêu", "đếm", "phân bổ", "cơ cấu", "phân chia", "mỗi team có", "từng team có", "từng đội có"])
        and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền bán", "bán được bao nhiêu tiền", "doanh thu bao nhiêu", "tháng", "quý"])
        and not has_headcount_qualifier_conflict(q_low)
    )
    if is_headcount_q:
        group_by_loc = any(k in q_low for k in ["khu vực", "địa điểm", "location", "vị trí", "thành phố", "city"]) and not any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm"])
        if group_by_loc:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN THEO TỪNG KHU VỰC / LOCATION):
SELECT 
pe.Location AS `Khu Vực`,
COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`
FROM people pe
WHERE pe.Location != '' AND pe.Location IS NOT NULL
GROUP BY pe.Location
ORDER BY `Số Lượng Nhân Viên` DESC;
(CẢNH BÁO BẮT BUỘC: 
1. TUYỆT ĐỐI KHÔNG TRUY VẤN BẢNG sales! TUYỆT ĐỐI KHÔNG TÍNH SUM(Boxes) HAY SUM(Amount)!
2. BẮT BUỘC TRUY VẤN TỪ BẢNG people BẰNG HÀM COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`!
3. Nhóm theo Location và ORDER BY `Số Lượng Nhân Viên` DESC!)
"""))
        else:
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN BÁN HÀNG PHÂN BỔ THEO TỪNG TEAM / ĐỘI NGŨ):
SELECT 
pe.Team AS `Đội Ngũ`,
COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`,
ROUND(COUNT(DISTINCT pe.SPID) * 100.0 / (SELECT COUNT(*) FROM people WHERE Team != '' AND Team IS NOT NULL), 2) AS `Tỷ Lệ (%)`
FROM people pe
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY `Số Lượng Nhân Viên` DESC;
(CẢNH BÁO BẮT BUỘC:
1. TUYỆT ĐỐI KHÔNG TRUY VẤN BẢNG sales! TUYỆT ĐỐI KHÔNG TÍNH SUM(Boxes) HAY SUM(Amount)!
2. BẮT BUỘC TRUY VẤN TỪ BẢNG people BẰNG HÀM COUNT(DISTINCT pe.SPID) AS `Số Lượng Nhân Viên`!
3. Nhóm theo Team, lọc bỏ các dòng rỗng, tính đầy đủ số lượng và tỷ lệ, ORDER BY `Số Lượng Nhân Viên` DESC!)
"""))

    # 0.002 Truy vấn Kép 2 Đầu Cực Trị (Top N Cao Nhất VÀ Bottom M Thấp Nhất)
    dual_ext_sql = build_chocolates_dual_extreme_sql(user_query, dialect=dialect)
    if dual_ext_sql:
        _, _top_n_ext, _bot_n_ext = parse_top_bottom_extremes(user_query)
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TRUY VẤN KÉP 2 ĐẦU CỰC TRỊ: TOP {_top_n_ext} CAO NHẤT VÀ TOP {_bot_n_ext} THẤP NHẤT):
{dual_ext_sql}
(CẢNH BÁO BẮT BUỘC:
1. Người dùng yêu cầu lấy ĐỒNG THỜI cả {_top_n_ext} đối tượng CAO NHẤT VÀ {_bot_n_ext} đối tượng THẤP NHẤT (tổng cộng {_top_n_ext + _bot_n_ext} dòng)!
2. TUYỆT ĐỐI KHÔNG ĐƯỢC chỉ dùng `ORDER BY ... DESC LIMIT {_top_n_ext}` làm mất nhóm thấp nhất!
3. BẮT BUỘC dùng CTE 2 bước (`BaseStats` và `RankedStats` với `ROW_NUMBER() OVER (ORDER BY ... DESC) AS rn_high` và `ROW_NUMBER() OVER (ORDER BY ... ASC) AS rn_low`), sau đó lọc `WHERE rn_high <= {_top_n_ext} OR rn_low <= {_bot_n_ext}` và gắn nhãn `Nhóm Xếp Hạng`!)
"""))

    # 0.005 Báo cáo kết quả kinh doanh / Lãi, Lỗ (P&L - Profit & Loss)
    is_catalog_price_q = any(k in q_low for k in ["đơn giá niêm yết", "giá niêm yết", "cost per box cao nhất", "cost per box thấp nhất", "cost_per_box cao nhất", "cost_per_box thấp nhất"]) or (
        any(k in q_low for k in ["cost per box", "cost_per_box"]) and any(k in q_low for k in ["sản phẩm nào", "mặt hàng nào", "cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất"]) and not any(k in q_low for k in ["doanh thu", "sales", "lợi nhuận", "profit", "báo cáo"])
    )

    is_pnl_q = (not is_catalog_price_q) and (any(k in q_low for k in [
        "lãi, lỗ", "lãi lỗ", "lãi", "lỗ", "kết quả kinh doanh", "profit and loss", "p&l", "pnl", "cost_per_box",
        "chi phí", "cost", "giá vốn", "cogs", "lợi nhuận ròng", "net profit"
    ]) or (
        any(k in q_low for k in ["lợi nhuận", "profit", "biên lợi nhuận", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận"]) 
        and any(k in q_low for k in ["tháng", "quý", "năm", "month", "quarter", "báo cáo", "doanh thu", "chi phí", "sản phẩm", "từng", "product"])
    ))

    if is_pnl_q:
        yr_match = re.search(r'\b(20\d{2})\b', q_low)
        yr_filter = ""
        yr_where = ""
        yr_label = ""
        if yr_match:
            yr_val = yr_match.group(1)
            yr_filter = f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}"
            yr_where = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
            yr_label = f" NĂM {yr_val}"

        qtr_expr = (
            "strftime('%Y', s.SaleDate) || '-Q' || ((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
            if is_sqlite else
            "CONCAT(YEAR(s.SaleDate), '-Q', QUARTER(s.SaleDate))"
        )

        has_month = any(k in q_low for k in ["tháng", "month"])
        has_quarter = any(k in q_low for k in ["quý", "quarter"])
        has_country = any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"])
        has_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        has_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"])
        profit_alias = "Lợi Nhuận Ròng ($)" if any(k in q_low for k in ["ròng", "net"]) else "Lợi Nhuận ($)"

        # 1. P&L theo Quốc Gia kết hợp Tháng / Quý
        if has_country or (has_month and not has_product and not has_team):
            if has_month and has_quarter:
                time_cols = f"    {date_expr} AS `Tháng`,\n    {qtr_expr} AS `Quý`,\n    g.Geo AS `Quốc Gia`,"
                group_cols = "`Tháng`, `Quý`, `Quốc Gia`"
                order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
                chart_tip = f"Dùng {date_expr} AS `Tháng` làm trục thời gian và g.Geo AS `Quốc Gia` để vẽ đa đường!"
            elif has_quarter and not has_month:
                time_cols = f"    {qtr_expr} AS `Quý`,\n    g.Geo AS `Quốc Gia`,"
                group_cols = "`Quý`, `Quốc Gia`"
                order_col = f"`Quý` ASC, `{profit_alias}` DESC"
                chart_tip = f"Dùng {qtr_expr} AS `Quý` làm trục thời gian!"
            else:
                time_cols = f"    {date_expr} AS `Tháng`,\n    g.Geo AS `Quốc Gia`,"
                group_cols = "`Tháng`, `Quốc Gia`"
                order_col = f"`Tháng` ASC, `{profit_alias}` DESC"
                chart_tip = f"Dùng {date_expr} AS `Tháng` làm trục thời gian!"

            where_clause = yr_where if yr_where else ""
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (BÁO CÁO KẾT QUẢ KINH DOANH LÃI/LỖ THEO QUỐC GIA{yr_label}):
SELECT 
{time_cols}
SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
JOIN geo g ON s.GeoID = g.GeoID
{where_clause}GROUP BY {group_cols}
ORDER BY {order_col};
(CẢNH BÁO BẮT BUỘC: 
1. BẮT BUỘC JOIN cả products pr VÀ geo g!
2. BẮT BUỘC tính đủ 4 chỉ số với đúng tên cột tiếng Việt: `Tổng Doanh Thu ($)`, `Tổng Chi Phí ($)`, `{profit_alias}`, `Tỷ Suất Lợi Nhuận (%)`!
3. TUYỆT ĐỐI KHÔNG dùng alias tiếng Anh kỳ lạ như Total Returns, Packaging Cost hay Boxes Cost!
4. {chart_tip})
"""))
        # 2. P&L theo Sản phẩm
        elif has_product:
            top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
            limit_clause = f"\nLIMIT {top_m.group(1)}" if top_m else ""
            time_select = f"    {date_expr} AS `Tháng`,\n" if has_month else (f"    {qtr_expr} AS `Quý`,\n" if has_quarter else "")
            category_col = "" if (has_month or has_quarter) else "    pr.Category AS `Danh Mục`,\n"
            group_p = "`Tháng`, `Sản Phẩm`" if has_month else ("`Quý`, `Sản Phẩm`" if has_quarter else "`Sản Phẩm`, `Danh Mục`")
            order_p = f"`Tháng` ASC, `{profit_alias}` DESC" if has_month else (f"`Quý` ASC, `{profit_alias}` DESC" if has_quarter else f"`{profit_alias}` DESC")
            where_clause = yr_where if yr_where else ""
            return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (BÁO CÁO KẾT QUẢ KINH DOANH LÃI/LỖ THEO SẢN PHẨM{yr_label}):
SELECT 
{time_select}    pr.Product AS `Sản Phẩm`,
{category_col}    SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / SUM(s.Amount), 2) AS `Tỷ Suất Lợi Nhuận (%)`
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_clause}GROUP BY {group_p}
ORDER BY {order_p}{limit_clause};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC JOIN products pr ON s.PID = pr.PID để lấy pr.Cost_per_box!
2. BẮT BUỘC tính đầy đủ: `Tổng Doanh Thu ($)`, `Tổng Chi Phí ($)`, `{profit_alias}`, `Tỷ Suất Lợi Nhuận (%)`!
3. KHÔNG ĐƯỢC tự ý thêm LIMIT nếu người dùng không yêu cầu Top N! Phải trả về đầy đủ tất cả sản phẩm!)
"""))

    # 0.01 Tỷ lệ đóng góp doanh thu theo nhóm sản phẩm (Category)
    _has_explicit_pct_or_contrib = (
        any(k in q_low for k in ["tỉ lệ", "tỷ lệ", "phần trăm", "percentage", "percent", "%", "tỉ trọng", "tỷ trọng", "cơ cấu", "share", "ratio"])
        or ("đóng góp" in q_low and not any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "headcount", "số hộp", "boxes", "khu vực", "region", "size", "kích thước"]))
    )
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

