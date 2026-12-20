from __future__ import annotations
from server.engine.schema_context._imports import *  # noqa: F401,F403

def _norm_unit_code_variant(text: str) -> str:
    s = re.sub(r"\b(?:phong|p)[.\s_-]*0*(\d+)\b", r"phong \1", text)
    s = re.sub(r"\b(lop|tang|lau|ban|t)[.\s_-]*0*(\d+)\b", r"\1 \2", s)
    return s


def ground_query_entities(
    query: str,
    knowledge: WorkspaceKnowledge,
    max_matches: int = 12,
) -> List[Tuple[str, str, str]]:
    """
    Match Vietnamese product, ingredient, category, customer, or channel mentions in the query
    against actual database string values (accent-insensitive & punctuation-tolerant).
    Returns list of (table, column, exact_db_value).
    """
    q_norm = norm_vn(query)
    if not q_norm:
        return []
    q_unit = _norm_unit_code_variant(q_norm)
    q_nfc_low = normalize_nfc(query).lower()
    q_single_nfc, q_single_norm = strip_structural_query_compounds(q_nfc_low, q_norm)
    q_fuzzy_text = re.sub(
        r"\b(?:bao nhieu|cao nhat|thap nhat|nhieu nhat|lon nhat|it nhat)\b",
        " ",
        q_single_norm,
    )
    q_tokens = {
        tok for tok in re.findall(r"[a-z0-9]+", q_fuzzy_text) if tok not in _FUZZY_NOISE_TOKENS
    }
    scored: List[Tuple[float, str, str, str]] = []

    for ent in knowledge.entity_entries:
        is_single_tok = len(ent.tokens) == 1
        target_norm = q_single_norm if is_single_tok else q_norm
        # Word-boundary normalized phrase check (prevents substring hallucinations like 'qua' inside 'hom qua' or 'Sách' inside 'Danh sách')
        if len(ent.norm_value) >= 3 and re.search(
            rf"(?<![a-z0-9]){re.escape(ent.norm_value)}(?![a-z0-9])",
            target_norm,
        ):
            if is_single_tok:
                tok = ent.tokens[0]
                if tok in _ENTITY_STOPWORDS:
                    continue
                # For short 1-word values (<=4 chars, e.g. 'quả', 'sách', 'kg', 'ly'), require exact accented word match outside compounds
                if len(ent.norm_value) <= 4:
                    raw_low = normalize_nfc(ent.raw_value).lower()
                    if not re.search(rf"(?<!\w){re.escape(raw_low)}(?!\w)", q_single_nfc):
                        continue
            score = 100.0 + len(ent.norm_value)
            scored.append((score, ent.table, ent.column, ent.raw_value))
            continue

        # Zero-padded unit/room code variant matching (e.g. 'phòng 9' <-> 'P.09 (lầu 2)')
        ent_unit = _norm_unit_code_variant(ent.norm_value)
        if ent_unit != ent.norm_value:
            m_u = re.search(r"\b(?:phong|lop|tang|lau|ban)\s+\d+\b", ent_unit)
            if m_u and re.search(rf"(?<![a-z0-9]){re.escape(m_u.group(0))}(?![a-z0-9])", q_unit):
                scored.append((90.0 + len(m_u.group(0)), ent.table, ent.column, ent.raw_value))
                continue

        # Token overlap for slightly abbreviated/reordered mentions (need >=2 tokens overlap and >=60% coverage)
        ent_toks = set(ent.tokens)
        overlap = ent_toks & q_tokens
        if not overlap:
            continue
        if len(ent_toks) >= 2:
            cov_ent = len(overlap) / len(ent_toks)
            if len(overlap) >= 2 and cov_ent >= 0.6:
                score = 40.0 * cov_ent + len(overlap) * 4.0 + (2.0 if _ENTITY_COL_RE.search(ent.column) else 0.0)
                scored.append((score, ent.table, ent.column, ent.raw_value))

    scored.sort(key=lambda x: (-x[0], len(x[3]), x[3]))
    results: List[Tuple[str, str, str]] = []
    seen_vals: Set[Tuple[str, str, str]] = set()
    for _, tbl, col, val in scored:
        key = (tbl, col, val)
        if key in seen_vals:
            continue
        seen_vals.add(key)
        results.append(key)
        if len(results) >= max_matches:
            break
    return results

