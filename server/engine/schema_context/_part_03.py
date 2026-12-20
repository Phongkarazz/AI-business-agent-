from __future__ import annotations
from server.engine.schema_context._imports import *  # noqa: F401,F403

def _extract_join_graph(
    ws: BusinessWorkspace,
    conn: Optional[sqlite3.Connection] = None,
    max_edges: int = 16,
) -> List[str]:
    """Identify shared candidate foreign-key links (exact column match + cross-table value overlap)."""
    col_to_tables: Dict[str, List[str]] = {}
    cand_overlap_cols: List[Tuple[str, str]] = []
    for tname, tp in ws.tables.items():
        if tp.row_count <= 0:
            continue
        for cp in _active_columns(tp):
            cname = cp.sql_name
            if _JOIN_KEY_RE.match(cname):
                col_to_tables.setdefault(cname.lower(), []).append(tname)
            if (
                conn is not None
                and cp.inferred_type in ("text", "integer")
                and cp.distinct_count >= 2
                and _OVERLAP_FK_COL_RE.search(cname)
            ):
                cand_overlap_cols.append((tname, cname))

    edges: List[Tuple[int, str]] = []
    seen_pairs: Set[Tuple[str, str, str]] = set()
    seen_tbl_pairs: Set[Tuple[str, str]] = set()
    for key_low, tbls in col_to_tables.items():
        if len(tbls) < 2 or len(tbls) > 6:
            continue
        prio = 0 if key_low in {"so_bn", "phieu", "ma_hoa_don", "ma_don_hang", "ma_don", "ma_hang", "ma_khach", "ma_nv"} else 1
        for i in range(len(tbls)):
            for j in range(i + 1, len(tbls)):
                t1, t2 = tbls[i], tbls[j]
                pair_k = (min(t1, t2), max(t1, t2), key_low)
                if pair_k in seen_pairs:
                    continue
                seen_pairs.add(pair_k)
                seen_tbl_pairs.add((min(t1, t2), max(t1, t2)))
                edges.append((prio, _annotate_optional_directory_edge(conn, t1, key_low, t2, key_low)))

    # Value-overlap discovery for differently named foreign keys (e.g. ma_don_hang = ma_chung_tu, sothu.tho = danhsachtho.ten_goi)
    if conn is not None and len(cand_overlap_cols) >= 2:
        col_vals: Dict[Tuple[str, str], Set[str]] = {}
        for tname, cname in cand_overlap_cols[:60]:
            try:
                rows = conn.execute(
                    f'SELECT DISTINCT trim(CAST(v AS TEXT)) FROM ('
                    f'SELECT "{cname}" AS v FROM "{tname}" WHERE "{cname}" IS NOT NULL LIMIT 2500'
                    f') WHERE length(trim(CAST(v AS TEXT))) >= 1 LIMIT 150'
                ).fetchall()
            except sqlite3.Error:
                continue
            vals = {
                str(r[0]).strip()
                for r in rows
                if r and r[0] is not None
                and not re.match(r"^\d{4}-\d{2}-\d{2}", str(r[0]).strip())
                and (len(str(r[0]).strip()) >= 2 or not str(r[0]).strip().isdigit())
            }
            # Guard against plain small integer sequences ('1', '2', ...) colliding across unrelated tables
            if len(vals) >= 2 and not all(v.isdigit() and len(v) < 3 for v in vals):
                col_vals[(tname, cname)] = vals

        keys_list = list(col_vals.keys())
        for i in range(len(keys_list)):
            t1, c1 = keys_list[i]
            v1 = col_vals[(t1, c1)]
            for j in range(i + 1, len(keys_list)):
                t2, c2 = keys_list[j]
                if t1 == t2 or c1.lower() == c2.lower():
                    continue
                if (min(t1, t2), max(t1, t2)) in seen_tbl_pairs:
                    continue
                v2 = col_vals[(t2, c2)]
                ov = v1 & v2
                ci_only = False
                if len(ov) < 2:
                    v1_low = {v.lower() for v in v1 if not v.isdigit()}
                    v2_low = {v.lower() for v in v2 if not v.isdigit()}
                    ov_low = v1_low & v2_low
                    if len(ov_low) >= 2 and (len(ov_low) / max(1, min(len(v1_low), len(v2_low)))) >= 0.35:
                        ov = ov_low
                        ci_only = True
                    else:
                        continue
                if all(x.isdigit() and len(x) < 3 for x in ov) and len(ov) < 4:
                    continue
                ratio = len(ov) / max(1, min(len(v1), len(v2)))
                if ratio >= 0.2:
                    seen_tbl_pairs.add((min(t1, t2), max(t1, t2)))
                    edge_str = _annotate_optional_directory_edge(conn, t1, c1, t2, c2)
                    if ci_only and " (" not in edge_str:
                        edge_str += " (dùng NORM_VN(...) để khớp không phân biệt hoa/thường)"
                    edges.append((0, edge_str))

    edges.sort(key=lambda x: (x[0], x[1]))
    return [e for _, e in edges[:max_edges]]


