from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

def read_xlsx_sheets_with_merges(
    path: pathlib.Path,
) -> Dict[str, Tuple[List[List[Any]], List[Tuple[int, int, int, int]]]]:
    """
    Read all sheets of an ``.xlsx`` workbook quickly via streaming XML parsing,
    returning ``{sheet_name: (rows, merged_ranges)}`` with 0-based merge tuples.
    Falls back to ``openpyxl`` if the XML structure is non-standard.
    """
    try:
        sheets: Dict[str, Tuple[List[List[Any]], List[Tuple[int, int, int, int]]]] = {}
        with zipfile.ZipFile(path) as zf:
            date_styles = _parse_xlsx_styles(zf)
            sst: List[str] = []
            if "xl/sharedStrings.xml" in zf.namelist():
                sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in sst_root.iter(_EXCEL_NS + "si"):
                    sst.append("".join(t.text or "" for t in si.iter(_EXCEL_NS + "t")))

            wb_xml = ET.fromstring(zf.read("xl/workbook.xml"))
            rels_xml = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            rid_to_target = {r.attrib["Id"]: r.attrib["Target"] for r in rels_xml}

            for sh in wb_xml.iter(_EXCEL_NS + "sheet"):
                sname = normalize_nfc(sh.attrib["name"])
                rid = sh.attrib.get(_REL_NS + "id")
                if not rid or rid not in rid_to_target:
                    continue
                target = rid_to_target[rid].lstrip("/")
                if not target.startswith("xl/"):
                    target = "xl/" + target

                rows: List[List[Any]] = []
                merges: List[Tuple[int, int, int, int]] = []
                with zf.open(target) as xf:
                    for _, el in ET.iterparse(xf, events=("end",)):
                        if el.tag == _EXCEL_NS + "row":
                            rvals: List[Any] = []
                            for cell in el.findall(_EXCEL_NS + "c"):
                                ref = cell.attrib.get("r")
                                idx = _col_ref_to_idx(ref) if ref else None
                                if idx is None:
                                    idx = len(rvals)
                                while len(rvals) < idx:
                                    rvals.append(None)

                                ctype = cell.attrib.get("t")
                                v_el = cell.find(_EXCEL_NS + "v")
                                is_el = cell.find(_EXCEL_NS + "is")
                                val: Any = None
                                if ctype == "s" and v_el is not None and v_el.text is not None:
                                    val = sst[int(v_el.text)]
                                elif ctype == "inlineStr" and is_el is not None:
                                    val = "".join(x.text or "" for x in is_el.iter(_EXCEL_NS + "t"))
                                elif ctype == "b" and v_el is not None and v_el.text is not None:
                                    val = v_el.text == "1"
                                elif ctype == "str" and v_el is not None:
                                    val = v_el.text or ""
                                elif ctype == "e":
                                    val = None
                                elif v_el is not None and v_el.text is not None:
                                    txt = v_el.text
                                    s_idx_raw = cell.attrib.get("s")
                                    is_dt_style = s_idx_raw is not None and int(s_idx_raw) in date_styles
                                    try:
                                        num_val: int | float = (
                                            int(txt) if ("." not in txt and "e" not in txt.lower()) else float(txt)
                                        )
                                        val = _excel_serial_to_val(num_val) if is_dt_style else num_val
                                    except ValueError:
                                        val = txt
                                rvals.append(val)
                            # Pad rows to exact Excel row index (handling skipped blank top rows!)
                            r_attr = el.attrib.get("r")
                            if r_attr and r_attr.isdigit():
                                r_zero = int(r_attr) - 1
                                while len(rows) < r_zero:
                                    rows.append([])
                            rows.append(rvals)
                            el.clear()
                        elif el.tag == _EXCEL_NS + "mergeCell":
                            mref = el.attrib.get("ref")
                            if mref:
                                parsed_m = _parse_merge_range(mref)
                                if parsed_m is not None:
                                    merges.append(parsed_m)
                            el.clear()
                sheets[sname] = (rows, merges)
        return sheets
    except Exception:
        import openpyxl

        wb = openpyxl.load_workbook(path, read_only=False, data_only=True)
        try:
            out: Dict[str, Tuple[List[List[Any]], List[Tuple[int, int, int, int]]]] = {}
            for name in wb.sheetnames:
                sh = wb[name]
                s_rows = [list(r) for r in sh.iter_rows(values_only=True)]
                s_merges = [
                    (rng.min_row - 1, rng.min_col - 1, rng.max_row - 1, rng.max_col - 1)
                    for rng in sh.merged_cells.ranges
                ]
                out[normalize_nfc(name)] = (s_rows, s_merges)
            return out
        finally:
            wb.close()


def read_xlsx_sheets(path: pathlib.Path) -> Dict[str, List[List[Any]]]:
    """
    Read all sheets of an ``.xlsx`` workbook quickly via streaming XML parsing.
    Falls back to ``openpyxl`` if the XML structure is non-standard.
    """
    return {sname: rows for sname, (rows, _) in read_xlsx_sheets_with_merges(path).items()}


def read_csv_rows(path: pathlib.Path) -> List[List[Any]]:
    """Read a CSV file handling UTF-8 BOM, CRLF, and `,`/`;` delimiter detection."""
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    sample = "\n".join(text.splitlines()[:5])
    sep = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.reader(text.splitlines(), delimiter=sep)
    return [list(row) for row in reader]


def _trim_row(row: Sequence[Any]) -> List[Any]:
    end = len(row)
    while end > 0 and _is_blank(row[end - 1]):
        end -= 1
    return list(row[:end])


