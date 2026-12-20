from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def _select_rulebook_prompt(
    question: str,
    as_of_date: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
) -> str:
    """Assemble a concise, intent-specific rulebook prompt (cuts prefill tokens & prevents debt hallucination)."""
    qn = normalize_vn_question(question)
    caps = knowledge.capabilities
    tables = list(knowledge.workspace.tables.values())
    all_cols_low = {
        getattr(c, "sql_name", str(c)).lower()
        for t in tables
        for c in t.columns
    }
    has_vn_shop_schema = bool(knowledge.order_status_targets) or any(
        k in all_cols_low
        for k in ("trang_thai", "tinh_trang", "thanh_tien", "tien_hang", "chua_tra", "da_tra", "con_no", "ma_don", "ma_chung_tu", "ngay_dat", "ngay_gd", "gia_von")
    )
    spaced_tables = [t.table_name for t in tables if " " in t.table_name or "-" in t.table_name]

    sections: List[str] = [
        "Bạn là chuyên gia viết SQLite cho DataMate. CHỈ dùng ĐÚNG tên bảng/cột có trong lược đồ (tuyệt đối không tự bịa bảng/cột không tồn tại). Có sẵn UDF: `NORM_VN(col)` và `ROUND_HALF_UP(val, d)`.",
        f"- Hôm nay (`as_of_date`) = `{as_of_date}`.",
    ]
    if spaced_tables:
        quoted_list = ", ".join(f'`"{t}"`' for t in spaced_tables)
        sections.append(
            f"- QUY TẮC DẤU NGOẶC KÉP BẮT BUỘC: Tên bảng có khoảng trắng ({quoted_list}) BẮT BUỘC đặt trong ngoặc kép đôi, viết ĐÚNG CHÍNH TẢ từng ký tự (VD: `JOIN \"Order Details\" od ON ...`)."
        )
    if not analysis.temporal_windows and analysis.bounded_period is None:
        sections.append(
            f"- QUAN TRỌNG: Câu hỏi KHÔNG hỏi riêng ngày hôm nay hay khoảng ngày cụ thể -> truy vấn TOÀN BỘ DỮ LIỆU lịch sử. TUYỆT ĐỐI KHÔNG tự thêm `ngay = '{as_of_date}'` hay bộ lọc `Status` không có trong bảng!"
        )
    if has_vn_shop_schema:
        if knowledge.data_max_date and knowledge.data_max_date > as_of_date:
            sections.append(
                f"- Phát sinh đơn sau `{as_of_date}` coi như chưa xảy ra (chỉ dùng `<= '{as_of_date}'` cho câu lũy kế/cutoff; riêng câu hỏi đúng ngày/tháng dùng `=` hoặc `BETWEEN`)."
            )
        sections.append(_RULE_CORE)
    else:
        sections.append(
            "- Nếu câu hỏi bằng tiếng Việt nhưng bảng/dữ liệu bằng tiếng Anh (VD: cà phê -> coffee/Beverages), hãy ánh xạ ngữ nghĩa hoặc dùng `LOWER(col) LIKE '%keyword%'`, chỉ lọc những cột thực sự tồn tại trong lược đồ."
        )

    if re.search(r"\b(?:khach|ai|top|nhom)\b", qn) and caps.get("has_customers") and has_vn_shop_schema:
        sections.append(_RULE_CUSTOMERS)
    if any(re.search(r"(?:left\s+join|danh_?ba|danh_?sach)", e, re.I) for e in (knowledge.join_graph or [])):
        sections.append(
            "- Liên kết danh bạ/nhân sự tuỳ chọn: khi nối bảng giao dịch/lịch hẹn sang danh bạ (`danh_ba`, `danhbakhach`, `khach_hang`), "
            "HÃY dùng `LEFT JOIN` và `COALESCE(danh_ba.ho_ten, lich.ten_khach)` để KHÔNG làm rớt khách vãng lai chưa lưu trong danh bạ."
        )
    if knowledge.order_status_targets and not _Q_ALLOW_ALL_STATUS_RE.search(qn):
        st_filters = [f"`{t['table']}.{t['valid_filter']}`" for t in knowledge.order_status_targets if t.get("valid_filter")]
        if st_filters:
            sections.append(
                f"- Lọc trạng thái đơn hợp lệ: khi tính doanh thu, số đơn hoặc sản phẩm khách đã mua từ bảng đơn hàng, BẮT BUỘC giữ {', '.join(st_filters)}."
            )
    if caps.get("has_debt_or_payments") and has_vn_shop_schema and re.search(
        r"\b(?:no|chua tra|da tra|da thu|con thieu|phai thu|tuoi no|ghi no|tra no|thu hoi|thu no|so quy|tien mat|chuyen khoan|cod|pttt)\b",
        qn,
    ):
        sections.append(_RULE_DEBT)
    if has_vn_shop_schema and (
        analysis.expected_type in ("string", "list", "table")
        or re.search(r"\b(?:ban chay|top|hot|xep hang|don vi|thung|hop|loc|chai|vien|goi|ong|tui|cay|tan|m3|bao|phuc vu|ton)\b", qn)
    ):
        sections.append(_RULE_RANKING)
    if has_vn_shop_schema and re.search(r"\b(?:ton|kho|nhap|gia von|lai|han dung|het han|lo|gia ban|tang gia|khong ban duoc|hang e)\b", qn):
        sections.append(_RULE_INVENTORY_COST)
    if caps.get("has_pharmacy_rx") and re.search(r"\b(?:ke don|hoat chat|lo|han dung|het han|thuoc)\b", qn):
        sections.append(_RULE_INDUSTRY_PHARMACY)
    if re.search(r"\b(?:size|co)\s*(?:m|l)\b", qn):
        sections.append(_RULE_INDUSTRY_CAFE)
    if caps.get("has_delivery_schedule") and re.search(r"\b(?:dot|giao)\b", qn):
        sections.append(_RULE_INDUSTRY_VLXD)
    if (
        analysis.expected_type == "percent"
        and re.search(r"\b(?:ty\s+le|ti\s+le|ty\s+trong|dong\s+gop|phan\s+tram|%|share|percent)\b", qn)
        and re.search(r"\b(?:theo|moi|tung|nhom|danh\s+muc|kenh|loai|chiem)\b", qn)
    ):
        has_single_target = bool(
            re.search(r"\bchiem\s+(?:bao\s+nhieu|may)\b", qn)
            and not re.search(r"\b(?:theo\s+(?:tung|moi|cac)|moi\s+nhom|tung\s+nhom|tat\s+ca\s+cac)\b", qn)
        )
        if has_single_target:
            sections.append(
                "- Tỷ trọng (%) của MỘT nhóm/danh mục cụ thể (VD: 'nhóm X chiếm bao nhiêu % doanh thu'): "
                "TUYỆT ĐỐI KHÔNG lọc `WHERE <cột_nhóm> = '...'` ở truy vấn ngoài (sẽ loại mất phần còn lại hoặc trả NULL khi khác hoa/thường)! "
                "PHẢI tính cả tử số và mẫu số trong CÙNG 1 truy vấn (không `GROUP BY`): "
                "`ROUND_HALF_UP(SUM(CASE WHEN NORM_VN(<cột_nhóm>) = NORM_VN('<giá_trị>') THEN <cột_tiền> ELSE 0 END) * 100.0 / NULLIF(SUM(<cột_tiền>), 0), 2)` "
                "(dùng `NORM_VN(...)` để so sánh không phân biệt chữ hoa/thường tiếng Việt)."
            )
        else:
            sections.append(
                "- Tỷ lệ đóng góp / tỷ trọng (%) theo nhóm: TỬ SỐ VÀ MẪU SỐ PHẢI DÙNG CÙNG 1 CHỈ SỐ; mẫu số là tổng toàn bộ qua `SUM(SUM(cot_chi_so)) OVER ()` (VD: `ROUND_HALF_UP(SUM(thanh_tien) * 100.0 / SUM(SUM(thanh_tien)) OVER (), 2)`)."
            )
    dim_req = _match_requested_dimension_col(qn, knowledge)
    if dim_req:
        q_phrase, t_hit, c_hit = dim_req
        join_key_hint = ""
        tgt_tbl = next((t for t in tables if t.table_name == t_hit), None)
        if tgt_tbl and len(tables) > 1:
            tgt_cols = {getattr(c, "sql_name", str(c)) for c in tgt_tbl.columns}
            for other in tables:
                if other.table_name == t_hit:
                    continue
                common = [
                    getattr(c, "sql_name", str(c))
                    for c in other.columns
                    if getattr(c, "sql_name", str(c)) in tgt_cols
                    and getattr(c, "sql_name", str(c)).lower()
                    not in {
                        "ngay", "thang", "nam", "ghi_chu", "trang_thai", "mo_ta", "source_sheet",
                        "so_tien", "thanh_tien", "tong_tien", "doanh_thu", "chi_phi", "so_luong", "don_gia", "gia",
                    }
                ]
                if common:
                    k = common[0]
                    t_ref = f'"{t_hit}"' if (" " in t_hit or "-" in t_hit) else t_hit
                    o_ref = f'"{other.table_name}"' if (" " in other.table_name or "-" in other.table_name) else other.table_name
                    join_key_hint = f" (dùng `JOIN {t_ref} ON {o_ref}.{k} = {t_ref}.{k}` khi tính từ `{o_ref}`)"
                    break
        sections.append(
            f"- Câu hỏi yêu cầu phân theo `{q_phrase}` -> BẮT BUỘC `GROUP BY {t_hit}.{c_hit}`{join_key_hint}, KHÔNG thay bằng tên mặt hàng chi tiết."
        )
    ext_spec = build_extreme_comparison_sql_spec(question, knowledge, analysis) if analysis.extreme_comparison else None
    avg_spec = build_benchmark_average_entity_sql_spec(question, knowledge, analysis) if ext_spec is None else None
    ent_metric_spec = (
        build_entity_and_metric_listing_sql_spec(question, knowledge, analysis, entity_matches)
        if (ext_spec is None and avg_spec is None)
        else None
    )
    cat_spec = (
        build_catalog_listing_sql_spec(question, knowledge, analysis, entity_matches)
        if (ext_spec is None and avg_spec is None and ent_metric_spec is None)
        else None
    )
    ts_spec = (
        build_time_series_or_period_ranking_sql_spec(question, knowledge, analysis, entity_matches)
        if (ext_spec is None and avg_spec is None and ent_metric_spec is None and cat_spec is None)
        else None
    )
    ord_rank = extract_ordinal_rank(question)
    if ent_metric_spec is not None:
        sections.append(
            f"- Câu hỏi 2 VẾ (hỏi CẢ danh sách tên `{ent_metric_spec['dim_col']}` VÀ tổng chỉ số `{ent_metric_spec['metric_alias']}`): "
            f"BẮT BUỘC `SELECT` CẢ cột tên `{ent_metric_spec['dim_col']}` VÀ cột chỉ số `{ent_metric_spec['metric_alias']}` kèm `GROUP BY {ent_metric_spec['dim_col']}`! "
            f"TUYỆT ĐỐI KHÔNG chỉ `SELECT SUM(...)` mà bỏ sót tên đối tượng! Dùng chính xác mẫu SQLite chuẩn sau:\n```sql\n{ent_metric_spec['suggested_sql']}\n```"
        )
    elif cat_spec is not None:
        sections.append(
            f"- Câu hỏi LIỆT KÊ DANH MỤC / ĐỐI TƯỢNG THUẦN TÚY: truy vấn trực tiếp bảng danh mục `{cat_spec['table']}`, "
            f"TUYỆT ĐỐI KHÔNG JOIN bảng giao dịch và KHÔNG lọc theo ngày hay trạng thái đơn! "
            f"Dùng chính xác mẫu SQLite chuẩn sau:\n```sql\n{cat_spec['suggested_sql']}\n```"
        )
    elif ts_spec is not None:
        sections.append(
            f"- Câu hỏi CHUỖI THỜI GIAN / NGÀY CAO-THẤP NHẤT dùng bảng `{ts_spec['fact_table']}` và cột ngày chuẩn `{ts_spec['date_col']}` "
            f"(TUYỆT ĐỐI KHÔNG lọc ISO date trên `source_sheet`, VÀ BẮT BUỘC có hàm tổng hợp `SUM`/`COUNT` khi `GROUP BY`!): "
            f"Dùng chính xác mẫu SQLite chuẩn sau:\n```sql\n{ts_spec['suggested_sql']}\n```"
        )
    elif ext_spec is not None:
        top_n, bottom_n, wants_diff = analysis.extreme_comparison or (1, 1, True)
        diff_note = " VÀ cột độ chênh lệch `chenh_lech_cao_thap` (bằng `MAX(...) - MIN(...)`)" if wants_diff else ""
        sections.append(
            f"- Câu hỏi SO SÁNH CỰC TRỊ (Cao nhất & Thấp nhất): BẮT BUỘC trả về DANH SÁCH GỒM CẢ nhóm/đối tượng Cao nhất (`Top {top_n}`) và nhóm/đối tượng Thấp nhất (`Top {bottom_n}`), kèm cột phân nhóm `nhom_xep_hang`, cột chỉ số tổng hợp `{ext_spec['metric_alias']}`{diff_note}. TUYỆT ĐỐI KHÔNG chỉ trả 1 con số chênh lệch đơn lẻ! Dùng mẫu CTE SQLite chuẩn sau:\n```sql\n{ext_spec['suggested_sql']}\n```"
        )
    elif avg_spec is not None:
        cmp_word = "vượt trên / cao hơn" if avg_spec["cmp_op"] == ">" else "dưới / thấp hơn"
        sections.append(
            f"- Câu hỏi TÌM ĐỐI TƯỢNG CÓ CHỈ SỐ {cmp_word.upper()} MỨC TRUNG BÌNH: Một đối tượng (`{avg_spec['dim_col']}`) có thể xuất hiện ở nhiều dòng hóa đơn! BẮT BUỘC phải gom nhóm `GROUP BY` trong CTE `grouped` để tính tổng `{avg_spec['metric_alias']}` của từng đối tượng trước, rồi ở `SELECT` ngoài BẮT BUỘC IN KÈM CẢ 2 CỘT `{avg_spec['dim_col']}, {avg_spec['metric_alias']}` và lọc `WHERE {avg_spec['metric_alias']} {avg_spec['cmp_op']} (SELECT AVG({avg_spec['metric_alias']}) FROM grouped)`. TUYỆT ĐỐI KHÔNG chỉ `SELECT {avg_spec['dim_col']}` (1 cột) và KHÔNG so sánh trên từng dòng hóa đơn chưa `GROUP BY`! Dùng mẫu CTE SQLite chuẩn sau:\n```sql\n{avg_spec['suggested_sql']}\n```"
        )
    elif ord_rank is not None:
        rank_n, rank_dir = ord_rank
        rank_lbl = "cao/nhiều" if rank_dir == "DESC" else "thấp/ít"
        sections.append(
            f"- Câu hỏi tìm đối tượng đứng THỨ {rank_n} ({rank_lbl} thứ {rank_n}): BẮT BUỘC chọn CẢ TÊN ĐỐI TƯỢNG VÀ CHỈ SỐ ĐO LƯỜNG trong `SELECT` (VD: `SELECT <cột_đối_tượng>, ROUND_HALF_UP(SUM(<cột_tiền_hoặc_sl>), 0) AS tong_doanh_thu ... GROUP BY <cột_đối_tượng> ORDER BY SUM(<cột_tiền_hoặc_sl>) {rank_dir} LIMIT 1 OFFSET {rank_n - 1}`). TUYỆT ĐỐI KHÔNG dùng `LIMIT {rank_n}`!"
        )
    elif _ENTITY_WHICH_LOOKUP_RE.search(qn):
        sections.append(
            "- Câu hỏi tìm đối tượng/ngày tháng nào (thuốc nào, món nào, sản phẩm nào, vật liệu nào, khách hàng nào, kênh nào...) theo tổng doanh thu/số lượng/công nợ: BẮT BUỘC chọn CẢ `<cột_đối_tượng_hoặc_ngày>` VÀ cột chỉ số `ROUND_HALF_UP(SUM(...), 0) AS ...` (hoặc `COUNT(...)`) trong `SELECT`, có `GROUP BY <cột_đối_tượng_hoặc_ngày>` kết hợp `ORDER BY ... DESC/ASC` (TUYỆT ĐỐI KHÔNG chỉ `SELECT` 1 cột tên đối tượng mà bỏ quên cột doanh thu/số lượng!)."
        )

    sections.append(
        'Trả về DUY NHẤT JSON hợp lệ: {"status": "ok", "sql": "SELECT ..."} '
        '(hoặc key `"python"` / `"probe_sql"` / `{"status": "unanswerable", "reason": "..."}`). '
        'Chỉ 1 câu SQL `SELECT` hoặc `WITH ... SELECT`. TUYỆT ĐỐI KHÔNG dùng key `"data"` hay in dữ liệu mẫu!'
    )
    return "\n".join(sections)


