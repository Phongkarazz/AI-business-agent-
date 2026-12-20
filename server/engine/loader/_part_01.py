from __future__ import annotations
from server.engine.loader._imports import *  # noqa: F401,F403

_CALENDAR_CACHE: Dict[str, SolarLunarCalendar] = {}


def _discover_lunar_calendar(start_dir: pathlib.Path) -> Optional[SolarLunarCalendar]:
    """Locate and cache the split's ``calendar.csv`` if present at or near the workspace root."""
    cur = pathlib.Path(start_dir)
    for cand in (cur / "calendar.csv", cur.parent / "calendar.csv", cur.parent.parent / "calendar.csv"):
        if cand.is_file():
            key = str(cand.resolve())
            cal = _CALENDAR_CACHE.get(key)
            if cal is None:
                try:
                    cal = SolarLunarCalendar(cand)
                    _CALENDAR_CACHE[key] = cal
                except Exception:
                    return None
            return cal
    return None


_SPLIT_SUFFIX_RE = re.compile(
    r"(?:\s*\(\d+\)$|[._-]\d{6,8}[_-]\d{6,8}$|[._-](?:part|p|ky|k[yỳ]|t|thang|q)?(?:\d{1,2}|20\d{2})$)",
    re.IGNORECASE,
)


_YEAR_RE = re.compile(r"(20\d{2})")


_SUMMARY_CELL_RE = re.compile(
    r"^(?:"
    r"t[oổ]ng(?:\s+(?:c[oộ]ng|ng[aà]y|th[aá]ng|qu[yý]|n[aă]m|bill|[dđ][oơ]n|ti[eề]n|h[oợ]p))?(?:\s*[:\-]|\s+[\d/.\-]+|\s*$)"
    r"|c[oộ]ng(?:\s+(?:ng[aà]y|th[aá]ng|t[aấ]t\s*c[aả]))?(?:\s*[:\-]|\s+[\d/.\-]+|\s*$)"
    r"|grand\s*total\b"
    r"|sub\s*total\b"
    r"|total\b(?:\s*[:\-]|\s*$)"
    r"|ghi\s*ch[uú]\s*:.*"
    r")$",
    re.IGNORECASE,
)


_SECTION_DIVIDER_RE = re.compile(
    r"^(?:k[yỳ]\s+k[eê]\s+khai\s*:|\d+\.\s*ng[aà]nh\s+ngh[eề]\s*:|ph[oò]ng\s+|b[oộ]\s+ph[aậ]n\s+|nh[oó]m\s+)",
    re.IGNORECASE,
)


_BANNER_PREFIX_RE = re.compile(
    r"^(?:s[oổ]\s+chi\s+ti[eế]t|danh\s+s[aá]ch|b[aả]ng\s+k[eê]|s[oổ]\s+ghi|s[oổ]\s+chi\s+ph[ií]|k[yỳ]\s+b[aá]o\s+c[aá]o|tr[aạ]ng\s+th[aá]i\s+[dđ][oơ]n)",
    re.IGNORECASE,
)


_ORDER_ID_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:"
    r"m[aã][\s_]*(?:h[oó]a[\s_]*[dđ][oôơ]n|[dđ][oôơ]n(?:[\s_]*h[aà]ng)?|phi[eế]u|gd|ch[uứ]ng[\s_]*t[uừ]|bill|[dđ]h|ph\.?nk)"
    r"|s[oố][\s_]*(?:phi[eế]u|ct|h[oó]a[\s_]*[dđ][oôơ]n|bill|ch[uứ]ng[\s_]*t[uừ]|hi[eệ]u|h[dđ])"
    r"|s\.[dđ]\.h[aà]ng|s\.h[dđ]|phi[eế]u"
    r"|ma_don|ma_gd|ma_dh|so_ct|so_hoa_don"
    r")(?:[\s_.]|$)",
    re.IGNORECASE,
)


