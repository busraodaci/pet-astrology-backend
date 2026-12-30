"""
Platform changes before launch: device-only personal data, account
minimisation, R2-01 (pending-registration takeover), Oracle journal
(R2-11 / N3), input validation (N8), pet credit scope and midnight renewal
(N9), anonymous analytics, AGPL source endpoint, gzip, account deletion note.

Runs against either test server (see conftest.py). Tests that need the Free
plan (metered credits) skip on a FREE_MODE=true server. Set ADMIN_TOKEN to the
server's value for the analytics summary test, and SERVER_LOG to the server's
log file for the "no birth data in logs" test.
"""

import gzip
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
import requests

from conftest import BASE_URL, mint_reading_pass, register_and_verify

TR = {"Accept-Language": "tr"}
RU = {"Accept-Language": "ru"}
ZH = {"Accept-Language": "zh"}
NATAL = {"birth_date": "1990-06-15", "birth_time": "14:30",
         "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3}


def _email(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


def _auth(token, **extra):
    return {"Authorization": f"Bearer {token}", **extra}


def _user(prefix="plat", password="platpass123"):
    email = _email(prefix)
    data = register_and_verify(email, password, "Plat", "Form")
    assert data.get("success"), data
    return {"email": email, "password": password, "token": data["token"], "id": data["user"]["id"]}


def _register(email, password, first="Reg"):
    return requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": first, "last_name": "Ignored", "email": email, "password": password}).json()


def _verify(email, code, password=None, headers=None):
    body = {"email": email, "code": code}
    if password is not None:
        body["password"] = password
    return requests.post(f"{BASE_URL}/api/auth/verify-email", json=body, headers=headers or {}).json()


def _login(email, password):
    return requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}).json()


def _unlimited(token):
    return requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(token)).json()["credits"]["unlimited"]


_FREE_MODE = []


def _needs_free_mode():
    """Skip (not fail) on a metered server (FREE_MODE=false): these tests
    mint several reading passes / profiles a day, more than the Free plan has."""
    if not _FREE_MODE:
        _FREE_MODE.append(_unlimited(_user("freemode")["token"]))
    if not _FREE_MODE[0]:
        pytest.skip("needs a FREE_MODE=true server (unlimited readings); this one is metered")


def _post(path, body, p=None, headers=None):
    h = dict(headers or {})
    if p is not None:
        h["X-Reading-Pass"] = p
    return requests.post(f"{BASE_URL}{path}", headers=h, json=body)


def _wait_resend_cooldown(mongo_db, email):
    # The 30 s resend cooldown: move the last send back instead of sleeping.
    mongo_db.users.update_one({"email": email}, {"$set": {"verification_sent_at": time.time() - 60}})


# ─── R2-01: pending-registration takeover ────────────────────────────

@pytest.mark.parametrize("victim_first", [True, False])
def test_verify_needs_the_code_and_password_pair(victim_first):
    """Both orders: whoever registered first, the inbox owner's code + own
    password gives them their account; the other registrant's password never works."""
    email = _email("pair")
    regs = {}
    for who in (["victim", "attacker"] if victim_first else ["attacker", "victim"]):
        regs[who] = _register(email, f"{who}-pass-123")
        assert regs[who]["success"]
    # The attacker's code with the victim's password: refused
    wrong = _verify(email, regs["attacker"]["dev_code"], "victim-pass-123")
    assert wrong["success"] is False
    # The victim's code with the attacker's password: refused
    assert _verify(email, regs["victim"]["dev_code"], "attacker-pass-123")["success"] is False
    ok = _verify(email, regs["victim"]["dev_code"], "victim-pass-123")
    assert ok["success"] and ok["token"] and ok.get("requires_password_reset") is None
    assert _login(email, "victim-pass-123")["success"]
    assert _login(email, "attacker-pass-123")["success"] is False


