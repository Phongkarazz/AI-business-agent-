from __future__ import annotations
from server.engine.schema_context._imports import *  # noqa: F401,F403

def build_focused_schema_prompt(
    question: str,
    knowledge: WorkspaceKnowledge,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
    max_full_tables: int = 8,
    max_chars: int = 8500,
) -> str:
    """
    Focus prompt budget on the top relevant tables (full columns) while keeping
    1-line column indexes for remaining tables and capping total character budget
    so small/local LLMs never hit context-length 400 errors.
    """
    tables = knowledge.workspace.tables
    if len(tables) <= max_full_tables and len(knowledge.schema_prompt or "") <= max_chars:
        return knowledge.schema_prompt

    q_norm = norm_vn(question)
    q_tokens = set(re.findall(r"[a-z0-9]+", q_norm))
    q_words = [w for w in q_norm.split() if len(w) >= 2]
    q_compact = "".join(q_words)
    q_bigrams = [q_words[i] + q_words[i + 1] for i in range(len(q_words) - 1) if len(q_words[i] + q_words[i + 1]) >= 5]
    matched_tbls = {t for t, _, _ in entity_matches}
    sales_tbls = {t.get("table") for t in knowledge.order_status_targets}

    scores: Dict[str, float] = {}
    for tname, tp in tables.items():
        if tp.row_count <= 0:
            scores[tname] = -10.0
            continue
        sc = 0.0
        if tname in matched_tbls:
            sc += 50.0
        t_low = tname.lower()
        t_toks = set(re.split(r"[^a-z0-9]+", t_low))
        sc += 18.0 * len(t_toks & q_tokens)
        t_no_prefix = re.sub(r"^(?:dm|nv|ct|ds)_+", "", t_low)
        t_compact_raw = re.sub(r"[^a-z0-9]+", "", t_low)
        t_compact = re.sub(r"[^a-z0-9]+", "", t_no_prefix)
        if len(t_compact) >= 5 and t_compact in q_compact:
            sc += 45.0
        for bg in q_bigrams:
            if bg in t_compact_raw:
                sc += 20.0
        col_toks = {
            sub
            for cp in _active_columns(tp)
            for sub in re.split(r"[^a-z0-9]+", cp.sql_name.lower())
            if len(sub) >= 2
        }
        sc += 6.0 * len(col_toks & q_tokens)
        if tname in sales_tbls:
            sc += 12.0
        if _DICT_TABLE_RE.search(tname):
            sc += 8.0
        if tp.notes:
            sc += 4.0
        scores[tname] = sc

    # 1-hop join neighbor boost from top scored tables
    top_initial = {t for t, _ in sorted(scores.items(), key=lambda x: -x[1])[:4]}
    for edge in knowledge.join_graph:
        edge_clean = edge.split(" (", 1)[0]
        if " = " not in edge_clean:
            continue
        left, right = edge_clean.split(" = ", 1)
        t1, t2 = left.strip().split(".", 1)[0], right.strip().split(".", 1)[0]
        if t1 in top_initial and t2 in scores:
            scores[t2] += 18.0
        if t2 in top_initial and t1 in scores:
            scores[t1] += 18.0

    ranked = sorted(tables.keys(), key=lambda t: (-scores.get(t, 0.0), t))

    def _render_tier(
        n_full: int,
        c_lim: int,
        keep_dict: bool,
        keep_samples: bool,
        trim_sem: bool = False,
    ) -> str:
        full_set = set(ranked[: max(1, min(n_full, len(ranked)))])
        lines: List[str] = []
        if knowledge.data_min_date and knowledge.data_max_date:
            lines.append(f"Khoảng ngày dữ liệu giao dịch của shop: {knowledge.data_min_date} đến {knowledge.data_max_date}")
        if knowledge.semantic_summary:
            sem_lines = knowledge.semantic_summary.splitlines()
            if trim_sem:
                kept_sem = [
                    ln for ln in sem_lines
                    if any(re.search(rf"\b{re.escape(ft)}\b", ln) for ft in full_set)
                ][:6]
                sem_lines = kept_sem or sem_lines[:4]
            if sem_lines:
                lines.append("Gợi ý kỹ thuật tự động từ lược đồ:")
                lines.extend(sem_lines)
        if knowledge.join_graph:
            lines.append("Liên kết khoá giữa các bảng (JOIN gợi ý): " + "; ".join(knowledge.join_graph[:10]))
        if knowledge.profiler_alerts:
            lines.append("Cảnh báo cấu trúc đặc biệt:")
            lines.extend(f"- {a}" for a in knowledge.profiler_alerts[:6])
        if keep_dict and knowledge.dictionary_summary:
            lines.append("Bảng từ điển / quy đổi nhanh:")
            lines.append(knowledge.dictionary_summary)
        lines.append(f"Danh sách bảng SQLite (chi tiết {len(full_set)} bảng trọng tâm + tóm tắt {len(tables) - len(full_set)} bảng phụ):")

        for tname in ranked:
            tp = tables[tname]
            lines.extend(
                _render_table_block(
                    tname,
                    tp,
                    knowledge.table_date_ranges,
                    knowledge.categorical_values,
                    compact=(tname not in full_set),
                    cat_limit=c_lim,
                    include_samples=keep_samples,
                    signed_cols=getattr(knowledge, "signed_amount_columns", None),
                )
            )
        return "\n".join(lines)

    tiers = (
        (min(max_full_tables, 6), 8, True, True, False),
        (4, 6, False, False, True),
        (2, 4, False, False, True),
    )
    rendered = ""
    for n_full, c_lim, keep_dict, keep_samples, trim_sem in tiers:
        rendered = _render_tier(n_full, c_lim, keep_dict, keep_samples, trim_sem=trim_sem)
        if len(rendered) <= max_chars:
            return rendered
    return rendered


