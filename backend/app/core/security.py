import base64
import hashlib
import hmac
import secrets
import time

from fastapi import Header, HTTPException, Request, status

from app.core.config import Settings, get_settings


def _sign_payload(payload_b64: str, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def _token_secret(settings: Settings) -> str:
    """Uses a dedicated ADMIN_TOKEN_SECRET when set so login password != token signing key."""
    if settings.admin_token_secret.strip():
        return settings.admin_token_secret.strip()
    return hashlib.sha256(f"aura-token:{settings.admin_api_key}".encode("utf-8")).hexdigest()


def create_admin_token(username: str, settings: Settings) -> tuple[str, int]:
    """Creates a stateless HMAC-SHA256 signed token containing username + expiry."""
    expires_at = int(time.time()) + settings.admin_token_ttl_seconds
    raw_payload = f"{username}:{expires_at}".encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")
    signature = _sign_payload(payload_b64, _token_secret(settings))
    return f"{payload_b64}.{signature}", expires_at


def verify_admin_token(token: str, settings: Settings) -> str | None:
    parts = token.split(".")
    if len(parts) != 2:
        return None
    payload_b64, provided_sig = parts
    expected_sig = _sign_payload(payload_b64, _token_secret(settings))
    if not secrets.compare_digest(provided_sig, expected_sig):
        return None
    padding = "=" * (-len(payload_b64) % 4)
    try:
        decoded = base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8")
        username, exp_str = decoded.rsplit(":", 1)
        expires_at = int(exp_str)
    except Exception:
        return None
    if expires_at < int(time.time()):
        return None
    if not secrets.compare_digest(username, settings.admin_username):
        return None
    return username


def verify_admin_key(
    request: Request,
    x_admin_api_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    """Accepts either a Bearer session token from AURA Admin Login or X-Admin-API-Key."""
    settings = getattr(request.app.state, "settings", None) or get_settings()

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if token and verify_admin_token(token, settings):
            return

    if x_admin_api_key and secrets.compare_digest(x_admin_api_key, settings.admin_api_key):
        return

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please log in as admin or provide a valid X-Admin-API-Key header.",
    )
