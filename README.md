# SQL Bomb Defusal Challenge

[![CI](https://github.com/Praso28/SQLBomb/actions/workflows/ci.yml/badge.svg)](https://github.com/Praso28/SQLBomb/actions/workflows/ci.yml)

A story-driven SQL puzzle game built with Streamlit. You play an analyst who has to write
SQL queries against a small investigation database to find the real bomb among decoys,
recover its defusal code and identify who planted it.

It is meant as a hands-on way to practise `SELECT`, filtering, `JOIN`s and CTEs.

**Play it live: https://sqlbomb.streamlit.app/**

## How it plays

| Stage | Goal | SQL you will likely need |
| --- | --- | --- |
| 1. Identify the real bomb | Pick the real device out of eight candidates | `WHERE`, `LIKE`, comparisons |
| 2. Defuse it | Find the activation code on the right component | `JOIN` between `bombs` and `bomb_components` |
| 3. Find the culprit | Trace who installed the device | Multi-table `JOIN` across `access_logs`, `suspects`, `bombs` |

Each stage has a story briefing, hints, example queries and a schema reference. When your
query returns the evidence for a stage, you are asked to confirm what you found before
moving on.

## Run it locally

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Praso28/SQLBomb.git
cd SQLBomb
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501.

Want to explore the data outside the game? `python init_database.py` writes the same data to
`database/tictictomb.db`, which you can open with any SQLite client.

## How queries are sandboxed

Players type arbitrary SQL, so the query engine (`backend/db.py`) is locked down:

- Every query runs against a **fresh in-memory SQLite database** seeded from
  `database/schema.sql` and `database/sample_data.sql`. Nothing a player does can affect
  another query or another player.
- A SQLite **authorizer** permits reads only. Writes, `ATTACH`, `PRAGMA` and schema changes
  are denied by the engine itself, not just by string matching.
- Only **one statement** per query is executed.
- A **2 second time limit** stops runaway queries such as unbounded recursive CTEs.
- Results are capped at **500 rows**.

`backend/game_logic.py` adds friendlier pre-checks so players get a clear message
(for example "Only SELECT queries are allowed") rather than a raw SQLite error.

## Project layout

```
app.py                  Streamlit entry point
frontend/streamlit_app.py  UI, story and stage flow
backend/db.py           Sandboxed query execution
backend/game_logic.py   Query validation and game-state updates
backend/utils.py        Stage completion rules
database/               Schema and seed data
tests/                  Unit tests and an end-to-end UI playthrough
```

## Development

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
```

The test suite covers the sandbox (blocked writes, timeouts, row cap), query validation,
the completion rule for every stage, and a full playthrough of the UI using Streamlit's
`AppTest` harness. CI runs lint and tests on Python 3.10 to 3.13 for every push and pull request.

## Deploy

The live app is hosted on [Streamlit Community Cloud](https://streamlit.io/cloud) and
redeploys from `main`. To host your own copy, create an app from this repository with
`app.py` as the main file and Python 3.10 or newer. No secrets or database server are needed.

## Tech

Python, Streamlit, SQLite, pytest, Ruff, GitHub Actions.