@pytest.mark.parametrize("victim_first", [True, False])
def test_old_build_with_several_registrations_must_reset_the_password(victim_first, mongo_db):
    email = _email("ambig")
    regs = {}
    for who in (["victim", "attacker"] if victim_first else ["attacker", "victim"]):
        regs[who] = _register(email, f"{who}-pass-123")
    v = _verify(email, regs["victim"]["dev_code"], headers=TR)     # old build: no password
    assert v["success"] is True and v["requires_password_reset"] is True and v["verified"] is True
    assert "token" not in v and "Şifremi unuttum" in v["message"]
    # Nobody's password was applied
    assert _login(email, "victim-pass-123")["success"] is False
    assert _login(email, "attacker-pass-123")["success"] is False
    doc = mongo_db.users.find_one({"email": email})
    assert doc["is_verified"] is True and doc["password_reset_required"] is True
    # The inbox owner sets a password with a reset code
    fp = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": email}).json()
    r = requests.post(f"{BASE_URL}/api/auth/reset-password",
                      json={"email": email, "code": fp["dev_code"], "new_password": "fresh-pass-123"}).json()
    assert r["success"] and _login(email, "fresh-pass-123")["success"]
    assert "password_reset_required" not in mongo_db.users.find_one({"email": email})


def test_old_build_with_one_registration_still_signs_in():
    email = _email("single")
    reg = _register(email, "only-pass-123")
    v = _verify(email, reg["dev_code"])
    assert v["success"] and v["token"]
    assert _login(email, "only-pass-123")["success"]


def test_resend_never_rebinds_to_another_registrants_password(mongo_db):
    email = _email("resend")
    _register(email, "victim-pass-123")
    _register(email, "attacker-pass-123")
    _wait_resend_cooldown(mongo_db, email)
    # Old build resend (no password): the new code is bound to nobody
    r = requests.post(f"{BASE_URL}/api/auth/resend-code", json={"email": email}).json()
    assert r["success"] and r["dev_code"]
    entry = mongo_db.users.find_one({"email": email})["pending_registrations"][-1]
    assert entry["password_hash"] is None
    # Old build verifying with it: verified, but no password applied
    v = _verify(email, r["dev_code"])
    assert v["success"] and v["requires_password_reset"] is True
    assert _login(email, "attacker-pass-123")["success"] is False


def test_unbound_code_takes_the_password_typed_with_it(mongo_db):
    email = _email("unbound")
    _register(email, "victim-pass-123")
    _register(email, "attacker-pass-123")
    _wait_resend_cooldown(mongo_db, email)
    r = requests.post(f"{BASE_URL}/api/auth/resend-code", json={"email": email}).json()
    v = _verify(email, r["dev_code"], "victim-pass-123")
    assert v["success"] and v["token"]
    assert _login(email, "victim-pass-123")["success"]
    assert _login(email, "attacker-pass-123")["success"] is False


def test_resend_with_password_binds_to_that_registration(mongo_db):
    email = _email("resendpw")
    _register(email, "victim-pass-123")
    _register(email, "attacker-pass-123")
    _wait_resend_cooldown(mongo_db, email)
    r = requests.post(f"{BASE_URL}/api/auth/resend-code",
                      json={"email": email, "password": "victim-pass-123"}).json()
    assert _verify(email, r["dev_code"], "attacker-pass-123")["success"] is False
    v = _verify(email, r["dev_code"], "victim-pass-123")
    assert v["success"] and v["token"]
    assert _login(email, "victim-pass-123")["success"]


# ─── Account minimisation ────────────────────────────────────────────

def test_account_keeps_only_email_password_first_name(mongo_db):
    u = _user("mini")
    doc = mongo_db.users.find_one({"id": u["id"]})
    for gone in ("last_name", "phone", "phone_country_code"):
        assert gone not in doc
    r = requests.put(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"]),
                     json={"first_name": "Neu", "last_name": "Sur", "phone": "5551234",
                           "phone_country_code": "+90"}).json()
    assert r["success"] and r["user"]["first_name"] == "Neu"
    assert r["user"]["last_name"] == "" and r["user"]["phone"] is None
    doc = mongo_db.users.find_one({"id": u["id"]})
    assert "last_name" not in doc and "phone" not in doc
    exp = requests.get(f"{BASE_URL}/api/auth/export", headers=_auth(u["token"])).json()
    assert "last_name" not in exp["user"] and "phone" not in exp["user"]


