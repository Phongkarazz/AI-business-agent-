"""SQLite persistent conversation session & QueryState checkpointing (.runtime/agent_memory.db)."""

from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from server.llm.history import normalize_chat_history
from server.llm.query_state import extract_query_state

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_SESSION_DB_PATH = str(_REPO_ROOT / ".runtime" / "agent_memory.db")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _resolve_db_path(db_path: Optional[str] = None) -> str:
    target = db_path or DEFAULT_SESSION_DB_PATH
    pathlib.Path(target).parent.mkdir(parents=True, exist_ok=True)
    return target


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(_resolve_db_path(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_sessions (
            session_id TEXT PRIMARY KEY,
            source TEXT NOT NULL DEFAULT 'demo_chocolate',
            title TEXT NOT NULL DEFAULT '',
            query_state_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_session_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            turn_idx INTEGER NOT NULL,
            query TEXT NOT NULL,
            sql TEXT NOT NULL DEFAULT '',
            columns_json TEXT NOT NULL DEFAULT '[]',
            row_count INTEGER NOT NULL DEFAULT 0,
            summary TEXT NOT NULL DEFAULT '',
            full_sql TEXT NOT NULL DEFAULT '',
            full_explanation TEXT NOT NULL DEFAULT '',
            full_insights TEXT NOT NULL DEFAULT '',
            followups_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            FOREIGN KEY(session_id) REFERENCES agent_sessions(session_id) ON DELETE CASCADE
        )
        """
    )
    sess_cols = {
        str(r["name"])
        for r in conn.execute("PRAGMA table_info(agent_sessions)").fetchall()
    }
    for s_col, s_ddl in (
        ("pinned", "INTEGER NOT NULL DEFAULT 0"),
        ("archived", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if s_col not in sess_cols:
            conn.execute(f"ALTER TABLE agent_sessions ADD COLUMN {s_col} {s_ddl}")
    existing_cols = {
        str(r["name"])
        for r in conn.execute("PRAGMA table_info(agent_session_turns)").fetchall()
    }
    for col_name, col_ddl in (
        ("full_sql", "TEXT NOT NULL DEFAULT ''"),
        ("full_explanation", "TEXT NOT NULL DEFAULT ''"),
        ("full_insights", "TEXT NOT NULL DEFAULT ''"),
        ("followups_json", "TEXT NOT NULL DEFAULT '[]'"),
    ):
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE agent_session_turns ADD COLUMN {col_name} {col_ddl}")
    return conn


def create_session(
    source: str = "demo_chocolate",
    title: str = "",
    db_path: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new persistent agent session record."""
    sid = (session_id or "").strip() or uuid.uuid4().hex[:16]
    now = _utc_now()
    clean_source = (source or "demo_chocolate").strip()
    clean_title = (title or "").strip()[:120]
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO agent_sessions (session_id, source, title, query_state_json, created_at, updated_at)
            VALUES (?, ?, ?, '{}', ?, ?)
            """,
            (sid, clean_source, clean_title, now, now),
        )
        row = conn.execute(
            "SELECT session_id, source, title, query_state_json, pinned, archived, created_at, updated_at FROM agent_sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
    return {
        "session_id": row["session_id"],
        "source": row["source"],
        "title": row["title"],
        "query_state": json.loads(row["query_state_json"] or "{}"),
        "pinned": bool(row["pinned"]),
        "archived": bool(row["archived"]),
        "turn_count": 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_sessions(
    limit: int = 20,
    source: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List recent sessions ordered by last update descending."""
    lim = max(1, min(int(limit or 20), 100))
    with _connect(db_path) as conn:
        if source:
            rows = conn.execute(
                """
                SELECT s.session_id, s.source, s.title, s.query_state_json, s.pinned, s.archived, s.created_at, s.updated_at,
                       (SELECT COUNT(*) FROM agent_session_turns t WHERE t.session_id = s.session_id) AS turn_count
                FROM agent_sessions s
                WHERE s.source = ? AND COALESCE(s.archived, 0) = 0
                ORDER BY COALESCE(s.pinned, 0) DESC, s.updated_at DESC
                LIMIT ?
                """,
                (source.strip(), lim),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT s.session_id, s.source, s.title, s.query_state_json, s.pinned, s.archived, s.created_at, s.updated_at,
                       (SELECT COUNT(*) FROM agent_session_turns t WHERE t.session_id = s.session_id) AS turn_count
                FROM agent_sessions s
                WHERE COALESCE(s.archived, 0) = 0
                ORDER BY COALESCE(s.pinned, 0) DESC, s.updated_at DESC
                LIMIT ?
                """,
                (lim,),
            ).fetchall()
    return [
        {
            "session_id": r["session_id"],
            "source": r["source"],
            "title": r["title"],
            "query_state": json.loads(r["query_state_json"] or "{}"),
            "pinned": bool(r["pinned"]),
            "archived": bool(r["archived"]),
            "turn_count": int(r["turn_count"] or 0),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]


def get_session(
    session_id: str,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Load a session with its ordered turn history and structured QueryState."""
    sid = (session_id or "").strip()
    if not sid:
        return None
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT session_id, source, title, query_state_json, pinned, archived, created_at, updated_at FROM agent_sessions WHERE session_id = ?",
            (sid,),
        ).fetchone()
        if not row:
            return None
        turn_rows = conn.execute(
            """
            SELECT turn_idx, query, sql, columns_json, row_count, summary, created_at,
                   full_sql, full_explanation, full_insights, followups_json
            FROM agent_session_turns
            WHERE session_id = ?
            ORDER BY turn_idx ASC
            """,
            (sid,),
        ).fetchall()
    turns = []
    for tr in turn_rows:
        try:
            followups = json.loads(tr["followups_json"] or "[]")
            if not isinstance(followups, list):
                followups = []
        except Exception:
            followups = []
        turns.append(
            {
                "turn_idx": int(tr["turn_idx"]),
                "query": tr["query"],
                "sql": tr["full_sql"] or tr["sql"],
                "columns": json.loads(tr["columns_json"] or "[]"),
                "row_count": int(tr["row_count"] or 0),
                "summary": tr["summary"],
                "explanation": tr["full_explanation"] or tr["summary"],
                "insights": tr["full_insights"] or "",
                "followups": followups,
                "created_at": tr["created_at"],
            }
        )
    return {
        "session_id": row["session_id"],
        "source": row["source"],
        "title": row["title"],
        "query_state": json.loads(row["query_state_json"] or "{}"),
        "pinned": bool(row["pinned"]),
        "archived": bool(row["archived"]),
        "turn_count": len(turns),
        "turns": turns,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def append_turn(
    session_id: str,
    turn: Dict[str, Any],
    source: str = "demo_chocolate",
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Append a normalized turn to a session and refresh its stored structured QueryState."""
    sid = (session_id or "").strip() or uuid.uuid4().hex[:16]
    norm_list = normalize_chat_history([turn], max_turns=1)
    if not norm_list:
        existing = get_session(sid, db_path=db_path)
        return existing if existing else create_session(source=source, db_path=db_path, session_id=sid)
    item = norm_list[0]
    raw_sql = str(turn.get("sql") or "").strip()
    raw_explanation = str(turn.get("explanation") or "").strip()
    raw_insights = str(turn.get("insights") or "").strip()
    raw_followups = [str(f).strip() for f in (turn.get("followups") or []) if f and str(f).strip()]
    now = _utc_now()
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO agent_sessions (session_id, source, title, query_state_json, created_at, updated_at)
            VALUES (?, ?, ?, '{}', ?, ?)
            """,
            (sid, (source or "demo_chocolate").strip(), item["query"][:80], now, now),
        )
        max_row = conn.execute(
            "SELECT COALESCE(MAX(turn_idx), 0) AS m FROM agent_session_turns WHERE session_id = ?",
            (sid,),
        ).fetchone()
        next_idx = int(max_row["m"] or 0) + 1
        conn.execute(
            """
            INSERT INTO agent_session_turns (
                session_id, turn_idx, query, sql, columns_json, row_count, summary,
                full_sql, full_explanation, full_insights, followups_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                next_idx,
                item["query"],
                item["sql"],
                json.dumps(item["columns"], ensure_ascii=False),
                item["row_count"],
                item["summary"],
                raw_sql,
                raw_explanation,
                raw_insights,
                json.dumps(raw_followups, ensure_ascii=False),
                now,
            ),
        )
        recent_rows = conn.execute(
            """
            SELECT query, sql, columns_json, row_count, summary
            FROM agent_session_turns
            WHERE session_id = ?
            ORDER BY turn_idx DESC
            LIMIT 4
            """,
            (sid,),
        ).fetchall()
        recent_turns = [
            {
                "query": r["query"],
                "sql": r["sql"],
                "columns": json.loads(r["columns_json"] or "[]"),
                "row_count": int(r["row_count"] or 0),
                "summary": r["summary"],
            }
            for r in reversed(recent_rows)
        ]
        state = extract_query_state(recent_turns) or {}
        conn.execute(
            """
            UPDATE agent_sessions
            SET title = CASE WHEN title = '' THEN ? ELSE title END,
                query_state_json = ?,
                updated_at = ?
            WHERE session_id = ?
            """,
            (item["query"][:80], json.dumps(state, ensure_ascii=False), now, sid),
        )
    return get_session(sid, db_path=db_path) or {}


def delete_session(session_id: str, db_path: Optional[str] = None) -> bool:
    """Delete a session and all of its stored turns."""
    sid = (session_id or "").strip()
    if not sid:
        return False
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM agent_session_turns WHERE session_id = ?", (sid,))
        cur = conn.execute("DELETE FROM agent_sessions WHERE session_id = ?", (sid,))
        return cur.rowcount > 0


__all__ = [
    "DEFAULT_SESSION_DB_PATH",
    "create_session",
    "list_sessions",
    "get_session",
    "append_turn",
    "delete_session",
]
