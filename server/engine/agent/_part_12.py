from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def verify_sql_semantics(
    sql: str,
    sql_res: SQLExecutionResult,
    question: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
    entity_matches: Optional[Sequence[Tuple[str, str, str]]] = None,
) -> Tuple[bool, str, bool]:
    """
    Validate structural/semantic alignment between Vietnamese question & generated SQL.
    Returns ``(is_valid, feedback_msg, fatal_if_unresolved)``.
    """
    qn = normalize_vn_question(question)
    sql_low = re.sub(r"\s+", " ", sql or "").strip().lower()
    where_part = sql_low.split("where", 1)[1] if "where" in sql_low else ""

    oos_reason = check_out_of_scope_or_irrelevant(question, knowledge)
    if oos_reason:
        return (False, oos_reason, True)

    cap_gap = _check_schema_capability_gap(question, knowledge)
    if cap_gap:
        return (False, cap_gap, True)

    if (sql or "").lstrip().startswith("-- [PYTHON_SANDBOX]"):
        if getattr(analysis, "extreme_comparison", None) is not None and (len(sql_res.columns) < 2 or sql_res.row_count < 2):
            return (
                False,
                "LỖI KẾT QUẢ PYTHON SANDBOX: Câu hỏi cực trị yêu cầu trả bảng/danh sách gồm cả nhóm Cao nhất và Thấp nhất (>= 2 dòng, >= 2 cột).",
                True,
            )
        return verify_result_sanity_bounds(
            sql, sql_res, question, knowledge, analysis, entity_matches=entity_matches or ()
        )

    # 1. Spurious debt/payment column filter when question does NOT ask about debt/payment
    if not _Q_DEBT_INTENT_RE.search(qn):
        if _DEBT_COL_SQL_RE.search(where_part) or re.search(
            r"\b(?:da_tra|chua_tra|con_no|khach_da_tra|da_thu)\s*(?:=|!=|<>|>|<)\s*(?:0|tong)",
            sql_low,
        ):
            return (
                False,
                "LỖI NGHIỆP VỤ: Câu hỏi hỏi doanh thu/số đơn/thông tin bán hàng, KHÔNG hỏi công nợ hay thanh toán. Xóa bỏ điều kiện thừa trên `da_tra`, `chua_tra`, `con_no`!",
                True,
            )

    # 2. Exact period vs cumulative '<=' drift on strict bounded date windows
    if (
        analysis.bounded_period is not None
        and analysis.bounded_period[0] != "0001-01-01"
        and not _Q_POINT_IN_TIME_RE.search(qn)
    ):
        b_start, b_end = analysis.bounded_period
        exact_op = f"= '{b_start}'" if b_start == b_end else f"BETWEEN '{b_start}' AND '{b_end}'"
        has_exact_or_range = bool(
            re.search(r"(?:ngay|thoi_gian|date)\w*\s*(?:=|between\b|like\b|>=)", where_part)
            or "strftime(" in where_part
        )
        has_only_upper = bool(re.search(r"(?:ngay|thoi_gian|date)\w*\s*<=?\s*'20\d{2}-\d{2}-\d{2}'", where_part))
        if has_only_upper and not has_exact_or_range:
            return (
                False,
                f"LỖI THỜI GIAN: Câu hỏi hỏi phát sinh trong khoảng `{b_start}`..`{b_end}` (KHÔNG phải lũy kế từ đầu). Phải dùng điều kiện ngày `{exact_op}`, KHÔNG dùng `<=` một mình!",
                True,
            )
        # Also catch wrong literal date on exact single-day queries (e.g. yesterday='2026-10-04' vs today='2026-10-05')
        if b_start == b_end:
            m_wrong_day = re.search(
                r"\b[a-z0-9_.]*(?:ngay|date|thoi_gian)[a-z0-9_]*\s*=\s*'(20\d{2}-\d{2}-\d{2})'",
                where_part,
            )
            if m_wrong_day and m_wrong_day.group(1) != b_start:
                return (
                    False,
                    f"LỖI MỐC NGÀY: Câu hỏi hỏi riêng ngày `{b_start}` (không phải `{m_wrong_day.group(1)}`)! Phải sửa thành điều kiện ngày `= '{b_start}'`!",
                    True,
                )

    # 2b. Spurious single-day equality filter on open-ended all-time questions
    if (
        not analysis.temporal_windows
        and analysis.bounded_period is None
        and not re.search(r"\b(?:hom nay|hnay|hom qua|hqua|ngay \d|thang \d|gan nhat|moi nhat|cuoi cung|dau tien)\b", qn)
    ):
        m_spurious_eq = re.search(
            r"\b([a-z0-9_.]*(?:ngay|date|thoi_gian)[a-z0-9_]*)\s*=\s*'(20\d{2}-\d{2}-\d{2})'",
            where_part,
        )
        if m_spurious_eq:
            return (
                False,
                f"LỖI LỌC NGÀY THỪA: Câu hỏi KHÔNG hỏi riêng ngày `{m_spurious_eq.group(2)}`; hãy XÓA bỏ điều kiện `{m_spurious_eq.group(0)}` để tính trên toàn bộ dữ liệu!",
                True,
            )

    # 3. Metric alignment: Order Count vs Revenue Sum & multi-line vs 1-row-per-order grain
    asks_order_cnt = bool(_Q_COUNT_ORDER_RE.search(qn)) and not _Q_REVENUE_ASK_RE.search(qn) and analysis.expected_type == "number"
    asks_revenue = bool(_Q_REVENUE_ASK_RE.search(qn)) and not _Q_COUNT_ORDER_RE.search(qn) and analysis.expected_type in ("number", "date")
    select_head = sql_low.split("from", 1)[0]
    if asks_order_cnt:
        if "count(" not in select_head:
            return (
                False,
                "LỖI CHỈ SỐ: Câu hỏi hỏi SỐ LƯỢNG ĐƠN HÀNG (phải dùng `COUNT(...)`), KHÔNG được dùng `SUM(tien_hang)` hay tính doanh thu!",
                True,
            )
        # Check line-grain: if querying a multi-line order table without DISTINCT on order_id
        for tgt in knowledge.order_status_targets:
            tlow = tgt["table"].lower()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tlow)}[`\"]?\b", sql_low):
                if tgt.get("has_repeating_orders") and tgt.get("order_id_col"):
                    oid = tgt["order_id_col"]
                    if "count(*)" in sql_low or ("distinct" not in select_head):
                        return (
                            False,
                            f"LỖI ĐẾM TRÙNG DÒNG HÀNG: Bảng `{tgt['table']}` có 1 dòng = 1 mặt hàng trong đơn, đếm số đơn BẮT BUỘC phải dùng `COUNT(DISTINCT {oid})`, không dùng `COUNT(*)`!",
                            True,
                        )
    elif asks_revenue and analysis.expected_type == "number":
        if "sum(" not in select_head and "count(" in select_head:
            return (
                False,
                "LỖI CHỈ SỐ: Câu hỏi hỏi DOANH THU (phải dùng `SUM(...)` tiền hàng/thành tiền), không dùng `COUNT(*)`!",
                True,
            )

    # 3b. Paid-amount alignment ('đã thanh toán' / 'đã trả') vs invoiced total
    if (
        re.search(r"\b(?:da\s+thanh\s+toan|da\s+tra|da\s+thu)\b", qn)
        and not re.search(r"\b(?:chua|con thieu|con no|no)\b", qn)
    ):
        paid_cols: List[str] = []
        for tbl_prof in knowledge.workspace.tables.values():
            tlow = tbl_prof.table_name.lower()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tlow)}[`\"]?\b", sql_low):
                for col_obj in tbl_prof.columns:
                    cname = getattr(col_obj, "sql_name", str(col_obj))
                    if re.search(r"(?:da_thanh_toan|da_tra|da_thu|so_tien_thu)", cname.lower()):
                        paid_cols.append(cname)
        if paid_cols and not any(pc.lower() in select_head for pc in paid_cols):
            return (
                False,
                f"LỖI CHỈ SỐ THANH TOÁN: Câu hỏi hỏi số tiền ĐÃ THANH TOÁN / ĐÃ THU; phải dùng cột `{paid_cols[0]}`, KHÔNG dùng cột tổng tiền hóa đơn!",
                True,
            )

    # 3c. Order-grain Average Guard (AOV / doanh thu trung bình trên một đơn trên bảng chi tiết nhiều dòng/đơn)
    asks_avg_per_order = bool(
        re.search(
            r"\b(?:trung\s+binh|binh\s+quan)\b.*?\b(?:tren\s+mot\s+|tren\s+1\s+|moi\s+|1\s+|/\s*)?(?:don(?:\s+hang)?|hoa\s+don|bill|phieu)\b"
            r"|\b(?:gia\s+tri\s+don\s+(?:hang\s+)?trung\s+binh|aov)\b",
            qn,
        )
        and not re.search(r"\b(?:so\s+dong|mat\s+hang\s+moi\s+don)\b", qn)
    )
    if asks_avg_per_order and analysis.expected_type == "number":
        grains = getattr(knowledge, "table_grains", None) or {
            t["table"]: t for t in (getattr(knowledge, "order_status_targets", None) or [])
        }
        queried_grains: List[Tuple[str, Dict[str, Any]]] = [
            (tname, g)
            for tname, g in grains.items()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tname.lower())}[`\"]?\b", sql_low)
        ]
        all_order_ids = [
            str(g["order_id_col"]).lower()
            for _, g in queried_grains
            if g.get("order_id_col")
        ]
        repeating_tbls = [
            (tname, str(g["order_id_col"]))
            for tname, g in queried_grains
            if g.get("has_repeating_orders") and g.get("order_id_col")
        ]
        if repeating_tbls:
            has_distinct_order_cnt = bool(
                re.search(r"\bcount\s*\(\s*distinct\s+([^)]+)\)", select_head)
                and any(oid in select_head for oid in all_order_ids)
            )
            has_pregrouped_order_cte = bool(
                re.search(r"\bgroup\s+by\b", sql_low)
                and any(re.search(rf"\bgroup\s+by\b[^;)]*\b[a-z0-9_.]*{re.escape(oid)}\b", sql_low) for oid in all_order_ids)
                and ("with " in sql_low or sql_low.count("select ") >= 2)
            )
            if not has_distinct_order_cnt and not has_pregrouped_order_cte:
                rep_tbl, rep_oid = repeating_tbls[0]
                return (
                    False,
                    f"LỖI ĐƠN VỊ TRUNG BÌNH TRÊN ĐƠN (`{rep_tbl}` có nhiều dòng hàng cho cùng 1 `{rep_oid}`): "
                    f"Không được chia cho `COUNT(*)` hay dùng `AVG(...)` trực tiếp trên dòng hàng (sẽ ra trung bình mỗi dòng thay vì mỗi đơn)! "
                    f"Phải chia tổng tiền cho SỐ ĐƠN DUY NHẤT: `ROUND_HALF_UP(SUM(<cột_tiền>) * 1.0 / NULLIF(COUNT(DISTINCT {rep_oid}), 0), 0)`.",
                    True,
                )

    # 4. Daily/monthly aggregate peak ('ngày nào cao nhất', 'tháng nào...') missing GROUP BY
    if (
        analysis.expected_type == "date"
        and "order by" in sql_low
        and "group by" not in sql_low
        and re.search(r"\b(?:doanh thu|ban duoc|tong|so don|nhieu tien|nhieu nhat|cao nhat|thap nhat|it nhat|ban dat|ban chay)\b", qn)
    ):
        return (
            False,
            "LỖI THIẾU GROUP BY: Tìm ngày/tháng có tổng cao nhất/thấp nhất BẮT BUỘC phải `GROUP BY <cột_ngày>` (hoặc `strftime('%Y-%m', <cột_ngày>)`) rồi `ORDER BY SUM(<cột_tiền_hàng>) DESC LIMIT 1`, KHÔNG `ORDER BY tongtien DESC` trên 1 đơn lẻ!",
            True,
        )

    # 4b. Entity-ranking / above-below-average entity queries ('khách hàng nào nợ nhiều nhất', 'những tên thuốc nào có doanh thu vượt trên mức trung bình', 'cao thứ 3') missing GROUP BY
    ord_rank = extract_ordinal_rank(question)
    avg_ent_cmp = extract_benchmark_average_entity_intent(question)
    _is_entity_lookup_or_list_q = bool(
        (
            analysis.expected_type in ("string", "list", "table")
            or ord_rank is not None
            or avg_ent_cmp is not None
            or _ENTITY_WHICH_LOOKUP_RE.search(qn)
            or re.search(r"\b(?:top\s*\d+|danh\s+sach|liet\s+ke|nhung|cac)\b", qn)
        )
        and re.search(
            r"\b(?:khach\s+hang|khach|ai\s+|san\s+pham|mat\s+hang|mon|thuoc|vat\s+lieu|nha\s+cung\s+cap|ncc|nhom|kenh|danh\s+muc)\b",
            qn,
        )
        and re.search(
            r"\b(?:tong|doanh\s+thu|doanh\s+so|thanh\s+tien|so\s+luong|tien\s+nhap|cong\s+no|con\s+no|no\b|chi\s+tieu|nhieu\s+nhat|cao\s+nhat|lon\s+nhat|thap\s+nhat|it\s+nhat|ban\s+chay|cao\s+thu|thap\s+thu|nhieu\s+thu|it\s+thu|lon\s+thu|dung\s+thu|xep\s+thu|trung\s+binh|vuot|tren\s+muc|duoi\s+muc)\b",
            qn,
        )
        and not re.search(
            r"\b(?:don\s+hang\s+nao|hoa\s+don\s+nao|ma\s+don\s+nao|phieu\s+nao|ma\s+hd\s+nao|co\s+bao\s+nhieu|may\s+(?:don|hoa\s+don|khach|mon|thuoc|san\s+pham|loai)|tong\s+doanh\s+thu\s+.*la\s+bao\s+nhieu|don\s+gia|gia\s+ban\s+niem\s+yet|hoat\s+chat|ke\s+don)\b",
            qn,
        )
    )
    if (
        _is_entity_lookup_or_list_q
        and "group by" not in sql_low
        and ("order by" in sql_low or avg_ent_cmp is not None or "avg(" in sql_low or "having" in sql_low)
    ):
        if avg_ent_cmp is not None:
            avg_spec = build_benchmark_average_entity_sql_spec(question, knowledge, analysis)
            sample_hint = f"\nDùng chính xác CTE SQLite mẫu:\n{avg_spec['suggested_sql']}" if avg_spec else ""
            return (
                False,
                f"LỖI THIẾU GROUP BY & CỘT CHỈ SỐ: Một đối tượng (thuốc/món/sản phẩm/vật liệu/khách hàng) có thể xuất hiện ở NHIỀU hóa đơn! Phải `GROUP BY` theo đối tượng trong CTE để tính tổng chỉ số trước khi so sánh với `AVG(...)`, đồng thời chọn CẢ cột tên đối tượng VÀ cột chỉ số tổng hợp trong `SELECT`!{sample_hint}",
                True,
            )
        return (
            False,
            "LỖI THIẾU GROUP BY: Một đối tượng (khách hàng/sản phẩm/thuốc/món/kênh) có thể xuất hiện ở NHIỀU đơn hàng! Tìm tổng cao nhất/nhiều nhất/đứng thứ N BẮT BUỘC phải `GROUP BY` theo đối tượng và dùng `SUM(...)` (hoặc `COUNT(...)`), KHÔNG `ORDER BY` trên 1 dòng đơn lẻ!",
            True,
        )

    # 4c. Grouped ranking/trend missing aggregate function (SUM/COUNT/AVG) in SELECT and ORDER BY
    if (
        "group by" in sql_low
        and re.search(r"\b(?:tong|doanh thu|thanh tien|so luong|ban chay|chi tieu|cong no|xu huong|dien bien|theo tung ngay|theo tung thang)\b", qn)
        and not re.search(r"\b(?:sum|count|avg|min|max|total)\s*\(", sql_low)
    ):
        return (
            False,
            "LỖI THIẾU HÀM TỔNG HỢP (SUM/COUNT): Khi `GROUP BY` theo sản phẩm/khách hàng/nhóm/ngày để xếp hạng hoặc vẽ xu hướng doanh thu hay số lượng, BẮT BUỘC phải dùng `SUM(<cột_tiền>)` hoặc `COUNT(*)` trong `SELECT` (và `ORDER BY` nếu xếp hạng), KHÔNG chỉ `SELECT` mỗi cột nhóm/ngày!",
            True,
        )

    # 4c-ii. Misused source_sheet column as ISO date filter
    if re.search(r"source_sheet\s*(?:between|=|>=|<=|>|<|like)\s*'(?:19|20)\d{2}-\d{2}", sql_low):
        return (
            False,
            "LỖI DÙNG SAI CỘT NGÀY: `source_sheet` chỉ là tên sheet nguồn, KHÔNG phải cột ngày ISO! Hãy lọc trên cột ngày thực tế (VD: `substr(ngay, 1, 10) BETWEEN ...`).",
            True,
        )

    # 4d. Multi-period history anti-collapse guard ('lịch sử ... qua các kỳ/tháng')
    if (
        re.search(r"\b(?:lich\s+su|dien\s+bien|chi\s+tiet|liet\s+ke)\b.*\b(?:qua\s+cac\s+(?:ky|thang|nam)|tung\s+(?:ky|thang))\b", qn)
        and (sql_res.row_count == 1 or len(sql_res.rows or ()) == 1)
        and re.search(r"\b(?:sum|avg|total)\s*\(", select_head)
    ):
        multi_sheet_tbls = [
            tp.table_name
            for tp in knowledge.workspace.tables.values()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tp.table_name.lower())}[`\"]?\b", sql_low)
            and any(
                getattr(c, "sql_name", "").lower() == "source_sheet" and getattr(c, "distinct_count", 0) >= 2
                for c in tp.columns
            )
        ]
        if multi_sheet_tbls and "source_sheet" not in sql_low:
            return (
                False,
                f"LỖI GỘP MẤT KỲ LỊCH SỬ: Bảng `{multi_sheet_tbls[0]}` có cột `source_sheet` lưu từng kỳ/tháng nhưng SQL đang `SUM/AVG` gộp toàn bộ thành 1 dòng duy nhất! "
                "Hãy `SELECT` chi tiết kèm cột `source_sheet` (KHÔNG `SUM` gộp mất kỳ và KHÔNG JOIN nhân đôi với bảng danh mục nếu không cần).",
                True,
            )

    bounds_ok, bounds_msg, bounds_fatal = verify_result_sanity_bounds(
        sql, sql_res, question, knowledge, analysis, entity_matches=entity_matches or ()
    )
    if not bounds_ok and bounds_fatal:
        return (False, bounds_msg, True)

    # 5. Missing status exclusion when querying main sales/order table
    if not _Q_ALLOW_ALL_STATUS_RE.search(qn):
        for tgt in knowledge.order_status_targets:
            tlow = tgt["table"].lower()
            vfilt = tgt.get("valid_filter") or ""
            scol = (tgt.get("status_col") or "").lower()
            if vfilt and scol and re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tlow)}[`\"]?\b", sql_low):
                if scol not in sql_low:
                    return (
                        False,
                        f"LỖI THIẾU LỌC TRẠNG THÁI: Bảng `{tgt['table']}` có cột trạng thái `{tgt['status_col']}`; doanh thu/số đơn hợp lệ phải loại đơn huỷ & trả hàng bằng `{vfilt}`!",
                        False,
                    )

    # 5b. Contradictory NOT IN on cancel/return queries & multi-line cancel rate missing COUNT(DISTINCT)
    if re.search(r"\b(?:huy|ti\s+le\s+.*huy|ty\s+le\s+.*huy|don\s+huy|bi\s+huy|tra\s+hang|doi\s+tra|hoan\s+tra)\b", qn):
        for m_ni in re.finditer(r"\b[a-z0-9_.]*(?:status|trang_?thai|tinh_?trang|ket_?qua)\s+not\s+in\s*\(([^)]+)\)", where_part):
            if re.search(r"huy|cancel|tra\s*hang|hoan\s*tra|doi\s*tra", norm_vn(m_ni.group(1))):
                return (
                    False,
                    "LỖI MÂU THUẪN LOGIC WHERE: Câu hỏi đang đếm/tính tỷ lệ ĐƠN HUỶ hoặc TRẢ HÀNG, "
                    "nhưng `WHERE` lại lọc `NOT IN (...)` loại bỏ chính đơn huỷ/trả hàng! "
                    "Hãy XÓA bỏ điều kiện `status NOT IN (...)` khỏi `WHERE`, dùng `COUNT(DISTINCT CASE WHEN <cột_trạng_thái> IN (...) THEN <mã_đơn> END) * 100.0 / NULLIF(COUNT(DISTINCT <mã_đơn>), 0)`.",
                    True,
                )
        for tgt in knowledge.order_status_targets:
            tlow = tgt["table"].lower()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tlow)}[`\"]?\b", sql_low):
                if tgt.get("has_repeating_orders") and tgt.get("order_id_col"):
                    oid = tgt["order_id_col"]
                    if re.search(r"\bsum\s*\(\s*case\s+when", select_head) and "distinct" not in select_head:
                        cvals = tgt.get("cancelled_values") or ["hủy", "Đã hủy đơn"]
                        return (
                            False,
                            f"LỖI ĐẾM TRÙNG DÒNG KHI TÍNH TỶ LỆ HUỶ: Bảng `{tgt['table']}` có nhiều dòng/đơn (`{oid}`); "
                            f"phải dùng `ROUND_HALF_UP(COUNT(DISTINCT CASE WHEN {tgt['status_col']} IN ({', '.join(repr(v) for v in cvals)}) THEN {oid} END) * 100.0 / NULLIF(COUNT(DISTINCT {oid}), 0), 2)` "
                            f"thay vì `SUM(CASE WHEN ...)` trên từng dòng!",
                            True,
                        )

    # 6. Spurious unrequested NOT IN (...) on unit/non-status columns (e.g. don_vi_tinh NOT IN ('gói', ...))
    for m_notin in re.finditer(r"\b([a-z0-9_]+)\s+not\s+in\s*\(([^)]+)\)", where_part):
        col_n, vals_n = m_notin.group(1), m_notin.group(2)
        if not re.search(r"(?:trang_thai|ket_qua|status|tinh_trang|thanh_toan|kenh|nguon|pttt|loai_don)", col_n):
            n_items = vals_n.count(",") + 1
            if re.search(r"(?:don_vi|dvt|unit)", col_n) or (n_items >= 4 and not re.search(r"\b(?:ngoai tru|khong tinh|tru|bo qua)\b", qn)):
                return (
                    False,
                    f"LỖI NGHIỆP VỤ: Câu hỏi KHÔNG yêu cầu loại trừ theo cột `{col_n}`. Xóa bỏ điều kiện `{col_n} NOT IN (...)` thừa!",
                    True,
                )

    return _verify_sql_semantics_tail(**locals())

