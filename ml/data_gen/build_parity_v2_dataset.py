#!/usr/bin/env python3
"""Build Veraxus Parity v2 SFT + Hard-Negative DPO datasets using exact runtime prompts."""

from __future__ import annotations

import gzip
import json
import pathlib
import random
import re
import sys
from typing import Any, Dict, List, Set, Tuple

import pandas as pd

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ml.data_gen.parity_v2_templates import (
    build_chocolate_candidates,
    build_sme_workspace_candidates,
    build_unanswerable_candidates,
    build_yen_sao_candidates,
    expand_with_paraphrases,
    generate_hard_negative_dpo_pairs,
)
from server.database.business_upload import build_datamate_workspace_engine
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.llm.prompts import build_sql_prompt_parts

GOLDEN_PATH = _REPO_ROOT / "ml" / "eval" / "golden_holdout_v1.jsonl"
OUT_DIR = _REPO_ROOT / "ml" / "training" / "datasets_v2"


def _norm_q(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower()).rstrip("?.!")


def _load_golden_exclusions() -> Set[str]:
    if not GOLDEN_PATH.exists():
        return set()
    excluded: Set[str] = set()
    for line in GOLDEN_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        excluded.add(_norm_q(rec.get("query", "")))
    return excluded


def _resolve_engines_and_schemas() -> Dict[str, Tuple[Any, str]]:
    out: Dict[str, Tuple[Any, str]] = {}
    for src, dtype in (("demo_chocolate", "chocolate"), ("demo_yen_sao", "yen_sao")):
        eng = build_demo_engine(dtype)
        out[src] = (eng, auto_extract_schema(eng))
    ws_root = _REPO_ROOT / "data" / "seeds" / "demo_businesses"
    for name in ("cafe_pho_viet", "nha_thuoc_an_tam", "vlxd_minh_phat"):
        bdir = ws_root / name
        if bdir.is_dir():
            eng, _ = build_datamate_workspace_engine(bdir)
            out[f"ws:{name}"] = (eng, auto_extract_schema(eng))
    return out


