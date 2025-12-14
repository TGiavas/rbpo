from typing import Any
import json

from django.test import TestCase
from django.contrib.auth import get_user_model


class HealthReadyTests(TestCase):
    def test_health_ok(self):
        resp: Any = self.client.get("/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_ready_ok(self):
        resp: Any = self.client.get("/ready/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ready")
        self.assertEqual(resp.json()["db"], "ok")


class OpenApiDocsTests(TestCase):
    def test_openapi_schema_served(self):
        # drf-spectacular can render either YAML or JSON depending on negotiation.
        # Force JSON for deterministic tests.
        resp: Any = self.client.get("/api/schema/?format=json")
        self.assertEqual(resp.status_code, 200)
        payload = json.loads(resp.content.decode("utf-8"))
        self.assertIn("openapi", payload)

    def test_swagger_ui_served(self):
        resp: Any = self.client.get("/api/docs/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp.get("Content-Type", ""))


class AuthMeTests(TestCase):
    def test_me_requires_auth(self):
        resp: Any = self.client.get("/api/v1/me/")
        self.assertEqual(resp.status_code, 401)

    def test_token_and_me(self):
        User = get_user_model()
        User.objects.create_user(username="alice", password="pw12345")

        token_resp: Any = self.client.post(
            "/api/v1/auth/token/",
            data={"username": "alice", "password": "pw12345"},
            content_type="application/json",
        )
        self.assertEqual(token_resp.status_code, 200)
        access = token_resp.json()["access"]

        me_resp: Any = self.client.get("/api/v1/me/", HTTP_AUTHORIZATION=f"Bearer {access}")
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["username"], "alice")


