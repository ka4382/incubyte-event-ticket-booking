"""Run against a temporary database and the real production SPA build."""

import os
import secrets
import socket
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from backend.app import create_app
from backend.auth import Registration, create_user

ROOT = Path(__file__).resolve().parents[1]


class BrowserJourneys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        db = Path(temp.name) / "journeys.sqlite3"
        app = create_app(db, frontend_dist=ROOT / "frontend" / "dist")
        cls.secret = secrets.token_urlsafe(20)
        creds = Registration(email="staff@example.test", password=cls.secret)
        create_user(db, creds, "admin")
        with TestClient(app) as client:
            auth = client.post("/api/auth/login", json=creds.model_dump()).json()
            headers = {"Authorization": "Bearer " + auth["access_token"]}
            for index, (name, category, venue, price, seats) in enumerate(
                [
                    (
                        "After Hours Quartet",
                        "Concert",
                        "The Lantern Room",
                        "499.50",
                        12,
                    ),
                    ("The Paper Stage", "Theatre", "Studio Two", "250.00", 0),
                    ("Design in Practice", "Conference", "Foundry Hall", "350.00", 25),
                    ("Sunday Courts", "Sports", "Eastside Arena", "150.00", 32),
                ]
            ):
                event = {
                    "event_code": f"TD-10{index}",
                    "name": name,
                    "category": category,
                    "venue": venue,
                    "starts_at": (
                        datetime.now(timezone.utc) + timedelta(days=index + 2)
                    ).isoformat(),
                    "ticket_price": price,
                    "seats_available": seats,
                }
                client.post(
                    "/api/events", headers=headers, json=event
                ).raise_for_status()
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        cls.url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()

        def stop():
            server.should_exit = True
            thread.join(timeout=5)
            sock.close()

        cls.addClassCleanup(stop)
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        if not server.started:
            raise RuntimeError("Test server did not start")
        player = sync_playwright().start()
        cls.addClassCleanup(player.stop)
        cls.browser = player.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None
        )
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(
            viewport={"width": 1440, "height": 1000}, timezone_id="Asia/Kolkata"
        )
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(6000)
        self.page.goto(self.url)

    def screenshot(self, name):
        if folder := os.getenv("TICKET_SCREENSHOTS"):
            target = Path(folder)
            target.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=target / (name + ".png"), full_page=True)

    def sign_in(self, admin=False):
        page = self.page
        if not admin:
            page.get_by_role("button", name="Create account", exact=True).click()
        page.get_by_label("Email").fill(
            "staff@example.test" if admin else secrets.token_hex(6) + "@example.test"
        )
        page.get_by_label("Password", exact=True).fill(self.secret)
        page.locator("form").get_by_role(
            "button", name="Sign in" if admin else "Create account", exact=True
        ).click()
        expect(page.get_by_role("heading", name="What's on")).to_be_visible()

    def test_guest_books_filters_and_cancels(self):
        p = self.page
        self.sign_in()
        first = p.get_by_role("article").filter(has_text="After Hours Quartet")
        expect(first).to_be_visible()
        expect(
            p.get_by_role("article")
            .filter(has_text="The Paper Stage")
            .get_by_role("button", name="Sold out")
        ).to_be_disabled()
        self.screenshot("events-desktop")
        p.get_by_label("Event name", exact=True).fill("quartet")
        p.get_by_role("button", name="Search", exact=True).click()
        expect(p.get_by_role("article")).to_have_count(1)
        first.get_by_role("button", name="Book tickets").click()
        dialog = p.get_by_role("dialog")
        dialog.get_by_label("Tickets", exact=True).fill("2")
        dialog.get_by_role("button", name="Confirm booking").click()
        expect(dialog).not_to_be_visible()
        p.get_by_role("button", name="My bookings", exact=True).click()
        receipt = p.get_by_role("article").filter(has_text="After Hours Quartet")
        expect(receipt).to_contain_text("999.00")
        self.screenshot("bookings")
        receipt.get_by_role("button", name="Cancel booking").click()
        p.get_by_role("dialog").get_by_role(
            "button", name="Confirm cancellation"
        ).click()
        expect(receipt).to_contain_text("Cancelled")
        # Switch only after the old view is fully loaded.
        p.get_by_role("button", name="Explore", exact=True).click()
        expect(
            p.get_by_role("article").filter(has_text="After Hours Quartet")
        ).to_be_visible()
        p.get_by_role("button", name="My bookings", exact=True).click()
        expect(p.get_by_role("article")).to_contain_text("Cancelled")
        p.reload()
        p.get_by_role("button", name="My bookings", exact=True).click()
        expect(p.get_by_role("article")).to_contain_text("Cancelled")

    def test_admin_creates_updates_adds_seats_and_deletes(self):
        p = self.page
        self.sign_in(admin=True)
        p.get_by_role("button", name="Manage", exact=True).click()
        p.get_by_role("button", name="Add event", exact=True).click()
        dialog = p.get_by_role("dialog")
        for label, value in (
            ("Event code", "STUDIO-91"),
            ("Event name", "Studio Session"),
            ("Venue", "Board Room"),
            ("Category", "Conference"),
            ("Start time", "2037-02-03T19:00"),
            ("Ticket price", "199.95"),
            ("Seats available", "3"),
        ):
            dialog.get_by_label(label, exact=True).fill(value)
        dialog.get_by_role("button", name="Save event").click()
        card = p.get_by_role("article").filter(has_text="Studio Session")
        expect(card).to_be_visible()
        card.get_by_role("button", name="Edit").click()
        dialog.get_by_label("Event name").fill("Studio Weekend")
        dialog.get_by_role("button", name="Save event").click()
        card = p.get_by_role("article").filter(has_text="Studio Weekend")
        card.get_by_role("button", name="Add seats").click()
        dialog.get_by_label("Additional seats").fill("5")
        dialog.get_by_role("button", name="Add seats").click()
        expect(card).to_contain_text("8 seats")
        self.screenshot("admin")
        card.get_by_role("button", name="Delete").click()
        dialog.get_by_role("button", name="Delete event").click()
        expect(card).to_have_count(0)

    def test_mobile_catalog_fits_viewport_and_empty_filter_recovers(self):
        p = self.page
        p.set_viewport_size({"width": 390, "height": 844})
        self.sign_in()
        expect(p.get_by_role("article").first).to_be_visible()
        self.assertTrue(
            p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        )
        self.screenshot("events-mobile")
        p.get_by_label("Event name", exact=True).fill("absent event")
        p.get_by_role("button", name="Search", exact=True).click()
        expect(p.get_by_text("No matching events", exact=True)).to_be_visible()
        p.get_by_role("button", name="Clear filters", exact=True).click()
        expect(p.get_by_role("article").first).to_be_visible()


if __name__ == "__main__":
    unittest.main()
