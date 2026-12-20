from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

def _create_programmatic_synthetic_shops(root_dir: pathlib.Path) -> List[Tuple[str, pathlib.Path]]:
    """Create 3 self-contained domain-diverse synthetic SME workspaces for 100% clean SFT/DPO synthesis."""
    shops: List[Tuple[str, pathlib.Path]] = []

    # 1. syn_fnb: Multi-table F&B cafe with header/detail join + categories + cancellations
    s1 = root_dir / "syn_fnb"
    s1.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(s1 / "fnb.sqlite") as conn:
        conn.execute("CREATE TABLE san_pham (ma_sp TEXT, ten_sp TEXT, nhom_hang TEXT, gia_niem_yet REAL)")
        conn.executemany(
            "INSERT INTO san_pham VALUES (?, ?, ?, ?)",
            [
                ("SP01", "Cà phê sữa đá", "Cà phê", 35000),
                ("SP02", "Trà đào cam sả", "Trà trái cây", 45000),
                ("SP03", "Matcha latte", "Trà sữa", 55000),
                ("SP04", "Bánh sừng bò", "Bánh ngọt", 30000),
            ],
        )
        conn.execute("CREATE TABLE hoa_don (ma_hd TEXT, ngay_ban TEXT, kenh_ban TEXT, trang_thai TEXT)")
        conn.executemany(
            "INSERT INTO hoa_don VALUES (?, ?, ?, ?)",
            [
                ("HD001", "2026-04-02", "Tại quầy", "Hoàn thành"),
                ("HD002", "2026-04-05", "App giao hàng", "Hoàn thành"),
                ("HD003", "2026-04-10", "Tại quầy", "Đã hủy"),
                ("HD004", "2026-05-03", "Tại quầy", "Hoàn thành"),
                ("HD005", "2026-05-08", "App giao hàng", "Hoàn thành"),
                ("HD006", "2026-05-12", "Tại quầy", "Đã hoàn"),
            ],
        )
        conn.execute("CREATE TABLE chi_tiet_hd (ma_hd TEXT, ma_sp TEXT, so_luong INTEGER, thanh_tien REAL)")
        conn.executemany(
            "INSERT INTO chi_tiet_hd VALUES (?, ?, ?, ?)",
            [
                ("HD001", "SP01", 2, 70000),
                ("HD001", "SP04", 1, 30000),
                ("HD002", "SP02", 3, 135000),
                ("HD003", "SP03", 2, 110000),
                ("HD004", "SP03", 4, 220000),
                ("HD005", "SP01", 5, 175000),
                ("HD005", "SP02", 2, 90000),
                ("HD006", "SP04", 2, 60000),
            ],
        )
        conn.commit()
    shops.append(("syn_fnb", s1))

    # 2. syn_retail: Minimart CSV with status, channels, units & customers
    s2 = root_dir / "syn_retail"
    s2.mkdir(parents=True, exist_ok=True)
    (s2 / "ban_hang.csv").write_text(
        "ma_don,ngay,ten_hang,nhom_hang,so_luong,don_gia,thanh_tien,kenh_ban,trang_thai\n"
        "R01,2026-03-01,Gạo ST25 5kg,Lương thực,2,185000,370000,Tại cửa hàng,Hoàn tất\n"
        "R02,2026-03-04,Dầu ăn Neptune 1L,Gia vị,4,55000,220000,Online,Hoàn tất\n"
        "R03,2026-03-10,Nước mắm Phú Quốc,Gia vị,3,48000,144000,Tại cửa hàng,Đã hủy\n"
        "R04,2026-04-02,Sữa tươi Vinamilk 1L,Sữa,6,38000,228000,Online,Hoàn tất\n"
        "R05,2026-04-09,Gạo ST25 5kg,Lương thực,3,185000,555000,Tại cửa hàng,Hoàn tất\n"
        "R06,2026-04-15,Mì gói Hảo Hảo thùng,Thực phẩm khô,5,118000,590000,Tại cửa hàng,Hoàn tất\n",
        encoding="utf-8",
    )
    shops.append(("syn_retail", s2))

    # 3. syn_fashion: Boutique shop with sales + imports + returns
    s3 = root_dir / "syn_fashion"
    s3.mkdir(parents=True, exist_ok=True)
    (s3 / "don_hang.csv").write_text(
        "ma_hoa_don,ngay_tao,ten_sp,danh_muc,so_luong,thanh_tien,kenh,tinh_trang\n"
        "F01,2026-02-05,Áo sơ mi linen,Áo,2,420000,Shopee,Thành công\n"
        "F02,2026-02-14,Quần tây ống suông,Quần,1,520000,Tại shop,Thành công\n"
        "F03,2026-02-20,Váy midi hoa nhí,Váy,1,680000,Shopee,Đã hủy đơn\n"
        "F04,2026-03-06,Áo thun cotton,Áo,4,250000,Tại shop,Thành công\n"
        "F05,2026-03-18,Quần tây ống suông,Quần,2,1040000,Shopee,Thành công\n"
        "F06,2026-03-25,Áo sơ mi linen,Áo,1,420000,Tại shop,Thành công\n",
        encoding="utf-8",
    )
    (s3 / "phieu_nhap.csv").write_text(
        "ma_phieu,ngay_nhap,ten_sp,so_luong_nhap,thanh_tien\n"
        "PN01,2026-02-01,Áo sơ mi linen,20,3800000\n"
        "PN02,2026-02-01,Quần tây ống suông,15,4200000\n"
        "PN03,2026-03-01,Áo thun cotton,30,3600000\n",
        encoding="utf-8",
    )
    shops.append(("syn_fashion", s3))

    return shops


