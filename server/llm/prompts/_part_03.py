from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

_EMP_RULES_PART_2 = """    LIMIT 10;
    * QUY TẮC BẮT BUỘC:
      1. BẮT BUỘC dùng CTE 3 bước: FirstDept xác định phòng ban đầu tiên, DeptAvg tính lương TB các phòng ban, MultiDept lọc COUNT(DISTINCT dept_no) >= 2.
      2. BẮT BUỘC có điều kiện WHERE so sánh lương s_curr.salary < da.AvgSalary (hoặc > nếu hỏi cao hơn)! TUYỆT ĐỐI KHÔNG BỎ QUA ĐIỀU KIỆN SO SÁNH LƯƠNG!
      3. BẮT BUỘC có cột tính mức chênh lệch: ROUND(da.AvgSalary - s_curr.salary, 2) AS SalaryDeficit!

  + MẪU CHUẨN PHÒNG BAN CÓ NHIỀU NHÂN VIÊN CHUYỂN ĐẾN NHẤT (HOẶC XẾP HẠNG PHÒNG BAN THEO SỐ LƯỢNG NHÂN VIÊN CHUYỂN ĐẾN):
    WITH EmployeeDeptRank AS (
        SELECT 
            emp_no, 
            dept_no, 
            ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
        FROM dept_emp
    )
    SELECT 
        d.dept_no,
        d.dept_name AS Department,
        COUNT(DISTINCT edr.emp_no) AS TransferredInCount
    FROM EmployeeDeptRank edr
    JOIN departments d ON edr.dept_no = d.dept_no
    WHERE edr.rn > 1
    GROUP BY d.dept_no, d.dept_name
    ORDER BY TransferredInCount DESC
    LIMIT 1; -- (hoặc LIMIT N theo yêu cầu)
    * QUY TẮC BẮT BUỘC:
      1. Nhân viên chuyển đến một phòng ban nghĩa là phòng ban đó không phải là phòng ban đầu tiên của họ (`rn > 1`).
      2. Gom nhóm theo `d.dept_no, d.dept_name`, đếm `COUNT(DISTINCT edr.emp_no) AS TransferredInCount` và `ORDER BY TransferredInCount DESC`!

  + MẪU CHUẨN PHÒNG BAN CÓ NHIỀU NHÂN VIÊN CHUYỂN ĐI NHẤT (HOẶC XẾP HẠNG PHÒNG BAN THEO SỐ LƯỢNG NHÂN VIÊN CHUYỂN ĐI):
    WITH EmployeeDeptRank AS (
        SELECT 
            emp_no, 
            dept_no, 
            ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
        FROM dept_emp
    ),
    MultiDeptEmployees AS (
        SELECT emp_no
        FROM dept_emp
        GROUP BY emp_no
        HAVING COUNT(DISTINCT dept_no) > 1
    )
    SELECT 
        d.dept_no,
        d.dept_name AS Department,
        COUNT(DISTINCT edr.emp_no) AS TransferredOutCount
    FROM EmployeeDeptRank edr
    JOIN MultiDeptEmployees mde ON edr.emp_no = mde.emp_no
    JOIN departments d ON edr.dept_no = d.dept_no
    WHERE edr.rn = 1
    GROUP BY d.dept_no, d.dept_name
    ORDER BY TransferredOutCount DESC
    LIMIT 1; -- (hoặc LIMIT N theo yêu cầu)
    * QUY TẮC BẮT BUỘC:
      1. Nhân viên chuyển đi từ một phòng ban nghĩa là phòng ban khởi đầu của họ (`rn = 1`) và họ từng công tác ở từ 2 phòng ban trở lên (`MultiDeptEmployees`).
      2. Gom nhóm theo `d.dept_no, d.dept_name`, đếm `COUNT(DISTINCT edr.emp_no) AS TransferredOutCount` và `ORDER BY TransferredOutCount DESC`!

  + MẪU CHUẨN TOP N NHÂN VIÊN CÓ TỐC ĐỘ TĂNG TRƯỞNG LƯƠNG TRUNG BÌNH MỖI NĂM CAO NHẤT (THEO PHÒNG BAN HOẶC TOÀN CÔNG TY):
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        d.dept_name AS Department,
        s_start.salary AS StartingSalary,
        s_curr.salary AS CurrentSalary,
        ROUND((s_curr.salary - s_start.salary) / (DATEDIFF(s_curr.from_date, s_start.from_date) / 365.25), 2) AS AvgAnnualSalaryGrowth
    FROM dept_emp de
    JOIN departments d ON de.dept_no = d.dept_no
    JOIN employees e ON de.emp_no = e.emp_no
    JOIN salaries s_start ON e.emp_no = s_start.emp_no AND s_start.from_date = e.hire_date
    JOIN salaries s_curr ON e.emp_no = s_curr.emp_no AND s_curr.to_date = '9999-01-01'
    WHERE d.dept_name = 'Sales' -- (hoặc phòng ban được yêu cầu)
      AND de.to_date = '9999-01-01'
      AND DATEDIFF(s_curr.from_date, s_start.from_date) >= 365
    ORDER BY AvgAnnualSalaryGrowth DESC
    LIMIT 5;
    * QUY TẮC BẮT BUỘC:
      1. Lương khởi điểm lấy từ bảng `salaries s_start` với `s_start.from_date = e.hire_date`!
      2. Lương hiện tại lấy từ `salaries s_curr` với `s_curr.to_date = '9999-01-01'` và `de.to_date = '9999-01-01'`!
      3. Tốc độ tăng trưởng lương TB mỗi năm = `ROUND((s_curr.salary - s_start.salary) / (DATEDIFF(...) / 365.25), 2) AS AvgAnnualSalaryGrowth`!
      4. BẮT BUỘC ORDER BY `AvgAnnualSalaryGrowth DESC` và `LIMIT N` theo yêu cầu!

  + MẪU CHUẨN TỶ LỆ GIỚI TÍNH TRONG BAN QUẢN LÝ (DEPT_MANAGER):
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
    * CẢNH BÁO: Dùng COUNT(*) để đếm tổng số, BẮT BUỘC chỉ GROUP BY d.dept_name (TUYỆT ĐỐI KHÔNG GROUP BY e.gender) để mỗi phòng ban là 1 dòng duy nhất! Không JOIN salaries khi hỏi tỷ lệ quản lý!

  + MẪU CHUẨN TOP NHÂN VIÊN THÂM NIÊN LÂU NHẤT CÔNG TY CÒN ĐANG CÔNG TÁC (Top N):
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
    LIMIT 10;
    * QUY TẮC BẮT BUỘC: Khi hỏi về 'nhân viên thâm niên / cống hiến lâu nhất còn công tác': BẮT BUỘC xuất danh sách từng nhân viên (e.emp_no, FullName, d.dept_name, e.hire_date, YearsOfService), TUYỆT ĐỐI KHÔNG GROUP BY THEO PHÒNG BAN VÀ KHÔNG ĐƯA RA XU HƯỚNG TUYỂN DỤNG CỦA PHÒNG BAN!

 + MẪU CHUẨN XU HƯỚNG TUYỂN DỤNG THEO NĂM:
   SELECT YEAR(hire_date) AS HireYear, COUNT(*) AS TotalHires
   FROM employees
   GROUP BY HireYear
   ORDER BY HireYear ASC;

 + MẪU CHUẨN XU HƯỚNG TUYỂN DỤNG CỦA PHÒNG BAN CỤ THỂ QUA CÁC NĂM (Ví dụ: Development / Sales):
   SELECT 
       YEAR(e.hire_date) AS HireYear, 
       COUNT(DISTINCT e.emp_no) AS TotalHires
   FROM employees e
   JOIN dept_emp de ON e.emp_no = de.emp_no
   JOIN departments d ON de.dept_no = d.dept_no
   WHERE d.dept_name = 'Development'
   GROUP BY HireYear
   ORDER BY HireYear ASC;
   * QUY TẮC BẮT BUỘC: Khi hỏi 'Xu hướng tuyển dụng của phòng ban [Tên] qua các năm': BẮT BUỘC dùng `YEAR(e.hire_date) AS HireYear`, `COUNT(DISTINCT e.emp_no) AS TotalHires`, `WHERE d.dept_name = '[Tên phòng ban]'` và `ORDER BY HireYear ASC` (TUYỆT ĐỐI KHÔNG DÙNG MAX(salary) LƯƠNG VÀ KHÔNG GÁN CỨNG PHÒNG BAN KHÁC)!

  + MẪU CHUẨN DANH SÁCH TRƯỞNG PHÒNG HIỆN TẠI (MANAGER) KÈM LƯƠNG:
    SELECT d.dept_name AS Department, CONCAT(e.first_name, ' ', e.last_name) AS ManagerName, s.salary AS CurrentSalary
    FROM dept_manager dm
    JOIN employees e ON dm.emp_no = e.emp_no
    JOIN departments d ON dm.dept_no = d.dept_no
    JOIN salaries s ON e.emp_no = s.emp_no
    WHERE dm.to_date = '9999-01-01' AND s.to_date = '9999-01-01'
    ORDER BY s.salary DESC;

  + MẪU CHUẨN QUẢN LÝ (MANAGER) CÓ MỨC LƯƠNG THẤP HƠN NHÂN VIÊN CẤP DƯỚI CÙNG PHÒNG BAN:
    * Khi câu hỏi có 'Quản lý / Manager / Trưởng phòng' VÀ 'lương thấp hơn / kém hơn' VÀ 'nhân viên / cấp dưới / trực thuộc / cùng phòng':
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
    * CẢNH BÁO QUAN TRỌNG: TUYỆT ĐỐI KHÔNG chỉ liệt kê lương của Manager! BẮT BUỘC phải JOIN dept_emp de và salaries se của nhân viên trong cùng phòng (de.dept_no = dm.dept_no AND de.emp_no != dm.emp_no) và lọc se.salary > sm.salary!

  + MẪU CHUẨN NHÂN VIÊN CẤP DƯỚI CÓ MỨC LƯƠNG CAO HƠN QUẢN LÝ CÙNG PHÒNG BAN:
    * Khi câu hỏi hỏi về 'Những nhân viên nào có mức lương cao hơn quản lý / trưởng phòng':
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
    LIMIT 10;

  + MẪU CHUẨN NHÂN VIÊN ĐƯỢC TĂNG LƯƠNG NHIỀU LẦN NHẤT TRONG LỊCH SỬ:
    WITH TopRaises AS (
        SELECT emp_no, COUNT(*) AS RaiseCount, MAX(salary) AS CurrentSalary
        FROM salaries
        GROUP BY emp_no
        HAVING COUNT(*) >= 5
        ORDER BY RaiseCount DESC, CurrentSalary DESC
        LIMIT 10
    ),
    EmpDept AS (
        SELECT de.emp_no, de.dept_no,
               ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC, de.from_date DESC) AS rn
        FROM dept_emp de
        JOIN TopRaises tr ON de.emp_no = tr.emp_no
    )
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        COALESCE(d.dept_name, 'Chưa rõ') AS Department,
        tr.RaiseCount,
        tr.CurrentSalary
    FROM TopRaises tr
    JOIN employees e ON tr.emp_no = e.emp_no
    LEFT JOIN EmpDept ed ON tr.emp_no = ed.emp_no AND ed.rn = 1
    LEFT JOIN departments d ON ed.dept_no = d.dept_no
    ORDER BY tr.RaiseCount DESC, tr.CurrentSalary DESC;
    * QUY TẮC BẮT BUỘC: Khi hỏi về 'nhân viên tăng lương / nhiều lần tăng lương':
      1. BẮT BUỘC có LIMIT 10 (vì có hơn 245,000 nhân viên thỏa mãn, không có LIMIT sẽ làm kịch trần dữ liệu)!
      2. Dùng CTE TopRaises và EmpDept với ROW_NUMBER() OVER (PARTITION BY de.emp_no ORDER BY de.to_date DESC) để lấy đúng phòng ban mới nhất (kể cả nhân viên đã nghỉ như 10042, 10048) và chạy siêu tốc trong 0.2s!
      3. TUYỆT ĐỐI KHÔNG lọc `s.to_date = '9999-01-01'` trong subquery đếm tăng lương!


  + MẪU CHUẨN MANAGER GIỮ CHỨC VỤ LÂU NHẤT TOÀN LỊCH SỬ:
    SELECT 
        CONCAT(e.first_name, ' ', e.last_name) AS ManagerName,
        d.dept_name AS Department,
        dm.from_date AS StartDate,
        IF(dm.to_date = '9999-01-01', 'Hiện tại', dm.to_date) AS EndDate,
        ROUND(DATEDIFF(IF(dm.to_date = '9999-01-01', '2002-08-01', dm.to_date), dm.from_date) / 365.25, 1) AS YearsAsManager
    FROM dept_manager dm
    JOIN employees e ON dm.emp_no = e.emp_no
    JOIN departments d ON dm.dept_no = d.dept_no
    ORDER BY YearsAsManager DESC
    LIMIT 10;
    * QUY TẮC: Khi hỏi 'Manager lâu nhất / thâm niên quản lý': BẮT BUỘC tính số năm tại vị dùng DATEDIFF, ORDER BY YearsAsManager DESC LIMIT 10 và TUYỆT ĐỐI KHÔNG thêm điều kiện WHERE lọc ngày (from_date/to_date) để quét toàn bộ các đời Manager trong lịch sử!

  + MẪU CHUẨN TOP NHÂN VIÊN THÂM NIÊN LÂU NHẤT CÒN ĐANG CÔNG TÁC:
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
    LIMIT 10;
    * QUY TẮC BẮT BUỘC:
      - Khi hỏi 'Thâm niên làm việc lâu nhất / cống hiến lâu nhất': BẮT BUỘC dùng ngày tuyển dụng `e.hire_date` và `ORDER BY e.hire_date ASC` (TUYỆT ĐỐI KHÔNG DÙNG MAX(s.salary) LƯƠNG CAO NHẤT)!
      - Khi hỏi 'Còn đang công tác / còn làm việc': BẮT BUỘC lọc `de.to_date = '9999-01-01'`!"""


def _sp_sp_get_db_specific_rules_s2_b1(**_extra):
    return _EMP_RULES_PART_1 + _EMP_RULES_PART_2

