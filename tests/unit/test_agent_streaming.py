"""Unit tests for JSON-safe events, AgentToolbox, call_llm_stream fallback, and native tool-calling loop."""

from __future__ import annotations

import datetime as dt
import json
import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

from server.llm.agent_loop import run_agent_stream, should_use_native_tool_loop
from server.llm.events import format_sse_event, json_safe
from server.llm.streaming import call_llm_stream
from server.llm.tools import AgentToolbox


class TestEventsAndStreaming(unittest.TestCase):
    def test_json_safe_handles_nan_inf_decimal_timestamp_numpy(self) -> None:
        raw = {
            "nan": float("nan"),
            "inf": float("inf"),
            "dec": Decimal("12.34"),
            "ts": pd.Timestamp("2026-05-01 10:30:00"),
            "date": dt.date(2026, 5, 1),
            "np_int": np.int64(42),
            "np_float": np.float64(3.5),
            "raw_bytes": b"hello",
        }
        safe = json_safe(raw)
        self.assertIsNone(safe["nan"])
        self.assertIsNone(safe["inf"])
        self.assertEqual(safe["dec"], 12.34)
        self.assertEqual(safe["ts"], "2026-05-01T10:30:00")
        self.assertEqual(safe["date"], "2026-05-01")
        self.assertEqual(safe["np_int"], 42)
        self.assertEqual(safe["np_float"], 3.5)
        self.assertEqual(safe["raw_bytes"], "hello")
        sse = format_sse_event({"type": "data_ready", **raw})
        self.assertTrue(sse.startswith("event: data_ready\ndata: "))
        parsed = json.loads(sse.split("data: ", 1)[1].strip())
        self.assertIsNone(parsed["nan"])

    def test_call_llm_stream_falls_back_before_first_token(self) -> None:
        class _BrokenCompletions:
            def create(self, **kwargs):
                raise RuntimeError("504 DEADLINE_EXCEEDED")

        fake_client = SimpleNamespace(
            base_url="https://openrouter.ai/api/v1",
            chat=SimpleNamespace(completions=_BrokenCompletions()),
        )
        with patch("server.llm.streaming.call_llm", return_value=("Fallback insight text", None)) as mock_call:
            chunks = list(
                call_llm_stream(
                    fake_client,
                    "OpenRouter",
                    "deepseek/deepseek-chat",
                    "Summarize revenue",
                )
            )
        self.assertEqual("".join(chunks), "Fallback insight text")
        mock_call.assert_called_once()


