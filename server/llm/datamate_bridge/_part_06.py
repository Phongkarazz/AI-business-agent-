from __future__ import annotations
from server.llm.datamate_bridge._imports import *  # noqa: F401,F403

def _format_answer_banner(
    formatted: Optional[Dict[str, Any]],
    analysis: QuestionAnalysis,
    lang: str,
    sql_res: Optional[SQLExecutionResult] = None,
    df: Optional[pd.DataFrame] = None,
) -> Optional[str]:
    if not formatted or "answer" not in formatted:
        return None
    ptype = formatted.get("type")
    ans = formatted.get("answer")
    is_en = lang == "en"

    if getattr(analysis, "extreme_comparison", None) is not None and df is not None and len(df) >= 2:
        rank_rx = re.compile(r"(?:nhom_?xep_?hang|nhóm\s*xếp\s*hạng|rank_?group|rankgroup)", re.IGNORECASE)
        diff_rx = re.compile(r"(?:chenh_?lech|chênh\s*lệch|spread|gap|diff|difference)", re.IGNORECASE)
        id_rx = re.compile(r"^(?:ma_|id$|rn_|row_?num)|_id$", re.IGNORECASE)
        ent_col = next(
            (c for c in df.columns if not rank_rx.search(str(c)) and not pd.api.types.is_numeric_dtype(df[c]) and not id_rx.search(str(c))),
            df.columns[0],
        )
        num_cands = [
            c for c in df.columns
            if c != ent_col and not rank_rx.search(str(c)) and not diff_rx.search(str(c))
            and not id_rx.search(str(c)) and pd.to_numeric(df[c], errors="coerce").notna().any()
        ]
        if num_cands:
            m_col = num_cands[0]
            s_vals = pd.to_numeric(df[m_col], errors="coerce").dropna()
            if len(s_vals) >= 2:
                top_idx = s_vals.idxmax()
                bot_idx = s_vals.idxmin()
                top_ent = str(df.loc[top_idx, ent_col]).strip()
                bot_ent = str(df.loc[bot_idx, ent_col]).strip()
                top_v = float(s_vals.loc[top_idx])
                bot_v = float(s_vals.loc[bot_idx])
                diff_v = top_v - bot_v

                is_vnd = is_vnd_context_dataframe(df, str(m_col))
                m_low = str(m_col).lower()
                is_usd = (not is_vnd) and (
                    "$" in m_low
                    or any(k in m_low for k in ("salary", "amount", "sales", "revenue", "cost", "budget", "profit"))
                )

                def _fmt_bval(v: float) -> str:
                    if is_vnd:
                        if abs(v) >= 100 or abs(v - round(v)) < 1e-4:
                            return f"{int(round(v)):,}".replace(",", ".") + " VNĐ"
                        return f"{v:,.2f} VNĐ"
                    if is_usd:
                        return f"${int(round(v)):,}" if abs(v - round(v)) < 1e-4 else f"${v:,.2f}"
                    return f"{int(round(v)):,}".replace(",", ".") if abs(v - round(v)) < 1e-4 else f"{v:,.2f}"

                top_fmt = _fmt_bval(top_v)
                bot_fmt = _fmt_bval(bot_v)
                diff_fmt = _fmt_bval(diff_v)
                ratio_str = f" (gấp {top_v / bot_v:.1f}x)" if (bot_v > 0 and top_v >= bot_v) else ""
                if is_en:
                    ratio_en = f" ({top_v / bot_v:.1f}x)" if (bot_v > 0 and top_v >= bot_v) else ""
                    return (
                        f"💡 **Verified Comparison:** Highest: **{top_ent}** (**{top_fmt}**) • "
                        f"Lowest: **{bot_ent}** (**{bot_fmt}**) • Difference: **{diff_fmt}**{ratio_en}"
                    )
                return (
                    f"💡 **Kết quả kiểm định chuẩn:** Cao nhất: **{top_ent}** (**{top_fmt}**) • "
                    f"Thấp nhất: **{bot_ent}** (**{bot_fmt}**) • Chênh lệch: **{diff_fmt}**{ratio_str}"
                )

    def _find_banner_num_idx(sres: SQLExecutionResult) -> Optional[int]:
        sample_rows = sres.rows[:10]
        valid_idxs = [
            idx
            for idx in range(1, len(sres.columns))
            if not re.search(r"^(?:ma_|id$|rn_|row_?num)|_id$", str(sres.columns[idx]), re.I)
            and all(
                r and r[0] is not None and len(r) > idx
                and isinstance(r[idx], (int, float))
                and not isinstance(r[idx], bool)
                for r in sample_rows
            )
        ]
        if not valid_idxs:
            return None
        if analysis.money_like and len(valid_idxs) > 1:
            money_idx = next(
                (
                    idx
                    for idx in valid_idxs
                    if re.search(
                        r"(?:doanh_?thu|thanh_?tien|tong_?tien|tien|no|luong|gia|revenue|amount|sales|profit)",
                        str(sres.columns[idx]),
                        re.I,
                    )
                ),
                None,
            )
            if money_idx is not None:
                return money_idx
        return valid_idxs[0]

    if (
        sql_res is not None
        and sql_res.ok
        and len(sql_res.rows) == 1
        and len(sql_res.columns) >= 2
        and ptype in ("string", "date", "table", "list")
        and not analysis.is_list_unit_pair
    ):
        row0 = sql_res.rows[0]
        ent_val = row0[0]
        num_idx_1 = _find_banner_num_idx(sql_res)
        if ent_val is not None and num_idx_1 is not None:
            from server.shared.column_labels import format_col_title

            metric_val = row0[num_idx_1]
            raw_col = str(sql_res.columns[num_idx_1])
            col_title = format_col_title(raw_col) if not is_en else raw_col
            col_title_clean = re.sub(r"\s*\(\$\)\s*", "", col_title).strip()
            col_low = raw_col.lower()
            is_money_col = analysis.money_like or any(
                k in col_low for k in ("doanh_thu", "thanh_tien", "tong_tien", "tien", "no", "luong", "gia", "revenue", "amount", "sales")
            )
            num_str = (
                f"{int(round(float(metric_val))):,}".replace(",", ".")
                if (is_money_col or float(metric_val).is_integer())
                else f"{float(metric_val):,.2f}"
            )
            unit = " VNĐ" if (is_money_col and not is_en) else ""
            if not is_en:
                return f"💡 **Kết quả kiểm định chuẩn:** **{ent_val}** — **{col_title_clean}: {num_str}{unit}**"
            return f"💡 **Verified Result:** **{ent_val}** — **{col_title_clean}: {num_str}**"

    if ptype == "number" and isinstance(ans, (int, float)):
        num_str = f"{int(ans):,}".replace(",", ".") if (analysis.money_like or float(ans).is_integer()) else f"{ans:,.2f}"
        unit = " VNĐ" if (analysis.money_like and not is_en) else ""
        return f"💡 **Kết quả kiểm định chuẩn:** **{num_str}{unit}**" if not is_en else f"💡 **Verified Result:** **{num_str}**"
    if ptype == "percent" and isinstance(ans, (int, float)):
        return f"💡 **Tỷ lệ kiểm định chuẩn:** **{ans:.2f}%**" if not is_en else f"💡 **Verified Percentage:** **{ans:.2f}%**"
    if ptype == "date":
        return f"💡 **Mốc thời gian kiểm định chuẩn:** **{ans}**" if not is_en else f"💡 **Verified Date:** **{ans}**"
    if ptype == "boolean":
        lbl = ("Có (True)" if ans else "Không (False)") if not is_en else ("Yes (True)" if ans else "No (False)")
        return f"💡 **Kết quả kiểm định:** **{lbl}**" if not is_en else f"💡 **Verified Answer:** **{lbl}**"
    if ptype == "string":
        return f"💡 **Kết quả kiểm định chuẩn:** **{ans}**" if not is_en else f"💡 **Verified Result:** **{ans}**"
    if ptype == "list" and isinstance(ans, list):
        if (
            sql_res is not None
            and sql_res.ok
            and len(sql_res.rows) >= 2
            and len(sql_res.columns) >= 2
            and not analysis.is_list_unit_pair
        ):
            num_idx = _find_banner_num_idx(sql_res)
            if num_idx is not None:
                raw_col = str(sql_res.columns[num_idx]).lower()
                is_money_col = analysis.money_like or any(
                    k in raw_col for k in ("doanh_thu", "thanh_tien", "tong_tien", "tien", "no", "luong", "gia", "revenue", "amount", "sales")
                )
                unit = " VNĐ" if (is_money_col and not is_en) else ""
                paired_items: List[str] = []
                for r in sql_res.rows[:10]:
                    mv = float(r[num_idx])
                    m_str = (
                        f"{int(round(mv)):,}".replace(",", ".")
                        if (is_money_col or mv.is_integer())
                        else f"{mv:,.2f}"
                    )
                    paired_items.append(f"**{r[0]}** (**{m_str}{unit}**)")
                items_joined = ", ".join(paired_items)
                return (
                    f"💡 **Danh sách kiểm định chuẩn:** {items_joined}"
                    if not is_en
                    else f"💡 **Verified List:** {items_joined}"
                )
        items = ", ".join(str(x) for x in ans[:10])
        return f"💡 **Danh sách kiểm định chuẩn:** {items}" if not is_en else f"💡 **Verified List:** {items}"
    return None


