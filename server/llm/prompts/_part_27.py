from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s11(*, c=None, cleaned=None, concat_expr=None, d_name=None, dept_filter=None, dept_map=None, eff_limit=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_employees_db=None, is_lowest=None, is_singular=None, is_sqlite=None, is_year_top_earner=None, k=None, keywords=None, m_target_year=None, metric_col=None, op=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, t_name=None, target_dept=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, **_extra):
    if is_year_top_earner:
        return _sp_sp_compute_targeted_hint_raw_s11_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 4. Top nhân viên lương cao nhất hiện tại toàn công ty hoặc theo phòng ban
    elif (
        any(k in q_low for k in ["lương cao nhất", "thu nhập cao nhất", "mức lương cao nhất", "lương thấp nhất", "thu nhập thấp nhất", "highest paid", "highest salary", "kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền nhiều nhất"])
        or (
            any(k in q_low for k in ["top", "danh sách", "những", "ai", "ai là", "xếp hạng", "người nào"])
            and any(k in q_low for k in ["lương", "thu nhập", "salary", "tiền"])
            and any(k in q_low for k in ["cao nhất", "thấp nhất", "cao", "nhiều nhất"])
        )
    ) and any(k in q_low for k in ["nhân viên", "nhân sự", "toàn công ty", "công ty", "người", "ai", "sales", "phòng", "employee", "employees"]) and not any(k in q_low for k in ["tăng trưởng", "tốc độ", "mỗi năm", "tăng lương trung bình", "quỹ lương", "tổng quỹ lương", "tổng lương", "chi phí lương"]):
        return _sp_sp_compute_targeted_hint_raw_s11_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 4.98 Danh sách phòng ban có mức lương trung bình trên/dưới một ngưỡng (VD: trên $70,000)
    elif (
        any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "department"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below", "over"])
        and not any(k in q_low for k in ["so sánh", "đối chiếu", "vs", "giữa", "chiếm bao nhiêu", "tỷ trọng", "phần trăm trong tổng"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 4.99 Tỷ trọng chi phí lương của một phòng ban cụ thể trong tổng chi phí toàn công ty
    elif (
        any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng", "đóng góp bao nhiêu"])
        and any(k in q_low for k in ["tổng chi phí", "tổng quỹ lương", "tổng lương", "toàn công ty", "trong tổng"])
        and any(k in q_low for k in ["production", "sales", "development", "marketing", "research", "finance", "customer service", "quality management", "human resources", "sản xuất", "kinh doanh", "phát triển", "tiếp thị", "nghiên cứu", "tài chính", "nhân sự"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5. Tổng quỹ lương / Tổng mức lương theo phòng ban & Biến động qua các năm
    elif any(k in q_low for k in ["quỹ lương", "ngân sách lương", "tổng chi trả lương", "chi phí lương", "tổng mức lương", "tổng lương", "tổng thu nhập"]) or (
        any(k in q_low for k in ["mức lương", "lương", "salary"]) and any(k in q_low for k in ["phòng ban", "phòng", "department"]) and any(k in q_low for k in ["xu hướng", "thay đổi", "biến động", "qua các năm", "theo năm", "hàng năm"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5.86 Nhân viên nhận lương cao hơn mức lương trung bình của người có cùng chức danh (Title)
    elif (
        any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee"])
        and any(k in q_low for k in ["cao hơn", "vượt", "thấp hơn", "higher", "above", "lower", "below"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "avg salary", "average salary"])
        and any(k in q_low for k in ["cùng chức danh", "chức danh", "title", "same title"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5.87 Top nhân viên có tỷ lệ tăng lương ấn tượng nhất: so sánh mức lương đầu tiên khi vào công ty và mức lương hiện tại
    elif (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and (
            any(k in q_low for k in ["đầu tiên", "khởi điểm", "lúc vào", "khi vào", "gia nhập", "initial", "starting", "first salary"])
            or any(k in q_low for k in ["hiện tại", "bây giờ", "đến nay", "current", "latest"])
        )
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5.875 Nhân viên từng bị giảm lương trong lịch sử làm việc tại công ty
    elif (
        (
            any(k in q_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in q_low for k in ["lương", "salary"]) and any(k in q_low for k in ["bị giảm", "bị hạ", "tụt", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách"])
        and not any(k in q_low for k in ["phòng ban", "các phòng", "department", "nhân sự lại sụt giảm", "nhân sự sụt giảm", "số lượng nhân sự", "quy mô nhân sự"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5.88 Nhân viên được tăng lương nhiều lần nhất nhưng mức lương hiện tại vẫn dưới ngưỡng (ví dụ: dưới $60,000)
    elif (
        any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"])
        and any(k in q_low for k in ["dưới", "thấp hơn", "chưa tới", "không quá", "<"])
        and any(k in q_low for k in ["lương", "salary", "mức lương", "$"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 5.9 Nhân viên có số lần tăng lương ít hơn N lần nhưng lương thuộc top cao nhất / top X%
    elif (
        any(k in q_low for k in ["tăng lương", "lần tăng"])
        and any(k in q_low for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "fewer", "less than", "under"])
        and any(k in q_low for k in ["top", "cao nhất", "mức lương", "lương", "%", "phần trăm"])
        and not any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 6.0 Tra cứu thông tin / phòng ban của nhân viên cụ thể theo mã số (ví dụ: 10042, 10048)
    elif re.search(r"\b100\d{2}\b", q_low) or (any(k in q_low for k in ["nhân viên", "emp_no", "mã"]) and any(k in q_low for k in ["10042", "10048", "không có department", "không có phòng ban", "phòng ban của", "tra cứu"])):
        return _sp_sp_compute_targeted_hint_raw_s11_b11(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 6. Nhân viên có từ N lần tăng lương trở lên
    elif (
        any(k in q_low for k in ["tăng lương", "lần tăng lương", "tăng lương trở lên", "được tăng lương"])
        and not any(k in q_low for k in ["ít hơn", "dưới", "nhỏ hơn", "chưa quá", "chưa tới", "tối đa", "fewer", "less than", "under"])
        and not ("%" in q_low or "phần trăm" in q_low)
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b12(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7.0 Quản lý có lương thấp hơn nhân viên cấp dưới trực thuộc cùng phòng ban
    elif (
        any(k in q_low for k in ["manager", "trưởng phòng", "ban quản lý", "quản lý", "lãnh đạo phòng"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "trực thuộc", "cùng phòng"])
        and any(k in q_low for k in ["thấp hơn", "kém hơn", "cao hơn", "lớn hơn", "vượt", "so sánh", "chênh lệch", "thấp hơn cả", "thua"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s11_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7. Danh sách Manager hiện tại của từng phòng ban kèm mức lương mới nhất
    elif (
        any(k in q_low for k in ["manager", "trưởng phòng", "ban quản lý", "lãnh đạo phòng"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary"])
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "tỷ lệ"])
        and not any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên", "thấp hơn", "kém hơn", "cao hơn", "so sánh", "chênh lệch", "thấp hơn cả", "thua", "subordinate", "vượt"])
    ):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (DANH SÁCH MANAGER HIỆN TẠI CỦA TỪNG PHÒNG BAN KÈM LƯƠNG MỚI NHẤT):
SELECT 
    d.dept_name AS Department,
    CONCAT(e.first_name, ' ', e.last_name) AS ManagerName,
    s.salary AS CurrentSalary
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees e ON dm.emp_no = e.emp_no
JOIN salaries s ON dm.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
ORDER BY CurrentSalary DESC;
(BẮT BUỘC lọc dm.to_date = '9999-01-01' VÀ s.to_date = '9999-01-01' để lấy đúng 9 Trưởng phòng hiện tại! TUYỆT ĐỐI KHÔNG DÙNG SUM(salary) toàn công ty hay sinh cột TotalCompanyValue!)
"""

    # 7.1 Những ai từng giữ chức vụ Manager lâu nhất trong lịch sử công ty
    elif any(k in q_low for k in ["manager", "trưởng phòng", "quản lý"]) and any(k in q_low for k in ["lâu nhất", "dài nhất", "thâm niên nhất"]) and any(k in q_low for k in ["lịch sử", "từng giữ", "từng làm", "trước đến nay"]):
        return _sp_sp_compute_targeted_hint_raw_s11_b13(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7.2 Top N chức danh có thâm niên trung bình cao nhất tại công ty
    elif (
        not any(k in q_low for k in ["nhân sự", "nhân viên", "danh sách", "liệt kê", "ai là", "mức lương", "lương", "salary", "%", "dưới", "ít hơn"])
        and any(k in q_low for k in ["chức danh", "title", "vị trí"])
        and any(k in q_low for k in ["thâm niên", "tenure", "cống hiến", "gắn bó", "lâu năm", "lâu nhất"])
        and any(k in q_low for k in ["trung bình", "avg", "cao nhất", "nhiều nhất", "top"])
    ):
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} CHỨC DANH CÓ THÂM NIÊN TRUNG BÌNH CAO NHẤT TẠI CÔNG TY):
SELECT 
    t.title AS Title,
    ROUND(AVG(DATEDIFF(IF(t.to_date = '9999-01-01', '2002-08-01', t.to_date), e.hire_date) / 365.25), 2) AS AvgYearsOfService,
    COUNT(DISTINCT e.emp_no) AS TotalEmployees
FROM titles t
JOIN employees e ON t.emp_no = e.emp_no
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY AvgYearsOfService DESC
LIMIT {req_limit};
(CẢNH BÁO: Bảng employees KHÔNG CÓ CỘT YearsOfService và KHÔNG CÓ to_date! BẮT BUỘC tính thâm niên bằng DATEDIFF(IF(t.to_date = '9999-01-01', '2002-08-01', t.to_date), e.hire_date) / 365.25! TUYỆT ĐỐI KHÔNG JOIN salaries hay departments!)
"""
    return _sp_compute_targeted_hint_raw_s12(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_compute_targeted_hint_raw_s11_b1(*, d_name=None, dept_filter=None, dept_map=None, eff_limit=None, is_lowest=None, is_singular=None, k=None, keywords=None, m_target_year=None, order_dir=None, q_low=None, target_yr=None, top_m=None, **_extra):
    target_yr = m_target_year.group(1)
    dept_map = [
        (["sales", "kinh doanh", "bán hàng"], "Sales"),
        (["marketing", "tiếp thị"], "Marketing"),
        (["development", "phát triển", "lập trình", "dev"], "Development"),
        (["research", "nghiên cứu", "r&d"], "Research"),
        (["finance", "tài chính", "kế toán"], "Finance"),
        (["production", "sản xuất"], "Production"),
        (["human resources", "nhân sự", "hr", "tuyển dụng"], "Human Resources"),
        (["quality management", "quản lý chất lượng", "qa", "qc", "chất lượng"], "Quality Management"),
        (["customer service", "chăm sóc khách hàng", "cskh", "dịch vụ khách hàng"], "Customer Service"),
    ]
    dept_filter = ""
    for keywords, d_name in dept_map:
        if any(k in q_low for k in keywords):
            dept_filter = f" AND d.dept_name = '{d_name}'"
            break
    is_singular = any(k in q_low for k in ["ai là người", "ai là", "ai kiếm", "ai có", "người nào", "nhân viên nào", "who is", "who earned"]) and not any(k in q_low for k in ["top", "danh sách", "những", "các"])
    eff_limit = int(top_m.group(1)) if top_m else (1 if is_singular else 10)
    is_lowest = any(k in q_low for k in ["thấp nhất", "ít nhất", "nhỏ nhất", "lowest"])
    order_dir = "ASC" if is_lowest else "DESC"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NGƯỜI KIẾM NHIỀU TIỀN NHẤT / LƯƠNG CAO NHẤT NĂM {target_yr}):
SELECT 
e.emp_no,
CONCAT(e.first_name, ' ', e.last_name) AS FullName,
d.dept_name AS Department,
s.salary AS Salary,
s.from_date AS FromDate,
s.to_date AS ToDate
FROM salaries s
JOIN employees e ON s.emp_no = e.emp_no
JOIN dept_emp de ON e.emp_no = de.emp_no 
AND de.from_date <= '{target_yr}-12-31' 
AND de.to_date >= '{target_yr}-01-01'
JOIN departments d ON de.dept_no = d.dept_no
WHERE YEAR(s.from_date) = {target_yr}{dept_filter}
ORDER BY s.salary {order_dir}
LIMIT {eff_limit};
(CẢNH BÁO BẮT BUỘC:
1. Bảng salaries chứa cột 'salary', TUYỆT ĐỐI KHÔNG DÙNG 'amount' hay 's.amount'!
2. Lọc đúng năm {target_yr} bằng: WHERE YEAR(s.from_date) = {target_yr}! TUYỆT ĐỐI KHÔNG dùng to_date = '9999-01-01'!
3. Bảng phân công là 'dept_emp' (KHÔNG PHẢI 'dept_employee'), cột tên phòng ban là d.dept_name trong bảng departments!
4. Sắp xếp ORDER BY s.salary {order_dir} LIMIT {eff_limit}!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b2(*, d_name=None, dept_filter=None, dept_map=None, eff_limit=None, is_singular=None, k=None, keywords=None, q_low=None, req_limit=None, top_m=None, **_extra):
    dept_map = [
        (["sales", "kinh doanh", "bán hàng"], "Sales"),
        (["marketing", "tiếp thị"], "Marketing"),
        (["development", "phát triển", "lập trình", "dev"], "Development"),
        (["research", "nghiên cứu", "r&d"], "Research"),
        (["finance", "tài chính", "kế toán"], "Finance"),
        (["production", "sản xuất"], "Production"),
        (["human resources", "nhân sự", "hr", "tuyển dụng"], "Human Resources"),
        (["quality management", "quản lý chất lượng", "qa", "qc", "chất lượng"], "Quality Management"),
        (["customer service", "chăm sóc khách hàng", "cskh", "dịch vụ khách hàng"], "Customer Service"),
    ]
    dept_filter = ""
    for keywords, d_name in dept_map:
        if any(k in q_low for k in keywords):
            dept_filter = f" AND d.dept_name = '{d_name}'"
            break
    is_singular = any(k in q_low for k in ["ai là người", "ai là", "ai kiếm", "ai có", "người nào", "nhân viên nào", "who is", "who earned"]) and not any(k in q_low for k in ["top", "danh sách", "những", "các"])
    eff_limit = int(top_m.group(1)) if top_m else (1 if is_singular else req_limit)
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP NHÂN VIÊN LƯƠNG CAO NHẤT):
SELECT 
e.emp_no,
CONCAT(e.first_name, ' ', e.last_name) AS FullName,
d.dept_name AS Department,
s.salary AS CurrentSalary
FROM salaries s
JOIN employees e ON s.emp_no = e.emp_no
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
WHERE s.to_date = '9999-01-01'{dept_filter}
ORDER BY CurrentSalary DESC
LIMIT {eff_limit};
(CẢNH BÁO BẮT BUỘC: Lọc đúng s.to_date = '9999-01-01' và de.to_date = '9999-01-01' để lấy đúng lương hiện tại của từng nhân viên duy nhất, không bị trùng lặp lịch sử nhiều năm, và BẮT BUỘC dùng đúng LIMIT {eff_limit} theo câu hỏi người dùng!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b3(*, k=None, op=None, q_low=None, thresh_match=None, thresh_val=None, **_extra):
    thresh_val = "70000"
    thresh_match = re.search(r'[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(?:k|nghìn|ngàn|usd|\$))?', q_low)
    if thresh_match:
        raw_t = thresh_match.group(1).replace(",", "").replace(".", "")
        try:
            val_t = float(raw_t)
            if val_t < 1000 and any(k in q_low for k in ["k", "nghìn", "ngàn"]):
                val_t *= 1000
            thresh_val = str(int(val_t))
        except Exception:
            pass
    op = "<" if any(k in q_low for k in ["dưới", "thấp hơn", "nhỏ hơn", "<", "<=", "below", "less than", "under"]) else ">"
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (LỌC PHÒNG BAN THEO NGƯỠNG LƯƠNG TRUNG BÌNH {op} {thresh_val}):
BẮT BUỘC dùng mệnh đề HAVING AvgSalary {op} {thresh_val} trên hàm gộp AVG(s.salary), TUYỆT ĐỐI KHÔNG DÙNG WHERE s.salary {op} {thresh_val}!
(Giải thích: WHERE s.salary {op} {thresh_val} sẽ lọc từng cá nhân nhân viên trước khi gom nhóm, khiến TẤT CẢ 9 phòng ban đều bị trả về vì mọi phòng ban đều có nhân viên lương {op} {thresh_val}. Cần lọc TRÊN MỨC TRUNG BÌNH CỦA CẢ PHÒNG bằng HAVING!)
BẮT BUỘC xuất ra cả cột Phòng ban (Department), Quy mô (Headcount) và Lương trung bình (AvgSalary) để hiển thị biểu đồ và thẻ KPI:
SELECT 
d.dept_name AS Department,
COUNT(DISTINCT de.emp_no) AS Headcount,
ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
HAVING AvgSalary {op} {thresh_val}
ORDER BY AvgSalary DESC;
"""


def _sp_sp_compute_targeted_hint_raw_s11_b4(*, q_low=None, target_dept=None, **_extra):
    target_dept = "Production"
    for k_d, v_d in [
        ("production", "Production"), ("sản xuất", "Production"),
        ("sales", "Sales"), ("kinh doanh", "Sales"), ("bán hàng", "Sales"),
        ("development", "Development"), ("phát triển", "Development"),
        ("marketing", "Marketing"), ("tiếp thị", "Marketing"),
        ("research", "Research"), ("nghiên cứu", "Research"),
        ("finance", "Finance"), ("tài chính", "Finance"),
        ("customer service", "Customer Service"), ("chăm sóc khách hàng", "Customer Service"),
        ("quality management", "Quality Management"), ("quản lý chất lượng", "Quality Management"),
        ("human resources", "Human Resources"), ("nhân sự", "Human Resources")
    ]:
        if k_d in q_low:
            target_dept = v_d
            break
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỔNG CHI PHÍ LƯƠNG TOÀN CÔNG TY VÀ TỶ TRỌNG CỦA PHÒNG BAN {target_dept.upper()}):
Yêu cầu: Tính tổng chi phí lương hiện tại của công ty VÀ cho biết phòng ban {target_dept} đang chiếm bao nhiêu phần trăm trong tổng chi phí đó.
BẮT BUỘC dùng CTE tổng hợp chi phí lương và UNION ALL giữa phòng ban {target_dept} và các phòng ban còn lại để biểu đồ Donut / Pie trực quan:
WITH DeptSalaries AS (
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    SUM(s.salary) AS TotalSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
),
CompanyStats AS (
SELECT SUM(TotalSalary) AS TotalCompanySalary FROM DeptSalaries
)
SELECT 
d.Department,
d.Headcount,
d.TotalSalary,
c.TotalCompanySalary,
ROUND(d.TotalSalary * 100.0 / c.TotalCompanySalary, 2) AS Percentage
FROM DeptSalaries d
CROSS JOIN CompanyStats c
WHERE d.Department = '{target_dept}'
UNION ALL
SELECT 
'Các phòng ban còn lại' AS Department,
SUM(d.Headcount) AS Headcount,
SUM(d.TotalSalary) AS TotalSalary,
MAX(c.TotalCompanySalary) AS TotalCompanySalary,
ROUND(SUM(d.TotalSalary) * 100.0 / MAX(c.TotalCompanySalary), 2) AS Percentage
FROM DeptSalaries d
CROSS JOIN CompanyStats c
WHERE d.Department != '{target_dept}';
"""

