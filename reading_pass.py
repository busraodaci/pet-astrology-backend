"""
Reading passes: server-side enforcement of reading credits.

The client spends a credit with POST /api/credits/consume. When the server
allows the reading (credit spent, reading already unlocked today, free Oracle
card, or unlimited plan) it also returns a short-lived *reading pass*. The
compute endpoints (natal chart, transits, synastry, ...) only run when the
request carries a valid pass for one of the features they serve:

    X-Reading-Pass: <token>

Why a pass rather than charging inside each compute endpoint: one reading
often calls several endpoints (a transit reading calls natal-chart and then
transit-chart; the natal page also loads interpretations), and natal-chart is
shared by several features. Charging per endpoint would double-charge; a pass
ties all the calls of one reading to the single credit spent for it.

Storage — `reading_passes` collection:

    {
      token:      str       # 256-bit random, URL-safe; the bearer secret
      user_id:    str
      feature:    str       # one of credits.CREDIT_FEATURES
      subject_key:str       # keyed hash of the client's key (subject_key_hash), never the key
      uses:       int       # incremented atomically on every compute call
      max_uses:   int
      subjects:   {kind: h} # what this pass was used for (see "Subject binding")
      unlock:     {day, key}# metered plans: the paid reading this pass re-opens
      expires_at: datetime  # TTL index removes the doc afterwards
      created_at: float
    }

Subject binding. The client names a reading with any `subject_key` it likes,
so the server can't trust it to say WHICH chart a credit paid for. Instead each
compute endpoint hashes the birth data (or chart) of the request itself, per
kind of input: 'birth' (date/time/place), 'natal' (the chart's Sun/Moon),
'date', 'pair', 'pet', 'oracle', ... The first call of each kind binds the pass
to that subject; later calls with a different subject are refused
(code 'reading_pass_subject_mismatch'), so one credit = one chart. The natal
chart endpoint also binds the chart it computed, so the follow-up calls of the
same reading (interpretations, transits, decans, Sabian) keep working.

On metered plans a free re-open of a paid reading (credits: already_unlocked)
gets a new pass that inherits the binding of the original (stored on the
day's daily_usage row), so re-opening can't be turned into free readings of
other charts. Unlimited plans (and FREE_MODE) get independent passes.

When the request carries a bearer token, it must belong to the pass's user.

Privacy (GAP-45). Nothing here stores what the client sent in clear text:
the client's `subject_key` (old builds: names, birth data or an Oracle
question; current builds: a SHA-256 of them) is stored only as an HMAC-SHA256
keyed with a server secret (subject_key_hash), and the subject hashes are
keyed the same way, so they can't be reversed by trying every birth date and
place. The key is READING_KEY_SECRET, else JWT_SECRET; rotating it only
means today's readings are charged once more on re-open and live passes
(<= 30 min) stop matching.

Set ENFORCE_READING_PASS=false to switch enforcement off (emergency rollback,
or while an old app build that doesn't send the header is still live).
"""

import functools
import hashlib
import hmac
import json
import os
import secrets
import time
import typing
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable, List, Optional, Tuple, Type

from fastapi import Request, Response
from fastapi.routing import APIRoute
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from motor.motor_asyncio import AsyncIOMotorDatabase

from api_messages import msg

PASS_HEADER = "X-Reading-Pass"
PASS_TTL = timedelta(minutes=30)
# Generous enough for re-renders, tab switches and retries within one reading;
# small enough that one credit can't be turned into a bulk chart service.
PASS_MAX_USES = 20
# A quick Oracle card is one random pull: one use plus one retry.
MAX_USES_BY_FEATURE = {"oracle_quick": 2}

ENFORCE_READING_PASS = os.environ.get("ENFORCE_READING_PASS", "true").lower() in (
    "1", "true", "yes", "on",
)

# Which reading features each compute endpoint accepts.
NATAL_FEATURES = ("natal", "transit", "egyptian", "life_map")

Subjects = List[Tuple[str, str]]   # [(kind, hash)]

# Server secret for every hash stored by this module and credits.py (GAP-45).
_READING_KEY = (os.environ.get("READING_KEY_SECRET") or os.environ.get("JWT_SECRET")
                or secrets.token_hex(32)).encode()
# Marks a stored credits key / pass subject_key as already hashed (lets the
# maintenance job find rows written by older server versions).
HASHED_PREFIX = "h1."


