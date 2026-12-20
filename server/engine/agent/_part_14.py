from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def _coerce_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(str(val).strip())
    except ValueError:
        return None


def format_sql_result(
    sql_res: SQLExecutionResult,
    analysis: QuestionAnalysis,
    question: str,
) -> Optional[Dict[str, Any]]:
    """Deterministically convert SQL execution result rows into strict DataMate JSON format."""
    if not sql_res.ok or not sql_res.rows:
        return None

    rows = sql_res.rows
    cols = sql_res.columns
    etype = analysis.expected_type

    # Handle table format
    if etype == "table":
        if len(cols) < 2:
            return None
        out_cols = analysis.expected_table_cols if (analysis.expected_table_cols and len(cols) == 2) else cols
        norm_rows: List[List[Any]] = []
        for row in rows:
            cleaned_row: List[Any] = []
            for idx, cell in enumerate(row):
                if cell is None:
                    return None
                if idx == 0:
                    cleaned_row.append(normalize_nfc(str(cell)))
                else:
                    num = _coerce_float(cell)
                    if num is None:
                        cleaned_row.append(normalize_nfc(str(cell)))
                    else:
                        cleaned_row.append(round_half_up(num, 0) if abs(num - round(num)) < 1e-6 or analysis.money_like else round(num, 2))
            norm_rows.append(cleaned_row)
        return {"type": "table", "answer": {"columns": list(out_cols), "rows": norm_rows}}

    # Handle list format
    if etype == "list":
        values: List[Any] = []
        qn_fmt = normalize_vn_question(question)
        wants_tuple = bool(
            len(cols) >= 3
            or re.search(r"(?:lan\s+luot|theo\s+thu\s+tu|hai\s+so|ba\s+so|ghi\s+\d+\s+so)", qn_fmt)
        )
        if len(cols) == 1:
            values = [r[0] for r in rows]
        elif len(rows) == 1 and len(cols) >= 2 and (not isinstance(rows[0][0], str) or wants_tuple):
            values = list(rows[0])
        else:
            # Multi-row ranking where SQL included metric column: take first column (label) if strings expected
            values = [r[0] for r in rows]

        if any(v is None for v in values):
            return None

        cleaned_list: List[Any] = []
        for v in values:
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                cleaned_list.append(round_half_up(v, 0) if (analysis.money_like or analysis.is_list_unit_pair or float(v).is_integer()) else round(float(v), 2))
            else:
                cleaned_list.append(normalize_nfc(str(v)))
        return {"type": "list", "answer": cleaned_list}

    # Scalar expectations require 1x1 cleanly resolved value
    if len(rows) == 1 and len(cols) == 1:
        val = rows[0][0]
        if val is None:
            return None

        if etype == "boolean":
            if isinstance(val, bool):
                return {"type": "boolean", "answer": val}
            if isinstance(val, (int, float)):
                return {"type": "boolean", "answer": bool(int(val))}
            s = str(val).strip().lower()
            if s in ("true", "1", "yes", "co", "có", "tang", "đúng"):
                return {"type": "boolean", "answer": True}
            if s in ("false", "0", "no", "khong", "không", "giam", "sai"):
                return {"type": "boolean", "answer": False}
            return None

        if etype == "date":
            s_raw = str(val).strip()
            if analysis.date_granularity == "month" and re.match(r"^\d{4}-\d{2}$", s_raw):
                return {"type": "date", "answer": s_raw}
            iso, _ = parse_date_value(s_raw)
            if iso:
                return {"type": "date", "answer": iso[:7] if analysis.date_granularity == "month" else iso}
            return None

        if etype == "string":
            return {"type": "string", "answer": normalize_nfc(str(val))}

        if etype == "percent":
            num = _coerce_float(val)
            if num is None:
                return None
            return {"type": "percent", "answer": round(num, 2)}

        if etype == "number":
            num = _coerce_float(val)
            if num is None:
                return None
            if analysis.money_like or abs(num - round(num)) < 1e-6:
                return {"type": "number", "answer": round_half_up(num, 0)}
            return {"type": "number", "answer": round(num, 2)}

    # Top-1 helper: 1 row with [label, metric] when string/date expected
    if len(rows) == 1 and len(cols) >= 2 and etype in ("string", "date"):
        first = rows[0][0]
        if first is None:
            return None
        if etype == "string":
            return {"type": "string", "answer": normalize_nfc(str(first))}
        iso, _ = parse_date_value(first)
        if iso:
            return {"type": "date", "answer": iso[:7] if analysis.date_granularity == "month" else iso}

    return None


