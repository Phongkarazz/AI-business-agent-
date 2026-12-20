from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def build_sql_prompt(schema_context: str, dialect: str, user_query: str, lang: str = "vi") -> str:
    """Xây dựng prompt tạo câu lệnh SQL với độ chính xác Schema tuyệt đối và Dynamic Few-Shot In-Context Learning."""
    dialect_hint = get_dialect_hints(dialect, lang=lang)
    db_specific_rules = get_db_specific_rules(schema_context, user_query=user_query)
    targeted_hint = get_targeted_hint(user_query, schema_context, dialect=dialect)

    # Dynamic Few-Shot In-Context Learning (Top 2 most relevant gold-standard examples)
    few_shots = select_dynamic_few_shots(user_query, schema_context=schema_context, dialect=dialect, top_k=2)
    few_shot_block = format_few_shots_for_prompt(few_shots, dialect=dialect, lang=lang)

    if lang == "en":
        return f"""You are a world-class SQL engineer.
=== ACTUAL DATABASE SCHEMA ===
{schema_context}
==============================

Dialect Notice: {dialect_hint}

BUSINESS QUERY DECOMPOSITION RULES (MANDATORY COMPLIANCE):
1. EXTRACT ALL CONDITIONAL ENTITIES: Before writing SQL, explicitly verify whether the query contains conditions on MONEY/SALARY/TIME.
2. PRESERVE COMPARISON OPERATORS: If the query involves comparisons (less than, greater than, average), the SQL MUST include corresponding operators or functions in WHERE or HAVING. NEVER omit comparison criteria to produce an oversimplified query.
3. MULTI-STEP CTE WORKFLOW: If the problem requires 2 or more logical steps (e.g., finding the first department/value then comparing with the average, ranking/percentiles), USE 'WITH ... AS' (CTE) syntax to decompose each calculation step cleanly, transparently, and accurately.

STRICT RULES:
1. PURE SCHEMA GROUNDING & DYNAMIC ADAPTATION:
   - ONLY use tables, views, and columns that appear in the SCHEMA above. NEVER invent or assume table/column names from other domains (e.g. departments, salaries, sales, film).
   - If the user explicitly asks for an attribute, dimension, or metric that DOES NOT EXIST anywhere in the ACTUAL DATABASE SCHEMA above (for example: order return rate / refund, customer age, customer gender, inventory/stock, discount, shipping fee when no matching column exists), DO NOT drop that constraint and DO NOT substitute an unrelated column or fabricate SQL! Instead, return strictly one line starting with:
     `UNANSWERABLE: <concise explanation of which requested column/data is missing in this database>`
{db_specific_rules}
2. HISTORICAL DATES:
   - Anchor relative dates to `(SELECT MAX(date_col) FROM table_name)`.
3. EXACT MATCHING:
   - Use flexible pattern matching (e.g. `LIKE '%term%'` or exact match) when querying textual categories and names.
4. SYNTAX PRECISION:
   - Use `COUNT(*)` or `COUNT(column)`, never `COUNT()`.
   - Ensure all parentheses () and quotes are balanced.
   - Wrap identifiers in backticks ` when needed.
5. CLEAN OUTPUT:
   - Return ONLY the single executable raw SQL statement (starting with SELECT or WITH), OR a single line starting with `UNANSWERABLE: ...` if the requested columns/data do not exist in the schema.
   - No markdown code blocks, no extra explanations, no comments.
{few_shot_block}
{targeted_hint}
User Query: "{user_query}"
SQL Query:"""

    return f"""Bạn là chuyên gia SQL hàng đầu thế giới.

=== SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ ===
{schema_context}
====================================

Lưu ý Dialect: {dialect_hint}

QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ (BẮT BUỘC TUÂN THỦ):
1. TRÍCH XUẤT TẤT CẢ THỰC THỂ ĐIỀU KIỆN: Trước khi viết SQL, hãy tự kiểm tra xem câu hỏi có chứa điều kiện về TIỀN/LƯƠNG/THỜI GIAN không.
2. NẾU CÂU HỎI CÓ SO SÁNH (nhỏ hơn, lớn hơn, trung bình): Câu SQL BẮT BUỘC phải chứa các hàm hoặc toán tử so sánh tương ứng trong WHERE hoặc HAVING. TUYỆT ĐỐI KHÔNG được tự ý bỏ qua điều kiện so sánh để viết câu lệnh đơn giản hơn.
3. NẾU BÀI TOÁN CẦN TỪ 2 BƯỚC LOGIC TRỞ LÊN (ví dụ: tìm giá trị đầu tiên/phòng ban đầu tiên rồi so sánh với trung bình, phân vị/cohorts): HÃY DÙNG CÚ PHÁP 'WITH ... AS' (CTE) để chia nhỏ từng bước tính toán một cách tường minh, rõ ràng và chuẩn xác.

QUY TẮC BẮT BUỘC (TUÂN THỦ TUYỆT ĐỐI):
1. TUÂN THỦ SCHEMA TUYỆT ĐỐI & TRUNG THỰC DỮ LIỆU (PURE SCHEMA GROUNDING):
   - CHỈ ĐƯỢC PHÉP SỬ DỤNG các bảng, view và cột xuất hiện thực tế trong SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ ở trên.
   - Tuyệt đối KHÔNG tự ý bịa đặt hoặc gọi các bảng từ CSDL khác (như departments, salaries, employees, sales, film...).
   - NẾU CÂU HỎI YÊU CẦU THUỘC TÍNH, CHIỀU PHÂN TÍCH HOẶC CHỈ SỐ HOÀN TOÀN KHÔNG CÓ TRONG SCHEMA THỰC TẾ (ví dụ: tỷ lệ hoàn trả đơn hàng, độ tuổi, giới tính, chiết khấu, tồn kho, phí vận chuyển khi không có cột lưu trữ tương ứng):
     TUYỆT ĐỐI KHÔNG tự ý bỏ bớt điều kiện đó hay thay bằng cột khác để bịa câu SQL! Thay vào đó, chỉ trả về đúng 1 dòng bắt đầu bằng:
     `UNANSWERABLE: Dữ liệu hiện tại không có cột/thông tin về <khái niệm còn thiếu>.`
   - NẾU CÂU HỎI HOÀN TOÀN NGOÀI PHẠM VI DỮ LIỆU KINH DOANH (ví dụ: chào hỏi, sức khỏe, thời tiết, lập trình chung, thơ ca): TUYỆT ĐỐI KHÔNG sinh câu lệnh SQL hoặc cố tình truy vấn các bảng không liên quan.
   - Với câu hỏi hợp lệ đơn giản: dùng SELECT đơn trực tiếp. Với bài toán đa bước: dùng CTE (`WITH ... AS`) theo Quy tắc Phân rã Nghiệp vụ ở trên!
{db_specific_rules}
2. XỬ LÝ THỜI GIAN TRÊN DỮ LIỆU LỊCH SỬ (QUAN TRỌNG):
   - CSDL doanh nghiệp chứa dữ liệu các năm lịch sử (không phải realtime hôm nay).
   - Khi người dùng hỏi các mốc thời gian tương đối ('trong năm qua', 'gần đây', '12 tháng gần nhất', 'năm gần nhất'):
     + TUYỆT ĐỐI KHÔNG dùng `CURRENT_DATE()`, `CURDATE()`, `NOW()` nếu dữ liệu là lịch sử vì sẽ bị 0 dòng!
     + BẮT BUỘC dùng mốc ngày lớn nhất trong dữ liệu:
       * Trên MySQL: `WHERE date_col >= DATE_SUB((SELECT MAX(date_col) FROM table_name), INTERVAL 1 YEAR)`
       * Trên SQLite: `WHERE date_col >= date((SELECT MAX(date_col) FROM table_name), '-1 year')`
3. ĐỐI CHIẾU GIÁ TRỊ THỰC TẾ & TÌM KIẾM MỀM DẺO:
   - Tham khảo phần "DANH SÁCH GIÁ TRỊ MẪU THỰC TẾ TRONG CSDL" (nếu có) trong Schema để chọn đúng giá trị lọc.
   - Dùng `LIKE '%từ_khóa%'` hoặc khớp chính xác tùy theo yêu cầu câu hỏi để tránh trả về 0 dòng.
4. CÚ PHÁP CHUẨN XÁC & TỐI ƯU HIỆU NĂNG:
   - Dùng `COUNT(*)` hoặc `COUNT(column)`, TUYỆT ĐỐI KHÔNG dùng `COUNT()`.
   - Cân đối tuyệt đối số lượng dấu mở ngoặc '(' và đóng ngoặc ')'.
   - Bọc tên bảng và tên cột trong dấu backtick ` nếu có chứa ký tự đặc biệt hoặc khoảng trắng.
   - CẢNH BÁO CÚ PHÁP WHERE:
     * TUYỆT ĐỐI KHÔNG dùng hàm gộp `MAX()`, `AVG()`, `SUM()` trực tiếp trong mệnh đề `WHERE` (Lỗi MySQL 1111 Invalid use of group function). BẮT BUỘC bọc trong subquery: `WHERE col = (SELECT MAX(col) FROM tbl)` hoặc dùng `s.to_date = '9999-01-01'`.
     * TUYỆT ĐỐI KHÔNG dùng hàm `TO_DATE()` trên MySQL (Lỗi 1305). Cột ngày trong MySQL đã là kiểu `DATE` sẵn!
   - VỚI CÂU HỎI TOP N / DANH SÁCH / XẾP HẠNG:
        BẮT BUỘC: Mỗi thực thể chỉ được xuất hiện DUY NHẤT 1 LẦN với TỔNG HOẶC MAX TÍCH LŨY (`SUM(...)` hoặc `MAX(...)`), `GROUP BY` và `ORDER BY ... DESC LIMIT N`!
        TUYỆT ĐỐI KHÔNG SELECT rời rạc mà không `GROUP BY` vì sẽ bị lặp lại cùng một thực thể nhiều lần!
    - VỚI CÂU HỎI THEO THỜI GIAN / THEO THÁNG / THEO QUÝ / XU HƯỚNG:
         + TUYỆT ĐỐI CẤM DÙNG `LIMIT 10` (Bởi vì 1 năm có đủ 12 tháng, nếu dùng LIMIT 10 sẽ bị cắt mất tháng 6 hoặc tháng 12!).
         + BẮT BUỘC `ORDER BY ... ASC` để biểu đồ đường vẽ liền mạch, chuẩn xác theo đúng trình tự thời gian!
         + TUYỆT ĐỐI KHÔNG tự bịa ra các cột so sánh cùng kỳ (như 'Last Year Sales', 'Current Year Sales', 'Change In Sales', 'Percentage Change') trừ khi câu hỏi yêu cầu rõ ràng so sánh cùng kỳ năm trước (YoY/MoM)! Khi hỏi xu hướng đơn thuần, CHỈ SELECT [Cột Ngày/Tháng], SUM([Chỉ số]), COUNT(*)!
         + TUYỆT ĐỐI KHÔNG gán Last Year và Current Year bằng cùng một biểu thức làm chênh lệch bằng $0 và 0.00%!
      + Khi người dùng hỏi dạng danh sách số nhiều thực thể đối tượng ('Danh sách...', 'Top N...', 'Những nhân viên/sản phẩm...', 'Các khách hàng/quốc gia...'): BẮT BUỘC tuân thủ đúng số N trong câu hỏi (Ví dụ: 'Top 10' -> BẮT BUỘC `LIMIT 10`, 'Top 5' -> `LIMIT 5`). Nếu không ghi rõ số N, mặc định dùng `LIMIT 10`. TUYỆT ĐỐI KHÔNG dùng `LIMIT 1` hoặc tự ý giảm số lượng xuống 5 khi người dùng yêu cầu Top 10!
      + TUYỆT ĐỐI KHÔNG áp dụng `LIMIT 10` cho câu hỏi thời gian, chuỗi xu hướng qua các tháng/năm ('qua các tháng', 'theo tháng', 'biến động theo thời gian') vì 1 năm phải có đủ 12 tháng!
     + Luôn ưu tiên `JOIN` theo các cột khóa chính/khóa ngoại để câu truy vấn chạy siêu tốc trong chớp mắt (< 0.1s).
     + Với các bảng chứa lịch sử nhiều bản ghi cho 1 thực thể (ví dụ: bảng lương `salaries` có nhiều dòng cho cùng một nhân viên): BẮT BUỘC dùng `MAX(salary)` và `GROUP BY` theo nhân viên (hoặc lọc ngày gần nhất `to_date = '9999-01-01'`) để KHÔNG bị lặp lại 1 người nhiều lần và giúp MySQL chạy siêu tốc!
      + VỚI CÂU HỎI VỀ TỶ LỆ / PHẦN TRĂM ĐÓNG GÓP / TỶ TRỌNG (ví dụ: 'Tỷ lệ phần trăm đóng góp của từng nhóm vào tổng...', 'Tỷ trọng đóng góp...'):
        MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CỘT TỶ LỆ PHẦN TRĂM: `ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM ...), 2) AS TyLePhanTram` (hoặc Percentage)!
        TUYỆT ĐỐI CẤM chỉ SELECT tên nhóm và tổng tiền mà bỏ quên cột tỷ lệ phần trăm đóng góp!
        Bảng kết quả phải gồm tên đối tượng, tổng giá trị và tỷ lệ phần trăm đóng góp để hiển thị trực quan và vẽ biểu đồ tròn Donut cho người dùng.
      + CẢNH BÁO BẮT BUỘC VỀ CHỈ SỐ ĐO LƯỜNG TRONG MỆNH ĐỀ SELECT (CHỐNG LỖI CHỈ IN TÊN ĐỐI TƯỢNG & MẤT BIỂU ĐỒ):
        Khi câu hỏi hỏi đối tượng/danh sách đối tượng (Tên thuốc, Tên món, Sản phẩm, Mặt hàng, Vật liệu, Nhân viên, Khách hàng, Quốc gia, Đội ngũ, Kênh bán...) gắn với chỉ số đo lường (doanh thu, thành tiền, số lượng, lương, công nợ...) như 'vượt trên mức trung bình', 'cao hơn trung bình', 'dưới trung bình', 'vượt mức X', 'trên X', 'dưới X', 'cao nhất', 'thấp nhất', 'top N' hoặc dùng mệnh đề HAVING:
        1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CHỨA CẢ CỘT ĐỊNH DANH (Tên thuốc, Tên sản phẩm, Tên nhân viên, Quốc gia, Đội ngũ...) VÀ CỘT CHỈ SỐ ĐO LƯỜNG ĐƯỢC TÍNH TOÁN (`SUM(...) AS TotalSales / tong_doanh_thu`, `SUM(...) AS TotalBoxesSold / tong_so_luong`, `COUNT(...)`)!
        2. Nếu so sánh với MỨC TRUNG BÌNH ('vượt trên mức trung bình', 'cao hơn trung bình', 'dưới mức trung bình') trên bảng giao dịch/hóa đơn: BẮT BUỘC phải `GROUP BY` theo đối tượng trong CTE (`WITH grouped AS (SELECT entity_col, SUM(metric_col) AS total_metric FROM ... GROUP BY entity_col)`) rồi mới lọc `WHERE total_metric > (SELECT AVG(total_metric) FROM grouped)` và `SELECT entity_col, total_metric FROM grouped ORDER BY total_metric DESC`!
        3. TUYỆT ĐỐI CẤM chỉ SELECT mỗi 1 cột tên thực thể mà bỏ quên cột doanh thu/số lượng/mức lương đi kèm!
5. ĐỊNH DẠNG ĐẦU RA (QUAN TRỌNG NHẤT):
   - CHỈ TRẢ VỀ DUY NHẤT 1 CÂU LỆNH SQL THUẦN (bắt đầu bằng chữ SELECT hoặc WITH), HOẶC đúng 1 dòng `UNANSWERABLE: <lý do thiếu cột/dữ liệu>` nếu schema không đủ thông tin.
   - TUYỆT ĐỐI KHÔNG bọc trong markdown code block (```sql hoặc ```), TUYỆT ĐỐI KHÔNG đặt dấu backtick ` ở đầu hay cuối câu lệnh (`SELECT...).
   - TUYỆT ĐỐI KHÔNG thêm bất kỳ comment (#, --), không thêm lời giải thích nào bên ngoài khi trả về SQL.
{few_shot_block}
{targeted_hint}
Câu hỏi của người dùng: "{user_query}"
Câu lệnh SQL:"""


