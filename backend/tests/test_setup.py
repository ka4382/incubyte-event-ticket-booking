import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


class LocalSetupTests(unittest.TestCase):
    def test_seed_is_repeatable_and_does_not_reset_inventory(self):
        from backend.manage import seed
        from backend.storage import connect, initialize

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.sqlite3"
            initialize(path)
            now = datetime(2030, 6, 1, 12, tzinfo=timezone.utc)
            seed(path, now)
            with connect(path) as db:
                rows = db.execute("SELECT * FROM events ORDER BY id").fetchall()
                self.assertGreaterEqual(len(rows), 4)
                self.assertTrue(
                    all(datetime.fromisoformat(row["starts_at"]) > now for row in rows)
                )
                db.execute(
                    "UPDATE events SET seats_available=7 WHERE id=?", (rows[0]["id"],)
                )
            seed(path, now)
            with connect(path) as db:
                self.assertEqual(
                    len(rows), db.execute("SELECT count(*) FROM events").fetchone()[0]
                )
                self.assertEqual(
                    7,
                    db.execute(
                        "SELECT seats_available FROM events WHERE id=?",
                        (rows[0]["id"],),
                    ).fetchone()[0],
                )

    def test_admin_is_created_only_by_local_command(self):
        from backend.manage import main

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, TICKET_DB=str(Path(folder) / "demo.sqlite3")),
        ):
            with patch(
                "backend.manage.getpass", return_value="fictional local test credential"
            ):
                main(["admin", "staff@example.test"])
            from backend.app import create_default_app

            with TestClient(create_default_app()) as client:
                answer = client.post(
                    "/api/auth/login",
                    json={
                        "email": "staff@example.test",
                        "password": "fictional local test credential",
                    },
                )
                self.assertEqual("admin", answer.json()["role"])

    def test_one_origin_serves_frontend_and_api(self):
        from backend.app import create_app

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            site = root / "dist"
            site.mkdir()
            (site / "index.html").write_text(
                "<title>Ticket Desk</title>", encoding="utf-8"
            )
            with TestClient(
                create_app(root / "tickets.sqlite3", frontend_dist=site)
            ) as client:
                self.assertIn("Ticket Desk", client.get("/").text)
                self.assertEqual(401, client.get("/api/events").status_code)