def _check_subquery_column_capture(sql: str, knowledge: WorkspaceKnowledge) -> Optional[str]:
    """
    Detect silent SQLite outer-column capture inside `IN (SELECT col FROM tbl)` where `col` does not
    belong to `tbl` (prevents slow correlated full scans / timeouts and false 100%-match bugs).
    """
    if not sql:
        return None
    tbl_cols_map = {
        tname.lower(): {getattr(c, "sql_name", str(c)).lower() for c in tp.columns}
        for tname, tp in knowledge.workspace.tables.items()
    }
    raw_tbl_cols = {
        tname.lower(): [getattr(c, "sql_name", str(c)) for c in tp.columns]
        for tname, tp in knowledge.workspace.tables.items()
    }
    for m in re.finditer(
        r"\b(?:not\s+)?in\s*\(\s*select\s+(?:distinct\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\s+from\s+[`\"']?([a-zA-Z_][a-zA-Z0-9_]*)[`\"']?\b",
        sql,
        re.IGNORECASE,
    ):
        sub_col = m.group(1)
        sub_tbl = m.group(2)
        st_low = sub_tbl.lower()
        if st_low not in tbl_cols_map:
            continue
        if sub_col.lower() not in tbl_cols_map[st_low]:
            join_hints = [e for e in (knowledge.join_graph or []) if st_low in e.lower()]
            j_str = f" Liên kết khoá gợi ý: `{'; '.join(join_hints[:3])}`." if join_hints else ""
            cols_str = ", ".join(raw_tbl_cols[st_low][:12])
            return (
                f"LỖI CỘT SUBQUERY (`{sub_col}` KHÔNG thuộc bảng `{sub_tbl}` trong `IN (SELECT {sub_col} FROM {sub_tbl})`): "
                f"Bảng `{sub_tbl}` chỉ có các cột: {cols_str}! "
                f"SQLite tự tham chiếu nhầm ra bảng ngoài gây chậm/sai. Hãy viết lại bằng `JOIN` theo đúng tên cột khoá thật!{j_str}"
            )
    return None


def should_prefer_python_sandbox(question: str, knowledge: WorkspaceKnowledge) -> bool:
    """Detect stateful algorithms, wide day matrices, compound cells, or tariff diffs suited for Python."""
    qn = normalize_vn_question(question)
    if re.search(
        r"\b(?:fifo|toa\s+cu\s+nhat|tra\s+bot\s+goc|lai\s+cam\s+do|xep\s+loai\s+hoc\s+luc|hoc\s+luc|"
        r"hanh\s+kiem|lam\s+tron.*30\s*phut|ca\s+(?:dem|qua\s+dem)|so\s+buoi\s+bo)\b",
        qn,
    ):
        return True
    q_toks = set(re.findall(r"[a-z0-9]+", qn))
    for tname, tp in knowledge.workspace.tables.items():
        if tp.row_count <= 0 or not tp.notes:
            continue
        notes_str = " ".join(tp.notes)
        relevant = len(knowledge.workspace.tables) <= 6 or bool(
            set(re.split(r"[^a-z0-9]+", tname.lower())) & q_toks
        )
        if "compound_cols=" in notes_str and relevant:
            return True
        if "wide_day_matrix=true" in notes_str and (
            relevant or re.search(r"\b(?:cham\s+cong|nghi\s+phep|di\s+lam|vang|ca\s+lam|tang\s+ca)\b", qn)
        ):
            return True
        if re.search(r"\d+[.,]\d+\s*đ/(?:so|số|khoi|khối)", notes_str, re.I) and re.search(
            r"\b(?:tien\s+dien|tien\s+nuoc|so\s+dien|so\s+nuoc)\b", qn
        ):
            return True
    return False


