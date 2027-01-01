"""SQLite persistent Projects (1 Project = 1 DB) store layered over session_store threads."""

from __future__ import annotations

import json
import pathlib
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from server.database.session_store import (
    DEFAULT_SESSION_DB_PATH,
    append_turn,
    create_session,
    delete_session,
    get_session,
    list_sessions,
)

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_UPLOADS_ROOT = str(_REPO_ROOT / ".runtime" / "uploaded_workspaces")
_SECRET_KEY_PARTS = ("pass", "secret", "token", "key", "credential")
_DATA_EXTS = {".xlsx", ".xls", ".csv", ".sqlite", ".db", ".sqlite3"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify_project_id(raw: str) -> str:
    """Normalize a workspace or database name into a stable lowercase project ID."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(raw or "").strip()).strip("_").lower()
    return cleaned[:64] or "project_default"


def _sanitize_meta(meta: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(meta, dict):
        return {}
    safe: Dict[str, Any] = {}
    for k, v in meta.items():
        kl = str(k).lower()
        if any(part in kl for part in _SECRET_KEY_PARTS):
            continue
        if isinstance(v, (str, int, float, bool)) or v is None:
            safe[str(k)] = v
        else:
            safe[str(k)] = str(v)
    return safe


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    target = db_path or DEFAULT_SESSION_DB_PATH
    pathlib.Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS agent_projects (
            project_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            source_type TEXT NOT NULL DEFAULT 'upload',
            workspace_dir TEXT NOT NULL DEFAULT '',
            db_name TEXT NOT NULL DEFAULT '',
            dialect TEXT NOT NULL DEFAULT 'SQLite',
            table_count INTEGER NOT NULL DEFAULT 0,
            meta_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    p_cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(agent_projects)").fetchall()}
    if "pinned" not in p_cols:
        conn.execute("ALTER TABLE agent_projects ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
    return conn


def _row_to_project(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "project_id": row["project_id"],
        "name": row["name"],
        "source_type": row["source_type"],
        "workspace_dir": row["workspace_dir"],
        "db_name": row["db_name"],
        "dialect": row["dialect"],
        "table_count": int(row["table_count"] or 0),
        "pinned": bool(row["pinned"]) if "pinned" in row.keys() else False,
        "meta": json.loads(row["meta_json"] or "{}"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def upsert_project(
    project_id: str,
    name: str,
    *,
    source_type: str = "upload",
    workspace_dir: str = "",
    db_name: str = "",
    dialect: str = "SQLite",
    table_count: int = 0,
    meta: Optional[Dict[str, Any]] = None,
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Create or update a persistent database project record without storing secrets."""
    pid = slugify_project_id(project_id)
    now = _utc_now()
    safe_meta = _sanitize_meta(meta)
    clean_name = (name or pid).strip()[:100]
    with _connect(db_path) as conn:
        existing = conn.execute(
            "SELECT created_at, meta_json, table_count FROM agent_projects WHERE project_id = ?",
            (pid,),
        ).fetchone()
        if existing:
            merged_meta = json.loads(existing["meta_json"] or "{}")
            merged_meta.update(safe_meta)
            merged_tbls = int(table_count) if int(table_count or 0) > 0 else int(existing["table_count"] or 0)
            conn.execute(
                """
                UPDATE agent_projects
                SET name = ?, source_type = ?, workspace_dir = ?, db_name = ?,
                    dialect = ?, table_count = ?, meta_json = ?, updated_at = ?
                WHERE project_id = ?
                """,
                (
                    clean_name,
                    (source_type or "upload").strip(),
                    (workspace_dir or "").strip(),
                    (db_name or pid).strip(),
                    (dialect or "SQLite").strip(),
                    merged_tbls,
                    json.dumps(merged_meta, ensure_ascii=False),
                    now,
                    pid,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO agent_projects
                    (project_id, name, source_type, workspace_dir, db_name, dialect, table_count, meta_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    clean_name,
                    (source_type or "upload").strip(),
                    (workspace_dir or "").strip(),
                    (db_name or pid).strip(),
                    (dialect or "SQLite").strip(),
                    max(0, int(table_count or 0)),
                    json.dumps(safe_meta, ensure_ascii=False),
                    now,
                    now,
                ),
            )
        row = conn.execute("SELECT * FROM agent_projects WHERE project_id = ?", (pid,)).fetchone()
    return _row_to_project(row)


def get_project(project_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Fetch a single project by ID."""
    pid = slugify_project_id(project_id)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM agent_projects WHERE project_id = ?", (pid,)).fetchone()
    return _row_to_project(row) if row else None


def _discover_uploaded_workspaces(uploads_root: str, db_path: Optional[str] = None) -> None:
    root = pathlib.Path(uploads_root)
    if not root.is_dir():
        return
    for entry in sorted(root.iterdir()):
        if not entry.is_dir():
            continue
        name = entry.name
        if name.startswith("_") or name.startswith(".") or name.startswith("test_"):
            continue
        has_data = any(
            f.is_file() and f.suffix.lower() in _DATA_EXTS
            for f in entry.iterdir()
        )
        if not has_data:
            continue
        pid = slugify_project_id(name)
        if get_project(pid, db_path=db_path) is None:
            upsert_project(
                project_id=pid,
                name=name,
                source_type="upload",
                workspace_dir=str(entry),
                db_name=name,
                dialect="SQLite",
                table_count=0,
                db_path=db_path,
            )


def list_projects(
    db_path: Optional[str] = None,
    uploads_root: Optional[str] = None,
    discover_uploads: bool = True,
) -> List[Dict[str, Any]]:
    """List registered projects ordered by most recent activity, auto-discovering local uploads."""
    if discover_uploads:
        _discover_uploaded_workspaces(uploads_root or DEFAULT_UPLOADS_ROOT, db_path=db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM agent_projects ORDER BY COALESCE(pinned, 0) DESC, updated_at DESC"
        ).fetchall()
    return [_row_to_project(r) for r in rows]


def delete_project(project_id: str, db_path: Optional[str] = None) -> bool:
    """Remove a project record and all conversation threads belonging to it."""
    pid = slugify_project_id(project_id)
    for th in list_sessions(limit=100, source=pid, db_path=db_path):
        delete_session(th["session_id"], db_path=db_path)
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM agent_projects WHERE project_id = ?", (pid,))
        return cur.rowcount > 0


def list_project_threads(
    project_id: str,
    limit: int = 25,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List persistent conversation threads strictly scoped to a single project."""
    pid = slugify_project_id(project_id)
    return list_sessions(limit=limit, source=pid, db_path=db_path)


def create_project_thread(
    project_id: str,
    title: str = "",
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a fresh persistent conversation thread inside a project."""
    pid = slugify_project_id(project_id)
    return create_session(source=pid, title=title, db_path=db_path)


def rename_project_thread(session_id: str, new_title: str, db_path: Optional[str] = None) -> bool:
    """Rename a conversation thread."""
    sid = (session_id or "").strip()
    clean = (new_title or "").strip()[:120]
    if not sid or not clean:
        return False
    # Ensure session schema exists first
    get_session(sid, db_path=db_path)
    with _connect(db_path) as conn:
        cur = conn.execute(
            "UPDATE agent_sessions SET title = ?, updated_at = ? WHERE session_id = ?",
            (clean, _utc_now(), sid),
        )
        return cur.rowcount > 0


def toggle_pin_thread(session_id: str, db_path: Optional[str] = None) -> bool:
    """Toggle pinned flag on a conversation thread and return the new pinned state."""
    sid = (session_id or "").strip()
    sess = get_session(sid, db_path=db_path)
    if not sess:
        return False
    new_val = 0 if sess.get("pinned") else 1
    with _connect(db_path) as conn:
        conn.execute("UPDATE agent_sessions SET pinned = ? WHERE session_id = ?", (new_val, sid))
    return bool(new_val)


def toggle_pin_project(project_id: str, db_path: Optional[str] = None) -> bool:
    """Toggle pinned flag on an entire project and return the new pinned state."""
    pid = slugify_project_id(project_id)
    proj = get_project(pid, db_path=db_path)
    if not proj:
        return False
    new_val = 0 if proj.get("pinned") else 1
    with _connect(db_path) as conn:
        conn.execute("UPDATE agent_projects SET pinned = ? WHERE project_id = ?", (new_val, pid))
    return bool(new_val)


def archive_project_thread(session_id: str, db_path: Optional[str] = None) -> bool:
    """Archive a conversation thread so it is hidden from the active sidebar list."""
    sid = (session_id or "").strip()
    if not sid or not get_session(sid, db_path=db_path):
        return False
    with _connect(db_path) as conn:
        cur = conn.execute("UPDATE agent_sessions SET archived = 1 WHERE session_id = ?", (sid,))
        return cur.rowcount > 0


def delete_project_thread(session_id: str, db_path: Optional[str] = None) -> bool:
    """Permanently delete a single conversation thread and all its turns."""
    return delete_session(session_id, db_path=db_path)


def fork_project_thread(session_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Duplicate a conversation thread (all turns & full SQL/insights) into a new thread under the same project."""
    orig = get_session(session_id, db_path=db_path)
    if not orig:
        return None
    base_title = (orig.get("title") or "Thread").strip()
    fork_title = f"{base_title[:105]} (Fork)"
    forked = create_session(source=orig["source"], title=fork_title, db_path=db_path)
    new_sid = forked["session_id"]
    for tr in orig.get("turns") or []:
        append_turn(
            new_sid,
            {
                "query": tr.get("query") or "",
                "sql": tr.get("sql") or "",
                "columns": tr.get("columns") or [],
                "row_count": tr.get("row_count") or 0,
                "explanation": tr.get("explanation") or tr.get("summary") or "",
                "insights": tr.get("insights") or "",
                "followups": tr.get("followups") or [],
            },
            source=orig["source"],
            db_path=db_path,
        )
    return get_session(new_sid, db_path=db_path)


__all__ = [
    "DEFAULT_UPLOADS_ROOT",
    "slugify_project_id",
    "upsert_project",
    "get_project",
    "list_projects",
    "delete_project",
    "list_project_threads",
    "create_project_thread",
    "rename_project_thread",
    "toggle_pin_thread",
    "toggle_pin_project",
    "archive_project_thread",
    "delete_project_thread",
    "fork_project_thread",
]
