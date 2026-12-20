from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def _check_schema_capability_gap(
    question: str,
    knowledge: WorkspaceKnowledge,
) -> Optional[str]:
    """
    Validate whether requested domain entities & attributes exist in populated columns/tables.
    Shared by both preflight unanswerable blocking and the SQL semantic auditor.
    """
    q_nfc = normalize_nfc(question or "")
    q_low_nfc = q_nfc.lower()
    qn = normalize_vn_question(q_nfc)
    caps = knowledge.capabilities
    readme_n = norm_vn(knowledge.workspace.readme_text)
    ws_cols = {
        getattr(c, "sql_name", str(c)).lower()
        for t in knowledge.workspace.tables.values()
        for c in t.columns
    }
    ws_tbl_and_cols = {t.lower() for t in knowledge.workspace.tables} | ws_cols
    tbl_preview = ", ".join(f"`{t}`" for t in sorted(knowledge.valid_tables)[:6])

    has_gender_cap = (
        caps["has_customer_gender"]
        if "has_customer_gender" in caps
        else any(re.search(r"^(?:gioi_?tinh|gender|sex|nam_?nu|namnu|phai)$", c) for c in ws_cols)
    )
    has_staff_cap = (
        caps["has_staff"]
        if "has_staff" in caps
        else any(
            re.search(
                r"(?:nhan_?vien|nhan_?su|ma_?nv|ten_?nv|ho_?ten_?nv|nguoi_?ban|chuc_?vu|chuc_?danh|"
                r"thu_?ngan|employees?|emp_?no|staff|salesperson|sales_?rep|spid|job_?title|cashier|worker|salaries|titles|dept_?emp)",
                tok,
            )
            for tok in ws_tbl_and_cols
        )
    )
    has_customers_cap = (
        caps["has_customers"]
        if "has_customers" in caps
        else any(re.search(r"(?:khach|customer|ben_?mua|doi_?tac|client)", tok) for tok in ws_tbl_and_cols)
    )

    # Gender attribute (customer, staff, or general demographic breakdown)
    asks_gender = bool(
        re.search(
            r"\b(?:khach(?:\s+hang)?\s+nu|nhan\s*(?:vien|su)\s+nu|nu\s+nhan\s*(?:vien|su)|nu\s+gioi|"
            r"phai\s+nu|phai\s+nam|nam\s+gioi|gioi\s+tinh|gender|sex|female|male)\b",
            qn,
        )
        or re.search(
            r"\b(?:khách(?:\s+hàng)?|nhân\s*(?:viên|sự)|người)\s+(?:nam|nữ)\b|\b(?:nữ|nam\s+giới|nữ\s+giới|phái\s+nam|phái\s+nữ|giới\s+tính)\b",
            q_low_nfc,
        )
    )
    if asks_gender and not has_gender_cap:
        if re.search(r"\b(?:nhan\s*(?:vien|su)|employee|employees|staff|salesperson|cashier)\b", qn) and not has_staff_cap:
            return (
                f"Dữ liệu hiện tại không lưu danh sách nhân viên và cũng không ghi cột giới tính "
                f"(các bảng hiện có: {tbl_preview})."
            )
        return "Dữ liệu hiện tại không ghi nhận thông tin giới tính (nam/nữ)."

    # Staff / Employee table or columns
    if (
        re.search(
            r"\b(?:nhan\s*vien|nhan\s*su|thu\s*ngan|pha\s*che|employee|employees|staff|salesperson|sales\s*rep|cashier|headcount)\b",
            qn,
        )
        and not has_staff_cap
    ):
        return (
            f"Dữ liệu hiện tại không ghi nhận bảng hay cột dữ liệu về nhân viên / nhân sự "
            f"(các bảng hiện có: {tbl_preview})."
        )

    # Employee salary / bonus / commission / KPI (use accented 'lương'/'thưởng' to avoid 'số lượng'/'thường')
    if (
        re.search(
            r"\b(?:lương|mức\s+lương|tiền\s+lương|bảng\s+lương|quỹ\s+lương|tăng\s+lương|thưởng|tiền\s+thưởng|mức\s+thưởng)\b",
            q_low_nfc,
        )
        or re.search(r"\b(?:hoa\s+hong|salary|salaries|wage|payroll|bonus|bonuses|commission|kpi|quota)\b", qn)
    ):
        if not any(re.search(r"(?:salar|wage|payroll|luong|bonus|thuong|commiss|hoa_?hong|kpi|quota)", tok) for tok in ws_tbl_and_cols):
            return "Dữ liệu hiện tại không ghi nhận thông tin lương, thưởng, hoa hồng hoặc chỉ tiêu KPI nhân viên."

    if re.search(r"\b(?:do\s+tuoi|nhom\s+tuoi|lua\s+tuoi|tuoi\s+tac|bao\s+nhieu\s+tuoi|theo\s+tuoi)\b", qn):
        if not any(re.search(r"\b(?:age|do_tuoi|tuoi|birth_date|dob|ngay_sinh|nam_sinh)\b", ac) for ac in ws_cols):
            return "Dữ liệu shop không ghi thông tin độ tuổi khách hàng/nhân sự."
    if re.search(r"(?:o\s+duong\s+|dia\s+chi\b)", qn) and not caps.get("has_customer_address"):
        return "Dữ liệu shop không ghi địa chỉ khách hàng."
    if re.search(r"(?:khach\s+nhom\s+|nhom\s+khach)", qn) and not caps.get("has_customer_group"):
        return "Dữ liệu shop không có cột phân nhóm khách hàng."
    if re.search(r"(?:ban\s+qua\s+dien\s+thoai|ban\s+qua\s+zalo|kenh\s+ban|tai\s+quay)", qn) and not caps.get("has_channel"):
        return "Dữ liệu shop không ghi kênh bán hàng."
    if re.search(r"(?:tra\s+bang\s+(?:cod|tien mat|chuyen khoan)|phuong\s+thuc\s+thanh\s+toan|hinh\s+thuc\s+thanh\s+toan)", qn) and not caps.get("has_payment_method"):
        return "Dữ liệu shop không ghi hình thức thanh toán."
    if re.search(r"(?:tra\s+hang\s+vi|tra\s+vi\s+|ly\s+do\s+tra|nguyen\s+nhan\s+tra)", qn) and not caps.get("has_return_reason"):
        return "Dữ liệu shop không ghi nguyên nhân trả hàng."
    if re.search(r"(?:han\s+dung|han\s+su\s+dung|het\s+han\s+trong)", qn) and not caps.get("has_expiry"):
        return "Dữ liệu shop không ghi hạn sử dụng."
    if re.search(r"(?:ton\s+kho|ton\s+cuoi|trong\s+kho\s+con|con\s+lai\s+may|con\s+ton)", qn) and not caps.get("has_inventory"):
        return "Dữ liệu shop không có bảng/cột theo dõi tồn kho."
    if re.search(r"(?:gia\s+von|lai\s+gop)", qn) and not caps.get("has_cost_price"):
        return "Dữ liệu shop không ghi giá vốn nên không tính được lãi gộp/giá trị theo giá vốn."
    if re.search(r"\blai\s+rong\b", qn) and not (caps.get("has_cost_price") and caps.get("has_expenses")):
        return "Dữ liệu shop thiếu giá vốn hoặc sổ chi phí nên không tính được lãi ròng."
    if re.search(r"(?:tien\s+nhap|gia\s+nhap|phieu\s+nhap|nhap\s+vao\s+gia|nhap\s+.*binh\s+quan)", qn):
        if not caps.get("has_import") or (
            re.search(r"(?:tien|gia|binh\s+quan)", qn) and not caps.get("has_import_price") and "gia_nhap" not in readme_n
        ):
            return "Dữ liệu shop không ghi đơn giá/giá trị phiếu nhập hàng."
    if re.search(r"(?:con\s+thieu|con\s+no|ghi\s+no|mua\s+chiu|tra\s+no|thu\s+hoi.*no|tuoi\s+no|no\s+(?:nhieu|lon)\s+nhat|khach\s+no|so\s+tien\s+no)", qn) and not caps.get("has_debt_or_payments"):
        return "Dữ liệu shop không có thông tin thu tiền/công nợ."
    if re.search(r"(?:\bkhach(?:\s+hang)?\s+nao|\bbao\s+nhieu\s+khach|so\s+khach|khach\s+da\s+mua|\bai\s+la\s+khach|chi\s+tieu\s+nhieu)", qn) and not has_customers_cap:
        return "Dữ liệu shop không lưu danh tính/mã khách hàng trên đơn."

    if re.search(
        r"\b(?:nghi\s+viec|thoi\s+viec|bo\s+viec|nghi\s+huu|sa\s+thai|resign(?:ed|ation)?|attrition|turnover|terminat(?:ed|ion)|layoff)\b",
        qn,
    ) or (
        re.search(r"\b(?:nhan\s+vien|nhan\s+su|employee|staff)\b", qn)
        and re.search(r"\b(?:roi\s+(?:di|khoi|cong\s+ty)|da\s+nghi|nghi\s+lam|left\s+(?:the\s+)?company|quit)\b", qn)
    ):
        if not any(
            re.search(r"(?:to_?date|end_?date|leave_?date|resign|terminat|attrition|nghi_?viec|thoi_?viec|is_?active|employment_?status)", c)
            for c in ws_cols
        ):
            return "Dữ liệu hiện tại không ghi nhận trạng thái nghỉ việc hoặc ngày kết thúc công tác của nhân viên."
    if re.search(r"\b(?:nghi\s+phep|ngay\s+phep|cham\s+cong|di\s+muon|tang\s+ca|overtime|attendance|sick\s+leave|annual\s+leave)\b", qn):
        has_att_schema = caps.get("has_attendance") or any(
            re.search(
                r"(?:attendance|cham_?cong|nghi_?phep|ngay_?phep|overtime|tang_?ca|absent|leave_?days|lich_?ca|vao_?ra|gio_?ot|diem_?danh)",
                tok,
            )
            for tok in ws_tbl_and_cols
        ) or any(
            re.search(r"ngh[iỉ]\s*(?:c[oó]\s*)?ph[eé]p|ch[aấ]m\s*c[oô]ng|wide_day_matrix", " ".join(tp.notes), re.I)
            for tp in knowledge.workspace.tables.values()
        )
        if not has_att_schema:
            return "Dữ liệu hiện tại không ghi nhận thông tin chấm công hoặc ngày nghỉ phép."

    has_geo_schema = caps.get("has_customer_address", False) or any(
        re.search(
            r"(?:geo|country|region|city|town|location|address|addr|state|province|district|territory|market|zone|area|branch|store|ship_?city|ship_?country|ship_?region|khu_?vuc|vung|mien|tinh|thanh_?pho|quan|huyen|phuong|quoc_?gia|thi_?truong|dia_?chi|dia_?diem|chi_?nhanh|cua_?hang)",
            tok,
        )
        for tok in ws_tbl_and_cols
    )
    if re.search(
        r"\b(?:thanh\s+pho|tinh\s+thanh|quan\s+huyen|phuong\s+xa|quoc\s+gia|khu\s+vuc|vung\s+mien|chi\s+nhanh|tung\s+cua\s+hang|theo\s+cua\s+hang|moi\s+cua\s+hang|city|cities|country|countries|province|provinces|region|regions|territory|branch|branches)\b",
        qn,
    ):
        if not has_geo_schema:
            return "Dữ liệu hiện tại không ghi nhận thông tin địa bàn, thành phố, khu vực hoặc chi nhánh."
    m_named_place = _NAMED_GEO_PLACE_RE.search(qn)
    if m_named_place and not has_geo_schema:
        place_tok = m_named_place.group(0).lower()
        prefix_ctx = qn[: m_named_place.start()]
        is_brand_or_product_ctx = bool(
            re.search(
                r"\b(?:bia|ruou|nuoc|ca\s+phe|tra|banh|nem|pho|bun|mi|com|hoa|rau|trai|xoai|sau|vua|vuon|cho|ben|hang|hieu|loai|nhan|mon|sp|san\s+pham|thuoc)\s+$",
                prefix_ctx,
            )
        )
        grounded_vals = [norm_vn(str(v)) for _, _, v in ground_query_entities(question, knowledge, max_matches=12)]
        entity_index_match = any(
            re.search(rf"(?<![a-z0-9]){re.escape(place_tok)}(?![a-z0-9])", ent.norm_value)
            for ent in knowledge.entity_entries
        )
        if (
            not is_brand_or_product_ctx
            and place_tok not in readme_n
            and not any(place_tok in gv for gv in grounded_vals)
            and not entity_index_match
        ):
            return "Dữ liệu hiện tại không ghi nhận thông tin địa bàn, thành phố, khu vực hoặc chi nhánh."
    return None