_GROUP_ID_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:"
    r"m[aã][\s_]*(?:h[oó]a[\s_]*[dđ][oôơ]n|[dđ][oôơ]n(?:[\s_]*h[aà]ng)?|phi[eế]u|gd|ch[uứ]ng[\s_]*t[uừ]|bill|[dđ]h|ph\.?nk|nv|nh[aâ]n[\s_]*vi[eê]n|hs|h[oọ]c[\s_]*sinh|th[eẻ])"
    r"|s[oố][\s_]*(?:phi[eế]u|ct|h[oó]a[\s_]*[dđ][oôơ]n|bill|ch[uứ]ng[\s_]*t[uừ]|hi[eệ]u|h[dđ]|bn)"
    r"|s\.[dđ]\.h[aà]ng|s\.h[dđ]|phi[eế]u"
    r"|ma_don|ma_gd|ma_dh|ma_nv|ma_hs|so_ct|so_hoa_don|so_bn"
    r")(?:[\s_.]|$)",
    re.IGNORECASE,
)


_DATE_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:"
    r"ng[aà]y[\s_a-z0-9\-]*"
    r"|ng(?:\.?$|[\s_.]+(?:[dđ][oơ]n|h[dđ]|t\.?to[aá]n|nh[aậ]p|[dđ]i|[aá]p|l[aấ]y|tr[aả]|thu|[dđ][aặ]t)[a-zÀ-ỹ\s_.]*)"
    r"|th[oờ]i[\s_]*(?:gian|kh[aắ]c|[dđ]i[eể]m)[\s_a-z0-9]*"
    r"|t\.?gian[\s_a-z0-9.]*"
    r"|h[aạ]n[\s_]*(?:s[uử][\s_]*d[uù]ng|d[uù]ng|tr[aả]|thanh[\s_]*to[aá]n)"
    r"|hsd|sinh[\s_]*nh[aậ]t|t[aạ]o[\s_]*l[uú]c|date|created|updated|ngayban"
    r")(?:[\s_.]|$)",
    re.IGNORECASE,
)


_TIME_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:gi[oờ]|gio|th[oờ]i[\s_]*(?:gian|[dđ]i[eể]m)|time)(?:[\s_.]|$)",
    re.IGNORECASE,
)


_QTY_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:s[oố][\s_]*l[uư][oợ]ng|soluong|sluong|sl|s\.l|qty|t[oồ]n[\s_]*(?:cu[oố]i|kho|th[uự]c)|c[aâ]n[\s_]*\(?|s[oố][\s_]*ch[uụ]c|s[oố][\s_]*[dđ][oồ]|b[oỏ][\s_]*h[eé]o)(?:[\s_.]|$)",
    re.IGNORECASE,
)


_HOUR_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:gi[oờ][\s_]*(?:ot|t[aă]ng[\s_]*ca|l[aà]m)|ot|t[aă]ng[\s_]*ca)(?:[\s_.]|$)",
    re.IGNORECASE,
)


_MONEY_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:"
    r"gi[aá]|g\.c[uũ]|g\.m[oớ]i|g\.nh[aậ]p|[dđ]g|ti[eề]n|tr[iị][\s_]*gi[aá]|amount|price|ph[ií]"
    r"|n[oợ]|c[oó]|v[oố]n|chi[eế]t[\s_]*kh[aấ]u|gi[aả]m|thu|chi|tr[aả]|c[oò]n[\s_]*l[aạ]i"
    r"|t\.ti[eề]n|st(?:\s*\(|$)|t\.coc|[dđ][aã][\s_]*tr[aả]|tr[aả][\s_]*li[eề]n|ph[aạ]t|[dđ][eề]n|c[oọ]c"
    r"|l[uươ]+ng|luong|ph[uụ][\s_]*c[aấ]p|thu[\s_]*nh[aậ]p|t[aạ]m[\s_]*[uứ]ng|thu[eế][\s_]*tncn|tr[uừ][\s_]*[a-zÀ-ỹ0-9_]+|bh[\s_]*nv"
    r"|h[oọ]c[\s_]*ph[ií]|th[aà]nh[\s_]*ti[eề]n|t[oổ]ng[\s_]*t|t[oổ]ng[\s_]*thu[\s_]*nh[aậ]p"
    r")(?:[\s_.]|$)",
    re.IGNORECASE,
)