class TestAgentToolboxAndLoop(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        with self.engine.begin() as conn:
            conn.execute(text("CREATE TABLE products (id INTEGER, name TEXT, revenue REAL)"))
            conn.execute(
                text(
                    "INSERT INTO products VALUES "
                    "(1, 'Espresso', 120000), (2, 'Latte', 250000), (3, 'Matcha', 180000)"
                )
            )

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_toolbox_list_describe_sql_and_readonly_block(self) -> None:
        tb = AgentToolbox(engine=self.engine, dialect="SQLite", user_query="Top products", lang="en")
        listed = tb.dispatch("list_tables")
        self.assertTrue(listed["ok"])
        self.assertEqual(listed["table_count"], 1)

        desc = tb.dispatch("describe_table", {"table_name": "products"})
        self.assertTrue(desc["ok"])
        self.assertEqual(len(desc["columns"]), 3)
        self.assertEqual(len(desc["sample_rows"]), 3)

        blocked = tb.dispatch("run_sql_query", {"sql": "DROP TABLE products"})
        self.assertFalse(blocked["ok"])

        queried = tb.dispatch("run_sql_query", {"sql": "SELECT name, revenue FROM products ORDER BY revenue DESC"})
        self.assertTrue(queried["ok"])
        self.assertEqual(queried["row_count"], 3)

        anom = tb.dispatch("analyze_anomalies")
        self.assertTrue(anom["ok"])

    def test_should_use_native_tool_loop_hybrid_routing(self) -> None:
        fake_client = SimpleNamespace(chat=SimpleNamespace(completions=object()))
        self.assertFalse(should_use_native_tool_loop("Ollama (Local AI Offline)", "qwen2.5-coder:3b", fake_client))
        self.assertTrue(should_use_native_tool_loop("Ollama (Local AI Offline)", "qwen2.5-coder:7b", fake_client))
        self.assertTrue(should_use_native_tool_loop("OpenRouter", "deepseek/deepseek-chat", fake_client))
        self.assertFalse(should_use_native_tool_loop("OpenRouter", "deepseek/deepseek-chat", None))

    def test_native_tool_loop_emits_tool_data_token_done_sequence(self) -> None:
        step = {"n": 0}

        class _FakeCompletions:
            def create(self, **kwargs):
                step["n"] += 1
                if step["n"] == 1:
                    tc = SimpleNamespace(
                        id="call_1",
                        function=SimpleNamespace(
                            name="run_sql_query",
                            arguments=json.dumps({"sql": "SELECT name, revenue FROM products ORDER BY revenue DESC"}),
                        ),
                    )
                    msg = SimpleNamespace(content=None, tool_calls=[tc])
                else:
                    msg = SimpleNamespace(content="Latte leads revenue with 250,000.", tool_calls=[])
                return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

        fake_client = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions()))
        events = list(
            run_agent_stream(
                user_query="Top products by revenue?",
                client=fake_client,
                provider="OpenRouter",
                model_name="deepseek/deepseek-chat",
                engine=self.engine,
                dialect="SQLite",
                lang="en",
            )
        )
        ev_types = [e["type"] for e in events]
        self.assertIn("tool_call", ev_types)
        self.assertIn("tool_result", ev_types)
        self.assertIn("data_ready", ev_types)
        self.assertIn("token", ev_types)
        self.assertEqual(ev_types[-1], "done")
        self.assertLess(ev_types.index("data_ready"), ev_types.index("token"))
        done_ev = events[-1]
        self.assertEqual(done_ev["timings"]["mode"], "native_tool_agent")

    def test_gemini_native_tool_loop_routing_and_events(self) -> None:
        step = {"n": 0}

        class _FakeGeminiModels:
            def generate_content(self, **kwargs):
                step["n"] += 1
                if step["n"] == 1:
                    fc = SimpleNamespace(
                        name="run_sql_query",
                        args={"sql": "SELECT name, revenue FROM products ORDER BY revenue DESC"},
                    )
                    return SimpleNamespace(function_calls=[fc], candidates=[], text="")
                return SimpleNamespace(function_calls=[], candidates=[], text="Latte leads with 250,000.")

            def generate_content_stream(self, **kwargs):
                return iter([SimpleNamespace(text="Latte leads "), SimpleNamespace(text="revenue at 250,000.")])

        fake_gemini = SimpleNamespace(models=_FakeGeminiModels())
        self.assertTrue(should_use_native_tool_loop("Gemini (Google)", "gemini-3.7-flash", fake_gemini))

        events = list(
            run_agent_stream(
                user_query="Top products by revenue?",
                client=fake_gemini,
                provider="Gemini (Google)",
                model_name="gemini-3.7-flash",
                engine=self.engine,
                dialect="SQLite",
                lang="en",
            )
        )
        ev_types = [e["type"] for e in events]
        self.assertIn("tool_call", ev_types)
        self.assertIn("tool_result", ev_types)
        self.assertIn("data_ready", ev_types)
        self.assertIn("token", ev_types)
        self.assertEqual(ev_types[-1], "done")
        self.assertLess(ev_types.index("data_ready"), ev_types.index("token"))
        self.assertEqual(events[-1]["timings"]["mode"], "gemini_native_tool_agent")
        streamed = "".join(e["delta"] for e in events if e["type"] == "token")
        self.assertEqual(streamed, "Latte leads revenue at 250,000.")

    def test_gemini_tool_loop_504_falls_back_to_flash_lite(self) -> None:
        calls: list[str] = []

        class _FlakyGeminiModels:
            def generate_content(self, *, model, **kwargs):
                calls.append(model)
                if model == "gemini-3.7-flash":
                    raise RuntimeError(
                        "504 DEADLINE_EXCEEDED. {'error': {'code': 504, 'message': 'Deadline expired before operation could complete.'}}"
                    )
                if len(calls) == 2:
                    fc = SimpleNamespace(
                        name="run_sql_query",
                        args={"sql": "SELECT name, revenue FROM products ORDER BY revenue DESC"},
                    )
                    return SimpleNamespace(function_calls=[fc], candidates=[], text="")
                return SimpleNamespace(function_calls=[], candidates=[], text="Latte leads with 250,000.")

            def generate_content_stream(self, *, model, **kwargs):
                calls.append(f"stream:{model}")
                return iter([SimpleNamespace(text="Latte leads with 250,000.")])

        fake_gemini = SimpleNamespace(models=_FlakyGeminiModels())
        events = list(
            run_agent_stream(
                user_query="Top products by revenue?",
                client=fake_gemini,
                provider="Gemini (Google)",
                model_name="gemini-3.7-flash",
                engine=self.engine,
                schema_context="Table products (name, revenue)",
                dialect="SQLite",
                lang="en",
            )
        )
        ev_types = [e["type"] for e in events]
        self.assertNotIn("error", ev_types)
        self.assertIn("data_ready", ev_types)
        self.assertEqual(ev_types[-1], "done")
        self.assertEqual(events[-1]["timings"]["model"], "gemini-3.5-flash-lite")
        self.assertIn("gemini-3.7-flash", calls)
        self.assertIn("gemini-3.5-flash-lite", calls)

    def test_gemini_deadline_after_data_ready_does_not_emit_error(self) -> None:
        from unittest.mock import patch

        class _SingleStepGeminiModels:
            def generate_content(self, **kwargs):
                fc = SimpleNamespace(
                    name="run_sql_query",
                    args={"sql": "SELECT name, revenue FROM products ORDER BY revenue DESC"},
                )
                return SimpleNamespace(function_calls=[fc], candidates=[], text="")

            def generate_content_stream(self, **kwargs):
                return iter([SimpleNamespace(text="Done.")])

        fake_gemini = SimpleNamespace(models=_SingleStepGeminiModels())
        ticks = iter([0.0, 0.0, float("inf"), float("inf")])
        with patch("server.llm.gemini_tool_loop.time.monotonic", side_effect=lambda: next(ticks, float("inf"))):
            events = list(
                run_agent_stream(
                    user_query="Top products by revenue?",
                    client=fake_gemini,
                    provider="Gemini (Google)",
                    model_name="gemini-3.7-flash",
                    engine=self.engine,
                    schema_context="Table products (name, revenue)",
                    dialect="SQLite",
                    lang="en",
                    deadline_seconds=45.0,
                )
            )
        ev_types = [e["type"] for e in events]
        self.assertIn("data_ready", ev_types)
        self.assertNotIn("error", ev_types)
        self.assertEqual(ev_types[-1], "done")

    def test_run_python_analysis_uses_execute_python_safe_and_supports_result_df(self) -> None:
        import os
        import sqlite3
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "sandbox_test.db")
            init_conn = sqlite3.connect(db_path)
            init_conn.execute("CREATE TABLE t (a INT, b INT)")
            init_conn.execute("INSERT INTO t VALUES (1, 2)")
            init_conn.commit()
            init_conn.close()

            know = SimpleNamespace(
                workspace=SimpleNamespace(open_connection=lambda: sqlite3.connect(db_path)),
                valid_tables=("t",),
                datetime_columns=(),
            )
            toolbox = AgentToolbox(engine=self.engine, dialect="SQLite", datamate_knowledge=know)

            res_df = toolbox.dispatch(
                "run_python_analysis",
                {"code": "df = query_df('SELECT a, b FROM t')\nresult_df = df"},
            )
            self.assertTrue(res_df["ok"], res_df)
            self.assertEqual(res_df["columns"], ["a", "b"])
            self.assertEqual(res_df["row_count"], 1)

            res_val = toolbox.dispatch(
                "run_python_analysis",
                {"code": "df = query_df('SELECT a, b FROM t')\nresult = df"},
            )
            self.assertTrue(res_val["ok"], res_val)
            self.assertEqual(res_val["columns"], ["a", "b"])
            self.assertEqual(res_val["row_count"], 1)

    def test_dispatch_catches_unexpected_tool_exception(self) -> None:
        from unittest.mock import patch

        toolbox = AgentToolbox(engine=self.engine, dialect="SQLite")
        with patch.object(toolbox, "list_tables", side_effect=RuntimeError("boom")):
            out = toolbox.dispatch("list_tables", {})
        self.assertFalse(out["ok"])
        self.assertIn("RuntimeError: boom", out["error"])


if __name__ == "__main__":
    unittest.main()