def _looks_like_data_cell(val: Any) -> bool:
    if isinstance(val, (bool, int, float, dt.date, dt.datetime)):
        return True
    s = normalize_nfc(str(val))
    if not s:
        return False
    if re.match(r"^(?:ORD|PAY|PN|KH|SP|NV|HS|TH|BN|PK|VC)\d+$", s, re.IGNORECASE):
        return True
    if _TR_RE.match(s) or _K_RE.match(s):
        return True
    if re.match(r"^\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}$", s):
        return True
    if re.match(r"^\d{4}[/\-.]\d{1,2}[/\-.]\d{1,2}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?$", s):
        return True
    if re.match(r"^[+-]?\d[\d.,\s]*(?:vn[dđ]|[dđ]|₫)?$", s, re.IGNORECASE):
        return True
    if _SCI_NUM_RE.match(s):
        return True
    return False


def _is_sequential_header_numbers(trimmed: Sequence[Any]) -> bool:
    """Detect wide matrix column headers like days 1..31 or months 1..12 alongside text labels."""
    seq_nums: List[int] = []
    text_labels = 0
    for c in trimmed:
        if _is_blank(c):
            continue
        if isinstance(c, int) and not isinstance(c, bool) and 1 <= c <= 31:
            seq_nums.append(c)
        elif isinstance(c, float) and c.is_integer() and 1 <= int(c) <= 31:
            seq_nums.append(int(c))
        elif isinstance(c, str) and normalize_nfc(c).isdigit():
            n = int(normalize_nfc(c))
            if 1 <= n <= 31:
                seq_nums.append(n)
            else:
                text_labels += 1
        else:
            text_labels += 1
    if len(seq_nums) < 5 or text_labels < 2:
        return False
    return all(seq_nums[i] + 1 == seq_nums[i + 1] for i in range(len(seq_nums) - 1))


def detect_header_row(
    rows: Sequence[Sequence[Any]],
    max_scan: int = 20,
    merges: Optional[List[Tuple[int, int, int, int]]] = None,
) -> int:
    """
    Identify the true column-header row index in top rows of a sheet/CSV.
    Handles title banners, legend/prose rows, sequential day matrix headers (1..31),
    filter banners, blank spacers, and horizontally merged super-headers.
    """
    candidates = rows[:max_scan]
    if not candidates:
        return 0

    # Estimate body width from lower rows so narrow legend/banner rows never outscore real wide headers
    body_widths = [
        len(_trim_row(r))
        for r in rows[2:50]
        if sum(1 for c in r if not _is_blank(c)) >= 2
    ]
    body_width = 0
    if body_widths:
        sorted_w = sorted(body_widths)
        body_width = sorted_w[int(0.75 * (len(sorted_w) - 1))]

    horiz_span_bonus: Dict[int, int] = Counter()
    if merges:
        for r1, c1, r2, c2 in merges:
            if r1 == r2 and c2 > c1:
                horiz_span_bonus[r1] += (c2 - c1)

    best_idx = 0
    best_score = (-1, -1, -1, -1, -1.0, -1, 0)
    for idx, raw_row in enumerate(candidates):
        trimmed = _trim_row(raw_row)
        non_empty_vals = [normalize_nfc(str(c)) for c in trimmed if not _is_blank(c)]
        non_empty = len(non_empty_vals)
        if non_empty < 2:
            continue

        allow_seq_nums = _is_sequential_header_numbers(trimmed)
        data_like_cnt = 0
        for c in trimmed:
            if _is_blank(c):
                continue
            if allow_seq_nums:
                cs = normalize_nfc(str(c)) if not isinstance(c, (int, float)) else str(int(c))
                if cs.isdigit() and 1 <= int(cs) <= 31:
                    continue
            if _looks_like_data_cell(c):
                data_like_cnt += 1
        if data_like_cnt > 0:
            continue

        # Reject 2-cell metadata/filter rows like ["Trạng thái đơn hàng", "Đặt hàng (Đã duyệt)"]
        if non_empty == 2 and _BANNER_PREFIX_RE.match(non_empty_vals[0]):
            continue
        # Reject key-value metadata lines like ["Lớp", "7A2", "Môn", "Công nghệ"] or ["Năm", "2026"]
        if non_empty in (2, 4) and all(_PREHEADER_KV_KEYS_RE.match(non_empty_vals[k]) for k in range(0, non_empty, 2)):
            continue

        colon_cnt = sum(1 for v in non_empty_vals if ":" in v)
        avg_len = sum(len(v) for v in non_empty_vals) / max(1, non_empty)
        is_prose_legend = (colon_cnt / max(1, non_empty) >= 0.4) or (avg_len > 28.0)

        effective_width = max(len(trimmed), max((c2 + 1 for r1, c1, r2, c2 in (merges or []) if r1 <= idx <= r2), default=0))
        effective_non_empty = min(effective_width, non_empty + horiz_span_bonus.get(idx, 0))
        density = effective_non_empty / max(1, effective_width)

        unique_cnt = len({v.lower() for v in non_empty_vals})
        not_prose = 0 if is_prose_legend else 1
        matches_width = 1 if (body_width < 4 or effective_width >= max(2, int(body_width * 0.6))) else 0
        is_dense = 1 if density >= 0.80 else 0
        is_all_unique = 1 if unique_cnt == non_empty else 0

        score = (not_prose, matches_width, is_dense, is_all_unique, round(density, 2), effective_non_empty, -idx)
        if score > best_score:
            best_score = score
            best_idx = idx

    return best_idx

