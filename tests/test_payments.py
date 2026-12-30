"""
Subscription / payment API tests: plans, status, the RevenueCat webhook
(every event type and the edge cases), the optional RevenueCat re-sync and
the web-only Stripe checkout validation.

They need a server with a throwaway database and a known webhook secret:

    # metered (FREE_MODE off) — most tests
    MONGO_URL=mongodb://localhost:27017 RESEND_API_KEY= DB_NAME=pastrology_pay \\
    FREE_MODE=false RATE_LIMITS_ENABLED=false REVENUECAT_WEBHOOK_AUTH=test-rc-auth \\
    STRIPE_SECRET_KEY=sk_test_dummy venv/bin/uvicorn server:app --port 8231

    PAYMENT_TESTS=1 REACT_APP_BACKEND_URL=http://localhost:8231 DB_NAME=pastrology_pay \\
        venv/bin/python -m pytest tests/test_payments.py

    # FREE_MODE on — the free-mode tests (others skip themselves)
    ... DB_NAME=pastrology_pay_free FREE_MODE=true ... --port 8232

    # RevenueCat REST re-sync against a local mock (the tests start the mock):
    ... DB_NAME=pastrology_pay_sync FREE_MODE=false REVENUECAT_SECRET_API_KEY=sk_mock \\
        REVENUECAT_API_BASE=http://127.0.0.1:8239 ... --port 8233
    PAYMENT_TESTS=1 RC_MOCK_PORT=8239 REACT_APP_BACKEND_URL=http://localhost:8233 ...
"""

import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
import requests

from conftest import BASE_URL, register_and_verify

pytestmark = pytest.mark.skipif(
    os.environ.get("PAYMENT_TESTS") != "1",
    reason="needs the payment test server: set PAYMENT_TESTS=1 (see module docstring)",
)

RC_AUTH = "test-rc-auth"
HOOK = f"{BASE_URL}/api/subscription/revenuecat-webhook"
DAY = 86400


def _server_free_mode():
    try:
        return requests.get(f"{BASE_URL}/api/subscription/plans", timeout=5).json()["free_mode"]
    except Exception:
        return None


FREE_MODE = _server_free_mode()
metered = pytest.mark.skipif(FREE_MODE is not False, reason="needs a server with FREE_MODE=false")
free_mode_only = pytest.mark.skipif(FREE_MODE is not True, reason="needs a server with FREE_MODE=true")
RC_MOCK_PORT = os.environ.get("RC_MOCK_PORT")
sync_mock = pytest.mark.skipif(not RC_MOCK_PORT, reason="needs RC_MOCK_PORT and a server pointed at the mock")


# ─── helpers ─────────────────────────────────────────────────────────

def _user(prefix="pay"):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    data = register_and_verify(email, "strongpass123", "Pay", "Test")
    assert data.get("success"), data
    return {"email": email, "token": data["token"], "id": data["user"]["id"]}


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _now_ms(offset_s=0):
    return int((time.time() + offset_s) * 1000)


def _event(etype, user_id, product="premium_yearly", expires_in=30 * DAY, ts=None, **extra):
    e = {
        "id": str(uuid.uuid4()),
        "type": etype,
        "app_user_id": user_id,
        "original_app_user_id": user_id,
        "aliases": [user_id],
        "product_id": product,
        "entitlement_ids": ["premium"],
        "period_type": "NORMAL",
        "purchased_at_ms": _now_ms(),
        "expiration_at_ms": _now_ms(expires_in) if expires_in is not None else None,
        "event_timestamp_ms": ts if ts is not None else _now_ms(),
        "environment": "SANDBOX",
        "store": "APP_STORE",
        "transaction_id": f"tx_{uuid.uuid4().hex[:10]}",
        "original_transaction_id": f"otx_{user_id[:8]}",
    }
    e.update(extra)
    return e


def _send(event, auth=RC_AUTH):
    headers = {"Authorization": auth} if auth is not None else {}
    r = requests.post(HOOK, json={"api_version": "1.0", "event": event}, headers=headers)
    return r


def _ok(event):
    r = _send(event)
    assert r.status_code == 200, r.text
    return r.json()["result"]


