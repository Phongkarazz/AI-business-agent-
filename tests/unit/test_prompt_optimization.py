from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.llm.prompts import build_sql_prompt, build_sql_prompt_parts

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


class TestPromptOptimization(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.choc_engine = build_demo_engine("chocolate")
        cls.choc_schema = auto_extract_schema(cls.choc_engine)

    def test_system_prompt_is_static_across_queries(self) -> None:
        sys1, _ = build_sql_prompt_parts(
            self.choc_schema,
            "SQLite",
            "Tổng doanh thu và tổng số hộp đã bán là bao nhiêu?",
            lang="vi",
            compact=True,
        )
        sys2, _ = build_sql_prompt_parts(
            self.choc_schema,
            "SQLite",
            "Top 5 sản phẩm có doanh thu cao nhất",
            lang="vi",
            compact=True,
        )
        self.assertEqual(sys1, sys2)
        self.assertTrue(len(sys1) > 200)

    def test_compact_prompt_significantly_smaller_than_legacy(self) -> None:
        query = "Tổng doanh thu theo từng quốc gia"
        legacy = build_sql_prompt(self.choc_schema, "SQLite", query, lang="vi")
        sys_p, usr_p = build_sql_prompt_parts(self.choc_schema, "SQLite", query, lang="vi", compact=True)
        total_compact = len(sys_p) + len(usr_p)
        ratio = total_compact / max(len(legacy), 1)
        self.assertLess(
            ratio,
            0.45,
            f"Expected compact prompt < 45% of legacy, got {ratio:.1%} ({total_compact} vs {len(legacy)} chars)",
        )

    def test_unanswerable_guardrail_preserved_vi_and_en(self) -> None:
        sys_vi, _ = build_sql_prompt_parts(self.choc_schema, "SQLite", "Doanh thu theo độ tuổi", lang="vi")
        sys_en, _ = build_sql_prompt_parts(self.choc_schema, "SQLite", "Revenue by age", lang="en")
        self.assertIn("UNANSWERABLE:", sys_vi)
        self.assertIn("UNANSWERABLE:", sys_en)

    def test_crm_query_retains_cartesian_join_rules(self) -> None:
        crm_schema = (
            self.choc_schema
            + "\nTable crm_tickets (TicketID, CustomerID, CustomerType, Channel, Type, Status, "
            "CreatedAt, FirstReplyMinutes, FullResolveHours, SPID, GeoID)\n"
        )
        cross_q = "So sánh doanh thu bán hàng (sales) và số lượng ticket lỗi (bug) theo quốc gia trong năm 2023"
        _, usr_p = build_sql_prompt_parts(crm_schema, "SQLite", cross_q, lang="vi", compact=True)
        self.assertTrue(
            ("SalesAgg" in usr_p) or ("TicketAgg" in usr_p) or ("crm_tickets" in usr_p),
            "Expected CRM / Cartesian-join protection rules in user_prompt for cross-CRM query.",
        )

    def test_legacy_build_sql_prompt_unchanged(self) -> None:
        legacy = build_sql_prompt(self.choc_schema, "SQLite", "Top 5 sản phẩm", lang="vi")
        self.assertIn("UNANSWERABLE:", legacy)
        self.assertIn("SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ", legacy)

    def test_benchmark_script_mock_and_prompt_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = pathlib.Path(tmp) / "bench.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(_REPO_ROOT / "scripts" / "benchmark_agent.py"),
                    "--provider",
                    "mock",
                    "--limit",
                    "4",
                    "--output",
                    str(out_file),
                ],
                cwd=str(_REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")
            self.assertTrue(out_file.exists())
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data.get("mode"), "mock_synthetic")
            self.assertEqual(len(data.get("prompt_audit", [])), 2)
            self.assertEqual(len(data.get("results", [])), 4)
            self.assertTrue(all(r.get("sql_ok") for r in data["results"]))
            self.assertTrue(all("first_token_ms" in r and "first_event_ms" in r for r in data["results"]))

    def test_evaluator_flags_null_aggregate_instead_of_missing_metric(self) -> None:
        import pandas as pd
        from server.llm.evaluator import evaluate_execution

        df_null = pd.DataFrame({"DoanhThu": [None]})
        ev = evaluate_execution(
            user_query="Tổng doanh thu của cửa hàng là bao nhiêu?",
            sql_query="SELECT SUM(tong_tien) AS DoanhThu FROM don_hang WHERE trang_thai = 'Đã giao'",
            df=df_null,
            schema_context="Table don_hang (tong_tien, trang_thai)",
            lang="vi",
        )
        detail = str((ev.get("criteria") or {}).get("semantic_alignment", {}).get("detail", ""))
        self.assertFalse(ev["criteria"]["semantic_alignment"]["passed"])
        self.assertIn("NULL", detail)
        self.assertNotIn("chỉ trả về 1 cột tên đối tượng", detail)


if __name__ == "__main__":
    unittest.main()
