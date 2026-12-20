from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s10(*, c=None, cleaned=None, concat_expr=None, desc_label=None, eff_limit=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_employees_db=None, is_inflow_outflow_q=None, is_lowest=None, is_singular=None, is_sqlite=None, k=None, metric_col=None, op=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, t_name=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_filter=None, where_str=None, y=None, **_extra):
    if is_inflow_outflow_q:
        raw_yrs = re.findall(r"\b(19\d\d|20\d\d)\b", q_low)
        if raw_yrs:
            yrs_list = sorted(list(set([int(y) for y in raw_yrs])))
            if any(k in q_low for k in ["từ", "đến", "tới", "khoảng", "giai đoạn"]) and len(yrs_list) >= 2:
                where_filter = f"WHERE ay.Year BETWEEN {yrs_list[0]} AND {yrs_list[-1]}"
                desc_label = f"TỪ {yrs_list[0]} ĐẾN {yrs_list[-1]}"
            elif len(yrs_list) == 1:
                where_filter = f"WHERE ay.Year = {yrs_list[0]}"
                desc_label = f"NĂM {yrs_list[0]}"
            else:
                where_filter = f"WHERE ay.Year IN ({', '.join(str(y) for y in yrs_list)})"
                desc_label = f"NĂM {', '.join(str(y) for y in yrs_list)}"
        else:
            where_filter = ""
            desc_label = "QUA CÁC NĂM"

        where_str = f"\n{where_filter}" if where_filter else ""

        if is_sqlite:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ NHÂN SỰ VÀO VÀ NHÂN SỰ RA {desc_label}):
WITH YearlyJoined AS (
    SELECT 
        CAST(strftime('%Y', e.hire_date) AS INTEGER) AS Year,
        COUNT(DISTINCT e.emp_no) AS JoinedCount
    FROM employees e
    GROUP BY CAST(strftime('%Y', e.hire_date) AS INTEGER)
),
YearlyLeft AS (
    SELECT 
        CAST(strftime('%Y', de.to_date) AS INTEGER) AS Year,
        COUNT(DISTINCT de.emp_no) AS LeftCount
    FROM dept_emp de
    WHERE de.to_date != '9999-01-01'
    GROUP BY CAST(strftime('%Y', de.to_date) AS INTEGER)
),
AllYears AS (
    SELECT Year FROM YearlyJoined
    UNION
    SELECT Year FROM YearlyLeft
)
SELECT 
    ay.Year,
    COALESCE(yj.JoinedCount, 0) AS JoinedCount,
    COALESCE(yl.LeftCount, 0) AS LeftCount,
    (COALESCE(yj.JoinedCount, 0) - COALESCE(yl.LeftCount, 0)) AS NetChange
