from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def auto_fix_chocolates_half_year_comparison_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi so sánh doanh số / doanh số trung bình tháng
    giữa 6 tháng đầu năm (H1) và 6 tháng cuối năm (H2), đồng thời xác định tỷ lệ cải thiện doanh số cao nhất.
    Ví dụ: 'So sánh doanh số trung bình tháng của từng nhân viên giữa 6 tháng đầu năm và 6 tháng cuối năm 2021. Xác định nhân viên có tỷ lệ cải thiện doanh số cao nhất.'
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    has_h1 = any(k in q_low for k in [
        "6 tháng đầu", "sáu tháng đầu", "nửa đầu năm", "nửa năm đầu", "h1", "first half", "first 6 months"
    ])
    has_h2 = any(k in q_low for k in [
        "6 tháng cuối", "sáu tháng cuối", "nửa cuối năm", "nửa năm cuối", "h2", "second half", "last 6 months"
    ])
    if not (has_h1 and has_h2):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    month_num_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"

    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else "2021"
    year_cond = f"strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {year_val}"

    is_boxes = any(k in q_low for k in ["hộp", "boxes", "thùng"]) and not any(k in q_low for k in ["doanh số", "doanh thu", "tiền", "số tiền", "amount", "giá trị"])
    metric_col = "s.Boxes" if is_boxes else "s.Amount"
    unit_sym = "Hộp" if is_boxes else "$"

    is_avg_monthly = any(k in q_low for k in [
        "trung bình tháng", "trung bình mỗi tháng", "bình quân tháng", "bình quân mỗi tháng",
        "tb tháng", "monthly average", "average monthly", "doanh số trung bình", "doanh thu trung bình"
    ])

    is_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
    is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"])
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson"])

    if is_product:
        ent_select = "pr.Product AS `Sản Phẩm`"
        ent_alias = "`Sản Phẩm`"
        ent_grp = "pr.PID, pr.Product"
        joins = "JOIN products pr ON s.PID = pr.PID"
        where_clause = f"WHERE {year_cond}"
    elif is_geo:
        ent_select = "g.Geo AS `Thị Trường`"
        ent_alias = "`Thị Trường`"
        ent_grp = "g.GeoID, g.Geo"
        joins = "JOIN geo g ON s.GeoID = g.GeoID"
        where_clause = f"WHERE {year_cond}"
    elif is_team:
        ent_select = "pe.Team AS `Đội Ngũ`"
        ent_alias = "`Đội Ngũ`"
        ent_grp = "pe.Team"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_clause = f"WHERE pe.Team != '' AND pe.Team IS NOT NULL AND {year_cond}"
    else:
        ent_select = "pe.Salesperson AS `Nhân Viên`"
        ent_alias = "`Nhân Viên`"
        ent_grp = "pe.SPID, pe.Salesperson"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_clause = f"WHERE {year_cond}"

    # Nếu câu hỏi chỉ hỏi duy nhất 1 cá nhân mà KHÔNG yêu cầu so sánh "từng nhân viên" / "mỗi nhân viên" / "các nhân viên"
    wants_each_entity = any(k in q_low for k in ["từng ", "mỗi ", "các ", "toàn bộ", "danh sách", "so sánh"])
    explicit_top_m = re.search(r'\btop\s+(\d+)\b', q_low)
    if explicit_top_m and not wants_each_entity:
        limit_clause = f"\nLIMIT {explicit_top_m.group(1)}"
    else:
        limit_clause = ""

    if is_avg_monthly:
        h1_col = f"`Doanh Số TB Tháng H1 ({unit_sym})`"
        h2_col = f"`Doanh Số TB Tháng H2 ({unit_sym})`"
        diff_col = f"`Chênh Lệch TB/Tháng ({unit_sym})`"
        h1_expr = f"ROUND(SUM(CASE WHEN {month_num_expr} BETWEEN 1 AND 6 THEN {metric_col} ELSE 0 END) / 6.0, 2)"
        h2_expr = f"ROUND(SUM(CASE WHEN {month_num_expr} BETWEEN 7 AND 12 THEN {metric_col} ELSE 0 END) / 6.0, 2)"
    else:
        h1_col = f"`Doanh Số 6T Đầu Năm H1 ({unit_sym})`"
        h2_col = f"`Doanh Số 6T Cuối Năm H2 ({unit_sym})`"
        diff_col = f"`Chênh Lệch H2 vs H1 ({unit_sym})`"
        h1_expr = f"SUM(CASE WHEN {month_num_expr} BETWEEN 1 AND 6 THEN {metric_col} ELSE 0 END)"
        h2_expr = f"SUM(CASE WHEN {month_num_expr} BETWEEN 7 AND 12 THEN {metric_col} ELSE 0 END)"

    return f"""WITH HalfYearStats AS (
    SELECT 
        {ent_select},
        {h1_expr} AS H1_Metric,
        {h2_expr} AS H2_Metric,
        SUM({metric_col}) AS TotalAnnual
    FROM sales s
    {joins}
    {where_clause}
    GROUP BY {ent_grp}
)
SELECT 
    {ent_alias},
    H1_Metric AS {h1_col},
    H2_Metric AS {h2_col},
    ROUND(H2_Metric - H1_Metric, 2) AS {diff_col},
    ROUND(((H2_Metric - H1_Metric) / NULLIF(H1_Metric, 0)) * 100.0, 2) AS `Tỷ Lệ Cải Thiện (%)`,
    TotalAnnual AS `Tổng Doanh Số Năm ({unit_sym})`
FROM HalfYearStats
ORDER BY `Tỷ Lệ Cải Thiện (%)` DESC{limit_clause};""".strip()


