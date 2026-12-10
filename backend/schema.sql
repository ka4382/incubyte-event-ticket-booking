CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'admin'))
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    event_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    venue TEXT NOT NULL,
    category TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    price_minor INTEGER NOT NULL CHECK (price_minor >= 0),
    seats_available INTEGER NOT NULL CHECK (seats_available >= 0)
);
CREATE INDEX IF NOT EXISTS events_schedule ON events(starts_at);
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    event_id INTEGER NOT NULL REFERENCES events(id),
    tickets INTEGER NOT NULL CHECK(tickets > 0),
    total_minor INTEGER NOT NULL CHECK(total_minor >= 0),
    booked_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled'))
);
CREATE INDEX IF NOT EXISTS bookings_owner ON bookings(user_id, booked_at DESC);
CREATE INDEX IF NOT EXISTS bookings_event ON bookings(event_id);
