from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

class _DataMatePromptMixin:
    def _build_sql_prompt(
        self,
        question: str,
        as_of_date: str,
        knowledge: WorkspaceKnowledge,
        analysis: QuestionAnalysis,
        temporal_summary: str,
        entity_matches: Sequence[Tuple[str, str, str]],
        probe_context: str = "",
        prefer_python: bool = False,
        force_python_first: bool = False,
        retraction_note: Optional[str] = None,
    ) -> Tuple[str, str]:
        system_prompt = _select_rulebook_prompt(
            question,
            as_of_date,
            knowledge,
            analysis,
            entity_matches=entity_matches,
        )

        ent_text = (
            "\n".join(f"- {t}.{c} = {v!r}" for t, c, v in entity_matches)
            if entity_matches
            else "(Không phát hiện tên riêng cố định; dùng NORM_VN(...) nếu cần lọc chuỗi tiếng Việt)"
        )
        readme_text = _compact_readme_for_prompt(knowledge.workspace.readme_text)
        type_guide = f"Kiểu đáp án kỳ vọng: `{analysis.expected_type}`"
        if analysis.expected_type == "date":
            type_guide += f" (format `{'YYYY-MM' if analysis.date_granularity == 'month' else 'YYYY-MM-DD'}`)"
        elif analysis.expected_type == "percent":
            type_guide += " (trả số phần trăm * 100.0, ví dụ 12.45 chứ không phải 0.1245)"
        elif analysis.expected_type == "table":
            type_guide += " (SQL trả đúng 2+ cột theo thứ tự: tên đối tượng trước, số đo sau)"
        elif analysis.expected_type == "list":
            if analysis.is_list_unit_pair:
                type_guide += " (SQL trả 1 dòng 2 cột: [nguyên, lẻ])"
            else:
                type_guide += " (Nếu hỏi danh sách đối tượng như thuốc/món/sản phẩm/khách hàng/kênh theo chỉ số doanh thu/số lượng/công nợ: SQL BẮT BUỘC trả 2 cột gồm cột tên đối tượng VÀ cột chỉ số tổng hợp đi kèm như ROUND_HALF_UP(SUM(doanh_thu), 0) AS tong_doanh_thu; nếu hỏi danh mục thuần túy thì lấy từ bảng danh mục kèm cột mô tả/đơn giá; HOẶC 1 dòng nhiều cột nếu hỏi 2-3 con số)"
        elif analysis.expected_type == "string":
            type_guide += " (Nếu tìm đối tượng theo chỉ số doanh thu/số lượng/công nợ: SQL BẮT BUỘC trả 2 cột gồm cột tên đối tượng trước và cột chỉ số tổng hợp sau)"
        elif analysis.expected_type == "boolean":
            type_guide += " (SQL trả 1 hoặc 0)"

        effective_temp_summary = format_effective_temporal_summary(temporal_summary, as_of_date, analysis)
        focused_schema = build_focused_schema_prompt(question, knowledge, entity_matches, max_full_tables=8)

        norm_clean = normalize_vn_question(question)
        q_block = question
        if norm_clean and norm_clean != norm_vn(question):
            q_block = f"{question}\n- Ý định đã chuẩn hóa: {norm_clean}"

        extra_blocks: List[str] = []
        if retraction_note:
            extra_blocks.append(f"### ĐÍNH CHÍNH CÂU HỎI\n{retraction_note}")
        if probe_context:
            extra_blocks.append(f"### DỮ LIỆU THỰC TẾ THÁM HIỂM TỰ ĐỘNG (PROBE)\n{probe_context}")
        if force_python_first and self.config.enable_python_sandbox:
            extra_blocks.append(
                "### BẮT BUỘC DÙNG PYTHON SANDBOX (MA TRẬN NGÀY / Ô GHÉP / FIFO / TARIFF)\n"
                "Dữ liệu/nghiệp vụ bài toán này KHÔNG phù hợp SQL thuần (ví dụ ma trận 31 cột ngày `1..31`, ô ghép `'527k + 338000'`, FIFO/bậc thang). "
                "HÃY VIẾT PYTHON SANDBOX NGAY: trả JSON duy nhất `{\"status\": \"ok\", \"python\": \"...\"}` (KHÔNG viết SQL thuần thay thế trừ khi bảng hoàn toàn phẳng).\n"
                "Biến & hàm có sẵn: `query_df(sql)` -> `pd.DataFrame`, `sum_compound_vn_nums(x)`, `parse_vn_num(x)`, `round_half_up(v, d)`, `norm_vn(s)`, `pd`, `re`, `Decimal`, `ROUND_HALF_UP`.\n"
                "Ví dụ mẫu:\n"
                "```python\n"
                "df = query_df('SELECT * FROM \"<ten_bang>\"')\n"
                "# ... xử lý bằng pandas / sum_compound_vn_nums / parse_vn_num ...\n"
                "result = round_half_up(val, 0)\n"
                "```"
            )
        elif prefer_python and self.config.enable_python_sandbox:
            extra_blocks.append(
                "### TUỲ CHỌN PYTHON SANDBOX (KHUYÊN DÙNG CHO BÀI TOÁN PHỨC TẠP / MA TRẬN / Ô GHÉP)\n"
                "Bài toán này có dấu hiệu phức tạp cho SQL thuần (ma trận nhiều cột ngày, ô ghép `'527k + 338000'`, FIFO, chênh lệch chỉ số giữa các tháng). "
                "Bạn CÓ THỂ trả JSON `{\"status\": \"ok\", \"python\": \"...\"}` (gán kết quả cuối vào biến `result`), "
                "dùng sẵn `query_df(sql)` (trả về pandas DataFrame), `sum_compound_vn_nums(s)`, `parse_vn_num(s)`, `round_half_up(v, d)`, `norm_vn(s)`, `Decimal`, `ROUND_HALF_UP`, `pd`, `re`."
            )
        if self.config.max_probe_steps > 0:
            extra_blocks.append(
                "### THÁM HIỂM THÊM NẾU CẦN\n"
                "Nếu chưa chắc giá trị chuỗi hoặc cấu trúc dòng, có thể trả trước JSON `{\"status\": \"probe\", \"probe_sql\": \"SELECT ... LIMIT 10\"}` (tối đa 1 lượt)."
            )
        extra_str = ("\n\n" + "\n\n".join(extra_blocks)) if extra_blocks else ""

        user_prompt = (
            f"### CÂU HỎI\n{q_block}\n\n"
            f"### {type_guide}\n\n"
            f"### MỐC THỜI GIAN ĐÃ PHÂN GIẢI\n{effective_temp_summary}\n\n"
            f"### GIÁ TRỊ KHỚP TRONG CSDL\n{ent_text}"
            f"{extra_str}\n\n"
            f"### README SHOP\n{readme_text}\n\n"
            f"### LƯỢC ĐỒ SQLITE\n{focused_schema}\n"
        )
        return system_prompt, user_prompt

    def _build_repair_prompt(
        self,
        question: str,
        bad_sql: str,
        reason: str,
        knowledge: WorkspaceKnowledge,
        temporal_summary: str = "",
        include_full_schema: bool = True,
        escalate_to_python: bool = False,
        entity_matches: Sequence[Tuple[str, str, str]] = (),
    ) -> str:
        if len(knowledge.workspace.tables) > 6 or len(knowledge.schema_prompt or "") > 7500:
            schema_block = build_focused_schema_prompt(
                question,
                knowledge,
                entity_matches=entity_matches,
                max_full_tables=6,
                max_chars=7500,
            )
        else:
            schema_block = knowledge.schema_prompt if include_full_schema else knowledge.semantic_summary
        temp_block = f"Mốc thời gian:\n{temporal_summary}\n\n" if temporal_summary else ""
        tables = list(knowledge.workspace.tables.values())
        bad_low = (bad_sql or "").lower()
        referenced_tables = [
            t for t in tables if re.search(rf"\b{re.escape(t.table_name.lower())}\b", bad_low)
        ]
        tbl_by_low = {t.table_name.lower(): t for t in tables}
        alias_to_table: Dict[str, str] = {}
        _sql_kw_skip = {"on", "where", "left", "right", "inner", "outer", "cross", "join", "group", "order", "limit", "having", "union", "set", "as"}
        for m_al in re.finditer(
            r"\b(?:from|join)\s+(?:\"([^\"]+)\"|`([^`]+)`|([a-zA-Z0-9_]+))(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
            bad_sql or "",
            re.IGNORECASE,
        ):
            t_raw = (m_al.group(1) or m_al.group(2) or m_al.group(3) or "").strip()
            al = (m_al.group(4) or "").strip()
            if t_raw.lower() in tbl_by_low:
                real_name = tbl_by_low[t_raw.lower()].table_name
                alias_to_table[t_raw.lower()] = real_name
                if al and al.lower() not in _sql_kw_skip:
                    alias_to_table[al.lower()] = real_name

        joined_table_names = {v.lower() for v in alias_to_table.values()}

        def _suggest_join_sql(target_tbl_name: str) -> str:
            tgt = next((t for t in tables if t.table_name.lower() == target_tbl_name.lower()), None)
            if tgt is None:
                return ""
            tgt_cols = [getattr(c, "sql_name", str(c)) for c in tgt.columns]
            tgt_set = set(tgt_cols)
            src_candidates = [t for t in tables if t.table_name.lower() in joined_table_names and t.table_name.lower() != tgt.table_name.lower()]
            if not src_candidates:
                src_candidates = [t for t in referenced_tables if t.table_name.lower() != tgt.table_name.lower()]
            if not src_candidates:
                src_candidates = [t for t in tables if t.table_name.lower() != tgt.table_name.lower()]
            suggestions = []
            for src in src_candidates:
                src_cols = [getattr(c, "sql_name", str(c)) for c in src.columns]
                common = [c for c in src_cols if c in tgt_set and c not in {"ngay", "thang", "nam", "ghi_chu", "trang_thai"}]
                if not common:
                    common = [c for c in src_cols if c in tgt_set]
                if not common:
                    continue
                common.sort(key=lambda c: (0 if c.startswith(("ma_", "id", "ten_")) else 1))
                key = common[0]
                t_ref = f'"{tgt.table_name}"' if (" " in tgt.table_name or "-" in tgt.table_name) else tgt.table_name
                s_ref = f'"{src.table_name}"' if (" " in src.table_name or "-" in src.table_name) else src.table_name
                suggestions.append(f"JOIN {t_ref} ON {s_ref}.{key} = {t_ref}.{key}")
            if not suggestions and knowledge.join_graph:
                src_names = {s.table_name.lower() for s in src_candidates}
                tgt_l = tgt.table_name.lower()
                for edge in knowledge.join_graph:
                    m_e = re.match(
                        r"^\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)",
                        edge,
                    )
                    if m_e:
                        t1, c1, t2, c2 = m_e.group(1), m_e.group(2), m_e.group(3), m_e.group(4)
                        if t1.lower() == tgt_l and (not src_names or t2.lower() in src_names):
                            suggestions.append(f"LEFT JOIN {t1} ON NORM_VN({t2}.{c2}) = NORM_VN({t1}.{c1})")
                            break
                        if t2.lower() == tgt_l and (not src_names or t1.lower() in src_names):
                            suggestions.append(f"LEFT JOIN {t2} ON NORM_VN({t1}.{c1}) = NORM_VN({t2}.{c2})")
                            break
                    elif tgt_l in edge.lower():
                        suggestions.append(edge)
                        break
            if not suggestions:
                return ""
            return "Gợi ý JOIN tự động: `" + suggestions[0] + "`\n"

        repair_hints = []
        m_missing_tbl = re.search(r"no such table:\s*[\"`']?([a-zA-Z0-9_. ]+?)[\"`']?(?:\s*$|;|\))", reason or "", re.IGNORECASE)
        if m_missing_tbl:
            bad_tbl = m_missing_tbl.group(1).strip()
            valid_tbls = [f'"{t.table_name}"' if (" " in t.table_name or "-" in t.table_name) else t.table_name for t in tables]
            tbl_cols_lines = []
            for t in tables[:12]:
                disp_t = f'"{t.table_name}"' if (" " in t.table_name or "-" in t.table_name) else t.table_name
                cols_s = ", ".join(getattr(c, "sql_name", str(c)) for c in t.columns)
                tbl_cols_lines.append(f"- `{disp_t}` ({cols_s})")
            repair_hints.append(
                f"Cảnh báo bảng sai: Bảng `{bad_tbl}` KHÔNG TỒN TẠI! "
                f"CHỈ ĐƯỢC DÙNG đúng tên bảng sau (đặt trong ngoặc kép đôi `\"...\"` nếu có khoảng trắng): {', '.join(f'`{n}`' for n in valid_tbls)}.\n"
                + "\n".join(tbl_cols_lines)
            )

        m_join_req = re.search(r"Hãy\s+[`'\"]?JOIN\s+[`'\"]?([a-zA-Z0-9_]+)[`'\"]?", reason or "", re.IGNORECASE)
        if m_join_req:
            auto_join = _suggest_join_sql(m_join_req.group(1).strip())
            if auto_join:
                repair_hints.append(
                    f"Cảnh báo thiếu liên kết bảng: Câu SQL cần giữ nguyên điều kiện lọc bằng cách nối bảng.\n{auto_join.strip()}"
                )

        m_missing = re.search(r"no such column:\s*([a-zA-Z0-9_.]+)", reason or "", re.IGNORECASE)
        if m_missing:
            missing_col = m_missing.group(1)
            join_hint = ""
            resolved_prefix_tbl = None
            if "." in missing_col:
                tbl_prefix, bare_col = missing_col.split(".", 1)
                tbl_prefix = tbl_prefix.strip()
                bare_col = bare_col.strip()
                resolved_prefix_tbl = alias_to_table.get(tbl_prefix.lower(), tbl_prefix)
                owner_cols = [
                    t for t in tables
                    if any(getattr(c, "sql_name", str(c)).lower() == bare_col.lower() for c in t.columns)
                ]
                if any(t.table_name.lower() == resolved_prefix_tbl.lower() for t in tables):
                    if resolved_prefix_tbl.lower() not in joined_table_names:
                        auto_join = _suggest_join_sql(resolved_prefix_tbl)
                        join_hint = (
                            f"CHÚ Ý: Bảng `{resolved_prefix_tbl}` CÓ tồn tại trong CSDL nhưng CHƯA ĐƯỢC `JOIN` trong `FROM`! "
                            f"Hãy thêm `JOIN` và GIỮ NGUYÊN điều kiện lọc thay vì xóa điều kiện lọc.\n"
                            + auto_join
                        )
                    else:
                        owner_names = [ot.table_name for ot in owner_cols]
                        join_hint = (
                            f"CHÚ Ý: Alias `{tbl_prefix}` trỏ tới bảng `{resolved_prefix_tbl}`, nhưng bảng `{resolved_prefix_tbl}` KHÔNG CÓ cột `{bare_col}`!\n"
                        )
                        if owner_names:
                            join_hint += f"-> Cột `{bare_col}` thực chất nằm ở bảng: {', '.join(f'`{n}`' for n in owner_names)}.\n"
                        rel_edges = [
                            e for e in (knowledge.join_graph or [])
                            if resolved_prefix_tbl.lower() in e.lower() or any(on.lower() in e.lower() for on in owner_names)
                        ]
                        if rel_edges:
                            join_hint += "Liên kết khoá đúng giữa các bảng: " + "; ".join(f"`{e}`" for e in rel_edges[:4]) + "\n"
            else:
                owner_tables = [
                    t for t in tables
                    if any(getattr(c, "sql_name", str(c)).lower() == missing_col.lower() for c in t.columns)
                    and t not in referenced_tables
                ]
                for ot in owner_tables[:1]:
                    auto_join = _suggest_join_sql(ot.table_name)
                    if auto_join:
                        join_hint += (
                            f"CHÚ Ý: Cột `{missing_col}` nằm ở bảng `{ot.table_name}` chưa được `JOIN`!\n"
                            + auto_join
                        )
            target_prefix_low = (resolved_prefix_tbl or "").lower()
            matched_tables = [
                f"- Bảng `{t.table_name}` CHỈ CÓ các cột: {', '.join(getattr(c, 'sql_name', str(c)) for c in t.columns)}"
                for t in tables
                if t in referenced_tables or (
                    "." in missing_col and t.table_name.lower() == target_prefix_low
                )
            ]
            if not matched_tables:
                matched_tables = [
                    f"- Bảng `{t.table_name}`: {', '.join(getattr(c, 'sql_name', str(c)) for c in t.columns)}"
                    for t in tables[:10]
                ]
            bare_check = missing_col.split(".", 1)[-1].strip().lower()
            exists_anywhere = any(
                getattr(c, "sql_name", str(c)).lower() == bare_check
                for t in tables
                for c in t.columns
            )
            drop_clause_hint = (
                f"\nBẮT BUỘC: Cột `{missing_col}` KHÔNG tồn tại ở bất kỳ bảng nào trong CSDL này — "
                f"hãy XÓA HOÀN TOÀN điều kiện lọc/biểu thức dùng `{missing_col}` khỏi câu SQL "
                "(hoặc thay bằng tên cột có thật trong danh sách trên)!"
                if not exists_anywhere
                else ""
            )
            repair_hints.append(
                f"Cảnh báo cột sai: `{missing_col}` KHÔNG tồn tại trong cấu trúc hiện tại!\n"
                + join_hint
                + "\n".join(matched_tables)
                + drop_clause_hint
                + "\nNếu bảng chỉ có cột số lượng và đơn giá (`so_luong*` * `gia*`), hãy tự nhân 2 cột đó thay vì gọi cột không tồn tại."
            )
        col_hint = ("\n\n".join(repair_hints) + "\n\n") if repair_hints else ""
        if entity_matches and re.search(r"0\s+dòng|NULL|rỗng", reason or "", re.IGNORECASE):
            ent_lines = ", ".join(f"`{t}.{c} = {v!r}`" for t, c, v in entity_matches[:5])
            col_hint += f"Gợi ý giá trị khớp thực tế trong CSDL (ưu tiên `NORM_VN(...)` khi so sánh chuỗi): {ent_lines}\n"
            if knowledge.join_graph:
                opt_edges = [e for e in knowledge.join_graph if "LEFT JOIN" in e]
                if opt_edges:
                    col_hint += "Lưu ý JOIN danh bạ: " + "; ".join(opt_edges[:3]) + "\n"
            col_hint += "\n"
        norm_clean = normalize_vn_question(question)
        q_disp = f"{question} (ý định chuẩn hóa: {norm_clean})" if norm_clean and norm_clean != norm_vn(question) else question
        is_prev_py = (bad_sql or "").lstrip().startswith("-- [PYTHON_SANDBOX]")
        lang_tag = "python" if is_prev_py else "sql"
        allow_py_repair = (
            (is_prev_py or escalate_to_python or should_prefer_python_sandbox(question, knowledge))
            and self.config.enable_python_sandbox
        )
        out_fmt_hint = (
            'trả về JSON duy nhất: {"status": "ok", "python": "..."} '
            '(hoặc {"status": "ok", "sql": "SELECT ..."})'
            if allow_py_repair
            else 'trả về JSON duy nhất: {"status": "ok", "sql": "SELECT ..."}'
        )
        py_escalation_block = ""
        if escalate_to_python and self.config.enable_python_sandbox and not is_prev_py:
            py_escalation_block = (
                "\nGỢI Ý PYTHON SANDBOX (NẾU SQL TIẾP TỤC KHÓ): Bạn CÓ THỂ viết script Python an toàn qua "
                'JSON `{"status": "ok", "python": "df = query_df(\'SELECT * FROM ...\')\\n...\\nresult = ..."}` '
                "dùng sẵn `query_df`, `pd`, `sum_compound_vn_nums`, `parse_vn_num`, `round_half_up`, `norm_vn`.\n"
            )
        return (
            f"Lần chạy trước bị lỗi hoặc vi phạm nghiệp vụ/trả kết quả không hợp lệ.\n"
            f"Câu hỏi gốc: {q_disp}\n"
            f"Code/SQL lỗi:\n```{lang_tag}\n{bad_sql}\n```\n"
            f"Thông báo: {reason}\n\n"
            f"{col_hint}"
            f"{py_escalation_block}"
            f"{temp_block}"
            f"Tham khảo lược đồ & quy ước dưới đây để sửa:\n"
            f"{schema_block}\n\n"
            f"Hãy SỬA LẠI đúng tên bảng và cột trong lược đồ trên (tên bảng có khoảng trắng phải đặt trong ngoặc kép `\"...\"`) và {out_fmt_hint}.\n"
            f'LƯU Ý BẮT BUỘC: CSDL ĐÃ CÓ ĐỦ DỮ LIỆU CHO CÂU HỎI NÀY — TUYỆT ĐỐI KHÔNG đổi sang `{{"status": "unanswerable"}}` khi đang sửa lỗi SQL! '
            f'Hãy `JOIN` / `LEFT JOIN` đúng bảng liên kết và xuất `{{"status": "ok", "sql": "SELECT ..."}}`.'
        )

