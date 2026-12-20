from server.llm.evaluator._imports import *  # noqa: F401,F403

def _sp_sp_sp_evaluate_execution_s2_b1_s2(*, actionable_feedbacks=None, asked_tenure_cohort_salary=None, c=None, cols_low=None, criteria=None, df=None, fails=None, has_employee_col=None, is_choco_db=None, is_crm_ticket_eval=None, is_employees_db=None, is_en=None, is_sales_and_crm_eval=None, k=None, msg=None, q_low=None, sql_low=None, **_extra):
    if asked_tenure_cohort_salary:
        has_senior_sal = any(any(k in c for k in ["senior", "tenure", "ky_cuu", "kỳ cựu", "lâu năm"]) for c in cols_low)
        has_new_sal = any(any(k in c for k in ["new", "moi", "mới", "dưới", "newbie"]) for c in cols_low)
        has_wrong_mgr = "dept_manager" in sql_low or "managername" in cols_low

        if not has_senior_sal or not has_new_sal or has_wrong_mgr:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu so sánh mức lương trung bình giữa nhóm nhân viên kỳ cựu và nhóm nhân viên mới, nhưng kết quả thiếu cột lương phân nhóm hoặc bị chuyển hướng nhầm sang truy vấn Trưởng phòng (dept_manager)."
                if not is_en else
                "User asked to compare average salary between senior and new hire cohorts, but query lacked cohort salary metrics or falsely joined dept_manager."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC SELECT cả SeniorAvgSalary và NewHireAvgSalary bằng CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25. TUYỆT ĐỐI KHÔNG JOIN dept_manager!"
                if not is_en else
                "MUST compute SeniorAvgSalary and NewHireAvgSalary using CASE WHEN DATEDIFF((SELECT MAX(hire_date) FROM employees), e.hire_date) / 365.25. DO NOT join dept_manager!"
            )

    # Kiểm tra 2.6.11: Người dùng hỏi thăng chức / bổ nhiệm Quản lý (Manager) theo giới tính trong N năm gần nhất
    asked_recent_mgr_promo = (
        any(k in q_low for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý"])
        and any(k in q_low for k in ["nam", "nữ", "giới tính", "gender"])
        and any(k in q_low for k in ["gần nhất", "5 năm", "gần đây", "thời gian qua"])
    )
    if asked_recent_mgr_promo:
        has_time_filter = ("where" in sql_low) and any(k in sql_low for k in ["from_date", "year(", "interval", "date_sub"])
        is_all_time = (df is not None and len(df) == 9 and "department" in [str(c).lower() for c in df.columns] and "TotalManagers" in df.columns and int(df["TotalManagers"].sum()) == 24)
        has_zero_rows = (df is not None and len(df) == 0)

        if not has_time_filter or is_all_time or has_zero_rows:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu so sánh số lượng nhân sự nam và nữ thăng chức lên quản lý trong 5 năm gần nhất, nhưng kết quả trả về toàn bộ 24 quản lý trong lịch sử (1985-2002) hoặc bị 0 dòng dữ liệu do lọc sai ngày."
                if not is_en else
                "User asked for manager appointments by gender in the last 5 years, but query returned all 24 historical managers or returned 0 rows due to bad date filtering."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC lọc đúng 5 năm gần nhất: WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4. TUYỆT ĐỐI KHÔNG dùng CURRENT_DATE() và KHÔNG ĐƯỢC bỏ điều kiện lọc thời gian!"
                if not is_en else
                "MUST filter the 5 most recent years: WHERE YEAR(dm.from_date) >= (SELECT MAX(YEAR(from_date)) FROM dept_manager) - 4. DO NOT use CURRENT_DATE() and DO NOT drop time filter!"
            )

    # Kiểm tra 2.6.12: Người dùng hỏi nhân sự kiếm được nhiều tiền nhất / lương cao nhất trong năm cụ thể
    m_target_yr = re.search(r"\b(19\d\d|20\d\d)\b", q_low)
    is_year_top_earner = (
        any(k in q_low for k in ["kiếm được nhiều tiền nhất", "kiếm nhiều tiền nhất", "nhiều tiền nhất", "kiếm tiền nhiều nhất", "kiếm tiền", "thu nhập cao nhất", "lương cao nhất", "mức lương cao nhất", "highest earner", "highest paid", "highest salary", "earned the most"])
        or (
            any(k in q_low for k in ["ai", "ai là", "top", "người", "nhân viên", "nhân sự", "người nào"])
            and any(k in q_low for k in ["tiền", "lương", "thu nhập", "salary"])
            and any(k in q_low for k in ["nhiều nhất", "cao nhất", "lớn nhất", "khủng nhất"])
        )
    ) and bool(m_target_yr) and not any(k in q_low for k in ["tăng trưởng", "tốc độ", "mỗi năm", "bổ nhiệm", "manager", "so sánh", "đối chiếu"])

    if is_year_top_earner:
        target_yr = m_target_yr.group(1)
        has_yr_filter = (target_yr in sql_low)
        has_amount_err = "s.amount" in sql_low or "amount" in sql_low
        has_dept_emp_err = "dept_employee" in sql_low
        has_current_filter = "9999-01-01" in sql_low and not has_yr_filter
        has_empty_df = (df is not None and len(df) == 0)

        if not has_yr_filter or has_amount_err or has_dept_emp_err or has_current_filter or has_empty_df:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng hỏi nhân viên kiếm nhiều tiền nhất trong năm {target_yr}, nhưng câu lệnh thiếu điều kiện lọc năm {target_yr}, dùng sai cột (s.amount) hoặc sai bảng (dept_employee)."
                if not is_en else
                f"User asked for top earner in {target_yr}, but SQL lacks year {target_yr} filter, uses invalid column (s.amount), or invalid table (dept_employee)."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC lọc đúng năm {target_yr}: WHERE YEAR(s.from_date) = {target_yr}. Bảng salaries dùng cột 'salary' (KHÔNG DÙNG s.amount) và bảng phân công là 'dept_emp' (KHÔNG PHẢI dept_employee)!"
                if not is_en else
                f"MUST filter year {target_yr}: WHERE YEAR(s.from_date) = {target_yr}. Use column 'salary' (not s.amount) and table 'dept_emp' (not dept_employee)!"
            )

    # Kiểm tra 2.6.13: Người dùng hỏi mức chênh lệch lương giữa người cao nhất và thấp nhất theo chức danh hoặc phòng ban
    is_salary_spread_eval = is_employees_db and (
        any(k in q_low for k in ["chênh lệch", "khoảng cách", "spread", "gap", "phân hóa", "difference", "disparity"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "income"])
        and (
            any(k in q_low for k in ["chức danh", "title", "vị trí"])
            or any(k in q_low for k in ["phòng ban", "phòng", "department", "các phòng", "đơn vị"])
            or any(k in q_low for k in ["nhóm", "các nhóm", "nhóm cao nhất", "nhóm thấp nhất", "giữa nhóm", "nhóm lương", "tier", "phân khúc"])
            or ("cao nhất" in q_low and "thấp nhất" in q_low)
        )
        and not any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "gender", "kỳ cựu", "mới vào", "chuẩn", "stddev", "standard deviation", "std(", "ép lương", "áp lương", "nén lương", "compression", "wage compression", "pay compression"])
    )
    if is_salary_spread_eval:
        is_title_eval = any(k in q_low for k in ["chức danh", "title", "vị trí"])
        has_spread = any(k in sql_low for k in ["salaryspread", "salary_spread", "max(s.salary) - min(s.salary)", "max(salary) - min(salary)"]) or (df is not None and any(any(k in str(c).lower() for k in ["salaryspread", "salary_spread", "spread"]) for c in df.columns))
        has_only_avg = ("avg(" in sql_low or (df is not None and any("avg" in str(c).lower() for c in df.columns))) and not has_spread
        has_wrong_table = (is_title_eval and ("dept_emp" in sql_low or "departments" in sql_low) and "titles" not in sql_low)

        if not has_spread or has_only_avg or has_wrong_table:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng hỏi mức chênh lệch giữa người nhận lương cao nhất và người nhận lương thấp nhất theo {'chức danh' if is_title_eval else 'phòng ban'}, nhưng câu lệnh lại tính lương trung bình AVG(salary) hoặc thiếu trường chênh lệch SalarySpread (MAX - MIN)."
                if not is_en else
                f"User asked for salary spread (Max - Min) by {'title' if is_title_eval else 'department'}, but query computed average salary or lacked SalarySpread."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC tính MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary, (MAX(s.salary) - MIN(s.salary)) AS SalarySpread trên bảng {'titles t' if is_title_eval else 'departments d'}. TUYỆT ĐỐI KHÔNG tính lương trung bình AVG(salary)!"
                if not is_en else
                f"MUST compute MAX(s.salary) AS MaxSalary, MIN(s.salary) AS MinSalary, and SalarySpread = MAX - MIN on {'titles t' if is_title_eval else 'departments d'}. Do NOT compute AVG(salary)!"
            )

    # Kiểm tra 2.6.13b: Người dùng hỏi Tỷ lệ ép lương / Nén lương (Wage / Salary Compression)
    is_salary_comp_eval = is_employees_db and (
        any(k in q_low for k in ["ép lương", "áp lương", "nén lương", "compression", "wage compression", "salary compression", "pay compression"])
        or (any(k in q_low for k in ["tỷ lệ ép", "tỉ lệ ép", "tỷ lệ nén", "tỉ lệ nén"]))
    )
    if is_salary_comp_eval:
        has_comp_calc = any(k in sql_low for k in ["wagecompressionpct", "wage_compression", "wagecompression", "compression", "payratio", "min(s.salary) * 100.0 / avg(s.salary)", "min(s.salary) / avg(s.salary)"]) or (df is not None and any(any(k in str(c).lower() for k in ["wagecompression", "compressionpct", "compression", "nén", "ép"]) for c in df.columns))
        
        if not has_comp_calc:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi về tỷ lệ ép lương / nén lương (Wage Compression), nhưng câu truy vấn thiếu chỉ số tính toán tỷ lệ ép lương WageCompressionPct (MIN * 100.0 / AVG) hoặc các trường phân tích thu nhập trần - sàn."
                if not is_en else
                "User asked for wage/salary compression analysis, but query lacked WageCompressionPct calculation or ceiling-floor salary metrics."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính toán WageCompressionPct = ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2), MaxSalary, MinSalary và SalarySpread = (MAX(s.salary) - MIN(s.salary)) theo từng phòng ban!"
                if not is_en else
                "MUST compute WageCompressionPct = ROUND(MIN(s.salary) * 100.0 / AVG(s.salary), 2), MaxSalary, MinSalary, and SalarySpread = MAX - MIN grouped by department!"
            )

    # Kiểm tra 2.6.14: Người dùng hỏi phân loại toàn bộ nhân sự thành 3 nhóm lương (Dưới 50k, 50k-80k, Trên 80k)
    is_tier_eval = is_employees_db and (
        (
            any(k in q_low for k in ["nhóm lương", "bậc lương", "khoảng lương", "3 nhóm lương", "thu nhập thấp", "thu nhập trung bình", "thu nhập cao"])
            or (
                any(k in q_low for k in ["phân loại", "chia thành", "tier", "bracket"])
                and any(k in q_low for k in ["lương", "thu nhập", "salary"])
                and any(k in q_low for k in ["nhân sự", "nhân viên", "toàn bộ", "hiện tại", "tỷ lệ", "%", "số lượng", "mỗi nhóm"])
            )
            or (
                "nhóm" in q_low and any(k in q_low for k in ["mỗi nhóm", "từng nhóm"])
                and any(k in q_low for k in ["lương", "thu nhập", "salary"])
                and any(k in q_low for k in ["tỷ lệ", "%", "cơ cấu"])
            )
        )
        and not any(k in q_low for k in ["kỳ cựu", "mới vào", "so sánh", "đối chiếu", "thâm niên"])
    )
    if is_tier_eval:
        has_case_tier = "case" in sql_low and ("50000" in sql_low or "80000" in sql_low)
        has_percentage = "percentage" in sql_low or "%" in sql_low or (df is not None and any("percentage" in str(c).lower() for c in df.columns))
        has_individual = "yearsofservice" in sql_low or "hire_date" in sql_low or (df is not None and len(df) > 10)

        if not has_case_tier or not has_percentage or has_individual:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu phân loại toàn bộ nhân sự thành 3 nhóm lương và tính tỷ lệ %, nhưng câu truy vấn lại xuất danh sách cá nhân hoặc thiếu mệnh đề CASE WHEN phân nhóm thu nhập."
                if not is_en else
                "User asked for 3-tier salary distribution with percentages, but query returned individual records or lacked CASE WHEN tier grouping."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng CASE WHEN s.salary chia 3 nhóm (<50k, 50k-80k, >80k), đếm COUNT(*) AS EmployeeCount và tính Percentage = ROUND(COUNT(*) * 100.0 / Total, 2) trên bảng salaries WHERE to_date = '9999-01-01'!"
                if not is_en else
                "MUST use CASE WHEN to segment salaries into 3 tiers (<50k, 50k-80k, >80k), compute EmployeeCount and Percentage where to_date = '9999-01-01'!"
            )

    # Kiểm tra 2.6.15: Người dùng hỏi mức phân tán lương (độ lệch chuẩn - STDDEV) hoặc tỷ lệ biến động lương theo phòng ban
    is_fluct_eval = is_employees_db and (
        any(k in q_low for k in ["biến động lương", "tỷ lệ biến động lương", "độ biến động lương", "dao động lương", "độ lệch chuẩn", "stddev", "độ phân tán"])
        or (
            any(k in q_low for k in ["biến động", "fluctuation", "dao động", "phân tán", "độ lệch chuẩn", "stddev"])
            and any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department"])
            and any(k in q_low for k in ["lương", "salary", "thu nhập"])
        )
    )
    if is_fluct_eval:
        has_dept_manager = "dept_manager" in sql_low
        has_fluct = any(k in sql_low for k in ["fluctuationrate", "fluctuation", "stddev", "std("]) or (df is not None and any(any(k in str(c).lower() for k in ["fluctuation", "rate", "stddev"]) for c in df.columns))
        has_stddev_explicit = any(k in sql_low for k in ["stddev", "std("]) or (df is not None and any(any(k in str(c).lower() for k in ["salarystddev", "salary_std_dev", "stddev"]) for c in df.columns))
        has_dept = "dept_name" in sql_low or (df is not None and any("dept" in str(c).lower() for c in df.columns))
        is_stddev_user_q = any(k in q_low for k in ["độ lệch chuẩn", "stddev", "phân tán", "độ phân tán", "standard deviation"])

        if has_dept_manager or not has_fluct or not has_dept or (is_stddev_user_q and not has_stddev_explicit):
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu xác định phòng ban có mức lương phân tán (độ lệch chuẩn - STDDEV) lớn nhất hiện nay, nhưng câu truy vấn thiếu tính toán độ lệch chuẩn STDDEV(s.salary) AS SalaryStdDev hoặc nhầm sang chênh lệch SalarySpread (MAX - MIN)!"
                if not is_en else
                "User requested department with largest salary dispersion (standard deviation - STDDEV), but query lacked STDDEV(s.salary) AS SalaryStdDev or mistakenly used SalarySpread (MAX - MIN)!"
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính CurrentAvgSalary = ROUND(AVG(s.salary), 2), SalaryStdDev = ROUND(STDDEV(s.salary), 2), FluctuationRate = ROUND(STDDEV(s.salary) * 100.0 / AVG(s.salary), 2) gom theo d.dept_name và ORDER BY SalaryStdDev DESC. TUYỆT ĐỐI KHÔNG dùng MAX - MIN hay dept_manager!"
                if not is_en else
                "MUST compute CurrentAvgSalary = AVG(salary), SalaryStdDev = STDDEV(salary), FluctuationRate = STDDEV * 100.0 / AVG grouped by d.dept_name ORDER BY SalaryStdDev DESC. Do NOT use MAX - MIN or dept_manager!"
            )

    # Kiểm tra 2.6.16: Người dùng hỏi Tổng quỹ lương theo phòng ban kèm số lượng nhân sự
    is_dept_scope = any(k in q_low for k in ["phòng ban", "các phòng", "từng phòng", "department", "dept"]) and not any(k in q_low for k in ["toàn công ty", "toan cong ty", "toàn thể"])
    is_top_dept_payroll_eval = is_employees_db and (
        is_dept_scope and any(k in q_low for k in ["quỹ lương", "tổng quỹ lương", "tổng chi trả lương", "chi trả quỹ lương", "chi phí lương", "tổng lương", "tổng chi lương", "tổng tiền lương"])
    )
    if is_top_dept_payroll_eval:
        has_sum_salary = "sum(s.salary)" in sql_low or "sum(salary)" in sql_low or "totalpayroll" in sql_low or (df is not None and any("payroll" in str(c).lower() or "sum" in str(c).lower() for c in df.columns))
        has_headcount = "count(" in sql_low or "headcount" in sql_low or (df is not None and any("headcount" in str(c).lower() for c in df.columns))
        req_top_num = re.search(r"(?:top\s*|danh\s+sách\s*)(\d+)", q_low)
        has_limit = ("limit" in sql_low) if req_top_num else True

        if not has_sum_salary or not has_headcount or not has_limit:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi tổng quỹ lương chi trả theo phòng ban kèm số lượng nhân sự, nhưng câu lệnh lại thiếu SUM(s.salary) AS TotalPayroll hoặc thiếu COUNT(DISTINCT de.emp_no) AS Headcount."
                if not is_en else
                "User asked for department total payroll and headcount, but query lacked SUM(s.salary) AS TotalPayroll or COUNT(DISTINCT de.emp_no) AS Headcount."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính SUM(s.salary) AS TotalPayroll, COUNT(DISTINCT de.emp_no) AS Headcount, ROUND(AVG(s.salary), 2) AS AvgSalary, gom theo d.dept_name, ORDER BY TotalPayroll DESC!"
                if not is_en else
                "MUST compute SUM(s.salary) AS TotalPayroll, COUNT(DISTINCT de.emp_no) AS Headcount, AVG(salary) AS AvgSalary, ORDER BY TotalPayroll DESC!"
            )

    # Kiểm tra 2.6.17: Người dùng hỏi có bao nhiêu nhân viên từng thay đổi phòng ban ít nhất 1 lần
    is_dept_transfer_count_eval = is_employees_db and (
        (
            any(k in q_low for k in ["thay đổi phòng ban", "thay đổi phòng", "đổi phòng ban", "đổi phòng", "chuyển phòng ban", "chuyển phòng", "luân chuyển phòng ban", "luân chuyển phòng", "luân chuyển bộ phận"])
            or (any(k in q_low for k in ["thay đổi", "đổi", "chuyển", "luân chuyển"]) and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"]))
        )
        and any(k in q_low for k in ["bao nhiêu", "số lượng", "tổng số", "tỷ lệ", "tỉ lệ", "đếm", "count", "how many", "mấy"])
        and not any(k in q_low for k in ["danh sách", "liệt kê", "những ai", "top", "ai là", "chuyển đến", "chuyển tới", "chuyển đi", "nào có"])
    )
    if is_dept_transfer_count_eval:
        has_wrong_table = "dept_manager" in sql_low or "salaries" in sql_low
        has_having = "having" in sql_low and ("count(" in sql_low)
        is_single_row = (df is not None and len(df) <= 1)

        if has_wrong_table or not has_having or not is_single_row:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi CÓ BAO NHIÊU nhân viên từng thay đổi phòng ban ít nhất 1 lần, nhưng câu lệnh lại JOIN dept_manager / salaries hoặc xuất danh sách cá nhân nhiều dòng thay vì 1 dòng tổng hợp số lượng và tỷ lệ %."
                if not is_en else
                "User asked HOW MANY employees changed departments, but query joined dept_manager/salaries or returned multi-row employee list instead of single-row summary."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng cấu trúc: SELECT COUNT(*) AS EmployeesChangedDepartment, (SELECT COUNT(DISTINCT emp_no) FROM dept_emp) AS TotalEmployees, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(DISTINCT emp_no) FROM dept_emp), 2) AS PercentageChangedDept FROM (SELECT emp_no FROM dept_emp GROUP BY emp_no HAVING COUNT(DISTINCT dept_no) > 1) t. TUYỆT ĐỐI KHÔNG JOIN dept_manager hay salaries!"
                if not is_en else
                "MUST use subquery with HAVING COUNT(DISTINCT dept_no) > 1 and COUNT(*) outer. Do NOT join dept_manager or salaries!"
            )

    # Kiểm tra 2.6.17b: Người dùng hỏi phòng ban có nhiều nhân viên chuyển đến / chuyển đi nhất
    is_dept_transfer_breakdown_eval = is_employees_db and (
        any(k in q_low for k in ["chuyển đến", "chuyển tới", "chuyển sang", "chuyển đi", "rời khỏi", "luân chuyển đến", "luân chuyển đi"])
        and any(k in q_low for k in ["phòng ban", "phòng", "bộ phận", "department"])
    )
    if is_dept_transfer_breakdown_eval:
        has_cte = "employeedeptrank" in sql_low or "rn > 1" in sql_low or "rn = 1" in sql_low or "row_number" in sql_low
        has_dept_col = any(any(k in c for k in ["department", "dept_name", "dept_no"]) for c in cols_low)
        has_count_col = any(any(k in c for k in ["transferredincount", "transferredoutcount", "transferredcount", "count"]) for c in cols_low)

        if not has_cte or not has_dept_col or not has_count_col or df is None or df.empty:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi PHÒNG BAN CÓ NHIỀU NHÂN VIÊN CHUYỂN ĐẾN / CHUYỂN ĐI NHẤT, nhưng câu lệnh thiếu CTE xếp hạng lịch sử chuyển phòng (ROW_NUMBER) hoặc không trả về số lượng chuyển phòng theo phòng ban."
                if not is_en else
                "User asked for department with most transfers in/out, but query lacked CTE ROW_NUMBER() or failed to aggregate transfer count by department."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng CTE EmployeeDeptRank với ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn trên dept_emp, JOIN departments d ON edr.dept_no = d.dept_no, lọc rn > 1 (chuyển đến) hoặc rn = 1 kèm MultiDept (chuyển đi), GROUP BY d.dept_no, d.dept_name, ORDER BY TransferredInCount/TransferredOutCount DESC!"
                if not is_en else
                "MUST use CTE with ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date ASC) AS rn on dept_emp, filter rn > 1 (transfers in) or rn = 1 with multi-dept (transfers out), and GROUP BY department!"
            )

    # Kiểm tra 2.6.18: Người dùng hỏi tốc độ tăng trưởng quy mô nhân sự các phòng ban trong N năm đầu hoạt động
    is_dept_headcount_growth_eval = is_employees_db and (
        any(k in q_low for k in ["tăng trưởng", "phát triển", "mở rộng quy mô"])
        and any(k in q_low for k in ["quy mô", "nhân sự", "nhân viên", "headcount", "số lượng"])
        and any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "từng phòng", "department"])
        and any(k in q_low for k in ["năm đầu", "năm đầu hoạt động", "giai đoạn đầu", "thời kỳ đầu", "mới thành lập", "khởi đầu", "3 năm", "5 năm", "2 năm"])
        and not any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if is_dept_headcount_growth_eval:
        has_wrong_individual_cols = has_employee_col or any(k in cols_low for k in ["fullname", "first_name", "last_name", "emp_no"])
        has_wrong_tables = "dept_manager" in sql_low or "salaries" in sql_low
        has_growth_calc = any(k in cols_low for k in ["headcountgrowthratepct", "growth", "rate"]) or any(k in sql_low for k in ["headcountgrowthratepct", "netheadcountgrowth"])
        has_tenure_error = any(k in cols_low for k in ["yearsofservice", "tenure"])

        if has_wrong_individual_cols or has_wrong_tables or not has_growth_calc or has_tenure_error:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi TỐC ĐỘ TĂNG TRƯỞNG QUY MÔ NHÂN SỰ theo phòng ban trong các năm đầu hoạt động, nhưng câu lệnh lại trả về từng cá nhân nhân sự, tính thâm niên gắn bó (hoặc lỗi 8014 năm), hoặc thiếu tính toán tỷ lệ tăng trưởng phần trăm giữa Năm 1 và Năm 3."
                if not is_en else
                "User asked for DEPARTMENT HEADCOUNT GROWTH RATE in early years, but query returned individual employees, computed tenure (or 8014 year error), or lacked percentage growth between Year 1 and Year 3."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC GROUP BY d.dept_name, đếm Headcount Năm 1 (1985) và Năm 3 (1987), tính NetHeadcountGrowth và HeadcountGrowthRatePct = ((Year3 - Year1) / Year1) * 100. TUYỆT ĐỐI KHÔNG TRẢ VỀ TỪNG NHÂN VIÊN VÀ KHÔNG DÙNG SALARIES/DATEDIFF('9999-01-01')!"
                if not is_en else
                "MUST compute InitialHeadcount (1985), Year3Headcount (1987), NetHeadcountGrowth, and HeadcountGrowthRatePct by department. DO NOT return individual employees or compute tenure with 9999-01-01!"
            )

    # Kiểm tra 2.6.19: Người dùng hỏi nhân viên làm việc tại ít nhất 2 phòng ban nhưng lương hiện tại thấp hơn / cao hơn lương TB phòng ban đầu tiên
    is_multi_dept_sal_first_eval = is_employees_db and (
        any(k in q_low for k in ["nhiều phòng", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "2 phòng ban", "chuyển phòng", "luân chuyển"])
        and any(k in q_low for k in ["phòng ban đầu tiên", "phòng đầu tiên", "đầu tiên họ từng", "phòng ban khởi điểm", "first department", "first dept"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập"])
    )
    if is_multi_dept_sal_first_eval:
        has_sal_col = any(any(k in c for k in ["currentsalary", "firstdeptavgsalary", "salarydeficit", "salarysurplus", "salarybelowavg", "salary", "lương"]) for c in cols_low)
        has_first_dept_col = any(any(k in c for k in ["firstdepartment", "first_department", "first_dept"]) for c in cols_low)
        has_sal_filter_sql = ("< da." in sql_low or "> da." in sql_low or "salary <" in sql_low or "salary >" in sql_low or "salarydeficit" in sql_low or "salarysurplus" in sql_low)
        is_only_dept_count = any("departmentcount" in c for c in cols_low) and not has_sal_col

        if is_only_dept_count or not has_sal_col or not has_sal_filter_sql:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu liệt kê nhân viên từng làm việc tại ít nhất 2 phòng ban nhưng mức lương hiện tại thấp hơn lương trung bình của phòng ban đầu tiên họ từng gia nhập, nhưng câu truy vấn đã bỏ qua hoàn toàn điều kiện so sánh lương hoặc chỉ trả về số lượng phòng ban mà thiếu các cột lương đối soát."
                if not is_en else
                "User asked for employees in >= 2 departments whose current salary is below their first department's average, but query ignored salary criteria or omitted salary columns."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tuân thủ 3 QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ: Dùng CTE 3 bước (FirstDept xác định phòng ban đầu tiên qua ROW_NUMBER(), DeptAvg tính AVG(salary) theo phòng ban, MultiDept lọc COUNT(DISTINCT dept_no) >= 2) và mệnh đề WHERE s_curr.salary < da.AvgSalary! BẮT BUỘC xuất các cột: emp_no, FullName, CurrentDepartment, CurrentSalary, FirstDepartment, FirstDeptAvgSalary, SalaryDeficit, DepartmentCount!"
                if not is_en else
                "MUST follow 3 Business Query Decomposition Rules: Use 3-step CTE (FirstDept via ROW_NUMBER(), DeptAvg via AVG(salary), MultiDept via COUNT(DISTINCT dept_no) >= 2) and filter WHERE s_curr.salary < da.AvgSalary with SalaryDeficit column!"
            )

    # Kiểm tra 2.6.20: Người dùng hỏi top nhân viên được tăng lương nhiều lần nhất nhưng mức lương hiện tại vẫn dưới ngưỡng
    is_top_raises_low_sal_eval = is_employees_db and (
        any(k in q_low for k in ["tăng lương", "lần tăng", "được tăng"])
        and any(k in q_low for k in ["nhiều lần nhất", "nhiều nhất", "nhiều lần", "most raises"])
        and any(k in q_low for k in ["dưới", "thấp hơn", "chưa tới", "không quá", "<"])
        and any(k in q_low for k in ["lương", "salary", "mức lương", "$"])
    )
    return _sp_sp_sp_evaluate_execution_s2_b1_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

