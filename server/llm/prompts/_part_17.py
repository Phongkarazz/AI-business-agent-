from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7(*, amt_m=None, box_m=None, calc_avg=None, cond_expr=None, cond_label=None, date_expr=None, desc_label=None, desc_parts=None, eff_limit=None, escaped_pers=None, has_boxes=None, has_sales=None, is_lowest=None, is_singular=None, is_sqlite=None, is_streak_q=None, k=None, limit_clause=None, limit_label=None, m_expr=None, metric_col=None, order_col=None, order_dir=None, q_low=None, qtr_val=None, raw_val=None, req_limit=None, seg_cat=None, sort_dir=None, specific_c=None, specific_pers=None, specific_team=None, team_label=None, thresh_val=None, tm=None, top_m=None, where_clause=None, where_conds=None, where_str=None, yr_cond=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    if is_streak_q:
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.2 Doanh thu theo từng sản phẩm qua các tháng
    elif any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "loại kẹo", "socola"]) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thời gian"]) and not any(k in q_low for k in ["lớn nhất", "nhiều nhất", "mạnh nhất", "thay đổi lớn nhất", "biến động lớn nhất", "liên tiếp", "liên tục", "streak", "chuỗi tăng", "ít nhất"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.3 Doanh thu theo nhân viên / chuyên viên bán hàng qua các tháng
    elif (
        any(k in q_low for k in ["nhân viên", "nhân sự", "chuyên viên", "chuyên viên bán hàng", "salesperson", "sales person", "người bán", "sales rep", "rep", "thành viên"])
        and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "thay đổi", "xu hướng", "biến động", "thời gian", "dòng thời gian"])
        and not match_chocolates_specific_person(q_low)
        and not any(k in q_low for k in ["sản phẩm", "product", "quốc gia", "country", "team", "yummies", "delish", "jucies"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.35 Doanh thu của Team / Đội ngũ (hoặc Team cụ thể như Yummies, Delish, Jucies) qua các tháng
    elif any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "yummies", "delish", "jucies"]) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "xu hướng", "thay đổi"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.39 Xu hướng tổng doanh thu và số hộp bán ra theo từng tháng (cả 2 chỉ số Doanh thu & Số lượng hộp)
    elif (
        any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "xu hướng"])
        and any(k in q_low for k in ["doanh thu", "doanh số", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
        and not any(k in q_low for k in ["sản phẩm", "product", "quốc gia", "country", "nhân viên", "salesperson", "team", "yummies", "delish", "jucies"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.4 Doanh thu tổng hợp qua các tháng
    elif any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng"]) and any(k in q_low for k in ["doanh thu", "doanh số", "sales", "tiền"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.5 Số lượng hộp / thùng (Boxes) bán ra qua các tháng
    elif any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"]) and any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "theo tháng", "xu hướng"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    # 0.55 Thống kê đơn hàng / giao dịch theo ngưỡng (Order Threshold Aggregation)
    # Ví dụ: "Có bao nhiêu đơn hàng bán được trên 1,000 hộp, và tổng doanh thu từ các đơn hàng lớn này là bao nhiêu?"
    elif (
        any(k in q_low for k in ["đơn hàng", "giao dịch", "mỗi đơn", "các đơn", "orders", "transactions", "đơn"])
        and any(k in q_low for k in ["trên", "hơn", "vượt", "lớn hơn", ">", "cao hơn", "từ"])
        and any(k in q_low for k in ["bao nhiêu", "có bao nhiêu", "số lượng đơn", "tổng doanh thu", "tổng số"])
        and not any(k in q_low for k in ["theo từng", "mỗi nhân viên", "mỗi người", "mỗi sản phẩm", "mỗi quốc gia", "từng team", "từng tháng", "từng quý", "top", "xếp hạng"])
        and not (
            any(k in q_low for k in ["bites", "bite", "bars", "bar", "other", "category", "danh mục"])
            or any(k in q_low for k in ["usa", "canada", "india", "uk", "new zealand", "australia", "thị trường"])
        )
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.59 Nhân viên kinh doanh / Nhân sự chưa từng bán sản phẩm thuộc danh mục / thị trường (Anti-Join / Negative Filter / NOT IN)
    # Ví dụ: "Liệt kê những nhân viên kinh doanh chưa từng bán được bất kỳ một hộp sản phẩm nào thuộc danh mục 'Bars' tại thị trường Ấn Độ (India)."
    elif (
        any(k in q_low for k in ["chưa từng", "chưa bao giờ", "không bán được", "chưa bán được", "không có đơn", "chưa từng bán", "never sold", "never"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "ai", "danh sách", "liệt kê"])
    ):
        # Nhận diện danh mục sản phẩm nếu có
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.592 Thống kê doanh số / số hộp của một nhân viên cụ thể (ví dụ: Brien Boise, Ches Bonnell...)
    elif match_chocolates_specific_person(q_low) and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "hộp", "boxes", "tiền", "thống kê", "tổng doanh"]) and not any(k in q_low for k in ["tháng", "month", "qua các tháng", "từng tháng", "quý", "quarter", "chưa từng", "không bán", "top", "xếp hạng"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.595 Phân tích Thống kê Doanh số Phân khúc Đa chiều (Multi-Dimensional Segment Filtering: Team + Geo/Country + Category/Product)
    # Ví dụ: "Thống kê doanh số bán hàng của riêng Team Delish tại thị trường Canada đối với các sản phẩm thuộc nhóm Bars."
    elif (
        any(k in q_low for k in ["delish", "yummies", "jucies"])
        and (
            match_chocolates_specific_country(q_low) is not None
            or any(k in q_low for k in ["bars", "bites", "other", "nhóm hàng", "nhóm sản phẩm", "danh mục"])
        )
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "bán hàng", "thống kê", "hộp", "boxes", "tiền"])
        and not any(k in q_low for k in [
            "chưa từng", "chưa bao giờ", "không bán", "chưa bán", "never", "so sánh giữa các team", "các team",
            "nhân viên", "nhân sự", "salesperson", "sales person", "người bán",
            "top nhân viên", "top nhân sự", "ai có", "ai bán"
        ])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.58 Nhân viên có doanh số / số lượng bán ra cao nhất qua từng năm
    elif (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "salesperson", "sales person", "rep", "danh sách"])
        and any(k in q_low for k in ["doanh số cao nhất", "doanh thu cao nhất", "doanh số lớn nhất", "doanh thu lớn nhất", "cao nhất", "lớn nhất", "nhiều nhất"])
        and any(k in q_low for k in ["qua từng năm", "qua các năm", "theo từng năm", "theo năm", "mỗi năm", "hàng năm", "từng năm", "từng năm đó"])
        and not any(k in q_low for k in ["quý", "tháng", "sản phẩm", "quốc gia", "team"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.58 Phân tích theo Kích thước sản phẩm (`pr.Size`) và/hoặc Doanh thu trung bình mỗi hộp
    elif re.search(r"(?:kích\s+thước|\bsize\b)", q_low) and "crm_tickets" not in q_low:
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b11(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.59 Phân tích theo Khu vực (`geo.Region`, VD APAC / Europe / Americas) kết hợp Category / Boxes / Sales
    elif any(k in q_low for k in ["khu vực", "region", "apac", "europe", "americas"]) and "location" not in q_low and "crm_tickets" not in q_low:
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b12(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.595 Tổng hợp theo Đội ngũ (`pe.Team`) kèm số nhân viên, doanh thu và số hộp
    elif (
        any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm bán hàng"])
        and any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "nhân sự", "headcount", "mỗi đội ngũ", "mỗi team", "từng team", "theo team"])
        and not any(k in q_low for k in ["top ", "danh sách nhân viên", "từng nhân viên", "những nhân viên", "ai bán"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b13(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.6 Top N nhân viên bán hàng / nhân sự (Salesperson) có doanh số / số lượng bán ra cao nhất
    elif (
        (any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "sales rep", "thành viên", "ai bán", "ai có doanh số", "người", "ai có"]) or bool(re.search(r"\brep\b", q_low)))
        and not any(k in q_low for k in ["bao nhiêu nhân viên", "số nhân viên", "số lượng nhân viên", "headcount", "mỗi đội ngũ", "mỗi team", "từng team", "từng đội", "theo team", "theo đội ngũ"])
        and not any(k in q_low for k in ["chưa từng", "chưa bao giờ", "không bán", "chưa bán", "không có", "never", "not in", "giao dịch", "đơn hàng", "orders", "transactions"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền", "cao nhất", "top", "xuất sắc", "nhiều nhất", "lớn nhất", "bán được", "bán chạy", "hộp", "thùng", "boxes"])
        and not match_chocolates_specific_person(q_low)
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.68 Phân tích nghịch lý / phân hóa sản phẩm giữa 2 thị trường (Cross-Market Contrast / Market Divergence)
    # Ví dụ: "Sản phẩm nào bán chạy nhất tại thị trường Ấn Độ (India) nhưng lại ế ẩm nhất (doanh số thấp nhất) tại thị trường Mỹ (USA)?"
    elif (
        any(k in q_low for k in ["sản phẩm", "mặt hàng", "kẹo", "socola", "chocolate", "product"])
        and any(k in q_low for k in ["bán chạy", "cao nhất", "top", "dẫn đầu"])
        and any(k in q_low for k in ["ế ẩm", "ế nhất", "thấp nhất", "kém nhất", "nghịch lý", "nhưng lại", "phân hóa", "divergence", "đối lập", "ngược lại", "chênh lệch bậc"])
        and any(k in q_low for k in ["thị trường", "quốc gia", "country", "geo", "ấn độ", "india", "mỹ", "usa", "canada", "úc", "australia", "new zealand", "uk", "anh"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.69 Biên độ dao động giá bán trung bình trên mỗi hộp giữa các thị trường quốc gia (Price Spread by Country)
    elif (
        any(k in q_low for k in ["biên độ", "dao động", "chênh lệch giá", "khoảng cách giá", "spread", "price spread", "fluctuation"])
        and any(k in q_low for k in ["giá", "đơn giá", "price", "giá bán", "mỗi hộp", "trung bình"])
        and any(k in q_low for k in ["quốc gia", "thị trường", "nước", "geo", "country", "thị trường quốc gia"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b14(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.7 Top N sản phẩm (Product) có doanh số / số lượng bán chạy nhất
    elif (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng", "món", "kẹo", "socola", "chocolate"])
        and not any(k in q_low for k in ["nhân viên", "nhân sự", "salesperson", "sales person", "người bán", "yummies", "delish", "jucies", "thành viên"])
        and not re.search(r"(?:kích\s+thước|\bsize\b|\bregion\b|khu\s+vực|apac|europe|americas|\bcategory\b|danh\s+mục)", q_low)
        and not any(k in q_low for k in ["biên độ", "dao động", "chênh lệch", "khoảng cách", "giá bán", "đơn giá", "giá trung bình", "spread", "fluctuation", "tỷ suất", "margin", "pnl"])
        and not any(k in q_low for k in ["ế ẩm", "ế nhất", "thấp nhất tại", "kém nhất tại", "nhưng lại", "nghịch lý", "phân hóa", "divergence", "đối lập", "thị trường"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền", "cao nhất", "top", "bán chạy", "chạy nhất", "nhiều nhất", "hộp", "thùng", "boxes"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b15(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.77 Đơn giá niêm yết (Cost_per_box) của sản phẩm trong danh mục (Category)
    elif (
        any(k in q_low for k in ["đơn giá niêm yết", "giá niêm yết", "cost per box", "cost_per_box", "giá vốn niêm yết"])
        or (any(k in q_low for k in ["giá của nó", "đơn giá", "cost"]) and any(k in q_low for k in ["bars", "bites", "other", "danh mục"]) and any(k in q_low for k in ["cao nhất", "thấp nhất", "nhất"]))
    ) and not any(k in q_low for k in ["doanh thu", "sales", "bán ra", "lợi nhuận", "profit", "báo cáo"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b16(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.775 So sánh Doanh thu, Số hộp và Đơn giá trung bình giữa các danh mục sản phẩm (Category Comparison)
    elif any(k in q_low for k in ["category", "danh mục", "nhóm sản phẩm", "nhóm hàng"]) and any(k in q_low for k in ["so sánh", "các danh mục", "từng danh mục", "mỗi danh mục", "các nhóm hàng", "tất cả danh mục", "toàn bộ danh mục"]) and any(k in q_low for k in ["doanh thu", "doanh số", "sales", "hộp", "boxes", "đơn giá", "giá"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b17(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.78 Giá bán trung bình trên mỗi hộp / Mỗi hộp mang về bao nhiêu tiền tại một thị trường cụ thể (hoặc toàn bộ)
    elif (
        any(k in q_low for k in ["giá bán trung bình", "đơn giá trung bình", "giá trung bình", "giá mỗi hộp", "mỗi hộp mang về", "mỗi hộp sô-cô-la", "mỗi hộp socola", "mỗi hộp", "từng hộp", "bình quân mỗi hộp", "trung bình mỗi hộp", "average price per box", "avg price per box", "price per box"])
        and any(k in q_low for k in ["tiền", "giá", "$", "usd", "đồng", "mang về", "bao nhiêu", "thu về", "đạt"])
        and not any(k in q_low for k in ["biên độ", "dao động", "spread", "lợi nhuận", "profit", "margin", "khoảng cách"])
    ):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.79 Doanh thu của một Quốc gia / Thị trường cụ thể (India, USA, Canada...)
    elif match_chocolates_specific_country(q_low) and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "hộp", "thùng", "boxes", "tiền"]) and not any(k in q_low for k in ["top", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất", "bảng xếp hạng", "các quốc gia", "từng quốc gia", "mỗi quốc gia", "tất cả", "so sánh"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b18(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.8 Top N quốc gia / thị trường có doanh số cao nhất
    elif any(k in q_low for k in ["quốc gia", "country", "thị trường", "geo", "nước"]) and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "cao nhất", "top", "nhiều nhất", "lớn nhất"]) and not match_chocolates_specific_country(q_low):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b19(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 0.9 Doanh số (và số nhân viên / số hộp) theo đội ngũ (Team) bán hàng
    elif any(k in q_low for k in ["team", "đội ngũ", "đội", "nhóm bán hàng"]):
        return _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b20(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_sp_sp_compute_targeted_hint_raw_s4_b1_s8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b1(*, date_expr=None, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU TỪNG SẢN PHẨM QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
pr.Product AS Product,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN products pr ON s.PID = pr.PID
{yr_filter}GROUP BY Month, Product
ORDER BY Month ASC, TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. TUYỆT ĐỐI CẤM DÙNG CTE `WITH ...`! Dùng SELECT trực tiếp JOIN giữa sales s và products pr ON s.PID = pr.PID!
2. TUYỆT ĐỐI CẤM DÙNG `LIMIT` (LIMIT 10, LIMIT 20...)! BẮT BUỘC trả về đầy đủ tất cả các tháng cho toàn bộ sản phẩm để vẽ biểu đồ và phân tích xu hướng thời gian!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b2(*, date_expr=None, is_sqlite=None, q_low=None, yr_filter=None, yr_label=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    yr_label = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'\n" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}\n"
        yr_label = f" NĂM {yr_val}"

    return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO TỪNG CHUYÊN VIÊN / NHÂN VIÊN BÁN HÀNG QUA CÁC THÁNG{yr_label}):
SELECT 
{date_expr} AS Month,
pe.Salesperson AS Salesperson,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{yr_filter}GROUP BY Month, Salesperson
ORDER BY Month ASC, TotalSales DESC;
(CẢNH BÁO BẮT BUỘC:
1. TUYỆT ĐỐI CẤM DÙNG CTE `WITH ...`! Dùng SELECT trực tiếp JOIN giữa sales s và people pe ON s.SPID = pe.SPID!
2. TUYỆT ĐỐI CẤM DÙNG `LIMIT` (LIMIT 10, LIMIT 20, LIMIT 22...)! BẮT BUỘC trả về đầy đủ tất cả các tháng cho toàn bộ nhân viên để theo dõi xu hướng biến động qua thời gian, không bị cắt xén chỉ còn 1 tháng duy nhất!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b3(*, date_expr=None, has_boxes=None, has_sales=None, is_sqlite=None, k=None, metric_col=None, q_low=None, specific_team=None, where_clause=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    specific_team = None
    if "yummies" in q_low:
        specific_team = "Yummies"
    elif "delish" in q_low:
        specific_team = "Delish"
    elif "jucies" in q_low:
        specific_team = "Jucies"

    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    yr_filter = ""
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"YEAR(s.SaleDate) = {yr_val}"

    has_boxes = any(k in q_low for k in ["hộp", "hop", "thùng", "thung", "boxes", "số lượng"])
    has_sales = any(k in q_low for k in ["doanh thu", "doanh số", "sales", "tiền", "amount"])
    if has_sales and has_boxes:
        metric_col = "SUM(s.Amount) AS TotalRevenue,\n    SUM(s.Boxes) AS TotalBoxesSold"
    elif has_boxes:
        metric_col = "SUM(s.Boxes) AS TotalBoxesSold"
    else:
        metric_col = "SUM(s.Amount) AS TotalSales"

    if specific_team:
        conds = [f"pe.Team = '{specific_team}'"]
        if yr_filter:
            conds.append(yr_filter)
        where_clause = "WHERE " + " AND ".join(conds)
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU CỦA TEAM {specific_team.upper()} QUA CÁC THÁNG):
SELECT 
{date_expr} AS Month,
{metric_col}
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID! Lọc đội ngũ bằng pe.Team = '{specific_team}'! BẮT BUỘC CHỈ GROUP BY Month, TUYỆT ĐỐI KHÔNG GROUP BY Team hoặc xuất cột Team! ORDER BY Month ASC để vẽ biểu đồ đường 12 tháng của riêng team {specific_team}!)
"""))
    else:
        where_clause = f"WHERE pe.Team != '' AND {yr_filter}" if yr_filter else "WHERE pe.Team != ''"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO TỪNG TEAM QUA CÁC THÁNG):
SELECT 
{date_expr} AS Month,
pe.Team AS Team,
SUM(s.Amount) AS TotalSales
FROM sales s
JOIN people pe ON s.SPID = pe.SPID
{where_clause}
GROUP BY Month, Team
ORDER BY Month ASC, TotalSales DESC;
(CẢNH BÁO BẮT BUỘC: BẮT BUỘC JOIN giữa sales s và people pe ON s.SPID = pe.SPID! Cột đội ngũ là pe.Team!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b4(*, date_expr=None, is_sqlite=None, m_expr=None, q_low=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
        m_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU VÀ SỐ HỘP THEO TỪNG THÁNG NĂM {yr_val}):
SELECT 
{m_expr} AS Month,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
{yr_filter}
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC trả về ĐỦ CẢ 2 CHỈ SỐ: `SUM(s.Amount) AS TotalRevenue` VÀ `SUM(s.Boxes) AS TotalBoxesSold`! TUYỆT ĐỐI KHÔNG được bỏ sót cột nào!
2. TUYỆT ĐỐI CẤM DÙNG `LIMIT 10`! 1 năm có 12 tháng, bắt buộc để đầy đủ các tháng không được giới hạn LIMIT. Dùng {m_expr} AS Month!)
"""))
    else:
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU VÀ SỐ HỘP THEO TỪNG THÁNG):
SELECT 
{date_expr} AS Month,
SUM(s.Amount) AS TotalRevenue,
SUM(s.Boxes) AS TotalBoxesSold
FROM sales s
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC trả về ĐỦ CẢ 2 CHỈ SỐ: `SUM(s.Amount) AS TotalRevenue` VÀ `SUM(s.Boxes) AS TotalBoxesSold`! TUYỆT ĐỐI KHÔNG được bỏ sót cột nào!
2. TUYỆT ĐỐI CẤM DÙNG `LIMIT 10`! Bắt buộc ORDER BY Month ASC!)
"""))


def _sp_sp_sp_sp_compute_targeted_hint_raw_s4_b1_s7_b5(*, date_expr=None, is_sqlite=None, m_expr=None, q_low=None, yr_filter=None, yr_match=None, yr_val=None, **_extra):
    yr_match = re.search(r'\b(20\d{2})\b', q_low)
    if yr_match:
        yr_val = yr_match.group(1)
        yr_filter = f"WHERE strftime('%Y', s.SaleDate) = '{yr_val}'" if is_sqlite else f"WHERE YEAR(s.SaleDate) = {yr_val}"
        m_expr = "CAST(strftime('%m', s.SaleDate) AS INTEGER)" if is_sqlite else "MONTH(s.SaleDate)"
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU THEO TỪNG THÁNG NĂM {yr_val}):
SELECT 
{m_expr} AS Month,
SUM(s.Amount) AS TotalSales
FROM sales s
{yr_filter}
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: TUYỆT ĐỐI CẤM DÙNG CTE `WITH ...`! Dùng SELECT trực tiếp từ sales s!)
"""))
    else:
        return (True, (f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DOANH THU QUA CÁC THÁNG):
SELECT 
{date_expr} AS Month,
SUM(s.Amount) AS TotalSales
FROM sales s
GROUP BY Month
ORDER BY Month ASC;
(CẢNH BÁO BẮT BUỘC: TUYỆT ĐỐI CẤM DÙNG CTE `WITH ...`! Dùng SELECT trực tiếp từ sales s!)
"""))

