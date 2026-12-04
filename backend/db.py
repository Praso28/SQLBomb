"""Sandboxed SQL execution for the game.

Every query runs against a fresh in-memory SQLite database built from
``database/schema.sql`` and ``database/sample_data.sql``. Nothing a player
types can change shared state, and the connection is further locked down:

* an authorizer allows reads only (no writes, ATTACH, PRAGMA, etc.),
* a progress handler aborts queries that run longer than ``QUERY_TIMEOUT_SECONDS``,
* at most ``MAX_ROWS`` rows are returned.
"""

from __future__ import annotations

import functools
import sqlite3
import time
from pathlib import Path

DATABASE_DIR = Path(__file__).resolve().parent.parent / "database"
SCHEMA_FILE = DATABASE_DIR / "schema.sql"
DATA_FILE = DATABASE_DIR / "sample_data.sql"

QUERY_TIMEOUT_SECONDS = 2.0
MAX_ROWS = 500
# Number of SQLite VM instructions between progress-handler checks.
_PROGRESS_INTERVAL = 10_000

_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
}


class QueryError(Exception):
    """A player-facing error raised when a query cannot be run."""


@functools.lru_cache(maxsize=1)
def _seed_script() -> str:
    return SCHEMA_FILE.read_text(encoding="utf-8") + "\n" + DATA_FILE.read_text(encoding="utf-8")


def _authorizer(action, arg1, arg2, db_name, trigger):  # noqa: ARG001 - sqlite3 callback signature
    if action in _ALLOWED_ACTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _new_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(_seed_script())
    conn.set_authorizer(_authorizer)
    return conn


def execute_query(query: str) -> list[dict]:
    """Run a read-only query and return its rows as a list of dicts.

    Raises ``QueryError`` with a readable message on any failure.
    """
    conn = _new_connection()
    deadline = time.monotonic() + QUERY_TIMEOUT_SECONDS
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, _PROGRESS_INTERVAL)
    try:
        cur = conn.execute(query)
        if cur.description is None:
            return []
        columns = [desc[0] for desc in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
        return [dict(zip(columns, row, strict=True)) for row in rows]
    except sqlite3.OperationalError as exc:
        if "interrupted" in str(exc):
            raise QueryError(
                f"Query took longer than {QUERY_TIMEOUT_SECONDS:g} seconds and was stopped."
            ) from exc
        if "not authorized" in str(exc):
            raise QueryError("That operation is not allowed. Only read-only SELECT queries are permitted.") from exc
        raise QueryError(str(exc)) from exc
    except (sqlite3.ProgrammingError, sqlite3.Warning) as exc:
        # "You can only execute one statement at a time." is a ProgrammingError on
        # Python 3.11+ but a sqlite3.Warning (not an sqlite3.Error) on 3.10.
        raise QueryError(str(exc)) from exc
    except sqlite3.Error as exc:
        raise QueryError(str(exc)) from exc
    finally:
        conn.close()
