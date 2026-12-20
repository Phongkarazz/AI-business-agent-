"""Alias-invariant Execution Accuracy (EX), FRR/TRR, and regression gate scorer."""

from __future__ import annotations

import math
import statistics
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


def normalize_cell(val: Any) -> Any:
    """Normalize a single cell for alias- and formatting-invariant SQL comparison."""
    if val is None:
        return None
    try:
        if pd.isna(val):
            return None
    except Exception:
        pass
    if isinstance(val, bool):
        return int(val)
    if isinstance(val, (int, float)):
        fval = float(val)
        if not math.isfinite(fval):
            return None
        return round(fval, 4)
    text = str(val).strip()
    try:
        fval = float(text.replace(",", ""))
        if math.isfinite(fval):
            return round(fval, 4)
    except Exception:
        pass
    return text.lower()


def _cells_equal(a: Any, b: Any, rtol: float = 0.015, atol: float = 0.05) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        diff = abs(float(a) - float(b))
        return diff <= max(atol, rtol * max(abs(float(a)), abs(float(b)), 1.0))
    return a == b


def _cell_sort_key(x: Any) -> Tuple[int, Any]:
    if x is None:
        return (2, "")
    if isinstance(x, (int, float)):
        return (0, float(x))
    return (1, str(x))


def _cols_match(
    pred_col: List[Any],
    gold_col: List[Any],
    order_sensitive: bool,
    rtol: float,
    atol: float,
) -> bool:
    if len(pred_col) != len(gold_col):
        return False
    if order_sensitive:
        return all(_cells_equal(p, g, rtol=rtol, atol=atol) for p, g in zip(pred_col, gold_col))
    p_sorted = sorted(pred_col, key=_cell_sort_key)
    g_sorted = sorted(gold_col, key=_cell_sort_key)
    return all(_cells_equal(p, g, rtol=rtol, atol=atol) for p, g in zip(p_sorted, g_sorted))


def _row_sort_key(row: Tuple[Any, ...]) -> Tuple[Any, ...]:
    return tuple((v is None, 0 if isinstance(v, (int, float)) else 1, round(v, 2) if isinstance(v, (int, float)) else str(v)) for v in row)


def compare_result_sets(
    pred_df: Optional[pd.DataFrame],
    gold_df: Optional[pd.DataFrame],
    order_sensitive: bool = False,
    rtol: float = 0.015,
    atol: float = 0.05,
) -> Tuple[bool, str]:
    """Compare predicted vs gold SQL DataFrames independently of column aliases."""
    if gold_df is None or gold_df.empty:
        return (True, "both_empty") if (pred_df is None or pred_df.empty) else (False, "unexpected_rows")
    if pred_df is None or pred_df.empty:
        return False, "empty_or_missing_pred"
    if len(pred_df) != len(gold_df):
        return False, f"row_count_mismatch:{len(pred_df)}!=gold:{len(gold_df)}"

    pred_cols = [[normalize_cell(v) for v in pred_df.iloc[:, j].tolist()] for j in range(pred_df.shape[1])]
    gold_cols = [[normalize_cell(v) for v in gold_df.iloc[:, i].tolist()] for i in range(gold_df.shape[1])]

    if len(pred_cols) < len(gold_cols):
        return False, f"col_count_too_small:{len(pred_cols)}<gold:{len(gold_cols)}"

    # Match each gold column to a distinct predicted column
    matched_idx: List[int] = []
    used = set()
    for gc in gold_cols:
        found = None
        for j, pc in enumerate(pred_cols):
            if j in used:
                continue
            if _cols_match(pc, gc, order_sensitive=order_sensitive, rtol=rtol, atol=atol):
                found = j
                break
        if found is None:
            return False, "value_mismatch"
        used.add(found)
        matched_idx.append(found)

    # Verify full row-tuple integrity on the matched projection
    proj_rows = [tuple(pred_cols[j][r] for j in matched_idx) for r in range(len(gold_df))]
    gold_rows = [tuple(gold_cols[i][r] for i in range(len(gold_cols))) for r in range(len(gold_df))]
    if not order_sensitive:
        proj_rows.sort(key=_row_sort_key)
        gold_rows.sort(key=_row_sort_key)
    for pr, gr in zip(proj_rows, gold_rows):
        if not all(_cells_equal(a, b, rtol=rtol, atol=atol) for a, b in zip(pr, gr)):
            return False, "row_tuple_mismatch"

    return True, ("exact_match" if len(pred_cols) == len(gold_cols) else "projected_match")


