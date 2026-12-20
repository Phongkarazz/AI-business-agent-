from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def generate_followup_questions(
    client,
    provider: str,
    model_name: str,
    user_query: str,
    schema_context: str,
    df: pd.DataFrame,
    lang: str = "vi",
    asked_queries: list[str] | None = None,
) -> list[str]:
    """Tự động sinh 2-3 câu hỏi gợi ý phân tích tiếp nối (Follow-up suggestions) bám sát 100% vào thực thể có thật."""
    if df is None or df.empty:
        return []

    # 1. Chuẩn bị các câu hỏi bám sát thực thể có thật 100% trong kết quả truy vấn
    grounded_questions = generate_grounded_fallback_followups(
        df,
        schema_context=schema_context,
        current_query=user_query,
        lang=lang,
        asked_queries=asked_queries,
    )

    try:
        from server.llm.datamate_bridge import detect_legacy_schema_gap
    except Exception:
        detect_legacy_schema_gap = None

    # 2. Gọi AI để sinh thêm gợi ý (nếu có)
    ai_questions = []
    try:
        sample_str = df.head(5).to_string(index=False)
        prompt = build_followup_prompt(user_query, schema_context, sample_str, lang=lang)
        res, _ = call_llm(client, provider, model_name, prompt)

        if res:
            cleaned = res.strip().strip("`").replace("json\n", "").strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                schema_low = (schema_context or "").lower()
                is_employees_db = "departments" in schema_low or "dept_emp" in schema_low or "salaries" in schema_low

                for q in parsed:
                    if isinstance(q, dict):
                        raw_val = q.get("question") or q.get("prompt") or q.get("query") or next(iter(q.values()), str(q))
                    else:
                        raw_val = str(q)
                    q_str = sanitize_followup_question(raw_val)
                    if not q_str or is_ambiguous_question(q_str) or is_hallucinated_followup(q_str):
                        continue

                    # Lọc sạch cross-database contamination
                    q_low = q_str.lower()
                    if is_employees_db and any(k in q_low for k in ["sản phẩm", "chocolate", "bán chạy", "doanh thu", "sales", "boxes", "quốc gia", "thị trường"]):
                        continue
                    if not is_employees_db and any(k in q_low for k in ["mức lương", "salary", "salaries", "phòng ban", "departments"]):
                        continue
                    if schema_context and detect_legacy_schema_gap is not None:
                        if detect_legacy_schema_gap(q_str, schema_context=schema_context, lang=lang) is not None:
                            continue

                    ai_questions.append(q_str)
    except Exception:
        pass

    # 3. ƯU TIÊN 100% CÁC CÂU HỎI BÁM SÁT CSDL ĐỂ ĐẢM BẢO CHẠY THÀNH CÔNG (VÀ LOẠI BỎ CÂU HỎI TRÙNG LẶP)
    prior_clean = {
        re.sub(r"[^\w\s]", "", (pq or "").lower()).strip()
        for pq in ([user_query] + list(asked_queries or []))
        if pq and str(pq).strip()
    }
    combined = []
    for q in grounded_questions + ai_questions:
        if schema_context and detect_legacy_schema_gap is not None:
            if detect_legacy_schema_gap(q, schema_context=schema_context, lang=lang) is not None:
                continue
        q_clean = re.sub(r"[^\w\s]", "", q.lower()).strip()
        if q_clean not in prior_clean and q not in combined:
            combined.append(q)

    if not combined:
        for q in grounded_questions:
            if q not in combined:
                combined.append(q)

    return combined[:3]


def auto_fix_sakila_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động chuẩn hóa và bảo vệ các truy vấn trên CSDL Sakila (DVD Rental Store):
    - Loại bỏ các điều kiện hallucinated như `WHERE to_date = '9999-01-01'` hay `s.to_date`
    - Chuẩn hóa truy vấn tỷ lệ đóng góp doanh thu theo tháng / theo thể loại
    - Chuẩn hóa truy vấn biến động doanh thu theo tháng
    """
    if not sql or not user_query or _is_crm_tickets_intent(user_query, sql):
        return sql

    q_low = user_query.lower()
    sql_low = sql.lower()

    # 1. Loại bỏ các mệnh đề to_date ảo giác trên Sakila
    if "to_date" in sql_low:
        cleaned_sql = re.sub(r"(?i)\s*(?:where|and)\s+to_date\s*=\s*'9999-01-01'", "", sql)
        cleaned_sql = re.sub(r"(?i)\s*(?:where|and)\s+[a-z0-9_]+\.to_date\s*=\s*'9999-01-01'", "", cleaned_sql)
        cleaned_sql = re.sub(r"(?i)where\s+group\s+by", "GROUP BY", cleaned_sql)
        sql = cleaned_sql.strip()
        sql_low = sql.lower()

    is_sqlite = "sqlite" in (dialect or "").lower()
    date_expr = "strftime('%Y-%m', p.payment_date)" if is_sqlite else "DATE_FORMAT(p.payment_date, '%Y-%m')"

    # 2. Tỷ lệ phần trăm đóng góp doanh thu theo từng tháng (Monthly revenue percentage contribution)
    is_contrib_pct = (
        any(k in q_low for k in ["tỷ lệ", "phần trăm", "đóng góp", "tỷ trọng", "percentage", "contribution", "tỉ trọng", "tỉ lệ", "cơ cấu"])
        and any(k in q_low for k in ["tháng", "month"])
        and any(k in q_low for k in ["doanh thu", "revenue", "sales", "tiền", "amount"])
    )
    if is_contrib_pct:
        has_bad_syntax = (
            "to_date" in sql_low
            or "sales" in sql_low
            or ("contributionpercentage" not in sql_low and "percentage" not in sql_low and "tỷ lệ" not in sql_low)
            or "payment" not in sql_low
        )
        if has_bad_syntax:
            return f"""WITH MonthlyRevenue AS (
    SELECT 
        {date_expr} AS Month,
        SUM(p.amount) AS TotalRevenue
    FROM payment p
    GROUP BY {date_expr}
)
SELECT 
    Month,
    TotalRevenue,
    ROUND(TotalRevenue * 100.0 / (SELECT SUM(TotalRevenue) FROM MonthlyRevenue), 2) AS ContributionPercentage