def check_preflight_unanswerable(
    question: str,
    as_of_date: str,
    knowledge: WorkspaceKnowledge,
    analysis: QuestionAnalysis,
) -> Optional[str]:
    """
    Domain-agnostic Rulebook §7 check using only live schema capabilities & data date span.
    Returns reason string if provably unanswerable, otherwise None.
    """
    q_nfc = normalize_nfc(question)
    qn = normalize_vn_question(q_nfc)

    # 0. Out-of-scope / non-business / weather / general-world questions
    oos_reason = check_out_of_scope_or_irrelevant(question, knowledge)
    if oos_reason:
        return oos_reason

    # 1. Subjective qualitative attributes never present in structured POS tables
    if _SUBJECTIVE_RE.search(qn):
        return "Câu hỏi mang tính đánh giá chủ quan/định tính không có trong dữ liệu bảng."

    # 2. Period completely out of recorded transaction history (Rulebook §7)
    if knowledge.data_min_date:
        if analysis.bounded_period is not None:
            w_start, w_end = analysis.bounded_period
            if w_end < knowledge.data_min_date:
                return f"Khoảng thời gian {w_start}..{w_end} nằm hoàn toàn trước ngày đầu tiên có dữ liệu ({knowledge.data_min_date})."
            if w_start > as_of_date:
                return f"Khoảng thời gian {w_start}..{w_end} nằm sau ngày dữ liệu hiện tại ({as_of_date})."
        if analysis.prior_needed_start is not None and analysis.prior_needed_start < knowledge.data_min_date:
            return f"Kỳ đối chiếu liền trước (kết thúc {analysis.prior_needed_start}) nằm ngoài phạm vi dữ liệu bắt đầu từ {knowledge.data_min_date}."

    # 3. Missing schema capability checks (staff, gender, salary, age, debt, inventory, geo, etc.)
    return _check_schema_capability_gap(question, knowledge)


