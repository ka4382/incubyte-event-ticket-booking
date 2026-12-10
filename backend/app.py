import os
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import auth, bookings, events
from backend.storage import initialize


def utc_now():
    return datetime.now(timezone.utc)


def create_app(database: Path, clock=utc_now, frontend_dist: Path | None = None):
    initialize(database)
    app = FastAPI(title="Ticket Desk", version="1.0")
    app.state.database = database
    app.state.clock = clock
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(events.admin_router)
    app.include_router(bookings.router)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        messages = [
            f"{'.'.join(map(str, item['loc'][1:]))}: {item['msg']}"
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": " | ".join(messages)})

    if frontend_dist and (frontend_dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    return app


def database_path():
    return Path(os.environ.get("TICKET_DB", "data/tickets.sqlite3"))


def create_default_app():
    frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    return create_app(database_path(), frontend_dist=frontend_dist)