_ID_TEXT_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:"
    r"m[aã]|id|sku|barcode|v[aạ]ch|[dđ]i[eệ]n[\s_]*tho[aạ]i|phone|s[dđ]t|di[\s_]*[dđ][oộ]ng|cccd|mst|m[aã][\s_]*s[oố][\s_]*thu[eế]|bi[eể]n[\s_]*s[oố]|s[oố][\s_]*[dđ]i[eệ]n[\s_]*tho[aạ]i"
    r"|k[yý][\s_]*hi[eệ]u[\s_a-z0-9]*|bks|l[oớ]p|t[oò]a"
    r"|s[oố][\s_]*(?:bn|h[oó]a[\s_]*[dđ][oôơ]n|hi[eệ]u|[dđ]t|tk)|s\.h[dđ]|s\.[dđ]\.h[aà]ng"
    r"|m[aã][\s_]*(?:v[aạ]ch[\s_a-z0-9]*|h[oó]a[\s_]*[dđ][oôơ]n|kh[aá]ch[\s_]*h[aà]ng|h[aà]ng[\s_]*h[oó]a|nh[aâ]n[\s_]*vi[eê]n|nv|hs|chi[\s_]*nh[aá]nh|nh[aà][\s_]*cung[\s_]*c[aấ]p|phi[eế]u[\s_a-z0-9]*|ca[\s_]*l[aà]m|khuy[eế]n[\s_]*m[aã]i|giao[\s_]*d[iị]ch[\s_a-z0-9]*|ch[uứ]ng[\s_]*t[uừ]|l[oô]|vd|v[aậ]n[\s_]*[dđ][oơ]n|[dđ]h|[dđ][oồ]|th[eẻ]|sp)"
    r")(?:[\s_.]|$)",
    re.IGNORECASE,
)


_PHONE_COL_RE = re.compile(
    r"(?:^|[\s_.])(?:s[dđ]t|[dđ]i[eệ]n[\s_]*tho[aạ]i|di[\s_]*[dđ][oộ]ng|phone|tel|mobile|s[oố][\s_]*(?:[dđ]t|[dđ]i[eệ]n[\s_]*tho[aạ]i))(?:[\s_.]|$)",
    re.IGNORECASE,
)


def _normalize_phone_cell(v: Any) -> Any:
    """Restore Excel-stripped leading '0' on 9-digit Vietnamese mobile numbers in phone columns."""
    if v is None or isinstance(v, bool):
        return None if v is None else str(v)
    if isinstance(v, float) and v.is_integer():
        s = str(int(v))
    elif isinstance(v, int):
        s = str(v)
    else:
        s = normalize_nfc(str(v)).strip()
        s = re.sub(r"\.0+$", "", s)
    compact = re.sub(r"[\s.\-]+", "", s)
    if re.fullmatch(r"[35789]\d{8}", compact):
        return "0" + compact
    return s


_TR_RE = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*tr\s*(\d*)\s*$", re.IGNORECASE)


_K_RE = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*k(?:\s*[dđ₫])?\s*$", re.IGNORECASE)


_CU_RE = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*c[uủ]\s*$", re.IGNORECASE)


_XI_LIT_RE = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*(?:x[iị]|l[ií]t)\s*$", re.IGNORECASE)


