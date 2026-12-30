"""Unit tests for the platform/privacy modules (no server needed; the Mongo
tests use a throwaway database on MONGO_URL and skip without one)."""

import asyncio
import logging
import os
import time
import uuid

import pytest

# server.py reads these at import (no connection is made until a request).
os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "pastrology_unit_import")

import log_privacy
from api_messages import MESSAGES, error_text, msg


# ─── log_privacy ─────────────────────────────────────────────────────

@pytest.mark.parametrize("raw,gone", [
    ("Invalid isoformat string: '1990-13-45'", "1990-13-45"),
    ("birth 1990-06-15T14:30:00+03:00 here", "14:30"),
    ("at 14:30 sharp", "14:30"),
    ("lat 41.0123 lon -28.97", "41.0123"),
    ("lat 41.0123 lon -28.97", "-28.97"),
    ("mail ana@example.com failed", "ana@example.com"),
    ("from 203.0.113.7:5123", "203.0.113.7"),
    ("date 15/06/1990", "15/06/1990"),
])
def test_redact_removes_personal_data(raw, gone):
    assert gone not in log_privacy.redact(raw)


def test_redact_keeps_ids_and_counts():
    line = "Maintenance: {'persons': 3} user 3f2a9c1e-77aa-4b1e-9d1c-0a1b2c3d4e5f status 200"
    assert log_privacy.redact(line) == line


def test_formatter_keeps_timestamp_and_scrubs_message():
    f = log_privacy.RedactingFormatter(logging.Formatter("%(asctime)s %(message)s"))
    rec = logging.LogRecord("x", logging.WARNING, __file__, 1, "bad date %s", ("1990-06-15",), None)
    out = f.format(rec)
    assert "1990-06-15" not in out and "<date>" in out
    assert out[:4].isdigit()                          # timestamp untouched


def test_formatter_scrubs_tracebacks():
    f = log_privacy.RedactingFormatter()
    try:
        raise ValueError("lat 41.0123 on 1990-06-15")
    except ValueError:
        import sys
        rec = logging.LogRecord("x", logging.ERROR, __file__, 1, "failed", (), sys.exc_info())
    out = f.format(rec)
    assert "Traceback" in out and "41.0123" not in out and "1990-06-15" not in out


# ─── api_messages: new strings in every language ─────────────────────

NEW = [
    "First name required", "First name", "Please sign in again.",
    "Your email is verified. For your security, please set a new password with “Forgot password”.",
    "If you subscribed through the App Store, cancel the subscription in Settings → your name → "
    "Subscriptions. Deleting your account does not cancel it.",
    "Your saved profiles were removed from our server. They stay on this phone.",
    "We couldn't find that. Please go back and try again.",
    "Some of the birth details aren't valid. Please check the date, time and place.",
    "_invalid_input_generic", "_invalid_input_place",
]


@pytest.mark.parametrize("lang", ["tr", "ru", "zh", "cs", "hi"])
def test_new_messages_are_translated(lang):
    for key in NEW:
        assert key in MESSAGES[lang], (lang, key)
    import re
    assert not re.search(r"\b(Вы|Вас|Ваш\w*)\b", " ".join(MESSAGES["ru"][k] for k in NEW))   # ты-form
    assert "您" not in " ".join(MESSAGES["zh"][k] for k in NEW)           # 你-form
    assert not re.search(r"\b(Vy|Vás|Vám|Váš|Vaše)\b", " ".join(MESSAGES["cs"][k] for k in NEW))  # ty-form
    assert "तुम" not in " ".join(MESSAGES["hi"][k] for k in NEW)          # आप-form


def test_error_text_wording_per_context():
    e = ValueError("Invalid isoformat string: '1990-13-45'")
    assert "birth details" in error_text(e, "en")
    assert "birth" not in error_text(e, "en", context="generic")
    assert "place" in error_text(e, "en", context="place")
    for lang in ("tr", "ru", "zh", "cs", "hi"):
        assert error_text(e, lang, context="generic") == MESSAGES[lang]["_invalid_input_generic"]
    assert "1990" not in error_text(e, "tr")


def test_msg_falls_back_to_english():
    assert msg("First name", lang="en") == "First name"
    assert msg("First name", lang="tr") == "Ad"


# ─── analytics validation ────────────────────────────────────────────

def test_event_model():
    from analytics import EventIn
    from pydantic import ValidationError
    ok = EventIn(event="pet_added", install_id=str(uuid.uuid4()), app_version="1.0 (3)", lang="zh-Hans")
    assert ok.lang == "zh" and "-" not in ok.install_id
    assert EventIn(event="pet_added", install_id=str(uuid.uuid4()), lang="de").lang == "other"
    for bad in ({"event": "login"}, {"install_id": "123"}, {"app_version": "1.0; DROP"}):
        with pytest.raises(ValidationError):
            EventIn(**{"event": "pet_added", "install_id": str(uuid.uuid4()), **bad})


def test_admin_token_compare(monkeypatch):
    from analytics import _admin_ok
    monkeypatch.setenv("ADMIN_TOKEN", "short")
    assert _admin_ok("short") is False                       # too short = disabled
    monkeypatch.setenv("ADMIN_TOKEN", "a-long-enough-admin-token")
    assert _admin_ok("a-long-enough-admin-token") and not _admin_ok("a-long-enough-admin-tokeN")
    assert not _admin_ok(None)


