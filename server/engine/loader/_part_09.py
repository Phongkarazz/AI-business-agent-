from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def load_business_workspace(
    business_dir: str | pathlib.Path,
    cache_dir: Optional[str | pathlib.Path] = None,
    force_rebuild: bool = False,
    lunar_cal: Optional[SolarLunarCalendar] = None,
) -> BusinessWorkspace:
    """
    Ingest ALL data files (SQLite, XLSX, CSV — including hybrid SQLite + Excel workspaces,
    multi-region sheets, merged hierarchical headers, schema drift, and multi-sheet workbooks)
    into a clean, normalized read-queryable SQLite database + schema profile.
    """
    bdir = pathlib.Path(business_dir)
    if lunar_cal is None:
        lunar_cal = _discover_lunar_calendar(bdir)
    business_id = bdir.name
    readme_path = bdir / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

    data_files = sorted(
        f for f in bdir.iterdir()
        if f.is_file() and not f.name.startswith(".") and f.name != "README.md"
    )
    sqlite_files = [f for f in data_files if f.suffix.lower() in {".sqlite", ".db"}]
    tabular_files = [f for f in data_files if f.suffix.lower() in {".csv", ".xlsx"}]

    out_dir = pathlib.Path(cache_dir) if cache_dir else pathlib.Path(tempfile.gettempdir()) / "datamate_cache"
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / f"{business_id}.sqlite"
    manifest_path = out_dir / f"{business_id}.manifest.json"
    current_fp = _compute_workspace_fingerprint(bdir, data_files, readme_text)

    def _read_manifest() -> Optional[Dict[str, Any]]:
        if force_rebuild or not db_path.exists() or db_path.stat().st_size <= 0 or not manifest_path.exists():
            return None
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if data.get("fingerprint") == current_fp:
                return data
        except Exception:
            return None
        return None

    def _write_manifest(source_kind_val: str, profs: Dict[str, TableProfile]) -> None:
        try:
            table_meta = {
                tn: {
                    "raw_name": tp.raw_name,
                    "source_files": tp.source_files,
                    "notes": tp.notes,
                }
                for tn, tp in profs.items()
            }
            manifest_path.write_text(
                json.dumps(
                    {
                        "fingerprint": current_fp,
                        "business_id": business_id,
                        "source_kind": source_kind_val,
                        "table_meta": table_meta,
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    cached_manifest = _read_manifest()
    if cached_manifest is not None:
        default_kind = "sqlite_normalized" if (sqlite_files and not tabular_files) else (
            "hybrid_sqlite_tabular" if (sqlite_files and tabular_files) else "tabular_files"
        )
        saved_kind = str(cached_manifest.get("source_kind") or default_kind)
        try:
            profiles = _profile_existing_sqlite(
                db_path,
                source_files=[normalize_nfc(f.name) for f in (sqlite_files + tabular_files)],
                notes=[f"{saved_kind}_cached"],
                saved_table_meta=cached_manifest.get("table_meta"),
            )
            if profiles:
                return BusinessWorkspace(
                    business_id=business_id,
                    business_dir=bdir,
                    db_path=db_path,
                    readme_text=readme_text,
                    tables=profiles,
                    source_kind=saved_kind,
                )
        except sqlite3.Error:
            pass

    # Pure SQLite workspace shortcut (preserves source_kind="sqlite_normalized")
    if sqlite_files and not tabular_files:
        if db_path.exists():
            db_path.unlink()
        dest_conn = sqlite3.connect(db_path)
        used_sqlite_names: set[str] = set()
        profiles: Dict[str, TableProfile] = {}
        try:
            for db_file in sqlite_files:
                profs = _ingest_sqlite_normalized(
                    db_file,
                    dest_conn=dest_conn,
                    used_table_names=used_sqlite_names,
                    lunar_cal=lunar_cal,
                )
                profiles.update(profs)
        finally:
            dest_conn.close()
        _write_manifest("sqlite_normalized", profiles)
        return BusinessWorkspace(
            business_id=business_id,
            business_dir=bdir,
            db_path=db_path,
            readme_text=readme_text,
            tables=profiles,
            source_kind="sqlite_normalized",
        )

    # Parse tabular files into candidate logical groups (respecting multi-region sheets & schema drift)
    candidate_groups: List[Dict[str, Any]] = []  # {"logical_name": str, "chunks": List[_ParsedRegionChunk], "union_sql_cols": List[str]}

    for fpath in tabular_files:
        fname_nfc = normalize_nfc(fpath.name)
        base_stem = _strip_split_stem(pathlib.Path(fname_nfc).stem)
        file_year = _extract_year_hint(fname_nfc)

        if fpath.suffix.lower() == ".csv":
            raw_rows = read_csv_rows(fpath)
            for reg_title, reg_rows, reg_merges in _split_horizontal_regions(raw_rows, []):
                parsed = _parse_raw_sheet_v2(reg_rows, sheet_year=file_year, merges=reg_merges)
                if not parsed:
                    continue
                headers, body, row_years, dropped_sum, ffilled, kv_meta, banner_notes = parsed
                sql_cols, _ = _uniquify_sql_cols(headers)
                chunk = _ParsedRegionChunk(
                    file_name=fname_nfc,
                    base_stem=base_stem,
                    sheet_name="",
                    region_title=reg_title,
                    headers=headers,
                    sql_cols=sql_cols,
                    rows=body,
                    row_years=row_years,
                    kv_meta=kv_meta,
                    banner_notes=banner_notes,
                    dropped_summary=dropped_sum,
                    ffilled=ffilled,
                )
                candidate_groups.append(
                    {
                        "logical_name": reg_title or base_stem,
                        "chunks": [chunk],
                        "union_sql_cols": list(sql_cols),
                    }
                )

        elif fpath.suffix.lower() == ".xlsx":
            sheets_with_merges = read_xlsx_sheets_with_merges(fpath)
            wb_chunks: List[_ParsedRegionChunk] = []
            for sname, (raw_rows, merges) in sheets_with_merges.items():
                syear = _extract_year_hint(sname) or file_year
                for reg_title, reg_rows, reg_merges in _split_horizontal_regions(raw_rows, merges):
                    parsed = _parse_raw_sheet_v2(reg_rows, sheet_year=syear, merges=reg_merges)
                    if parsed is None:
                        continue
                    headers, body, row_years, dropped_sum, ffilled, kv_meta, banner_notes = parsed
                    sql_cols, _ = _uniquify_sql_cols(headers)
                    wb_chunks.append(
                        _ParsedRegionChunk(
                            file_name=fname_nfc,
                            base_stem=base_stem,
                            sheet_name=sname,
                            region_title=reg_title,
                            headers=headers,
                            sql_cols=sql_cols,
                            rows=body,
                            row_years=row_years,
                            kv_meta=kv_meta,
                            banner_notes=banner_notes,
                            dropped_summary=dropped_sum,
                            ffilled=ffilled,
                        )
                    )

            if not wb_chunks:
                continue

            # Cluster chunks WITHIN this workbook by (region_title, compatible normalized columns)
            wb_clusters: List[Dict[str, Any]] = []
            for ch in wb_chunks:
                matched_cl = None
                for cl in wb_clusters:
                    if (cl["region_title"] or "") != (ch.region_title or ""):
                        continue
                    if _header_jaccard(cl["union_sql_cols"], ch.sql_cols) >= 0.75:
                        matched_cl = cl
                        break
                if matched_cl is None:
                    wb_clusters.append(
                        {
                            "region_title": ch.region_title,
                            "chunks": [ch],
                            "union_sql_cols": list(ch.sql_cols),
                        }
                    )
                else:
                    matched_cl["chunks"].append(ch)
                    for sc in ch.sql_cols:
                        if sc not in matched_cl["union_sql_cols"]:
                            matched_cl["union_sql_cols"].append(sc)

            for cl in wb_clusters:
                cl_chunks: List[_ParsedRegionChunk] = cl["chunks"]
                cl_sheets = list(dict.fromkeys(c.sheet_name for c in cl_chunks if c.sheet_name))
                reg_t = cl["region_title"]
                if reg_t:
                    logical_name = reg_t
                elif len(wb_clusters) == 1:
                    if len(cl_sheets) == 1 and cl_sheets[0].lower() not in {"sheet1", "sheet 1", "data"} and len(tabular_files) == 1 and not sqlite_files:
                        logical_name = cl_sheets[0]
                    else:
                        logical_name = base_stem
                elif len(cl_sheets) >= 2:
                    common_pref = _derive_common_sheet_prefix(cl_sheets)
                    logical_name = common_pref if common_pref else base_stem
                else:
                    logical_name = cl_sheets[0] if cl_sheets else base_stem

                candidate_groups.append(
                    {
                        "logical_name": logical_name,
                        "chunks": cl_chunks,
                        "union_sql_cols": list(cl["union_sql_cols"]),
                    }
                )

    # Cross-file schema-drift merging across candidate groups with identical logical SQL name and Jaccard >= 0.70
    merged_groups: List[Dict[str, Any]] = []
    for cand in candidate_groups:
        cand_sql_name = to_sql_identifier(cand["logical_name"], fallback="table")
        matched_mg = None
        for mg in merged_groups:
            if mg["sql_name"] != cand_sql_name:
                continue
            if _header_jaccard(mg["union_sql_cols"], cand["union_sql_cols"]) >= 0.70:
                matched_mg = mg
                break
        if matched_mg is None:
            merged_groups.append(
                {
                    "logical_name": cand["logical_name"],
                    "sql_name": cand_sql_name,
                    "chunks": list(cand["chunks"]),
                    "union_sql_cols": list(cand["union_sql_cols"]),
                }
            )
        else:
            matched_mg["chunks"].extend(cand["chunks"])
            for sc in cand["union_sql_cols"]:
                if sc not in matched_mg["union_sql_cols"]:
                    matched_mg["union_sql_cols"].append(sc)

    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    profiles = {}
    used_table_names: set[str] = set()
    try:
        # Step A: Always ingest any SQLite databases present alongside tabular files
        for db_file in sqlite_files:
            profs = _ingest_sqlite_normalized(
                db_file,
                dest_conn=conn,
                used_table_names=used_table_names,
                lunar_cal=lunar_cal,
            )
            profiles.update(profs)

        # Step B: Ingest merged tabular groups into the same unified SQLite database
        for mg in merged_groups:
            payload = _merge_chunks_to_group_payload(mg["logical_name"], mg["chunks"])
            t_base = mg["sql_name"]
            t_name = t_base
            k = 2
            while t_name in used_table_names:
                t_name = f"{t_base}_{k}"
                k += 1
            used_table_names.add(t_name)

            prof = _create_table_from_parsed(
                conn=conn,
                table_name=t_name,
                raw_table_name=payload["raw_name"],
                headers=payload["headers"],
                rows=payload["rows"],
                row_years=payload["row_years"],
                source_files=payload["sources"],
                notes=payload["notes"],
                lunar_cal=lunar_cal,
            )
            profiles[t_name] = prof
    finally:
        conn.close()

    source_kind_final = "hybrid_sqlite_tabular" if sqlite_files else "tabular_files"
    _write_manifest(source_kind_final, profiles)
    return BusinessWorkspace(
        business_id=business_id,
        business_dir=bdir,
        db_path=db_path,
        readme_text=readme_text,
        tables=profiles,
        source_kind=source_kind_final,
    )

