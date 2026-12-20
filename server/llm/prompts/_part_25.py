from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s9(*, c=None, cleaned=None, concat_expr=None, desc_label=None, eff_limit=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_dept_turnover_rate_q=None, is_employees_db=None, is_lowest=None, is_singular=None, is_sqlite=None, k=None, metric_col=None, op=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, t_name=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_filter=None, where_str=None, y=None, **_extra):
    if is_dept_turnover_rate_q:
        return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỶ LỆ NHÂN SỰ NGHỈ VIỆC THEO TỪNG PHÒNG BAN):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT de.emp_no) AS TotalEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
    COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
    ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
GROUP BY d.dept_no, d.dept_name
ORDER BY TurnoverRatePercent DESC;
(CẢNH BÁO BẮT BUỘC:
1. Nhân sự đã nghỉ việc: `de.to_date != '9999-01-01'`. Nhân sự đang hoạt động: `de.to_date = '9999-01-01'`.
2. Tỷ lệ nghỉ việc: TurnoverRatePercent = ResignedEmployees * 100.0 / TotalEmployees.
3. GROUP BY d.dept_no, d.dept_name và ORDER BY TurnoverRatePercent DESC!)
"""

    # 2. Thâm niên nhân sự
    elif (
        any(k in q_low for k in ["thâm niên", "cống hiến", "gắn bó"])
        or (any(k in q_low for k in ["lâu nhất", "dài nhất"]) and any(k in q_low for k in ["nhân viên", "nhân sự", "công tác", "làm việc", "người", "ai", "toàn công ty"]))
    ) and not any(k in q_low for k in [
        "nghỉ việc", "thôi việc", "rời đi", "rời khỏi", "turnover", "attrition",
        "tác động", "ảnh hưởng", "tương quan", "mối quan hệ", "mối liên hệ",
        "thăng chức", "thăng tiến", "đổi chức danh", "bổ nhiệm",
        "chuyển phòng", "chuyển đến", "chuyển đi",
        "manager", "quản lý", "quản lí", "trưởng phòng"
    ]):
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN THÂM NIÊN LÂU NHẤT CÒN CÔNG TÁC):
SELECT 
    e.emp_no,
    CONCAT(e.first_name, ' ', e.last_name) AS FullName,
    d.dept_name AS Department,
    e.hire_date AS HireDate,
    ROUND(DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25, 2) AS YearsOfService
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
JOIN departments d ON de.dept_no = d.dept_no
ORDER BY e.hire_date ASC, YearsOfService DESC
LIMIT {req_limit};
(TUYỆT ĐỐI KHÔNG DÙNG MAX(salary) LƯƠNG CAO NHẤT, TUYỆT ĐỐI CẤM DÙNG YEAR(de.to_date) hay tạo cột mang giá trị 9999, BẮT BUỘC TÍNH CỘT YearsOfService DÙNG DATEDIFF và ORDER BY e.hire_date ASC LIMIT {req_limit}!)
"""

    # 2.3 Khoảng thời gian / Giai đoạn ghi nhận mức lương/chỉ số cao nhất và thấp nhất (Peak & Valley Time Period Analysis)
    elif (
        (
            any(k in q_low for k in ["khoảng thời gian", "thời gian nào", "thời điểm nào", "giai đoạn nào", "mốc thời gian nào", "giai đoạn đạt đỉnh", "thời điểm đạt đỉnh", "chu kỳ nào"])
            or ("thời gian" in q_low and any(k in q_low for k in ["cao nhất", "thấp nhất", "đỉnh", "đáy"]))
        )
        and any(k in q_low for k in ["cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất", "đạt đỉnh", "chạm đáy", "kỷ lục", "highest", "lowest", "peak"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary", "income", "payroll"])
        and not any(k in q_low for k in ["nhân viên nào", "ai là", "danh sách nhân viên", "nhân sự nào", "top 5 nhân viên", "top 10 nhân viên"])
    ):
        if is_sqlite:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (KHOẢNG THỜI GIAN GHI NHẬN MỨC LƯƠNG CAO NHẤT VÀ THẤP NHẤT):
WITH YearlySalaryStats AS (
    SELECT 
        CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC nhóm theo năm: `GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)` trực tiếp trên bảng `salaries`!
2. Tính đầy đủ: `ROUND(AVG(s.salary), 2) AS AverageSalary`, `MAX(s.salary) AS MaxSalary`, `MIN(s.salary) AS MinSalary`!
3. Dùng CASE WHEN để gán nhãn cực trị Năm có lương TB cao nhất 🏆 và Năm có lương TB thấp nhất 📉!
4. TUYỆT ĐỐI KHÔNG JOIN BẢNG employees hay departments (để truy vấn đạt tốc độ tức thì 0.1 giây), TUYỆT ĐỐI KHÔNG lọc `to_date = '9999-01-01'`!)
"""
        else:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (KHOẢNG THỜI GIAN GHI NHẬN MỨC LƯƠNG CAO NHẤT VÀ THẤP NHẤT):
WITH YearlySalaryStats AS (
    SELECT 
        YEAR(s.from_date) AS Year,
        ROUND(AVG(s.salary), 2) AS AverageSalary,
        MAX(s.salary) AS MaxSalary,
        MIN(s.salary) AS MinSalary,
        COUNT(*) AS TotalRecords
    FROM salaries s
    GROUP BY YEAR(s.from_date)
)
SELECT 
    Year,
    AverageSalary,
    MaxSalary,
    MinSalary,
    TotalRecords,
    CASE 
        WHEN AverageSalary = (SELECT MAX(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB cao nhất 🏆'
        WHEN AverageSalary = (SELECT MIN(AverageSalary) FROM YearlySalaryStats) THEN 'Mức lương TB thấp nhất 📉'
        ELSE 'Bình thường'
    END AS Evaluation
FROM YearlySalaryStats
ORDER BY Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. BẮT BUỘC nhóm theo năm: `GROUP BY YEAR(s.from_date)` trực tiếp trên bảng `salaries`!
2. Tính đầy đủ: `ROUND(AVG(s.salary), 2) AS AverageSalary`, `MAX(s.salary) AS MaxSalary`, `MIN(s.salary) AS MinSalary`!
3. Dùng CASE WHEN để gán nhãn cực trị Năm có lương TB cao nhất 🏆 và Năm có lương TB thấp nhất 📉!
4. TUYỆT ĐỐI KHÔNG JOIN BẢNG employees hay departments (để truy vấn đạt tốc độ tức thì 0.1 giây), TUYỆT ĐỐI KHÔNG lọc `to_date = '9999-01-01'`!)
"""

    # 2.39 Số lượng nhân viên còn đang làm việc / công tác qua từng năm (Active Headcount by Year)
    elif (
        any(k in q_low for k in ["bao nhiêu nhân viên", "số lượng nhân viên", "quy mô nhân sự", "nhân sự", "nhân viên", "headcount", "active", "active headcount", "số nhân viên", "bao nhiêu người"])
        and any(k in q_low for k in ["còn đang làm việc", "đang làm việc", "còn làm việc", "làm việc", "công tác", "còn đang công tác", "active", "đang công tác", "tại vị", "đang hoạt động", "hợp đồng"])
        and (
            any(k in q_low for k in ["từ năm", "đến năm", "1985", "2002", "qua các năm", "qua từng năm", "theo từng năm", "theo năm", "mỗi năm", "hàng năm", "từng năm", "toàn bộ các năm", "các năm"])
            or (re.search(r'\b(19\d{2}|20\d{2})\b', q_low) and any(k in q_low for k in ["đến", "từ", "-"]))
        )
        and not any(k in q_low for k in ["lương", "salary", "thu nhập", "thăng chức", "bổ nhiệm", "quản lý", "manager", "doanh thu", "sales", "hộp", "boxes"])
    ):
        years_found = [int(y) for y in re.findall(r'\b(19\d{2}|20\d{2})\b', q_low)]
        start_y = min(years_found) if len(years_found) >= 2 else (years_found[0] if len(years_found) == 1 and any(k in q_low for k in ["từ", "sau", "từ năm"]) else 1985)
        end_y = max(years_found) if len(years_found) >= 2 else (years_found[0] if len(years_found) == 1 and any(k in q_low for k in ["đến", "trước", "đến năm"]) else 2002)

        if is_sqlite:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN CÒN ĐANG LÀM VIỆC TỪ NĂM {start_y} ĐẾN NĂM {end_y}):
WITH RECURSIVE Years(year) AS (
    SELECT {start_y}
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < {end_y}
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON CAST(strftime('%Y', de.from_date) AS INTEGER) <= y.year AND (de.to_date = '9999-01-01' OR CAST(strftime('%Y', de.to_date) AS INTEGER) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Trả về đúng 2 cột: `year` (Năm) và `active_headcount` (Số lượng nhân sự còn đang làm việc trong năm đó).
2. Dùng CTE đệ quy Years để lấy đầy đủ tất cả các năm từ {start_y} đến {end_y}.
3. Nhân viên được tính là đang làm việc trong năm Y nếu: ngày bắt đầu hợp đồng <= năm Y và ngày kết thúc hợp đồng >= năm Y (hoặc to_date = '9999-01-01')!)
"""
        else:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN CÒN ĐANG LÀM VIỆC TỪ NĂM {start_y} ĐẾN NĂM {end_y}):
WITH RECURSIVE Years AS (
    SELECT {start_y} AS year
    UNION ALL
    SELECT year + 1 FROM Years WHERE year < {end_y}
)
SELECT 
    y.year AS year,
    COUNT(DISTINCT de.emp_no) AS active_headcount
FROM Years y
JOIN dept_emp de ON YEAR(de.from_date) <= y.year AND (de.to_date = '9999-01-01' OR YEAR(de.to_date) >= y.year)
GROUP BY y.year
ORDER BY y.year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Trả về đúng 2 cột: `year` (Năm) và `active_headcount` (Số lượng nhân sự còn đang làm việc trong năm đó).
2. Dùng CTE đệ quy Years để lấy đầy đủ tất cả các năm từ {start_y} đến {end_y}.
3. Nhân viên được tính là đang làm việc trong năm Y nếu: YEAR(de.from_date) <= y.year AND (de.to_date = '9999-01-01' OR YEAR(de.to_date) >= y.year)!)
"""

    # 2.4 Danh sách nhân viên đạt mức lương / tổng doanh thu lớn nhất qua từng năm
    elif (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "danh sách", "năm từ", "2 năm"])
        and any(k in q_low for k in ["lương cao nhất", "thu nhập cao nhất", "lương lớn nhất", "doanh thu lớn nhất", "doanh số lớn nhất", "doanh thu cao nhất", "doanh số cao nhất", "khủng nhất"])
        and (
            any(k in q_low for k in ["qua từng năm", "qua các năm", "theo từng năm", "theo năm", "mỗi năm", "hàng năm", "từng năm", "từng năm đó", "tất cả các năm", "các năm"])
            or ("1985" in q_low and any(yr in q_low for yr in ["2001", "2002", "đến"]))
        )
        and not any(k in q_low for k in ["lương trung bình", "tổng quỹ lương", "tăng trưởng", "bổ nhiệm", "tuyển dụng", "chức danh", "title", "quý", "tháng", "bao nhiêu", "số lượng", "headcount", "active", "làm việc", "công tác"])
    ):
        if is_sqlite:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN ĐẠT MỨC LƯƠNG/DOANH THU CAO NHẤT QUA TỪNG NĂM):
WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        e.first_name || ' ' || e.last_name AS FullName,
        CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
        s.salary AS MaxSalary,
        ROW_NUMBER() OVER (PARTITION BY strftime('%Y', s.from_date) ORDER BY s.salary DESC, e.emp_no ASC) AS rn
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no
)
SELECT 
    emp_no,
    FullName,
    Year,
    MaxSalary
FROM RankedSalaries
WHERE rn = 1
ORDER BY Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Trả về đúng 4 cột: emp_no (Mã NV), FullName (Tên Nhân viên), Year (Năm), MaxSalary (Lương cao nhất từng năm).
2. Dùng CTE và ROW_NUMBER() OVER (PARTITION BY strftime('%Y', s.from_date) ORDER BY s.salary DESC) để lấy chính xác người có mức lương cao nhất trong từng năm.
3. TUYỆT ĐỐI KHÔNG LỌC to_date = '9999-01-01' để lấy đủ toàn bộ các năm lịch sử từ 1985 đến 2002!
4. Lọc WHERE rn = 1 và ORDER BY Year ASC để liệt kê đầy đủ từng năm từ trước đến nay! TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10 đơn thuần!)
"""
        else:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (NHÂN VIÊN ĐẠT MỨC LƯƠNG/DOANH THU CAO NHẤT QUA TỪNG NĂM):
WITH RankedSalaries AS (
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        YEAR(s.from_date) AS Year,
        s.salary AS MaxSalary,
        ROW_NUMBER() OVER (PARTITION BY YEAR(s.from_date) ORDER BY s.salary DESC, e.emp_no ASC) AS rn
    FROM employees e
    JOIN salaries s ON e.emp_no = s.emp_no
)
SELECT 
    emp_no,
    FullName,
    Year,
    MaxSalary
FROM RankedSalaries
WHERE rn = 1
ORDER BY Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Trả về đúng 4 cột: emp_no (Mã NV), FullName (Tên Nhân viên), Year (Năm), MaxSalary (Lương cao nhất từng năm).
2. Dùng CTE và ROW_NUMBER() OVER (PARTITION BY YEAR(s.from_date) ORDER BY s.salary DESC) để lấy chính xác người có mức lương cao nhất trong từng năm.
3. TUYỆT ĐỐI KHÔNG LỌC to_date = '9999-01-01' để lấy đủ toàn bộ các năm lịch sử từ 1985 đến 2002!
4. Lọc WHERE rn = 1 và ORDER BY Year ASC để liệt kê đầy đủ từng năm từ trước đến nay! TUYỆT ĐỐI KHÔNG DÙNG LIMIT 10 đơn thuần!)
"""

    # 2.5 Xu hướng mức lương trung bình của toàn công ty qua các năm (hoặc các năm cụ thể)
    elif any(k in q_low for k in ["lương trung bình", "mức lương", "lương bình quân"]) and (
        any(k in q_low for k in ["qua các năm", "theo năm", "hàng năm", "từng năm", "qua từng năm", "thay đổi như thế nào", "xu hướng", "biến động", "mỗi năm"])
        or (any(k in q_low for k in ["năm", "năm 19", "năm 20"]) and len(re.findall(r"\b(19\d\d|20\d\d)\b", q_low)) >= 1)
    ) and not any(k in q_low for k in ["phòng ban", "các phòng", "chức danh", "từng phòng"]):
        raw_sal_yrs = re.findall(r"\b(19\d\d|20\d\d)\b", q_low)
        if raw_sal_yrs:
            sal_yrs_list = sorted(list(set([int(y) for y in raw_sal_yrs])))
            if any(k in q_low for k in ["từ", "đến", "tới", "khoảng", "giai đoạn"]) and len(sal_yrs_list) >= 2:
                sal_where_clause = f"WHERE YEAR(s.from_date) BETWEEN {sal_yrs_list[0]} AND {sal_yrs_list[-1]}" if not is_sqlite else f"WHERE CAST(strftime('%Y', s.from_date) AS INTEGER) BETWEEN {sal_yrs_list[0]} AND {sal_yrs_list[-1]}"
            elif len(sal_yrs_list) == 1:
                sal_where_clause = f"WHERE YEAR(s.from_date) = {sal_yrs_list[0]}" if not is_sqlite else f"WHERE CAST(strftime('%Y', s.from_date) AS INTEGER) = {sal_yrs_list[0]}"
            else:
                sal_where_clause = f"WHERE YEAR(s.from_date) IN ({', '.join(str(y) for y in sal_yrs_list)})" if not is_sqlite else f"WHERE CAST(strftime('%Y', s.from_date) AS INTEGER) IN ({', '.join(str(y) for y in sal_yrs_list)})"
        else:
            sal_where_clause = ""
        
        sal_where_str = f"\n{sal_where_clause}" if sal_where_clause else ""

        if is_sqlite:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (MỨC LƯƠNG TRUNG BÌNH TOÀN CÔNG TY THEO NĂM / THAY ĐỔI QUA CÁC NĂM):
