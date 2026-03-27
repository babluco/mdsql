from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

import sqlparse


RESULT_START = "<!-- mdsql:result -->"
RESULT_END = "<!-- /mdsql:result -->"


class _State(Enum):
    TEXT = auto()
    SQL_BLOCK = auto()
    RESULT_BLOCK = auto()


@dataclass
class SqlBlock:
    """A parsed SQL code block with its location in the file."""
    sql: str
    fence_start: int
    fence_end: int
    format: bool = False
    result_start: int | None = None
    result_end: int | None = None


def parse(lines: list[str]) -> list[SqlBlock]:
    """Parse markdown lines and return all SQL blocks with positions."""
    blocks: list[SqlBlock] = []
    state = _State.TEXT
    sql_lines: list[str] = []
    fence_start = -1
    fence_end = -1
    has_format = False

    i = 0
    while i < len(lines):
        stripped = lines[i].rstrip()

        if state == _State.TEXT:
            if stripped == "```sql" or stripped == "```sql format":
                state = _State.SQL_BLOCK
                sql_lines = []
                fence_start = i
                has_format = stripped == "```sql format"
            elif stripped == RESULT_START:
                state = _State.RESULT_BLOCK
            i += 1

        elif state == _State.SQL_BLOCK:
            if stripped == "```":
                fence_end = i
                sql = "\n".join(sql_lines).strip()
                if sql:
                    block = SqlBlock(
                        sql=sql,
                        fence_start=fence_start,
                        fence_end=fence_end,
                        format=has_format,
                    )
                    next_non_blank = _next_non_blank(lines, i + 1)
                    if next_non_blank is not None and lines[next_non_blank].rstrip() == RESULT_START:
                        end = _find_result_end(lines, next_non_blank + 1)
                        if end is not None:
                            block.result_start = next_non_blank
                            block.result_end = end
                    blocks.append(block)
                state = _State.TEXT
                i += 1
            else:
                sql_lines.append(lines[i].rstrip())
                i += 1

        elif state == _State.RESULT_BLOCK:
            if stripped == RESULT_END:
                state = _State.TEXT
            i += 1

    return blocks


def apply_formatting(lines: list[str], blocks: list[SqlBlock]) -> list[str]:
    """Reformat SQL in blocks that have the format flag. Returns updated lines."""
    out = list(lines)
    for block in reversed(blocks):
        if not block.format:
            continue
        formatted = sqlparse.format(
            block.sql, reindent=True, keyword_case="upper"
        ).rstrip()
        if not formatted:
            continue
        new_sql_lines = [line.rstrip() for line in formatted.splitlines()]
        out[block.fence_start + 1 : block.fence_end] = new_sql_lines
    return out


def inject_results(lines: list[str], blocks: list[SqlBlock], results: list[str]) -> list[str]:
    """
    Given original lines, parsed blocks, and a list of formatted result strings
    (one per block), return new lines with results injected/replaced.

    Processes in reverse order so line indices remain valid.
    """
    assert len(blocks) == len(results)
    out = list(lines)

    for block, result_text in reversed(list(zip(blocks, results))):
        result_lines = _wrap_result(result_text)

        if block.result_start is not None and block.result_end is not None:
            # Replace existing result block
            out[block.result_start : block.result_end + 1] = result_lines
        else:
            # Insert after the closing fence (+ optional blank line)
            insert_at = block.fence_end + 1
            # Add a blank line before the result if there isn't one
            if insert_at < len(out) and out[insert_at].strip() == "":
                insert_at += 1
            out[insert_at:insert_at] = [""] + result_lines + [""]

    return out


def _wrap_result(content: str) -> list[str]:
    """Wrap content in result delimiters."""
    return [RESULT_START, content, RESULT_END]


def _next_non_blank(lines: list[str], start: int) -> int | None:
    """Return index of next non-blank line, or None."""
    i = start
    while i < len(lines):
        if lines[i].strip():
            return i
        i += 1
    return None


def _find_result_end(lines: list[str], start: int) -> int | None:
    """Find the closing result comment starting from the line after RESULT_START."""
    for i in range(start, len(lines)):
        if lines[i].rstrip() == RESULT_END:
            return i
    return None