def _status(token):
    r = requests.get(f"{BASE_URL}/api/subscription/status", headers=_auth(token)).json()
    assert r["success"], r
    return r["subscription"]


def _credits(token):
    return requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(token)).json()["credits"]


def _consume(token, key):
    return requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(token),
                         json={"feature": "natal", "subject_key": key}).json()


# ─── plans ───────────────────────────────────────────────────────────

def test_plans_offer_only_free_and_premium():
    r = requests.get(f"{BASE_URL}/api/subscription/plans").json()
    ids = [p["id"] for p in r["plans"]]
    assert ids == ["free", "premium"]          # legacy 'pro' is hidden
    premium = r["plans"][1]
    prices = {p["billing_period"]: p for p in premium["prices"]}
    assert prices["monthly"]["product_id"] == "premium_monthly"
    assert prices["monthly"]["price"] == 599 and prices["monthly"]["trial_days"] == 0
    assert prices["yearly"]["product_id"] == "premium_yearly"
    assert prices["yearly"]["price"] == 3999 and prices["yearly"]["trial_days"] == 7
    assert premium["trial_days"] == 7 and premium["interval"] == "year"
    assert r["entitlement"] == "premium"
    assert premium["feature_keys"] and premium["limits"]["daily_credits"] == -1


# ─── auth & malformed requests ───────────────────────────────────────

def test_webhook_rejects_missing_or_wrong_auth():
    u = _user("rcauth")
    ev = _event("INITIAL_PURCHASE", u["id"])
    for bad in (None, "", "wrong", RC_AUTH + "x", RC_AUTH[:-1], "Bearer " + RC_AUTH, "wröng"):
        assert _send(ev, auth=bad).status_code == 401, bad
    if FREE_MODE is False:
        assert _status(u["token"])["plan_id"] == "free"


def test_webhook_rejects_bad_bodies():
    for body in (b"not json", b"[]", b'{"event": {}}', b'{"nothing": 1}'):
        r = requests.post(HOOK, data=body, headers={"Authorization": RC_AUTH,
                                                    "Content-Type": "application/json"})
        assert r.status_code == 400, body


def test_test_event_is_acknowledged_without_changes():
    r = _send({"id": str(uuid.uuid4()), "type": "TEST", "app_user_id": "rc-test-user",
               "event_timestamp_ms": _now_ms()})
    assert r.status_code == 200 and r.json()["result"] == "test"


def test_unknown_user_is_acknowledged():
    assert _ok(_event("INITIAL_PURCHASE", "$RCAnonymousID:" + uuid.uuid4().hex)) == "unknown_user"


# ─── purchases ───────────────────────────────────────────────────────

@metered
def test_trial_purchase_grants_premium_with_trial_details(mongo_db):
    u = _user("trial")
    assert _status(u["token"])["plan_id"] == "free"
    ev = _event("INITIAL_PURCHASE", u["id"], period_type="TRIAL", expires_in=7 * DAY)
    assert _ok(ev) == "granted"

    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["paid"] is True
    assert s["billing_period"] == "yearly" and s["product_id"] == "premium_yearly"
    assert s["is_trial"] is True and s["status"] == "trialing"
    assert s["will_renew"] is True and s["cancel_at_period_end"] is False
    assert abs(s["expires_at"] - ev["expiration_at_ms"] / 1000) < 1
    assert s["store"] == "app_store"
    assert s["management_url"] == "https://apps.apple.com/account/subscriptions"
    assert _credits(u["token"])["unlimited"] is True

    doc = mongo_db.subscriptions.find_one({"user_id": u["id"]})
    assert doc["rc_original_transaction_id"] == ev["original_transaction_id"]
    assert doc["rc_environment"] == "SANDBOX" and doc["paid_source"] == "revenuecat"
    stored = mongo_db.rc_webhook_events.find_one({"_id": ev["id"]})
    assert stored["status"] == "done" and stored["result"] == "granted"
    assert stored["user_id"] == u["id"] and stored["expires_at"]