def build_fix_prompt(schema_context: str, dialect: str, user_query: str, sql_query: str, reason_or_error: str, lang: str = "vi") -> str:
    """Xây dựng prompt yêu cầu LLM sửa lại SQL khi gặp lỗi, kết quả rỗng (0 dòng) hoặc không qua self-check."""
    dialect_hint = get_dialect_hints(dialect, lang=lang)
    db_specific_rules = get_db_specific_rules(schema_context, user_query=user_query)
    targeted_hint = get_targeted_hint(user_query, schema_context, dialect=dialect)

    # Dynamic Few-Shot In-Context Learning for self-healing
    few_shots = select_dynamic_few_shots(user_query, schema_context=schema_context, dialect=dialect, top_k=1)
    few_shot_block = format_few_shots_for_prompt(few_shots, dialect=dialect, lang=lang)

    if lang == "en":
        return f"""You are a senior SQL expert. The SQL query you generated needs adjustments on {dialect}.

=== ACTUAL DATABASE SCHEMA ===
{schema_context}
==============================
Dialect Notice: {dialect_hint}

Original Query: "{user_query}"

Previous SQL:
{sql_query}

SYSTEM FEEDBACK:
{reason_or_error}

SCHEMA GUIDELINES & TEMPLATES:
{db_specific_rules}
{few_shot_block}
{targeted_hint}
FIX INSTRUCTIONS:
1. If result returned 0 rows due to CURRENT_DATE(), NOW(), CURDATE() or overly strict date filtering: Anchor to `(SELECT MAX(date_col) FROM table_name)` or remove restrictive date filters to fetch real data!
2. If 'Table or column doesn't exist': Carefully check the SCHEMA above and ONLY use tables and columns that exist in the Schema.
3. If syntax error: Use `COUNT(*)`, ensure balanced parentheses ().
4. If a `no such column` error occurs on one table, first check whether that column exists in a related table in the SCHEMA (e.g., JOIN product/employee/customer tables) before concluding `UNANSWERABLE:`. If the requested metric/column truly does not exist anywhere in the schema, return `UNANSWERABLE: <concise reason>`. Otherwise return ONLY the single corrected raw SQL query (starting with SELECT or WITH). No markdown, no comments, no explanations."""

    return f"""Bạn là chuyên gia SQL. Câu lệnh SQL bạn vừa sinh ra CẦN ĐƯỢC ĐIỀU CHỈNH LẠI trên {dialect}.

=== SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ ===
{schema_context}
====================================
Lưu ý Dialect: {dialect_hint}

Câu hỏi gốc: "{user_query}"

Câu SQL trước đó:
{sql_query}

THÔNG BÁO TỪ HỆ THỐNG:
{reason_or_error}

QUY TẮC & MẪU SQL CHUẨN CỦA CSDL NÀY:
{db_specific_rules}
{few_shot_block}
{targeted_hint}
HƯỚNG DẪN ĐIỀU CHỈNH BẮT BUỘC:
1. Nếu lỗi 'Table or column doesn't exist': Nhìn kỹ SCHEMA ở trên và CHỈ DÙNG đúng các bảng/cột có trong CSDL này. TUYỆT ĐỐI KHÔNG dùng bảng hoặc cột ngoài schema!
2. BẢNG EMPLOYEES: Không có cột dept_no! BẮT BUỘC JOIN qua dept_emp de: `FROM employees e JOIN dept_emp de ON e.emp_no = de.emp_no JOIN departments d ON de.dept_no = d.dept_no JOIN salaries s ON e.emp_no = s.emp_no`.
3. Nếu ở mục QUY TẮC & MẪU SQL CHUẨN hoặc CHỈ DẪN TRỰC TIẾP ở trên có mẫu cú pháp chuẩn (kể cả CTE `WITH ...`), BẮT BUỘC tuân thủ đúng cấu trúc mẫu đó!
4. Nếu kết quả trả về 0 dòng dữ liệu do dùng CURRENT_DATE(), NOW(), CURDATE() hoặc lọc thời gian quá chặt: Hãy thay thế bằng `(SELECT MAX(date_col) FROM table_name)` làm mốc ngày gần nhất hoặc bỏ điều kiện lọc thời gian để lấy dữ liệu thực tế!
5. Nếu lỗi `no such column` trên 1 bảng, hãy kiểm tra xem cột đó có nằm ở bảng liên kết khác trong SCHEMA (VD: JOIN sang bảng sản phẩm/nhân viên/khách hàng) trước khi kết luận `UNANSWERABLE:`. Chỉ trả về `UNANSWERABLE: <lý do>` khi cột/chỉ số thực sự không tồn tại ở bất kỳ bảng nào. Ngược lại, CHỈ TRẢ VỀ DUY NHẤT CÂU SQL THUẦN (bắt đầu bằng chữ SELECT hoặc WITH), không giải thích, không thêm comment."""


