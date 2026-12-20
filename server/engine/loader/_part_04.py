from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def _forward_fill_order_groups(headers: Sequence[str], rows: List[List[Any]]) -> Tuple[List[List[Any]], int]:
    """
    Implement Rulebook §7/§8: when a multi-row order/voucher/employee group leaves
    group-level header cells blank on continuation lines (or repeats the group ID while
    leaving customer/date cells blank), inherit non-money/non-quantity group attributes
    from the first line of that group. Never forward-fill one-time amounts (`Cọc`, `Thành tiền`),
    quantity columns, or day-matrix cells (e.g. attendance `1..31`).
    """
    if not rows or not headers:
        return rows, 0

    group_col: Optional[int] = None
    for idx, h in enumerate(headers):
        if _GROUP_ID_COL_RE.search(h):
            group_col = idx
            break

    # Detect wide day-matrix tables (e.g. Chấm công 1..31) so we NEVER copy day values from Vào -> Ra rows!
    day_col_indices = {
        idx for idx, h in enumerate(headers) if normalize_nfc(h).isdigit() and 1 <= int(normalize_nfc(h)) <= 31
    }
    is_wide_day_matrix = len(day_col_indices) >= 5

    # Case A: Unkeyed table with leading primary transaction date column blank on continuation rows
    # (never trigger on due/return/expiry dates like han_tra, nor when another date column exists!)
    if group_col is None:
        is_due_or_alt_date = bool(re.search(r"h[aạ]n|tr[aả]|giao|sinh", headers[0], re.IGNORECASE))
        has_other_date_col = any(_DATE_COL_RE.search(h) for h in headers[1:])
        if _DATE_COL_RE.search(headers[0]) and not is_due_or_alt_date and not has_other_date_col:
            has_blank_d = any(_is_blank(r[0]) for r in rows)
            has_filled_d = any(not _is_blank(r[0]) for r in rows)
            if has_blank_d and has_filled_d:
                filled = 0
                prev_date: Any = None
                for row in rows:
                    if not _is_blank(row[0]):
                        prev_date = row[0]
                    elif prev_date is not None and any(not _is_blank(row[j]) for j in range(1, len(headers))):
                        row[0] = prev_date
                        filled += 1
                return rows, filled
        return rows, 0

    # Determine which columns may safely inherit within the same group
    forbidden_cols: set[int] = set(day_col_indices)
    for idx, h in enumerate(headers):
        if _is_money_or_qty_header(h):
            forbidden_cols.add(idx)
        elif is_wide_day_matrix and idx > group_col and re.search(r"v[aà]o|ra|ca|lo[aạ]i", h, re.IGNORECASE):
            forbidden_cols.add(idx)

    # Check if continuation lines either leave group_col blank OR repeat the same group ID with blank dates/customer
    has_blank_group = any(_is_blank(r[group_col]) for r in rows)
    has_filled_group = any(not _is_blank(r[group_col]) for r in rows)
    if not has_filled_group:
        return rows, 0

    has_repeat_group = False
    if not has_blank_group and len(rows) > 1:
        for r_i in range(1, len(rows)):
            cur_id = rows[r_i][group_col]
            prev_id = rows[r_i - 1][group_col]
            if not _is_blank(cur_id) and not _is_blank(prev_id) and normalize_nfc(str(cur_id)) == normalize_nfc(str(prev_id)):
                if any(_is_blank(rows[r_i][j]) and j not in forbidden_cols and not _is_blank(rows[r_i - 1][j]) for j in range(len(headers))):
                    has_repeat_group = True
                    break

    if not (has_blank_group or has_repeat_group):
        return rows, 0

    filled = 0
    prev_header_row: Optional[List[Any]] = None
    prev_group_key: Optional[str] = None
    for row in rows:
        cur_val = row[group_col]
        if not _is_blank(cur_val):
            cur_key = normalize_nfc(str(cur_val))
            if prev_header_row is not None and prev_group_key == cur_key:
                # Repeated group ID row (e.g. P0001 continuation row): inherit missing group metadata only
                changed = False
                for j in range(len(headers)):
                    if j == group_col or j in forbidden_cols:
                        continue
                    # Do not copy free-form Ghi chú onto explicit repeated ID lines
                    if re.search(r"ghi[\s_]*ch[uú]|^gc$", headers[j], re.IGNORECASE):
                        continue
                    if _is_blank(row[j]) and not _is_blank(prev_header_row[j]):
                        row[j] = prev_header_row[j]
                        changed = True
                if changed:
                    filled += 1
            else:
                prev_header_row = row
                prev_group_key = cur_key
        elif prev_header_row is not None:
            # Blank group ID continuation row: copy blank non-money/non-qty/non-day cells
            changed = False
            for j in range(len(headers)):
                if j in forbidden_cols:
                    continue
                if _is_blank(row[j]) and not _is_blank(prev_header_row[j]):
                    row[j] = prev_header_row[j]
                    changed = True
            if changed:
                filled += 1
    return rows, filled


