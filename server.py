import asyncio
import functools
import hmac
import inspect
import re
from fastapi import FastAPI, APIRouter, Request, Depends, Header, Query
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from i18n import LanguageMiddleware
from api_messages import msg, error_text, is_input_error
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional
import uuid
from datetime import date as date_cls, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pymongo.errors import DuplicateKeyError


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Imported after load_dotenv: it reads APP_ENV and friends at import time.
from security import (  # noqa: E402
    IS_PRODUCTION, BodySizeLimitMiddleware, RateLimited, SecurityHeadersMiddleware,
    UnhandledErrorMiddleware, client_ip, enforce_rate_limit,
    ensure_indexes as ensure_security_indexes, rate_limited_handler,
    validate_production_config,
)

# Refuse to boot with unsafe production settings (missing secrets, CORS '*', ...)
validate_production_config()

# Logs never carry personal data (birth data, names, coordinates, emails, IPs):
# every handler's output is scrubbed (see log_privacy.py).
import log_privacy  # noqa: E402
log_privacy.install()
import maintenance  # noqa: E402
from analytics import events_router, ensure_indexes as ensure_analytics_indexes  # noqa: E402

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix. No interactive docs in production:
# they hand an attacker a map of every endpoint.
@asynccontextmanager
async def lifespan(_app):
    await create_indexes()
    # One-off, idempotent: drop last names / phone numbers of old accounts.
    try:
        await maintenance.minimise_accounts(db)
    except Exception as e:
        logger.warning("Account minimisation failed: %s", type(e).__name__)
    background = [
        # The first timezone lookup builds the polygon index (~1 s, tens of
        # MB). Do it now, off the event loop, not inside the first user's request.
        asyncio.create_task(asyncio.to_thread(_warm_timezone_finder)),
        # Retention jobs: unverified sign-ups (7 days), migrated server copies (30 days).
        asyncio.create_task(maintenance.run_forever(db)),
    ]
    yield
    for task in background:
        task.cancel()
    client.close()


def _warm_timezone_finder() -> None:
    try:
        from astro_calculator import warm_timezone_finder
        warm_timezone_finder()
    except Exception as e:      # never fatal: the first lookup builds it instead
        logging.getLogger(__name__).warning("TimezoneFinder warm-up failed: %s", type(e).__name__)


app = FastAPI(
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

# Store db in app state for access in routes
app.state.db = db

# Create a router with the /api prefix
# PassRoute: reading passes are bound / spent only after a successful answer (F1).
from reading_pass import PassRoute
api_router = APIRouter(prefix="/api", route_class=PassRoute)


# Public privacy policy (linked from the App Store / Google Play listings).
_PRIVACY_HTML = (ROOT_DIR / "static" / "privacy.html").read_text(encoding="utf-8")


@app.get("/privacy", include_in_schema=False)
async def privacy_policy():
    return HTMLResponse(
        _PRIVACY_HTML,
        headers={
            # Static page with inline CSS only: no scripts, no external resources.
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
            "Cache-Control": "public, max-age=3600",
        },
    )


# Health check (used by Fly's load balancer and the Docker HEALTHCHECK)
@api_router.get("/")
async def root():
    return {"message": "Hello World"}


# AGPL-3.0 §13: users interacting with the server over a network must be
# offered its Corresponding Source. In production SOURCE_URL is required
# (https://, not the placeholder: security.validate_production_config);
# the placeholder only shows on development servers.
@api_router.get("/source")
async def source_code():
    return {
        "success": True,
        "license": "AGPL-3.0-or-later",
        "source_url": os.environ.get("SOURCE_URL", "https://example.invalid/pet-astrology-backend"),
        "notice": "This server uses the Swiss Ephemeris (pyswisseph) under the GNU AGPL. "
                  "Its complete source code is available at source_url.",
    }


# Astrology Models
_DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}")
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d(:[0-5]\d)?$")


# Shared with the pet and persons routes (B3-07): format, range, not future.
from birth_validation import (
    valid_birth_date as _valid_birth_date, not_future as _not_future,
    past_birth_date as _past_birth_date, optional_past_birth_date as _optional_past_birth_date,
)


def _valid_birth_time(v: Optional[str]) -> Optional[str]:
    if v is None or str(v).strip() == "":
        return None                  # unknown birth time
    if not _TIME_RE.match(str(v).strip()):
        raise ValueError("birth_time must be HH:MM")
    return str(v).strip()


class NatalChartRequest(BaseModel):
    birth_date: str  # ISO format YYYY-MM-DD
    birth_time: Optional[str] = None  # HH:MM; None / "" = unknown
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    timezone_offset: float = Field(..., ge=-14, le=14)  # UTC offset in hours

    _date = field_validator("birth_date")(_valid_birth_date)
    _time = field_validator("birth_time")(_valid_birth_time)

    @field_validator("birth_date")
    @classmethod
    def _past(cls, v):              # runs after _valid_birth_date (format checked)
        return _not_future(v)

class TimezoneRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    date: str  # ISO format for historical accuracy

