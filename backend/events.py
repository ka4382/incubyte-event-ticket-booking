import sqlite3
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from backend.auth import current_user, require_admin
from backend.storage import connect, timestamp

router = APIRouter(
    prefix="/api/events", tags=["Events"], dependencies=[Depends(current_user)]
)
Price = Annotated[Decimal, Field(ge=0, max_digits=9, decimal_places=2)]
Text = Annotated[str, Field(min_length=1, max_length=160)]
Count = Annotated[int, Field(strict=True, ge=1, le=2_000_000_000)]
Stock = Annotated[int, Field(strict=True, ge=0, le=2_000_000_000)]


class EventFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    event_code: str = Field(min_length=1, max_length=40)
    name: Text
    venue: Text
    category: Text
    starts_at: AwareDatetime
    ticket_price: Price

    @field_validator("event_code")
    @classmethod
    def canonical_code(cls, value):
        return value.upper()

    def sql_fields(self):
        return (
            self.event_code,
            self.name,
            self.venue,
            self.category,
            timestamp(self.starts_at),
            int(self.ticket_price * 100),
        )


class EventCreate(EventFields):
    seats_available: Stock


class EventEdit(EventFields):
    seats_available: Stock | None = None


class AddSeats(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seats: Count


def money(minor):
    return f"{minor // 100}.{minor % 100:02d}"


def event_view(row):
    data = dict(row)
    data["ticket_price"] = money(data.pop("price_minor"))
    return data


def event_row(db, event_id):
    event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if event is None:
        raise HTTPException(404, "Event not found")
    return event


@router.get("")
@router.get("/search")
def list_events(
    request: Request,
    name: str = "",
    venue: str = "",
    category: str = "",
    date_from: AwareDatetime | None = None,
    date_to: AwareDatetime | None = None,
    price_min: Price | None = None,
    price_max: Price | None = None,
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Start of date range must precede the end")
    if price_min is not None and price_max is not None and price_min > price_max:
        raise HTTPException(422, "Minimum price must not exceed maximum price")
    clauses = ["starts_at > ?"]
    args = [timestamp(request.app.state.clock())]
    for column, value in (("name", name), ("venue", venue), ("category", category)):
        if value.strip():
            clauses.append(f"instr(lower({column}), lower(?)) > 0")
            args.append(value.strip())
    for clause, value, convert in (
        ("starts_at >= ?", date_from, timestamp),
        ("starts_at <= ?", date_to, timestamp),
        ("price_minor >= ?", price_min, lambda p: int(p * 100)),
        ("price_minor <= ?", price_max, lambda p: int(p * 100)),
    ):
        if value is not None:
            clauses.append(clause)
            args.append(convert(value))
    with connect(request.app.state.database) as db:
        rows = db.execute(
            "SELECT * FROM events WHERE "
            + " AND ".join(clauses)
            + " ORDER BY starts_at,id",
            args,
        )
        return [event_view(row) for row in rows]


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
def create_event(body: EventCreate, request: Request):
    with connect(request.app.state.database) as db:
        try:
            cursor = db.execute(
                """INSERT INTO events(event_code,name,venue,category,starts_at,price_minor,seats_available)
                                   VALUES(?,?,?,?,?,?,?)""",
                (*body.sql_fields(), body.seats_available),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Event code already exists") from exc
        return event_view(event_row(db, cursor.lastrowid))


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def update_event(event_id: int, body: EventEdit, request: Request):
    with connect(request.app.state.database) as db:
        try:
            cursor = db.execute(
                """UPDATE events SET event_code=?, name=?, venue=?, category=?, starts_at=?,
                                   price_minor=?, seats_available=coalesce(?,seats_available) WHERE id=?""",
                (*body.sql_fields(), body.seats_available, event_id),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Event code already exists") from exc
        if not cursor.rowcount:
            raise HTTPException(404, "Event not found")
        return event_view(event_row(db, event_id))


@router.post("/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(event_id: int, body: AddSeats, request: Request):
    with connect(request.app.state.database) as db:
        db.execute(
            "UPDATE events SET seats_available=seats_available+? WHERE id=?",
            (body.seats, event_id),
        )
        return event_view(event_row(db, event_id))


@router.delete("/{event_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_event(event_id: int, request: Request):
    with connect(request.app.state.database) as db:
        try:
            cursor = db.execute("DELETE FROM events WHERE id=?", (event_id,))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(
                409, "This event has booking history and cannot be deleted"
            ) from exc
        if not cursor.rowcount:
            raise HTTPException(404, "Event not found")
    return Response(status_code=204)


admin_router = APIRouter(
    prefix="/api/admin", tags=["Administration"], dependencies=[Depends(require_admin)]
)


@admin_router.get("/events")
def staff_inventory(request: Request):
    with connect(request.app.state.database) as db:
        rows = db.execute("SELECT * FROM events ORDER BY starts_at,id")
        return [event_view(row) for row in rows]
