import pytest


@pytest.fixture
def sample_lines():
    """A simple markdown file with one SQL block and no existing results."""
    return [
        "# My Notebook",
        "",
        "Some context here.",
        "",
        "```sql",
        "SELECT 1 AS id, 'hello' AS greeting",
        "```",
        "",
        "More text.",
    ]


@pytest.fixture
def sample_lines_format():
    """Markdown with a format-flagged SQL block."""
    return [
        "# My Notebook",
        "",
        "```sql format",
        "select 1 as id, 'hello' as greeting from dual where 1=1",
        "```",
        "",
        "More text.",
    ]


@pytest.fixture
def sample_lines_with_result():
    """Markdown with an existing result block."""
    return [
        "# My Notebook",
        "",
        "```sql",
        "SELECT 1 AS id",
        "```",
        "",
        "<!-- mdsql:result -->",
        "| id |",
        "|----|",
        "| 1  |",
        "<!-- /mdsql:result -->",
        "",
        "Done.",
    ]
