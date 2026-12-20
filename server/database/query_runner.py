"""
Safe query execution engine with pagination/capping and error sanitization.
"""

import time
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import text
from server.shared.config import MAX_ROWS_CAP


def sanitize_error(msg: str, pw: str) -> str:
    """Che mật khẩu nếu xuất hiện trong chuỗi thông báo lỗi."""
    if pw:
        msg = msg.replace(pw, "***")
        msg = msg.replace(quote_plus(pw), "***")
    return msg


def _apply_session_timeout(conn, timeout_seconds: float):
    """Apply best-effort query timeout on SQLite (progress_handler) or MySQL (max_execution_time)."""
    if timeout_seconds <= 0:
        return None
    dialect_name = getattr(getattr(conn, "dialect", None), "name", "")
    if "sqlite" in str(dialect_name).lower():
        raw = getattr(conn.connection, "driver_connection", None) or getattr(conn.connection, "connection", None)
        if raw is not None and hasattr(raw, "set_progress_handler"):
            deadline = time.monotonic() + float(timeout_seconds)
            raw.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10000)
            return raw
    elif "mysql" in str(dialect_name).lower():
        try:
            ms = max(1000, int(float(timeout_seconds) * 1000))
            conn.execute(text(f"SET SESSION max_execution_time = {ms}"))
        except Exception:
            pass
    return None


def _clear_session_timeout(raw_sqlite_conn) -> None:
    if raw_sqlite_conn is not None and hasattr(raw_sqlite_conn, "set_progress_handler"):
        try:
            raw_sqlite_conn.set_progress_handler(None, 0)
        except Exception:
            pass


def read_sql_capped(
    sql_query: str,
    engine,
    cap: int = MAX_ROWS_CAP,
    chunksize: int = 1000,
    timeout_seconds: float = 15.0,
):
    """Đọc dữ liệu an toàn, giới hạn cả số dòng (cap) và thời gian thực thi (timeout_seconds)."""
    lowered = sql_query.lower()
    # Nếu câu lệnh đã có mệnh đề LIMIT, đọc trực tiếp để đạt tốc độ tối đa tức thì
    if "limit" in lowered:
        with engine.connect() as conn:
            raw_sqlite = _apply_session_timeout(conn, timeout_seconds)
            try:
                df = pd.read_sql(text(sql_query), conn)
            finally:
                _clear_session_timeout(raw_sqlite)
            if len(df) > cap:
                return df.head(cap), True
            return df, False

    chunks, total, truncated = [], 0, False
    with engine.connect() as conn:
        raw_sqlite = _apply_session_timeout(conn, timeout_seconds)
        try:
            for chunk in pd.read_sql(text(sql_query), conn, chunksize=chunksize):
                chunks.append(chunk)
                total += len(chunk)
                if total >= cap:
                    truncated = True
                    break
        finally:
            _clear_session_timeout(raw_sqlite)
    if not chunks:
        return pd.DataFrame(), False
    df = pd.concat(chunks, ignore_index=True)
    if len(df) > cap:
        df = df.head(cap)
        truncated = True
    return df, truncated
