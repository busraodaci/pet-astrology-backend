"""
Subscription & Monetization Routes for FastAPI/MongoDB
APIRouter prefix: /subscription

Two tiers are offered:
- Free     — daily reading credits (see credits.py)
- Premium  — €5.99/month (premium_monthly) or €39.99/year (premium_yearly,
             7-day free trial as an introductory offer)

The old 'pro' (Basic) plan is a hidden legacy plan: rows that already have
it keep its limits, but it is never offered or sold.

Native apps buy through the App Store / Google Play via RevenueCat; the
store state reaches us through the RevenueCat webhook (and, optionally, a
server-side re-sync with the RevenueCat REST API). Stripe Checkout is a
web-only, optional path.

Endpoints:
GET  /api/subscription/plans               - Plans that are offered (free, premium)
GET  /api/subscription/status              - The user's plan, period, trial, expiry, renewal
POST /api/subscription/sync                - Re-read the user's state from RevenueCat (optional)
POST /api/subscription/revenuecat-webhook  - RevenueCat → backend events
POST /api/subscription/checkout            - Stripe Checkout (web only)
POST /api/subscription/webhook             - Stripe webhooks (web only)
POST /api/subscription/cancel|reactivate   - Stripe (web only)
GET  /api/subscription/usage               - Legacy usage statistics
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from api_messages import msg
from auth_routes import get_current_user_id

logger = logging.getLogger(__name__)

# Router
subscription_router = APIRouter(prefix="/subscription", tags=["subscription"])

# Stripe configuration (web only, optional)
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')
STRIPE_ENABLED = bool(STRIPE_SECRET_KEY)

# RevenueCat — primary path for native iOS/Android subscriptions.
# Dashboard → Project settings → Integrations → Webhooks: you set an
# Authorization header value there; we compare it in constant time.
REVENUECAT_WEBHOOK_AUTH = os.environ.get('REVENUECAT_WEBHOOK_AUTH', '')
# Optional: secret (v1) API key for the server-side re-sync (POST /sync).
REVENUECAT_SECRET_API_KEY = os.environ.get('REVENUECAT_SECRET_API_KEY', '')
REVENUECAT_API_BASE = os.environ.get('REVENUECAT_API_BASE', 'https://api.revenuecat.com').rstrip('/')

# The one RevenueCat entitlement that unlocks Premium.
PREMIUM_ENTITLEMENT = 'premium'

# Store product id → (plan, billing period). Google Play ids may come as
# '<subscription_id>:<base_plan_id>'; only the part before ':' is used.
PRODUCT_CATALOG = {
    'premium_monthly': {'plan_id': 'premium', 'billing_period': 'monthly'},
    'premium_yearly': {'plan_id': 'premium', 'billing_period': 'yearly'},
}

# RevenueCat entitlement id → plan. 'basic' / 'pro' are legacy entitlements
# (hidden 'pro' plan); only 'premium' is sold.
REVENUECAT_ENTITLEMENT_TO_PLAN = {
    'premium': 'premium',
    'basic': 'pro',
    'pro': 'pro',
}

# FREE_MODE: when true, every verified user is treated as if they had
# Premium — no limits, no paywalls, no Stripe checkout. Purchases are still
# recorded (webhook / sync), so turning FREE_MODE off keeps paying users on
# Premium and drops everybody else to Free.
FREE_MODE = os.environ.get('FREE_MODE', 'true').lower() in ('1', 'true', 'yes', 'on')

# A renewal webhook can arrive a little after the old period ends. Applies
# only to subscriptions that are set to renew (a cancelled one ends on time).
PAID_PERIOD_GRACE_SECONDS = 24 * 60 * 60

# Webhook events are kept this long for idempotency / audit, then TTL-deleted.
RC_EVENT_RETENTION = timedelta(days=90)

# QA-only: lets a signed-in user switch their own plan (/test-set-plan).
# Off unless explicitly enabled; security.validate_production_config refuses
# to start a production server with it on.
ALLOW_TEST_PLAN_SWITCH = os.environ.get('ALLOW_TEST_PLAN_SWITCH', 'false').lower() in (
    '1', 'true', 'yes', 'on')

# Store subscription-management pages (fallback when RevenueCat sent none).
MANAGEMENT_URLS = {
    'app_store': 'https://apps.apple.com/account/subscriptions',
    'mac_app_store': 'https://apps.apple.com/account/subscriptions',
    'play_store': 'https://play.google.com/store/account/subscriptions',
}

# Only import stripe if configured AND we're not in free mode
stripe = None
if STRIPE_ENABLED and not FREE_MODE:
    try:
        import stripe as stripe_module
        stripe = stripe_module
        stripe.api_key = STRIPE_SECRET_KEY
    except ImportError:
        STRIPE_ENABLED = False

# Subscription Plans Configuration
#
# Monetisation model (credit-based):
#   • Free    — 2 readings/day + 1 more by watching a rewarded ad, banner ads,
#               1 free Oracle card/day that never costs a credit.
#   • Premium — €5.99/month or €39.99/year (7-day free trial on yearly),
#               unlimited readings, no ads, PDF, Oracle journal, bespoke
#               aspect interpretations, unlimited characters.
#   • pro     — legacy "Basic" (€2.99/month, 10 readings/day). Not offered;
#               only kept so old rows keep their limits.
#
# Store prices are VAT-inclusive EUR list prices; every country sees the
# store's own localized price (Turkey is set by hand in App Store Connect).
# The app always shows the store's price string, never these numbers.
#
# Legacy monthly-usage keys (natal_charts, pet_synastry, quick_compatibility)
# are kept at -1 so the old /check-limit endpoint never blocks anything —
# daily credits are now the single source of truth for usage limits.
SUBSCRIPTION_PLANS = {
    'free': {
        'id': 'free',
        'name': 'Free',
        'offered': True,
        'price': 0,
        'price_display': 'Free',
        'currency': 'EUR',
        'interval': None,
        'trial_days': 0,
        'prices': [],
        'features': [
            '2 readings per day',
            '+1 reading by watching a short ad',
            '1 free Oracle card every day',
            'A daily card for you and your pets',
        ],
        # Stable keys (same order as `features`) so the app can show the list
        # in its own language. People and pets live on the phone with no limit,
        # so no saved-character count is advertised (D13); the app drops any
        # key it has no text for, so older builds just show the known ones.
        'feature_keys': [
            {'key': 'readings_per_day', 'count': 2},
            {'key': 'ad_bonus_reading', 'count': 1},
            {'key': 'free_daily_oracle', 'count': 1},
            {'key': 'daily_card'},
        ],
        'limits': {
            'daily_credits': 2,
            'ad_bonus_credits': 1,
            'free_daily_oracle': True,
            'saved_persons': -1,          # profiles live on the phone: no limit
            'pdf_export': False,
            'oracle_journal': False,
            'aspect_interpretations': True,   # shown to everyone (not gated)
            'ad_free': False,
            # legacy
            'natal_charts': -1, 'pet_synastry': -1, 'quick_compatibility': -1,
            'detailed_reports': True,
        },
        'stripe_price_id': None,
    },
    'premium': {
        'id': 'premium',
        'name': 'Premium',
        'offered': True,
        # Top-level price fields describe the featured (yearly) option, for
        # app builds that predate `prices`.
        'price': 3999,                    # cents, EUR, VAT-inclusive store price
        'price_display': '€39.99/year',
        'price_per_month_display': '€3.33/month',
        'currency': 'EUR',
        'interval': 'year',
        'trial_days': 7,
        'prices': [
            {
                'billing_period': 'yearly',
                'product_id': 'premium_yearly',
                'rc_package': '$rc_annual',
                'price': 3999,
                'price_display': '€39.99/year',
                'price_per_month_display': '€3.33/month',
                'currency': 'EUR',
                'interval': 'year',
                'trial_days': 7,
            },
            {
                'billing_period': 'monthly',
                'product_id': 'premium_monthly',
                'rc_package': '$rc_monthly',
                'price': 599,
                'price_display': '€5.99/month',
                'price_per_month_display': None,
                'currency': 'EUR',
                'interval': 'month',
                'trial_days': 0,
            },
        ],
        'features': [
            'Unlimited readings',
            'No ads',
            'Download readings as PDF',
            'Oracle reading journal',
        ],
        # Only what Premium really adds in the app: unlimited readings, no ads
        # (AdBanner), PDF export (PrintButton), the Oracle journal (Oracle page).
        # Aspect interpretations are shown to everyone, so not advertised here.
        'feature_keys': [
            {'key': 'unlimited_readings'},
            {'key': 'no_ads'},
            {'key': 'pdf_export'},
            {'key': 'oracle_journal'},
        ],
        'limits': {
            'daily_credits': -1,          # -1 = unlimited
            'ad_bonus_credits': 0,
            'free_daily_oracle': True,
            'saved_persons': -1,
            'pdf_export': True,
            'oracle_journal': True,
            'aspect_interpretations': True,
            'ad_free': True,
            # legacy
            'natal_charts': -1, 'pet_synastry': -1, 'quick_compatibility': -1,
            'detailed_reports': True,
        },
        # Web (Stripe) prices, one per billing period.
        'stripe_price_ids': {
            'monthly': os.environ.get('STRIPE_PREMIUM_MONTHLY_PRICE_ID', ''),
            'yearly': (os.environ.get('STRIPE_PREMIUM_YEARLY_PRICE_ID', '')
                       or os.environ.get('STRIPE_PREMIUM_PRICE_ID', '')),
        },
    },
    'pro': {
        # Hidden legacy plan ("Basic"). Not offered, not purchasable.
        'id': 'pro',
        'name': 'Basic',
        'offered': False,
        'legacy': True,
        'price': 299,
        'price_display': '€2.99/month',
        'currency': 'EUR',
        'interval': 'month',
        'trial_days': 0,
        'prices': [],
        'features': [
            '10 readings per day',
            'No ads',
            'Download readings as PDF',
            '1 free Oracle card every day',
        ],
        'feature_keys': [
            {'key': 'readings_per_day', 'count': 10},
            {'key': 'no_ads'},
            {'key': 'pdf_export'},
            {'key': 'free_daily_oracle', 'count': 1},
        ],
        'limits': {
            'daily_credits': 10,
            'ad_bonus_credits': 0,
            'free_daily_oracle': True,
            'saved_persons': -1,
            'pdf_export': True,
            'oracle_journal': False,
            'aspect_interpretations': True,
            'ad_free': True,
            # legacy
            'natal_charts': -1, 'pet_synastry': -1, 'quick_compatibility': -1,
            'detailed_reports': True,
        },
        'stripe_price_id': None,
    },
}

# Fields that describe a paid subscription; reset when it ends.
_PAID_STATE_FIELDS = (
    'billing_period', 'product_id', 'is_trial', 'grace_period_end', 'billing_issue',
    'paused', 'auto_resume_at', 'pending_product_id', 'pending_billing_period',
    'cancel_reason', 'store', 'management_url',
)


# Pydantic Models
class CheckoutRequest(BaseModel):
    plan_id: str = Field(..., pattern='^premium$')
    # 'annual' is accepted as an alias of 'yearly' (the app's wording).
    billing_period: str = Field('yearly', pattern='^(monthly|yearly|annual)$')
    success_url: str = Field(..., max_length=500)
    cancel_url: str = Field(..., max_length=500)


class UsageTrackRequest(BaseModel):
    feature: str = Field(..., pattern='^(natal_charts|pet_synastry|quick_compatibility)$')


# ─── Helpers ─────────────────────────────────────────────────────────

def _stripe_failure(action: str, e: Exception) -> str:
    """Log a payment-provider error; the user gets a plain localized sentence
    instead of the provider's raw message."""
    logger.warning("Stripe %s failed: %s: %s", action, type(e).__name__, e)
    return msg('Please try again later.')


