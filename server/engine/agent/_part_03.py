from __future__ import annotations
from server.engine.agent._imports import *  # noqa: F401,F403

_RETRACTION_TAIL_TEMPORAL_RE = re.compile(
    r"(?:\bt\s*\d{1,2}\s*[/.-]\s*\d{4}|th[aá]ng\s*\d{1,2}(?:\s*(?:[/.-]|\s*năm\s*)\d{4})?|"
    r"\d{1,2}/\d{1,2}(?:/\d{4})?|qu[yý]\s*[1-4](?:\s*(?:[/.-]|\s*năm\s*)\d{4})?|"
    r"h[oô]m\s+(?:nay|qua)|tu[aầ]n\s+(?:n[aà]y|tr[uư][oớ]c|r[oồ]i))",
    re.IGNORECASE,
)


def resolve_conversational_retraction(question: str) -> Tuple[str, Optional[str]]:
    """
    Detect inline conversational self-corrections (e.g. '... trong t5/2024 z\\nà nhầm, t6/2024 nha')
    and rewrite the effective query so earlier retracted time/filter tokens are discarded cleanly.
    """
    q_nfc = normalize_nfc(question or "").strip()
    if not q_nfc:
        return q_nfc, None
    m = _RETRACTION_MARKER_RE.search(q_nfc)
    if not m:
        return q_nfc, None
    head = q_nfc[: m.start()].strip()
    tail = m.group(1).strip()
    if not tail:
        return q_nfc, None
    if _RETRACTION_TAIL_TEMPORAL_RE.search(tail):
        cleaned_head = _RETRACTION_TAIL_TEMPORAL_RE.sub(" ", head)
        cleaned_head = re.sub(r"\b(?:trong|của|từ|ngày)\s*(?:z|à|nhỉ|nha|vậy)?\s*$", "", cleaned_head, flags=re.IGNORECASE).strip()
        resolved = re.sub(r"\s+", " ", f"{cleaned_head} {tail}").strip()
        note = f"Người dùng tự đính chính -> CHỈ dùng mốc mới `{tail}`, BỎ hoàn toàn mốc bị nhầm ở vế trước!"
        return resolved, note
    return q_nfc, None