def _keyed(domain: str, raw: str) -> str:
    return hmac.new(_READING_KEY, f"{domain}\0{raw}".encode(), hashlib.sha256).hexdigest()[:32]


def subject_key_hash(subject_key: str) -> str:
    """One-way keyed hash of whatever key the client sent (raw or pre-hashed)."""
    return HASHED_PREFIX + _keyed("subject_key", str(subject_key or "").strip())


def credit_key(feature: str, subject_key: str) -> str:
    """The `daily_usage.keys` entry of one reading: 'natal:h1.<hmac>'."""
    return f"{feature}:{subject_key_hash(subject_key)}"


def is_hashed_credit_key(key: str) -> bool:
    _, _, rest = str(key).partition(":")
    return rest.startswith(HASHED_PREFIX)


class ReadingPassError(Exception):
    """Raised when a compute endpoint is called without a usable pass."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.message = message
        self.code = code


async def reading_pass_error_handler(_request: Request, exc: ReadingPassError):
    # Same {success, error} shape as every other endpoint so the existing
    # frontend error handling shows the message; 402 = payment required.
    return JSONResponse(
        status_code=402,
        content={"success": False, "error": exc.message, "code": exc.code},
    )


def _required():
    return ReadingPassError(
        msg("This reading needs a credit. Please start it again from the app."),
        "reading_pass_required")


def _invalid():
    return ReadingPassError(
        msg("Your reading session expired. Please open the reading again."),
        "reading_pass_invalid")


def _mismatch():
    return ReadingPassError(
        msg("This reading was unlocked for a different chart. Please start a new reading for this one."),
        "reading_pass_subject_mismatch")


# ─── Subject hashes (computed on the server from the request) ────────

def subject_hash(*parts) -> str:
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return _keyed("subject", raw)


def _r(v, nd=2):
    try:
        return round(float(v), nd)
    except (TypeError, ValueError):
        return str(v)


def _day(v) -> str:
    return str(v or "")[:10]


def birth_parts(d: dict, prefix: str = "") -> tuple:
    """(date, time, lat, lon, tz) of a birth, rounded so float noise can't
    split one person into two subjects (0.01° ≈ 1 km)."""
    g = lambda k: (d or {}).get(prefix + k)   # noqa: E731
    return (_day(g("birth_date")), str(g("birth_time") or "")[:5],
            _r(g("latitude")), _r(g("longitude")), _r(g("timezone_offset")))


def natal_hash(natal: dict) -> str:
    """One natal chart = its Sun and Moon longitudes (0.01°; the Moon moves
    that far in ~2 minutes). Planet names are normalised because the web app
    posts 'sun' / 'north_node' where the server returns 'Sun' / 'North Node'."""
    planets = {}
    for name, p in ((natal or {}).get("planets") or {}).items():
        if isinstance(p, dict) and p.get("longitude") is not None:
            planets[str(name).strip().lower().replace(" ", "_")] = _r(p["longitude"])
    core = {k: planets[k] for k in ("sun", "moon") if k in planets}
    if core:
        return subject_hash("natal", core)
    asc = (natal or {}).get("ascendant")
    return subject_hash("natal", planets, asc if isinstance(asc, (str, int, float)) else
                        (asc or {}).get("longitude") if isinstance(asc, dict) else None)


def _pet_parts(p: dict) -> tuple:
    """Everything that identifies one pet's reading: type, resolved breed id
    (so "Dalmaçyalı" and "Dalmatian" hash the same), every date form the
    pet model accepts (exact / month / season / year, adoption day) and place."""
    p = p or {}
    pet_type = str(p.get("pet_type") or "").lower()
    breed = str(p.get("breed") or "").strip()
    try:
        from pet_synastry import resolve_breed
        breed = resolve_breed(pet_type, breed) or breed
    except Exception:
        pass
    return (pet_type, breed.lower(),
            p.get("birth_date") or None, p.get("birth_date_precision") or None,
            p.get("birth_season") or None, p.get("adoption_date") or None,
            p.get("birth_year"), p.get("birth_month"), p.get("birth_day") or None,
            _r(p.get("latitude") or 0), _r(p.get("longitude") or 0),
            # Same place and date but another UTC offset = another chart (B3-08).
            _r(p.get("timezone_offset") or 0))


# Per-endpoint subject extractors: raw JSON body → [(kind, hash)].
def subjects_birth(body: dict) -> Subjects:
    return [("birth", subject_hash(*birth_parts(body)))]


def subjects_natal(body: dict) -> Subjects:
    return [("natal", natal_hash(body.get("natal") or {}))]


def subjects_date(body: dict) -> Subjects:
    return [("date", subject_hash(_day(body.get("birth_date"))))]


def subjects_mayan(body: dict) -> Subjects:
    return [("mayan", subject_hash(_day(body.get("birth_date")),
                                   _day(body.get("companion_birth_date"))))]


def subjects_synastry(body: dict) -> Subjects:
    return [("pair", subject_hash(birth_parts(body, "person1_"), birth_parts(body, "person2_")))]


def subjects_pet_chart(body: dict) -> Subjects:
    return [("pet", subject_hash(*_pet_parts(body)))]


def subjects_pet_synastry(body: dict) -> Subjects:
    # Also binds the pet itself ('pet', same hash as /pet/chart): one
    # pet_synastry credit covers ONE pet — its chart and its synastry — not
    # the chart of one pet plus the synastry of another (N9).
    return [("pet_pair", subject_hash(birth_parts(body.get("owner") or {}),
                                      _pet_parts(body.get("pet")))),
            ("pet", subject_hash(*_pet_parts(body.get("pet"))))]


def subjects_oracle(body: dict) -> Subjects:
    return [("oracle", subject_hash(str(body.get("spread") or "single"),
                                    str(body.get("question") or "").strip().lower(),
                                    str(body.get("mode") or "stateless")))]


def subjects_for_natal_chart(chart: dict, request_body: dict) -> Subjects:
    """What a computed natal chart also unlocks within the same reading."""
    return [("natal", natal_hash(chart)), ("date", subject_hash(_day(request_body.get("birth_date"))))]


# ─── Issuing ─────────────────────────────────────────────────────────

def unlock_key_id(key: str) -> str:
    """Mongo-safe field name for a credits key (credit_key())."""
    return hashlib.sha256(key.encode()).hexdigest()[:24]


async def issue_pass(db: AsyncIOMotorDatabase, user_id: str, feature: str,
                     subject_key: str, unlock: Optional[dict] = None) -> str:
    """`unlock` = {'day', 'key'} ties the pass to a paid reading (metered plans):
    its subject binding is then shared with every re-open of that reading.
    `subject_key` is stored only as its keyed hash."""
    token = secrets.token_urlsafe(32)
    doc = {
        "token": token,
        "user_id": user_id,
        "feature": feature,
        "subject_key": subject_key_hash(subject_key),
        "uses": 0,
        "max_uses": MAX_USES_BY_FEATURE.get(feature, PASS_MAX_USES),
        "subjects": {},
        "expires_at": datetime.now(timezone.utc) + PASS_TTL,
        "created_at": time.time(),
    }
    if unlock:
        doc["unlock"] = {"day": unlock["day"], "key": unlock_key_id(unlock["key"])}
    await db.reading_passes.insert_one(doc)
    return token


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.reading_passes.create_index("token", unique=True)
    await db.reading_passes.create_index("expires_at", expireAfterSeconds=0)


# ─── Checking ────────────────────────────────────────────────────────

def _bearer_user(request: Request) -> Optional[str]:
    auth = request.headers.get("authorization") or ""
    if not auth.lower().startswith("bearer "):
        return None
    from auth_routes import decode_token   # late import: auth_routes imports a lot
    payload = decode_token(auth[7:].strip())
    return (payload or {}).get("sub")


async def _check_daily(db, doc: dict, subjects: Subjects) -> None:
    """Read-only: would binding `subjects` clash with the paid reading this
    metered re-open belongs to? (No write: see "Commit after success".)"""
    unlock = doc.get("unlock")
    if not unlock or not subjects:
        return
    row = await db.daily_usage.find_one({"user_id": doc["user_id"], "day": unlock["day"]},
                                        {"_id": 0, "bindings": 1})
    bound = ((row or {}).get("bindings") or {}).get(unlock["key"]) or {}
    if any(kind in bound and bound[kind] != h for kind, h in subjects):
        raise _mismatch()


async def _bind_daily(db, doc: dict, subjects: Subjects) -> None:
    """Metered re-opens share one binding per paid reading (daily_usage row)."""
    unlock = doc.get("unlock")
    if not unlock:
        return
    for kind, h in subjects:
        field = f"bindings.{unlock['key']}.{kind}"
        res = await db.daily_usage.update_one(
            {"user_id": doc["user_id"], "day": unlock["day"],
             "$or": [{field: {"$exists": False}}, {field: h}]},
            {"$set": {field: h}},
        )
        if res.matched_count == 0:
            exists = await db.daily_usage.count_documents(
                {"user_id": doc["user_id"], "day": unlock["day"]})
            if exists:
                raise _mismatch()


async def check_pass(request: Request, token: str, subjects: Subjects,
                     allowed: Iterable[str], spend: bool,
                     validate: Optional[Callable[[], None]] = None) -> dict:
    """Read-only checks of a pass: feature / expiry / uses / owner, then the
    body (`validate()`: a forged / expired pass still answers 402, a valid
    pass with a broken body answers 422), then the subject binding. Writes
    nothing; commit_pass() does that once the endpoint has succeeded."""
    db: AsyncIOMotorDatabase = request.app.state.db
    now = datetime.now(timezone.utc)
    doc = await db.reading_passes.find_one({"token": token}, {"_id": 0})
    if (not doc or doc.get("feature") not in tuple(allowed)
            or doc["expires_at"].replace(tzinfo=timezone.utc) <= now
            or (spend and doc.get("uses", 0) >= doc.get("max_uses", PASS_MAX_USES))):
        raise _invalid()
    bearer = _bearer_user(request)
    if bearer and bearer != doc.get("user_id"):
        raise _invalid()
    if validate:
        validate()
    bound = doc.get("subjects") or {}
    if any(kind in bound and bound[kind] != h for kind, h in subjects):
        raise _mismatch()
    await _check_daily(db, doc, [(k, h) for k, h in subjects if k not in bound])
    return doc


async def commit_pass(request: Request, token: str, subjects: Subjects,
                      allowed: Iterable[str], spend: bool) -> dict:
    """Atomically bind `subjects` (and spend a use). Re-checks everything in
    the update filter, so a concurrent request that bound another subject or
    used the last use first makes this one fail (402) instead of overrunning."""
    db: AsyncIOMotorDatabase = request.app.state.db
    now = datetime.now(timezone.utc)
    doc = await db.reading_passes.find_one({"token": token}, {"_id": 0})
    if not doc:
        raise _invalid()
    bound = doc.get("subjects") or {}
    if any(kind in bound and bound[kind] != h for kind, h in subjects):
        raise _mismatch()
    new = [(k, h) for k, h in subjects if k not in bound]
    if new:
        await _bind_daily(db, doc, new)

    filt = {"token": token, "feature": {"$in": list(allowed)}, "expires_at": {"$gt": now}}
    if spend:
        filt["$expr"] = {"$lt": ["$uses", "$max_uses"]}
    filt["$and"] = [{"$or": [{f"subjects.{k}": {"$exists": False}}, {f"subjects.{k}": h}]}
                    for k, h in subjects] or [{}]
    update = {}
    if spend:
        update["$inc"] = {"uses": 1}
    if subjects:
        update["$set"] = {f"subjects.{k}": h for k, h in subjects}
    if not update:
        return doc
    res = await db.reading_passes.find_one_and_update(
        filt, update, projection={"_id": 0, "user_id": 1, "feature": 1, "token": 1, "unlock": 1})
    if not res:
        # Lost a race: tell apart "used up / expired" from "other chart".
        again = await db.reading_passes.find_one({"token": token}, {"_id": 0, "subjects": 1})
        b = (again or {}).get("subjects") or {}
        if again and any(k in b and b[k] != h for k, h in subjects):
            raise _mismatch()
        raise _invalid()
    return res


async def bind_subjects(request: Request, token: str, subjects: Subjects,
                        allowed: Iterable[str], spend: bool,
                        validate: Optional[Callable[[], None]] = None) -> dict:
    """Check and commit in one go (for callers outside a PassRoute)."""
    await check_pass(request, token, subjects, allowed, spend, validate)
    return await commit_pass(request, token, subjects, allowed, spend)


# ─── Commit after success (F1) ───────────────────────────────────────
#
# A pass is bound / spent ONLY when the endpoint answers 2xx/3xx. The
# dependency (require_reading_pass) runs the read-only checks and leaves a
# pending commit on the request; PassRoute runs the endpoint and commits
# afterwards. So any 4xx — pydantic 422, a handler's own 422 (unknown breed,
# Feb 31, bad pet type, ...), 402, 500, an exception — leaves the pass
# exactly as it was, and the corrected request with the same pass works.
# Every route (and every router) that uses require_reading_pass must use
# PassRoute; the dependency refuses to run elsewhere (500, caught by
# tests_unit), so a new route can't silently fall back to bind-first.

_PENDING = "reading_pass_pending"


class PassRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        handler = super().get_route_handler()

        async def route_handler(request: Request) -> Response:
            response = await handler(request)
            pending = request.scope.get("state", {}).pop(_PENDING, None)
            if pending and response.status_code < 400:
                try:
                    await commit_pass(request, pending["token"], pending["subjects"],
                                      pending["allowed"], spend=True)
                except ReadingPassError as exc:
                    return await reading_pass_error_handler(request, exc)
            return response

        return route_handler


def _body_model(request: Request) -> Optional[Type[BaseModel]]:
    """The pydantic model of the route's JSON body (first BaseModel parameter
    of the endpoint), so the pass dependency can validate before binding."""
    route = request.scope.get("route")
    endpoint = getattr(route, "endpoint", None)
    if endpoint is None:
        return None
    return _endpoint_body_model(endpoint)


@functools.lru_cache(maxsize=None)
def _endpoint_body_model(endpoint) -> Optional[Type[BaseModel]]:
    try:
        hints = typing.get_type_hints(endpoint)
    except Exception:
        hints = getattr(endpoint, "__annotations__", {}) or {}
    for name, ann in hints.items():
        if name != "return" and isinstance(ann, type) and issubclass(ann, BaseModel):
            return ann
    return None


def _validate_first(request: Request, body) -> None:
    """B3-01: a body that fails validation must not bind or spend the pass.

    FastAPI runs dependencies BEFORE it validates the body, so without this a
    422 would still bind the pass to the broken request's subject (and count
    a use); the corrected request then got reading_pass_subject_mismatch.
    Raises the same RequestValidationError FastAPI would (same 422 handler)."""
    model = _body_model(request)
    if model is None:
        return
    try:
        model.model_validate(body)
    except ValidationError as e:
        raise RequestValidationError(
            [{**err, "loc": ("body", *err.get("loc", ()))} for err in e.errors()])


def require_reading_pass(*features: str,
                         subjects: Optional[Callable[[dict], Subjects]] = None,
                         features_for: Optional[Callable[[dict], Iterable[str]]] = None):
    """FastAPI dependency: the request must carry a valid pass for one of `features`.

    `subjects(body)` names what the request computes (see the extractors
    above); the pass gets bound to it. `features_for(body)` can narrow the
    accepted features for a particular body (an Oracle spread needs an
    oracle_spread pass, a quick-card pass only opens the single card)."""
    allowed: Tuple[str, ...] = tuple(features)

    async def _dependency(request: Request) -> None:
        if not ENFORCE_READING_PASS:
            return
        token = (request.headers.get(PASS_HEADER) or "").strip()
        if not token:
            raise _required()

        try:
            raw = await request.json()      # cached by Starlette: parsed once
        except Exception:
            raw = None
        body = raw if isinstance(raw, dict) else {}
        ok = allowed
        if features_for:
            ok = tuple(f for f in allowed if f in set(features_for(body)))
        subs: Subjects = []
        if subjects:
            try:
                subs = subjects(body)
            except Exception:
                # Unusual body: bind to the whole body so it still counts as one subject.
                subs = [("body", subject_hash(body))]
        if not isinstance(request.scope.get("route"), PassRoute):
            raise RuntimeError("require_reading_pass needs a PassRoute route (commit after success)")
        doc = await check_pass(request, token, subs, ok, spend=True,
                               validate=lambda: _validate_first(request, raw))
        request.state.reading_pass = doc
        request.scope.setdefault("state", {})[_PENDING] = {
            "token": token, "subjects": list(subs), "allowed": ok}

    return _dependency


async def bind_more(request: Request, subjects: Subjects) -> None:
    """After a natal chart is computed: the pass also covers that chart
    (interpretations, transits, ... of the same reading). No extra use is
    spent. Checked now (402 on a clash), written with the pending commit."""
    if not ENFORCE_READING_PASS:
        return
    doc = getattr(request.state, "reading_pass", None)
    pending = request.scope.get("state", {}).get(_PENDING)
    if not doc or not doc.get("token") or not pending:
        return
    await check_pass(request, doc["token"], subjects, (doc["feature"],), spend=False)
    have = dict(pending["subjects"])
    for k, h in subjects:
        if k in have and have[k] != h:
            raise _mismatch()
        if k not in have:
            pending["subjects"].append((k, h))
