from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def strip_comments_and_literals(sql: str) -> str:
    """Loại bỏ comment SQL (#, --, /* */) và chuỗi ký tự trước khi kiểm tra an toàn và cú pháp."""
    # Bỏ comment dạng block /* ... */
    sql = re.sub(r'/\*.*?\*/', '', sql, flags=re.DOTALL)
    # Bỏ comment dạng dòng -- ...
    sql = re.sub(r'--[^\n]*', '', sql)
    # Bỏ comment dạng dòng # ...
    sql = re.sub(r'#[^\n]*', '', sql)
    # Bỏ chuỗi ký tự '...' và "..."
    sql = re.sub(r"'[^']*'", "''", sql)
    sql = re.sub(r'"[^"]*"', '""', sql)
    return sql


def auto_balance_parentheses(sql: str) -> str:
    """Tự động phát hiện và đóng dấu ngoặc ')' bị thiếu trước các từ khóa AS, FROM hoặc cuối dòng."""
    if not sql:
        return sql
    cleaned = strip_comments_and_literals(sql)
    diff = cleaned.count("(") - cleaned.count(")")
    if diff <= 0:
        return sql

    lines = sql.splitlines()
    fixed_lines = []
    for line in lines:
        c_line = strip_comments_and_literals(line)
        l_diff = c_line.count("(") - c_line.count(")")
        if l_diff > 0:
            if re.search(r"\bAS\b", line, re.IGNORECASE):
                line = re.sub(r"(\s+)(AS\b)", ")" * l_diff + r"\1\2", line, count=1, flags=re.IGNORECASE)
            elif line.strip().endswith(","):
                line = line.rstrip().rstrip(",") + (")" * l_diff) + ","
            else:
                line = line + (")" * l_diff)
        fixed_lines.append(line)

    result = "\n".join(fixed_lines)
    final_diff = strip_comments_and_literals(result).count("(") - strip_comments_and_literals(result).count(")")
    if final_diff > 0:
        result = result.rstrip().rstrip(";") + (")" * final_diff)
    return result


def check_parentheses_balance(sql: str) -> tuple[bool, str]:
    """Kiểm tra số lượng dấu mở ngoặc '(' và đóng ngoặc ')' trong SQL."""
    cleaned = strip_comments_and_literals(sql)
    open_count = cleaned.count("(")
    close_count = cleaned.count(")")
    if open_count != close_count:
        return False, f"Lỗi cú pháp SQL: Thừa hoặc thiếu dấu ngoặc đơn () (Có {open_count} dấu '(' nhưng có {close_count} dấu ')')."
    return True, ""


