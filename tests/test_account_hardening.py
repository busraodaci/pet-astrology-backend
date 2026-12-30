"""
Account and platform hardening (email change, pre-registration hijack,
reading-pass subject binding, timezone errors, input validation, account
deletion, data export, first-screen concurrency, Oracle idempotency).

Runs against either test server (see conftest.py). Tests that need the Free
plan (metered credits) skip on a FREE_MODE=true server; rate-limit tests need
SECURITY_TESTS=1 and a server with RATE_LIMITS_ENABLED=true.
"""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from conftest import BASE_URL, mint_reading_pass, register_and_verify

NATAL_A = {"birth_date": "1990-06-15", "birth_time": "14:30",
           "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3}
NATAL_B = {"birth_date": "1985-01-20", "birth_time": "08:00",
           "latitude": 40.0, "longitude": 29.0, "timezone_offset": 2}
TR = {"Accept-Language": "tr"}


def _email(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


def _auth(token, **extra):
    return {"Authorization": f"Bearer {token}", **extra}


def _user(prefix="hard", password="hardpass123"):
    email = _email(prefix)
    data = register_and_verify(email, password, "Hard", "Test")
    assert data.get("success"), data
    return {"email": email, "password": password, "token": data["token"], "id": data["user"]["id"]}


def _register(email, password, first="Reg", last="User"):
    return requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": first, "last_name": last, "email": email, "password": password}).json()


def _login(email, password):
    return requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}).json()


def _unlimited(token):
    r = requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(token)).json()
    return r["credits"]["unlimited"]


# ─── 1. Email change needs a code sent to the new address ─────────────

def test_profile_update_refuses_a_changed_email_but_keeps_other_fields():
    u = _user("pemail")
    r = requests.put(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"], **TR),
                     json={"first_name": "Yeni", "email": _email("other")}).json()
    assert r["success"] is False and r["code"] == "email_change_requires_verification"
    assert "E-posta" in r["error"]                       # localized
    # The app sends the whole form: the unchanged email is fine
    r = requests.put(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"]),
                     json={"first_name": "Yeni", "email": u["email"].upper()}).json()
    assert r["success"] and r["user"]["first_name"] == "Yeni" and r["user"]["email"] == u["email"]


def test_email_change_flow():
    u = _user("chg")
    new = _email("chgnew")
    url = f"{BASE_URL}/api/auth/change-email"

    wrong = requests.post(f"{url}/request", headers=_auth(u["token"]),
                          json={"new_email": new, "password": "nope-nope"}).json()
    assert wrong["success"] is False
    same = requests.post(f"{url}/request", headers=_auth(u["token"]),
                         json={"new_email": u["email"], "password": u["password"]}).json()
    assert same["success"] is False
    taken = requests.post(f"{url}/request", headers=_auth(u["token"]),
                          json={"new_email": _user("taken")["email"], "password": u["password"]}).json()
    assert taken["success"] is False

    req = requests.post(f"{url}/request", headers=_auth(u["token"]),
                        json={"new_email": new, "password": u["password"]}).json()
    assert req["success"] and req["new_email"] == new and req.get("dev_code")
    again = requests.post(f"{url}/request", headers=_auth(u["token"]),
                          json={"new_email": new, "password": u["password"]}).json()
    assert again["success"] is False and "cooldown_seconds" in again

    # Nothing changes until the code is confirmed
    assert _login(u["email"], u["password"])["success"]
    bad = requests.post(f"{url}/confirm", headers=_auth(u["token"]),
                        json={"code": "000000" if req["dev_code"] != "000000" else "111111"}).json()
    assert bad["success"] is False

    ok = requests.post(f"{url}/confirm", headers=_auth(u["token"]), json={"code": req["dev_code"]}).json()
    assert ok["success"] and ok["token"] and ok["user"]["email"] == new
    # Old sessions are signed out, the new token works
    assert requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"])).status_code == 401
    assert requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(ok["token"])).status_code == 200
    assert _login(new, u["password"])["success"]
    assert _login(u["email"], u["password"])["success"] is False
    # The code is single-use
    reuse = requests.post(f"{url}/confirm", headers=_auth(ok["token"]), json={"code": req["dev_code"]}).json()
    assert reuse["success"] is False