_VI_WORD_DIGITS = {
    "không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4,
    "năm": 5, "lăm": 5, "nhăm": 5, "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9,
}


_VI_WORD_SCALES = {
    "nghìn": 1_000, "ngàn": 1_000,
    "triệu": 1_000_000,
    "tỷ": 1_000_000_000, "tỉ": 1_000_000_000,
}


def _parse_vi_words_number(text: str) -> Optional[int]:
    """Parse spoken Vietnamese money/number phrases like 'hai triệu tám trăm nghìn'."""
    cleaned = re.sub(r"(?:\s*(?:vn[dđ]|[dđ]|đồng))+$", "", normalize_nfc(text).lower()).strip()
    if not cleaned or any(ch.isdigit() for ch in cleaned):
        return None
    tokens = [tok for tok in re.split(r"[\s,]+", cleaned) if tok]
    if len(tokens) < 2:
        return None

    has_scale = False
    total = 0
    group = 0
    last_unit = 0
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in _VI_WORD_DIGITS:
            d = _VI_WORD_DIGITS[tok]
            if i + 1 < len(tokens) and tokens[i + 1] == "trăm":
                group += d * 100
                has_scale = True
                last_unit = 100
                i += 2
            elif i + 1 < len(tokens) and tokens[i + 1] == "mươi":
                group += d * 10
                has_scale = True
                last_unit = 10
                i += 2
            else:
                group += d
                last_unit = 1
                i += 1
        elif tok == "mười":
            group += 10
            has_scale = True
            last_unit = 10
            i += 1
        elif tok in {"linh", "lẻ"}:
            i += 1
        elif tok == "rưỡi":
            if last_unit >= 1000:
                total += last_unit // 2
            elif group > 0:
                group += 5 if last_unit == 10 else 50 if last_unit == 100 else 0
            i += 1
        elif tok in _VI_WORD_SCALES:
            scale = _VI_WORD_SCALES[tok]
            has_scale = True
            total += (group if group > 0 else 1) * scale
            group = 0
            last_unit = scale
            i += 1
        else:
            return None

    if not has_scale:
        return None
    return total + group


