from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

def _sp_compute_targeted_hint_raw_s8(*, c=None, cleaned=None, concat_expr=None, desc_label=None, eff_limit=None, has_largest=None, has_smallest=None, is_all_or_comparison=None, is_choco_context=None, is_employees_db=None, is_lowest=None, is_singular=None, is_sqlite=None, k=None, metric_col=None, op=None, order_dir=None, pattern=None, pos=None, q_low=None, req_limit=None, schema_context=None, t_name=None, target_yr=None, thresh_match=None, thresh_val=None, top_m=None, user_query=None, where_filter=None, where_str=None, y=None, **_extra):
    is_manager_tenure_turnover_q = (
        (
            any(k in q_low for k in ["quản lý", "quản lí", "trưởng phòng", "manager", "lãnh đạo", "leadership"])
            and any(k in q_low for k in ["thâm niên", "tenure", "thời gian công tác", "gắn bó", "năm làm việc", "tuổi nghề"])
            and any(k in q_low for k in ["nghỉ việc", "rời đi", "rời khỏi", "thôi việc", "turnover", "attrition", "tác động", "ảnh hưởng", "tương quan", "mối quan hệ", "tác động đến", "ảnh hưởng đến"])
        )
        or (
            any(k in q_low for k in ["thâm niên của quản lý", "thâm niên quản lý", "tenure của quản lý", "manager tenure"])
            and any(k in q_low for k in ["nghỉ việc", "turnover", "attrition", "rời đi", "thôi việc", "tỷ lệ"])
        )
        or (
            any(k in q_low for k in ["tác động", "ảnh hưởng", "tương quan", "mối quan hệ"])
            and any(k in q_low for k in ["thâm niên", "tenure"])
            and any(k in q_low for k in ["nghỉ việc", "turnover", "attrition", "rời đi", "thôi việc"])
        )
    )
    if is_manager_tenure_turnover_q:
        if is_sqlite:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TÁC ĐỘNG CỦA THÂM NIÊN QUẢN LÝ ĐẾN TỶ LỆ NHÂN SỰ NGHỈ VIỆC THEO PHÒNG BAN):
WITH DeptTurnover AS (
    SELECT 
        de.dept_no,
        COUNT(DISTINCT de.emp_no) AS TotalEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
        ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
    FROM dept_emp de
    GROUP BY de.dept_no
),
CurrentManager AS (
    SELECT 
        dm.dept_no,
        em.first_name || ' ' || em.last_name AS ManagerName,
        ROUND((julianday(CASE WHEN dm.to_date = '9999-01-01' THEN '2002-08-01' ELSE dm.to_date END) - julianday(dm.from_date)) / 365.25, 2) AS ManagerTenureYears
    FROM dept_manager dm
    JOIN employees em ON dm.emp_no = em.emp_no
    WHERE dm.to_date = '9999-01-01'
)
SELECT 
    d.dept_name AS Department,
    cm.ManagerName,
    cm.ManagerTenureYears,
    dt.TotalEmployees,
    dt.ResignedEmployees,
    dt.ActiveEmployees,
    dt.TurnoverRatePercent
FROM departments d
JOIN DeptTurnover dt ON d.dept_no = dt.dept_no
JOIN CurrentManager cm ON d.dept_no = cm.dept_no
ORDER BY dt.TurnoverRatePercent DESC;
(CẢNH BÁO BẮT BUỘC:
1. Thống kê tỷ lệ nhân sự nghỉ việc theo từng phòng ban: TurnoverRatePercent = ResignedEmployees / TotalEmployees * 100.
2. Nhân sự đã nghỉ việc tính bằng: `de.to_date != '9999-01-01'`. Nhân sự đang làm việc: `de.to_date = '9999-01-01'`.
3. Join với Trưởng phòng đương nhiệm `dept_manager dm` (với dm.to_date = '9999-01-01') để lấy tên và thâm niên quản lý (ManagerTenureYears).
4. TUYỆT ĐỐI KHÔNG chỉ liệt kê danh sách nhân viên thâm niên! Phải có đầy đủ: Department, ManagerName, ManagerTenureYears, TotalEmployees, ResignedEmployees, ActiveEmployees, TurnoverRatePercent!)
"""
        else:
            return """