def test_email_change_code_attempts_are_capped(mongo_db):
    u = _user("chgcap")
    req = requests.post(f"{BASE_URL}/api/auth/change-email/request", headers=_auth(u["token"]),
                        json={"new_email": _email("chgcapnew"), "password": u["password"]}).json()
    wrong = "000000" if req["dev_code"] != "000000" else "111111"
    for _ in range(6):
        requests.post(f"{BASE_URL}/api/auth/change-email/confirm", headers=_auth(u["token"]),
                      json={"code": wrong})
    r = requests.post(f"{BASE_URL}/api/auth/change-email/confirm", headers=_auth(u["token"]),
                      json={"code": req["dev_code"]}).json()
    assert r["success"] is False and r.get("requires_resend") is True
    doc = mongo_db.users.find_one({"id": u["id"]})
    assert req["dev_code"] not in str(doc.get("email_change"))     # stored hashed


# ─── 2. Pre-registration hijack ───────────────────────────────────────

def test_reregistering_an_unverified_email_binds_the_password_to_the_code(mongo_db):
    email = _email("hijack")
    attacker = _register(email, "attacker-pass-1")
    assert attacker["success"]
    hash_before = mongo_db.users.find_one({"email": email})["password_hash"]

    victim = _register(email, "victim-pass-1")
    assert victim["success"] and victim["dev_code"]
    # Re-registering doesn't overwrite the account password
    assert mongo_db.users.find_one({"email": email})["password_hash"] == hash_before

    # The inbox owner verifies with the code of THEIR registration (and the
    # password typed with it: current app, see R2-01)
    v = requests.post(f"{BASE_URL}/api/auth/verify-email",
                      json={"email": email, "code": victim["dev_code"], "password": "victim-pass-1"}).json()
    assert v["success"], v
    assert _login(email, "victim-pass-1")["success"]
    assert _login(email, "attacker-pass-1")["success"] is False
    doc = mongo_db.users.find_one({"email": email})
    assert "pending_registrations" not in doc and "verification_code" not in doc


def test_each_pending_registration_keeps_its_own_code():
    email = _email("hijack2")
    first = _register(email, "first-pass-11")
    second = _register(email, "second-pass-22")
    assert first["dev_code"] and second["dev_code"]
    # The first registrant's code still works and sets THEIR password
    v = requests.post(f"{BASE_URL}/api/auth/verify-email",
                      json={"email": email, "code": first["dev_code"], "password": "first-pass-11"}).json()
    assert v["success"], v
    assert _login(email, "first-pass-11")["success"]
    assert _login(email, "second-pass-22")["success"] is False


def test_unverified_login_with_a_pending_password_resends_a_code():
    email = _email("pendlogin")
    _register(email, "first-pass-11")
    _register(email, "second-pass-22")
    r = _login(email, "second-pass-22")
    assert r["success"] is False and r.get("requires_verification") is True
    assert _login(email, "wrong-pass-33").get("requires_verification") is None


def test_verification_codes_are_stored_hashed(mongo_db):
    email = _email("hashedver")
    reg = _register(email, "hashed-pass-1")
    doc = mongo_db.users.find_one({"email": email})
    assert reg["dev_code"] not in str(doc)
    assert len(doc["pending_registrations"][0]["code_hash"]) == 64


# ─── 3. Reading passes are bound to a subject ────────────────────────

def _post(path, body, p, headers=None):
    return requests.post(f"{BASE_URL}{path}", headers={"X-Reading-Pass": p, **(headers or {})}, json=body)


def test_pass_is_bound_to_one_chart():
    u = _user("subj")
    p = mint_reading_pass(u["token"], "natal")
    a = _post("/api/astrology/natal-chart", NATAL_A, p)
    assert a.status_code == 200 and a.json()["success"]
    # Same chart again: fine (re-renders)
    assert _post("/api/astrology/natal-chart", NATAL_A, p).status_code == 200
    # Another chart with the same pass: refused
    b = _post("/api/astrology/natal-chart", NATAL_B, p)
    assert b.status_code == 402 and b.json()["code"] == "reading_pass_subject_mismatch"
    assert b.json()["error"]
    # The interpretations of THIS chart work (also in the web app's lowercase shape)...
    chart = a.json()["chart"]
    assert _post("/api/astrology/natal-interpretations", {"natal": chart}, p).json()["success"]
    lower = {"planets": {k.lower().replace(" ", "_"): {"longitude": v["longitude"], "sign": v["sign"]}
                         for k, v in chart["planets"].items()}}
    assert _post("/api/astrology/natal-interpretations", {"natal": lower}, p).status_code == 200
    # ...but not another chart's
    other = dict(chart, planets={**chart["planets"], "Sun": {**chart["planets"]["Sun"], "longitude": 10.0}})
    r = _post("/api/astrology/natal-interpretations", {"natal": other}, p)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_subject_mismatch"