@metered
def test_monthly_purchase():
    u = _user("monthly")
    assert _ok(_event("INITIAL_PURCHASE", u["id"], product="premium_monthly")) == "granted"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["billing_period"] == "monthly" and s["is_trial"] is False


@metered
def test_android_style_product_id_is_mapped():
    u = _user("android")
    assert _ok(_event("INITIAL_PURCHASE", u["id"], product="premium_monthly:monthly-base",
                      store="PLAY_STORE")) == "granted"
    s = _status(u["token"])
    assert s["billing_period"] == "monthly" and s["store"] == "play_store"
    assert s["management_url"].startswith("https://play.google.com/")


@metered
def test_duplicate_event_is_applied_once():
    u = _user("dup")
    ev = _event("INITIAL_PURCHASE", u["id"])
    assert _ok(ev) == "granted"
    assert _ok(ev) == "duplicate"
    # A retry with the same id can't be used to replay a different event either.
    assert _ok({**ev, "type": "EXPIRATION"}) == "duplicate"
    assert _status(u["token"])["plan_id"] == "premium"


@metered
def test_unknown_product_is_not_granted():
    u = _user("unknownprod")
    ev = _event("INITIAL_PURCHASE", u["id"], product="some_other_app_product", entitlement_ids=[])
    assert _ok(ev) == "unknown_product"
    assert _status(u["token"])["plan_id"] == "free"
    # Unknown product id but the premium entitlement → Premium (period unknown).
    ev2 = _event("INITIAL_PURCHASE", u["id"], product="premium_promo_2027", entitlement_ids=["premium"])
    assert _ok(ev2) == "granted"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["billing_period"] is None


@metered
def test_grant_with_past_expiry_is_ignored():
    u = _user("pastgrant")
    assert _ok(_event("RENEWAL", u["id"], expires_in=-60)) == "already_expired"
    assert _status(u["token"])["plan_id"] == "free"


@metered
def test_user_found_through_aliases():
    u = _user("alias")
    ev = _event("INITIAL_PURCHASE", u["id"])
    ev.update({"app_user_id": "$RCAnonymousID:abc", "original_app_user_id": "$RCAnonymousID:abc",
               "aliases": ["$RCAnonymousID:abc", u["id"]]})
    assert _ok(ev) == "granted"
    assert _status(u["token"])["plan_id"] == "premium"


# ─── renewals, trial conversion ──────────────────────────────────────

@metered
def test_trial_converts_to_paid(mongo_db):
    u = _user("convert")
    _ok(_event("INITIAL_PURCHASE", u["id"], period_type="TRIAL", expires_in=7 * DAY))
    assert _status(u["token"])["is_trial"] is True
    ren = _event("RENEWAL", u["id"], expires_in=365 * DAY, is_trial_conversion=True, renewal_number=1)
    assert _ok(ren) == "granted"
    s = _status(u["token"])
    assert s["is_trial"] is False and s["status"] == "active" and s["plan_id"] == "premium"
    assert abs(s["expires_at"] - ren["expiration_at_ms"] / 1000) < 1
    assert mongo_db.subscriptions.find_one({"user_id": u["id"]})["trial_converted_at"]


@metered
def test_out_of_order_renewal_after_expiration_is_ignored():
    u = _user("order")
    t0 = _now_ms(-3000)
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=t0))
    assert _ok(_event("EXPIRATION", u["id"], expires_in=-10, ts=t0 + 2000,
                      expiration_reason="UNSUBSCRIBE")) == "revoked"
    assert _status(u["token"])["plan_id"] == "free"
    # A late retry of an older RENEWAL must not bring Premium back.
    assert _ok(_event("RENEWAL", u["id"], ts=t0 + 1000)) == "stale"
    assert _status(u["token"])["plan_id"] == "free"
    # A real resubscription later does.
    assert _ok(_event("RENEWAL", u["id"], ts=_now_ms())) == "granted"
    assert _status(u["token"])["plan_id"] == "premium"


# ─── cancellation, expiry, refunds ───────────────────────────────────

