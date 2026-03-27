import click

from mdsql import __version__
from mdsql.runner import run_notebook


@click.group()
@click.version_option(version=__version__, prog_name="mdsql")
def main():
    """mdsql - Lightweight Markdown SQL Notebook.

    Executes SQL code blocks in markdown files and inlines results as markdown
    tables. Re-running updates results in place.

    \b
    Connection config (~/.mdsql):
      default = "dev"
      [connections.dev]
      url = "postgresql://user:pass@localhost/mydb"

    \b
    --db accepts a connection name from ~/.mdsql or a raw SQLAlchemy URL
    (any value containing :// is treated as a URL).

    \b
    Markdown format:
      - SQL goes in fenced ```sql blocks
      - Results are wrapped in <!-- mdsql:result --> delimiters
      - Errors are inlined as **Error:** `message`
      - Re-running replaces existing results (idempotent)
    """


@main.command()
@click.argument("notebook", type=click.Path(exists=True))
@click.option("--limit", default=100, show_default=True, help="Max rows per result.")
@click.option("--dry-run", is_flag=True, help="Print output to stdout instead of writing.")
@click.option("-o", "--output", type=click.Path(), default=None, help="Write to a different file.")
@click.option("--db", "database_url", default=None, help="Connection name or SQLAlchemy URL.")
@click.option("--format", "format_sql", is_flag=True, help="Format all SQL blocks, even without the format flag.")
def run(notebook, limit, dry_run, output, database_url, format_sql):
    """Execute SQL blocks in a markdown notebook and inline results.

    \b
    Examples:
      mdsql run notebook.md                         # uses default connection
      mdsql run notebook.md --db prod                # named connection from ~/.mdsql
      mdsql run notebook.md --db sqlite:///test.db   # raw SQLAlchemy URL
      mdsql run notebook.md --limit 50
      mdsql run notebook.md --dry-run
      mdsql run notebook.md -o output.md
      mdsql run notebook.md --format
    """
    run_notebook(notebook, limit=limit, dry_run=dry_run, output=output, database_url=database_url, format_sql=format_sql)
