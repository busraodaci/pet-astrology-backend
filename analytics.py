"""
Privacy-friendly product analytics: anonymous, aggregated, EU-hosted, no tracking.

    POST /api/events          {event, install_id, app_version, lang}
    GET  /api/events/summary  owner only (ADMIN_TOKEN), daily counts

What is stored (MongoDB, same EU cluster as the app):
  • event_counts: one row per (UTC day, event, lang, app_version) with two
    integers: `n` (events) and `installs` (distinct installs that day).
    No user id, no IP address, no install id, no device data, no timestamps
    finer than a day. Rows are kept 25 months, then removed by a TTL index.
  • event_installs: to count distinct installs per day, an HMAC-SHA-256 of
    (event, install_id) keyed with a random salt of that UTC day. The salt
    (analytics_salts) is random, never derived from anything, and both the
    salt and the hashes of a day expire one hour after that UTC day ends
    (TTL index; MongoDB's TTL monitor runs about once a minute, so deletion
    can lag by a minute or two). Once the salt is gone the hashes can't be
    linked to an install or to another day: cross-day tracking is impossible.
  • app_version is the app's own "1.2.3" or "1.2.3(45)" (max 3 numeric parts,
    optional build number; ≤ 20 characters), or 'ios' / 'android' / 'web' /
    'unknown'; anything else is refused (422), so the field can't carry free
    text or identifiers.

What is NOT done: no account link (the bearer token is never read), no IP
storage (the per-IP rate limit counter is a hash that expires within 10
minutes, see security.enforce_rate_limit), no third-party SDK, no cookies,
no advertising identifier, no profiling. `install_id` is a random UUID the app
generates on the device; it is not the IDFA/IDFV.

Under GDPR this is aggregate statistics; the install id is processed only
transiently. Legal basis: consent (GDPR art. 6(1)(a); ePrivacy art. 5(3),
Czech Act 127/2005 § 89(3)): the app asks once in onboarding and can be
switched off in Account; it generates the random id and sends events only
after "yes" (frontend/src/lib/analytics.js, PA-CMP-017). The server can't
tell who consented, so it keeps no per-person consent record.
"""

import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from pymongo.errors import DuplicateKeyError

from api_messages import msg
from i18n import SUPPORTED
from security import client_ip, enforce_rate_limit

events_router = APIRouter(prefix="/events", tags=["analytics"])

ALLOWED_EVENTS = frozenset({
    "onboarding_started", "pet_added", "first_result",
    "share_card", "paywall_view", "trial_started",
})
EVENTS_RATE_LIMIT = (60, 10 * 60)          # per IP per 10 minutes
AGGREGATE_RETENTION = timedelta(days=760)  # ~25 months
_VERSION_RE = re.compile(r"^\d{1,4}(\.\d{1,4}){0,2}( ?\(\d{1,6}\))?$")
_VERSION_WORDS = frozenset({"ios", "android", "web", "unknown"})
# Salts and per-day install hashes live until this long after their UTC day.
_DAY_GRACE = timedelta(hours=1)
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-?([0-9a-fA-F]{4}-?){3}[0-9a-fA-F]{12}$")


class EventIn(BaseModel):
    event: str = Field(..., max_length=40)
    install_id: str = Field(..., max_length=36)
    app_version: str = Field("unknown", max_length=20)
    lang: str = Field("en", max_length=10)

    @field_validator("event")
    @classmethod
    def _allowed(cls, v):
        if v not in ALLOWED_EVENTS:
            raise ValueError("unknown event")
        return v

    @field_validator("install_id")
    @classmethod
    def _uuid(cls, v):
        if not _UUID_RE.match(v):
            raise ValueError("install_id must be a random UUID")
        return v.lower().replace("-", "")

    @field_validator("app_version")
    @classmethod
    def _version(cls, v):
        v = (v or "").strip()
        if v.lower() in _VERSION_WORDS:
            return v.lower()
        if not _VERSION_RE.match(v):
            raise ValueError("invalid app_version")
        return v.replace(" ", "")          # "1.0 (3)" and "1.0(3)" count as one

    @field_validator("lang")
    @classmethod
    def _lang(cls, v):
        code = (v or "").split("-")[0].lower()
        return code if code in SUPPORTED else "other"