_DIMENSION_PHRASE_COL_MAP = (
    ("nhom mon", r"nhom_?mon"),
    ("nhom hang", r"nhom_?hang|danh_?muc|category"),
    ("nhom thuoc", r"nhom_?thuoc|loai_?thuoc"),
    ("danh muc", r"danh_?muc|nhom_?hang|nhom_?mon|category"),
    ("kenh ban", r"kenh_?ban|kenh|channel"),
)


_ENTITY_WHICH_LOOKUP_RE = re.compile(
    r"\b(?:(?:ten|loai|nhom|ma)\s+)?(?:thuoc|vat\s+lieu|ngay|thang|nam|tuan|quy|mon|nhom|san\s+pham|mat\s+hang|"
    r"hang\s+hoa|hang|khach\s+hang|khach|nha\s+cung\s+cap|ncc|nhan\s+vien|cua\s+hang|chi\s+nhanh|quoc\s+gia|"
    r"kenh(?:\s+ban)?|doi\s+ngu|team|danh\s+muc|category|loai|phong\s+ban|chuc\s+danh)\s+nao\b"
)


def _match_requested_dimension_col(
    qn: str,
    knowledge: WorkspaceKnowledge,
) -> Optional[Tuple[str, str, str]]:
    """Return (q_phrase, table_name, column_name) if question explicitly asks for a grouped dimension present in schema."""
    for q_phrase, col_pat in _DIMENSION_PHRASE_COL_MAP:
        if re.search(rf"\b{q_phrase}\b", qn):
            is_membership_filter = bool(re.search(rf"\b(?:thuoc|trong|o|cua)\s+{q_phrase}\b", qn))
            has_group_cue = bool(
                re.search(
                    rf"\b(?:theo|tung|moi|giua\s+cac|so\s+sanh)\s+(?:tung\s+|cac\s+)?{q_phrase}\b|\b{q_phrase}\s+nao\b",
                    qn,
                )
            )
            if is_membership_filter and not has_group_cue:
                continue
            matched_dim = next(
                (
                    (tp.table_name, getattr(c, "sql_name", str(c)))
                    for tp in knowledge.workspace.tables.values()
                    for c in tp.columns
                    if re.search(rf"^(?:{col_pat})$", getattr(c, "sql_name", str(c)).lower())
                ),
                None,
            )
            if matched_dim:
                return q_phrase, matched_dim[0], matched_dim[1]
    return None