def test_register_without_last_name():
    email = _email("nolast")
    reg = requests.post(f"{BASE_URL}/api/auth/register",
                        json={"first_name": "Solo", "email": email, "password": "solopass123"}).json()
    assert reg["success"]
    assert _verify(email, reg["dev_code"], "solopass123")["success"]


def test_profile_completion_does_not_count_phone():
    u = _user("stats")
    s = requests.get(f"{BASE_URL}/api/auth/profile-stats", headers=_auth(u["token"], **TR)).json()
    keys = [i["key"] for i in s["items"]]
    assert "phone" not in keys and s["completion"] == 50          # verified + first name
    assert next(i for i in s["items"] if i["key"] == "name")["label"] == "Ad"
    # Current app: counts of the profiles kept on the phone
    s = requests.get(f"{BASE_URL}/api/auth/profile-stats?persons=2&with_birth=1",
                     headers=_auth(u["token"])).json()
    assert s["completion"] == 100 and s["persons_count"] == 2


# ─── Device-only persons: deprecated writes, export, delete-all ───────

def test_person_writes_are_deprecated_but_work():
    u = _user("dep")
    r = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]),
                      json={"name": "Old Build", "birth_date": "1990-06-15"})
    assert r.status_code == 200 and r.json()["success"] and r.json()["deprecated"] is True
    assert r.headers.get("Deprecation") == "true"
    pid = r.json()["person"]["id"]
    up = requests.put(f"{BASE_URL}/api/persons/{pid}", headers=_auth(u["token"]), json={"name": "Renamed"})
    assert up.json()["deprecated"] is True and up.json()["person"]["name"] == "Renamed"


def test_persons_export_and_delete_all(mongo_db):
    u = _user("migr")
    other = _user("migrother")
    for n in ("A", "B"):
        requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={"name": n})
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(other["token"]), json={"name": "Keep"})
    exp = requests.get(f"{BASE_URL}/api/persons/export", headers=_auth(u["token"])).json()
    assert exp["success"] and sorted(p["name"] for p in exp["persons"]) == ["A", "B"]
    assert exp["migrated_at"] is None
    d = requests.delete(f"{BASE_URL}/api/persons", headers=_auth(u["token"], **TR)).json()
    assert d["success"] and d["deleted"] == 2 and "telefonda" in d["message"]
    assert mongo_db.persons.count_documents({"user_id": u["id"]}) == 0
    assert mongo_db.persons.count_documents({"user_id": other["id"]}) == 1
    first = mongo_db.users.find_one({"id": u["id"]})["persons_migrated_at"]
    assert first
    requests.delete(f"{BASE_URL}/api/persons", headers=_auth(u["token"]))
    assert mongo_db.users.find_one({"id": u["id"]})["persons_migrated_at"] == first   # first time kept
    assert requests.delete(f"{BASE_URL}/api/persons").status_code == 401


@pytest.mark.parametrize("bad", [
    {"chart_type": "cat"}, {"chart_type": "robot"},
    {"chart_type": "pet", "birth_date": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")},
])
def test_person_chart_type_enum_and_future_pet(bad):
    u = _user("penum")
    r = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"], **TR), json={"name": "X", **bad})
    assert r.status_code == 422 and r.json()["success"] is False and r.json()["error"]


def test_person_chart_type_is_case_insensitive():
    u = _user("pcase")
    r = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]),
                      json={"name": "Cat", "chart_type": "PET", "birth_date": "2020-01-01"}).json()
    assert r["success"] and r["person"]["chart_type"] == "pet"


# ─── Oracle journal: R2-11, export, delete-all, validation ───────────