class SynastryRequest(BaseModel):
    person1_birth_date: str
    person1_birth_time: Optional[str] = None   # None / "" = unknown
    person1_latitude: float = Field(..., ge=-90, le=90)
    person1_longitude: float = Field(..., ge=-180, le=180)
    person1_timezone_offset: float = Field(..., ge=-14, le=14)
    person2_birth_date: str
    person2_birth_time: Optional[str] = None
    person2_latitude: float = Field(..., ge=-90, le=90)
    person2_longitude: float = Field(..., ge=-180, le=180)
    person2_timezone_offset: float = Field(..., ge=-14, le=14)
    # Human–human synastry by default; aliases (love, colleague, pet) are
    # mapped by calculate_synastry.
    relationship_type: str = Field("romantic", max_length=30)

    # Both people: format, range and not in the future (B3-07).
    _d1 = field_validator("person1_birth_date", "person2_birth_date")(_past_birth_date)
    _t1 = field_validator("person1_birth_time", "person2_birth_time")(_valid_birth_time)


class OracleDrawRequest(BaseModel):
    """Pull a spread from the Mayan oracle deck.

    `question` may be empty for a "daily energy" pull.
    `spread`: 'single' | 'three_card' | 'compass' | 'mirror'.
    `anchor_kin`: optional — the asker's natal Kin (1..260) to personalise the seed.
    `deep`: include narrative + oracle relationships per card (heavier payload).
    `mode`: 'stateless' (deterministic by question+day) or 'random' (truly fresh each pull, persisted as journal entry).
    `save`: if True and authenticated, store the draw in the reading journal.
    """
    question: str = Field("", max_length=500)
    spread: str = Field("single", max_length=20)
    anchor_kin: Optional[int] = Field(None, ge=1, le=260)
    deep: bool = True
    mode: str = Field("stateless", max_length=20)
    # Current app: False (the journal lives on the phone). Old builds send True.
    save: bool = False
    # Optional idempotency key (or the Idempotency-Key header): a double tap
    # sends the same value twice and saves only one journal entry.
    client_request_id: Optional[str] = Field(None, max_length=100)


class EgyptianDecansRequest(BaseModel):
    """Compute the Sun/Moon/Ascendant decans for an existing natal chart."""
    natal: dict
    time_known: bool = True     # False → no Ascendant decan, uncertain Moon left out


class SabianSymbolsRequest(BaseModel):
    """Compute Sabian symbols for each placement in a natal chart."""
    natal: dict
    # Optional: limit to a subset of points (defaults to all).
    points: Optional[List[str]] = None
    time_known: bool = True     # False → no Asc/MC symbols, no 12:00 placeholder


class LifeCyclesRequest(BaseModel):
    """Compute Saturn / Jupiter / Nodal cycles for a birth date."""
    birth_date: str  # YYYY-MM-DD
    # Optional: exact ephemeris passes are timed from the birth moment.
    birth_time: Optional[str] = None
    timezone_offset: float = Field(0.0, ge=-14, le=14)
    time_known: bool = True

    _date = field_validator("birth_date")(_past_birth_date)
    _time = field_validator("birth_time")(_valid_birth_time)


class NatalInterpretationsRequest(BaseModel):
    """Compute full natal interpretation: per-placement readings + chart headlines.

    Hybrid two-axis reading: planet × sign + planet × house, plus configuration
    recognition (dignities, stelliums, partile aspects, mutual receptions).
    """
    natal: dict
    points: Optional[List[str]] = None
    subject_kind: Optional[str] = "human"   # 'human' | 'pet' — switches narrative voice
    time_known: Optional[bool] = True        # False → no houses / Ascendant / MC (pets)


class MayanTzolkinRequest(BaseModel):
    """Compute Mayan Galactic Signature for a birth date.

    `birth_date` is YYYY-MM-DD. Time of day is irrelevant for the Tzolkin —
    the Kin is a property of the calendar day, not the moment.
    """
    birth_date: str
    # Accepted from older builds and ignored: the answer no longer echoes
    # names back (data minimisation, B3-09).
    name: Optional[str] = Field(None, max_length=100)
    # Optional companion to compute resonance against (e.g. pet birth date).
    companion_birth_date: Optional[str] = None
    companion_name: Optional[str] = Field(None, max_length=100)

    # B3-07: real, past dates only (a bad date used to reach the handler).
    _date = field_validator("birth_date")(_past_birth_date)
    _companion = field_validator("companion_birth_date")(_optional_past_birth_date)


class TransitChartRequest(BaseModel):
    """Compute current transits for an existing natal chart.

    `natal` is the chart payload returned by /api/astrology/natal-chart
    (so we don't recompute Swiss Ephemeris twice). `target_date` is an
    ISO-8601 timestamp; defaults to "now" on the server side.
    """
    natal: dict
    target_date: Optional[str] = None  # ISO-8601, default = now (UTC)
    include_minor_aspects: bool = False
    min_weight: float = 0.0
    annotate: bool = True  # attach interpretation text per aspect
    time_known: bool = True  # False → no house text / angles for the natal side


