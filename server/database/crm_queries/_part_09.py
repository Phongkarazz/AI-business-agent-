from server.database.crm_queries._imports import *  # noqa: F401,F403

def _find_secondary_metrics(conn, tbl_name: str, cols_meta: dict, where_clause: str, is_sqlite: bool) -> dict:
    """Compute secondary financial/quantity KPIs (debt/receivables, quantity, average)."""
    num_cols = cols_meta.get("numeric_columns", [])
    main_num_col = num_cols[0] if num_cols else None
    qt = _q_ident(tbl_name, is_sqlite)

    total_col = next((c for c in num_cols if any(k in c.lower() for k in ("tong_tien", "tong_cong", "total_amount", "phai_thu", "amount", "total"))), None)
    paid_col = next((c for c in num_cols if c != total_col and any(k in c.lower() for k in ("da_thanh_toan", "da_tra", "paid"))), None)
    qty_col = next((c for c in num_cols if c != main_num_col and _is_quantity_col(c)), None)
    sec_num_col = qty_col or paid_col or (num_cols[1] if len(num_cols) > 1 else None)

    out = {
        "sec_num_col": sec_num_col,
        "sec_sum_val": 0.0,
        "qty_col": qty_col or (main_num_col if main_num_col and _is_quantity_col(main_num_col) else None),
        "total_qty": 0.0,
        "avg_val": 0.0,
        "filtered_records": 0,
        "outstanding_val": None,
        "paid_val": None,
        "total_billed_val": None,
    }
    selects = ["COUNT(*) AS cnt"]
    if main_num_col:
        qm = _q_ident(main_num_col, is_sqlite)
        selects.extend([f"COALESCE(SUM({qm}), 0) AS main_sum", f"COALESCE(AVG({qm}), 0) AS main_avg"])
    if sec_num_col:
        qs = _q_ident(sec_num_col, is_sqlite)
        selects.append(f"COALESCE(SUM({qs}), 0) AS sec_sum")
    if out["qty_col"]:
        qq = _q_ident(out["qty_col"], is_sqlite)
        selects.append(f"COALESCE(SUM({qq}), 0) AS qty_sum")
    if total_col and paid_col:
        qtot = _q_ident(total_col, is_sqlite)
        qpaid = _q_ident(paid_col, is_sqlite)
        selects.append(f"COALESCE(SUM({qtot}), 0) AS billed_sum")
        selects.append(f"COALESCE(SUM({qpaid}), 0) AS paid_sum")
        selects.append(f"COALESCE(SUM({qtot} - COALESCE({qpaid}, 0)), 0) AS out_sum")

    try:
        df_m = pd.read_sql(text(f"SELECT {', '.join(selects)} FROM {qt} {where_clause};"), conn)
        if not df_m.empty:
            out["filtered_records"] = int(df_m["cnt"].iloc[0] or 0)
            if "main_avg" in df_m.columns:
                out["avg_val"] = float(df_m["main_avg"].iloc[0] or 0.0)
            if "main_sum" in df_m.columns:
                out["main_sum"] = float(df_m["main_sum"].iloc[0] or 0.0)
            if "sec_sum" in df_m.columns:
                out["sec_sum_val"] = float(df_m["sec_sum"].iloc[0] or 0.0)
            if "qty_sum" in df_m.columns:
                out["total_qty"] = float(df_m["qty_sum"].iloc[0] or 0.0)
            if "out_sum" in df_m.columns:
                out["total_billed_val"] = float(df_m["billed_sum"].iloc[0] or 0.0)
                out["paid_val"] = float(df_m["paid_sum"].iloc[0] or 0.0)
                out["outstanding_val"] = float(df_m["out_sum"].iloc[0] or 0.0)
    except Exception:
        pass
    return out


def _fetch_adaptive_trend(conn, tbl_name: str, date_col: str, num_col: str, qty_col: str, where_clause: str, is_sqlite: bool) -> tuple:
    """Query daily or monthly time-series automatically based on actual date span."""
    qt = _q_ident(tbl_name, is_sqlite)
    qd = _q_ident(date_col, is_sqlite)
    granularity = "month"
    d_cond = f"{qd} IS NOT NULL" if not where_clause else f"{where_clause} AND {qd} IS NOT NULL"
    if not d_cond.strip().upper().startswith("WHERE"):
        d_cond = f"WHERE {d_cond}"

    try:
        if is_sqlite:
            mm_cols = (
                f"MIN(substr(TRIM(CAST({qd} AS TEXT)),1,10)) AS dmin, "
                f"MAX(substr(TRIM(CAST({qd} AS TEXT)),1,10)) AS dmax, "
                f"COUNT(DISTINCT substr(TRIM(CAST({qd} AS TEXT)),1,7)) AS nm, "
                f"COUNT(DISTINCT substr(TRIM(CAST({qd} AS TEXT)),1,10)) AS nd"
            )
            mm = pd.read_sql(
                text(build_select(qt, mm_cols, where_expr=d_cond, semicolon=True)),
                conn,
            )
        else:
            mm_cols = (
                f"MIN(DATE_FORMAT({qd},'%Y-%m-%d')) AS dmin, "
                f"MAX(DATE_FORMAT({qd},'%Y-%m-%d')) AS dmax, "
                f"COUNT(DISTINCT DATE_FORMAT({qd},'%Y-%m')) AS nm, "
                f"COUNT(DISTINCT DATE_FORMAT({qd},'%Y-%m-%d')) AS nd"
            )
            mm = pd.read_sql(
                text(build_select(qt, mm_cols, where_expr=d_cond, semicolon=True)),
                conn,
            )
        if not mm.empty and pd.notna(mm["dmin"].iloc[0]) and pd.notna(mm["dmax"].iloc[0]):
            dmin = pd.to_datetime(mm["dmin"].iloc[0], errors="coerce")
            dmax = pd.to_datetime(mm["dmax"].iloc[0], errors="coerce")
            nm = int(mm["nm"].iloc[0] or 0)
            nd = int(mm["nd"].iloc[0] or 0)
            span_days = (dmax - dmin).days if pd.notna(dmin) and pd.notna(dmax) else 365
            if (span_days <= 90 or nm <= 2) and nd >= 2:
                granularity = "day"
    except Exception:
        pass

    if is_sqlite:
        p_len = 10 if granularity == "day" else 7
        p_expr = f"substr(TRIM(CAST({qd} AS TEXT)), 1, {p_len})"
    else:
        fmt = "%Y-%m-%d" if granularity == "day" else "%Y-%m"
        p_expr = f"DATE_FORMAT({qd}, '{fmt}')"

    val_expr = f"COALESCE(SUM({_q_ident(num_col, is_sqlite)}), 0)" if num_col else "COUNT(*)"
    qty_expr = f"COALESCE(SUM({_q_ident(qty_col, is_sqlite)}), 0)" if qty_col else "COUNT(*)"

    sql_trend = (
        f"SELECT {p_expr} AS TimePeriod, COUNT(*) AS Count, {val_expr} AS MetricSum, {qty_expr} AS QtySum "
        f"FROM {qt} {d_cond} GROUP BY TimePeriod ORDER BY TimePeriod ASC;"
    )
    try:
        tdf = pd.read_sql(text(sql_trend), conn)
        return tdf, granularity
    except Exception:
        return pd.DataFrame(), granularity