FROM MonthlyRevenue
ORDER BY Month ASC;"""

    # 3. Biến động doanh thu theo tháng / xu hướng theo thời gian (kèm lượt thuê)
    is_monthly_trend = (
        (
            any(k in q_low for k in ["biến động", "theo tháng", "từng tháng", "hàng tháng", "qua các tháng", "xu hướng", "monthly", "theo thời gian", "qua thời gian", "thời gian", "diễn biến"])
            and any(k in q_low for k in ["doanh thu", "revenue", "thuê", "rental", "sales", "giá trị", "tổng giá trị", "total value", "amount", "tiền", "giao dịch", "thanh toán", "chi tiêu"])
        )
        or any(k in q_low for k in ["xu hướng tổng giá trị", "xu hướng giá trị", "tổng giá trị theo thời gian", "giá trị theo thời gian"])
        and not is_contrib_pct
    )
    if is_monthly_trend:
        has_bad_syntax = (
            "to_date" in sql_low
            or "sales" in sql_low
            or "saledate" in sql_low
            or "payment" not in sql_low
            or "last_update" in sql_low
            or "film" in sql_low
            or "`film`" in sql_low
        )
        if has_bad_syntax:
            return f"""SELECT 
    {date_expr} AS Month,
    SUM(p.amount) AS TotalRevenue,
    COUNT(p.rental_id) AS TotalRentals
FROM payment p
GROUP BY {date_expr}
ORDER BY Month ASC;"""

    # 4. Top khách hàng chi tiêu / tiền mặt nhiều nhất (Sakila Top Customers by Spending)
    is_cust_spending = (
        any(k in q_low for k in ["khách hàng", "customer", "customers"])
        and any(k in q_low for k in ["chi tiêu", "tiền mặt", "nhiều tiền", "nhiều nhất", "lớn nhất", "top", "doanh thu", "spent", "spending", "tiền"])
    )
    if is_cust_spending:
        name_concat = "cu.first_name || ' ' || cu.last_name" if is_sqlite else "CONCAT(cu.first_name, ' ', cu.last_name)"
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        yr_m = re.search(r'\b(20\d{2})\b', q_low)
        yr_cond = f"WHERE strftime('%Y', p.payment_date) = '{yr_m.group(1)}'" if (yr_m and is_sqlite) else (f"WHERE YEAR(p.payment_date) = {yr_m.group(1)}" if yr_m else "")
        return f"""SELECT 
    cu.customer_id,
    {name_concat} AS CustomerName,
    SUM(p.amount) AS TotalSpent
FROM customer cu
JOIN payment p ON cu.customer_id = p.customer_id
{yr_cond}
GROUP BY cu.customer_id, CustomerName
ORDER BY TotalSpent DESC
LIMIT {lim_val};"""

    # 5. Tỷ lệ phần trăm đóng góp doanh thu / thanh toán theo City trong Sakila
    is_city_contrib = (
        any(k in q_low for k in ["thành phố", "city"])
        and any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "percentage", "contribution", "đóng góp", "tỷ trọng", "tỉ trọng", "cơ cấu"])
    )
    if is_city_contrib:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        has_bad_syntax = (
            "to_date" in sql_low
            or "film" in sql_low
            or "city" not in sql_low
            or "payment" not in sql_low
            or ("contributionpercentage" not in sql_low and "percentage" not in sql_low and "tỷ lệ" not in sql_low)
            or "avgamount desc" in sql_low
        )
        if has_bad_syntax:
            return f"""WITH CityRevenue AS (
    SELECT 
        ct.city_id,
        ct.city AS City,
        COUNT(DISTINCT p.payment_id) AS TotalPayments,
        ROUND(SUM(p.amount), 2) AS TotalAmount
    FROM city ct
    JOIN address addr ON ct.city_id = addr.city_id
    JOIN customer cu ON addr.address_id = cu.address_id
    JOIN payment p ON cu.customer_id = p.customer_id
    GROUP BY ct.city_id, ct.city
)
SELECT 
    City,
    TotalPayments,
    TotalAmount,
    ROUND(TotalAmount * 100.0 / (SELECT SUM(TotalAmount) FROM CityRevenue), 2) AS ContributionPercentage