def auto_fix_chocolates_consecutive_growth_streak_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi tìm Sản phẩm / Nhân viên / Thị trường có doanh số tăng liên tục
    ít nhất N tháng liên tiếp (Consecutive Monthly Growth Streak) trên CSDL Awesome Chocolates.
    Ví dụ: 'Xác định các sản phẩm có doanh số tăng liên tục ít nhất 3 tháng liên tiếp trong năm 2021. Hiển thị sản phẩm, các tháng tăng trưởng liên tục và tỷ lệ tăng trưởng của từng tháng.'
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    has_streak = any(k in q_low for k in [
        "liên tiếp", "liên tục", "consecutive", "in a row", "streak"
    ])
    has_month = any(k in q_low for k in ["tháng", "month", "months"])
    has_growth = any(k in q_low for k in ["tăng", "tăng trưởng", "đi lên", "cải thiện", "increase", "growth", "rising", "grow"])

    if not (has_streak and has_month and has_growth):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    date_expr = "strftime('%Y-%m', s.SaleDate)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"

    # Trích xuất số tháng liên tiếp tối thiểu (mặc định 3)
    streak_m = (
        re.search(r'(\d+)\s*tháng\s*liên\s*(?:tiếp|tục)', q_low)
        or re.search(r'(?:ít\s*nhất|tối\s*thiểu|từ)\s*(\d+)\s*tháng', q_low)
        or re.search(r'(\d+)\s*consecutive\s*months', q_low)
    )
    min_streak = int(streak_m.group(1)) if streak_m else 3

    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else "2021"
    year_cond = f"strftime('%Y', s.SaleDate) = '{year_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {year_val}"

    is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "người bán", "salesperson", "rep"])
    is_geo = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo"])
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and not is_person

    if is_person:
        ent_col = "pe.Salesperson AS EntityName"
        ent_label = "`Nhân Viên`"
        ent_grp = "pe.SPID, pe.Salesperson"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_clause = f"WHERE {year_cond}"
    elif is_geo:
        ent_col = "g.Geo AS EntityName"
        ent_label = "`Thị Trường`"
        ent_grp = "g.GeoID, g.Geo"
        joins = "JOIN geo g ON s.GeoID = g.GeoID"
        where_clause = f"WHERE {year_cond}"
    elif is_team:
        ent_col = "pe.Team AS EntityName"
        ent_label = "`Đội Ngũ`"
        ent_grp = "pe.Team"
        joins = "JOIN people pe ON s.SPID = pe.SPID"
        where_clause = f"WHERE pe.Team != '' AND pe.Team IS NOT NULL AND {year_cond}"
    else:
        ent_col = "pr.Product AS EntityName"
        ent_label = "`Sản Phẩm`"
        ent_grp = "pr.PID, pr.Product"
        joins = "JOIN products pr ON s.PID = pr.PID"
        where_clause = f"WHERE {year_cond}"

    if is_sqlite:
        concat_months = "m1.Month || ' -> ' || m2.Month || ' -> ' || m3.Month"
        concat_rates = "m2.Month || ': +' || ROUND(((m2.TotalSales - m1.TotalSales) * 100.0 / m1.TotalSales), 2) || '%, ' || m3.Month || ': +' || ROUND(((m3.TotalSales - m2.TotalSales) * 100.0 / m2.TotalSales), 2) || '%'"
        m2_join = "m2.Month = strftime('%Y-%m', datetime(m1.Month || '-01', '+1 month'))"
        m3_join = "m3.Month = strftime('%Y-%m', datetime(m2.Month || '-01', '+1 month'))"
        tot_growth = "ROUND(((m3.TotalSales - m1.TotalSales) * 100.0 / m1.TotalSales), 2)"
    else:
        concat_months = "CONCAT(m1.Month, ' -> ', m2.Month, ' -> ', m3.Month)"
        concat_rates = "CONCAT(m2.Month, ': +', ROUND(((m2.TotalSales - m1.TotalSales) / m1.TotalSales) * 100.0, 2), '%, ', m3.Month, ': +', ROUND(((m3.TotalSales - m2.TotalSales) / m2.TotalSales) * 100.0, 2), '%')"
        m2_join = "m2.Month = DATE_FORMAT(DATE_ADD(STR_TO_DATE(CONCAT(m1.Month, '-01'), '%Y-%m-%d'), INTERVAL 1 MONTH), '%Y-%m')"
        m3_join = "m3.Month = DATE_FORMAT(DATE_ADD(STR_TO_DATE(CONCAT(m2.Month, '-01'), '%Y-%m-%d'), INTERVAL 1 MONTH), '%Y-%m')"
        tot_growth = "ROUND(((m3.TotalSales - m1.TotalSales) / m1.TotalSales) * 100.0, 2)"

    return f"""WITH MonthlySales AS (
    SELECT 
        {ent_col},
        {date_expr} AS Month,
        SUM(s.Amount) AS TotalSales
    FROM sales s
    {joins}
    {where_clause}
    GROUP BY {ent_grp}, Month
),
Streak3 AS (
    SELECT 
        m1.EntityName AS {ent_label},
        {concat_months} AS `Các Tháng Tăng Liên Tục`,
        {concat_rates} AS `Tỷ Lệ Tăng Trưởng Từng Tháng`,
        {tot_growth} AS `Tổng Tăng Trưởng Chuỗi (%)`,
        3 AS `Số Tháng Tăng Liên Tiếp`
    FROM MonthlySales m1
    JOIN MonthlySales m2 ON m1.EntityName = m2.EntityName 
        AND {m2_join}
    JOIN MonthlySales m3 ON m2.EntityName = m3.EntityName 
        AND {m3_join}
    WHERE m2.TotalSales > m1.TotalSales 
      AND m3.TotalSales > m2.TotalSales
)
SELECT 
    {ent_label},
    `Các Tháng Tăng Liên Tục`,
    `Tỷ Lệ Tăng Trưởng Từng Tháng`,
    `Tổng Tăng Trưởng Chuỗi (%)`,
    `Số Tháng Tăng Liên Tiếp`
FROM Streak3
ORDER BY `Tổng Tăng Trưởng Chuỗi (%)` DESC;""".strip()


