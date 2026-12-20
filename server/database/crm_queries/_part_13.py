from server.database.crm_queries._imports import *  # noqa: F401,F403

def fetch_northwind_suppliers_data(engine) -> dict:
    """Layer 5: Phân tích Nhà cung ứng & Nhập hàng (Suppliers & Purchasing)."""
    start_t = time.time()
    try:
        m = _northwind_schema_map(engine)
        grp_cols = [m["s_id"]] + m["s_group_cols"]
        for c_cand in (m["s_company"], m["s_title"], m["s_city"], m["s_country"]):
            if c_cand and c_cand != "NULL":
                grp_cols.append(c_cand)

        if m["p_supp_id"]:
            sql = f"""SELECT
    {m['s_id']} AS SupplierID,
    {m['s_company']} AS SupplierCompany,
    {m['s_contact']} AS ContactPerson,
    {m['s_title']} AS JobTitle,
    {m['s_city']} AS City,
    {m['s_country']} AS Country,
    COUNT(DISTINCT {m['p_id']}) AS ProductsSupplied
FROM {m['q_sup']} s
LEFT JOIN {m['q_prod']} p ON {m['s_id']} = {m['p_supp_id']}
GROUP BY {', '.join(grp_cols)}
ORDER BY ProductsSupplied DESC;"""
        else:
            sql = f"""SELECT
    {m['s_id']} AS SupplierID,
    {m['s_company']} AS SupplierCompany,
    {m['s_contact']} AS ContactPerson,
    {m['s_city']} AS City,
    {m['s_country']} AS Country
FROM {m['q_sup']} s
LIMIT 50;"""

        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
        return {"df": df, "anomalies": [], "sql": sql, "exec_time_ms": round((time.time() - start_t) * 1000, 2)}
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}