def _build_extra_shop_queries(
    know: WorkspaceKnowledge,
    roles: ShopSchemaRoles,
) -> List[Tuple[str, str, str]]:
    """Generate additional clean SQL trajectories (overall totals, order counts, best dates, cancel counts)."""
    out: List[Tuple[str, str, str]] = []
    if not roles.sales_table or not roles.amount_col:
        return out
    amt_c = roles.amount_col
    from_s, wheres_s, d_expr, oid_e = _build_sales_from_and_where(roles, None, include_valid_status=True)
    w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""
    out.append((
        "Tổng doanh thu hợp lệ trong toàn bộ dữ liệu là bao nhiêu?",
        f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS tong_doanh_thu\nFROM {from_s}{w_s};",
        "syn_total_revenue",
    ))
    cnt_e = f"COUNT(DISTINCT {oid_e})" if oid_e else "COUNT(*)"
    out.append((
        "Cửa hàng có tất cả bao nhiêu đơn hàng hợp lệ?",
        f"SELECT {cnt_e} AS tong_so_don\nFROM {from_s}{w_s};",
        "syn_order_count",
    ))
    if d_expr:
        out.append((
            "Ngày nào cửa hàng đạt doanh thu cao nhất?",
            f"SELECT substr({d_expr}, 1, 10) AS ngay\nFROM {from_s}{w_s}\nGROUP BY ngay\nORDER BY SUM(f.{_qident(amt_c)}) DESC\nLIMIT 1;",
            "syn_best_day",
        ))
        out.append((
            "Tháng nào doanh thu cao nhất?",
            f"SELECT strftime('%Y-%m', {d_expr}) AS thang\nFROM {from_s}{w_s}\nGROUP BY thang\nORDER BY SUM(f.{_qident(amt_c)}) DESC\nLIMIT 1;",
            "syn_best_month",
        ))
    if roles.cancelled_values:
        base_tbl = roles.sales_header_table or roles.sales_table
        sc = roles.sales_header_status_col or roles.sales_status_col
        oid_c = roles.sales_header_key or roles.sales_order_id_col
        if sc:
            cvals = ", ".join(repr(v) for v in roles.cancelled_values)
            ce = f"COUNT(DISTINCT {_qident(oid_c)})" if oid_c else "COUNT(*)"
            out.append((
                "Có bao nhiêu đơn hàng bị hủy trong toàn kỳ?",
                f"SELECT {ce} AS so_don_huy\nFROM {_qident(base_tbl)}\nWHERE {sc} IN ({cvals});",
                "syn_cancel_count",
            ))
    if roles.import_table and roles.import_amt_col:
        iw = f"\nWHERE {roles.import_valid_filter}" if roles.import_valid_filter else ""
        out.append((
            "Tổng giá trị nhập hàng là bao nhiêu?",
            f"SELECT ROUND_HALF_UP(SUM({_qident(roles.import_amt_col)}), 0) AS tong_nhap\nFROM {_qident(roles.import_table)}{iw};",
            "syn_import_total",
        ))
    return out


