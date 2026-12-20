from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _derive_common_sheet_prefix(sheet_names: Sequence[str]) -> Optional[str]:
    """Derive a clean shared logical prefix for monthly/numbered sheets (e.g. 'Sổ T02.2025' -> 'Sổ')."""
    cleaned: List[str] = []
    for s in sheet_names:
        stem = normalize_nfc(s)
        stem = re.sub(
            r"(?:[\s._\-]*(?:th[aá]ng|t|q)?\s*\d{1,2}(?:[.\-/\s]+20\d{2})?|(?:19|20)\d{2})$",
            "",
            stem,
            flags=re.IGNORECASE,
        ).strip(" ._-")
        if stem:
            cleaned.append(stem)
    if len(cleaned) != len(sheet_names):
        return None
    lows = {c.lower() for c in cleaned}
    if len(lows) == 1 and len(cleaned[0]) >= 2:
        return cleaned[0]
    return None


def _try_parse_kv_record_sheet(
    raw_rows: Sequence[Sequence[Any]],
    sheet_year: Optional[int],
) -> Optional[Tuple[List[str], List[List[Any]], List[Optional[int]], int, int, Dict[str, str], List[str]]]:
    """
    Parse single-column vertical Key: Value block sheets (e.g. receipt blocks separated by '-----'
    in `SoThu.xlsx [2026]`) into clean structured relational rows.
    """
    if not raw_rows:
        return None
    non_empty_widths = [len(_trim_row(r)) for r in raw_rows[:50] if any(not _is_blank(c) for c in r)]
    if not non_empty_widths or max(non_empty_widths) > 1:
        return None

    kv_lines = 0
    sep_lines = 0
    lines: List[str] = []
    for r in raw_rows:
        s = normalize_nfc(str(r[0])) if (r and not _is_blank(r[0])) else ""
        lines.append(s)
        if re.match(r"^(?:-{3,}|={3,}|\*{3,})$", s):
            sep_lines += 1
        elif re.match(r"^[^:]{1,28}:\s+.+$", s):
            kv_lines += 1

    if kv_lines < 6 or (sep_lines == 0 and kv_lines < 12):
        return None

    records: List[Dict[str, str]] = []
    ordered_keys: List[str] = []
    key_set: set[str] = set()
    cur: Dict[str, str] = {}
    anchor_key: Optional[str] = None
    banner_notes: List[str] = []

    for s in lines:
        if not s or re.match(r"^(?:-{3,}|={3,}|\*{3,})$", s):
            if cur:
                records.append(cur)
                cur = {}
            continue
        m_kv = re.match(r"^([^:]{1,28}):\s*(.*)$", s)
        if m_kv:
            k = m_kv.group(1).strip()
            v = m_kv.group(2).strip()
            if anchor_key is None and cur == {} and len(records) == 0:
                anchor_key = k
            elif anchor_key and k == anchor_key and cur and k in cur:
                records.append(cur)
                cur = {}
            cur[k] = v
            if k not in key_set:
                key_set.add(k)
                ordered_keys.append(k)
        elif not records and not cur and len(banner_notes) < 2 and len(s) <= 80:
            banner_notes.append(s)
    if cur:
        records.append(cur)

    if len(records) < 2 or len(ordered_keys) < 2:
        return None

    body = [[rec.get(k) for k in ordered_keys] for rec in records]
    return ordered_keys, body, [sheet_year] * len(body), 0, 0, {}, banner_notes


def _try_parse_embedded_kv_grid_sheet(
    raw_rows: Sequence[Sequence[Any]],
    sheet_year: Optional[int],
) -> Optional[Tuple[List[str], List[List[Any]], List[Optional[int]], int, int, Dict[str, str], List[str]]]:
    """
    Parse weekly calendar/schedule matrices (columns like 'Tuần', 'Thứ 2', ..., 'Chủ nhật')
    whose cells store newline-separated pipe-delimited `Key: Value | Key2: Value2` records
    (e.g. `DonDat.xlsx [T5.2026..T8.2026]`) into clean structured rows.
    """
    if len(raw_rows) < 2:
        return None
    hdr = [normalize_nfc(str(c)) if not _is_blank(c) else "" for c in _trim_row(raw_rows[0])]
    if len(hdr) < 4:
        return None
    has_weekday_cols = sum(
        1 for h in hdr if re.match(r"^(?:th[uứ]\s*[2-7]|ch[uủ]\s*nh[aậ]t|t[2-7]|cn)$", h, re.IGNORECASE)
    ) >= 3
    if not has_weekday_cols:
        return None

    records: List[Dict[str, str]] = []
    ordered_keys: List[str] = []
    key_set: set[str] = set()

    for r in raw_rows[1:]:
        for cell in r:
            if _is_blank(cell):
                continue
            cell_txt = str(cell)
            if "|" not in cell_txt or ":" not in cell_txt:
                continue
            for raw_line in cell_txt.splitlines():
                line = normalize_nfc(raw_line)
                if not line or "|" not in line:
                    continue
                parts = [p.strip() for p in line.split("|") if ":" in p]
                if len(parts) < 3:
                    continue
                rec: Dict[str, str] = {}
                for part in parts:
                    k, v = part.split(":", 1)
                    k_clean = k.strip()
                    v_clean = v.strip()
                    if k_clean and v_clean:
                        rec[k_clean] = v_clean
                        if k_clean not in key_set:
                            key_set.add(k_clean)
                            ordered_keys.append(k_clean)
                if len(rec) >= 3:
                    records.append(rec)

    if not records or len(ordered_keys) < 3:
        return None

    body = [[rec.get(k) for k in ordered_keys] for rec in records]
    return ordered_keys, body, [sheet_year] * len(body), 0, 0, {}, []