def _split_top_level_select_exprs(select_head: str) -> List[str]:
    """Split top-level SELECT expressions ignoring commas inside function calls or single quotes."""
    body = re.sub(r"^\s*select\s+(?:distinct\s+)?(?:top\s+\d+\s+)?", "", select_head.strip(), flags=re.IGNORECASE)
    parts: List[str] = []
    cur: List[str] = []
    depth = 0
    in_sq = False
    for ch in body:
        if ch == "'":
            in_sq = not in_sq
        elif not in_sq:
            if ch == "(":
                depth += 1
            elif ch == ")" and depth > 0:
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())
    return [p for p in parts if p]


_BARE_SUMMABLE_METRIC_RE = re.compile(
    r"^(?:[a-z_][a-z0-9_]*\.)?(?:thanh_?tien|tong_?tien|doanh_?thu|tien_?hang|total_?amount|amount|revenue|sales|so_?luong|sl|qty|quantity|so_?hop|boxes|con_?no|chua_?tra)$",
    re.IGNORECASE,
)


def _infer_ranked_metric_alias(order_expr: str, qn: str) -> str:
    oe_low = (order_expr or "").lower()
    if re.search(r"(?:thanh_?tien|tong_?tien|doanh_?thu|tien_?hang|amount|revenue|sales|price|don_?gia|gia_?ban)", oe_low) or "doanh thu" in qn:
        return "tong_doanh_thu"
    if re.search(r"(?:so_?luong|sl|qty|quantity|so_?hop|boxes)", oe_low) or re.search(r"\b(?:so luong|ban chay)\b", qn):
        return "tong_so_luong"
    if re.search(r"(?:con_?no|chua_?tra|no\b|debt)", oe_low) or re.search(r"\bno\b", qn):
        return "tong_cong_no"
    if re.search(r"(?:luong|salary)", oe_low):
        return "muc_luong"
    if re.search(r"\bcount\s*\(", oe_low):
        return "so_luong_don" if "don" in qn else "so_luong"
    return "gia_tri"


