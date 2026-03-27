from __future__ import annotations

import os
import sys
import tempfile

from mdsql.config import load_config
from mdsql.connection import connect, execute_query
from mdsql.formatter import format_table, format_error
from mdsql.parser import parse, apply_formatting, inject_results


def run_notebook(
    path: str,
    *,
    limit: int = 100,
    dry_run: bool = False,
    output: str | None = None,
    database_url: str | None = None,
    format_sql: bool = False,
) -> None:
    """Execute all SQL blocks in a markdown file and write results back."""
    with open(path, "r") as f:
        lines = f.read().splitlines()

    blocks = parse(lines)
    if not blocks:
        print("No SQL blocks found.", file=sys.stderr)
        return

    # Apply SQL formatting then re-parse
    if format_sql:
        for b in blocks:
            b.format = True
    if any(b.format for b in blocks):
        lines = apply_formatting(lines, blocks)
        blocks = parse(lines)

    cfg = load_config(database_url=database_url)
    conn = connect(cfg)

    results: list[str] = []
    try:
        for block in blocks:
            print(f"  Executing: {block.sql[:60]}...", file=sys.stderr)
            try:
                qr = execute_query(conn, block.sql, limit=limit)
                results.append(format_table(qr))
            except Exception as exc:
                results.append(format_error(str(exc)))
    finally:
        conn.close()

    new_lines = inject_results(lines, blocks, results)
    content = "\n".join(new_lines)
    # Preserve trailing newline if original had one
    if not content.endswith("\n"):
        content += "\n"

    if dry_run:
        sys.stdout.write(content)
    else:
        dest = output or path
        _atomic_write(dest, content)
        print(f"  Written: {dest}", file=sys.stderr)


def _atomic_write(path: str, content: str) -> None:
    """Write content to path atomically via temp file + rename."""
    dir_name = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(content)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise
