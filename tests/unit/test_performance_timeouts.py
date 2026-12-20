"""Unit tests for LLM/DB timeout guards, single-layer retries, and SQL builder safety."""

from __future__ import annotations

import unittest
from sqlalchemy import create_engine

from server.engine.llm_backend import LLMConfig
from server.engine.sql_builder import build_insert, build_select as dm_build_select, quote_ident as dm_quote
from server.database.query_runner import read_sql_capped
from server.database.sql_builder import build_select as db_build_select, quote_ident as db_quote
from server.llm.client import get_llm_client


class TestPerformanceAndTimeoutGuards(unittest.TestCase):
    def test_ollama_client_has_bounded_timeout_and_zero_sdk_retries(self) -> None:
        client = get_llm_client("Ollama (Local AI Offline)", "ollama")
        self.assertIsNotNone(client.timeout)
        self.assertLessEqual(float(client.timeout), 45.0)
        self.assertEqual(client.max_retries, 0)

    def test_openrouter_client_has_bounded_timeout_and_zero_sdk_retries(self) -> None:
        client = get_llm_client("OpenRouter", "sk-or-v1-test-dummy-key")
        self.assertLessEqual(float(client.timeout), 40.0)
        self.assertEqual(client.max_retries, 0)

    def test_qwen_client_has_bounded_timeout_and_zero_sdk_retries(self) -> None:
        client = get_llm_client("Qwen (Alibaba Cloud)", "sk-test-dummy-key")
        self.assertLessEqual(float(client.timeout), 40.0)
        self.assertEqual(client.max_retries, 0)

    def test_datamate_llm_config_defaults_are_bounded(self) -> None:
        cfg = LLMConfig()
        self.assertLessEqual(cfg.timeout, 45.0)
        self.assertLessEqual(cfg.max_retries, 2)

    def test_sqlite_query_runner_enforces_hard_timeout(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        runaway_sql = (
            "WITH RECURSIVE cnt(x) AS ("
            "SELECT 1 UNION ALL SELECT x + 1 FROM cnt WHERE x < 50000000"
            ") SELECT COUNT(*) FROM cnt"
        )
        with self.assertRaises(Exception):
            read_sql_capped(runaway_sql, engine, cap=10, timeout_seconds=0.1)

    def test_sql_builders_quote_and_validate_identifiers(self) -> None:
        self.assertEqual(dm_quote('bad"tbl'), '"bad""tbl"')
        self.assertEqual(db_quote("bad`tbl", is_sqlite=False), "`bad``tbl`")
        self.assertEqual(
            dm_build_select('"orders"', "COUNT(*)", where_expr='"status" = ?', limit_expr=5),
            'SELECT COUNT(*) FROM "orders" WHERE "status" = ? LIMIT 5',
        )
        self.assertEqual(build_insert("orders", 2), 'INSERT INTO "orders" VALUES (?, ?)')
        self.assertEqual(
            db_build_select("`orders`", "*", limit_expr=":row_limit"),
            "SELECT * FROM `orders` LIMIT :row_limit",
        )
        with self.assertRaises(ValueError):
            dm_quote("")

    def test_gemini_504_deadline_exceeded_falls_back_to_flash_lite(self) -> None:
        from types import SimpleNamespace
        from server.llm.client import call_llm

        called_models = []

        class _FakeModels:
            def generate_content(self, *, model, contents, config=None):
                called_models.append(model)
                if model == "gemini-3.7-flash":
                    raise RuntimeError("504 DEADLINE_EXCEEDED. {'error': {'code': 504, 'status': 'DEADLINE_EXCEEDED'}}")
                return SimpleNamespace(text="SELECT 1;")

        fake_client = SimpleNamespace(models=_FakeModels())
        res, err = call_llm(fake_client, "Gemini (Google)", "gemini-3.7-flash", "Top 10 products")
        self.assertIsNone(err)
        self.assertEqual(res, "SELECT 1;")
        self.assertIn("gemini-3.7-flash", called_models)
        self.assertIn("gemini-3.5-flash-lite", called_models)


if __name__ == "__main__":
    unittest.main()
