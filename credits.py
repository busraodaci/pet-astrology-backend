"""
Daily reading credits.

Every reading the user generates costs one credit. The counter lives on the
SERVER, tied to the user's account, so closing and reopening the app (or
reinstalling it) never resets it.

Storage — `daily_usage` collection, one document per (user, local day):

    {
      user_id:          str
      day:              'YYYY-MM-DD'     # in the user's own timezone
      used:             int              # credits spent today
      ad_bonus_claimed: bool             # Free tier: watched the rewarded ad
      free_oracle_used: bool             # the 1 free Oracle card per day
      keys:             [str]            # readings already paid for today, as
                                         # '<feature>:h1.<keyed hash>' (never the
                                         # client's key itself, GAP-45)
      expires_at:       datetime (UTC)   # TTL — Mongo deletes the doc after this
    }

The TTL index on `expires_at` makes these rows temporary: MongoDB removes
each one automatically a day after the user's local midnight. Nothing else
needs to clean them up.

Rules
  • A credit is spent only for a NEW reading. Re-opening the same reading for
    the same character on the same day is free (idempotent `subject_key`).
  • 'oracle_quick' first uses the free daily Oracle slot; only a second quick
    card in the same day costs a credit.
  • Today's Energy never calls this module.
  • Reset happens at midnight in the user's timezone. The timezone is taken
    from the device the FIRST time we see the user and then frozen on the
    account, so changing the phone's clock or timezone can't reset credits.

Endpoints (mounted under /api/credits):
  GET  /today       → current balance
  POST /consume     → spend a credit (or reuse a reading already paid for);
                      when allowed, returns a `reading_pass` for the compute
                      endpoints (see reading_pass.py)
  POST /ad-reward   → Free tier: +1 credit after a rewarded ad

Production hardening TODO: /ad-reward currently trusts the client. On mobile,
switch it to AdMob server-side verification (SSV) so the bonus is only granted
when Google confirms the ad was watched. Abuse is capped at +1 credit/day.
"""

import time
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument

from auth_routes import get_current_user_id

from api_messages import msg
from reading_pass import credit_key, issue_pass, unlock_key_id
from subscription_routes import get_user_subscription, SUBSCRIPTION_PLANS

credits_router = APIRouter(prefix="/credits", tags=["credits"])

# Features that spend a credit. Anything not in this set is rejected so a
# typo in the frontend can't silently create a free feature.
CREDIT_FEATURES = {
    'natal',
    'transit',
    'synastry',
    'pet_synastry',
    'galactic',
    'egyptian',
    'life_map',
    'oracle_quick',      # 1/day free via free_oracle slot, then costs a credit
    'oracle_spread',     # 3-card / 5-card
}

DEFAULT_TZ = 'UTC'

# A reading opened shortly before local midnight and re-opened shortly after
# it (pass renewal, the app coming back from the background) is the same
# reading: it stays free for this long after midnight (N9). Oracle pulls are
# daily by nature and are not carried over.
RENEWAL_GRACE = timedelta(hours=3)
_NO_RENEWAL = {'oracle_quick', 'oracle_spread'}


# ─── Models ──────────────────────────────────────────────────────────

class ConsumeRequest(BaseModel):
    feature: str = Field(..., min_length=1, max_length=40)
    # Identifies WHICH reading (e.g. person id, or "personA:personB").
    # Same feature + same subject_key on the same day = no extra charge.
    subject_key: str = Field('', max_length=200)


# ─── Helpers ─────────────────────────────────────────────────────────