def test_transit_reading_chain_works_with_one_pass():
    u = _user("chain")
    p = mint_reading_pass(u["token"], "transit")
    chart = _post("/api/astrology/natal-chart", NATAL_A, p).json()["chart"]
    t = _post("/api/astrology/transit-chart", {"natal": chart, "annotate": False}, p)
    assert t.status_code == 200 and t.json()["success"]


def test_pass_of_another_user_is_refused_when_signed_in():
    a, b = _user("owner"), _user("thief")
    p = mint_reading_pass(a["token"], "natal")
    r = _post("/api/astrology/natal-chart", NATAL_A, p, headers=_auth(b["token"]))
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_invalid"
    assert _post("/api/astrology/natal-chart", NATAL_A, p, headers=_auth(a["token"])).status_code == 200


def test_quick_oracle_pass_only_opens_the_single_card():
    u = _user("oracleq")
    p = mint_reading_pass(u["token"], "oracle_quick")
    r = _post("/api/oracle/draw", {"spread": "three_card", "question": "x"}, p)
    assert r.status_code == 402
    q = mint_reading_pass(u["token"], "oracle_quick")
    body = {"spread": "single", "mode": "random"}
    assert _post("/api/oracle/draw", body, q).status_code == 200
    assert _post("/api/oracle/draw", body, q).status_code == 200     # one retry
    assert _post("/api/oracle/draw", body, q).status_code == 402     # not a free card stream
    s = mint_reading_pass(u["token"], "oracle_spread")
    assert _post("/api/oracle/draw", {"spread": "three_card", "question": "x"}, s).status_code == 200


def test_reopening_a_paid_reading_only_reopens_that_chart():
    u = _user("reopen")
    if _unlimited(u["token"]):
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    first = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                          json={"feature": "natal", "subject_key": "p1"}).json()
    assert first["charged"] is True
    assert _post("/api/astrology/natal-chart", NATAL_A, first["reading_pass"]).status_code == 200
    again = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                          json={"feature": "natal", "subject_key": "p1"}).json()
    assert again["reason"] == "already_unlocked" and again["charged"] is False
    # The free re-open shows the same chart...
    assert _post("/api/astrology/natal-chart", NATAL_A, again["reading_pass"]).status_code == 200
    # ...but can't be turned into a free reading of another chart
    r = _post("/api/astrology/natal-chart", NATAL_B, again["reading_pass"])
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_subject_mismatch"


# ─── 4/6. Timezone endpoint: JSON errors with a status ───────────────

def test_timezone_errors_are_json_with_status():
    ok = requests.post(f"{BASE_URL}/api/astrology/timezone",
                       json={"latitude": 41.01, "longitude": 28.97, "date": "1990-06-15"})
    assert ok.status_code == 200 and ok.json()["timezone"] == "UTC+3"
    bad = requests.post(f"{BASE_URL}/api/astrology/timezone", headers=TR,
                        json={"latitude": 41.01, "longitude": 28.97, "date": "not-a-date"})
    assert bad.status_code == 422
    body = bad.json()
    assert body["success"] is False and "not-a-date" not in body["error"] and "isoformat" not in body["error"]
    far = requests.post(f"{BASE_URL}/api/astrology/timezone",
                        json={"latitude": 123, "longitude": 28.97, "date": "1990-06-15"})
    assert far.status_code == 422


def test_reading_errors_hide_exception_text():
    u = _user("errtext")
    p = mint_reading_pass(u["token"], "natal")
    r = _post("/api/astrology/natal-chart", {**NATAL_A, "birth_date": "1990-13-45"}, p).json()
    assert r["success"] is False
    assert "month" not in r["error"] and "1990-13-45" not in r["error"]


# ─── 7. Input validation ──────────────────────────────────────────────

@pytest.mark.parametrize("bad", [
    {"birth_lat": 91}, {"birth_lon": -181}, {"birth_date": "2023-02-30"},
    {"birth_date": "15/06/1990"}, {"birth_time": "25:00"}, {"timezone_offset": 15},
    {"breed": "x" * 101}, {"birth_location_name": "x" * 201}, {"timezone": "x" * 65},
])
def test_person_input_is_validated(bad):
    u = _user("pval")
    r = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"], **TR),
                      json={"name": "Val", **bad})
    assert r.status_code == 422
    body = r.json()
    assert body["success"] is False and body["error"] and "detail" in body
    assert "bilgiler" in body["error"]       # localized


