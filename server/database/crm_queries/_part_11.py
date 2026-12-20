from server.database.crm_queries._imports import *  # noqa: F401,F403

def fetch_generic_table_data(engine, table_name: str, schema_meta: dict, start_year: int = None, end_year: int = None) -> dict:
    """Tự động truy vấn KPI, phân bổ & xu hướng chi tiết cho 1 bảng cụ thể của CSDL mới."""
    start_t = time.time()
    meta = schema_meta.get("meta", {}).get(table_name, {})
    cols = meta.get("columns", [])
    d_cols = meta.get("date_columns", [])
    date_col = d_cols[0] if d_cols else None
    num_cols = meta.get("numeric_columns", [])
    num_col = num_cols[0] if num_cols else None
    cat_cols = meta.get("categorical_columns", [])
    main_cat = cat_cols[0] if cat_cols else None
    status_col = meta.get("status_col")
    is_sqlite = _is_sqlite(engine)
    qt = _q_ident(table_name, is_sqlite)

    meta_min_y = schema_meta.get("min_year")
    meta_max_y = schema_meta.get("max_year")
    is_narrowed = (
        date_col
        and start_year is not None
        and end_year is not None
        and (start_year != meta_min_y or end_year != meta_max_y)
    )
    year_where_clause = ""
    if is_narrowed:
        qd = _q_ident(date_col, is_sqlite)
        y_expr = f"CAST(substr(TRIM(CAST({qd} AS TEXT)), 1, 4) AS INTEGER)" if is_sqlite else f"YEAR({qd})"
        year_where_clause = f"WHERE {y_expr} BETWEEN {int(start_year)} AND {int(end_year)}"

    ord_status_col = meta.get("order_status_col")
    excluded_status_vals = meta.get("excluded_status_values") or []
    valid_status_cond = _build_valid_status_condition(ord_status_col, excluded_status_vals, is_sqlite)
    valid_where_clause = _combine_where_clauses(year_where_clause, valid_status_cond)
    excluded_status_count = 0

    df = pd.DataFrame()
    cat_df = pd.DataFrame()
    status_df = pd.DataFrame()
    trend_df = pd.DataFrame()
    trend_granularity = "month"
    metrics_info = {}
    sql = build_select(qt, "*", where_expr=year_where_clause, limit_expr=200, semicolon=True)

    try:
        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
            if df.empty and year_where_clause:
                sql = build_select(qt, "*", limit_expr=200, semicolon=True)
                df = pd.read_sql(text(sql), conn)
                year_where_clause = ""
                valid_where_clause = _combine_where_clauses(year_where_clause, valid_status_cond)

            metrics_info = _find_secondary_metrics(conn, table_name, meta, valid_where_clause, is_sqlite)

            if valid_status_cond:
                try:
                    raw_cnt = conn.execute(
                        text(build_select(qt, "COUNT(*)", where_expr=year_where_clause))
                    ).scalar()
                    excluded_status_count = max(0, int(raw_cnt or 0) - int(metrics_info.get("filtered_records", 0)))
                except Exception:
                    excluded_status_count = 0

            if main_cat:
                qc = _q_ident(main_cat, is_sqlite)
                val_expr = f"COALESCE(SUM({_q_ident(num_col, is_sqlite)}), 0)" if num_col else "COUNT(*)"
                ord_expr = "MetricSum DESC, Count DESC" if num_col else "Count DESC"
                sql_cat = (
                    f"SELECT COALESCE(CAST({qc} AS TEXT), 'Khác') AS Category, COUNT(*) AS Count, {val_expr} AS MetricSum "
                    f"FROM {qt} {valid_where_clause} GROUP BY {qc} ORDER BY {ord_expr} LIMIT 12;"
                ) if is_sqlite else (
                    f"SELECT COALESCE(CAST({qc} AS CHAR), 'Khác') AS Category, COUNT(*) AS Count, {val_expr} AS MetricSum "
                    f"FROM {qt} {valid_where_clause} GROUP BY {qc} ORDER BY {ord_expr} LIMIT 12;"
                )
                try:
                    cat_df = pd.read_sql(text(sql_cat), conn)
                except Exception:
                    pass

            if status_col and status_col != main_cat:
                qs_col = _q_ident(status_col, is_sqlite)
                st_val_expr = f"COALESCE(SUM({_q_ident(num_col, is_sqlite)}), 0)" if num_col else "COUNT(*)"
                status_where = year_where_clause if (status_col == ord_status_col) else valid_where_clause
                sql_st = (
                    f"SELECT COALESCE(CAST({qs_col} AS TEXT), 'Khác') AS Category, COUNT(*) AS Count, {st_val_expr} AS MetricSum "
                    f"FROM {qt} {status_where} GROUP BY {qs_col} ORDER BY Count DESC LIMIT 8;"
                ) if is_sqlite else (
                    f"SELECT COALESCE(CAST({qs_col} AS CHAR), 'Khác') AS Category, COUNT(*) AS Count, {st_val_expr} AS MetricSum "
                    f"FROM {qt} {status_where} GROUP BY {qs_col} ORDER BY Count DESC LIMIT 8;"
                )
                try:
                    status_df = pd.read_sql(text(sql_st), conn)
                except Exception:
                    pass

            if date_col:
                trend_df, trend_granularity = _fetch_adaptive_trend(
                    conn, table_name, date_col, num_col, metrics_info.get("qty_col"), valid_where_clause, is_sqlite
                )

        sum_val = float(metrics_info.get("main_sum", 0.0))
        unit_style = _detect_unit_style(num_col, cols, sum_val)
        anomalies = []
        if not df.empty:
            anomalies.append({
                "title": f"Bảng '{table_name}': {metrics_info.get('filtered_records', len(df)):,} bản ghi • {len(df.columns)} trường dữ liệu",
                "severity": "WARNING",
                "metrics_summary": (
                    f"Trường định lượng chính: {num_col} (Tổng: {sum_val:,.0f}, TB: {metrics_info.get('avg_val', 0.0):,.0f})."
                    if num_col else f"Bao gồm {len(df.columns)} trường thông tin chuẩn hóa."
                ),
                "root_cause": "Dữ liệu được trích xuất và tổng hợp trực tiếp từ CSDL.",
                "quantified_impact": "Hỗ trợ tra cứu nhanh và phân tích tương quan đa chiều.",
            })

        return {
            "df": df,
            "cat_df": cat_df,
            "status_df": status_df,
            "trend_df": trend_df,
            "trend_granularity": trend_granularity,
            "main_cat_col": main_cat,
            "status_col": status_col,
            "order_status_col": ord_status_col,
            "excluded_status_values": excluded_status_vals,
            "excluded_status_count": excluded_status_count,
            "num_col": num_col,
            "unit_style": unit_style,
            "sum_val": sum_val,
            "avg_val": float(metrics_info.get("avg_val", 0.0)),
            "sec_num_col": metrics_info.get("sec_num_col"),
            "sec_sum_val": float(metrics_info.get("sec_sum_val", 0.0)),
            "qty_col": metrics_info.get("qty_col"),
            "total_qty": float(metrics_info.get("total_qty", 0.0)),
            "outstanding_val": metrics_info.get("outstanding_val"),
            "paid_val": metrics_info.get("paid_val"),
            "total_billed_val": metrics_info.get("total_billed_val"),
            "row_count": metrics_info.get("filtered_records", len(df)),
            "anomalies": anomalies,
            "sql": sql,
            "exec_time_ms": round((time.time() - start_t) * 1000, 2),
        }
    except Exception as e:
        return {"df": pd.DataFrame(), "cat_df": pd.DataFrame(), "status_df": pd.DataFrame(), "trend_df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def _northwind_schema_map(engine) -> dict:
    """Resolve physical table & column names for both MySQL Northwind and Classic/SQLite Northwind."""
    is_sqlite = _is_sqlite(engine)
    insp = inspect(engine)
    tbl_lookup = {t.lower(): t for t in insp.get_table_names()}

    def _tbl(*candidates: str):
        for c in candidates:
            if c in tbl_lookup:
                return tbl_lookup[c]
        return None

    t_orders = _tbl("orders")
    t_od = _tbl("order_details", "order details")
    t_prod = _tbl("products")
    t_cat = _tbl("categories")
    t_cust = _tbl("customers")
    t_emp = _tbl("employees")
    t_sup = _tbl("suppliers")

    cols_by_tbl = {}
    for logical, actual in (
        ("orders", t_orders),
        ("od", t_od),
        ("prod", t_prod),
        ("cat", t_cat),
        ("cust", t_cust),
        ("emp", t_emp),
        ("sup", t_sup),
    ):
        if actual:
            cols_by_tbl[logical] = {c["name"].lower(): c["name"] for c in insp.get_columns(actual)}
        else:
            cols_by_tbl[logical] = {}

    def _col(logical: str, alias: str, *candidates: str):
        cmap = cols_by_tbl.get(logical, {})
        for cand in candidates:
            if cand.lower() in cmap:
                return f"{alias}.{_q_ident(cmap[cand.lower()], is_sqlite)}"
        return None

    def _col_bare(logical: str, *candidates: str):
        cmap = cols_by_tbl.get(logical, {})
        for cand in candidates:
            if cand.lower() in cmap:
                return _q_ident(cmap[cand.lower()], is_sqlite)
        return None

    def _concat(expr_a: str, expr_b: str) -> str:
        if is_sqlite:
            return f"TRIM(COALESCE({expr_a}, '') || ' ' || COALESCE({expr_b}, ''))"
        return f"TRIM(CONCAT(COALESCE({expr_a}, ''), ' ', COALESCE({expr_b}, '')))"

    o_date_bare = _col_bare("orders", "order_date", "orderdate") or _q_ident("OrderDate", is_sqlite)
    o_date = _col("orders", "o", "order_date", "orderdate") or "o.order_date"
    o_id = _col("orders", "o", "id", "orderid") or "o.id"
    o_shipped = _col("orders", "o", "shipped_date", "shippeddate") or "NULL"
    o_cust = _col("orders", "o", "customer_id", "customerid") or "o.customer_id"
    o_emp = _col("orders", "o", "employee_id", "employeeid") or "o.employee_id"
    o_ship_city = _col("orders", "o", "ship_city", "shipcity") or "NULL"
    o_ship_country = _col("orders", "o", "ship_country_region", "shipcountry") or "NULL"
    o_ship_fee = _col("orders", "o", "shipping_fee", "freight") or "0"
    o_pay_type = _col("orders", "o", "payment_type")

    od_ord = _col("od", "od", "order_id", "orderid") or "od.order_id"
    od_prod = _col("od", "od", "product_id", "productid") or "od.product_id"
    od_qty = _col("od", "od", "quantity") or "od.quantity"
    od_price = _col("od", "od", "unit_price", "unitprice") or "od.unit_price"
    od_disc = _col("od", "od", "discount")
    line_rev = (
        f"({od_qty} * {od_price} * (1 - COALESCE({od_disc}, 0)))"
        if od_disc else f"({od_qty} * {od_price})"
    )

    p_id = _col("prod", "p", "id", "productid") or "p.id"
    p_code = _col("prod", "p", "product_code", "quantityperunit") or p_id
    p_name = _col("prod", "p", "product_name", "productname") or "p.product_name"
    p_cat_col = _col("prod", "p", "category")
    p_cat_id = _col("prod", "p", "category_id", "categoryid")
    cat_id = _col("cat", "cat", "category_id", "categoryid", "id")
    cat_name = _col("cat", "cat", "category_name", "categoryname")
    has_cat_join = bool(t_cat and p_cat_id and cat_id and cat_name)
    cat_join_sql = (
        f"LEFT JOIN {_q_ident(t_cat, is_sqlite)} cat ON {p_cat_id} = {cat_id}"
        if has_cat_join else ""
    )
    cat_expr = (
        f"COALESCE({cat_name}, 'Other')" if has_cat_join
        else (f"COALESCE({p_cat_col}, 'Other')" if p_cat_col else "'General'")
    )
    p_cost = _col("prod", "p", "standard_cost")
    p_price = _col("prod", "p", "list_price", "unit_price", "unitprice") or "0"
    p_stock = _col("prod", "p", "units_in_stock", "unitsinstock")
    p_on_order = _col("prod", "p", "units_on_order", "unitsonorder")
    p_supp_id = _col("prod", "p", "supplier_ids", "supplier_id", "supplierid")

    c_id = _col("cust", "c", "id", "customerid") or "c.id"
    c_company = _col("cust", "c", "company", "companyname") or "NULL"
    c_contact_col = _col("cust", "c", "contact_name", "contactname")
    c_first = _col("cust", "c", "first_name", "firstname")
    c_last = _col("cust", "c", "last_name", "lastname")
    if c_contact_col:
        c_contact = f"COALESCE({c_contact_col}, {c_company}, 'N/A')"
        c_group_cols = [c_contact_col]
    elif c_first and c_last:
        c_contact = _concat(c_first, c_last)
        c_group_cols = [c_first, c_last]
    else:
        c_contact = c_company
        c_group_cols = []
    c_title = _col("cust", "c", "job_title", "contact_title", "contacttitle") or "NULL"
    c_city = _col("cust", "c", "city") or "NULL"
    c_country = _col("cust", "c", "country_region", "country") or "NULL"

    e_id = _col("emp", "e", "id", "employeeid") or "e.id"
    e_first = _col("emp", "e", "first_name", "firstname")
    e_last = _col("emp", "e", "last_name", "lastname")
    if e_first and e_last:
        e_name = _concat(e_first, e_last)
        e_group_cols = [e_first, e_last]
    else:
        e_name = _col("emp", "e", "name", "full_name") or e_id
        e_group_cols = [e_name] if e_name != e_id else []
    e_title = _col("emp", "e", "job_title", "title") or "NULL"
    e_city = _col("emp", "e", "city") or "NULL"
    e_country = _col("emp", "e", "country_region", "country") or "NULL"

    s_id = _col("sup", "s", "id", "supplierid") or "s.id"
    s_company = _col("sup", "s", "company", "companyname") or "NULL"
    s_contact_col = _col("sup", "s", "contact_name", "contactname")
    s_first = _col("sup", "s", "first_name", "firstname")
    s_last = _col("sup", "s", "last_name", "lastname")
    if s_contact_col:
        s_contact = s_contact_col
        s_group_cols = [s_contact_col]
    elif s_first and s_last:
        s_contact = _concat(s_first, s_last)
        s_group_cols = [s_first, s_last]
    else:
        s_contact = s_company
        s_group_cols = []
    s_title = _col("sup", "s", "job_title", "contact_title", "contacttitle") or "NULL"
    s_city = _col("sup", "s", "city") or "NULL"
    s_country = _col("sup", "s", "country_region", "country") or "NULL"

    return {
        "is_sqlite": is_sqlite,
        "q_orders": _q_ident(t_orders, is_sqlite) if t_orders else "orders",
        "q_od": _q_ident(t_od, is_sqlite) if t_od else "order_details",
        "q_prod": _q_ident(t_prod, is_sqlite) if t_prod else "products",
        "q_cust": _q_ident(t_cust, is_sqlite) if t_cust else "customers",
        "q_emp": _q_ident(t_emp, is_sqlite) if t_emp else "employees",
        "q_sup": _q_ident(t_sup, is_sqlite) if t_sup else "suppliers",
        "o_date_bare": o_date_bare,
        "o_date": o_date,
        "o_id": o_id,
        "o_shipped": o_shipped,
        "o_cust": o_cust,
        "o_emp": o_emp,
        "o_ship_city": o_ship_city,
        "o_ship_country": o_ship_country,
        "o_ship_fee": o_ship_fee,
        "o_pay_type": o_pay_type,
        "od_ord": od_ord,
        "od_prod": od_prod,
        "od_qty": od_qty,
        "od_price": od_price,
        "line_rev": line_rev,
        "p_id": p_id,
        "p_code": p_code,
        "p_name": p_name,
        "p_cost": p_cost,
        "p_price": p_price,
        "p_stock": p_stock,
        "p_on_order": p_on_order,
        "p_supp_id": p_supp_id,
        "cat_join_sql": cat_join_sql,
        "cat_expr": cat_expr,
        "has_cat_join": has_cat_join,
        "cat_group_col": cat_name if has_cat_join else p_cat_col,
        "c_id": c_id,
        "c_company": c_company,
        "c_contact": c_contact,
        "c_group_cols": c_group_cols,
        "c_title": c_title,
        "c_city": c_city,
        "c_country": c_country,
        "e_id": e_id,
        "e_name": e_name,
        "e_group_cols": e_group_cols,
        "e_title": e_title,
        "e_city": e_city,
        "e_country": e_country,
        "s_id": s_id,
        "s_company": s_company,
        "s_contact": s_contact,
        "s_group_cols": s_group_cols,
        "s_title": s_title,
        "s_city": s_city,
        "s_country": s_country,
    }


def _nw_year_expr(m: dict, date_col: str) -> str:
    if m["is_sqlite"]:
        return f"CAST(substr(TRIM(CAST({date_col} AS TEXT)), 1, 4) AS INTEGER)"
    return f"YEAR({date_col})"


def _nw_month_expr(m: dict, date_col: str) -> str:
    if m["is_sqlite"]:
        return f"substr(TRIM(CAST({date_col} AS TEXT)), 1, 7)"
    return f"DATE_FORMAT({date_col}, '%Y-%m')"

