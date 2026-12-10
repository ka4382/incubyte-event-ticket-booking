from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

from fastapi.testclient import TestClient

from backend.storage import connect
from backend.tests.support import EventCase


class BookingTests(EventCase):
    def setUp(self):
        super().setUp()
        self.event = self.add_event()
        self.path = f"/api/events/{self.event['id']}/book"

    def book(self, count=1):
        return self.client.post(self.path, json={"tickets": count}, headers=self.user)

    def bookings(self, headers=None):
        response = self.client.get("/api/bookings/me", headers=headers or self.user)
        self.assertEqual(200, response.status_code, response.text)
        return response.json()

    def seats(self):
        return self.client.get("/api/events", headers=self.user).json()[0][
            "seats_available"
        ]

    def test_purchase_records_owner_time_status_and_original_total(self):
        response = self.book(2)
        self.assertEqual(201, response.status_code, response.text)
        receipt = response.json()
        self.assertEqual("399.90", receipt["total_price"])
        self.assertEqual("confirmed", receipt["status"])
        self.assertEqual(2, receipt["tickets"])
        self.assertEqual(self.event["id"], receipt["event_id"])
        self.assertEqual(self.now, datetime.fromisoformat(receipt["booked_at"]))
        self.assertEqual(1, self.seats())
        update = self.event_body(ticket_price="300.00")
        del update["seats_available"]
        self.client.put(
            self.path.removesuffix("/book"), headers=self.admin, json=update
        ).raise_for_status()
        self.assertEqual("399.90", self.bookings()[0]["total_price"])
        self.assertEqual([], self.bookings(self.admin))

    def test_invalid_or_excessive_ticket_counts_preserve_inventory(self):
        for value in (0, -1, 1.5, "2", True, None, 4):
            with self.subTest(value=value):
                result = self.book(value)
                self.assertEqual(
                    409 if type(value) is int and value == 4 else 422,
                    result.status_code,
                )
                self.assertTrue(result.json()["detail"])
                self.assertEqual(3, self.seats())
        self.assertEqual([], self.bookings())

    def test_event_cannot_be_booked_at_or_after_start(self):
        from datetime import timedelta

        start = datetime.fromisoformat(self.event["starts_at"])
        for when in (start, start + timedelta(seconds=1)):
            self.now = when
            # Acquire a fresh session because the event is weeks after registration.
            self.user = self.login()
            self.assertEqual(409, self.book().status_code)
        self.assertEqual([], self.bookings())

    def test_competing_requests_cannot_sell_the_same_last_seat(self):
        earlier_receipt = self.book(2).raise_for_status().json()
        second_email = "second-buyer@example.test"
        self.register(second_email).raise_for_status()
        buyers = (self.user, self.login(second_email))
        gate = Barrier(2)

        def attempt(headers):
            with TestClient(self.client.app) as client:
                gate.wait(timeout=5)
                return client.post(
                    self.path, headers=headers, json={"tickets": 1}
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, buyers))
        self.assertEqual([201, 409], sorted(result.status_code for result in results))
        self.assertEqual(0, self.seats())
        for headers, result in zip(buyers, results, strict=True):
            new_receipts = [
                receipt
                for receipt in self.bookings(headers)
                if receipt["id"] != earlier_receipt["id"]
            ]
            expected = [result.json()] if result.status_code == 201 else []
            self.assertEqual(expected, new_receipts)

    def test_receipt_write_failure_rolls_back_inventory(self):
        with connect(self.database) as db:
            db.execute("""CREATE TRIGGER simulate_io_failure BEFORE INSERT ON bookings
                          BEGIN SELECT RAISE(ABORT, 'simulated write failure'); END""")
        with TestClient(self.client.app, raise_server_exceptions=False) as client:
            self.assertEqual(
                500,
                client.post(
                    self.path, headers=self.user, json={"tickets": 1}
                ).status_code,
            )
        self.assertEqual(3, self.seats())
        self.assertEqual([], self.bookings())

    def test_authentication_missing_event_and_preserving_receipt_history(self):
        self.assertEqual(
            401, self.client.post(self.path, json={"tickets": 1}).status_code
        )
        self.assertEqual(401, self.client.get("/api/bookings/me").status_code)
        self.assertEqual(
            404,
            self.client.post(
                "/api/events/999/book", json={"tickets": 1}, headers=self.user
            ).status_code,
        )
        self.book().raise_for_status()
        self.assertEqual(
            409,
            self.client.delete(
                self.path.removesuffix("/book"), headers=self.admin
            ).status_code,
        )
        self.assertEqual(1, len(self.bookings()))
