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
