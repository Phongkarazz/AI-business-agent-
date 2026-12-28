from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

def extract_ordinal_rank(question: str) -> Optional[Tuple[int, str]]:
    """
    Detect singular N-th ordinal ranking intent (e.g. 'cao thứ 3', 'lớn thứ 2', 'thấp thứ 2', 'đứng thứ 3', 'á quân').
    Excludes day-of-week expressions ('ngày thứ 3', 'hôm thứ 3', 'thứ 3 tuần trước').
    Returns (rank_n, 'DESC' | 'ASC') when 2 <= rank_n <= 50, else None.
    """
    if not question:
        return None
    qn = normalize_vn_question(normalize_nfc(question))
    if not qn:
        return None

    # Exclude plural "top N" / "N sản phẩm đầu" unless explicitly asking "top thứ N"
    if re.search(r"\btop\s+\d+\b", qn) and not re.search(r"\btop\s+thu\s+\d+\b", qn):
        return None

    # Strip Vietnamese day-of-week phrases ('ngày thứ 3', 'hôm thứ 4', 'thứ 3 tuần trước', 'thứ 2 đến thứ 6')
    qn_clean = re.sub(
        r"\b(?:ngay|hom|bua|sang|trua|chieu|toi|dem|vao|dau|cuoi|tu|den)\s+thu\s+(?:[2-7]|hai|ba|tu|nam|sau|bay)\b",
        " ",
        qn,
    )
    qn_clean = re.sub(
        r"\bthu\s+(?:[2-7]|hai|ba|tu|nam|sau|bay)\s+(?:tuan|nay|truoc|toi|qua|vua\s+qua|roi|hang\s+tuan)\b",
        " ",
        qn_clean,
    )

    ord_tok_pat = r"(\d+|nhi|hai|ba|tu|bon|nam|sau|bay|tam|chin|muoi)"

    # 1. Descending superlative + thứ N (e.g. 'cao thứ 3', 'nhiều thứ 2', 'bán chạy thứ 3', 'lớn thứ 2')
    m_desc = re.search(
        rf"\b(?:cao|lon|nhieu|manh|tot|ban\s+chay|dat|nhanh|chay|dong\s+gop\s+cao|doanh\s+thu\s+cao|doanh\s+so\s+cao|loi\s+nhuan\s+cao|so\s+luong\s+nhieu|mua\s+nhieu|chi\s+tieu\s+nhieu|no\s+nhieu)\s+thu\s+{ord_tok_pat}\b",
        qn_clean,
    )
    if m_desc:
        rn = _parse_ordinal_token(m_desc.group(1))
        if rn:
            return (rn, "DESC")

    if re.search(r"\b(?:cao|lon|nhieu|ban\s+chay|dat)\s+nhi\b", qn_clean):
        return (2, "DESC")

    # 2. Ascending superlative + thứ N (e.g. 'thấp thứ 2', 'ít thứ 3', 'nhỏ thứ 2', 'kém thứ 2')
    m_asc = re.search(
        rf"\b(?:thap|it|nho|kem|yeu|cham|re|te|ban\s+cham|doanh\s+thu\s+thap|so\s+luong\s+it)\s+thu\s+{ord_tok_pat}\b",
        qn_clean,
    )
    if m_asc:
        rn = _parse_ordinal_token(m_asc.group(1))
        if rn:
            return (rn, "ASC")

    if re.search(r"\b(?:thap|it|nho|kem|re)\s+nhi\b", qn_clean):
        return (2, "ASC")

    # 3. Explicit rank position ('đứng thứ N', 'xếp thứ N', 'xếp hạng N', 'xếp hạng thứ N', 'vị trí thứ N', 'hạng N', 'á quân', 'đứng nhì')
    default_dir = (
        "ASC"
        if re.search(r"\b(?:thap|it|nho|kem|yeu|cham|re|te|cuoi|duoi|lowest|smallest|least|worst)\b", qn_clean)
        else "DESC"
    )
    if re.search(r"\b(?:a\s+quan|dung\s+nhi|xep\s+nhi|hang\s+nhi)\b", qn_clean):
        return (2, default_dir)

    m_pos = re.search(
        rf"\b(?:dung\s+thu|xep\s+thu|xep\s+hang\s+thu|xep\s+hang|dung\s+hang|hang\s+thu|vi\s+tri\s+thu|vi\s+tri\s+so|top\s+thu)\s+{ord_tok_pat}\b",
        qn_clean,
    )
    if m_pos:
        rn = _parse_ordinal_token(m_pos.group(1))
        if rn:
            return (rn, default_dir)

    # 4. Entity + thứ N when accompanied by a metric/ranking cue (e.g. 'sản phẩm thứ 3 về doanh thu')
    if re.search(
        r"\b(?:doanh\s+thu|doanh\s+so|so\s+luong|ban\s+chay|thanh\s+tien|gia\s+tri|loi\s+nhuan|chi\s+tieu|cong\s+no|luong|cao|lon|nhieu|thap|it)\b",
        qn_clean,
    ):
        m_ent = re.search(
            rf"\b(?:san\s+pham|mat\s+hang|mon|khach\s+hang|khach|nhan\s+vien|nhom|danh\s+muc|kenh|chi\s+nhanh|cua\s+hang|quoc\s+gia|thanh\s+pho)\s+thu\s+{ord_tok_pat}\b",
            qn_clean,
        )
        if m_ent:
            rn = _parse_ordinal_token(m_ent.group(1))
            if rn:
                return (rn, default_dir)

    # 5. English ordinal superlative ('2nd highest', '3rd highest', 'second highest', 'third lowest')
    m_en = re.search(
        r"\b(?:(\d+)\s*(?:nd|rd|th)|(second|third|fourth|fifth))\s+(highest|largest|most|biggest|best|top|lowest|smallest|least|worst)\b",
        qn_clean,
    )
    if m_en:
        tok_en = m_en.group(1) or m_en.group(2)
        rn = _parse_ordinal_token(tok_en)
        if rn:
            dir_en = "ASC" if m_en.group(3) in ("lowest", "smallest", "least", "worst") else "DESC"
            return (rn, dir_en)

    return None