_CANH_CA_RE = re.compile(r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*(?:c[aà]nh|c[aá])\s*$", re.IGNORECASE)


_MUL_EXPR_RE = re.compile(r"^\s*([+-]?[\d.,]+(?:\s*(?:k|tr))?)\s*[x×*]\s*(\d+(?:[.,]\d+)?)\s*$", re.IGNORECASE)


_SCI_NUM_RE = re.compile(r"^\s*[+-]?\d+(?:[.,]\d+)?[eE][+-]?\d+\s*$")


_SPACE_THOUSANDS_RE = re.compile(r"^\s*[+-]?\d{1,3}(?:[\s\u00a0]\d{3})+(?:[.,]\d+)?\s*$")


_QTY_UNIT_RE = re.compile(
    r"^\s*([+-]?\d+(?:[.,]\d+)?)\s*([a-zA-ZÀ-ỹ][a-zA-ZÀ-ỹ²³0-9/]{0,14})\s*$",
    re.UNICODE,
)


_KNOWN_MEAS_UNIT_RE = re.compile(
    r"^(?:h|gi[oờ]|c[aá]i|c[aâ]y|chai|ly|t[aá]ch|h[oộ]p|g[oó]i|lon|th[uù]ng|k[eé]t|b[oó]|c[aà]nh|t[uú]i|bao|v[iỉ]|vi[eê]n|t[aấ]m|cu[oộ]n|kg|g|gr|l|l[ií]t|ml|m|m2|m3|cm|mm|b[iì]nh|l[oố]c|c[aặ]p|b[oộ]|su[aấ]t|t[oô]|q[uủ]a|tr[aá]i|ch[uụ]c|tu[yý]p|l[oọ])$",
    re.IGNORECASE,
)


_COL_REF_RE = re.compile(r"^([A-Z]+)")


_CELL_REF_RC_RE = re.compile(r"^([A-Z]+)(\d+)$")


_COMPOUND_PLUS_RE = re.compile(r"\d+\s*[kK]?\s*\+\s*\d+")


_COMPOUND_TIER_PRICE_RE = re.compile(r"l[eẻ]\s+\d+\s*[kK]?\s*[,/;]\s*(?:th[uù]ng|c[aâ]y|h[oộ]p|l[oố]c)\s+\d+", re.IGNORECASE)


_PREHEADER_KV_KEYS_RE = re.compile(
    r"^(?:l[oớ]p|m[oô]n|h[oọ]c[\s_]*k[yỳ]|kho|chi[\s_]*nh[aá]nh|c[uử]a[\s_]*h[aà]ng|ch[uủ][\s_]*t[aà]i[\s_]*kho[aả]n|t[aà]i[\s_]*kho[aả]n|c[oơ][\s_]*s[oở]|b[oộ][\s_]*ph[aậ]n|nh[aâ]n[\s_]*vi[eê]n)$",
    re.IGNORECASE,
)


_EXCEL_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


_REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


_BUILTIN_DATE_NUMFMTS = set(range(14, 23)) | set(range(45, 48))


@dataclass
class ColumnProfile:
    """Profile metadata for one SQL column in an ingested table."""

    raw_name: str
    sql_name: str
    inferred_type: str  # date | datetime | time | integer | real | boolean | text
    null_count: int
    distinct_count: int
    top_values: List[Tuple[Any, int]] = field(default_factory=list)
    sample_values: List[Any] = field(default_factory=list)


@dataclass
class TableProfile:
    """Profile metadata for one cleaned SQLite table."""

    table_name: str
    raw_name: str
    source_files: List[str]
    row_count: int
    columns: List[ColumnProfile]
    raw_to_sql: Dict[str, str]
    notes: List[str] = field(default_factory=list)


@dataclass
class BusinessWorkspace:
    """Self-contained queryable representation of one DataMate business package."""

    business_id: str
    business_dir: pathlib.Path
    db_path: pathlib.Path
    readme_text: str
    tables: Dict[str, TableProfile]
    source_kind: str  # tabular_files | sqlite_passthrough

    def open_connection(self) -> sqlite3.Connection:
        """Open a read-only SQLite connection to the ingested database."""
        uri = f"file:{self.db_path.resolve()}?mode=ro"
        return sqlite3.connect(uri, uri=True)


def _is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and val != val:  # NaN
        return True
    if isinstance(val, str):
        s = val.strip()
        return s == "" or s.lower() in {"nan", "none", "null", "nat"}
    return False


def to_sql_identifier(name: str, fallback: str = "col") -> str:
    """Convert Vietnamese header/table label into clean lowercase ASCII snake_case."""
    s = normalize_nfc(name).replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower()
    if not s:
        s = fallback
    if s[0].isdigit():
        s = f"{fallback}_{s}"
    return s


def _col_ref_to_idx(ref: str) -> Optional[int]:
    m = _COL_REF_RE.match(ref)
    if not m:
        return None
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _parse_xlsx_styles(zf: zipfile.ZipFile) -> set[int]:
    """Return set of cellXfs style indices formatted as dates/times."""
    date_styles: set[int] = set()
    if "xl/styles.xml" not in zf.namelist():
        return date_styles
    try:
        root = ET.fromstring(zf.read("xl/styles.xml"))
    except ET.ParseError:
        return date_styles

    custom_date_fmts: set[int] = set()
    numfmts = root.find(_EXCEL_NS + "numFmts")
    if numfmts is not None:
        for nf in numfmts.findall(_EXCEL_NS + "numFmt"):
            fmt_id = int(nf.attrib.get("numFmtId", -1))
            code = nf.attrib.get("formatCode", "").lower()
            code_clean = re.sub(r'"[^"]*"', "", code)
            if any(tok in code_clean for tok in ("yy", "dd", "hh", "mm:ss")):
                custom_date_fmts.add(fmt_id)

    all_date_ids = _BUILTIN_DATE_NUMFMTS | custom_date_fmts
    cell_xfs = root.find(_EXCEL_NS + "cellXfs")
    if cell_xfs is not None:
        for idx, xf in enumerate(cell_xfs.findall(_EXCEL_NS + "xf")):
            nfid = int(xf.attrib.get("numFmtId", 0))
            if nfid in all_date_ids:
                date_styles.add(idx)
    return date_styles


def _parse_cell_ref(ref: str) -> Optional[Tuple[int, int]]:
    """Parse an Excel cell reference like 'F12' into 0-based (row_idx, col_idx)."""
    m = _CELL_REF_RC_RE.match(ref.strip().upper())
    if not m:
        return None
    col_idx = 0
    for ch in m.group(1):
        col_idx = col_idx * 26 + (ord(ch) - 64)
    return int(m.group(2)) - 1, col_idx - 1


def _parse_merge_range(range_ref: str) -> Optional[Tuple[int, int, int, int]]:
    """Parse an Excel merge range like 'F1:H1' into 0-based (r1, c1, r2, c2)."""
    parts = range_ref.split(":")
    if len(parts) != 2:
        return None
    p1 = _parse_cell_ref(parts[0])
    p2 = _parse_cell_ref(parts[1])
    if p1 is None or p2 is None:
        return None
    r1, c1 = p1
    r2, c2 = p2
    return (min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2))


def _excel_serial_to_val(num_val: int | float) -> Any:
    """Convert an Excel date-styled serial number in [0, 80000] to ISO time/date string."""
    if 0 <= num_val < 1.0:
        secs = round(float(num_val) * 86400)
        hh, rem = divmod(secs, 3600)
        mm, ss = divmod(rem, 60)
        return f"{int(hh):02d}:{int(mm):02d}:{int(ss):02d}"
    if 20000 <= num_val <= 80000:
        days = int(num_val)
        frac = float(num_val) - days
        d = dt.date(1899, 12, 30) + dt.timedelta(days=days)
        if frac > 1e-6:
            secs = round(frac * 86400)
            t_obj = (dt.datetime.combine(d, dt.time.min) + dt.timedelta(seconds=secs)).time()
            return f"{d.isoformat()} {t_obj.strftime('%H:%M:%S')}"
        return d.isoformat()
    return num_val