def _extract_outer_select_head(sql_text: str) -> str:
    """Return the final top-level (depth 0) 'SELECT ...' clause before its top-level 'FROM', even when CTEs exist."""
    s = (sql_text or "").strip().rstrip(";")
    if not s:
        return ""
    depth = 0
    in_sq = False
    in_dq = False
    top_select_starts: List[int] = []
    top_from_positions: List[Tuple[int, int]] = []
    n = len(s)
    i = 0
    while i < n:
        ch = s[i]
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            i += 1
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            i += 1
            continue
        if not in_sq and not in_dq:
            if ch == "(":
                depth += 1
                i += 1
                continue
            if ch == ")" and depth > 0:
                depth -= 1
                i += 1
                continue
            if depth == 0 and (i == 0 or not (s[i - 1].isalnum() or s[i - 1] == "_")):
                m_sel = re.match(r"select\b", s[i:], flags=re.IGNORECASE)
                if m_sel:
                    top_select_starts.append(i)
                    i += m_sel.end()
                    continue
                m_frm = re.match(r"from\b", s[i:], flags=re.IGNORECASE)
                if m_frm:
                    top_from_positions.append((i, i + m_frm.end()))
                    i += m_frm.end()
                    continue
        i += 1
    if not top_select_starts:
        return re.split(r"\bfrom\b", s, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    last_sel = top_select_starts[-1]
    next_frm = next((pos for pos, _ in top_from_positions if pos > last_sel), None)
    if next_frm is not None:
        return s[last_sel:next_frm].strip()
    return s[last_sel:].strip()

