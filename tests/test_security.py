"""
Security hardening tests. They need a server started like production would
be, minus the real secrets:

    RESEND_API_KEY= DB_NAME=pastrology_test FREE_MODE=false \\
    RATE_LIMITS_ENABLED=true REVENUECAT_WEBHOOK_AUTH=test-rc-auth \\
    STRIPE_SECRET_KEY=sk_test_dummy \\
        venv/bin/uvicorn server:app --port 8002

    SECURITY_TESTS=1 REACT_APP_BACKEND_URL=http://localhost:8002 \\
        venv/bin/python -m pytest tests/test_security.py

Production-only behaviour (config validation, hidden docs) is tested by
importing the app in a subprocess with APP_ENV=production.
"""

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
import requests

from conftest import BASE_URL, register_and_verify

pytestmark = pytest.mark.skipif(
    os.environ.get("SECURITY_TESTS") != "1",
    reason="needs the hardened test server: set SECURITY_TESTS=1 (see module docstring)",
)

BACKEND = Path(__file__).resolve().parents[1]
RC_AUTH = "test-rc-auth"


def _email(prefix="sec"):
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


def _user(prefix="sec", password="strongpass123"):
    email = _email(prefix)
    data = register_and_verify(email, password, "Sec", "Test")
    assert data.get("success"), data
    return {"email": email, "password": password, "token": data["token"], "id": data["user"]["id"]}


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


# ─── Rate limiting ───────────────────────────────────────────────────

def test_login_is_rate_limited_per_email():
    email = _email("bruteforce")
    codes = [requests.post(f"{BASE_URL}/api/auth/login",
                           json={"email": email, "password": f"guess{i}xx"}).status_code
             for i in range(11)]
    assert codes[:10] == [401] * 10        # wrong password: 401 invalid_credentials (B3-04)
    assert codes[10] == 429                 # 11th try inside 10 minutes
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "x"})
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    body = r.json()
    assert body["success"] is False and body["code"] == "rate_limited"


def test_verification_code_guessing_is_rate_limited():
    email = _email("guess")
    requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "G", "last_name": "Uess", "email": email, "password": "strongpass123"})
    codes = [requests.post(f"{BASE_URL}/api/auth/verify-email",
                           json={"email": email, "code": f"{i:06d}"}).status_code
             for i in range(11)]
    assert codes[-1] == 429


def test_register_is_rate_limited_per_email():
    email = _email("bomb")   # repeated sign-ups = repeated emails to one inbox
    codes = [requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "B", "last_name": "Omb", "email": email, "password": "strongpass123",
    }).status_code for _ in range(6)]
    assert codes[:5] == [200] * 5 and codes[5] == 429


# ─── Passwords & tokens ──────────────────────────────────────────────

def test_short_passwords_are_rejected():
    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "S", "last_name": "Hort", "email": _email("short"), "password": "1234567"})
    assert r.status_code == 422


def test_new_password_hashes_use_600k_iterations(mongo_db):
    u = _user("hash")
    stored = mongo_db.users.find_one({"email": u["email"]})["password_hash"]
    algo, iters, salt, key = stored.split("$")
    assert algo == "pbkdf2_sha256" and int(iters) >= 600_000
    assert len(bytes.fromhex(salt)) == 32 and len(bytes.fromhex(key)) == 32


def test_legacy_password_hash_is_upgraded_on_login(mongo_db):
    import hashlib
    u = _user("legacy")
    salt = os.urandom(32)
    legacy = (salt + hashlib.pbkdf2_hmac("sha256", u["password"].encode(), salt, 100_000)).hex()
    mongo_db.users.update_one({"email": u["email"]}, {"$set": {"password_hash": legacy}})

    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": u["email"], "password": u["password"]}).json()
    assert r["success"], r
    upgraded = mongo_db.users.find_one({"email": u["email"]})["password_hash"]
    assert upgraded.startswith("pbkdf2_sha256$600000$")


def test_forged_and_tampered_tokens_are_rejected():
    u = _user("tok")
    h, p, s = u["token"].split(".")
    import base64
    payload = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    payload["sub"] = "someone-else"
    forged_p = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
    for bad in (f"{h}.{forged_p}.{s}", f"{h}.{p}.AAAA", "not.a.jwt", ""):
        r = requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(bad))
        assert r.status_code in (401, 403), bad


