# Pretix REST API client wrapper (token-based auth). Centralizes Pretix HTTP calls and auth header handling.

import requests
from django.conf import settings

class PretixAPIError(Exception):
    """ Raised when Pretix API fails or Pretix config is missing."""
    pass

class PretixClient:
    """
    Minimal Pretix client for GET requests.
    
    Uses environment-backed settings from SH28/settings.py:
    - PRETIX_BASE_URL
    - PRETIX_API_TOKEN
    """
    
    def __init__(self):
        if not settings.PRETIX_BASE_URL or not settings.PRETIX_API_TOKEN:
            raise PretixAPIError(
                "Pretix settings missing (PRETIX_BASE_URL / PRETIX_API_TOKEN)." # for local dev, dummy vals are ok as unit tests mock API calls
                )
                
        self.base_url = settings.PRETIX_BASE_URL.rstrip("/")
        self.token = settings.PRETIX_API_TOKEN
            
    def _headers(self) -> dict:
        # Builds request headers for Pretix token authentication.
        return {"Authorization": f"Token {self.token}"}
    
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
            raise PretixAPIError(f"Pretix GET {path} failed ({resp.status_code}): {resp.text}")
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
            raise PretixAPIError(f"Pretix POST {path} failed ({resp.staus_code}): {resp.text}")
        return resp.json()
            