@metered
def test_cancellation_keeps_access_until_expiry(mongo_db):
    u = _user("cancel")
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10)))
    assert _ok(_event("CANCELLATION", u["id"], cancel_reason="UNSUBSCRIBE")) == "cancel_at_period_end"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["will_renew"] is False and s["cancel_at_period_end"] is True
    assert _credits(u["token"])["unlimited"] is True

    # UNCANCELLATION turns renewal back on.
    assert _ok(_event("UNCANCELLATION", u["id"])) == "granted"
    assert _status(u["token"])["will_renew"] is True

    # Cancel again; once the period is over (no EXPIRATION webhook yet) the
    # plan drops straight away — no renewal grace for a cancelled plan.
    _ok(_event("CANCELLATION", u["id"], cancel_reason="UNSUBSCRIBE"))
    mongo_db.subscriptions.update_one({"user_id": u["id"]},
                                      {"$set": {"current_period_end": time.time() - 60}})
    s = _status(u["token"])
    assert s["plan_id"] == "free" and s["status"] == "expired"


@metered
def test_renewing_plan_gets_grace_for_late_renewal_webhook(mongo_db):
    u = _user("lategrace")
    _ok(_event("INITIAL_PURCHASE", u["id"]))
    mongo_db.subscriptions.update_one({"user_id": u["id"]},
                                      {"$set": {"current_period_end": time.time() - 3600}})
    assert _status(u["token"])["plan_id"] == "premium"      # within 24 h
    mongo_db.subscriptions.update_one({"user_id": u["id"]},
                                      {"$set": {"current_period_end": time.time() - 2 * DAY}})
    assert _status(u["token"])["plan_id"] == "free"


@metered
def test_expiration_downgrades_and_free_limits_apply():
    u = _user("expire")
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10)))
    assert all(_consume(u["token"], f"p{i}")["allowed"] for i in range(4))   # unlimited
    assert _ok(_event("EXPIRATION", u["id"], expires_in=-1, expiration_reason="UNSUBSCRIBE")) == "revoked"
    s = _status(u["token"])
    assert s["plan_id"] == "free" and s["paid"] is False and s["expires_at"] is None
    c = _credits(u["token"])
    assert c["plan_id"] == "free" and c["unlimited"] is False and c["daily_credits"] == 2
    # 4 readings were recorded today while unlimited (not charged); the free
    # plan now allows 2 charged readings, then it is out of credits.
    results = [_consume(u["token"], f"free{i}") for i in range(3)]
    assert [r["allowed"] for r in results] == [True, True, False]
    assert results[2]["reason"] == "out_of_credits"


@metered
def test_refund_revokes_immediately():
    u = _user("refund")
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10)))
    assert _ok(_event("CANCELLATION", u["id"], cancel_reason="CUSTOMER_SUPPORT",
                      price=-39.99)) == "revoked"
    s = _status(u["token"])
    assert s["plan_id"] == "free" and s["status"] == "refunded"
    # Refund reversed → Premium again until the period end.
    assert _ok(_event("REFUND_REVERSED", u["id"])) == "granted"
    assert _status(u["token"])["plan_id"] == "premium"


@metered
def test_billing_issue_grace_period(mongo_db):
    u = _user("billing")
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10), expires_in=60))
    grace_end = _now_ms(6 * DAY)
    assert _ok(_event("BILLING_ISSUE", u["id"], expires_in=60,
                      grace_period_expiration_at_ms=grace_end)) == "billing_issue"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["billing_issue"] is True and s["status"] == "grace_period"
    assert abs(s["grace_period_end"] - grace_end / 1000) < 1
    # Period over, still inside the grace period → access continues.
    mongo_db.subscriptions.update_one({"user_id": u["id"]},
                                      {"$set": {"current_period_end": time.time() - 3 * DAY}})
    assert _status(u["token"])["plan_id"] == "premium"
    # Payment recovered → RENEWAL clears the billing issue.
    assert _ok(_event("RENEWAL", u["id"])) == "granted"
    s = _status(u["token"])
    assert s["billing_issue"] is False and s["grace_period_end"] is None
    # Another failure without recovery ends in EXPIRATION.
    _ok(_event("BILLING_ISSUE", u["id"], grace_period_expiration_at_ms=None))
    assert _ok(_event("EXPIRATION", u["id"], expires_in=-1, expiration_reason="BILLING_ERROR")) == "revoked"
    assert _status(u["token"])["plan_id"] == "free"


