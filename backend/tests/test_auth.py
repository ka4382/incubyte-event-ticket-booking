from fastapi.testclient import TestClient

from backend.app import create_app
from backend.tests.support import ApiCase


class AuthenticationTests(ApiCase):
    def test_registration_login_and_session_survive_app_restart(self):
        response = self.register()
        self.assertEqual(201, response.status_code)
        self.assertEqual("user", response.json()["role"])
        self.assertNotIn("password", response.json())
        headers = self.login()
        with TestClient(create_app(self.database, lambda: self.now)) as second:
            me = second.get("/api/auth/me", headers=headers)
            self.assertEqual(200, me.status_code)
            self.assertEqual("reader@example.test", me.json()["email"])

    def test_email_identity_is_case_insensitive_and_unique(self):
        self.register()
        self.assertEqual(409, self.register("Reader@Example.test").status_code)
        self.login("READER@example.test")

    def test_invalid_credentials_are_rejected(self):
        self.register()
        for email in ("reader@example.test", "unknown@example.test"):
            body = {**self.credentials(email), "password": "incorrect-password"}
            self.assertEqual(
                401, self.client.post("/api/auth/login", json=body).status_code
            )

    def test_registration_rejects_role_input_and_invalid_fields(self):
        for changes in (
            {"role": "admin"},
            {"email": "missing-at"},
            {"password": "tiny"},
        ):
            with self.subTest(changes=list(changes)):
                data = {**self.credentials(), **changes}
                self.assertEqual(
                    422, self.client.post("/api/auth/register", json=data).status_code
                )

    def test_missing_invalid_and_expired_tokens_are_rejected(self):
        from datetime import timedelta

        self.register()
        valid = self.login()
        for headers in ({}, {"Authorization": "Bearer invalid"}):
            self.assertEqual(
                401, self.client.get("/api/auth/me", headers=headers).status_code
            )
        self.now += timedelta(days=2)
        self.assertEqual(
            401, self.client.get("/api/auth/me", headers=valid).status_code
        )
