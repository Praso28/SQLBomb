import pytest

from backend.db import execute_query
from backend.game_logic import check_query, is_correct_answer, update_game_state
from backend.utils import check_stage_completion

STAGE_SOLUTIONS = {
    1: """
        SELECT bomb_id, location, signal_strength, battery_level, frequency_pattern,
               device_signature, last_maintained
        FROM bombs
        WHERE signal_strength > 95 AND battery_level > 90 AND device_signature LIKE 'B9Z%'
    """,
    2: """
        SELECT bc.bomb_id, bc.component_name, bc.material, bc.activation_code
        FROM bomb_components bc
        JOIN bombs b ON bc.bomb_id = b.bomb_id
        WHERE b.location = 'Airport' AND bc.material IN ('Titanium', 'Gold')
    """,
    3: """
        SELECT s.name, a.action_performed, a.bomb_id, b.location
        FROM access_logs a
        JOIN suspects s ON s.suspect_id = a.suspect_id
        JOIN bombs b ON b.bomb_id = a.bomb_id
        WHERE b.location = 'Airport' AND a.action_performed = 'Installation'
    """,
}


@pytest.mark.parametrize("stage", [1, 2, 3])
def test_solution_queries_pass_validation_and_complete_stage(stage):
    query = STAGE_SOLUTIONS[stage]
    assert check_query(query) == (True, "")
    assert check_stage_completion(stage, execute_query(query))


@pytest.mark.parametrize(
    "stage, query",
    [
        (1, "SELECT bomb_id, location FROM bombs WHERE location = 'Airport'"),  # missing evidence columns
        (1, "SELECT * FROM bombs WHERE location = 'Stadium'"),  # decoy
        (2, "SELECT * FROM bomb_components WHERE bomb_id = 7"),  # decoy with a Gold 221 circuit
        (3, "SELECT s.name, a.action_performed, a.bomb_id FROM access_logs a "
            "JOIN suspects s USING (suspect_id) WHERE a.bomb_id = 1"),
    ],
)
def test_wrong_queries_do_not_complete_stage(stage, query):
    assert not check_stage_completion(stage, execute_query(query))


def test_stage_queries_do_not_cross_complete():
    assert not check_stage_completion(2, execute_query(STAGE_SOLUTIONS[1]))
    assert not check_stage_completion(4, execute_query(STAGE_SOLUTIONS[1]))
    assert not check_stage_completion(1, [])


def test_update_game_state_records_bomb_and_clue():
    state = {"bomb_id": None, "clues_found": []}
    assert update_game_state(1, execute_query(STAGE_SOLUTIONS[1]), state)
    assert state["bomb_id"] == 2
    assert state["clues_found"] == ["Stage 1 complete: Bomb identified"]


@pytest.mark.parametrize(
    "query",
    [
        "SELECT * FROM bombs",
        "  select location from bombs;  ",
        "WITH x AS (SELECT 1) SELECT * FROM x",
        "-- find the airport\nSELECT * FROM bombs WHERE location = 'Airport'",
        "SELECT * FROM suspects WHERE name = 'Drop Table'",  # keyword inside a string literal
        "SELECT replace(location, 'a', 'b') FROM bombs",
    ],
)
def test_check_query_accepts(query):
    ok, msg = check_query(query)
    assert ok, msg


@pytest.mark.parametrize(
    "query",
    [
        "",
        "   ",
        "DELETE FROM bombs",
        "SELECT 1; DROP TABLE bombs",
        "SELECT * FROM sqlite_master",
        "PRAGMA table_info(bombs)",
        "SELECT 1 " + "x" * 6000,
    ],
)
def test_check_query_rejects(query):
    ok, msg = check_query(query)
    assert not ok
    assert msg


def test_is_correct_answer_is_case_and_space_insensitive():
    assert is_correct_answer("  airport ", "Airport")
    assert is_correct_answer("SARAH CONNOR", "Sarah Connor")
    assert not is_correct_answer("Stadium", "Airport")
