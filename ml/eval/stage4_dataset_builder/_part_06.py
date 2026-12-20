from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

def build_stage4_datasets(
    train_dir: Optional[str | pathlib.Path],
    out_dir: str | pathlib.Path,
    *,
    cache_dir: str | pathlib.Path = "/tmp/datamate_stage4_ws_cache",
    max_sft_total: int = 1600,
    mask_ratio: float = 0.25,
    eval_ratio: float = 0.08,
    seed: int = 2026,
) -> Dict[str, Any]:
    """
    Build compressed ``veraxus_sft_train.jsonl.gz``, ``veraxus_sft_eval.jsonl.gz``,
    ``veraxus_dpo_when2call.jsonl.gz`` and ``manifest.json``.

    Falls back automatically to 100% pure-synthetic SME synthesis when ``train_dir`` is omitted
    or does not exist locally.
    """
    if not train_dir or not pathlib.Path(train_dir).exists():
        return build_synthetic_stage4_datasets(
            out_dir,
            cache_dir=cache_dir,
            eval_ratio=eval_ratio,
            seed=seed,
        )
    t0 = time.time()
    rng = random.Random(seed)
    tdir = pathlib.Path(train_dir)
    odir = pathlib.Path(out_dir)
    odir.mkdir(parents=True, exist_ok=True)
    cache_root = pathlib.Path(cache_dir)
    cache_root.mkdir(parents=True, exist_ok=True)

    cal_path = tdir / "calendar.csv"
    lunar_cal = SolarLunarCalendar(cal_path) if cal_path.exists() else None
    questions, answers_by_id = load_split_dataset(tdir, split="train")

    # Strict anti-leakage assertion
    for q in questions:
        bid = q.get("business_id", "")
        if bid in VAL_BUSINESS_SET:
            raise AssertionError(f"Data leakage guard triggered: validation business {bid} present in train split!")

    stub_agent = DataMateAgent(
        backend=MockLLMBackend(lambda _p, _s: "{}"),
        config=AgentConfig(enable_python_sandbox=True, sql_max_tokens=640),
        calendar_path=str(cal_path) if cal_path.exists() else None,
    )

    by_biz: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for q in questions:
        by_biz[q["business_id"]].append(q)

    sft_pool: List[Dict[str, Any]] = []
    dpo_pool: List[Dict[str, Any]] = []
    stats = collections.Counter()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        mask_root = tmp_path / "masked"

        # Add chaos SME archetypes first
        arch_sft, arch_dpo = _build_chaos_archetype_records(stub_agent, tmp_path / "arch")
        sft_pool.extend(arch_sft)
        dpo_pool.extend(arch_dpo)
        stats["archetype_sft"] += len(arch_sft)
        stats["archetype_dpo"] += len(arch_dpo)

        # Mine verified trajectories from the 24 real train shops
        for bid in sorted(by_biz):
            t_shop = time.time()
            bdir = tdir / "data" / bid
            ws = load_business_workspace(bdir, cache_dir=cache_root, lunar_cal=lunar_cal)
            know = build_workspace_knowledge(ws)
            roles = discover_shop_roles(know)
            dt_cols = tuple(getattr(know, "datetime_columns", ()) or ())
            max_tbl_rows = max((tp.row_count for tp in ws.tables.values()), default=0)
            shop_mined = 0

            for q_idx, q in enumerate(by_biz[bid]):
                qid = q["id"]
                ref = answers_by_id.get(qid)
                if not ref:
                    continue
                q_text = q["question"]
                as_of = q.get("as_of_date") or know.data_max_date or "2026-09-01"
                an = classify_expected_type(q_text)
                w, ts, b, ps = extract_temporal_context(q_text, as_of, lunar_cal)
                an.temporal_windows, an.temporal_summary, an.bounded_period, an.prior_needed_start = w, ts, b, ps
                ents = ground_query_entities(q_text, know, max_matches=10)
                probes = run_deterministic_probes(q_text, know, ents) if (max_tbl_rows <= 25000 or q_idx % 12 == 0) else ""
                sys_p, usr_p = stub_agent._build_sql_prompt(
                    question=q_text,
                    as_of_date=as_of,
                    knowledge=know,
                    analysis=an,
                    temporal_summary=ts,
                    entity_matches=ents,
                    probe_context=probes,
                    prefer_python=False,
                )
                preflight_msg = check_preflight_unanswerable(q_text, as_of, know, an)

                if ref.get("type") == "unanswerable":
                    reason = _derive_unanswerable_reason(q_text, know, an, preflight_msg)
                    chosen_json = json.dumps({"status": "unanswerable", "reason": reason}, ensure_ascii=False)
                    sft_pool.append({
                        "id": f"TR_UNANS_{qid}",
                        "category": "unanswerable",
                        "business_id": bid,
                        "messages": [
                            {"role": "system", "content": sys_p},
                            {"role": "user", "content": usr_p},
                            {"role": "assistant", "content": chosen_json},
                        ],
                    })
                    target_tbl = roles.sales_table or know.valid_tables[0]
                    bad_sql = build_select(_qident(target_tbl), "COUNT(*)") + ";"
                    dpo_pool.append({
                        "id": f"DPO_UNANS_{qid}",
                        "category": "unanswerable_vs_hallucination",
                        "business_id": bid,
                        "system": sys_p,
                        "prompt": usr_p,
                        "chosen": chosen_json,
                        "rejected": json.dumps({"status": "ok", "sql": bad_sql}, ensure_ascii=False),
                    })
                    stats["train_unanswerable_sft"] += 1
                    stats["train_unanswerable_dpo"] += 1
                    shop_mined += 1
                    continue

                cand_sqls = generate_candidate_sqls_for_question(q_text, know, an, ents, roles)
                matched_sql: Optional[str] = None
                for csql in cand_sqls[:5]:
                    res = execute_sql_safe(
                        ws.open_connection,
                        csql,
                        valid_tables=know.valid_tables,
                        datetime_columns=dt_cols,
                        max_rows=500,
                        timeout_seconds=1.5,
                    )
                    if not res.ok or res.row_count < 1:
                        continue
                    sem_ok, _, _ = verify_sql_semantics(csql, res, q_text, know, an, entity_matches=ents)
                    if not sem_ok:
                        continue
                    pred = format_sql_result(res, an, q_text)
                    if not pred:
                        continue
                    pred_with_id = {"id": qid, **pred}
                    pts, _, _ = score_prediction(pred_with_id, ref)
                    if pts == 1:
                        matched_sql = csql.strip()
                        break

                if not matched_sql:
                    stats["train_unmined"] += 1
                    continue

                stats["train_sql_verified"] += 1
                shop_mined += 1
                chosen_ok = json.dumps({"status": "ok", "sql": matched_sql}, ensure_ascii=False)
                sft_pool.append({
                    "id": f"TR_SQL_{qid}",
                    "category": f"sql_{ref.get('type', 'number')}",
                    "business_id": bid,
                    "messages": [
                        {"role": "system", "content": sys_p},
                        {"role": "user", "content": usr_p},
                        {"role": "assistant", "content": chosen_ok},
                    ],
                })

                if len(dpo_pool) < 550 and q_idx % 2 == 0:
                    if roles.valid_filter and roles.valid_filter in matched_sql:
                        buggy = matched_sql.replace(roles.valid_filter, "1=1", 1)
                        dpo_cat = "status_filter_guard"
                    elif "NORM_VN(" in matched_sql:
                        buggy = re.sub(r"NORM_VN\(([^)]+)\)", r"\1", matched_sql)
                        dpo_cat = "vn_norm_guard"
                    else:
                        buggy = None
                        dpo_cat = "join_vs_false_abstain"
                    rejected_str = (
                        json.dumps({"status": "ok", "sql": buggy}, ensure_ascii=False)
                        if buggy and buggy != matched_sql
                        else json.dumps(
                            {"status": "unanswerable", "reason": "Không tìm thấy cột phù hợp trong bảng dữ liệu."},
                            ensure_ascii=False,
                        )
                    )
                    dpo_pool.append({
                        "id": f"DPO_SQL_{qid}",
                        "category": dpo_cat,
                        "business_id": bid,
                        "system": sys_p,
                        "prompt": usr_p,
                        "chosen": chosen_ok,
                        "rejected": rejected_str,
                    })
                    stats[f"dpo_{dpo_cat}"] += 1

                if rng.random() < mask_ratio and len(sft_pool) < max_sft_total and max_tbl_rows <= 25000:
                    masked_out = mask_workspace_and_sql(
                        ws, matched_sql, rng, mask_root, tag=f"{bid}_{q_idx}"
                    )
                    if masked_out is not None:
                        _, m_know, m_sql, _ = masked_out
                        m_ents = ground_query_entities(q_text, m_know, max_matches=8)
                        m_probes = run_deterministic_probes(q_text, m_know, m_ents)
                        msys, musr = stub_agent._build_sql_prompt(
                            question=q_text,
                            as_of_date=as_of,
                            knowledge=m_know,
                            analysis=an,
                            temporal_summary=ts,
                            entity_matches=m_ents,
                            probe_context=m_probes,
                            prefer_python=False,
                        )
                        sft_pool.append({
                            "id": f"MASK_SQL_{qid}",
                            "category": f"masked_{ref.get('type', 'number')}",
                            "business_id": bid,
                            "messages": [
                                {"role": "system", "content": msys},
                                {"role": "user", "content": musr},
                                {"role": "assistant", "content": json.dumps({"status": "ok", "sql": m_sql}, ensure_ascii=False)},
                            ],
                        })
                        stats["hammer_masked_sft"] += 1

            # Programmatic shop-specific rich trajectories (extreme pairs, AOV, % shares, ordinal, teencode)
            for s_idx, (sq, ssql, scat) in enumerate(_mine_synthetic_shop_queries(ws, know, roles)):
                s_asof = know.data_max_date or "2026-09-01"
                san = classify_expected_type(sq)
                sw, sts, sb, sps = extract_temporal_context(sq, s_asof, lunar_cal)
                san.temporal_windows, san.temporal_summary, san.bounded_period, san.prior_needed_start = sw, sts, sb, sps
                sents = ground_query_entities(sq, know, max_matches=8)
                sres = execute_sql_safe(ws.open_connection, ssql, valid_tables=know.valid_tables, datetime_columns=dt_cols, max_rows=200, timeout_seconds=1.5)
                if not sres.ok or sres.row_count < 1:
                    continue
                sok, _, _ = verify_sql_semantics(ssql, sres, sq, know, san, entity_matches=sents)
                if not sok:
                    continue
                ssys, susr = stub_agent._build_sql_prompt(
                    question=sq, as_of_date=s_asof, knowledge=know, analysis=san, temporal_summary=sts, entity_matches=sents, prefer_python=False
                )
                sft_pool.append({
                    "id": f"SYN_{bid}_{s_idx}",
                    "category": scat,
                    "business_id": bid,
                    "messages": [
                        {"role": "system", "content": ssys},
                        {"role": "user", "content": susr},
                        {"role": "assistant", "content": json.dumps({"status": "ok", "sql": ssql}, ensure_ascii=False)},
                    ],
                })
                stats["synthetic_shop_sft"] += 1

            print(f"  [{bid}] mined={shop_mined} total_sft={len(sft_pool)} total_dpo={len(dpo_pool)} ({time.time()-t_shop:.2f}s)", flush=True)

    # Cap total SFT pool keeping archetypes + all unanswerables + diverse train SQL
    if len(sft_pool) > max_sft_total:
        must_keep = [r for r in sft_pool if r["category"] in ("unanswerable", "multi_period_history", "nickname_fk_join", "optional_directory_left_join", "phone_left_join", "python_sandbox_compound", "python_sandbox_wide", "unanswerable_oos")]
        others = [r for r in sft_pool if r not in must_keep]
        rng.shuffle(others)
        sft_pool = must_keep + others[: max(0, max_sft_total - len(must_keep))]

    rng.shuffle(sft_pool)
    rng.shuffle(dpo_pool)

    n_eval = max(24, int(round(len(sft_pool) * eval_ratio)))
    sft_eval = sft_pool[:n_eval]
    sft_train = sft_pool[n_eval:]

    def _write_pair(stem: str, recs: Sequence[Dict[str, Any]]) -> Tuple[int, int]:
        raw_p = odir / f"{stem}.jsonl"
        gz_p = odir / f"{stem}.jsonl.gz"
        with raw_p.open("w", encoding="utf-8") as fh:
            for rec in recs:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with gzip.open(gz_p, "wt", encoding="utf-8", compresslevel=9) as gfh:
            for rec in recs:
                gfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return len(recs), gz_p.stat().st_size

    n_tr, sz_tr = _write_pair("veraxus_sft_train", sft_train)
    n_ev, sz_ev = _write_pair("veraxus_sft_eval", sft_eval)
    n_dp, sz_dp = _write_pair("veraxus_dpo_when2call", dpo_pool)

    max_chars = max(
        sum(len(m["content"]) for m in r["messages"]) for r in (sft_train + sft_eval)
    ) if sft_pool else 0

    leakage = sum(1 for r in (sft_train + sft_eval + dpo_pool) if r.get("business_id") in VAL_BUSINESS_SET)
    manifest = {
        "pipeline": "Veraxus Stage 4 (APIGen 3-Tier + Official PA Oracle + Hammer Masking + When2Call DPO)",
        "train_shops_count": len(by_biz),
        "val_leakage_count": leakage,
        "sft_train_count": n_tr,
        "sft_eval_count": n_ev,
        "dpo_count": n_dp,
        "sft_category_counts": dict(collections.Counter(r["category"] for r in sft_train + sft_eval)),
        "dpo_category_counts": dict(collections.Counter(r["category"] for r in dpo_pool)),
        "mining_stats": dict(stats),
        "max_sample_chars": max_chars,
        "gz_sizes_bytes": {
            "veraxus_sft_train.jsonl.gz": sz_tr,
            "veraxus_sft_eval.jsonl.gz": sz_ev,
            "veraxus_dpo_when2call.jsonl.gz": sz_dp,
        },
        "elapsed_seconds": round(time.time() - t0, 2),
    }
    (odir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build Veraxus Stage 4 SFT + DPO datasets")
    parser.add_argument(
        "--train-dir",
        default=None,
        help="Optional local train split directory; omit to build 100%% synthetic SME dataset",
    )
    parser.add_argument("--out-dir", default="training/datasets")
    parser.add_argument("--max-sft", type=int, default=1600)
    parser.add_argument("--mask-ratio", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args(argv)

    manifest = build_stage4_datasets(
        args.train_dir,
        args.out_dir,
        max_sft_total=args.max_sft,
        mask_ratio=args.mask_ratio,
        seed=args.seed,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

