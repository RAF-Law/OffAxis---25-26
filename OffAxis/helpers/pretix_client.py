import requests
from django.conf import settings


class PretixAPIError(Exception):
    pass


class PretixClient:
    def __init__(self):
        self.base_url = settings.PRETIX_BASE_URL
        self.token = settings.PRETIX_API_TOKEN

    def _headers(self) -> dict:
        # Builds request headers for Pretix token authentication.
        print("USING PRETIX HEADERS")
        return {
            "Authorization": f"Token {self.token}",
            "Content-Type": "application/json",
        }

    def get(self, path: str, params: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        try:
            resp = requests.get(
                url,
                headers=self._headers(),
                params=params,
                timeout=10,
            )
        except requests.RequestException as e:
            # DNS failure, refused connection, timeout, etc
            raise PretixAPIError(f"Pretix request failed: {e}") from e
        if resp.status_code >= 400:
            raise PretixAPIError(
                f"Pretix GET {path} failed ({resp.status_code}): {resp.text}"
            )
        return resp.json()

    def post(self, path: str, json: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        try:
            resp = requests.post(
                url,
                headers=self._headers(),
                json=json,
                timeout=10,
            )

        except requests.RequestException as e:
            raise PretixAPIError(f"Pretix request failed: {e}") from e

        if resp.status_code >= 400:
            raise PretixAPIError(
                f"Pretix POST {path} failed ({resp.status_code}): {resp.text}"
            )
        return resp.json()