def get_month_key() -> str:
    """Get current month key for usage tracking (YYYY-MM format)"""
    return datetime.now(timezone.utc).strftime('%Y-%m')


def product_info(product_id: Optional[str]) -> Optional[dict]:
    """{'plan_id', 'billing_period'} for a store product id, or None."""
    if not product_id:
        return None
    base = str(product_id).split(':', 1)[0].strip()
    return PRODUCT_CATALOG.get(base)


def plan_for_entitlements(entitlement_ids) -> Optional[str]:
    """Highest plan among RevenueCat entitlement ids (premium > legacy pro)."""
    rank = {'premium': 2, 'pro': 1}
    best = None
    for ent_id in entitlement_ids or []:
        plan_id = REVENUECAT_ENTITLEMENT_TO_PLAN.get(ent_id)
        if plan_id and (best is None or rank[plan_id] > rank[best]):
            best = plan_id
    return best


def access_end(sub: dict) -> Optional[float]:
    """When paid access ends: the period end, or later during a billing grace period."""
    ends = [v for v in (sub.get('current_period_end'), sub.get('grace_period_end'))
            if isinstance(v, (int, float))]
    return max(ends) if ends else None


def _free_reset(status: str) -> dict:
    """$set that ends a paid subscription."""
    upd = {k: None for k in _PAID_STATE_FIELDS}
    upd.update({
        'plan_id': 'premium' if FREE_MODE else 'free',
        'status': status,
        'paid_source': None,
        'is_trial': False,
        'billing_issue': False,
        'paused': False,
        'cancel_at_period_end': False,
        'free_mode': FREE_MODE,
        'test_plan': False,
        'updated_at': time.time(),
    })
    return upd


