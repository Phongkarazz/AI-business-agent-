from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def detect_legacy_schema_gap(
    user_query: str,
    engine: Any = None,
    schema_context: str = "",
    lang: str = "vi",
) -> Optional[str]:
    """
    Detect explicit schema capability gaps on Veraxus legacy DBs (e.g. Awesome Chocolates, Northwind, Sakila)
    so impossible attributes like customer age, gender, or order return rate stop honestly instead of
    fabricating SQL or misreporting unrelated tables.
    """
    if not (user_query or "").strip():
        return None
    table_cols = _collect_schema_tables_and_cols(engine=engine, schema_context=schema_context)
    if not table_cols:
        return None

    all_tables = set(table_cols.keys())
    all_cols = {c for cols in table_cols.values() for c in cols}
    non_ticket_cols = {
        c
        for tname, cols in table_cols.items()
        for c in cols
        if not re.search(r"(?:ticket|support|crm)", tname)
    } or all_cols

    qn = norm_vn(user_query)
    q_raw_low = (user_query or "").lower()
    is_en = lang == "en"
    missing_vi: List[str] = []
    missing_en: List[str] = []

    def _has_col(col_set: Set[str], pat: str) -> bool:
        return any(re.search(pat, c) for c in col_set)

    _tbl_map = locals().get("table_cols")
    if not isinstance(_tbl_map, dict):
        _tbl_map = _collect_schema_tables_and_cols(schema_context)
    _non_ticket_cols = (
        {c for t, cols in _tbl_map.items() if "ticket" not in t for c in cols}
        if _tbl_map
        else all_cols
    )
    _hr_cols = {
        c
        for t, cols in _tbl_map.items()
        if re.search(r"(?:emp|staff|people|hr|nhan|salari|salary|dept|title|cham_?cong)", t)
        and "ticket" not in t
        for c in cols
    }

    def _add_gap(vi_msg: str, en_msg: str) -> None:
        if vi_msg not in missing_vi:
            missing_vi.append(vi_msg)
        if en_msg not in missing_en:
            missing_en.append(en_msg)

    # 0. Out-of-scope non-business topics (weather, lottery, crypto, trivia, coding, etc.)
    import unicodedata as _ud_top
    q_nfc_top = _ud_top.normalize("NFC", user_query or "").lower()
    if (
        _OUT_OF_SCOPE_ACCENTED_RE.search(q_nfc_top)
        or _OUT_OF_SCOPE_UNACCENTED_RE.search(qn)
        or (
            re.search(r"\bco\s+mua\s+(?:khong|ko|k)\b", qn)
            and not re.search(
                r"\b(?:hang|mon|don|san\s+pham|mat\s+hang|khach|ca\s+phe|tra|thuoc|vat\s+lieu|xi\s+mang|cat|gach|da|thep|yen|socola|hop|chai|goi|thung|loc|vien|bao)\b",
                qn,
            )
        )
    ):
        _add_gap(
            "chủ đề ngoài phạm vi dữ liệu kinh doanh (ví dụ: thời tiết, đời sống, tin tức chung)",
            "non-business external topics (e.g. weather, general trivia)",
        )

    # 1. Customer age / birth date
    if re.search(
        r"\b(?:do\s+tuoi|nhom\s+tuoi|lua\s+tuoi|tuoi\s+tac|bao\s+nhieu\s+tuoi|theo\s+tuoi|tuoi\s+cua\s+(?:khach|nhan\s*vien)|customer\s+age|age\s+group|by\s+age)\b",
        qn,
    ):
        if not _has_col(all_cols, r"(?:^age$|_age$|^age_|do_tuoi|nhom_tuoi|birth_?date|dob|ngay_sinh|nam_sinh|year_of_birth)"):
            missing_vi.append("độ tuổi (age/ngày sinh)")
            missing_en.append("customer age / birth date")

    # 2. Customer / employee gender (avoid matching 'Việt Nam' standalone 'nam' or 'năm')
    import unicodedata as _ud_top

    q_nfc_low = _ud_top.normalize("NFC", user_query or "").lower()
    if re.search(
        r"\b(?:gioi\s+tinh|theo\s+phai|phai\s+nam|phai\s+nu|nam\s+(?:va|hay|hoac)\s*nu|nam\s+gioi|nu\s+gioi|"
        r"khach(?:\s+hang)?\s+nu|nhan\s*(?:vien|su)\s+nu|nu\s+nhan\s*(?:vien|su)|gender|sex|female|male)\b",
        qn,
    ) or re.search(
        r"\b(?:khách(?:\s+hàng)?|nhân\s*(?:viên|sự)|người)\s+(?:nam|nữ)\b|\b(?:nữ|nam\s+giới|nữ\s+giới|phái\s+nam|phái\s+nữ|giới\s+tính)\b",
        q_nfc_low,
    ):
        if not _has_col(all_cols, r"^(?:gender|sex|gioi_?tinh|phai|nam_?nu)$|(?:^|_)(?:gender|sex|gioi_?tinh|nam_?nu)(?:$|_)"):
            missing_vi.append("giới tính (gender)")
            missing_en.append("gender")

    # 2b. Missing employee / staff table or columns completely
    if re.search(
        r"\b(?:nhan\s*vien|nhan\s*su|thu\s*ngan|pha\s*che|employee|employees|staff|salesperson|sales\s*rep|cashier|headcount)\b",
        qn,
    ):
        has_staff_tbl_or_col = _has_col(
            all_tables | all_cols,
            r"(?:nhan_?vien|nhan_?su|ma_?nv|ten_?nv|nguoi_?ban|chuc_?vu|thu_?ngan|employees?|emp_?no|staff|salesperson|spid|people|salaries|titles|dept_?emp|job_?title|cashier|worker)",
        )
        if not has_staff_tbl_or_col:
            _add_gap("dữ liệu / danh sách nhân viên, nhân sự", "employee / staff data")

    # 3. Order return / refund / cancellation rate (exclude crm_tickets.Status / CustomerType='Returned' unless query asks about tickets)
    asks_return_or_cancel = bool(
        re.search(
            r"\b(?:hoan\s+tra|tra\s+hang|tra\s+don|hoan\s+don|huy\s+don|t[yi]\s+le\s+(?:hoan|tra|huy)|return\s+rate|returned\s+order|refund|cancel(?:led|ed)?\s+order|cancel\s+rate)\b",
            qn,
        )
    )
    if asks_return_or_cancel and not re.search(r"\b(?:ticket|phieu\s+ho\s+tro|crm)\b", qn):
        has_order_return = _has_col(
            non_ticket_cols,
            r"(?:return_?rate|is_?return|return_?qty|return_?amount|refund|hoan_?tra|tra_?hang|order_?status|trang_?thai|status|cancel)",
        )
        if not has_order_return:
            if "crm_tickets" in all_tables:
                missing_vi.append(
                    "trạng thái hoàn trả / hủy đơn hàng (lưu ý `crm_tickets.CustomerType='Returned'` là khách hàng quay lại, không phải đơn hoàn trả)"
                )
                missing_en.append("order return / cancellation status (`crm_tickets.CustomerType='Returned'` means returning customer, not order returns)")
            else:
                missing_vi.append("trạng thái hoàn trả / hủy đơn hàng (return/refund)")
                missing_en.append("order return / refund status")

    # 4. Discount / voucher / promotion
    if re.search(r"\b(?:chiet\s+khau|giam\s+gia|khuyen\s+mai|ma\s+giam|voucher|coupon|discount|promo)\b", qn):
        if not _has_col(all_cols, r"(?:discount|chiet_?khau|giam_?gia|khuyen_?mai|voucher|coupon|promo)"):
            missing_vi.append("chiết khấu / mã giảm giá (discount)")
            missing_en.append("discounts / coupons")

    # 5. Inventory / stock / expiry
    if re.search(r"\b(?:ton\s+kho|trong\s+kho|het\s+hang|han\s+su\s+dung|sap\s+het\s+han|inventory|stock\s+level|qty\s+on\s+hand|expiry)\b", qn):
        if not _has_col(all_tables | all_cols, r"(?:inventory|ton_?kho|stock|qty_on_hand|units_in_stock|reorder|expiry|han_su_dung|exp_date)"):
            missing_vi.append("tồn kho / hạn sử dụng")
            missing_en.append("inventory / stock or expiry date")

    # 6. Payment method
    if re.search(
        r"\b(?:phuong\s+thuc\s+thanh\s+toan|hinh\s+thuc\s+thanh\s+toan|thanh\s+toan\s+bang|tra\s+bang\s+(?:tien\s+mat|chuyen\s+khoan|the)|momo|vnpay|zalopay|payment\s+method|payment\s+type)\b",
        qn,
    ):
        if not _has_col(all_cols, r"(?:payment_?type|payment_?method|phuong_?thuc|hinh_thuc_thanh_toan|pay_method)"):
            missing_vi.append("phương thức thanh toán")
            missing_en.append("payment method")

    # 7. Shipping fee / shipper
    if re.search(r"\b(?:phi\s+ship|phi\s+giao|phi\s+van\s+chuyen|don\s+vi\s+van\s+chuyen|nha\s+van\s+chuyen|shipping\s+fee|freight|shipper)\b", qn):
        if not _has_col(all_tables | all_cols, r"(?:shipper|shipping|freight|phi_?ship|van_?chuyen|carrier)"):
            missing_vi.append("phí vận chuyển / đơn vị giao hàng")
            missing_en.append("shipping fee / carrier")

    # 8. Rating / satisfaction score
    if re.search(r"\b(?:danh\s+gia\s+(?:sao|khach\s+hang)|so\s+sao|muc\s+do\s+hai\s+long|diem\s+hai\s+long|rating|review\s+score|csat|nps)\b", qn):
        if not _has_col(all_tables | all_cols, r"(?:rating|review|csat|nps|satisfaction|hai_?long|so_sao|danh_gia)"):
            missing_vi.append("điểm đánh giá / mức độ hài lòng")
            missing_en.append("customer rating / satisfaction score")

    # 9. Subjective causal why-questions
    if re.search(r"\b(?:tai\s+sao|vi\s+sao)\b.*\b(?:thich|ua\s+chuong|mua\s+nhieu|trung\s+thanh|khong\s+thich|roi\s+bo)\b", qn):
        if not _has_col(all_cols, r"(?:ly_?do|reason|feedback|comment|nguyen_?nhan)"):
            _add_gap(
                "dữ liệu khảo sát nguyên nhân chủ quan/định tính",
                "qualitative / survey reason data",
            )

    # 7b. Delivery / shipping lead time (avoid colliding with crm_tickets FirstReplyMinutes / ResolutionHours)
    if re.search(
        r"\b(?:thoi\s+gian\s+giao\s+hang|ngay\s+giao\s+hang|toc\s+do\s+giao\s+hang|giao\s+hang\s+(?:cham|tre|nhanh)|tre\s+han\s+giao|lead\s+time|delivery\s+time|shipping\s+time|transit\s+time|fulfillment\s+time|on[\s-]time\s+delivery)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:shipped_?date|ship_?date|deliver(?:y|ed)_?(?:date|time|days)|required_?date|lead_?time|fulfill|ngay_?giao|thoi_?gian_?giao)",
        ):
            _add_gap(
                "thời gian / ngày giao hàng thực tế (delivery lead time)",
                "delivery / shipping lead-time data",
            )

    # 10. Employee attrition / resignation / termination / retirement / employment status
    if re.search(
        r"\b(?:nghi\s+viec|thoi\s+viec|nghi\s+lam|nghi\s+huu|sa\s+thai|duoi\s+viec|bo\s+viec|cat\s+giam\s+nhan\s+su|roi\s+(?:cong\s+ty|to\s+chuc)|ty\s+le\s+nghi\s+viec|ti\s+le\s+nghi\s+viec|trang\s+thai\s+lam\s+viec|tinh\s+trang\s+lam\s+viec|con\s+lam\s+viec|da\s+nghi\s+viec|resign(?:ed|ation)?|attrition|(?:employee|staff|hr)\s+turnover|turnover\s+rate|terminat(?:ed|ion)|layoff|laid\s+off|retire(?:d|ment)|still\s+employed|former\s+employee|employment\s+status)\b",
        qn,
    ) or re.search(
        r"\b(?:nhan\s+vien|nhan\s+su|salesperson|sales\s+rep|employee|staff)\b.*\b(?:da\s+nghi|nghi\s+roi|con\s+lam|roi\s+di|bi\s+duoi|inactive|quit|left|former)\b",
        qn,
    ):
        has_attrition_col = _has_col(
            _non_ticket_cols,
            r"(?:to_?date|end_?date|leave_?date|resign|terminat|attrition|nghi_?viec|thoi_?viec|is_?active|active_?flag|employment_?status|hr_?status)",
        ) or _has_col(_hr_cols, r"(?:status|trang_?thai|tinh_?trang|active)")
        if not has_attrition_col:
            _add_gap(
                "trạng thái nhân sự nghỉ việc / ngày nghỉ việc (attrition / termination status)",
                "employee attrition / termination status data",
            )

    # 11. Employee attendance / leave / overtime / probation / contract / disciplinary
    if re.search(
        r"\b(?:nghi\s+phep|nghi\s+om|nghi\s+thai\s+san|cham\s+cong|di\s+muon|ve\s+som|vang\s+mat|tang\s+ca|lam\s+them\s+gio|overtime|attendance|absenteeism|sick\s+leave|annual\s+leave|paid\s+leave|maternity\s+leave|thu\s+viec|thuc\s+tap|hop\s+dong\s+lao\s+dong|loai\s+hop\s+dong|ky\s+luat|canh\s+cao|vi\s+pham\s+noi\s+quy|probation|internship|interns?|contract\s+type|disciplinary)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:leave|phep|attendance|cham_?cong|overtime|tang_?ca|absent|probation|thu_?viec|contract|hop_?dong|disciplin|ky_?luat|employment_?type)",
        ):
            _add_gap(
                "dữ liệu chấm công / nghỉ phép / thử việc / hợp đồng lao động",
                "attendance / leave / probation / employment contract data",
            )

    # 12. Hire date / recruitment / employee tenure / promotion
    if re.search(
        r"\b(?:ngay\s+vao\s+lam|ngay\s+tuyen\s+dung|tuyen\s+dung|tuyen\s+moi|nguon\s+tuyen|tham\s+nien|so\s+nam\s+cong\s+tac|thang\s+chuc|bo\s+nhiem|hire\s+date|hired\s+(?:in|on|after|before)|recruit(?:ment|ing|ed)|onboarding|tenure|years\s+of\s+service|promot(?:ed|ion))\b",
        qn,
    ) or re.search(
        r"\b(?:nhan\s+vien|nhan\s+su|salesperson|employee|staff)\b.*\b(?:vao\s+lam|gia\s+nhap|duoc\s+tuyen|bat\s+dau\s+lam)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:hire_?date|join_?date|start_?date|from_?date|onboard|ngay_?vao|tham_?nien|tenure|promot|thang_?chuc|recruit|tuyen_?dung)",
        ):
            _add_gap(
                "ngày tuyển dụng / ngày vào làm / thâm niên / thăng chức của nhân viên",
                "employee hire date / tenure / promotion data",
            )

    # 13. Employee salary / bonus / commission / KPI (match accented 'lương'/'thưởng' on q_raw_low to avoid 'số lượng'/'thường')
    if re.search(
        r"\b(?:lương|mức\s+lương|tiền\s+lương|bảng\s+lương|quỹ\s+lương|tăng\s+lương|thưởng|tiền\s+thưởng|mức\s+thưởng)\b",
        q_raw_low,
    ) or re.search(
        r"\b(?:tien\s+luong|bang\s+luong|quy\s+luong|tra\s+luong|hoa\s+hong|kpi|chi\s+tieu\s+doanh\s+so|salary|salaries|wage|wages|payroll|compensation|bonus|bonuses|commission|incentive|sales\s+target|quota)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:salar|wage|payroll|luong|bonus|thuong|commiss|hoa_?hong|incentiv|kpi|target|quota|chi_?tieu)",
        ):
            _add_gap(
                "dữ liệu lương, thưởng, hoa hồng hoặc chỉ tiêu KPI",
                "salary, bonus, commission, or KPI target data",
            )

    # 14. Customer / employee contact info (phone/email) and education/degree
    if re.search(
        r"\b(?:so\s+dien\s+thoai|sdt|so\s+dt|phone\s+number|dia\s+chi\s+email|email\s+(?:khach|nhan\s+vien|cua)|contact\s+info)\b",
        qn,
    ) and not re.search(r"\b(?:kenh|channel|ticket)\b", qn):
        if not _has_col(_non_ticket_cols, r"(?:phone|dien_?thoai|sdt|mobile|tel\b|email|mail)"):
            _add_gap(
                "thông tin liên hệ cá nhân (số điện thoại / email)",
                "personal contact details (phone / email)",
            )

    if re.search(
        r"\b(?:trinh\s+do\s+hoc\s+van|trinh\s+do\s+chuyen\s+mon|bang\s+cap|tot\s+nghiep|dai\s+hoc|thac\s+si|tien\s+si|chung\s+chi|education|degree|qualification|university|diploma)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:educat|degree|trinh_?do|bang_?cap|qualif|certif|school|university)",
        ):
            _add_gap(
                "trình độ học vấn / bằng cấp nhân sự",
                "employee education / qualification data",
            )

    # 15. Marketing / ad spend / ROAS / conversion rate and Tax / VAT
    # Guard short acronyms (CAC, CTR, CPC, CPM, ROAS, VAT) case-sensitively on user_query so
    # unaccented Vietnamese words like "các" ('cac') and "vật" ('vat', e.g. vật liệu) never false-trigger!
    if re.search(r"\b(?:ROAS|CTR|CPC|CPM|CAC)\b", user_query or "") or re.search(
        r"\b(?:chi\s+phi\s+marketing|chi\s+phi\s+quang\s+cao|ngan\s+sach\s+quang\s+cao|roi\s+quang\s+cao|customer\s+acquisition\s+cost|chi\s+phi\s+thu\s+hut\s+khach|ty\s+le\s+chuyen\s+doi|ti\s+le\s+chuyen\s+doi|conversion\s+rate|ad\s+spend|marketing\s+spend|luot\s+click|impressions)\b",
        qn,
    ):
        if not _has_col(
            _non_ticket_cols,
            r"(?:marketing|ad_?spend|spend|budget|campaign|chien_?dich|click|impression|convers|chuyen_?doi|roas|ctr|cpc|cac)",
        ):
            _add_gap(
                "chi phí marketing / quảng cáo / tỷ lệ chuyển đổi (ROAS, CTR, conversion)",
                "marketing spend / advertising / conversion rate data",
            )

    import unicodedata as _ud
    q_raw_nfc_low = _ud.normalize("NFC", user_query or "").lower()
    if re.search(r"\b(?:thuế|tiền\s+thuế|nộp\s+thuế)\b", q_raw_nfc_low) or re.search(r"\bVAT\b", user_query or "") or re.search(
        r"\b(?:thue\s+vat|thue\s+gtgt|thue\s+tncn|tax\s+rate|sales\s+tax)\b",
        qn,
    ):
        if not _has_col(_non_ticket_cols, r"(?:tax|vat|thue|gtgt)"):
            _add_gap(
                "thông tin thuế / VAT",
                "tax / VAT data",
            )

    # 16. Customer churn / retention rate
    if re.search(
        r"\b(?:churn\s+rate|customer\s+churn|ty\s+le\s+(?:roi\s+bo|ngung\s+mua|mat\s+khach)|ti\s+le\s+(?:roi\s+bo|ngung\s+mua|mat\s+khach)|khach\s+hang\s+(?:roi\s+bo|ngung\s+mua|khong\s+quay\s+lai)|retention\s+rate)\b",
        qn,
    ):
        if not _has_col(_non_ticket_cols, r"(?:churn|reten|last_?order|unsubscribe|cancel_?date)"):
            _add_gap(
                "dữ liệu theo dõi khách hàng rời bỏ / giữ chân khách hàng (churn / retention)",
                "customer churn / retention tracking data",
            )

    # 17. Geographic / city / region / branch dimensions
    has_geo_col = _has_col(
        all_tables | all_cols,
        r"(?:geo|country|region|city|town|location|address|addr|state|province|district|territory|market|zone|area|branch|store|ship_?city|ship_?country|ship_?region|khu_?vuc|vung|mien|tinh|thanh_?pho|quan|huyen|phuong|quoc_?gia|thi_?truong|dia_?chi|dia_?diem|chi_?nhanh|cua_?hang)",
    )
    if re.search(
        r"\b(?:thanh\s+pho|tinh\s+thanh|quan\s+huyen|phuong\s+xa|quoc\s+gia|khu\s+vuc|vung\s+mien|chi\s+nhanh|tung\s+cua\s+hang|theo\s+cua\s+hang|moi\s+cua\s+hang|city|cities|country|countries|province|provinces|region|regions|territory|branch|branches)\b",
        qn,
    ) or _NAMED_GEO_PLACE_RE.search(qn):
        if not has_geo_col:
            _add_gap(
                "dữ liệu địa bàn / thành phố / khu vực / chi nhánh",
                "geographic / city / region / branch data",
            )

    if not missing_vi:
        return None

    tbl_preview = ", ".join(f"`{t}`" for t in sorted(all_tables)[:8])
    if is_en:
        joined = ", ".join(missing_en)
        return (
            f"The current database does not store {joined} "
            f"(available tables: {tbl_preview})."
        )
    joined_vi = ", ".join(missing_vi)
    return (
        f"CSDL hiện tại không ghi nhận thông tin về {joined_vi} "
        f"(các bảng hiện có: {tbl_preview})."
    )

