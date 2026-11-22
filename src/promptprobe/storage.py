import sqlite3
from contextlib import closing
from pathlib import Path

from promptprobe.models import Run

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    target TEXT NOT NULL,
    started TEXT NOT NULL,
    data TEXT NOT NULL
)
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute(SCHEMA)
    return connection


def save_run(path: Path, run: Run) -> None:
    with closing(connect(path)) as connection, connection:
        connection.execute(
            "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?)",
            (run.id, run.target, run.started.isoformat(), run.model_dump_json()),
        )


def load_runs(path: Path) -> list[Run]:
    with closing(connect(path)) as connection, connection:
        rows = connection.execute("SELECT data FROM runs ORDER BY started").fetchall()
    return [Run.model_validate_json(row[0]) for row in rows]


def load_run(path: Path, run_id: str) -> Run:
    with closing(connect(path)) as connection, connection:
        row = connection.execute("SELECT data FROM runs WHERE id = ?", (run_id,)).fetchone()
    if not row:
        raise KeyError(f"Run {run_id} not found in {path}")
    return Run.model_validate_json(row[0])