⚠️ CHỈ DẪN TRỰC TIẾP CHO CÂU HỎI HIỆN TẠI (TÁC ĐỘNG CỦA THÂM NIÊN QUẢN LÝ ĐẾN TỶ LỆ NHÂN SỰ NGHỈ VIỆC THEO PHÒNG BAN):
WITH DeptTurnover AS (
    SELECT 
        de.dept_no,
        COUNT(DISTINCT de.emp_no) AS TotalEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) AS ResignedEmployees,
        COUNT(DISTINCT CASE WHEN de.to_date = '9999-01-01' THEN de.emp_no END) AS ActiveEmployees,
        ROUND(COUNT(DISTINCT CASE WHEN de.to_date != '9999-01-01' THEN de.emp_no END) * 100.0 / COUNT(DISTINCT de.emp_no), 2) AS TurnoverRatePercent
    FROM dept_emp de
    GROUP BY de.dept_no
),
CurrentManager AS (
    SELECT 
        dm.dept_no,
        CONCAT(em.first_name, ' ', em.last_name) AS ManagerName,
        ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), dm.from_date) / 365.25, 2) AS ManagerTenureYears
    FROM dept_manager dm
    JOIN employees em ON dm.emp_no = em.emp_no
    WHERE dm.to_date = '9999-01-01'
)
SELECT 
    d.dept_name AS Department,
    cm.ManagerName,
    cm.ManagerTenureYears,
    dt.TotalEmployees,
    dt.ResignedEmployees,
    dt.ActiveEmployees,
    dt.TurnoverRatePercent
FROM departments d
JOIN DeptTurnover dt ON d.dept_no = dt.dept_no
JOIN CurrentManager cm ON d.dept_no = cm.dept_no
ORDER BY dt.TurnoverRatePercent DESC;
(CẢNH BÁO BẮT BUỘC:
1. Thống kê tỷ lệ nhân sự nghỉ việc theo từng phòng ban: TurnoverRatePercent = ResignedEmployees / TotalEmployees * 100.
2. Nhân sự đã nghỉ việc tính bằng: `de.to_date != '9999-01-01'`. Nhân sự đang làm việc: `de.to_date = '9999-01-01'`.
3. Join với Trưởng phòng đương nhiệm `dept_manager dm` (với dm.to_date = '9999-01-01') để lấy tên và thâm niên quản lý (ManagerTenureYears).
4. TUYỆT ĐỐI KHÔNG chỉ liệt kê danh sách nhân viên thâm niên! Phải có đầy đủ: Department, ManagerName, ManagerTenureYears, TotalEmployees, ResignedEmployees, ActiveEmployees, TurnoverRatePercent!)
"""

    # 1.99 Tỷ lệ nhân sự nghỉ việc / rời bỏ theo từng phòng ban
    is_dept_turnover_rate_q = (
        any(k in q_low for k in ["tỷ lệ nghỉ việc", "tỉ lệ nghỉ việc", "tỷ lệ nhân sự nghỉ việc", "tỉ lệ nhân sự nghỉ việc", "tỷ lệ rời đi", "tỉ lệ rời đi", "tỷ lệ thôi việc", "turnover rate", "attrition rate", "resignation rate"])
        or (
            any(k in q_low for k in ["nghỉ việc", "thôi việc", "rời đi", "rời khỏi", "turnover", "attrition"])
            and any(k in q_low for k in ["phòng ban", "bộ phận", "department", "cao nhất", "thấp nhất", "tỷ lệ", "tỉ lệ"])
            and not any(k in q_low for k in ["vào và ra", "tuyển dụng và", "inflow", "joined and left"])
        )
    )
    return _sp_compute_targeted_hint_raw_s9(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