FROM CityRevenue
ORDER BY TotalAmount DESC
LIMIT {lim_val};"""

    # 6. So sánh số tiền / doanh thu trung bình giữa các thành phố trong Sakila
    is_city_avg = (
        any(k in q_low for k in ["thành phố", "city"])
        and any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"])
        and not is_city_contrib
    )
    if is_city_avg:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        has_bad_syntax = (
            "to_date" in sql_low
            or "film" in sql_low
            or "city" not in sql_low
            or "address" not in sql_low
            or "avg" not in sql_low
        )
        if has_bad_syntax:
            return f"""SELECT 
    ct.city AS City,
    COUNT(DISTINCT p.payment_id) AS TotalPayments,
    ROUND(SUM(p.amount), 2) AS TotalAmount,
    ROUND(AVG(p.amount), 2) AS AvgAmount
FROM city ct
JOIN address addr ON ct.city_id = addr.city_id
JOIN customer cu ON addr.address_id = cu.address_id
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY ct.city_id, ct.city
ORDER BY AvgAmount DESC
LIMIT {lim_val};"""

    # 7. Top thành phố theo tổng thanh toán / doanh số trong Sakila
    is_city_total = (
        any(k in q_low for k in ["thành phố", "city"])
        and any(k in q_low for k in ["tổng", "doanh thu", "doanh số", "thanh toán", "payment", "tiền", "số tiền", "cao nhất", "nhiều nhất", "lớn nhất", "top", "so sánh"])
        and not is_city_contrib
        and not is_city_avg
    )
    if is_city_total:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        has_bad_syntax = (
            "to_date" in sql_low
            or "film" in sql_low
            or "city" not in sql_low
            or "payment" not in sql_low
            or "avgamount desc" in sql_low
        )
        if has_bad_syntax:
            return f"""SELECT 
    ct.city AS City,
    COUNT(DISTINCT p.payment_id) AS TotalPayments,
    ROUND(SUM(p.amount), 2) AS TotalAmount,
    ROUND(AVG(p.amount), 2) AS AvgAmount
FROM city ct
JOIN address addr ON ct.city_id = addr.city_id
JOIN customer cu ON addr.address_id = cu.address_id
JOIN payment p ON cu.customer_id = p.customer_id
GROUP BY ct.city_id, ct.city
ORDER BY TotalAmount DESC
LIMIT {lim_val};"""

    # 8. Top phim / tựa đề phim có doanh thu / tiền cao nhất (Sakila Top Films by Revenue)
    is_film_rev = (
        any(k in q_low for k in ["phim", "film", "bộ phim", "tựa đề", "tên phim", "movie"])
        and any(k in q_low for k in ["doanh thu", "tiền", "số tiền", "cao nhất", "nhiều nhất", "top", "lớn nhất", "revenue", "sales"])
    )
    if is_film_rev:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        has_bad_syntax = (
            "to_date" in sql_low
            or "sales" in sql_low
            or "film" not in sql_low
            or "payment" not in sql_low
        )
        if has_bad_syntax:
            return f"""SELECT 
    f.title AS FilmTitle,
    SUM(p.amount) AS TotalRevenue,
    COUNT(r.rental_id) AS RentalCount
FROM film f
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p ON r.rental_id = p.rental_id
GROUP BY f.film_id, f.title
ORDER BY TotalRevenue DESC
LIMIT {lim_val};"""

    # 9. Top diễn viên đóng nhiều phim / doanh thu cao nhất (Sakila Top Actors)
    is_actor_top = (
        any(k in q_low for k in ["diễn viên", "actor", "actors"])
        and any(k in q_low for k in ["nhiều phim", "đóng nhiều", "doanh thu", "top", "cao nhất", "phim nhất"])
    )
    if is_actor_top:
        limit_m = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        lim_val = int(limit_m.group(1)) if limit_m else 10
        name_concat = "a.first_name || ' ' || a.last_name" if is_sqlite else "CONCAT(a.first_name, ' ', a.last_name)"
        has_bad_syntax = "actor" not in sql_low or "film_actor" not in sql_low
        if has_bad_syntax:
            return f"""SELECT 
    a.actor_id,
    {name_concat} AS ActorName,
    COUNT(fa.film_id) AS FilmCount
FROM actor a
JOIN film_actor fa ON a.actor_id = fa.actor_id
GROUP BY a.actor_id, ActorName
ORDER BY FilmCount DESC
LIMIT {lim_val};"""

    return sql