# ─── Plans & payments ────────────────────────────────────────────────

def _plan(token):
    return requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(token)).json()["credits"]["plan_id"]


def test_free_mode_premium_is_not_kept_after_free_mode_ends(mongo_db):
    """Users elevated while FREE_MODE was on must drop to free when it's off."""
    u = _user("freemode")
    mongo_db.subscriptions.update_one(
        {"user_id": u["id"]},
        {"$set": {"plan_id": "premium", "status": "active", "free_mode": True}},
        upsert=True)
    assert _plan(u["token"]) == "free"


def test_paid_plan_survives_and_expired_paid_plan_drops(mongo_db):
    u = _user("paid")
    mongo_db.subscriptions.update_one(
        {"user_id": u["id"]},
        {"$set": {"plan_id": "premium", "status": "active", "free_mode": True,
                  "paid_source": "revenuecat", "current_period_end": time.time() + 86400}},
        upsert=True)
    assert _plan(u["token"]) == "premium"

    mongo_db.subscriptions.update_one(
        {"user_id": u["id"]}, {"$set": {"current_period_end": time.time() - 3 * 86400}})
    assert _plan(u["token"]) == "free"


def test_users_cannot_switch_their_own_plan():
    u = _user("selfplan")
    r = requests.post(f"{BASE_URL}/api/subscription/test-set-plan",
                      headers=_auth(u["token"]), json={"plan_id": "premium"}).json()
    assert r["success"] is False
    assert _plan(u["token"]) == "free"


def test_unsigned_stripe_webhook_is_rejected():
    fake = {"type": "checkout.session.completed",
            "data": {"object": {"metadata": {"user_id": "x", "plan_id": "premium"},
                                "subscription": "sub_fake"}}}
    r = requests.post(f"{BASE_URL}/api/subscription/webhook", json=fake)
    assert r.status_code in (400, 503)


def test_revenuecat_webhook_requires_auth_and_grants_plan(mongo_db):
    u = _user("rc")
    event = {"event": {"type": "INITIAL_PURCHASE", "app_user_id": u["id"],
                       "entitlement_ids": ["premium"],
                       "purchased_at_ms": int(time.time() * 1000),
                       "expiration_at_ms": int((time.time() + 30 * 86400) * 1000)}}
    url = f"{BASE_URL}/api/subscription/revenuecat-webhook"
    assert requests.post(url, json=event).status_code == 401
    assert requests.post(url, json=event, headers={"Authorization": "wrong"}).status_code == 401

    assert requests.post(url, json=event, headers={"Authorization": RC_AUTH}).status_code == 200
    sub = mongo_db.subscriptions.find_one({"user_id": u["id"]})
    assert sub["paid_source"] == "revenuecat"
    assert _plan(u["token"]) == "premium"


# ─── Transport-level protections ─────────────────────────────────────

