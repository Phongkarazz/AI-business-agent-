from server.llm.evaluator._imports import *  # noqa: F401,F403

def _sp_sp_evaluate_execution_s2_b1(*, actionable_feedbacks=None, c=None, criteria=None, df=None, fails=None, is_choco_db=None, is_employees_db=None, is_en=None, k=None, msg=None, q_low=None, schema_low=None, sql_low=None, **_extra):
    cols_low = [str(c).lower() for c in df.columns]

    # Kiểm tra 2.0: Người dùng hỏi về CRM Tickets / CSKH (crm_tickets), nhưng SQL lại truy vấn nhầm bảng khác hoặc JOIN Descartes với sales
    q_no_ticket_sales_type = re.sub(r"(?:loại|type)\s*=?\s*['\"]?sales\b", "", q_low)
    is_crm_ticket_eval = "crm_tickets" in schema_low and (
        any(
            k in q_low
            for k in [
                "ticket",
                "crm_tickets",
                "phiếu hỗ trợ",
                "kênh hỗ trợ",
                "firstreply",
                "fullresolve",
                "phản hồi đầu tiên",
                "thời gian xử lý",
                "customertype",
                "loại khách hàng",
                "độ ưu tiên",
            ]
        )
        or bool(re.search(r"\b(?:bug|setup|features?)\b", q_low) and any(k in q_low for k in ["loại", "type", "hỗ trợ", "cskh", "crm"]))
    )
    is_sales_and_crm_eval = is_crm_ticket_eval and "sales" in schema_low and any(
        k in q_no_ticket_sales_type
        for k in ["doanh thu", "doanh số", "revenue", "sales", "boxes", "hộp", "thùng", "lợi nhuận", "cost_per_box"]
    )
    has_cartesian_sales_crm = (
        is_sales_and_crm_eval
        and "crm_tickets" in sql_low
        and "sales" in sql_low
        and "with " not in sql_low
        and "(select" not in re.sub(r"\s+", "", sql_low)
        and any(k in sql_low for k in ["geoid", "spid", "geo", "people"])
    )
    has_type_filter_or_group = (
        bool(re.search(r"['\"]%?\s*bug\s*%?['\"]", sql_low))
        or bool(re.search(r"\btype\b", sql_low))
    )
    missing_bug_filter = (
        is_crm_ticket_eval
        and bool(re.search(r"\bbug\b", q_low))
        and not has_type_filter_or_group
    )
    if is_crm_ticket_eval and "crm_tickets" not in sql_low:
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Câu hỏi yêu cầu dữ liệu Ticket hỗ trợ khách hàng (bảng `crm_tickets`), nhưng câu SQL lại bỏ qua bảng `crm_tickets` và truy vấn nhầm sang bảng khác."
            if not is_en
            else "User requested CRM support ticket data (`crm_tickets`), but SQL omitted `crm_tickets` and queried an unrelated table."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        if is_sales_and_crm_eval:
            actionable_feedbacks.append(
                "BẮT BUỘC giữ cả doanh thu (`sales`) VÀ số lượng ticket (`crm_tickets`, các cột TicketID, Type, Status, CreatedAt, SPID, GeoID) bằng 2 CTE tách riêng (`SalesAgg` và `TicketAgg` nhóm theo `GeoID` hoặc `SPID`) trước khi JOIN với `geo`/`people`. TUYỆT ĐỐI KHÔNG thay bằng bảng `products` hay bảng ảo `bugs`!"
                if not is_en
                else "MUST query BOTH `sales` AND `crm_tickets` (TicketID, Type, Status, CreatedAt, SPID, GeoID) in 2 separate CTEs (`SalesAgg` and `TicketAgg` grouped by `GeoID`/`SPID`) before joining `geo`/`people`. Do NOT substitute `products` or non-existent `bugs` table!"
            )
        else:
            actionable_feedbacks.append(
                "BẮT BUỘC truy vấn bảng `crm_tickets` (với các cột TicketID, CustomerID, CustomerType, Channel, Type, Status, CreatedAt, FirstReplyMinutes, FullResolveHours, SPID, GeoID). TUYỆT ĐỐI KHÔNG thay thế bằng bảng `sales` hay `people`!"
                if not is_en
                else "MUST query `crm_tickets` (columns: TicketID, CustomerID, CustomerType, Channel, Type, Status, CreatedAt, FirstReplyMinutes, FullResolveHours, SPID, GeoID). Do NOT substitute `sales` or `people`!"
            )
    elif has_cartesian_sales_crm:
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Câu SQL đang JOIN thô trực tiếp `sales` và `crm_tickets` theo `GeoID`/`SPID` khi chưa gom nhóm, gây nhân bản dòng Descartes (làm sai lệch hàng trăm lần tổng doanh thu và số ticket)."
            if not is_en
            else "SQL directly joins raw `sales` and `crm_tickets` on `GeoID`/`SPID` without pre-aggregation, causing a Cartesian product explosion."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC tách thành 2 CTE riêng: `SalesAgg AS (SELECT s.GeoID, SUM(s.Amount) AS TotalSales FROM sales s ... GROUP BY s.GeoID)` và `TicketAgg AS (SELECT t.GeoID, COUNT(DISTINCT t.TicketID) AS TicketCount FROM crm_tickets t ... GROUP BY t.GeoID)`, rồi mới JOIN với `geo`/`people`!"
            if not is_en
            else "MUST pre-aggregate `SalesAgg` and `TicketAgg` in 2 separate CTEs grouped by `GeoID`/`SPID` before joining!"
        )
    elif missing_bug_filter:
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Câu hỏi yêu cầu lọc ticket loại Bug (`t.Type = 'Bug'`), nhưng câu SQL không có điều kiện lọc hoặc phân nhóm theo cột `Type`."
            if not is_en
            else "User requested Bug tickets (`t.Type = 'Bug'`), but SQL lacked a `Type` filter/breakdown."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC lọc `t.Type = 'Bug'` trên bảng `crm_tickets t`!"
            if not is_en
            else "MUST filter `t.Type = 'Bug'` on `crm_tickets t`!"
        )
    elif is_crm_ticket_eval and any(fn in sql_low for fn in ["timestampdiff", "timediff", "datediff"]) and (
        "firstreplyminutes" in sql_low or "fullresolvehours" in sql_low
    ):
        criteria["semantic_alignment"]["passed"] = False
        msg = (
            "Cột `FirstReplyMinutes` / `FullResolveHours` đã là số đo thời lượng dạng số (phút/giờ), KHÔNG phải DATETIME — việc dùng TIMESTAMPDIFF/TIMEDIFF làm sai hoặc NULL toàn bộ kết quả."
            if not is_en
            else "`FirstReplyMinutes`/`FullResolveHours` are already numeric durations; do not pass them to TIMESTAMPDIFF/TIMEDIFF."
        )
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC dùng trực tiếp `ROUND(AVG(t.FirstReplyMinutes), 2)` và `ROUND(AVG(t.FullResolveHours), 2)`. TUYỆT ĐỐI KHÔNG dùng TIMESTAMPDIFF/TIMEDIFF/DATEDIFF trên hai cột này!"
            if not is_en
            else "Use `ROUND(AVG(t.FirstReplyMinutes), 2)` and `ROUND(AVG(t.FullResolveHours), 2)` directly without TIMESTAMPDIFF/TIMEDIFF."
        )

    # Kiểm tra 2.1: Người dùng hỏi danh sách nhân viên nhưng kết quả lại chỉ có phòng ban
    is_dept_level_query = any(k in q_low for k in [
        "phòng ban nào", "phòng nào", "đơn vị nào", "bộ phận nào", "khối nào",
        "which department", "which dept", "chênh lệch lương", "khoảng cách lương",
        "salary spread", "salary gap", "nén lương", "wage compression", "top phòng ban",
        "phòng ban có mức", "phòng ban có chênh lệch", "theo phòng ban", "từng phòng ban"
    ])
    is_aggregate_query = any(k in q_low for k in [
        "số lượng", "tổng số", "tỷ lệ", "phân bổ", "cơ cấu", "bao nhiêu", "đếm", 
        "count", "headcount", "bình quân", "quy mô", "trung bình", "tổng doanh số", "doanh số",
        "doanh thu", "top phòng ban", "theo phòng ban", "theo chức danh", "theo năm", 
        "từng năm", "từng tháng", "từng quý", "thống kê", "chênh lệch", "khoảng cách", "spread", "gap",
        "lớn nhất", "nhỏ nhất", "cao nhất", "thấp nhất", "max", "min"
    ]) or is_dept_level_query
    is_explicit_employee_list = any(k in q_low for k in [
        "danh sách nhân viên", "những nhân viên", "các nhân viên", "liệt kê nhân viên", 
        "danh sách nhân sự", "những nhân sự", "các nhân sự", "liệt kê nhân sự", "liệt kê các nhân sự",
        "ai là", "nhân viên nào", "nhân sự nào", "top nhân viên", "top 5 nhân viên", "top 10 nhân viên",
        "top nhân sự", "top 3 nhân sự", "top 5 nhân sự", "top 10 nhân sự",
        "thông tin nhân viên", "thông tin nhân sự", "họ và tên"
    ]) and not is_dept_level_query
    is_mgr_sub_query = (
        any(k in q_low for k in ["manager", "trưởng phòng", "quản lý"])
        and any(k in q_low for k in ["dưới quyền", "subordinate", "cấp dưới"])
    )
    asked_for_employees = (
        any(k in q_low for k in ["nhân viên", "nhân sự", "danh sách", "liệt kê", "ai là", "employee", "employees", "salesperson", "sales person", "người bán"])
        and (is_explicit_employee_list or not is_aggregate_query)
        and not is_dept_level_query
        and not (is_mgr_sub_query and any(k in q_low for k in ["trung bình", "avg", "cao nhất", "max", "so sánh", "chênh lệch", "gấp"]))
    )
    has_employee_col = (
        any(any(k in c for k in [
            "fullname", "full_name", "first_name", "last_name", "emp_no", "empno",
            "managername", "name", "salesperson", "sales_person", "sales person",
            "nhân viên", "nhân sự", "tên nhân viên", "họ và tên", "spid", "sales rep", "rep"
        ]) for c in cols_low)
        or any(is_id_like(c) for c in df.columns)
    )

    if asked_for_employees and not has_employee_col:
        criteria["semantic_alignment"]["passed"] = False
        msg = "Người dùng hỏi thông tin nhân sự nhưng dữ liệu chỉ trả về cấp phòng ban/đơn vị." if not is_en else "User queried employee-level records but result only provided department aggregates."
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            ("BẮT BUỘC thêm thông tin cá nhân nhân viên (e.emp_no, CONCAT(e.first_name, ' ', e.last_name) AS FullName) vào câu lệnh SELECT." if is_employees_db else "BẮT BUỘC thêm thông tin nhân viên (pe.Salesperson) vào câu lệnh SELECT.")
            if not is_en else
            ("MUST include individual employee attributes (e.emp_no, FullName) in SELECT statement." if is_employees_db else "MUST include individual employee attributes (pe.Salesperson) in SELECT statement.")
        )

    # Kiểm tra 2.2: Người dùng hỏi tốc độ tăng trưởng lương nhưng chỉ trả về mức lương tĩnh
    asked_growth = is_employees_db and any(k in q_low for k in ["tăng trưởng", "tốc độ", "mỗi năm", "growth rate", "annual growth"]) and any(k in q_low for k in ["lương", "salary"])
    has_growth_col = any(any(k in c for k in ["growth", "tăng trưởng", "annual", "rate", "tốc độ"]) for c in cols_low)
    if asked_growth and not has_growth_col:
        criteria["semantic_alignment"]["passed"] = False
        msg = "Người dùng hỏi tốc độ tăng trưởng lương bình quân mỗi năm nhưng bảng dữ liệu chỉ chứa mức lương tĩnh." if not is_en else "User queried annual salary growth rate, but dataset only contains static salary values."
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC tính toán tốc độ tăng trưởng bình quân hàng năm qua công thức: (s_curr.salary - s_start.salary) / (DATEDIFF / 365.25) AS AvgAnnualSalaryGrowth."
            if not is_en else "MUST calculate annual growth rate via: (s_curr.salary - s_start.salary) / (DATEDIFF / 365.25) AS AvgAnnualSalaryGrowth."
        )

    # Kiểm tra 2.3: Người dùng hỏi nhân viên qua ít nhất 2 phòng ban nhưng thiếu cột số phòng ban
    asked_multi_dept = is_employees_db and any(k in q_low for k in ["nhiều phòng ban", "ít nhất 2 phòng", "từ 2 phòng", "qua 2 phòng", "nhiều hơn 1 phòng"]) and any(k in q_low for k in ["nhân viên", "nhân sự", "người", "employee"])
    has_dept_count = any(any(k in c for k in ["departmentcount", "dept_count", "department_count", "số phòng ban", "phòng ban", "count", "dept"]) for c in cols_low)
    if asked_multi_dept and not has_dept_count:
        criteria["semantic_alignment"]["passed"] = False
        msg = "Thiếu chỉ số đếm số phòng ban đã trải qua (COUNT(DISTINCT de.dept_no))." if not is_en else "Missing distinct department count metric (COUNT(DISTINCT de.dept_no))."
        criteria["semantic_alignment"]["detail"] = msg
        fails.append(msg)
        actionable_feedbacks.append(
            "BẮT BUỘC đếm số phòng ban qua COUNT(DISTINCT de.dept_no) AS DepartmentCount và lọc HAVING COUNT(DISTINCT de.dept_no) >= 2."
            if not is_en else "MUST include COUNT(DISTINCT de.dept_no) AS DepartmentCount and HAVING COUNT(DISTINCT de.dept_no) >= 2."
        )

    # Kiểm tra 2.4: Người dùng yêu cầu số lần tăng lương ít hơn N lần nhưng kết quả trả về có >= N lần
    m_less_raises = re.search(r"(?:ít hơn|dưới|nhỏ hơn|chưa quá|không quá|tối đa)\s*(\d+)\s*lần", q_low) if is_employees_db else None
    if m_less_raises:
        max_allowed = int(m_less_raises.group(1))
        raise_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["raisecount", "raise_count", "lần tăng", "số lần"])), None)
        if raise_col:
            max_actual = pd.to_numeric(df[raise_col], errors="coerce").max()
            if pd.notna(max_actual) and max_actual >= max_allowed:
                criteria["semantic_alignment"]["passed"] = False
                msg = f"Dữ liệu vi phạm điều kiện lọc số lần tăng lương: Yêu cầu ít hơn {max_allowed} lần nhưng kết quả ghi nhận tối đa {int(max_actual)} lần." if not is_en else f"Data violates raise count constraint: Requested fewer than {max_allowed} raises, but max in result is {int(max_actual)}."
                criteria["semantic_alignment"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC lọc HAVING COUNT(s_all.salary) < {max_allowed} để chỉ lấy nhân viên có số lần tăng lương ít hơn {max_allowed} lần!"
                    if not is_en else f"MUST filter HAVING COUNT(s_all.salary) < {max_allowed} to satisfy raise count limit!"
                )

    # Kiểm tra 2.5: Người dùng hỏi tỷ lệ thăng chức / đổi chức danh theo giới tính (trừ trường hợp thăng chức lên Quản lý / Manager)
    is_mgr_promo = any(k in q_low for k in ["manager", "quản lý", "trưởng phòng", "ban quản lý"])
    asked_gender_promotion = (
        any(k in q_low for k in ["thăng chức", "đổi chức danh", "chuyển chức danh"])
        and any(k in q_low for k in ["nam", "nữ", "giới tính"])
        and not is_mgr_promo
    )
    if asked_gender_promotion:
        has_titles_in_sql = "titles" in sql_low
        has_promotion_cols = any(any(k in c for k in ["promoted", "thăng chức", "chức danh", "promotion", "rate", "tỷ lệ", "tỉ lệ"]) for c in cols_low)
        if not has_titles_in_sql or not has_promotion_cols:
            criteria["semantic_alignment"]["passed"] = False
            msg = "Người dùng hỏi tỷ lệ thăng chức / đổi chức danh theo giới tính nhưng truy vấn chỉ đếm tổng số nhân sự mà không liên kết bảng titles." if not is_en else "User queried gender promotion rate, but query lacks titles table or promotion rate metrics."
            criteria["semantic_alignment"]["detail"] = msg
    # Kiểm tra 2.5.5: Người dùng hỏi thời gian để thăng chức giữa các phòng ban
    asked_time_to_promotion_dept = (
        any(k in q_low for k in ["thời gian", "bao lâu", "mất bao lâu", "mấy năm", "số năm", "số ngày", "time to", "years to", "khác nhau"])
        and any(k in q_low for k in ["thăng chức", "thăng tiến", "đổi chức danh", "chuyển chức danh", "promotion"])
        and any(k in q_low for k in ["phòng ban", "các phòng ban", "department"])
        and not any(k in q_low for k in ["nam", "nữ", "giới tính", "tỷ lệ", "tỉ lệ"])
    )
    if asked_time_to_promotion_dept:
        has_datediff = bool(re.search(r"(datediff|julianday|timestampdiff)", sql_low))
        has_proper_time_metric = any(any(k in c for k in ["year", "day", "năm", "ngày", "time", "duration", "avg"]) for c in cols_low)
        has_invalid_ranking = any("ranking" in c or "rank_change" in c for c in cols_low)
        if not has_datediff or not has_proper_time_metric or has_invalid_ranking:
            criteria["semantic_alignment"]["passed"] = False
            msg = "Người dùng hỏi thời gian thăng chức giữa các phòng ban nhưng truy vấn không tính khoảng thời gian (DATEDIFF / julianday) giữa các chức danh hoặc trả về chỉ số Ranking không đúng nghĩa." if not is_en else "Query does not compute time to promotion (DATEDIFF/julianday) between titles across departments."
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng CTE RankedTitles với ROW_NUMBER() OVER (PARTITION BY emp_no ORDER BY from_date) để lấy rn=1 và rn=2, sau đó tính DATEDIFF(t2.from_date, t1.from_date) và AVG(YearsToPromotion) theo từng phòng ban!"
                if not is_en else
                "MUST use CTE RankedTitles with ROW_NUMBER() for rn=1 and rn=2, then compute DATEDIFF(t2.from_date, t1.from_date) and AVG(YearsToPromotion) per department!"
            )

    # Kiểm tra 2.6: Người dùng hỏi tìm nhân viên tuyển sau ngày/năm cụ thể được thăng chức lên Manager / Trưởng phòng
    asked_promoted_manager = (
        any(k in q_low for k in ["manager", "trưởng phòng", "quản lý", "quản lí", "ban quản lý"])
        and any(k in q_low for k in ["thăng chức", "bổ nhiệm", "đổi chức danh", "lên chức", "lên vị trí", "lên chức vụ", "xuất sắc", "trở thành"])
        and any(k in q_low for k in ["tuyển dụng", "tuyển", "vào làm", "hire", "sau ngày", "sau năm", "từ ngày", "từ năm", "gia nhập"])
    )
    if asked_promoted_manager:
        has_mgr_in_sql = "manager" in sql_low or "dept_manager" in sql_low
        has_hire_date_filter = "hire_date" in sql_low and any(sym in sql_low for sym in [">", "between", ">="])
        is_wrong_trend_query = "group by" in sql_low and ("newtitleappointments" in sql_low or "year" in sql_low or "totalhires" in sql_low or "hireyear" in sql_low)

        if not has_mgr_in_sql or not has_hire_date_filter or is_wrong_trend_query:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi tìm các nhân viên cụ thể tuyển dụng sau mốc thời gian được thăng chức lên Manager, nhưng câu lệnh lại truy vấn xu hướng tuyển dụng/bổ nhiệm hoặc thiếu điều kiện lọc Manager/hire_date."
                if not is_en else
                "User asked for specific employees hired after a date promoted to Manager, but query returned annual hiring/appointment trends or lacks Manager/hire_date filter."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC lọc e.hire_date > [ngày] VÀ titles.title = 'Manager' để trích xuất danh sách nhân viên cụ thể!"
                if not is_en else
                "MUST filter e.hire_date > [date] AND titles.title = 'Manager' to extract individual employees!"
            )

    # Kiểm tra 2.6.5: Người dùng hỏi danh sách nhân sự lương top % và thâm niên thấp nhưng kết quả chỉ trả về chức danh hoặc thiếu thông tin nhân sự/phòng ban/chức danh
    asked_top_sal_low_tenure = (
        any(k in q_low for k in ["nhân sự", "nhân viên", "danh sách", "liệt kê"])
        and any(k in q_low for k in ["mức lương", "lương", "salary"])
        and any(k in q_low for k in ["top", "cao nhất", "%", "phần trăm"])
        and any(k in q_low for k in ["gắn bó", "thâm niên", "tenure"])
        and any(k in q_low for k in ["dưới", "ít hơn", "<", "nhỏ hơn"])
    )
    if asked_top_sal_low_tenure:
        is_title_aggregate_only = "group by t.title" in sql_low or ("title" in cols_low and not has_employee_col)
        if not has_employee_col or is_title_aggregate_only:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu liệt kê từng cá nhân nhân sự lương top % thâm niên thấp, nhưng kết quả chỉ trả về cấp chức danh hoặc thiếu danh tính nhân sự."
                if not is_en else
                "User requested individual employees with top salary and low tenure, but query only aggregated by title or lacks individual employee records."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC trả về danh sách cá nhân nhân sự (emp_no, FullName, Department, Title, Salary, YearsOfService) qua CTE PERCENT_RANK() OVER (ORDER BY s.salary) >= 0.90 và lọc thâm niên gắn bó! TUYỆT ĐỐI KHÔNG GROUP BY t.title!"
                if not is_en else
                "MUST return individual employee records (emp_no, FullName, Department, Title, Salary, YearsOfService) using CTE with PERCENT_RANK() >= 0.90 and tenure filter! DO NOT GROUP BY t.title!"
            )

    # Kiểm tra 2.6.8: Người dùng hỏi so sánh mức lương / chênh lệch lương giữa nam và nữ theo từng phòng ban
    asked_dept_gender_salary = (
        any(k in q_low for k in ["nam và nữ", "nam nữ", "giới tính", "nam", "nữ", "gender"])
        and any(k in q_low for k in ["lương", "mức lương", "salary", "thu nhập", "lương bình quân", "lương trung bình"])
        and any(k in q_low for k in ["phòng ban", "từng phòng ban", "các phòng ban", "bộ phận", "department"])
    )
    if asked_dept_gender_salary:
        has_salary_metric = any(any(k in c for k in ["salary", "lương", "thu nhập", "diff", "gap"]) for c in cols_low) or "salaries" in sql_low
        is_headcount_only = any("totalemployees" in c or "maleemployees" in c or "malepct" in c for c in cols_low) and not any("salary" in c or "lương" in c for c in cols_low)
        if not has_salary_metric or is_headcount_only:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng hỏi so sánh mức lương / chênh lệch lương giữa nam và nữ theo từng phòng ban, nhưng kết quả chỉ trả về số lượng nhân sự hoặc tỷ lệ số lượng nhân sự mà thiếu các chỉ số lương."
                if not is_en else
                "User asked for gender salary comparison / gap by department, but result only returned headcount or employee counts without salary metrics."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC tính lương trung bình nam (MaleAvgSalary), lương trung bình nữ (FemaleAvgSalary) và chênh lệch (SalaryDifference/DifferencePercentage) theo từng phòng ban! TUYỆT ĐỐI KHÔNG đếm số lượng nhân sự!"
                if not is_en else
                "MUST compute MaleAvgSalary, FemaleAvgSalary, and SalaryDifference/DifferencePercentage per department! DO NOT count employee headcount!"
            )

    # Kiểm tra 2.6.9: Người dùng hỏi so sánh lương Trưởng phòng (Manager) với lương trung bình (AVG) của nhân viên cấp dưới
    asked_mgr_sub_avg = (
        any(k in q_low for k in ["manager", "trưởng phòng", "quản lý"])
        and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên"])
        and any(k in q_low for k in ["trung bình", "bình quân", "avg", "average"])
        and any(k in q_low for k in ["lương", "thu nhập", "salary"])
    )
    if asked_mgr_sub_avg:
        has_max_sub = "max(se.salary)" in sql_low or "maxsubordinatesalary" in sql_low
        has_sub_avg_col = any(any(k in c for k in ["subordinateavgsalary", "subordinate_avg_salary", "avgsubordinate", "avg_subordinate", "avg"]) for c in cols_low)
        has_mgr_sal_col = any(any(k in c for k in ["managersalary", "manager_salary", "manager"]) for c in cols_low)

        if has_max_sub or not has_sub_avg_col or not has_mgr_sal_col:
            criteria["semantic_alignment"]["passed"] = False
            msg = (
                "Người dùng yêu cầu so sánh mức lương hiện tại của Trưởng phòng với mức lương TRUNG BÌNH (AVG) của cấp dưới, nhưng câu lệnh lại dùng MAX(salary) tính lương cao nhất hoặc thiếu trường lương tương ứng."
                if not is_en else
                "User asked to compare Manager salary with AVERAGE (AVG) subordinate salary, but query used MAX(salary) or lacked required salary fields."
            )
            criteria["semantic_alignment"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC ánh xạ 'trung bình' sang ROUND(AVG(se.salary), 2) AS SubordinateAvgSalary! TUYỆT ĐỐI KHÔNG DÙNG MAX(se.salary)!"
                if not is_en else
                "MUST map 'average' to ROUND(AVG(se.salary), 2) AS SubordinateAvgSalary! DO NOT USE MAX(se.salary)!"
            )

    # Kiểm tra 2.6.10: So sánh mức lương giữa nhân viên kỳ cựu (> X năm) và nhân viên mới (< Y năm) theo từng phòng ban
    asked_tenure_cohort_salary = (
        any(k in q_low for k in ["kỳ cựu", "thâm niên", "trên 5 năm", "trên 7 năm", "trên 6 năm", "trên 8 năm", "trên 10 năm", "lâu năm", "cống hiến", "nhiều năm"])
        and any(k in q_low for k in ["mới", "mới vào", "mới tuyển", "dưới 2 năm", "dưới 3 năm", "dưới 1 năm", "ít năm"])
        and any(k in q_low for k in ["lương", "salary", "thu nhập", "nén lương", "ép lương"])
    )
    return _sp_sp_sp_evaluate_execution_s2_b1_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