def extract_temporal_context(
    question: str,
    as_of_date: str,
    cal: Optional[SolarLunarCalendar],
) -> Tuple[List[Tuple[str, str, str]], str, Optional[Tuple[str, str]], Optional[str]]:
    """Resolve Vietnamese time expressions (incl. teencode/Telex) into explicit SQL-ready ISO bounds."""
    resolver = TemporalResolver(as_of_date=as_of_date, cal=cal)
    qn = normalize_vn_question(question)
    windows: List[Tuple[str, str, str]] = []
    bounded_period: Optional[Tuple[str, str]] = None
    prior_needed_start: Optional[str] = None

    as_of = resolver.today

    # Explicit dd/mm/yyyy .. dd/mm/yyyy
    explicit_dates = re.findall(r"\b(\d{1,2}/\d{1,2}/\d{4})\b", qn)
    if len(explicit_dates) >= 2:
        d1, _ = parse_date_value(explicit_dates[0])
        d2, _ = parse_date_value(explicit_dates[1])
        if d1 and d2:
            windows.append((f"từ {explicit_dates[0]} đến {explicit_dates[1]}", min(d1, d2), max(d1, d2)))
            if "het han" not in qn and "han dung" not in qn:
                bounded_period = (min(d1, d2), max(d1, d2))
    elif len(explicit_dates) == 1:
        d1, _ = parse_date_value(explicit_dates[0])
        if d1:
            if re.search(r"(?:den het ngay|tinh den|cuoi ngay)", qn):
                windows.append((f"tính đến hết {explicit_dates[0]}", "0001-01-01", d1))
            elif re.search(r"\b(\d+)\s*ngay\s*ke\s*tu\b", qn):
                n_days = int(re.search(r"\b(\d+)\s*ngay\s*ke\s*tu\b", qn).group(1))
                d_obj = dt.date.fromisoformat(d1)
                fwd_s = d1
                fwd_e = (d_obj + dt.timedelta(days=n_days - 1)).isoformat()
                prv_s = (d_obj - dt.timedelta(days=n_days)).isoformat()
                prv_e = (d_obj - dt.timedelta(days=1)).isoformat()
                windows.append((f"{n_days} ngày kể từ {d1}", fwd_s, fwd_e))
                windows.append((f"{n_days} ngày ngay trước {d1}", prv_s, prv_e))
                bounded_period = (fwd_s, fwd_e)
                prior_needed_start = prv_s
            else:
                windows.append((f"ngày {explicit_dates[0]}", d1, d1))
                bounded_period = (d1, d1)
    else:
        # Yearless day: "ngày 15/3" (not preceded by thang/quy and without /YYYY)
        m_dm = re.search(r"\bngay\s+(\d{1,2})/(\d{1,2})\b(?!/\d)", qn)
        if m_dm:
            d_i, m_i = int(m_dm.group(1)), int(m_dm.group(2))
            if 1 <= m_i <= 12 and 1 <= d_i <= 31:
                try:
                    cand = dt.date(as_of.year, m_i, d_i)
                    if cand > as_of:
                        cand = dt.date(as_of.year - 1, m_i, d_i)
                    iso = cand.isoformat()
                    windows.append((f"ngày {d_i}/{m_i} (ngầm định)", iso, iso))
                    bounded_period = (iso, iso)
                except ValueError:
                    pass

    # Explicit months tháng M/YYYY, tháng M năm YYYY, or shorthand tM/YYYY (e.g. t6/2024)
    explicit_months = re.findall(r"(?:\bthang\s*|\bt\s*)(\d{1,2})\s*(?:[/.-]|\s*nam\s*)(\d{4})\b", qn)
    if explicit_months:
        parsed_ms = []
        for m_s, y_s in explicit_months:
            m_i, y_i = int(m_s), int(y_s)
            if 1 <= m_i <= 12:
                s, e = resolver.resolve_month(m_i, y_i)
                windows.append((f"tháng {m_i}/{y_i}", s, e))
                parsed_ms.append((s, e, m_i, y_i))
        if parsed_ms:
            bounded_period = (min(p[0] for p in parsed_ms), max(p[1] for p in parsed_ms))
            if re.search(r"(?:thang lien truoc|thang truoc|ky truoc|th truoc)", qn) and len(parsed_ms) == 1:
                _, _, m_i, y_i = parsed_ms[0]
                pm, py = (12, y_i - 1) if m_i == 1 else (m_i - 1, y_i)
                ps, pe = resolver.resolve_month(pm, py)
                windows.append((f"tháng liền trước ({pm}/{py})", ps, pe))
                prior_needed_start = pe
    else:
        # Month without year (e.g. "tháng 5")
        bare_m = re.findall(r"\bthang\s*(\d{1,2})\b", qn)
        for m_s in bare_m:
            m_i = int(m_s)
            if 1 <= m_i <= 12:
                s, e = resolver.resolve_month(m_i, None)
                windows.append((f"tháng {m_i} (ngầm định)", s, e))
                bounded_period = (s, e) if not bounded_period else (min(bounded_period[0], s), max(bounded_period[1], e))

    # Quarters (with optional year)
    explicit_qs = re.findall(r"quy\s*([1-4])\s*(?:/|\s*nam\s*)(\d{4})", qn)
    if explicit_qs:
        for q_s, y_s in explicit_qs:
            s, e = resolver.resolve_quarter(int(q_s), int(y_s))
            windows.append((f"quý {q_s}/{y_s}", s, e))
            bounded_period = (s, e) if not bounded_period else (min(bounded_period[0], s), max(bounded_period[1], e))
    else:
        bare_qs = re.findall(r"\bquy\s*([1-4])\b", qn)
        for q_s in bare_qs:
            s, e = resolver.resolve_quarter(int(q_s), None)
            windows.append((f"quý {q_s} (ngầm định)", s, e))
            bounded_period = (s, e) if not bounded_period else (min(bounded_period[0], s), max(bounded_period[1], e))

    # Relative keywords (now normalized from hnay/hqua/bua qua/bua nay too!)
    if re.search(r"\bhom nay\b", qn) and not re.search(r"(?:den het|cuoi ngay|het hom nay|tu dau)", qn):
        d = as_of.isoformat()
        windows.append(("hôm nay", d, d))
        bounded_period = bounded_period or (d, d)
    if re.search(r"\bhom qua\b", qn):
        d = (as_of - dt.timedelta(days=1)).isoformat()
        windows.append(("hôm qua", d, d))
        bounded_period = bounded_period or (d, d)
    if "tuan nay" in qn:
        ctx = resolver.build_context()
        s, e = ctx["this_week"]
        windows.append(("tuần này", s, e))
        bounded_period = bounded_period or (s, e)
    if re.search(r"\btuan (?:truoc|roi)\b", qn):
        ctx = resolver.build_context()
        s, e = ctx["last_week"]
        windows.append(("tuần trước", s, e))
        bounded_period = bounded_period or (s, e)
    if "thang nay" in qn and not re.search(r"(?:den het|cuoi ngay|tinh den)", qn):
        ctx = resolver.build_context()
        s, e = ctx["this_month"]
        windows.append(("tháng này (MTD)", s, e))
        bounded_period = bounded_period or (s, e)
        if re.search(r"(?:cung ky thang|thang truoc|th truoc)", qn):
            ps, pe = ctx["last_month_same_days"]
            windows.append(("cùng kỳ tháng trước (MTD)", ps, pe))
            prior_needed_start = pe
    m_nd = re.search(r"\b(\d+)\s*ngay\s*(?:gan nhat|qua|vua qua)\b", qn)
    if m_nd:
        s, e = resolver.last_n_days(int(m_nd.group(1)))
        windows.append((f"{m_nd.group(1)} ngày gần nhất", s, e))
        bounded_period = bounded_period or (s, e)
    m_exp = re.search(r"\b(?:het han|sap het han).*?(\d+)\s*ngay\s*toi\b", qn)
    if m_exp:
        s = as_of.isoformat()
        e = (as_of + dt.timedelta(days=int(m_exp.group(1)))).isoformat()
        windows.append((f"hết hạn trong {m_exp.group(1)} ngày tới", s, e))
    if re.search(r"\btu dau nam\b", qn):
        s, e = f"{as_of.year:04d}-01-01", as_of.isoformat()
        windows.append(("từ đầu năm tới nay", s, e))
        bounded_period = bounded_period or (s, e)
    if re.search(r"\btet\b", qn):
        m_ty = re.search(r"tet\s*(?:nam\s*)?(20\d{2})", qn)
        ty = int(m_ty.group(1)) if m_ty else None
        tet_w = resolver.latest_tet_window(ty)
        if tet_w:
            ly_label = tet_w.get("lunar_year") or (ty if ty is not None else "")
            windows.append((f"Tết {ly_label}".strip(), tet_w["tet_start"], tet_w["tet_end"]))
            bounded_period = bounded_period or (tet_w["tet_start"], tet_w["tet_end"])
            if "truoc tet" in qn:
                windows.append((f"trước Tết {ly_label}".strip(), tet_w["pre_tet_start"], tet_w["pre_tet_end"]))
                prior_needed_start = tet_w["pre_tet_end"]

    if "het thang" in qn or "den het hom nay" in qn or "cuoi ngay hom nay" in qn or "tinh den" in qn:
        windows.append(("mốc cutoff", "0001-01-01", as_of.isoformat()))

    summary_lines = [f"- `as_of_date` (Hôm nay) = `{as_of.isoformat()}`"]
    for label, s, e in windows:
        if s == "0001-01-01":
            summary_lines.append(f"- {label}: LŨY KẾ TỪ ĐẦU ĐẾN HẾT `{e}` (dùng `<cột_ngày> <= '{e}'`)")
        elif s == e:
            summary_lines.append(f"- {label}: ĐÚNG NGÀY `{s}` (BẮT BUỘC dùng `<cột_ngày> = '{s}'`, KHÔNG dùng `<=`)")
        else:
            summary_lines.append(f"- {label}: TỪ `{s}` ĐẾN `{e}` (dùng `<cột_ngày> BETWEEN '{s}' AND '{e}'`)")
    return windows, "\n".join(summary_lines), bounded_period, prior_needed_start

