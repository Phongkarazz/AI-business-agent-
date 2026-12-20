from server.database.crm_queries._imports import *  # noqa: F401,F403

def _detect_order_status_exclusions(
    conn,
    t_name: str,
    raw_cat_cols: list,
    cat_stats: dict,
    is_sqlite: bool,
) -> tuple[str | None, list[str]]:
    """Detect the primary order-status column and non-revenue statuses (cancelled/returned)."""
    cands = [
        cn for cn in raw_cat_cols
        if _ORDER_STATUS_COL_RE.search(str(cn or "")) and 1 <= cat_stats.get(cn, 2) <= 25
    ]
    if not cands:
        return None, []

    def _pref_rank(cn: str) -> tuple[int, int]:
        cl = cn.lower()
        if "trang_thai" in cl or "trangthai" in cl:
            return (0, len(cl))
        if "tinh_trang" in cl or "tinhtrang" in cl:
            return (1, len(cl))
        if "order_status" in cl or "invoice_status" in cl:
            return (2, len(cl))
        if cl == "status":
            return (3, len(cl))
        return (4, len(cl))

    cands.sort(key=_pref_rank)
    qt = _q_ident(t_name, is_sqlite)

    try:
        from server.engine.schema_context import _classify_status_values as _dm_classify
    except Exception:
        _dm_classify = _classify_status_strings_fallback

    for cn in cands:
        qc = _q_ident(cn, is_sqlite)
        try:
            rows = conn.execute(
                text(build_select(qt, qc, where_expr=f"{qc} IS NOT NULL", limit_expr=30, distinct=True))
            ).fetchall()
            vals = [str(r[0]) for r in rows if r[0] is not None and str(r[0]).strip()]
            if not vals:
                continue
            valid, cancelled, returned = _dm_classify(vals)
            excluded = list(dict.fromkeys(list(cancelled) + list(returned)))
            if valid and excluded:
                return cn, excluded
        except Exception:
            continue
    return None, []


def _build_valid_status_condition(status_col: str | None, excluded_vals: list[str], is_sqlite: bool) -> str:
    """Build bare SQL predicate (without leading WHERE) excluding cancelled/returned statuses."""
    if not status_col or not excluded_vals:
        return ""
    qcol = _q_ident(status_col, is_sqlite)
    cast_t = "TEXT" if is_sqlite else "CHAR"
    escaped = []
    seen = set()
    for val in excluded_vals:
        v_s = str(val).strip()
        if not v_s or v_s in seen:
            continue
        seen.add(v_s)
        escaped.append("'" + v_s.replace("'", "''") + "'")
    if not escaped:
        return ""
    vals_sql = ", ".join(escaped)
    return f"({qcol} IS NULL OR TRIM(CAST({qcol} AS {cast_t})) NOT IN ({vals_sql}))"


def _combine_where_clauses(*clauses: str) -> str:
    """Combine bare or WHERE-prefixed SQL filter clauses safely into a single WHERE clause."""
    parts = []
    for cl in clauses:
        s = str(cl or "").strip()
        if not s:
            continue
        if s.upper().startswith("WHERE "):
            s = s[6:].strip()
        if s:
            parts.append(s)
    if not parts:
        return ""
    return "WHERE " + " AND ".join(parts)