def build_self_check_prompt(schema_context: str, user_query: str, sql_query: str, sample_str: str, lang: str = "vi") -> str:
    """Xây dựng prompt cho bước AI QA self-check."""
    if lang == "en":
        return f"""You are a QA SQL Validator.
Schema: {schema_context}
Original Query: "{user_query}"
SQL: {sql_query}
5 sample rows: {sample_str}

Check if the SQL accurately and fully answers the question:
1. Does SQL strictly use actual existing tables and columns from the Schema?
2. Does SQL compute the requested metrics properly?

IMPORTANT: "ly_do" (reason) MUST be concise, MAX 20 words.
If SQL is valid, simply state "SQL is valid" or equivalent.
Return ONLY JSON, no markdown: {{"day_du": true/false, "ly_do": "..."}}"""

    return f"""Bạn là chuyên gia QA kiểm định SQL.
Schema: {schema_context}
Câu hỏi gốc: "{user_query}"
SQL: {sql_query}
5 dòng mẫu: {sample_str}

Kiểm tra SQL có trả lời ĐÚNG và ĐẦY ĐỦ câu hỏi không:
1. SQL có dùng đúng các bảng và cột thực tế có trong Schema không?
2. SQL có tính toán đúng yêu cầu của câu hỏi không?

QUAN TRỌNG: "ly_do" PHẢI ngắn gọn, TỐI ĐA 20 từ.
Nếu SQL đã đúng, chỉ cần ghi "SQL hợp lệ" hoặc tương đương.
Trả về DUY NHẤT JSON, không markdown, không giải thích thêm: {{"day_du": true/false, "ly_do": "..."}}"""


def build_anomaly_prompt(user_query: str, x_col: str, y_col: str, points: list, lang: str = "vi") -> str:
    """Xây dựng prompt giải thích các điểm bất thường dữ liệu."""
    if lang == "en":
        return f"""You are a Senior Business Data Analyst.
User Query: "{user_query}"
Statistical outliers detected on axis {x_col}, values {y_col}: {points}
Provide a 1-2 sentence concise hypothesis on potential business causes (e.g., seasonality, promotions, campaigns).
Output ONLY 1 short paragraph, no bullet points, no markdown headers."""

    return f"""Bạn là chuyên gia phân tích dữ liệu kinh doanh.
Câu hỏi gốc của người dùng: "{user_query}"
Các điểm bất thường (outlier, theo phương pháp IQR) phát hiện trên trục {x_col}, giá trị {y_col}: {points}
Đưa ra 1-2 câu nhận xét/giả thuyết ngắn gọn về nguyên nhân kinh doanh có thể xảy ra (VD: mùa vụ, khuyến mãi, sự kiện...).
Chỉ trả lời 1 đoạn văn ngắn, không markdown, không liệt kê gạch đầu dòng."""

