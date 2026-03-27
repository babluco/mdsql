import pytest
from sqlalchemy import create_engine, text

from mdsql.config import Config
from mdsql.connection import connect, execute_query


@pytest.fixture
def sqlite_conn(tmp_path):
    """Provide a SQLAlchemy connection to a temporary SQLite database."""
    db_path = tmp_path / "test.db"
    cfg = Config(database_url=f"sqlite:///{db_path}")
    conn = connect(cfg)
    conn.execute(text("CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)"))
    conn.execute(text("INSERT INTO t VALUES (1, 'alice'), (2, 'bob'), (3, 'carol')"))
    yield conn
    conn.close()


class TestExecuteQuery:
    def test_basic_select(self, sqlite_conn):
        qr = execute_query(sqlite_conn, "SELECT id, name FROM t ORDER BY id")
        assert qr.columns == ["id", "name"]
        assert len(qr.rows) == 3
        assert qr.rows[0] == {"id": 1, "name": "alice"}
        assert not qr.truncated

    def test_truncation(self, sqlite_conn):
        qr = execute_query(sqlite_conn, "SELECT id FROM t ORDER BY id", limit=2)
        assert len(qr.rows) == 2
        assert qr.truncated

    def test_rows_are_plain_dicts(self, sqlite_conn):
        qr = execute_query(sqlite_conn, "SELECT 1 AS x")
        assert type(qr.rows[0]) is dict

    def test_ddl_no_result_set(self, sqlite_conn):
        qr = execute_query(sqlite_conn, "CREATE TABLE t2 (x INTEGER)")
        assert qr.columns == []
        assert qr.rows == []
        assert not qr.truncated

    def test_empty_result(self, sqlite_conn):
        qr = execute_query(sqlite_conn, "SELECT id FROM t WHERE id < 0")
        assert qr.columns == ["id"]
        assert qr.rows == []
        assert not qr.truncated
