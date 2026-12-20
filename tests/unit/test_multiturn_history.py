from __future__ import annotations

import json
import types
import unittest
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

from server.api.app import create_app
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.llm.agent_loop import run_agent_stream
from server.llm.history import (
    build_openai_history_messages,
    format_history_block,
    normalize_chat_history,
)
from server.llm.prompts import build_sql_prompt_parts


class _RecordingOpenAIClient:
    def __init__(self) -> None:
        self.chat = types.SimpleNamespace(completions=self)
        self.seen_messages: list[list[dict]] = []

    def create(self, *, messages: list[dict], stream: bool = False, **_: object):
        if stream:
            return iter([
                types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="Done."))]),
            ])
        self.seen_messages.append(list(messages))
        has_tool_result = any(m.get("role") == "tool" for m in messages)
        if has_tool_result:
            msg = types.SimpleNamespace(content="Summary ok.", tool_calls=[])
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
        tc = types.SimpleNamespace(
            id="tc_1",
            function=types.SimpleNamespace(
                name="run_sql_query",
                arguments=json.dumps({"sql": "SELECT SUM(Amount) AS TotalSales FROM sales"}),
            ),
        )
        msg = types.SimpleNamespace(content=None, tool_calls=[tc])
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


class TestMultiturnHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = build_demo_engine("chocolate")
        cls.schema = auto_extract_schema(cls.engine)

    def test_normalize_handles_streamlit_df_and_api_dtos_and_bounds(self) -> None:
        df = pd.DataFrame({"Product": ["A", "B", "C"], "TotalSales": [10, 20, 30]})
        raw = [
            {"query": "", "sql": "SELECT 1"},
            {"query": "Turn 1", "sql": "SELECT   *  FROM sales", "df": df, "explanation": "First answer"},
            {"question": "Turn 2", "columns": [f"c{i}" for i in range(12)], "row_count": 7, "summary": "API dto"},
            {"query": "Turn 3", "sql": "SELECT 3"},
        ]
        norm = normalize_chat_history(raw, max_turns=2)
        self.assertEqual(len(norm), 2)
        self.assertEqual(norm[0]["query"], "Turn 2")
        self.assertEqual(len(norm[0]["columns"]), 8)
        self.assertEqual(norm[0]["row_count"], 7)
        self.assertEqual(norm[1]["query"], "Turn 3")

        norm_df = normalize_chat_history([raw[1]], max_turns=4)
        self.assertEqual(norm_df[0]["columns"], ["Product", "TotalSales"])
        self.assertEqual(norm_df[0]["row_count"], 3)
        self.assertEqual(norm_df[0]["sql"], "SELECT * FROM sales")

    def test_format_history_block_respects_max_chars_and_language(self) -> None:
        turns = [
            {"query": f"Question {i} " + ("x" * 180), "sql": "SELECT SUM(Amount) FROM sales", "row_count": i}
            for i in range(1, 5)
        ]
        blk_vi = format_history_block(turns, lang="vi", max_turns=4, max_chars=520)
        blk_en = format_history_block(turns, lang="en", max_turns=4, max_chars=520)
        self.assertIn("NGỮ CẢNH HỘI THOẠI GẦN ĐÂY", blk_vi)
        self.assertIn("RECENT CONVERSATION CONTEXT", blk_en)
        self.assertLessEqual(len(blk_vi), 520)
        self.assertLessEqual(len(blk_en), 520)
        self.assertIn("Question 4", blk_en)
        self.assertEqual(format_history_block([]), "")

    def test_build_sql_prompt_parts_keeps_system_prompt_static_with_history(self) -> None:
        history = [
            {
                "query": "Top 5 sản phẩm có doanh thu cao nhất",
                "sql": "SELECT pr.Product, SUM(s.Amount) AS TotalSales FROM sales s JOIN products pr ON s.PID = pr.PID GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5",
                "columns": ["Product", "TotalSales"],
                "row_count": 5,
            }
        ]
        sys_no, usr_no = build_sql_prompt_parts(self.schema, "SQLite", "Riêng khu vực APAC thì sao?", lang="vi")
        sys_yes, usr_yes = build_sql_prompt_parts(
            self.schema, "SQLite", "Riêng khu vực APAC thì sao?", lang="vi", chat_history=history
        )
        self.assertEqual(sys_no, sys_yes)
        self.assertNotIn("Top 5 sản phẩm", usr_no)
        self.assertIn("Top 5 sản phẩm", usr_yes)
        self.assertIn("SELECT pr.Product", usr_yes)

    def test_native_tool_loop_injects_history_messages(self) -> None:
        client = _RecordingOpenAIClient()
        history = [
            {
                "query": "Tổng doanh thu năm 2021?",
                "sql": "SELECT SUM(Amount) FROM sales WHERE SaleDate LIKE '2021%'",
                "columns": ["TotalSales"],
                "row_count": 1,
                "summary": "2021 revenue returned.",
            }
        ]
        msgs_check = build_openai_history_messages(history)
        self.assertEqual([m["role"] for m in msgs_check], ["user", "assistant"])

        events = list(
            run_agent_stream(
                user_query="Lọc riêng khu vực APAC",
                client=client,
                provider="OpenRouter",
                model_name="openai/gpt-4o-mini",
                engine=self.engine,
                schema_context=self.schema,
                dialect="SQLite",
                lang="vi",
                chat_history=history,
            )
        )
        self.assertTrue(any(e.get("type") == "done" for e in events))
        self.assertTrue(client.seen_messages)
        first_call = client.seen_messages[0]
        self.assertEqual([m["role"] for m in first_call[:4]], ["system", "user", "assistant", "user"])
        self.assertIn("Tổng doanh thu năm 2021", first_call[1]["content"])
        self.assertIn("SELECT SUM(Amount)", first_call[2]["content"])
        self.assertIn("APAC", first_call[3]["content"])

    def test_sse_endpoint_accepts_history_payload(self) -> None:
        mock_client = _RecordingOpenAIClient()
        tc = TestClient(create_app())
        payload = {
            "question": "Lọc riêng khu vực APAC",
            "source": "demo_chocolate",
            "lang": "vi",
            "provider": "OpenRouter",
            "model_name": "openai/gpt-4o-mini",
            "history": [
                {
                    "query": "Tổng doanh thu?",
                    "sql": "SELECT SUM(Amount) AS TotalSales FROM sales",
                    "columns": ["TotalSales"],
                    "row_count": 1,
                    "summary": "Total sales computed.",
                }
            ],
        }
        with patch("server.api.services._resolve_llm_client", return_value=(mock_client, "OpenRouter", "openai/gpt-4o-mini")):
            resp = tc.post("/api/v1/query/stream", json=payload)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp.headers.get("content-type", ""))
        self.assertIn('"type": "done"', resp.text)
        self.assertTrue(mock_client.seen_messages)
        self.assertEqual(mock_client.seen_messages[0][1]["role"], "user")
        self.assertIn("Tổng doanh thu?", mock_client.seen_messages[0][1]["content"])


if __name__ == "__main__":
    unittest.main()
