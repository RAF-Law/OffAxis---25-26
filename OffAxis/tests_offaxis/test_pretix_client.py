"""
Unit tests for Pretix integration.

These tests mock Pretix responses and do not require real Pretix credentials; CI runs via 'python manage.py test'
"""
from django.test import SimpleTestCase
from unittest.mock import patch, MagicMock
from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError

class PretixClientTest(SimpleTestCase):
    @patch("OffAxis.helpers.pretix_client.requests.get")
    def test_get_adds_token_auth_header(self, mock_get):
        # Arrange
        settings.PRETIX_BASE_URL = "https://pretix.example.com"
        settings.PRETIX_API_TOKEN = "fake-token"
        
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"ok": True}
        mock_get.return_value = mock_resp
        
        client = PretixClient()
        
        # Act
        data = client.get("/api/v1/test/")
        
        # Assert
        self.assertEqual(data["ok"], True)
        mock_get.assert_called_once()
        called_kwargs = mock_get.call_args.kwargs
        self.assertEqual(called_kwargs["headers"]["Authorization"], "Token fake-token")
    
    @patch("OffAxis.helpers.pretix_client.requests.get")
    def test_get_raises_on_http_error(self, mock_get):
        settings.PRETIX_BASE_URL = "https://pretix.example.com"
        settings.PRETIX_API_TOKEN = "fake-token"
        
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized"
        mock_get.return_value = mock_resp
        
        client = PretixClient()
        
        with self.assertRaises(PretixAPIError):
            client.get("/api/v1/test/")