def _parse_raw_sheet_v2(
    raw_rows: List[List[Any]],
    sheet_year: Optional[int],
    merges: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Optional[Tuple[List[str], List[List[Any]], List[Optional[int]], int, int, Dict[str, str], List[str]]]:
    """
    Extract flattened headers, pre-header metadata, clean body rows (stripped of
    summary/divider rows), forward-fill count, and effective row year hints.
    Also transparently unpacks single-column KV receipt logs and pipe-KV calendar grids.
    """
    if not raw_rows:
        return None

    kv_block = _try_parse_kv_record_sheet(raw_rows, sheet_year)
    if kv_block is not None:
        return kv_block

    kv_grid = _try_parse_embedded_kv_grid_sheet(raw_rows, sheet_year)
    if kv_grid is not None:
        return kv_grid
    hdr_idx = detect_header_row(raw_rows, merges=merges)
    kv_meta, banner_notes, preheader_year = _extract_pre_header_metadata(raw_rows, hdr_idx)
    effective_year = sheet_year or preheader_year

    headers, body_start_idx = _resolve_hierarchical_headers(raw_rows, hdr_idx, merges=merges)
    if not headers:
        return None

    n_cols = len(headers)
    body: List[List[Any]] = []
    dropped_summary = 0
    for raw_row in raw_rows[body_start_idx:]:
        if not raw_row or all(_is_blank(c) for c in raw_row):
            continue
        padded = list(raw_row[:n_cols])
        if len(padded) < n_cols:
            padded.extend([None] * (n_cols - len(padded)))
        if _is_summary_or_note_row(raw_row, n_cols):
            dropped_summary += 1
            continue
        body.append(padded)

    body, ffilled = _forward_fill_order_groups(headers, body)
    row_years = [effective_year] * len(body)
    return headers, body, row_years, dropped_summary, ffilled, kv_meta, banner_notes


def _parse_raw_sheet(
    raw_rows: List[List[Any]],
    sheet_year: Optional[int],
    merges: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Optional[Tuple[List[str], List[List[Any]], List[Optional[int]], int, int]]:
    """Backward-compatible 5-tuple wrapper preventing hot-reload split-brain on live servers."""
    parsed = _parse_raw_sheet_v2(raw_rows, sheet_year=sheet_year, merges=merges)
    if parsed is None:
        return None
    return parsed[:5]


def _strip_split_stem(stem: str) -> str:
    s = normalize_nfc(stem)
    while True:
        nxt = _SPLIT_SUFFIX_RE.sub("", s).strip(" _.-")
        if not nxt or nxt == s:
            break
        s = nxt
    return s


_INDEX_KEY_COL_RE = re.compile(
    r"^(?:ma_|so_|id$|phieu|phong|khach|source_sheet|ngay)|(?:_id|_code)$",
    re.IGNORECASE,
)


def _create_table_indexes(
    conn: sqlite3.Connection,
    table_name: str,
    columns: Sequence[ColumnProfile],
    row_count: int,
) -> None:
    """Create lightweight B-tree indexes on date/key columns for larger tables to avoid full-scan timeouts."""
    if row_count < 200:
        return
    indexed = 0
    for cp in columns:
        if cp.distinct_count <= 1:
            continue
        if cp.inferred_type not in ("date", "datetime") and not _INDEX_KEY_COL_RE.search(cp.sql_name):
            continue
        safe_idx = re.sub(r"[^a-zA-Z0-9_]", "_", f"idx_{table_name}_{cp.sql_name}")
        try:
            conn.execute(f'CREATE INDEX IF NOT EXISTS "{safe_idx}" ON "{table_name}" ("{cp.sql_name}")')
            indexed += 1
        except sqlite3.Error:
            pass
        if indexed >= 6:
            break
    if indexed:
        conn.commit()


def _prescan_row_date_anchors(
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    row_years: Optional[Sequence[Optional[int]]] = None,
) -> Tuple[List[Optional[int]], List[Optional[str]]]:
    """
    Pre-scan explicit solar dates across date columns per row so bare lunar dates
    (e.g. ``17/2 ÂL``) and yearless ``DD/MM`` cells inherit accurate row-level anchors.
    """
    n_rows = len(rows)
    eff_years: List[Optional[int]] = list(row_years) if row_years else [None] * n_rows
    if len(eff_years) < n_rows:
        eff_years.extend([None] * (n_rows - len(eff_years)))
    elif len(eff_years) > n_rows:
        eff_years = eff_years[:n_rows]

    anchors: List[Optional[str]] = [None] * n_rows
    date_indices = [
        idx
        for idx, rh in enumerate(headers)
        if _DATE_COL_RE.search(rh) and not re.search(r"s[oố][\s_]*ng[aà]y", rh, re.I)
    ]
    if not date_indices or n_rows == 0:
        return eff_years, anchors

    for r in range(n_rows):
        row = rows[r]
        for c_idx in date_indices:
            if c_idx >= len(row):
                continue
            cell = row[c_idx]
            if _is_blank(cell):
                continue
            d_iso, _ = parse_date_value(cell, default_year=None, allow_unix_ts=False)
            if d_iso and re.match(r"^\d{4}-\d{2}-\d{2}$", d_iso):
                if anchors[r] is None:
                    anchors[r] = d_iso
                if eff_years[r] is None:
                    eff_years[r] = int(d_iso[:4])

    last_y: Optional[int] = None
    for r in range(n_rows):
        if eff_years[r] is not None:
            last_y = eff_years[r]
        elif last_y is not None:
            eff_years[r] = last_y
    next_y: Optional[int] = None
    for r in range(n_rows - 1, -1, -1):
        if eff_years[r] is not None:
            next_y = eff_years[r]
        elif next_y is not None:
            eff_years[r] = next_y
    return eff_years, anchors

