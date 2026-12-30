"""
Production hardening: environment checks, security headers, request size
limits, client IP resolution and rate limiting.

APP_ENV=production (set in fly.toml) turns on the strict behaviour:
  • the server refuses to start with unsafe or missing configuration
  • API docs (/docs, /redoc, /openapi.json) are not served
  • the client IP comes from Fly's proxy header (Fly-Client-IP), which the
    proxy overwrites, so callers can't spoof it
"""

import hashlib
import hmac
import logging
import os
import secrets
import time
from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"

RATE_LIMITS_ENABLED = os.environ.get("RATE_LIMITS_ENABLED", "true").lower() in (
    "1", "true", "yes", "on",
)

# Largest request body we accept. The biggest legit payloads are natal charts
# posted back for transits/interpretations (tens of KB).
MAX_BODY_BYTES = int(os.environ.get("MAX_BODY_BYTES", str(1024 * 1024)))


# ─── Startup configuration check ─────────────────────────────────────

class ConfigError(RuntimeError):
    pass


def _valid_source_url(url: str) -> bool:
    """https://, a real host (with a dot, not the example.invalid placeholder),
    a path to the repository, and no template leftovers like "<owner>" (F5)."""
    from urllib.parse import urlsplit
    if not url.startswith("https://") or any(c in url for c in '<>"\' {}|^`'):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    host = (parts.hostname or "").lower()
    if "." not in host or host.endswith(".invalid") or host in ("example.com", "localhost"):
        return False
    return parts.path.strip("/") != ""


def validate_production_config() -> None:
    """Fail fast on configuration that would be unsafe in production."""
    if not IS_PRODUCTION:
        return
    env = os.environ
    problems = []

    jwt_secret = env.get("JWT_SECRET", "")
    if len(jwt_secret) < 32:
        problems.append("JWT_SECRET must be set to a random value of at least 32 characters")

    if not env.get("MONGO_URL"):
        problems.append("MONGO_URL is not set")
    if not env.get("DB_NAME"):
        problems.append("DB_NAME is not set")

    origins = [o.strip() for o in env.get("CORS_ORIGINS", "").split(",") if o.strip()]
    if not origins or "*" in origins:
        problems.append("CORS_ORIGINS must list the allowed origins explicitly (no '*')")

    if not env.get("RESEND_API_KEY"):
        problems.append("RESEND_API_KEY is not set: verification emails can't be sent")

    if env.get("STRIPE_SECRET_KEY") and not env.get("STRIPE_WEBHOOK_SECRET"):
        problems.append("STRIPE_WEBHOOK_SECRET is required when Stripe is enabled")

    if env.get("ALLOW_TEST_PLAN_SWITCH", "").lower() in ("1", "true", "yes", "on"):
        problems.append("ALLOW_TEST_PLAN_SWITCH must not be enabled in production")

    if not RATE_LIMITS_ENABLED:
        problems.append("RATE_LIMITS_ENABLED must not be disabled in production")

    # AGPL-3.0 §13 (Swiss Ephemeris): /api/source must point at the real
    # Corresponding Source, never the example.invalid placeholder (B3-02).
    source_url = env.get("SOURCE_URL", "").strip()
    if not _valid_source_url(source_url):
        problems.append("SOURCE_URL must be the https:// URL of the public source repository (AGPL)")

    rc_base = env.get("REVENUECAT_API_BASE", "")
    if rc_base and not rc_base.startswith("https://"):
        problems.append("REVENUECAT_API_BASE must be an https:// URL in production")

    if problems:
        raise ConfigError("Unsafe production configuration:\n  - " + "\n  - ".join(problems))

    if not env.get("REVENUECAT_WEBHOOK_AUTH"):
        # Not fatal: the webhook answers 503 until it's set. Purchases won't sync.
        logger.warning("REVENUECAT_WEBHOOK_AUTH is not set; in-app purchases won't sync")


