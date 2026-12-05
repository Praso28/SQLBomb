import pytest

from backend import db
from backend.db import QueryError, execute_query


def test_select_returns_rows_as_dicts():
    rows = execute_query("SELECT bomb_id, location FROM bombs ORDER BY bomb_id")
    assert len(rows) == 8
    assert rows[1] == {"bomb_id": 2, "location": "Airport"}


def test_joins_and_ctes_work():
    rows = execute_query(
        "WITH airport AS (SELECT bomb_id FROM bombs WHERE location = 'Airport') "
        "SELECT COUNT(*) AS n FROM bomb_components bc JOIN airport a ON bc.bomb_id = a.bomb_id"
    )
    assert rows == [{"n": 4}]


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM bombs",
        "UPDATE bombs SET location = 'x'",
        "INSERT INTO suspects (name) VALUES ('x')",
        "DROP TABLE bombs",
        "CREATE TABLE t (x)",
        "ATTACH DATABASE '/tmp/evil.db' AS evil",
        "PRAGMA table_info(bombs)",
    ],
)
def test_writes_and_admin_statements_are_blocked(query):
    with pytest.raises(QueryError):
        execute_query(query)


def test_each_query_gets_a_fresh_database():
    # Even if a write somehow got through, it could not leak into the next query.
    before = execute_query("SELECT COUNT(*) AS n FROM bombs")
    with pytest.raises(QueryError):
        execute_query("DELETE FROM bombs")
    assert execute_query("SELECT COUNT(*) AS n FROM bombs") == before


def test_multiple_statements_are_rejected():
    with pytest.raises(QueryError):
        execute_query("SELECT 1; SELECT 2")


def test_runaway_query_times_out(monkeypatch):
    monkeypatch.setattr(db, "QUERY_TIMEOUT_SECONDS", 0.2)
    with pytest.raises(QueryError, match="longer than"):
        execute_query(
            "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c"
        )


def test_row_limit(monkeypatch):
    monkeypatch.setattr(db, "MAX_ROWS", 10)
    rows = execute_query("SELECT * FROM bombs, suspects")
    assert len(rows) == 10


def test_syntax_errors_are_reported():
    with pytest.raises(QueryError, match="syntax error"):
        execute_query("SELEC * FROM bombs")