def extract_extreme_comparison_intent(question: str) -> Optional[Tuple[int, int, bool]]:
    """Detect queries asking for BOTH highest (Top N) AND lowest (Bottom M) extremes (and optional spread/diff)."""
    if not question:
        return None
    qn = normalize_vn_question(normalize_nfc(question))
    if not qn:
        return None

    # Exclude cross-filter / percentile / pure yes-no predicate questions
    if re.search(r"\b(?:nhung|ma lai|tuy nhien|trong so|bach phan vi|percentile)\b", qn):
        return None
    if re.search(r"\btop\s*\d+\s*%", qn):
        return None
    if (
        re.search(r"(?:co\s+[^?]*\bkhong\b|co\s+[^?]*\bk\??$|co\s+[^?]*\bhong\??$)", qn)
        and not re.search(r"\b(?:bao nhieu|may|nao|ai|gi|chi|chenh lech|so sanh|phan tich|in ra|liet ke|danh sach)\b", qn)
    ):
        return None

    high_re = (
        r"\b(?:cao\s+nhat|lon\s+nhat|nhieu\s+nhat|ban\s+chay\s+nhat|tot\s+nhat|dat\s+nhat|"
        r"dan\s+dau|dung\s+dau|highest|largest|most|best|top\s+\d+)\b"
    )
    low_re = (
        r"\b(?:thap\s+nhat|nho\s+nhat|it\s+nhat(?!\s*\d)|ban\s+cham\s+nhat|kem\s+nhat|re\s+nhat|"
        r"te\s+nhat|cuoi\s+bang|doi\s+so|lowest|smallest|least|worst|bottom\s+\d+)\b"
    )
    m_high = re.search(high_re, qn)
    m_low = re.search(low_re, qn)
    if not (m_high and m_low):
        return None

    qn_clean = re.sub(r"\b(?:19\d{2}|20\d{2})\b", " ", qn)
    qn_clean = re.sub(r"\b(?:nam|thang|quy|ngay|year|month|quarter)\s+\d+\b", " ", qn_clean)
    qn_clean = re.sub(r"\d+(?:[.,]\d+)?\s*%", " ", qn_clean)
    nums = [int(x) for x in re.findall(r"\b(\d+)\b", qn_clean) if 1 <= int(x) <= 20]

    if len(nums) >= 2:
        if m_high.start() <= m_low.start():
            top_n, bottom_n = nums[0], nums[1]
        else:
            top_n, bottom_n = nums[1], nums[0]
    elif len(nums) == 1:
        top_n = bottom_n = nums[0]
    else:
        top_n = bottom_n = 1

    wants_diff = bool(
        re.search(
            r"\b(?:chenh\s+lech|do\s+chenh|khoang\s+cach|bien\s+do|phan\s+hoa|so\s+sanh|hon\s+kem|hieu\s+so|diff|difference|spread|gap)\b",
            qn,
        )
    )
    return (top_n, bottom_n, wants_diff)


