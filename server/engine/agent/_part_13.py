from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def _verify_sql_semantics_tail(
    *, _is_entity_lookup_or_list_q=False, analysis=None, asks_order_cnt=False,
    avg_ent_cmp=None, avg_spec=None, c=None, entity_matches=None, knowledge=None,
    ord_rank=None, qn='', question='', sample_hint='', select_head='', sql='',
    sql_low='', sql_res=None, tp=None, v=None, where_part='', **_extra,
) -> Tuple[bool, str, bool]:
    # 6b. Dropped grounded non-status entity filter explicitly named in question
    if entity_matches:
        q_raw_norm = norm_vn(question)
        _, q_single_norm = strip_structural_query_compounds(normalize_nfc(question).lower(), q_raw_norm)
        sql_norm = norm_vn(sql)
        queried_tbls_low = {
            tp.table_name.lower()
            for tp in knowledge.workspace.tables.values()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tp.table_name.lower())}[`\"]?\b", sql_low)
        }
        reachable_tbls_low = set(queried_tbls_low)
        for edge in getattr(knowledge, "join_graph", None) or ():
            edge_clean = edge.split(" (", 1)[0]
            if " = " in edge_clean:
                lhs, rhs = edge_clean.split(" = ", 1)
                t_a = lhs.strip().split(".", 1)[0].lower()
                t_b = rhs.strip().split(".", 1)[0].lower()
                if t_a in queried_tbls_low:
                    reachable_tbls_low.add(t_b)
                if t_b in queried_tbls_low:
                    reachable_tbls_low.add(t_a)
        for q_tl in list(queried_tbls_low):
            q_tp = next((tp for tp in knowledge.workspace.tables.values() if tp.table_name.lower() == q_tl), None)
            if q_tp is not None:
                for o_tp in knowledge.workspace.tables.values():
                    if o_tp.table_name.lower() not in reachable_tbls_low and _resolve_fact_dim_join(
                        q_tp, o_tp, getattr(knowledge, "join_graph", None) or ()
                    ):
                        reachable_tbls_low.add(o_tp.table_name.lower())

        satisfied_vals = {
            norm_vn(ev)
            for et, ec, ev in entity_matches
            if norm_vn(ev) in sql_norm
            or (et.lower() in queried_tbls_low and ec.lower() in where_part)
        }

        for ent_tbl, ent_col, ent_val in entity_matches:
            if re.search(r"(?:trang_thai|status|tinh_trang|ket_qua)", ent_col.lower()):
                continue
            val_norm = norm_vn(ent_val)
            if len(val_norm) < 3 or val_norm in satisfied_vals:
                continue
            is_single_word_val = len(re.findall(r"[a-z0-9]+", val_norm)) <= 1
            check_q_norm = q_single_norm if is_single_word_val else q_raw_norm
            if re.search(rf"(?<![a-z0-9]){re.escape(val_norm)}(?![a-z0-9])", check_q_norm):
                if val_norm not in sql_norm and ent_col.lower() not in sql_low:
                    ent_tl = ent_tbl.lower()
                    if ent_tl not in reachable_tbls_low and queried_tbls_low:
                        # Unjoinable sibling table: if the query already applies a grounded entity filter on the active table,
                        # never force an impossible cross-table JOIN to an unrelated sheet!
                        if satisfied_vals:
                            continue
                        return (
                            False,
                            f"LỖI CHỌN BẢNG / BỎ SÓT BỘ LỌC: Câu hỏi nhắc rõ đối tượng `{ent_val}` nằm ở `{ent_tbl}.{ent_col}` (không có khóa nối sang bảng đang truy vấn)! Hãy truy vấn trực tiếp bảng `{ent_tbl}` và giữ điều kiện lọc `{ent_col} = '{ent_val}'`.",
                            True,
                        )
                    return (
                        False,
                        f"LỖI BỎ SÓT BỘ LỌC: Câu hỏi nhắc rõ đối tượng `{ent_val}` (tại `{ent_tbl}.{ent_col}`), nhưng SQL chưa lọc theo đối tượng này! Hãy `JOIN {ent_tbl}` (nếu ở bảng khác) và giữ điều kiện lọc `{ent_col} = '{ent_val}'`.",
                        True,
                    )

    # 7. Suspicious 0 count when extra unrequested filters or <= remain
    if sql_res.row_count == 1 and len(sql_res.columns) == 1 and sql_res.rows[0][0] == 0 and asks_order_cnt:
        if "and" in where_part:
            return (
                False,
                "CẢNH BÁO KẾT QUẢ = 0: Truy vấn đếm đơn trả về 0; kiểm tra lại filter ngày (`=` hay `BETWEEN`) và các giá trị trạng thái thực tế trong bảng!",
                False,
            )

    # 8. Prevent double-multiplying quantity by an already-extended line/order total (so_luong * thanh_tien)
    _qty_tok = r"(?:so_luong|sl|qty|quantity|so_hop|boxes)"
    _line_total_tok = r"(?:thanh_tien|tong_tien|doanh_thu|tong_doanh_thu|subtotal|line_total)"
    if re.search(
        rf"(?:\b[a-z0-9_.]*{_qty_tok}\b\s*\*\s*[a-z0-9_.]*{_line_total_tok}\b|\b[a-z0-9_.]*{_line_total_tok}\b\s*\*\s*[a-z0-9_.]*{_qty_tok}\b)",
        select_head,
    ):
        return (
            False,
            "LỖI NHÂN TRÙNG CHỈ SỐ: Cột `thanh_tien` / `tong_tien` ĐÃ là tổng tiền sau nhân số lượng; TUYỆT ĐỐI KHÔNG nhân thêm `so_luong * thanh_tien`! Hãy tính riêng `SUM(thanh_tien)` và `SUM(so_luong)`.",
            True,
        )

    # 9. Respect explicit table name mentioned as 'bảng <table>'
    for m_tbl in re.finditer(r"\bbang\s+[`'\"]?([a-z0-9_]+)[`'\"]?\b", qn):
        req_t = m_tbl.group(1)
        matched_t = next(
            (tp.table_name for tp in knowledge.workspace.tables.values() if tp.table_name.lower() == req_t),
            None,
        )
        if matched_t and not re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(req_t)}[`\"]?\b", sql_low):
            return (
                False,
                f"LỖI CHỌN BẢNG: Câu hỏi yêu cầu thống kê trực tiếp bảng `{matched_t}`, nhưng SQL chưa đọc từ `{matched_t}`. Hãy truy vấn bảng `{matched_t}`!",
                True,
            )

    # 9b. Delivery trip / shipment batch questions must use delivery schedule table & distinguish multi-batch per order
    if re.search(r"\b(?:dot\s+(?:hang|giao)|cho\s+giao\s+bao\s+nhieu\s+dot|lan\s+giao|chuyen\s+giao|xe\s+cho)\b", qn):
        deliv_tbl = next(
            (
                tp for tp in knowledge.workspace.tables.values()
                if tp.row_count > 0 and re.search(r"(?:phieu_?giao_?hang|so_?giao_?hang|giao_?hang|nhat_?trinh_?xe)", tp.table_name, re.I)
            ),
            None,
        )
        if deliv_tbl is not None:
            dcols = [getattr(c, "sql_name", str(c)) for c in deliv_tbl.columns]
            batch_col = next((c for c in dcols if re.match(r"^(?:lan_giao|dot_giao|dot)$", c, re.I)), None)
            order_kcol = next((c for c in dcols if re.match(r"^(?:ma_don_hang|ma_don|so_hd)$", c, re.I)), None)
            batch_hint = (
                f"dùng `COUNT(DISTINCT {order_kcol} || '|' || {batch_col})`"
                if (order_kcol and batch_col)
                else f"đếm theo cột khóa trong `{deliv_tbl.table_name}`"
            )
            if not re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(deliv_tbl.table_name.lower())}[`\"]?\b", sql_low):
                return (
                    False,
                    f"LỖI CHỌN BẢNG GIAO HÀNG: DB có bảng giao hàng chuyên biệt `{deliv_tbl.table_name}` ({', '.join(dcols[:10])}). "
                    f"Câu hỏi đếm số đợt giao/chuyến giao BẮT BUỘC phải truy vấn bảng `{deliv_tbl.table_name}` ({batch_hint}), KHÔNG đếm từ sổ bán hàng!",
                    True,
                )
            if order_kcol and batch_col and batch_col.lower() not in select_head:
                return (
                    False,
                    f"LỖI ĐẾM THIẾU ĐỢT GIAO (`{batch_col}`): Bảng `{deliv_tbl.table_name}` có nhiều dòng hàng trong cùng 1 đợt và 1 đơn có thể giao nhiều lần (`{batch_col}`)! "
                    f"Hãy đếm số đợt bằng `COUNT(DISTINCT {order_kcol} || '|' || {batch_col})` thay vì chỉ `COUNT(DISTINCT {order_kcol})` hay `COUNT(*)`!",
                    True,
                )

    # 10. Respect explicit grouping dimension mentioned in question when matching column exists (e.g. 'nhóm món' -> nhom_mon)
    dim_req = _match_requested_dimension_col(qn, knowledge)
    if dim_req:
        q_phrase, t_hit, c_hit = dim_req
        if not re.search(rf"\b{re.escape(c_hit.lower())}\b", sql_low):
            return (
                False,
                f"LỖI NHÓM PHÂN TÍCH: Câu hỏi yêu cầu phân theo `{q_phrase}` — cột `{c_hit}` nằm ở bảng `{t_hit}`! Hãy `JOIN {t_hit}` (nếu ở bảng khác) và dùng `{c_hit}` thay vì tên mặt hàng chi tiết!",
                True,
            )

    # 11. Quantity column guard: avoid COUNT(*) substituting for SUM(so_luong) when asking 'tổng số lượng' / item quantities
    asks_qty_sum = bool(
        re.search(
            r"\b(?:tong\s+so\s+luong|so\s+luong\s+(?:ban|xuat|nhap|ton|theo|cua|cao\s+nhat|trung\s+binh|vuot|chenh\s+lech)|so\s+luong\s+va\s+(?:thanh\s+tien|doanh\s+thu)|(?:thanh\s+tien|doanh\s+thu)\s+va\s+so\s+luong)\b",
            qn,
        )
        and not re.search(
            r"\bso\s+luong\s+(?:don|hoa\s+don|giao\s+dich|ban\s+ghi|dong|khach|nhan\s+vien|san\s+pham|mon)\b",
            qn,
        )
    )
    if asks_qty_sum:
        queried_qty_cols = [
            getattr(c, "sql_name", str(c))
            for tp in knowledge.workspace.tables.values()
            if re.search(rf"\b(?:from|join)\s+[`\"]?{re.escape(tp.table_name.lower())}[`\"]?\b", sql_low)
            for c in tp.columns
            if re.search(r"^(?:so_?luong|sl|qty|quantity|so_?hop|boxes)$", getattr(c, "sql_name", str(c)).lower())
        ]
        if queried_qty_cols:
            has_qty_agg = any(
                re.search(rf"\b(?:sum|avg|max|min)\s*\([^)]*\b{re.escape(qc.lower())}\b", select_head)
                for qc in queried_qty_cols
            )
            if not has_qty_agg:
                return (
                    False,
                    f"LỖI CHỈ SỐ SỐ LƯỢNG: Bảng có cột `{queried_qty_cols[0]}` — không dùng `COUNT(*)` hay bỏ sót số lượng; hãy dùng `SUM({queried_qty_cols[0]})` (hoặc `AVG({queried_qty_cols[0]})` nếu hỏi trung bình)!",
                    True,
                )

    # 12. Grouped percentage denominator guard: reject '/ SUM(...)' without OVER () or scalar subquery '(SELECT SUM'
    if (
        "group by" in sql_low
        and "over" not in sql_low
        and not re.search(r"\(\s*select\s+.*?\bsum\s*\(", sql_low)
        and re.search(r"/\s*(?:nullif\s*\(\s*)?(?:cast\s*\(\s*)?sum\s*\(", select_head)
        and re.search(r"\b(?:ty\s+le|ti\s+le|ty\s+trong|dong\s+gop|phan\s+tram|%|share|percent)\b", qn)
    ):
        m_plain_num = re.search(r"\bsum\s*\(\s*(?:[a-z0-9_]+\.)?([a-z0-9_]+)\s*\)", select_head)
        hint_expr = f"SUM(SUM({m_plain_num.group(1)})) OVER ()" if m_plain_num else "SUM(SUM(...)) OVER ()"
        return (
            False,
            f"LỖI MẪU SỐ TỶ LỆ (%): Khi có `GROUP BY`, chia trực tiếp cho `SUM(...)` sẽ chia cho chính nhóm đó thay vì tổng toàn bộ! Phải chia cho tổng toàn cục của CÙNG CHỈ SỐ TỬ SỐ qua `{hint_expr}` hoặc `(SELECT SUM(...) FROM ...)` (cùng điều kiện lọc).",
            True,
        )

    # 12b. Mismatched numerator/denominator metric in share-of-total (%) window or scalar subquery
    if (
        re.search(r"\b(?:ty\s+le|ti\s+le|ty\s+trong|dong\s+gop|phan\s+tram|%|share|percent)\b", qn)
        and not re.search(r"\b(?:ty\s+suat|chuyen\s+doi|bien\s+loi\s+nhuan|margin|conversion|per\b|tren\s+moi|moi\s+(?:don|mon|san\s+pham|khach))\b", qn)
    ):
        m_share_cols = re.search(
            r"\bsum\s*\(\s*(?:[a-z0-9_]+\.)?([a-z0-9_]+)\s*\)"
            r"(?:\s*(?:,\s*0|as\s+(?:real|float|numeric|double))?\s*\))*"
            r"(?:\s*\*\s*100(?:\.0)?)?\s*/\s*(?:nullif\s*\(\s*)?(?:cast\s*\(\s*)?"
            r"(?:sum\s*\(\s*sum\s*\(\s*(?:[a-z0-9_]+\.)?([a-z0-9_]+)\s*\)\s*\)\s*over"
            r"|\(\s*select\s+sum\s*\(\s*(?:[a-z0-9_]+\.)?([a-z0-9_]+)\s*\))",
            select_head,
        )
        if m_share_cols:
            num_col = m_share_cols.group(1)
            den_col = m_share_cols.group(2) or m_share_cols.group(3)
            if den_col and num_col != den_col:
                return (
                    False,
                    f"LỖI CỘT TỬ SỐ & MẪU SỐ (%): Tỷ trọng phần trăm (%) phải chia CÙNG MỘT CHỈ SỐ — tử số đang tính `{num_col}` nhưng mẫu số lại chia cho `{den_col}`! Hãy sửa mẫu số dùng `SUM(SUM({num_col})) OVER ()` (hoặc `(SELECT SUM({num_col}) FROM ...)`) thay vì `{den_col}`.",
                    True,
                )

    # 12c. Multi-row negative metric & NULL group-key guards on signed cashflow tables
    if sql_res.ok and (sql_res.row_count >= 1 or len(sql_res.rows or ()) >= 1):
        if not _allows_negative_net_result(qn) and re.search(
            r"\b(?:doanh\s+thu|so\s+tien|tong\s+tien|chi\s+tieu|tien\s+chi|khoan\s+chi|phi|gia\s+tri|cao\s+nhat|lon\s+nhat|nhieu\s+nhat|top\s*\d+|ty\s+trong|ty\s+le\s+dong\s+gop)\b",
            qn,
        ):
            m_idx = (len(sql_res.columns) - 1) if len(sql_res.columns) >= 2 else (0 if analysis.expected_type in ("number", "list") else None)
            if m_idx is not None:
                nums = [v for r in sql_res.rows if len(r) > m_idx and (v := _coerce_float(r[m_idx])) is not None]
                nonzero = [v for v in nums if abs(v) > 1e-9]
                is_neg_ranking = bool(
                    nonzero
                    and (
                        all(v < -1e-6 for v in nonzero)
                        or (re.search(r"\b(?:cao\s+nhat|lon\s+nhat|nhieu\s+nhat|top\s*\d+)\b", qn) and nums[0] < -1e-6)
                    )
                )
                if is_neg_ranking:
                    return (
                        False,
                        "LỖI DẤU ÂM & ĐẢO NGƯỢC XẾP HẠNG: Cột tiền lưu khoản chi/khấu trừ dạng số âm (`< 0`) khiến tổng tiền âm và `ORDER BY ... DESC` bị ngược! "
                        "Hãy lọc đúng chiều (VD: `WHERE so_tien < 0` cho khoản chi, kèm `<cột_nhóm> IS NOT NULL`), dùng `ROUND_HALF_UP(SUM(ABS(<cột_tiền>)), 0)` và `ORDER BY SUM(ABS(<cột_tiền>)) DESC`.",
                        True,
                    )

        if (
            "group by" in sql_low
            and len(sql_res.columns) >= 2
            and re.search(r"\b(?:top\s*\d+|cao\s+nhat|lon\s+nhat|nhieu\s+nhat|thap\s+nhat|it\s+nhat)\b", qn)
            and not re.search(r"\b(?:null|trong|chua\s+phan\s+loai|chua\s+xac\s+dinh)\b", qn)
        ):
            if any(r[0] is None or str(r[0]).strip() == "" for r in sql_res.rows):
                return (
                    False,
                    "LỖI NHÓM NULL TRONG BẢNG XẾP HẠNG: Kết quả `GROUP BY` đang lẫn dòng `NULL`/trống! Hãy thêm `WHERE <cột_nhóm> IS NOT NULL AND TRIM(CAST(<cột_nhóm> AS TEXT)) != ''`.",
                    True,
                )

    # Resolve 2-part entity + metric listing spec upfront so both Check #13 and #16 can provide exact hints
    ent_metric_spec = build_entity_and_metric_listing_sql_spec(question, knowledge, analysis, entity_matches or ())

    # 13. Missing GROUP BY guard: reject SQLite mixed unaggregated column + SUM/COUNT/AVG or entity-peak query without GROUP BY
    if "group by" not in sql_low:
        select_exprs = _split_top_level_select_exprs(select_head)
        has_agg_metric = any(
            re.search(r"\b(?:sum|count|avg|total)\s*\(", e) and not re.search(r"\bover\s*\(", e)
            for e in select_exprs
        )
        if has_agg_metric:
            has_unagg_col = False
            for e in select_exprs:
                core = re.sub(r"\s+as\s+[`\"']?[a-z0-9_]+[`\"']?\s*$", "", e, flags=re.IGNORECASE).strip()
                if not core or core.startswith("'") or re.match(r"^[+-]?\d+(?:\.\d+)?$", core):
                    continue
                if re.search(r"\b(?:sum|count|avg|min|max|total|group_concat)\s*\(", core) or re.search(r"\bover\s*\(", core):
                    continue
                if re.search(r"\b[a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)?\b", core):
                    has_unagg_col = True
                    break
            if has_unagg_col or _ENTITY_WHICH_LOOKUP_RE.search(qn):
                if ent_metric_spec is not None:
                    return (
                        False,
                        f"LỖI THIẾU GROUP BY & CỘT TÊN ĐỐI TƯỢNG: Câu hỏi yêu cầu XUẤT CẢ tên `{ent_metric_spec['dim_col']}` VÀ tổng `{ent_metric_spec['metric_alias']}`! "
                        f"Bắt buộc `SELECT` cả cột tên đối tượng và cột chỉ số tổng hợp kèm `GROUP BY`.\nDùng chính xác câu SQL mẫu:\n{ent_metric_spec['suggested_sql']}",
                        True,
                    )
                return (
                    False,
                    "LỖI THIẾU GROUP BY: Câu SQL dùng hàm tổng hợp (`SUM`/`COUNT`/`AVG`) cho câu hỏi tìm theo từng ngày/nhóm/đối tượng hoặc trộn cột phân loại mà THIẾU `GROUP BY` — khiến SQLite cộng dồn toàn bộ bảng vào 1 dòng! Phải thêm `GROUP BY <cột_nhóm>` rồi `ORDER BY ... DESC LIMIT 1`.",
                    True,
                )

    # 14. Ordinal rank guard ('cao thứ 3', 'đứng thứ 2', etc.): must return exactly 1 row using LIMIT 1 OFFSET {rank_n - 1}
    if ord_rank is not None:
        rank_n, rank_dir = ord_rank
        offset_val = rank_n - 1
        has_wrong_limit = bool(
            re.search(rf"\blimit\s+{rank_n}\b", sql_low) and f"offset {offset_val}" not in sql_low
        )
        if sql_res.row_count > 1 or has_wrong_limit:
            return (
                False,
                f"LỖI XẾP HẠNG THỨ {rank_n}: Câu hỏi tìm đối tượng đứng THỨ {rank_n} (1 đối tượng duy nhất kèm chỉ số), KHÔNG phải lấy danh sách Top {rank_n}! Phải chọn cả cột tên đối tượng và cột chỉ số `SUM(...)` trong `SELECT`, dùng `GROUP BY <cột_đối_tượng> ORDER BY ... {rank_dir} LIMIT 1 OFFSET {offset_val}`.",
                True,
            )

    # 15. Extreme comparison guard (highest + lowest list with optional diff): block 1-number scalar diff queries
    if getattr(analysis, "extreme_comparison", None) is not None:
        has_label_cell = any(
            isinstance(cell, str) and bool(cell.strip()) and _coerce_float(cell) is None
            for row in (sql_res.rows or [])[:10]
            for cell in row
        )
        missing_group_by = "group by" not in sql_low
        too_few_rows = sql_res.row_count < 2 and not ("rn_high" in sql_low and "rn_low" in sql_low)
        if len(sql_res.columns) < 2 or missing_group_by or (not has_label_cell) or too_few_rows:
            ext_spec = build_extreme_comparison_sql_spec(question, knowledge, analysis)
            sample_hint = f"\nDùng chính xác CTE SQLite mẫu:\n{ext_spec['suggested_sql']}" if ext_spec else ""
            return (
                False,
                f"LỖI THIẾU DANH SÁCH CỰC TRỊ: Câu hỏi yêu cầu IN RA cả đối tượng/nhóm CAO NHẤT và THẤP NHẤT kèm độ chênh lệch, KHÔNG được chỉ trả về 1 con số chênh lệch đơn lẻ! Phải `GROUP BY` theo đối tượng/nhóm và trả về các dòng Cao nhất + Thấp nhất kèm cột chênh lệch.{sample_hint}",
                True,
            )

    # 16. Entity + Metric guard (including 2-part entity+metric, above/below average & multi-entity lists)
    if ent_metric_spec is not None:
        outer_sel_head = _extract_outer_select_head(sql)
        outer_exprs = _split_top_level_select_exprs(outer_sel_head)
        has_too_few_cols = (len(outer_exprs) < 2 and outer_exprs != ["*"]) or (
            outer_exprs == ["*"] and len(sql_res.columns) < 2
        )
        has_text_entity_cell = any(
            isinstance(cell, str) and bool(cell.strip()) and _coerce_float(cell) is None
            for row in (sql_res.rows or [])[:10]
            for cell in row
        )
        if has_too_few_cols or "group by" not in sql_low or (sql_res.rows and not has_text_entity_cell):
            return (
                False,
                f"LỖI THIẾU CỘT TÊN ĐỐI TƯỢNG HOẶC CHỈ SỐ TỔNG HỢP: Câu hỏi yêu cầu XUẤT CẢ tên `{ent_metric_spec['dim_col']}` VÀ tổng `{ent_metric_spec['metric_alias']}`! "
                f"Bắt buộc `SELECT` cả cột tên đối tượng và cột chỉ số tổng hợp kèm `GROUP BY`, TUYỆT ĐỐI KHÔNG chỉ xuất 1 con số `SUM(...)` hay bỏ sót tên đối tượng!\n"
                f"Dùng chính xác câu SQL mẫu:\n{ent_metric_spec['suggested_sql']}",
                True,
            )

    if _is_entity_lookup_or_list_q and not analysis.is_list_unit_pair:
        outer_sel_head = _extract_outer_select_head(sql)
        outer_exprs = _split_top_level_select_exprs(outer_sel_head)
        has_single_col_select = (len(outer_exprs) < 2 and outer_exprs != ["*"]) or (
            outer_exprs == ["*"] and len(sql_res.columns) < 2
        )
        if avg_ent_cmp is not None:
            ent_vals = [str(r[0]).strip().lower() for r in (sql_res.rows or []) if r and r[0] is not None]
            has_duplicate_entities = len(ent_vals) != len(set(ent_vals))
            if has_single_col_select or "group by" not in sql_low or has_duplicate_entities:
                avg_spec = build_benchmark_average_entity_sql_spec(question, knowledge, analysis)
                sample_hint = f"\nDùng chính xác CTE SQLite mẫu:\n{avg_spec['suggested_sql']}" if avg_spec else ""
                return (
                    False,
                    f"LỖI THIẾU CỘT CHỈ SỐ HOẶC CHƯA GOM NHÓM: Khi hỏi những đối tượng (thuốc/món/sản phẩm/khách hàng/kênh...) có doanh thu/số lượng vượt trên hoặc dưới mức trung bình, BẮT BUỘC phải `GROUP BY` theo đối tượng trong CTE để tính tổng chỉ số của mỗi đối tượng trước khi so sánh với `AVG(...)`, và mệnh đề `SELECT` ngoài BẮT BUỘC phải IN KÈM CẢ cột tên đối tượng VÀ cột chỉ số tổng hợp (2 cột), TUYỆT ĐỐI KHÔNG chỉ `SELECT` 1 cột tên đối tượng!{sample_hint}",
                    True,
                )
        elif has_single_col_select and (
            analysis.expected_type in ("list", "table")
            or ord_rank is not None
            or re.search(r"\b(?:nhung|cac|danh\s+sach|liet\s+ke|top\s*\d+|in\s+ra)\b", qn)
        ):
            return (
                False,
                "LỖI THIẾU CỘT CHỈ SỐ ĐO LƯỜNG: Khi hỏi danh sách đối tượng (thuốc/món/sản phẩm/vật liệu/khách hàng/kênh...) theo doanh thu/số lượng/công nợ/tiền nhập, mệnh đề `SELECT` BẮT BUỘC phải chọn CẢ cột tên đối tượng VÀ cột giá trị chỉ số tổng hợp đi kèm (VD: `SELECT ten_thuoc, ROUND_HALF_UP(SUM(doanh_thu), 0) AS tong_doanh_thu ...`), TUYỆT ĐỐI KHÔNG chỉ trả 1 cột tên đối tượng!",
                True,
            )

    from server.engine.agent.semantic_guards import verify_extended_semantics

    ext_verdict = verify_extended_semantics(sql, sql_res, question, knowledge, analysis)
    if ext_verdict is not None:
        return ext_verdict

    return verify_result_sanity_bounds(
        sql, sql_res, question, knowledge, analysis, entity_matches=entity_matches or ()
    )

