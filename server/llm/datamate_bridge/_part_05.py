from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _sp_build_datamate_suggested_questions_s2(*, _add=None, _rotate_list=None, candidates=None, cur_dim=None, is_en=None, knowledge=None, max_suggestions=None, prior_queries=None, prof=None, rot_offset=None, **_extra):
    if not prof["has_revenue"]:
        for g_item in _rotate_list(list(prof.get("multi_table_generics") or []), rot_offset):
            gt_tag = f"table_{g_item['table']}"
            gt_disp = g_item["table_disp"]
            gx_disp = g_item["text_disp"]
            gn_disp = g_item["num_disp"]
            _gn_tot = gn_disp if str(gn_disp).lower().startswith("tổng ") else f"tổng {gn_disp}"
            _add(
                gt_tag,
                f"Top 5 {gx_disp} theo {_gn_tot} trong {gt_disp}?",
                f"Top 5 {gx_disp} by total {gn_disp} in {gt_disp}?",
            )
            _add(
                gt_tag,
                f"{str(gx_disp).capitalize()} nào có {_gn_tot} cao nhất và thấp nhất trong {gt_disp}?",
                f"Highest and lowest {gx_disp} by total {gn_disp} in {gt_disp}?",
            )

    t_fb_disp = prof.get("fallback_table_disp") or prof["fallback_table"]
    fb_txt_disp = prof.get("fb_text_disp") or prof["fb_text_col"]
    fb_num_disp = prof.get("fb_num_disp") or prof["fb_num_col"]
    if prof["fb_text_col"] and prof["fb_num_col"]:
        _add(
            "generic",
            f"Top 5 {fb_txt_disp} theo tổng {fb_num_disp} trong {t_fb_disp}?",
            f"Top 5 {fb_txt_disp} by total {fb_num_disp} in {t_fb_disp}?",
        )
        _add(
            "generic",
            f"{str(fb_txt_disp).capitalize()} nào có {fb_num_disp} cao nhất và thấp nhất?",
            f"Highest and lowest {fb_txt_disp} by {fb_num_disp}?",
        )
    elif prof["fb_text_col"]:
        _add(
            "generic",
            f"Thống kê số lượng bản ghi theo từng {fb_txt_disp} trong {t_fb_disp}?",
            f"Record count by {fb_txt_disp} in {t_fb_disp}?",
        )
    _add(
        "generic",
        f"Thống kê tổng quan các chỉ số chính của {t_fb_disp}",
        f"Show summary metrics of {t_fb_disp}",
    )

    # --- 3. Strict DB-groundedness, history anti-repetition & cross-dimension diversity ---
    as_of = resolve_interactive_as_of_date(knowledge)
    buckets: Dict[str, List[str]] = {}
    bucket_order: List[str] = []
    seen_norm: Set[str] = set()
    accepted_texts: List[str] = []

    for dim_tag, cand in candidates:
        q_clean = re.sub(r"\s+", " ", str(cand or "")).strip()
        if not q_clean:
            continue
        q_n = norm_vn(q_clean)
        if q_n in seen_norm:
            continue
        if any(_is_near_duplicate_query(q_clean, pq) for pq in prior_queries):
            continue
        if any(_is_near_duplicate_query(q_clean, aq) for aq in accepted_texts):
            continue
        if check_out_of_scope_or_irrelevant(q_clean, knowledge) is not None:
            continue
        if check_preflight_unanswerable(q_clean, as_of, knowledge, classify_expected_type(q_clean)) is not None:
            continue
        seen_norm.add(q_n)
        accepted_texts.append(q_clean)
        if dim_tag not in buckets:
            buckets[dim_tag] = []
            bucket_order.append(dim_tag)
        buckets[dim_tag].append(q_clean)

    # Rotate dimension order by turn index (keeping current-query dimension deprioritized unless needed),
    # then pick round-robin across distinct dimensions so consecutive turns stay diverse and fresh.
    non_generic = [d for d in bucket_order if d != "generic"]
    other_dims = [d for d in non_generic if d != cur_dim]
    if len(other_dims) > 1:
        other_dims = _rotate_list(other_dims, rot_offset // 2)
    ordered_dims = other_dims + ([cur_dim] if cur_dim in buckets else []) + (["generic"] if "generic" in buckets else [])

    validated: List[str] = []
    while len(validated) < max_suggestions:
        progressed = False
        for d in ordered_dims:
            q_list = buckets.get(d)
            if q_list:
                validated.append(q_list.pop(0))
                progressed = True
                if len(validated) >= max_suggestions:
                    break
        if not progressed:
            break

    if not validated:
        fb = (
            f"Show summary metrics of table `{t_fb}`"
            if is_en
            else f"Thống kê tổng quan các chỉ số chính của bảng {t_fb}"
        )
        validated.append(fb)
    return validated


def _enrich_extreme_comparison_df(
    df: pd.DataFrame,
    analysis: QuestionAnalysis,
    user_query: str = "",
) -> pd.DataFrame:
    """Normalize extreme-comparison result DataFrames to always show top/bottom rows, group label, and diff."""
    ext_cmp = getattr(analysis, "extreme_comparison", None)
    if ext_cmp is None or df is None or len(df) < 2:
        return df

    top_n, bottom_n, wants_diff = ext_cmp
    work = df.copy()
    cols = list(work.columns)

    rank_rx = re.compile(r"(?:nhom_?xep_?hang|nhóm\s*xếp\s*hạng|rank_?group|rankgroup)", re.IGNORECASE)
    diff_rx = re.compile(r"(?:chenh_?lech|chênh\s*lệch|spread|gap|diff|difference)", re.IGNORECASE)
    id_rx = re.compile(r"^(?:ma_|id$|rn_|row_?num)|_id$", re.IGNORECASE)

    existing_rank_col = next((c for c in cols if rank_rx.search(str(c))), None)
    existing_diff_col = next((c for c in cols if diff_rx.search(str(c))), None)

    ent_col = next(
        (
            c for c in cols
            if c != existing_rank_col
            and not pd.api.types.is_numeric_dtype(work[c])
            and not id_rx.search(str(c))
        ),
        None,
    )
    if ent_col is None:
        ent_col = next((c for c in cols if c != existing_rank_col), cols[0])

    num_candidates = [
        c for c in cols
        if c not in (ent_col, existing_rank_col, existing_diff_col)
        and c.lower() not in ("rn_high", "rn_low", "rn")
        and not id_rx.search(str(c))
        and pd.to_numeric(work[c], errors="coerce").notna().any()
    ]
    if not num_candidates:
        return df

    metric_col = next(
        (
            c for c in num_candidates
            if re.search(r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien|revenue|sales|amount|cong_?no|so_?luong|sl|qty|boxes|tong_)", str(c), re.IGNORECASE)
        ),
        num_candidates[0],
    )

    work["_sort_metric"] = pd.to_numeric(work[metric_col], errors="coerce")
    valid_work = work.dropna(subset=["_sort_metric"]).copy()
    if len(valid_work) < 2:
        return df

    valid_work = valid_work.sort_values("_sort_metric", ascending=False, kind="mergesort").reset_index(drop=True)
    max_val = float(valid_work["_sort_metric"].iloc[0])
    min_val = float(valid_work["_sort_metric"].iloc[-1])
    gap_val = max_val - min_val

    if len(valid_work) > top_n + bottom_n:
        top_idxs = list(range(0, min(top_n, len(valid_work))))
        bot_idxs = list(range(max(0, len(valid_work) - bottom_n), len(valid_work)))
        keep_idxs = sorted(set(top_idxs + bot_idxs))
        valid_work = valid_work.iloc[keep_idxs].reset_index(drop=True)

    valid_work = valid_work.drop(columns=["_sort_metric"])

    high_lbl = "Cao nhất" if top_n == 1 else f"Top {top_n} Cao nhất"
    low_lbl = "Thấp nhất" if bottom_n == 1 else f"Top {bottom_n} Thấp nhất"
    rank_col = existing_rank_col or "nhom_xep_hang"
    if not existing_rank_col:
        valid_work[rank_col] = [high_lbl if idx < top_n else low_lbl for idx in range(len(valid_work))]

    diff_col = existing_diff_col
    if wants_diff and not diff_col:
        diff_col = "chenh_lech_cao_thap"
        m_num = pd.to_numeric(valid_work[metric_col], errors="coerce").dropna()
        all_int = (not m_num.empty) and bool((m_num == m_num.round(0)).all())
        is_money_hint = bool(analysis.money_like) or bool(
            re.search(r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien|revenue|sales|amount|cong_?no|luong|salary)", str(metric_col), re.IGNORECASE)
        )
        valid_work[diff_col] = (
            int(round(gap_val)) if (is_money_hint or all_int or abs(gap_val - round(gap_val)) < 1e-6) else round(gap_val, 2)
        )

    ordered_cols = [ent_col, rank_col, metric_col]
    for c in valid_work.columns:
        if c not in ordered_cols and c != diff_col:
            ordered_cols.append(c)
    if diff_col and diff_col in valid_work.columns:
        ordered_cols.append(diff_col)
    return valid_work[ordered_cols]

