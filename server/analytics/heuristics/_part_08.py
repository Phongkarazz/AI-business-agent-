from __future__ import annotations
from server.analytics.heuristics._imports import *  # noqa: F401,F403

def generate_dynamic_heuristic_prompts(tables: list[str], schema_context: str = "", lang: str = "vi") -> dict[str, list[dict]]:
    """Tự động phân tích cấu trúc CSDL thực tế và sinh các câu hỏi phân tích thông minh theo 3 lăng kính điều hành mà KHÔNG bị code cứng."""
    meta = parse_schema_elements(tables, schema_context)
    tbl_list = meta["tables"]
    time_cols = meta["time_cols"]
    metric_cols = meta["metric_cols"]
    dim_cols = meta["dim_cols"]
    entity_cols = meta["entity_cols"]
    samples = meta["sample_values"]

    is_en = (lang == "en")

    # Chọn các phần tử chủ đạo
    main_time = time_cols[0] if time_cols else ("Time" if is_en else "Thời gian")
    main_metric = metric_cols[0] if metric_cols else (("Count" if tbl_list else "Value") if is_en else ("Số lượng" if tbl_list else "Giá trị"))
    sec_metric = metric_cols[1] if len(metric_cols) > 1 else main_metric
    main_dim = dim_cols[0] if dim_cols else (entity_cols[0] if entity_cols else (tbl_list[0] if tbl_list else ("Category" if is_en else "Phân loại")))
    sec_dim = dim_cols[1] if len(dim_cols) > 1 else main_dim
    main_entity = entity_cols[0] if entity_cols else (dim_cols[0] if dim_cols else ("Transaction" if is_en else "Giao dịch"))
    main_table = tbl_list[0] if tbl_list else ("Data" if is_en else "Dữ liệu")

    # Nhãn thân thiện
    if is_en:
        h_time = humanize_name_en(main_time)
        h_metric = humanize_name_en(main_metric)
        h_sec_metric = humanize_name_en(sec_metric)
        h_dim = humanize_name_en(main_dim)
        h_sec_dim = humanize_name_en(sec_dim)
        h_entity = humanize_name_en(main_entity)
        h_table = humanize_name_en(main_table)

        # 1. LĂNG KÍNH 1: TRENDS & TIME
        trend_cards = []
        if time_cols:
            trend_cards.append({
                "icon": _svg_icon("trend", "#00F0FF"),
                "title": f"{h_metric} Trends Over {h_time}",
                "prompt": f"How has total {h_metric.lower()} changed over {h_time.lower()}?",
                "desc": f"Line chart tracking {h_metric.lower()} growth cycle across time"
            })
            if dim_cols:
                trend_cards.append({
                    "icon": _svg_icon("calendar", "#38BDF8"),
                    "title": f"Dynamics Across {h_dim}",
                    "prompt": f"Compare {h_metric.lower()} changes across {h_dim.lower()} over time",
                    "desc": f"Benchmark growth rate between {h_dim.lower()} segments"
                })
            else:
                trend_cards.append({
                    "icon": _svg_icon("chart", "#00F0FF"),
                    "title": f"Summary by {h_time}",
                    "prompt": f"Summary of total {h_metric.lower()} and record count by {h_time.lower()}",
                    "desc": f"Periodic report across {h_time.lower()} series"
                })
            trend_cards.append({
                "icon": _svg_icon("peak", "#F59E0B"),
                "title": f"Peak {h_metric} Periods",
                "prompt": f"Which time period recorded the highest and lowest {h_metric.lower()}?",
                "desc": f"Detect seasonal peaks or anomalous spikes"
            })
        else:
            trend_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Overall {h_metric} Overview",
                "prompt": f"Total {h_metric.lower()} and average value across all records",
                "desc": f"Holistic high-level picture of {h_metric.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("trend", "#38BDF8"),
                "title": f"{h_metric} Breakdown by {h_dim}",
                "prompt": f"Breakdown of total {h_metric.lower()} by each {h_dim.lower()}",
                "desc": f"Identify distribution variance across {h_dim.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("search", "#A855F7"),
                "title": f"Explore {h_table} Table",
                "prompt": f"Show record count and top 10 sample rows of {main_table} table",
                "desc": f"Preview underlying structured data in {main_table}"
            })

        # 2. LĂNG KÍNH 2: RANKING & SEGMENTATION
        rank_cards = []
        rank_cards.append({
            "icon": _svg_icon("ranking", "#F59E0B"),
            "title": f"Top 10 Highest {h_entity}",
            "prompt": f"Top 10 {h_entity.lower()} with highest total {h_metric.lower()}",
            "desc": f"Leaderboard of top-performing {h_entity.lower()} in {h_metric.lower()}"
        })
        if dim_cols:
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"{h_dim} Contribution Share",
                "prompt": f"Contribution percentage of each {h_dim.lower()} to total {h_metric.lower()}",
                "desc": f"Donut/pie breakdown of {h_dim.lower()} portfolio share"
            })
            rank_cards.append({
                "icon": _svg_icon("balance", "#00DF8F"),
                "title": f"Compare Across {h_dim}",
                "prompt": f"Compare average {h_metric.lower()} across different {h_dim.lower()}",
                "desc": f"Benchmark performance between {h_dim.lower()} segments"
            })
        else:
            rank_cards.append({
                "icon": _svg_icon("ranking", "#F59E0B"),
                "title": f"Top Performing Leaders",
                "prompt": f"List top 5 {h_entity.lower()} with the most outstanding results",
                "desc": f"Highlight standout individual entities"
            })
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Full Ranking List",
                "prompt": f"Rank all records in descending order of {h_metric.lower()}",
                "desc": f"Complete ranking from highest to lowest"
            })

        # 3. LĂNG KÍNH 3: PERFORMANCE & STRUCTURE
        perf_cards = []
        perf_cards.append({
            "icon": _svg_icon("target", "#EF4444"),
            "title": f"{h_entity} Above Average",
            "prompt": f"Which {h_entity.lower()} have {h_metric.lower()} above average?",
            "desc": f"Filter out top-tier overperforming entities"
        })
        if len(metric_cols) >= 2:
            perf_cards.append({
                "icon": _svg_icon("dollar", "#00DF8F"),
                "title": f"{h_metric} & {h_sec_metric} Correlation",
                "prompt": f"Combined report of {h_metric.lower()} and {h_sec_metric.lower()} by {h_dim.lower()}",
                "desc": f"Multi-dimensional correlation between two key metrics"
            })
        else:
            perf_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"{h_dim} Detailed Statistics",
                "prompt": f"Count and total {h_metric.lower()} grouped by each {h_dim.lower()}",
                "desc": f"Comprehensive aggregate statistics by group"
            })
        perf_cards.append({
            "icon": _svg_icon("search", "#38BDF8"),
            "title": f"Anomalies & Gap Analysis",
            "prompt": f"Analyze the {h_metric.lower()} spread between highest and lowest group",
            "desc": f"Measure disparity range and variance distribution"
        })

        return {
            "Trends & Time": trend_cards[:3],
            "Ranking & Segmentation": rank_cards[:3],
            "Performance & Structure": perf_cards[:3]
        }

    else:
        h_time = humanize_name_vi(main_time)
        h_metric = humanize_name_vi(main_metric)
        h_sec_metric = humanize_name_vi(sec_metric)
        h_dim = humanize_name_vi(main_dim)
        h_sec_dim = humanize_name_vi(sec_dim)
        h_entity = humanize_name_vi(main_entity)
        h_table = humanize_name_vi(main_table)
        _tot_metric = h_metric.lower() if h_metric.lower().startswith("tổng ") else f"tổng {h_metric.lower()}"

        # 1. LĂNG KÍNH 1: XU HƯỚNG & BIẾN ĐỘNG THỜI GIAN
        trend_cards = []
        if time_cols:
            trend_cards.append({
                "icon": _svg_icon("trend", "#00F0FF"),
                "title": f"Xu Hướng {h_metric} Theo {h_time}",
                "prompt": f"Xu hướng {_tot_metric} theo từng {h_time.lower()} thay đổi như thế nào?",
                "desc": f"Biểu đồ đường theo dõi chu kỳ tăng trưởng {h_metric.lower()} qua thời gian"
            })
            if dim_cols:
                trend_cards.append({
                    "icon": _svg_icon("calendar", "#38BDF8"),
                    "title": f"Biến Động Theo {h_dim}",
                    "prompt": f"So sánh biến động {h_metric.lower()} giữa các {h_dim.lower()} qua các mốc thời gian",
                    "desc": f"Đối chiếu tốc độ tăng trưởng giữa các nhóm {h_dim.lower()}"
                })
            else:
                trend_cards.append({
                    "icon": _svg_icon("chart", "#00F0FF"),
                    "title": f"Tổng Hợp Theo {h_time}",
                    "prompt": f"Thống kê tổng {h_metric.lower()} và số lượng giao dịch theo từng {h_time.lower()}",
                    "desc": f"Báo cáo định kỳ theo chuỗi {h_time.lower()}"
                })
            trend_cards.append({
                "icon": _svg_icon("peak", "#F59E0B"),
                "title": f"Giai Đoạn Đạt Đỉnh {h_metric}",
                "prompt": f"Khoảng thời gian nào ghi nhận {h_metric.lower()} cao nhất và thấp nhất?",
                "desc": f"Phát hiện các mốc mùa vụ hoặc thời điểm đột biến"
            })
        else:
            trend_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Tổng Quan {h_metric} Toàn Hệ Thống",
                "prompt": f"Tổng {h_metric.lower()} và giá trị trung bình trên toàn bộ dữ liệu",
                "desc": f"Bức tranh tổng thể về chỉ số {h_metric.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("trend", "#38BDF8"),
                "title": f"Phân Bổ {h_metric} Theo {h_dim}",
                "prompt": f"Phân bổ tổng {h_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Xác định độ lệch phân bổ giữa các {h_dim.lower()}"
            })
            trend_cards.append({
                "icon": _svg_icon("search", "#A855F7"),
                "title": f"Khám Phá Dữ Liệu {h_table}",
                "prompt": f"Thống kê tổng số lượng bản ghi và xem 10 dòng tiêu biểu của bảng {main_table}",
                "desc": f"Xem trước dữ liệu chi tiết của bảng {main_table}"
            })

        # 2. LĂNG KÍNH 2: XẾP HẠNG & PHÂN KHÚC
        rank_cards = []
        rank_cards.append({
            "icon": _svg_icon("ranking", "#F59E0B"),
            "title": f"Top 10 {h_entity} Cao Nhất",
            "prompt": f"Top 10 {h_entity.lower()} có tổng {h_metric.lower()} cao nhất",
            "desc": f"Bảng xếp hạng những {h_entity.lower()} dẫn đầu về {h_metric.lower()}"
        })
        if dim_cols:
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Tỷ Trọng Đóng Góp {h_dim}",
                "prompt": f"Tỷ lệ đóng góp {h_metric.lower()} của từng {h_dim.lower()} vào tổng số",
                "desc": f"Biểu đồ cơ cấu phân rã tỷ trọng của danh mục {h_dim.lower()}"
            })
            rank_cards.append({
                "icon": _svg_icon("balance", "#00DF8F"),
                "title": f"So Sánh Giữa Các {h_dim}",
                "prompt": f"So sánh {h_metric.lower()} trung bình giữa các {h_dim.lower()}",
                "desc": f"Đối chuẩn hiệu quả giữa các phân khúc {h_dim.lower()}"
            })
        else:
            rank_cards.append({
                "icon": _svg_icon("ranking", "#F59E0B"),
                "title": f"Top Đối Tượng Dẫn Đầu",
                "prompt": f"Danh sách 5 {h_entity.lower()} có kết quả nổi bật nhất",
                "desc": f"Vinh danh các cá nhân/thực thể xuất sắc"
            })
            rank_cards.append({
                "icon": _svg_icon("layers", "#8B5CF6"),
                "title": f"Xếp Hạng Phổ Biến",
                "prompt": f"Xếp hạng các bản ghi theo thứ tự giảm dần của {h_metric.lower()}",
                "desc": f"Danh sách đầy đủ từ cao xuống thấp"
            })

        # 3. LĂNG KÍNH 3: HIỆU SUẤT & CƠ CẤU
        perf_cards = []
        perf_cards.append({
            "icon": _svg_icon("target", "#EF4444"),
            "title": f"{h_entity} Vượt Mức Trung Bình",
            "prompt": f"Những {h_entity.lower()} nào có {h_metric.lower()} vượt trên mức trung bình?",
            "desc": f"Lọc ra nhóm đối tượng có hiệu năng cao vượt trội"
        })
        if len(metric_cols) >= 2:
            perf_cards.append({
                "icon": _svg_icon("dollar", "#00DF8F"),
                "title": f"Tương Quan {h_metric} & {h_sec_metric}",
                "prompt": f"Báo cáo kết hợp cả {h_metric.lower()} và {h_sec_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Đối chiếu đa chiều giữa hai chỉ số đo lường chính"
            })
        else:
            perf_cards.append({
                "icon": _svg_icon("chart", "#00F0FF"),
                "title": f"Thống Kê Chi Tiết {h_dim}",
                "prompt": f"Thống kê số lượng và tổng {h_metric.lower()} theo từng {h_dim.lower()}",
                "desc": f"Tổng hợp số liệu chi tiết phân theo nhóm"
            })
        perf_cards.append({
            "icon": _svg_icon("search", "#38BDF8"),
            "title": f"Phân Tích Bất Thường & Chênh Lệch",
            "prompt": f"Phân tích sự chênh lệch {h_metric.lower()} giữa nhóm cao nhất và nhóm thấp nhất",
            "desc": f"Đo lường khoảng cách phân hóa trong dữ liệu"
        })

        return {
            "Xu hướng & Thời gian": trend_cards[:3],
            "Xếp hạng & Phân khúc": rank_cards[:3],
            "Hiệu suất & Cơ cấu": perf_cards[:3]
        }