FROM AllYears ay
LEFT JOIN YearlyJoined yj ON ay.Year = yj.Year
LEFT JOIN YearlyLeft yl ON ay.Year = yl.Year{where_str}
ORDER BY ay.Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Nhân sự VÀO (JoinedCount): Tuyển dụng mới tính theo `YEAR(e.hire_date)`.
2. Nhân sự RA (LeftCount): Rời khỏi / kết thúc nhiệm kỳ tính theo `YEAR(de.to_date)` WHERE `de.to_date != '9999-01-01'`.
3. Biến động ròng (NetChange): `JoinedCount - LeftCount`.
4. BẮT BUỘC lọc đúng các năm được yêu cầu: {where_filter or 'Không lọc nếu hỏi tất cả các năm'}! TUYỆT ĐỐI KHÔNG xuất thiếu cột LeftCount!)
"""
        else:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (THỐNG KÊ NHÂN SỰ VÀO VÀ NHÂN SỰ RA {desc_label}):
WITH YearlyJoined AS (
    SELECT 
        YEAR(e.hire_date) AS Year,
        COUNT(DISTINCT e.emp_no) AS JoinedCount
    FROM employees e
    GROUP BY YEAR(e.hire_date)
),
YearlyLeft AS (
    SELECT 
        YEAR(de.to_date) AS Year,
        COUNT(DISTINCT de.emp_no) AS LeftCount
    FROM dept_emp de
    WHERE de.to_date != '9999-01-01'
    GROUP BY YEAR(de.to_date)
),
AllYears AS (
    SELECT Year FROM YearlyJoined
    UNION
    SELECT Year FROM YearlyLeft
)
SELECT 
    ay.Year,
    COALESCE(yj.JoinedCount, 0) AS JoinedCount,
    COALESCE(yl.LeftCount, 0) AS LeftCount,
    (COALESCE(yj.JoinedCount, 0) - COALESCE(yl.LeftCount, 0)) AS NetChange
FROM AllYears ay
LEFT JOIN YearlyJoined yj ON ay.Year = yj.Year
LEFT JOIN YearlyLeft yl ON ay.Year = yl.Year{where_str}
ORDER BY ay.Year ASC;
(CẢNH BÁO BẮT BUỘC:
1. Nhân sự VÀO (JoinedCount): Tuyển dụng mới tính theo `YEAR(e.hire_date)`.
2. Nhân sự RA (LeftCount): Rời khỏi / kết thúc nhiệm kỳ tính theo `YEAR(de.to_date)` WHERE `de.to_date != '9999-01-01'`.
3. Biến động ròng (NetChange): `JoinedCount - LeftCount`.
4. BẮT BUỘC lọc đúng các năm được yêu cầu: {where_filter or 'Không lọc nếu hỏi tất cả các năm'}! TUYỆT ĐỐI KHÔNG xuất thiếu cột LeftCount!)
"""

    # 3. Xu hướng tuyển dụng theo phòng ban qua các năm
    elif any(k in q_low for k in ["tuyển dụng", "tuyển"]) and any(k in q_low for k in ["năm", "tháng"]) and any(k in q_low for k in ["phòng ban", "phòng", "department", "development", "sales", "marketing", "research", "finance", "production", "human resources", "customer service", "quality management"]):
        dept_target = "Development"
        for d_name in ["Development", "Sales", "Marketing", "Research", "Finance", "Production", "Human Resources", "Quality Management", "Customer Service"]:
            if d_name.lower() in q_low:
                dept_target = d_name
                break
        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (XU HƯỚNG TUYỂN DỤNG PHÒNG BAN {dept_target.upper()} QUA CÁC NĂM):
SELECT 
    YEAR(e.hire_date) AS HireYear, 
    COUNT(DISTINCT e.emp_no) AS TotalHires
FROM employees e
JOIN dept_emp de ON e.emp_no = de.emp_no
JOIN departments d ON de.dept_no = d.dept_no
WHERE d.dept_name = '{dept_target}'
GROUP BY HireYear
ORDER BY HireYear ASC;
(TUYỆT ĐỐI KHÔNG DÙNG MAX(salary) LƯƠNG CAO NHẤT, TUYỆT ĐỐI KHÔNG SO SÁNH LƯƠNG CHỨC DANH NAM NỮ, BẮT BUỘC DÙNG ĐÚNG PHÒNG BAN '{dept_target}' VÀ ORDER BY HireYear ASC!)
"""

    # 3.1 Xu hướng tuyển dụng toàn công ty theo từng năm (hoặc các năm cụ thể)
    elif any(k in q_low for k in ["tuyển dụng", "tuyển"]) and any(k in q_low for k in ["năm", "từng năm", "qua các năm", "từ trước đến nay", "199", "200"]) and not any(k in q_low for k in ["phòng ban", "phòng", "department", "sales", "development"]):
        raw_hire_yrs = re.findall(r"\b(19\d\d|20\d\d)\b", q_low)
        if raw_hire_yrs:
            hire_yrs_list = sorted(list(set([int(y) for y in raw_hire_yrs])))
            if any(k in q_low for k in ["từ", "đến", "tới", "khoảng", "giai đoạn"]) and len(hire_yrs_list) >= 2:
                hire_where = f"WHERE YEAR(hire_date) BETWEEN {hire_yrs_list[0]} AND {hire_yrs_list[-1]}\n" if not is_sqlite else f"WHERE CAST(strftime('%Y', hire_date) AS INTEGER) BETWEEN {hire_yrs_list[0]} AND {hire_yrs_list[-1]}\n"
                hire_title = f" (TỪ {hire_yrs_list[0]} ĐẾN {hire_yrs_list[-1]})"
            elif len(hire_yrs_list) == 1:
                hire_where = f"WHERE YEAR(hire_date) = {hire_yrs_list[0]}\n" if not is_sqlite else f"WHERE CAST(strftime('%Y', hire_date) AS INTEGER) = {hire_yrs_list[0]}\n"
                hire_title = f" (NĂM {hire_yrs_list[0]})"
            else:
                hire_where = f"WHERE YEAR(hire_date) IN ({', '.join(str(y) for y in hire_yrs_list)})\n" if not is_sqlite else f"WHERE CAST(strftime('%Y', hire_date) AS INTEGER) IN ({', '.join(str(y) for y in hire_yrs_list)})\n"
                hire_title = f" (NĂM {', '.join(str(y) for y in hire_yrs_list)})"
        else:
            hire_where = ""
            hire_title = ""

        if is_sqlite:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN TUYỂN DỤNG THEO NĂM{hire_title}):
SELECT 
    CAST(strftime('%Y', hire_date) AS INTEGER) AS HireYear, 
    COUNT(*) AS TotalHires
FROM employees
{hire_where}GROUP BY HireYear
ORDER BY HireYear ASC;
(BẮT BUỘC dùng CAST(strftime('%Y', hire_date) AS INTEGER) AS HireYear, COUNT(*) AS TotalHires, GROUP BY HireYear ORDER BY HireYear ASC!)
"""
        else:
            return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (SỐ LƯỢNG NHÂN VIÊN TUYỂN DỤNG THEO NĂM{hire_title}):