@metered
def test_billing_issue_for_free_user_changes_nothing():
    u = _user("billingfree")
    assert _ok(_event("BILLING_ISSUE", u["id"], grace_period_expiration_at_ms=_now_ms(DAY))) == "not_subscribed"
    assert _status(u["token"])["plan_id"] == "free"


@metered
def test_subscription_paused_keeps_access_until_period_end():
    u = _user("paused")
    _ok(_event("INITIAL_PURCHASE", u["id"], store="PLAY_STORE", ts=_now_ms(-10)))
    assert _ok(_event("SUBSCRIPTION_PAUSED", u["id"], store="PLAY_STORE",
                      auto_resume_at_ms=_now_ms(60 * DAY))) == "paused_at_period_end"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["will_renew"] is False


@metered
def test_product_change_monthly_to_yearly():
    u = _user("change")
    _ok(_event("INITIAL_PURCHASE", u["id"], product="premium_monthly", ts=_now_ms(-10)))
    assert _ok(_event("PRODUCT_CHANGE", u["id"], product="premium_monthly",
                      new_product_id="premium_yearly")) == "product_change_pending"
    s = _status(u["token"])
    assert s["billing_period"] == "monthly" and s["pending_billing_period"] == "yearly"
    assert s["plan_id"] == "premium"
    # Takes effect at the next renewal, which carries the new product.
    assert _ok(_event("RENEWAL", u["id"], product="premium_yearly", expires_in=365 * DAY)) == "granted"
    s = _status(u["token"])
    assert s["billing_period"] == "yearly" and s["pending_billing_period"] is None


@metered
def test_temporary_entitlement_grant():
    u = _user("tempgrant")
    ev = {"id": str(uuid.uuid4()), "type": "TEMPORARY_ENTITLEMENT_GRANT", "app_user_id": u["id"],
          "store": "APP_STORE", "event_timestamp_ms": _now_ms()}
    assert _ok(ev) == "granted"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["expires_at"] - time.time() <= DAY + 5


@metered
def test_subscription_extended_moves_expiry():
    u = _user("extended")
    _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10)))
    ev = _event("SUBSCRIPTION_EXTENDED", u["id"], expires_in=60 * DAY)
    assert _ok(ev) == "granted"
    assert abs(_status(u["token"])["expires_at"] - ev["expiration_at_ms"] / 1000) < 1


@metered
def test_informational_events_are_ignored():
    u = _user("info")
    for etype in ("NON_RENEWING_PURCHASE", "SUBSCRIBER_ALIAS", "PRICE_INCREASE_CONSENT_REQUIRED",
                  "EXPERIMENT_ENROLLMENT", "INVOICE_ISSUANCE"):
        assert _ok(_event(etype, u["id"])) == "ignored", etype
    assert _status(u["token"])["plan_id"] == "free"


# ─── transfers ───────────────────────────────────────────────────────

@metered
def test_transfer_moves_premium_to_the_new_account():
    a, b = _user("xfera"), _user("xferb")
    _ok(_event("INITIAL_PURCHASE", a["id"], ts=_now_ms(-10)))
    ev = {"id": str(uuid.uuid4()), "type": "TRANSFER", "transferred_from": [a["id"]],
          "transferred_to": [b["id"]], "store": "APP_STORE", "environment": "SANDBOX",
          "event_timestamp_ms": _now_ms()}
    assert _ok(ev) == "transferred"
    assert _status(a["token"])["plan_id"] == "free"
    sb = _status(b["token"])
    assert sb["plan_id"] == "premium" and sb["billing_period"] == "yearly"


@metered
def test_transfer_to_unknown_account_revokes_the_old_owner():
    a = _user("xferout")
    _ok(_event("INITIAL_PURCHASE", a["id"], ts=_now_ms(-10)))
    ev = {"id": str(uuid.uuid4()), "type": "TRANSFER", "transferred_from": [a["id"]],
          "transferred_to": ["$RCAnonymousID:" + uuid.uuid4().hex], "event_timestamp_ms": _now_ms()}
    assert _ok(ev) == "unknown_user"
    assert _status(a["token"])["plan_id"] == "free"


