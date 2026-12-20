from server.database.crm_queries._imports import *  # noqa: F401,F403

def fetch_generic_overview_data(engine, schema_meta: dict, start_year: int = None, end_year: int = None) -> dict:
    """Tự động tổng hợp dữ liệu & KPI nghiệp vụ đa chiều cho CSDL mới bất kỳ."""
    start_t = time.time()
    tables = schema_meta.get("tables", [])
    meta = schema_meta.get("meta", {})
    date_col = schema_meta.get("date_col")
    date_table = schema_meta.get("date_table")
    has_timeline = schema_meta.get("has_timeline", False)
    meta_min_y = schema_meta.get("min_year")
    meta_max_y = schema_meta.get("max_year")
    is_sqlite = _is_sqlite(engine)

    total_tables = len(tables)
    total_records = sum(m.get("row_count", 0) for m in meta.values())

    main_table = None
    if date_table and date_table in meta and meta[date_table].get("row_count", 0) > 0:
        main_table = date_table
    elif tables:
        sorted_tables = sorted(
            tables,
            key=lambda t: (
                1 if meta.get(t, {}).get("numeric_columns") else 0,
                meta.get(t, {}).get("row_count", 0)
            ),
            reverse=True
        )
        main_table = sorted_tables[0]

    main_meta = meta.get(main_table, {}) if main_table else {}
    main_cols = main_meta.get("columns", [])
    main_num_cols = main_meta.get("numeric_columns", [])
    main_num_col = main_num_cols[0] if main_num_cols else None
    main_cat_cols = main_meta.get("categorical_columns", [])
    main_cat_col = main_cat_cols[0] if main_cat_cols else None
    status_col = main_meta.get("status_col")
    main_date_cols = main_meta.get("date_columns", [])
    active_date_col = date_col if (date_col and date_col in main_cols) else (main_date_cols[0] if main_date_cols else None)

    is_narrowed_year = (
        has_timeline
        and active_date_col
        and start_year is not None
        and end_year is not None
        and (start_year != meta_min_y or end_year != meta_max_y)
    )
    year_where_clause = ""
    if is_narrowed_year and main_table:
        qd = _q_ident(active_date_col, is_sqlite)
        y_expr = f"CAST(substr(TRIM(CAST({qd} AS TEXT)), 1, 4) AS INTEGER)" if is_sqlite else f"YEAR({qd})"
        year_where_clause = f"WHERE {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}"

    ord_status_col = main_meta.get("order_status_col")
    excluded_status_vals = main_meta.get("excluded_status_values") or []
    valid_status_cond = _build_valid_status_condition(ord_status_col, excluded_status_vals, is_sqlite)
    valid_where_clause = _combine_where_clauses(year_where_clause, valid_status_cond)
    excluded_status_count = 0

    main_df = pd.DataFrame()
    cat_dist_df = pd.DataFrame()
    status_df = pd.DataFrame()
    trend_df = pd.DataFrame()
    table_summary_rows = []
    trend_granularity = "month"
    sum_val = 0.0
    metrics_info = {}
    sql_parts = []

    if main_table:
        qt_main = _q_ident(main_table, is_sqlite)
        try:
            with engine.connect() as conn:
                sql_sample = build_select(qt_main, "*", where_expr=year_where_clause, limit_expr=100, semicolon=True)
                sql_parts.append(sql_sample)
                main_df = pd.read_sql(text(sql_sample), conn)
                if main_df.empty and year_where_clause:
                    sql_sample_fb = build_select(qt_main, "*", limit_expr=100, semicolon=True)
                    main_df = pd.read_sql(text(sql_sample_fb), conn)
                    year_where_clause = ""
                    valid_where_clause = _combine_where_clauses(year_where_clause, valid_status_cond)

                metrics_info = _find_secondary_metrics(conn, main_table, main_meta, valid_where_clause, is_sqlite)
                sum_val = float(metrics_info.get("main_sum", 0.0))

                if valid_status_cond:
                    try:
                        raw_cnt = conn.execute(
                            text(build_select(qt_main, "COUNT(*)", where_expr=year_where_clause))
                        ).scalar()
                        excluded_status_count = max(0, int(raw_cnt or 0) - int(metrics_info.get("filtered_records", 0)))
                    except Exception:
                        excluded_status_count = 0

                if main_cat_col:
                    qc = _q_ident(main_cat_col, is_sqlite)
                    cat_val_expr = f"COALESCE(SUM({_q_ident(main_num_col, is_sqlite)}), 0)" if main_num_col else "COUNT(*)"
                    order_expr = "MetricSum DESC, Count DESC" if main_num_col else "Count DESC"
                    sql_cat = (
                        f"SELECT COALESCE(CAST({qc} AS TEXT), 'Khác') AS Category, COUNT(*) AS Count, {cat_val_expr} AS MetricSum "
                        f"FROM {qt_main} {valid_where_clause} GROUP BY {qc} ORDER BY {order_expr} LIMIT 10;"
                    ) if is_sqlite else (
                        f"SELECT COALESCE(CAST({qc} AS CHAR), 'Khác') AS Category, COUNT(*) AS Count, {cat_val_expr} AS MetricSum "
                        f"FROM {qt_main} {valid_where_clause} GROUP BY {qc} ORDER BY {order_expr} LIMIT 10;"
                    )
                    sql_parts.append(sql_cat)
                    try:
                        cat_dist_df = pd.read_sql(text(sql_cat), conn)
                    except Exception:
                        pass

                if status_col and status_col != main_cat_col:
                    qs_col = _q_ident(status_col, is_sqlite)
                    st_val_expr = f"COALESCE(SUM({_q_ident(main_num_col, is_sqlite)}), 0)" if main_num_col else "COUNT(*)"
                    status_where = year_where_clause if (status_col == ord_status_col) else valid_where_clause
                    sql_status = (
                        f"SELECT COALESCE(CAST({qs_col} AS TEXT), 'Khác') AS Category, COUNT(*) AS Count, {st_val_expr} AS MetricSum "
                        f"FROM {qt_main} {status_where} GROUP BY {qs_col} ORDER BY Count DESC LIMIT 8;"
                    ) if is_sqlite else (
                        f"SELECT COALESCE(CAST({qs_col} AS CHAR), 'Khác') AS Category, COUNT(*) AS Count, {st_val_expr} AS MetricSum "
                        f"FROM {qt_main} {status_where} GROUP BY {qs_col} ORDER BY Count DESC LIMIT 8;"
                    )
                    try:
                        status_df = pd.read_sql(text(sql_status), conn)
                    except Exception:
                        pass

                trend_tbl = main_table if active_date_col else (date_table if (date_table and date_col) else None)
                trend_col = active_date_col if active_date_col else date_col
                if trend_tbl and trend_col:
                    t_num = main_num_col if trend_tbl == main_table else (meta.get(trend_tbl, {}).get("numeric_columns") or [None])[0]
                    t_qty = metrics_info.get("qty_col") if trend_tbl == main_table else None
                    if trend_tbl == main_table:
                        t_where = valid_where_clause
                    else:
                        t_yr_where = ""
                        if is_narrowed_year:
                            q_td = _q_ident(trend_col, is_sqlite)
                            ty_expr = f"CAST(substr(TRIM(CAST({q_td} AS TEXT)), 1, 4) AS INTEGER)" if is_sqlite else f"YEAR({q_td})"
                            t_yr_where = f"WHERE {ty_expr} BETWEEN {int(start_year)} AND {int(end_year)}"
                        t_tr_meta = meta.get(trend_tbl, {})
                        t_tr_status = _build_valid_status_condition(
                            t_tr_meta.get("order_status_col"),
                            t_tr_meta.get("excluded_status_values") or [],
                            is_sqlite,
                        )
                        t_where = _combine_where_clauses(t_yr_where, t_tr_status)
                    trend_df, trend_granularity = _fetch_adaptive_trend(conn, trend_tbl, trend_col, t_num, t_qty, t_where, is_sqlite)

                # All-tables summary matrix
                for tbl_n in tables:
                    t_m = meta.get(tbl_n, {})
                    t_nums = t_m.get("numeric_columns", [])
                    t_num_c = t_nums[0] if t_nums else None
                    t_cats = t_m.get("categorical_columns", [])
                    t_dates = t_m.get("date_columns", [])
                    t_sum = None
                    if t_num_c:
                        t_valid_where = _combine_where_clauses(
                            _build_valid_status_condition(
                                t_m.get("order_status_col"),
                                t_m.get("excluded_status_values") or [],
                                is_sqlite,
                            )
                        )
                        try:
                            sum_col_expr = f"COALESCE(SUM({_q_ident(t_num_c, is_sqlite)}), 0)"
                            s_val = conn.execute(
                                text(build_select(_q_ident(tbl_n, is_sqlite), sum_col_expr, where_expr=t_valid_where))
                            ).scalar()
                            t_sum = float(s_val or 0.0)
                        except Exception:
                            t_sum = None
                    table_summary_rows.append({
                        "Table": tbl_n,
                        "Rows": t_m.get("row_count", 0),
                        "Columns": len(t_m.get("columns", [])),
                        "KeyMetric": t_num_c or "-",
                        "MetricTotal": t_sum,
                        "KeyDimension": t_cats[0] if t_cats else "-",
                        "DateField": t_dates[0] if t_dates else "-",
                    })
        except Exception:
            pass

    table_summary_df = pd.DataFrame(table_summary_rows)
    unit_style = _detect_unit_style(main_num_col, main_cols, sum_val)
    sec_num_col = metrics_info.get("sec_num_col")
    sec_unit_style = _detect_unit_style(sec_num_col, main_cols, metrics_info.get("sec_sum_val", 0.0))

    top_item_name = str(cat_dist_df["Category"].iloc[0]) if not cat_dist_df.empty else None
    top_item_val = float(cat_dist_df["MetricSum"].iloc[0]) if (not cat_dist_df.empty and "MetricSum" in cat_dist_df.columns) else (float(cat_dist_df["Count"].iloc[0]) if not cat_dist_df.empty else 0.0)
    top_item_cnt = int(cat_dist_df["Count"].iloc[0]) if not cat_dist_df.empty else 0

    anomalies = []
    if not cat_dist_df.empty and main_cat_col:
        denom = sum_val if (main_num_col and sum_val > 0) else max(1, int(cat_dist_df["Count"].sum()))
        share_pct = round(top_item_val / denom * 100.0, 1) if denom > 0 else 0.0
        anomalies.append({
            "title": f"Nhóm dẫn đầu ({main_cat_col}): '{top_item_name}' chiếm {share_pct}% ({top_item_cnt:,} dòng)",
            "severity": "WARNING",
            "metrics_summary": f"Bảng chính '{main_table}' có {metrics_info.get('filtered_records', len(main_df)):,} bản ghi trên tổng số {total_tables} bảng ({total_records:,} dòng).",
            "root_cause": "Tự động xếp hạng phân bổ đóng góp theo chỉ số trọng yếu của bảng.",
            "quantified_impact": f"Đóng góp giá trị {top_item_val:,.0f} trong nhóm dẫn đầu.",
        })
    if metrics_info.get("outstanding_val") is not None and metrics_info["outstanding_val"] > 0:
        billed = max(1.0, float(metrics_info.get("total_billed_val") or 0.0))
        out_v = float(metrics_info["outstanding_val"])
        out_pct = round(out_v / billed * 100.0, 1)
        anomalies.append({
            "title": f"Cảnh báo công nợ / chưa thanh toán: {out_v:,.0f} ({out_pct}%)",
            "severity": "CRITICAL" if out_pct >= 25.0 else "WARNING",
            "metrics_summary": f"Đã thu {float(metrics_info.get('paid_val') or 0):,.0f} trên tổng {billed:,.0f}.",
            "root_cause": "Phát hiện chênh lệch giữa tổng giá trị đơn và số tiền đã thanh toán.",
            "quantified_impact": f"Cần theo dõi thu hồi phần công nợ còn lại ({out_v:,.0f}).",
        })
    if not status_df.empty:
        cancel_rows = status_df[status_df["Category"].str.lower().str.contains("hủy|huy|cancel|nợ|no", na=False)]
        if not cancel_rows.empty:
            c_cnt = int(cancel_rows["Count"].sum())
            tot_cnt = max(1, int(status_df["Count"].sum()))
            anomalies.append({
                "title": f"Phát hiện {c_cnt:,} bản ghi cần lưu ý ({round(c_cnt/tot_cnt*100,1)}% theo '{status_col}')",
                "severity": "WARNING",
                "metrics_summary": f"Nhóm trạng thái: {', '.join(cancel_rows['Category'].astype(str).tolist())}.",
                "root_cause": "Phân tích phân bổ cột trạng thái trong bảng dữ liệu chính.",
                "quantified_impact": f"Ảnh hưởng trực tiếp tới hiệu suất xử lý đơn/giao dịch.",
            })
    if not anomalies and not main_df.empty:
        anomalies.append({
            "title": f"Bảng dữ liệu cốt lõi: '{main_table}' ({meta.get(main_table, {}).get('row_count', len(main_df)):,} bản ghi)",
            "severity": "WARNING",
            "metrics_summary": f"Tổng số {total_tables} bảng với {total_records:,} bản ghi toàn CSDL.",
            "root_cause": "Hệ thống tự động phát hiện và ánh xạ dữ liệu theo thời gian thực.",
            "quantified_impact": "Sẵn sàng phân tích chuyên sâu cùng AI Copilot.",
        })

    return {
        "total_tables": total_tables,
        "total_records": total_records,
        "filtered_records": metrics_info.get("filtered_records", meta.get(main_table, {}).get("row_count", len(main_df))),
        "main_table": main_table,
        "main_num_col": main_num_col,
        "unit_style": unit_style,
        "sec_num_col": sec_num_col,
        "sec_sum_val": metrics_info.get("sec_sum_val", 0.0),
        "sec_unit_style": sec_unit_style,
        "qty_col": metrics_info.get("qty_col"),
        "total_qty": metrics_info.get("total_qty", 0.0),
        "avg_val": metrics_info.get("avg_val", 0.0),
        "outstanding_val": metrics_info.get("outstanding_val"),
        "paid_val": metrics_info.get("paid_val"),
        "total_billed_val": metrics_info.get("total_billed_val"),
        "main_cat_col": main_cat_col,
        "status_col": status_col,
        "order_status_col": ord_status_col,
        "excluded_status_values": excluded_status_vals,
        "excluded_status_count": excluded_status_count,
        "active_date_col": active_date_col,
        "min_date": schema_meta.get("min_date"),
        "max_date": schema_meta.get("max_date"),
        "has_timeline": has_timeline,
        "top_item_name": top_item_name,
        "top_item_val": top_item_val,
        "top_item_cnt": top_item_cnt,
        "sum_val": sum_val,
        "df": main_df,
        "cat_dist_df": cat_dist_df,
        "status_df": status_df,
        "trend_df": trend_df,
        "trend_granularity": trend_granularity,
        "table_summary_df": table_summary_df,
        "anomalies": anomalies,
        "sql": "\n\n".join(sql_parts) if sql_parts else f"-- Overview for {main_table}",
        "exec_time_ms": round((time.time() - start_t) * 1000, 2),
    }

