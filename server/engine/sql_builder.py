"""Safe SQL identifier quoting and query builder helpers for DataMate SQLite queries."""

from __future__ import annotations

from typing import Optional, Sequence


def quote_ident(name: str) -> str:
    """Safely quote a SQLite identifier using double quotes."""
    raw = str(name or "").replace("\x00", "")
    if not raw:
        raise ValueError("SQL identifier must not be empty")
    return '"' + raw.replace('"', '""') + '"'


def build_select(
    table_expr: str,
    columns_expr: str = "*",
    *,
    where_expr: str = "",
    group_by_expr: str = "",
    order_by_expr: str = "",
    limit_expr: Optional[str | int] = None,
    distinct: bool = False,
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
    return " ".join(parts)


def build_insert(table_name: str, column_count: int) -> str:
    """Assemble a parameterized INSERT INTO ... VALUES (?, ...) statement."""
    if column_count <= 0:
        raise ValueError("column_count must be positive")
    placeholders = ", ".join("?" for _ in range(column_count))
    return " ".join(["INSERT INTO", quote_ident(table_name), f"VALUES ({placeholders})"])


def join_quoted_columns(columns: Sequence[str]) -> str:
    """Return a comma-separated list of safely quoted column identifiers."""
    return ", ".join(quote_ident(col) for col in columns)