# ─── time_known pass-through helper ──────────────────────────────────

def test_call_time_known_only_when_supported():
    import server

    def old(natal):
        return ("old", natal)

    def new(natal, time_known=True):
        return ("new", natal, time_known)

    def kw(natal, **kwargs):
        return ("kw", kwargs)

    assert server._call_time_known(old, 1, time_known=False) == ("old", 1)
    assert server._call_time_known(new, 1, time_known=False) == ("new", 1, False)
    assert server._call_time_known(kw, 1, time_known=False) == ("kw", {"time_known": False})


def test_natal_request_validation():
    import server
    from pydantic import ValidationError
    base = {"birth_date": "1990-06-15", "latitude": 41.0, "longitude": 29.0, "timezone_offset": 3}
    assert server.NatalChartRequest(**base).birth_time is None
    assert server.NatalChartRequest(**base, birth_time="").birth_time is None
    assert server.NatalChartRequest(**base, birth_time="7:05").birth_time == "7:05"
    for bad in ({"latitude": 90.1}, {"longitude": 180.5}, {"timezone_offset": 14.5},
                {"birth_date": "1799-12-31"}, {"birth_date": "2201-01-01"},
                {"birth_date": "2023-02-30"}, {"birth_time": "24:00"}):
        with pytest.raises(ValidationError):
            server.NatalChartRequest(**{**base, **bad})


def test_local_day():
    import server
    from datetime import datetime
    from zoneinfo import ZoneInfo
    assert server._local_day("Pacific/Kiritimati") == datetime.now(ZoneInfo("Pacific/Kiritimati")).date().isoformat()
    assert server._local_day("Not/AZone") == server._local_day(None)


# ─── maintenance jobs (throwaway Mongo database) ─────────────────────

@pytest.fixture
def tmp_db():
    try:
        from pymongo import MongoClient
        MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"),
                    serverSelectionTimeoutMS=1500).admin.command("ping")
    except Exception:
        pytest.skip("no MongoDB")
    from motor.motor_asyncio import AsyncIOMotorClient
    name = f"pastrology_unit_{uuid.uuid4().hex[:8]}"
    client = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    yield client[name]
    asyncio.run(_drop(name))


async def _drop(name):
    from motor.motor_asyncio import AsyncIOMotorClient
    c = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    await c.drop_database(name)
    c.close()


def _run(coro_fn):
    return asyncio.run(coro_fn())


def test_minimise_accounts_is_idempotent(tmp_db):
    import maintenance

    async def go():
        from motor.motor_asyncio import AsyncIOMotorClient
        db = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))[tmp_db.name]
        await db.users.insert_many([
            {"id": "a", "email": "a@x.io", "first_name": "A", "last_name": "L", "phone": "1",
             "phone_country_code": "+9"},
            {"id": "b", "email": "b@x.io", "first_name": "B",
             "pending_registrations": [{"code_hash": "h", "last_name": "L", "first_name": "B"}]},
            {"id": "c", "email": "c@x.io", "first_name": "C"},
        ])
        first = await maintenance.minimise_accounts(db)
        second = await maintenance.minimise_accounts(db)
        a = await db.users.find_one({"id": "a"})
        b = await db.users.find_one({"id": "b"})
        return first, second, a, b
    first, second, a, b = _run(go)
    assert first == 1 and second == 0
    assert "last_name" not in a and "phone" not in a and a["first_name"] == "A"
    assert "last_name" not in b["pending_registrations"][0]


def test_purge_unverified_after_7_days(tmp_db):
    import maintenance

    async def go():
        from motor.motor_asyncio import AsyncIOMotorClient
        db = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))[tmp_db.name]
        now = time.time()
        await db.users.insert_many([
            {"id": "old", "is_verified": False, "created_at": now - 8 * 86400},
            {"id": "new", "is_verified": False, "created_at": now - 6 * 86400},
            {"id": "ok", "is_verified": True, "created_at": now - 100 * 86400},
        ])
        await db.subscriptions.insert_one({"user_id": "old"})
        n = await maintenance.purge_unverified_accounts(db, now)
        left = sorted([u["id"] async for u in db.users.find()])
        subs = await db.subscriptions.count_documents({})
        return n, left, subs
    n, left, subs = _run(go)
    assert n == 1 and left == ["new", "ok"] and subs == 0


def test_purge_migrated_copies_after_30_days(tmp_db):
    import maintenance

    async def go():
        from motor.motor_asyncio import AsyncIOMotorClient
        db = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))[tmp_db.name]
        now = time.time()
        await db.users.insert_many([
            {"id": "m31", "persons_migrated_at": now - 31 * 86400, "readings_migrated_at": now - 31 * 86400},
            {"id": "m5", "persons_migrated_at": now - 5 * 86400},
            {"id": "never"},
        ])
        for uid in ("m31", "m5", "never"):
            await db.persons.insert_one({"user_id": uid, "name": "x"})
            await db.readings.insert_one({"user_id": uid})
        out = await maintenance.purge_migrated_copies(db, now)
        persons = sorted([p["user_id"] async for p in db.persons.find()])
        readings = sorted([p["user_id"] async for p in db.readings.find()])
        return out, persons, readings
    out, persons, readings = _run(go)
    assert out == {"persons": 1, "readings": 1}
    assert persons == ["m5", "never"] and readings == ["m5", "never"]
