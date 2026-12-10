import React, { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Account, { Brand } from "./Account";
import { api } from "./api";
import { EventCard, Filters, Receipt } from "./Catalog";
import ActionDialog from "./ActionDialog";
import { requestFilters } from "./rules";
import "./style.css";

function getSession() {
  try {
    return JSON.parse(sessionStorage.getItem("ticket.session")) || null;
  } catch {
    return null;
  }
}

function App() {
  const [session, setSession] = useState(getSession);
  const [view, setView] = useState("Explore");
  const [filters, setFilters] = useState({});
  const [loaded, setState] = useState({ loading: true, rows: [], error: "" });
  const [choice, setChoice] = useState(null);
  const [message, setMessage] = useState("");
  const [revision, setRevision] = useState(0);
  const [now, setNow] = useState(Date.now);
  const path =
    view === "My bookings"
      ? "/bookings/me"
      : view === "Manage"
        ? "/admin/events"
        : "/events/search?" + requestFilters(filters);
  const state =
    loaded.path === path ? loaded : { loading: true, rows: [], error: "" };
  const refresh = () => setRevision((v) => v + 1);
  const logout = useCallback((msg = "") => {
    sessionStorage.removeItem("ticket.session");
    setSession(null);
    setView("Explore");
    setChoice(null);
    setFilters({});
    setState({ loading: true, rows: [], error: "" });
    setMessage(msg);
  }, []);
  useEffect(() => {
    if (!session) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [session]);
  useEffect(() => {
    if (!session) return;
    const controller = new AbortController();
    setState({ path, loading: true, rows: [], error: "" });
    api(path, { token: session.access_token, signal: controller.signal })
      .then((rows) => {
        if (!controller.signal.aborted)
          setState({ path, loading: false, rows, error: "" });
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        if (err.status === 401) logout("Your session expired. Sign in again.");
        else setState({ path, loading: false, rows: [], error: err.message });
      });
    return () => controller.abort();
  }, [path, revision, session, logout]);
  if (!session)
    return (
      <Account
        message={message}
        onSignIn={(s) => {
          sessionStorage.setItem("ticket.session", JSON.stringify(s));
          setSession(s);
          setMessage("");
          setView("Explore");
        }}
      />
    );
  const bookingView = view === "My bookings",
    manage = view === "Manage";
  const title = bookingView
    ? "My bookings"
    : manage
      ? "Manage events"
      : "What's on";
  const activate = (kind, item) => setChoice({ kind, item });
  function navigate(v) {
    if (v === view) return;
    setView(v);
    setFilters({});
    setMessage("");
  }
  return (
    <>
      <header className="topbar">
        <div className="top-inner">
          <Brand />
          <nav aria-label="Main navigation">
            {[
              "Explore",
              "My bookings",
              ...(session.role === "admin" ? ["Manage"] : []),
            ].map((v) => (
              <button
                key={v}
                onClick={() => navigate(v)}
                aria-current={view === v ? "page" : undefined}
              >
                {v}
              </button>
            ))}
          </nav>
          <button className="sign-out" onClick={() => logout()}>
            Sign out
          </button>
        </div>
      </header>
      <main className="container">
        <div className="section-head">
          <h1>{title}</h1>
          {manage ? (
            <button className="primary" onClick={() => activate("Add event")}>
              Add event
            </button>
          ) : (
            <span className="local-note">
              Times shown in {Intl.DateTimeFormat().resolvedOptions().timeZone}
            </span>
          )}
        </div>
        {!bookingView && !manage && <Filters onChange={setFilters} />}
        {message && (
          <p className="notice" role="status">
            {message}
          </p>
        )}
        {state.error ? (
          <div className="error" role="alert">
            {state.error}{" "}
            <button className="text-btn" onClick={refresh}>
              Retry
            </button>
          </div>
        ) : state.loading ? (
          <p role="status" className="empty">
            Loading…
          </p>
        ) : (
          <>
            <div className="list-heading">
              <span>
                {bookingView
                  ? "Your tickets"
                  : manage
                    ? "Event inventory"
                    : "Event listings"}
              </span>
              <span>
                {state.rows.length}{" "}
                {bookingView
                  ? state.rows.length === 1
                    ? "booking"
                    : "bookings"
                  : state.rows.length === 1
                    ? "event"
                    : "events"}
              </span>
            </div>
            {!state.rows.length ? (
              <section className="empty">
                <h2>
                  {bookingView
                    ? "No bookings yet"
                    : manage
                      ? "No events yet"
                      : "No matching events"}
                </h2>
                <p>
                  {bookingView
                    ? "Booked tickets will appear here."
                    : manage
                      ? "Add an event to open it for booking."
                      : "Try another search or clear the filters."}
                </p>
                {bookingView && (
                  <button
                    className="small-btn"
                    onClick={() => navigate("Explore")}
                  >
                    Explore events
                  </button>
                )}
              </section>
            ) : (
              <div className={bookingView ? "receipt-list" : "event-grid"}>
                {state.rows.map((item) =>
                  bookingView ? (
                    <Receipt
                      key={item.id}
                      item={item}
                      now={now}
                      action={activate}
                    />
                  ) : (
                    <EventCard
                      key={item.id}
                      event={item}
                      now={now}
                      manage={manage}
                      action={activate}
                    />
                  ),
                )}
              </div>
            )}
          </>
        )}
      </main>
      {choice && (
        <ActionDialog
          choice={choice}
          token={session.access_token}
          onClose={() => setChoice(null)}
          onSuccess={(msg) => {
            setChoice(null);
            setMessage(msg);
            refresh();
          }}
          onFailure={(err) => {
            if (err.status === 401)
              logout("Your session expired. Sign in again.");
            else if (err.status === 409) refresh();
          }}
        />
      )}
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
