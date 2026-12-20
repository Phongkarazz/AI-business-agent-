from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _create_table_from_parsed(
    conn: sqlite3.Connection,
    table_name: str,
    raw_table_name: str,
    headers: List[str],
    rows: List[List[Any]],
    row_years: List[Optional[int]],
    source_files: List[str],
    notes: List[str],
    lunar_cal: Optional[SolarLunarCalendar] = None,
) -> TableProfile:
    sql_cols, raw_to_sql = _uniquify_sql_cols(headers)

    # Transpose & normalize column by column (with row-level date anchor & bare lunar calendar resolution)
    eff_row_years, row_anchor_dates = _prescan_row_date_anchors(headers, rows, row_years)
    col_types: List[str] = []
    norm_cols: List[List[Any]] = []
    n_rows = len(rows)
    for col_idx, rh in enumerate(headers):
        col_vals = [rows[r][col_idx] for r in range(n_rows)]
        dtype, norm_vals = _normalize_column_values(
            rh,
            col_vals,
            eff_row_years,
            lunar_cal=lunar_cal,
            row_anchor_dates=row_anchor_dates,
        )
        col_types.append(dtype)
        norm_cols.append(norm_vals)

    norm_rows = [tuple(norm_cols[c][r] for c in range(len(headers))) for r in range(n_rows)]

    # Deduplicate exact duplicates ONLY if an explicit order/voucher ID column exists (Rulebook §7/§8)
    # Exclude synthetic provenance columns (source_sheet, source_file) so overlapping dumps dedup cleanly
    provenance_indices = {idx for idx, sc in enumerate(sql_cols) if sc in {"source_sheet", "_source_sheet", "source_file", "_source_file"}}
    has_order_id = any(
        _ORDER_ID_COL_RE.search(h) and any(not _is_blank(rows[r][c]) for r in range(min(20, n_rows)))
        for c, h in enumerate(headers)
    )
    if has_order_id and n_rows > 0:
        deduped: List[Tuple[Any, ...]] = []
        seen_rows: set[Tuple[Any, ...]] = set()
        for row_tup in norm_rows:
            if provenance_indices:
                dedup_key = tuple(v for idx, v in enumerate(row_tup) if idx not in provenance_indices)
            else:
                dedup_key = row_tup
            if dedup_key not in seen_rows:
                seen_rows.add(dedup_key)
                deduped.append(row_tup)
        dropped_dup = len(norm_rows) - len(deduped)
        if dropped_dup:
            notes.append(f"deduped_order_rows={dropped_dup}")
        norm_rows = deduped

    sqlite_type_map = {
        "integer": "INTEGER",
        "boolean": "INTEGER",
        "real": "REAL",
        "date": "TEXT",
        "datetime": "TEXT",
        "time": "TEXT",
        "text": "TEXT",
    }
    col_defs = ", ".join(f'"{sc}" {sqlite_type_map[dt_]}' for sc, dt_ in zip(sql_cols, col_types))
    conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
    conn.execute(f'CREATE TABLE "{table_name}" ({col_defs})')
    if norm_rows:
        conn.executemany(build_insert(table_name, len(sql_cols)), norm_rows)
    conn.commit()

    col_profiles = _build_column_profiles(conn, table_name, headers, sql_cols, col_types)
    _create_table_indexes(conn, table_name, col_profiles, len(norm_rows))

    # Bridge profiler hints for Phase 2 (compound expressions & wide day matrices)
    compound_cols: List[str] = []
    day_header_count = 0
    for rh, cp in zip(headers, col_profiles):
        if normalize_nfc(rh).isdigit() and 1 <= int(normalize_nfc(rh)) <= 31:
            day_header_count += 1
        if cp.inferred_type == "text":
            comp_hits = 0
            for sval, _cnt in cp.top_values:
                if isinstance(sval, str) and (_COMPOUND_PLUS_RE.search(sval) or _COMPOUND_TIER_PRICE_RE.search(sval)):
                    comp_hits += 1
            if comp_hits >= 1:
                compound_cols.append(cp.sql_name)
    if compound_cols:
        notes.append(f"compound_cols={','.join(compound_cols[:4])}")
    if day_header_count >= 20:
        notes.append("wide_day_matrix=true")

    return TableProfile(
        table_name=table_name,
        raw_name=raw_table_name,
        source_files=source_files,
        row_count=len(norm_rows),
        columns=col_profiles,
        raw_to_sql=raw_to_sql,
        notes=notes,
    )


