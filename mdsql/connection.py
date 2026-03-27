from __future__ import annotations

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection

from mdsql.config import Config
from mdsql.formatter import QueryResult


def connect(cfg: Config) -> Connection:
    """Open a SQLAlchemy connection from a Config."""
    kwargs = {"isolation_level": "AUTOCOMMIT"}
    if cfg.connect_args:
        kwargs["connect_args"] = cfg.connect_args
    engine = create_engine(cfg.database_url, **kwargs)
    return engine.connect()


def execute_query(conn: Connection, sql: str, limit: int = 100) -> QueryResult:
    """Execute a SQL statement and return a QueryResult."""
    result = conn.execute(text(sql))
    if result.returns_rows:
        rows = [dict(r) for r in result.mappings().fetchmany(limit + 1)]
        truncated = len(rows) > limit
        if truncated:
            rows = rows[:limit]
        columns = list(result.keys())
    else:
        columns, rows, truncated = [], [], False
    return QueryResult(columns=columns, rows=rows, truncated=truncated)
