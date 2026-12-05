"""End-to-end playthrough of the Streamlit UI using Streamlit's AppTest harness."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.test_game_logic import STAGE_SOLUTIONS

APP = str(Path(__file__).resolve().parent.parent / "app.py")
ANSWERS = {1: "Airport", 2: "221", 3: "sarah connor"}  # answers are case-insensitive


def _run_query(at: AppTest, query: str) -> AppTest:
    at.text_area(key="sql_query_input").input(query)
    at.button(key="execute_query_button").click()
    return at.run()


def test_full_playthrough():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception

    at.button(key="start_mission").click()
    at.run()
    assert at.session_state.game_state["game_started"]

    for stage in (1, 2, 3):
        assert at.session_state.game_state["current_stage"] == stage
        _run_query(at, STAGE_SOLUTIONS[stage])
        assert not at.exception
        assert at.session_state.verification_needed

        at.text_input(key="verification_input").input(ANSWERS[stage])
        at.button(key="verify_button").click()
        at.run()
        assert not at.exception

    assert at.session_state.game_state["game_completed"]


def test_rejected_and_failing_queries_show_errors():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="start_mission").click()
    at.run()

    _run_query(at, "DROP TABLE bombs")
    assert any("Only SELECT" in e.value for e in at.error)

    _run_query(at, "SELECT nope FROM bombs")
    assert at.session_state.game_state["last_query_error"]
    assert "no such column" in at.session_state.game_state["last_query_error"]
    assert not at.exception