def test_person_messages_are_localized():
    u = _user("ploc")
    r = requests.get(f"{BASE_URL}/api/persons/{uuid.uuid4()}", headers=_auth(u["token"], **TR)).json()
    assert r["success"] is False and r["error"] == "Kişi bulunamadı"
    ok = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]),
                       json={"name": "Okay", "birth_date": "1990-06-15", "birth_time": "14:30",
                             "birth_lat": 41.01, "birth_lon": 28.97}).json()
    assert ok["success"] and ok["person"]["timezone"] == "UTC+3"      # computed off the event loop


@pytest.mark.parametrize("bad", [
    {"phone": "1" * 31}, {"first_name": "x" * 101},
    {"preferences": {f"k{i}": i for i in range(31)}},
    {"preferences": {"nested": {"a": 1}}}, {"preferences": {"long": "x" * 201}},
])
def test_profile_input_is_validated(bad):
    u = _user("prval")
    r = requests.put(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"]), json=bad)
    assert r.status_code == 422 and r.json()["success"] is False


# ─── 8. Account deletion ──────────────────────────────────────────────

def test_account_deletion_requires_the_password(mongo_db):
    u = _user("del")
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={"name": "Del"})
    # A current build (X-App-Version) must send the password; the header-less
    # legacy exception is covered in test_round4_api.py (F2).
    none = requests.delete(f"{BASE_URL}/api/auth/account",
                           headers={**_auth(u["token"], **TR), "X-App-Version": "1.0"}).json()
    assert none["success"] is False and none["code"] == "password_required" and "şifreni" in none["error"]
    wrong = requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                            json={"password": "wrong-wrong"}).json()
    assert wrong["success"] is False and wrong["code"] == "password_incorrect"
    assert mongo_db.users.count_documents({"id": u["id"]}) == 1

    ok = requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                         json={"password": u["password"]}).json()
    assert ok["success"]
    assert mongo_db.users.count_documents({"id": u["id"]}) == 0
    assert mongo_db.persons.count_documents({"user_id": u["id"]}) == 0


def test_account_deletion_erases_rate_limit_counters(mongo_db):
    if os.environ.get("SECURITY_TESTS") != "1":
        pytest.skip("needs a server with rate limits on (SECURITY_TESTS=1)")
    # The counter hash is keyed with the server secret (B3-11): same .env as the server.
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    from security import _hash_key
    u = _user("delrl")
    _login(u["email"], u["password"])          # creates login_email counter
    key = _hash_key(u["email"])
    assert mongo_db.rate_limits.count_documents({"_id": {"$regex": f":{key}:"}}) > 0
    assert requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                           json={"password": u["password"]}).json()["success"]
    assert mongo_db.rate_limits.count_documents({"_id": {"$regex": f":{key}:"}}) == 0


# ─── 10. Data export ──────────────────────────────────────────────────

def test_export_contains_own_data_and_no_secrets(mongo_db):
    u = _user("export")
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]),
                  json={"name": "Exported Pet", "chart_type": "pet", "pet_type": "cat"})
    mongo_db.readings.insert_one({"id": uuid.uuid4().hex, "user_id": u["id"], "question": "q?",
                                  "created_at": 1.0})
    other = _user("exportother")
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(other["token"]), json={"name": "Not Mine"})

    r = requests.get(f"{BASE_URL}/api/auth/export", headers=_auth(u["token"]))
    assert r.status_code == 200
    data = r.json()
    assert data["success"] and data["user"]["email"] == u["email"]
    assert [p["name"] for p in data["persons"]] == ["Exported Pet"]
    assert [x["question"] for x in data["readings"]] == ["q?"]
    text = r.text
    for secret in ("password_hash", "token_version", "code_hash", "pending_registrations", "reset_"):
        assert secret not in text
    assert requests.get(f"{BASE_URL}/api/auth/export").status_code == 401


# ─── Extra: first screen concurrency, Oracle double tap ──────────────

def test_parallel_first_requests_never_500(mongo_db):
    u = _user("race")
    mongo_db.subscriptions.delete_many({"user_id": u["id"]})   # as for a brand-new user
    urls = [f"{BASE_URL}/api/credits/today", f"{BASE_URL}/api/subscription/status"] * 6
    with ThreadPoolExecutor(max_workers=12) as pool:
        codes = list(pool.map(lambda url: requests.get(url, headers=_auth(u["token"])).status_code, urls))
    assert codes == [200] * len(urls)
    assert mongo_db.subscriptions.count_documents({"user_id": u["id"]}) == 1