def compute_eval_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute EX, SQL exec rate, FRR, TRR, multi-turn EX, per-category stats, and trajectory."""
    answerable = [r for r in results if not r.get("expect_unanswerable")]
    unanswerable = [r for r in results if r.get("expect_unanswerable")]
    n_ans = len(answerable)
    n_unans = len(unanswerable)

    ex_hits = sum(1 for r in answerable if r.get("ex_match"))
    sql_hits = sum(1 for r in answerable if r.get("sql_ok"))
    false_refusals = sum(1 for r in answerable if r.get("refused"))
    true_refusals = sum(1 for r in unanswerable if r.get("refused"))

    mt_cases = [r for r in answerable if r.get("category") == "multi_turn_carryover"]
    mt_hits = sum(1 for r in mt_cases if r.get("ex_match"))

    cats: Dict[str, Dict[str, Any]] = {}
    for cat in sorted({str(r.get("category") or "unknown") for r in results}):
        sub = [r for r in results if str(r.get("category") or "unknown") == cat]
        sub_ans = [r for r in sub if not r.get("expect_unanswerable")]
        sub_unans = [r for r in sub if r.get("expect_unanswerable")]
        cats[cat] = {
            "count": len(sub),
            "ex_rate": round(sum(1 for r in sub_ans if r.get("ex_match")) / len(sub_ans), 4) if sub_ans else None,
            "sql_exec_rate": round(sum(1 for r in sub_ans if r.get("sql_ok")) / len(sub_ans), 4) if sub_ans else None,
            "frr": round(sum(1 for r in sub_ans if r.get("refused")) / len(sub_ans), 4) if sub_ans else None,
            "trr": round(sum(1 for r in sub_unans if r.get("refused")) / len(sub_unans), 4) if sub_unans else None,
        }

    tool_counts = [int(r.get("tool_calls") or 0) for r in results]
    data_ms = [float(r["data_ready_ms"]) for r in answerable if r.get("data_ready_ms") is not None]
    tok_ms = [float(r["first_token_ms"]) for r in answerable if r.get("first_token_ms") is not None]
    tot_ms = [float(r["total_ms"]) for r in results if r.get("total_ms") is not None]

    return {
        "total": len(results),
        "answerable_count": n_ans,
        "unanswerable_count": n_unans,
        "ex_rate": round(ex_hits / n_ans, 4) if n_ans else 0.0,
        "sql_exec_rate": round(sql_hits / n_ans, 4) if n_ans else 0.0,
        "frr": round(false_refusals / n_ans, 4) if n_ans else 0.0,
        "trr": round(true_refusals / n_unans, 4) if n_unans else 1.0,
        "multiturn_ex_rate": round(mt_hits / len(mt_cases), 4) if mt_cases else None,
        "category_breakdown": cats,
        "trajectory": {
            "avg_tool_calls": round(sum(tool_counts) / len(tool_counts), 2) if tool_counts else 0.0,
            "max_tool_calls": max(tool_counts) if tool_counts else 0,
            "step_cap_hits": sum(1 for r in results if int(r.get("step_count") or 0) >= 5),
            "median_data_ms": round(statistics.median(data_ms), 1) if data_ms else None,
            "median_token_ms": round(statistics.median(tok_ms), 1) if tok_ms else None,
            "median_total_ms": round(statistics.median(tot_ms), 1) if tot_ms else None,
        },
    }


def evaluate_regression_gate(
    candidate: Dict[str, Any],
    baseline: Dict[str, Any],
    max_ex_drop: float = 0.0,
    max_frr_increase: float = 0.02,
    min_trr: float = 0.90,
) -> Dict[str, Any]:
    """Compare candidate metrics against baseline and fail on EX regression or over-refusal."""
    ex_delta = round(float(candidate.get("ex_rate", 0.0)) - float(baseline.get("ex_rate", 0.0)), 4)
    frr_delta = round(float(candidate.get("frr", 0.0)) - float(baseline.get("frr", 0.0)), 4)
    trr_delta = round(float(candidate.get("trr", 0.0)) - float(baseline.get("trr", 0.0)), 4)
    reasons: List[str] = []

    if ex_delta < -abs(max_ex_drop):
        reasons.append(f"EX dropped {ex_delta:+.1%} (limit {-abs(max_ex_drop):+.1%})")
    if frr_delta > max_frr_increase:
        reasons.append(f"FRR increased {frr_delta:+.1%} (limit +{max_frr_increase:.1%})")
    if float(candidate.get("trr", 0.0)) < min_trr:
        reasons.append(f"TRR {float(candidate.get('trr', 0.0)):.1%} < minimum {min_trr:.1%}")

    return {
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "deltas": {"ex_delta": ex_delta, "frr_delta": frr_delta, "trr_delta": trr_delta},
    }


__all__ = [
    "normalize_cell",
    "compare_result_sets",
    "compute_eval_metrics",
    "evaluate_regression_gate",
]
