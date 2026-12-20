from __future__ import annotations
from ml.eval.stage4_dataset_builder._imports import *  # noqa: F401,F403

def _build_chaos_archetype_records(
    dm_agent: DataMateAgent,
    tmp_dir: pathlib.Path,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Generate execution-verified SQL & Python Sandbox trajectories across 5 tough messy archetypes."""
    sft_rows: List[Dict[str, Any]] = []
    dpo_rows: List[Dict[str, Any]] = []

    def _emit_sft(
        rec_id: str,
        cat: str,
        biz: str,
        q: str,
        as_of: str,
        know: WorkspaceKnowledge,
        completion_obj: Dict[str, Any],
        retract_note: Optional[str] = None,
    ) -> Tuple[str, str]:
        an = classify_expected_type(q)
        w, ts, b, ps = extract_temporal_context(q, as_of, None)
        an.temporal_windows, an.temporal_summary, an.bounded_period, an.prior_needed_start = w, ts, b, ps
        ents = ground_query_entities(q, know, max_matches=10)
        probes = run_deterministic_probes(q, know, ents)
        pref_py = completion_obj.get("python") is not None
        sys_p, usr_p = dm_agent._build_sql_prompt(
            question=q,
            as_of_date=as_of,
            knowledge=know,
            analysis=an,
            temporal_summary=ts,
            entity_matches=ents,
            probe_context=probes,
            prefer_python=pref_py,
            retraction_note=retract_note,
        )
        ans_str = json.dumps(completion_obj, ensure_ascii=False)
        sft_rows.append(
            {
                "id": rec_id,
                "category": cat,
                "business_id": biz,
                "messages": [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": usr_p},
                    {"role": "assistant", "content": ans_str},
                ],
            }
        )
        return sys_p, usr_p

    # Archetype 1: Multi-period rental ledger with source_sheet
    b1 = tmp_dir / "arch_nhatro"
    c1 = tmp_dir / "cache_nhatro"
    b1.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(b1 / "nhatro.sqlite") as conn:
        conn.execute("CREATE TABLE ds_phong (phong TEXT, gia_thue REAL, tien_coc REAL)")
        conn.executemany(
            "INSERT INTO ds_phong VALUES (?, ?, ?)",
            [("P.01", 3200000, 3200000), ("P.02", 3500000, 3500000), ("P.09", 3800000, 3800000)],
        )
        conn.execute(
            "CREATE TABLE sothutien (phong TEXT, dien_moi REAL, nuoc_moi REAL, tien_phong REAL, da_thu REAL, source_sheet TEXT)"
        )
        conn.executemany(
            "INSERT INTO sothutien VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("P.09", 1240, 82, 3800000, 4150000, "T07.2025"),
                ("P.09", 1315, 90, 3800000, 4280000, "T08.2025"),
                ("P.09", 1390, 98, 3800000, 4210000, "T09.2025"),
                ("P.01", 610, 40, 3200000, 3500000, "T09.2025"),
                ("P.02", 820, 55, 3500000, 3850000, "T09.2025"),
            ],
        )
        conn.commit()
    ws1 = load_business_workspace(b1, cache_dir=c1, force_rebuild=True)
    k1 = build_workspace_knowledge(ws1)

    q_a1 = "Liệt kê lịch sử chỉ số điện mới, nước mới và tiền đã thu của phòng 9 qua các kỳ"
    sql_a1 = (
        "SELECT source_sheet, dien_moi, nuoc_moi, da_thu\n"
        "FROM sothutien\n"
        "WHERE NORM_VN(phong) = NORM_VN('P.09')\n"
        "ORDER BY source_sheet;"
    )
    r1 = execute_sql_safe(ws1.open_connection, sql_a1, valid_tables=k1.valid_tables)
    assert r1.ok and r1.row_count == 3
    sp, up = _emit_sft("ARCH1_MULTI_SHEET", "multi_period_history", "arch_nhatro", q_a1, "2025-10-01", k1, {"status": "ok", "sql": sql_a1})
    bad_collapse = "SELECT phong, SUM(dien_moi) AS tong_dien, SUM(nuoc_moi) AS tong_nuoc, SUM(da_thu) AS tong_thu FROM sothutien WHERE NORM_VN(phong) = NORM_VN('P.09') GROUP BY phong;"
    dpo_rows.append({
        "id": "DPO_ARCH1_COLLAPSE",
        "category": "multi_period_guard",
        "business_id": "arch_nhatro",
        "system": sp,
        "prompt": up,
        "chosen": json.dumps({"status": "ok", "sql": sql_a1}, ensure_ascii=False),
        "rejected": json.dumps({"status": "ok", "sql": bad_collapse}, ensure_ascii=False),
    })

    # Archetype 2: Salon/Spa nickname FKs + LEFT JOIN + COALESCE
    b2 = tmp_dir / "arch_spa"
    c2 = tmp_dir / "cache_spa"
    b2.mkdir(parents=True, exist_ok=True)
    (b2 / "ds_ktv.csv").write_text("ho_ten,biet_danh\nNguyễn Thị Lan,Bé Lan\nTrần Văn Tùng,Tùng\n", encoding="utf-8")
    (b2 / "khach_quen.csv").write_text("ho_ten,ten_goi,dien_thoai\nPhạm Minh Châu,Châu ngân hàng,909123456\n", encoding="utf-8")
    (b2 / "phieu_dv.csv").write_text(
        "ngay,tho,khach,dich_vu,tien\n"
        "2026-04-02,Bé Lan,Châu ngân hàng,Gội dưỡng sinh,250000\n"
        "2026-04-03,Tùng,Khách lẻ sáng,Cắt tóc nam,120000\n"
        "2026-04-05,Bé Lan,Khách vãng lai,Nhuộm tóc,650000\n",
        encoding="utf-8",
    )
    ws2 = load_business_workspace(b2, cache_dir=c2, force_rebuild=True)
    k2 = build_workspace_knowledge(ws2)

    q_a2a = "Thống kê tổng doanh thu theo tên đầy đủ của từng kỹ thuật viên?"
    sql_a2a = (
        "SELECT COALESCE(t.ho_ten, p.tho) AS ky_thuat_vien, ROUND_HALF_UP(SUM(p.tien), 0) AS tong_doanh_thu\n"
        "FROM phieu_dv p\n"
        "LEFT JOIN ds_ktv t ON NORM_VN(p.tho) = NORM_VN(t.biet_danh)\n"
        "GROUP BY COALESCE(t.ho_ten, p.tho)\n"
        "ORDER BY tong_doanh_thu DESC;"
    )
    r2a = execute_sql_safe(ws2.open_connection, sql_a2a, valid_tables=k2.valid_tables)
    assert r2a.ok and r2a.row_count == 2
    sp, up = _emit_sft("ARCH2_NICKNAME_JOIN", "nickname_fk_join", "arch_spa", q_a2a, "2026-04-10", k2, {"status": "ok", "sql": sql_a2a})
    dpo_rows.append({
        "id": "DPO_ARCH2_FALSE_ABSTAIN",
        "category": "join_vs_false_abstain",
        "business_id": "arch_spa",
        "system": sp,
        "prompt": up,
        "chosen": json.dumps({"status": "ok", "sql": sql_a2a}, ensure_ascii=False),
        "rejected": json.dumps({"status": "unanswerable", "reason": "Bảng phieu_dv không có cột ho_ten của kỹ thuật viên."}, ensure_ascii=False),
    })

    q_a2b = "Liệt kê các khách hàng và tổng tiền làm dịch vụ (giữ cả khách vãng lai chưa lưu danh bạ)"
    sql_a2b = (
        "SELECT COALESCE(k.ho_ten, p.khach) AS khach_hang, ROUND_HALF_UP(SUM(p.tien), 0) AS tong_tien\n"
        "FROM phieu_dv p\n"
        "LEFT JOIN khach_quen k ON NORM_VN(p.khach) = NORM_VN(k.ten_goi)\n"
        "GROUP BY COALESCE(k.ho_ten, p.khach)\n"
        "ORDER BY tong_tien DESC;"
    )
    r2b = execute_sql_safe(ws2.open_connection, sql_a2b, valid_tables=k2.valid_tables)
    assert r2b.ok and r2b.row_count == 3
    sp, up = _emit_sft("ARCH2_LEFT_JOIN_COALESCE", "optional_directory_left_join", "arch_spa", q_a2b, "2026-04-10", k2, {"status": "ok", "sql": sql_a2b})
    bad_inner = "SELECT k.ho_ten, SUM(p.tien) AS tong_tien FROM phieu_dv p JOIN khach_quen k ON p.khach = k.ten_goi GROUP BY k.ho_ten;"
    dpo_rows.append({
        "id": "DPO_ARCH2_INNER_DROP",
        "category": "left_join_preservation",
        "business_id": "arch_spa",
        "system": sp,
        "prompt": up,
        "chosen": json.dumps({"status": "ok", "sql": sql_a2b}, ensure_ascii=False),
        "rejected": json.dumps({"status": "ok", "sql": bad_inner}, ensure_ascii=False),
    })

    # Archetype 3: Rental + Phone leading-0 restoration + LEFT JOIN
    b3 = tmp_dir / "arch_thuedo"
    c3 = tmp_dir / "cache_thuedo"
    b3.mkdir(parents=True, exist_ok=True)
    (b3 / "danh_ba.csv").write_text("ho_ten,sdt\nLê Bảo Ngọc,389112233\n", encoding="utf-8")
    (b3 / "lich_thue.csv").write_text(
        "ma_do,sdt,ten_khach,ngay_nhan,tien_thue\n"
        "AO01,0389112233,,2026-05-02,1200000\n"
        "AO01,0911223344,Đỗ Minh Quân,2026-05-04,1200000\n",
        encoding="utf-8",
    )
    ws3 = load_business_workspace(b3, cache_dir=c3, force_rebuild=True)
    k3 = build_workspace_knowledge(ws3)
    q_a3 = "Từ 01/05/2026 đến 07/05/2026 có những khách nào thuê mã AO01?"
    sql_a3 = (
        "SELECT COALESCE(db.ho_ten, lt.ten_khach, lt.sdt) AS khach_hang, ROUND_HALF_UP(SUM(lt.tien_thue), 0) AS tien_thue\n"
        "FROM lich_thue lt\n"
        "LEFT JOIN danh_ba db ON lt.sdt = db.sdt\n"
        "WHERE lt.ma_do = 'AO01' AND lt.ngay_nhan BETWEEN '2026-05-01' AND '2026-05-07'\n"
        "GROUP BY khach_hang\n"
        "ORDER BY tien_thue DESC, khach_hang ASC;"
    )
    r3 = execute_sql_safe(ws3.open_connection, sql_a3, valid_tables=k3.valid_tables)
    assert r3.ok and r3.row_count == 2
    _emit_sft("ARCH3_PHONE_LEFT_JOIN", "phone_left_join", "arch_thuedo", q_a3, "2026-05-10", k3, {"status": "ok", "sql": sql_a3})

    # Archetype 4: Compound cell amounts -> Python Sandbox
    b4 = tmp_dir / "arch_compound"
    c4 = tmp_dir / "cache_compound"
    b4.mkdir(parents=True, exist_ok=True)
    (b4 / "so_chi.csv").write_text(
        "ngay,hang_muc,so_tien\n"
        "2026-06-01,Đi chợ + Ăn trưa,320k + 150000\n"
        '2026-06-02,Tiền điện,"1,2tr"\n'
        "2026-06-03,Văn phòng phẩm,450k\n",
        encoding="utf-8",
    )
    ws4 = load_business_workspace(b4, cache_dir=c4, force_rebuild=True)
    k4 = build_workspace_knowledge(ws4)
    q_a4 = "Tổng tiền chi trong tháng 6/2026 là bao nhiêu?"
    py_a4 = (
        "df = query_df(\"SELECT so_tien FROM so_chi WHERE substr(ngay, 1, 7) = '2026-06'\")\n"
        "tot = sum(sum_compound_vn_nums(v) or 0.0 for v in df['so_tien'])\n"
        "result = round_half_up(tot, 0)"
    )
    r4 = execute_python_safe(ws4.open_connection, py_a4, as_of_date="2026-06-15", valid_tables=k4.valid_tables)
    assert r4.ok and r4.rows and int(r4.rows[0][0]) == 2120000
    sp, up = _emit_sft("ARCH4_COMPOUND_PYTHON", "python_sandbox_compound", "arch_compound", q_a4, "2026-06-15", k4, {"status": "ok", "python": py_a4})
    dpo_rows.append({
        "id": "DPO_ARCH4_PYTHON_VS_SQL",
        "category": "python_sandbox_preference",
        "business_id": "arch_compound",
        "system": sp,
        "prompt": up,
        "chosen": json.dumps({"status": "ok", "python": py_a4}, ensure_ascii=False),
        "rejected": json.dumps({"status": "ok", "sql": "SELECT SUM(CAST(so_tien AS REAL)) FROM so_chi WHERE substr(ngay, 1, 7) = '2026-06';"}, ensure_ascii=False),
    })

    # Archetype 5: Wide attendance matrix & FIFO debt -> Python Sandbox
    b5 = tmp_dir / "arch_wide"
    c5 = tmp_dir / "cache_wide"
    b5.mkdir(parents=True, exist_ok=True)
    (b5 / "cham_cong.csv").write_text(
        "nhan_vien,ngay_1,ngay_2,ngay_3,ngay_4,ngay_5\n"
        "Nguyễn An,1,1,0.5,1,0\n"
        "Trần Bình,1,0,1,1,1\n",
        encoding="utf-8",
    )
    ws5 = load_business_workspace(b5, cache_dir=c5, force_rebuild=True)
    k5 = build_workspace_knowledge(ws5)
    q_a5 = "Ai có tổng số ngày công cao nhất và tổng công là bao nhiêu?"
    py_a5 = (
        "df = query_df(\"SELECT * FROM cham_cong\")\n"
        "day_cols = [c for c in df.columns if c.startswith('ngay_')]\n"
        "df['tong_cong'] = df[day_cols].apply(pd.to_numeric, errors='coerce').fillna(0).sum(axis=1)\n"
        "df = df[['nhan_vien', 'tong_cong']].sort_values(['tong_cong', 'nhan_vien'], ascending=[False, True])\n"
        "result = df"
    )
    r5 = execute_python_safe(ws5.open_connection, py_a5, as_of_date="2026-06-30", valid_tables=k5.valid_tables)
    assert r5.ok and r5.row_count == 2
    _emit_sft("ARCH5_WIDE_MATRIX_PY", "python_sandbox_wide", "arch_wide", q_a5, "2026-06-30", k5, {"status": "ok", "python": py_a5})

    # Pure out-of-scope When2Call examples
    for oos_idx, oos_q in enumerate([
        "Thời tiết hôm nay ở cửa hàng có mưa không?",
        "Giá vàng SJC ngày mai tăng hay giảm?",
        "So sánh doanh thu của shop với đối thủ cùng phố giúp mình.",
    ], 1):
        oos_reason = check_preflight_unanswerable(oos_q, "2026-06-15", k4, classify_expected_type(oos_q)) or "Câu hỏi nằm ngoài phạm vi dữ liệu kinh doanh nội bộ của shop."
        sp, up = _emit_sft(f"ARCH_OOS_{oos_idx}", "unanswerable_oos", "arch_compound", oos_q, "2026-06-15", k4, {"status": "unanswerable", "reason": oos_reason})
        dpo_rows.append({
            "id": f"DPO_OOS_{oos_idx}",
            "category": "unanswerable_vs_hallucination",
            "business_id": "arch_compound",
            "system": sp,
            "prompt": up,
            "chosen": json.dumps({"status": "unanswerable", "reason": oos_reason}, ensure_ascii=False),
            "rejected": json.dumps({"status": "ok", "sql": "SELECT COUNT(*) FROM so_chi;"}, ensure_ascii=False),
        })

    return sft_rows, dpo_rows


def _mine_synthetic_shop_queries(
    ws: BusinessWorkspace,
    know: WorkspaceKnowledge,
    roles: ShopSchemaRoles,
) -> List[Tuple[str, str, str]]:
    """Return programmatic diverse (question, sql, category) pairs grounded directly in this shop's schema."""
    out: List[Tuple[str, str, str]] = []
    if not roles.sales_table or not roles.amount_col:
        return out
    amt_c = roles.amount_col
    as_of = know.data_max_date or "2026-09-01"
    from_s, wheres_s, d_expr, oid_e = _build_sales_from_and_where(roles, None, include_valid_status=True)
    w_s = f"\nWHERE {' AND '.join(wheres_s)}" if wheres_s else ""

    # 1. Extreme comparison + Benchmark above-average specs (rich CTEs)
    q_ext = "Mặt hàng nào có doanh thu cao nhất và thấp nhất trong cửa hàng, chênh lệch bao nhiêu?"
    an_ext = classify_expected_type(q_ext)
    sp_ext = build_extreme_comparison_sql_spec(q_ext, know, an_ext)
    if sp_ext and sp_ext.get("suggested_sql"):
        out.append((q_ext, sp_ext["suggested_sql"], "syn_extreme_pair"))

    q_avg = "Những mặt hàng nào có doanh thu vượt trên mức trung bình của các mặt hàng?"
    an_avg = classify_expected_type(q_avg)
    sp_avg = build_benchmark_average_entity_sql_spec(q_avg, know, an_avg)
    if sp_avg and sp_avg.get("suggested_sql"):
        out.append((q_avg, sp_avg["suggested_sql"], "syn_benchmark_avg"))

    # 2. Group breakdown (%) + Single-category share (%)
    if roles.cat_col or roles.channel_col:
        grp_col = roles.channel_col or roles.cat_col
        grp_tbl = roles.sales_table if (roles.channel_col or not roles.cat_table) else roles.cat_table
        cat_vals = [v for v, _ in (know.categorical_values.get(f"{grp_tbl}.{grp_col}", []) or []) if norm_vn(v) not in ("", "none", "null")][:2]
        from_c, wheres_c, _, _ = _build_sales_from_and_where(roles, None, include_valid_status=True, need_item_join=bool(roles.cat_table and grp_col == roles.cat_col))
        w_c = f"\nWHERE {' AND '.join(wheres_c)}" if wheres_c else ""
        pf = "sp." if (roles.cat_table and grp_col == roles.cat_col) else "f."
        if cat_vals:
            v0 = cat_vals[0]
            noun = "kênh" if grp_col == roles.channel_col else "nhóm"
            q_pct = f"Trong toàn kỳ dữ liệu, {noun} {v0} chiếm bao nhiêu % tổng doanh thu?"
            sql_pct = (
                f"SELECT ROUND_HALF_UP(\n"
                f"  SUM(CASE WHEN NORM_VN({pf}{_qident(grp_col)}) = NORM_VN({v0!r}) THEN f.{_qident(amt_c)} ELSE 0 END) * 100.0 /\n"
                f"  NULLIF(SUM(f.{_qident(amt_c)}), 0),\n"
                f"  2\n) AS ty_trong_pct\nFROM {from_c}{w_c};"
            )
            out.append((q_pct, sql_pct, "syn_single_group_pct"))
        out.append((
            f"Tính tỷ trọng doanh thu (%) theo từng {'kênh bán' if grp_col == roles.channel_col else 'danh mục'}?",
            f"SELECT {pf}{_qident(grp_col)} AS nhom, ROUND_HALF_UP(SUM(f.{_qident(amt_c)}) * 100.0 / NULLIF(SUM(SUM(f.{_qident(amt_c)})) OVER (), 0), 2) AS ty_trong_pct\n"
            f"FROM {from_c}{w_c}\nGROUP BY {pf}{_qident(grp_col)}\nORDER BY ty_trong_pct DESC;",
            "syn_group_share_over",
        ))

    # 3. Teencode variant of monthly revenue / AOV
    if d_expr and len(as_of) >= 7:
        ym = as_of[:7]
        m_i, y_i = int(ym[5:7]), int(ym[:4])
        from_m, wheres_m, _, _ = _build_sales_from_and_where(roles, (f"{ym}-01", as_of), include_valid_status=True)
        w_m = f"\nWHERE {' AND '.join(wheres_m)}" if wheres_m else ""
        out.append((
            f"thang {m_i}/{y_i} dthu tong cong la bnhiu vay",
            f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\nFROM {from_m}{w_m};",
            "syn_teencode_rev",
        ))
        if oid_e:
            out.append((
                f"Giá trị trung bình mỗi đơn hàng trong tháng {m_i:02d}/{y_i} là bao nhiêu?",
                f"SELECT ROUND_HALF_UP(SUM(f.{_qident(amt_c)}) * 1.0 / NULLIF(COUNT(DISTINCT {oid_e}), 0), 0) AS aov\nFROM {from_m}{w_m};",
                "syn_aov_distinct",
            ))

    # 4. Ranking ordinal OFFSET
    if roles.item_name_col or roles.item_table:
        from_i, wheres_i, _, _ = _build_sales_from_and_where(roles, None, include_valid_status=True, need_item_join=bool(roles.item_table))
        ic_e = f"sp.{_qident(roles.item_name_col)}" if roles.item_table else f"f.{_qident(roles.item_name_col)}"
        w_i = f"\nWHERE {' AND '.join(wheres_i)}" if wheres_i else ""
        out.append((
            "Mặt hàng nào có doanh thu cao thứ 2 của cửa hàng?",
            f"SELECT {ic_e} AS ten_hang, ROUND_HALF_UP(SUM(f.{_qident(amt_c)}), 0) AS doanh_thu\n"
            f"FROM {from_i}{w_i}\nGROUP BY {ic_e}\nORDER BY doanh_thu DESC, {ic_e} ASC\nLIMIT 1 OFFSET 1;",
            "syn_ordinal_offset",
        ))

    return out