def _infer_cached_sqlite_col_type(
    conn: sqlite3.Connection,
    table_name: str,
    col_name: str,
    declared_type: str,
) -> str:
    st = (declared_type or "").upper()
    if "BOOL" in st:
        return "boolean"
    if "INT" in st:
        return "integer"
    if any(k in st for k in ("REAL", "FLOA", "DOUB", "NUM", "DEC")):
        return "real"

    if _DATE_COL_RE.search(col_name) or _TIME_COL_RE.search(col_name):
        rows = conn.execute(
            f'SELECT "{col_name}" FROM "{table_name}" WHERE "{col_name}" IS NOT NULL LIMIT 30'
        ).fetchall()
        vals = [str(r[0]) for r in rows]
        if vals:
            if all(re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", v) for v in vals):
                return "datetime"
            if all(re.match(r"^\d{4}-\d{2}-\d{2}$", v) for v in vals):
                return "date"
            if all(re.match(r"^\d{2}:\d{2}:\d{2}$", v) for v in vals):
                return "time"
    return "text"


def _profile_existing_sqlite(
    db_path: pathlib.Path,
    source_files: List[str],
    notes: Optional[List[str]] = None,
    saved_table_meta: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, TableProfile]:
    """Profile an already-built clean SQLite database read-only, restoring saved metadata if available."""
    uri = f"file:{db_path.resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    meta_map = saved_table_meta or {}
    try:
        tbl_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        profiles: Dict[str, TableProfile] = {}
        for (tname,) in tbl_rows:
            row_cnt = conn.execute(build_select(quote_ident(tname), "COUNT(*)")).fetchone()[0]
            pragma = conn.execute(f'PRAGMA table_info("{tname}")').fetchall()
            raw_headers = [r[1] for r in pragma]
            col_types = [
                _infer_cached_sqlite_col_type(conn, tname, r[1], r[2])
                for r in pragma
            ]
            col_profiles = _build_column_profiles(conn, tname, raw_headers, raw_headers, col_types)
            tmeta = meta_map.get(tname, {})
            profiles[tname] = TableProfile(
                table_name=tname,
                raw_name=tmeta.get("raw_name") or tname,
                source_files=list(tmeta.get("source_files") or source_files),
                row_count=row_cnt,
                columns=col_profiles,
                raw_to_sql={h: h for h in raw_headers},
                notes=list(tmeta.get("notes") or notes or []),
            )
        return profiles
    finally:
        conn.close()


def _ingest_sqlite_normalized(
    source_sqlite: pathlib.Path,
    dest_db: Optional[pathlib.Path] = None,
    *,
    dest_conn: Optional[sqlite3.Connection] = None,
    used_table_names: Optional[set[str]] = None,
    lunar_cal: Optional[SolarLunarCalendar] = None,
) -> Dict[str, TableProfile]:
    """Copy a raw SQLite database into cache, normalizing messy date/number/NFC text columns."""
    if lunar_cal is None:
        lunar_cal = _discover_lunar_calendar(source_sqlite.parent)
    owns_dest = dest_conn is None
    if owns_dest:
        assert dest_db is not None
        if dest_db.exists():
            dest_db.unlink()
        dest_conn = sqlite3.connect(dest_db)
    assert dest_conn is not None
    used_names = used_table_names if used_table_names is not None else set()

    uri = f"file:{source_sqlite.resolve()}?mode=ro"
    src_conn = sqlite3.connect(uri, uri=True)
    sqlite_type_map = {
        "integer": "INTEGER",
        "boolean": "INTEGER",
        "real": "REAL",
        "date": "TEXT",
        "datetime": "TEXT",
        "time": "TEXT",
        "text": "TEXT",
    }
    try:
        tbl_rows = src_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        profiles: Dict[str, TableProfile] = {}
        src_label = normalize_nfc(source_sqlite.name)
        src_prefix = to_sql_identifier(source_sqlite.stem, fallback="db")
        for (tname,) in tbl_rows:
            pragma = src_conn.execute(f'PRAGMA table_info("{tname}")').fetchall()
            headers = [r[1] for r in pragma]
            declared = [(r[2] or "").upper() for r in pragma]
            raw_rows = src_conn.execute(build_select(quote_ident(tname), "*")).fetchall()
            n_rows = len(raw_rows)

            col_types: List[str] = []
            norm_cols: List[List[Any]] = []
            norm_notes: List[str] = ["sqlite_normalized"]
            norm_year_hints, row_anchor_dates = _prescan_row_date_anchors(headers, raw_rows)

            for c_idx, (col_name, decl) in enumerate(zip(headers, declared)):
                col_vals = [raw_rows[r][c_idx] for r in range(n_rows)]
                is_declared_int = "INT" in decl
                is_declared_real = any(k in decl for k in ("REAL", "FLOA", "DOUB", "NUM", "DEC"))
                is_declared_bool = "BOOL" in decl
                is_date_hdr = bool(_DATE_COL_RE.search(col_name))
                is_id_text_hdr = bool(_ID_TEXT_COL_RE.search(col_name) or _PHONE_COL_RE.search(col_name))
                has_str = any(isinstance(v, str) for v in col_vals[:300] if v is not None)

                if is_declared_bool and not has_str:
                    col_types.append("boolean")
                    norm_cols.append([None if v is None else (1 if v else 0) for v in col_vals])
                elif is_declared_int and not has_str and not is_date_hdr and not is_id_text_hdr:
                    col_types.append("integer")
                    norm_cols.append(col_vals)
                elif is_declared_real and not has_str and not is_date_hdr and not is_id_text_hdr:
                    col_types.append("real")
                    norm_cols.append(col_vals)
                else:
                    dtype, norm_vals = _normalize_column_values(
                        col_name,
                        col_vals,
                        norm_year_hints,
                        lunar_cal=lunar_cal,
                        row_anchor_dates=row_anchor_dates,
                    )
                    col_types.append(dtype)
                    norm_cols.append(norm_vals)

            out_tname = tname
            if out_tname in used_names:
                out_tname = f"{src_prefix}_{tname}"
            k = 2
            while out_tname in used_names:
                out_tname = f"{tname}_{k}"
                k += 1
            used_names.add(out_tname)

            norm_rows = [tuple(norm_cols[c][r] for c in range(len(headers))) for r in range(n_rows)]
            col_defs = ", ".join(f'"{h}" {sqlite_type_map[dt_]}' for h, dt_ in zip(headers, col_types))
            dest_conn.execute(f'DROP TABLE IF EXISTS "{out_tname}"')
            dest_conn.execute(f'CREATE TABLE "{out_tname}" ({col_defs})')
            if norm_rows:
                dest_conn.executemany(build_insert(out_tname, len(headers)), norm_rows)
            dest_conn.commit()

            col_profiles = _build_column_profiles(dest_conn, out_tname, headers, headers, col_types)
            _create_table_indexes(dest_conn, out_tname, col_profiles, n_rows)
            profiles[out_tname] = TableProfile(
                table_name=out_tname,
                raw_name=tname,
                source_files=[src_label],
                row_count=n_rows,
                columns=col_profiles,
                raw_to_sql={h: h for h in headers},
                notes=norm_notes,
            )
        return profiles
    finally:
        src_conn.close()
        if owns_dest:
            dest_conn.close()


def _compute_workspace_fingerprint(
    bdir: pathlib.Path,
    data_files: Sequence[pathlib.Path],
    readme_text: str,
) -> str:
    """Compute a deterministic fingerprint over all non-hidden source files and README in a workspace."""
    items = []
    for fpath in sorted(data_files, key=lambda p: p.name):
        try:
            st = fpath.stat()
            items.append([normalize_nfc(fpath.name), int(st.st_size), int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)))])
        except OSError:
            items.append([normalize_nfc(fpath.name), -1, -1])
    payload = json.dumps({"v": 6, "readme": readme_text, "files": items}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

