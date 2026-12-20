from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _normalize_column_values(
    col_name: str,
    raw_values: List[Any],
    row_years: Sequence[Optional[int]],
    lunar_cal: Optional[SolarLunarCalendar] = None,
    row_anchor_dates: Optional[Sequence[Optional[str]]] = None,
) -> Tuple[str, List[Any]]:
    """Infer column SQL type and normalize all cell values cleanly."""
    non_blank = [(idx, v) for idx, v in enumerate(raw_values) if not _is_blank(v)]
    if not non_blank:
        return "text", [None] * len(raw_values)

    def _anchor(i: int) -> Optional[str]:
        return row_anchor_dates[i] if (row_anchor_dates and i < len(row_anchor_dates)) else None

    # Preserve phone/ID/code text columns strictly as trimmed NFC text
    if _ID_TEXT_COL_RE.search(col_name) or _PHONE_COL_RE.search(col_name):
        is_phone_col = bool(_PHONE_COL_RE.search(col_name))
        out: List[Any] = [None] * len(raw_values)
        for idx, v in non_blank:
            if is_phone_col:
                out[idx] = _normalize_phone_cell(v)
            elif isinstance(v, bool):
                out[idx] = str(v)
            elif isinstance(v, float) and v.is_integer():
                out[idx] = str(int(v))
            else:
                out[idx] = normalize_nfc(str(v))
        return "text", out

    sample = non_blank[:300]

    # 1. Pure boolean check
    bool_cnt = sum(1 for _, v in sample if isinstance(v, bool))
    if bool_cnt == len(sample):
        out_b: List[Any] = [None] * len(raw_values)
        for idx, v in non_blank:
            out_b[idx] = 1 if v else 0
        return "boolean", out_b

    # 2. Pure time-of-day column (e.g. "Giờ" with 0<=float<1, "HH:MM:SS", or Excel datetimes)
    is_time_header = bool(_TIME_COL_RE.search(col_name))
    is_date_header = bool(_DATE_COL_RE.search(col_name)) and not re.search(r"s[oố][\s_]*ng[aà]y", col_name, re.I)

    if is_time_header and not is_date_header:
        time_parsed: List[Tuple[int, str]] = []
        time_ok = 0
        for idx, v in sample:
            if isinstance(v, str) and re.match(r"^\d{1,2}:\d{2}(?::\d{2})?$", v.strip()):
                time_ok += 1
            elif isinstance(v, float) and 0 <= v < 1.0:
                time_ok += 1
            else:
                d_iso, t_iso = parse_date_value(
                    v,
                    default_year=row_years[idx],
                    allow_unix_ts=True,
                    lunar_cal=lunar_cal,
                    anchor_date=_anchor(idx),
                )
                if t_iso is not None or d_iso is not None:
                    time_ok += 1
        if time_ok / len(sample) >= 0.7:
            out_t: List[Any] = [None] * len(raw_values)
            has_date_part = False
            for idx, v in non_blank:
                if isinstance(v, str) and re.match(r"^\d{1,2}:\d{2}(?::\d{2})?$", v.strip()):
                    parts = v.strip().split(":")
                    hh, mm = int(parts[0]), int(parts[1])
                    ss = int(parts[2]) if len(parts) > 2 else 0
                    out_t[idx] = f"{hh:02d}:{mm:02d}:{ss:02d}"
                elif isinstance(v, float) and 0 <= v < 1.0:
                    secs = round(v * 86400)
                    hh, rem = divmod(secs, 3600)
                    mm, ss = divmod(rem, 60)
                    out_t[idx] = f"{int(hh):02d}:{int(mm):02d}:{int(ss):02d}"
                else:
                    d_iso, t_iso = parse_date_value(
                        v,
                        default_year=row_years[idx],
                        allow_unix_ts=True,
                        lunar_cal=lunar_cal,
                        anchor_date=_anchor(idx),
                    )
                    if d_iso and t_iso:
                        has_date_part = True
                        out_t[idx] = f"{d_iso} {t_iso}"
                    elif d_iso:
                        has_date_part = True
                        out_t[idx] = d_iso
                    elif t_iso:
                        out_t[idx] = t_iso
                    else:
                        out_t[idx] = normalize_nfc(str(v))
            return ("datetime" if has_date_part else "time"), out_t

    # 3. Date / Datetime column check (never coerce pure numeric serials on non-date/money cols)
    is_qty_col_hdr = bool(_QTY_COL_RE.search(col_name))
    is_money_or_qty = bool(_MONEY_COL_RE.search(col_name) or is_qty_col_hdr)
    explicit_date_cnt = 0
    for idx, v in sample:
        if isinstance(v, (dt.date, dt.datetime)):
            explicit_date_cnt += 1
        elif isinstance(v, str) and not re.match(r"^\s*\d+(?:\.\d+)?\s*$", v):
            d_iso, _ = parse_date_value(
                v,
                default_year=row_years[idx],
                allow_unix_ts=is_date_header,
                lunar_cal=lunar_cal,
                anchor_date=_anchor(idx),
            )
            if d_iso is not None:
                explicit_date_cnt += 1

    allow_serial_dates = (is_date_header and not is_qty_col_hdr) or (
        (not is_money_or_qty) and (is_time_header or explicit_date_cnt > 0)
    )
    date_ok = 0
    date_has_time = False
    if allow_serial_dates:
        for idx, v in sample:
            d_iso, t_iso = parse_date_value(
                v,
                default_year=row_years[idx],
                allow_unix_ts=is_date_header,
                lunar_cal=lunar_cal,
                anchor_date=_anchor(idx),
            )
            if d_iso is not None:
                date_ok += 1
                if t_iso is not None:
                    date_has_time = True
    date_ratio = date_ok / len(sample)
    if allow_serial_dates and (date_ratio >= 0.8 or (is_date_header and date_ratio >= 0.5)):
        out_d: List[Any] = [None] * len(raw_values)
        for idx, v in non_blank:
            d_iso, t_iso = parse_date_value(
                v,
                default_year=row_years[idx],
                allow_unix_ts=is_date_header,
                lunar_cal=lunar_cal,
                anchor_date=_anchor(idx),
            )
            if d_iso and t_iso:
                out_d[idx] = f"{d_iso} {t_iso}"
                date_has_time = True
            elif d_iso:
                out_d[idx] = d_iso
            else:
                out_d[idx] = normalize_nfc(str(v))
        return ("datetime" if date_has_time else "date"), out_d

    # 4. Money / Numeric column check (supporting slang ONLY on explicit money cols + '-' dash sentinels)
    is_money_col = bool(_MONEY_COL_RE.search(col_name) or re.fullmatch(r"t\.?t\.?", normalize_nfc(col_name), re.IGNORECASE))
    dot_thousands = _infer_dot_thousands(col_name, [v for _, v in sample])
    non_dash_sample = [
        (idx, v)
        for idx, v in sample
        if not (isinstance(v, str) and normalize_nfc(v) in {"-", "–", "—"})
    ]
    num_ok = 0
    for _, v in non_dash_sample:
        if _parse_vn_number(v, dot_thousands, allow_slang_money=is_money_col) is not None:
            num_ok += 1
    if non_dash_sample and num_ok / len(non_dash_sample) >= 0.8:
        out_n: List[Any] = [None] * len(raw_values)
        all_ints = True
        non_dash_total = 0
        for idx, v in non_blank:
            if isinstance(v, str) and normalize_nfc(v) in {"-", "–", "—"}:
                out_n[idx] = None
                continue
            non_dash_total += 1
            parsed = _parse_vn_number(v, dot_thousands, allow_slang_money=is_money_col)
            if parsed is not None:
                out_n[idx] = parsed
                if isinstance(parsed, float) and not parsed.is_integer():
                    all_ints = False
            else:
                all_ints = False
                out_n[idx] = None
        valid_parsed = sum(1 for x in out_n if x is not None)
        if non_dash_total > 0 and valid_parsed / non_dash_total >= 0.85:
            if all_ints:
                out_n = [int(x) if x is not None else None for x in out_n]
                return "integer", out_n
            return "real", out_n

    # 5. Quantity / Duration with trailing unit (e.g. '3 chai', '2 gói', '13h', mixed with '5,5' or '3')
    # Never strip units off alphanumeric identifiers like '1C25MAA' — require known measurement unit!
    is_qty_or_hour_col = bool((_QTY_COL_RE.search(col_name) or _HOUR_COL_RE.search(col_name)) and not is_money_col)
    non_dash_q_sample = [
        (idx, v)
        for idx, v in sample
        if not (isinstance(v, str) and normalize_nfc(v) in {"-", "–", "—"})
    ]
    qty_ok = 0
    for _, v in non_dash_q_sample:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            qty_ok += 1
        elif isinstance(v, str):
            s_v = normalize_nfc(v)
            if _parse_vn_number(s_v, False) is not None:
                qty_ok += 1
            else:
                m_q = _QTY_UNIT_RE.match(s_v)
                if m_q and (is_qty_or_hour_col or _KNOWN_MEAS_UNIT_RE.match(m_q.group(2))):
                    qty_ok += 1
    if non_dash_q_sample and ((is_qty_or_hour_col and qty_ok / len(non_dash_q_sample) >= 0.7) or ((not is_money_col) and qty_ok / len(non_dash_q_sample) >= 0.9)):
        out_q: List[Any] = [None] * len(raw_values)
        all_ints = True
        non_dash_q_total = 0
        for idx, v in non_blank:
            if isinstance(v, str) and normalize_nfc(v) in {"-", "–", "—"}:
                out_q[idx] = None
                continue
            non_dash_q_total += 1
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                num_q: int | float = int(v) if isinstance(v, float) and v.is_integer() else v
                out_q[idx] = num_q
                if isinstance(num_q, float):
                    all_ints = False
            else:
                s_v = normalize_nfc(str(v))
                num_direct = _parse_vn_number(s_v, False)
                if num_direct is not None:
                    out_q[idx] = num_direct
                    if isinstance(num_direct, float) and not num_direct.is_integer():
                        all_ints = False
                else:
                    m_q = _QTY_UNIT_RE.match(s_v)
                    if m_q and (is_qty_or_hour_col or _KNOWN_MEAS_UNIT_RE.match(m_q.group(2))):
                        fval = float(m_q.group(1).replace(",", "."))
                        if fval.is_integer():
                            out_q[idx] = int(fval)
                        else:
                            out_q[idx] = fval
                            all_ints = False
        if non_dash_q_total > 0 and sum(1 for x in out_q if x is not None) / non_dash_q_total >= 0.85:
            return ("integer" if all_ints else "real"), out_q

    # 6. Default: NFC-normalized stripped text
    out_txt: List[Any] = [None] * len(raw_values)
    for idx, v in non_blank:
        if isinstance(v, float) and v.is_integer():
            out_txt[idx] = str(int(v))
        else:
            out_txt[idx] = normalize_nfc(str(v))
    return "text", out_txt


