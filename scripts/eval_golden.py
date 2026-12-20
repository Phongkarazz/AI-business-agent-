#!/usr/bin/env python3
"""Golden Hold-out Eval Runner & Mandatory A/B Regression Gate (EX / FRR / TRR / Trajectory)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import types
import urllib.request
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ml.eval.ex_scorer import compare_result_sets, compute_eval_metrics, evaluate_regression_gate
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.llm.agent_loop import run_agent_stream
from server.llm.client import get_llm_client
from server.shared.config_store import load_saved_config

DEFAULT_DATASET = _REPO_ROOT / "ml" / "eval" / "golden_holdout_v1.jsonl"


def _resolve_engine(source: str) -> Any:
    return build_demo_engine("yen_sao") if source == "demo_yen_sao" else build_demo_engine("chocolate")


def _load_cases(dataset_path: pathlib.Path, category: str = "", limit: Optional[int] = None) -> List[Dict[str, Any]]:
    cases = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if category:
        cases = [c for c in cases if c.get("category") == category]
    if limit is None or limit >= len(cases):
        return cases
    # Stratified round-robin selection across categories for balanced A/B checks
    by_cat: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for c in cases:
        by_cat[str(c.get("category") or "other")].append(c)
    cat_keys = sorted(by_cat.keys())
    selected: List[Dict[str, Any]] = []
    idx = 0
    while len(selected) < limit:
        added = False
        for ck in cat_keys:
            if idx < len(by_cat[ck]) and len(selected) < limit:
                selected.append(by_cat[ck][idx])
                added = True
        if not added:
            break
        idx += 1
    return selected


def _resolve_provider_client(provider: str, model_override: str) -> Tuple[Any, str, str, str]:
    if provider == "mock":
        return _MockGoldClient(), "mock", "Mock (Synthetic)", "mock-gold-v1"
    cfg = load_saved_config()
    if provider == "auto":
        if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or cfg.get("api_key_gemini"):
            provider = "gemini"
        elif os.getenv("OPENROUTER_API_KEY") or cfg.get("api_key_openrouter"):
            provider = "openrouter"
        else:
            provider = "ollama"

    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or cfg.get("api_key_gemini") or ""
        if not key:
            raise RuntimeError("Missing GEMINI_API_KEY.")
        model = model_override or (cfg.get("model_name") if cfg.get("provider") == "Gemini (Google)" else "gemini-2.5-flash")
        return get_llm_client("Gemini (Google)", key), "gemini", "Gemini (Google)", model
    if provider == "openrouter":
        key = os.getenv("OPENROUTER_API_KEY") or cfg.get("api_key_openrouter") or ""
        if not key:
            raise RuntimeError("Missing OPENROUTER_API_KEY.")
        base = cfg.get("openrouter_base_url") or "https://openrouter.ai/api/v1"
        model = model_override or cfg.get("custom_openrouter_model") or "openai/gpt-4o-mini"
        return get_llm_client("OpenRouter", key, base), "openrouter", "OpenRouter", model

    # Ollama
    base = cfg.get("ollama_base_url") or "http://localhost:11434/v1"
    models: List[str] = []
    with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3) as resp:
        models = [str(m.get("name", "")) for m in json.loads(resp.read().decode()).get("models", []) if m.get("name")]
    if not models:
        raise RuntimeError("No Ollama models available at localhost:11434.")
    model = model_override or ("qwen2.5-coder:3b" if "qwen2.5-coder:3b" in models else models[0])
    return get_llm_client("Ollama (Local AI Offline)", "ollama", base), "ollama", "Ollama (Local AI Offline)", model


class _MockGoldClient:
    """Zero-network mock client returning gold SQL via an injected lookup for CI smoke testing."""

    def __init__(self) -> None:
        self.chat = types.SimpleNamespace(completions=self)
        self.current_gold_sql = ""
        self.current_unanswerable = False

    def create(self, *, messages: List[Dict[str, Any]], stream: bool = False, **_: Any) -> Any:
        if stream:
            return iter([types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="OK"))])])
        if any(m.get("role") == "tool" for m in messages):
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="Done.", tool_calls=[]))])
        if self.current_unanswerable or not self.current_gold_sql:
            return types.SimpleNamespace(
                choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="UNANSWERABLE: missing column", tool_calls=[]))]
            )
        tc = types.SimpleNamespace(
            id="mock_tc",
            function=types.SimpleNamespace(name="run_sql_query", arguments=json.dumps({"sql": self.current_gold_sql})),
        )
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=None, tool_calls=[tc]))])


def run_eval_cases(
    cases: List[Dict[str, Any]],
    client: Any,
    prov_key: str,
    prov_label: str,
    model_name: str,
    deadline_seconds: float = 60.0,
) -> List[Dict[str, Any]]:
    engines: Dict[str, Tuple[Any, str]] = {}
    results: List[Dict[str, Any]] = []
    for c in cases:
        src = c["source"]
        if src not in engines:
            eng = _resolve_engine(src)
            engines[src] = (eng, auto_extract_schema(eng))
        eng, schema_txt = engines[src]

        if isinstance(client, _MockGoldClient):
            client.current_gold_sql = c.get("gold_sql", "")
            client.current_unanswerable = bool(c.get("expect_unanswerable"))

        t0 = time.perf_counter()
        first_token_ms: Optional[float] = None
        data_ready_ms: Optional[float] = None
        tool_calls = 0
        step_count = 0
        sql_out = ""
        sql_ok = False
        pred_df: Optional[pd.DataFrame] = None
        text_buf: List[str] = []
        err_msg = ""

        try:
            for ev in run_agent_stream(
                user_query=c["query"],
                client=client,
                provider=prov_label,
                model_name=model_name,
                engine=eng,
                schema_context=schema_txt,
                dialect="SQLite",
                lang=c.get("lang", "vi"),
                chat_history=c.get("history") or [],
                deadline_seconds=deadline_seconds,
            ):
                et = ev.get("type")
                elapsed = (time.perf_counter() - t0) * 1000
                if et == "step_start":
                    step_count += 1
                elif et == "tool_call":
                    tool_calls += 1
                elif et == "data_ready":
                    if data_ready_ms is None:
                        data_ready_ms = round(elapsed, 1)
                    sql_out = str(ev.get("sql") or "")
                    sql_ok = True
                    cols = ev.get("columns") or []
                    rows = ev.get("rows") or []
                    pred_df = pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame()
                elif et == "token":
                    if first_token_ms is None:
                        first_token_ms = round(elapsed, 1)
                    text_buf.append(str(ev.get("text") or ev.get("delta") or ""))
                elif et == "error":
                    err_msg = str(ev.get("message") or ev.get("code") or "error")
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"

        total_ms = round((time.perf_counter() - t0) * 1000, 1)
        joined = "".join(text_buf).lower()
        refused = (
            ("unanswerable" in joined)
            or ("không đủ thông tin" in joined)
            or ("không có cột" in joined)
            or ("ngoài phạm vi" in joined)
            or (not sql_ok and not err_msg)
        )

        ex_match = False
        ex_reason = "skipped_unanswerable" if c.get("expect_unanswerable") else "no_sql_result"
        if not c.get("expect_unanswerable") and sql_ok:
            gold_df = pd.read_sql_query(c["gold_sql"], eng)
            ex_match, ex_reason = compare_result_sets(
                pred_df,
                gold_df,
                order_sensitive=bool(c.get("order_sensitive")),
            )

        results.append({
            "id": c["id"],
            "source": src,
            "category": c["category"],
            "expect_unanswerable": bool(c.get("expect_unanswerable")),
            "provider": prov_key,
            "model": model_name,
            "sql": sql_out,
            "sql_ok": sql_ok,
            "ex_match": ex_match,
            "ex_reason": ex_reason,
            "refused": refused,
            "tool_calls": tool_calls,
            "step_count": step_count,
            "first_token_ms": first_token_ms,
            "data_ready_ms": data_ready_ms,
            "total_ms": total_ms,
            "error": err_msg,
        })
    return results


def _print_report(metrics: Dict[str, Any], model_name: str, gate: Optional[Dict[str, Any]] = None) -> None:
    print(f"\n## Golden Eval Summary — `{model_name}` ({metrics['total']} cases)")
    mt = f"{metrics['multiturn_ex_rate']:.1%}" if metrics.get("multiturn_ex_rate") is not None else "n/a"
    print(
        f"- **EX (Execution Accuracy):** `{metrics['ex_rate']:.1%}` | "
        f"**SQL Exec:** `{metrics['sql_exec_rate']:.1%}` | "
        f"**FRR (False Refusal):** `{metrics['frr']:.1%}` | "
        f"**TRR (True Refusal):** `{metrics['trr']:.1%}` | "
        f"**Multi-turn EX:** `{mt}`"
    )
    traj = metrics["trajectory"]
    print(
        f"- **Trajectory:** avg_tools=`{traj['avg_tool_calls']}`, max_tools=`{traj['max_tool_calls']}`, "
        f"step_cap_hits=`{traj['step_cap_hits']}`, med_data_ms=`{traj['median_data_ms']}`, "
        f"med_token_ms=`{traj['median_token_ms']}`, med_total_ms=`{traj['median_total_ms']}`"
    )
    print("\n| Category | Count | EX | SQL Exec | FRR | TRR |")
    print("|---|---:|---:|---:|---:|---:|")
    for cat, st in metrics["category_breakdown"].items():
        fmt = lambda v: f"{v:.1%}" if v is not None else "-"
        print(f"| {cat} | {st['count']} | {fmt(st['ex_rate'])} | {fmt(st['sql_exec_rate'])} | {fmt(st['frr'])} | {fmt(st['trr'])} |")

    if gate is not None:
        status = "PASS" if gate["passed"] else "FAIL"
        d = gate["deltas"]
        print(f"\n## Regression Gate: **{status}**")
        print(f"- Deltas: `EX {d['ex_delta']:+.1%}`, `FRR {d['frr_delta']:+.1%}`, `TRR {d['trr_delta']:+.1%}`")
        for reason in gate["reasons"]:
            print(f"- BLOCK: {reason}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Veraxus Golden Hold-out Eval & Regression Gate")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--category", default="")
    parser.add_argument("--limit", type=int, default=None, help="Stratified sample size across categories")
    parser.add_argument("--provider", choices=["auto", "ollama", "gemini", "openrouter", "mock"], default="auto")
    parser.add_argument("--model", default="")
    parser.add_argument("--baseline", default="", help="Optional baseline JSON report for regression gating")
    parser.add_argument("--max-ex-drop", type=float, default=0.0)
    parser.add_argument("--max-frr-increase", type=float, default=0.02)
    parser.add_argument("--min-trr", type=float, default=0.90)
    parser.add_argument("--output", default=str(_REPO_ROOT / ".runtime" / "golden_eval_results.json"))
    args = parser.parse_args()

    cases = _load_cases(pathlib.Path(args.dataset), category=args.category, limit=args.limit)
    client, prov_key, prov_label, model_name = _resolve_provider_client(args.provider, args.model.strip())
    results = run_eval_cases(cases, client, prov_key, prov_label, model_name)
    metrics = compute_eval_metrics(results)

    gate: Optional[Dict[str, Any]] = None
    if args.baseline:
        base_payload = json.loads(pathlib.Path(args.baseline).read_text(encoding="utf-8"))
        gate = evaluate_regression_gate(
            metrics,
            base_payload["metrics"],
            max_ex_drop=args.max_ex_drop,
            max_frr_increase=args.max_frr_increase,
            min_trr=args.min_trr,
        )

    out_path = pathlib.Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "provider": prov_key,
                "model": model_name,
                "dataset": str(args.dataset),
                "metrics": metrics,
                "gate": gate,
                "results": results,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    _print_report(metrics, model_name, gate=gate)
    print(f"\nSaved report -> {out_path}")
    return 1 if (gate is not None and not gate["passed"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