async def get_user_subscription(db: AsyncIOMotorDatabase, user_id: str) -> dict:
    """Get or create the user's subscription document, applying the rules:

    • FREE_MODE: everyone is on Premium (unless on a QA test plan).
    • FREE_MODE off: a non-free plan needs a real purchase (paid_source);
      plans that came from FREE_MODE or a QA switch drop to Free.
    • A paid plan past its access end drops to Free even if the store's
      EXPIRATION webhook never arrived (plus a grace window when the
      subscription was set to renew, for late renewal webhooks).
    """
    sub = await db.subscriptions.find_one({'user_id': user_id}, {'_id': 0})

    if not sub:
        now = time.time()
        sub = {
            'id': str(uuid.uuid4()),
            'user_id': user_id,
            'plan_id': 'premium' if FREE_MODE else 'free',
            'status': 'active',
            'stripe_customer_id': None,
            'stripe_subscription_id': None,
            'current_period_start': now,
            'current_period_end': None,
            'cancel_at_period_end': False,
            'usage': {},
            'free_mode': FREE_MODE,
            'created_at': now,
            'updated_at': now,
        }
        # Idempotent: the app's first screen asks /credits/today and
        # /subscription/status at the same time, and both land here. A plain
        # insert made the slower one fail on the unique user_id index (500).
        await db.subscriptions.update_one(
            {'user_id': user_id}, {'$setOnInsert': sub}, upsert=True)
        sub = await db.subscriptions.find_one({'user_id': user_id}, {'_id': 0})
        return sub

    now = time.time()
    end = access_end(sub)
    renewing = not sub.get('cancel_at_period_end') and not sub.get('paused')
    grace = PAID_PERIOD_GRACE_SECONDS if renewing else 0

    if sub.get('paid_source') and end is not None and end < now - grace:
        # Safety net for a missed EXPIRATION webhook.
        upd = _free_reset('expired')
        await db.subscriptions.update_one({'user_id': user_id}, {'$set': upd})
        sub.update(upd)
    elif (not FREE_MODE
          and sub.get('plan_id') != 'free'
          and not sub.get('paid_source')):
        # The plan came from FREE_MODE (or a QA switch), not from a purchase.
        # Now that FREE_MODE is off, it must not keep a paid plan for free.
        upd = {'plan_id': 'free', 'status': 'active', 'free_mode': False,
               'test_plan': False, 'updated_at': now}
        await db.subscriptions.update_one({'user_id': user_id}, {'$set': upd})
        sub.update(upd)
    elif (FREE_MODE
          and sub.get('plan_id') != 'premium'
          and not sub.get('test_plan')):
        # Existing user in FREE_MODE → silently elevate so they aren't blocked
        # by free-tier limits. Skipped for a QA test plan.
        upd = {'plan_id': 'premium', 'status': 'active', 'free_mode': True, 'updated_at': now}
        await db.subscriptions.update_one({'user_id': user_id}, {'$set': upd})
        sub.update(upd)

    return sub


def status_payload(sub: dict, usage: Optional[dict] = None) -> dict:
    """The `subscription` object of /status (also returned by /sync)."""
    plan = SUBSCRIPTION_PLANS.get(sub.get('plan_id'), SUBSCRIPTION_PLANS['free'])
    paid = bool(sub.get('paid_source')) and plan['id'] != 'free'
    store = sub.get('store')
    will_renew = paid and not sub.get('cancel_at_period_end') and not sub.get('paused')
    management_url = sub.get('management_url') or (MANAGEMENT_URLS.get(store) if paid else None)
    return {
        'plan_id': plan['id'],
        'plan_name': plan['name'],
        'legacy_plan': bool(plan.get('legacy')),
        'status': sub.get('status', 'active'),
        'paid': paid,
        'paid_source': sub.get('paid_source'),
        'billing_period': sub.get('billing_period') if paid else None,
        'product_id': sub.get('product_id') if paid else None,
        'is_trial': bool(sub.get('is_trial')) if paid else False,
        'expires_at': sub.get('current_period_end') if paid else None,
        'current_period_end': sub.get('current_period_end') if paid else None,
        'grace_period_end': sub.get('grace_period_end') if paid else None,
        'billing_issue': bool(sub.get('billing_issue')) if paid else False,
        'will_renew': will_renew,
        'cancel_at_period_end': bool(sub.get('cancel_at_period_end')) if paid else False,
        'pending_billing_period': sub.get('pending_billing_period') if paid else None,
        'store': store if paid else None,
        'management_url': management_url,
        'usage': usage or {},
        'limits': plan['limits'],
        'features': _features(plan),
        'feature_keys': plan['feature_keys'],
        'free_mode': FREE_MODE,
        'test_plan': bool(sub.get('test_plan', False)),
    }


async def get_usage_for_month(db: AsyncIOMotorDatabase, user_id: str, month_key: str = None,
                              sub: Optional[dict] = None) -> dict:
    """Get usage statistics for a specific month"""
    if month_key is None:
        month_key = get_month_key()
    if sub is None:
        sub = await get_user_subscription(db, user_id)
    usage = sub.get('usage', {}).get(month_key, {})
    return {
        'natal_charts': usage.get('natal_charts', 0),
        'pet_synastry': usage.get('pet_synastry', 0),
        'quick_compatibility': usage.get('quick_compatibility', 0),
        'month': month_key
    }


async def check_feature_limit(db: AsyncIOMotorDatabase, user_id: str, feature: str) -> dict:
    """Check if user can use a feature based on their plan limits"""
    if FREE_MODE:
        return {'allowed': True, 'remaining': -1, 'limit': -1, 'current_usage': 0}

    sub = await get_user_subscription(db, user_id)
    plan = SUBSCRIPTION_PLANS.get(sub['plan_id'], SUBSCRIPTION_PLANS['free'])
    limit = plan['limits'].get(feature, 0)
    if limit == -1:
        return {'allowed': True, 'remaining': -1, 'limit': -1}

    usage = await get_usage_for_month(db, user_id, sub=sub)
    current_usage = usage.get(feature, 0)
    return {
        'allowed': current_usage < limit,
        'remaining': max(0, limit - current_usage),
        'limit': limit,
        'current_usage': current_usage
    }


async def increment_usage(db: AsyncIOMotorDatabase, user_id: str, feature: str) -> bool:
    """Increment usage counter for a feature"""
    month_key = get_month_key()
    result = await db.subscriptions.update_one(
        {'user_id': user_id},
        {'$inc': {f'usage.{month_key}.{feature}': 1}, '$set': {'updated_at': time.time()}}
    )
    return result.modified_count > 0


# ─── Routes ──────────────────────────────────────────────────────────

def _features(plan: dict) -> list:
    """The plan's feature lines in the request language (api_messages)."""
    return [msg(f) for f in plan['features']]


@subscription_router.get("/plans")
async def get_plans():
    """The plans that are offered (free, premium). The legacy 'pro' plan is hidden."""
    plans = []
    for plan in SUBSCRIPTION_PLANS.values():
        if not plan.get('offered'):
            continue
        plans.append({
            'id': plan['id'],
            'name': plan['name'],
            'price': plan['price'],
            'price_display': plan['price_display'],
            'price_per_month_display': plan.get('price_per_month_display'),
            'currency': plan.get('currency', 'EUR'),
            'interval': plan['interval'],
            'trial_days': plan.get('trial_days', 0),
            'prices': plan.get('prices', []),
            'features': _features(plan),
            'feature_keys': plan['feature_keys'],
            'limits': plan['limits'],
        })
    return {
        'success': True,
        'plans': plans,
        'entitlement': PREMIUM_ENTITLEMENT,
        'stripe_enabled': STRIPE_ENABLED and not FREE_MODE,
        'free_mode': FREE_MODE,
    }