# ─── Middleware ───────────────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Conservative headers for a JSON API (no HTML is served)."""

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        h = response.headers
        h.setdefault("X-Content-Type-Options", "nosniff")
        h.setdefault("X-Frame-Options", "DENY")
        h.setdefault("Referrer-Policy", "no-referrer")
        h.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        h.setdefault("Cross-Origin-Resource-Policy", "same-site")
        h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if IS_PRODUCTION:
            h.setdefault("Strict-Transport-Security", "max-age=63072000; includeSubDomains")
        if "server" in h:
            del h["server"]
        return response


class BodySizeLimitMiddleware:
    """Reject request bodies larger than MAX_BODY_BYTES (pure ASGI, streams-safe)."""

    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    if int(value) > self.max_bytes:
                        return await self._reject(send)
                except ValueError:
                    return await self._reject(send, status=400)

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _BodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _BodyTooLarge:
            await self._reject(send)

    @staticmethod
    async def _reject(send, status=413):
        body = b'{"success":false,"error":"Request is too large."}'
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json"),
                                (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


class _BodyTooLarge(Exception):
    pass


class UnhandledErrorMiddleware:
    """Turn an unhandled exception into a JSON 500 *inside* the CORS layer.

    Starlette's own last-resort handler sits outside every middleware, so its
    500 has no CORS headers and the browser reports a CORS failure instead of
    the error. Added before CORSMiddleware (= inner), this one answers with
    the usual {success, error} shape, localized, and logs the traceback."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = False

        async def tracking_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception:
            logger.exception("Unhandled error on %s %s", scope.get("method"), scope.get("path"))
            if started:
                raise
            body = JSONResponse(
                status_code=500,
                content={"success": False, "code": "server_error",
                         "error": msg("Something went wrong. Please try again.")},
            )
            await body(scope, receive, send)


# ─── Client IP ────────────────────────────────────────────────────────

def client_ip(request: Request) -> str:
    if IS_PRODUCTION:
        # Fly's edge proxy sets this and overwrites any client-supplied value.
        fly_ip = request.headers.get("fly-client-ip")
        if fly_ip:
            return fly_ip.strip()
    return request.client.host if request.client else "unknown"


# ─── Rate limiting ────────────────────────────────────────────────────
# Fixed-window counters in MongoDB, so limits hold across several machines.
# Documents expire through a TTL index on `expires_at`.

class RateLimited(Exception):
    def __init__(self, retry_after: int):
        super().__init__("rate limited")
        self.retry_after = max(1, int(retry_after))


from api_messages import msg  # noqa: E402


async def rate_limited_handler(_request: Request, exc: RateLimited):
    return JSONResponse(
        status_code=429,
        content={"success": False, "code": "rate_limited",
                 "error": msg("Too many attempts. Please wait a moment and try again.")},
        headers={"Retry-After": str(exc.retry_after)},
    )


# Keyed hash (B3-11): a plain SHA-256 of an email or IPv4 address can be
# reversed by trying every address. The key is a server secret (JWT_SECRET,
# or RATE_LIMIT_KEY to rotate it separately); rotating it only resets the
# open counter windows (≤ 1 hour). Counters themselves expire with their window.
_RATE_KEY = (os.environ.get("RATE_LIMIT_KEY") or os.environ.get("JWT_SECRET")
             or secrets.token_hex(32)).encode()


def _hash_key(value: str) -> str:
    # Don't store raw emails / IPs in the counter collection.
    return hmac.new(_RATE_KEY, value.strip().lower().encode(), hashlib.sha256).hexdigest()[:32]


async def enforce_rate_limit(db: AsyncIOMotorDatabase, scope: str, subject: str,
                             limit: int, window_seconds: int) -> None:
    """Count one hit for (scope, subject); raise RateLimited past `limit` per window."""
    if not RATE_LIMITS_ENABLED or not subject:
        return
    now = time.time()
    bucket = int(now // window_seconds)
    window_end = (bucket + 1) * window_seconds
    doc = await db.rate_limits.find_one_and_update(
        {"_id": f"{scope}:{_hash_key(subject)}:{window_seconds}:{bucket}"},
        {"$inc": {"n": 1},
         "$setOnInsert": {"expires_at": datetime.fromtimestamp(window_end, tz=timezone.utc)}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    if doc["n"] > limit:
        raise RateLimited(window_end - now)


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.rate_limits.create_index("expires_at", expireAfterSeconds=0)