def _compact_readme_for_prompt(readme_text: str, max_chars: int = 1350) -> str:
    """Keep high-signal README rules & column definitions while cutting cleanly on line boundaries."""
    raw = (readme_text or "").strip()
    if len(raw) <= max_chars:
        return raw
    idx_rules = raw.lower().find("## quy ước")
    idx_cols = raw.lower().find("## cột")
    if idx_rules > 0:
        head = raw[: min(300, idx_cols if idx_cols > 0 else idx_rules)].strip()
        tail = raw[idx_rules:].strip()
        combined = f"{head}\n\n{tail}" if head else tail
    else:
        combined = raw
    if len(combined) <= max_chars:
        return combined
    cut = combined[:max_chars].rsplit("\n", 1)[0].strip()
    return cut if cut else combined[:max_chars]


_DEBT_COL_SQL_RE = re.compile(
    r"\b(?:da_tra|chua_tra|con_no|khach_da_tra|khach_tra|da_thu|con_lai|so_tien_thu)\b",
    re.IGNORECASE,
)


_Q_DEBT_INTENT_RE = re.compile(
    r"\b(?:no|chua tra|da tra|da thu|con thieu|phai thu|tuoi no|ghi no|tra no|thu hoi|thu no|"
    r"thanh toan|phuong thuc|hinh thuc|cod|tien mat|chuyen khoan|vi dien tu|tai quay|pttt|phi phuc vu)\b",
    re.IGNORECASE,
)