def generate_categorized_starter_prompts(
    tables: list[str],
    schema_context: str = "",
    client=None,
    model_name: str = "",
    provider: str = "",
    lang: str = "vi"
) -> dict[str, list[dict]]:
    """Tự động sinh các thẻ gợi ý câu hỏi phân tích thông minh cho BẤT KỲ cơ sở dữ liệu nào:
    - Phân tích động 100% bám sát schema, bảng, cột thực tế của database hiện tại.
    - Hỗ trợ song ngữ Tiếng Việt và English theo tham số lang.
    """
    if not tables and not schema_context:
        if lang == "en":
            return {
                "Explore": [
                    {"icon": _svg_icon("search", "#94A3B8"), "title": "Database Overview", "prompt": "Show overview of all tables in the database", "desc": "Explore database structure"}
                ]
            }
        return {
            "Khám phá": [
                {"icon": _svg_icon("search", "#94A3B8"), "title": "Tổng Quan Cơ Sở Dữ Liệu", "prompt": "Hiển thị tổng quan các bảng trong cơ sở dữ liệu", "desc": "Khám phá cấu trúc bảng"}
            ]
        }

    schema_key = f"{lang}_{len(tables)}_{hash(schema_context)}"
    if schema_key in _DYNAMIC_STARTER_CACHE:
        return _DYNAMIC_STARTER_CACHE[schema_key]

    # 1. Sinh gợi ý phân tích động bám sát cấu trúc CSDL hiện tại
    categorized = generate_dynamic_heuristic_prompts(tables, schema_context, lang=lang)

    # Lưu cache để các lần chuyển tab hoặc rerun không bị tốn tài nguyên
    _DYNAMIC_STARTER_CACHE[schema_key] = categorized
    return categorized