def extract_benchmark_average_entity_intent(question: str) -> Optional[str]:
    """
    Detect queries asking which entities (medicines, items, dishes, materials, customers, channels, categories)
    have a total metric (revenue, quantity, debt, import cost) ABOVE ('>') or BELOW ('<') the entity-level average.
    """
    if not question:
        return None
    qn = normalize_vn_question(normalize_nfc(question))
    if not qn:
        return None

    # Exclude scalar counts ('có bao nhiêu...'), percentages ('bao nhiêu %'), pure yes/no questions, or single-order lookups
    if re.search(
        r"\b(?:co\s+bao\s+nhieu|may\s+(?:thuoc|mon|san\s+pham|mat\s+hang|khach|don|hoa\s+don)|tong\s+so\s+bao\s+nhieu|dem\s+so|phan\s+tram|ty\s+le|ti\s+le|don\s+hang\s+nao|hoa\s+don\s+nao|ma\s+don\s+nao|phieu\s+nao|phong\s+ban\s+dau\s+tien)\b",
        qn,
    ):
        return None
    if (
        re.search(r"(?:co\s+[^?]*\bkhong\b|co\s+[^?]*\bk\??$|co\s+[^?]*\bhong\??$)", qn)
        and not re.search(r"\b(?:nhung|cac|danh\s+sach|liet\s+ke|in\s+ra|nao|ai)\b", qn)
    ):
        return None

    has_entity_target = bool(
        re.search(
            r"\b(?:nhung|cac|danh\s+sach|liet\s+ke|in\s+ra)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|hang|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|nhan\s+vien|phong\s+ban|cua\s+hang|chi\s+nhanh|danh\s+muc)\b",
            qn,
        )
        or re.search(
            r"\b(?:ten\s+|loai\s+|nhom\s+)?(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|hang|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|nhan\s+vien|phong\s+ban|cua\s+hang|chi\s+nhanh|danh\s+muc)\s+nao\b",
            qn,
        )
    )
    if not has_entity_target:
        return None

    if re.search(
        r"\b(?:vuot(?:\s+tren|\s+muc|\s+qua)?|tren(?:\s+muc)?|cao\s+hon(?:\s+muc)?|lon\s+hon(?:\s+muc)?|nhieu\s+hon(?:\s+muc)?|dat\s+tren|above|higher\s+than|greater\s+than|exceed(?:s|ing)?|over)\s+(?:muc\s+|gia\s+tri\s+|doanh\s+thu\s+|doanh\s+so\s+|so\s+luong\s+|thanh\s+tien\s+)?(?:trung\s+binh|binh\s+quan|average|avg)\b",
        qn,
    ):
        return ">"

    if re.search(
        r"\b(?:duoi(?:\s+muc)?|thap\s+hon(?:\s+muc)?|nho\s+hon(?:\s+muc)?|it\s+hon(?:\s+muc)?|kem(?:\s+hon)?(?:\s+muc)?|chua\s+dat(?:\s+muc)?|below|lower\s+than|less\s+than|under)\s+(?:muc\s+|gia\s+tri\s+|doanh\s+thu\s+|doanh\s+so\s+|so\s+luong\s+|thanh\s+tien\s+)?(?:trung\s+binh|binh\s+quan|average|avg)\b",
        qn,
    ):
        return "<"

    return None