def clean_sql_query(sql: str) -> str:
    """Loại bỏ hoàn toàn markdown backtick, code blocks, tiền tố thừa và tự động sửa dính chữ từ khóa SQL (FROMemployees -> FROM employees)."""
    if not sql:
        return ""
    s = sql.strip()
    # 1. Bóc code block ```sql ... ```
    m = re.search(r"```(?:sql|json)?\s*([\s\S]*?)\s*```", s, re.IGNORECASE)
    if m:
        s = m.group(1).strip()

    # 2. Xóa các tiền tố markdown thừa (dấu backtick đơn `, ```)
    s = re.sub(r"^```(?:sql|json)?\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*```$", "", s)
    s = s.strip().strip("`").strip()

    # 3. Tự động tách khoảng trắng cho các ký tự dính (SELECT* -> SELECT *, LIMIT10 -> LIMIT 10, GROUPBY -> GROUP BY)
    # Tuyệt đối KHÔNG dùng regex \bKEYWORD(?=[a-zA-Z]) vì sẽ phá hỏng các định danh/alias hợp lệ như JoinedCount, SelectedDate, FromDate...
    s = re.sub(r"\bSELECT\*", "SELECT *", s, flags=re.IGNORECASE)
    s = re.sub(r"\bLIMIT(\d+)\b", r"LIMIT \1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bGROUPBY\b", "GROUP BY", s, flags=re.IGNORECASE)
    s = re.sub(r"\bORDERBY\b", "ORDER BY", s, flags=re.IGNORECASE)

    # 4. Tìm vị trí SELECT hoặc WITH đầu tiên nếu có lời dẫn hoặc câu lệnh DDL thừa phía trước
    match_kw = re.search(r"\b(SELECT|WITH)\b", s, re.IGNORECASE)
    if match_kw and match_kw.start() > 0:
        s = s[match_kw.start():].strip()

    # 5. Tự động cân bằng dấu ngoặc đơn () nếu bị thiếu dấu đóng ngoặc trước AS/FROM
    s = auto_balance_parentheses(s)

    # 6. Tự động sửa các lỗi cú pháp phổ biến của Small LLMs
    # 6.0 Sửa lỗi thiếu mở ngoặc sau hàm ROUND (VD: ROUND AVG(x), 2) -> ROUND(AVG(x), 2))
    s = re.sub(r"\bROUND\s+AVG\(", "ROUND(AVG(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bROUND\s+SUM\(", "ROUND(SUM(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bROUND\s+COUNT\(", "ROUND(COUNT(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bROUND\s+MAX\(", "ROUND(MAX(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bROUND\s+MIN\(", "ROUND(MIN(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bROUND\s+COALESCE\(", "ROUND(COALESCE(", s, flags=re.IGNORECASE)

    # 6.1 Xóa dấu phẩy thừa trước các mệnh đề ORDER BY, GROUP BY, FROM, WHERE, HAVING, LIMIT
    s = re.sub(r",\s*(ORDER\s+BY|GROUP\s+BY|FROM|WHERE|HAVING|LIMIT)\b", r" \1", s, flags=re.IGNORECASE)

    # 6.2 Sửa lỗi bí danh bảng de.dept_name -> d.dept_name (dept_emp không có cột dept_name)
    s = re.sub(r"\bde\.dept_name\b", "d.dept_name", s, flags=re.IGNORECASE)

    # 6.3 Sửa lỗi tên bảng thiếu s: FROM/JOIN department -> FROM/JOIN departments
    s = re.sub(r"\b(FROM|JOIN)\s+department\b(?!\s+(?:AS\s+)?departments\b)", r"\1 departments", s, flags=re.IGNORECASE)

    # 6.4 Khi đếm số lần tăng lương lịch sử hoặc nhóm theo năm/thời gian (GROUP BY / PARTITION BY YEAR/from_date):
    # Tự động gỡ bỏ triệt để to_date = '9999-01-01' để lấy đủ toàn bộ lịch sử (tránh lỗi chỉ ra 2 năm 2001-2002)
    if re.search(r"(?:GROUP\s+BY|PARTITION\s+BY)\s+.*(?:YEAR|from_date|saledate|hire_date|hireyear|strftime)", s, re.IGNORECASE) or re.search(r"COUNT\s*\(\s*s\.salary\s*\)|raisecount", s, re.IGNORECASE):
        s = re.sub(r"\s*AND\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]\s*AND", " WHERE", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*WHERE\s+[a-zA-Z0-9_.]*to_date\s*=\s*['\"]9999-01-01['\"]", "", s, flags=re.IGNORECASE)

    # 6.5 Sửa lỗi tên cột không tồn tại s.salary_date -> s.from_date
    s = re.sub(r"\b(?:[a-zA-Z0-9_]+\.)?salary_date\b", "s.from_date", s, flags=re.IGNORECASE)

    # 6.5 Tự động sửa lỗi tính thâm niên trừ năm to_date 9999 (gây ra lỗi 8,014 năm phi lý) và xóa cột HireYear = 9999
    if re.search(r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)\s*-\s*YEAR\s*\(", s, re.IGNORECASE):
        s = re.sub(
            r"YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)\s*-\s*YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?hire_date\s*\)\s*(?:AS\s+[a-zA-Z0-9_]+)?",
            "ROUND(DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25, 2) AS YearsOfService",
            s,
            flags=re.IGNORECASE
        )
    s = re.sub(r",?\s*YEAR\s*\(\s*(?:[a-zA-Z0-9_]+\.)?to_date\s*\)\s*AS\s+[a-zA-Z0-9_]*HireYear\b", "", s, flags=re.IGNORECASE)

    # 6.6 Sửa lỗi Unknown column 's.dept_no' hoặc 'e.dept_no' (salaries và employees không có dept_no, phải qua dept_emp)
    if re.search(r"\b[se]\.dept_no\b", s, re.IGNORECASE):
        s = re.sub(r"\b[se]\.dept_no\b", "de.dept_no", s, flags=re.IGNORECASE)
        if not re.search(r"\bdept_emp\b", s, re.IGNORECASE) and re.search(r"\bJOIN\s+departments\s+d\b", s, re.IGNORECASE):
            s = re.sub(
                r"(\bJOIN\s+departments\s+d\s+ON\b)",
                r"JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01' \1",
                s,
                count=1,
                flags=re.IGNORECASE
            )

    # 6.7 Sửa lỗi mô hình dùng COUNT để tính total_salary / salary (COUNT đếm người, không phải lương)
    if re.search(r"COUNT\s*\([^)]*\)\s*AS\s+[a-zA-Z0-9_]*(?:salary|budget)\b", s, re.IGNORECASE):
        s = re.sub(
            r"COUNT\s*\([^)]*\)\s*AS\s+([a-zA-Z0-9_]*(?:salary|budget)\b)",
            r"SUM(s.salary) AS \1",
            s,
            flags=re.IGNORECASE
        )
        if not re.search(r"\b(?:JOIN|FROM)\s+salaries\b", s, re.IGNORECASE):
            if re.search(r"\bJOIN\s+dept_emp\s+de\b[^\n]*", s, re.IGNORECASE):
                s = re.sub(
                    r"(\bJOIN\s+dept_emp\s+de\b[^\n]*)",
                    r"\1\nJOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'",
                    s,
                    count=1,
                    flags=re.IGNORECASE
                )
            elif re.search(r"\bFROM\s+departments\s+d\b", s, re.IGNORECASE):
                s = re.sub(
                    r"(\bFROM\s+departments\s+d\b)",
                    r"\1\nJOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'\nJOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'",
                    s,
                    count=1,
                    flags=re.IGNORECASE
                )

    # 6.8 Sửa lỗi tên cột bảng CSDL Chocolates phổ biến của LLMs:
    # g.Country / geo.Country -> g.Geo / geo.Geo (CSDL Awesome Chocolates chỉ có cột Geo)
    s = re.sub(r"\b(g|geo)\.country\b", r"\1.Geo", s, flags=re.IGNORECASE)

    # 6.9 Sửa triệt để lỗi Self-Join tạo 2 cột năm (Year1, Year2 / AvgSalary1, AvgSalary2 / SalaryChange) khi hỏi mức lương qua các năm
    if bool(re.search(r"\b(year\s*[12]|year_[12]|avgsalary\s*[12]|avg_salary\s*[12]|salary\s*[12]|salary_[12]|salarychange|salary_change)\b", s, re.IGNORECASE)) and "salaries" in s.lower():
        is_sqlite_syn = "strftime" in s.lower()
        if is_sqlite_syn:
            return """SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY Year ASC"""
        else:
            return """SELECT 
    YEAR(s.from_date) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC"""
    # pr.ProductName -> pr.Product
    s = re.sub(r"\b(pr|products?)\.product_?name\b", r"\1.Product", s, flags=re.IGNORECASE)
    # pe.SalespersonName -> pe.Salesperson
    s = re.sub(r"\b(pe|people)\.salesperson_?name\b", r"\1.Salesperson", s, flags=re.IGNORECASE)

    return s.strip().strip("`").rstrip(";").strip()


def extract_requested_limit(user_query: str) -> int | None:
    """Trích xuất số lượng N mà người dùng yêu cầu (ví dụ: Top 10, Top 5, 10 nhân viên, danh sách 10...)."""
    if not user_query:
        return None
    from server.engine.agent import extract_ordinal_rank
    if extract_ordinal_rank(user_query) is not None:
        return None
    # Bỏ qua nếu là bách phân vị Top N% hoặc Top N phần trăm
    cleaned_query = re.sub(r"\btop\s*\d+\s*(?:%|phần\s*trăm|percent)", "", user_query, flags=re.IGNORECASE)

    # 1. Khớp Top N, TopN (VD: Top 10, top 5, top10, top3) - nhưng không kèm %
    m = re.search(r"\btop\s*(\d+)\b", cleaned_query, re.IGNORECASE)
    if m:
        return int(m.group(1))

    # Loại trừ các biểu thức điều kiện ngưỡng (vd: 'ít nhất 2 phòng ban', 'từ 5 đơn hàng') để không nhận nhầm thành Limit
    cleaned = re.sub(r"\b(?:ít nhất|tối thiểu|từ|qua|hơn|trên|dưới|nhiều hơn|nhỏ hơn|lớn hơn)\s+\d+\s+(?:nhân viên|người|chức danh|vị trí|phòng ban|phòng|sản phẩm|khách hàng|đơn hàng|món)\b", "", cleaned_query, flags=re.IGNORECASE)

    # 2. Khớp các biến thể tiếng Việt: '10 nhân viên', '10 người', '10 chức danh', '10 sản phẩm'
    m2 = re.search(r"\b(\d+)\s+(?:nhân viên|người|chức danh|vị trí|phòng ban|phòng|sản phẩm|khách hàng|đơn hàng|món)\b", cleaned, re.IGNORECASE)
    if m2:
        return int(m2.group(1))

    # 3. Khớp 'danh sách 10', 'lấy 10', 'cho tôi 10'
    m3 = re.search(r"\b(?:danh\s+sách|lấy|cho\s+tôi|xem)\s+(\d+)\b", cleaned, re.IGNORECASE)
    if m3:
        return int(m3.group(1))

    # 4. Nhận diện các câu hỏi cực trị đơn lẻ (Singular Top 1 / Quán quân):
    # VD: "ai là nhân viên xuất sắc nhất", "nhân viên nào bán chạy nhất", "sản phẩm nào có doanh thu cao nhất", "ai bán nhiều nhất"
    q_low = user_query.lower()
    is_asking_single_entity = any(k in q_low for k in [
        "ai là", "ai bán", "ai có", "người nào", "nhân viên nào", "sản phẩm nào", 
        "mặt hàng nào", "quốc gia nào", "nước nào", "khách hàng nào", "đội nào", 
        "team nào", "tháng nào", "năm nào", "quý nào", "đâu là", "ai đứng đầu",
        "ai dẫn đầu", "ai đạt"
    ])
    has_superlative = any(k in q_low for k in [
        "nhất", "xuất sắc nhất", "cao nhất", "thấp nhất", "nhiều nhất", "ít nhất",
        "bán chạy nhất", "lớn nhất", "nhỏ nhất", "đỉnh nhất", "giỏi nhất",
        "dẫn đầu", "quán quân", "vô địch", "top 1"
    ])
    # Không áp dụng LIMIT 1 nếu câu hỏi rõ ràng hỏi so sánh 2 đầu hoặc theo từng nhóm/thời gian
    is_multi_request = any(k in q_low for k in ["từng", "mỗi", "các", "tất cả", "danh sách", "top ", "và thấp nhất", "và ít nhất"])
    if (is_asking_single_entity and has_superlative) and not is_multi_request:
        return 1

    # Trường hợp câu hỏi có "xuất sắc nhất" hoặc "cao nhất" kết hợp danh từ số ít (nhân viên xuất sắc nhất) mà không có từ hỏi "ai"
    if any(k in q_low for k in ["nhân viên xuất sắc nhất", "người xuất sắc nhất", "sản phẩm bán chạy nhất", "quán quân doanh số", "best seller", "top 1"]) and not is_multi_request:
        return 1

    return None


def enforce_top_n_limit(sql: str, user_query: str) -> str:
    """Tự động khóa mệnh đề LIMIT N khi câu hỏi của người dùng có chứa Top N (ví dụ Top 5, Top 10, Top 3).
    Nếu là câu hỏi chuỗi thời gian qua các tháng/năm mà không yêu cầu Top N, tự động gỡ bỏ LIMIT để không bị cắt xén dữ liệu.
    Nếu là câu hỏi Kép 2 Đầu Cực Trị (Top N Cao Nhất VÀ Bottom M Thấp Nhất), bảo toàn toàn bộ N + M dòng."""
    if not sql or not user_query:
        return sql
    from server.engine.agent import extract_ordinal_rank, rewrite_ranked_entity_sql
    sql = rewrite_ranked_entity_sql(sql, user_query, use_round_half_up=False)
    if extract_ordinal_rank(user_query) is not None:
        return sql
    from server.llm.prompts import parse_top_bottom_extremes
    is_dual_ext, top_n_ext, bot_n_ext = parse_top_bottom_extremes(user_query)
    if is_dual_ext:
        sql_low = sql.lower()
        if any(k in sql_low for k in ["rn_high", "rn_low", "union", "row_number"]):
            limit_m = re.search(r"\bLIMIT\s+(\d+)\s*;?$", sql, re.IGNORECASE)
            if limit_m and int(limit_m.group(1)) < (top_n_ext + bot_n_ext):
                sql = re.sub(r"\s+LIMIT\s+\d+\s*;?$", "", sql, flags=re.IGNORECASE).rstrip(";").strip()
        return sql

    top_n = extract_requested_limit(user_query)
    if not top_n:
        q_low = user_query.lower()
        is_time_trend = any(k in q_low for k in [
            "qua các tháng", "từng tháng", "theo tháng", "xu hướng", "biến động theo thời gian", 
            "qua các năm", "theo từng năm", "thay đổi như thế nào", "biến động", "thời gian", 
            "dòng thời gian", "qua thời gian", "từng mốc thời gian", "qua các mốc thời gian"
        ])
        is_threshold = any(k in q_low for k in ["vượt", "trên", "dưới", "cao hơn", "lớn hơn", "thấp hơn", "nhỏ hơn", "nhiều hơn", "ít hơn", "từ", "ít nhất", "tối thiểu", "tối đa", ">", "<", ">=", "<="]) and any(char.isdigit() for char in q_low)
        is_pareto = any(k in q_low for k in ["pareto", "80/20", "80-20", "tích lũy", "tích luỹ", "cumulative"]) or re.search(r'\b(4\d|5\d|6\d|7\d|8\d|9\d)\s*%', q_low)
        if is_time_trend or is_threshold or is_pareto:
            sql = re.sub(r"\s+LIMIT\s+\d+\s*;?$", "", sql, flags=re.IGNORECASE).rstrip(";").strip()
            sql = re.sub(r"\bLIMIT\s+\d+\b", "", sql, flags=re.IGNORECASE).rstrip(";").strip()
        return sql

    # Khóa LIMIT ở câu query ngoài cùng
    limit_match = re.search(r"\bLIMIT\s+(\d+)\b(?=[^)]*$)", sql, re.IGNORECASE)
    if limit_match:
        existing_limit = int(limit_match.group(1))
        if existing_limit != top_n:
            sql = re.sub(r"\bLIMIT\s+\d+\b(?=[^)]*$)", f"LIMIT {top_n}", sql, flags=re.IGNORECASE)
    else:
        sql = sql.rstrip(";").strip() + f" LIMIT {top_n}"
    return sql


def auto_fix_active_headcount_per_year_query(sql: str, user_query: str, dialect: str = "MySQL") -> str:
    """Tự động phát hiện và chuẩn hóa câu hỏi về số lượng nhân viên còn đang làm việc qua từng năm
    (Active Headcount by Year) trong CSDL Employees.
    Ví dụ: 'Từ năm 1985 đến 2002 có bao nhiêu nhân viên còn đang làm việc'
    """
    if not user_query:
        return sql
    q_low = user_query.lower()

    is_headcount_intent = (
        any(k in q_low for k in ["bao nhiêu nhân viên", "số lượng nhân viên", "có bao nhiêu người", "nhân viên còn đang làm việc", "nhân viên đang làm việc", "nhân sự đang làm việc", "nhân sự còn làm việc", "còn đang làm việc", "đang làm việc", "headcount", "active headcount", "số nhân viên"])
        and any(k in q_low for k in ["từ năm", "qua từng năm", "qua các năm", "theo từng năm", "theo năm", "mỗi năm", "hàng năm", "từng năm", "1985", "2002"])
        and not any(k in q_low for k in ["lương", "salary", "thu nhập", "cao nhất", "thấp nhất", "lớn nhất", "top 1", "top 5", "top 10", "doanh số", "doanh thu", "sales"])
    )

    if not is_headcount_intent:
        return sql

    start_year = 1985
    end_year = 2002

    m_range = re.search(r"(?:từ\s*(?:năm\s*)?)?(\d{4})\s*(?:đến|-|tới)\s*(?:năm\s*)?(\d{4})", q_low)
    if m_range:
        try:
            start_year = int(m_range.group(1))
            end_year = int(m_range.group(2))
        except (ValueError, IndexError):
            pass

    is_sqlite = "sqlite" in (dialect or "").lower()

    if is_sqlite:
        return f"""WITH RECURSIVE Years(year) AS (
    SELECT {start_year}
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < {end_year}
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON CAST(strftime('%Y', de.from_date) AS INTEGER) <= y.year 
    AND (de.to_date = '9999-01-01' OR CAST(strftime('%Y', de.to_date) AS INTEGER) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;"""
    else:
        return f"""WITH RECURSIVE Years AS (
    SELECT {start_year} AS year
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < {end_year}
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON YEAR(de.from_date) <= y.year 
    AND (de.to_date = '9999-01-01' OR YEAR(de.to_date) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;"""

