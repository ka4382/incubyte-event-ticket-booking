import React, { useState } from "react";
import { canBook, canCancel, dateLabel, timeLabel, rupees } from "./rules";

const emptyFilters = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  price_min: "",
  price_max: "",
};
export function Filters({ onChange }) {
  const [filters, setFilters] = useState(emptyFilters);
  function field(key, label, type = "text") {
    return (
      <label key={key}>
        {label}
        <input
          type={type}
          min={type === "number" ? "0" : undefined}
          step={type === "number" ? "0.01" : undefined}
          placeholder={
            type === "text"
              ? key === "name"
                ? "Search by name"
                : "Any " + label.toLowerCase()
              : undefined
          }
          value={filters[key]}
          onChange={(e) => setFilters({ ...filters, [key]: e.target.value })}
        />
      </label>
    );
  }
  return (
    <form
      className="filters"
      onSubmit={(e) => {
        e.preventDefault();
        onChange({ ...filters });
      }}
    >
      <div className="filter-top">
        {field("name", "Event name")}
        {field("venue", "Venue")}
        {field("category", "Category")}
        <button className="primary">Search</button>
      </div>
      <div className="filter-options">
        <details>
          <summary>Date &amp; price range</summary>
          <div className="range-grid">
            {field("date_from", "From date", "date")}
            {field("date_to", "To date", "date")}
            {field("price_min", "Min price (₹)", "number")}
            {field("price_max", "Max price (₹)", "number")}
          </div>
        </details>
        <button
          className="text-btn"
          type="button"
          onClick={() => {
            setFilters(emptyFilters);
            onChange({});
          }}
        >
          Clear filters
        </button>
      </div>
    </form>
  );
}

export function EventCard({ event, now, manage, action }) {
  const soldOut = event.seats_available === 0;
  const past = Date.parse(event.starts_at) <= now;
  const date = new Date(event.starts_at);
  const palette =
    { concert: "mint", theatre: "peach", conference: "lilac", sports: "lemon" }[
      event.category.toLowerCase()
    ] || "blue";
  return (
    <article className="event-card">
      <div className={"poster " + palette}>
        <span className="poster-cat">{event.category}</span>
        <div className="poster-glyph" aria-hidden="true"></div>
        <div className="date-stub">
          <b>{date.toLocaleDateString(undefined, { day: "2-digit" })}</b>
          <span>{date.toLocaleDateString(undefined, { month: "short" })}</span>
        </div>
      </div>
      <div className="event-body">
        <div className="event-meta">
          <span>{event.event_code}</span>
          <span className={"stock" + (soldOut || past ? " inactive" : "")}>
            {past
              ? "Started"
              : soldOut
                ? "Sold out"
                : event.seats_available + " seats"}
          </span>
        </div>
        <h2>{event.name}</h2>
        <p className="venue">{event.venue}</p>
        <p className="schedule">
          {dateLabel(event.starts_at)} · {timeLabel(event.starts_at)}
        </p>
        {manage ? (
          <div className="admin-actions">
            {["Edit", "Add seats", "Delete"].map((name) => (
              <button
                key={name}
                className={name === "Delete" ? "danger-link" : "small-btn"}
                onClick={() => action(name, event)}
              >
                {name}
              </button>
            ))}
          </div>
        ) : (
          <div className="card-bottom">
            <div className="price">
              {rupees(event.ticket_price)}
              <small> / ticket</small>
            </div>
            <button
              className="small-btn"
              disabled={!canBook(event, now)}
              onClick={() => action("Book tickets", event)}
            >
              {past ? "Started" : soldOut ? "Sold out" : "Book tickets"}
            </button>
          </div>
        )}
      </div>
    </article>
  );
}

export function Receipt({ item, now, action }) {
  return (
    <article className="receipt">
      <div className="receipt-stub">
        <span>Booking</span>
        <b>#{item.id}</b>
      </div>
      <div className="receipt-info">
        <span
          className={"stock" + (item.status === "cancelled" ? " inactive" : "")}
        >
          {item.status === "confirmed" ? "Confirmed" : "Cancelled"}
        </span>
        <h2>{item.event_name}</h2>
        <p>
          {item.venue} · {dateLabel(item.starts_at)} ·{" "}
          {timeLabel(item.starts_at)}
        </p>
        <small>
          Booked {dateLabel(item.booked_at)} · {timeLabel(item.booked_at)}
        </small>
      </div>
      <div className="receipt-total">
        <b>{rupees(item.total_price)}</b>
        <small>
          {item.tickets} {item.tickets === 1 ? "ticket" : "tickets"}
        </small>
        {canCancel(item, now) && (
          <button
            className="text-btn"
            onClick={() => action("Cancel booking", item)}
          >
            Cancel booking
          </button>
        )}
      </div>
    </article>
  );
}