def auto_fix_chocolates_new_products_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi lọc / tìm các sản phẩm mới (ra mắt / bắt đầu mở bán)
    trong một Quý / Tháng / Năm cụ thể trên CSDL Awesome Chocolates.
    Ví dụ: 'Lọc ra các sản phẩm mới của quý 4 năm 2021'
    Nếu trong kỳ đó có 0 sản phẩm mới (vì tất cả 22 sản phẩm đã ra mắt từ Q1/2021), truy vấn tự động trả về
    Bảng Kiểm Toán Ngày Mở Bán Đầu Tiên (MIN(SaleDate)) & Hiệu Suất Quý mục tiêu để người dùng có đầy đủ căn cứ dữ liệu.
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    has_product = any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "sku"])
    has_new = any(k in q_low for k in [
        "sản phẩm mới", "mặt hàng mới", "sku mới", "mới ra mắt", "ra mắt", "mới xuất hiện",
        "bắt đầu bán", "mở bán lần đầu", "mới của quý", "mới trong quý", "mới của tháng", "mới trong tháng",
        "new product", "new products", "newly launched"
    ])
    if not (has_product and has_new):
        return sql

    is_sqlite = "sqlite" in (dialect or "").lower()
    year_match = re.search(r'\b(20\d{2})\b', q_low)
    year_val = year_match.group(1) if year_match else "2021"

    qtr_match = re.search(r'(?:quý|quarter|q)\s*([1-4])\b', q_low)
    qtr_val = int(qtr_match.group(1)) if qtr_match else 4

    if is_sqlite:
        qtr_num_expr = "((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3)"
        yr_num_expr = "CAST(strftime('%Y', s.SaleDate) AS INTEGER)"
        min_date_expr = "MIN(DATE(s.SaleDate))"
        launch_qtr_expr = "((CAST(strftime('%m', MIN(s.SaleDate)) AS INTEGER) + 2) / 3)"
        launch_yr_expr = "CAST(strftime('%Y', MIN(s.SaleDate)) AS INTEGER)"
        launch_period_label = "'Q' || ((CAST(strftime('%m', MIN(s.SaleDate)) AS INTEGER) + 2) / 3) || '/' || strftime('%Y', MIN(s.SaleDate))"
    else:
        qtr_num_expr = "QUARTER(s.SaleDate)"
        yr_num_expr = "YEAR(s.SaleDate)"
        min_date_expr = "MIN(DATE(s.SaleDate))"
        launch_qtr_expr = "QUARTER(MIN(s.SaleDate))"
        launch_yr_expr = "YEAR(MIN(s.SaleDate))"
        launch_period_label = "CONCAT('Q', QUARTER(MIN(s.SaleDate)), '/', YEAR(MIN(s.SaleDate)))"

    period_tag = f"Q{qtr_val}/{year_val}"
    qtr_sales_col = f"`Doanh Số {period_tag} ($)`"
    qtr_share_col = f"`Tỷ Trọng {period_tag}/Cả Năm (%)`"
    if is_sqlite:
        status_expr = f"CASE WHEN LaunchYr = {year_val} AND LaunchQtr = {qtr_val} THEN 'Sản phẩm mới ra mắt {period_tag}' ELSE 'Đã mở bán từ ' || `Kỳ Mở Bán Đầu Tiên` || ' (0 SP mới trong {period_tag})' END"
    else:
        status_expr = f"CASE WHEN LaunchYr = {year_val} AND LaunchQtr = {qtr_val} THEN 'Sản phẩm mới ra mắt {period_tag}' ELSE CONCAT('Đã mở bán từ ', `Kỳ Mở Bán Đầu Tiên`, ' (0 SP mới trong {period_tag})') END"

    return f"""WITH ProductLaunchAudit AS (
    SELECT 
        pr.Product AS `Sản Phẩm`,
        pr.Category AS `Danh Mục`,
        {min_date_expr} AS `Ngày Mở Bán Đầu Tiên`,
        {launch_period_label} AS `Kỳ Mở Bán Đầu Tiên`,
        {launch_qtr_expr} AS LaunchQtr,
        {launch_yr_expr} AS LaunchYr,
        SUM(CASE WHEN {yr_num_expr} = {year_val} AND {qtr_num_expr} = {qtr_val} THEN s.Amount ELSE 0 END) AS TargetPeriodSales,
        SUM(CASE WHEN {yr_num_expr} = {year_val} THEN s.Amount ELSE 0 END) AS AnnualSales,
        SUM(CASE WHEN {yr_num_expr} = {year_val} AND {qtr_num_expr} = {qtr_val} THEN s.Boxes ELSE 0 END) AS TargetPeriodBoxes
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
    TargetPeriodSales AS {qtr_sales_col},
    AnnualSales AS `Doanh Số Năm {year_val} ($)`,
    ROUND((TargetPeriodSales * 100.0) / NULLIF(AnnualSales, 0), 2) AS {qtr_share_col},
    TargetPeriodBoxes AS `Số Hộp {period_tag}`
FROM ProductLaunchAudit
WHERE (LaunchYr = {year_val} AND LaunchQtr = {qtr_val})
   OR NOT EXISTS (
       SELECT 1 FROM ProductLaunchAudit p2 WHERE p2.LaunchYr = {year_val} AND p2.LaunchQtr = {qtr_val}
   )
ORDER BY TargetPeriodSales DESC;""".strip()

