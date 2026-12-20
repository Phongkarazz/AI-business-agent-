from __future__ import annotations
from server.llm.agent._imports import *  # noqa: F401,F403

def _sp_sp_run_agent_attempt_s2(*, _apply_domain_auto_fixes=None, _maybe_abstain_response=None, _return_unanswerable=None, attempt=None, client=None, db_pass=None, dialect=None, enable_auto_insights=None, engine=None, fix_prompt=None, fixed_sql=None, is_chocolates_db=None, is_employees_db=None, is_northwind_db=None, is_sakila_db=None, k=None, kwargs=None, lang=None, model_name=None, plan=None, provider=None, result=None, schema_context=None, sql_query=None, status_callback=None, user_query=None, valid_tables=None, **_extra):
    try:
        return _sp_sp_sp_run_agent_attempt_s2_b1(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

    except Exception as e:
        error_msg = sanitize_error(str(e), db_pass)
        result["logs"].append(f"❌ Lỗi thực thi SQL: {error_msg}")
        if attempt == 3:
            # Dừng an toàn thay vì bịa đặt bảng/cột thay thế khi truy vấn thiếu dữ liệu tương thích
            result["logs"].append("🛡️ [Schema Abstention Fallback] Dừng truy vấn an toàn do thiếu bảng/cột tương thích trong CSDL.")
            advisory_msg = (
                f"🛡️ **Dữ liệu không đủ thông tin để trả lời chính xác:** Cấu trúc CSDL hiện tại chưa có trường dữ liệu phù hợp với câu hỏi *\"{user_query}\"* "
                f"(chi tiết kỹ thuật: `{error_msg}`).\n\n"
                f"👉 Vui lòng chọn một trong các câu hỏi gợi ý tương thích bên dưới:"
                if lang != "en" else
                f"🛡️ **Insufficient data to answer accurately:** The connected database does not contain compatible columns/tables for *\"{user_query}\"* "
                f"(technical note: `{error_msg}`).\n\n"
                f"👉 Please try one of the schema-compatible suggestions below:"
            )
            result["explanation"] = advisory_msg
            result["df"] = None
            result["sql"] = sql_query
            result["error"] = None
            result["evaluator"] = {
                "verdict": "UNANSWERABLE_BLOCKED",
                "score": 0,
                "critique": error_msg,
                "details": {},
            }
            try:
                from server.analytics.heuristics import generate_starter_prompts
                from server.llm.datamate_bridge import build_legacy_unanswerable_followups
                fups = build_legacy_unanswerable_followups(valid_tables, lang=lang)
                if not fups:
                    fups = generate_starter_prompts(schema_context, is_en=(lang == "en"))[:4]
                result["followups"] = fups
            except Exception:
                pass
            return ("return", (result), sql_query)

        # Bắt lỗi 1146 / Table doesn't exist để tự động bơm danh sách bảng thực tế
        augmented_error = error_msg
        lowered_err = error_msg.lower()
        if "doesn't exist" in lowered_err or "1146" in lowered_err or "no such table" in lowered_err:
            try:
                valid_tables = get_table_names(engine)
                if valid_tables:
                    table_hint = ""
                    if "employees" in valid_tables and "salaries" in valid_tables:
                        table_hint = (
                            "\nLƯU Ý CSDL EMPLOYEES: CSDL này có bảng 'employees' (cột emp_no, first_name, last_name), "
                            "bảng 'salaries' (cột emp_no, salary, to_date), bảng 'departments', 'dept_emp', 'titles'. "
                            "TUYỆT ĐỐI KHÔNG có bảng 'people' hay 'products'!"
                        )
                    elif is_northwind_db:
                        table_hint = (
                            "\nLƯU Ý CSDL NORTHWIND: CSDL này có các bảng: `orders`, `order_details`, `products`, `customers`, `invoices`, `employees`, `suppliers`, `shippers`. "
                            "TUYỆT ĐỐI KHÔNG CÓ BẢNG 'sales', 'geo', 'payment', 'titles', 'salaries', 'dept_emp', 'departments' hay 'film'! "
                            "Trong Northwind, để lấy chức vụ/vị trí công việc, dùng cột `employees.job_title` (e.job_title)!"
                        )
                    augmented_error += (
                        f"\n\nNOTE: The table you referenced does not exist! "
                        f"Valid tables in this database are ONLY: {', '.join(valid_tables)}. {table_hint}\n"
                        f"Please strictly write SQL using ONLY these tables!"
                        if lang == "en" else
                        f"\n\nLƯU Ý ĐẶC BIỆT: Bảng bạn vừa gọi không tồn tại trong database này! "
                        f"Database này CHỈ CÓ CÁC BẢNG SAU: {', '.join(valid_tables)}. {table_hint}\n"
                        f"Hãy nhìn kỹ danh sách trên và viết lại SQL dùng đúng các bảng này!"
                    )
            except Exception:
                pass

        # Bắt lỗi 1054 / Unknown column để tự động sửa cột ảo giác (như d.to_date, o.city)
        if "1054" in lowered_err or "unknown column" in lowered_err or "no such column" in lowered_err:
            if is_northwind_db:
                if "o.city" in lowered_err or "orders.city" in lowered_err or "unknown column 'o.city'" in lowered_err or "unknown column 'city'" in lowered_err:
                    augmented_error += (
                        "\n\nLỖI CỘT 1054: Bảng 'orders' không có cột `city`! Cột thành phố giao hàng là `o.ship_city`!\n"
                        "Hoặc nếu lấy thành phố của khách hàng, JOIN bảng `customers c` và dùng `c.city`!"
                    )
                if "amount_due" in lowered_err:
                    augmented_error += (
                        "\n\nLỖI CỘT 1054: Cột `amount_due` nằm ở bảng `invoices i` (JOIN invoices i ON o.id = i.order_id)!"
                    )
            elif is_employees_db and ("d.to_date" in lowered_err or "departments.to_date" in lowered_err or "to_date" in lowered_err):
                augmented_error += (
                    "\n\nLỖI CỘT 1054 (Unknown column 'd.to_date'):\n"
                    "Bảng 'departments' CHỈ CÓ 2 CỘT: `dept_no` và `dept_name`! TUYỆT ĐỐI KHÔNG CÓ CỘT `to_date`!\n"
                    "- Khi câu hỏi so sánh Chức danh (Title) và Lương Nam/Nữ: BẮT BUỘC chỉ JOIN bảng `titles t` và `salaries s`:\n"
                    "  SELECT t.title AS Title, e.gender AS Gender, ROUND(AVG(s.salary), 2) AS AvgSalary\n"
                    "  FROM employees e\n"
                    "  JOIN titles t ON e.emp_no = t.emp_no\n"
                    "  JOIN salaries s ON e.emp_no = s.emp_no\n"
                    "  WHERE s.to_date = '9999-01-01' AND t.to_date = '9999-01-01'\n"
                    "  GROUP BY t.title, e.gender\n"
                    "  ORDER BY t.title, e.gender;\n"
                    "- TUYỆT ĐỐI KHÔNG JOIN bảng `departments`!"
                    if lang != "en" else
                    "\n\nERROR 1054: Table 'departments' ONLY has `dept_no` and `dept_name`! It does NOT have `to_date`! Do NOT join departments when querying titles!"
                )
            elif is_employees_db and ("de." in lowered_err or "dept_emp" in lowered_err):
                augmented_error += (
                    "\n\nLỖI CỘT 1054: Bảng 'dept_emp' (bí danh de) không tồn tại trong mệnh đề FROM (hoặc bạn đang nhầm giữa de và dm)!\n"
                    "- Khi truy vấn ban quản lý, dùng bảng `dept_manager dm` và dùng `COUNT(*)` để đếm tổng số!\n"
                    "  SELECT d.dept_name AS Department, SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) AS MaleManagers, SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) AS FemaleManagers, COUNT(*) AS TotalManagers, ROUND(SUM(CASE WHEN e.gender = 'M' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS MalePct, ROUND(SUM(CASE WHEN e.gender = 'F' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS FemalePct FROM dept_manager dm JOIN employees e ON dm.emp_no = e.emp_no JOIN departments d ON dm.dept_no = d.dept_no GROUP BY d.dept_name ORDER BY d.dept_name;"
                )
            elif is_employees_db and ("dept_name" in lowered_err or "dept_no" in lowered_err):
                augmented_error += (
                    "\n\nLỖI CỘT 1054: Cột `dept_name` chỉ có trong bảng `departments d`, và cột `dept_no` chỉ có trong `departments d` và `dept_emp de`!\n"
                    "Bảng 'salaries' và 'employees' KHÔNG CÓ cột dept_name hay dept_no! BẮT BUỘC phải JOIN qua `dept_emp de`:\n"
                    "FROM departments d\n"
                    "JOIN dept_emp de ON d.dept_no = de.dept_no AND de.to_date = '9999-01-01'\n"
                    "JOIN salaries s ON de.emp_no = s.emp_no AND s.to_date = '9999-01-01'\n"
                    "GROUP BY d.dept_no, d.dept_name;"
                )
            elif is_sakila_db:
                augmented_error += (
                    "\n\nLƯU Ý CSDL SAKILA: CSDL này không có cột `to_date`, không có bảng `sales`, `geo`, `products` hay `employees`!\n"
                    "Bảng thanh toán doanh thu là `payment` (cột `amount`, `payment_date`, `rental_id`, `customer_id`, `staff_id`).\n"
                    "Bảng thuê phim là `rental` (cột `rental_id`, `rental_date`, `inventory_id`, `customer_id`).\n"
                    "Hãy chỉ dùng các bảng tồn tại trong Sakila: payment, rental, film, inventory, category, film_category, actor, film_actor, customer, store, staff!"
                )

        # Bắt lỗi 1066 / Not unique table/alias để tự động hướng dẫn đổi bí danh
        if "1066" in lowered_err or "not unique table/alias" in lowered_err:
            if is_chocolates_db:
                augmented_error += (
                    f"\n\nLỖI TRÙNG BÍ DANH (1066 Not unique table/alias):\n"
                    f"Bạn đang gán trùng bí danh (ví dụ cùng dùng 'p' cho cả bảng 'people' và 'products')!\n"
                    f"BẮT BUỘC ĐỔI BÍ DANH:\n"
                    f"- Bảng 'people': dùng bí danh 'pe' (pe.Salesperson, pe.SPID, pe.Team)\n"
                    f"- Bảng 'products': dùng bí danh 'pr' (pr.Product, pr.PID, pr.Category)\n"
                    f"- Bảng 'sales': dùng bí danh 's' (s.Amount, s.SaleDate)\n"
                    f"- Bảng 'geo': dùng bí danh 'g' (g.Geo, g.GeoID)\n"
                    f"Hãy sửa lại câu SQL bằng các bí danh phân biệt rõ ràng này!"
                    if lang != "en" else
                    f"\n\nALIAS COLLISION ERROR (1066 Not unique table/alias):\n"
                    f"Duplicate alias in query. Use distinct aliases: 'pe' for people, 'pr' for products, 's' for sales, 'g' for geo."
                )

        # Bắt lỗi 1111 / Invalid use of group function
        if "1111" in lowered_err or "invalid use of group function" in lowered_err:
            augmented_error += (
                f"\n\nLỖI CÚ PHÁP 1111 (Invalid use of group function):\n"
                f"Bạn đang dùng hàm gộp MAX(), AVG(), SUM() trực tiếp trong mệnh đề WHERE!\n"
                f"Trong SQL, để lọc theo ngày gần nhất hoặc lương hiện tại:\n"
                f"- Hãy dùng điều kiện: WHERE s.to_date = '9999-01-01' AND de.to_date = '9999-01-01'\n"
                f"- Hoặc nếu dùng MAX trong WHERE, BẮT BUỘC bọc trong subquery: WHERE date_col = (SELECT MAX(date_col) FROM table_name)!"
                if lang != "en" else
                f"\n\nERROR 1111: Invalid use of group function in WHERE clause! Use subquery (SELECT MAX(...)) or use 'WHERE s.to_date = 9999-01-01'!"
            )

        # Bắt lỗi 1305 / FUNCTION TO_DATE does not exist
        if "1305" in lowered_err or "to_date does not exist" in lowered_err:
            augmented_error += (
                f"\n\nLỖI HÀM 1305: MySQL không có hàm TO_DATE()!\n"
                f"Các cột ngày tháng trong MySQL (from_date, to_date, hire_date) đã là kiểu DATE rồi, hãy so sánh trực tiếp (ví dụ: WHERE s.to_date = '9999-01-01')!"
                if lang != "en" else
                f"\n\nERROR 1305: MySQL does not have TO_DATE() function. Columns are already DATE type, use direct comparison!"
            )

        # Bắt lỗi 1054 / Unknown column để tự động chỉ ra tên cột chuẩn xác
        if "1054" in lowered_err or "unknown column" in lowered_err or "no such column" in lowered_err:
            col_m = re.search(r"unknown column '([^']+)'", lowered_err)
            bad_col = col_m.group(1) if col_m else "tên cột"
            augmented_error += (
                f"\n\nLƯU Ý CỘT KHÔNG TỒN TẠI: Cột '{bad_col}' không tồn tại trong CSDL!\n"
                f"- Nếu là 's.saleDate', 'saleDate' hoặc 'cs.GeoID' trong CTE 'country_sales': TUYỆT ĐỐI CẤM DÙNG CTE (`WITH ...`)! BẮT BUỘC bỏ hoàn toàn CTE và viết SELECT trực tiếp phẳng: `SELECT DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month, g.Geo AS Country, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID GROUP BY Month, Country ORDER BY Month ASC, TotalSales DESC`!\n"
                f"- Nếu là 'e.dept_no' hoặc 's.dept_no': Bảng employees và salaries KHÔNG có cột dept_no! BẮT BUỘC JOIN qua bảng trung gian dept_emp: FROM salaries s JOIN dept_emp de ON s.emp_no = de.emp_no JOIN departments d ON de.dept_no = d.dept_no.\n"
                f"- Nếu là 'p.Salesperson' hoặc 'pr.Salesperson': Cột 'Salesperson' nằm ở bảng 'people' (pe.Salesperson), KHÔNG nằm ở 'products'! Hãy bỏ cột này nếu câu hỏi không hỏi nhân viên, hoặc JOIN với 'people pe ON s.SPID = pe.SPID' và dùng 'pe.Salesperson'.\n"
                f"- Nếu là 'ProductCost_per_box': Cột chi phí trong bảng products là 'Cost_per_box'.\n"
                f"- Nếu là 'p.Product' trong subquery/CTE 'monthly_sales': Bảng 'monthly_sales' không có bí danh 'p'! Hãy bỏ hoàn toàn CTE (WITH ...) và viết SELECT ... FROM products pr JOIN sales s JOIN geo g phẳng đơn giản!\n"
                f"- Nếu lọc quốc gia 'Australia', 'India', 'USA': BẮT BUỘC dùng 'g.Geo = Australia' (cột Geo chứa tên nước, không phải Region)!\n"
                f"Hãy sửa lại câu SQL dùng đúng các cột có thật trong Schema ở trên!"
                if lang != "en" else
                f"\n\nCOLUMN ERROR: Column '{bad_col}' does not exist!\n"
                f"- If 's.saleDate' or 'cs.GeoID' in CTE: Drop CTE completely and use direct flat SELECT: `SELECT DATE_FORMAT(s.SaleDate, '%Y-%m') AS Month, g.Geo AS Country, SUM(s.Amount) AS TotalSales FROM sales s JOIN geo g ON s.GeoID = g.GeoID GROUP BY Month, Country ORDER BY Month ASC`!\n"
                f"- If 'dept_no' on employees/salaries: Join through intermediate table 'dept_emp'!\n"
                f"- If 'Salesperson': 'Salesperson' belongs to 'people' (pe.Salesperson), NOT 'products'! Drop it or JOIN with people.\n"
                f"- If 'ProductCost_per_box': The column is 'Cost_per_box'.\n"
                f"- If 'monthly_sales': Drop CTE and write a flat SELECT query.\n"
                f"- For Country: Use 'g.Geo = Australia'.\n"
                f"Please use exact column names from the Schema above!"
            )

        fix_prompt = build_fix_prompt(
            schema_context, dialect, user_query, sql_query, augmented_error, lang=lang
        )
        fixed_sql, _ = call_llm(client, provider, model_name, fix_prompt)
        abst_fix5 = _maybe_abstain_response(fixed_sql or "")
        if abst_fix5 is not None:
            return ("return", (abst_fix5), sql_query)
        sql_query = clean_sql_query(fixed_sql) if fixed_sql else sql_query
    return _sp_sp_run_agent_attempt_s3(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

