from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def build_chocolates_dual_extreme_sql(user_query: str, dialect: str = "MySQL") -> str | None:
    """Sinh câu truy vấn SQL chuẩn mực lấy đồng thời Top N Cao Nhất và Bottom M Thấp Nhất
    trên CSDL Awesome Chocolates cho mọi chiều (Sản phẩm, Nhân viên, Quốc gia, Đội ngũ, Danh mục)
    và mọi chỉ số (Lợi nhuận/P&L, Tỷ suất LN, Chi phí, Doanh thu, Số hộp, Đơn giá TB, Giá trị đơn TB)."""
    is_dual, top_n, bottom_n = parse_top_bottom_extremes(user_query)
    if not is_dual:
        return None

    q_low = user_query.lower()
    is_sqlite = "sqlite" in (dialect or "").lower()

    # 1. Bộ lọc thời gian (Năm, Quý, Tháng) và Thực thể phụ
    where_conds = []
    yr_match = re.search(r"\b(20\d{2})\b", q_low)
    if yr_match:
        yr_val = yr_match.group(1)
        where_conds.append(f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}")

    qtr_match = re.search(r"\b(?:quý|quarter|q)\s*([1-4])\b", q_low)
    if qtr_match:
        q_val = qtr_match.group(1)
        where_conds.append(f"((CAST(strftime('%m', s.SaleDate) AS INTEGER) + 2) / 3) = {q_val}" if is_sqlite else f"QUARTER(s.SaleDate) = {q_val}")

    m_match = re.search(r"\b(?:tháng|month)\s*(1[0-2]|[1-9])\b", q_low)
    if m_match:
        m_val = m_match.group(1)
        where_conds.append(f"CAST(strftime('%m', s.SaleDate) AS INTEGER) = {m_val}" if is_sqlite else f"MONTH(s.SaleDate) = {m_val}")

    spec_team = match_chocolates_specific_team(q_low)
    spec_country = match_chocolates_specific_country(q_low)

    # 2. Xác định thực thể gom nhóm chính (Target Dimension)
    is_person = any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "sales rep", "thành viên"])
    is_country = any(k in q_low for k in ["quốc gia", "thị trường", "country", "geo", "nước"]) and not is_person
    is_team = any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"]) and not is_person
    is_category = any(k in q_low for k in ["danh mục", "category", "nhóm sản phẩm", "nhóm hàng"]) and not any(k in q_low for k in ["sản phẩm", "product"])

    joins = []
    if is_person:
        joins.append("JOIN people pe ON s.SPID = pe.SPID")
        dim_select = "        pe.Salesperson AS `Nhân Viên`,\n        COALESCE(NULLIF(pe.Team, ''), 'Chưa phân nhóm') AS `Đội Ngũ`,"
        group_by = "pe.SPID, pe.Salesperson, pe.Team"
        outer_dims = ["`Nhân Viên`", "`Đội Ngũ`"]
        if spec_team:
            where_conds.append(f"pe.Team = '{spec_team}'")
    elif is_country:
        joins.append("JOIN geo g ON s.GeoID = g.GeoID")
        dim_select = "        g.Geo AS `Quốc Gia`,\n        g.Region AS `Khu Vực`,"
        group_by = "g.GeoID, g.Geo, g.Region"
        outer_dims = ["`Quốc Gia`", "`Khu Vực`"]
    elif is_team:
        joins.append("JOIN people pe ON s.SPID = pe.SPID")
        where_conds.append("pe.Team IS NOT NULL AND pe.Team != ''")
        dim_select = "        pe.Team AS `Đội Ngũ`,"
        group_by = "pe.Team"
        outer_dims = ["`Đội Ngũ`"]
    elif is_category:
        joins.append("JOIN products pr ON s.PID = pr.PID")
        dim_select = "        pr.Category AS `Danh Mục`,"
        group_by = "pr.Category"
        outer_dims = ["`Danh Mục`"]
    else:
        # Mặc định: Sản phẩm (Product)
        joins.append("JOIN products pr ON s.PID = pr.PID")
        dim_select = "        pr.Product AS `Sản Phẩm`,\n        pr.Category AS `Danh Mục`,"
        group_by = "pr.PID, pr.Product, pr.Category"
        outer_dims = ["`Sản Phẩm`", "`Danh Mục`"]

    if spec_country and not is_country:
        if "JOIN geo g ON s.GeoID = g.GeoID" not in joins:
            joins.append("JOIN geo g ON s.GeoID = g.GeoID")
        where_conds.append(f"g.Geo = '{spec_country}'")
    if spec_team and not is_person and not is_team:
        if "JOIN people pe ON s.SPID = pe.SPID" not in joins:
            joins.append("JOIN people pe ON s.SPID = pe.SPID")
        where_conds.append(f"pe.Team = '{spec_team}'")

    # 3. Xác định chỉ số đo lường & cột xếp hạng mục tiêu (Target Metric)
    is_pnl = any(k in q_low for k in [
        "lợi nhuận", "lãi", "lỗ", "profit", "chi phí", "giá vốn", "cost", "cogs",
        "tỷ suất", "tỉ suất", "biên lợi nhuận", "margin", "p&l", "pnl", "kết quả kinh doanh"
    ])
    is_profit_per_box = any(k in q_low for k in ["lợi nhuận trên mỗi hộp", "lợi nhuận mỗi hộp", "profit per box"])
    is_price_per_box = any(k in q_low for k in ["đơn giá trung bình", "giá trung bình mỗi hộp", "revenue per box", "avg price per box", "giá mỗi hộp"]) and not is_profit_per_box
    is_aov = any(k in q_low for k in ["giá trị đơn hàng trung bình", "đơn hàng trung bình", "trung bình mỗi đơn", "aov", "avg order value"])
    is_boxes = any(k in q_low for k in ["số hộp", "số lượng hộp", "nhiều hộp", "ít hộp", "hộp", "thùng", "boxes", "sản lượng"]) and not is_pnl and not is_price_per_box
    is_orders = any(k in q_low for k in ["số đơn hàng", "số giao dịch", "nhiều đơn", "ít đơn", "orders", "transactions"]) and not is_aov

    if is_pnl or is_profit_per_box:
        if "JOIN products pr ON s.PID = pr.PID" not in joins:
            joins.append("JOIN products pr ON s.PID = pr.PID")
        profit_alias = "Lợi Nhuận Ròng ($)" if any(k in q_low for k in ["ròng", "net"]) else "Lợi Nhuận ($)"
        if is_profit_per_box:
            metrics_select = f"""        ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS `Lợi Nhuận/Hộp ($)`,
        ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`"""
            outer_metrics = ["`Lợi Nhuận/Hộp ($)`", f"`{profit_alias}`", "`Tổng Doanh Thu ($)`", "`Tổng Số Hộp`"]
            rank_col = "`Lợi Nhuận/Hộp ($)`"
        else:
            metrics_select = f"""        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS `Tổng Chi Phí ($)`,
        ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box), 2) AS `{profit_alias}`,
        ROUND(SUM(s.Amount - s.Boxes * pr.Cost_per_box) * 100.0 / NULLIF(SUM(s.Amount), 0), 2) AS `Tỷ Suất Lợi Nhuận (%)`"""
            outer_metrics = ["`Tổng Doanh Thu ($)`", "`Tổng Chi Phí ($)`", f"`{profit_alias}`", "`Tỷ Suất Lợi Nhuận (%)`"]
            if any(k in q_low for k in ["tỷ suất", "tỉ suất", "biên lợi nhuận", "margin"]):
                rank_col = "`Tỷ Suất Lợi Nhuận (%)`"
            elif any(k in q_low for k in ["chi phí", "giá vốn", "cost", "cogs"]) and not any(k in q_low for k in ["lợi nhuận", "lãi", "profit"]):
                rank_col = "`Tổng Chi Phí ($)`"
            else:
                rank_col = f"`{profit_alias}`"
    elif is_price_per_box:
        metrics_select = """        ROUND(SUM(s.Amount) * 1.0 / NULLIF(SUM(s.Boxes), 0), 2) AS `Đơn Giá TB/Hộp ($)`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`"""
        outer_metrics = ["`Đơn Giá TB/Hộp ($)`", "`Tổng Doanh Thu ($)`", "`Tổng Số Hộp`"]
        rank_col = "`Đơn Giá TB/Hộp ($)`"
    elif is_aov:
        metrics_select = """        ROUND(AVG(s.Amount), 2) AS `Giá Trị Đơn TB ($)`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        COUNT(*) AS `Số Đơn Hàng`"""
        outer_metrics = ["`Giá Trị Đơn TB ($)`", "`Tổng Doanh Thu ($)`", "`Số Đơn Hàng`"]
        rank_col = "`Giá Trị Đơn TB ($)`"
    elif is_boxes:
        metrics_select = """        SUM(s.Boxes) AS `Tổng Số Hộp`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`"""
        outer_metrics = ["`Tổng Số Hộp`", "`Tổng Doanh Thu ($)`"]
        rank_col = "`Tổng Số Hộp`"
    elif is_orders:
        metrics_select = """        COUNT(*) AS `Số Đơn Hàng`,
        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`"""
        outer_metrics = ["`Số Đơn Hàng`", "`Tổng Doanh Thu ($)`", "`Tổng Số Hộp`"]
        rank_col = "`Số Đơn Hàng`"
    else:
        metrics_select = """        SUM(s.Amount) AS `Tổng Doanh Thu ($)`,
        SUM(s.Boxes) AS `Tổng Số Hộp`,
        ROUND(AVG(s.Amount), 2) AS `Giá Trị Đơn TB ($)`"""
        outer_metrics = ["`Tổng Doanh Thu ($)`", "`Tổng Số Hộp`", "`Giá Trị Đơn TB ($)`"]
        rank_col = "`Tổng Doanh Thu ($)`"

    joins_str = "\n    ".join(joins)
    where_str = f"\n    WHERE {' AND '.join(where_conds)}" if where_conds else ""

    top_label = f"Top {top_n} Cao Nhất" if top_n > 1 else "Cao Nhất (#1)"
    bottom_label = f"Top {bottom_n} Thấp Nhất" if bottom_n > 1 else "Thấp Nhất (#1)"

    first_dim = outer_dims[0]
    rest_dims = outer_dims[1:]
    select_outer_lines = [
        f"    {first_dim},",
        f"    CASE WHEN rn_high <= {top_n} THEN '{top_label}' ELSE '{bottom_label}' END AS `Nhóm Xếp Hạng`,"
    ]
    for d_col in rest_dims:
        select_outer_lines.append(f"    {d_col},")
    for idx_m, m_col in enumerate(outer_metrics):
        comma = "," if idx_m < len(outer_metrics) - 1 else ""
        select_outer_lines.append(f"    {m_col}{comma}")
    select_outer_str = "\n".join(select_outer_lines)

    return f"""WITH BaseStats AS (
    SELECT 
{dim_select}
{metrics_select}
    FROM sales s
    {joins_str}{where_str}
    GROUP BY {group_by}
),
RankedStats AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (ORDER BY {rank_col} DESC) AS rn_high,
        ROW_NUMBER() OVER (ORDER BY {rank_col} ASC) AS rn_low
    FROM BaseStats
)
SELECT 
{select_outer_str}
FROM RankedStats
WHERE rn_high <= {top_n} OR rn_low <= {bottom_n}
ORDER BY {rank_col} DESC;"""


