import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app


class ApiCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "tickets.sqlite3"
        self.now = datetime(2030, 3, 1, 12, tzinfo=timezone.utc)
        self.client = TestClient(create_app(self.database, lambda: self.now))
        self.addCleanup(self.client.close)

    def credentials(self, email="reader@example.test"):
        return {"email": email, "password": "a careful example passphrase"}

    def register(self, email="reader@example.test"):
        return self.client.post("/api/auth/register", json=self.credentials(email))

    def login(self, email="reader@example.test"):
        response = self.client.post("/api/auth/login", json=self.credentials(email))
        self.assertEqual(200, response.status_code, response.text)
        return {"Authorization": "Bearer " + response.json()["access_token"]}


class EventCase(ApiCase):
    def setUp(self):
        super().setUp()
        from backend.auth import Registration, create_user

        create_user(
            self.database,
            Registration(**self.credentials("admin@example.test")),
            role="admin",
        )
        self.admin = self.login("admin@example.test")
        self.register()
        self.user = self.login()

    def event_body(self, **options):
        return {
            "event_code": "NIGHT-01",
            "name": "Night Assembly",
            "venue": "Hall One",
            "category": "concert",
            "starts_at": "2030-04-03T19:00:00+05:30",
            "ticket_price": "199.95",
            "seats_available": 3,
            **options,
        }

    def add_event(self, **options):
        response = self.client.post(
            "/api/events", json=self.event_body(**options), headers=self.admin
        )
        self.assertEqual(201, response.status_code, response.text)
        return response.json()