def _extract_dictionary_summary(conn: sqlite3.Connection, ws: BusinessWorkspace) -> str:
    """Compactly materialize small dictionary/abbreviation/conversion tables directly into context."""
    parts: List[str] = []
    for tname, tp in ws.tables.items():
        if not (1 <= tp.row_count <= 40) or not _DICT_TABLE_RE.search(tname):
            continue
        active_cols = [c.sql_name for c in _active_columns(tp)][:8]
        if not active_cols:
            continue
        cols_sql = join_quoted_columns(active_cols)
        try:
            rows = conn.execute(build_select(quote_ident(tname), cols_sql, limit_expr=15)).fetchall()
        except sqlite3.Error:
            continue
        clean_rows = [
            tuple(_safe_preview_val(v, max_len=36) if isinstance(v, str) else v for v in r)
            for r in rows
        ]
        if clean_rows:
            preview = "; ".join(str(r) for r in clean_rows)
            if len(preview) > 360:
                preview = preview[:357] + "..."
            parts.append(f"- `{tname}` ({', '.join(active_cols)}): {preview}")
    return "\n".join(parts[:6])


def _extract_profiler_alerts(ws: BusinessWorkspace) -> List[str]:
    """Surface Phase-1 structural hints (compound cells, wide day matrices, sheet tariff rules)."""
    alerts: List[str] = []
    for tname, tp in ws.tables.items():
        if tp.row_count <= 0 or not tp.notes:
            continue
        for note in tp.notes:
            if note.startswith("compound_cols="):
                cols = note.split("=", 1)[1]
                alerts.append(
                    f"Bảng `{tname}` có cột bán cấu trúc `{cols}` (VD `lẻ 12k, thùng 276k` / `527k + 338000`) -> ưu tiên dùng Python Sandbox với `sum_compound_vn_nums` / tách regex."
                )
            elif note == "wide_day_matrix=true":
                alerts.append(
                    f"Bảng `{tname}` là ma trận nhiều cột ngày 1..31 -> ưu tiên Python Sandbox để duyệt từng cột ngày/đếm ký hiệu (`P`, `K`, `x`)."
                )
            elif note.startswith("notes:"):
                txt = note.split(":", 1)[1].strip()
                if re.search(r"(?:\d+[.,]\d+\s*đ/|số âm|P:|K:|hạn đóng|đầu kỳ|nghỉ)", txt, re.I):
                    alerts.append(f"Ghi chú sheet `{tname}`: {txt[:240]}")
    return alerts[:8]