# Import astrology calculator
from astro_calculator import (
    calculate_natal_chart,
    get_timezone_for_location,
    calculate_synastry
)
from transit_calculator import calculate_transit_chart
from transit_interpretations import annotate_aspects
from mayan_calculator import galactic_signature, signature_resonance
from egyptian_decans import decan_reading as egyptian_decan_reading
from sabian import reading_for_natal as sabian_reading_for_natal
from life_cycles import life_cycles
from natal_interpreter import interpret_natal
from oracle_deck import (
    draw as oracle_draw,
    list_spreads as oracle_list_spreads,
    daily_card as oracle_daily_card,
)
from auth_routes import get_current_user_id
from reading_pass import (
    NATAL_FEATURES, ReadingPassError, ensure_indexes as ensure_reading_pass_indexes,
    reading_pass_error_handler, require_reading_pass, bind_more, subjects_for_natal_chart,
    subjects_birth, subjects_natal, subjects_date, subjects_mayan, subjects_synastry,
    subjects_oracle,
)
from pet_compatibility import get_all_pet_recommendations
from pet_synastry_routes import pet_synastry_router
from auth_routes import auth_router
from persons_routes import persons_router
from subscription_routes import subscription_router
from credits import credits_router


# Public (no login, no credit) but each call is real work: IP rate limit.
TIMEZONE_RATE_LIMIT = (120, 10 * 60)   # per IP per 10 minutes


def _fail(where: str, e: Exception, context: str = "birth") -> JSONResponse:
    """Uniform error answer for the reading endpoints: a localized message for
    the user, 422 for bad input / 500 for a server fault. The log gets the
    error TYPE only (the message of e.g. a date parser echoes the birth data);
    server faults keep their traceback (scrubbed by log_privacy)."""
    if is_input_error(e):
        logger.warning("%s: invalid input (%s)", where, type(e).__name__)
        return JSONResponse(status_code=422, content={
            "success": False, "code": "invalid_input", "error": error_text(e, context=context)})
    logger.exception("%s failed", where)
    return JSONResponse(status_code=500, content={
        "success": False, "code": "server_error", "error": error_text(e, context=context)})


def _invalid(message: str) -> JSONResponse:
    return JSONResponse(status_code=422, content={
        "success": False, "code": "invalid_input", "error": msg(message)})


@functools.lru_cache(maxsize=None)
def _accepts(fn, kw: str) -> bool:
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return kw in params or any(p.kind is p.VAR_KEYWORD for p in params.values())


def _time_known(flag: Optional[bool], natal: Optional[dict]) -> bool:
    """Unknown birth time if the request says so OR the posted chart itself
    does (charts computed without a time carry time_known: false)."""
    return flag is not False and (natal or {}).get("time_known", True) is not False


def _call_time_known(fn, *args, time_known: bool = True, **kwargs):
    """Pass time_known= only to calculators that accept it (they are being
    updated in parallel; older versions don't have the argument)."""
    if _accepts(fn, "time_known"):
        return fn(*args, time_known=time_known, **kwargs)
    return fn(*args, **kwargs)


@api_router.post("/astrology/timezone")
async def get_timezone(body: TimezoneRequest, request: Request):
    """Get timezone for coordinates at a specific date"""
    await enforce_rate_limit(request.app.state.db, "timezone_ip", client_ip(request),
                             *TIMEZONE_RATE_LIMIT)
    try:
        date = datetime.fromisoformat(body.date)
        # Polygon lookup is blocking: keep it off the event loop.
        timezone_str = await asyncio.to_thread(
            get_timezone_for_location, body.latitude, body.longitude, date)
        return {
            "timezone": timezone_str,
            "latitude": body.latitude,
            "longitude": body.longitude,
            "date": body.date
        }
    except Exception as e:
        return _fail("Timezone calculation", e, context="place")


def _natal_chart_sync(request: NatalChartRequest) -> dict:
    kwargs = dict(birth_date=datetime.fromisoformat(request.birth_date), latitude=request.latitude,
                  longitude=request.longitude, timezone_offset=request.timezone_offset)
    try:
        # None = unknown time: the calculator leaves out houses / angles.
        chart_data = calculate_natal_chart(birth_time=request.birth_time, **kwargs)
    except (AttributeError, TypeError):
        if request.birth_time is not None:
            raise
        # Calculator without unknown-time support yet: noon placeholder,
        # flagged so the app shows no houses / Ascendant.
        chart_data = calculate_natal_chart(birth_time="12:00", **kwargs)
        chart_data["time_known"] = False
    # Pet compatibility recommendations based on the chart
    chart_data['pet_recommendations'] = get_all_pet_recommendations(
        chart_data['sun_sign'], chart_data['moon_sign'], chart_data['ascendant_sign'])
    return chart_data


@api_router.post("/astrology/natal-chart",
                 dependencies=[Depends(require_reading_pass(*NATAL_FEATURES, subjects=subjects_birth))])
