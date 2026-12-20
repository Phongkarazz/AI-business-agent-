from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_compute_targeted_hint_raw_s13_b1(*, cleaned=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, k=None, pattern=None, q_low=None, req_limit=None, top_m=None, **_extra):
    pattern = r"(?:giữa|between)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:cao nhất|thấp nhất|highest|lowest)\s+(?:và|and)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:thấp nhất|cao nhất|lowest|highest)"
    cleaned = re.sub(pattern, "", q_low)
    has_largest = any(k in cleaned for k in ["lớn nhất", "cao nhất", "nhiều nhất", "largest", "highest", "most", "rộng nhất", "dẫn đầu"])
    has_smallest = any(k in cleaned for k in ["nhỏ nhất", "thấp nhất", "ít nhất", "smallest", "lowest", "least", "hẹp nhất"])
    is_all_or_comparison = (
        any(k in cleaned for k in ["từng phòng", "các phòng", "tất cả", "toàn bộ", "so sánh", "danh sách", "bảng", "mỗi phòng", "all", "each", "compare", "giữa các nhóm", "giữa nhóm", "nhóm cao nhất và nhóm thấp nhất"])
        or not (has_largest or has_smallest)
    )
    top_m = re.search(r"(?:top\s*|danh\s+sách\s*|lấy\s*|cho\s+tôi\s*)(\d+)", q_low)
    req_limit = int(top_m.group(1)) if top_m else None

    if req_limit:
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} PHÒNG BAN CHÊNH LỆCH LƯƠNG LỚN NHẤT):
SELECT 
d.dept_name AS Department,
ROUND(AVG(s.salary), 2) AS AvgSalary,
MAX(s.salary) AS MaxSalary,
MIN(s.salary) AS MinSalary,
(MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC tính MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary, (MAX(s.salary) - MIN(s.salary)) AS SalarySpread!
2. BẮT BUỘC lọc de.to_date = '9999-01-01' VÀ s.to_date = '9999-01-01'!
3. GROUP BY d.dept_name và ORDER BY SalarySpread DESC LIMIT {req_limit}!
4. TUYỆT ĐỐI KHÔNG xuất danh sách cá nhân từng nhân viên, TUYỆT ĐỐI CẤM dùng HireDate hay DATEDIFF!)
"""
    elif has_largest and has_smallest and not ("nhóm cao nhất và nhóm thấp nhất" in q_low or "giữa nhóm cao nhất" in q_low):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CHÊNH LỆCH LƯƠNG LỚN NHẤT VÀ NHỎ NHẤT):
WITH DeptSalarySpread AS (
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
)
SELECT 
Department,
AvgSalary,
MaxSalary, 
MinSalary, 
SalarySpread
FROM DeptSalarySpread
WHERE SalarySpread = (SELECT MAX(SalarySpread) FROM DeptSalarySpread)
   OR SalarySpread = (SELECT MIN(SalarySpread) FROM DeptSalarySpread)
ORDER BY SalarySpread DESC;
(CẢNH BÁO BẮT BUỘC: Người dùng hỏi cả 2 cực trị LỚN NHẤT VÀ NHỎ NHẤT, BẮT BUỘC dùng CTE và mệnh đề WHERE SalarySpread = MAX OR MIN để CHỈ XUẤT ĐÚNG 2 PHÒNG BAN tương ứng!)
"""
    elif has_smallest and not is_all_or_comparison:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CHÊNH LỆCH LƯƠNG NHỎ NHẤT / HẸP NHẤT):