def classify_expected_type(question: str) -> QuestionAnalysis:
    """Classify target DataMate answer type & structural cues cleanly across Vietnamese phrasing + Telex typos."""
    q_nfc = normalize_nfc(question)
    qn = normalize_vn_question(q_nfc)

    # Strip concentration percentages inside product names (e.g. "0,1%", "0.9%") before percent detection
    qn_for_pct = re.sub(
        r"(?<=[a-z])\s+\d+(?:[.,]\d+)?\s*%(?=\s+(?:chai|lo|xit|hop|vi|goi|vien|ong|ml|mg|cuoi|ban|gia|don|ton|nhap|trong|thang|ngay|la)\b)",
        "",
        qn,
    )
    # Also guard drug formulations like "efticol 0,9% loc 10 lo" even if word precedes 0,9% without trailing list
    qn_for_pct = re.sub(r"\b\d+[.,]\d+\s*%(?=\s*(?:loc|chai|lo|xit|tui|hop|vien|vi|goi|tuyp|ong)\b)", "", qn_for_pct)

    is_percent = bool(
        re.search(
            r"(?:phan tram|ti le|ty le|ti trong|ty trong|chiem\s+(?:bao nhieu|nhieu|may)|"
            r"(?:bao nhieu|nhieu|may|tang|giam|thay doi|chenh lech|cao hon|thap hon|it hon|nhieu hon|kem)\s*(?:%|phan tram)|%\s*\??$)",
            qn_for_pct,
        )
    )
    money_like = bool(
        re.search(
            r"(?:doanh thu|tien|von|lai|no|chi phi|gia tri|gia ban|gia nhap|don gia|trung binh moi don|gia tri trung binh)",
            qn,
        )
    ) and not is_percent

    # 1. Table (explicit table prompt, extreme comparison high+low, or multi-metric per object)
    q_low_nfc = q_nfc.lower()
    ext_cmp = extract_extreme_comparison_intent(question)
    if ext_cmp is not None and not (
        is_percent and not re.search(r"\b(?:danh sach|in ra|liet ke|bang|phan tich|so sanh)\b", qn)
    ):
        return QuestionAnalysis(expected_type="table", money_like=money_like, extreme_comparison=ext_cmp)

    _has_entity_list_plus_metric = bool(
        re.search(
            r"(?:(?:nhung|cac)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|nhan\s+vien)\s+nao\b|"
            r"\b(?:danh\s+sach|liet\s+ke)\b[^?]{0,80}\b(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom|nhan\s+vien)\b)",
            qn,
        )
        and re.search(
            r"(?:\bva\b|,|\bkem\b)\s*(?:tong\s+)?(?:tien\s+nhap|gia\s+tri\s+nhap|doanh\s+thu|doanh\s+so|thanh\s+tien|so\s+luong(?:\s+nhap|\s+ban)?|cong\s+no|con\s+no|tong\s+tien|so\s+tien|chi\s+tieu|chi\s+phi)\b",
            qn,
        )
    )
    if (
        _has_entity_list_plus_metric
        or re.search(r"\b(?:cho|xuất|lập|tạo)\s+bảng\b|\bbảng\s*\d+\b", q_low_nfc)
        or re.search(r"(?:kem so tien|so no cua tung|moi nguoi con no|kem doanh thu|kem so luong|\bva\s+doanh\s+thu\b|\bva\s+so\s+luong\b)", qn)
    ):
        cols = ["khach_hang", "so_tien_no"] if (re.search(r"\bno\b", qn) and not _has_entity_list_plus_metric) else None
        return QuestionAnalysis(expected_type="table", money_like=money_like, expected_table_cols=cols)

    # 2. Boolean (yes/no trend or predicate questions)
    if (
        re.search(
            r"(?:co\s+[^?]*\bkhong\b|co\s+[^?]*\bk\??$|co\s+[^?]*\bhong\??$|co\s+tang\s+lien\s+tuc|"
            r"co\s+luon\s+cao\s+hon|co\s+phai\s+.*(?:cao hon|lon hon|thap hon|nhieu hon|it hon)|co\s+le\s+phep)",
            qn,
        )
        and not re.search(r"\b(?:bao nhieu|may|nao|ai|gi|chi|tuoi no)\b", qn)
    ):
        return QuestionAnalysis(expected_type="boolean")

    # 3. Percent (distinguish grouped share breakdown tables from single scalar percentages)
    if is_percent:
        if re.search(
            r"\b(?:cua\s+tung|theo\s+tung|tung\s+(?:loai|nhom|kenh|khach|mon|san\s+pham|mat\s+hang|thuoc|vat\s+lieu|nhan\s+vien|cua\s+hang|chi\s+nhanh)"
            r"|moi\s+(?:loai|nhom|kenh|khach|mon|san\s+pham|mat\s+hang)"
            r"|by\s+(?:category|type|group|channel|product|customer)"
            r"|each\s+(?:category|type|group|channel|product|customer))\b",
            qn,
        ):
            return QuestionAnalysis(expected_type="table", money_like=False)
        return QuestionAnalysis(expected_type="percent")

    # 4. Date ("ngày nào" / "tháng nào")
    if re.search(r"\bthang nao\b", qn) and not re.search(r"\bngay nao\b", qn):
        return QuestionAnalysis(expected_type="date", date_granularity="month", money_like=money_like)
    if re.search(r"\b(?:ngay nao|hom nao|bua nao)\b", qn):
        return QuestionAnalysis(expected_type="date", date_granularity="day", money_like=money_like)

    # 4b. Explicit time-series trend table ("xu hướng ... theo từng ngày/tháng/quý/năm")
    if (
        re.search(
            r"(?:\b(?:xu\s+huong|dien\s+bien|bien\s+dong|bieu\s+do)\b[^?]*\btheo\s+(?:tung\s+|moi\s+|cac\s+)?(?:ngay|thang|quy|nam|tuan)\b"
            r"|\b(?:doanh\s+thu|doanh\s+so|thanh\s+tien|tong\s+tien|tien\s+dich\s+vu|tien\s+thue|so\s+luong|so\s+don|chi\s+phi|loi\s+nhuan)[^?]*\btheo\s+tung\s+(?:ngay|thang|quy|nam|tuan)\b"
            r"|\b(?:daily|monthly|quarterly|weekly)\s+[^?]*\btrend\b"
            r"|\btrend\b[^?]*\bby\s+(?:day|date|month|quarter|year)\b)",
            qn,
        )
        and not is_percent
        and not re.search(
            r"\b(?:lan\s+luot|theo\s+thu\s+tu|hai\s+so|ba\s+so|ghi\s+\d+\s+so|trung\s+binh\s+moi|binh\s+quan\s+moi|co\s+bao\s+nhieu\s+(?:ngay|thang)|co\s+[^?]*\bkhong)\b",
            qn,
        )
    ):
        return QuestionAnalysis(expected_type="table", money_like=money_like)

    # 5. List variants (carefully exclude 4-digit years & drug packaging sizes!)
    if re.search(r"\b(?:chan|nguyen)\b", qn) and re.search(r"\ble\b", qn) and re.search(r"\b(?:ton|con|duoc|may|bao nhieu)\b", qn):
        return QuestionAnalysis(expected_type="list", is_list_unit_pair=True, expected_list_len=2)
    if (
        re.search(r"(?:hai so|ba so|ghi \d+ so|lan luot|theo thu tu|moi ben bao nhieu|moi loai bao nhieu|moi nhom bao nhieu|moi thang|nhom tuoi no)", qn)
        or re.search(r"\b(?:bao nhieu|may)\b[^?]{0,110}(?:\bva\b|,)\s*[^?]{0,110}\b(?:bao nhieu|may)\b", qn)
        or re.search(r"\bdoanh thu\b[^?]{0,70}\bva\s+doanh thu\b", qn)
    ):
        return QuestionAnalysis(expected_type="list", money_like=money_like)

    qn_for_topk = re.sub(
        r"\b(?:hop|loc|vi|goi|chai|thung|tui)\s+\d+\s+(?:vi|lo|vien|goi|ong|chai|tui)(?:\s*x\s*\d+\w*)?\b",
        "",
        qn,
    )
    plural_top_match = re.search(
        r"(?:top\s*\d+|liet ke|danh\s+sach|"
        r"(?:nhung|cac)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|hang|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|nhan\s+vien|phong\s+ban|danh\s+muc)\s+nao|"
        r"(?<!/)(?<!\d)\b(?:[2-9]|1\d|20)\s+(?:thuoc|loai thuoc|vat lieu|mat hang|hang hoa|hang|mon|san pham|khach hang|khach|nhan vien|nha cung cap|nhom hang|lo\b(?!\s*x\s*\d)))",
        qn_for_topk,
    )
    plural_entity_list_match = re.search(
        r"(?:danh\s+sach|liet\s+ke|in\s+ra|(?:cho\s+(?:toi\s+)?)?xem)?\s*"
        r"(?:nhung|cac)\s+(?:ten\s+|loai\s+|nhom\s+|ma\s+)?"
        r"(?:thuoc|vat\s+lieu|mat\s+hang|san\s+pham|mon|hang\s+hoa|hang|khach(?:\s+hang)?|nha\s+cung\s+cap|ncc|kenh(?:\s+ban)?|nhom(?:\s+mon|\s+hang|\s+thuoc)?|nhan\s+vien|phong\s+ban|danh\s+muc)\b",
        qn_for_topk,
    )
    is_scalar_count_or_sum_q = bool(
        re.search(
            r"(?:co\s+bao\s+nhieu|bao\s+nhieu|\bmay\s+(?:mon|thuoc|san\s+pham|mat\s+hang|loai|don|hoa\s+don|khach|nhom)"
            r"|tong\s+(?:so|doanh\s+thu|doanh\s+so|thanh\s+tien|tien|so\s+luong|cong\s+no|gia\s+tri|luong)"
            r"|dem\s+so|trung\s+binh|binh\s+quan)",
            qn_for_topk,
        )
        and not re.search(r"\b(?:danh\s+sach|liet\s+ke|in\s+ra|nao)\b", qn_for_topk)
    )
    if (
        (plural_top_match or (plural_entity_list_match and not is_scalar_count_or_sum_q))
        and extract_ordinal_rank(question) is None
    ):
        return QuestionAnalysis(expected_type="list", money_like=money_like)

    # 6. String (single named customer/item/staff/supplier/batch or N-th ranked entity)
    if (
        re.search(
            r"(?:la ai|ai la|ai trong|\bai\b.*\bnhat\b|khach(?: hang)? nao|(?:ten )?mat hang nao|hang nao|(?:ten )?san pham nao|(?:ten )?mon nao|"
            r"(?:ten |loai )?thuoc nao|(?:ten |loai )?vat lieu nao|"
            r"nhan vien nao|nha cung cap nao|nhom hang nao|nhom mon nao|nhom thuoc nao|danh muc nao|kenh(?: ban)? nao|lo nao|"
            r"\b(?:thuoc|vat lieu|san pham|mat hang|hang|mon|khach hang|nhan vien|nha cung cap)\b.*\b(?:la gi|la chi|la ai)\b)",
            qn,
        )
        and not re.search(r"\b(?:bao nhieu|may|nhung ai|top)\b", qn)
    ) or (
        extract_ordinal_rank(question) is not None
        and re.search(r"\b(?:thuoc|vat\s+lieu|san\s+pham|mat\s+hang|hang|mon|khach\s+hang|khach|nhan\s+vien|nha\s+cung\s+cap|nhom\s+hang|nhom\s+mon|danh\s+muc|kenh|cua\s+hang|chi\s+nhanh|lo)\b", qn)
        and not re.search(r"^(?:doanh\s+thu|tong\s+doanh\s+thu|so\s+luong|tong\s+so\s+luong|gia\s+tri|so\s+tien|muc\s+luong)\b|\b(?:bao\s+nhieu|may)\b", qn)
    ):
        return QuestionAnalysis(expected_type="string", money_like=money_like)

    return QuestionAnalysis(expected_type="number", money_like=money_like)


_RETRACTION_MARKER_RE = re.compile(
    r"(?:^|[\s,;.\n])(?:à\s+nhầm|ý\s+nhầm|ý\s+lộn|à\s+quên|nói\s+nhầm|nhầm[,:\s]+là|sửa\s+lại(?:\s+là)?|"
    r"a\s+nham|y\s+nham|y\s+lon|a\s+quen|noi\s+nham|sua\s+lai(?:\s+la)?)\b[,:\s]*(.+)$",
    re.IGNORECASE | re.DOTALL,
)

