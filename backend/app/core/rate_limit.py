"""Zero-dependency in-memory sliding-window rate limiter for chat & admin login."""

import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_BUCKETS: dict[str, deque[float]] = {}
_LOCK = threading.Lock()
_WINDOW_SECONDS = 60.0


def reset_rate_limits() -> None:
    """Clears rate-limit buckets (handy for automated tests)."""
    with _LOCK:
        _BUCKETS.clear()


_MAX_BUCKETS = 5000


def _client_ip(request: Request, trust_proxy: bool) -> str:
    if trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _prune_stale_buckets(cutoff: float) -> None:
    stale_keys = [k for k, dq in _BUCKETS.items() if not dq or dq[-1] <= cutoff]
    for k in stale_keys:
        del _BUCKETS[k]
    if len(_BUCKETS) >= _MAX_BUCKETS:
        # Evict oldest buckets if still full under extreme churn
        for k in list(_BUCKETS.keys())[: len(_BUCKETS) - _MAX_BUCKETS + 1]:
            del _BUCKETS[k]


def enforce_rate_limit(request: Request, scope: str) -> None:
    """Raises 429 Too Many Requests when an IP exceeds the configured per-minute limit."""
    settings = getattr(request.app.state, "settings", None) or get_settings()
    if not settings.rate_limit_enabled:
        return

    limit = (
        settings.rate_limit_login_per_minute
        if scope == "login"
        else settings.rate_limit_chat_per_minute
    )
    if limit <= 0:
        return

    key = f"{scope}:{_client_ip(request, settings.trust_proxy_headers)}"
    now = time.monotonic()
    cutoff = now - _WINDOW_SECONDS

    with _LOCK:
        if len(_BUCKETS) > 1000:
            _prune_stale_buckets(cutoff)
        dq = _BUCKETS.setdefault(key, deque())
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= limit:
            retry_after = max(1, int(_WINDOW_SECONDS - (now - dq[0])) + 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Too many requests. Please wait a moment and try again."
                    if scope == "chat"
                    else "Too many login attempts. Please wait a minute and try again."
                ),
                headers={"Retry-After": str(retry_after)},
            )
        dq.append(now)