def _render_table_block(
    tname: str,
    tp: TableProfile,
    date_ranges: Dict[str, Tuple[str, str]],
    categorical: Dict[str, List[Tuple[str, int]]],
    compact: bool = False,
    cat_limit: Optional[int] = None,
    include_samples: bool = True,
    signed_cols: Optional[Dict[str, Dict[str, int]]] = None,
) -> List[str]:
    """Render one table's schema lines (full or compact 1-line summary)."""
    active_cols: List[str] = []
    col_parts: List[str] = []
    empty_cols: List[str] = []
    signed_map = signed_cols or {}
    for cp in tp.columns:
        if tp.row_count > 0 and (cp.distinct_count == 0 or cp.null_count >= tp.row_count):
            empty_cols.append(cp.sql_name)
            continue
        active_cols.append(cp.sql_name)
        if compact:
            continue
        tag = cp.inferred_type
        dr = date_ranges.get(f"{tname}.{cp.sql_name}")
        if dr:
            tag = f"{tag}[{dr[0]}..{dr[1]}]"
        if f"{tname}.{cp.sql_name}" in signed_map:
            tag = f"{tag}[signed: -chi/+thu]"
        cat = categorical.get(f"{tname}.{cp.sql_name}")
        if cat:
            if _ORDER_STATUS_COL_RE.search(cp.sql_name):
                preview_lim = min(25, (cat_limit or 12) + 6) if cat_limit else 25
            else:
                preview_lim = cat_limit if cat_limit is not None else 12
            vals_preview = ", ".join(repr(v) for v, _ in cat[:preview_lim])
            col_parts.append(f"{cp.sql_name} ({tag}; values: {vals_preview})")
        else:
            if include_samples:
                safe_samps = [
                    pv for v in (cp.sample_values or [])[:4] if (pv := _safe_preview_val(v, max_len=64)) is not None
                ][:2]
                samp = ", ".join(repr(v) for v in safe_samps)
                col_parts.append(f"{cp.sql_name} ({tag}" + (f"; e.g. {samp}" if samp else "") + ")")
            else:
                col_parts.append(f"{cp.sql_name} ({tag})")

    if compact:
        cols_preview = ", ".join(active_cols[:24]) + (f" ... (+{len(active_cols) - 24})" if len(active_cols) > 24 else "")
        return [f"- Bảng `{tname}` ({tp.row_count} dòng, tóm tắt): {cols_preview}"]

    note_str = f" [notes: {', '.join(tp.notes)}]" if tp.notes else ""
    out = [f"- Bảng `{tname}` ({tp.row_count} dòng){note_str}:"]
    out.append("  Cột: " + " | ".join(col_parts))
    if empty_cols:
        out.append(f"  [Cột trống 100% không có dữ liệu: {', '.join(empty_cols)}]")
    return out


def build_workspace_knowledge(ws: BusinessWorkspace) -> WorkspaceKnowledge:
    """Build compact, cached schema summary, capability flags, date bounds, and entity index."""
    conn = ws.open_connection()
    try:
        date_ranges, data_min, data_max = _collect_table_date_ranges(conn, ws.tables)
        signed_cols = _profile_signed_amount_columns(conn, ws.tables)
        categorical, entity_entries = _index_entities_and_categories(conn, ws.tables)
        dict_summary = _extract_dictionary_summary(conn, ws)
        join_graph = _extract_join_graph(ws, conn=conn)
    finally:
        conn.close()

    caps = _detect_capabilities(ws)
    status_targets, table_grains, sem_summary = _build_order_semantics(
        ws, categorical, date_ranges, signed_cols=signed_cols
    )
    profiler_alerts = _extract_profiler_alerts(ws)
    datetime_cols = {
        cp.sql_name
        for tp in ws.tables.values()
        for cp in tp.columns
        if cp.inferred_type == "datetime"
    }

    lines: List[str] = []
    if data_min and data_max:
        lines.append(f"Khoảng ngày dữ liệu giao dịch của shop: {data_min} đến {data_max}")
    if sem_summary:
        lines.append("Gợi ý kỹ thuật tự động từ lược đồ:")
        lines.append(sem_summary)
    if join_graph:
        lines.append("Liên kết khoá giữa các bảng (JOIN gợi ý): " + "; ".join(join_graph[:10]))
    if profiler_alerts:
        lines.append("Cảnh báo cấu trúc đặc biệt:")
        lines.extend(f"- {a}" for a in profiler_alerts)
    if dict_summary:
        lines.append("Bảng từ điển / quy đổi nhanh:")
        lines.append(dict_summary)
    lines.append("Danh sách bảng SQLite (ngày đã chuẩn hoá YYYY-MM-DD; tiền là số nguyên VND):")

    for tname, tp in ws.tables.items():
        lines.extend(
            _render_table_block(tname, tp, date_ranges, categorical, compact=False, signed_cols=signed_cols)
        )

    return WorkspaceKnowledge(
        workspace=ws,
        schema_prompt="\n".join(lines),
        table_date_ranges=date_ranges,
        data_min_date=data_min,
        data_max_date=data_max,
        capabilities=caps,
        categorical_values=categorical,
        entity_entries=entity_entries,
        valid_tables=list(ws.tables.keys()),
        order_status_targets=status_targets,
        semantic_summary=sem_summary,
        table_grains=table_grains,
        datetime_columns=datetime_cols,
        join_graph=join_graph,
        dictionary_summary=dict_summary,
        profiler_alerts=profiler_alerts,
        signed_amount_columns=signed_cols,
    )