def generate_starter_prompts(
    tables: list[str],
    schema_context: str = "",
    client=None,
    model_name: str = "",
    provider: str = "",
    lang: str = "vi"
) -> list[dict]:
    """Tự động sinh 4 thẻ gợi ý câu hỏi thông minh 1-chạm bám sát chính xác nghiệp vụ và cấu trúc bảng của CSDL."""
    cat = generate_categorized_starter_prompts(tables, schema_context, client=client, model_name=model_name, provider=provider, lang=lang)
    cards = []
    for cat_name, c_list in cat.items():
        if c_list:
            cards.append(c_list[0])
    first_cat = list(cat.values())[0] if cat else []
    if len(first_cat) > 1 and first_cat[1] not in cards:
        cards.append(first_cat[1])

    while len(cards) < 4:
        if lang == "en":
            cards.append({
                "icon": _svg_icon("search", "#94A3B8"),
                "title": "Database Overview",
                "prompt": "Count total records across all tables in the database",
                "desc": "Holistic overview of current dataset"
            })
        else:
            cards.append({
                "icon": _svg_icon("search", "#94A3B8"),
                "title": "Tổng Quan CSDL",
                "prompt": "Thống kê tổng số lượng bản ghi trên tất cả các bảng",
                "desc": "Tổng hợp bức tranh toàn cảnh về dữ liệu hiện tại"
            })
    return cards[:4]

