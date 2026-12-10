import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path


def timestamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


@contextmanager
def connect(path: Path):
    with closing(sqlite3.connect(path, timeout=10)) as database:
        database.row_factory = sqlite3.Row
        database.execute("PRAGMA foreign_keys = ON")
        with database:
            yield database


@contextmanager
def write_transaction(path: Path):
    """Lock before reading stock or eligibility; commit or roll back both writes."""
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def initialize(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.executescript(
            Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        )