def _governance_notice(title_vi: str, title_en: str, detail: str, lang: str) -> str:
    prefix = f"🛡️ **{title_en if lang == 'en' else title_vi}:** "
    return f"{prefix}{detail}"


def run_datamate_enhanced_turn(
    user_query: str,
    client: Any,
    provider: str,
    model_name: str,
    knowledge: WorkspaceKnowledge,
    enable_self_check: bool = True,
    enable_auto_insights: bool = True,
    status_callback: Optional[Callable[[str], None]] = None,
    lang: str = "vi",
    as_of_date: Optional[str] = None,
    insights_fn: Optional[Callable[..., str]] = None,
    asked_queries: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Execute a question against a DataMate WorkspaceKnowledge using full Stage-1 guardrails:
    Vietnamese teencode/temporal normalization, unanswerable preflight, JSON SQL generation,
    semantic SQL verification & auto-repair, and Veraxus charts/insights integration.
    """
    t_start = time.time()
    as_of = resolve_interactive_as_of_date(knowledge, as_of_date)
    result: Dict[str, Any] = {
        "query": user_query,
        "lang": lang,
        "df": None,
        "sql": None,
        "logs": [f"📅 Mốc tham chiếu hôm nay (as_of_date): {as_of} (dữ liệu: {knowledge.data_min_date or '?'} .. {knowledge.data_max_date or '?'})"],
        "attempts": 0,
        "error": None,
        "explanation": None,
        "anomalies_info": None,
        "insights": None,
        "followups": [],
        "plan": None,
        "evaluator": None,
        "is_datamate_turn": True,
        "agent_trace": {
            "plan": {
                "complexity": "DATAMATE_VERIFIED",
                "subtasks": ["Normalize & Temporal", "Schema & Preflight", "Semantic SQL Audit"],
            },
            "schema_linking": {"selected_tables": list(knowledge.valid_tables)},
            "router": None,
            "planner": None,
            "executor": None,
            "evaluator": None,
        },
    }

    effective_query, retraction_note = resolve_conversational_retraction(user_query)
    if retraction_note:
        result["logs"].append(f"✂️ [Retraction] {retraction_note}")

    analysis = classify_expected_type(effective_query)
    windows, temp_summary, bounded, prior_start = extract_temporal_context(effective_query, as_of, None)
    analysis.temporal_windows = windows
    analysis.temporal_summary = temp_summary
    analysis.bounded_period = bounded
    analysis.prior_needed_start = prior_start

    result["agent_trace"]["router"] = {
        "complexity": "datamate-verified",
        "intent": analysis.expected_type,
        "bounded_period": list(bounded) if bounded else None,
        "time_horizon": f"as_of={as_of}",
    }
    result["logs"].append(f"🧭 [DataMate Classifier] Kiểu kỳ vọng: `{analysis.expected_type}` | Thời gian: {bounded or 'mở rộng'}")

    # 1. Deterministic Preflight Unanswerable Check (Zero Hallucination)
    if status_callback:
        status_callback("🛡️ [DataMate Guard] Kiểm tra khả năng trả lời trên lược đồ & khoảng ngày dữ liệu...")

    preflight_reason = check_preflight_unanswerable(effective_query, as_of, knowledge, analysis)
    if preflight_reason:
        result["logs"].append(f"🛡️ [Preflight Blocked] {preflight_reason}")
        result["explanation"] = _governance_notice(
            "Dữ liệu không đủ thông tin để trả lời chính xác",
            "Insufficient data to answer reliably",
            preflight_reason,
            lang,
        )
        result["followups"] = build_datamate_suggested_questions(
            knowledge, lang=lang, user_query=user_query, asked_queries=asked_queries
        )
        result["evaluator"] = {
            "verdict": "UNANSWERABLE_BLOCKED",
            "score": 100,
            "critique": preflight_reason,
        }
        result["agent_trace"]["evaluator"] = result["evaluator"]
        return result

    # 2. Ground entities, deterministic micro-probes & build DataMate SQL/Python prompt
    entities = ground_query_entities(effective_query, knowledge, max_matches=12)
    if entities:
        result["logs"].append("🎯 [Entity Grounding] " + ", ".join(f"{t}.{c}={v!r}" for t, c, v in entities[:6]))

    dt_cols = tuple(getattr(knowledge, "datetime_columns", ()) or ())
    probe_ctx = run_deterministic_probes(effective_query, knowledge, entities)
    prefer_py = should_prefer_python_sandbox(effective_query, knowledge)

    backend = VeraxusClientLLMBackend(client=client, provider=provider, model_name=model_name)
    max_retries = 3 if enable_self_check else 1
    dm_agent = DataMateAgent(
        backend=backend,
        config=AgentConfig(
            max_sql_retries=max_retries,
            enable_preflight_unanswerable=False,
            enable_llm_formatter_fallback=False,
            enable_python_sandbox=True,
            use_json_mode=True,
            sql_max_tokens=640,
        ),
    )

    effective_temp_summary = format_effective_temporal_summary(temp_summary, as_of, analysis)
    sys_p, usr_p = dm_agent._build_sql_prompt(
        question=effective_query,
        as_of_date=as_of,
        knowledge=knowledge,
        analysis=analysis,
        temporal_summary=temp_summary,
        entity_matches=entities,
        probe_context=probe_ctx,
        prefer_python=prefer_py,
        retraction_note=retraction_note,
    )

    prompt_to_send = usr_p
    last_sql_text = ""
    last_res: Optional[SQLExecutionResult] = None
    last_sem_msg = ""

    def _try_extreme_fallback(trigger_reason: str) -> Optional[Tuple[SQLExecutionResult, str, bool, str]]:
        spec: Optional[Dict[str, Any]] = None
        fb_tag = "Extreme Comparison Fallback"
        if getattr(analysis, "extreme_comparison", None) is not None:
            spec = build_extreme_comparison_sql_spec(effective_query, knowledge, analysis)
        elif extract_benchmark_average_entity_intent(effective_query) is not None:
            spec = build_benchmark_average_entity_sql_spec(effective_query, knowledge, analysis)
            fb_tag = "Benchmark Average Entity Fallback"
        else:
            spec = build_entity_and_metric_listing_sql_spec(effective_query, knowledge, analysis, entities)
            if spec is not None:
                fb_tag = "Entity + Metric Fallback"
            else:
                spec = build_catalog_listing_sql_spec(effective_query, knowledge, analysis, entities)
                if spec is not None:
                    fb_tag = "Catalog Listing Fallback"
                else:
                    spec = build_time_series_or_period_ranking_sql_spec(effective_query, knowledge, analysis, entities)
                    if spec is not None:
                        fb_tag = "Time Series / Peak Period Fallback"
        if not spec or not spec.get("suggested_sql"):
            return None
        fb_sql = spec["suggested_sql"]
        fb_res = execute_sql_safe(
            knowledge.workspace.open_connection,
            fb_sql,
            valid_tables=knowledge.valid_tables,
            datetime_columns=dt_cols,
            max_rows=500,
            timeout_seconds=8.0,
        )
        if not fb_res.ok or fb_res.row_count < 1:
            return None
        fb_ok, fb_msg, _ = verify_sql_semantics(
            fb_res.sql or fb_sql, fb_res, effective_query, knowledge, analysis, entity_matches=entities
        )
        if not fb_ok:
            return None
        result["logs"].append(
            f"🛡️ [{fb_tag}] {trigger_reason} — tự động chuyển sang truy vấn chuẩn."
        )
        return fb_res, (fb_res.sql or fb_sql), fb_ok, fb_msg
    return _sp_run_datamate_enhanced_turn_s2(**{**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}})