(TUYỆT ĐỐI KHÔNG TỰ JOIN BẢNG (SELF-JOIN) ĐỂ TẠO CÁC CỘT Year1 VÀ Year2! BẮT BUỘC DÙNG 1 CỘT Year DUY NHẤT VÀ 1 CỘT AverageSalary DUY NHẤT ĐỂ VẼ ĐƯỜNG XU HƯỚNG LIÊN TỤC!)
SELECT 
    CAST(strftime('%Y', s.from_date) AS INTEGER) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s{sal_where_str}
GROUP BY CAST(strftime('%Y', s.from_date) AS INTEGER)
ORDER BY Year ASC;
"""
        else:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (MỨC LƯƠNG TRUNG BÌNH TOÀN CÔNG TY THEO NĂM / THAY ĐỔI QUA CÁC NĂM):
(TUYỆT ĐỐI KHÔNG TỰ JOIN BẢNG (SELF-JOIN) ĐỂ TẠO CÁC CỘT Year1 VÀ Year2! BẮT BUỘC DÙNG 1 CỘT Year DUY NHẤT VÀ 1 CỘT AverageSalary DUY NHẤT ĐỂ VẼ ĐƯỜNG XU HƯỚNG LIÊN TỤC!)
SELECT 
    YEAR(s.from_date) AS Year,
    ROUND(AVG(s.salary), 2) AS AverageSalary
FROM salaries s{sal_where_str}
GROUP BY YEAR(s.from_date)
ORDER BY Year ASC;
"""

    # 2.99 Thống kê nhân sự vào và nhân sự ra (Inflow & Outflow / Tuyển dụng và Nghỉ việc / Gia nhập và Rời đi)
    is_inflow_outflow_q = (
        any(k in q_low for k in [
            "vào và ra", "vào và nhân sự ra", "vào và nghỉ", "vào ra", "ra vào",
            "tuyển vào và nghỉ việc", "tuyển dụng và nghỉ việc", "tuyển mới và rời đi", "tuyển mới và thôi việc",
            "gia nhập và rời đi", "gia nhập và nghỉ việc", "inflow", "outflow", "joined and left",
            "nhân sự vào", "nhân sự ra", "người vào", "người ra", "nhân viên vào", "nhân viên ra", "vào và rời"
        ])
        or (
            any(k in q_low for k in ["vào", "tuyển dụng", "tuyển mới", "tuyển", "gia nhập", "joined", "hire"])
            and any(k in q_low for k in ["ra", "nghỉ việc", "rời đi", "rời khỏi", "thôi việc", "left", "depart", "attrition", "turnover", "outflow"])
            and any(k in q_low for k in ["nhân sự", "nhân viên", "người", "lao động", "staff", "employee", "employees", "công ty"])
        )
    )
    return _sp_compute_targeted_hint_raw_s10(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