@metered
def test_transfer_without_known_state_is_flagged_for_sync(mongo_db):
    b = _user("xfernostate")
    ev = {"id": str(uuid.uuid4()), "type": "TRANSFER", "transferred_from": ["$RCAnonymousID:x"],
          "transferred_to": [b["id"]], "event_timestamp_ms": _now_ms()}
    result = _ok(ev)
    if os.environ.get("RC_MOCK_PORT"):
        assert result in ("synced", "needs_sync")
    else:
        assert result == "needs_sync"
        assert mongo_db.subscriptions.find_one({"user_id": b["id"]})["rc_needs_sync"] is True
        assert _status(b["token"])["plan_id"] == "free"


# ─── other payment sources ───────────────────────────────────────────

@metered
def test_revenuecat_expiry_does_not_touch_a_stripe_subscription(mongo_db):
    u = _user("stripeowned")
    _status(u["token"])
    mongo_db.subscriptions.update_one({"user_id": u["id"]}, {"$set": {
        "plan_id": "premium", "paid_source": "stripe", "status": "active",
        "current_period_end": time.time() + 30 * DAY}})
    assert _ok(_event("EXPIRATION", u["id"], expires_in=-1)) == "not_revenuecat"
    assert _status(u["token"])["plan_id"] == "premium"


@metered
def test_legacy_pro_rows_keep_their_limits(mongo_db):
    u = _user("legacy")
    _status(u["token"])
    mongo_db.subscriptions.update_one({"user_id": u["id"]}, {"$set": {
        "plan_id": "pro", "paid_source": "revenuecat", "status": "active",
        "current_period_end": time.time() + 30 * DAY}})
    s = _status(u["token"])
    assert s["plan_id"] == "pro" and s["legacy_plan"] is True
    assert _credits(u["token"])["daily_credits"] == 10


# ─── sync (RevenueCat REST) ──────────────────────────────────────────

def test_sync_without_secret_key_returns_status():
    if RC_MOCK_PORT:
        pytest.skip("server has a RevenueCat key")
    u = _user("syncoff")
    r = requests.post(f"{BASE_URL}/api/subscription/sync", headers=_auth(u["token"])).json()
    assert r["success"] is True and r["synced"] is False and r["result"] == "not_configured"
    assert r["subscription"]["plan_id"] in ("free", "premium")


def test_sync_requires_login():
    assert requests.post(f"{BASE_URL}/api/subscription/sync").status_code in (401, 403)


MOCK_SUBSCRIBERS = {}


class _MockRC(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        uid = self.path.rsplit("/", 1)[-1]
        ok = self.headers.get("Authorization") == "Bearer sk_mock"
        body = MOCK_SUBSCRIBERS.get(uid)
        code = 200 if ok and body is not None else (401 if not ok else 500)
        data = json.dumps({"subscriber": body} if code == 200 else {"code": code}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def rc_mock():
    srv = HTTPServer(("127.0.0.1", int(RC_MOCK_PORT)), _MockRC)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield MOCK_SUBSCRIBERS
    srv.shutdown()


def _iso(offset_s):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + offset_s))


@sync_mock
@metered
def test_sync_reads_state_from_revenuecat(rc_mock):
    u = _user("syncon")
    rc_mock[u["id"]] = {
        "original_app_user_id": u["id"],
        "management_url": "https://apps.apple.com/account/subscriptions",
        "entitlements": {"premium": {"expires_date": _iso(7 * DAY), "grace_period_expires_date": None,
                                     "product_identifier": "premium_yearly", "purchase_date": _iso(0)}},
        "subscriptions": {"premium_yearly": {"expires_date": _iso(7 * DAY), "period_type": "trial",
                                             "store": "app_store", "is_sandbox": True,
                                             "unsubscribe_detected_at": None,
                                             "billing_issues_detected_at": None}},
    }
    r = requests.post(f"{BASE_URL}/api/subscription/sync", headers=_auth(u["token"])).json()
    assert r["synced"] is True and r["result"] == "active"
    s = r["subscription"]
    assert s["plan_id"] == "premium" and s["is_trial"] is True and s["billing_period"] == "yearly"
    assert s["management_url"] == "https://apps.apple.com/account/subscriptions"

    # An older webhook retry arriving after the sync is stale.
    assert _ok(_event("EXPIRATION", u["id"], ts=_now_ms(-60))) == "stale"
    assert _status(u["token"])["plan_id"] == "premium"

    # Entitlement gone at RevenueCat → sync drops to Free.
    rc_mock[u["id"]] = {"entitlements": {}, "subscriptions": {}}
    r = requests.post(f"{BASE_URL}/api/subscription/sync", headers=_auth(u["token"])).json()
    assert r["result"] == "expired" and r["subscription"]["plan_id"] == "free"


