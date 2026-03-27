# mdsql

A CLI tool that executes SQL code blocks in Markdown files and inlines results as Markdown tables. Re-running updates results in place.

### Why?

Sharing SQL query results with colleagues for reporting or debugging usually means running queries one by one and wrestling with clunky UIs to copy-paste results. mdsql lets you write queries and prose in a single Markdown file, execute them all at once, and share the file — queries, context, and results together.

It also pairs well with AI assistants: have the AI generate a notebook of diagnostic queries, run it yourself against the database (without granting direct access), and hand the results back for analysis — all in one file.

## Installation

### Global install (recommended)

```bash
./install.sh
```

With database drivers:

```bash
./install.sh --extras postgres     # PostgreSQL
./install.sh --extras snowflake    # Snowflake
./install.sh --extras mysql        # MySQL
./install.sh --extras all          # all drivers
```

The script checks for Python 3.10+, installs `pipx` if needed, and makes `mdsql` available globally.

To uninstall: `./install.sh --uninstall`

### Development install

```bash
make dev           # creates .venv with editable install
make test          # run tests
```

SQLite works out of the box — no extra driver needed.

## Connection Configuration

### Config file: `~/.mdsql`

Create a TOML config file at `~/.mdsql` with named connections:

```toml
default = "dev"

[connections.dev]
url = "postgresql://user:pass@localhost/mydb"

[connections.prod]
url = "snowflake://user:token@account/db/schema?warehouse=wh&role=role"

[connections.local]
url = "sqlite:///~/notebooks/data.db"
```

The `default` key specifies which connection to use when `--db` is not provided.

### URL examples

| Backend    | URL format                                                          |
|------------|---------------------------------------------------------------------|
| SQLite     | `sqlite:///path/to/db.sqlite`                                       |
| PostgreSQL | `postgresql://user:pass@host:5432/dbname`                           |
| MySQL      | `mysql://user:pass@host:3306/dbname`                                |
| Snowflake  | `snowflake://user:token@account/db/schema?warehouse=wh&role=role`   |

## CLI Usage

```bash
mdsql run notebook.md                              # uses default connection from ~/.mdsql
mdsql run notebook.md --db prod                    # named connection from ~/.mdsql
mdsql run notebook.md --db sqlite:///test.db       # raw SQLAlchemy URL (contains ://)
mdsql run notebook.md --limit 50                   # max rows per result (default 100)
mdsql run notebook.md --dry-run                    # print to stdout, don't modify file
mdsql run notebook.md -o output.md                 # write to different file
mdsql run notebook.md --format                     # format all SQL blocks
```

Also works as: `python -m mdsql run notebook.md`

## Markdown Format Specification

### SQL Blocks

Write SQL inside standard fenced code blocks with the `sql` language tag:

````markdown
```sql
SELECT * FROM my_table LIMIT 5
```
````

Any valid SQL statement works, including `SHOW`, `DESCRIBE`, and multi-line queries.

### SQL Formatting

Add `format` after the language tag to auto-format SQL on each run:

````markdown
```sql format
select a,b from my_table where x=1 group by a order by b
```
````

After running, the SQL is reformatted in-place (keywords uppercased, indentation applied):

````markdown
```sql format
SELECT a,
       b
FROM my_table
WHERE x = 1
GROUP BY a
ORDER BY b
```
````

The `format` flag is preserved on the fence line, so formatting is reapplied on every run.

### Result Blocks

After execution, results are inserted directly below each SQL block, wrapped in HTML comment delimiters:

````markdown
```sql
SELECT * FROM my_table LIMIT 5
```

<!-- mdsql:result -->
| col1 | col2 |
|------|------|
| a    | b    |
<!-- /mdsql:result -->
````

- Results are standard markdown tables with a header row and separator.
- The `<!-- mdsql:result -->` / `<!-- /mdsql:result -->` delimiters are HTML comments — invisible when rendered (GitHub, VS Code preview, etc.).
- Re-running the notebook replaces existing result blocks in place (idempotent).
- If a query returns no rows: `_Query returned no rows._`
- If a query exceeds the row limit: `_Results truncated._` is appended below the table.

### Error Handling

If a query fails, the error is inlined in the result block instead of a table:

````markdown
```sql
SELECT * FROM nonexistent_table
```

<!-- mdsql:result -->
**Error:** `table 'NONEXISTENT_TABLE' does not exist`
<!-- /mdsql:result -->
````

One bad query does not stop execution of subsequent blocks.

## Full Example

````markdown
# Sales Analysis

## Top customers

```sql
SELECT customer_name, SUM(amount) AS total
FROM orders
GROUP BY customer_name
ORDER BY total DESC
LIMIT 5
```

<!-- mdsql:result -->
| customer_name | total  |
|---------------|--------|
| Acme Corp     | 150000 |
| Globex        | 120000 |
<!-- /mdsql:result -->

## Schema check

```sql
DESCRIBE TABLE orders
```

<!-- mdsql:result -->
| name          | type    | kind   |
|---------------|---------|--------|
| ORDER_ID      | NUMBER  | COLUMN |
| CUSTOMER_NAME | VARCHAR | COLUMN |
| AMOUNT        | NUMBER  | COLUMN |
<!-- /mdsql:result -->
````

## Rules for LLMs Writing mdsql Files

1. Put each SQL query in a fenced block with ` ```sql ` (or ` ```sql format ` for auto-formatting) and ` ``` `.
2. Do **not** manually write result blocks — `mdsql run` generates them.
3. Use markdown prose between SQL blocks for context and narrative.
4. Queries run independently; there is no shared state between blocks (each is a separate cursor execution).
5. Avoid wrapping queries in CTEs just for row limiting — use `--limit` instead.
