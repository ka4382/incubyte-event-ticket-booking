# Ticket Desk

A full-stack event ticket booking application built for the Incubyte Software Craftsperson Apprenticeship kata. Attendees can search events, reserve multiple tickets, review the amount they paid, and cancel before the event starts. Staff can manage events and release additional seats.

![Upcoming events in Ticket Desk](docs/screenshots/events-desktop.png)

## Run it on Windows

Use Git, Python 3.12, Node.js 22.12 or newer, and npm. Node 24 was used for verification. Run the following in PowerShell from the cloned repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm ci --prefix frontend
npm run build --prefix frontend
.\.venv\Scripts\python.exe -m backend.manage seed
.\.venv\Scripts\python.exe -m uvicorn backend.app:create_default_app --factory --port 8000
```

Open [Ticket Desk](http://127.0.0.1:8000). Select **Create account**, register with an email and a password of at least 10 characters, and open **Explore**. The seed command creates four sample events, including one sold-out event. Rerunning it preserves existing seat counts and bookings. Dates are generated relative to the first seed.

To try staff operations, open a second terminal at the same repository root. Choose a fresh email address and enter your own password at the hidden prompt.

```powershell
.\.venv\Scripts\python.exe -m backend.manage admin staff@example.test
```

Sign out of the attendee account, then sign in as that administrator and choose **Manage**. Public registration always creates an attendee.

**macOS or Linux.** Create the environment with `python3.12 -m venv .venv`. Use `.venv/bin/python` wherever the Windows commands use `.\.venv\Scripts\python.exe`. The npm commands are identical.

**Live frontend editing.** Run the API on port 8000, then execute `npm run dev --prefix frontend` from a second terminal. Open the local address printed by Vite. The dev server proxies `/api` to port 8000. For the single-server version, rebuild the frontend and restart the API. Interactive API documentation is available at [OpenAPI /docs](http://127.0.0.1:8000/docs).

## Review the implementation

| Area | Main files | Design choice |
| --- | --- | --- |
| Authentication | `backend/auth.py`, `backend/manage.py` | Salted scrypt password hashes, random bearer tokens, token hashes stored with 12-hour expiry, local administrator provisioning. |
| Inventory | `backend/events.py`, `backend/schema.sql` | Database-enforced unique event codes. Staff can edit details without resending an old seat count. |
| Booking | `backend/bookings.py`, `backend/storage.py` | SQLite acquires the write lock before checking inventory and time. The seat debit and receipt insert commit together. Cancellation uses the same boundary. |
| Money and time | `backend/events.py`, `backend/bookings.py` | Prices and totals are integer paise. A receipt retains its original total. The database stores normalized UTC instants. The interface displays local time. |
| Client | `frontend/src/` | React, semantic HTML5, CSS3 and Tailwind. Search combines event name, venue, category, date range and price range. Native dialogs handle keyboard focus for purchases and administration. |
| Verification | `backend/tests/`, `frontend/tests/`, `browser_tests/`, `.github/workflows/verify.yml` | Real file-backed databases, a controllable clock, concurrent requests, UI rule tests and browser journeys through the built app. |

**Persistence.** By default the server writes to `data/tickets.sqlite3` relative to the current directory. The server and operator commands accept the same `TICKET_DB` environment variable. Launch them from the same directory or give both an identical absolute path. For deployment, use a single service instance with a persistent writable volume and HTTPS. SQLite serializes writes. It suits this kata and its demonstrated workloads.

**API contract.** Except for registration and login, the following routes require a bearer token.

| Method and route | Access | Input or result |
| --- | --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login` | Public | Email and password. Login returns the token, email and role. |
| `GET /api/auth/me` | Signed in | Current identity. |
| `GET /api/events`, `GET /api/events/search` | Signed in | Upcoming events. Filters include `name`, `venue`, `category`, inclusive `date_from` / `date_to` and `price_min` / `price_max`. |
| `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}` | Staff | Manage code, name, venue, category, offset-aware start time, price and inventory. Codes are case-insensitive. Deleting an event with booking history returns a conflict. |
| `POST /api/events/{id}/add-seats` | Staff | A positive whole number in `{"seats": 5}`. |
| `GET /api/admin/events` | Staff | Current, past and sold-out inventory. |
| `POST /api/events/{id}/book` | Signed in | A positive whole number in `{"tickets": 2}`. Returns the saved receipt. |
| `GET /api/bookings/me` | Signed in | The owner's receipts, including cancelled bookings. |
| `POST /api/bookings/{id}/cancel` | Owner | Cancel once before the start instant. Credits the original ticket count. |

Validation errors return 422. Authentication and permission errors return 401 and 403. Missing records return 404. Conflicts such as insufficient seats, duplicate codes and repeated cancellations return 409. Each response includes an explanatory detail.

## Run the tests

From the repository root, after the setup steps above:

```powershell
.\.venv\Scripts\python.exe -m coverage run -m unittest discover -s backend/tests -v
.\.venv\Scripts\python.exe -m coverage report -m
npm test --prefix frontend
npm run build --prefix frontend
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m unittest discover -s browser_tests -v
```

Browser tests start a real HTTP server against a temporary database. To use an existing Chromium binary, set `CHROMIUM_PATH` to its executable. Set `TICKET_SCREENSHOTS` to a directory to regenerate screenshots. A GitHub Actions workflow runs the same suites on pushes and pull requests. See the [executed test report](docs/test-report.md).

## Screenshots

| My bookings | Staff inventory |
| --- | --- |
| ![Confirmed booking with original total and cancellation control](docs/screenshots/bookings.png) | ![Staff inventory with event management controls](docs/screenshots/admin.png) |

[Full mobile catalog screenshot](docs/screenshots/events-mobile.png)

## My AI Usage

**ChatGPT Codex** read the supplied assessment, job description and résumé, proposed a Python and React stack, wrote the original implementation and tests, ran them, and prepared this technical handoff. It created the initial commits under its own author identity with a co-author trailer. The codebase did not originate from another kata. Gemini had not been used at the time this handoff was prepared.

**How the work was checked.** The assistant first ran failing contracts for authentication, event management, purchases and cancellations. It then implemented each feature and extracted the shared transaction boundary after the suite passed. Chromium automation drove the real attendee and staff interfaces and captured the screenshots. An additional navigation test reproduced a blank page when switching between two already-loaded views. The fix associates each data response with the route that requested it.

**Reflection on the workflow.** AI accelerated the initial implementation and made it economical to try failures that are awkward to reproduce manually. A working purchase demo alone would have missed both the two-buyer race and the stale-view bug. The executable examples supplied evidence for those decisions. Reading the transaction and reproducing those cases are important parts of taking ownership of this submission.

**Candidate handoff.** Before submission, add the original history of this conversation and any subsequent sessions to [prompts/](prompts/README.md), supplement this section with what you personally checked or changed and how AI affected your work, and record any further tools actually used. Keep the original Red–Green–Refactor commits when cloning or publishing.
