"""Query validation and game-state transitions."""

from __future__ import annotations

import re

from backend.utils import check_stage_completion

# Friendly pre-checks. The real enforcement is the read-only sandbox in backend/db.py;
# these exist so players get a clear message instead of a low-level SQLite error.
_FORBIDDEN_KEYWORDS = re.compile(
    r"\b(drop|delete|update|insert|alter|create|truncate|attach|detach|pragma|vacuum|reindex)\b"
)
_SYSTEM_TABLES = re.compile(r"\bsqlite_\w+\b")
_STRING_LITERAL = re.compile(r"'(?:[^']|'')*'")
_LINE_COMMENT = re.compile(r"--[^\n]*")
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)

MAX_QUERY_LENGTH = 5_000


def _strip_literals_and_comments(query: str) -> str:
    query = _BLOCK_COMMENT.sub(" ", query)
    query = _LINE_COMMENT.sub(" ", query)
    return _STRING_LITERAL.sub("''", query)


def check_query(query: str) -> tuple[bool, str]:
    """Return ``(ok, message)``. ``message`` explains why a query was rejected."""
    if not query or not query.strip():
        return False, "Type a SQL query first."
    if len(query) > MAX_QUERY_LENGTH:
        return False, f"Queries are limited to {MAX_QUERY_LENGTH:,} characters."

    code = _strip_literals_and_comments(query).strip().lower()
    if not (code.startswith("select") or code.startswith("with")):
        return False, "Only SELECT queries (optionally starting with WITH) are allowed."
    if ";" in code.rstrip(" ;\n\t"):
        return False, "Run one statement at a time."
    match = _FORBIDDEN_KEYWORDS.search(code)
    if match:
        return False, f"'{match.group(1).upper()}' is not allowed. This terminal is read-only."
    if _SYSTEM_TABLES.search(code):
        return False, "System tables are off limits. Stick to the game's tables."
    return True, ""


def validate_query(query: str) -> bool:
    """Backward-compatible boolean wrapper around :func:`check_query`."""
    return check_query(query)[0]


def update_game_state(current_stage: int, results: list[dict], game_state: dict) -> bool:
    """Update ``game_state`` from a query result. Returns whether the stage was completed."""
    if not check_stage_completion(current_stage, results):
        return False

    if current_stage == 1:
        for row in results:
            if "Airport" in str(row.get("location", "")):
                game_state["bomb_id"] = row.get("bomb_id")
                break
        game_state["clues_found"].append("Stage 1 complete: Bomb identified")
    elif current_stage == 2:
        game_state["clues_found"].append("Stage 2 complete: Defusal mechanism found")
    elif current_stage == 3:
        game_state["clues_found"].append("Stage 3 complete: Suspect identified")
    return True


def is_correct_answer(given: str, expected: str) -> bool:
    """Compare a verification answer, ignoring case and surrounding whitespace."""
    return given.strip().casefold() == expected.strip().casefold()
