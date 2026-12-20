from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _resolve_hierarchical_headers(
    raw_rows: Sequence[Sequence[Any]],
    hdr_idx: int,
    merges: Optional[List[Tuple[int, int, int, int]]] = None,
) -> Tuple[List[str], int]:
    """
    Flatten 2-row merged/hierarchical headers and disambiguate duplicate sub-headers
    (e.g. `NGÀY -> Đặt/Lấy/Hẹn trả`, `HỌC KỲ I / HỌC KỲ II -> TX1..CK`) while leaving
    single-row headers with decorative super-headers completely unchanged.
    Returns ``(raw_headers, body_start_row_idx)``.
    """
    hdr_raw = _trim_row(raw_rows[hdr_idx])
    width = len(hdr_raw)
    if merges:
        for r1, c1, r2, c2 in merges:
            if r1 <= hdr_idx <= r2:
                width = max(width, c2 + 1)

    top = [raw_rows[hdr_idx][c] if c < len(raw_rows[hdr_idx]) else None for c in range(width)]

    # Expand horizontal merges across hdr_idx row
    horiz_merged_cols: set[int] = set()
    if merges:
        for r1, c1, r2, c2 in merges:
            if r1 == hdr_idx and r2 == hdr_idx and c2 > c1:
                anchor = top[c1] if c1 < len(top) else None
                for c in range(c1, min(width, c2 + 1)):
                    top[c] = anchor
                    horiz_merged_cols.add(c)

    # Rule A: Complementary sub-header directly below hdr_idx (e.g. pvt_024/Lịch thuê)
    if hdr_idx + 1 < len(raw_rows):
        sub_row_raw = raw_rows[hdr_idx + 1]
        sub = [sub_row_raw[c] if c < len(sub_row_raw) else None for c in range(width)]
        sub_non_empty = [c for c in range(width) if not _is_blank(sub[c])]
        if len(sub_non_empty) >= 2:
            sub_has_data = any(_looks_like_data_cell(sub[c]) for c in sub_non_empty)
            raw_hdr_row = raw_rows[hdr_idx]
            sub_over_merged_or_blank = all(
                (c in horiz_merged_cols) or (c >= len(raw_hdr_row) or _is_blank(raw_hdr_row[c]))
                for c in sub_non_empty
            )
            sub_blank_over_parent = sum(
                1 for c in range(width) if _is_blank(sub[c]) and (c not in horiz_merged_cols) and not _is_blank(top[c])
            )
            if (not sub_has_data) and sub_over_merged_or_blank and sub_blank_over_parent >= 2:
                combined: List[str] = []
                for c in range(width):
                    t_s = normalize_nfc(str(top[c])) if not _is_blank(top[c]) else ""
                    s_s = normalize_nfc(str(sub[c])) if not _is_blank(sub[c]) else ""
                    if t_s and s_s and t_s.lower() != s_s.lower():
                        combined.append(f"{t_s} - {s_s}")
                    elif t_s:
                        combined.append(t_s)
                    elif s_s:
                        combined.append(s_s)
                    else:
                        combined.append(f"col_{c+1}")
                # Deduplicate identical labels safely
                out_a: List[str] = []
                seen_a: Counter[str] = Counter()
                for lbl in combined:
                    seen_a[lbl] += 1
                    out_a.append(f"{lbl}_{seen_a[lbl]}" if seen_a[lbl] > 1 else lbl)
                return out_a, hdr_idx + 2

    # Base labels from hdr_idx
    base_labels: List[str] = []
    for c in range(width):
        base_labels.append(f"col_{c+1}" if _is_blank(top[c]) else normalize_nfc(str(top[c])))

    # Rule B: Disambiguate duplicated sub-headers using an ancestor group row (e.g. HỌC KỲ I / II)
    dup_counts = Counter(lbl.lower() for lbl in base_labels if not lbl.startswith("col_"))
    has_dups = any(cnt >= 2 for cnt in dup_counts.values())
    if has_dups and hdr_idx > 0:
        for anc_idx in (hdr_idx - 1, hdr_idx - 2):
            if anc_idx < 0:
                continue
            anc_raw = raw_rows[anc_idx]
            anc_non_blank = [(c, normalize_nfc(str(anc_raw[c]))) for c in range(min(width, len(anc_raw))) if not _is_blank(anc_raw[c])]
            distinct_anc = {v.lower() for _, v in anc_non_blank}
            # Ancestor must provide >= 2 distinct group labels spanning multiple columns
            if len(distinct_anc) >= 2:
                # Forward-fill ancestor group labels strictly rightward from first anchor
                anc_filled: List[str] = [""] * width
                cur_grp = ""
                for c in range(width):
                    if c < len(anc_raw) and not _is_blank(anc_raw[c]):
                        cur_grp = normalize_nfc(str(anc_raw[c]))
                    if cur_grp:
                        anc_filled[c] = cur_grp
                disambig = False
                new_labels = list(base_labels)
                for c, lbl in enumerate(base_labels):
                    if dup_counts.get(lbl.lower(), 0) >= 2 and anc_filled[c]:
                        new_labels[c] = f"{anc_filled[c]} - {lbl}"
                        disambig = True
                if disambig:
                    out_b: List[str] = []
                    seen_b: Counter[str] = Counter()
                    for lbl in new_labels:
                        seen_b[lbl] += 1
                        out_b.append(f"{lbl}_{seen_b[lbl]}" if seen_b[lbl] > 1 else lbl)
                    return out_b, hdr_idx + 1

    # Rule C: Standard flat single-row headers (uniquify any remaining collisions cleanly)
    out_c: List[str] = []
    seen_c: Counter[str] = Counter()
    for lbl in base_labels:
        seen_c[lbl] += 1
        out_c.append(f"{lbl}_{seen_c[lbl]}" if seen_c[lbl] > 1 else lbl)
    return out_c, hdr_idx + 1


