from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_sp_compute_targeted_hint_raw_s11_b13(*, req_limit=None, **_extra):
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHỮNG AI TỪNG GIỮ CHỨC VỤ MANAGER LÂU NHẤT TRONG LỊCH SỬ):
SELECT 
e.emp_no,
CONCAT(e.first_name, ' ', e.last_name) AS ManagerName,
d.dept_name AS Department,
dm.from_date AS StartDate,
dm.to_date AS EndDate,
ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), dm.from_date) / 365.25, 1) AS YearsAsManager
FROM dept_manager dm
JOIN employees e ON dm.emp_no = e.emp_no
JOIN departments d ON dm.dept_no = d.dept_no
ORDER BY YearsAsManager DESC
LIMIT {req_limit};
(BẮT BUỘC tính YearsAsManager bằng DATEDIFF, ORDER BY YearsAsManager DESC LIMIT {req_limit}, TUYỆT ĐỐI KHÔNG lọc to_date = '9999-01-01' để lấy đủ lịch sử các Manager tiền nhiệm!)
"""


def _sp_sp_compute_targeted_hint_raw_s11_b1(*, k=None, q_low=None, req_limit=None, **_extra):
    is_asking_subordinates = (
        any(k in q_low for k in [
            "nhân viên nào", "ai là những nhân viên", "những nhân viên", "danh sách nhân viên",
            "danh sách các nhân viên", "các nhân viên", "liệt kê các nhân viên", "liệt kê nhân viên",
            "nhân viên hiện tại", "nhân viên có mức lương", "nhân viên có lương", "nhân viên nào có",
            "những ai", "ai có mức lương cao hơn", "ai có lương cao hơn", "subordinate", "subordinates"
        ])
        or (
            any(k in q_low for k in ["nhân viên", "nhân sự", "cấp dưới"])
            and any(k in q_low for k in ["danh sách", "liệt kê", "tìm", "cho biết danh sách", "ai"])
            and any(k in q_low for k in ["cao hơn", "lớn hơn", "vượt", "thấp hơn"])
        )
    ) and not any(k in q_low for k in ["ai là những quản lý", "quản lý nào", "những quản lý", "phòng ban nào", "thống kê theo phòng", "từng phòng ban"])
    is_asking_avg = any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"])

    if is_asking_subordinates:
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN CẤP DƯỚI CÓ LƯƠNG CAO HƠN QUẢN LÝ CÙNG PHÒNG BAN):
SELECT 
d.dept_name AS Department,
CONCAT(ee.first_name, ' ', ee.last_name) AS SubordinateName,
se.salary AS SubordinateSalary,
CONCAT(em.first_name, ' ', em.last_name) AS ManagerName,
sm.salary AS ManagerSalary,
se.salary - sm.salary AS SalaryDifference
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN employees ee ON de.emp_no = ee.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
  AND se.salary > sm.salary
ORDER BY SalaryDifference DESC
LIMIT {req_limit};
(BẮT BUỘC lọc dm.to_date = '9999-01-01', de.to_date = '9999-01-01', sm.to_date = '9999-01-01', se.to_date = '9999-01-01' VÀ se.salary > sm.salary!)
"""
    elif is_asking_avg:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH LƯƠNG HIỆN TẠI CỦA TRƯỞNG PHÒNG VỚI LƯƠNG TRUNG BÌNH CỦA CẤP DƯỚI):