def _draw(u, body, key=None, feature="oracle_spread"):
    p = mint_reading_pass(u["token"], feature)
    h = _auth(u["token"])
    if key:
        h["Idempotency-Key"] = key
    return _post("/api/oracle/draw", body, p, headers=h)


def test_quick_cards_dedupe_by_idempotency_key_only(mongo_db):
    _needs_free_mode()
    u = _user("r211")
    body = {"spread": "single", "mode": "random", "question": "same?", "save": True}
    a = _draw(u, body, key=uuid.uuid4().hex).json()
    b = _draw(u, body, key=uuid.uuid4().hex).json()
    assert a["saved_id"] and b["saved_id"] and a["saved_id"] != b["saved_id"]
    k = uuid.uuid4().hex
    c, d = _draw(u, body, key=k).json(), _draw(u, body, key=k).json()
    assert c["saved_id"] == d["saved_id"]
    assert mongo_db.readings.count_documents({"user_id": u["id"]}) == 3


def test_oracle_draw_without_save_stores_nothing(mongo_db):
    u = _user("nosave")
    r = _draw(u, {"spread": "single", "mode": "random"}).json()
    assert r["success"] and r["saved_id"] is None and r["cards"]
    assert mongo_db.readings.count_documents({"user_id": u["id"]}) == 0


def test_oracle_journal_export_and_delete_all(mongo_db):
    u = _user("jexp")
    for _ in range(2):
        _draw(u, {"spread": "single", "mode": "random", "save": True}, key=uuid.uuid4().hex)
    exp = requests.get(f"{BASE_URL}/api/oracle/readings/export", headers=_auth(u["token"])).json()
    assert exp["success"] and len(exp["readings"]) == 2 and "user_id" not in exp["readings"][0]
    d = requests.delete(f"{BASE_URL}/api/oracle/readings", headers=_auth(u["token"])).json()
    assert d == {"success": True, "deleted": 2}
    assert mongo_db.users.find_one({"id": u["id"]})["readings_migrated_at"]


def test_oracle_anchor_kin_range():
    u = _user("kin")
    r = _draw(u, {"spread": "single", "anchor_kin": 999})
    assert r.status_code == 422 and r.json()["success"] is False
    assert _draw(u, {"spread": "single", "anchor_kin": 260}).status_code == 200
    d = requests.get(f"{BASE_URL}/api/oracle/daily?anchor_kin=0", headers=_auth(u["token"]))
    assert d.status_code == 422


@pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "Etc/GMT+12", "Europe/Istanbul"])
def test_daily_card_uses_the_users_local_day(zone):
    u = _user("tz")
    r = requests.get(f"{BASE_URL}/api/oracle/daily?anchor_kin=42",
                     headers=_auth(u["token"], **{"X-Timezone": zone})).json()
    assert r["success"] and r["anchor_kin"] == 42 and r["card"]["kin"] == r["kin"]
    assert r["drawn_for_day"] == datetime.now(ZoneInfo(zone)).date().isoformat()


def test_free_quick_card_reopen_shows_the_same_card():
    """N3: re-opening the free quick card (already_unlocked) can't mint new random cards."""
    u = _user("n3")
    if _unlimited(u["token"]):
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    kins = set()
    for _ in range(4):
        c = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                          json={"feature": "oracle_quick", "subject_key": "daily-quick"}).json()
        assert c["allowed"] and c["charged"] is False
        r = _post("/api/oracle/draw", {"spread": "single", "mode": "random"}, c["reading_pass"]).json()
        assert r["success"]
        kins.add(tuple(card["kin"] for card in r["cards"]))
    assert len(kins) == 1


# ─── N8: input validation, consistent statuses, 401 shape ────────────

