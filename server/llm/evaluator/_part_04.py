from server.llm.evaluator._imports import *  # noqa: F401,F403

def _sp_sp_sp_evaluate_execution_s2_b1_s3(*, actionable_feedbacks=None, c=None, cols_low=None, criteria=None, df=None, fails=None, has_dept_col=None, has_having=None, has_sal_col=None, is_choco_db=None, is_crm_ticket_eval=None, is_employees_db=None, is_en=None, is_sales_and_crm_eval=None, is_top_raises_low_sal_eval=None, k=None, msg=None, q_low=None, sql_low=None, **_extra):
    if is_top_raises_low_sal_eval:
        has_raise_desc = any(k in sql_low for k in ["raisecount desc", "raise_count desc", "count(*) desc", "count(s.salary) desc", "count(s_hist.salary) desc"])
        has_sal_col = any(any(k in c for k in ["currentsalary", "current_salary", "salary", "lương"]) for c in cols_low)
        has_raise_col = any(any(k in c for k in ["raisecount", "raise_count", "số lần"]) for c in cols_low)
        has_hallucination = any(k in sql_low for k in ["email", "< n", "percent_rank"])

        # Check if all salaries in df are below threshold
        m_sal_ev = re.search(r"(?:dưới|thấp hơn|chưa tới|<)\s*\$?(\d+(?:[.,]\d+)*)\s*(?:k|nghìn|usd|\$)?", q_low)
        raw_s_str = m_sal_ev.group(1).replace(",", "").replace(".", "") if m_sal_ev else "60000"
        sal_cap_ev = int(raw_s_str) * 1000 if ("k" in q_low and int(raw_s_str) < 1000) else int(raw_s_str)

        sal_exceeded = False
        if df is not None and not df.empty and has_sal_col:
            sal_c_name = [c for c in df.columns if any(k in str(c).lower() for k in ["currentsalary", "current_salary", "salary"])][0]
            max_df_sal = float(pd.to_numeric(df[sal_c_name], errors="coerce").max() or 0)
            if max_df_sal >= sal_cap_ev:
                sal_exceeded = True

        if has_hallucination or not has_raise_desc or not has_sal_col or not has_raise_col or sal_exceeded:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng yêu cầu liệt kê top nhân viên được tăng lương nhiều lần nhất nhưng lương hiện tại dưới ${sal_cap_ev:,}, nhưng câu lệnh lại lọc sai điều kiện lương, bị lỗi ảo giác cột 'email'/'< N', hoặc không sắp xếp giảm dần theo số lần tăng lương."
                if not is_en else
                f"User requested top employees by raise count with current salary under ${sal_cap_ev:,}, but query failed salary cap, hallucinated 'email'/'< N', or did not sort by RaiseCount DESC."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC dùng CTE 2 bước (ActiveSalariesUnderCap lọc to_date = '9999-01-01' AND salary < {sal_cap_ev}, EmployeeRaiseCounts đếm COUNT(*) AS RaiseCount) và ORDER BY rc.RaiseCount DESC, a.CurrentSalary ASC! TUYỆT ĐỐI KHÔNG BỊA ĐẶT CỘT 'e.email' VÀ KHÔNG DÙNG PERCENT_RANK()!"
                if not is_en else
                f"MUST use 2-step CTE filtering salary < {sal_cap_ev} and ordering by RaiseCount DESC! Do NOT hallucinate 'email' or use PERCENT_RANK()!"
            )

    # Kiểm tra 2.6.21: Top nhân viên có tỷ lệ tăng lương ấn tượng nhất so sánh lương đầu tiên và hiện tại
    is_employee_growth_eval = is_employees_db and (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["tỷ lệ tăng lương", "tỉ lệ tăng lương", "tăng lương ấn tượng", "tốc độ tăng lương", "tăng trưởng lương", "mức tăng lương", "salary growth", "highest raise rate", "salary increase"])
        and (
            any(k in q_low for k in ["đầu tiên", "khởi điểm", "lúc vào", "khi vào", "gia nhập", "initial", "starting", "first salary"])
            or any(k in q_low for k in ["hiện tại", "bây giờ", "đến nay", "current", "latest"])
        )
    )
    if is_employee_growth_eval:
        has_emp_ident = any(any(k in c for k in ["emp_no", "fullname", "first_name", "last_name", "nhân viên"]) for c in cols_low)
        has_growth_metric = any(any(k in c for k in ["salarygrowthratepct", "growthratepct", "salary_growth", "growth_pct", "increase", "tỷ lệ"]) for c in cols_low)
        has_initial_metric = any(any(k in c for k in ["initialsalary", "initial_salary", "starting", "khởi điểm", "đầu tiên"]) for c in cols_low)
        is_only_dept_result = any("department" in c for c in cols_low) and len(cols_low) <= 3 and not has_emp_ident

        if is_only_dept_result or not has_emp_ident or not has_growth_metric or not has_initial_metric:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu liệt kê top nhân viên có tỷ lệ tăng lương ấn tượng nhất (so sánh lương đầu tiên khi vào công ty và lương hiện tại), nhưng câu lệnh chỉ trả về dữ liệu cấp phòng ban hoặc thiếu cột mức lương khởi điểm/tỷ lệ tăng trưởng của từng nhân viên!"
                if not is_en else
                "User requested top employees with highest salary growth rate comparing initial and current salary, but query returned department-level data or lacked initial salary and growth percentage columns!"
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tuân thủ 3 QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ: Dùng CTE 2 bước (ActiveEmployees lấy CurrentSalary to_date = '9999-01-01', InitialSalaries lấy InitialSalary từ MIN(from_date)), tính SalaryGrowthRatePct = ROUND((CurrentSalary - InitialSalary) * 100.0 / InitialSalary, 2) và xuất đầy đủ: emp_no, FullName, Department, CurrentTitle, InitialSalary, CurrentSalary, SalaryIncrease, SalaryGrowthRatePct!"
                if not is_en else
                "MUST follow 3 Business Query Decomposition Rules: Use 2-step CTE (ActiveEmployees for CurrentSalary, InitialSalaries for InitialSalary via MIN(from_date)), compute SalaryGrowthRatePct and project emp_no, FullName, Department, CurrentTitle, InitialSalary, CurrentSalary, SalaryIncrease, SalaryGrowthRatePct!"
            )

    # Kiểm tra 2.6.22: Nhân viên hiện đang nhận lương cao hơn mức lương trung bình của toàn bộ nhân viên có cùng chức danh (Title)
    is_employee_title_avg_eval = is_employees_db and (
        any(k in q_low for k in ["nhân viên", "nhân sự", "người", "ai", "employee"])
        and any(k in q_low for k in ["chức danh", "title", "vị trí", "cùng chức danh", "same title"])
        and any(k in q_low for k in ["cao hơn", "vượt", "higher than", "above average", "lớn hơn"])
        and any(k in q_low for k in ["trung bình", "avg", "average"])
    )
    if is_employee_title_avg_eval:
        has_emp_ident = any(any(k in c for k in ["emp_no", "fullname", "first_name", "last_name", "nhân viên"]) for c in cols_low)
        has_title_col = any(any(k in c for k in ["title", "chức danh", "currenttitle"]) for c in cols_low)
        has_title_avg_col = any(any(k in c for k in ["titleavg", "title_avg", "avg_salary", "trung bình", "titleavgsalary"]) for c in cols_low)
        has_surplus_col = any(any(k in c for k in ["surplus", "chênh lệch", "vượt", "salarysurplus", "salary_surplus", "diff"]) for c in cols_low)

        has_title_join_or_cte = "title" in sql_low and ("avg" in sql_low or "group by" in sql_low)
        has_comparison = ">" in sql_low or "surplus" in sql_low

        if not has_emp_ident or not has_title_col or not (has_title_avg_col or has_surplus_col) or not has_title_join_or_cte or not has_comparison:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu liệt kê nhân viên nhận lương cao hơn mức lương trung bình của người cùng chức danh (Title), nhưng câu lệnh thiếu cột chức danh (Title), thiếu cột lương trung bình chức danh (TitleAvgSalary), hoặc không thực hiện so sánh lương hiện tại > lương trung bình chức danh!"
                if not is_en else
                "User requested employees earning above their title's average salary, but query dropped Title, TitleAvgSalary, or failed to compare CurrentSalary > TitleAvgSalary!"
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tuân thủ 3 QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ: Dùng CTE 2 bước (TitleAvg tính AVG(salary) theo title có to_date = '9999-01-01', sau đó JOIN nhân viên hiện tại có cùng title với điều kiện WHERE s.salary > ta.TitleAvgSalary), xuất đầy đủ các cột: emp_no, FullName, Department, Title, CurrentSalary, TitleAvgSalary, SalarySurplus và ORDER BY SalarySurplus DESC, s.salary DESC LIMIT 10!"
                if not is_en else
                "MUST follow 3 Business Query Decomposition Rules: Use 2-step CTE (TitleAvg computing AVG(salary) per title for to_date = '9999-01-01', then JOIN active employees on title with WHERE s.salary > ta.TitleAvgSalary), projecting emp_no, FullName, Department, Title, CurrentSalary, TitleAvgSalary, SalarySurplus, ordered by SalarySurplus DESC, s.salary DESC LIMIT 10!"
            )

    # Kiểm tra 2.6.23: Nhân viên từng bị giảm lương trong lịch sử làm việc tại công ty
    is_salary_reduction_eval = is_employees_db and (
        (
            any(k in q_low for k in ["giảm lương", "hạ lương", "bị giảm lương", "bị hạ lương", "tụt lương", "bị trừ lương", "salary reduction", "salary decrease", "pay cut"])
            or (any(k in q_low for k in ["lương", "salary"]) and any(k in q_low for k in ["bị giảm", "bị hạ", "tụt", "thấp hơn lần trước", "thấp hơn kỳ trước"]))
        )
        and any(k in q_low for k in ["nhân viên", "nhân sự", "ai", "người", "employee", "danh sách"])
        and not any(k in q_low for k in ["phòng ban", "các phòng", "department", "nhân sự lại sụt giảm", "nhân sự sụt giảm", "số lượng nhân sự", "quy mô nhân sự"])
    )
    if is_salary_reduction_eval:
        has_emp_ident = any(any(k in c for k in ["emp_no", "fullname", "first_name", "last_name", "nhân viên"]) for c in cols_low)
        has_reduction_col = any(any(k in c for k in ["salaryreduction", "reduction", "mức giảm", "giam_luong", "giảm", "reductionpct", "prevsalary", "newsalary"]) for c in cols_low)
        has_dept_col = any(any(k in c for k in ["department", "dept_name", "phòng ban"]) for c in cols_low)
        has_hallucinated_table = any(k in sql_low for k in ["dept_reductions", "reductions", "salary_reductions", "employee_reductions"]) and not ("with salaryreductions as" in sql_low or "salarystep" in sql_low)

        if not has_emp_ident or not has_reduction_col or not has_dept_col or has_hallucinated_table:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi danh sách nhân viên từng bị giảm lương trong lịch sử kèm phòng ban và mức giảm, nhưng câu lệnh lại bịa đặt bảng không tồn tại (như dept_reductions), thiếu thông tin nhân sự, thiếu phòng ban hoặc thiếu mức giảm lương."
                if not is_en else
                "User asked for employees who experienced salary reduction in history with department and reduction amount, but query hallucinated non-existent tables or missed required fields."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tuân thủ 3 QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ: Dùng CTE với hàm cửa sổ LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary, lọc WHERE PrevSalary IS NOT NULL AND s.salary < PrevSalary, và JOIN với dept_emp qua sr.from_date BETWEEN de.from_date AND de.to_date để lấy phòng ban! TUYỆT ĐỐI KHÔNG BỊA ĐẶT BẢNG 'dept_reductions'!"
                if not is_en else
                "MUST use CTE with LAG(s.salary) OVER (PARTITION BY s.emp_no ORDER BY s.from_date ASC) AS PrevSalary, filter NewSalary < PrevSalary, join dept_emp on sr.from_date BETWEEN de.from_date AND de.to_date! DO NOT hallucinate 'dept_reductions'!"
            )

    # Kiểm tra 2.7: Người dùng hỏi so sánh mức lương giữa 2 phòng ban cụ thể (VD: Sales vs Marketing, Sales vs Development)
    known_depts_map = {
        "sales": "sales", "development": "development", "research": "research", "marketing": "marketing",
        "finance": "finance", "production": "production", "customer service": "customer service",
        "quality management": "quality management", "human resources": "human resources",
        "kinh doanh": "sales", "bán hàng": "sales", "tiếp thị": "marketing", "phát triển": "development",
        "kỹ thuật": "development", "nghiên cứu": "research", "tài chính": "finance", "sản xuất": "production",
        "chăm sóc khách hàng": "customer service", "cskh": "customer service",
        "quản lý chất lượng": "quality management", "qlcl": "quality management",
        "nhân sự": "human resources", "hr": "human resources",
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

    if is_employees_db and len(depts_in_q) == 2 and any(k in q_low for k in ["lương", "thu nhập", "salary"]) and any(k in q_low for k in ["so sánh", "đối chiếu", "chênh lệch", "vs", "compare"]):
        d1_sub, d2_sub = depts_in_q[0], depts_in_q[1]
        has_both_depts = (d1_sub in sql_low) and (d2_sub in sql_low)
        has_avg_in_sql = "avg(" in sql_low or "avgsalary" in sql_low
        is_all_depts_query = "salaryspread" in sql_low or (df is not None and len(df) > 4)

        if not has_both_depts or not has_avg_in_sql or is_all_depts_query:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng hỏi so sánh mức lương trung bình giữa 2 phòng ban cụ thể ({d1_sub} và {d2_sub}), nhưng câu lệnh lại lấy toàn bộ các phòng ban hoặc dùng khoảng chênh lệch Min-Max."
                if not is_en else
                f"User asked to compare average salary between 2 specific departments ({d1_sub} vs {d2_sub}), but query returned all departments or min-max spread."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC chỉ lọc đúng 2 phòng ban WHERE d.dept_name IN ('{d1_sub.title()}', '{d2_sub.title()}') và tính lương trung bình AVG(s.salary)!"
                if not is_en else
                f"MUST filter only the 2 departments WHERE d.dept_name IN ('{d1_sub.title()}', '{d2_sub.title()}') and compute AVG(s.salary)!"
            )

    # Kiểm tra 2.8: Người dùng hỏi tỷ trọng chi phí lương / ngân sách của một phòng ban cụ thể trong tổng chi phí toàn công ty
    known_depts_share = ["sales", "development", "research", "marketing", "finance", "production", "customer service", "quality management", "human resources", "sản xuất", "kinh doanh", "tiếp thị", "phát triển", "nghiên cứu", "tài chính", "nhân sự"]
    is_dept_share_eval = is_employees_db and (
        any(k in q_low for k in ["chiếm bao nhiêu", "chiếm tỉ lệ", "chiếm tỷ lệ", "chiếm phần trăm", "tỷ trọng", "tỉ trọng", "phần trăm trong tổng", "tỷ lệ trong tổng", "đóng góp bao nhiêu"])
        and any(k in q_low for k in ["tổng chi phí", "tổng quỹ lương", "tổng lương", "toàn công ty", "trong tổng"])
        and any(k in q_low for k in known_depts_share)
    )
    if is_dept_share_eval:
        target_depts = [d for d in known_depts_share if d in q_low]
        target_d = target_depts[0] if target_depts else "production"
        has_dept_in_sql = (target_d in sql_low) or (df is not None and any(target_d in str(v).lower() for col in df.columns for v in df[col]))
        has_pct_calc = any(k in sql_low for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ"]) or (df is not None and any(any(k in str(c).lower() for k in ["percentage", "percent", "pct", "tỷ lệ", "tỉ lệ"]) for c in df.columns))
        is_only_total_query = (df is not None and len(df) == 1 and len(df.columns) == 1 and "totalsalaries" in sql_low)

        if not has_dept_in_sql or not has_pct_calc or is_only_total_query:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng hỏi tổng chi phí lương và tỷ lệ phần trăm phòng ban {target_d.title()} chiếm trong tổng chi phí, nhưng câu lệnh lại chỉ tính tổng lương hoặc thiếu phòng ban {target_d.title()} và tỷ lệ phần trăm!"
                if not is_en else
                f"User asked for total company payroll and {target_d.title()} percentage share, but query only calculated total salary or lacked {target_d.title()} and percentage!"
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC tính tổng chi phí lương công ty, chi phí lương phòng {target_d.title()} và tỷ lệ phần trăm: ROUND(DeptSalary * 100.0 / TotalCompanySalary, 2) AS Percentage!"
                if not is_en else
                f"MUST compute total company payroll, {target_d.title()} payroll, and percentage share: ROUND(DeptSalary * 100.0 / TotalCompanySalary, 2) AS Percentage!"
            )

    # Kiểm tra 2.85: Xếp hạng sản phẩm theo doanh số trong từng quý và xác định tăng/giảm hạng mạnh nhất
    is_product_quarterly_ranking_eval = (
        any(k in q_low for k in ["sản phẩm", "product", "mặt hàng"])
        and any(k in q_low for k in ["quý", "quarter"])
        and any(k in q_low for k in ["xếp hạng", "thứ hạng", "hạng", "rank", "tăng hạng", "giảm hạng", "top 5", "top 10"])
    )
    if is_product_quarterly_ranking_eval:
        has_product_col = any(any(k in c for k in ["product", "sản phẩm", "pid"]) for c in cols_low)
        has_rank_col = any(any(k in c for k in ["rank", "hạng", "thứ hạng", "q1_rank", "rankchange", "delta"]) for c in cols_low)
        is_only_quarter_result = (
            (len(cols_low) <= 3 and any("quarter" in c or "quý" in c for c in cols_low) and not has_product_col)
            or (df is not None and len(df) == 4 and not has_product_col)
        )

        if is_only_quarter_result or not has_product_col or not has_rank_col:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu xếp hạng từng sản phẩm theo doanh số qua các quý và so sánh thứ hạng tăng/giảm, nhưng kết quả chỉ trả về tổng doanh số của 4 quý toàn công ty mà thiếu danh sách sản phẩm và thứ hạng chi tiết."
                if not is_en else
                "User asked to rank products across quarters and compare rank changes, but result only returned 4 quarterly company sales rows without product breakdowns."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tuân thủ 3 QUY TẮC PHÂN RÃ TRUY VẤN NGHIỆP VỤ: Dùng CTE (QuarterlyProductSales gom theo pr.Product và Quarter, QuarterlyRanks dùng DENSE_RANK() OVER (PARTITION BY Quarter ORDER BY TotalSales DESC), PivotRanks pivot Q1_Rank..Q4_Rank với CAST(Q1_Rank AS SIGNED) - CAST(Q4_Rank AS SIGNED))! BẮT BUỘC xuất các cột: Product, Q1_Rank, Q2_Rank, Q3_Rank, Q4_Rank, RankChange, PerformanceStatus, TotalAnnualSales!"
                if not is_en else
                "MUST follow 3 Business Query Decomposition Rules: Use CTEs to compute quarterly product sales, DENSE_RANK per quarter, and pivot Q1_Rank..Q4_Rank with signed subtraction!"
            )

    # Kiểm tra 2.86: Người dùng hỏi SO SÁNH doanh số và số lượng hộp bán ra GIỮA CÁC Team kinh doanh (không phải riêng 1 team cụ thể)
    is_team_sales_boxes_eval = is_choco_db and (
        any(k in q_low for k in ["team", "đội ngũ", "nhóm bán hàng", "nhóm kinh doanh"])
        and any(k in q_low for k in ["doanh số", "doanh thu", "sales", "tiền"])
        and any(k in q_low for k in ["hộp", "thùng", "boxes"])
        and any(k in q_low for k in ["so sánh", "giữa các team", "từng team", "các team", "mỗi team", "các đội", "từng đội", "across teams", "compare teams"])
        and not any(k in q_low for k in [
            "riêng team", "riêng đội", "team delish", "team yummies", "team jucies", "delish", "yummies", "jucies", "tempo",
            "sản phẩm", "product", "category", "danh mục", "bars", "bites",
            "canada", "india", "usa", "uk", "new zealand", "australia", "thị trường", "quốc gia",
            "nhân viên", "nhân sự", "salesperson", "của riêng", "riêng", "tại", "đối với", "thuộc",
            "quý", "quarter", "tháng", "month", "tăng trưởng", "tốc độ", "growth", "qoq", "tỷ lệ tăng", "tỉ lệ tăng", "theo thời gian", "xu hướng"
        ])
    )
    if is_team_sales_boxes_eval:
        has_team_col = any(any(k in c for k in ["team", "đội", "đội ngũ"]) for c in cols_low) or "pe.team" in sql_low
        has_sales_col = any(any(k in c for k in ["sales", "amount", "doanh thu", "doanh số", "revenue"]) for c in cols_low) or "sum(s.amount)" in sql_low
        has_boxes_col = any(any(k in c for k in ["boxes", "hộp", "thùng", "boxessold"]) for c in cols_low) or "sum(s.boxes)" in sql_low
        is_product_grouped = "pr.product" in sql_low or "group by pr.product" in sql_low or (any("product" in c for c in cols_low) and not has_team_col)

        if not has_team_col or is_product_grouped or not has_sales_col or not has_boxes_col:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu so sánh cả Tổng doanh số VÀ Số lượng hộp bán ra giữa các Team kinh doanh, nhưng kết quả bị nhóm theo Sản phẩm (Product) hoặc thiếu trường Team, thiếu chỉ số doanh số hoặc chỉ số hộp."
                if not is_en else
                "User requested comparison of both Total Sales and Boxes Sold across sales teams, but result was aggregated by Product or lacked Team field or missing required metrics."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC: JOIN sales s với people pe ON s.SPID = pe.SPID, lọc pe.Team != '' AND pe.Team IS NOT NULL, GROUP BY pe.Team! Mệnh đề SELECT BẮT BUỘC có cả SUM(s.Amount) AS TotalSales VÀ SUM(s.Boxes) AS TotalBoxesSold! TUYỆT ĐỐI CẤM NHÓM THEO pr.Product!"
                if not is_en else
                "MUST JOIN sales s with people pe ON s.SPID = pe.SPID, filter pe.Team != '' AND pe.Team IS NOT NULL, GROUP BY pe.Team! SELECT MUST include both SUM(s.Amount) AS TotalSales AND SUM(s.Boxes) AS TotalBoxesSold! DO NOT GROUP BY pr.Product!"
            )

    # Kiểm tra 2.9: Người dùng hỏi danh sách phòng ban có mức lương trung bình trên/dưới một ngưỡng (VD: trên $70,000)
    is_dept_avg_thresh_eval = is_employees_db and (
        any(k in q_low for k in ["phòng ban", "phòng", "các phòng", "department"])
        and any(k in q_low for k in ["lương trung bình", "mức lương trung bình", "lương tb", "avg salary", "average salary"])
        and any(k in q_low for k in ["trên", "dưới", "vượt", "hơn", "cao hơn", "thấp hơn", "lớn hơn", "nhỏ hơn", ">", "<", "above", "below", "over"])
        and not any(k in q_low for k in [
            "so sánh", "đối chiếu", "vs", "giữa", "chiếm bao nhiêu", "tỷ trọng", "phần trăm trong tổng",
            "nhân viên", "nhân sự", "người", "employee", "phòng ban đầu tiên", "first department", "ít nhất 2", "nhiều phòng ban"
        ])
    )
    if is_dept_avg_thresh_eval:
        thresh_val = 70000
        thresh_match = re.search(r'[\$]?\s*(\d{1,3}(?:[,\.]\d{3})*|\d+)(?:\s*(?:k|nghìn|ngàn|usd|\$))?', q_low)
        if thresh_match:
            raw_t = thresh_match.group(1).replace(",", "").replace(".", "")
            try:
                val_t = float(raw_t)
                if val_t < 1000 and any(k in q_low for k in ["k", "nghìn", "ngàn"]):
                    val_t *= 1000
                thresh_val = int(val_t)
            except Exception:
                pass
        is_less = any(k in q_low for k in ["dưới", "thấp hơn", "nhỏ hơn", "<", "<=", "below", "less than", "under"])

        has_having = "having" in sql_low
        has_wrong_where_salary = bool(re.search(r"where[^\n;]*\bsalary\s*[><=]", sql_low))
        has_avg_col = (df is not None and any(any(k in c for k in ["avgsalary", "avg_salary", "average", "trung bình"]) for c in cols_low)) or ("avg(" in sql_low)

        has_invalid_dept_data = False
        if df is not None and not df.empty:
            avg_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["avgsalary", "avg_salary", "average", "trung bình", "salary", "lương"])]
            if avg_cols:
                s_series = pd.to_numeric(df[avg_cols[0]], errors="coerce")
                if not is_less:
                    if (s_series <= thresh_val).any():
                        has_invalid_dept_data = True
                else:
                    if (s_series >= thresh_val).any():
                        has_invalid_dept_data = True
            elif len(df) == 9 and thresh_val >= 70000:
                has_invalid_dept_data = True

        if not has_having or has_wrong_where_salary or not has_avg_col or has_invalid_dept_data:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                f"Người dùng hỏi lọc các phòng ban có lương trung bình {'dưới' if is_less else 'trên'} ${thresh_val:,}, nhưng câu lệnh lại dùng WHERE s.salary (lọc sai cấp độ cá nhân thay vì cấp phòng ban), thiếu cột lương trung bình hoặc trả về phòng ban không đạt chuẩn!"
                if not is_en else
                f"User asked for departments with average salary {'below' if is_less else 'above'} ${thresh_val:,}, but query used WHERE s.salary instead of HAVING, lacked average salary metric, or returned non-qualifying departments!"
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                f"BẮT BUỘC dùng mệnh đề HAVING AvgSalary {'<' if is_less else '>'} {thresh_val} và xuất ra cột ROUND(AVG(s.salary), 2) AS AvgSalary!"
                if not is_en else
                f"MUST use HAVING AvgSalary {'<' if is_less else '>'} {thresh_val} and project ROUND(AVG(s.salary), 2) AS AvgSalary!"
            )

    # Kiểm tra 2.10: Phát hiện ảo giác so sánh cùng kỳ giả mạo (Fake YoY Hallucination)
    is_trend_query = any(k in q_low for k in ["xu hướng", "trend", "biến động theo thời gian", "theo thời gian", "qua thời gian", "qua các tháng", "theo tháng", "theo ngày"])
    asked_explicit_yoy = any(k in q_low for k in ["so sánh cùng kỳ", "cùng kỳ năm trước", "yoy", "mom", "so với năm trước", "so với cùng kỳ", "tăng trưởng cùng kỳ"])
    has_yoy_columns = any(any(k in c for k in ["last_year", "lastyear", "current_year", "currentyear", "change_in_sales", "changeinsales", "percentage_change", "percentagechange"]) for c in cols_low)

    has_identical_yoy = False
    if has_yoy_columns:
        ly_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["last_year", "lastyear"])]
        cy_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["current_year", "currentyear"])]
        chg_cols = [c for c in df.columns if any(k in str(c).lower() for k in ["change_in_sales", "changeinsales", "chenh_lech", "do_chenh_lech"])]
        if ly_cols and cy_cols:
            try:
                s_ly = pd.to_numeric(df[ly_cols[0]], errors="coerce")
                s_cy = pd.to_numeric(df[cy_cols[0]], errors="coerce")
                if (s_ly == s_cy).all() or (s_ly.fillna(0) == s_cy.fillna(0)).all():
                    has_identical_yoy = True
            except Exception:
                pass
        if chg_cols:
            try:
                s_chg = pd.to_numeric(df[chg_cols[0]], errors="coerce")
                if (s_chg == 0).all():
                    has_identical_yoy = True
            except Exception:
                pass
    return _sp_sp_sp_evaluate_execution_s2_b1_s4(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