SELECT 
    YEAR(hire_date) AS HireYear, 
    COUNT(*) AS TotalHires
FROM employees
{hire_where}GROUP BY HireYear
ORDER BY HireYear ASC;
(BẮT BUỘC dùng YEAR(hire_date) AS HireYear, COUNT(*) AS TotalHires, GROUP BY HireYear ORDER BY HireYear ASC!)
"""

    # 3.8 Tốc độ tăng trưởng quy mô nhân sự các phòng ban trong N năm đầu hoạt động (hoặc 3 năm đầu)
    elif (
        any(k in q_low for k in ["tăng trưởng", "phát triển", "mở rộng quy mô"])
        and any(k in q_low for k in ["quy mô", "nhân sự", "nhân viên", "headcount", "số lượng"])
        and any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "từng phòng", "department"])
        and any(k in q_low for k in ["năm đầu", "năm đầu hoạt động", "giai đoạn đầu", "thời kỳ đầu", "mới thành lập", "khởi đầu", "3 năm", "5 năm", "2 năm"])
        and not any(k in q_low for k in ["lương", "salary", "thu nhập"])
    ):
        m_yr = re.search(r"(\d+)\s*năm đầu", q_low)
        n_years = int(m_yr.group(1)) if m_yr else 3
        start_year = 1985
        end_year = start_year + n_years - 1

        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TỐC ĐỘ TĂNG TRƯỞNG QUY MÔ NHÂN SỰ CÁC PHÒNG BAN TRONG {n_years} NĂM ĐẦU HOẠT ĐỘNG {start_year} - {end_year}):
SELECT 
    d.dept_name AS Department,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END) AS InitialHeadcount,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) AS Year{n_years}Headcount,
    COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) - 
    COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END) AS NetHeadcountGrowth,
    ROUND(
        (COUNT(DISTINCT CASE WHEN de.from_date <= '{end_year}-12-31' AND de.to_date >= '{end_year}-01-01' THEN de.emp_no END) - 
         COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END)) * 100.0 /
        NULLIF(COUNT(DISTINCT CASE WHEN de.from_date <= '{start_year}-12-31' AND de.to_date >= '{start_year}-01-01' THEN de.emp_no END), 0),
        2
    ) AS HeadcountGrowthRatePct
FROM departments d
JOIN dept_emp de ON d.dept_no = de.dept_no
GROUP BY d.dept_name
ORDER BY HeadcountGrowthRatePct DESC;
(CẢNH BÁO BẮT BUỘC:
1. ĐÂY LÀ PHÂN TÍCH TĂNG TRƯỞNG QUY MÔ NHÂN SỰ PHÒNG BAN, TUYỆT ĐỐI KHÔNG TRẢ VỀ TỪNG NHÂN VIÊN (FIRST_NAME/LAST_NAME) VÀ TUYỆT ĐỐI KHÔNG TÍNH THÂM NIÊN!
2. KHÔNG DÙNG DATEDIFF('9999-01-01') SẼ BỊ LỖI THÂM NIÊN 8014 NĂM!
3. BẮT BUỘC GROUP BY d.dept_name VÀ ORDER BY HeadcountGrowthRatePct DESC ĐỂ XÁC ĐỊNH PHÒNG BAN TĂNG TRƯỞNG NHANH NHẤT!)
"""

    # 3.9 Top nhân viên có tốc độ / mức tăng trưởng lương trung bình mỗi năm cao nhất
    elif (
        any(k in q_low for k in ["tăng trưởng lương", "tốc độ tăng trưởng", "tăng lương trung bình", "tăng trưởng", "tốc độ tăng", "mức tăng lương"])
        and any(k in q_low for k in ["mỗi năm", "hàng năm", "từng năm", "theo năm", "bình quân năm", "năm"])
        and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "top", "danh sách", "ai có"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    ):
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
        target_dept = None
        for keywords, d_name in dept_map:
            if any(k in q_low for k in keywords):
                target_dept = d_name
                break

        concat_expr = "e.first_name || ' ' || e.last_name" if is_sqlite else "CONCAT(e.first_name, ' ', e.last_name)"
        date_diff_expr = "(julianday(s_curr.from_date) - julianday(s_start.from_date)) / 365.25" if is_sqlite else "(DATEDIFF(s_curr.from_date, s_start.from_date) / 365.25)"
        min_days_filter = "julianday(s_curr.from_date) - julianday(s_start.from_date) >= 365" if is_sqlite else "DATEDIFF(s_curr.from_date, s_start.from_date) >= 365"
        dept_filter = f"d.dept_name = '{target_dept}' AND " if target_dept else ""
        dept_title = f" PHÒNG BAN {target_dept.upper()}" if target_dept else ""

        return f"""
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TOP {req_limit} NHÂN VIÊN CÓ TỐC ĐỘ TĂNG TRƯỞNG LƯƠNG TRUNG BÌNH MỖI NĂM CAO NHẤT{dept_title}):
SELECT 
    e.emp_no,
    {concat_expr} AS FullName,
    d.dept_name AS Department,
    s_start.salary AS StartingSalary,
    s_curr.salary AS CurrentSalary,
    ROUND((s_curr.salary - s_start.salary) / {date_diff_expr}, 2) AS AvgAnnualSalaryGrowth
FROM dept_emp de
JOIN departments d ON de.dept_no = d.dept_no
JOIN employees e ON de.emp_no = e.emp_no
JOIN salaries s_start ON e.emp_no = s_start.emp_no AND s_start.from_date = e.hire_date
JOIN salaries s_curr ON e.emp_no = s_curr.emp_no AND s_curr.to_date = '9999-01-01'
WHERE {dept_filter}de.to_date = '9999-01-01'
  AND {min_days_filter}
ORDER BY AvgAnnualSalaryGrowth DESC
LIMIT {req_limit};
(CẢNH BÁO BẮT BUỘC:
1. Lấy lương khởi điểm từ s_start với điều kiện s_start.from_date = e.hire_date!
2. Lấy lương hiện tại từ s_curr với điều kiện s_curr.to_date = '9999-01-01' và de.to_date = '9999-01-01'!
3. Tính mức tăng trưởng trung bình mỗi năm bằng: (s_curr.salary - s_start.salary) / (DATEDIFF / 365.25)!
4. BẮT BUỘC sắp xếp ORDER BY AvgAnnualSalaryGrowth DESC LIMIT {req_limit}!)
"""

    # 3.99 Người kiếm được nhiều tiền nhất / lương cao nhất trong một năm cụ thể (VD: năm 1999)
    m_target_year = re.search(r"\b(19\d\d|20\d\d)\b", q_low)
    is_year_top_earner = (
        any(k in q_low for k in ["kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền nhiều nhất", "kiếm tiền", "thu nhập cao nhất", "lương cao nhất", "mức lương cao nhất", "highest paid", "highest salary", "highest earner", "earned the most"])
        or (
            any(k in q_low for k in ["top", "danh sách", "những", "ai", "ai là", "xếp hạng", "người nào"])
            and any(k in q_low for k in ["lương", "thu nhập", "salary", "tiền"])
            and any(k in q_low for k in ["cao nhất", "thấp nhất", "lớn nhất", "nhỏ nhất", "cao", "nhiều nhất"])
        )
    ) and bool(m_target_year) and any(k in q_low for k in ["nhân viên", "nhân sự", "toàn công ty", "công ty", "người", "ai", "sales", "phòng", "employee", "employees"]) and not any(k in q_low for k in ["tăng trưởng", "tốc độ", "mỗi năm", "tăng lương trung bình", "manager", "quản lý", "trưởng phòng"])
    return _sp_compute_targeted_hint_raw_s11(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

