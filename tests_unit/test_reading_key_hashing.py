"""GAP-45: reading keys, pass subjects and Oracle questions are stored only as
keyed hashes. No server needed; the Mongo tests use a throwaway database on
MONGO_URL and skip without one."""

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "pastrology_unit_import")

import reading_pass as rp


RAW = "Ana|1990-06-15|14:30|41.01|28.97|Europe/Istanbul"


def test_credit_key_is_keyed_hash_and_stable():
    k = rp.credit_key("natal", RAW)
    assert k == rp.credit_key("natal", "  " + RAW + " ")        # strip, like before
    assert k.startswith("natal:h1.") and len(k) == len("natal:h1.") + 32
    assert "Ana" not in k and "1990" not in k
    assert rp.credit_key("natal", RAW) != rp.credit_key("transit", RAW)
    assert rp.credit_key("natal", RAW) != rp.credit_key("natal", RAW + "x")
    assert rp.is_hashed_credit_key(k) and not rp.is_hashed_credit_key("natal:" + RAW)


def test_hash_is_keyed_not_plain_sha256():
    import hashlib
    h = rp.subject_key_hash(RAW)[len(rp.HASHED_PREFIX):]
    assert h not in hashlib.sha256(RAW.encode()).hexdigest()
    # Subject hashes of birth data are keyed too (not brute-forceable offline).
    parts = ("1990-06-15", "14:30", 41.01, 28.97, 3.0)
    import json
    plain = hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:32]
    assert rp.subject_hash(*parts) != plain


def test_new_client_key_is_hashed_again():
    """Current builds send 'k1.<sha256>'; the server still stores only its own HMAC."""
    client = "k1." + "a" * 64
    assert client not in rp.credit_key("natal", client)


# ─── Mongo: issue_pass and the legacy migration ──────────────────────

@pytest.fixture
def db():
    try:
        from pymongo import MongoClient
        MongoClient(os.environ.get("MONGO_URL"), serverSelectionTimeoutMS=1500).admin.command("ping")
    except Exception:
        pytest.skip("no MongoDB")
    name = f"pastrology_unit_{uuid.uuid4().hex[:8]}"
    yield name
    from pymongo import MongoClient
    MongoClient(os.environ.get("MONGO_URL")).drop_database(name)


def _mdb(name):
    from motor.motor_asyncio import AsyncIOMotorClient
    return AsyncIOMotorClient(os.environ.get("MONGO_URL"))[name]


def test_issue_pass_stores_only_hash(db):
    async def go():
        d = _mdb(db)
        tok = await rp.issue_pass(d, "u1", "natal", RAW)
        return await d.reading_passes.find_one({"token": tok})
    doc = asyncio.run(go())
    assert doc["subject_key"] == rp.subject_key_hash(RAW)
    assert "Ana" not in str(doc) and "1990-06-15" not in str(doc)


def test_migration_hashes_legacy_rows_and_keeps_bindings(db):
    import maintenance
    legacy = "natal:" + RAW
    new = rp.credit_key("natal", RAW)
    oracle = "oracle_spread:three_card:will i move to prague?"

    async def go():
        d = _mdb(db)
        exp = datetime.now(timezone.utc) + timedelta(days=1)
        await d.daily_usage.insert_one({
            "user_id": "u1", "day": "2026-12-30", "used": 2,
            "keys": [legacy, oracle, new],
            "bindings": {rp.unlock_key_id(legacy): {"birth": "b1"}, "other": {"x": "y"}},
            "expires_at": exp})
        await d.reading_passes.insert_many([
            {"token": "t1", "user_id": "u1", "feature": "natal", "subject_key": RAW,
             "unlock": {"day": "2026-12-30", "key": rp.unlock_key_id(legacy)}, "expires_at": exp},
            {"token": "t2", "user_id": "u1", "feature": "natal",
             "subject_key": rp.subject_key_hash("x"), "expires_at": exp},
        ])
        await d.oracle_quick_cards.insert_one(
            {"_id": "q1", "result": {"question": "secret q", "cards": [1]}, "expires_at": exp})
        n1 = await maintenance.hash_legacy_reading_keys(d)
        n2 = await maintenance.hash_legacy_reading_keys(d)
        row = await d.daily_usage.find_one({"user_id": "u1"})
        t1 = await d.reading_passes.find_one({"token": "t1"})
        t2 = await d.reading_passes.find_one({"token": "t2"})
        q = await d.oracle_quick_cards.find_one({"_id": "q1"})
        return n1, n2, row, t1, t2, q
    n1, n2, row, t1, t2, q = asyncio.run(go())
    assert n1 == 3 and n2 == 0                       # idempotent
    assert row["keys"] == [new, rp.credit_key("oracle_spread", "three_card:will i move to prague?")]
    assert row["bindings"] == {rp.unlock_key_id(new): {"birth": "b1"}, "other": {"x": "y"}}
    assert t1["subject_key"] == rp.subject_key_hash(RAW)
    assert t1["unlock"]["key"] == rp.unlock_key_id(new)
    assert t2["subject_key"] == rp.subject_key_hash("x")      # already hashed: untouched
    assert q["result"] == {"cards": [1]}
    blob = str(row) + str(t1) + str(q)
    for raw in ("Ana", "1990-06-15", "prague", "secret q"):
        assert raw not in blob