def _utc_day(now: datetime) -> str:
    return now.strftime("%Y-%m-%d")


def _day_end(now: datetime) -> datetime:
    """Midnight UTC at the end of `now`'s day."""
    return now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)


async def _day_salt(db, day: str, now: datetime) -> str:
    """The random salt of `day`, created by whoever needs it first (all
    machines share it through Mongo). Deleted with the day by a TTL index."""
    doc = await db.analytics_salts.find_one({"_id": day})
    if doc:
        return doc["salt"]
    try:
        await db.analytics_salts.insert_one({
            "_id": day, "salt": secrets.token_hex(32),
            "expires_at": _day_end(now) + _DAY_GRACE,
        })
    except DuplicateKeyError:
        pass
    return (await db.analytics_salts.find_one({"_id": day}))["salt"]


@events_router.post("", status_code=202)
async def record_event(body: EventIn, request: Request):
    db = request.app.state.db
    await enforce_rate_limit(db, "events_ip", client_ip(request), *EVENTS_RATE_LIMIT)
    now = datetime.now(timezone.utc)
    day = _utc_day(now)
    salt = await _day_salt(db, day, now)
    h = hmac.new(salt.encode(), f"{body.event}|{body.install_id}".encode(),
                 hashlib.sha256).hexdigest()[:32]
    first_today = True
    try:
        await db.event_installs.insert_one({
            "_id": f"{day}|{h}",
            "expires_at": _day_end(now) + _DAY_GRACE,
        })
    except DuplicateKeyError:
        first_today = False
    await db.event_counts.update_one(
        {"_id": f"{day}|{body.event}|{body.lang}|{body.app_version}"},
        {"$inc": {"n": 1, "installs": 1 if first_today else 0},
         "$setOnInsert": {"day": day, "event": body.event, "lang": body.lang,
                          "app_version": body.app_version,
                          "expires_at": now + AGGREGATE_RETENTION}},
        upsert=True,
    )
    return {"success": True}


def _admin_ok(token: Optional[str]) -> bool:
    expected = os.environ.get("ADMIN_TOKEN", "")
    if len(expected) < 16 or not token:
        return False                                   # disabled unless configured
    return hmac.compare_digest(token.encode(), expected.encode())


@events_router.get("/summary")
async def events_summary(
    request: Request,
    days: int = 30,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    """Daily totals per event (and per lang / app version). Owner only:
    `Authorization: Bearer <ADMIN_TOKEN>` or `X-Admin-Token`."""
    bearer = authorization[7:].strip() if (authorization or "").lower().startswith("bearer ") else None
    db = request.app.state.db
    if not _admin_ok(x_admin_token or bearer):
        # Same rate limit as wrong logins: no brute forcing the token.
        await enforce_rate_limit(db, "events_admin_ip", client_ip(request), 20, 10 * 60)
        return JSONResponse(status_code=401, content={
            "success": False, "code": "unauthorized",
            "error": msg("Please sign in again.")})
    days = max(1, min(int(days), 400))
    since = _utc_day(datetime.now(timezone.utc) - timedelta(days=days - 1))
    rows = await db.event_counts.find({"day": {"$gte": since}}, {"_id": 0, "expires_at": 0}) \
        .sort([("day", 1), ("event", 1)]).to_list(length=None)
    totals = {}
    for r in rows:
        t = totals.setdefault(r["event"], {"n": 0, "installs": 0})
        t["n"] += r.get("n", 0)
        t["installs"] += r.get("installs", 0)    # sum of daily distinct installs
    return {"success": True, "since": since, "days": days, "totals": totals, "rows": rows}


async def ensure_indexes(db) -> None:
    await db.event_counts.create_index("expires_at", expireAfterSeconds=0)
    await db.event_counts.create_index("day")
    await db.event_installs.create_index("expires_at", expireAfterSeconds=0)
    await db.analytics_salts.create_index("expires_at", expireAfterSeconds=0)
