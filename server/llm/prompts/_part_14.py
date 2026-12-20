from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5(*, _has_explicit_pct_or_contrib=None, amt_m=None, box_m=None, calc_avg=None, cond_expr=None, cond_label=None, date_expr=None, desc_label=None, desc_parts=None, has_sales=None, is_boxes=None, is_geo=None, is_lowest=None, is_person=None, is_sqlite=None, is_team=None, joins=None, k=None, limit_clause=None, limit_label=None, limit_str=None, limit_val=None, m_expr=None, metric_col=None, op=None, order_col=None, q_low=None, qtr_expr=None, qtr_num_expr=None, qtr_val=None, raw_val=None, req_limit=None, schema_low=None, seg_cat=None, sort_dir=None, team_label=None, thresh_val=None, top_m=None, where_clause=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, yr_where=None, **_extra):
    if any(k in q_low for k in ["category", "nhóm sản phẩm", "nhóm hàng", "danh mục"]) and _has_explicit_pct_or_contrib and not any(k in q_low for k in ["khu vực", "region", "apac", "europe", "americas"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.02 Tỷ lệ đóng góp doanh thu theo quốc gia / thị trường (Country / Geo)
    elif any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and _has_explicit_pct_or_contrib:
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.03 Tỷ lệ đóng góp doanh thu theo đội ngũ (Team)
    elif any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm bán hàng"]) and _has_explicit_pct_or_contrib:
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.04 Tỷ lệ đóng góp doanh thu theo sản phẩm (Product)
    elif any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "kẹo", "socola", "chocolate"]) and _has_explicit_pct_or_contrib and not any(k in q_low for k in ["khu vực", "region", "size", "kích thước"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.05 So sánh hiệu quả bán hàng giữa các thị trường / quốc gia (Ví dụ: Mỹ (USA) và Ấn Độ (India))
    elif any(k in q_low for k in ["hiệu quả", "efficiency", "effectiveness", "năng suất"]) and any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "usa", "mỹ", "india", "ấn độ"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.058 Giá trị đơn hàng trung bình của Nhân sự / Sales Person (toàn công ty hoặc theo Team cụ thể)
    elif (
        any(k in q_low for k in ["giá trị đơn hàng trung bình", "đơn hàng trung bình", "order value", "aov", "trung bình mỗi giao dịch", "trung bình trên mỗi giao dịch"])
        and any(k in q_low for k in ["nhân sự", "nhân viên", "salesperson", "sales person", "người bán", "ai là", "ai có", "sales rep", "rep"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.059 Phân tích sự chênh lệch số tiền giữa nhóm cao nhất và nhóm thấp nhất / So sánh giữa các nhóm (Team Spread / Disparity)
    elif (
        ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low or "nhóm thấp nhất" in q_low or "giữa nhóm dẫn đầu" in q_low)
        or (
            any(k in q_low for k in ["chênh lệch", "khoảng cách", "phân hóa", "disparity", "spread", "gap", "đối chiếu", "so sánh"])
            and any(k in q_low for k in ["giữa nhóm", "giữa các nhóm", "nhóm", "team", "đội ngũ", "các team", "giữa các team"])
            and not any(k in q_low for k in ["nhân sự", "nhân viên", "salesperson", "quốc gia", "country", "thị trường", "sản phẩm", "product", "phòng ban", "department", "chức danh", "title", "lương", "salary"])
        )
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.06 Giá trị đơn hàng trung bình / Số tiền trung bình theo đội ngũ / Team kinh doanh
    elif (
        any(k in q_low for k in [
            "giá trị đơn hàng trung bình", "đơn hàng trung bình", "order value", "aov",
            "số tiền trung bình", "tiền trung bình", "doanh số trung bình", "doanh thu trung bình",
            "mức bán trung bình", "trung bình mỗi đơn", "trung bình", "bình quân"
        ])
        and any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "các team", "giữa các team"])
        and not any(k in q_low for k in ["nhân sự", "nhân viên", "salesperson", "sales person", "người bán", "ai là", "sales rep", "rep"])
    ) or (
        any(k in q_low for k in ["hiệu quả", "efficiency"])
        and any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.064 Team có doanh số / số lượng hộp cao nhất / thấp nhất và sản phẩm chủ lực (Team with Flagship/Hero Product)
    elif any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and any(k in q_low for k in ["sản phẩm chủ lực", "mặt hàng chủ lực", "sản phẩm chính", "sản phẩm bán chạy nhất của họ", "sản phẩm đóng góp lớn nhất", "sản phẩm của họ là gì"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.065 So sánh tổng doanh số và số lượng hộp bán ra giữa các Team kinh doanh
    elif (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"])
        and not any(k in q_low for k in ["sản phẩm chủ lực", "mặt hàng chủ lực", "sản phẩm chính", "sản phẩm bán chạy nhất của họ", "sản phẩm của họ là gì", "sản phẩm"])
        and not any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "từng người", "từng nhân viên", "thành viên", "ai", "ai bán", "ai có", "riêng team", "team delish", "team yummies", "team jucies", "delish", "yummies", "jucies"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.07 Lợi nhuận trung bình trên mỗi hộp / Tỷ suất lợi nhuận (Profit per box / Profit Margin)
    elif any(k in q_low for k in [
        "profit per box", "lợi nhuận trên mỗi hộp", "lợi nhuận mỗi hộp", 
        "lợi nhuận trung bình trên mỗi hộp", "tỷ suất lợi nhuận", "tỉ suất lợi nhuận",
        "tỷ suất", "tỉ suất", "profit margin", "margin", "lợi nhuận", "profit"
    ]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b11(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.0779 Tốc độ tăng trưởng doanh số theo từng Quý của từng Team (Quý 1 đến Quý 4) / QoQ Team Growth Rate
    elif (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh", "các team", "từng team", "mỗi team", "các đội", "từng đội", "các nhóm", "từng nhóm", "mỗi nhóm"])
        and any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "quý 1", "quý 4", "q1", "q4", "4 quý"])
        and not any(k in q_low for k in ["so với", "vs", "so voi", "sản phẩm", "product", "nhân viên", "salesperson"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b12(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.078 So sánh tăng trưởng doanh số theo Quý giữa 2 mốc quý cụ thể (Quarter-over-Quarter Growth Comparison)
    elif (
        any(k in q_low for k in ["tăng trưởng", "tốc độ tăng", "tỷ lệ tăng", "tỉ lệ tăng", "tăng hơn", "tăng trên", "tăng ít nhất", "growth", "cải thiện", "mạnh nhất"])
        and any(k in q_low for k in ["quý", "quarter", "q1", "q2", "q3", "q4"])
        and (
            any(k in q_low for k in ["so với", "vs", "so voi", "giữa", "từ", "và", "qua 2 quý", "hai quý"])
            or len(re.findall(r'(?:quý|q)\s*[1-4]', q_low)) >= 2
        )
    ):
        # Trích xuất 2 quý và năm: VD "quý 4/2021", "quý 3/2021" hoặc "giữa quý 1 và quý 2 năm 2022"
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.078 Tìm sản phẩm luôn đạt doanh số trên ngưỡng X USD trong tất cả các quý của năm Y
    elif (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter", "tất cả các quý", "4 quý", "mỗi quý"])
        and (
            any(k in q_low for k in ["luôn đạt", "đạt doanh số", "doanh số trên", "doanh thu trên", "trên", "vượt", "tối thiểu", ">", ">="])
            or any(k in q_low for k in ["ổn định", "nhất quán", "duy trì"])
        )
        and not any(k in q_low for k in ["tăng hạng", "giảm hạng", "thay đổi thứ hạng", "top 5"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b13(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.079 Xếp hạng sản phẩm theo doanh số trong từng quý, so sánh thứ hạng giữa các quý
    elif (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter"])
        and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.08 Doanh thu theo từng quý (Quarterly Trend) - theo Quốc gia cụ thể, theo Team, theo Sản phẩm, hoặc Toàn công ty
    elif (
        any(k in q_low for k in ["quý", "quarter", "từng quý", "theo quý", "qua các quý", "quarterly"])
        and not (any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"]) and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5"]))
        and not (any(k in q_low for k in ["tăng trưởng", "growth", "tăng hơn", "tăng trên", "tăng ít nhất"]) and any(k in q_low for k in ["so với", "vs"]))
        and not any(k in q_low for k in ["nhân sự", "nhân viên", "salesperson", "sales person", "người bán"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.09 Doanh thu của một Quốc gia cụ thể (India, USA, Canada...) qua các tháng
    elif match_chocolates_specific_country(q_low) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thời gian", "xu hướng", "thay đổi", "biến động"]) and not any(k in q_low for k in ["sản phẩm", "product", "nhân viên", "salesperson"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b14(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.1 Doanh thu theo từng quốc gia (Country) qua các tháng (đa quốc gia)
    elif any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thay đổi", "xu hướng", "biến động"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b15(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.18 Doanh số của một sản phẩm cụ thể (ví dụ: 85% Dark Bars, Mint Chip Choco...) qua các tháng
    elif match_chocolates_specific_product(q_low) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thời gian", "xu hướng", "thay đổi", "biến động"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b16(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.19 Doanh số của một nhân viên cụ thể (ví dụ: Ches Bonnell, Brijesh Shah...) qua các tháng
    elif match_chocolates_specific_person(q_low) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thời gian", "xu hướng", "thay đổi", "biến động"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b17(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b1(*, is_sqlite=None, q_low=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_inner = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_inner = f" WHERE strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP DOANH THU CỦA TỪNG NHÓM SẢN PHẨM / CATEGORY{yr_label}):
SELECT 
pr.Category AS Category,
SUM(s.Amount) AS TotalSales,
ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.Category
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và products pr ON s.PID = pr.PID! BẮT BUỘC tính cột Percentage bằng ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage! Nhóm theo pr.Category!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b2(*, is_sqlite=None, q_low=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_inner = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_inner = f" WHERE strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP DOANH THU CỦA TỪNG QUỐC GIA / COUNTRY{yr_label}):
SELECT 
g.Geo AS Country,
SUM(s.Amount) AS TotalSales,
ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{yr_filter}GROUP BY g.Geo
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và geo g ON s.GeoID = g.GeoID! BẮT BUỘC tính cột Percentage bằng ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage! Nhóm theo g.Geo!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b3(*, is_sqlite=None, q_low=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_inner = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f" AND strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s.SaleDate) = {yr_val}"
        yr_inner = f" AND strftime('%Y', s2.SaleDate) = '{yr_val}'" if is_sqlite else f" AND YEAR(s2.SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP DOANH THU CỦA TỪNG ĐỘI NGŨ / TEAM{yr_label}):
SELECT 
pe.Team AS Team,
SUM(s.Amount) AS TotalSales,
ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales s2 JOIN people pe2 ON s2.SPID = pe2.SPID WHERE pe2.Team != '' AND pe2.Team IS NOT NULL{yr_inner}), 2) AS Percentage
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL{yr_filter}
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID! BẮT BUỘC tính cột Percentage! Nhóm theo pe.Team!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b4(*, is_sqlite=None, q_low=None, req_limit=None, yr_filter=None, yr_inner=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_inner = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_inner = f" WHERE strftime('%Y', SaleDate) = '{yr_val}'" if is_sqlite else f" WHERE YEAR(SaleDate) = {yr_val}"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ ĐÓNG GÓP DOANH THU CỦA TỪNG SẢN PHẨM / PRODUCT{yr_label}):
SELECT 
pr.Product AS Product,
SUM(s.Amount) AS TotalSales,
ROUND(SUM(s.Amount) * 100.0 / (SELECT SUM(Amount) FROM sales{yr_inner}), 2) AS Percentage
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY pr.Product
ORDER BY TotalSales DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và products pr ON s.PID = pr.PID! BẮT BUỘC tính cột Percentage! LIMIT {req_limit}!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b5(*, q_low=None, **_extra):
    specific_geos = []
    if re.search(r'\b(usa|mỹ|hoa kỳ|united states)\b', q_low):
        specific_geos.append("'USA'")
    if re.search(r'\b(india|ấn độ|an do)\b', q_low):
        specific_geos.append("'India'")
    if re.search(r'\b(uk|nước anh|vương quốc anh|united kingdom)\b', q_low):
        specific_geos.append("'UK'")
    if re.search(r'\b(canada)\b', q_low):
        specific_geos.append("'Canada'")
    if re.search(r'\b(australia|úc)\b', q_low):
        specific_geos.append("'Australia'")
    if re.search(r'\b(new zealand)\b', q_low):
        specific_geos.append("'New Zealand'")

    geo_filter = f"WHERE g.Geo IN ({', '.join(specific_geos)})\n" if specific_geos else ""
    geos_label = " GIỮA " + " VÀ ".join(specific_geos).replace("'", "") if specific_geos else ""

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH HIỆU QUẢ BÁN HÀNG{geos_label}):
SELECT 
g.Geo AS Market,
ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS RevenuePerBox,
ROUND(AVG(s.Boxes), 2) AS AvgBoxesPerOrder,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN geo g ON s.GeoID = g.GeoID
{geo_filter}GROUP BY g.Geo
ORDER BY AvgOrderValue DESC;
(CẢNH BÁO BẮT BUỘC: So sánh hiệu quả bán hàng BẮT BUỘC phải tính các chỉ số hiệu quả gồm: Giá trị đơn hàng trung bình ROUND(AVG(s.Amount), 2) AS AvgOrderValue, Doanh thu trên mỗi hộp ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS RevenuePerBox! TUYỆT ĐỐI KHÔNG chỉ tính mỗi TotalSales!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b6(*, k=None, q_low=None, team_label=None, top_m=None, **_extra):
    specific_team = None
    for tm in ["yummies", "delish", "jucies"]:
        if tm in q_low:
            specific_team = tm.capitalize()
            break

    team_filter = f"WHERE pe.Team = '{specific_team}'\n" if specific_team else "WHERE pe.Team != '' AND pe.Team IS NOT NULL\n"
    team_label = f" TRONG ĐỘI NGŨ {specific_team.upper()}" if specific_team else ""
    is_singular = any(k in q_low for k in ["ai là", "ai có", "người nào", "nhân sự nào", "nhân viên nào", "cao nhất", "lớn nhất", "đứng đầu"]) and not top_m
    eff_limit = int(top_m.group(1)) if top_m else (1 if is_singular else 10)

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ TRỊ ĐƠN HÀNG TRUNG BÌNH CỦA NHÂN SỰ BÁN HÀNG{team_label}):
SELECT 
pe.Salesperson AS Salesperson,
pe.Team AS Team,
ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
COUNT(s.PID) AS TotalOrders,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{team_filter}GROUP BY pe.SPID, pe.Salesperson, pe.Team
ORDER BY AvgOrderValue DESC
LIMIT {eff_limit};
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ BÀI TOÁN XẾP HẠNG NHÂN SỰ BÁN HÀNG (CỘT pe.Salesperson), TUYỆT ĐỐI KHÔNG GROUP BY MỖI CỘT pe.Team!
2. BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID!
3. BẮT BUỘC tính ROUND(AVG(s.Amount), 2) AS AvgOrderValue!
{f"4. BẮT BUỘC lọc đúng đội ngũ: WHERE pe.Team = '{specific_team}'!" if specific_team else "4. Lọc bỏ các dòng Team rỗng: WHERE pe.Team != '' AND pe.Team IS NOT NULL!"}
5. BẮT BUỘC ORDER BY AvgOrderValue DESC LIMIT {eff_limit}!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b7(**_extra):
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH CHÊNH LỆCH SỐ TIỀN GIỮA NHÓM CAO NHẤT VÀ THẤP NHẤT TRONG AWESOME CHOCOLATES):
SELECT 
pe.Team AS Team,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold,
COUNT(s.PID) AS TotalOrders,
ROUND(AVG(s.Amount), 2) AS AvgOrderValue
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. 'NHÓM' / 'ĐỘI NGŨ' / 'TEAM' TRONG CSDL AWESOME CHOCOLATES LÀ CỘT `pe.Team` (BẢNG `people`), TUYỆT ĐỐI KHÔNG DÙNG BẢNG `geo` HAY CỘT `g.Geo` (QUỐC GIA/THỊ TRƯỜNG)!
2. BẮT BUỘC JOIN `sales s` VÀ `people pe ON s.SPID = pe.SPID`!
3. BẮT BUỘC lọc bỏ các bản ghi Team rỗng: `WHERE pe.Team != '' AND pe.Team IS NOT NULL`!
4. GROUP BY `pe.Team` VÀ ORDER BY `TotalSales DESC` để có thứ tự xếp hạng từ nhóm cao nhất đến nhóm thấp nhất phục vụ phân tích chênh lệch!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s5_b8(**_extra):
    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (GIÁ TRỊ ĐƠN HÀNG / SỐ TIỀN TRUNG BÌNH THEO ĐỘI NGŨ / TEAM):
SELECT 
pe.Team AS Team,
ROUND(AVG(s.Amount), 2) AS AvgOrderValue,
ROUND(SUM(s.Amount) / SUM(s.Boxes), 2) AS RevenuePerBox,
SUM(s.Amount) AS TotalSales,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
WHERE pe.Team != '' AND pe.Team IS NOT NULL
GROUP BY pe.Team
ORDER BY AvgOrderValue DESC;
(CẢNH BÁO BẮT BUỘC: 
1. BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID!
2. BẮT BUỘC lọc bỏ các bản ghi Team rỗng: WHERE pe.Team != '' AND pe.Team IS NOT NULL!
3. Tính ROUND(AVG(s.Amount), 2) AS AvgOrderValue và ORDER BY AvgOrderValue DESC!)
"""))