@pytest.mark.parametrize("bad", [
    {"latitude": 141}, {"longitude": -181}, {"timezone_offset": 30}, {"timezone_offset": -15},
    {"birth_date": "0001-01-01"}, {"birth_date": "9999-01-01"}, {"birth_date": "1990-13-45"},
    {"birth_date": "15.06.1990"}, {"birth_time": "25:00"},
])
def test_natal_chart_input_ranges(bad):
    u = _user("n8")
    r = _post("/api/astrology/natal-chart", {**NATAL, **bad}, mint_reading_pass(u["token"], "natal"),
              headers=TR)
    assert r.status_code == 422
    body = r.json()
    assert body["success"] is False and body["code"] == "invalid_input" and "Doğum" in body["error"]


def test_natal_chart_with_unknown_birth_time():
    u = _user("notime")
    for t in (None, ""):
        r = _post("/api/astrology/natal-chart", {**NATAL, "birth_time": t},
                  mint_reading_pass(u["token"], "natal"))
        assert r.status_code == 200 and r.json()["success"], r.text


@pytest.mark.parametrize("path,body", [
    ("/api/astrology/sabian-symbols", {"natal": {}, "time_known": False}),
    ("/api/astrology/egyptian-decans", {"natal": {}, "time_known": False}),
])
def test_missing_natal_is_422(path, body):
    _needs_free_mode()
    r = requests.post(f"{BASE_URL}{path}", json=body)
    assert r.status_code == 422 and r.json()["success"] is False


def test_time_known_flag_is_accepted_by_follow_up_endpoints():
    _needs_free_mode()
    u = _user("tk")
    p = mint_reading_pass(u["token"], "transit")
    chart = _post("/api/astrology/natal-chart", NATAL, p).json()["chart"]
    t = _post("/api/astrology/transit-chart", {"natal": chart, "annotate": False, "time_known": False}, p)
    assert t.status_code == 200 and t.json()["success"]
    for path, feature in (("/api/astrology/sabian-symbols", "life_map"),
                          ("/api/astrology/egyptian-decans", "egyptian")):
        p2 = mint_reading_pass(u["token"], feature)
        _post("/api/astrology/natal-chart", NATAL, p2)
        r = _post(path, {"natal": chart, "time_known": False}, p2)
        assert r.status_code == 200 and r.json()["success"], (path, r.text)
    p3 = mint_reading_pass(u["token"], "life_map")
    r = _post("/api/astrology/life-cycles", {"birth_date": "1990-06-15", "time_known": False}, p3)
    assert r.status_code == 200 and r.json()["success"]


def test_bad_input_on_reading_endpoints_is_422():
    u = _user("st")
    r = _post("/api/astrology/life-cycles", {"birth_date": "1700-01-01"},
              mint_reading_pass(u["token"], "life_map"))
    assert r.status_code == 422
    r = _post("/api/astrology/mayan-tzolkin", {"birth_date": "not-a-date"},
              mint_reading_pass(u["token"], "galactic"), headers=RU)
    assert r.status_code == 422 and r.json()["success"] is False and "not-a-date" not in r.json()["error"]


@pytest.mark.parametrize("headers,expected", [({}, "Please sign in again."), (TR, "Lütfen tekrar giriş yap.")])
def test_401_has_the_app_shape(headers, expected):
    r = requests.get(f"{BASE_URL}/api/auth/profile", headers=headers)
    assert r.status_code == 401
    body = r.json()
    assert body["success"] is False and body["code"] == "unauthorized" and body["error"] == expected
    assert body["detail"]                                     # FastAPI's field kept
    bad = requests.get(f"{BASE_URL}/api/persons", headers={"Authorization": "Bearer nope", **ZH})
    assert bad.status_code == 401 and bad.json()["error"] == "请重新登录。"


def test_404_has_the_app_shape():
    r = requests.get(f"{BASE_URL}/api/no-such-endpoint")
    assert r.status_code == 404 and r.json()["success"] is False and r.json()["code"] == "not_found"


# ─── N9: one pet credit = one pet; midnight renewal ──────────────────

