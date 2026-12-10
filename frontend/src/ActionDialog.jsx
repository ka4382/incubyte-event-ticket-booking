import React, { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { due, localDateTime, rupees } from "./rules";

const submitLabel = {
  "Book tickets": "Confirm booking",
  "Cancel booking": "Confirm cancellation",
  Delete: "Delete event",
  "Add seats": "Add seats",
  "Add event": "Save event",
  Edit: "Save event",
};

function EventForm({ item }) {
  return (
    <div className="editor-grid">
      <label>
        Event code
        <input
          name="event_code"
          required
          defaultValue={item.event_code}
          maxLength="40"
        />
      </label>
      <label>
        Category
        <input
          name="category"
          list="genres"
          required
          defaultValue={item.category}
          maxLength="160"
        />
      </label>
      <datalist id="genres">
        {["Concert", "Theatre", "Conference", "Sports"].map((v) => (
          <option key={v} value={v} />
        ))}
      </datalist>
      <label className="wide">
        Event name
        <input name="name" required defaultValue={item.name} maxLength="160" />
      </label>
      <label className="wide">
        Venue
        <input
          name="venue"
          required
          defaultValue={item.venue}
          maxLength="160"
        />
      </label>
      <label className="wide">
        Start time
        <input
          name="starts_at"
          type="datetime-local"
          required
          defaultValue={item.starts_at ? localDateTime(item.starts_at) : ""}
        />
      </label>
      <label>
        Ticket price
        <input
          name="ticket_price"
          type="number"
          min="0"
          max="9999999.99"
          step="0.01"
          required
          defaultValue={item.ticket_price}
        />
      </label>
      {!item.id && (
        <label>
          Seats available
          <input
            name="seats_available"
            type="number"
            min="0"
            max="2000000000"
            step="1"
            required
          />
        </label>
      )}
    </div>
  );
}

export default function ActionDialog({
  choice,
  token,
  onClose,
  onSuccess,
  onFailure,
}) {
  const { kind, item = {} } = choice;
  const ref = useRef(null);
  const [count, setCount] = useState("1");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  const editing = kind === "Edit" || kind === "Add event";
  async function submit(e) {
    e.preventDefault();
    if (busy || unavailable) return;
    const data = Object.fromEntries(new FormData(e.currentTarget));
    let path, options;
    if (editing) {
      data.starts_at =
        item.starts_at && data.starts_at === localDateTime(item.starts_at)
          ? item.starts_at
          : new Date(data.starts_at).toISOString();
      if ("seats_available" in data)
        data.seats_available = Number(data.seats_available);
      path = "/events" + (item.id ? "/" + item.id : "");
      options = { method: item.id ? "PUT" : "POST", data };
    } else if (kind === "Book tickets") {
      path = "/events/" + item.id + "/book";
      options = { method: "POST", data: { tickets: Number(count) } };
    } else if (kind === "Add seats") {
      path = "/events/" + item.id + "/add-seats";
      options = { method: "POST", data: { seats: Number(count) } };
    } else if (kind === "Delete") {
      path = "/events/" + item.id;
      options = { method: "DELETE" };
    } else {
      path = "/bookings/" + item.id + "/cancel";
      options = { method: "POST" };
    }
    setBusy(true);
    setError("");
    try {
      await api(path, { ...options, token });
      onSuccess(
        {
          Edit: "Event updated.",
          "Add event": "Event added.",
          "Book tickets": "Booking confirmed.",
          "Add seats": "Seats added.",
          Delete: "Event deleted.",
          "Cancel booking": "Booking cancelled. Seats returned.",
        }[kind],
      );
    } catch (err) {
      setError(err.message);
      if (
        err.status === 409 &&
        ["Book tickets", "Cancel booking"].includes(kind)
      )
        setUnavailable(true);
      onFailure(err);
    } finally {
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-heading"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) onClose();
      }}
    >
      <div className="dialog-head">
        <h2 id="dialog-heading">{kind === "Edit" ? "Edit event" : kind}</h2>
        <button
          type="button"
          className="close"
          disabled={busy}
          onClick={onClose}
          aria-label="Close dialog"
        >
          ×
        </button>
      </div>
      <form onSubmit={submit} className="grid gap-4">
        {editing ? (
          <EventForm item={item} />
        ) : (
          <p className="dialog-event">{item.name || item.event_name}</p>
        )}
        {kind === "Book tickets" && (
          <>
            <label>
              Tickets
              <input
                type="number"
                min="1"
                step="1"
                max={item.seats_available}
                value={count}
                required
                onChange={(e) => setCount(e.target.value)}
              />
            </label>
            <div className="quote">
              <span>Total</span>
              <strong>{rupees(due(item.ticket_price, Number(count)))}</strong>
            </div>
          </>
        )}
        {kind === "Add seats" && (
          <label>
            Additional seats
            <input
              type="number"
              min="1"
              max="2000000000"
              step="1"
              value={count}
              required
              onChange={(e) => setCount(e.target.value)}
            />
          </label>
        )}
        {kind === "Delete" && <p>This removes the event from the catalog.</p>}
        {kind === "Cancel booking" && (
          <p>
            {item.tickets} {item.tickets === 1 ? "ticket will" : "tickets will"}{" "}
            return to the available seats.
          </p>
        )}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <div className="dialog-actions">
          <button
            type="button"
            disabled={busy}
            className="small-btn"
            onClick={onClose}
          >
            Back
          </button>
          <button
            className={kind === "Delete" ? "destructive" : "primary"}
            disabled={busy || unavailable}
          >
            {busy ? "Saving…" : submitLabel[kind]}
          </button>
        </div>
      </form>
    </dialog>
  );
}