async def calculate_chart(request: NatalChartRequest, http_request: Request):
    """Calculate natal chart with real astronomical data"""
    try:
        # Swiss Ephemeris + interpretation: tens of ms of CPU, off the event loop.
        chart_data = await asyncio.to_thread(_natal_chart_sync, request)

        # The pass of this reading now also covers this chart's follow-up
        # calls (interpretations, transits, decans, Sabian, life cycles).
        await bind_more(http_request, subjects_for_natal_chart(chart_data, request.model_dump()))

        return {
            "success": True,
            "chart": chart_data
        }
    except ReadingPassError:
        raise
    except Exception as e:
        return _fail("Natal chart calculation", e)


@api_router.get("/oracle/spreads")
async def oracle_spreads():
    """List the available oracle spreads (single, three-card, etc.)."""
    return {"success": True, "spreads": oracle_list_spreads()}


def _oracle_features(body: dict):
    # A quick-card pass (free daily card) only opens the single card.
    if str(body.get("spread") or "single") == "single":
        return ("oracle_quick", "oracle_spread")
    return ("oracle_spread",)


@api_router.post("/oracle/draw", dependencies=[Depends(require_reading_pass(
    "oracle_quick", "oracle_spread", subjects=subjects_oracle, features_for=_oracle_features))])
async def oracle_draw_route(
    fastapi_request: Request,
    request: OracleDrawRequest,
):
    """Pull cards from the Mayan oracle deck.

    Two modes:
      • stateless (default) — same (question, anchor, today) always returns
        the same cards. No spam-draw, no DB writes.
      • random              — each pull is genuinely fresh.

    The draw is computed and returned; the journal lives on the phone (current
    app: save=false). Older builds send save=true: then, when signed in, the
    pull is also stored server-side (see /oracle/readings). Double taps are
    deduplicated by the idempotency key ONLY (Idempotency-Key header or
    client_request_id): two different cards of the same day and question are
    two journal entries (R2-11).

    Free quick card (metered plans): the card of a paid/free quick-card
    unlock is remembered for that day, so re-opening it ("already unlocked")
    shows the same card instead of minting a new random one each time (N3).
    Only the cards are kept (2 days), never the question.
    """
    try:
        db: AsyncIOMotorClient = fastapi_request.app.state.db
        rp = getattr(fastapi_request.state, "reading_pass", None) or {}
        quick_key = None
        if rp.get("feature") == "oracle_quick" and rp.get("unlock"):
            u = rp["unlock"]
            quick_key = f"oracle_quick:{rp.get('user_id')}:{u.get('day')}:{u.get('key')}"
            kept = await db.oracle_quick_cards.find_one({"_id": quick_key}, {"_id": 0, "result": 1})
            if kept:
                return {"success": True, "saved_id": None, "reopened": True,
                        **kept["result"], "question": request.question or ""}

        result = oracle_draw(
            question=request.question or "",
            spread=request.spread,
            anchor_kin=request.anchor_kin,
            deep=request.deep,
            mode=request.mode or "stateless",
        )
        if quick_key:
            try:
                # The cards only: the question text is never stored (GAP-45);
                # quick_key is built from hashes (user id, day, hashed unlock key).
                await db.oracle_quick_cards.insert_one({
                    "_id": quick_key,
                    "result": {k: v for k, v in result.items() if k != "question"},
                    "expires_at": datetime.now(timezone.utc) + timedelta(days=2),
                })
            except DuplicateKeyError:      # a parallel first open won: show its card
                kept = await db.oracle_quick_cards.find_one({"_id": quick_key}, {"_id": 0, "result": 1})
                if kept:
                    return {"success": True, "saved_id": None, "reopened": True,
                            **kept["result"], "question": request.question or ""}

        saved_id = None
        if request.save:
            user_id = None
            auth = fastapi_request.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                from auth_routes import decode_token
                user_id = (decode_token(auth[7:]) or {}).get("sub")
            if user_id:
                saved_id = await _save_reading(fastapi_request, db, user_id, request, result)

        return {"success": True, "saved_id": saved_id, **result}
    except ReadingPassError:
        raise
    except Exception as e:
        return _fail("Oracle draw", e, context="generic")