PET_A = {"pet_type": "cat", "breed": "Siamese", "birth_month": 5, "birth_year": 2020, "birth_day": 12}
PET_B = {"pet_type": "dog", "breed": "Labrador Retriever", "birth_month": 3, "birth_year": 2019, "birth_day": 2}
OWNER = {k: NATAL[k] for k in ("birth_date", "birth_time", "latitude", "longitude", "timezone_offset")}


def test_one_pet_credit_covers_one_pet():
    u = _user("n9pet")
    p = mint_reading_pass(u["token"], "pet_synastry")
    assert _post("/api/astrology/pet/chart", PET_A, p).status_code == 200
    assert _post("/api/astrology/pet/synastry", {"owner": OWNER, "pet": PET_A}, p).status_code == 200
    r = _post("/api/astrology/pet/synastry", {"owner": OWNER, "pet": PET_B}, p)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_subject_mismatch"
    q = mint_reading_pass(u["token"], "pet_synastry")
    assert _post("/api/astrology/pet/synastry", {"owner": OWNER, "pet": PET_B}, q).status_code == 200
    assert _post("/api/astrology/pet/chart", PET_A, q).status_code == 402


def _zone_just_after_midnight():
    """A fixed-offset zone where it is now between 00:00 and 01:59."""
    now = datetime.now(timezone.utc)
    for offset in range(-12, 15):
        name = "UTC" if offset == 0 else f"Etc/GMT{'-' if offset > 0 else '+'}{abs(offset)}"
        if datetime.now(ZoneInfo(name)).hour < 2:
            return name
    return None


def test_pass_renewal_after_midnight_is_free(mongo_db):
    u = _user("n9mid")
    if _unlimited(u["token"]):
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    zone = _zone_just_after_midnight()
    if not zone:
        pytest.skip("no fixed-offset zone is just past midnight right now")
    mongo_db.users.update_one({"id": u["id"]}, {"$set": {"credit_timezone": zone}})
    # Needs the server's JWT_SECRET in this process's env (keyed hashes, GAP-45).
    from reading_pass import subject_hash, birth_parts, unlock_key_id, credit_key
    key = credit_key("natal", "person-1")
    yesterday = (datetime.now(ZoneInfo(zone)) - timedelta(days=1)).strftime("%Y-%m-%d")
    birth = subject_hash(*birth_parts(NATAL))
    mongo_db.daily_usage.update_one({"user_id": u["id"], "day": yesterday}, {"$set": {
        "used": 1, "keys": [key], "ad_bonus_claimed": False, "free_oracle_used": False,
        "bindings": {unlock_key_id(key): {"birth": birth}},
        "expires_at": datetime.now(timezone.utc) + timedelta(days=1)}}, upsert=True)
    c = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                      json={"feature": "natal", "subject_key": "person-1"}).json()
    assert c["allowed"] and c["charged"] is False and c["reason"] == "renewed_after_midnight"
    assert c["credits"]["used"] == 0
    assert _post("/api/astrology/natal-chart", NATAL, c["reading_pass"]).status_code == 200
    other = {**NATAL, "birth_date": "1985-01-20"}
    r = _post("/api/astrology/natal-chart", other, c["reading_pass"])
    assert r.status_code == 402                        # still bound to yesterday's chart
    # A reading NOT paid yesterday is charged as usual
    c2 = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                       json={"feature": "natal", "subject_key": "person-2"}).json()
    assert c2["charged"] is True


# ─── Analytics: anonymous, aggregated ────────────────────────────────

def test_events_are_counted_anonymously(mongo_db):
    install = str(uuid.uuid4())
    version = f"9.{uuid.uuid4().int % 1000}"
    for _ in range(3):
        r = requests.post(f"{BASE_URL}/api/events", json={
            "event": "paywall_view", "install_id": install, "app_version": version, "lang": "tr-TR"})
        assert r.status_code == 202 and r.json() == {"success": True}
    requests.post(f"{BASE_URL}/api/events", json={
        "event": "paywall_view", "install_id": str(uuid.uuid4()), "app_version": version, "lang": "tr"})
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    row = mongo_db.event_counts.find_one({"_id": f"{day}|paywall_view|tr|{version}"})
    assert row["n"] == 4 and row["installs"] == 2
    stored = str(list(mongo_db.event_counts.find())) + str(list(mongo_db.event_installs.find()))
    assert install not in stored and install.replace("-", "") not in stored