SELECT 
d.dept_name AS Department,
ROUND(AVG(s.salary), 2) AS AvgSalary,
MAX(s.salary) AS MaxSalary,
MIN(s.salary) AS MinSalary,
(MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread ASC
LIMIT 1;
(CẢNH BÁO: BẮT BUỘC ORDER BY SalarySpread ASC LIMIT 1 để chỉ lấy 1 phòng ban có mức chênh lệch nhỏ nhất!)
"""
    elif has_largest and not is_all_or_comparison:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CHÊNH LỆCH LƯƠNG LỚN NHẤT / RỘNG NHẤT):
SELECT 
d.dept_name AS Department,
ROUND(AVG(s.salary), 2) AS AvgSalary,
MAX(s.salary) AS MaxSalary,
MIN(s.salary) AS MinSalary,
(MAX(s.salary) - MIN(s.salary)) AS SalarySpread
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY SalarySpread DESC
LIMIT 1;
(CẢNH BÁO: BẮT BUỘC ORDER BY SalarySpread DESC LIMIT 1 để chỉ lấy 1 phòng ban có mức chênh lệch lớn nhất!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÂN TÍCH CHÊNH LỆCH MỨC LƯƠNG GIỮA CÁC NHÓM / PHÒNG BAN):
WITH DeptSalaryStats AS (
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary,
    MAX(s.salary) AS MaxSalary,
    MIN(s.salary) AS MinSalary,
    (MAX(s.salary) - MIN(s.salary)) AS SalarySpread,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
)
SELECT 
Department,
AvgSalary,
MaxSalary,
MinSalary,
SalarySpread,
ROUND((MaxSalary - MinSalary) * 100.0 / MinSalary, 2) AS SpreadRatioPct,
Headcount
FROM DeptSalaryStats
ORDER BY SalarySpread DESC;
(CẢNH BÁO BẮT BUỘC: 
1. Khi hỏi 'Phân tích sự chênh lệch mức lương giữa nhóm cao nhất và nhóm thấp nhất', 'chênh lệch lương giữa các nhóm': 
   BẮT BUỘC gom nhóm theo từng phòng ban (đơn vị nhóm nhân sự `d.dept_name`), tính `AvgSalary`, `MaxSalary`, `MinSalary`, `SalarySpread = MAX - MIN` và `Headcount`!
2. BẮT BUỘC ORDER BY SalarySpread DESC để thấy rõ thứ tự xếp hạng từ nhóm có khoảng cách chênh lệch lớn nhất đến nhỏ nhất!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b2(*, k=None, q_low=None, **_extra):
    asks_female_most = any(k in q_low for k in ["nhiều quản lý nữ", "nhiều quản lí nữ", "nhiều nữ", "quản lý nữ nhất", "quản lí nữ nhất", "quản lý nữ", "quản lí nữ"]) and any(k in q_low for k in ["nhiều", "nhất", "top", "cao nhất", "phòng ban nào"])
    asks_male_most = any(k in q_low for k in ["nhiều quản lý nam", "nhiều quản lí nam", "nhiều nam", "quản lý nam nhất", "quản lí nam nhất", "quản lý nam", "quản lí nam"]) and any(k in q_low for k in ["nhiều", "nhất", "top", "cao nhất", "phòng ban nào"])
    
    if asks_female_most and not any(k in q_low for k in ["nam và nữ", "nam nữ", "tỷ lệ nam nữ", "tỉ lệ nam nữ"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ NHIỀU QUẢN LÝ NỮ NHẤT):
SELECT 
d.dept_name AS Department,
SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
COUNT(*) AS TotalManagers,
ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct,
ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY FemaleManagers DESC, d.dept_name ASC;
(BẮT BUỘC:
1. Sắp xếp ORDER BY FemaleManagers DESC, d.dept_name ASC để phòng ban có nhiều quản lý Nữ nhất đứng đầu!
2. Bảng quản lý là dept_manager join với departments qua dept_no và employees qua emp_no.
3. Giới tính trong bảng employees là 'F' (Female) và 'M' (Male).)
"""
    elif asks_male_most and not any(k in q_low for k in ["nam và nữ", "nam nữ", "tỷ lệ nam nữ", "tỉ lệ nam nữ"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (PHÒNG BAN CÓ NHIỀU QUẢN LÝ NAM NHẤT):
SELECT 
d.dept_name AS Department,
SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
COUNT(*) AS TotalManagers,
ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM departments d
JOIN dept_manager dm ON d.dept_no = dm.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
GROUP BY d.dept_name
ORDER BY MaleManagers DESC, d.dept_name ASC;
(BẮT BUỘC:
1. Sắp xếp ORDER BY MaleManagers DESC, d.dept_name ASC để phòng ban có nhiều quản lý Nam nhất đứng đầu!
2. Bảng quản lý là dept_manager join với departments qua dept_no và employees qua emp_no.
3. Giới tính trong bảng employees là 'F' (Female) và 'M' (Male).)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ NAM VÀ NỮ TRONG BAN QUẢN LÝ):
SELECT 
d.dept_name AS Department,
SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers,
SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers,
COUNT(*) AS TotalManagers,
ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct,
ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
GROUP BY d.dept_name
ORDER BY d.dept_name;
(BẮT BUỘC XUẤT ĐẦY ĐỦ CẢ HAI CỘT TỶ LỆ: MalePct VÀ FemalePct! TUYỆT ĐỐI KHÔNG ĐƯỢC THIẾU TỶ LỆ NAM MalePct! BẮT BUỘC GROUP BY d.dept_name ĐỂ MỖI PHÒNG BAN LÀ 1 DÒNG DUY NHẤT!)
"""


def _sp_sp_compute_targeted_hint_raw_s13_b3(*, c=None, k=None, metric_col=None, schema_context=None, t_name=None, **_extra):
    tbl_matches = re.findall(r"-\s*Bảng\s+`?([a-zA-Z0-9_]+)`?:\s*([^\n]+)", schema_context, re.IGNORECASE)
    target_tbl = None
    grp_col = None
    metric_col = None

    sorted_tbl_list = sorted(
        tbl_matches,
        key=lambda x: 0 if any(k in x[0].lower() for k in ["san_pham", "product", "item"]) else (
            1 if any(k in x[0].lower() for k in ["don_hang", "order", "sales", "trans"]) else 2
        )
    )
    for t_name, c_str in sorted_tbl_list:
        c_list = [re.sub(r"[`'\"]", "", c.strip()) for c in c_str.split(",") if c.strip()]
        g_matches = [c for c in c_list if any(k in c.lower() for k in ["danh_muc", "category", "loai", "nhom", "group", "ten", "name", "title"])]
        m_matches = [c for c in c_list if any(k in c.lower() for k in ["gia_von", "gia_ban", "tong_tien", "amount", "total", "gia_tri", "doanh_thu", "revenue", "salary", "price"])]
        if g_matches and m_matches:
            target_tbl = t_name
            grp_col = g_matches[0]
            metric_col = m_matches[0]
            break

    if target_tbl and grp_col and metric_col:
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHẦN TRĂM ĐÓNG GÓP):
WITH GroupStats AS (
SELECT 
    `{grp_col}` AS Nhom,
    ROUND(SUM(`{metric_col}`), 2) AS TongGiaTri,
    COUNT(*) AS SoLuong
FROM `{target_tbl}`
GROUP BY `{grp_col}`
)
SELECT 
Nhom,
TongGiaTri,
ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM GroupStats), 2) AS TyLePhanTram,
SoLuong
FROM GroupStats
ORDER BY TongGiaTri DESC;
(CẢNH BÁO BẮT BUỘC:
1. MỆNH ĐỀ SELECT BẮT BUỘC PHẢI CÓ CỘT TỶ LỆ PHẦN TRĂM: ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM GroupStats), 2) AS TyLePhanTram!
2. TUYỆT ĐỐI KHÔNG ĐƯỢC THIẾU CỘT TyLePhanTram vì câu hỏi yêu cầu rõ tỷ lệ phần trăm đóng góp!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ PHẦN TRĂM ĐÓNG GÓP):
- BẮT BUỘC dùng CTE 2 bước hoặc subquery để tính tổng toàn cục và tỷ lệ phần trăm từng nhóm:
WITH GroupStats AS (
SELECT 
    [Cột Phân Nhóm] AS Nhom,
    ROUND(SUM([Cột Chỉ Số Đo]), 2) AS TongGiaTri,
    COUNT(*) AS SoLuong
FROM [Bảng Dữ Liệu]
GROUP BY [Cột Phân Nhóm]
)
SELECT 
Nhom,
TongGiaTri,
ROUND(TongGiaTri * 100.0 / (SELECT SUM(TongGiaTri) FROM GroupStats), 2) AS TyLePhanTram,
SoLuong
FROM GroupStats
ORDER BY TongGiaTri DESC;
(CẢNH BÁO BẮT BUỘC: Mệnh đề SELECT BẮT BUỘC phải có cột TyLePhanTram tính tỷ lệ % đóng góp!)
"""


def _sp_compute_targeted_hint_raw_s14(**_extra):
    return ""


def extract_tables_from_schema(schema_context: str) -> set[str]:
    """Trích xuất tập hợp tất cả tên bảng hợp lệ từ schema_context."""
    valid_tables = set()
    if not schema_context:
        return valid_tables

    # 1. Định dạng Veraxus: - Bảng `table_name` hoặc - Bảng "Order Details": ...
    for m in re.finditer(
        r"(?:Bảng|Table)\s*(?:`([^`]+)`|\"([^\"]+)\"|'([^']+)'|([a-zA-Z0-9_]+))",
        schema_context,
        re.IGNORECASE,
    ):
        name = next((g for g in m.groups() if g), "")
        if name:
            valid_tables.add(name.lower())
    # 2. Định dạng CREATE TABLE [IF NOT EXISTS] `table_name`
    for m in re.finditer(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:`([^`]+)`|\"([^\"]+)\"|'([^']+)'|([a-zA-Z0-9_]+))",
        schema_context,
        re.IGNORECASE,
    ):
        name = next((g for g in m.groups() if g), "")
        if name:
            valid_tables.add(name.lower())
    # 3. Dấu backtick/ngoặc kép trước dấu hai chấm: `table_name`:
    for m in re.finditer(r"[`'\"]\s*([a-zA-Z0-9_ ][a-zA-Z0-9_ ]*?)\s*[`'\"]\s*:", schema_context):
        valid_tables.add(m.group(1).strip().lower())
    return valid_tables


