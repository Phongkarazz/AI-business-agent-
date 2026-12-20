#!/usr/bin/env python3
"""Prompt-size audit & live/mock agent benchmark harness for Veraxus (Tier 2)."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import types
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.llm.agent_loop import run_agent_stream
from server.llm.client import get_llm_client
from server.llm.prompts import build_sql_prompt, build_sql_prompt_parts
from server.shared.config_store import load_saved_config

BENCHMARK_SUITE: List[Dict[str, Any]] = [
    {"id": "choc_kpi", "source": "demo_chocolate", "category": "simple_kpi", "query": "Tổng doanh thu và tổng số hộp đã bán là bao nhiêu?", "expect_unanswerable": False},
    {"id": "choc_top5", "source": "demo_chocolate", "category": "simple_topn", "query": "Top 5 sản phẩm có doanh thu cao nhất", "expect_unanswerable": False},
    {"id": "choc_join_team", "source": "demo_chocolate", "category": "multi_join", "query": "Doanh thu theo từng đội ngũ (Team) và số lượng nhân viên", "expect_unanswerable": False},
    {"id": "choc_trend_month", "source": "demo_chocolate", "category": "time_trend", "query": "Xu hướng doanh thu theo từng tháng", "expect_unanswerable": False},
    {"id": "choc_geo", "source": "demo_chocolate", "category": "group_by", "query": "So sánh doanh thu theo từng quốc gia (Geo)", "expect_unanswerable": False},
    {"id": "choc_anomaly", "source": "demo_chocolate", "category": "anomaly", "query": "Phát hiện các tháng có doanh thu bất thường", "expect_unanswerable": False},
    {"id": "choc_unans_age", "source": "demo_chocolate", "category": "when2call", "query": "Phân tích doanh thu theo độ tuổi khách hàng", "expect_unanswerable": True},
    {"id": "choc_unans_return", "source": "demo_chocolate", "category": "when2call", "query": "Tỷ lệ hoàn trả đơn hàng theo từng sản phẩm", "expect_unanswerable": True},
    {"id": "ys_kpi", "source": "demo_yen_sao", "category": "simple_kpi", "query": "Tổng doanh thu của cửa hàng là bao nhiêu?", "expect_unanswerable": False},
    {"id": "ys_top5", "source": "demo_yen_sao", "category": "simple_topn", "query": "Top 5 sản phẩm bán chạy nhất theo doanh thu", "expect_unanswerable": False},
    {"id": "ys_channel", "source": "demo_yen_sao", "category": "group_by", "query": "Doanh thu theo từng kênh bán hàng", "expect_unanswerable": False},
    {"id": "ys_unans_age", "source": "demo_yen_sao", "category": "when2call", "query": "Tỷ lệ khách hàng hủy đơn theo độ tuổi", "expect_unanswerable": True},
]


def _resolve_engine(source: str) -> Any:
    return build_demo_engine("yen_sao") if source == "demo_yen_sao" else build_demo_engine("chocolate")


def detect_available_providers() -> Dict[str, Dict[str, Any]]:
    """Detect reachable/configured LLM providers without exposing any secret values."""
    cfg = load_saved_config()
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or cfg.get("api_key_gemini") or ""
    openrouter_key = os.getenv("OPENROUTER_API_KEY") or cfg.get("api_key_openrouter") or ""
    ollama_models: List[str] = []
    ollama_ok = False
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            ollama_models = [str(m.get("name", "")) for m in payload.get("models", []) if m.get("name")]
            ollama_ok = bool(ollama_models)
    except Exception:
        ollama_ok = False

    return {
        "gemini": {
            "available": bool(gemini_key),
            "provider_label": "Gemini (Google)",
            "model": cfg.get("model_name") if cfg.get("provider") == "Gemini (Google)" else "gemini-2.5-flash",
            "status": "configured" if gemini_key else "not verified (missing GEMINI_API_KEY)",
        },
        "openrouter": {
            "available": bool(openrouter_key),
            "provider_label": "OpenRouter",
            "model": cfg.get("custom_openrouter_model") or (cfg.get("model_name") if cfg.get("provider") == "OpenRouter" else "openai/gpt-4o-mini"),
            "base_url": cfg.get("openrouter_base_url") or "https://openrouter.ai/api/v1",
            "status": "configured" if openrouter_key else "not verified (missing OPENROUTER_API_KEY)",
        },
        "ollama": {
            "available": ollama_ok,
            "provider_label": "Ollama (Local AI Offline)",
            "model": (cfg.get("model_name") if cfg.get("model_name") in ollama_models else (ollama_models[0] if ollama_models else "")),
            "base_url": cfg.get("ollama_base_url") or "http://localhost:11434/v1",
            "models": ollama_models,
            "status": f"reachable ({len(ollama_models)} model(s))" if ollama_ok else "not verified (localhost:11434 unreachable)",
        },
    }


def _build_client_for(key: str, info: Dict[str, Any]) -> Tuple[Any, str, str]:
    cfg = load_saved_config()
    if key == "gemini":
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or cfg.get("api_key_gemini") or ""
        return get_llm_client("Gemini (Google)", api_key), "Gemini (Google)", info["model"]
    if key == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY") or cfg.get("api_key_openrouter") or ""
        return get_llm_client("OpenRouter", api_key, info.get("base_url")), "OpenRouter", info["model"]
    if key == "ollama":
        return get_llm_client("Ollama (Local AI Offline)", "ollama", info.get("base_url")), "Ollama (Local AI Offline)", info["model"]
    return _MockOpenAIClient(), "Mock (Synthetic)", "mock-local-v1"


class _MockOpenAIClient:
    """Deterministic zero-network mock client exercising run_agent_stream end-to-end."""

    def __init__(self) -> None:
        self.chat = types.SimpleNamespace(completions=self)

    def create(self, *, messages: List[Dict[str, Any]], stream: bool = False, **_: Any) -> Any:
        if stream:
            return iter([
                types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="Kết quả mock "))]),
                types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="đã sẵn sàng."))]),
            ])
        has_tool_result = any(m.get("role") == "tool" for m in messages)
        if has_tool_result:
            msg = types.SimpleNamespace(content="Mock synthesis complete.", tool_calls=[])
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

        user_msg = next((str(m.get("content", "")) for m in messages if m.get("role") == "user"), "").lower()
        if any(k in user_msg for k in ("độ tuổi", "hoàn trả", "hủy đơn")):
            msg = types.SimpleNamespace(
                content="UNANSWERABLE: Mock refusal — requested column is missing from the schema.",
                tool_calls=[],
            )
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

        sql = "SELECT SUM(Amount) AS TotalSales, SUM(Boxes) AS TotalBoxes FROM sales"
        if "top 5 sản phẩm" in user_msg:
            sql = "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5"
        elif "đội ngũ" in user_msg:
            sql = "SELECT pe.Team, COUNT(DISTINCT pe.SPID) AS EmployeeCount, SUM(s.Amount) AS TotalSales FROM people pe JOIN sales s ON pe.SPID = s.SPID WHERE pe.Team != '' GROUP BY pe.Team ORDER BY TotalSales DESC"
        elif "theo từng tháng" in user_msg:
            sql = "SELECT substr(SaleDate, 1, 7) AS Month, SUM(Amount) AS TotalSales FROM sales GROUP BY Month ORDER BY Month ASC"
        tc = types.SimpleNamespace(
            id="mock_tc_1",
            function=types.SimpleNamespace(name="run_sql_query", arguments=json.dumps({"sql": sql})),
        )
        msg = types.SimpleNamespace(content=None, tool_calls=[tc])
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


def run_prompt_audit() -> List[Dict[str, Any]]:
    """Measure legacy build_sql_prompt() vs compact cache-friendly build_sql_prompt_parts()."""
    report: List[Dict[str, Any]] = []
    for source, q1, q2 in (
        ("demo_chocolate", "Tổng doanh thu và tổng số hộp đã bán là bao nhiêu?", "Top 5 sản phẩm có doanh thu cao nhất"),
        ("demo_yen_sao", "Tổng doanh thu của cửa hàng là bao nhiêu?", "Top 5 sản phẩm bán chạy nhất theo doanh thu"),
    ):
        engine = _resolve_engine(source)
        schema_txt = auto_extract_schema(engine)
        legacy = build_sql_prompt(schema_txt, "SQLite", q1, lang="vi")
        sys1, usr1 = build_sql_prompt_parts(schema_txt, "SQLite", q1, lang="vi", compact=True)
        sys2, _ = build_sql_prompt_parts(schema_txt, "SQLite", q2, lang="vi", compact=True)
        total_new = len(sys1) + len(usr1)
        reduction_pct = round((1.0 - (total_new / max(len(legacy), 1))) * 100.0, 1)
        report.append({
            "source": source,
            "schema_chars": len(schema_txt),
            "legacy_chars": len(legacy),
            "legacy_est_tokens": len(legacy) // 4,
            "system_chars": len(sys1),
            "user_chars": len(usr1),
            "compact_total_chars": total_new,
            "compact_est_tokens": total_new // 4,
            "reduction_pct": reduction_pct,
            "system_static_across_queries": sys1 == sys2,
        })
    return report


def run_benchmark_for_provider(key: str, client: Any, provider_label: str, model: str, limit: Optional[int]) -> List[Dict[str, Any]]:
    items = BENCHMARK_SUITE[:limit] if limit else BENCHMARK_SUITE
    engines: Dict[str, Tuple[Any, str]] = {}
    rows: List[Dict[str, Any]] = []
    for item in items:
        src = item["source"]
        if src not in engines:
            eng = _resolve_engine(src)
            engines[src] = (eng, auto_extract_schema(eng))
        eng, schema_txt = engines[src]

        t0 = time.perf_counter()
        first_event_ms: Optional[float] = None
        first_token_ms: Optional[float] = None
        data_ready_ms: Optional[float] = None
        tool_calls = 0
        sql_ok = False
        row_count = 0
        text_buf: List[str] = []
        mode = "unknown"
        err_msg = ""
        try:
            for ev in run_agent_stream(
                user_query=item["query"],
                client=client,
                provider=provider_label,
                model_name=model,
                engine=eng,
                schema_context=schema_txt,
                dialect="SQLite",
                lang="vi",
                deadline_seconds=45.0,
            ):
                et = ev.get("type")
                elapsed = (time.perf_counter() - t0) * 1000
                if first_event_ms is None and et in ("step_start", "tool_call", "data_ready", "token"):
                    first_event_ms = round(elapsed, 1)
                if et == "token" and first_token_ms is None:
                    first_token_ms = round(elapsed, 1)
                if et == "tool_call":
                    tool_calls += 1
                elif et == "data_ready":
                    if data_ready_ms is None:
                        data_ready_ms = round(elapsed, 1)
                    sql_ok = True
                    row_count = int(ev.get("row_count") or 0)
                elif et == "token":
                    text_buf.append(str(ev.get("text") or ""))
                elif et == "error":
                    err_msg = str(ev.get("message") or ev.get("code") or "error")
                elif et == "done":
                    meta = ev.get("result_meta") or {}
                    mode = str(meta.get("mode") or meta.get("agent_mode") or "stream")
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"

        total_ms = round((time.perf_counter() - t0) * 1000, 1)
        joined = "".join(text_buf).lower()
        refused = ("unanswerable" in joined) or ("không có cột" in joined) or ("không tồn tại" in joined) or (not sql_ok and item["expect_unanswerable"])
        rows.append({
            "provider": key,
            "model": model,
            "id": item["id"],
            "category": item["category"],
            "expect_unanswerable": item["expect_unanswerable"],
            "first_event_ms": first_event_ms,
            "first_token_ms": first_token_ms,
            "ttft_ms": first_token_ms,
            "data_ready_ms": data_ready_ms,
            "total_ms": total_ms,
            "tool_calls": tool_calls,
            "mode": mode,
            "sql_ok": sql_ok,
            "row_count": row_count,
            "refused_correctly": (refused if item["expect_unanswerable"] else None),
            "error": err_msg,
        })
    return rows


def _print_summary(prompt_audit: List[Dict[str, Any]], providers: Dict[str, Dict[str, Any]], results: List[Dict[str, Any]], is_mock: bool) -> None:
    print("\n## Prompt Size Audit (Path B)")
    print("| Source | Legacy chars (~tok) | System chars | User chars | Total chars (~tok) | Reduction | Static Prefix |")
    print("|---|---:|---:|---:|---:|---:|---|")
    for p in prompt_audit:
        print(f"| {p['source']} | {p['legacy_chars']} ({p['legacy_est_tokens']}) | {p['system_chars']} | {p['user_chars']} | {p['compact_total_chars']} ({p['compact_est_tokens']}) | -{p['reduction_pct']}% | {p['system_static_across_queries']} |")

    print("\n## Live Provider Availability")
    for k, v in providers.items():
        print(f"- **{k}**: {v['status']}")

    if results:
        label = "MOCK (synthetic, not live LLM)" if is_mock else "Live Benchmark"
        print(f"\n## {label} Results")
        print("| Provider | ID | Category | Event ms | Token ms | Data ms | Total ms | Tools | SQL OK | Rows | Refusal OK | Error |")
        print("|---|---|---|---:|---:|---:|---:|---:|---|---:|---|---|")
        for r in results:
            print(f"| {r['provider']} | {r['id']} | {r['category']} | {r['first_event_ms']} | {r['first_token_ms']} | {r['data_ready_ms']} | {r['total_ms']} | {r['tool_calls']} | {r['sql_ok']} | {r['row_count']} | {r['refused_correctly']} | {r['error']} |")


def main() -> int:
    parser = argparse.ArgumentParser(description="Veraxus Tier 2 Prompt Audit & Agent Benchmark")
    parser.add_argument("--provider", choices=["auto", "gemini", "openrouter", "ollama", "mock"], default="auto")
    parser.add_argument("--model", default="", help="Optional model name override for the selected provider")
    parser.add_argument("--prompt-audit", action="store_true", help="Run prompt size comparison (always included)")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of benchmark queries")
    parser.add_argument("--output", default=str(_REPO_ROOT / ".runtime" / "benchmark_results.json"))
    args = parser.parse_args()

    prompt_audit = run_prompt_audit()
    providers = detect_available_providers()
    results: List[Dict[str, Any]] = []
    targets: List[str] = []

    if args.provider == "mock":
        targets = ["mock"]
    elif args.provider == "auto":
        targets = [k for k, v in providers.items() if v.get("available")]
    elif providers.get(args.provider, {}).get("available"):
        targets = [args.provider]
    else:
        print(f"[INFO] Provider '{args.provider}' is not verified ({providers.get(args.provider, {}).get('status')}).")

    for key in targets:
        client, prov_label, model = _build_client_for(key, providers.get(key, {}))
        if args.model.strip():
            model = args.model.strip()
        results.extend(run_benchmark_for_provider(key, client, prov_label, model, args.limit))

    out_path = pathlib.Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "mode": "mock_synthetic" if args.provider == "mock" else ("live" if results else "audit_only"),
        "providers": providers,
        "prompt_audit": prompt_audit,
        "results": results,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _print_summary(prompt_audit, providers, results, is_mock=(args.provider == "mock"))
    print(f"\nSaved report -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