SELECT 
d.dept_name AS Department,
CONCAT(em.first_name, ' ', em.last_name) AS ManagerName,
sm.salary AS ManagerSalary,
ROUND(AVG(se.salary), 2) AS SubordinateAvgSalary,
ROUND(sm.salary - AVG(se.salary), 2) AS SalaryDifference,
ROUND((sm.salary - AVG(se.salary)) * 100.0 / AVG(se.salary), 2) AS DifferencePercentage
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
GROUP BY d.dept_name, ManagerName, sm.salary
ORDER BY sm.salary DESC;
(CẢNH BÁO BẮT BUỘC:
1. Từ khóa "trung bình" BẮT BUỘC ánh xạ sang AVG(se.salary) AS SubordinateAvgSalary, TUYỆT ĐỐI KHÔNG ĐƯỢC TỰ Ý ĐỔI THÀNH MAX(se.salary)!
2. BẮT BUỘC SELECT cả 2 trường: ManagerSalary và SubordinateAvgSalary!
3. BẮT BUỘC tính cột chênh lệch: SalaryDifference = ROUND(sm.salary - AVG(se.salary), 2) và DifferencePercentage!
4. TUYỆT ĐỐI KHÔNG thêm điều kiện se.salary > sm.salary vì câu hỏi yêu cầu tính mức lương trung bình của toàn bộ nhân viên dưới quyền trong phòng ban!)
"""
    else:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (QUẢN LÝ CÓ MỨC LƯƠNG THẤP HƠN NHÂN VIÊN CẤP DƯỚI TRỰC THUỘC CÙNG PHÒNG BAN):
SELECT 
d.dept_name AS Department,
CONCAT(em.first_name, ' ', em.last_name) AS ManagerName,
sm.salary AS ManagerSalary,
MAX(se.salary) AS MaxSubordinateSalary,
MAX(se.salary) - sm.salary AS SalaryGap,
COUNT(DISTINCT de.emp_no) AS SubordinatesWithHigherSalary
FROM dept_manager dm
JOIN departments d ON dm.dept_no = d.dept_no
JOIN employees em ON dm.emp_no = em.emp_no
JOIN salaries sm ON dm.emp_no = sm.emp_no AND sm.to_date = '9999-01-01'
JOIN dept_emp de ON dm.dept_no = de.dept_no AND de.to_date = '9999-01-01' AND de.emp_no != dm.emp_no
JOIN salaries se ON de.emp_no = se.emp_no AND se.to_date = '9999-01-01'
WHERE dm.to_date = '9999-01-01'
  AND se.salary > sm.salary
GROUP BY d.dept_name, ManagerName, sm.salary
ORDER BY SalaryGap DESC;
(BẮT BUỘC lọc dm.to_date = '9999-01-01', de.to_date = '9999-01-01', sm.to_date = '9999-01-01', se.to_date = '9999-01-01' VÀ se.salary > sm.salary! TUYỆT ĐỐI KHÔNG chỉ liệt kê mỗi bảng dept_manager!)
"""


