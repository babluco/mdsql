from mdsql.parser import parse, inject_results, apply_formatting, RESULT_START, RESULT_END


class TestParse:
    def test_single_sql_block(self, sample_lines):
        blocks = parse(sample_lines)
        assert len(blocks) == 1
        assert blocks[0].sql == "SELECT 1 AS id, 'hello' AS greeting"
        assert blocks[0].fence_start == 4
        assert blocks[0].fence_end == 6
        assert blocks[0].format is False
        assert blocks[0].result_start is None

    def test_existing_result_block(self, sample_lines_with_result):
        blocks = parse(sample_lines_with_result)
        assert len(blocks) == 1
        assert blocks[0].result_start == 6
        assert blocks[0].result_end == 10

    def test_multiple_blocks(self):
        lines = [
            "```sql",
            "SELECT 1",
            "```",
            "",
            "```sql",
            "SELECT 2",
            "```",
        ]
        blocks = parse(lines)
        assert len(blocks) == 2
        assert blocks[0].sql == "SELECT 1"
        assert blocks[1].sql == "SELECT 2"

    def test_empty_sql_block_skipped(self):
        lines = ["```sql", "```"]
        blocks = parse(lines)
        assert len(blocks) == 0

    def test_no_sql_blocks(self):
        lines = ["# Just a header", "", "Some text."]
        assert parse(lines) == []

    def test_orphan_result_block_ignored(self):
        lines = [
            RESULT_START,
            "old data",
            RESULT_END,
            "",
            "```sql",
            "SELECT 1",
            "```",
        ]
        blocks = parse(lines)
        assert len(blocks) == 1
        assert blocks[0].result_start is None

    def test_multiline_sql(self):
        lines = [
            "```sql",
            "SELECT",
            "  1 AS id,",
            "  'hello' AS msg",
            "```",
        ]
        blocks = parse(lines)
        assert blocks[0].sql == "SELECT\n  1 AS id,\n  'hello' AS msg"

    def test_format_flag_detected(self, sample_lines_format):
        blocks = parse(sample_lines_format)
        assert len(blocks) == 1
        assert blocks[0].format is True
        assert blocks[0].fence_start == 2

    def test_no_format_flag(self, sample_lines):
        blocks = parse(sample_lines)
        assert blocks[0].format is False

    def test_fence_start_captured(self):
        lines = [
            "some text",
            "",
            "```sql",
            "SELECT 1",
            "```",
        ]
        blocks = parse(lines)
        assert blocks[0].fence_start == 2
        assert blocks[0].fence_end == 4


class TestApplyFormatting:
    def test_formats_sql(self, sample_lines_format):
        blocks = parse(sample_lines_format)
        result = apply_formatting(sample_lines_format, blocks)
        # The SQL between fences should now have uppercased keywords
        sql_content = "\n".join(result[3:result.index("```", 3)])
        assert "SELECT" in sql_content
        assert "FROM" in sql_content
        assert "WHERE" in sql_content

    def test_skips_non_format_blocks(self, sample_lines):
        blocks = parse(sample_lines)
        result = apply_formatting(sample_lines, blocks)
        assert result == sample_lines

    def test_idempotent(self, sample_lines_format):
        blocks = parse(sample_lines_format)
        first = apply_formatting(sample_lines_format, blocks)
        blocks2 = parse(first)
        second = apply_formatting(first, blocks2)
        assert first == second

    def test_mixed_format_and_plain(self):
        lines = [
            "```sql format",
            "select 1 as x",
            "```",
            "",
            "```sql",
            "select 2 as y",
            "```",
        ]
        blocks = parse(lines)
        result = apply_formatting(lines, blocks)
        # First block should be formatted
        assert result[1].startswith("SELECT")
        # Second block should be untouched
        assert result[5] == "select 2 as y"

    def test_multiline_formatting(self):
        lines = [
            "```sql format",
            "select a, b, c from my_table where x = 1 group by a order by b",
            "```",
        ]
        blocks = parse(lines)
        result = apply_formatting(lines, blocks)
        sql_lines = result[1:-1]  # between fences
        sql_text = "\n".join(sql_lines)
        assert "SELECT" in sql_text
        assert "GROUP BY" in sql_text


class TestInjectResults:
    def test_insert_new_result(self, sample_lines):
        blocks = parse(sample_lines)
        new = inject_results(sample_lines, blocks, ["| id |\n|----|"])
        text = "\n".join(new)
        assert RESULT_START in text
        assert RESULT_END in text
        assert "| id |" in text

    def test_replace_existing_result(self, sample_lines_with_result):
        blocks = parse(sample_lines_with_result)
        new = inject_results(sample_lines_with_result, blocks, ["| id |\n|----||\n| 99 |"])
        text = "\n".join(new)
        assert "| 99 |" in text
        assert "| 1  |" not in text

    def test_idempotent_rerun(self, sample_lines):
        blocks = parse(sample_lines)
        result_text = "| id |\n|----|"
        first = inject_results(sample_lines, blocks, [result_text])
        # Re-parse and re-inject
        blocks2 = parse(first)
        second = inject_results(first, blocks2, [result_text])
        assert first == second

    def test_multiple_blocks_injection(self):
        lines = [
            "```sql",
            "SELECT 1",
            "```",
            "",
            "```sql",
            "SELECT 2",
            "```",
        ]
        blocks = parse(lines)
        new = inject_results(lines, blocks, ["result1", "result2"])
        text = "\n".join(new)
        assert "result1" in text
        assert "result2" in text
        assert text.count(RESULT_START) == 2

    def test_fixture_no_results(self):
        with open("tests/fixtures/no_results.md") as f:
            lines = f.read().splitlines()
        blocks = parse(lines)
        assert len(blocks) == 2
        assert blocks[0].result_start is None
        assert blocks[1].result_start is None

    def test_fixture_with_results(self):
        with open("tests/fixtures/with_results.md") as f:
            lines = f.read().splitlines()
        blocks = parse(lines)
        assert len(blocks) == 1
        assert blocks[0].result_start is not None
