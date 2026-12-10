from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from backend.auth import current_user
from backend.events import Count, event_row, money
from backend.storage import connect, timestamp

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


@router.get("/bookings/me")
def my_bookings(request: Request, user=Depends(current_user)):
    with connect(request.app.state.database) as db:
        rows = db.execute(RECEIPTS + " WHERE b.user_id=? ORDER BY b.booked_at DESC,b.id DESC", (user["id"],))
        return [receipt_view(row) for row in rows]


@router.post("/events/{event_id}/book", status_code=201)
def book(event_id: int, body: Purchase, request: Request, user=Depends(current_user)):
    with connect(request.app.state.database) as db:
        # Acquire the write lock before checking time, stock, and the price being charged.
        db.execute("BEGIN IMMEDIATE")
        now = timestamp(request.app.state.clock())
        event = event_row(db, event_id)
        if event["starts_at"] <= now:
            raise HTTPException(409, "This event has already started")
        if body.tickets > event["seats_available"]:
            raise HTTPException(409, "Not enough seats are available")
        db.execute("UPDATE events SET seats_available=seats_available-? WHERE id=?", (body.tickets, event_id))
        cursor = db.execute(
            """INSERT INTO bookings(user_id,event_id,tickets,total_minor,booked_at,status)
               VALUES(?,?,?,?,?,'confirmed')""",
            (user["id"], event_id, body.tickets, event["price_minor"] * body.tickets, now),
        )
        return receipt_view(db.execute(RECEIPTS + " WHERE b.id=?", (cursor.lastrowid,)).fetchone())