def _split_horizontal_regions(
    raw_rows: List[List[Any]],
    merges: List[Tuple[int, int, int, int]],
) -> List[Tuple[Optional[str], List[List[Any]], List[Tuple[int, int, int, int]]]]:
    """
    Split a sheet into independent side-by-side table regions separated by at least
    one 100%-blank column (e.g. `SỔ CHI` on A:F and `THU` on H:L in `SoChiTieu.xlsx`).
    """
    max_width = max((len(r) for r in raw_rows), default=0)
    if max_width < 7:
        return [(None, raw_rows, merges)]

    non_empty_cols = [False] * max_width
    for r in raw_rows:
        limit = min(max_width, len(r))
        for c in range(limit):
            if not _is_blank(r[c]):
                non_empty_cols[c] = True

    intervals: List[Tuple[int, int]] = []
    c = 0
    while c < max_width:
        while c < max_width and not non_empty_cols[c]:
            c += 1
        if c >= max_width:
            break
        start = c
        while c < max_width and non_empty_cols[c]:
            c += 1
        intervals.append((start, c))

    valid_intervals = [(s, e) for s, e in intervals if (e - s) >= 3]
    if len(valid_intervals) < 2:
        return [(None, raw_rows, merges)]

    # Ensure no merge cell crosses an empty separator column
    for s_idx in range(len(valid_intervals) - 1):
        gap_start = valid_intervals[s_idx][1]
        gap_end = valid_intervals[s_idx + 1][0]
        for _, mc1, _, mc2 in merges:
            if mc1 < gap_end and mc2 >= gap_start:
                return [(None, raw_rows, merges)]

    regions: List[Tuple[Optional[str], List[List[Any]], List[Tuple[int, int, int, int]]]] = []
    for c_start, c_end in valid_intervals:
        sliced_rows: List[List[Any]] = []
        last_non_blank_row = -1
        populated_rows = 0
        for r_idx, row in enumerate(raw_rows):
            sub = [row[col_i] if col_i < len(row) else None for col_i in range(c_start, c_end)]
            if any(not _is_blank(v) for v in sub):
                last_non_blank_row = r_idx
                populated_rows += 1
            sliced_rows.append(sub)
        if populated_rows < 2:
            continue
        sliced_rows = sliced_rows[: last_non_blank_row + 1]
        reg_merges = [
            (r1, c1 - c_start, r2, c2 - c_start)
            for r1, c1, r2, c2 in merges
            if c1 >= c_start and c2 < c_end and r1 <= last_non_blank_row
        ]
        reg_title: Optional[str] = None
        for r in sliced_rows[:4]:
            vals = [normalize_nfc(str(v)) for v in r if not _is_blank(v)]
            if len(vals) == 1 and len(vals[0]) <= 40 and not _looks_like_data_cell(vals[0]):
                reg_title = vals[0]
                break
        regions.append((reg_title, sliced_rows, reg_merges))

    if len(regions) < 2:
        return [(None, raw_rows, merges)]
    return regions