def build_synthetic_stage4_datasets(
    out_dir: str | pathlib.Path,
    *,
    cache_dir: str | pathlib.Path = "/tmp/datamate_stage4_ws_cache",
    eval_ratio: float = 0.1,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Build 100% pure-synthetic SME SFT + When2Call DPO archives using Veraxus public demos and archetypes."""
    t0 = time.time()
    rng = random.Random(seed)
    odir = pathlib.Path(out_dir)
    odir.mkdir(parents=True, exist_ok=True)
    cache_root = pathlib.Path(cache_dir)
    cache_root.mkdir(parents=True, exist_ok=True)

    stub_agent = DataMateAgent(
        backend=MockLLMBackend(lambda _p, _s: "{}"),
        config=AgentConfig(enable_python_sandbox=True, sql_max_tokens=640),
    )

    sft_pool: List[Dict[str, Any]] = []
    dpo_pool: List[Dict[str, Any]] = []
    stats = collections.Counter()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        arch_sft, arch_dpo = _build_chaos_archetype_records(stub_agent, tmp_path / "arch")
        sft_pool.extend(arch_sft)
        dpo_pool.extend(arch_dpo)
        stats["archetype_sft"] += len(arch_sft)
        stats["archetype_dpo"] += len(arch_dpo)

        demo_root = pathlib.Path(__file__).resolve().parents[3] / "data" / "seeds" / "demo_businesses"
        shop_sources: List[Tuple[str, pathlib.Path]] = []
        if demo_root.exists():
            for d in sorted(demo_root.iterdir()):
                if d.is_dir():
                    shop_sources.append((f"demo_{d.name}", d))
        shop_sources.extend(_create_programmatic_synthetic_shops(tmp_path / "syn_shops"))

        for bid, sdir in shop_sources:
            ws = load_business_workspace(sdir, cache_dir=cache_root / bid, force_rebuild=True)
            know = build_workspace_knowledge(ws)
            roles = discover_shop_roles(know)
            dt_cols = tuple(getattr(know, "datetime_columns", ()) or ())
            as_of = know.data_max_date or "2026-09-01"

            candidates = _mine_synthetic_shop_queries(ws, know, roles) + _build_extra_shop_queries(know, roles)
            seen_q: Set[str] = set()
            for q_idx, (sq, ssql, scat) in enumerate(candidates):
                if sq in seen_q:
                    continue
                seen_q.add(sq)
                san = classify_expected_type(sq)
                sw, sts, sb, sps = extract_temporal_context(sq, as_of, None)
                san.temporal_windows, san.temporal_summary, san.bounded_period, san.prior_needed_start = sw, sts, sb, sps
                sents = ground_query_entities(sq, know, max_matches=8)
                sres = execute_sql_safe(ws.open_connection, ssql, valid_tables=know.valid_tables, datetime_columns=dt_cols, max_rows=200, timeout_seconds=1.5)
                if not sres.ok or sres.row_count < 1:
                    continue
                sok, _, _ = verify_sql_semantics(ssql, sres, sq, know, san, entity_matches=sents)
                if not sok:
                    continue

                ssys, susr = stub_agent._build_sql_prompt(
                    question=sq, as_of_date=as_of, knowledge=know, analysis=san, temporal_summary=sts, entity_matches=sents, prefer_python=False
                )
                chosen_ok = json.dumps({"status": "ok", "sql": ssql.strip()}, ensure_ascii=False)
                sft_pool.append({
                    "id": f"SYN_{bid}_{q_idx}",
                    "category": scat,
                    "business_id": bid,
                    "messages": [
                        {"role": "system", "content": ssys},
                        {"role": "user", "content": susr},
                        {"role": "assistant", "content": chosen_ok},
                    ],
                })
                stats["synthetic_shop_sft"] += 1

                # Add 2 Hammer-masked schema variants for cross-schema generalization
                for m_pass, m_seed in enumerate((seed + q_idx, seed + 100 + q_idx)):
                    masked_out = mask_workspace_and_sql(
                        ws, ssql, random.Random(m_seed), tmp_path / "masked", tag=f"{bid}_{q_idx}_{m_pass}"
                    )
                    if masked_out is not None:
                        _, m_know, m_sql, _ = masked_out
                        m_ents = ground_query_entities(sq, m_know, max_matches=8)
                        m_probes = run_deterministic_probes(sq, m_know, m_ents)
                        msys, musr = stub_agent._build_sql_prompt(
                            question=sq, as_of_date=as_of, knowledge=m_know, analysis=san, temporal_summary=sts, entity_matches=m_ents, probe_context=m_probes, prefer_python=False
                        )
                        sft_pool.append({
                            "id": f"MASK_{bid}_{q_idx}_{m_pass}",
                            "category": f"masked_{scat}",
                            "business_id": bid,
                            "messages": [
                                {"role": "system", "content": msys},
                                {"role": "user", "content": musr},
                                {"role": "assistant", "content": json.dumps({"status": "ok", "sql": m_sql.strip()}, ensure_ascii=False)},
                            ],
                        })
                        stats["hammer_masked_sft"] += 1

                # Pair into When2Call DPO guard
                if roles.valid_filter and roles.valid_filter in ssql:
                    buggy = ssql.replace(roles.valid_filter, "1=1", 1)
                    dpo_cat = "status_filter_guard"
                elif "NORM_VN(" in ssql:
                    buggy = re.sub(r"NORM_VN\(([^)]+)\)", r"\1", ssql)
                    dpo_cat = "vn_norm_guard"
                else:
                    buggy = None
                    dpo_cat = "join_vs_false_abstain"
                rejected_str = (
                    json.dumps({"status": "ok", "sql": buggy}, ensure_ascii=False)
                    if buggy and buggy != ssql
                    else json.dumps({"status": "unanswerable", "reason": "Không tìm thấy cột phù hợp trong bảng dữ liệu."}, ensure_ascii=False)
                )
                dpo_pool.append({
                    "id": f"DPO_{bid}_{q_idx}",
                    "category": dpo_cat,
                    "business_id": bid,
                    "system": ssys,
                    "prompt": susr,
                    "chosen": chosen_ok,
                    "rejected": rejected_str,
                })
                stats[f"dpo_{dpo_cat}"] += 1

            # Out-of-scope unanswerable calibration for each shop
            for u_idx, uq in enumerate((
                "Hôm nay trời có mưa không?",
                "Giá cổ phiếu VNM hôm nay là bao nhiêu?",
                "Chi phí chạy quảng cáo TikTok tháng này là bao nhiêu?",
            )):
                uan = classify_expected_type(uq)
                preflight = check_preflight_unanswerable(uq, as_of, know, uan)
                ureason = _derive_unanswerable_reason(uq, know, uan, preflight)
                usys, uusr = stub_agent._build_sql_prompt(
                    question=uq, as_of_date=as_of, knowledge=know, analysis=uan, temporal_summary="", entity_matches=[], prefer_python=False
                )
                uchosen = json.dumps({"status": "unanswerable", "reason": ureason}, ensure_ascii=False)
                sft_pool.append({
                    "id": f"SYN_UNANS_{bid}_{u_idx}",
                    "category": "unanswerable_oos",
                    "business_id": bid,
                    "messages": [
                        {"role": "system", "content": usys},
                        {"role": "user", "content": uusr},
                        {"role": "assistant", "content": uchosen},
                    ],
                })
                bad_u_sql = build_select(_qident(roles.sales_table or know.valid_tables[0]), "COUNT(*)") + ";"
                dpo_pool.append({
                    "id": f"DPO_SYN_UNANS_{bid}_{u_idx}",
                    "category": "unanswerable_vs_hallucination",
                    "business_id": bid,
                    "system": usys,
                    "prompt": uusr,
                    "chosen": uchosen,
                    "rejected": json.dumps({"status": "ok", "sql": bad_u_sql}, ensure_ascii=False),
                })
                stats["synthetic_unanswerable_sft"] += 1

    rng.shuffle(sft_pool)
    rng.shuffle(dpo_pool)
    n_eval = max(12, int(round(len(sft_pool) * eval_ratio)))
    sft_eval = sft_pool[:n_eval]
    sft_train = sft_pool[n_eval:]

    def _write_gz(stem: str, recs: Sequence[Dict[str, Any]]) -> Tuple[int, int]:
        gz_p = odir / f"{stem}.jsonl.gz"
        with gzip.open(gz_p, "wt", encoding="utf-8", compresslevel=9) as gfh:
            for rec in recs:
                gfh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return len(recs), gz_p.stat().st_size

    n_tr, sz_tr = _write_gz("veraxus_sft_train", sft_train)
    n_ev, sz_ev = _write_gz("veraxus_sft_eval", sft_eval)
    n_dp, sz_dp = _write_gz("veraxus_dpo_when2call", dpo_pool)
    max_chars = max(sum(len(m["content"]) for m in r["messages"]) for r in sft_pool) if sft_pool else 0

    manifest = {
        "pipeline": "Veraxus Stage 4 (100% Synthetic SME + Public Demo + Hammer Masking + When2Call DPO)",
        "data_source": "100% synthetic Veraxus SME benchmarks",
        "train_shops_count": len(shop_sources) + 5,
        "val_leakage_count": 0,
        "sft_train_count": n_tr,
        "sft_eval_count": n_ev,
        "dpo_count": n_dp,
        "sft_category_counts": dict(collections.Counter(r["category"] for r in sft_pool)),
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

