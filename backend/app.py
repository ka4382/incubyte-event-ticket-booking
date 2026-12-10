from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI


def utc_now():
    return datetime.now(timezone.utc)


def create_app(database: Path, clock=utc_now):
    return FastAPI(title="Ticket Desk", version="1.0")