@pytest.mark.parametrize("bad", [
    {"event": "screen_view"}, {"install_id": "user@example.com"}, {"app_version": "<script>"},
])
def test_events_allowlist(bad):
    body = {"event": "first_result", "install_id": str(uuid.uuid4()), "app_version": "1.0", "lang": "en", **bad}
    r = requests.post(f"{BASE_URL}/api/events", json=body)
    assert r.status_code == 422 and r.json()["success"] is False


def test_events_summary_needs_the_admin_token():
    assert requests.get(f"{BASE_URL}/api/events/summary").status_code == 401
    assert requests.get(f"{BASE_URL}/api/events/summary",
                        headers={"X-Admin-Token": "wrong-token-wrong-token"}).status_code == 401
    token = os.environ.get("ADMIN_TOKEN")
    if not token:
        pytest.skip("set ADMIN_TOKEN to the server's value")
    requests.post(f"{BASE_URL}/api/events", json={
        "event": "share_card", "install_id": str(uuid.uuid4()), "app_version": "1.0", "lang": "en"})
    r = requests.get(f"{BASE_URL}/api/events/summary?days=2", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["totals"]["share_card"]["n"] >= 1


# ─── AGPL source, gzip, account deletion note, logs ──────────────────

def test_source_endpoint():
    r = requests.get(f"{BASE_URL}/api/source").json()
    assert r["success"] and r["license"].startswith("AGPL-3.0") and r["source_url"].startswith("https://")


def test_large_answers_are_gzipped():
    u = _user("gz")
    r = _post("/api/astrology/natal-chart", NATAL, mint_reading_pass(u["token"], "natal"),
              headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("Content-Encoding") == "gzip"
    small = requests.get(f"{BASE_URL}/api/", headers={"Accept-Encoding": "gzip"})
    assert small.headers.get("Content-Encoding") is None


def test_account_deletion_mentions_the_app_store_subscription():
    u = _user("delnote")
    r = requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(u["token"], **TR),
                        json={"password": u["password"]}).json()
    assert r["success"] and "App Store" in r["subscription_note"] and "Abonelikler" in r["subscription_note"]


def test_password_hashing_does_not_block_other_requests():
    """PBKDF2 runs in a thread: the health check answers while logins hash."""
    u = _user("hashblock")
    with ThreadPoolExecutor(max_workers=4) as pool:
        logins = [pool.submit(_login, u["email"], "wrong-password-x") for _ in range(3)]
        time.sleep(0.05)
        t0 = time.time()
        assert requests.get(f"{BASE_URL}/api/").status_code == 200
        health = time.time() - t0
        [f.result() for f in logins]
    assert health < 0.25, health


def test_no_birth_data_in_server_logs():
    log = os.environ.get("SERVER_LOG")
    if not log or not os.path.exists(log):
        pytest.skip("set SERVER_LOG to the test server's log file")
    u = _user("logs")
    marker = {"birth_date": "1977-07-07", "birth_time": "07:17", "latitude": 12.3456,
              "longitude": 65.4321, "timezone_offset": 99}
    _post("/api/astrology/natal-chart", {**NATAL, **marker}, mint_reading_pass(u["token"], "natal"))
    _post("/api/astrology/natal-chart", {**NATAL, "birth_date": "1977-07-77"}, mint_reading_pass(u["token"], "natal"))
    requests.post(f"{BASE_URL}/api/astrology/timezone",
                  json={"latitude": 12.3456, "longitude": 65.4321, "date": "1977-07-77"})
    time.sleep(0.3)
    text = open(log, encoding="utf-8", errors="replace").read()
    for needle in ("1977-07-07", "1977-07-77", "07:17", "12.3456", "65.4321", u["email"]):
        assert needle not in text, needle


# ─── Wiring of the calculator options (unknown time, relationship) ────

def test_synastry_accepts_unknown_birth_times_and_defaults_to_romantic():
    _needs_free_mode()
    body = {f"person1_{k}": v for k, v in NATAL.items()}
    body.update({f"person2_{k}": v for k, v in {**NATAL, "birth_date": "1988-03-03"}.items()})
    body["person1_birth_time"] = None
    body["person2_birth_time"] = ""
    r = requests.post(f"{BASE_URL}/api/astrology/synastry", json=body)
    assert r.status_code == 200 and r.json()["success"], r.text
    data = r.json()
    assert data["chart1"].get("time_known") is False and data["chart2"].get("time_known") is False
    assert data["synastry"].get("relationship_type", "romantic") == "romantic"
    bad = requests.post(f"{BASE_URL}/api/astrology/synastry", json={**body, "person1_latitude": 95})
    assert bad.status_code == 422


def test_chart_without_time_carries_time_known_into_follow_ups():
    u = _user("tkchain")
    p = mint_reading_pass(u["token"], "egyptian")
    chart = _post("/api/astrology/natal-chart", {**NATAL, "birth_time": None}, p).json()["chart"]
    assert chart.get("time_known") is False
    r = _post("/api/astrology/egyptian-decans", {"natal": chart}, p).json()   # flag from the chart
    assert r["success"] and r["decans"]["ascendant"] is None and "ascendant" in r["decans"]["omitted"]
    # The request flag alone also works (charts posted in the app's own shape)
    lower = {"planets": {k.lower().replace(" ", "_"): v for k, v in chart["planets"].items()}}
    r = _post("/api/astrology/egyptian-decans", {"natal": lower, "time_known": False}, p).json()
    assert r["success"] and r["decans"]["time_known"] is False


def test_life_cycles_takes_birth_time_and_offset():
    u = _user("lctime")
    p = mint_reading_pass(u["token"], "life_map")
    r = _post("/api/astrology/life-cycles",
              {"birth_date": "1990-06-15", "birth_time": "14:30", "timezone_offset": 3}, p).json()
    assert r["success"] and r["cycles"]["time_known"] is True
    p = mint_reading_pass(u["token"], "life_map")
    r = _post("/api/astrology/life-cycles", {"birth_date": "1990-06-15"}, p).json()
    assert r["success"] and r["cycles"]["time_known"] is False


def test_persons_export_keeps_the_self_flag():
    """D7: the export carries is_self / birth_time_known for the move to the
    phone; old rows without a flag get it on the one human named like the account."""
    u = _user("selfflag")                    # account first name: "Plat"
    for body in ({"name": "Plat", "birth_date": "1990-01-01", "birth_time": "10:00"},
                 {"name": "Friend", "birth_date": "1991-01-01"},
                 {"name": "Plat", "chart_type": "pet", "pet_type": "cat", "breed": "Siamese"},
                 {"name": "Kid", "is_self": False}):
        assert requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json=body).json()["success"]
    exp = requests.get(f"{BASE_URL}/api/persons/export", headers=_auth(u["token"])).json()
    by = {(p["name"], p["chart_type"]): p for p in exp["persons"]}
    assert by[("Plat", "human")]["is_self"] is True and by[("Plat", "human")]["birth_time_known"] is True
    assert by[("Friend", "human")]["is_self"] is False and by[("Friend", "human")]["birth_time_known"] is False
    assert by[("Plat", "pet")]["is_self"] is False

    v = _user("selfflag2")
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(v["token"]), json={"name": "Plat"})
    requests.post(f"{BASE_URL}/api/persons", headers=_auth(v["token"]), json={"name": "Me", "is_self": True})
    exp = requests.get(f"{BASE_URL}/api/persons/export", headers=_auth(v["token"])).json()
    assert {p["name"]: p["is_self"] for p in exp["persons"]} == {"Plat": False, "Me": True}
