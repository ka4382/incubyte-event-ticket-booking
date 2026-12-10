from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from backend.auth import current_user
from backend.events import Count, event_row, money
from backend.storage import connect, timestamp, write_transaction

router = APIRouter(prefix="/api", tags=["Bookings"])


class Purchase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tickets: Count


RECEIPTS = """SELECT b.id,b.user_id,b.event_id,b.tickets,b.total_minor,b.booked_at,b.status,
                     e.name AS event_name,e.venue,e.starts_at,e.event_code
              FROM bookings b JOIN events e ON e.id=b.event_id"""


def receipt_view(row):
    data = dict(row)
    data["total_price"] = money(data.pop("total_minor"))
    return data


def booking_row(db, booking_id):
    row = db.execute(RECEIPTS + " WHERE b.id=?", (booking_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Booking not found")
    return row


@router.get("/bookings/me")
def my_bookings(request: Request, user=Depends(current_user)):
    with connect(request.app.state.database) as db:
        rows = db.execute(
            RECEIPTS + " WHERE b.user_id=? ORDER BY b.booked_at DESC,b.id DESC",
            (user["id"],),
        )
        return [receipt_view(row) for row in rows]


@router.post("/events/{event_id}/book", status_code=201)
def book(event_id: int, body: Purchase, request: Request, user=Depends(current_user)):
    with write_transaction(request.app.state.database) as db:
        now = timestamp(request.app.state.clock())
        event = event_row(db, event_id)
        if event["starts_at"] <= now:
            raise HTTPException(409, "This event has already started")
        if body.tickets > event["seats_available"]:
            raise HTTPException(409, "Not enough seats are available")
        db.execute(
            "UPDATE events SET seats_available=seats_available-? WHERE id=?",
            (body.tickets, event_id),
        )
        cursor = db.execute(
            """INSERT INTO bookings(user_id,event_id,tickets,total_minor,booked_at,status)
               VALUES(?,?,?,?,?,'confirmed')""",
            (
                user["id"],
                event_id,
                body.tickets,
                event["price_minor"] * body.tickets,
                now,
            ),
        )
        return receipt_view(booking_row(db, cursor.lastrowid))


@router.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: int, request: Request, user=Depends(current_user)):
    with write_transaction(request.app.state.database) as db:
        row = booking_row(db, booking_id)
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "Only the booking owner can cancel")
        if row["status"] == "cancelled":
            raise HTTPException(409, "Booking was already cancelled")
        if row["starts_at"] <= timestamp(request.app.state.clock()):
            raise HTTPException(409, "The event has started; cancellation is closed")
        db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        db.execute(
            "UPDATE events SET seats_available=seats_available+? WHERE id=?",
            (row["tickets"], row["event_id"]),
        )
        return receipt_view(booking_row(db, booking_id))
