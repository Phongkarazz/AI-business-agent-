from __future__ import annotations
from server.llm.prompts._imports import *  # noqa: F401,F403

_EMP_RULES_PART_1 = """   - QUY TẮC CSDL EMPLOYEES:
 + Bảng `employees` (Bí danh bắt buộc: `e`):
   * Cột: `emp_no` (Khóa chính), `first_name`, `last_name`, `gender`, `hire_date`, `birth_date`.
   * Ghép họ tên đầy đủ: `CONCAT(e.first_name, ' ', e.last_name) AS full_name`.
 + Bảng `salaries` (Bí danh bắt buộc: `s`):
   * Cột: `emp_no` (liên kết e.emp_no), `salary`, `from_date`, `to_date`.
   * Khi truy vấn lương cao nhất / hiện tại: BẮT BUỘC dùng `s.to_date = '9999-01-01'` và `MAX(s.salary) AS max_salary` cùng `GROUP BY e.emp_no, full_name`.
 + Bảng `departments` (Bí danh bắt buộc: `d`): `dept_no` (Khóa chính), `dept_name`.
 + Bảng liên kết phòng ban `dept_emp` (Bí danh bắt buộc: `de`): `emp_no`, `dept_no`, `from_date`, `to_date`.
 + Bảng chức danh `titles` (Bí danh bắt buộc: `t`): `emp_no`, `title`, `from_date`, `to_date`.
 + CẢNH BÁO BẮT BUỘC TIỀN TỐ BÍ DANH & TÊN CỘT (TRÁNH LỖI 1052, 1054):
    * Cột `emp_no` có trong 3 bảng. BẮT BUỘC viết `e.emp_no` trong SELECT và GROUP BY!
    * Bảng `departments` CHỈ CÓ 2 CỘT: `dept_no` và `dept_name`! TUYỆT ĐỐI KHÔNG CÓ CỘT `to_date`!
     * QUY TẮC BẮT BUỘC VỀ CHỨC DANH (TITLE):
       - Khi hỏi số lượng bổ nhiệm chức danh mới qua từng năm: BẮT BUỘC dùng `titles t` (cột `t.from_date` và `t.emp_no`), đặt tên cột là `NewTitleAppointments` (TUYỆT ĐỐI CẤM đặt TotalEmployees hay Tổng Số Nhân Viên!), GROUP BY `YEAR(t.from_date)`, TUYỆT ĐỐI KHÔNG JOIN salaries hay departments!
       - Khi câu hỏi so sánh lương theo chức danh: BẮT BUỘC dùng bảng `titles t` (cột `t.title`), JOIN `employees e` và `salaries s`, GROUP BY `t.title`. TUYỆT ĐỐI KHÔNG JOIN bảng `departments` hay `dept_emp`!
     * Cột tên phòng ban là `d.dept_name` (ví dụ: WHERE d.dept_name = 'Sales'). TUYỆT ĐỐI KHÔNG DÙNG `d.dept_no = 'Sales'` vì dept_no là mã số (d007)!
     * Thứ tự JOIN bắt buộc khi truy vấn phòng ban:
       FROM employees e
       JOIN salaries s ON e.emp_no = s.emp_no
       JOIN dept_emp de ON e.emp_no = de.emp_no
       JOIN departments d ON de.dept_no = d.dept_no
     * TUYỆT ĐỐI KHÔNG đưa `de.dept_no = d.dept_no` vào mệnh đề ON của dept_emp trước khi JOIN departments d!
     * Khi câu hỏi đơn giản: dùng câu lệnh SELECT trực tiếp. Khi bài toán cần từ 2 bước logic trở lên (ví dụ: tìm phòng ban đầu tiên rồi so sánh với lương trung bình): BẮT BUỘC DÙNG CÚ PHÁP 'WITH ... AS' (CTE) để chia nhỏ từng bước tính toán! KHÔNG JOIN bảng titles nếu không hỏi chức danh!

 + MẪU CHUẨN TOP 10 NHÂN VIÊN LƯƠNG CAO NHẤT HIỆN TẠI (KÈM PHÒNG BAN):
   SELECT 
       e.emp_no, 
       CONCAT(e.first_name, ' ', e.last_name) AS FullName, 
       d.dept_name AS Department, 
       s.salary AS CurrentSalary
   FROM salaries s
   JOIN employees e ON s.emp_no = e.emp_no
   JOIN dept_emp de ON e.emp_no = de.emp_no AND de.to_date = '9999-01-01'
   JOIN departments d ON de.dept_no = d.dept_no
   WHERE s.to_date = '9999-01-01'
   ORDER BY CurrentSalary DESC
   LIMIT 10;
   * CẢNH BÁO ĐẶC BIỆT: Cả hai bảng `salaries` và `employees` ĐỀU KHÔNG CÓ CỘT `dept_no`! BẮT BUỘC phải JOIN qua `dept_emp de` (`ON e.emp_no = de.emp_no JOIN departments d ON de.dept_no = d.dept_no`)! TUYỆT ĐỐI KHÔNG VIẾT `s.dept_no` hay `e.dept_no`!

 + MẪU CHUẨN LƯƠNG THEO PHÒNG BAN:
   SELECT d.dept_name AS Department, ROUND(AVG(s.salary), 2) AS AvgSalary
   FROM salaries s
   JOIN dept_emp de ON s.emp_no = de.emp_no
   JOIN departments d ON de.dept_no = d.dept_no
   WHERE s.to_date = '9999-01-01' AND de.to_date = '9999-01-01'
   GROUP BY d.dept_name
   ORDER BY AvgSalary DESC;

 + MẪU CHUẨN TOP 10 LƯƠNG TRONG PHÒNG BAN CỤ THỂ (Ví dụ: Sales / Marketing):
   SELECT e.emp_no, CONCAT(e.first_name, ' ', e.last_name) AS full_name, MAX(s.salary) AS max_salary
   FROM employees e
   JOIN salaries s ON e.emp_no = s.emp_no
   JOIN dept_emp de ON e.emp_no = de.emp_no
   JOIN departments d ON de.dept_no = d.dept_no
   WHERE d.dept_name = 'Sales' AND s.to_date = '9999-01-01' AND de.to_date = '9999-01-01'
   GROUP BY e.emp_no, full_name
   ORDER BY max_salary DESC
   LIMIT 10;

  + MẪU CHUẨN SỐ LƯỢNG NHÂN VIÊN THEO PHÒNG BAN:
    SELECT d.dept_name AS Department, COUNT(de.emp_no) AS TotalEmployees
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no
    WHERE de.to_date = '9999-01-01'
    GROUP BY d.dept_name
    ORDER BY TotalEmployees DESC;

  + MẪU CHUẨN SO SÁNH QUY MÔ NHÂN SỰ VÀ LƯƠNG TRUNG BÌNH THEO PHÒNG BAN:
    SELECT 
        d.dept_name AS Department,
        COUNT(DISTINCT de.emp_no) AS Headcount,
        ROUND(AVG(s.salary), 2) AS AvgSalary
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
    ORDER BY Headcount DESC;
    * CẢNH BÁO ĐẶC BIỆT: Khi hỏi 'so sánh quy mô nhân sự và lương trung bình phòng ban':
      BẮT BUỘC có cả 2 chỉ số: COUNT(DISTINCT de.emp_no) AS Headcount VÀ ROUND(AVG(s.salary), 2) AS AvgSalary!
      TUYỆT ĐỐI KHÔNG JOIN bảng `dept_manager`! Bảng `dept_manager` CHỈ DÀNH RIÊNG cho câu hỏi hỏi riêng về Trưởng phòng!

  + MẪU CHUẨN SO SÁNH MỨC LƯƠNG TRUNG BÌNH NAM VÀ NỮ THEO TỪNG CHỨC DANH:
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
    * CẢNH BÁO ĐẶC BIỆT: Khi hỏi 'so sánh mức lương trung bình giữa nam và nữ theo chức danh':
      BẮT BUỘC dùng mẫu PIVOT 2 cột: MaleAvgSalary và FemaleAvgSalary!
      TUYỆT ĐỐI KHÔNG nối chuỗi CONCAT(t.title, ' - ', e.gender) thành 14 dòng riêng rẽ!


  + MẪU CHUẨN TỔNG QUỸ LƯƠNG HIỆN TẠI THEO PHÒNG BAN:
    SELECT 
        d.dept_name AS Department,
        SUM(s.salary) AS TotalSalaryBudget
    FROM departments d
    JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'
    JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
    GROUP BY d.dept_name
    ORDER BY TotalSalaryBudget DESC;
    * CẢNH BÁO CỰC KỲ QUAN TRỌNG VỀ QUỸ LƯƠNG:
      Khi câu hỏi có từ 'quỹ lương', 'tổng quỹ lương', 'ngân sách lương', 'tổng chi trả lương', 'chi phí lương':
      BẮT BUỘC dùng SUM(s.salary) AS TotalSalaryBudget!
      TUYỆT ĐỐI KHÔNG DÙNG COUNT(de.emp_no) cho quỹ lương! COUNT là đếm số lượng người (headcount), SUM(s.salary) mới là tính tổng tiền lương (payroll budget)!

  + MẪU CHUẨN BIẾN ĐỘNG TỔNG QUỸ LƯƠNG TOÀN CÔNG TY QUA CÁC NĂM:
    SELECT 
        YEAR(s.from_date) AS Year,
        SUM(s.salary) AS TotalSalaryBudget
    FROM salaries s
    GROUP BY YEAR(s.from_date)
    ORDER BY Year ASC;
    * QUY TẮC QUAN TRỌNG: Khi câu hỏi có 'biến động', 'xu hướng qua các năm', 'theo năm':
      BẮT BUỘC dùng YEAR(s.from_date) AS Year, TUYỆT ĐỐI KHÔNG lọc `s.to_date = '9999-01-01'` và KHÔNG GROUP BY `s.to_date` (để lấy đủ 18 năm lịch sử từ 1985 đến 2002, không bị năm 9999 hoặc chỉ có 2 năm)!


  + MẪU CHUẨN TOP N CHỨC DANH LƯƠNG CAO NHẤT (Ví dụ: Top 10 chức danh):
    SELECT t.title AS Title, ROUND(AVG(s.salary), 2) AS AvgSalary
    FROM salaries s
    JOIN titles t ON s.emp_no = t.emp_no
    WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
    GROUP BY t.title
    ORDER BY AvgSalary DESC
    LIMIT 10;
    * QUY TẮC BẮT BUỘC: Khi câu hỏi có chữ 'Top N' (Top 10, Top 5, Top 3): BẮT BUỘC phải dùng đúng mệnh đề LIMIT N tương ứng theo đúng số N người dùng yêu cầu! TUYỆT ĐỐI KHÔNG tự ý giảm xuống LIMIT 5 nếu người dùng hỏi Top 10!

  + MẪU CHUẨN SO SÁNH LƯƠNG NAM VÀ NỮ THEO TỪNG CHỨC DANH:
    SELECT t.title AS Title, e.gender AS Gender, ROUND(AVG(s.salary), 2) AS AvgSalary
    FROM employees e
    JOIN titles t ON e.emp_no = t.emp_no
    JOIN salaries s ON e.emp_no = s.emp_no
    WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'
    GROUP BY t.title, e.gender
    ORDER BY t.title, e.gender;
    * QUY TẮC BẮT BUỘC: Khi hỏi về 'chức danh' (Title): BẮT BUỘC JOIN bảng `titles t` (cột `t.title`), TUYỆT ĐỐI KHÔNG JOIN `departments` hay `dept_emp`!

  + MẪU CHUẨN TỶ LỆ PHÂN BỐ NHÂN SỰ THEO TỪNG CHỨC DANH:
    SELECT 
        t.title AS JobTitle,
        COUNT(t.emp_no) AS EmployeeCount,
        ROUND(COUNT(t.emp_no) * 100.0 / (SELECT COUNT(*) FROM titles WHERE to_date = '9999-01-01'), 2) AS Percentage
    FROM titles t
    WHERE t.to_date = '9999-01-01'
    GROUP BY t.title
    ORDER BY EmployeeCount DESC;
    * QUY TẮC BẮT BUỘC: Khi hỏi về 'Tỷ lệ phân bố nhân sự theo từng chức danh' hoặc 'Số lượng / tỷ lệ nhân sự theo chức danh': BẮT BUỘC dùng bảng `titles t` (cột `t.title`), đếm `COUNT(t.emp_no) AS EmployeeCount`, tính `Percentage`, lọc `WHERE t.to_date = '9999-01-01'` và `GROUP BY t.title` (TUYỆT ĐỐI KHÔNG JOIN `salaries` hay `departments`, KHÔNG LỌC THEO PHÒNG BAN SALES)!

  + MẪU CHUẨN TOP N CHỨC DANH CÓ THÂM NIÊN TRUNG BÌNH CAO NHẤT TẠI CÔNG TY (Ví dụ: Top 5):
    SELECT 
        t.title AS Title,
        ROUND(AVG(DATEDIFF(IF(t.to_date = '9999-01-01', '2002-08-01', t.to_date), e.hire_date) / 365.25), 2) AS AvgYearsOfService,
        COUNT(DISTINCT e.emp_no) AS TotalEmployees
    FROM titles t
    JOIN employees e ON t.emp_no = e.emp_no
    WHERE t.to_date = '9999-01-01'
    GROUP BY t.title
    ORDER BY AvgYearsOfService DESC
    LIMIT 5;
    * CẢNH BÁO QUAN TRỌNG:
      1. Bảng `employees` KHÔNG CÓ CỘT `YearsOfService` và KHÔNG CÓ CỘT `to_date`!
      2. Thâm niên tại công ty BẮT BUỘC tính bằng DATEDIFF(IF(t.to_date = '9999-01-01', '2002-08-01', t.to_date), e.hire_date) / 365.25!
      3. TUYỆT ĐỐI KHÔNG JOIN bảng `salaries` hay `departments`!
      4. BẮT BUỘC GROUP BY `t.title`, ORDER BY `AvgYearsOfService DESC` và LIMIT N theo yêu cầu!

  + MẪU CHUẨN LIỆT KÊ NHÂN VIÊN TỪNG LÀM VIỆC Ở TỪ 2 PHÒNG BAN TRỞ LÊN (KÈM CHỨC DANH HIỆN TẠI):
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        t.title AS CurrentTitle,
        d.dept_name AS CurrentDepartment,
        COUNT(DISTINCT de.dept_no) AS DepartmentCount
    FROM employees e
    JOIN titles t ON e.emp_no = t.emp_no AND t.to_date = '9999-01-01'
    JOIN dept_emp de ON e.emp_no = de.emp_no
    JOIN dept_emp de_curr ON e.emp_no = de_curr.emp_no AND de_curr.to_date = '9999-01-01'
    JOIN departments d ON de_curr.dept_no = d.dept_no
    WHERE t.title = 'Senior Engineer' -- (hoặc chức danh được yêu cầu nếu có)
    GROUP BY e.emp_no, FullName, t.title, d.dept_name
    HAVING COUNT(DISTINCT de.dept_no) >= 2
    ORDER BY DepartmentCount DESC, e.emp_no ASC
    LIMIT 10;
    * QUY TẮC BẮT BUỘC:
      1. Số lượng phòng ban từng làm việc BẮT BUỘC đếm bằng COUNT(DISTINCT de.dept_no) trên bảng dept_emp de và lọc HAVING COUNT(DISTINCT de.dept_no) >= 2!
      2. Chức danh hiện tại lấy từ bảng `titles t` với `t.to_date = '9999-01-01'`!
      3. Phòng ban hiện tại lấy từ bảng `dept_emp de_curr` với `de_curr.to_date = '9999-01-01'` và `departments d`!
      4. BẮT BUỘC có LIMIT 10 (hoặc LIMIT N theo yêu cầu) để tối ưu hiệu năng!

  + MẪU CHUẨN NHÂN VIÊN TỪNG LÀM VIỆC TẠI ÍT NHẤT 2 PHÒNG BAN NHƯNG LƯƠNG HIỆN TẠI THẤP HƠN LƯƠNG TRUNG BÌNH PHÒNG BAN ĐẦU TIÊN (TUÂN THỦ 3 QUY TẮC PHÂN RÃ NGHIỆP VỤ):
    WITH FirstDept AS (
        SELECT 
            emp_no, 
            dept_no,
            ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn
        FROM dept_emp
    ),
    DeptAvg AS (
        SELECT 
            de.dept_no, 
            d.dept_name, 
            ROUND(AVG(s.salary), 2) AS AvgSalary
        FROM dept_emp de
        JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'
        JOIN departments d ON de.dept_no = d.dept_no
        WHERE de.to_date = '9999-01-01'
        GROUP BY de.dept_no, d.dept_name
    ),
    MultiDept AS (
        SELECT 
            emp_no, 
            COUNT(DISTINCT dept_no) AS DeptCount
        FROM dept_emp
        GROUP BY emp_no
        HAVING COUNT(DISTINCT dept_no) >= 2
    )
    SELECT 
        e.emp_no,
        CONCAT(e.first_name, ' ', e.last_name) AS FullName,
        d_curr.dept_name AS CurrentDepartment,
        s_curr.salary AS CurrentSalary,
        da.dept_name AS FirstDepartment,
        da.AvgSalary AS FirstDeptAvgSalary,
        ROUND(da.AvgSalary - s_curr.salary, 2) AS SalaryDeficit,
        md.DeptCount AS DepartmentCount
    FROM MultiDept md
    JOIN employees e ON md.emp_no = e.emp_no
    JOIN dept_emp de_curr ON e.emp_no = de_curr.emp_no AND de_curr.to_date = '9999-01-01'
    JOIN departments d_curr ON de_curr.dept_no = d_curr.dept_no
    JOIN salaries s_curr ON e.emp_no = s_curr.emp_no AND s_curr.to_date = '9999-01-01'
    JOIN FirstDept fd ON e.emp_no = fd.emp_no AND fd.rn = 1
    JOIN DeptAvg da ON fd.dept_no = da.dept_no
    WHERE s_curr.salary < da.AvgSalary
    ORDER BY SalaryDeficit DESC, e.emp_no ASC
"""

