import base64
import secrets
from django.conf import settings


def verify_pretix_webhook_auth(request) -> bool:
    auth = request.META.get("HTTP_AUTHORIZATION", "")
    if not auth.startswith("Basic "):
        return False
        
    try:
        token = auth.split(" ", 1)[1]
        decoded = base64.b64decode(token).decode("utf-8")
        username, password = decoded.split(":", 1)
    except Exception:
        return False
    
    expected_user = getattr(settings, "PRETIX_WEBHOOK_USERNAME", "") or ""
    expected_pass = getattr(settings, "PRETIX_WEBHOOK_PASSWORD", "") or ""
    
    return (
        secrets.compare_digest(username, expected_user)
        and secrets.compare_digest(password, expected_pass)
    )
