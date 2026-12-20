from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _merge_chunks_to_group_payload(
    logical_name: str,
    chunks: Sequence[_ParsedRegionChunk],
) -> Dict[str, Any]:
    """
    Merge compatible chunks (potentially with schema drift, reordered columns,
    distinguishing pre-header metadata, and multi-sheet entity provenance) into
    a unified table payload ready for `_create_table_from_parsed`.
    """
    # Build ordered union of columns matched cleanly by normalized sql_name
    union_headers: List[str] = []
    union_sql_cols: List[str] = []
    sql_to_union_idx: Dict[str, int] = {}

    # Seed column order from widest chunk (ties broken by earliest)
    ordered_chunks = sorted(range(len(chunks)), key=lambda i: (-len(chunks[i].headers), i))
    for ch_idx in ordered_chunks:
        ch = chunks[ch_idx]
        for rh, sc in zip(ch.headers, ch.sql_cols):
            if sc not in sql_to_union_idx:
                sql_to_union_idx[sc] = len(union_headers)
                union_headers.append(rh)
                union_sql_cols.append(sc)

    union_schema_sigs = {tuple(ch.sql_cols) for ch in chunks}
    has_schema_drift = len(union_schema_sigs) > 1

    # Detect metadata keys across chunks to promote to real columns if multi-chunk varying
    promoted_meta_keys: List[Tuple[str, str]] = []  # (raw_key_label, sql_key)
    all_meta_raw_keys: Dict[str, str] = {}
    for ch in chunks:
        for mk in ch.kv_meta:
            msql = to_sql_identifier(mk, fallback="meta")
            if msql not in all_meta_raw_keys and msql not in sql_to_union_idx:
                all_meta_raw_keys[msql] = mk

    if len(chunks) >= 2:
        for msql, mk_raw in all_meta_raw_keys.items():
            vals = {ch.kv_meta.get(k) for ch in chunks for k in ch.kv_meta if to_sql_identifier(k, fallback="meta") == msql}
            vals.discard(None)
            vals.discard("")
            if len(vals) >= 2:
                promoted_meta_keys.append((mk_raw, msql))
                sql_to_union_idx[msql] = len(union_headers)
                union_headers.append(mk_raw)
                union_sql_cols.append(msql)

    distinct_sheets = {ch.sheet_name for ch in chunks if ch.sheet_name}
    inject_source_sheet = len(chunks) >= 2 and len(distinct_sheets) >= 2 and "_source_sheet" not in sql_to_union_idx
    if inject_source_sheet:
        sql_to_union_idx["_source_sheet"] = len(union_headers)
        union_headers.append("_source_sheet")
        union_sql_cols.append("_source_sheet")

    total_width = len(union_headers)
    merged_rows: List[List[Any]] = []
    merged_years: List[Optional[int]] = []
    sources: List[str] = []
    dropped_summary = 0
    ffilled = 0
    banner_notes: List[str] = []
    seen_banners: set[str] = set()
    single_meta_notes: Dict[str, str] = {}

    for ch in chunks:
        col_dest = [sql_to_union_idx[sc] for sc in ch.sql_cols]
        extra_meta_vals: Dict[int, str] = {}
        for mk_raw, msql in promoted_meta_keys:
            mval = next((v for k, v in ch.kv_meta.items() if to_sql_identifier(k, fallback="meta") == msql and v), None)
            if mval is not None:
                extra_meta_vals[sql_to_union_idx[msql]] = mval
        src_sheet_idx = sql_to_union_idx.get("_source_sheet")

        for r in ch.rows:
            out_r = [None] * total_width
            for src_i, dst_i in enumerate(col_dest):
                if src_i < len(r):
                    out_r[dst_i] = r[src_i]
            for m_idx, mval in extra_meta_vals.items():
                out_r[m_idx] = mval
            if src_sheet_idx is not None:
                out_r[src_sheet_idx] = ch.sheet_name
            merged_rows.append(out_r)

        merged_years.extend(ch.row_years)
        src_lbl = f"{ch.file_name}[{ch.sheet_name}]" if ch.sheet_name and len(distinct_sheets) > 1 else ch.file_name
        if ch.region_title:
            src_lbl = f"{ch.file_name}[{ch.sheet_name}:{ch.region_title}]"
        if src_lbl not in sources:
            sources.append(src_lbl)
        dropped_summary += ch.dropped_summary
        ffilled += ch.ffilled
        for bn in ch.banner_notes:
            if bn not in seen_banners and len(banner_notes) < 3:
                seen_banners.add(bn)
                banner_notes.append(bn)
        for mk, mv in ch.kv_meta.items():
            msql = to_sql_identifier(mk, fallback="meta")
            if msql not in {pm[1] for pm in promoted_meta_keys} and mk not in single_meta_notes:
                single_meta_notes[mk] = mv

    notes: List[str] = []
    if dropped_summary:
        notes.append(f"dropped_summary_rows={dropped_summary}")
    if ffilled:
        notes.append(f"forward_filled_rows={ffilled}")
    if has_schema_drift:
        notes.append("schema_drift_aligned")
    if promoted_meta_keys:
        notes.append("meta_cols=" + ",".join(pm[1] for pm in promoted_meta_keys))
    if single_meta_notes:
        notes.append("meta: " + "; ".join(f"{k}={v}" for k, v in list(single_meta_notes.items())[:4]))
    if banner_notes:
        notes.append("notes: " + " | ".join(banner_notes[:2]))

    return {
        "raw_name": logical_name,
        "headers": union_headers,
        "sql_cols": union_sql_cols,
        "rows": merged_rows,
        "row_years": merged_years,
        "sources": sources,
        "notes": notes,
    }