def _extract_pre_header_metadata(
    raw_rows: Sequence[Sequence[Any]],
    hdr_idx: int,
) -> Tuple[Dict[str, str], List[str], Optional[int]]:
    """
    Extract structured key-value metadata (e.g. Lớp=7A1, Môn=Công nghệ, CHU TAI KHOAN=...),
    concise banner notes (electricity/water unit rates, currency unit), and explicit year hints
    from rows above the table header.
    """
    kv_meta: Dict[str, str] = {}
    banner_notes: List[str] = []
    year_hint: Optional[int] = None

    for r in raw_rows[:hdr_idx]:
        vals = [normalize_nfc(str(v)) for v in r if not _is_blank(v)]
        if not vals:
            continue
        joined = " | ".join(vals)
        # Skip boilerplate blank-template forms like "Địa chỉ: .........." or export timestamps
        if "...." in joined or "……" in joined or joined.lower().startswith("thời gian xuất:"):
            continue

        m_yr = re.match(r"^n[aă]m\s+(20\d{2})$", vals[0], re.IGNORECASE)
        if m_yr and len(vals) == 1:
            year_hint = int(m_yr.group(1))

        # Adjacent key-value pairs in rows of length 2 or 4 (e.g. ["Lớp", "7A2", "Môn", "Công nghệ"])
        if len(vals) in (2, 4) and all(_PREHEADER_KV_KEYS_RE.match(vals[k]) for k in range(0, len(vals), 2)):
            for k in range(0, len(vals), 2):
                k_clean = vals[k].rstrip(":").strip()
                v_clean = vals[k + 1].strip()
                if k_clean and v_clean:
                    kv_meta[k_clean] = v_clean
            continue

        # "KEY: VALUE" metadata lines (e.g. "CHU TAI KHOAN: MAI XUAN CANH")
        for cell_txt in vals:
            m_kv = re.match(r"^([^:]{2,32}):\s*(.+)$", cell_txt)
            if m_kv:
                k_clean = m_kv.group(1).strip()
                v_clean = m_kv.group(2).strip()
                if _PREHEADER_KV_KEYS_RE.match(k_clean) and v_clean:
                    kv_meta[k_clean] = v_clean

        if len(joined) <= 120 and len(banner_notes) < 5:
            banner_notes.append(joined)

    return kv_meta, banner_notes, year_hint


def _is_summary_or_note_row(trimmed_row: Sequence[Any], n_cols: int) -> bool:
    non_empty_idx = [i for i, c in enumerate(trimmed_row) if not _is_blank(c)]
    if not non_empty_idx:
        return True

    # Footnote or section-divider single-cell banner inside wide multi-column tables
    if len(non_empty_idx) == 1 and n_cols >= 3:
        col_pos = non_empty_idx[0]
        raw_cell = trimmed_row[col_pos]
        s0 = normalize_nfc(str(raw_cell))
        if _SUMMARY_CELL_RE.match(s0):
            return True
        if n_cols >= 4 and isinstance(raw_cell, str) and not _looks_like_data_cell(raw_cell):
            if _SECTION_DIVIDER_RE.match(s0):
                return True
            if col_pos == 0 and len(s0) >= 4 and s0 == s0.upper() and any(ch.isalpha() for ch in s0):
                return True

    matched_note = False
    matched_total = False
    for i in non_empty_idx:
        c = trimmed_row[i]
        if isinstance(c, str):
            s = normalize_nfc(c)
            if re.match(r"^ghi\s*ch[uú]\s*:", s, re.IGNORECASE):
                matched_note = True
                break
            if _SUMMARY_CELL_RE.match(s):
                matched_total = True

    if matched_note:
        return True
    if matched_total and len(non_empty_idx) <= max(2, n_cols - 2):
        return True
    return False


def _is_money_or_qty_header(header: str) -> bool:
    if re.match(
        r"^\s*(?:(?:ng[aà]y|h[aạ]n|th[oờ]i[\s_]*gian|date)(?=$|[\s_.\-])|ng\.)",
        header,
        re.IGNORECASE,
    ):
        return False
    return bool(_MONEY_COL_RE.search(header) or _QTY_COL_RE.search(header) or _HOUR_COL_RE.search(header))

