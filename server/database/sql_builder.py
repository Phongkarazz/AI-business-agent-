"""Safe SQL identifier quoting and query builder helpers for database modules."""

from __future__ import annotations

from typing import Optional, Sequence


def quote_ident(name: str, *, is_sqlite: bool = True) -> str:
    """Safely quote a SQL identifier for SQLite (double quotes) or MySQL (backticks)."""
    raw = str(name or "").replace("\x00", "")
    if not raw:
        raise ValueError("SQL identifier must not be empty")
    if is_sqlite:
        return '"' + raw.replace('"', '""') + '"'
    return "`" + raw.replace("`", "``") + "`"


def join_quoted_columns(columns: Sequence[str], *, is_sqlite: bool = True) -> str:
    """Return a comma-separated list of safely quoted column identifiers."""
    return ", ".join(quote_ident(col, is_sqlite=is_sqlite) for col in columns)


def build_select(
    table_expr: str,
    columns_expr: str = "*",
    *,
    where_expr: str = "",
    group_by_expr: str = "",
    order_by_expr: str = "",
    limit_expr: Optional[str | int] = None,
    distinct: bool = False,
    semicolon: bool = False,
) -> str:
    """Assemble a SELECT statement from validated identifier/expression clauses."""
    kw = "SELECT DISTINCT" if distinct else "SELECT"
    parts = [kw, columns_expr, "FROM", table_expr]
    if where_expr:
        w = where_expr.strip()
        parts.append(w if w.upper().startswith("WHERE ") else f"WHERE {w}")
    if group_by_expr:
        parts.extend(["GROUP BY", group_by_expr])
    if order_by_expr:
        parts.extend(["ORDER BY", order_by_expr])
    if limit_expr is not None:
        parts.extend(["LIMIT", str(limit_expr)])
    sql = " ".join(parts)
    return f"{sql};" if semicolon else sql
