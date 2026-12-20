from __future__ import annotations

import json
import pathlib
import tempfile
import types
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from server.api.app import create_app
from server.database.demo_data import build_demo_engine
from server.database.schema import auto_extract_schema
from server.database.session_store import (
    append_turn,
    create_session,
    delete_session,
    get_session,
    list_sessions,
)
from server.llm.prompts import build_sql_prompt_parts
from server.llm.query_state import (
    extract_query_state,
    is_followup_query,
    rewrite_followup_query,
)


class _RecordingOpenAIClient:
    def __init__(self) -> None:
        self.chat = types.SimpleNamespace(completions=self)
        self.seen_messages: list[list[dict]] = []

    def create(self, *, messages: list[dict], stream: bool = False, **_: object):
        if stream:
            return iter([
                types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content="OK"))]),
            ])
        self.seen_messages.append(list(messages))
        has_tool_result = any(m.get("role") == "tool" for m in messages)
        if has_tool_result:
            msg = types.SimpleNamespace(content="Done.", tool_calls=[])
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
        tc = types.SimpleNamespace(
            id="tc_1",
            function=types.SimpleNamespace(
                name="run_sql_query",
                arguments=json.dumps(
                    {
                        "sql": (
                            "SELECT pr.Product, SUM(s.Amount) AS TotalSales "
                            "FROM sales s JOIN products pr ON s.PID = pr.PID "
                            "GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5"
                        )
                    }
                ),
            ),
        )
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=None, tool_calls=[tc]))])


class TestQueryStateAndSessions(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = build_demo_engine("chocolate")
        cls.schema = auto_extract_schema(cls.engine)
        cls.turn1 = {
            "query": "Top 5 sản phẩm có doanh thu cao nhất",
            "sql": (
                "SELECT pr.Product, SUM(s.Amount) AS TotalSales "
                "FROM sales s JOIN products pr ON s.PID = pr.PID "
                "GROUP BY pr.Product ORDER BY TotalSales DESC LIMIT 5"
            ),
            "columns": ["Product", "TotalSales"],
            "row_count": 5,
        }

    def test_extract_query_state_and_followup_detection(self) -> None:
        state = extract_query_state([self.turn1])
        self.assertIsNotNone(state)
        assert state is not None
        self.assertEqual(state["tables"], ["sales", "products"])
        self.assertEqual(state["group_by"], "pr.Product")
        self.assertEqual(state["order_by"], "TotalSales DESC")
        self.assertEqual(state["limit"], 5)

        self.assertTrue(is_followup_query("Riêng khu vực APAC thì sao?", state))
        self.assertTrue(is_followup_query("Filter to Europe only", state))
        self.assertFalse(is_followup_query("Top 10 nhân viên có doanh thu cao nhất", state))
        self.assertFalse(is_followup_query("Tổng doanh thu toàn công ty", state))

    def test_rewrite_and_prompt_parts_keep_system_prompt_static(self) -> None:
        state = extract_query_state([self.turn1])
        eff_q, state_blk = rewrite_followup_query("Riêng khu vực APAC thì sao?", state, lang="vi")
        self.assertIn("Top 5 sản phẩm", eff_q)
        self.assertIn("APAC", eff_q)
        self.assertIn("LIMIT bắt buộc giữ: 5", state_blk)
        self.assertIn("GROUP BY bắt buộc giữ: pr.Product", state_blk)

        sys_plain, _ = build_sql_prompt_parts(self.schema, "SQLite", "Riêng khu vực APAC thì sao?", lang="vi")
        sys_hist, usr_hist = build_sql_prompt_parts(
            self.schema, "SQLite", "Riêng khu vực APAC thì sao?", lang="vi", chat_history=[self.turn1]
        )
        self.assertEqual(sys_plain, sys_hist)
        self.assertIn("STRUCTURED QUERY STATE" if "STRUCTURED" in usr_hist else "TRẠNG THÁI TRUY VẤN CÓ CẤU TRÚC", usr_hist)
        self.assertIn("LIMIT bắt buộc giữ: 5", usr_hist)

    def test_session_store_crud_and_state_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = str(pathlib.Path(tmp) / "mem.db")
            created = create_session(source="demo_chocolate", db_path=db)
            sid = created["session_id"]
            self.assertEqual(created["turn_count"], 0)

            updated = append_turn(sid, self.turn1, source="demo_chocolate", db_path=db)
            self.assertEqual(updated["turn_count"], 1)
            self.assertEqual(updated["query_state"]["limit"], 5)
            self.assertEqual(updated["query_state"]["tables"], ["sales", "products"])

            listed = list_sessions(limit=10, source="demo_chocolate", db_path=db)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["session_id"], sid)

            loaded = get_session(sid, db_path=db)
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["turns"][0]["query"], self.turn1["query"])

            self.assertTrue(delete_session(sid, db_path=db))
            self.assertIsNone(get_session(sid, db_path=db))

    def test_api_sessions_and_sse_autopersist(self) -> None:
        mock_client = _RecordingOpenAIClient()
        tc = TestClient(create_app())
        with tempfile.TemporaryDirectory() as tmp:
            tmp_db = str(pathlib.Path(tmp) / "api_mem.db")
            with patch("server.database.session_store.DEFAULT_SESSION_DB_PATH", tmp_db):
                r_create = tc.post("/api/v1/sessions", json={"source": "demo_chocolate", "title": ""})
                self.assertEqual(r_create.status_code, 200)
                sid = r_create.json()["session_id"]

                with patch("server.api.services._resolve_llm_client", return_value=(mock_client, "OpenRouter", "openai/gpt-4o-mini")):
                    r_t1 = tc.post(
                        "/api/v1/query/stream",
                        json={
                            "question": "Top 5 sản phẩm có doanh thu cao nhất",
                            "source": "demo_chocolate",
                            "lang": "vi",
                            "session_id": sid,
                        },
                    )
                    self.assertEqual(r_t1.status_code, 200)
                    self.assertIn('"type": "done"', r_t1.text)

                    r_get = tc.get(f"/api/v1/sessions/{sid}")
                    self.assertEqual(r_get.status_code, 200)
                    self.assertEqual(r_get.json()["turn_count"], 1)
                    self.assertEqual(r_get.json()["query_state"]["limit"], 5)

                    # Turn 2 omits `history`, relying on server-side checkpointed session_id
                    r_t2 = tc.post(
                        "/api/v1/query/stream",
                        json={
                            "question": "Riêng khu vực APAC thì sao?",
                            "source": "demo_chocolate",
                            "lang": "vi",
                            "session_id": sid,
                        },
                    )
                    self.assertEqual(r_t2.status_code, 200)
                    self.assertIn('"type": "done"', r_t2.text)

                    t2_msgs = mock_client.seen_messages[2]
                    self.assertEqual([m["role"] for m in t2_msgs[:4]], ["system", "user", "assistant", "user"])
                    self.assertIn("LIMIT bắt buộc giữ: 5", t2_msgs[3]["content"])

                r_del = tc.delete(f"/api/v1/sessions/{sid}")
                self.assertEqual(r_del.status_code, 200)
                self.assertTrue(r_del.json()["deleted"])


if __name__ == "__main__":
    unittest.main()