def _safe_zone(name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(name or DEFAULT_TZ)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(DEFAULT_TZ)


async def _user_timezone(db: AsyncIOMotorDatabase, user_id: str,
                         device_tz: Optional[str]) -> ZoneInfo:
    """Return the user's frozen credit timezone.

    First call: adopt the device's timezone (X-Timezone header) and store it.
    Later calls: always use the stored value, ignoring the device, so the
    user can't reset their credits by switching timezone.
    """
    user = await db.users.find_one({'id': user_id}, {'_id': 0, 'credit_timezone': 1})
    stored = (user or {}).get('credit_timezone')
    if stored:
        return _safe_zone(stored)

    zone = _safe_zone(device_tz)
    await db.users.update_one(
        {'id': user_id, 'credit_timezone': {'$exists': False}},
        {'$set': {'credit_timezone': zone.key}},
    )
    return zone


def _day_window(zone: ZoneInfo):
    """(day string, next local midnight as UTC datetime)."""
    now_local = datetime.now(zone)
    day = now_local.strftime('%Y-%m-%d')
    next_midnight_local = (now_local + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return day, next_midnight_local.astimezone(dt_timezone.utc)


async def _plan_limits(db: AsyncIOMotorDatabase, user_id: str):
    sub = await get_user_subscription(db, user_id)
    plan = SUBSCRIPTION_PLANS.get(sub.get('plan_id'), SUBSCRIPTION_PLANS['free'])
    return plan, plan['limits']


async def _get_or_create_day(db: AsyncIOMotorDatabase, user_id: str, zone: ZoneInfo):
    day, resets_at = _day_window(zone)
    doc = await db.daily_usage.find_one({'user_id': user_id, 'day': day}, {'_id': 0})
    if doc:
        return doc, resets_at

    doc = {
        'user_id': user_id,
        'day': day,
        'used': 0,
        'ad_bonus_claimed': False,
        'free_oracle_used': False,
        'keys': [],
        # Keep the row one extra day past reset, then Mongo's TTL drops it.
        'expires_at': resets_at + timedelta(days=1),
        'created_at': time.time(),
    }
    # upsert guards against two parallel requests both inserting
    await db.daily_usage.update_one(
        {'user_id': user_id, 'day': day},
        {'$setOnInsert': doc},
        upsert=True,
    )
    doc = await db.daily_usage.find_one({'user_id': user_id, 'day': day}, {'_id': 0})
    return doc, resets_at


def _balance(doc: dict, plan: dict, limits: dict, resets_at: datetime) -> dict:
    daily = limits.get('daily_credits', 0)
    unlimited = daily == -1
    bonus_allowed = limits.get('ad_bonus_credits', 0)
    bonus_granted = bonus_allowed if doc.get('ad_bonus_claimed') else 0
    total = None if unlimited else daily + bonus_granted
    used = doc.get('used', 0)
    remaining = None if unlimited else max(0, total - used)
    return {
        'plan_id': plan['id'],
        'plan_name': plan['name'],
        'unlimited': unlimited,
        'daily_credits': daily,
        'total_today': total,
        'used': used,
        'remaining': remaining,
        'ad_bonus_available': (bonus_allowed > 0 and not doc.get('ad_bonus_claimed')),
        'ad_bonus_claimed': bool(doc.get('ad_bonus_claimed')),
        'free_oracle_available': bool(limits.get('free_daily_oracle')) and not doc.get('free_oracle_used'),
        'resets_at': resets_at.isoformat(),
        'day': doc.get('day'),
    }


# ─── Routes ──────────────────────────────────────────────────────────

@credits_router.get("/today")
async def credits_today(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    x_timezone: Optional[str] = Header(None),
):
    db: AsyncIOMotorDatabase = request.app.state.db
    zone = await _user_timezone(db, user_id, x_timezone)
    plan, limits = await _plan_limits(db, user_id)
    doc, resets_at = await _get_or_create_day(db, user_id, zone)
    return {'success': True, 'credits': _balance(doc, plan, limits, resets_at)}


@credits_router.post("/consume")
async def credits_consume(
    data: ConsumeRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    x_timezone: Optional[str] = Header(None),
):
    """Spend one credit for a reading — or reuse one already paid for today.

    Returns {allowed: bool, charged: bool, reason?, credits}.
    """
    feature = data.feature.strip().lower()
    if feature not in CREDIT_FEATURES:
        return {'success': False, 'allowed': False, 'error': msg('Unknown feature: {feature}', feature=feature)}

    db: AsyncIOMotorDatabase = request.app.state.db
    zone = await _user_timezone(db, user_id, x_timezone)
    plan, limits = await _plan_limits(db, user_id)
    doc, resets_at = await _get_or_create_day(db, user_id, zone)
    # Only a keyed hash of the client's key is stored or compared (GAP-45);
    # old builds that send names / birth data in clear text get the same.
    key = credit_key(feature, data.subject_key)

    async def _resp(allowed, charged, reason=None, fresh=None):
        out = {
            'success': True,
            'allowed': allowed,
            'charged': charged,
            'credits': _balance(fresh or doc, plan, limits, resets_at),
        }
        if reason:
            out['reason'] = reason
        if allowed:
            # The compute endpoints only run with this pass (see reading_pass.py).
            # Metered plans: the pass is tied to this paid reading, so a free
            # re-open (already_unlocked) can only show the same chart again.
            # Unlimited plans (and FREE_MODE) have nothing to protect.
            unlock = None if limits.get('daily_credits', 0) == -1 else {'day': doc['day'], 'key': key}
            out['reading_pass'] = await issue_pass(db, user_id, feature, data.subject_key.strip(),
                                                   unlock=unlock)
        return out

    # 1) Already paid for this exact reading today → free re-open.
    if key in (doc.get('keys') or []):
        return await _resp(True, False, 'already_unlocked')

    filt = {'user_id': user_id, 'day': doc['day']}

    # 1b) Paid for yesterday and re-opened just after midnight → still free,
    #     and still bound to the same chart (bindings carried over).
    if (feature not in _NO_RENEWAL and limits.get('daily_credits', 0) != -1
            and data.subject_key.strip()):
        now_local = datetime.now(zone)
        midnight = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
        if now_local - midnight < RENEWAL_GRACE:
            prev_day = (midnight - timedelta(days=1)).strftime('%Y-%m-%d')
            prev = await db.daily_usage.find_one(
                {'user_id': user_id, 'day': prev_day, 'keys': key},
                {'_id': 0, f'bindings.{unlock_key_id(key)}': 1})
            if prev:
                update = {'$addToSet': {'keys': key}}
                carried = (prev.get('bindings') or {}).get(unlock_key_id(key))
                if carried:
                    update['$set'] = {f'bindings.{unlock_key_id(key)}': carried}
                res = await db.daily_usage.find_one_and_update(
                    filt, update, return_document=ReturnDocument.AFTER)
                return await _resp(True, False, 'renewed_after_midnight', res)

    # 2) Free daily Oracle card — never costs a credit.
    if feature == 'oracle_quick' and limits.get('free_daily_oracle'):
        res = await db.daily_usage.find_one_and_update(
            {**filt, 'free_oracle_used': False},
            {'$set': {'free_oracle_used': True}, '$addToSet': {'keys': key}},
            return_document=ReturnDocument.AFTER,
        )
        if res:
            return await _resp(True, False, 'free_daily_oracle', res)

    # 3) Unlimited plan → record the key, never charge.
    daily = limits.get('daily_credits', 0)
    if daily == -1:
        res = await db.daily_usage.find_one_and_update(
            filt, {'$addToSet': {'keys': key}},
            return_document=ReturnDocument.AFTER,
        )
        return await _resp(True, False, 'unlimited', res)

    # 4) Metered plan → atomically spend a credit only if one is left.
    #    The `used < total` check happens inside Mongo, so two rapid taps
    #    can't both slip through on the last credit.
    bonus = limits.get('ad_bonus_credits', 0)
    total_if_bonus = daily + bonus
    res = await db.daily_usage.find_one_and_update(
        {**filt, '$or': [
            {'ad_bonus_claimed': False, 'used': {'$lt': daily}},
            {'ad_bonus_claimed': True,  'used': {'$lt': total_if_bonus}},
        ]},
        {'$inc': {'used': 1}, '$addToSet': {'keys': key}},
        return_document=ReturnDocument.AFTER,
    )
    if res:
        return await _resp(True, True, None, res)

    # Out of credits.
    fresh = await db.daily_usage.find_one(filt, {'_id': 0})
    return await _resp(False, False, 'out_of_credits', fresh)


@credits_router.post("/ad-reward")
async def credits_ad_reward(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    x_timezone: Optional[str] = Header(None),
):
    """Free tier: grant the +1 bonus credit after a rewarded ad (once per day)."""
    db: AsyncIOMotorDatabase = request.app.state.db
    zone = await _user_timezone(db, user_id, x_timezone)
    plan, limits = await _plan_limits(db, user_id)
    doc, resets_at = await _get_or_create_day(db, user_id, zone)

    if limits.get('ad_bonus_credits', 0) <= 0:
        return {'success': False, 'error': msg('Your plan has no ad bonus.'),
                'credits': _balance(doc, plan, limits, resets_at)}

    res = await db.daily_usage.find_one_and_update(
        {'user_id': user_id, 'day': doc['day'], 'ad_bonus_claimed': False},
        {'$set': {'ad_bonus_claimed': True, 'ad_bonus_at': time.time()}},
        return_document=ReturnDocument.AFTER,
    )
    if not res:
        return {'success': False, 'error': msg('Bonus already claimed today.'),
                'credits': _balance(doc, plan, limits, resets_at)}
    return {'success': True, 'credits': _balance(res, plan, limits, resets_at)}
