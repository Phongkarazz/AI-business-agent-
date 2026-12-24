"""Read-only, deterministic Agent tools (Progressive Disclosure) for Veraxus AI Agent."""

from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import text

from server.analytics.anomaly import analyze_data_anomalies
from server.database.query_runner import read_sql_capped
from server.database.schema import get_table_columns_info, get_table_names, get_table_sample_df
from server.database.sql_builder import build_select, quote_ident
from server.llm.events import json_safe

_FORBIDDEN_SQL_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|grant|revoke|exec|execute)\b",
    re.IGNORECASE,
)

OPENAI_TOOLS_SCHEMA: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_tables",
            "description": "List all available database tables with column counts and approximate row counts.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "describe_table",
            "description": "Inspect column names, types, and up to 5 sample rows of a specific table.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_name": {"type": "string", "description": "Exact table name from list_tables."},
                },
                "required": ["table_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_sql_query",
            "description": "Execute a read-only SELECT or WITH SQL query and return columns, row_count, and sample rows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {"type": "string", "description": "Read-only SELECT or WITH SQL query."},
                },
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_python_analysis",
            "description": "Run read-only Python/Pandas code in the isolated sandbox for complex math (DataMate workspaces only).",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Read-only Python code using query_df(sql) and assigning final DataFrame or scalar to `result` (or `result_df` / `answer`)."},
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_anomalies",
            "description": "Detect statistical outliers and concentration risks (IQR/Z-score) on the latest query result.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def _is_readonly_sql(sql: str) -> tuple[bool, str]:
    cleaned = re.sub(r"--[^\n]*", " ", str(sql or "")).strip()
    cleaned = re.sub(r"/\*[\s\S]*?\*/", " ", cleaned).strip().rstrip(";").strip()
    if not cleaned:
        return False, "SQL query is empty."
    if ";" in cleaned:
        return False, "Multiple SQL statements are not allowed."
    head = cleaned.split(None, 1)[0].lower()
    if head not in ("select", "with"):
        return False, f"Only read-only SELECT/WITH queries are allowed (got '{head}')."
    bad = _FORBIDDEN_SQL_RE.search(cleaned)
    if bad:
        return False, f"Forbidden SQL keyword detected: '{bad.group(1)}'."
    return True, cleaned