_PROBE_KEY_COL_RE = re.compile(r"^(?:ma_[a-z0-9_]+|so_bn|so_hd|so_ct|phieu|phong|id)$", re.IGNORECASE)


def run_deterministic_probes(
    question: str,
    knowledge: WorkspaceKnowledge,
    entity_matches: Sequence[Tuple[str, str, str]] = (),
    max_rows_per_probe: int = 4,
) -> str:
    """
    Fast read-only micro-probe (<25ms) fetching real matching rows + 1-hop FK sibling rows
    so the agent never guesses column values or misses cross-table links (e.g. socamdo -> sothuchi).
    """
    ws = knowledge.workspace
    if not ws.db_path or not ws.db_path.exists():
        return ""

    # Extract explicit dd/mm/yyyy date hints for prioritizing relevant sample rows
    date_hints: List[str] = []
    for d_s, m_s, y_s in re.findall(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", question or ""):
        di, mi, yi = int(d_s), int(m_s), int(y_s)
        if 1 <= mi <= 12 and 1 <= di <= 31:
            date_hints.append(f"{yi:04d}-{mi:02d}-{di:02d}")

    probes: List[Tuple[str, str, str]] = []
    seen_targets: Set[Tuple[str, str, str]] = set()
    for tbl, col, val in entity_matches:
        if _ORDER_STATUS_COL_RE.search(col):
            continue
        k = (tbl, col, val)
        if k in seen_targets:
            continue
        seen_targets.add(k)
        probes.append(k)
        if len(probes) >= 3:
            break

    sections: List[str] = []
    conn = ws.open_connection()
    start_t = time.monotonic()
    conn.set_progress_handler(lambda: 1 if time.monotonic() - start_t > 0.35 else 0, 20000)
    try:
        for tbl, col, val in probes:
            tp = ws.tables.get(tbl)
            if not tp or tp.row_count <= 0:
                continue
            active_cols = [c.sql_name for c in _active_columns(tp)]
            if len(active_cols) > 12:
                # Keep primary key/date/matched col compactly
                keep = [c for c in active_cols[:6]]
                for c in active_cols:
                    if c == col or _PROBE_KEY_COL_RE.match(c) or f"{tbl}.{c}" in knowledge.table_date_ranges:
                        if c not in keep:
                            keep.append(c)
                show_cols = keep[:12]
            else:
                show_cols = active_cols
            if not show_cols:
                continue
            cols_sql = join_quoted_columns(show_cols)
            q_tbl = quote_ident(tbl)
            q_col = quote_ident(col)
            date_col = next((c for c in active_cols if f"{tbl}.{c}" in knowledge.table_date_ranges), None)
            rows: List[Tuple[Any, ...]] = []
            if date_col and date_hints:
                d_iso = date_hints[0]
                q_date_col = quote_ident(date_col)
                rows = conn.execute(
                    build_select(
                        q_tbl,
                        cols_sql,
                        where_expr=f"{q_col} = ? AND substr({q_date_col}, 1, 10) = ?",
                        limit_expr="?",
                    ),
                    (val, d_iso, max_rows_per_probe),
                ).fetchall()
            if not rows:
                rows = conn.execute(
                    build_select(q_tbl, cols_sql, where_expr=f"{q_col} = ?", limit_expr="?"),
                    (val, max_rows_per_probe),
                ).fetchall()
            if not rows:
                continue

            clean_rows = [
                tuple(_safe_preview_val(c, max_len=44) if isinstance(c, str) else c for c in r)
                for r in rows
            ]
            sections.append(f"- `{tbl}` WHERE `{col} = {val!r}` (cột {show_cols}): {clean_rows}")

            # 1-hop sibling lookup via ID/key columns found in probed rows
            sib_checked = 0
            for c_idx, cname in enumerate(show_cols):
                if not _PROBE_KEY_COL_RE.match(cname) or cname.lower() == col.lower():
                    continue
                key_vals = list(dict.fromkeys(r[c_idx] for r in rows if r[c_idx] is not None))[:4]
                if not key_vals:
                    continue
                for other_t, other_tp in ws.tables.items():
                    if other_t == tbl or other_tp.row_count <= 0:
                        continue
                    other_cols = [c.sql_name for c in _active_columns(other_tp)]
                    if cname not in other_cols:
                        continue
                    o_show = other_cols[:10]
                    o_sql = join_quoted_columns(o_show)
                    ph = ", ".join("?" for _ in key_vals)
                    o_rows = conn.execute(
                        build_select(
                            quote_ident(other_t),
                            o_sql,
                            where_expr=f"{quote_ident(cname)} IN ({ph})",
                            limit_expr="?",
                        ),
                        (*key_vals, max_rows_per_probe),
                    ).fetchall()
                    if o_rows:
                        clean_o = [
                            tuple(_safe_preview_val(c, max_len=44) if isinstance(c, str) else c for c in r)
                            for r in o_rows
                        ]
                        sections.append(
                            f"  ↳ Bảng liên kết `{other_t}` theo `{cname}` (cột {o_show}): {clean_o}"
                        )
                        sib_checked += 1
                        if sib_checked >= 2:
                            break
                if sib_checked >= 2:
                    break

        # Fallback sample if no entity matched: inspect 2 sample rows from top query-relevant non-wide table
        if not sections:
            q_toks = set(re.findall(r"[a-z0-9]+", norm_vn(question)))
            best_tbl: Optional[Tuple[float, str, TableProfile]] = None
            for tname, tp in ws.tables.items():
                if tp.row_count <= 0 or len(tp.columns) > 18 or tp.notes and "wide_day_matrix=true" in tp.notes:
                    continue
                t_toks = set(re.split(r"[^a-z0-9]+", tname.lower()))
                c_toks = {sub for cp in _active_columns(tp) for sub in re.split(r"[^a-z0-9]+", cp.sql_name.lower())}
                sc = 3.0 * len(t_toks & q_toks) + len(c_toks & q_toks)
                if best_tbl is None or sc > best_tbl[0]:
                    best_tbl = (sc, tname, tp)
            if best_tbl and best_tbl[0] > 0:
                _, tname, tp = best_tbl
                s_cols = [c.sql_name for c in _active_columns(tp)][:10]
                if s_cols:
                    cols_sql = join_quoted_columns(s_cols)
                    q_tname = quote_ident(tname)
                    d_col = next((c for c in s_cols if f"{tname}.{c}" in knowledge.table_date_ranges), None)
                    s_rows: List[Tuple[Any, ...]] = []
                    if d_col and date_hints:
                        s_rows = conn.execute(
                            build_select(
                                q_tname,
                                cols_sql,
                                where_expr=f"substr({quote_ident(d_col)}, 1, 10) = ?",
                                limit_expr=3,
                            ),
                            (date_hints[0],),
                        ).fetchall()
                    if not s_rows:
                        s_rows = conn.execute(build_select(q_tname, cols_sql, limit_expr=2)).fetchall()
                    if s_rows:
                        clean_s = [
                            tuple(_safe_preview_val(c, max_len=44) if isinstance(c, str) else c for c in r)
                            for r in s_rows
                        ]
                        sections.append(f"- Mẫu dữ liệu `{tname}` (cột {s_cols}): {clean_s}")
    except sqlite3.Error:
        pass
    finally:
        try:
            conn.set_progress_handler(None, 0)
        except Exception:
            pass
        conn.close()

    return "\n".join(sections)


_ENTITY_STOPWORDS = frozenset({
    "qua", "hom", "nay", "ngay", "thang", "nam", "quy", "tuan", "gio", "bao",
    "nhieu", "may", "don", "hang", "ban", "mua", "nhap", "xuat", "ton", "kho",
    "con", "het", "lai", "von", "no", "tra", "thu", "chi", "phi", "cao", "thap",
    "nhat", "nho", "lon", "moi", "cu", "mot", "hai", "bon", "sau", "bay", "tam",
    "chin", "muoi", "cai", "cua", "cho", "tai", "den", "truoc", "trong", "ngoai",
    "tong", "binh", "quan", "trung", "phan", "tram", "khach", "ten", "loai", "nhom",
    "hoan", "thanh", "huy", "giao", "dang",
})


_FUZZY_NOISE_TOKENS = _ENTITY_STOPWORDS | frozenset({
    "la", "ti", "ty", "le", "dc", "duoc", "ze", "nha", "vay", "tinh", "xem", "giup", "kiem", "coi",
})


_STRUCTURAL_COMPOUND_NFC_RE = re.compile(
    r"(?<!\w)(?:"
    r"danh\s+sách|ngân\s+sách|chính\s+sách|sổ\s+sách|"
    r"ví\s+điện\s+tử|h[oó]a\s+đơn\s+điện\s+tử|thương\s+mại\s+điện\s+tử|thư\s+điện\s+tử|số\s+điện\s+thoại|điện\s+thoại|"
    r"cửa\s+hàng|ngân\s+hàng|khách\s+hàng|mặt\s+hàng|nhóm\s+hàng|loại\s+hàng|ngành\s+hàng|kho\s+hàng|đơn\s+hàng|"
    r"h[oó]a\s+đơn|đơn\s+giá|đơn\s+vị\s+tính|đơn\s+vị|giao\s+hàng|trả\s+hàng|nhập\s+hàng|bán\s+hàng|hết\s+hàng|tồn\s+kho|"
    r"sản\s+phẩm|danh\s+mục|dịch\s+vụ|doanh\s+thu|doanh\s+số|phụ\s+thu|thu\s+nhập|lợi\s+nhuận|chi\s+phí|chi\s+tiêu|công\s+nợ|"
    r"số\s+tiền|thành\s+tiền|tổng\s+tiền|giá\s+trị|số\s+lượng|t[ỷỉ]\s+lệ|t[ỷỉ]\s+trọng|phần\s+trăm|"
    r"xu\s+hướng|biến\s+động|diễn\s+biến|trung\s+bình|bình\s+quân|chênh\s+lệch|so\s+sánh|xếp\s+hạng|thứ\s+hạng|"
    r"thống\s+kê|báo\s+cáo|phân\s+tích|chi\s+tiết|tổng\s+hợp|tổng\s+cộng|thời\s+gian|kết\s+quả|trạng\s+thái|tình\s+trạng"
    r")(?!\w)",
    re.IGNORECASE,
)


_STRUCTURAL_COMPOUND_NORM_RE = re.compile(
    r"\b(?:"
    r"danh\s+sach|ngan\s+sach|chinh\s+sach|so\s+sach|"
    r"vi\s+dien\s+tu|hoa\s+don\s+dien\s+tu|thuong\s+mai\s+dien\s+tu|thu\s+dien\s+tu|so\s+dien\s+thoai|dien\s+thoai|"
    r"cua\s+hang|ngan\s+hang|khach\s+hang|mat\s+hang|nhom\s+hang|loai\s+hang|nganh\s+hang|kho\s+hang|don\s+hang|"
    r"hoa\s+don|don\s+gia|don\s+vi\s+tinh|don\s+vi|giao\s+hang|tra\s+hang|nhap\s+hang|ban\s+hang|het\s+hang|ton\s+kho|"
    r"san\s+pham|danh\s+muc|dich\s+vu|doanh\s+thu|doanh\s+so|phu\s+thu|thu\s+nhap|loi\s+nhuan|chi\s+phi|chi\s+tieu|cong\s+no|"
    r"so\s+tien|thanh\s+tien|tong\s+tien|gia\s+tri|so\s+luong|ty\s+le|ti\s+le|ty\s+trong|ti\s+trong|phan\s+tram|"
    r"xu\s+huong|bien\s+dong|dien\s+bien|trung\s+binh|binh\s+quan|chenh\s+lech|so\s+sanh|xep\s+hang|thu\s+hang|"
    r"thong\s+ke|bao\s+cao|phan\s+tich|chi\s+tiet|tong\s+hop|tong\s+cong|thoi\s+gian|ket\s+qua|trang\s+thai|tinh\s+trang"
    r")\b",
    re.IGNORECASE,
)


def strip_structural_query_compounds(text_nfc_low: str, text_norm: str) -> Tuple[str, str]:
    """
    Mask Vietnamese structural/analytical compound phrases (e.g. 'danh sách', 'nhóm hàng', 'ví điện tử')
    before matching single-word DB entities so 'Danh sách' never false-matches an item named 'Sách'.
    """
    return (
        _STRUCTURAL_COMPOUND_NFC_RE.sub(" ", text_nfc_low or ""),
        _STRUCTURAL_COMPOUND_NORM_RE.sub(" ", text_norm or ""),
    )

