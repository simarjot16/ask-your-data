"""Run SQL that a model wrote, without trusting it.

Safety does not depend on the prompt or on searching the SQL for bad words. SQLite itself
opens the file read-only and asks authorise() about every table, column and function used.
"""

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from .schema import BLOCKED_COLUMNS, TABLES

DATABASE = Path(__file__).resolve().parent.parent / "data" / "shop.db"
MAX_ROWS = 500
TIMEOUT_SECONDS = 5
MAX_VALUE_BYTES = 100_000

ALLOWED_FUNCTIONS = set(
    "abs avg ceil ceiling coalesce count cume_dist date datetime dense_rank first_value floor "
    "group_concat ifnull iif instr julianday lag last_value lead length like lower ltrim max min "
    "nth_value ntile nullif percent_rank rank replace round row_number rtrim sign sqrt strftime "
    "substr substring sum total trim upper".split()
)


class QueryError(ValueError):
    """The query was refused or failed. The message is safe to show."""


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    truncated: bool


def run_query(sql: str, path: Path = DATABASE) -> QueryResult:
    refused: list[str] = []

    def authorise(action, first, second, _database, _source):
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            if (first, second) in BLOCKED_COLUMNS:
                refused.append(f"The column {first}.{second} holds personal data and cannot be read.")
                return sqlite3.SQLITE_DENY
            if first in TABLES or first.startswith("sqlite_autoindex"):
                return sqlite3.SQLITE_OK
            # Temporary results, such as a WITH clause, have no column name to check.
            if not second:
                return sqlite3.SQLITE_OK
            refused.append(f"The table {first} is not available.")
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION:
            if second.lower() in ALLOWED_FUNCTIONS:
                return sqlite3.SQLITE_OK
            refused.append(f"The function {second} is not available.")
            return sqlite3.SQLITE_DENY
        refused.append("Only SELECT queries are allowed.")
        return sqlite3.SQLITE_DENY

    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
        connection.set_authorizer(authorise)
        deadline = time.monotonic() + TIMEOUT_SECONDS
        connection.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
        cursor = connection.execute(sql)
        if cursor.description is None:
            raise QueryError("The query returned nothing. Only SELECT queries are allowed.")
        rows = cursor.fetchmany(MAX_ROWS + 1)
        columns = [column[0] for column in cursor.description]
    except sqlite3.Error as exc:
        if refused:
            raise QueryError(refused[0]) from exc
        if "interrupted" in str(exc):
            raise QueryError(f"The query took longer than {TIMEOUT_SECONDS} seconds and was stopped.") from exc
        raise QueryError(f"The database could not run this query: {exc}") from exc
    finally:
        connection.close()
    return QueryResult(columns, rows[:MAX_ROWS], len(rows) > MAX_ROWS)
