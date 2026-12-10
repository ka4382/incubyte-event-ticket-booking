from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

from fastapi.testclient import TestClient

from backend.tests.support import EventCase


class CancellationTests(EventCase):
    def setUp(self):
        super().setUp()
        self.event = self.add_event()
        booking = self.client.post(
            f"/api/events/{self.event['id']}/book",
            json={"tickets": 2},
            headers=self.user,
        )
        booking.raise_for_status()
        self.route = f"/api/bookings/{booking.json()['id']}/cancel"

    def seats(self):
        return self.client.get("/api/events", headers=self.user).json()[0][
            "seats_available"
        ]

    def test_owner_can_cancel_and_seats_return_exactly_once(self):
        response = self.client.post(self.route, headers=self.user)
        self.assertEqual(200, response.status_code)
        self.assertEqual("cancelled", response.json()["status"])
        self.assertEqual(3, self.seats())
        self.assertEqual(
            409, self.client.post(self.route, headers=self.user).status_code
        )
        self.assertEqual(3, self.seats())
        self.assertEqual(
            "cancelled",
            self.client.get("/api/bookings/me", headers=self.user).json()[0]["status"],
        )

    def test_other_user_even_admin_cannot_cancel(self):
        self.assertEqual(401, self.client.post(self.route).status_code)
        self.assertEqual(
            403, self.client.post(self.route, headers=self.admin).status_code
        )
        self.assertEqual(1, self.seats())
        self.assertEqual(
            404,
            self.client.post("/api/bookings/999/cancel", headers=self.user).status_code,
        )

    def test_at_start_time_booking_remains_confirmed(self):
        self.now = datetime.fromisoformat(self.event["starts_at"])
        self.user = self.login()
        self.assertEqual(
            409, self.client.post(self.route, headers=self.user).status_code
        )
        self.assertEqual(
            "confirmed",
            self.client.get("/api/bookings/me", headers=self.user).json()[0]["status"],
        )

    def test_simultaneous_cancellations_cannot_return_tickets_twice(self):
        gate = Barrier(2)

        def attempt(_):
            with TestClient(self.client.app) as client:
                gate.wait(timeout=5)
                return client.post(self.route, headers=self.user).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual([200, 409], sorted(pool.map(attempt, range(2))))
        self.assertEqual(3, self.seats())
