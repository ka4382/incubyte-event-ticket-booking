from backend.tests.support import EventCase


class EventTests(EventCase):
    def test_catalog_is_protected_and_mutation_requires_admin(self):
        event = self.add_event()
        path = f"/api/events/{event['id']}"
        for route in ("/api/events", "/api/events/search"):
            self.assertEqual(401, self.client.get(route).status_code)
        for method, route, data in (
            ("POST", "/api/events", self.event_body()),
            ("PUT", path, self.event_body()),
            ("DELETE", path, None),
            ("POST", path + "/add-seats", {"seats": 1}),
        ):
            self.assertEqual(
                403,
                self.client.request(
                    method, route, json=data, headers=self.user
                ).status_code,
            )

    def test_codes_are_unique_on_creation_and_update(self):
        self.add_event()
        other = self.add_event(event_code="SHOW-02")
        for method, route in (
            ("POST", "/api/events"),
            ("PUT", f"/api/events/{other['id']}"),
        ):
            response = self.client.request(
                method,
                route,
                headers=self.admin,
                json=self.event_body(event_code="night-01"),
            )
            self.assertEqual(409, response.status_code)
            self.assertIn("code", response.json()["detail"].lower())

    def test_admin_inventory_includes_past_events_and_rejects_regular_users(self):
        self.add_event(event_code="ARCHIVE", starts_at="2029-01-01T12:00:00Z")
        self.assertEqual(
            403, self.client.get("/api/admin/events", headers=self.user).status_code
        )
        rows = self.client.get("/api/admin/events", headers=self.admin)
        self.assertEqual(200, rows.status_code)
        self.assertEqual(["ARCHIVE"], [row["event_code"] for row in rows.json()])

    def test_admin_edits_adds_seats_and_deletes(self):
        event = self.add_event()
        path = f"/api/events/{event['id']}"
        updated = self.event_body(name="Saturday Session")
        del updated["seats_available"]
        response = self.client.put(path, json=updated, headers=self.admin)
        self.assertEqual("Saturday Session", response.json()["name"])
        self.assertEqual(3, response.json()["seats_available"])
        self.assertEqual(
            5,
            self.client.post(
                path + "/add-seats", json={"seats": 2}, headers=self.admin
            ).json()["seats_available"],
        )
        for count in (0, -1, 1.5, True, "2"):
            self.assertEqual(
                422,
                self.client.post(
                    path + "/add-seats", json={"seats": count}, headers=self.admin
                ).status_code,
            )
        self.assertEqual(204, self.client.delete(path, headers=self.admin).status_code)
        self.assertEqual([], self.client.get("/api/events", headers=self.user).json())
        self.assertEqual(404, self.client.delete(path, headers=self.admin).status_code)

    def test_only_upcoming_events_are_sorted_and_filters_combine(self):
        first = self.add_event()
        self.add_event(
            event_code="LATE",
            name="Studio Forum",
            venue="Studio 1",
            category="conference",
            starts_at="2030-05-01T09:00:00Z",
            ticket_price="650",
        )
        self.add_event(event_code="PAST", starts_at="2030-03-01T11:59:59Z")
        self.add_event(event_code="NOW", starts_at="2030-03-01T12:00:00Z")

        def codes(params):
            response = self.client.get(
                "/api/events/search", params=params, headers=self.user
            )
            self.assertEqual(200, response.status_code, response.text)
            return [row["event_code"] for row in response.json()]

        self.assertEqual(["NIGHT-01", "LATE"], codes({}))
        filters = dict(
            name="ASSEMB",
            venue="hall",
            category="concert",
            date_from=first["starts_at"],
            date_to=first["starts_at"],
            price_min="199.95",
            price_max="199.95",
        )
        self.assertEqual(["NIGHT-01"], codes(filters))
        for key, value in dict(
            name="xyz",
            venue="unknown",
            category="other",
            date_from="2031-01-01T00:00:00Z",
            date_to="2030-03-10T00:00:00Z",
            price_min="200",
            price_max="199",
        ).items():
            self.assertEqual(
                [],
                codes(
                    {
                        **{
                            k: v
                            for k, v in filters.items()
                            if k
                            not in ("date_from", "date_to", "price_min", "price_max")
                        },
                        key: value,
                    }
                ),
            )

    def test_invalid_dates_prices_and_reversed_ranges(self):
        for patch in (
            {"starts_at": "2030-04-03T19:00:00"},
            {"ticket_price": -1},
            {"ticket_price": "4.999"},
            {"seats_available": -1},
            {"name": "  "},
        ):
            response = self.client.post(
                "/api/events", headers=self.admin, json=self.event_body(**patch)
            )
            self.assertEqual(422, response.status_code, response.text)
        for params in (
            {"price_min": "5", "price_max": "1"},
            {"date_from": "2030-07-02T00:00:00Z", "date_to": "2030-07-01T00:00:00Z"},
        ):
            self.assertEqual(
                422,
                self.client.get(
                    "/api/events/search", params=params, headers=self.user
                ).status_code,
            )