def _is_binary_blob_value(v: Any) -> bool:
    """Detect raw binary bytes or hex/JPEG BLOB payloads so they never bloat LLM prompts."""
    if isinstance(v, (bytes, bytearray, memoryview)):
        return True
    if not isinstance(v, str):
        return False
    s = v.strip()
    if s.startswith(("b'\\x", 'b"\\x', "\\xff\\xd8", "\\x89PNG")):
        return True
    if len(s) > 180 and ("\\x" in s[:80] or " " not in s[:100]):
        return True
    return False


def _build_column_profiles(
    conn: sqlite3.Connection,
    table_name: str,
    raw_headers: Sequence[str],
    sql_headers: Sequence[str],
    col_types: Sequence[str],
) -> List[ColumnProfile]:
    cur = conn.cursor()
    profiles: List[ColumnProfile] = []
    for raw_h, sql_h, dtype in zip(raw_headers, sql_headers, col_types):
        q_col = quote_ident(sql_h)
        q_tbl = quote_ident(table_name)
        null_cnt = cur.execute(
            build_select(q_tbl, "COUNT(*)", where_expr=f"{q_col} IS NULL")
        ).fetchone()[0]
        dist_cnt = cur.execute(
            build_select(q_tbl, f"COUNT(DISTINCT {q_col})", where_expr=f"{q_col} IS NOT NULL")
        ).fetchone()[0]
        top_rows = cur.execute(
            build_select(
                q_tbl,
                f"{q_col}, COUNT(*) AS c",
                where_expr=f"{q_col} IS NOT NULL",
                group_by_expr=q_col,
                order_by_expr="c DESC",
                limit_expr=12,
            )
        ).fetchall()
        safe_top = [
            ("<binary>" if _is_binary_blob_value(r[0]) else r[0], r[1])
            for r in top_rows
        ]
        samples = [v for v, _ in safe_top[:5] if v != "<binary>"]
        profiles.append(
            ColumnProfile(
                raw_name=raw_h,
                sql_name=sql_h,
                inferred_type=dtype,
                null_count=null_cnt,
                distinct_count=dist_cnt,
                top_values=safe_top,
                sample_values=samples,
            )
        )
    return profiles


@dataclass
class _ParsedRegionChunk:
    """Normalized parsed representation of one sheet/region before workbook/cross-file grouping."""

    file_name: str
    base_stem: str
    sheet_name: str
    region_title: Optional[str]
    headers: List[str]
    sql_cols: List[str]
    rows: List[List[Any]]
    row_years: List[Optional[int]]
    kv_meta: Dict[str, str]
    banner_notes: List[str]
    dropped_summary: int
    ffilled: int


def _uniquify_sql_cols(headers: Sequence[str]) -> Tuple[List[str], Dict[str, str]]:
    sql_cols: List[str] = []
    used_sql: set[str] = set()
    raw_to_sql: Dict[str, str] = {}
    for idx, rh in enumerate(headers):
        base = to_sql_identifier(rh, fallback=f"col_{idx+1}")
        cand = base
        k = 2
        while cand in used_sql:
            cand = f"{base}_{k}"
            k += 1
        used_sql.add(cand)
        sql_cols.append(cand)
        raw_to_sql[rh] = cand
    return sql_cols, raw_to_sql


def _header_jaccard(sql_cols_a: Sequence[str], sql_cols_b: Sequence[str]) -> float:
    sa, sb = set(sql_cols_a), set(sql_cols_b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)

