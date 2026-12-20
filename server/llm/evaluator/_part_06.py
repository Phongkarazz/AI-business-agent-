from server.llm.evaluator._imports import *  # noqa: F401,F403

def _sp_evaluate_execution_s3(*, actionable_feedbacks=None, c=None, cols_low=None, criteria=None, df=None, fails=None, has_current_filter=None, is_employees_db=None, is_en=None, k=None, msg=None, q_low=None, sql_low=None, sql_query=None, target_yr=None, user_query=None, **_extra):
    if df is not None and not df.empty:
        # Kiểm tra 3.1: Người dùng hỏi CẢ LỚN NHẤT (Top N) VÀ NHỎ NHẤT (Bottom M) nhưng chỉ trả về 1 phía
        from server.llm.prompts import parse_top_bottom_extremes
        is_dual_eval, top_n_eval, bot_n_eval = parse_top_bottom_extremes(user_query)
        pattern_spread_phrase = r"(?:giữa|between)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:cao nhất|thấp nhất|highest|lowest)\s+(?:và|and)\s+(?:người|nhân viên|mức)?\s*(?:nhận\s+lương|hưởng\s+lương|có\s+lương)?\s*(?:thấp nhất|cao nhất|lowest|highest)"
        q_cleaned_extremes = re.sub(pattern_spread_phrase, "", q_low)
        has_largest = any(k in q_cleaned_extremes for k in ["lớn nhất", "cao nhất", "nhiều nhất", "highest", "largest"])
        has_smallest = any(k in q_cleaned_extremes for k in ["nhỏ nhất", "thấp nhất", "lowest", "smallest"]) or bool(re.search(r"\bít nhất\b(?!\s*\d+)", q_cleaned_extremes))
        if is_dual_eval and (top_n_eval + bot_n_eval) >= 2:
            has_both_sides_sql = any(k in sql_low for k in ["rn_low", "union"]) or ("desc" in sql_low and "asc" in sql_low)
            if len(df) < (top_n_eval + bot_n_eval) and not has_both_sides_sql:
                criteria["comparative_sufficiency"]["passed"] = False
                msg = (
                    f"Người dùng yêu cầu lấy cả {top_n_eval} đối tượng cao nhất VÀ {bot_n_eval} đối tượng thấp nhất (tổng {top_n_eval + bot_n_eval} dòng), nhưng kết quả chỉ trả về {len(df)} dòng của một phía."
                    if not is_en else
                    f"User requested both top {top_n_eval} highest AND bottom {bot_n_eval} lowest ({top_n_eval + bot_n_eval} rows), but query only returned {len(df)} rows from one side."
                )
                criteria["comparative_sufficiency"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC dùng CTE 2 bước (BaseStats và RankedStats với ROW_NUMBER() OVER (ORDER BY metric DESC) AS rn_high, ROW_NUMBER() OVER (ORDER BY metric ASC) AS rn_low) và lọc WHERE rn_high <= {top_n_eval} OR rn_low <= {bot_n_eval} để lấy đủ cả {top_n_eval + bot_n_eval} đối tượng!"
                    if not is_en else
                    f"MUST use 2-step CTE (BaseStats and RankedStats with rn_high and rn_low) and filter WHERE rn_high <= {top_n_eval} OR rn_low <= {bot_n_eval} to return all {top_n_eval + bot_n_eval} records!"
                )
        elif has_largest and has_smallest and len(df) < 2:
            criteria["comparative_sufficiency"]["passed"] = False
            msg = f"Người dùng hỏi cả cực trị lớn nhất VÀ nhỏ nhất nhưng kết quả chỉ có {len(df)} dòng." if not is_en else f"User requested both largest AND smallest extremes, but only {len(df)} row returned."
            criteria["comparative_sufficiency"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC xuất ra đúng 2 phòng ban tương ứng với 2 cực trị (MAX và MIN) bằng CTE kết hợp WHERE Headcount = MAX OR Headcount = MIN."
                if not is_en else "MUST return both extreme benchmark rows (MAX and MIN) using CTE with WHERE metric = MAX OR metric = MIN."
            )
        elif (
            sql_query
            and re.search(
                r"\b(?:quốc gia|nước|thị trường|sản phẩm|nhân viên|người|đội ngũ|đội|team|khách hàng)(?:\s*\([^)]+\))?\s+nào\b",
                q_low,
            )
            and (has_largest or has_smallest)
            and not is_dual_eval
            and not re.search(r"\btop\s*\d+\b", q_low)
            and not any(k in q_low for k in ["từng", "mỗi", "các ", "danh sách", "so sánh", "liệt kê"])
            and re.search(r"\blimit\s+(?:[2-9]|\d{2,})\b", sql_low)
            and len(df) > 1
        ):
            criteria["comparative_sufficiency"]["passed"] = False
            msg = (
                f"Câu hỏi yêu cầu tìm 1 đối tượng dẫn đầu duy nhất nhưng SQL lại dùng LIMIT > 1 và trả về {len(df)} dòng."
                if not is_en
                else f"Query asked for a single top entity, but SQL applied LIMIT > 1 and returned {len(df)} rows."
            )
            criteria["comparative_sufficiency"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC dùng `LIMIT 1` với sắp xếp `ORDER BY ... DESC` (hoặc `ASC`) khi câu hỏi tìm 1 thực thể đứng đầu duy nhất!"
                if not is_en
                else "MUST use `LIMIT 1` with `ORDER BY` when finding the single top entity!"
            )

        # Kiểm tra 3.2: So sánh Quản lý vs Cấp dưới có lương cao hơn nhưng thiếu cấp dưới
        asked_mgr_sub = is_employees_db and any(k in q_low for k in ["manager", "quản lý", "trưởng phòng"]) and any(k in q_low for k in ["cấp dưới", "dưới quyền", "nhân viên"]) and any(k in q_low for k in ["thấp hơn", "cao hơn", "vượt", "chênh lệch"])
        if asked_mgr_sub:
            has_sub_salary = any(any(k in c for k in ["subordinate", "cấp dưới", "gap", "difference", "chênh lệch"]) for c in cols_low)
            if not has_sub_salary and len(df) <= 1:
                criteria["comparative_sufficiency"]["passed"] = False
                msg = "Thiếu dữ liệu đối chiếu giữa mức lương nhân viên cấp dưới và lương quản lý." if not is_en else "Missing comparative compensation metrics between manager and subordinates."
                criteria["comparative_sufficiency"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    "BẮT BUỘC JOIN cả bảng nhân viên cấp dưới cùng phòng ban (dept_emp) và so sánh se.salary > sm.salary."
                    if not is_en else "MUST join subordinates in same department and filter se.salary > sm.salary."
                )

    # -------------------------------------------------------------
    # PILLAR 4: TEMPORAL COMPLETENESS (TÍNH TOÀN VẸN MỐC THỜI GIAN)
    # -------------------------------------------------------------
    if sql_query:
        # Kiểm tra 4.1: Câu hỏi về trạng thái "hiện tại" nhưng SQL không lọc to_date = '9999-01-01'
        is_historical_context = any(k in q_low for k in ["năm đầu", "giai đoạn đầu", "thời kỳ đầu", "mới thành lập", "khởi đầu", "3 năm", "5 năm", "lịch sử", "từng"]) or bool(re.search(r"\b(19\d\d|200[0-2])\b", q_low))
        asked_current = (any(k in q_low for k in ["hiện tại", "hiện nay", "đang giữ", "currently", "active"]) or (any(k in q_low for k in ["đang"]) and not is_historical_context)) and not is_historical_context
        has_current_filter = ("9999-01-01" in sql_low) or (not is_employees_db)
        if asked_current and not has_current_filter:
            criteria["temporal_validity"]["passed"] = False
            msg = "Câu hỏi yêu cầu thông tin hiện tại nhưng câu lệnh SQL thiếu điều kiện lọc to_date = '9999-01-01'." if not is_en else "User requested current active status, but SQL lacks to_date = '9999-01-01' filter."
            criteria["temporal_validity"]["detail"] = msg
            fails.append(msg)
            actionable_feedbacks.append(
                "BẮT BUỘC bổ sung điều kiện to_date = '9999-01-01' để chỉ lấy trạng thái nhân sự / hợp đồng hiện hành!"
                if not is_en else "MUST add to_date = '9999-01-01' to filter active contracts."
            )

        # Kiểm tra 4.2: Phát hiện giá trị thâm niên > 100 năm do trừ nhầm mốc to_date = '9999-01-01'
        if df is not None and not df.empty:
            for c in df.columns:
                c_l = str(c).lower()
                if any(k in c_l for k in ["yearsofservice", "years_of_service", "tenure", "thâm niên"]):
                    s_tenure = pd.to_numeric(df[c], errors="coerce")
                    if (s_tenure > 100).any():
                        criteria["temporal_validity"]["passed"] = False
                        msg = f"Phát hiện giá trị thâm niên bất thường ({s_tenure.max():.1f} năm) do tính toán trực tiếp với mốc to_date = '9999-01-01' mà không dùng IF(to_date = '9999-01-01', '2002-08-01', to_date)!"
                        criteria["temporal_validity"]["detail"] = msg
                        fails.append(msg)
                        actionable_feedbacks.append(
                            "BẮT BUỘC thay thế phép tính thâm niên bằng DATEDIFF(IF(de.to_date = '9999-01-01', '2002-08-01', de.to_date), e.hire_date) / 365.25 để loại bỏ lỗi thâm niên 8014 năm!"
                        )
                        break

        # Kiểm tra 4.3: Đối chiếu năm cụ thể trong câu hỏi (VD: 2023) với năm lọc trong SQL (chống tự ý đổi sang 2021 hoặc bỏ quên lọc năm)
        req_years = list(dict.fromkeys(re.findall(r"\b(19\d{2}|20\d{2})\b", q_low)))
        sql_years = [y for y in dict.fromkeys(re.findall(r"\b(19\d{2}|20\d{2})\b", sql_low)) if y != "9999"]
        if len(req_years) == 1:
            target_yr = req_years[0]
            if sql_years and target_yr not in sql_years:
                criteria["temporal_validity"]["passed"] = False
                msg = (
                    f"Câu hỏi yêu cầu dữ liệu năm {target_yr}, nhưng câu lệnh SQL lại lọc sai sang năm {', '.join(sql_years)}!"
                    if not is_en
                    else f"User requested year {target_yr}, but SQL filtered a different year ({', '.join(sql_years)})!"
                )
                criteria["temporal_validity"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC sửa lại điều kiện lọc thời gian thành đúng năm {target_yr} (không tự ý đổi sang năm {', '.join(sql_years)})!"
                    if not is_en
                    else f"MUST filter exact year {target_yr} instead of {', '.join(sql_years)}!"
                )
            elif (
                not sql_years
                and not any(k in q_low for k in ["qua các năm", "từng năm", "theo từng năm", "các năm"])
                and any(tbl in sql_low for tbl in ["sales", "crm_tickets", "rental", "payment", "orders", "employees", "salaries"])
            ):
                criteria["temporal_validity"]["passed"] = False
                msg = (
                    f"Câu hỏi giới hạn mốc thời gian năm {target_yr}, nhưng câu lệnh SQL bỏ qua điều kiện lọc năm {target_yr}!"
                    if not is_en
                    else f"User asked specifically for year {target_yr}, but SQL omitted the year filter!"
                )
                criteria["temporal_validity"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC bổ sung điều kiện lọc năm {target_yr} (VD: `strftime('%Y', date_col) = '{target_yr}'` hoặc `YEAR(date_col) = {target_yr}`)!"
                    if not is_en
                    else f"MUST add year {target_yr} filter on the date column!"
                )
            elif (
                "sales" in sql_low
                and "crm_tickets" in sql_low
                and target_yr in sql_years
                and "saledate" in sql_low
                and "createdat" not in sql_low
                and any(k in q_low for k in [f"năm {target_yr}", f"in {target_yr}"])
            ):
                criteria["temporal_validity"]["passed"] = False
                msg = (
                    f"Câu SQL mới lọc năm {target_yr} trên `sales.SaleDate` nhưng bỏ sót điều kiện lọc năm {target_yr} trên `crm_tickets.CreatedAt`!"
                    if not is_en
                    else f"SQL filtered `sales.SaleDate` for {target_yr} but omitted `crm_tickets.CreatedAt` year filter!"
                )
                criteria["temporal_validity"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC lọc năm {target_yr} trên CẢ `s.SaleDate` trong `SalesAgg` VÀ `t.CreatedAt` trong `TicketAgg`!"
                    if not is_en
                    else f"MUST filter year {target_yr} on BOTH `s.SaleDate` and `t.CreatedAt`!"
                )
        elif len(req_years) >= 2 and sql_years:
            y_min, y_max = min(req_years), max(req_years)
            if y_min not in sql_years or y_max not in sql_years:
                criteria["temporal_validity"]["passed"] = False
                msg = (
                    f"Câu hỏi yêu cầu khoảng năm từ {y_min} đến {y_max}, nhưng SQL chỉ lọc {', '.join(sql_years)}!"
                    if not is_en
                    else f"Query requested years {y_min} to {y_max}, but SQL only filtered {', '.join(sql_years)}!"
                )
                criteria["temporal_validity"]["detail"] = msg
                fails.append(msg)
                actionable_feedbacks.append(
                    f"BẮT BUỘC mở rộng điều kiện lọc thời gian bao phủ đủ từ {y_min} đến {y_max}!"
                    if not is_en
                    else f"MUST cover full year range {y_min} to {y_max}!"
                )

    # -------------------------------------------------------------
    # TÍNH TOÁN ĐIỂM SỐ VÀ PHÁN QUYẾT (VERDICT & SCORE)
    # -------------------------------------------------------------
    num_passed = sum(1 for c in criteria.values() if c["passed"])
    score = int((num_passed / len(criteria)) * 100)
    has_severe_semantic_drift = (not criteria["semantic_alignment"]["passed"]) and len(fails) >= 2
    verdict = "PASS" if score >= 100 else ("FAIL" if (score < 75 or has_severe_semantic_drift) else "NEEDS_IMPROVEMENT")

    if verdict == "PASS":
        critique = (
            "Kết quả truy vấn đáp ứng trọn vẹn 4 tiêu chí cốt lõi: Khớp thực thể, toàn vẹn mốc thời gian, đầy đủ vế so sánh và dữ liệu chuẩn xác."
            if not is_en else
            "Query execution strictly satisfies all 4 core pillars: Semantic alignment, temporal integrity, comparative sufficiency, and data health."
        )
    else:
        critique = "Phát hiện điểm chưa hoàn thiện: " + "; ".join(fails) if not is_en else "Audit discrepancies detected: " + "; ".join(fails)

    actionable_fb_str = "\n".join(f"- {fb}" for fb in actionable_feedbacks)

    return {
        "verdict": verdict,
        "score": score,
        "criteria": criteria,
        "critique": critique,
        "actionable_feedback": actionable_fb_str,
        "fails_count": len(fails)
    }