def test_oracle_double_tap_saves_one_journal_entry(mongo_db):
    u = _user("dtap")
    key = uuid.uuid4().hex
    body = {"spread": "single", "mode": "random", "save": True}

    def draw(_):
        p = mint_reading_pass(u["token"], "oracle_spread")
        return _post("/api/oracle/draw", body, p,
                     headers={**_auth(u["token"]), "Idempotency-Key": key}).json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(draw, range(2)))
    assert all(r["success"] for r in results)
    assert results[0]["saved_id"] == results[1]["saved_id"]
    assert mongo_db.readings.count_documents({"user_id": u["id"]}) == 1


def test_plans_carry_translatable_feature_keys():
    plans = requests.get(f"{BASE_URL}/api/subscription/plans").json()["plans"]
    for p in plans:
        assert p["id"] and len(p["feature_keys"]) == len(p["features"])
        assert all("key" in k for k in p["feature_keys"])



def test_plans_match_the_current_app():
    """D13: no saved-character limit / outdated benefits; features localized."""
    plans = {p["id"]: p for p in requests.get(f"{BASE_URL}/api/subscription/plans").json()["plans"]}
    free_keys = [k["key"] for k in plans["free"]["feature_keys"]]
    prem_keys = [k["key"] for k in plans["premium"]["feature_keys"]]
    assert free_keys == ["readings_per_day", "ad_bonus_reading", "free_daily_oracle", "daily_card"]
    assert prem_keys == ["unlimited_readings", "no_ads", "pdf_export", "oracle_journal"]
    for p in plans.values():
        assert p["limits"]["saved_persons"] == -1
        assert not any("saved character" in f or "Today's Energy" in f for f in p["features"])
    tr = {p["id"]: p for p in requests.get(f"{BASE_URL}/api/subscription/plans", headers=TR).json()["plans"]}
    assert tr["free"]["features"][0] == "Günde 2 okuma" and "Reklam yok" in tr["premium"]["features"]


# ─── Rate limits on the public endpoints ──────────────────────────────

@pytest.mark.parametrize("path,body", [
    ("/api/astrology/timezone", {"latitude": 41.0, "longitude": 29.0, "date": "1990-06-15"}),
    ("/api/astrology/pet/quick-compatibility",
     {"pet_type": "cat", "owner_sun_sign": "Leo", "pet_breed": "Siamese"}),
])
def test_public_compute_endpoints_are_rate_limited(path, body):
    if os.environ.get("SECURITY_TESTS") != "1":
        pytest.skip("needs a server with rate limits on (SECURITY_TESTS=1)")
    codes = [requests.post(f"{BASE_URL}{path}", json=body).status_code for _ in range(121)]
    assert codes[0] == 200 and codes[-1] == 429


def test_registration_survives_referral_code_collisions(mongo_db):
    """Referral codes are 4 letters of the first name + 4 digits: after many
    sign-ups with the same first name a collision used to answer 500."""
    docs = [{"id": f"refcoll-{i}", "email": f"refcoll-{i}@example.invalid",
             "referral_code": f"ZQXJ{i:04d}"} for i in range(10000)]
    mongo_db.users.insert_many(docs)
    try:
        email = _email("refcoll")
        r = _register(email, "refcoll-pass-1", first="Zqxj")
        assert r["success"], r
        code = mongo_db.users.find_one({"email": email})["referral_code"]
        assert code and not code.startswith("ZQXJ")
    finally:
        mongo_db.users.delete_many({"id": {"$regex": "^refcoll-"}})


# ─── 9. Uniform error contract (B3-04) ────────────────────────────────

def test_auth_errors_have_status_and_code():
    u = _user("contract")
    r = requests.post(f"{BASE_URL}/api/auth/login", headers=TR,
                      json={"email": u["email"], "password": "wrong-wrong"})
    assert r.status_code == 401
    body = r.json()
    assert body["success"] is False and body["code"] == "invalid_credentials" and body["error"]
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": _email("nobody"), "password": "wrong-wrong"})
    assert r.status_code == 401 and r.json()["code"] == "invalid_credentials"

    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "visit evil.com", "email": _email("badname"), "password": "longenough1"})
    assert r.status_code == 422
    assert r.json()["success"] is False and r.json()["code"] == "invalid_name" and r.json()["error"]

    r = requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"]),
                        json={"password": "wrong-wrong"})
    assert r.status_code == 403 and r.json()["code"] == "password_incorrect"
    # Still signed in: a wrong password is not a 401.
    assert requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"])).status_code == 200
