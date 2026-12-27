"""Read-only access to the clean sales data.

The agents reach the data only through run_query(). The limits are in this code,
so they hold even if a model writes a bad query.

Each query runs in its own short-lived process. Some queries can keep SQLite busy
before its own time limit starts to work, and a separate process can always be
stopped. It also never receives the API keys. The process copies only the chosen
machine's table into memory, so the query can never reach the other machine or the file.
"""

import json
import math
import os
import sqlite3
import subprocess
import sys
import time
import urllib.parse
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

DATABASE = Path(__file__).resolve().parent.parent / "data" / "sales.db"

TABLES = {1: "machine_1", 2: "machine_2"}

TIME_LIMIT = 5.0        # seconds for one query
START_TIME = 2.0        # extra seconds for the process to start
MEMORY_LIMIT = 200_000_000  # bytes SQLite may use
MAX_ROWS = 200          # rows returned
MAX_TEXT = 50_000       # characters in the whole result
MAX_ERROR = 300         # characters in an error message

TOO_LONG = "The query took too long and was stopped."
TOO_LARGE = "The result is too large. Ask for fewer rows or columns."

SQLITE_LIMITS = {
    sqlite3.SQLITE_LIMIT_SQL_LENGTH: 10_000,  # characters in the query
    sqlite3.SQLITE_LIMIT_LENGTH: 100_000,     # size of one value or row
    sqlite3.SQLITE_LIMIT_COLUMN: 50,
    sqlite3.SQLITE_LIMIT_EXPR_DEPTH: 100,
    sqlite3.SQLITE_LIMIT_COMPOUND_SELECT: 20,
    sqlite3.SQLITE_LIMIT_ATTACHED: 0,
}

# Any function that is not listed here is refused. "like" is also the LIKE operator.
FUNCTIONS = {
    "count", "sum", "total", "avg", "min", "max", "round", "abs",
    "date", "time", "datetime", "strftime", "julianday",
    "lower", "upper", "length", "substr", "trim", "like",
    "coalesce", "ifnull", "nullif", "iif",
    "row_number", "rank", "dense_rank", "lag", "lead", "first_value", "last_value",
}


class QueryError(Exception):
    """A query that was refused, stopped or wrong. The message is safe to show."""


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    truncated: bool     # True if there were more than MAX_ROWS rows


def run_query(machine, sql, path=DATABASE):
    """Run one SELECT query on one machine's table and return a QueryResult."""
    if machine not in TABLES:
        raise QueryError("Choose machine 1 or 2.")
    if not sql.lstrip().lower().startswith(("select", "with")):
        raise QueryError("Only SELECT queries are allowed.")
    if not path.exists():
        raise QueryError("The sales database is missing. Run notebooks/02_clean.ipynb to create it.")

    request = json.dumps({"table": TABLES[machine], "sql": sql, "path": str(path.resolve()),
                          "time_limit": TIME_LIMIT})
    try:
        process = subprocess.run(
            [sys.executable, "-I", __file__], input=request, capture_output=True, text=True,
            timeout=TIME_LIMIT + START_TIME,
            # Pass on only what Windows needs to start Python, not the API keys.
            env={name: os.environ[name] for name in ("SYSTEMROOT",) if name in os.environ},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise QueryError(TOO_LONG) from None
    if process.returncode != 0:
        raise QueryError("The query could not be run.")

    answer = json.loads(process.stdout)
    if "error" in answer:
        raise QueryError(answer["error"])
    return QueryResult(answer["columns"], [tuple(row) for row in answer["rows"]], answer["truncated"])


def _run_in_this_process(table, sql, path, time_limit):
    """Run the query with every limit in place. Only the separate process calls this."""
    deadline = time.monotonic() + time_limit
    try:
        with closing(sqlite3.connect(":memory:")) as connection:
            _copy_table(connection, table, Path(path))
            _protect(connection, table, deadline)
            cursor = connection.execute(sql)
            columns = [column[0] for column in cursor.description]
            return _read(cursor, columns)
    except MemoryError:
        raise QueryError("The query needs too much memory and was stopped.") from None
    except (sqlite3.Error, ValueError) as error:
        if time.monotonic() >= deadline:
            raise QueryError(TOO_LONG) from None
        raise QueryError(f"The query was refused: {error}"[:MAX_ERROR]) from None


def _read_only_address(path):
    """Return the address that makes SQLite open the file read-only."""
    address = urllib.parse.quote(path.as_posix(), safe="/:")
    # C:/folder needs one more slash. /folder and //server/folder are ready to use.
    return f"file://{'' if address.startswith('/') else '/'}{address}?mode=ro"


def _copy_table(connection, table, path):
    """Copy one table from the file into the empty in-memory database."""
    with closing(sqlite3.connect(_read_only_address(path), uri=True)) as source:
        found = source.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
        if found is None:
            raise QueryError("The sales database is incomplete. Run notebooks/02_clean.ipynb again.")
        connection.execute(found[0])
        rows = source.execute(f"SELECT * FROM {table}")
        marks = ", ".join("?" * len(rows.description))
        connection.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
    connection.commit()


def _protect(connection, table, deadline):
    """Set the limits on a new connection, before any query runs."""
    connection.execute(f"PRAGMA hard_heap_limit = {MEMORY_LIMIT}")
    connection.execute("PRAGMA temp_store = MEMORY")  # write no temporary files
    connection.execute("PRAGMA query_only = ON")
    for limit, value in SQLITE_LIMITS.items():
        connection.setlimit(limit, value)
    # Without this, SQLite reads a misspelled column in double quotes as text.
    connection.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)

    def authorize(action, first, second, _database, _source):
        allowed = (
            action == sqlite3.SQLITE_SELECT
            # An empty column name means that rows are counted but no value is read.
            or (action == sqlite3.SQLITE_READ and (first == table or second == ""))
            or (action == sqlite3.SQLITE_FUNCTION and second.lower() in FUNCTIONS)
        )
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    connection.set_authorizer(authorize)
    connection.set_progress_handler(lambda: time.monotonic() >= deadline, 1000)


def _read(cursor, columns):
    rows = []
    size = sum(len(column) for column in columns)
    if size > MAX_TEXT:
        raise QueryError(TOO_LARGE)
    for row in cursor:
        if len(rows) == MAX_ROWS:
            return QueryResult(columns, rows, truncated=True)
        for value in row:
            if isinstance(value, bytes) or (isinstance(value, float) and not math.isfinite(value)):
                raise QueryError("The result has a value that cannot be shown.")
            size += len(str(value))
        if size > MAX_TEXT:
            raise QueryError(TOO_LARGE)
        rows.append(row)
    return QueryResult(columns, rows, truncated=False)


if __name__ == "__main__":
    try:
        result = _run_in_this_process(**json.load(sys.stdin))
        print(json.dumps({"columns": result.columns, "rows": result.rows, "truncated": result.truncated}))
    except QueryError as error:
        print(json.dumps({"error": str(error)}))