@subscription_router.get("/status")
async def get_subscription_status(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """The user's plan, billing period, trial, expiry, renewal and usage."""
    db: AsyncIOMotorDatabase = request.app.state.db
    sub = await get_user_subscription(db, user_id)
    usage = await get_usage_for_month(db, user_id, sub=sub)
    return {
        'allow_test_plan_switch': bool(ALLOW_TEST_PLAN_SWITCH and FREE_MODE),
        'success': True,
        'free_mode': FREE_MODE,
        'sync_available': bool(REVENUECAT_SECRET_API_KEY),
        'subscription': status_payload(sub, usage),
    }


@subscription_router.get("/usage")
async def get_usage(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Get detailed usage statistics"""
    db: AsyncIOMotorDatabase = request.app.state.db

    sub = await get_user_subscription(db, user_id)
    plan = SUBSCRIPTION_PLANS.get(sub['plan_id'], SUBSCRIPTION_PLANS['free'])
    usage = await get_usage_for_month(db, user_id, sub=sub)
    limits = plan['limits']

    details = {}
    for feature in ['natal_charts', 'pet_synastry', 'quick_compatibility']:
        limit = limits.get(feature, 0)
        used = usage.get(feature, 0)
        if limit == -1:
            details[feature] = {'used': used, 'limit': 'unlimited', 'remaining': 'unlimited'}
        else:
            details[feature] = {'used': used, 'limit': limit, 'remaining': max(0, limit - used)}

    return {
        'success': True,
        'plan_id': sub['plan_id'],
        'month': usage['month'],
        'usage': details,
        'saved_persons_limit': limits.get('saved_persons', -1)
    }


@subscription_router.post("/check-limit")
async def check_limit(
    request: Request,
    data: UsageTrackRequest,
    user_id: str = Depends(get_current_user_id)
):
    """Check if user can use a specific feature"""
    db: AsyncIOMotorDatabase = request.app.state.db
    result = await check_feature_limit(db, user_id, data.feature)
    sub = await get_user_subscription(db, user_id)
    return {
        'success': True,
        'feature': data.feature,
        'allowed': result['allowed'],
        'remaining': result['remaining'],
        'limit': result['limit'],
        'plan_id': sub['plan_id'],
        'upgrade_required': not result['allowed']
    }


@subscription_router.post("/track-usage")
async def track_usage(
    request: Request,
    data: UsageTrackRequest,
    user_id: str = Depends(get_current_user_id)
):
    """Track usage of a feature (call after successful feature use)"""
    db: AsyncIOMotorDatabase = request.app.state.db
    check = await check_feature_limit(db, user_id, data.feature)
    if not check['allowed']:
        return {'success': False, 'error': msg('Feature limit reached'), 'upgrade_required': True}
    await increment_usage(db, user_id, data.feature)
    new_check = await check_feature_limit(db, user_id, data.feature)
    return {
        'success': True,
        'feature': data.feature,
        'remaining': new_check['remaining'],
        'limit': new_check['limit']
    }


# ─── Stripe (web only, optional) ─────────────────────────────────────

def _stripe_period(obj) -> Tuple[Optional[float], Optional[float]]:
    """(period start, period end) of a Stripe subscription. Newer API versions
    moved them from the subscription onto its items."""
    def get(o, k):
        try:
            return o.get(k) if isinstance(o, dict) else getattr(o, k, None)
        except Exception:
            return None
    start, end = get(obj, 'current_period_start'), get(obj, 'current_period_end')
    if end is None:
        try:
            item = get(get(obj, 'items'), 'data')[0]
            start, end = get(item, 'current_period_start'), get(item, 'current_period_end')
        except Exception:
            pass
    return start, end


@subscription_router.post("/checkout")
async def create_checkout_session(
    request: Request,
    data: CheckoutRequest,
    user_id: str = Depends(get_current_user_id)
):
    """Create a Stripe Checkout session for Premium (web only).

    The iOS / Android apps never call this: in-app purchases go through the
    store (App Store rule 3.1.1)."""
    if FREE_MODE:
        return {
            'success': False,
            'free_mode': True,
            'error': msg("Pastrology is currently free for everyone — no checkout needed."),
        }

    if not STRIPE_ENABLED:
        return {
            'success': False,
            'error': msg('Payment processing is not configured. Please contact support.')
        }

    db: AsyncIOMotorDatabase = request.app.state.db

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}

    period = 'yearly' if data.billing_period in ('yearly', 'annual') else 'monthly'
    plan = SUBSCRIPTION_PLANS[data.plan_id]
    price_id = (plan.get('stripe_price_ids') or {}).get(period)
    if not price_id:
        return {'success': False, 'error': msg('Invalid plan or plan not configured')}
    trial_days = next((p['trial_days'] for p in plan['prices'] if p['billing_period'] == period), 0)

    sub = await get_user_subscription(db, user_id)
    if sub.get('paid_source') and sub.get('plan_id') == 'premium':
        return {'success': False, 'error': msg('You already have Premium.')}
    customer_id = sub.get('stripe_customer_id')

    try:
        if not customer_id:
            customer = stripe.Customer.create(
                email=user['email'],
                name=f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                metadata={'user_id': user_id}
            )
            customer_id = customer.id
            await db.subscriptions.update_one(
                {'user_id': user_id},
                {'$set': {'stripe_customer_id': customer_id, 'updated_at': time.time()}}
            )

        metadata = {'user_id': user_id, 'plan_id': data.plan_id, 'billing_period': period}
        subscription_data = {'metadata': metadata}
        if trial_days:
            subscription_data['trial_period_days'] = trial_days
        session = stripe.checkout.Session.create(
            customer=customer_id,
            line_items=[{'price': price_id, 'quantity': 1}],
            mode='subscription',
            subscription_data=subscription_data,
            success_url=data.success_url + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=data.cancel_url,
            metadata=metadata,
        )
        return {'success': True, 'checkout_url': session.url, 'session_id': session.id}

    except Exception as e:
        return {
            'success': False,
            'error': msg('Failed to create checkout session: {error}', error=_stripe_failure('create checkout session', e))
        }


@subscription_router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias='Stripe-Signature')
):
    """Handle Stripe webhook events (web only)."""
    if not STRIPE_ENABLED or stripe is None:
        raise HTTPException(status_code=400, detail="Stripe not configured")

    db: AsyncIOMotorDatabase = request.app.state.db
    payload = await request.body()

    try:
        # Always verify the signature: an unsigned event would let anyone
        # POST a fake "checkout completed" and grant themselves a plan.
        if not STRIPE_WEBHOOK_SECRET:
            raise HTTPException(status_code=503, detail="Stripe webhook secret not configured")
        event = stripe.Webhook.construct_event(payload, stripe_signature, STRIPE_WEBHOOK_SECRET)
    except HTTPException:
        raise
    except Exception:
        logger.warning("Rejected Stripe webhook with an invalid signature or payload")
        raise HTTPException(status_code=400, detail="Invalid webhook")

    event_type = event.get('type', '')
    data = event.get('data', {}).get('object', {})

    if event_type == 'checkout.session.completed':
        meta = data.get('metadata', {}) or {}
        user_id = meta.get('user_id')
        plan_id = meta.get('plan_id')
        subscription_id = data.get('subscription')

        if user_id and plan_id in ('premium',) and subscription_id:
            stripe_sub = stripe.Subscription.retrieve(subscription_id)
            start, end = _stripe_period(stripe_sub)
            status = getattr(stripe_sub, 'status', None) or 'active'
            await db.subscriptions.update_one(
                {'user_id': user_id},
                {'$set': {
                    'plan_id': plan_id,
                    'status': 'trialing' if status == 'trialing' else 'active',
                    'paid_source': 'stripe',
                    'store': 'stripe',
                    'billing_period': meta.get('billing_period') or 'yearly',
                    'is_trial': status == 'trialing',
                    'free_mode': False,
                    'test_plan': False,
                    'stripe_subscription_id': subscription_id,
                    'current_period_start': start,
                    'current_period_end': end,
                    'cancel_at_period_end': False,
                    'updated_at': time.time()
                }}
            )

    elif event_type == 'customer.subscription.updated':
        subscription_id = data.get('id')
        start, end = _stripe_period(data)
        status = data.get('status', 'active')
        upd = {
            'cancel_at_period_end': data.get('cancel_at_period_end', False),
            'status': status,
            'is_trial': status == 'trialing',
            'updated_at': time.time(),
        }
        if end:
            upd['current_period_end'] = end
        await db.subscriptions.update_one({'stripe_subscription_id': subscription_id}, {'$set': upd})

    elif event_type == 'customer.subscription.deleted':
        subscription_id = data.get('id')
        upd = _free_reset('cancelled')
        upd.update({'stripe_subscription_id': None, 'current_period_end': None})
        await db.subscriptions.update_one({'stripe_subscription_id': subscription_id}, {'$set': upd})

    elif event_type == 'invoice.payment_failed':
        subscription_id = data.get('subscription')
        await db.subscriptions.update_one(
            {'stripe_subscription_id': subscription_id},
            {'$set': {'status': 'past_due', 'billing_issue': True, 'updated_at': time.time()}}
        )

    return {'success': True, 'event_type': event_type}


@subscription_router.post("/cancel")
async def cancel_subscription(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Cancel a web (Stripe) subscription at period end. Store subscriptions
    are cancelled in the App Store / Google Play settings."""
    if not STRIPE_ENABLED or stripe is None:
        return {'success': False, 'error': msg('Payment processing not configured')}

    db: AsyncIOMotorDatabase = request.app.state.db
    sub = await get_user_subscription(db, user_id)

    if sub['plan_id'] == 'free':
        return {'success': False, 'error': msg('No active subscription to cancel')}
    if not sub.get('stripe_subscription_id'):
        return {'success': False, 'error': msg('No Stripe subscription found')}

    try:
        stripe.Subscription.modify(sub['stripe_subscription_id'], cancel_at_period_end=True)
        await db.subscriptions.update_one(
            {'user_id': user_id},
            {'$set': {'cancel_at_period_end': True, 'updated_at': time.time()}}
        )
        return {
            'success': True,
            'message': msg('Subscription will be cancelled at the end of the current billing period'),
            'current_period_end': sub.get('current_period_end')
        }
    except Exception as e:
        return {'success': False, 'error': msg('Failed to cancel: {error}', error=_stripe_failure('cancel', e))}


@subscription_router.post("/reactivate")
async def reactivate_subscription(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Reactivate a cancelled web (Stripe) subscription (if still in billing period)"""
    if not STRIPE_ENABLED or stripe is None:
        return {'success': False, 'error': msg('Payment processing not configured')}

    db: AsyncIOMotorDatabase = request.app.state.db
    sub = await get_user_subscription(db, user_id)

    if not sub.get('stripe_subscription_id') or not sub.get('cancel_at_period_end'):
        return {'success': False, 'error': msg('No cancelled subscription to reactivate')}

    try:
        stripe.Subscription.modify(sub['stripe_subscription_id'], cancel_at_period_end=False)
        await db.subscriptions.update_one(
            {'user_id': user_id},
            {'$set': {'cancel_at_period_end': False, 'updated_at': time.time()}}
        )
        return {'success': True, 'message': msg('Subscription reactivated')}
    except Exception as e:
        return {'success': False, 'error': msg('Failed to reactivate: {error}', error=_stripe_failure('reactivate', e))}


# ─────────────────────────────────────────────────────────────────────
# RevenueCat — primary subscription provider for native iOS/Android.
#
# Flow:
#   1. After sign-in the app calls Purchases.logIn(<our user id>), so the
#      RevenueCat app_user_id IS our user id (logOut on sign-out).
#   2. The app buys a package of the default offering ($rc_monthly or
#      $rc_annual) through the store.
#   3. RevenueCat POSTs an event to /revenuecat-webhook; we mirror the
#      'premium' entitlement into db.subscriptions. Optionally the app asks
#      POST /sync right after a purchase / restore, which re-reads the state
#      from the RevenueCat REST API (when REVENUECAT_SECRET_API_KEY is set).
#
# Event handling (https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields):
#   • idempotent by event `id` (retries reuse it) — rc_webhook_events
#   • ordered by `event_timestamp_ms`: an event older than the last one
#     applied to the user is recorded but not applied (out-of-order retries)
#   • a grant needs a known product (or the premium entitlement) and an
#     expiry in the future
# ─────────────────────────────────────────────────────────────────────

class LinkRevenueCatRequest(BaseModel):
    """Body for /link-revenuecat (diagnostics only: the app logs in to
    RevenueCat with our own user id)."""
    rc_app_user_id: str = Field(..., min_length=1, max_length=128)


@subscription_router.post("/link-revenuecat")
async def link_revenuecat(
    request: Request,
    data: LinkRevenueCatRequest,
    user_id: str = Depends(get_current_user_id),
):
    db: AsyncIOMotorDatabase = request.app.state.db

    if data.rc_app_user_id != user_id:
        # Hard-fail mismatched identities so we don't grant entitlements
        # to the wrong user later.
        return {'success': False, 'error': msg('RevenueCat appUserID must match internal user_id.')}

    await get_user_subscription(db, user_id)
    await db.subscriptions.update_one(
        {'user_id': user_id},
        {'$set': {'rc_app_user_id': data.rc_app_user_id, 'rc_linked_at': time.time(),
                  'updated_at': time.time()}},
    )
    return {'success': True}


# Events that grant / refresh Premium until `expiration_at_ms`.
RC_GRANT_EVENTS = {
    'INITIAL_PURCHASE', 'RENEWAL', 'UNCANCELLATION', 'SUBSCRIPTION_EXTENDED',
    'REFUND_REVERSED', 'TEMPORARY_ENTITLEMENT_GRANT',
}
# Events that change the state of the user's subscription.
RC_STATE_EVENTS = RC_GRANT_EVENTS | {
    'PRODUCT_CHANGE', 'CANCELLATION', 'EXPIRATION', 'BILLING_ISSUE',
    'SUBSCRIPTION_PAUSED', 'TRANSFER',
}


def _ms(v) -> Optional[float]:
    try:
        return float(v) / 1000.0 if v is not None else None
    except (TypeError, ValueError):
        return None


def _iso(v) -> Optional[float]:
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace('Z', '+00:00')).timestamp()
    except ValueError:
        return None


def _store_key(store) -> Optional[str]:
    return str(store).strip().lower() if store else None


def _auth_ok(header_value: Optional[str]) -> bool:
    """Constant-time comparison of the webhook Authorization header."""
    if not header_value:
        return False
    return hmac.compare_digest(header_value.encode('utf-8'), REVENUECAT_WEBHOOK_AUTH.encode('utf-8'))


async def _find_user_id(db, ids: List[str]) -> Optional[str]:
    ids = [str(i) for i in ids if i]
    if not ids:
        return None
    user = await db.users.find_one({'id': {'$in': ids}}, {'_id': 0, 'id': 1})
    if user:
        return user['id']
    sub = await db.subscriptions.find_one({'rc_app_user_id': {'$in': ids}}, {'_id': 0, 'user_id': 1})
    return sub['user_id'] if sub else None


def _grant_fields(event: dict, plan_id: str, period: Optional[str], expiry: float,
                  product_id: Optional[str]) -> dict:
    period_type = str(event.get('period_type') or 'NORMAL').upper()
    is_trial = period_type == 'TRIAL'
    upd = {
        'plan_id': plan_id,
        'status': 'trialing' if is_trial else 'active',
        'billing_period': period,
        'product_id': product_id,
        'is_trial': is_trial,
        'current_period_end': expiry,
        'cancel_at_period_end': False,
        'cancel_reason': None,
        'grace_period_end': None,
        'billing_issue': False,
        'paused': False,
        'auto_resume_at': None,
        'pending_product_id': None,
        'pending_billing_period': None,
        'paid_source': 'revenuecat',
        'free_mode': False,
        'test_plan': False,
    }
    if event.get('purchased_at_ms'):
        upd['current_period_start'] = _ms(event['purchased_at_ms'])
    if event.get('store'):
        upd['store'] = _store_key(event['store'])
    if event.get('environment'):
        upd['rc_environment'] = event['environment']
    if event.get('original_transaction_id'):
        upd['rc_original_transaction_id'] = str(event['original_transaction_id'])
    if event.get('transaction_id'):
        upd['rc_transaction_id'] = str(event['transaction_id'])
    if event.get('app_user_id'):
        upd['rc_app_user_id'] = str(event['app_user_id'])
    if event.get('type') == 'RENEWAL' and event.get('is_trial_conversion'):
        upd['trial_converted_at'] = time.time()
    return upd


def _resolve_plan(event: dict) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """(plan_id, billing_period, product_id) for an event, or (None, ...) if unknown."""
    product_id = event.get('product_id')
    info = product_info(product_id)
    if info:
        return info['plan_id'], info['billing_period'], str(product_id).split(':', 1)[0]
    plan_id = plan_for_entitlements(event.get('entitlement_ids'))
    if plan_id:
        return plan_id, None, product_id
    if event.get('type') == 'TEMPORARY_ENTITLEMENT_GRANT':
        # Store outage: RevenueCat grants the entitlement for at most 24 h.
        return 'premium', None, product_id
    return None, None, product_id


def rc_event_update(event: dict, sub: dict, now: Optional[float] = None) -> Tuple[Optional[dict], str]:
    """Pure decision: the $set to apply to the user's subscription for one
    RevenueCat event (None = nothing to change), and a short result code."""
    now = time.time() if now is None else now
    etype = event.get('type', '')
    expiry = _ms(event.get('expiration_at_ms'))
    stripe_owned = sub.get('paid_source') == 'stripe'

    if etype in RC_GRANT_EVENTS:
        plan_id, period, product_id = _resolve_plan(event)
        if not plan_id:
            return None, 'unknown_product'
        if etype == 'TEMPORARY_ENTITLEMENT_GRANT' and expiry is None:
            expiry = now + 24 * 3600
        if expiry is None or expiry <= now:
            return None, 'already_expired'
        upd = _grant_fields(event, plan_id, period, expiry, product_id)
        if etype == 'UNCANCELLATION' and sub.get('paid_source') == 'revenuecat':
            # Keep what we know about the running period.
            for k in ('is_trial', 'status'):
                upd[k] = sub.get(k, upd[k])
        return upd, 'granted'

    if etype == 'PRODUCT_CHANGE':
        new_info = product_info(event.get('new_product_id'))
        upd = {}
        if new_info:
            upd['pending_product_id'] = str(event['new_product_id']).split(':', 1)[0]
            upd['pending_billing_period'] = new_info['billing_period']
        if sub.get('paid_source') != 'revenuecat':
            # We missed the purchase itself: grant from this event.
            plan_id, period, product_id = _resolve_plan(event)
            if plan_id and expiry and expiry > now:
                upd = {**_grant_fields(event, plan_id, period, expiry, product_id), **upd}
                return upd, 'granted'
            return (upd or None), 'recorded'
        if expiry and expiry > (sub.get('current_period_end') or 0):
            upd['current_period_end'] = expiry
        return (upd or None), 'product_change_pending'

    if etype == 'CANCELLATION':
        if stripe_owned:
            return None, 'not_revenuecat'
        reason = event.get('cancel_reason')
        if reason == 'CUSTOMER_SUPPORT' or (expiry is not None and expiry <= now):
            # Refund (or the period already ended): access ends now.
            upd = _free_reset('refunded' if reason == 'CUSTOMER_SUPPORT' else 'expired')
            upd['cancel_reason'] = reason
            return upd, 'revoked'
        upd = {'cancel_at_period_end': True, 'cancel_reason': reason}
        if reason == 'BILLING_ERROR':
            upd['billing_issue'] = True
        if expiry:
            upd['current_period_end'] = expiry
        return upd, 'cancel_at_period_end'

    if etype == 'EXPIRATION':
        if stripe_owned:
            return None, 'not_revenuecat'
        upd = _free_reset('expired')
        upd['expiration_reason'] = event.get('expiration_reason')
        return upd, 'revoked'

    if etype == 'BILLING_ISSUE':
        if sub.get('paid_source') != 'revenuecat':
            return None, 'not_subscribed'
        grace = _ms(event.get('grace_period_expiration_at_ms'))
        upd = {'billing_issue': True, 'grace_period_end': grace,
               'status': 'grace_period' if grace and grace > now else 'billing_issue'}
        return upd, 'billing_issue'

    if etype == 'SUBSCRIPTION_PAUSED':
        if sub.get('paid_source') != 'revenuecat':
            return None, 'not_subscribed'
        # Pauses at the end of the period: keep access until then.
        return {'paused': True, 'auto_resume_at': _ms(event.get('auto_resume_at_ms'))}, 'paused_at_period_end'

    return None, 'ignored'


async def _record_event(db, event_id: str, event: dict) -> bool:
    """Insert the event row; False when it was already processed (retry)."""
    now = datetime.now(timezone.utc)
    try:
        await db.rc_webhook_events.insert_one({
            '_id': event_id,
            'type': event.get('type'),
            'app_user_id': event.get('app_user_id'),
            'event_timestamp_ms': event.get('event_timestamp_ms'),
            'environment': event.get('environment'),
            'status': 'processing',
            'received_at': now,
            'expires_at': now + RC_EVENT_RETENTION,
        })
        return True
    except DuplicateKeyError:
        return False


async def _apply_to_user(db, user_id: str, event: dict) -> str:
    """Apply one event to one user's subscription, in event-time order."""
    sub = await get_user_subscription(db, user_id)
    ts = event.get('event_timestamp_ms')
    ts = int(ts) if isinstance(ts, (int, float)) else int(time.time() * 1000)
    last = sub.get('rc_last_event_ms')
    if isinstance(last, (int, float)) and ts < last:
        return 'stale'

    upd, result = rc_event_update(event, sub)
    if upd is None:
        return result
    upd.update({'rc_last_event': event.get('type'), 'rc_last_event_ms': ts,
                'rc_last_event_id': event.get('id'), 'updated_at': time.time()})
    # Atomic ordering guard: a newer event that landed meanwhile wins.
    res = await db.subscriptions.update_one(
        {'user_id': user_id, '$or': [{'rc_last_event_ms': {'$exists': False}},
                                     {'rc_last_event_ms': None},
                                     {'rc_last_event_ms': {'$lte': ts}}]},
        {'$set': upd},
    )
    return result if res.matched_count else 'stale'


async def _apply_transfer(db, event: dict) -> Tuple[Optional[str], str]:
    """TRANSFER: purchases moved from `transferred_from` to `transferred_to`."""
    to_id = await _find_user_id(db, event.get('transferred_to') or [])
    from_ids = [str(i) for i in (event.get('transferred_from') or []) if i]
    if not to_id:
        # The purchases left our users (e.g. restored on another account
        # of the store): the old owners lose them.
        for fid in from_ids:
            uid = await _find_user_id(db, [fid])
            if uid:
                await _apply_to_user(db, uid, {**event, 'type': 'EXPIRATION',
                                               'expiration_reason': 'TRANSFER'})
        return None, 'unknown_user'

    moved = None
    for fid in from_ids:
        uid = await _find_user_id(db, [fid])
        if not uid or uid == to_id:
            continue
        old = await db.subscriptions.find_one({'user_id': uid}, {'_id': 0})
        if old and old.get('paid_source') == 'revenuecat':
            moved = moved or old
            await db.subscriptions.update_one(
                {'user_id': uid}, {'$set': {**_free_reset('transferred'),
                                            'rc_last_event_ms': event.get('event_timestamp_ms')}})

    await get_user_subscription(db, to_id)
    fields = {'rc_last_event': 'TRANSFER', 'rc_last_event_ms': event.get('event_timestamp_ms'),
              'rc_last_event_id': event.get('id'), 'updated_at': time.time()}
    if moved and (access_end(moved) or 0) > time.time():
        keep = ('plan_id', 'status', 'billing_period', 'product_id', 'is_trial',
                'current_period_start', 'current_period_end', 'grace_period_end',
                'billing_issue', 'paused', 'auto_resume_at', 'cancel_at_period_end',
                'cancel_reason', 'store', 'rc_environment', 'rc_original_transaction_id',
                'rc_transaction_id', 'management_url')
        fields.update({k: moved.get(k) for k in keep})
        fields.update({'paid_source': 'revenuecat', 'free_mode': False, 'test_plan': False,
                       'rc_app_user_id': to_id})
        await db.subscriptions.update_one({'user_id': to_id}, {'$set': fields})
        return to_id, 'transferred'

    # We don't know the transferred state: ask RevenueCat, or flag for a sync.
    if REVENUECAT_SECRET_API_KEY:
        try:
            await sync_from_revenuecat(db, to_id)
            return to_id, 'synced'
        except Exception as e:  # noqa: BLE001
            logger.warning('RevenueCat sync after TRANSFER failed: %s', type(e).__name__)
    fields['rc_needs_sync'] = True
    await db.subscriptions.update_one({'user_id': to_id}, {'$set': fields})
    return to_id, 'needs_sync'


@subscription_router.post("/revenuecat-webhook")
async def revenuecat_webhook(
    request: Request,
    authorization: str = Header(None),
):
    """RevenueCat → backend webhook.

    Configure in RevenueCat → Project settings → Integrations → Webhooks:
        URL: https://pastrology-api.fly.dev/api/subscription/revenuecat-webhook
        Authorization header: the value of REVENUECAT_WEBHOOK_AUTH
    """
    db: AsyncIOMotorDatabase = request.app.state.db

    if not REVENUECAT_WEBHOOK_AUTH:
        # A missing secret is a misconfiguration: never accept unauthenticated events.
        raise HTTPException(status_code=503, detail='RevenueCat webhook secret not configured on server.')
    if not _auth_ok(authorization):
        raise HTTPException(status_code=401, detail='Invalid webhook auth')

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Invalid JSON body')
    event = body.get('event') if isinstance(body, dict) else None
    if not isinstance(event, dict) or not event.get('type'):
        raise HTTPException(status_code=400, detail='Missing event')

    event_type = str(event.get('type'))
    event_id = str(event.get('id') or '') or hashlib.sha256(
        json.dumps(event, sort_keys=True, default=str).encode()).hexdigest()

    if not await _record_event(db, event_id, event):
        return {'success': True, 'event_type': event_type, 'result': 'duplicate'}

    try:
        user_id = None
        if event_type == 'TEST':
            # Dashboard "Send test event": proves the URL and auth work.
            result = 'test'
        elif event_type == 'TRANSFER':
            user_id, result = await _apply_transfer(db, event)
        else:
            user_id = await _find_user_id(db, [event.get('app_user_id'),
                                               event.get('original_app_user_id'),
                                               *(event.get('aliases') or [])])
            if not user_id:
                # Acknowledge so RevenueCat doesn't retry forever (e.g. an
                # anonymous $RCAnonymousID purchase), but log it.
                logger.error('RevenueCat %s for unknown app_user_id=%s', event_type, event.get('app_user_id'))
                result = 'unknown_user'
            elif event_type in RC_STATE_EVENTS:
                result = await _apply_to_user(db, user_id, event)
            else:
                result = 'ignored'
        if result == 'unknown_product':
            logger.error('RevenueCat %s with unknown product_id=%s entitlements=%s',
                         event_type, event.get('product_id'), event.get('entitlement_ids'))
        await db.rc_webhook_events.update_one(
            {'_id': event_id}, {'$set': {'status': 'done', 'result': result, 'user_id': user_id}})
    except Exception:
        # Let RevenueCat retry: forget the event so the retry is processed.
        await db.rc_webhook_events.delete_one({'_id': event_id})
        raise

    return {'success': True, 'event_type': event_type, 'result': result}


# ─── Server-side re-sync with the RevenueCat REST API ───────────────

class RevenueCatUnavailable(Exception):
    pass


def _fetch_subscriber(app_user_id: str) -> dict:
    import requests
    from urllib.parse import quote
    r = requests.get(
        f'{REVENUECAT_API_BASE}/v1/subscribers/{quote(app_user_id, safe="")}',
        headers={'Authorization': f'Bearer {REVENUECAT_SECRET_API_KEY}',
                 'Accept': 'application/json'},
        timeout=10,
    )
    if r.status_code != 200:
        raise RevenueCatUnavailable(f'status {r.status_code}')
    return (r.json() or {}).get('subscriber') or {}


def state_from_subscriber(subscriber: dict, now: Optional[float] = None) -> Optional[dict]:
    """$set for the user's subscription from a RevenueCat subscriber object
    (GET /v1/subscribers), or None when no paid entitlement is active."""
    now = time.time() if now is None else now
    ents = subscriber.get('entitlements') or {}
    best = None
    for ent_id, ent in ents.items():
        plan_id = REVENUECAT_ENTITLEMENT_TO_PLAN.get(ent_id)
        if not plan_id or not isinstance(ent, dict):
            continue
        expires = _iso(ent.get('expires_date'))
        grace = _iso(ent.get('grace_period_expires_date'))
        end = max([v for v in (expires, grace) if v] or [0])
        if end <= now:
            continue
        if best is None or (plan_id == 'premium' and best[0] != 'premium'):
            best = (plan_id, ent, expires, grace)
    if not best:
        return None
    plan_id, ent, expires, grace = best
    product_id = ent.get('product_identifier')
    info = product_info(product_id) or {}
    subs = subscriber.get('subscriptions') or {}
    s = subs.get(product_id) or subs.get(str(product_id or '').split(':', 1)[0]) or {}
    is_trial = str(s.get('period_type') or '').lower() == 'trial'
    upd = {
        'plan_id': plan_id,
        'status': 'grace_period' if (grace and expires and expires <= now) else
                  ('trialing' if is_trial else 'active'),
        'billing_period': info.get('billing_period'),
        'product_id': str(product_id).split(':', 1)[0] if product_id else None,
        'is_trial': is_trial,
        'current_period_start': _iso(ent.get('purchase_date')),
        'current_period_end': expires,
        'grace_period_end': grace,
        'billing_issue': bool(s.get('billing_issues_detected_at')),
        'cancel_at_period_end': bool(s.get('unsubscribe_detected_at')),
        'paused': False,
        'store': _store_key(s.get('store')),
        'rc_environment': 'SANDBOX' if s.get('is_sandbox') else 'PRODUCTION',
        'paid_source': 'revenuecat',
        'free_mode': False,
        'test_plan': False,
    }
    if s.get('store_transaction_id'):
        upd['rc_transaction_id'] = str(s['store_transaction_id'])
    return upd


async def sync_from_revenuecat(db: AsyncIOMotorDatabase, user_id: str) -> str:
    """Re-read the user's state from RevenueCat and store it. Result code."""
    subscriber = await asyncio.to_thread(_fetch_subscriber, user_id)
    sub = await get_user_subscription(db, user_id)
    upd = state_from_subscriber(subscriber)
    base = {'rc_last_synced_at': time.time(), 'rc_needs_sync': False,
            # REST is the current truth: older webhook retries are now stale.
            'rc_last_event_ms': int(time.time() * 1000), 'updated_at': time.time()}
    if subscriber.get('management_url'):
        base['management_url'] = subscriber['management_url']
    if upd:
        upd['rc_app_user_id'] = user_id
        upd.update(base)
        await db.subscriptions.update_one({'user_id': user_id}, {'$set': upd})
        return 'active'
    if sub.get('paid_source') == 'revenuecat':
        await db.subscriptions.update_one({'user_id': user_id}, {'$set': {**_free_reset('expired'), **base}})
        return 'expired'
    await db.subscriptions.update_one({'user_id': user_id}, {'$set': base})
    return 'none'


@subscription_router.post("/sync")
async def sync_subscription(
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    """Re-read the user's subscription from RevenueCat (after a purchase or
    a restore). Without REVENUECAT_SECRET_API_KEY it only returns the status."""
    db: AsyncIOMotorDatabase = request.app.state.db
    synced, result = False, 'not_configured'
    if REVENUECAT_SECRET_API_KEY:
        from security import enforce_rate_limit
        await enforce_rate_limit(db, 'rc_sync', user_id, limit=10, window_seconds=60)
        try:
            result = await sync_from_revenuecat(db, user_id)
            synced = True
        except Exception as e:  # noqa: BLE001
            logger.warning('RevenueCat sync failed: %s: %s', type(e).__name__, e)
            result = 'unavailable'
    sub = await get_user_subscription(db, user_id)
    usage = await get_usage_for_month(db, user_id, sub=sub)
    return {'success': True, 'synced': synced, 'result': result,
            'free_mode': FREE_MODE, 'subscription': status_payload(sub, usage)}


# Utility function to be used by other routes
async def enforce_feature_limit(db: AsyncIOMotorDatabase, user_id: str, feature: str) -> dict:
    """Check and enforce feature limits. Call this before executing premium features."""
    check = await check_feature_limit(db, user_id, feature)
    if not check['allowed']:
        return {
            'allowed': False,
            'error': msg('You have reached your monthly limit for {feature}. Upgrade to Premium for more.',
                         feature=feature.replace("_", " ")),
            'remaining': 0,
            'upgrade_required': True
        }
    return {'allowed': True, 'error': None, 'remaining': check['remaining']}


# ─── QA / Dev: Plan impersonation ────────────────────────────────────
# Lets us test free / premium (and the legacy Basic) UX without paying.
# Only when ALLOW_TEST_PLAN_SWITCH and FREE_MODE are both on; production
# refuses to start with ALLOW_TEST_PLAN_SWITCH.
class TestSetPlanRequest(BaseModel):
    plan_id: str = Field(..., pattern='^(free|pro|premium)$')


@subscription_router.post("/test-set-plan")
async def test_set_plan(
    request: Request,
    data: TestSetPlanRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not (ALLOW_TEST_PLAN_SWITCH and FREE_MODE):
        return {'success': False, 'error': msg('Plan impersonation is disabled.')}

    db: AsyncIOMotorDatabase = request.app.state.db
    await get_user_subscription(db, user_id)
    await db.subscriptions.update_one(
        {'user_id': user_id},
        {'$set': {
            'plan_id': data.plan_id,
            'status': 'active',
            'free_mode': True,
            'test_plan': True,            # opt out of FREE_MODE auto-elevate
            'current_period_start': time.time(),
            'current_period_end': None,
            'updated_at': time.time(),
        }}
    )
    plan = SUBSCRIPTION_PLANS.get(data.plan_id, SUBSCRIPTION_PLANS['free'])
    return {
        'success': True,
        'plan_id': data.plan_id,
        'plan_name': plan['name'],
        'message': msg('Test plan set to {plan}', plan=plan["name"]),
    }