class AgentToolbox:
    """Stateful read-only tool executor bound to a single database/workspace turn."""

    def __init__(
        self,
        *,
        engine: Any,
        dialect: str = "SQLite",
        datamate_knowledge: Any = None,
        user_query: str = "",
        lang: str = "vi",
    ) -> None:
        self.engine = engine
        self.dialect = dialect or "SQLite"
        self.is_sqlite = "sqlite" in self.dialect.lower()
        self.datamate_knowledge = datamate_knowledge
        self.user_query = user_query
        self.lang = lang
        self.last_sql: Optional[str] = None
        self.last_df: Optional[pd.DataFrame] = None
        self.last_anomalies: Optional[Dict[str, Any]] = None
        self.tool_trace: List[Dict[str, Any]] = []

    def list_tables(self) -> Dict[str, Any]:
        if not self.engine:
            return {"ok": False, "error": "No database engine connected."}
        names = get_table_names(self.engine)
        items: List[Dict[str, Any]] = []
        with self.engine.connect() as conn:
            for name in names:
                cols = get_table_columns_info(self.engine, name)
                row_count = None
                try:
                    qt = quote_ident(name, is_sqlite=self.is_sqlite)
                    cnt_sql = build_select(qt, "COUNT(*)")
                    row_count = int(conn.execute(text(cnt_sql)).scalar() or 0)
                except Exception:
                    row_count = None
                items.append({"table": name, "columns": len(cols), "rows": row_count})
        return {"ok": True, "dialect": self.dialect, "table_count": len(items), "tables": items}

    def describe_table(self, table_name: str) -> Dict[str, Any]:
        if not self.engine:
            return {"ok": False, "error": "No database engine connected."}
        valid_tables = get_table_names(self.engine)
        lookup = {t.lower(): t for t in valid_tables}
        real_name = lookup.get(str(table_name or "").strip().lower())
        if not real_name:
            return {"ok": False, "error": f"Table '{table_name}' not found.", "valid_tables": valid_tables}
        cols = get_table_columns_info(self.engine, real_name)
        sample_df = get_table_sample_df(self.engine, real_name, limit=5)
        rows = json_safe(sample_df.to_dict(orient="records")) if not sample_df.empty else []
        return {"ok": True, "table": real_name, "columns": cols, "sample_rows": rows}

    def run_sql_query(self, sql: str) -> Dict[str, Any]:
        if not self.engine:
            return {"ok": False, "error": "No database engine connected."}
        ok_sql, cleaned_or_err = _is_readonly_sql(sql)
        if not ok_sql:
            return {"ok": False, "error": cleaned_or_err}
        clean_sql = cleaned_or_err

        know = self.datamate_knowledge
        if know is not None and getattr(know, "workspace", None) is not None:
            from server.engine.sql_executor import execute_sql_safe

            dt_cols = tuple(getattr(know, "datetime_columns", ()) or ())
            sres = execute_sql_safe(
                know.workspace.open_connection,
                clean_sql,
                valid_tables=list(getattr(know, "valid_tables", ()) or get_table_names(self.engine)),
                datetime_columns=dt_cols,
                max_rows=500,
                timeout_seconds=8.0,
            )
            if not sres.ok:
                return {"ok": False, "error": sres.error or "SQL execution failed."}
            df = pd.DataFrame(list(sres.rows or ()), columns=list(sres.columns or ()))
            if self.user_query:
                try:
                    from server.engine.agent import classify_expected_type, verify_sql_semantics

                    analysis = classify_expected_type(self.user_query)
                    is_valid, feedback, _fatal = verify_sql_semantics(
                        clean_sql, sres, self.user_query, know, analysis
                    )
                    if not is_valid:
                        return {"ok": False, "error": feedback, "sql": clean_sql}
                except Exception:
                    pass
        else:
            try:
                df, _trunc = read_sql_capped(clean_sql, self.engine, cap=500, timeout_seconds=12.0)
            except Exception as exc:
                return {"ok": False, "error": str(exc), "sql": clean_sql}

        self.last_sql = clean_sql
        self.last_df = df
        self.last_anomalies = None
        return {
            "ok": True,
            "sql": clean_sql,
            "columns": [str(c) for c in df.columns],
            "row_count": len(df),
            "sample_rows": json_safe(df.head(15).to_dict(orient="records")),
        }

    def run_python_analysis(self, code: str) -> Dict[str, Any]:
        know = self.datamate_knowledge
        if know is None or getattr(know, "workspace", None) is None:
            return {"ok": False, "error": "Python sandbox is only available for uploaded/DataMate workspaces."}
        from server.engine.python_sandbox import execute_python_safe

        res = execute_python_safe(
            know.workspace.open_connection,
            str(code or ""),
            valid_tables=tuple(getattr(know, "valid_tables", ()) or ()),
            datetime_columns=tuple(getattr(know, "datetime_columns", ()) or ()),
            timeout_seconds=8.0,
        )
        if not res.ok:
            return {"ok": False, "error": res.error or "Python sandbox error."}
        df = pd.DataFrame(list(res.rows or ()), columns=list(res.columns or ()))
        if not df.empty:
            self.last_sql = f"-- [PYTHON_SANDBOX]\n{code}"
            self.last_df = df
            self.last_anomalies = None
        return {
            "ok": True,
            "columns": [str(c) for c in df.columns],
            "row_count": len(df),
            "sample_rows": json_safe(df.head(15).to_dict(orient="records")),
            "answer": json_safe(getattr(res, "scalar_value", None)),
        }

    def analyze_anomalies(self) -> Dict[str, Any]:
        if self.last_df is None or self.last_df.empty:
            return {"ok": False, "error": "No query result yet. Call run_sql_query first."}
        info = analyze_data_anomalies(self.last_df)
        self.last_anomalies = info
        return {"ok": True, "anomalies": json_safe(info)}

    def dispatch(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = arguments or {}
        t0 = time.perf_counter()
        try:
            if tool_name == "list_tables":
                out = self.list_tables()
            elif tool_name == "describe_table":
                out = self.describe_table(str(args.get("table_name") or ""))
            elif tool_name == "run_sql_query":
                out = self.run_sql_query(str(args.get("sql") or ""))
            elif tool_name == "run_python_analysis":
                out = self.run_python_analysis(str(args.get("code") or ""))
            elif tool_name == "analyze_anomalies":
                out = self.analyze_anomalies()
            else:
                out = {"ok": False, "error": f"Unknown tool: {tool_name}"}
        except Exception as exc:
            out = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        ms = round((time.perf_counter() - t0) * 1000, 1)
        summary = self._summarize(tool_name, out)
        self.tool_trace.append({"tool": tool_name, "args": json_safe(args), "ok": bool(out.get("ok")), "summary": summary, "ms": ms})
        out["_summary"] = summary
        out["_ms"] = ms
        return out

    @staticmethod
    def _summarize(tool_name: str, out: Dict[str, Any]) -> str:
        if not out.get("ok"):
            return str(out.get("error") or "failed")[:140]
        if tool_name == "list_tables":
            return f"{out.get('table_count', 0)} tables found"
        if tool_name == "describe_table":
            return f"{out.get('table')}: {len(out.get('columns', []))} columns"
        if tool_name in ("run_sql_query", "run_python_analysis"):
            return f"{out.get('row_count', 0)} rows returned"
        if tool_name == "analyze_anomalies":
            anom = out.get("anomalies") or {}
            return "anomaly scan complete" if isinstance(anom, dict) else "ok"
        return "ok"