def _parse_vn_number(val: Any, dot_is_thousands: bool, allow_slang_money: bool = False) -> Optional[float | int]:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if val != val:
            return None
        return int(val) if val.is_integer() else val
    if not isinstance(val, str):
        return None

    s = normalize_nfc(val)
    if not s:
        return None
    # Preserve identifiers with leading zeros (phone numbers, zero-padded codes)
    if len(s) > 1 and s[0] == "0" and s.isdigit():
        return None

    if allow_slang_money:
        m_mul = _MUL_EXPR_RE.match(s)
        if m_mul:
            left_num = _parse_vn_number(m_mul.group(1), dot_is_thousands=dot_is_thousands, allow_slang_money=True)
            right_num = float(m_mul.group(2).replace(",", "."))
            if left_num is not None:
                prod = float(left_num) * right_num
                return round(prod) if abs(prod - round(prod)) < 1e-6 else prod
        spoken_val = _parse_vi_words_number(s)
        if spoken_val is not None:
            return spoken_val

    m_tr = _TR_RE.match(s)
    if m_tr:
        head = m_tr.group(1).replace(",", ".")
        tail = m_tr.group(2)
        if tail and "." not in head:
            num = float(f"{head}.{tail}") * 1_000_000
        else:
            num = float(head) * 1_000_000
        return round(num) if abs(num - round(num)) < 1e-6 else num

    m_k = _K_RE.match(s)
    if m_k:
        head = m_k.group(1).replace(",", ".")
        num = float(head) * 1_000
        return round(num) if abs(num - round(num)) < 1e-6 else num

    if allow_slang_money:
        m_cu = _CU_RE.match(s)
        if m_cu:
            num = float(m_cu.group(1).replace(",", ".")) * 1_000_000
            return round(num) if abs(num - round(num)) < 1e-6 else num
        m_xi = _XI_LIT_RE.match(s)
        if m_xi:
            num = float(m_xi.group(1).replace(",", ".")) * 100_000
            return round(num) if abs(num - round(num)) < 1e-6 else num
        m_canh = _CANH_CA_RE.match(s)
        if m_canh:
            num = float(m_canh.group(1).replace(",", ".")) * 1_000
            return round(num) if abs(num - round(num)) < 1e-6 else num

    # Strip trailing Vietnamese currency markers (đ, vnđ, vnd, ₫)
    s_cur = re.sub(r"(?:\s*(?:vn[dđ]|[dđ]|₫))\s*$", "", s, flags=re.IGNORECASE).strip()
    if not s_cur:
        return None
    if len(s_cur) > 1 and s_cur[0] == "0" and s_cur.isdigit():
        return None

    # Scientific notation strings (e.g. "2.25E+07", "1E+06")
    if _SCI_NUM_RE.match(s_cur):
        try:
            num = float(s_cur.replace(",", "."))
            if num != num:
                return None
            return round(num) if abs(num - round(num)) < 1e-9 and abs(num) < 1e15 else num
        except ValueError:
            return None

    # Whitespace/NBSP thousands separator (e.g. "17 500 000", "486 779", "60 000")
    if _SPACE_THOUSANDS_RE.match(s_cur):
        s_cur = re.sub(r"[\s\u00a0]+", "", s_cur)

    if "," in s_cur and "." in s_cur:
        if re.match(r"^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$", s_cur):
            s_cur = s_cur.replace(",", "")
        elif re.match(r"^[+-]?\d{1,3}(?:\.\d{3})+(?:,\d+)?$", s_cur):
            s_cur = s_cur.replace(".", "").replace(",", ".")
        else:
            return None
    elif "," in s_cur:
        if re.match(r"^[+-]?\d{1,3}(?:,\d{3})+$", s_cur):
            s_cur = s_cur.replace(",", "")
        elif s_cur.count(",") == 1:
            s_cur = s_cur.replace(",", ".")
        else:
            return None
    elif "." in s_cur:
        if s_cur.count(".") > 1 and re.match(r"^[+-]?\d{1,3}(?:\.\d{3})+$", s_cur):
            s_cur = s_cur.replace(".", "")
        elif dot_is_thousands and re.match(r"^[+-]?\d{1,3}\.\d{3}$", s_cur):
            s_cur = s_cur.replace(".", "")

    try:
        num = float(s_cur)
    except ValueError:
        return None
    if num != num:
        return None
    return round(num) if abs(num - round(num)) < 1e-9 and abs(num) < 1e15 else num


def _infer_dot_thousands(col_name: str, values: Sequence[Any]) -> bool:
    if _MONEY_COL_RE.search(col_name):
        return True
    has_vnd_or_multidot = False
    has_dot_3_thousands = False
    has_plain_4plus_int = False
    has_small_decimal = False
    for v in values[:300]:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if isinstance(v, int) and abs(v) >= 1000:
                has_plain_4plus_int = True
            elif isinstance(v, float) and not v.is_integer():
                has_small_decimal = True
            continue
        if not isinstance(v, str):
            continue
        s = normalize_nfc(v)
        if re.search(r"(?:[dđ]|₫)$", s, re.IGNORECASE) or s.count(".") >= 2 or re.search(r",\d{3}$", s):
            has_vnd_or_multidot = True
        elif re.match(r"^[+-]?\d{1,3}\.\d{3}$", s):
            has_dot_3_thousands = True
        elif re.match(r"^[+-]?\d{4,}$", s):
            has_plain_4plus_int = True
        elif re.match(r"^[+-]?\d+\.\d{1,2}$", s):
            has_small_decimal = True
    return (has_vnd_or_multidot or (has_dot_3_thousands and has_plain_4plus_int)) and not has_small_decimal


def _extract_year_hint(name: str) -> Optional[int]:
    m = _YEAR_RE.search(name)
    return int(m.group(1)) if m else None

