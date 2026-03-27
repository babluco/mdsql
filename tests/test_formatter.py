from mdsql.formatter import QueryResult, format_table, format_error


class TestFormatTable:
    def test_basic_table(self):
        qr = QueryResult(
            columns=["id", "name"],
            rows=[
                {"id": 1, "name": "Alice"},
                {"id": 2, "name": "Bob"},
            ],
        )
        result = format_table(qr)
        lines = result.split("\n")
        assert lines[0] == "| id | name  |"
        assert lines[1] == "|----|-------|"
        assert lines[2] == "| 1  | Alice |"
        assert lines[3] == "| 2  | Bob   |"

    def test_empty_rows(self):
        qr = QueryResult(columns=["id"], rows=[])
        assert format_table(qr) == "_Query returned no rows._"

    def test_no_columns(self):
        qr = QueryResult(columns=[], rows=[])
        assert format_table(qr) == "_No columns returned._"

    def test_null_values(self):
        qr = QueryResult(columns=["x"], rows=[{"x": None}])
        assert "NULL" in format_table(qr)

    def test_pipe_in_value(self):
        qr = QueryResult(columns=["val"], rows=[{"val": "a|b"}])
        result = format_table(qr)
        assert "a\\|b" in result

    def test_truncated_flag(self):
        qr = QueryResult(columns=["x"], rows=[{"x": 1}], truncated=True)
        result = format_table(qr)
        assert "_Results truncated._" in result

    def test_not_truncated(self):
        qr = QueryResult(columns=["x"], rows=[{"x": 1}], truncated=False)
        result = format_table(qr)
        assert "_Results truncated._" not in result

    def test_newline_in_value(self):
        qr = QueryResult(columns=["msg"], rows=[{"msg": "line1\nline2"}])
        result = format_table(qr)
        assert "\n" not in result.split("\n")[2]  # data row should be single line


class TestFormatError:
    def test_basic_error(self):
        assert format_error("bad query") == "**Error:** `bad query`"

    def test_backtick_escaped(self):
        result = format_error("unexpected `token`")
        assert "`" not in result.replace("**Error:** `", "").rstrip("`")