_Q_POINT_IN_TIME_RE = re.compile(
    r"\b(?:ton|kho|con lai|con no|con thieu|het hang|het han|sap het han|tinh den|den het|het hom nay|cuoi ngay|het thang)\b",
    re.IGNORECASE,
)


_Q_COUNT_ORDER_RE = re.compile(
    r"\b(?:bao nhieu don|may don|so don|so bill|bao nhieu bill|may bill|bao nhieu order|may order|co bao nhieu hoa don|so hoa don)\b",
    re.IGNORECASE,
)


_Q_REVENUE_ASK_RE = re.compile(
    r"\b(?:doanh thu|ban duoc bao nhieu tien|tong cong bao nhieu tien|thu ve bao nhieu tien|bao nhieu tien|lai gop|lai rong)\b",
    re.IGNORECASE,
)


_Q_ALLOW_ALL_STATUS_RE = re.compile(
    r"\b(?:huy|tra hang|doi tra|hoan tra|hoan hang|ti le don huy|don bi huy|trang thai|moi trang thai|gia ban|don gia|tang gia|nhap|ton|chi phi|con no|tuoi no)\b",
    re.IGNORECASE,
)


def verify_result_sanity_bounds(
    sql: str,
    sql_res: SQLExecutionResult,
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
) -> Tuple[bool, str, bool]:
    """
    Validate domain-agnostic numerical sanity bounds on executed SQL or Python Sandbox results.
    Catches out-of-range share percentages (>100%), impossible negative counts/gross revenue,
    and suspicious 0s on specific named-entity/event queries.
    """
    if not sql_res or not sql_res.ok or not sql_res.rows:
        return True, "", False
    if sql_res.row_count != 1 or len(sql_res.columns) != 1:
        return True, "", False

    val_f = _coerce_float(sql_res.rows[0][0])
    if val_f is None:
        return True, "", False

    qn = normalize_vn_question(question)
    sql_low = re.sub(r"\s+", " ", sql or "").strip().lower()
    where_part = sql_low.split("where", 1)[1] if "where" in sql_low else ""

    # 17A. Bounded share / rate percentage [0%, 100%]
    if analysis.expected_type == "percent":
        is_bounded_share_pct = bool(
            re.search(r"\b(?:ti\s+le|ty\s+le|ti\s+trong|ty\s+trong|dong\s+gop|chiem)\b", qn)
        ) and not re.search(
            r"\b(?:tang|giam|thay\s+doi|bien\s+dong|chenh\s+lech|so\s+voi|cung\s+ky|gap|vuot|loi\s+nhuan|bien\s+lai|lai\s+gop|markup|roi)\b",
            qn,
        )
        if is_bounded_share_pct and (val_f < -1e-6 or val_f > 100.0001):
            return (
                False,
                f"LỖI MIỀN GIÁ TRỊ TỶ LỆ PHẦN TRĂM ({val_f:.2f}% nằm ngoài [0%, 100%]): "
                "Câu hỏi hỏi tỷ lệ/tỷ trọng trong tổng thể nên kết quả BẮT BUỘC nằm trong [0, 100]. "
                "Tử số và mẫu số đang lệch đơn vị (ví dụ cộng `SUM(tien)` rồi chia cho `COUNT(ma_don)`). "
                "Nếu tính tỷ lệ đơn huỷ/trả/hoàn thành, tử số PHẢI ĐẾM SỐ ĐƠN "
                "(`COUNT(DISTINCT CASE WHEN ... THEN ma_don END) * 100.0 / NULLIF(COUNT(DISTINCT ma_don), 0)`), "
                "TUYỆT ĐỐI KHÔNG cộng tiền vào tử số!",
                True,
            )

    # 17B. Non-negative count / gross amount bound
    if analysis.expected_type == "number" and val_f < -1e-6:
        is_strict_nonneg = bool(
            re.search(
                r"\b(?:bao\s+nhieu\s+(?:don|hoa\s+don|khach|nguoi|nhan\s+vien|dot|chuyen|mon|loai|san\s+pham|buoi|ngay|gio|phut|chai|hop|thung|goi|vien|canh)|"
                r"tong\s+doanh\s+thu|doanh\s+thu|tong\s+so\s+tien|so\s+tien|tong\s+chi|chi\s+tieu|tien\s+chi|"
                r"phi\s+co\s+dinh|phi\s+dich\s+vu|phi\s+xu\s+ly|tien\s+dien|tien\s+nuoc|tien\s+nhap|gia\s+ban|gia\s+nhap|don\s+gia)\b",
                qn,
            )
        ) and not _allows_negative_net_result(qn) and not re.search(
            r"\b(?:dieu\s+chinh|cong\s+no|con\s+no|hoan|tra\s+hang)\b",
            qn,
        )
        if is_strict_nonneg:
            return (
                False,
                f"LỖI GIÁ TRỊ ÂM PHI LÝ ({sql_res.rows[0][0]} < 0): "
                "Chỉ số số lượng/doanh thu/chi phí gộp không thể âm! Nếu bảng lưu khoản chi/phí dạng số âm (`< 0`), hãy lọc `<cột_tiền> < 0` và dùng `SUM(ABS(<cột_tiền>))`.",
                True,
            )

    # 17C. Suspicious 0 on specific named-entity / event lookup
    if analysis.expected_type == "number" and abs(val_f) <= 1e-9:
        allows_legit_zero = bool(
            re.search(
                r"\b(?:con\s+no|chua\s+tra|con\s+lai|con\s+ton|ton\s+kho|het\s+hang|huy|tra\s+hang|vang|nghi|tre|muon|loi|sai\s+lech|phat|chenh\s+lech)\b",
                qn,
            )
        )
        if not allows_legit_zero:
            has_named_ent = any(
                not re.search(r"(?:trang_thai|status|tinh_trang|ket_qua)", c.lower())
                for _, c, _ in (entity_matches or ())
            )
            has_specific_cue = bool(
                re.search(r"\b(?:khach\s+ten|cua\s+don|ma\s+don|mon\s+.*cam|the\s+.*ban|phong\s+\d+|lop\s+[0-9a-z]+)\b", qn)
            )
            if has_named_ent or (has_specific_cue and ("and" in where_part or sql_low.startswith("-- [python_sandbox]"))):
                return (
                    False,
                    "CẢNH BÁO KẾT QUẢ = 0 ĐÁNG NGỜ TRÊN ĐỐI TƯỢNG CỤ THỂ: Truy vấn trả về `0` khi hỏi giao dịch/số tiền của khách/đơn/mặt hàng cụ thể. "
                    "Kiểm tra lại xem đã `JOIN` đúng bảng danh mục/khách hàng chưa, có lọc nhầm cột ngày hay viết sai chuỗi tiếng Việt không (hãy dùng `NORM_VN(...) LIKE ...`)!",
                    False,
                )

    return True, "", False

