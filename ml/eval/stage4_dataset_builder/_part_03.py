from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

def mask_workspace_and_sql(
    ws: BusinessWorkspace,
    sql_query: str,
    rng: random.Random,
    tmp_dir: pathlib.Path,
    tag: str,
) -> Optional[Tuple[BusinessWorkspace, WorkspaceKnowledge, str, SQLExecutionResult]]:
    """
    Clone only tables referenced in ``sql_query`` into a temporary SQLite DB with
    Hammer-masked table & column names, execute original vs masked SQL, and
    confirm identical results before returning ``(masked_ws, masked_know, masked_sql, res)``.
    """
    sql_low = (sql_query or "").lower()
    ref_tables = [
        tp for tp in ws.tables.values() if tp.row_count > 0 and re.search(rf"\b{re.escape(tp.table_name.lower())}\b", sql_low)
    ]
    if not ref_tables or any(tp.row_count > 25000 for tp in ref_tables):
        return None

    # Build injective masked table & column maps
    tbl_map: Dict[str, str] = {}
    col_map: Dict[str, str] = {}
    t_idx = 1
    c_idx = 1
    for tp in ref_tables:
        m_tbl = f"tb_{tag}_{t_idx}"
        tbl_map[tp.table_name] = m_tbl
        t_idx += 1
        for cp in tp.columns:
            cn = cp.sql_name
            if cn in col_map:
                continue
            if cn.lower() == "source_sheet":
                col_map[cn] = "source_sheet"
                continue
            pfx = (
                "d" if cp.inferred_type in ("date", "datetime")
                else ("v" if cp.inferred_type in ("integer", "real") else "k")
            )
            col_map[cn] = f"{pfx}_c{c_idx}"
            c_idx += 1

    # Rewrite SQL safely using longest-first token boundaries outside string literals
    def _rewrite_sql_code_only(text: str) -> str:
        parts = re.split(r"('(?:''|[^'])*')", text)
        all_repls: List[Tuple[str, str]] = []
        for orig, masked in tbl_map.items():
            all_repls.append((orig, masked))
        for orig, masked in col_map.items():
            if orig.lower() not in _SQL_KEYWORDS_NO_MASK and orig != masked:
                all_repls.append((orig, masked))
        all_repls.sort(key=lambda x: -len(x[0]))
        out_parts: List[str] = []
        for idx, chunk in enumerate(parts):
            if idx % 2 == 1:
                out_parts.append(chunk)
                continue
            rewritten = chunk
            for orig, masked in all_repls:
                rewritten = re.sub(
                    rf'(?<![a-zA-Z0-9_])["`]?{re.escape(orig)}["`]?(?![a-zA-Z0-9_])',
                    masked,
                    rewritten,
                    flags=re.IGNORECASE,
                )
            out_parts.append(rewritten)
        return "".join(out_parts)

    masked_sql = _rewrite_sql_code_only(sql_query)

    # Materialize masked SQLite DB cleanly
    masked_bdir = tmp_dir / f"masked_{tag}"
    masked_bdir.mkdir(parents=True, exist_ok=True)
    masked_db_path = masked_bdir / "masked.sqlite"
    orig_conn = ws.open_connection()
    m_conn = sqlite3.connect(masked_db_path)
    masked_tables_prof: Dict[str, TableProfile] = {}
    try:
        for tp in ref_tables:
            m_tbl = tbl_map[tp.table_name]
            cols = tp.columns
            col_defs = ", ".join(
                f'"{col_map[c.sql_name]}" '
                + ("INTEGER" if c.inferred_type == "integer" else ("REAL" if c.inferred_type == "real" else "TEXT"))
                for c in cols
            )
            m_conn.execute(f'CREATE TABLE "{m_tbl}" ({col_defs})')
            orig_sel = join_quoted_columns([c.sql_name for c in cols])
            rows = orig_conn.execute(build_select(quote_ident(tp.table_name), orig_sel)).fetchall()
            if rows:
                m_conn.executemany(build_insert(m_tbl, len(cols)), rows)

            m_cols_prof = []
            raw_to_sql: Dict[str, str] = {}
            for c in cols:
                mc = col_map[c.sql_name]
                raw_label = f"{c.raw_name} ({mc})" if c.raw_name else mc
                raw_to_sql[raw_label] = mc
                m_cols_prof.append(
                    ColumnProfile(
                        raw_name=raw_label,
                        sql_name=mc,
                        inferred_type=c.inferred_type,
                        null_count=c.null_count,
                        distinct_count=c.distinct_count,
                        top_values=list(c.top_values),
                        sample_values=list(c.sample_values),
                    )
                )
            masked_tables_prof[m_tbl] = TableProfile(
                table_name=m_tbl,
                raw_name=f"{tp.raw_name} -> {m_tbl}",
                source_files=["masked.sqlite"],
                row_count=tp.row_count,
                columns=m_cols_prof,
                raw_to_sql=raw_to_sql,
                notes=list(tp.notes),
            )
        m_conn.commit()
    finally:
        orig_conn.close()
        m_conn.close()

    masked_ws = BusinessWorkspace(
        business_id=f"masked_{tag}",
        business_dir=masked_bdir,
        db_path=masked_db_path,
        readme_text=ws.readme_text,
        tables=masked_tables_prof,
        source_kind="sqlite_normalized",
    )
    masked_know = build_workspace_knowledge(masked_ws)

    dt_cols_orig = tuple(getattr(ws, "datetime_columns", ()) or ())
    res_orig = execute_sql_safe(ws.open_connection, sql_query, valid_tables=list(ws.tables.keys()), datetime_columns=dt_cols_orig, timeout_seconds=1.5)
    res_mask = execute_sql_safe(masked_ws.open_connection, masked_sql, valid_tables=masked_know.valid_tables, timeout_seconds=1.5)
    if not (res_orig.ok and res_mask.ok and res_orig.rows == res_mask.rows):
        return None
    return masked_ws, masked_know, masked_sql, res_mask

