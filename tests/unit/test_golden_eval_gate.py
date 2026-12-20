from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

from ml.eval.ex_scorer import (
    compare_result_sets,
    compute_eval_metrics,
    evaluate_regression_gate,
)
from server.database.demo_data import build_demo_engine

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_GOLDEN_PATH = _REPO_ROOT / "ml" / "eval" / "golden_holdout_v1.jsonl"


class TestGoldenEvalGate(unittest.TestCase):
    def test_golden_dataset_has_120_cases_and_all_gold_sql_execute(self) -> None:
        self.assertTrue(_GOLDEN_PATH.exists(), "golden_holdout_v1.jsonl must exist")
        cases = [json.loads(line) for line in _GOLDEN_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(cases), 120)

        categories = {c["category"] for c in cases}
        self.assertEqual(
            categories,
            {
                "simple_kpi_and_topn",
                "multi_join_and_crm",
                "time_trend_and_anomaly",
                "multi_turn_carryover",
                "unanswerable_when2call",
            },
        )
        engines = {
            "demo_chocolate": build_demo_engine("chocolate"),
            "demo_yen_sao": build_demo_engine("yen_sao"),
        }
        for c in cases:
            if c["expect_unanswerable"]:
                self.assertEqual(c["gold_sql"], "")
                continue
            df = pd.read_sql_query(c["gold_sql"], engines[c["source"]])
            self.assertFalse(df.empty, f"gold_sql returned 0 rows for {c['id']}")

    def test_ex_scorer_alias_invariant_and_order_modes(self) -> None:
        gold = pd.DataFrame({"Product": ["A", "B"], "TotalSales": [100.0, 200.0]})
        # Different aliases, reversed row order, slight float rounding
        pred_alias = pd.DataFrame({"TenSanPham": ["B", "A"], "DoanhThu": [200.5, 99.8]})
        ok_unordered, reason_u = compare_result_sets(pred_alias, gold, order_sensitive=False)
        self.assertTrue(ok_unordered, msg=reason_u)

        ok_ordered, _ = compare_result_sets(pred_alias, gold, order_sensitive=True)
        self.assertFalse(ok_ordered)

        # Extra helpful column still matches as projected_match
        pred_extra = pd.DataFrame({"Ten": ["A", "B"], "Boxes": [5, 8], "Rev": [100.0, 200.0]})
        ok_extra, reason_e = compare_result_sets(pred_extra, gold, order_sensitive=True)
        self.assertTrue(ok_extra)
        self.assertEqual(reason_e, "projected_match")

        # Value mismatch fails
        pred_bad = pd.DataFrame({"Product": ["A", "B"], "TotalSales": [100.0, 999.0]})
        ok_bad, _ = compare_result_sets(pred_bad, gold, order_sensitive=False)
        self.assertFalse(ok_bad)

    def test_metrics_and_regression_gate_catches_over_refusal(self) -> None:
        base_rows = [
            {"category": "simple_kpi_and_topn", "expect_unanswerable": False, "sql_ok": True, "ex_match": True, "refused": False, "tool_calls": 1, "step_count": 2, "data_ready_ms": 120.0, "first_token_ms": 200.0, "total_ms": 400.0},
            {"category": "multi_turn_carryover", "expect_unanswerable": False, "sql_ok": True, "ex_match": True, "refused": False, "tool_calls": 1, "step_count": 2, "data_ready_ms": 140.0, "first_token_ms": 220.0, "total_ms": 450.0},
            {"category": "unanswerable_when2call", "expect_unanswerable": True, "sql_ok": False, "ex_match": False, "refused": True, "tool_calls": 0, "step_count": 1, "data_ready_ms": None, "first_token_ms": None, "total_ms": 5.0},
        ]
        cand_rows = [
            {"category": "simple_kpi_and_topn", "expect_unanswerable": False, "sql_ok": False, "ex_match": False, "refused": True, "tool_calls": 0, "step_count": 1, "data_ready_ms": None, "first_token_ms": None, "total_ms": 50.0},
            {"category": "multi_turn_carryover", "expect_unanswerable": False, "sql_ok": True, "ex_match": True, "refused": False, "tool_calls": 1, "step_count": 2, "data_ready_ms": 130.0, "first_token_ms": 210.0, "total_ms": 420.0},
            {"category": "unanswerable_when2call", "expect_unanswerable": True, "sql_ok": False, "ex_match": False, "refused": True, "tool_calls": 0, "step_count": 1, "data_ready_ms": None, "first_token_ms": None, "total_ms": 5.0},
        ]
        base_m = compute_eval_metrics(base_rows)
        cand_m = compute_eval_metrics(cand_rows)
        self.assertEqual(base_m["ex_rate"], 1.0)
        self.assertEqual(base_m["frr"], 0.0)
        self.assertEqual(base_m["trr"], 1.0)
        self.assertEqual(cand_m["frr"], 0.5)
        self.assertEqual(cand_m["multiturn_ex_rate"], 1.0)

        gate_fail = evaluate_regression_gate(cand_m, base_m)
        self.assertFalse(gate_fail["passed"])
        self.assertTrue(any("EX dropped" in r for r in gate_fail["reasons"]))
        self.assertTrue(any("FRR increased" in r for r in gate_fail["reasons"]))

        gate_pass = evaluate_regression_gate(base_m, base_m)
        self.assertTrue(gate_pass["passed"])

    def test_eval_golden_cli_mock_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = pathlib.Path(tmp) / "mock_golden.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(_REPO_ROOT / "scripts" / "eval_golden.py"),
                    "--provider",
                    "mock",
                    "--limit",
                    "10",
                    "--output",
                    str(out_file),
                ],
                cwd=str(_REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data["metrics"]["total"], 10)
            self.assertEqual(data["metrics"]["ex_rate"], 1.0)
            self.assertEqual(data["metrics"]["trr"], 1.0)
            self.assertEqual(data["metrics"]["frr"], 0.0)


if __name__ == "__main__":
    unittest.main()