def test_security_headers():
    r = requests.get(f"{BASE_URL}/api/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]


def test_oversized_body_is_rejected():
    r = requests.post(f"{BASE_URL}/api/auth/login", data=b"x" * (1024 * 1024 + 1),
                      headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_cors_allows_app_origin_only():
    ok = requests.options(f"{BASE_URL}/api/auth/login", headers={
        "Origin": "capacitor://localhost", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "capacitor://localhost"
    assert "access-control-allow-credentials" not in ok.headers
    evil = requests.options(f"{BASE_URL}/api/auth/login", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert evil.headers.get("access-control-allow-origin") != "https://evil.example"


def test_leftover_status_endpoint_is_gone():
    assert requests.post(f"{BASE_URL}/api/status", json={"client_name": "x"}).status_code in (404, 405)
    assert requests.get(f"{BASE_URL}/api/status").status_code in (404, 405)


# ─── Production mode (subprocess, no server needed) ──────────────────

def _import_in_production(extra_env):
    env = {"PATH": os.environ.get("PATH", ""), "APP_ENV": "production",
           "MONGO_URL": "mongodb://localhost:27017", "DB_NAME": "pastrology_test",
           "JWT_SECRET": "x" * 48, "CORS_ORIGINS": "capacitor://localhost,https://localhost",
           "RESEND_API_KEY": "re_dummy", "SOURCE_URL": "https://github.com/example/source",
           **extra_env}
    code = ("import server, json; r = [getattr(x, \"path\", None) for x in server.app.routes]; "
            "print(json.dumps(r))")
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env,
                          capture_output=True, text=True, timeout=60)


def test_production_hides_api_docs():
    res = _import_in_production({})
    assert res.returncode == 0, res.stderr[-800:]
    routes = json.loads(res.stdout.strip().splitlines()[-1])
    assert "/docs" not in routes and "/openapi.json" not in routes and "/redoc" not in routes


@pytest.mark.parametrize("override,needle", [
    ({"JWT_SECRET": "short"}, "JWT_SECRET"),
    ({"CORS_ORIGINS": "*"}, "CORS_ORIGINS"),
    ({"RESEND_API_KEY": ""}, "RESEND_API_KEY"),
    ({"STRIPE_SECRET_KEY": "sk_live_x"}, "STRIPE_WEBHOOK_SECRET"),
    ({"ALLOW_TEST_PLAN_SWITCH": "true"}, "ALLOW_TEST_PLAN_SWITCH"),
    ({"RATE_LIMITS_ENABLED": "false"}, "RATE_LIMITS_ENABLED"),
    ({"SOURCE_URL": ""}, "SOURCE_URL"),
    ({"SOURCE_URL": "https://example.invalid/pet-astrology-backend"}, "SOURCE_URL"),
    ({"SOURCE_URL": "http://github.com/example/source"}, "SOURCE_URL"),
])
def test_production_refuses_unsafe_config(override, needle):
    res = _import_in_production(override)
    assert res.returncode != 0
    assert "Unsafe production configuration" in res.stderr and needle in res.stderr


def test_account_deletion_erases_all_user_data(mongo_db):
    u = _user("erase")
    # leave traces in every collection that holds user data
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "Erase Me", "birth_date": "1990-01-01", "birth_time": "10:00"})
    requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(u["token"]))
    requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                  json={"feature": "natal", "subject_key": "x"})
    mongo_db.readings.insert_one({"id": uuid.uuid4().hex, "user_id": u["id"], "created_at": time.time()})
    collections = ("users", "persons", "readings", "subscriptions", "daily_usage", "reading_passes")
    before = {c: mongo_db[c].count_documents({"user_id": u["id"]} if c != "users" else {"id": u["id"]})
              for c in collections}
    assert all(before[c] > 0 for c in collections), before

    # (deletion now requires the current password)
    assert requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                           json={"password": u["password"]}).json()["success"]
    after = {c: mongo_db[c].count_documents({"user_id": u["id"]} if c != "users" else {"id": u["id"]})
             for c in collections}
    assert all(v == 0 for v in after.values()), after


def test_forgot_password_is_rate_limited_per_email():
    email = _email("resetbomb")   # one inbox flooded with reset emails
    codes = [requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": email}).status_code
             for _ in range(6)]
    assert codes[:5] == [200] * 5 and codes[5] == 429


def test_reset_code_guessing_is_rate_limited():
    email = _email("resetguess")
    codes = [requests.post(f"{BASE_URL}/api/auth/reset-password",
                           json={"email": email, "code": f"{i:06d}", "new_password": "strongpass123"}).status_code
             for i in range(11)]
    assert codes[-1] == 429


def test_reset_code_is_stored_hashed(mongo_db):
    u = _user("hashedreset")
    r = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": u["email"]}).json()
    doc = mongo_db.users.find_one({"email": u["email"]})
    assert "reset_code" not in doc and len(doc["reset_code_hash"]) == 64
    assert r["dev_code"] not in str(doc)


def test_verify_email_never_logs_into_a_verified_account(new_verified_user):
    """Regression: /verify-email used to return a token for any verified
    account without checking the code (account takeover by email alone)."""
    u = new_verified_user(prefix="takeover")
    r = requests.post(f"{BASE_URL}/api/auth/verify-email",
                      json={"email": u["email"], "code": "000000"}).json()
    assert r["success"] is False and r.get("already_verified") is True
    assert "token" not in r and "user" not in r
