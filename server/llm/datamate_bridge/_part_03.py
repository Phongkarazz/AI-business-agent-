from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _extract_df_focus_entities(df: Optional[pd.DataFrame], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Extract top/bottom/all entities returned in the current result table and classify dimension."""
    if df is None or df.empty:
        return {"top_entity": None, "bottom_entity": None, "entity_kind": None, "df_entities": []}

    def _clean_ent(val: Any) -> Optional[str]:
        if val is None or pd.isna(val):
            return None
        s = str(val).strip()
        if not s or len(s) < 2 or len(s) > 45:
            return None
        s_low = s.lower()
        if s_low in {"(chưa xác định)", "(unassigned)", "n/a", "none", "null", "nan", "unknown"}:
            return None
        if re.fullmatch(r"[\d\.,\s\-+%$đVNĐ]+", s):
            return None
        if re.match(r"^\d{4}[-/]\d{2}(?:[-/]\d{2})?$", s):
            return None
        return s

    # Pick primary numeric metric column (to rank rows cleanly if df isn't already sorted)
    num_cols = [
        c for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c])
        and not re.search(r"(?:^|_)(?:id|ma_|stt|rank|nam|year)(?:$|_)", str(c).lower())
    ]
    metric_col = num_cols[0] if num_cols else None

    ranked_df = df
    if metric_col and len(df) >= 2:
        try:
            ranked_df = df.assign(_m_sort=pd.to_numeric(df[metric_col], errors="coerce")).dropna(subset=["_m_sort"])
            if not ranked_df.empty:
                ranked_df = ranked_df.sort_values("_m_sort", ascending=False)
            else:
                ranked_df = df
        except Exception:
            ranked_df = df

    # Score candidate label columns by schema role
    best_col = None
    best_kind = None
    best_score = -1
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        c_low = str(col).lower()
        if re.search(r"(?:^|_)(?:ngay|date|trang_?thai|status|don_?vi|ma_?hd|ma_?don|ma_?phieu)(?:$|_)", c_low):
            continue
        sample_valid = [_clean_ent(v) for v in ranked_df[col].head(5).tolist()]
        if not any(sample_valid):
            continue

        kind = "generic"
        score = 10
        if re.search(r"(?:ten_?thuoc|ten_?mon|vat_?lieu|ten_?san_?pham|san_?pham|product|hang_?hoa|ten_?hang)", c_low):
            kind, score = "item", 60
        elif re.search(r"(?:nha_?cung_?cap|ncc|supplier)", c_low):
            kind, score = "supplier", 55
        elif re.search(r"(?:ten_?khach|khach_?hang|customer|ben_?mua|doi_?tac)", c_low):
            kind, score = "customer", 55
        elif re.search(r"(?:kenh_?ban|kenh|channel|ban_?qua|noi_?ban)", c_low):
            kind, score = "channel", 52
        elif re.search(r"(?:nhom_?mon|nhom_?thuoc|nhom_?hang|danh_?muc|category)", c_low):
            kind, score = "category", 50
        elif re.search(r"(?:ten|name)", c_low):
            kind, score = "item" if profile.get("item_col") else "generic", 35

        if score > best_score:
            best_score = score
            best_col = col
            best_kind = kind

    if not best_col:
        return {"top_entity": None, "bottom_entity": None, "entity_kind": None, "df_entities": []}

    top_ent = None
    bot_ent = None
    df_entities: List[str] = []
    seen_ent: Set[str] = set()
    for val in ranked_df[best_col].tolist():
        c = _clean_ent(val)
        if c:
            if top_ent is None:
                top_ent = c
            cl = c.lower()
            if cl not in seen_ent:
                seen_ent.add(cl)
                df_entities.append(c)
    if len(ranked_df) >= 2:
        for val in reversed(ranked_df[best_col].tolist()):
            c = _clean_ent(val)
            if c and c != top_ent:
                bot_ent = c
                break

    return {"top_entity": top_ent, "bottom_entity": bot_ent, "entity_kind": best_kind, "df_entities": df_entities}


def _is_near_duplicate_query(cand: str, ref: str) -> bool:
    """Detect whether a suggested follow-up is identical or practically redundant with a prior query,
    while allowing distinct entities (e.g., Sanofi VN vs Traphaco), numbers (Top 3 vs Top 5), or polarities (cao vs thap).
    """
    if not cand or not ref:
        return False
    c_n = norm_vn(cand)
    r_n = norm_vn(ref)
    if not c_n or not r_n:
        return False
    if c_n == r_n:
        return True

    # Different numeric thresholds/counts/dates are genuinely distinct questions
    c_nums = re.findall(r"\d+", c_n)
    r_nums = re.findall(r"\d+", r_n)
    if c_nums and r_nums and c_nums != r_nums:
        return False

    stop = {
        "la", "bao", "nhieu", "trong", "cua", "va", "theo", "tung", "co", "nhung", "cac",
        "nao", "gi", "hay", "cho", "toi", "biet", "xem", "nhu", "the", "nhe", "a",
        "what", "is", "are", "by", "in", "of", "for", "the", "how", "many", "much", "which",
    }
    wrapper_tokens = {
        "so", "sanh", "thong", "ke", "liet", "danh", "sach", "ty", "le", "ti", "trong",
        "dong", "gop", "phan", "tram", "xu", "huong", "chi", "tiet", "tong", "hop", "cac",
        "loai", "ban", "ra", "compare", "trend", "share", "list", "total", "average",
    }
    c_toks = {t for t in c_n.split() if len(t) >= 2 and t not in stop}
    r_toks = {t for t in r_n.split() if len(t) >= 2 and t not in stop}
    if not c_toks or not r_toks:
        return False

    c_only_sig = {t for t in (c_toks - r_toks) if t not in wrapper_tokens}
    r_only_sig = {t for t in (r_toks - c_toks) if t not in wrapper_tokens}
    # If BOTH sides carry distinct non-wrapper terms (e.g. Sanofi vs Traphaco, cao vs thap), they ask different things
    if c_only_sig and r_only_sig:
        return False

    if (len(c_n) >= 10 and (c_n in r_n or r_n in c_n)) and not (c_only_sig and r_only_sig):
        return True

    overlap = len(c_toks & r_toks) / max(1, len(c_toks | r_toks))
    containment = len(c_toks & r_toks) / max(1, min(len(c_toks), len(r_toks)))
    return overlap > 0.72 or containment >= 0.88