@sync_mock
@metered
def test_sync_when_revenuecat_fails_keeps_state(rc_mock):
    u = _user("syncfail")
    _ok(_event("INITIAL_PURCHASE", u["id"]))
    rc_mock.pop(u["id"], None)         # mock answers 500
    r = requests.post(f"{BASE_URL}/api/subscription/sync", headers=_auth(u["token"])).json()
    assert r["synced"] is False and r["result"] == "unavailable"
    assert r["subscription"]["plan_id"] == "premium"


# ─── Stripe checkout (web only) ──────────────────────────────────────

def test_checkout_validates_plan_and_period():
    u = _user("checkout")
    url = f"{BASE_URL}/api/subscription/checkout"
    base = {"success_url": "https://x.example/s", "cancel_url": "https://x.example/c"}
    for bad in ({"plan_id": "pro", "billing_period": "monthly"},
                {"plan_id": "premium", "billing_period": "weekly"}):
        assert requests.post(url, headers=_auth(u["token"]), json={**base, **bad}).status_code == 422
    for period in ("monthly", "yearly", "annual"):
        r = requests.post(url, headers=_auth(u["token"]),
                          json={**base, "plan_id": "premium", "billing_period": period}).json()
        assert r["success"] is False
        if FREE_MODE:
            assert r["free_mode"] is True
        else:
            # No Stripe price ids configured on the test server.
            assert "not configured" in r["error"]


# ─── FREE_MODE on ────────────────────────────────────────────────────

@free_mode_only
def test_free_mode_everyone_is_premium_and_purchases_are_recorded(mongo_db):
    u = _user("fm")
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["paid"] is False and s["free_mode"] is True
    assert s["will_renew"] is False and s["expires_at"] is None
    assert _credits(u["token"])["unlimited"] is True

    assert _ok(_event("INITIAL_PURCHASE", u["id"], ts=_now_ms(-10))) == "granted"
    s = _status(u["token"])
    assert s["paid"] is True and s["billing_period"] == "yearly"
    doc = mongo_db.subscriptions.find_one({"user_id": u["id"]})
    assert doc["paid_source"] == "revenuecat" and doc["free_mode"] is False

    # Expiry in FREE_MODE: still Premium for free, but no longer a purchase,
    # so it will drop to Free once FREE_MODE is switched off.
    assert _ok(_event("EXPIRATION", u["id"], expires_in=-1)) == "revoked"
    s = _status(u["token"])
    assert s["plan_id"] == "premium" and s["paid"] is False
    doc = mongo_db.subscriptions.find_one({"user_id": u["id"]})
    assert doc["paid_source"] is None and doc["free_mode"] is True


# ─── account deletion ────────────────────────────────────────────────

@metered
def test_account_deletion_erases_webhook_events(mongo_db):
    u = _user("erasepay")
    ev = _event("INITIAL_PURCHASE", u["id"])
    _ok(ev)
    assert mongo_db.rc_webhook_events.count_documents({"user_id": u["id"]}) == 1
    assert requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                           json={"password": "strongpass123"}).json()["success"]
    assert mongo_db.rc_webhook_events.count_documents(
        {"$or": [{"user_id": u["id"]}, {"app_user_id": u["id"]}]}) == 0
    assert mongo_db.subscriptions.count_documents({"user_id": u["id"]}) == 0