def discover_generic_database_schema(engine) -> dict:
    """Tự động phân tích toàn bộ cấu trúc Schema của CSDL mới bất kỳ:
    - Danh sách bảng & số dòng
    - Cột thời gian (hỗ trợ cả cột TEXT chuẩn ISO và tiếng Việt: ngay_ban, ngay_gd...)
    - Cột định lượng được xếp hạng theo mức độ ưu tiên nghiệp vụ (Doanh thu > Đã thanh toán > Đơn giá > Số lượng)
    - Cột phân loại có ý nghĩa & cột trạng thái/kênh bán (tránh chọn nhầm mã ID duy nhất)
    """
    if not engine:
        return {"tables": [], "date_col": None, "date_table": None, "min_year": 2020, "max_year": 2024, "has_timeline": False, "meta": {}}

    meta = {}
    date_col_candidate = None
    date_table_candidate = None
    min_year = 2020
    max_year = 2024
    min_date_str = None
    max_date_str = None
    has_timeline = False

    try:
        insp = inspect(engine)
        table_names = insp.get_table_names()
        is_sqlite = _is_sqlite(engine)

        with engine.connect() as conn:
            for t_name in table_names:
                cols = insp.get_columns(t_name)
                col_names = [c["name"] for c in cols]
                try:
                    pks = set(insp.get_pk_constraint(t_name).get("constrained_columns") or [])
                except Exception:
                    pks = set()

                qt = _q_ident(t_name, is_sqlite)
                row_count = 0
                try:
                    cnt_res = conn.execute(text(build_select(qt, "COUNT(*)"))).scalar()
                    row_count = int(cnt_res or 0)
                except Exception:
                    row_count = 0

                numeric_cols = []
                raw_cat_cols = []
                d_cols = []

                for c in cols:
                    c_name = c["name"]
                    c_type_str = str(c.get("type", "")).lower()
                    is_pk = c_name in pks

                    if _is_date_column(conn, t_name, c, is_sqlite):
                        d_cols.append(c_name)
                    elif any(nt in c_type_str for nt in ("int", "float", "numeric", "decimal", "double", "real")):
                        if not _is_id_or_code_col(c_name, is_pk=is_pk):
                            numeric_cols.append(c_name)
                    else:
                        if c_name.lower() not in {"picture", "photo", "image", "thumbnail", "blob"}:
                            raw_cat_cols.append(c_name)

                numeric_cols.sort(key=_rank_numeric_column, reverse=True)

                # Inspect cardinality of text columns in a single lightweight query
                cat_stats = {}
                if raw_cat_cols and row_count > 0:
                    sample_cats = raw_cat_cols[:12]
                    exprs = [f"COUNT(DISTINCT {_q_ident(cn, is_sqlite)}) AS c__{i}" for i, cn in enumerate(sample_cats)]
                    try:
                        row = conn.execute(text(f"SELECT {', '.join(exprs)} FROM {qt}")).fetchone()
                        if row is not None:
                            for i, cn in enumerate(sample_cats):
                                cat_stats[cn] = int(row[i] or 0)
                    except Exception:
                        pass

                ranked_cats = []
                explicit_status_cands = []
                fallback_status_cands = []
                for cn in raw_cat_cols:
                    dist_cnt = cat_stats.get(cn, min(row_count, 5))
                    sc, is_status = _rank_categorical_column(cn, dist_cnt, row_count, cn in pks)
                    ranked_cats.append((sc, cn, dist_cnt, is_status))
                    if is_status and 2 <= dist_cnt <= 10:
                        explicit_status_cands.append((sc, cn))
                    elif not _is_id_or_code_col(cn, is_pk=cn in pks) and 2 <= dist_cnt <= 6:
                        fallback_status_cands.append((sc, cn))

                ranked_cats.sort(key=lambda x: x[0], reverse=True)
                explicit_status_cands.sort(key=lambda x: x[0], reverse=True)
                fallback_status_cands.sort(key=lambda x: x[0], reverse=True)
                status_candidates = explicit_status_cands or fallback_status_cands

                status_col = status_candidates[0][1] if status_candidates else None
                non_status_cats = [item[1] for item in ranked_cats if item[0] > -60 and item[1] != status_col]
                if not non_status_cats and ranked_cats:
                    non_status_cats = [item[1] for item in ranked_cats if item[1] != status_col]

                if non_status_cats:
                    categorical_cols = non_status_cats + ([status_col] if status_col else [])
                elif status_col:
                    categorical_cols = [status_col]
                else:
                    categorical_cols = [item[1] for item in ranked_cats]
                if not status_col and len(categorical_cols) > 1:
                    # Fallback second low/medium cardinality categorical column for donut
                    for cand in categorical_cols[1:]:
                        if 2 <= cat_stats.get(cand, 99) <= 10:
                            status_col = cand
                            break

                ord_status_col, excluded_status_vals = (
                    _detect_order_status_exclusions(conn, t_name, raw_cat_cols, cat_stats, is_sqlite)
                    if row_count > 0 else (None, [])
                )

                meta[t_name] = {
                    "columns": col_names,
                    "primary_keys": list(pks),
                    "date_columns": d_cols,
                    "numeric_columns": numeric_cols,
                    "categorical_columns": categorical_cols,
                    "status_col": status_col,
                    "order_status_col": ord_status_col,
                    "excluded_status_values": excluded_status_vals,
                    "cat_stats": cat_stats,
                    "row_count": row_count,
                }

        # Chọn cặp (date_table, date_col) tối ưu nhất theo điểm số nghiệp vụ
        date_candidates = []
        for t_n, t_info in meta.items():
            t_low = t_n.lower()
            r_cnt = t_info.get("row_count", 0)
            n_cols = t_info.get("numeric_columns", [])
            for d_c in t_info.get("date_columns", []):
                d_low = d_c.lower()
                cand_score = min(r_cnt, 50)

                if r_cnt > 1000:
                    cand_score += 40
                elif r_cnt > 100:
                    cand_score += 20
                elif r_cnt > 0:
                    cand_score += 10
                else:
                    cand_score -= 30

                if any(kw in d_low for kw in ("payment_date", "rental_date", "order_date", "sale_date", "invoice_date", "trans_date", "transaction_date", "orderdate", "saledate", "booking_date", "ngay_ban", "ngay_gd", "ngay_lap", "ngay_hoa_don", "ngay_xuat", "ngay_nhap")):
                    cand_score += 65
                elif any(kw in d_low for kw in ("created_at", "created_date", "open_date", "start_date", "hire_date", "entry_date", "ngay_dat", "ngay_giao", "ngay")):
                    cand_score += 35
                elif "date" in d_low or "ngay" in d_low:
                    cand_score += 20

                if any(kw in d_low for kw in ("last_update", "updated_at", "modified_at", "update_time", "sys_")):
                    cand_score -= 30

                if n_cols:
                    cand_score += 35
                    top_num_rank = max(_rank_numeric_column(nc) for nc in n_cols)
                    if top_num_rank >= 120:
                        cand_score += 45
                    elif top_num_rank >= 85:
                        cand_score += 30

                if any(kw in t_low for kw in ("payment", "rental", "order", "sale", "trans", "invoice", "booking", "fact", "donhang", "don_hang", "hoadon", "hoa_don", "ban_hang", "giaodich", "giao_dich", "congno", "cong_no")):
                    cand_score += 45
                elif any(kw in t_low for kw in ("phieu", "nhap")):
                    cand_score += 20
                elif any(kw in t_low for kw in ("log", "audit", "history", "sys_", "meta")):
                    cand_score -= 30

                date_candidates.append((cand_score, t_n, d_c))

        if date_candidates:
            date_candidates.sort(key=lambda x: x[0], reverse=True)
            date_table_candidate = date_candidates[0][1]
            date_col_candidate = date_candidates[0][2]

        # Truy vấn khoảng năm Min/Max và Min/Max Date thực tế
        if date_table_candidate and date_col_candidate:
            try:
                qt_d = _q_ident(date_table_candidate, is_sqlite)
                qc_d = _q_ident(date_col_candidate, is_sqlite)
                y_expr = f"CAST(substr(TRIM(CAST({qc_d} AS TEXT)), 1, 4) AS INTEGER)" if is_sqlite else f"YEAR({qc_d})"
                sql_min_max = f"""SELECT
    MIN({y_expr}) AS min_y,
    MAX({y_expr}) AS max_y,
    MIN(substr(TRIM(CAST({qc_d} AS TEXT)), 1, 10)) AS min_d,
    MAX(substr(TRIM(CAST({qc_d} AS TEXT)), 1, 10)) AS max_d
FROM {qt_d}
WHERE {qc_d} IS NOT NULL AND {y_expr} BETWEEN 1901 AND 2099;"""
                if not is_sqlite:
                    sql_min_max = f"""SELECT
    MIN(YEAR({qc_d})) AS min_y,
    MAX(YEAR({qc_d})) AS max_y,
    MIN(DATE_FORMAT({qc_d}, '%Y-%m-%d')) AS min_d,
    MAX(DATE_FORMAT({qc_d}, '%Y-%m-%d')) AS max_d
FROM {qt_d}
WHERE {qc_d} IS NOT NULL AND YEAR({qc_d}) BETWEEN 1901 AND 2099;"""
                with engine.connect() as conn:
                    mm_df = pd.read_sql(text(sql_min_max), conn)
                    if not mm_df.empty and pd.notna(mm_df["min_y"].iloc[0]) and pd.notna(mm_df["max_y"].iloc[0]):
                        min_y = int(mm_df["min_y"].iloc[0])
                        max_y = int(mm_df["max_y"].iloc[0])
                        if min_y <= max_y and 1900 < min_y < 2100 and 1900 < max_y < 2100:
                            min_year = min_y
                            max_year = max_y
                            has_timeline = True
                            min_date_str = str(mm_df["min_d"].iloc[0]) if pd.notna(mm_df["min_d"].iloc[0]) else None
                            max_date_str = str(mm_df["max_d"].iloc[0]) if pd.notna(mm_df["max_d"].iloc[0]) else None
            except Exception:
                pass

        return {
            "tables": table_names,
            "date_col": date_col_candidate,
            "date_table": date_table_candidate,
            "min_year": min_year,
            "max_year": max_year,
            "min_date": min_date_str,
            "max_date": max_date_str,
            "has_timeline": has_timeline,
            "meta": meta,
        }
    except Exception:
        return {"tables": [], "date_col": None, "date_table": None, "min_year": 2020, "max_year": 2024, "has_timeline": False, "meta": {}}