async def _save_reading(fastapi_request: Request, db, user_id: str, request, result) -> str:
    """Store one journal entry (old builds); idempotent per idempotency key."""
    idem = (fastapi_request.headers.get("idempotency-key")
            or request.client_request_id or "").strip()[:100]
    new_id = str(uuid.uuid4())
    if idem:
        # Claim the key before saving; a second request with the same key
        # within ORACLE_IDEMPOTENCY_TTL gets the first one's entry.
        try:
            await db.idempotency_keys.insert_one({
                "_id": f"oracle:{user_id}:{idem}",
                "reading_id": new_id,
                "expires_at": datetime.now(timezone.utc) + ORACLE_IDEMPOTENCY_TTL,
            })
        except DuplicateKeyError:
            prev = await db.idempotency_keys.find_one({"_id": f"oracle:{user_id}:{idem}"})
            if (prev or {}).get("reading_id"):
                return prev["reading_id"]
    doc = {
        "id": new_id,
        "user_id": user_id,
        "created_at": datetime.now(timezone.utc).timestamp(),
        "question": result["question"],
        "spread": result["spread"],
        "spread_label": result["spread_label"],
        "anchor_kin": result["anchor_kin"],
        "drawn_for_day": result["drawn_for_day"],
        "mode": result["mode"],
        # Compact card snapshot — only enough to redisplay.
        "cards": [
            {
                "position": c["position"],
                "position_meaning": c["position_meaning"],
                "kin": c["kin"],
                "headline": c["headline"],
                "maya_form": c["maya_form"],
                "colour": c["colour"],
                "tone_number": c["tone"]["number"],
                "tone_name":   c["tone"]["name"],
                "seal_name":   c["solar_seal"]["name"],
                "short_reading":  c.get("short_reading"),
                "medium_reading": c.get("medium_reading"),
            }
            for c in result["cards"]
        ],
    }
    await db.readings.insert_one(doc)
    return new_id


ORACLE_IDEMPOTENCY_TTL = timedelta(minutes=10)


def _local_day(x_timezone: Optional[str]) -> str:
    """Today in the user's own timezone (X-Timezone, IANA name); UTC if unknown."""
    try:
        zone = ZoneInfo((x_timezone or "UTC").strip()[:64])
    except Exception:
        zone = timezone.utc
    return datetime.now(zone).date().isoformat()


@api_router.get("/oracle/daily")
async def oracle_daily_route(
    fastapi_request: Request,
    user_id: str = Depends(get_current_user_id),
    anchor_kin: Optional[int] = Query(None, ge=1, le=260),
    x_timezone: Optional[str] = Header(None),
):
    """One card for today, stable for the user's LOCAL calendar day (X-Timezone),
    so it no longer flips at UTC midnight.

    Personalised by the user's natal Kin: the current app passes
    ?anchor_kin= (profiles live on the phone); older builds fall back to the
    first saved server copy."""
    try:
        db: AsyncIOMotorClient = fastapi_request.app.state.db
        anchor = anchor_kin
        if anchor is None:
            person = await db.persons.find_one(
                {"user_id": user_id}, {"_id": 0, "birth_date": 1}
            )
            if person and person.get("birth_date"):
                from mayan_calculator import kin_from_date
                try:
                    anchor = kin_from_date(person["birth_date"])
                except Exception:
                    anchor = None

        day = _local_day(x_timezone)
        from oracle_deck import _make_seed, _draw_kins, _card, oi
        from i18n import current_lang
        kin = _draw_kins(_make_seed("(daily)", anchor, day, salt=user_id or "anon"), 1)[0]
        lang = current_lang()
        meaning = oi.T[lang]["daily_meaning"] if lang != "en" else "Today's energy"
        card = _card(kin, "card", meaning, deep=True)
        # `short`: the home "daily energy" line in the current voice (one or
        # two sentences, 4 languages); the long fields stay for installed builds.
        card["short"] = oi.daily_short(lang, {"headline": card["headline"], "tone": card["tone"],
                                              "solar_seal": card["solar_seal"]})
        return {
            "success": True,
            "anchor_kin": anchor,
            "drawn_for_day": day,
            "kin": kin,
            "short": card["short"],
            "card": card,
        }
    except Exception as e:
        return _fail("Oracle daily", e, context="generic")


@api_router.get("/oracle/readings")
async def oracle_readings_route(
    fastapi_request: Request,
    limit: int = Query(30, ge=1, le=200),
    user_id: str = Depends(get_current_user_id),
):
    """Return the user's saved reading journal (server copies), newest first."""
    try:
        db: AsyncIOMotorClient = fastapi_request.app.state.db
        cursor = (
            db.readings
              .find({"user_id": user_id}, {"_id": 0})
              .sort("created_at", -1)
              .limit(limit)
        )
        readings = await cursor.to_list(length=limit)
        return {"success": True, "readings": readings}
    except Exception as e:
        return _fail("Oracle readings", e, context="generic")


