from server.database.crm_queries._imports import *  # noqa: F401,F403

def fetch_sales_products_data(engine, start_year: int = 2021, end_year: int = 2023) -> dict:
    """Layer 3: Phân tích Danh mục Sản phẩm & Biên Lợi Nhuận (Products & Categories)."""
    start_t = time.time()
    is_sqlite = _is_sqlite(engine)
    where_c = _get_sales_year_filter(is_sqlite, start_year, end_year, "s.SaleDate")

    sql_prod = f"""SELECT 
    pr.Product AS Product,
    pr.Category AS Category,
    pr.Size AS Size,
    pr.Cost_per_box AS CostPerBox,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxes,
    ROUND(SUM(s.Boxes * pr.Cost_per_box), 2) AS EstCost,
    ROUND(SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box), 2) AS EstGrossProfit,
    ROUND(CASE WHEN SUM(s.Amount) > 0 THEN (SUM(s.Amount) - SUM(s.Boxes * pr.Cost_per_box)) * 100.0 / SUM(s.Amount) ELSE 0 END, 1) AS ProfitMarginPct
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_c}
GROUP BY pr.Product, pr.Category, pr.Size, pr.Cost_per_box
ORDER BY TotalRevenue DESC;"""

    sql_cat_sum = f"""SELECT 
    pr.Category AS Category,
    COUNT(DISTINCT pr.PID) AS TotalSKUs,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxes,
    ROUND(AVG(s.Amount), 2) AS AvgOrderValue
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_c}
GROUP BY pr.Category
ORDER BY TotalRevenue DESC;"""

    sql_size_sum = f"""SELECT 
    pr.Size AS Size,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxes
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_c}
GROUP BY pr.Size
ORDER BY TotalRevenue DESC;"""

    try:
        with engine.connect() as conn:
            prod_df = pd.read_sql(text(sql_prod), conn)
            cat_sum_df = pd.read_sql(text(sql_cat_sum), conn)
            size_sum_df = pd.read_sql(text(sql_size_sum), conn)

        anomalies = []
        if not prod_df.empty:
            top_p = prod_df.iloc[0]
            bot_p = prod_df.iloc[-1]
            anomalies.append({
                "title": f"SKU chủ lực: '{top_p['Product']}' tạo ra ${top_p['TotalRevenue']:,.0f} doanh số",
                "severity": "CRITICAL",
                "metrics_summary": f"Biên lợi nhuận gộp ước tính {top_p['ProfitMarginPct']}% với {top_p['TotalBoxes']:,} hộp bán ra.",
                "root_cause": "Hương vị được thị trường ưa chuộng và kích thước đóng gói phù hợp.",
                "quantified_impact": f"Đóng góp tỷ trọng doanh thu cao nhất danh mục sản phẩm."
            })

        return {
            "df": prod_df,
            "cat_df": cat_sum_df,
            "size_df": size_sum_df,
            "anomalies": anomalies,
            "sql": f"{sql_prod}\n\n{sql_cat_sum}",
            "exec_time_ms": round((time.time() - start_t) * 1000, 2)
        }
    except Exception as e:
        return {"df": pd.DataFrame(), "cat_df": pd.DataFrame(), "size_df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def fetch_sales_trends_data(engine, start_year: int = 2021, end_year: int = 2023) -> dict:
    """Layer 4: Xu hướng Doanh thu & Mùa vụ (Revenue Trends & Seasonality)."""
    start_t = time.time()
    is_sqlite = _is_sqlite(engine)
    where_c = _get_sales_year_filter(is_sqlite, start_year, end_year, "s.SaleDate")
    month_expr = "substr(s.SaleDate, 1, 7)" if is_sqlite else "DATE_FORMAT(s.SaleDate, '%Y-%m')"

    sql_trend = f"""SELECT 
    {month_expr} AS Month,
    SUM(s.Amount) AS Revenue,
    SUM(s.Boxes) AS Boxes,
    SUM(s.Customers) AS Customers,
    COUNT(s.Amount) AS Orders
FROM sales s
{where_c}
GROUP BY Month
ORDER BY Month ASC;"""

    try:
        with engine.connect() as conn:
            trend_df = pd.read_sql(text(sql_trend), conn)

        anomalies = []
        if not trend_df.empty and len(trend_df) >= 4:
            mean_rev = trend_df["Revenue"].mean()
            for _, r in trend_df.iterrows():
                if r["Revenue"] > mean_rev * 1.8:
                    anomalies.append({
                        "title": f"Đỉnh sóng doanh thu đột biến: Tháng {r['Month']} (${r['Revenue']:,.0f})",
                        "severity": "CRITICAL",
                        "metrics_summary": f"Vượt ngưỡng trung bình {round((r['Revenue']/mean_rev - 1)*100, 1)}% với {r['Boxes']:,} hộp bán ra.",
                        "root_cause": "Đột biến nhu cầu đặt hàng số lượng lớn theo mùa vụ.",
                        "quantified_impact": "Tạo ra điểm tăng trưởng đột phá trong chu kỳ kinh doanh."
                    })

        return {
            "df": trend_df,
            "anomalies": anomalies,
            "sql": sql_trend,
            "exec_time_ms": round((time.time() - start_t) * 1000, 2)
        }
    except Exception as e:
        return {"df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


def fetch_sales_top_performers_data(engine, start_year: int = 2021, end_year: int = 2023) -> dict:
    """Layer 5: Top Hiệu suất Bán hàng & Khách hàng (Top Performers & Accounts)."""
    start_t = time.time()
    is_sqlite = _is_sqlite(engine)
    where_c = _get_sales_year_filter(is_sqlite, start_year, end_year, "s.SaleDate")

    sql_top_reps = f"""SELECT 
    p.Salesperson AS Salesperson,
    COALESCE(NULLIF(p.Team, ''), 'Chưa phân Team') AS Team,
    p.Location AS Location,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxes,
    SUM(s.Customers) AS TotalCustomers
FROM sales s
JOIN people p ON s.SPID = p.SPID
{where_c}
GROUP BY p.Salesperson, p.Team, p.Location
ORDER BY TotalRevenue DESC
LIMIT 10;"""

    sql_top_skus = f"""SELECT 
    pr.Product AS Product,
    pr.Category AS Category,
    SUM(s.Amount) AS TotalRevenue,
    SUM(s.Boxes) AS TotalBoxes
FROM sales s
JOIN products pr ON s.PID = pr.PID
{where_c}
GROUP BY pr.Product, pr.Category
ORDER BY TotalRevenue DESC
LIMIT 10;"""

    try:
        with engine.connect() as conn:
            top_reps_df = pd.read_sql(text(sql_top_reps), conn)
            top_skus_df = pd.read_sql(text(sql_top_skus), conn)

        anomalies = []
        if not top_reps_df.empty:
            star_rep = top_reps_df.iloc[0]
            anomalies.append({
                "title": f"Top 1 Salesperson: {star_rep['Salesperson']} ({star_rep['Team']}) dẫn đầu với ${star_rep['TotalRevenue']:,.0f}",
                "severity": "CRITICAL",
                "metrics_summary": f"Bán ra {star_rep['TotalBoxes']:,} hộp cho {star_rep['TotalCustomers']:,} lượt khách hàng.",
                "root_cause": "Kỹ năng tư vấn chuyên sâu và quản lý tài khoản khách hàng lớn xuất sắc.",
                "quantified_impact": "Đóng vai trò trụ cột doanh số của toàn đội ngũ."
            })

        return {
            "df": top_reps_df,
            "top_skus_df": top_skus_df,
            "anomalies": anomalies,
            "sql": f"{sql_top_reps}\n\n{sql_top_skus}",
            "exec_time_ms": round((time.time() - start_t) * 1000, 2)
        }
    except Exception as e:
        return {"df": pd.DataFrame(), "top_skus_df": pd.DataFrame(), "anomalies": [], "sql": str(e), "exec_time_ms": 0.0}


_ISO_DATE_RE = re.compile(r"^\d{4}[-/]\d{1,2}(?:[-/]\d{1,2})?(?:[ T]\d{2}:\d{2}.*)?$")


def _q_ident(ident: str, is_sqlite: bool) -> str:
    """Safely quote a table or column identifier for SQLite or MySQL."""
    s = str(ident)
    if is_sqlite:
        return '"' + s.replace('"', '""') + '"'
    return '`' + s.replace('`', '``') + '`'


def _is_id_or_code_col(col_name: str, is_pk: bool = False) -> bool:
    """Identify key/ID/code columns that should not be aggregated as metrics or categories."""
    if is_pk:
        return True
    c_low = (col_name or "").strip().lower()
    if c_low in {"id", "stt", "no", "index", "rowid", "zip", "zipcode", "postal_code", "phone", "sdt", "tel", "fax", "year", "nam", "month", "thang", "day"}:
        return True
    if c_low.endswith(("_id", "_code", "_key", "_no", "_stt", "_uuid")):
        return True
    if c_low.startswith(("ma_", "id_", "so_hd", "invoice_no", "order_code", "sku_")):
        return True
    if any(tok in c_low for tok in ("phone", "zipcode", "postal", "password", "hash", "token")):
        return True
    return False


def _rank_numeric_column(col_name: str) -> int:
    """Rank numeric columns so primary business revenue/amount metrics surface first."""
    c_low = (col_name or "").strip().lower()
    if any(k in c_low for k in ("thanh_tien", "tong_tien", "doanh_thu", "net_sales", "gross_sales", "revenue", "total_amount", "tong_cong", "gia_tri")):
        return 120
    if any(k in c_low for k in ("da_thanh_toan", "paid", "loi_nhuan", "profit", "margin", "amount", "sales", "total", "cong_no", "balance", "chi_phi", "expense", "salary", "luong", "cost", "gia_von")):
        return 85
    if any(k in c_low for k in ("don_gia", "gia_ban", "gia_nhap", "gia_niem_yet", "unit_price", "price", "fee", "tax", "vat", "discount", "freight")):
        return 60
    if any(k in c_low for k in ("so_luong", "qty", "quantity", "boxes", "units", "ton_kho", "stock", "count")):
        return 35
    return 15


def _is_quantity_col(col_name: str) -> bool:
    """Return True when a numeric column represents unit counts/quantities rather than currency."""
    c_low = (col_name or "").strip().lower()
    return any(k in c_low for k in ("so_luong", "qty", "quantity", "boxes", "units", "ton_kho", "stock", "count", "sl_"))


def _detect_unit_style(col_name: str, sibling_cols: list = None, max_val: float = 0.0) -> str:
    """Determine formatting style: 'vnd', 'usd', 'count', or 'number'."""
    if not col_name:
        return "number"
    if _is_quantity_col(col_name):
        return "count"
    c_low = col_name.lower()
    if any(k in c_low for k in ("tien", "gia", "doanh_thu", "loi_nhuan", "von", "luong", "chi_phi", "cong_no", "thue", "vnd", "phi")):
        return "vnd"
    sib_low = " ".join(c.lower() for c in (sibling_cols or []))
    has_vn_ctx = any(k in sib_low for k in ("ngay_", "ten_", "ma_", "trang_thai", "don_gia", "so_luong", "thanh_tien", "tong_tien"))
    if any(k in c_low for k in ("revenue", "sales", "amount", "price", "cost", "salary", "profit", "fee", "freight", "total", "balance", "spend")):
        if has_vn_ctx and max_val >= 10000:
            return "vnd"
        return "usd"
    return "number"


def _is_date_column(conn, table_name: str, col_info: dict, is_sqlite: bool) -> bool:
    """Detect both native SQL DATE/DATETIME and TEXT ISO date columns (including Vietnamese names)."""
    c_name = col_info["name"]
    c_type_str = str(col_info.get("type", "")).lower()
    c_low = c_name.lower()

    if any(dt in c_type_str for dt in ("date", "time", "timestamp")):
        return True

    is_numeric_type = any(nt in c_type_str for nt in ("int", "float", "numeric", "decimal", "double", "real", "bool"))
    if is_numeric_type:
        return False

    name_matches_date = (
        any(kw in c_low for kw in ("date", "time", "timestamp"))
        or bool(re.search(r"(?:^|_)(?:ngay[a-z0-9]*|thoi_gian|thoi_diem|created|updated|thang|nam_thang|ky)(?:$|_)", c_low))
    )

    qt = _q_ident(table_name, is_sqlite)
    qc = _q_ident(c_name, is_sqlite)
    try:
        date_probe_where = (
            f"{qc} IS NOT NULL AND TRIM(CAST({qc} AS TEXT)) != ''"
            if is_sqlite
            else f"{qc} IS NOT NULL"
        )
        rows = conn.execute(
            text(build_select(qt, qc, where_expr=date_probe_where, limit_expr=5))
        ).fetchall()
        vals = [str(r[0]).strip() for r in rows if r and r[0] is not None]
        if vals:
            iso_hits = sum(1 for v in vals if _ISO_DATE_RE.match(v))
            if iso_hits / len(vals) >= 0.6:
                return True
            if name_matches_date and any(re.search(r"\d{4}", v) for v in vals):
                return True
            return False
    except Exception:
        pass
    return name_matches_date


def _rank_categorical_column(col_name: str, distinct_cnt: int, row_count: int, is_pk: bool) -> tuple:
    """Score categorical columns for chart usefulness (returns `(score, role_hint)`)."""
    c_low = (col_name or "").lower()
    is_status = any(k in c_low for k in ("trang_thai", "status", "tinh_trang", "kenh", "channel", "loai", "type", "phuong_thuc", "payment", "nhom", "group"))
    is_id_name = _is_id_or_code_col(col_name, is_pk=is_pk)

    score = 0
    if is_id_name:
        score -= 120
    if row_count >= 5 and distinct_cnt >= row_count:
        score -= 90
    if distinct_cnt <= 1:
        score -= 40
    elif 2 <= distinct_cnt <= 8:
        score += 45
    elif 9 <= distinct_cnt <= 30:
        score += 35
    elif distinct_cnt <= 80:
        score += 10
    else:
        score -= 20

    if any(k in c_low for k in ("ten_mon", "vat_lieu", "ten_thuoc", "ten_sp", "san_pham", "danh_muc", "category", "product", "customer", "khach_hang", "nha_cung_cap", "supplier", "department", "region", "country", "city")):
        score += 65
    if is_status:
        score += 50
    if any(k in c_low for k in ("ghi_chu", "note", "desc", "mo_ta", "address", "dia_chi", "email", "url", "image", "photo")):
        score -= 50

    return (score, is_status)


_ORDER_STATUS_COL_RE = re.compile(
    r"(?:^|_)(?:trang_?thai|tinh_?trang|order_?status|invoice_?status|status|state)(?:$|_)",
    re.I,
)


def _classify_status_strings_fallback(values: list) -> tuple[list, list, list]:
    """Classify order status values locally without requiring external imports."""
    import unicodedata

    def _norm(s: str) -> str:
        s = str(s or "").replace("đ", "d").replace("Đ", "D")
        s = unicodedata.normalize("NFKD", s)
        s = "".join(ch for ch in s if not unicodedata.combining(ch))
        return re.sub(r"\s+", " ", s.lower()).strip()

    valid, cancelled, returned = [], [], []
    for raw in values:
        nv = _norm(raw)
        if re.search(r"huy|cancel|khong giao duoc|that bai|void|reject", nv):
            cancelled.append(raw)
        elif re.search(r"tra\s*hang|tra\s*lai|doi\s*tra|hoan\s*tra|hoan\s*hang|hoan\s*don|hang\s*tra\s*ve|returned", nv):
            returned.append(raw)
        else:
            valid.append(raw)
    return valid, cancelled, returned