def parse_threshold_query_info(q_low: str):
    """Trích xuất thông tin điều kiện lọc theo ngưỡng (Threshold Query) cho CSDL Awesome Chocolates."""
    if not q_low:
        return None

    # Loại bỏ các cụm từ gây hiểu nhầm sang từ khóa ngưỡng
    q_clean = re.sub(
        r'\b(trên thị trường|trên toàn quốc|trên thế giới|trên bảng|dưới đây|như dưới đây|'
        r'từng quý|từng tháng|từng năm|từng ngày|từng người|từng sản phẩm|từng quốc gia|từng team|'
        r'từ năm\s+\d+|từ tháng\s+\d+|từ ngày\s+\d+)\b',
        ' ',
        q_low
    )

    # Kiểm tra từ khóa so sánh ngưỡng bằng regex có ranh giới từ (word boundary)
    has_threshold_kw = (
        bool(re.search(r'\b(vượt|vượt mức|vượt quá|cao hơn|lớn hơn|thấp hơn|nhỏ hơn|nhiều hơn|ít hơn|ít nhất|tối thiểu|tối đa|over|above|under|below|exceed|more than|less than)\b|[><]=?', q_clean))
        or bool(re.search(r'\b(trên|dưới)\s+(?:\$|usd\s*)?\d+', q_clean))
        or bool(re.search(r'\btừ\s+(?:\$|usd\s*)?\d+', q_clean))
    )
    if not has_threshold_kw:
        return None

    # Nếu câu hỏi là so sánh tăng trưởng giữa các kỳ/quý/tháng (VD: tăng trưởng trên 20% so với quý 3)
    # hoặc có dấu phần trăm (%), đây là bài toán tỷ lệ phần trăm chứ không phải ngưỡng số tuyệt đối (Amount/Boxes)!
    if (
        (any(k in q_low for k in ["tăng trưởng", "growth", "tốc độ tăng"]) and any(k in q_low for k in ["so với", "vs"]))
        or re.search(r'\b(?:trên|hơn|dưới|ít nhất|tối thiểu|[><]=?)\s*\d+(?:\.\d+)?\s*%', q_low)
        or any(k in q_low for k in ["biên độ", "dao động", "price spread"])
    ):
        return None

    # Nếu câu hỏi là về đơn giá trung bình / hiệu quả bán hàng (AvgPricePerBox, RevenuePerBox...)
    # Đây là bài toán tính tỷ số hiệu quả / extrema, KHÔNG PHẢI bài toán lọc ngưỡng số lượng/doanh số đơn thuần!
    if any(k in q_low for k in ["đơn giá", "đơn giá trung bình", "giá trung bình", "bình quân mỗi hộp", "trung bình mỗi hộp", "giá bán trung bình", "avg price per box", "avgpriceperbox"]):
        return None

    # Nếu câu hỏi nói về xu hướng thời gian đơn thuần (theo từng quý, theo từng tháng, qua các quý...)
    # mà không có số liệu ngưỡng rõ ràng, không coi là threshold query
    is_time_trend = any(k in q_low for k in ["từng quý", "theo từng quý", "qua các quý", "từng tháng", "theo từng tháng", "qua các tháng", "xu hướng", "biến động", "qua từng năm"])

    # Nếu câu hỏi là về thống kê đơn hàng / giao dịch theo ngưỡng (Order Threshold Aggregation)
    # (VD: "Có bao nhiêu đơn hàng bán được trên 1,000 hộp...", "Có bao nhiêu đơn hàng đạt sản lượng từ 1,000 hộp trở lên...")
    # Đây là bài toán đếm/tổng hợp giao dịch toàn cục (WHERE s.Boxes >= X), KHÔNG PHẢI bài toán nhóm thực thể (GROUP BY pe.Team HAVING ...)!
    if (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions"])
        and not any(k in q_low for k in [
            "theo từng", "mỗi", "từng", "nào", "những", "danh sách", "ai",
            "nhân viên", "nhân sự", "salesperson", "sales person", "người bán",
            "sản phẩm", "product", "mặt hàng",
            "quốc gia", "country", "thị trường", "geo",
            "team", "đội ngũ", "nhóm"
        ])
    ):
        return None

    val = None
    m_b = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:tỷ|ty|b|billion)\b', q_clean)
    m_m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:tr|triệu|trieu|m|million)\b', q_clean)
    m_k = re.search(r'(\d+(?:[.,]\d+)?)\s*k\b', q_clean)
    m_num = re.search(r'(?:mức\s*|trên\s*|hơn\s*|dưới\s*|từ\s*|[><]=?\s*)(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)', q_clean)

    if m_b:
        val = float(m_b.group(1).replace(',', '.')) * 1_000_000_000
    elif m_m:
        val = float(m_m.group(1).replace(',', '.')) * 1_000_000
    elif m_k:
        val = float(m_k.group(1).replace(',', '.')) * 1_000
    elif m_num:
        raw = m_num.group(1).replace(',', '').replace('.', '')
        candidate_val = float(raw)
        # Loại trừ năm lịch (1980 - 2040) nếu không có phân cách hàng nghìn
        if 1980 <= candidate_val <= 2040 and ',' not in m_num.group(1) and '.' not in m_num.group(1):
            val = None
        else:
            val = candidate_val
    else:
        m_any = re.search(r'\b(\d{1,3}(?:[.,]\d{3})+|\d{4,})\b', q_clean)
        if m_any:
            raw = m_any.group(1).replace(',', '').replace('.', '')
            candidate_val = float(raw)
            if 1980 <= candidate_val <= 2040 and ',' not in m_any.group(1) and '.' not in m_any.group(1):
                val = None
            else:
                val = candidate_val

    if not val or val <= 0:
        return None

    if is_time_trend and not (m_b or m_m or m_k or (m_num and val >= 10000)):
        return None

    op = '>'
    if any(k in q_clean for k in ['ít nhất', 'tối thiểu', '>=', 'at least', 'minimum']) or re.search(r'\btừ\s+\d+', q_clean):
        op = '>='
    elif any(k in q_clean for k in ['thấp hơn', 'nhỏ hơn', 'ít hơn', '<', 'under', 'below', 'less than']) or re.search(r'\bdưới\s+\d+', q_clean):
        op = '<'
    elif any(k in q_clean for k in ['tối đa', '<=', 'at most', 'maximum']):
        op = '<='
    elif any(k in q_clean for k in ['vượt', 'lớn hơn', 'cao hơn', 'nhiều hơn', 'hơn', '>', 'over', 'above', 'exceed']) or re.search(r'\btrên\s+\d+', q_clean):
        op = '>'

    # Phân biệt ngưỡng đo lường bằng Tiền (Amount) hay Sản lượng (Boxes):
    amount_cues = ["usd", "$", "đô", "vnd", "đồng", "doanh số", "doanh thu", "tiền"]
    box_cues = ["hộp", "hop", "thùng", "thung", "boxes", "sản lượng"]

    m_thresh_phrase = re.search(r'(?:doanh số|doanh thu|sản lượng|số hộp)?\s*(?:mức\s*|trên\s*|hơn\s*|dưới\s*|từ\s*|[><]=?\s*)\s*(?:\$|usd\s*)?\d+(?:[.,]\d+)?\s*(?:tỷ|ty|b|billion|tr|triệu|trieu|m|million|k)?\s*(?:usd|\$|đô|vnd|đồng|hộp|hop|thùng|thung|boxes)?', q_low)
    thresh_str = m_thresh_phrase.group(0) if m_thresh_phrase else q_low

    is_amount_thresh = any(k in thresh_str for k in amount_cues) or any(k in q_low for k in ["doanh số", "doanh thu", "usd", "$"])
    is_box_thresh = any(k in thresh_str for k in box_cues)

    if is_amount_thresh and not any(k in thresh_str for k in box_cues):
        has_boxes = False
    elif is_box_thresh and not any(k in thresh_str for k in amount_cues):
        has_boxes = True
    else:
        has_boxes = any(k in q_low for k in ['hộp', 'hop', 'thùng', 'thung', 'boxes']) and not is_amount_thresh

    entity_type = None
    if any(k in q_low for k in ['nhân viên', 'nhân sự', 'salesperson', 'sales person', 'người bán', 'ai bán', 'ai có', 'thành viên', 'sales rep', 'rep', 'yummies', 'delish', 'jucies']) and not match_chocolates_specific_person(q_low):
        entity_type = 'person'
    elif any(k in q_low for k in ['sản phẩm', 'product', 'mặt hàng', 'kẹo', 'socola', 'chocolate']) and not match_chocolates_specific_product(q_low):
        entity_type = 'product'
    elif any(k in q_low for k in ['quốc gia', 'country', 'thị trường', 'geo']) and not match_chocolates_specific_country(q_low):
        entity_type = 'geo'
    elif (
        any(k in q_low for k in ['đội ngũ', 'team', 'nhóm bán hàng', 'nhóm kinh doanh', 'đội bán hàng', 'đội kinh doanh'])
        or ('nhóm' in q_low and any(k in q_low for k in ['bán hàng', 'kinh doanh', 'sales', 'nhân sự']))
    ) and not any(k in q_low for k in ['yummies', 'delish', 'jucies', 'đơn hàng', 'giao dịch', 'sản phẩm', 'mặt hàng', 'bars', 'bites', 'khách hàng']):
        entity_type = 'team'

    if not entity_type:
        return None

    return {
        'val': int(val),
        'op': op,
        'has_boxes': has_boxes,
        'entity_type': entity_type
    }