def _sp_compute_targeted_hint_raw_s12(*, c=None, cleaned=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_employees_db=None, k=None, metric_col=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, t_name=None, top_m=None, user_query=None, **_extra):
    known_depts_map = {
        "sales": "Sales", "development": "Development", "research": "Research", "marketing": "Marketing",
        "finance": "Finance", "production": "Production", "customer service": "Customer Service",
        "quality management": "Quality Management", "human resources": "Human Resources",
        "kinh doanh": "Sales", "bán hàng": "Sales", "tiếp thị": "Marketing", "phát triển": "Development",
        "kỹ thuật": "Development", "nghiên cứu": "Research", "tài chính": "Finance", "sản xuất": "Production",
        "chăm sóc khách hàng": "Customer Service", "cskh": "Customer Service",
        "quản lý chất lượng": "Quality Management", "qlcl": "Quality Management",
        "nhân sự": "Human Resources", "hr": "Human Resources",
    }
    depts_in_q = []
    dept_positions = []
    for k, v in known_depts_map.items():
        pos = q_low.find(k)
        if pos != -1:
            dept_positions.append((pos, v))

    dept_positions.sort(key=lambda x: x[0])
    for _, v in dept_positions:
        if v not in depts_in_q:
            depts_in_q.append(v)
    return _sp_compute_targeted_hint_raw_s13(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_compute_targeted_hint_raw_s13(*, c=None, cleaned=None, depts_in_q=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_employees_db=None, k=None, metric_col=None, pattern=None, q_low=None, req_limit=None, schema_context=None, t_name=None, top_m=None, user_query=None, **_extra):
    if len(depts_in_q) == 2 and any(k in q_low for k in ["lương", "thu nhập", "salary"]) and any(k in q_low for k in ["so sánh", "đối chiếu", "chênh lệch", "khác nhau", "vs", "compare"]) and not any(k in q_low for k in ["khối", "nhóm", "group", "block"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7.9 So sánh mức lương trung bình giữa các phòng ban Kỹ thuật (Development, Research) và phòng Kinh doanh (Sales, Marketing)
    elif (
        any(k in q_low for k in ["kỹ thuật", "tech"])
        and any(k in q_low for k in ["kinh doanh", "commercial", "sales"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary"])
    ) or (
        ("development" in q_low or "research" in q_low)
        and ("sales" in q_low or "marketing" in q_low)
        and any(k in q_low for k in ["so sánh", "đối chiếu", "compare", "vs", "lương", "salary", "quỹ lương"])
    ) or (
        any(k in q_low for k in ["kỹ thuật", "tech", "development", "research"])
        and any(k in q_low for k in ["sales", "marketing", "kinh doanh", "thương mại", "commercial"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7.8 So sánh mức lương trung bình giữa nhân viên kỳ cựu (> X năm) và nhân viên mới (< Y năm)
    elif (
        any(k in q_low for k in ["kỳ cựu", "thâm niên", "lâu năm", "cống hiến", "trên 5 năm", "trên 7 năm", "trên 6 năm", "trên 8 năm", "trên 10 năm", "nhiều năm"])
        and any(k in q_low for k in ["mới", "mới vào", "mới tuyển", "dưới 2 năm", "dưới 3 năm", "dưới 1 năm", "ít năm"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "nén lương", "ép lương"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 8. So sánh mức lương trung bình của một phòng ban cụ thể so với các phòng ban khác (hoặc so sánh lương giữa các phòng)
    elif is_employees_db and any(k in q_low for k in ["so sánh", "so voi", "so với", "đối chiếu"]) and any(k in q_low for k in ["lương trung bình", "mức lương", "thu nhập", "lương", "salary"]) and any(k in q_low for k in ["phòng ban khác", "các phòng ban", "các phòng khác", "các phòng", "phòng khác", "toàn công ty", "mặt bằng chung", "công ty"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH MỨC LƯƠNG TRUNG BÌNH GIỮA CÁC PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY AvgSalary DESC;
(CẢNH BÁO TỐI QUAN TRỌNG: TUYỆT ĐỐI KHÔNG DÙNG WHERE d.dept_name = '...'! Khi người dùng hỏi so sánh một phòng ban cụ thể (ví dụ Development) với các phòng ban khác, BẮT BUỘC phải lấy TẤT CẢ các phòng ban (GROUP BY d.dept_name) để hệ thống vẽ biểu đồ so sánh song song giữa phòng ban đó và các phòng ban khác! NẾU LỌC WHERE d.dept_name = 'Development' THÌ CHỈ CÒN 1 DÒNG VÀ HOÀN TOÀN KHÔNG THỂ SO SÁNH ĐƯỢC! TUYỆT ĐỐI KHÔNG TÍNH THÊM CỘT PercentOfTotal HAY TỶ LỆ TRÊN TỔNG!)
"""

    # 8b. So sánh quy mô/số lượng nhân sự của một phòng ban cụ thể so với các phòng ban khác
    elif is_employees_db and any(k in q_low for k in ["so sánh", "so voi", "so với", "đối chiếu"]) and any(k in q_low for k in ["quy mô", "nhân sự", "số lượng", "headcount", "nhân viên"]) and any(k in q_low for k in ["phòng ban khác", "các phòng ban", "các phòng khác", "các phòng", "phòng khác", "toàn công ty", "mặt bằng chung"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH QUY MÔ NHÂN SỰ GIỮA CÁC PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount DESC;
(CẢNH BÁO TỐI QUAN TRỌNG: TUYỆT ĐỐI KHÔNG DÙNG WHERE d.dept_name = '...'! Khi người dùng hỏi so sánh quy mô phòng ban cụ thể với các phòng ban khác, BẮT BUỘC phải lấy TẤT CẢ các phòng ban để hệ thống vẽ biểu đồ so sánh song song!)
"""

    # 8c. Mức chênh lệch lương giữa người cao nhất và thấp nhất theo phòng ban hoặc giữa các nhóm (Salary Spread / Gap / Group Disparity)
    elif (
        any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "difference", "disparity"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary", "income"])
        and (
            any(k in q_low for k in ["phòng ban", "phòng", "department", "các phòng", "đơn vị", "nhóm", "các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "giữa nhóm", "nhóm lương", "tier", "phân khúc"])
            or ("cao nhất" in q_low and "thấp nhất" in q_low)
        )
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "gender", "kỹ thuật", "tech", "chuẩn", "stddev", "standard deviation", "std("])
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 9. Quy mô các phòng ban lớn nhất và nhỏ nhất
    elif (
        any(k in q_low for k in ["quy mô", "nhân sự", "số lượng", "headcount", "đông nhất", "ít nhân sự nhất", "ít nhân viên nhất", "ít người nhất"])
        and any(k in q_low for k in ["lớn nhất", "nhỏ nhất", "cao nhất", "thấp nhất", "đông nhất"])
        and any(k in q_low for k in ["phòng ban", "phòng", "department"])
        and not re.search(r"(?:ít nhất|tối thiểu|từ|trên|nhiều hơn|hơn)\s+\d+", q_low)
        and not any(k in q_low for k in ["liệt kê", "danh sách", "những nhân viên", "các nhân viên", "nhân viên nào", "ai là", "từng làm", "chức danh", "title", "senior", "engineer", "staff", "manager", "leader"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 9.9 So sánh số lượng nhân sự nam và nữ được thăng chức/bổ nhiệm lên quản lý (Manager) trong 5 năm gần nhất
    elif (
        any(k in q_low for k in ["manager", "quản lý", "quản lí", "trưởng phòng", "ban quản lý"])
        and any(k in q_low for k in ["nam", "nữ", "giới tính", "gender"])
        and any(k in q_low for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"])
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b5(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 10. Tỷ lệ/Số lượng nam và nữ trong ban quản lý (dept_manager)
    elif any(k in q_low for k in ["ban quản lý", "dept_manager", "manager", "quản lý", "quản lí", "trưởng phòng"]) and any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "tỷ lệ", "tỉ lệ", "nam", "nữ"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 7.9 So sánh mức lương bình quân / chênh lệch lương giữa nam và nữ tại từng phòng ban (Gender Pay Gap by Department)
    elif any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "nam", "nữ", "gender"]) \
         and any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "lương bình quân", "lương trung bình"]) \
         and any(k in q_low for k in ["phòng ban", "từng phòng ban", "các phòng ban", "department", "bộ phận"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b6(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 8. Số lượng và tỷ lệ nam nữ trong từng phòng ban (nhân viên toàn phòng)
    elif any(k in q_low for k in ["tỷ lệ nam nữ", "tỉ lệ nam nữ", "nam và nữ", "nam nữ"]) \
         and any(k in q_low for k in ["từng phòng ban", "các phòng ban", "phòng ban"]) \
         and not any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "chênh lệch", "gap"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b7(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 8.04 So sánh biến động mức lương giữa các giới tính qua các mốc thời gian / theo năm (Gender Salary Trend Over Time)
    elif any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "theo giới tính", "gender", "nam", "nữ"]) \
         and any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "lương bình quân", "lương trung bình"]) \
         and any(k in q_low for k in ["thời gian", "mốc thời gian", "qua các năm", "qua từng năm", "theo năm", "theo từng năm", "biến động", "xu hướng", "trend", "trajectory", "lịch sử", "timeline", "hàng năm"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b8(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 8.05 Tỷ lệ đóng góp mức lương / quỹ lương theo từng giới tính vào tổng số (Gender Salary Contribution Share)
    elif any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "theo giới tính", "gender", "nam", "nữ"]) \
         and any(k in q_low for k in ["lương", "mức lương", "salary", "quỹ lương", "thu nhập", "chi phí lương"]) \
         and any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "cơ cấu", "tỉ trọng", "tỷ trọng", "đóng góp", "share", "ratio", "vào tổng", "trong tổng", "tổng số", "so với tổng"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 8.1 Tỷ lệ nam nữ toàn công ty (Company-wide gender ratio)
    elif any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "theo giới tính"]) and any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "cơ cấu", "tỉ trọng", "tỷ trọng", "share", "ratio", "đóng góp"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ NAM NỮ TOÀN CÔNG TY):
SELECT 
    gender AS Gender,
    COUNT(*) AS EmployeeCount,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage
FROM employees
GROUP BY gender
ORDER BY EmployeeCount DESC;
(BẮT BUỘC GROUP BY gender (chỉ có 2 dòng 'M' và 'F')! TUYỆT ĐỐI KHÔNG GROUP BY first_name! Tính cột Percentage bằng ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM employees), 2) AS Percentage!)
"""

    # 8.2 Thống kê số lượng và tổng mức lương theo từng giới tính
    elif any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "từng giới tính", "theo giới tính"]) and any(k in q_low for k in ["tổng mức lương", "tổng quỹ lương", "tổng lương", "quỹ lương", "chi phí lương"]) and any(k in q_low for k in ["số lượng", "quy mô", "nhân sự", "nhân viên", "headcount", "đếm"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ SỐ LƯỢNG VÀ TỔNG MỨC LƯƠNG THEO TỪNG GIỚI TÍNH):
SELECT 
    e.gender AS Gender,
    COUNT(DISTINCT e.emp_no) AS Headcount,
    SUM(s.salary) AS TotalSalary,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM employees e
JOIN salaries s ON e.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY e.gender
ORDER BY Gender ASC;
(CẢNH BÁO ĐẶC BIỆT: BẮT BUỘC alias cột phân loại là Gender AS Gender, TUYỆT ĐỐI KHÔNG đặt tên Department hay Dept! Xuất đầy đủ Headcount, TotalSalary và AvgSalary!)
"""

    # 9. So sánh quy mô nhân sự và mức lương trung bình phòng ban
    elif any(k in q_low for k in ["quy mô", "số lượng nhân sự", "số nhân sự", "số nhân viên"]) and any(k in q_low for k in ["lương trung bình", "mức lương", "thu nhập"]) and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH QUY MÔ NHÂN SỰ VÀ MỨC LƯƠNG TRUNG BÌNH THEO PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
GROUP BY d.dept_name
ORDER BY Headcount DESC;
(CẢNH BÁO ĐẶC BIỆT: BẮT BUỘC có cả 2 chỉ số: COUNT(DISTINCT de.emp_no) AS Headcount VÀ ROUND(AVG(s.salary), 2) AS AvgSalary! TUYỆT ĐỐI KHÔNG JOIN bảng dept_manager, TUYỆT ĐỐI KHÔNG LẤY TÊN TRƯỞNG PHÒNG ManagerName!)
"""

    # 10. So sánh mức lương trung bình giữa nam và nữ theo từng chức danh
    elif any(k in q_low for k in ["lương trung bình", "mức lương", "thu nhập"]) and any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính"]) and any(k in q_low for k in ["chức danh", "vị trí", "title", "công việc"]):
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH MỨC LƯƠNG TRUNG BÌNH NAM VÀ NỮ THEO TỪNG CHỨC DANH):
SELECT 
    t.title AS Title,
    ROUND(AVG(CASE WHEN e.gender = 'M' THEN s.salary END), 2) AS MaleAvgSalary,
    ROUND(AVG(CASE WHEN e.gender = 'F' THEN s.salary END), 2) AS FemaleAvgSalary
FROM titles t
JOIN employees e ON t.emp_no = e.emp_no
JOIN salaries s ON t.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE t.to_date = '9999-01-01'
GROUP BY t.title
ORDER BY MaleAvgSalary DESC;
(CẢNH BÁO ĐẶC BIỆT: BẮT BUỘC dùng Pivot 2 cột MaleAvgSalary và FemaleAvgSalary trên 7 chức danh! TUYỆT ĐỐI KHÔNG dùng CONCAT(title, gender) thành 14 dòng xé lẻ!)
"""

    # 11. XỬ LÝ PHỔ QUÁT CHO CÂU HỎI XU HƯỚNG / BIẾN ĐỘNG THEO THỜI GIAN (UNIVERSAL TIME-SERIES TREND HINT)
    # Áp dụng cho mọi CSDL khi người dùng hỏi "Xu hướng ... theo thời gian", "biến động ... theo thời gian", v.v.
    elif (
        any(k in q_low for k in ["xu hướng", "trend", "biến động theo thời gian", "theo thời gian", "qua thời gian", "theo ngày", "theo tháng", "qua các tháng", "qua từng tháng", "theo năm", "qua các năm"])
    ) and not any(k in q_low for k in ["so sánh cùng kỳ", "yoy", "mom", "so với năm trước", "so với tháng trước", "cùng kỳ năm trước"]):
        return _sp_sp_compute_targeted_hint_raw_s13_b10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    # 12. XỬ LÝ PHỔ QUÁT CHO CÂU HỎI TỶ LỆ PHẦN TRĂM ĐÓNG GÓP / TỶ TRỌNG / CƠ CẤU (UNIVERSAL PERCENTAGE CONTRIBUTION HINT)
    elif (
        not is_choco_context
        and not _is_crm_tickets_query(user_query, schema_context)
        and (
            any(k in q_low for k in ["tỷ lệ phần trăm đóng góp", "tỷ lệ đóng góp", "phần trăm đóng góp", "tỷ trọng", "tỉ trọng", "chiếm bao nhiêu phần trăm", "cơ cấu đóng góp"])
            or (any(k in q_low for k in ["tỷ lệ", "tỉ lệ", "phần trăm", "tỷ trọng", "tỉ trọng"]) and any(k in q_low for k in ["đóng góp", "vào tổng", "trong tổng", "từng nhóm", "mỗi nhóm", "từng sản phẩm", "mỗi sản phẩm"]))
        )
    ):
        return _sp_sp_compute_targeted_hint_raw_s13_b3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})
    return _sp_compute_targeted_hint_raw_s14(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})


def _sp_sp_compute_targeted_hint_raw_s13_b1(*, depts_in_q=None, **_extra):
    d1 = depts_in_q[0]
    d2 = depts_in_q[1]
    return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SO SÁNH LƯƠNG TRUNG BÌNH & TỶ LỆ CHÊNH LỆCH GIỮA {d1} VÀ {d2}):
WITH DeptStats AS (
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS Headcount,
    ROUND(AVG(s.salary), 2) AS AvgSalary
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
WHERE d.dept_name IN ('{d1}', '{d2}')
GROUP BY d.dept_name
),
DiffCalc AS (
SELECT 
    MAX(CASE WHEN Department = '{d1}' THEN AvgSalary END) AS D1Salary,
    MAX(CASE WHEN Department = '{d2}' THEN AvgSalary END) AS D2Salary
FROM DeptStats
)
SELECT 
d.Department,
d.Headcount,
d.AvgSalary,
ROUND(ABS(c.D1Salary - c.D2Salary), 2) AS SalaryDifference,
ROUND(ABS(c.D1Salary - c.D2Salary) * 100.0 / LEAST(c.D1Salary, c.D2Salary), 2) AS DifferencePercentage
FROM DeptStats d
CROSS JOIN DiffCalc c
ORDER BY d.AvgSalary DESC;
(CẢNH BÁO BẮT BUỘC:
1. TUYỆT ĐỐI CHỈ LỌC ĐÚNG 2 PHÒNG BAN: WHERE d.dept_name IN ('{d1}', '{d2}'). TUYỆT ĐỐI KHÔNG LẤY CẢ 9 PHÒNG BAN!
2. Tính AvgSalary = ROUND(AVG(s.salary), 2) kèm điều kiện to_date = '9999-01-01'.
3. Tính SalaryDifference và DifferencePercentage = ROUND(ABS(D1 - D2) * 100.0 / LEAST(D1, D2), 2) để phản ánh chính xác tỷ lệ phần trăm chênh lệch!)
"""

