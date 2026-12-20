from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def build_datamate_suggested_questions(
    knowledge: WorkspaceKnowledge,
    lang: str = "vi",
    user_query: str = "",
    df: Optional[pd.DataFrame] = None,
    sql: str = "",
    asked_queries: Optional[Sequence[str]] = None,
    max_suggestions: int = 3,
) -> List[str]:
    """Generate diverse, anti-repeating follow-up suggestions 100% grounded in the active DB schema and values."""
    prof = _profile_datamate_followup_schema(knowledge)
    focus = _extract_df_focus_entities(df, prof)
    is_en = lang == "en"

    top_ent = focus.get("top_entity")
    ent_kind = focus.get("entity_kind")
    df_entities: List[str] = list(focus.get("df_entities") or [])
    q_norm = norm_vn(user_query or "")

    item_col = prof["item_col"]
    i_vi, i_en = prof["item_noun_vi"], prof["item_noun_en"]
    i_cap = i_vi[:1].upper() + i_vi[1:] if i_vi else "Mặt hàng"
    s_vi, s_en = prof["sales_noun_vi"], prof["sales_noun_en"]
    d_vi, d_en = prof["doc_noun_vi"], prof["doc_noun_en"]
    imp_vi, imp_en = prof["import_noun_vi"], prof["import_noun_en"]
    cat_col = prof["cat_col"]
    c_vi, c_en = prof["cat_noun_vi"], prof["cat_noun_en"]
    ym_vi = f" {prof['ym_phrase_vi']}" if prof["ym_phrase_vi"] else ""
    ym_en = f" {prof['ym_phrase_en']}" if prof["ym_phrase_en"] else ""
    ch_vals = prof["channel_values"]
    ch_hint = f" ({', '.join(ch_vals[:3])})" if ch_vals else ""
    cat_vals = prof.get("category_values") or []
    supp_vals = prof.get("supplier_values") or []
    all_item_vals = prof.get("item_values") or []
    cust_vals = prof.get("customer_values") or []

    prior_queries: List[str] = [
        str(q).strip() for q in ([user_query] + list(asked_queries or [])) if q and str(q).strip()
    ]
    rot_offset = len(prior_queries)

    asked_channel = bool(re.search(r"\b(?:kenh|tai quay|zalo|channel)\b", q_norm)) or ent_kind == "channel"
    asked_category = bool(re.search(r"\b(?:nhom mon|nhom thuoc|nhom hang|danh muc|category)\b", q_norm)) or ent_kind == "category"
    asked_import = bool(re.search(r"\b(?:nhap|nha cung cap|ncc|gia nhap|phieu nhap|supplier)\b", q_norm)) or ent_kind == "supplier"
    asked_debt_cust = bool(re.search(r"\b(?:cong no|con no|chua thanh toan|da thanh toan|khach hang|debt|customer)\b", q_norm)) or ent_kind == "customer"
    asked_time = bool(re.search(r"\b(?:ngay nao|theo ngay|xu huong|theo thang|bien dong|daily|trend)\b", q_norm))
    asked_item_rank = (
        bool(
            re.search(r"\b(?:top|ban chay|cao nhat|thap nhat|cao thu|thap thu|xep hang|rank|highest|lowest)\b", q_norm)
            and re.search(r"\b(?:thuoc|mon|san pham|mat hang|vat lieu|product|item|medicine|material)\b", q_norm)
        )
        or ent_kind == "item"
    )

    if asked_time:
        cur_dim = "time_trend"
    elif asked_import or asked_debt_cust:
        cur_dim = "supply_debt"
    elif asked_channel or asked_category:
        cur_dim = "category_channel"
    elif asked_item_rank:
        cur_dim = "ranking"
    else:
        cur_dim = ""

    # Candidates grouped as (dimension_tag, text)
    candidates: List[Tuple[str, str]] = []

    def _add(dim_tag: str, q_vi: str, q_en: str) -> None:
        candidates.append((dim_tag, q_en if is_en else q_vi))

    def _rotate_list(seq: Sequence[str], step: int) -> List[str]:
        if not seq:
            return []
        s_idx = step % len(seq)
        return list(seq[s_idx:]) + list(seq[:s_idx])

    # Build deduplicated entity pool combining result-table entities (prioritized when small history) + all catalog/DB entities
    rotated_entities: List[str] = []
    seen_ent_low: Set[str] = set()
    raw_ent_pool = (df_entities if rot_offset <= 2 else _rotate_list(all_item_vals, rot_offset)) + df_entities + all_item_vals
    for ent_s in raw_ent_pool:
        el = str(ent_s).strip().lower()
        if el and el not in seen_ent_low:
            seen_ent_low.add(el)
            rotated_entities.append(str(ent_s).strip())

    # --- 1. Immediate contextual flow anchored to current question & result ---
    if asked_item_rank and top_ent:
        if prof["has_channel"]:
            if prof["has_qty"]:
                _add(
                    "entity_deep_dive",
                    f"Doanh thu và số lượng bán của {top_ent} theo từng kênh bán là bao nhiêu?",
                    f"What are the revenue and quantity sold of {top_ent} by sales channel?",
                )
            else:
                _add(
                    "entity_deep_dive",
                    f"Doanh thu của {top_ent} theo từng kênh bán là bao nhiêu?",
                    f"What is the revenue of {top_ent} by sales channel?",
                )
        if prof["has_import"] and prof["has_import_price"] and prof["has_item_in_import"]:
            _add(
                "entity_deep_dive",
                f"Giá nhập và tổng số lượng nhập của {top_ent} là bao nhiêu?",
                f"What are the import price and total quantity imported for {top_ent}?",
            )
    elif asked_channel and top_ent and item_col:
        _add(
            "entity_deep_dive",
            f"Top 3 {i_vi} có doanh thu cao nhất trên kênh {top_ent}?",
            f"Top 3 {i_en}s by revenue on {top_ent} channel?",
        )
    elif asked_category and top_ent and item_col:
        _add(
            "category_channel",
            f"Các {i_vi} thuộc {c_vi} {top_ent} có doanh thu như thế nào?",
            f"Revenue breakdown of {i_en}s in {top_ent} {c_en}?",
        )
    elif asked_import and top_ent and ent_kind == "supplier" and item_col:
        _add(
            "supply_debt",
            f"Nhà cung cấp {top_ent} đã nhập những {i_vi} nào và tổng tiền nhập là bao nhiêu?",
            f"Which {i_en}s were supplied by {top_ent} and at what import value?",
        )
    elif asked_debt_cust and top_ent and ent_kind == "customer" and item_col:
        _add(
            "supply_debt",
            f"Chi tiết các {i_vi} mà khách hàng {top_ent} đã mua là gì?",
            f"Which {i_en}s did customer {top_ent} purchase?",
        )

    # --- 2. Multi-dimensional analytical pools (6 distinct business angles) ---

    # Dimension A: category_channel
    if prof["has_channel"]:
        _add(
            "category_channel",
            f"So sánh doanh thu {s_vi} theo từng kênh bán{ch_hint}?",
            f"Compare {s_en} across channels{ch_hint}?",
        )
        if prof["has_qty"]:
            _add(
                "category_channel",
                f"So sánh số lượng bán ra theo từng kênh bán{ch_hint}?",
                f"Compare units sold across sales channels{ch_hint}?",
            )
    if cat_col:
        _add(
            "category_channel",
            f"Tỷ lệ đóng góp doanh thu theo từng {c_vi} là bao nhiêu?",
            f"What is the revenue contribution share by {c_en}?",
        )
        for cat_v in _rotate_list(cat_vals, rot_offset):
            if item_col:
                _add(
                    "category_channel",
                    f"Danh sách các {i_vi} thuộc {c_vi} {cat_v} là gì?",
                    f"List of {i_en}s in {cat_v} {c_en}?",
                )
                if prof["has_revenue"]:
                    _add(
                        "category_channel",
                        f"Top 3 {i_vi} có doanh thu cao nhất trong {c_vi} {cat_v}?",
                        f"Top 3 {i_en}s by revenue in {cat_v}?",
                    )

    # Dimension B: ranking & extremes
    if item_col and prof["has_revenue"]:
        _add(
            "ranking",
            f"Top 5 {i_vi} có doanh thu cao nhất{ym_vi}?",
            f"Top 5 {i_en}s by revenue{ym_en}?",
        )
        _add(
            "ranking",
            f"{i_cap} nào có doanh thu cao nhất và thấp nhất{ym_vi}, chênh lệch bao nhiêu?",
            f"Which {i_en} has the highest and lowest revenue{ym_en}, and what is the spread?",
        )
        _add(
            "ranking",
            f"Những {i_vi} nào có doanh thu vượt trên mức trung bình{ym_vi}?",
            f"Which {i_en}s exceed average revenue{ym_en}?",
        )
        _add(
            "ranking",
            f"Những {i_vi} nào có doanh thu dưới mức trung bình{ym_vi}?",
            f"Which {i_en}s are below average revenue{ym_en}?",
        )
        _add(
            "ranking",
            f"{i_cap} nào có doanh thu đứng thứ 2{ym_vi}?",
            f"Which {i_en} ranks 2nd in revenue{ym_en}?",
        )
    if prof["has_qty"] and item_col:
        _add(
            "ranking",
            f"Top 5 {i_vi} có số lượng bán cao nhất{ym_vi}?",
            f"Top 5 {i_en}s by quantity sold{ym_en}?",
        )
        _add(
            "ranking",
            f"So sánh số lượng bán ra của từng {i_vi}{ym_vi}?",
            f"Compare units sold across each {i_en}{ym_en}?",
        )

    # Dimension C: time_trend
    if prof["has_multi_day_sales"] and prof["has_revenue"]:
        _add(
            "time_trend",
            f"Xu hướng doanh thu {s_vi} theo từng ngày{ym_vi}?",
            f"Daily {s_en} trend{ym_en}?",
        )
        _add(
            "time_trend",
            f"Ngày nào có doanh thu {s_vi} cao nhất{ym_vi}?",
            f"Which date recorded the highest {s_en}{ym_en}?",
        )
        _add(
            "time_trend",
            f"Ngày nào có doanh thu {s_vi} thấp nhất{ym_vi}?",
            f"Which date recorded the lowest {s_en}{ym_en}?",
        )
        if prof["has_qty"]:
            _add(
                "time_trend",
                f"Xu hướng số lượng bán ra theo từng ngày{ym_vi}?",
                f"Daily sales volume trend{ym_en}?",
            )
        _add(
            "time_trend",
            f"Thống kê số lượng {d_vi} hợp lệ theo từng ngày{ym_vi}?",
            f"Daily count of valid {d_en}{ym_en}?",
        )

    # Dimension D: supply_debt (Import/Suppliers & Customer Debt)
    if prof["has_import"] and prof["has_import_price"] and prof["has_supplier"]:
        _add(
            "supply_debt",
            f"Tổng tiền nhập {imp_vi} và số lượng nhập theo từng nhà cung cấp là bao nhiêu?",
            f"What is total import cost and quantity by supplier?",
        )
        for sup in _rotate_list(supp_vals, rot_offset):
            if item_col:
                _add(
                    "supply_debt",
                    f"Nhà cung cấp {sup} đã nhập những {i_vi} nào và tổng tiền nhập là bao nhiêu?",
                    f"Which {i_en}s did supplier {sup} deliver and what is total import cost?",
                )
        if prof["has_item_in_import"] and item_col:
            _add(
                "supply_debt",
                f"Top 5 {i_vi} có tổng tiền nhập cao nhất là gì?",
                f"Top 5 {i_en}s by total import cost?",
            )
    if prof["has_debt"] and prof["has_customers"]:
        _add(
            "supply_debt",
            "Khách hàng nào còn công nợ chưa thanh toán nhiều nhất?",
            "Which customers have the highest outstanding debt?",
        )
        _add(
            "supply_debt",
            "Danh sách các khách hàng còn công nợ và số tiền nợ là bao nhiêu?",
            "List customers with outstanding debt and unpaid balances?",
        )
        _add(
            "supply_debt",
            "Tổng doanh thu và tổng số tiền đã thanh toán theo từng khách hàng là bao nhiêu?",
            "Total revenue and paid amount per customer?",
        )
        for cust in _rotate_list(cust_vals, rot_offset):
            if item_col:
                _add(
                    "supply_debt",
                    f"Khách hàng {cust} đã mua những {i_vi} nào và tổng giá trị là bao nhiêu?",
                    f"Which {i_en}s did customer {cust} purchase and what is the total amount?",
                )
    elif prof["has_customers"] and not prof["has_debt"] and prof["has_revenue"]:
        _add(
            "supply_debt",
            "Top 5 khách hàng có tổng giá trị đơn hàng cao nhất là ai?",
            "Top 5 customers by valid order spending?",
        )
    if prof["has_staff"] and prof["has_revenue"]:
        _add(
            "supply_debt",
            "Top 5 nhân viên có doanh thu cao nhất là ai?",
            "Top 5 staff by revenue?",
        )

    # Dimension E: quality_ops (Canceled/Returned Orders)
    if prof["has_cancelled"] and prof["has_revenue"]:
        ret_hint = " hoặc trả lại" if prof["returned_values"] else ""
        _add(
            "quality_ops",
            f"Có bao nhiêu {d_vi} bị hủy{ret_hint} và tổng giá trị là bao nhiêu?",
            f"How many {d_en} were canceled and what is their total value?",
        )
        if prof["has_channel"]:
            _add(
                "quality_ops",
                f"Số lượng {d_vi} bị hủy theo từng kênh bán là bao nhiêu?",
                f"How many canceled {d_en} per sales channel?",
            )
        if item_col:
            _add(
                "quality_ops",
                f"Những {i_vi} nào có {d_vi} bị hủy và tổng giá trị hủy là bao nhiêu?",
                f"Which {i_en}s had canceled {d_en} and what is their total value?",
            )

    # Dimension F: entity_deep_dive (Dynamic Entity Rotation across items & channels)
    for ent_s in rotated_entities[:8]:
        if prof["has_channel"]:
            if prof["has_qty"]:
                _add(
                    "entity_deep_dive",
                    f"Doanh thu và số lượng bán của {ent_s} theo từng kênh bán là bao nhiêu?",
                    f"Revenue and quantity sold of {ent_s} by sales channel?",
                )
            else:
                _add(
                    "entity_deep_dive",
                    f"Doanh thu của {ent_s} theo từng kênh bán là bao nhiêu?",
                    f"Revenue of {ent_s} by sales channel?",
                )
        if prof["has_multi_day_sales"] and prof["has_revenue"]:
            _add(
                "entity_deep_dive",
                f"Xu hướng doanh thu của {ent_s} theo từng ngày{ym_vi}?",
                f"Daily revenue trend of {ent_s}{ym_en}?",
            )
        if prof["has_import"] and prof["has_import_price"] and prof["has_item_in_import"]:
            _add(
                "entity_deep_dive",
                f"Giá nhập và tổng số lượng nhập của {ent_s} là bao nhiêu?",
                f"Import price and total imported quantity of {ent_s}?",
            )
        if prof["has_revenue"] and prof["has_qty"]:
            _add(
                "entity_deep_dive",
                f"Tổng số lượng bán và tổng doanh thu của {ent_s} là bao nhiêu?",
                f"Total quantity sold and revenue of {ent_s}?",
            )

    for ch in _rotate_list(ch_vals, rot_offset):
        if item_col and prof["has_revenue"]:
            _add(
                "entity_deep_dive",
                f"Top 3 {i_vi} có doanh thu cao nhất trên kênh {ch}?",
                f"Top 3 {i_en}s by revenue on {ch} channel?",
            )
    return _sp_build_datamate_suggested_questions_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