def validate_hint_against_schema(hint: str, schema_context: str) -> str:
    """Kiểm tra và ngăn chặn triệt để rò rỉ bảng không tồn tại từ hint mẫu sang CSDL khác."""
    if not hint or not schema_context:
        return hint or ""

    valid_tables = extract_tables_from_schema(schema_context)
    if not valid_tables:
        return hint

    # Trích xuất các tên CTE được định nghĩa trong WITH ... AS (lower-case để khớp chuẩn xác)
    cte_names = {c.lower() for c in re.findall(r"\b([a-zA-Z0-9_]+)\s+AS\s*\(", hint, re.IGNORECASE)}

    # Tìm các bảng sau FROM và JOIN trong hint (bỏ qua từ khóa SQL và từ nối tiếng Việt trong chú thích)
    referenced_tables = set()
    _non_table_tokens = {
        "select", "where", "group", "order", "limit", "with", "as", "on", "using",
        "left", "right", "inner", "outer", "cross", "full",
        "giữa", "bảng", "với", "các", "những", "từ", "hai", "ba", "nhau", "nhiều",
    }
    for m in re.finditer(r"\b(?:FROM|JOIN)\s+[`'\"]?([a-zA-Z0-9_]+)[`'\"]?(?=$|[\s,;)`'\"\.])", hint, re.IGNORECASE):
        tbl = m.group(1).lower()
        if tbl not in cte_names and tbl not in _non_table_tokens:
            referenced_tables.add(tbl)

    # Nếu hint yêu cầu bất kỳ bảng nào mà không tồn tại trong CSDL hiện tại:
    for req_tbl in referenced_tables:
        if req_tbl not in valid_tables:
            # Hint này thuộc về CSDL khác! Hủy bỏ ngay để không làm hỏng câu truy vấn.
            return ""

    return hint


def get_targeted_hint(user_query: str, schema_context: str = "", dialect: str = "") -> str:
    """Tự động sinh chỉ dẫn chuyên biệt (Targeted Hint) và lọc triệt để bảng không thuộc CSDL hiện tại."""
    from server.llm.datamate_bridge import detect_legacy_schema_gap
    if detect_legacy_schema_gap(user_query, schema_context=schema_context):
        return ""
    raw_hint = _compute_targeted_hint_raw(user_query, schema_context, dialect)
    return validate_hint_against_schema(raw_hint, schema_context)

