"""
Data-minimisation and retention jobs (GDPR art. 5(1)(c) and (e)).

Run once at startup and then every MAINTENANCE_INTERVAL_SECONDS (default 6 h)
by a background task (server.lifespan). Every job is idempotent and cheap:
indexed filters, one round trip each, nothing loaded into memory. Several
machines running them at the same time is harmless.

1. minimise_accounts — the account is email + password hash + first name +
   plan. Last names and phone numbers collected by older builds are removed
   ($unset) from every user, and from pending sign-ups.
2. purge_unverified_accounts — sign-ups never verified within 7 days are
   deleted, so a stranger who typed someone's address can't block it and we
   don't keep unconfirmed addresses (N10).
3. purge_migrated_copies — device-only storage: when the new app has moved a
   user's people/pets (or Oracle journal) to the phone it calls
   DELETE /api/persons (or DELETE /api/oracle/readings), which deletes the
   server copies and records persons_migrated_at / readings_migrated_at.
   30 days later any copy that an older build installed on another device
   re-created is deleted too, and from then on at every run. The 30-day
   window gives old builds time to update before their data disappears.
4. hash_legacy_reading_keys — GAP-45: rows written by server versions before
   the keyed hashing (daily_usage.keys, reading_passes.subject_key, the
   question echoed in oracle_quick_cards) are rewritten to the hashed form,
   so no clear-text reading key survives the deploy. Bindings and passes of
   the converted keys are renamed with them, so a reading paid for before
   the deploy still re-opens for free. Only rows from the last ~2 days can
   exist (TTL), so after the first run this finds nothing.
"""

import asyncio
import logging
import os
import time

logger = logging.getLogger(__name__)

UNVERIFIED_TTL_SECONDS = 7 * 24 * 3600
MIGRATED_COPY_GRACE_SECONDS = 30 * 24 * 3600
MAINTENANCE_INTERVAL_SECONDS = int(os.environ.get("MAINTENANCE_INTERVAL_SECONDS", str(6 * 3600)))

_DROPPED_USER_FIELDS = ("last_name", "phone", "phone_country_code")


async def minimise_accounts(db) -> int:
    res = await db.users.update_many(
        {"$or": [{f: {"$exists": True}} for f in _DROPPED_USER_FIELDS]},
        {"$unset": {f: "" for f in _DROPPED_USER_FIELDS}},
    )
    await db.users.update_many(
        {"pending_registrations.last_name": {"$exists": True}},
        {"$unset": {"pending_registrations.$[].last_name": ""}},
    )
    return res.modified_count


async def purge_unverified_accounts(db, now: float = None) -> int:
    cutoff = (now or time.time()) - UNVERIFIED_TTL_SECONDS
    filt = {"is_verified": {"$ne": True}, "created_at": {"$lt": cutoff}}
    ids = [u["id"] async for u in db.users.find(filt, {"_id": 0, "id": 1}).limit(1000)]
    if not ids:
        return 0
    for coll in ("persons", "readings", "subscriptions", "daily_usage", "reading_passes"):
        await db[coll].delete_many({"user_id": {"$in": ids}})
    res = await db.users.delete_many({"id": {"$in": ids}, **filt})
    return res.deleted_count


async def _purge_copies(db, collection: str, marker: str, now: float) -> int:
    cutoff = now - MIGRATED_COPY_GRACE_SECONDS
    ids = [u["id"] async for u in db.users.find({marker: {"$lt": cutoff}}, {"_id": 0, "id": 1})]
    deleted = 0
    for i in range(0, len(ids), 500):
        res = await db[collection].delete_many({"user_id": {"$in": ids[i:i + 500]}})
        deleted += res.deleted_count
    return deleted


async def purge_migrated_copies(db, now: float = None) -> dict:
    now = now or time.time()
    return {
        "persons": await _purge_copies(db, "persons", "persons_migrated_at", now),
        "readings": await _purge_copies(db, "readings", "readings_migrated_at", now),
    }


_HASHED_KEY_RE = r"^[^:]*:h1\."


async def hash_legacy_reading_keys(db) -> int:
    from reading_pass import (HASHED_PREFIX, is_hashed_credit_key,
                              subject_key_hash, unlock_key_id)
    changed = 0
    filt = {"keys": {"$elemMatch": {"$not": {"$regex": _HASHED_KEY_RE}}}}
    async for row in db.daily_usage.find(filt, {"_id": 1, "user_id": 1, "day": 1,
                                                "keys": 1, "bindings": 1}):
        keys, renamed = [], {}
        for k in row.get("keys") or []:
            if is_hashed_credit_key(k):
                keys.append(k)
                continue
            feature, _, raw = str(k).partition(":")
            new = f"{feature}:{subject_key_hash(raw)}"
            keys.append(new)
            renamed[unlock_key_id(k)] = unlock_key_id(new)
        bindings = row.get("bindings") or {}
        new_bindings = {renamed.get(b, b): v for b, v in bindings.items()}
        # Only if the row is unchanged since we read it (a reading consumed
        # meanwhile is not lost; the next run converts that row).
        res = await db.daily_usage.update_one(
            {"_id": row["_id"], "keys": row.get("keys"), "bindings": row.get("bindings")},
            {"$set": {"keys": list(dict.fromkeys(keys)), "bindings": new_bindings}})
        if not res.modified_count:
            continue
        for old, new in renamed.items():
            await db.reading_passes.update_many(
                {"user_id": row.get("user_id"), "unlock.day": row.get("day"), "unlock.key": old},
                {"$set": {"unlock.key": new}})
        changed += 1
    async for p in db.reading_passes.find(
            {"subject_key": {"$exists": True, "$not": {"$regex": "^" + HASHED_PREFIX.replace(".", "\\.")}}},
            {"_id": 1, "subject_key": 1}):
        await db.reading_passes.update_one(
            {"_id": p["_id"]}, {"$set": {"subject_key": subject_key_hash(p.get("subject_key"))}})
        changed += 1
    res = await db.oracle_quick_cards.update_many(
        {"result.question": {"$exists": True}}, {"$unset": {"result.question": ""}})
    return changed + res.modified_count


async def run_once(db) -> dict:
    out = {
        "reading_keys_hashed": await hash_legacy_reading_keys(db),
        "minimised": await minimise_accounts(db),
        "unverified_purged": await purge_unverified_accounts(db),
        **await purge_migrated_copies(db),
    }
    if any(out.values()):
        logger.info("Maintenance: %s", out)        # counts only, never data
    return out


async def run_forever(db) -> None:
    while True:
        try:
            await run_once(db)
        except asyncio.CancelledError:
            raise
        except Exception as e:                      # DB hiccup: try next round
            logger.warning("Maintenance run failed: %s", type(e).__name__)
        await asyncio.sleep(MAINTENANCE_INTERVAL_SECONDS)


async def ensure_indexes(db) -> None:
    await asyncio.gather(
        db.users.create_index("persons_migrated_at", sparse=True),
        db.users.create_index("readings_migrated_at", sparse=True),
        db.users.create_index([("is_verified", 1), ("created_at", 1)]),
    )
