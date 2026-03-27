from __future__ import annotations

from dataclasses import dataclass


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[dict]
    truncated: bool = False


def format_table(result: QueryResult) -> str:
    """Convert a QueryResult into a markdown table string."""
    if not result.columns:
        return "_No columns returned._"
    if not result.rows:
        return "_Query returned no rows._"

    cols = result.columns
    # Compute column widths (at least as wide as the header)
    widths = {c: len(c) for c in cols}
    for row in result.rows:
        for c in cols:
            val = _cell(row.get(c))
            widths[c] = max(widths[c], len(val))

    def _pad(value: str, col: str) -> str:
        return value.ljust(widths[col])

    header = "| " + " | ".join(_pad(c, c) for c in cols) + " |"
    separator = "|-" + "-|-".join("-" * widths[c] for c in cols) + "-|"
    lines = [header, separator]
    for row in result.rows:
        line = "| " + " | ".join(_pad(_cell(row.get(c)), c) for c in cols) + " |"
        lines.append(line)

    if result.truncated:
        lines.append("")
        lines.append("_Results truncated._")

    return "\n".join(lines)


def format_error(message: str) -> str:
    """Format an error message for inline display."""
    escaped = message.replace("`", "'")
    return f"**Error:** `{escaped}`"


def _cell(value) -> str:
    """Render a single cell value as a string safe for markdown tables."""
    if value is None:
        return "NULL"
    s = str(value)
    # Pipe chars would break the table layout
    return s.replace("|", "\\|").replace("\n", " ")
