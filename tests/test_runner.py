import os
import tempfile
from unittest.mock import patch, MagicMock

from mdsql.formatter import QueryResult
from mdsql.runner import run_notebook


class TestRunNotebook:
    def _write_temp_md(self, content: str) -> str:
        fd, path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w") as f:
            f.write(content)
        return path

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_basic_run(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["id"], rows=[{"id": 1}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "# Test\n\n```sql\nSELECT 1 AS id\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path)
                with open(path) as f:
                    result = f.read()
                assert "<!-- mdsql:result -->" in result
                assert "| id |" in result
                assert "| 1  |" in result
            finally:
                os.unlink(path)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_error_inlined(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        with patch("mdsql.runner.execute_query", side_effect=Exception("syntax error")):
            md = "```sql\nBAD SQL\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path)
                with open(path) as f:
                    result = f.read()
                assert "**Error:**" in result
                assert "syntax error" in result
            finally:
                os.unlink(path)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_dry_run(self, mock_load_config, mock_connect, capsys):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["x"], rows=[{"x": 42}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "```sql\nSELECT 42 AS x\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path, dry_run=True)
                captured = capsys.readouterr()
                assert "| 42 |" in captured.out
                # Original file should be unchanged
                with open(path) as f:
                    assert f.read() == md
            finally:
                os.unlink(path)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_output_to_different_file(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["v"], rows=[{"v": "ok"}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "```sql\nSELECT 'ok' AS v\n```\n"
            src = self._write_temp_md(md)
            dest = src + ".out.md"
            try:
                run_notebook(src, output=dest)
                with open(src) as f:
                    assert f.read() == md  # source unchanged
                with open(dest) as f:
                    result = f.read()
                assert "| ok |" in result
            finally:
                os.unlink(src)
                if os.path.exists(dest):
                    os.unlink(dest)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_format_flag(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["x"], rows=[{"x": 1}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "```sql format\nselect 1 as x from dual where 1=1\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path)
                with open(path) as f:
                    result = f.read()
                # SQL should be reformatted with uppercase keywords
                assert "SELECT" in result
                assert "FROM" in result
                assert "WHERE" in result
                # Result should still be present
                assert "<!-- mdsql:result -->" in result
                assert "| x |" in result
            finally:
                os.unlink(path)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_idempotent_rerun(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["n"], rows=[{"n": 1}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "```sql\nSELECT 1 AS n\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path)
                with open(path) as f:
                    first_run = f.read()
                run_notebook(path)
                with open(path) as f:
                    second_run = f.read()
                assert first_run == second_run
            finally:
                os.unlink(path)

    @patch("mdsql.runner.connect")
    @patch("mdsql.runner.load_config")
    def test_database_url_passed_to_config(self, mock_load_config, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        qr = QueryResult(columns=["x"], rows=[{"x": 1}])
        with patch("mdsql.runner.execute_query", return_value=qr):
            md = "```sql\nSELECT 1 AS x\n```\n"
            path = self._write_temp_md(md)
            try:
                run_notebook(path, database_url="sqlite:///test.db")
                mock_load_config.assert_called_once_with(database_url="sqlite:///test.db")
            finally:
                os.unlink(path)
