# Executed test report

Run on 10 December 2026 from a clean clone of commit `a11a4ac`. This historical identifier predates the privacy redaction. Python 3.12.16, Node 24.22.3, Chromium 158.0.8127.0 and Playwright 1.62.0 ran on Linux. Python dependencies were installed into a new virtual environment. The frontend was installed from its lockfile with `npm ci`. The locally installed Chromium binary was selected with `CHROMIUM_PATH`.

| Check | Result |
| --- | --- |
| Database and HTTP tests | 24 passed |
| Frontend rule tests | 4 passed |
| Browser journeys | 3 passed |
| Vite production build | Passed |
| Backend branch-aware coverage | 97% |

## What the tests demonstrate

Two requests compete for one final seat using distinct clients and a coordination barrier. Exactly one request receives a receipt and inventory reaches zero. A SQLite test trigger interrupts the receipt insert in another scenario, and the test verifies that the seat count remains intact. Two concurrent cancellations credit the inventory once. Additional cases cover a price change after purchase, the exact start instant, the five search dimensions, authorization, and a database reopen.

The browser journeys exercise the production build over HTTP. They cover registration, login, filters, sold-out state, multi-ticket purchase, owner cancellation, persistence after reload, navigation between loaded views, staff creation, editing, seat additions, deletion, and a 390-pixel mobile viewport.

## Backend test output

```text
test_email_identity_is_case_insensitive_and_unique (test_auth.AuthenticationTests.test_email_identity_is_case_insensitive_and_unique) ... ok
test_invalid_credentials_are_rejected (test_auth.AuthenticationTests.test_invalid_credentials_are_rejected) ... ok
test_missing_invalid_and_expired_tokens_are_rejected (test_auth.AuthenticationTests.test_missing_invalid_and_expired_tokens_are_rejected) ... ok
test_registration_login_and_session_survive_app_restart (test_auth.AuthenticationTests.test_registration_login_and_session_survive_app_restart) ... ok
test_registration_rejects_role_input_and_invalid_fields (test_auth.AuthenticationTests.test_registration_rejects_role_input_and_invalid_fields) ... ok
test_authentication_missing_event_and_preserving_receipt_history (test_bookings.BookingTests.test_authentication_missing_event_and_preserving_receipt_history) ... ok
test_competing_requests_cannot_sell_the_same_last_seat (test_bookings.BookingTests.test_competing_requests_cannot_sell_the_same_last_seat) ... ok
test_event_cannot_be_booked_at_or_after_start (test_bookings.BookingTests.test_event_cannot_be_booked_at_or_after_start) ... ok
test_invalid_or_excessive_ticket_counts_preserve_inventory (test_bookings.BookingTests.test_invalid_or_excessive_ticket_counts_preserve_inventory) ... ok
test_purchase_records_owner_time_status_and_original_total (test_bookings.BookingTests.test_purchase_records_owner_time_status_and_original_total) ... ok
test_receipt_write_failure_rolls_back_inventory (test_bookings.BookingTests.test_receipt_write_failure_rolls_back_inventory) ... ok
test_at_start_time_booking_remains_confirmed (test_cancellation.CancellationTests.test_at_start_time_booking_remains_confirmed) ... ok
test_other_user_even_admin_cannot_cancel (test_cancellation.CancellationTests.test_other_user_even_admin_cannot_cancel) ... ok
test_owner_can_cancel_and_seats_return_exactly_once (test_cancellation.CancellationTests.test_owner_can_cancel_and_seats_return_exactly_once) ... ok
test_simultaneous_cancellations_cannot_return_tickets_twice (test_cancellation.CancellationTests.test_simultaneous_cancellations_cannot_return_tickets_twice) ... ok
test_admin_edits_adds_seats_and_deletes (test_events.EventTests.test_admin_edits_adds_seats_and_deletes) ... ok
test_admin_inventory_includes_past_events_and_rejects_regular_users (test_events.EventTests.test_admin_inventory_includes_past_events_and_rejects_regular_users) ... ok
test_catalog_is_protected_and_mutation_requires_admin (test_events.EventTests.test_catalog_is_protected_and_mutation_requires_admin) ... ok
test_codes_are_unique_on_creation_and_update (test_events.EventTests.test_codes_are_unique_on_creation_and_update) ... ok
test_invalid_dates_prices_and_reversed_ranges (test_events.EventTests.test_invalid_dates_prices_and_reversed_ranges) ... ok
test_only_upcoming_events_are_sorted_and_filters_combine (test_events.EventTests.test_only_upcoming_events_are_sorted_and_filters_combine) ... ok
test_admin_is_created_only_by_local_command (test_setup.LocalSetupTests.test_admin_is_created_only_by_local_command) ... ok
test_one_origin_serves_frontend_and_api (test_setup.LocalSetupTests.test_one_origin_serves_frontend_and_api) ... ok
test_seed_is_repeatable_and_does_not_reset_inventory (test_setup.LocalSetupTests.test_seed_is_repeatable_and_does_not_reset_inventory) ... ok

----------------------------------------------------------------------
Ran 24 tests in 27.593s

OK
```

## Coverage output

The denominator includes all backend application modules and the local administrator CLI. Coverage.py combines statement and branch execution.

```text
Name                  Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------------
backend/__init__.py       0      0      0      0   100%
backend/app.py           32      0      2      0   100%
backend/auth.py          67      0     10      0   100%
backend/bookings.py      49      0     12      0   100%
backend/events.py       103      1     18      1    98%   142
backend/manage.py        37      8      6      2    77%   49-51, 57-60, 65
backend/storage.py       23      0      0      0   100%
-----------------------------------------------------------------
TOTAL                   311      9     48      3    97%
```

## Frontend test output

```text
✔ booking closes at the exact start or when sold out (1.342013ms)
✔ cancellation requires a confirmed future receipt (0.282429ms)
✔ date filters include the whole selected local day and keep a zero price (0.723054ms)
✔ ticket totals preserve hundredths (0.261249ms)
ℹ tests 4
ℹ suites 0
ℹ pass 4
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 152.829682
```

## Chromium output

```text
test_admin_creates_updates_adds_seats_and_deletes (test_journeys.BrowserJourneys.test_admin_creates_updates_adds_seats_and_deletes) ... ok
test_guest_books_filters_and_cancels (test_journeys.BrowserJourneys.test_guest_books_filters_and_cancels) ... ok
test_mobile_catalog_fits_viewport_and_empty_filter_recovers (test_journeys.BrowserJourneys.test_mobile_catalog_fits_viewport_and_empty_filter_recovers) ... ok

----------------------------------------------------------------------
Ran 3 tests in 6.477s

OK
```

## Reproduce

Use the test commands in the [README](../README.md#run-the-tests). The included CI workflow runs the suites again when this repository is pushed to GitHub.
