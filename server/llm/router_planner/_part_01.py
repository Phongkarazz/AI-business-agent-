from server.llm.router_planner._imports import *  # noqa: F401,F403

def classify_query_complexity(user_query: str) -> str:
    """Phân loại độ phức tạp của câu hỏi:
    - MULTI_STEP_ANALYTIC: Tăng trưởng theo thời gian, so sánh chéo đa cấp, tỷ lệ Pareto 80/20, nhân viên đa phòng ban.
    - BENCHMARK_EXTREMES: Tìm đồng thời 2 cực trị (lớn nhất VÀ nhỏ nhất, khoảng cách chênh lệch cực trị).
    - TIME_SERIES_COHORT: Tuyển dụng qua các năm, chuỗi thời gian nhiều mốc.
    - DIRECT_SQL: Truy vấn trực tiếp 1 bước (xếp hạng đơn, lọc điều kiện, xem danh sách).
    """
    if not user_query:
        return "DIRECT_SQL"
    q_low = user_query.lower()

    # 0.85 Nhận diện bài toán phủ định / tập hợp loại trừ (Anti-Join / Negative Filter / NOT IN / NOT EXISTS)
    # Ví dụ: "Liệt kê những nhân viên kinh doanh chưa từng bán được bất kỳ một hộp sản phẩm nào thuộc danh mục 'Bars' tại thị trường Ấn Độ (India)."
    if any(k in q_low for k in ["chưa từng", "chưa bao giờ", "không bán được", "chưa bán được", "không có đơn", "chưa từng bán", "never sold", "never"]):
        return "MULTI_STEP_ANALYTIC"

    # 0.88 Nhận diện bài toán phân tích nghịch lý / phân hóa thị trường (Cross-Market Contrast / Market Divergence)
    # Ví dụ: "Sản phẩm nào bán chạy nhất tại thị trường Ấn Độ (India) nhưng lại ế ẩm nhất (doanh số thấp nhất) tại thị trường Mỹ (USA)?"
    geo_count = sum(1 for g in ["ấn độ", "india", "mỹ", "usa", "hoa kỳ", "canada", "new zealand", "úc", "australia", "nước anh", "uk"] if g in q_low)
    if (
        (geo_count >= 2 or any(k in q_low for k in ["hai thị trường", "2 thị trường", "giữa các thị trường", "hai quốc gia", "2 quốc gia"]))
        and any(k in q_low for k in ["sản phẩm", "mặt hàng", "kẹo", "socola", "chocolate", "product"])
        and any(k in q_low for k in ["bán chạy", "cao nhất", "top", "dẫn đầu"])
        and any(k in q_low for k in ["ế ẩm", "ế nhất", "thấp nhất", "kém nhất", "nghịch lý", "nhưng lại", "phân hóa", "divergence", "ngược lại", "chênh lệch bậc"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 0.9 Nhận diện bài toán biên độ dao động giá bán / chênh lệch giá giữa các thị trường quốc gia
    if (
        any(k in q_low for k in ["biên độ", "dao động", "chênh lệch", "khoảng cách", "phân hóa", "spread", "fluctuation"])
        and any(k in q_low for k in ["giá", "giá bán", "đơn giá", "price"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 0.94 Nhận diện bài toán phân tích phân khúc đa chiều (Multi-Dimensional Segment: Team + Geo + Category/Product)
    if (
        any(k in q_low for k in ["delish", "yummies", "jucies", "riêng team", "team"])
        and any(k in q_low for k in ["canada", "india", "usa", "uk", "new zealand", "australia", "thị trường"])
        and any(k in q_low for k in ["bars", "bites", "category", "nhóm", "loại"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 0.95 Nhận diện bài toán Team kinh doanh kết hợp Sản phẩm chủ lực
    if any(k in q_low for k in ["team", "đội ngũ", "nhóm"]) and any(k in q_low for k in ["sản phẩm chủ lực", "mặt hàng chủ lực", "sản phẩm chính", "sản phẩm bán chạy nhất của họ", "sản phẩm của họ là gì"]):
        return "MULTI_STEP_ANALYTIC"

    # 0.96 Nhận diện bài toán so sánh tăng trưởng doanh số theo Quý giữa 2 quý cụ thể
    if (
        any(k in q_low for k in ["tăng trưởng", "tốc độ tăng", "tỷ lệ tăng", "tỉ lệ tăng", "growth", "tăng hơn", "tăng trên", "tăng ít nhất"])
        and any(k in q_low for k in ["quý", "quarter", "q1", "q2", "q3", "q4"])
        and any(k in q_low for k in ["so với", "vs"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1. Nhận diện bài toán phân tích tăng trưởng hoặc chênh lệch lương đa mốc
    if any(k in q_low for k in ["tăng trưởng", "tốc độ tăng", "mỗi năm", "annual growth", "growth rate", "so sánh mức lương", "chênh lệch lương giữa", "cấp dưới", "lương thấp hơn"]):
        return "MULTI_STEP_ANALYTIC"

    # 1.1 Nhận diện bài toán phân tích phân vị kết hợp lịch sử tăng lương (Percentile Cohort / Low raises with top salary)
    if (
        any(k in q_low for k in ["top 10%", "top 5%", "top 20%", "top %", "percentile", "bách phân vị"])
        or (any(k in q_low for k in ["tăng lương", "lần tăng"]) and any(k in q_low for k in ["ít hơn", "dưới", "nhỏ hơn", "nhưng"]))
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.2 Nhận diện bài toán thăng chức / đổi chức danh theo giới tính
    if any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh"]) and any(k in q_low for k in ["nam", "nữ", "giới tính", "gender"]):
        return "MULTI_STEP_ANALYTIC"

    # 1.3 Nhận diện bài toán tỷ trọng chi phí lương / ngân sách phòng ban trong tổng công ty
    if any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng"]) and any(k in q_low for k in ["tổng chi phí", "tổng quỹ lương", "tổng lương", "toàn công ty", "trong tổng"]):
        return "MULTI_STEP_ANALYTIC"

    # 1.4 Nhận diện bài toán lọc phòng ban theo ngưỡng lương trung bình / chỉ số tổng hợp
    if (
        any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "department"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below", "over"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.5 Nhận diện bài toán tỷ lệ tăng lương cá nhân / so sánh lương khởi điểm và lương hiện tại
    if (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and (
            any(k in q_low for k in ["đầu tiên", "khởi điểm", "lúc vào", "khi vào", "gia nhập", "initial", "starting", "first salary"])
            or any(k in q_low for k in ["hiện tại", "bây giờ", "đến nay", "current", "latest"])
        )
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.6 Nhận diện bài toán so sánh lương nhân viên với mức lương trung bình của chức danh (Title) hoặc phòng ban
    if (
        any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee"])
        and any(k in q_low for k in ["lương cao hơn", "lương thấp hơn", "cao hơn mức lương", "thấp hơn mức lương", "vượt mức lương", "hơn mức lương"])
        and any(k in q_low for k in ["chức danh", "title", "cùng chức danh", "phòng ban đầu tiên"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.7 Nhận diện bài toán lịch sử giảm lương / bị hạ lương của nhân viên
    if (
        (
            any(k in q_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in q_low for k in ["lương", "salary"]) and any(k in q_low for k in ["bị giảm", "bị hạ", "tụt lương", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách", "có ai", "có nhân viên nào"])
        and not any(k in q_low for k in ["giảm dần", "tăng dần", "thứ tự", "xếp hạng", "cao nhất", "thấp nhất", "trung bình", "bình quân", "trung vị", "theo phòng ban", "từng phòng", "các phòng ban", "department", "order by", "so sánh"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.8 Nhận diện bài toán xếp hạng sản phẩm theo từng quý và biến động thứ hạng (Quarterly Product Ranking & Rank Drift)
    if (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter"])
        and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 1.9 Nhận diện bài toán so sánh đa chỉ số (Doanh số & Hộp bán ra) giữa các Team kinh doanh
    if (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "thùng", "boxes", "số lượng"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 2. Nhận diện bài toán đa phòng ban hoặc chuyển đổi trạng thái
    if (
        any(k in q_low for k in ["nhiều phòng ban", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "luân chuyển", "chuyển phòng"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "danh sách", "liệt kê"])
    ):
        return "MULTI_STEP_ANALYTIC"

    # 3. Nhận diện bài toán Pareto 80/20
    if any(k in q_low for k in ["80/20", "pareto", "80% doanh", "tích lũy", "cumulative"]):
        return "MULTI_STEP_ANALYTIC"

    # 4. Nhận diện bài toán so sánh cực trị (Lớn nhất VÀ nhỏ nhất)
    # Loại trừ cụm so sánh nội bộ: "giữa người nhận lương cao nhất và người nhận lương thấp nhất lớn nhất"
    pattern_extremes = r"(?:giữa|between)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:cao nhất|thấp nhất|highest|lowest)\s+(?:và|and)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:thấp nhất|cao nhất|lowest|highest)"
    cleaned_extremes = re.sub(pattern_extremes, "", q_low)
    has_largest = any(k in cleaned_extremes for k in ["lớn nhất", "cao nhất", "nhiều nhất", "đông nhất", "highest", "largest"])
    has_smallest = any(k in cleaned_extremes for k in ["nhỏ nhất", "thấp nhất", "lowest", "smallest"]) or bool(re.search(r"\bít nhất\b(?!\s*\d+)", cleaned_extremes))
    if has_largest and has_smallest:
        return "BENCHMARK_EXTREMES"

    # 5. Nhận diện bài toán xu hướng chuỗi thời gian dài hạn
    if any(k in q_low for k in ["qua các năm", "theo từng năm", "theo từng tháng", "hàng năm", "biến động tổng", "over time", "yearly trend"]):
        return "TIME_SERIES_COHORT"

    return "DIRECT_SQL"