def _is_strong_python_first_candidate(question: str, knowledge: WorkspaceKnowledge) -> bool:
    """
    Strictly select queries where SQLite routinely fails (FIFO/stateful rules, compound '527k + 338000'
    cells, 31-column attendance matrices, or tiered utility meter diffs) for Python-First Attempt 0.
    """
    qn = normalize_vn_question(question)
    if re.search(
        r"\b(?:fifo|toa\s+cu\s+nhat|tra\s+bot\s+goc|lai\s+cam\s+do|xep\s+loai\s+hoc\s+luc|lam\s+tron.*30\s*phut|ca\s+(?:dem|qua\s+dem))\b",
        qn,
    ):
        return True
    q_toks = set(re.findall(r"[a-z0-9]+", qn))
    for tname, tp in knowledge.workspace.tables.items():
        if tp.row_count <= 0 or not tp.notes:
            continue
        notes_str = " ".join(tp.notes)
        relevant = len(knowledge.workspace.tables) <= 6 or bool(
            set(re.split(r"[^a-z0-9]+", tname.lower())) & q_toks
        )
        if "compound_cols=" in notes_str and relevant:
            return True
        if "wide_day_matrix=true" in notes_str and (
            relevant or re.search(r"\b(?:cham\s+cong|nghi\s+phep|di\s+lam|vang|ca\s+lam|tang\s+ca)\b", qn)
        ):
            return True
        if re.search(r"\d+[.,]\d+\s*đ/(?:so|số|khoi|khối)", notes_str, re.I) and re.search(
            r"\b(?:tien\s+dien|tien\s+nuoc|so\s+dien|so\s+nuoc)\b", qn
        ):
            return True
    return False


def is_false_llm_unanswerable(
    question: str,
    reason: str,
    knowledge: WorkspaceKnowledge,
    had_sql_attempt: bool = False,
) -> Optional[str]:
    """Detect when an LLM wrongly returns status='unanswerable' despite answerable tables/columns/joins."""
    if not knowledge or not getattr(knowledge, "workspace", None):
        return None
    if check_out_of_scope_or_irrelevant(question, knowledge) is not None:
        return None

    tables_dict = getattr(knowledge.workspace, "tables", None) or {}
    col_owners: Dict[str, List[str]] = {}
    for tname, tp in tables_dict.items():
        if int(getattr(tp, "row_count", 0) or 0) <= 0:
            continue
        for c in getattr(tp, "columns", []) or []:
            cn = getattr(c, "sql_name", str(c))
            col_owners.setdefault(cn.lower(), []).append(f"{tname}.{cn}")

    r_text = reason or ""
    mentioned_cols = re.findall(
        r"(?:cột|cot|trường|truong|field)\s+[`'\"«]?([a-zA-Z_][a-zA-Z0-9_]*)[`'\"»]?",
        r_text,
        re.IGNORECASE,
    )
    found_locations: List[str] = []
    for mc in mentioned_cols:
        owners = col_owners.get(mc.lower())
        if owners:
            found_locations.append(f"`{mc}` CÓ tại {', '.join(f'`{o}`' for o in owners[:3])}")

    an = classify_expected_type(question)
    em_spec = build_entity_and_metric_listing_sql_spec(question, knowledge, an)
    looks_schema_excuse = bool(
        re.search(r"không\s+có\s+cột|không\s+tồn\s+tại|không\s+đủ|missing\s+column", r_text, re.IGNORECASE)
    )
    if not (had_sql_attempt or found_locations or (em_spec is not None and looks_schema_excuse)):
        return None

    hints: List[str] = []
    if found_locations:
        hints.append("; ".join(found_locations))
    if knowledge.join_graph:
        hints.append("Liên kết JOIN có sẵn: " + "; ".join(f"`{e}`" for e in knowledge.join_graph[:5]))
    if em_spec and em_spec.get("suggested_sql"):
        hints.append("Mẫu SQL tham chiếu:\n```sql\n" + em_spec["suggested_sql"] + "\n```")
    if not hints:
        hints.append("Kiểm tra kỹ danh sách cột của tất cả bảng liên kết trong lược đồ SQLite.")
    return (
        "CẢNH BÁO TỪ CHỐI NHẦM (`unanswerable` sai): Câu hỏi này CÓ THỂ trả lời từ CSDL hiện tại! "
        + " | ".join(hints)
        + '\nHãy `LEFT JOIN` / `JOIN` các bảng trên và trả về `{"status": "ok", "sql": "SELECT ..."}`.'
    )