@api_router.get("/oracle/readings/export")
async def oracle_readings_export(
    fastapi_request: Request,
    user_id: str = Depends(get_current_user_id),
):
    """The whole server-side journal, for the app's one-time move to the phone."""
    db: AsyncIOMotorClient = fastapi_request.app.state.db
    readings = await db.readings.find({"user_id": user_id}, {"_id": 0, "user_id": 0}) \
        .sort("created_at", -1).to_list(length=None)
    return {"success": True, "format_version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(), "readings": readings}


@api_router.delete("/oracle/readings")
async def oracle_readings_delete_all(
    fastapi_request: Request,
    user_id: str = Depends(get_current_user_id),
):
    """Delete every server-side journal entry (the app keeps them on the phone)
    and record readings_migrated_at (see maintenance.py)."""
    db: AsyncIOMotorClient = fastapi_request.app.state.db
    res = await db.readings.delete_many({"user_id": user_id})
    await db.users.update_one({"id": user_id, "readings_migrated_at": {"$exists": False}},
                              {"$set": {"readings_migrated_at": datetime.now(timezone.utc).timestamp()}})
    return {"success": True, "deleted": res.deleted_count}


@api_router.delete("/oracle/readings/{reading_id}")
async def oracle_reading_delete(
    fastapi_request: Request,
    reading_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete one reading from the journal."""
    db: AsyncIOMotorClient = fastapi_request.app.state.db
    res = await db.readings.delete_one({"id": reading_id, "user_id": user_id})
    return {"success": res.deleted_count > 0}


@api_router.post("/astrology/life-cycles", dependencies=[Depends(require_reading_pass("life_map", subjects=subjects_date))])
async def calculate_life_cycles(request: LifeCyclesRequest):
    """Saturn returns, squares & oppositions + Jupiter returns + Nodal returns
    for a given birth date. The exact passes come from Swiss Ephemeris
    searches (~200 ms of CPU), so the work runs in a worker thread and never
    blocks the event loop (B3-06).
    """
    try:
        result = await asyncio.to_thread(
            life_cycles, request.birth_date, birth_time=request.birth_time,
            timezone_offset=request.timezone_offset, time_known=request.time_known)
        return {"success": True, "cycles": result}
    except Exception as e:
        return _fail("Life cycles", e)


@api_router.post("/astrology/natal-interpretations", dependencies=[Depends(require_reading_pass("natal", subjects=subjects_natal))])
async def calculate_natal_interpretations(request: NatalInterpretationsRequest):
    """Hybrid natal interpretation: HOW + WHERE + chart headlines.

    Uses planet × sign (the "How"), planet × house (the "Where"),
    plus chart-level pattern recognition (essential dignities, stelliums,
    partile aspects, mutual receptions). Pure Python, no AI.
    """
    try:
        natal = request.natal or {}
        if not (natal.get("planets") or natal.get("ascendant")):
            return _invalid("natal must include planets/ascendant data")
        reading = await asyncio.to_thread(
            interpret_natal,
            natal,
            points=request.points,
            subject_kind=(request.subject_kind or "human"),
            time_known=(request.time_known is not False),
        )
        return {"success": True, "natal": reading}
    except Exception as e:
        return _fail("Natal interpretation", e)


@api_router.post("/astrology/sabian-symbols", dependencies=[Depends(require_reading_pass("life_map", subjects=subjects_natal))])
async def calculate_sabian_symbols(request: SabianSymbolsRequest):
    """Return Sabian symbols for each placement in a natal chart.

    Each ecliptic degree (1..360) carries its own poetic image; we look up
    Sun, Moon, Ascendant, MC and the major planets, plus a 'core triplet'
    narrative.
    """
    try:
        natal = request.natal or {}
        if not (natal.get("planets") or natal.get("ascendant")):
            return _invalid("natal must include planets/ascendant data")
        reading = _call_time_known(sabian_reading_for_natal, natal, points=request.points,
                                   time_known=_time_known(request.time_known, natal))
        return {"success": True, "sabian": reading}
    except Exception as e:
        return _fail("Sabian symbols", e)


@api_router.post("/astrology/egyptian-decans", dependencies=[Depends(require_reading_pass("egyptian", subjects=subjects_natal))])
async def calculate_egyptian_decans(request: EgyptianDecansRequest):
    """Compute the Egyptian decans for Sun, Moon, and Ascendant.

    Each decan is a 10° slice of the ecliptic (the 36 decans of the
    Hellenistic tradition, which took them over from Egyptian star
    clocks); the three together are the user's decan combination.
    """
    try:
        natal = request.natal or {}
        if not (natal.get("planets") or natal.get("ascendant")):
            return _invalid("natal must include planets/ascendant data")
        reading = _call_time_known(egyptian_decan_reading, natal,
                                   time_known=_time_known(request.time_known, natal))
        return {"success": True, "decans": reading}
    except Exception as e:
        return _fail("Egyptian decans", e)


@api_router.post("/astrology/mayan-tzolkin", dependencies=[Depends(require_reading_pass("galactic", subjects=subjects_mayan))])
async def calculate_mayan_tzolkin(request: MayanTzolkinRequest):
    """Compute the Mayan Galactic Signature (Kin / Tone / Day Sign) for a date.

    Pure Python — no swisseph needed for this one. If a companion birth date is
    provided, also returns a resonance score (used later for pet ↔ owner bond).
    """
    try:
        # Names are not passed on: nothing personal is echoed back (B3-09).
        primary = galactic_signature(request.birth_date)
        result = {"primary": primary}

        if request.companion_birth_date:
            companion = galactic_signature(request.companion_birth_date)
            result["companion"] = companion
            result["resonance"] = signature_resonance(primary, companion)

        return {"success": True, "tzolkin": result}
    except Exception as e:
        return _fail("Mayan Tzolkin", e)


@api_router.post("/astrology/transit-chart", dependencies=[Depends(require_reading_pass("transit", subjects=subjects_natal))])
async def calculate_transit(request: TransitChartRequest):
    """Compute current planetary transits against an existing natal chart.

    Pure pyswisseph math — same accuracy as professional desktop tools, no AI.
    Returns the live transit positions, the aspect list with weights, and a
    summary of how many harmonious / challenging aspects are in play.
    """
    try:
        target_dt = None
        if request.target_date:
            target_dt = datetime.fromisoformat(
                request.target_date.replace('Z', '+00:00')
            )

        chart = await asyncio.to_thread(
            _call_time_known,
            calculate_transit_chart,
            natal_chart=request.natal,
            target_date=target_dt,
            include_minor_aspects=request.include_minor_aspects,
            min_weight=request.min_weight,
            time_known=_time_known(request.time_known, request.natal),
        )

        if request.annotate:
            await asyncio.to_thread(annotate_aspects, chart["aspects"])

        return {"success": True, "transit": chart}
    except Exception as e:
        return _fail("Transit chart", e)


@api_router.post("/astrology/synastry", dependencies=[Depends(require_reading_pass("synastry", subjects=subjects_synastry))])
async def calculate_synastry_chart(request: SynastryRequest):
    """Calculate synastry between two charts (two ephemeris charts + aspect
    library: run in a worker thread, off the event loop)."""
    try:
        return await asyncio.to_thread(_synastry_sync, request)
    except Exception as e:
        return _fail("Synastry calculation", e)


def _synastry_sync(request: SynastryRequest) -> dict:
    # Calculate first chart
    date1 = datetime.fromisoformat(request.person1_birth_date)
    chart1 = calculate_natal_chart(
        birth_date=date1,
        birth_time=request.person1_birth_time,
        latitude=request.person1_latitude,
        longitude=request.person1_longitude,
        timezone_offset=request.person1_timezone_offset
    )
    
    # Calculate second chart
    date2 = datetime.fromisoformat(request.person2_birth_date)
    chart2 = calculate_natal_chart(
        birth_date=date2,
        birth_time=request.person2_birth_time,
        latitude=request.person2_latitude,
        longitude=request.person2_longitude,
        timezone_offset=request.person2_timezone_offset
    )
    
    # Calculate synastry
    synastry = calculate_synastry(chart1, chart2, request.relationship_type)

    # Enrich each synastry aspect with both persons' placement context
    # (sign + house + dignity + voice) so the front-end can show real
    # interpretations on each side of the aspect.
    try:
        from placement_context import enrich_synastry_aspect_with_contexts
        for a in (synastry.get("synastry_aspects") or []):
            enrich_synastry_aspect_with_contexts(
                a,
                chart1.get("planets") or {},
                chart2.get("planets") or {},
            )
    except Exception as e:
        logger.warning("Could not enrich synastry aspects: %s", type(e).__name__)

    # Layer the bespoke aspect-interpretation library on top so each
    # cross-chart aspect carries the same Sun-Saturn / Venus-Pluto etc.
    # explainer the natal page uses. We write to `aspect_interpretation`
    # so the existing relationship-specific `interpretation` field
    # (pet/love coloured) is preserved alongside it.
    try:
        from aspect_interpretations import annotate_aspect_list
        annotate_aspect_list(
            synastry.get("synastry_aspects") or [],
            field="aspect_interpretation",
        )
    except Exception as e:
        logger.warning("Could not annotate synastry aspect interpretations: %s", type(e).__name__)

    return {
        "success": True,
        "chart1": chart1,
        "chart2": chart2,
        "synastry": synastry
    }


# Include pet synastry routes into api_router (new generic routes + backwards-compatible cat routes)
api_router.include_router(pet_synastry_router)
# The old /astrology/cat/* routes were removed: no app build calls them since
# the cat-only pages were dropped (the generic /astrology/pet/* routes replace them).

# Include auth, persons, and subscription routes
api_router.include_router(auth_router)
api_router.include_router(persons_router)
api_router.include_router(subscription_router)
api_router.include_router(credits_router)
api_router.include_router(events_router)

# Daily pet card (built in parallel in pet_daily_routes.py): optional until it lands.
try:
    from pet_daily_routes import pet_daily_router
except ImportError as _e:
    if getattr(_e, "name", None) != "pet_daily_routes":
        raise
else:
    api_router.include_router(pet_daily_router)

# Include the router in the main app
app.include_router(api_router)
app.add_exception_handler(ReadingPassError, reading_pass_error_handler)
app.add_exception_handler(RateLimited, rate_limited_handler)

_HTTP_CODES = {401: "unauthorized", 403: "forbidden", 404: "not_found",
               405: "method_not_allowed", 413: "too_large"}
_HTTP_TEXTS = {401: "Please sign in again.",
               404: "We couldn't find that. Please go back and try again."}


async def http_error_handler(request: Request, exc: StarletteHTTPException):
    """Starlette's answer (same status, `detail`, headers) plus the
    {success, code, error} shape the app shows, localized — e.g. a 401 from
    an expired session."""
    content = {"detail": exc.detail, "success": False,
               "code": _HTTP_CODES.get(exc.status_code, "http_error"),
               "error": msg(_HTTP_TEXTS.get(exc.status_code, "Something went wrong. Please try again."))}
    return JSONResponse(status_code=exc.status_code, content=content,
                        headers=getattr(exc, "headers", None))


app.add_exception_handler(StarletteHTTPException, http_error_handler)


async def validation_error_handler(request: Request, exc: RequestValidationError):
    """FastAPI's standard 422 (same `detail`), plus the {success, error} pair
    every screen of the app already shows, localized."""
    response = await request_validation_exception_handler(request, exc)
    import json as _json
    content = _json.loads(response.body)
    # Keep where and what (loc / msg / type) but never echo the request back:
    # `input` and `ctx` can carry passwords, birth data or emails (B3-03).
    content["detail"] = [
        {k: d[k] for k in ("type", "loc", "msg") if k in d}
        for d in (content.get("detail") or []) if isinstance(d, dict)
    ] if isinstance(content.get("detail"), list) else content.get("detail")
    path = request.url.path
    birth = path.startswith(("/api/astrology/natal-chart", "/api/astrology/synastry",
                             "/api/astrology/life-cycles", "/api/persons"))
    content.update({"success": False, "code": "invalid_input",
                    "error": msg("Some of the birth details aren't valid. Please check the date, time and place."
                                 if birth else
                                 "Some of the details you entered aren't valid. Please check them and try again.")})
    return JSONResponse(status_code=response.status_code, content=content)


app.add_exception_handler(RequestValidationError, validation_error_handler)
# Charts and readings are 10–60 KB of JSON: gzip cuts egress and mobile
# transfer time by ~75 %. Small answers (< 1 KB) aren't worth the CPU.
app.add_middleware(GZipMiddleware, minimum_size=1000)
# Innermost: unhandled errors become a JSON 500 that still gets CORS and
# security headers (see security.UnhandledErrorMiddleware).
app.add_middleware(UnhandledErrorMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

# Auth uses bearer tokens in the Authorization header, never cookies, so CORS
# doesn't need credentials. (With credentials on, a '*' origin list makes
# Starlette reflect any origin back.)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=False,
    allow_origins=[o.strip() for o in os.environ.get('CORS_ORIGINS', '*').split(',') if o.strip()],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Timezone", "X-Reading-Pass", "Accept-Language",
                   "Idempotency-Key", "X-App-Version"],
)
# Response language from Accept-Language (see i18n.current_lang).
app.add_middleware(LanguageMiddleware)
# Outermost: reject oversized bodies before anything reads them.
app.add_middleware(BodySizeLimitMiddleware)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def create_indexes():
    """Create MongoDB indexes (idempotent; runs at every startup).

    Sent concurrently: each create_index is one round trip to Atlas, and done
    one after another they added about a second to every cold start."""
    try:
        await asyncio.gather(
            # Users: unique email index
            db.users.create_index("email", unique=True),
            db.users.create_index("id", unique=True),
            # Referral codes are unique per user; sparse so old records without one don't fail.
            db.users.create_index("referral_code", unique=True, sparse=True),
            db.users.create_index("invited_by_user_id", sparse=True),
            # Persons: compound index for user lookups
            db.persons.create_index([("user_id", 1), ("updated_at", -1)]),
            db.persons.create_index("id", unique=True),
            # Subscriptions: user_id index for fast lookups
            db.subscriptions.create_index("user_id", unique=True),
            db.subscriptions.create_index("stripe_subscription_id", sparse=True),
            db.subscriptions.create_index("stripe_customer_id", sparse=True),
            db.subscriptions.create_index("rc_app_user_id", sparse=True),
            # RevenueCat webhook events: idempotency by event id (_id), kept 90 days.
            db.rc_webhook_events.create_index("expires_at", expireAfterSeconds=0),
            db.rc_webhook_events.create_index("user_id", sparse=True),
            # Oracle reading journal
            db.readings.create_index([("user_id", 1), ("created_at", -1)]),
            db.readings.create_index("id", unique=True),
            # Daily credits — one row per (user, local day). TTL index makes
            # Mongo delete each row automatically once expires_at passes.
            db.daily_usage.create_index([("user_id", 1), ("day", 1)], unique=True),
            db.daily_usage.create_index("expires_at", expireAfterSeconds=0),
            # Oracle double-tap protection: keys disappear after a few minutes.
            db.idempotency_keys.create_index("expires_at", expireAfterSeconds=0),
            # Free quick Oracle card remembered per unlock (N3), 2 days.
            db.oracle_quick_cards.create_index("expires_at", expireAfterSeconds=0),
            ensure_reading_pass_indexes(db),
            ensure_security_indexes(db),
            ensure_analytics_indexes(db),
            maintenance.ensure_indexes(db),
        )
        logger.info("MongoDB indexes created successfully")
    except Exception as e:
        # create_index is idempotent, so an error here is real (DB unreachable,
        # conflicting index options). The rate-limit / reading-pass TTL and
        # uniqueness indexes are security controls: don't serve without them.
        if IS_PRODUCTION:
            raise
        logger.warning("Index creation warning: %s", type(e).__name__)