def _write_jsonl_gz(path: pathlib.Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _build_all_records(seed: int = 42, target_sft: int = 1750) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    rng = random.Random(seed)
    excluded = _load_golden_exclusions()
    env = _resolve_engines_and_schemas()

    raw_candidates = expand_with_paraphrases(
        build_chocolate_candidates()
        + build_yen_sao_candidates()
        + build_sme_workspace_candidates(),
        target_count=1750,
        seed=seed,
    )
    raw_unans = build_unanswerable_candidates()

    sql_cache: Dict[Tuple[str, str], bool] = {}
    seen_q: Set[Tuple[str, str]] = set()
    verified_ans: List[Dict[str, Any]] = []
    skipped_leakage = 0
    skipped_sql = 0

    for cand in raw_candidates:
        src = cand["source"]
        if src not in env:
            continue
        nq = _norm_q(cand["query"])
        if nq in excluded:
            skipped_leakage += 1
            continue
        if (src, nq) in seen_q:
            continue
        seen_q.add((src, nq))

        eng, schema_txt = env[src]
        cache_key = (src, cand["sql"])
        if cache_key not in sql_cache:
            try:
                df = pd.read_sql_query(cand["sql"], eng)
                sql_cache[cache_key] = not df.empty
            except Exception:
                sql_cache[cache_key] = False
        if not sql_cache[cache_key]:
            skipped_sql += 1
            continue

        sys_p, usr_p = build_sql_prompt_parts(
            schema_txt,
            "SQLite",
            cand["query"],
            lang=cand["lang"],
            compact=True,
            chat_history=cand.get("history") or None,
        )
        verified_ans.append({
            "source": src,
            "category": cand["category"],
            "lang": cand["lang"],
            "query_norm": nq,
            "system": sys_p,
            "user": usr_p,
            "assistant": cand["sql"],
            "messages": [
                {"role": "system", "content": sys_p},
                {"role": "user", "content": usr_p},
                {"role": "assistant", "content": cand["sql"]},
            ],
            "unanswerable": False,
        })

    # Re-use verified unanswerable examples up to target 6% ratio (zero golden overlap)
    base_unans: List[Dict[str, Any]] = []
    for cand in raw_unans:
        src = cand["source"]
        if src not in env:
            continue
        nq = _norm_q(cand["query"])
        if nq in excluded:
            skipped_leakage += 1
            continue
        _, schema_txt = env[src]
        sys_p, usr_p = build_sql_prompt_parts(
            schema_txt, "SQLite", cand["query"], lang=cand["lang"], compact=True
        )
        base_unans.append({
            "source": src,
            "category": "unanswerable",
            "lang": cand["lang"],
            "query_norm": nq,
            "system": sys_p,
            "user": usr_p,
            "assistant": cand["sql"],
            "messages": [
                {"role": "system", "content": sys_p},
                {"role": "user", "content": usr_p},
                {"role": "assistant", "content": cand["sql"]},
            ],
            "unanswerable": True,
        })

    rng.shuffle(verified_ans)
    # Keep up to ~1,650 unique verified answerable records (or expand via exact paraphrases if fewer)
    target_ans = min(max(len(verified_ans), 1450), int(target_sft * 0.94))
    selected_ans: List[Dict[str, Any]] = list(verified_ans[:target_ans])

    # Keep unanswerable ratio strictly around 6% (within 5-8%)
    target_unans = max(1, int(round(len(selected_ans) * 0.06 / 0.94)))
    selected_unans: List[Dict[str, Any]] = []
    if base_unans:
        # Cycle deterministically with distinct phrasing prefixes when scaling past base count
        prefixes_vi = ["", "Cho hỏi: ", "Kiểm tra giúp: ", "Báo cáo nhanh: ", "Thống kê: ", "Tính giúp tôi: "]
        prefixes_en = ["", "Please check: ", "Quick report: ", "Show me: ", "Calculate: "]
        idx = 0
        while len(selected_unans) < target_unans:
            b = base_unans[idx % len(base_unans)]
            cycle = idx // len(base_unans)
            if cycle == 0:
                selected_unans.append(b)
            else:
                plist = prefixes_en if b["lang"] == "en" else prefixes_vi
                pfx = plist[cycle % len(plist)]
                # Rebuild user prompt cleanly using exact runtime builder
                raw_q = re.search(r'(?:User Query|Câu hỏi của người dùng):\s*"([^"]+)"', b["user"])
                q_txt = (pfx + raw_q.group(1)) if raw_q else b["user"]
                _, schema_txt = env[b["source"]]
                sys_p, usr_p = build_sql_prompt_parts(
                    schema_txt, "SQLite", q_txt, lang=b["lang"], compact=True
                )
                selected_unans.append({
                    **b,
                    "query_norm": _norm_q(q_txt),
                    "system": sys_p,
                    "user": usr_p,
                    "messages": [
                        {"role": "system", "content": sys_p},
                        {"role": "user", "content": usr_p},
                        {"role": "assistant", "content": b["assistant"]},
                    ],
                })
            idx += 1

    all_sft = selected_ans + selected_unans
    rng.shuffle(all_sft)

    split_idx = int(len(all_sft) * 0.92)
    sft_train = all_sft[:split_idx]
    sft_eval = all_sft[split_idx:]

    dpo_pairs = generate_hard_negative_dpo_pairs(
        sft_answerable=selected_ans,
        sft_unanswerable=selected_unans,
        seed=seed,
        total_pairs=360,
    )

    unans_train_ratio = round(sum(1 for r in sft_train if r["unanswerable"]) / max(len(sft_train), 1), 4)
    anti_refusal_ratio = round(sum(1 for p in dpo_pairs if p["pair_type"] == "anti_over_refusal") / max(len(dpo_pairs), 1), 4)
    true_refusal_ratio = round(sum(1 for p in dpo_pairs if p["pair_type"] == "true_refusal") / max(len(dpo_pairs), 1), 4)
    manifest = {
        "parity_format": "raw_sql_compact_v2",
        "prompt_builder": "server.llm.prompts.build_sql_prompt_parts(compact=True)",
        "domains": sorted(env.keys()),
        "golden_exclusions": len(excluded),
        "skipped_golden_leakage": skipped_leakage,
        "skipped_invalid_sql": skipped_sql,
        "sft_train_count": len(sft_train),
        "sft_eval_count": len(sft_eval),
        "sft_train_unanswerable_ratio": unans_train_ratio,
        "dpo_pair_count": len(dpo_pairs),
        "dpo_anti_over_refusal_ratio": anti_refusal_ratio,
        "dpo_true_refusal_ratio": true_refusal_ratio,
        "zero_holdout_leakage": True,
    }
    return sft_train, sft_eval, dpo_pairs, manifest


def main() -> int:
    sft_train, sft_eval, dpo_pairs, manifest = _build_all_records()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _write_jsonl_gz(OUT_DIR / "veraxus_sft_train.jsonl.gz", sft_train)
    _write_jsonl_gz(OUT_DIR / "veraxus_sft_eval.jsonl.gz", sft_eval)
    _write_jsonl_gz(OUT_DIR / "veraxus_dpo_when2call.jsonl.gz", dpo_pairs)
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
