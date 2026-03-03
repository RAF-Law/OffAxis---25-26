import base64
from django.test import TestCase, override_settings
from django.urls import reverse


def basic_auth(username: str, password: str) -> str:
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {token}"


@override_settings(PRETIX_WEBHOOK_USERNAME="pretix_webhook", PRETIX_WEBHOOK_PASSWORD="secret")
class PretixWebhookAuthTests(TestCase):
    def test_missing_auth_returns_403(self):
        res = self.client.post(
            reverse("pretix_webhook"),
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 403)
    
    def test_invalid_auth_returns_403(self):
        res = self.client.post(
            reverse("pretix_webhook"),
            data="{}",
            content_type="application/json",
            HTTP_AUTHORIZATION=basic_auth("wrong", "nope"),
        )
        self.assertEqual(res.status_code, 403)
    
    def test_valid_auth_returns_200(self):
        res = self.client.post(
            reverse("pretix_webhook"),
            data="{}",
            content_type="application/json",
            HTTP_AUTHORIZATION=basic_auth("pretix_webhook", "secret"),
        )
        self.assertEqual(res.status_code, 200)
        

