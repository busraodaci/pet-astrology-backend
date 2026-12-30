"""
Round 4 API checks (running server, FREE_MODE=true):

  F1     a pass is never bound or spent by a request that ends in 4xx — for
         every gated route: 4xx, then the corrected body with the SAME pass
         → 200, and the 4xx left uses / subjects untouched;
  F2     legacy (header-less) password-less account delete with a fresh
         token works; a current build (X-App-Version) still needs the password;
  B3-07  future birth dates → 422 on synastry (both people), life-cycles,
         mayan-tzolkin, pet owner, persons;
  B3-04  wrong verify / reset code and email_registered carry a `code` (200);
  names  a digits-only first name → 422 invalid_name.
"""

import uuid
from datetime import date, timedelta

import pytest
import requests

from conftest import BASE_URL, mint_reading_pass, register_and_verify

FUTURE = (date.today() + timedelta(days=5)).isoformat()
NATAL = {"birth_date": "1990-06-15", "birth_time": "14:30",
         "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3}
SYN = {"person1_birth_date": "1990-06-15", "person1_birth_time": "14:30", "person1_latitude": 41.0,
       "person1_longitude": 29.0, "person1_timezone_offset": 3,
       "person2_birth_date": "1988-02-03", "person2_birth_time": "09:00", "person2_latitude": 40.0,
       "person2_longitude": 29.0, "person2_timezone_offset": 3, "relationship_type": "romantic"}
OWNER = {"birth_date": "1990-06-15", "birth_time": "14:30", "latitude": 41.0, "longitude": 29.0,
         "timezone_offset": 3}
PET = {"pet_type": "dog", "breed": "Dalmatian", "birth_date": "2021-04-02",
       "birth_date_precision": "exact", "latitude": 41.0, "longitude": 29.0, "timezone_offset": 3}


@pytest.fixture
def user_token():
    data = register_and_verify(f"r4_{uuid.uuid4().hex[:8]}@example.com", "round4pass1", "Round", "Four")
    assert data.get("success"), data
    return data["token"]


@pytest.fixture(scope="module")
def natal_chart():
    # conftest mints a pass for this call automatically.
    r = requests.post(f"{BASE_URL}/api/astrology/natal-chart", json=NATAL)
    assert r.status_code == 200, r.text[:200]
    return r.json()["chart"]


def _post(path, body, p):
    return requests.post(f"{BASE_URL}{path}", headers={"X-Reading-Pass": p}, json=body)


def _cases(natal):
    return [
        # (feature, path, bad body (4xx), good body)
        ("natal", "/api/astrology/natal-chart", {**NATAL, "birth_date": FUTURE}, NATAL),
        ("natal", "/api/astrology/natal-chart", {**NATAL, "birth_date": "1990-02-31"}, NATAL),
        ("natal", "/api/astrology/natal-interpretations", {"natal": {}}, {"natal": natal}),
        ("synastry", "/api/astrology/synastry", {**SYN, "person2_birth_date": FUTURE}, SYN),
        ("synastry", "/api/astrology/synastry", {**SYN, "person1_birth_date": FUTURE}, SYN),
        ("transit", "/api/astrology/transit-chart", {"natal": natal, "target_date": "not-a-date"},
         {"natal": natal}),
        ("life_map", "/api/astrology/life-cycles", {"birth_date": FUTURE}, {"birth_date": "1990-06-15"}),
        ("life_map", "/api/astrology/sabian-symbols", {"natal": {}}, {"natal": natal}),
        ("egyptian", "/api/astrology/egyptian-decans", {"natal": {}}, {"natal": natal}),
        ("galactic", "/api/astrology/mayan-tzolkin", {"birth_date": "1990-02-31"},
         {"birth_date": "1990-06-15"}),
        ("galactic", "/api/astrology/mayan-tzolkin", {"birth_date": FUTURE}, {"birth_date": "1990-06-15"}),
        # Handler-level pet errors (these used to bind the pass, F1):
        ("pet_synastry", "/api/astrology/pet/chart", {**PET, "pet_type": "hamster"}, PET),
        ("pet_synastry", "/api/astrology/pet/chart", {**PET, "breed": "Zzqx Unknown"}, PET),
        ("pet_synastry", "/api/astrology/pet/chart", {**PET, "birth_date": FUTURE}, PET),
        ("pet_synastry", "/api/astrology/pet/synastry",
         {"owner": OWNER, "pet": {**PET, "breed": "Zzqx Unknown"}}, {"owner": OWNER, "pet": PET}),
        ("pet_synastry", "/api/astrology/pet/synastry",
         {"owner": {**OWNER, "birth_date": "1990-02-31"}, "pet": PET}, {"owner": OWNER, "pet": PET}),
        ("pet_synastry", "/api/astrology/pet/synastry",
         {"owner": {**OWNER, "birth_date": FUTURE}, "pet": PET}, {"owner": OWNER, "pet": PET}),
        ("pet_synastry", "/api/astrology/pet/synastry",
         {"owner": OWNER, "pet": {**PET, "pet_type": "hamster"}}, {"owner": OWNER, "pet": PET}),
    ]


IDS = ["natal-future", "natal-feb31", "interp-empty", "syn-p2-future", "syn-p1-future",
       "transit-bad-date", "life-future", "sabian-empty", "egyptian-empty", "tzolkin-feb31",
       "tzolkin-future", "petchart-type", "petchart-breed", "petchart-future", "petsyn-breed",
       "petsyn-owner-feb31", "petsyn-owner-future", "petsyn-type"]


@pytest.mark.parametrize("i", range(len(IDS)), ids=IDS)
def test_4xx_never_binds_or_spends_the_pass(i, user_token, natal_chart, mongo_db):
    feature, path, bad, good = _cases(natal_chart)[i]
    p = mint_reading_pass(user_token, feature)
    r = _post(path, bad, p)
    assert 400 <= r.status_code < 500 and r.status_code != 402, (r.status_code, r.text[:300])
    doc = mongo_db.reading_passes.find_one({"token": p})
    assert doc["uses"] == 0 and not doc.get("subjects"), doc
    r = _post(path, good, p)
    assert r.status_code == 200 and r.json()["success"] is True, r.text[:300]
    doc = mongo_db.reading_passes.find_one({"token": p})
    assert doc["uses"] == 1 and doc.get("subjects")


def test_quick_compatibility_needs_no_pass_and_errors_cleanly():
    url = f"{BASE_URL}/api/astrology/pet/quick-compatibility"
    bad = requests.post(url, json={"pet_type": "dog", "owner_sun_sign": "Leo", "pet_breed": "Zzqx"})
    assert bad.status_code == 422 and bad.json()["code"] == "unknown_breed"
    ok = requests.post(url, json={"pet_type": "dog", "owner_sun_sign": "Leo", "pet_breed": "dalmatyali"})
    assert ok.status_code == 200 and ok.json()["compatibility"]["breed"] == "Dalmatian"
    assert ok.json()["compatibility"]["breed_only"] is True
    assert ok.json()["compatibility"]["score"] <= 85


def test_natal_chart_then_follow_ups_share_the_pass(user_token):
    """bind_more still binds the computed chart (committed with the pass)."""
    p = mint_reading_pass(user_token, "natal")
    chart = _post("/api/astrology/natal-chart", NATAL, p).json()["chart"]
    r = _post("/api/astrology/natal-interpretations", {"natal": chart}, p)
    assert r.status_code == 200, r.text[:200]
    other = dict(NATAL, birth_date="1985-01-01")
    r = _post("/api/astrology/natal-chart", other, p)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_subject_mismatch"


def test_pet_natal_interpretation_has_no_human_texts():
    chart = requests.post(f"{BASE_URL}/api/astrology/natal-chart",
                          json={**NATAL, "birth_time": None}).json()["chart"]
    r = requests.post(f"{BASE_URL}/api/astrology/natal-interpretations",
                      json={"natal": chart, "subject_kind": "pet", "time_known": False})
    assert r.status_code == 200
    for p in r.json()["natal"]["placements"]:
        assert p["sign_text"] is None and p["house_text"] is None and p["synthesis"]


# ─── F2: account delete ──────────────────────────────────────────────

def _delete(token, body=None, version=None):
    h = {"Authorization": f"Bearer {token}"}
    if version:
        h["X-App-Version"] = version
    return requests.delete(f"{BASE_URL}/api/auth/account", headers=h, json=body)


def _login(email, password):
    return requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})


def test_legacy_build_deletes_without_password(new_verified_user):
    u = new_verified_user(prefix="legacydel")
    r = _delete(u["token"])                     # build 2: no body, no version header
    assert r.status_code == 200 and r.json()["success"] is True, r.text[:200]
    assert _login(u["email"], u["password"]).json().get("success") is not True


def test_current_build_still_needs_the_password(new_verified_user):
    u = new_verified_user(prefix="newdel")
    r = _delete(u["token"], version="1.0")
    assert r.status_code == 422 and r.json()["code"] == "password_required"
    r = _delete(u["token"], {"password": "wrong-password"}, version="1.0")
    assert r.status_code == 403 and r.json()["code"] == "password_incorrect"
    assert _login(u["email"], u["password"]).json()["success"] is True
    r = _delete(u["token"], {"password": u["password"]}, version="1.0")
    assert r.status_code == 200 and r.json()["success"] is True


def test_cors_allows_the_version_header():
    r = requests.options(f"{BASE_URL}/api/auth/account", headers={
        "Origin": "capacitor://localhost", "Access-Control-Request-Method": "DELETE",
        "Access-Control-Request-Headers": "authorization,content-type,x-app-version"})
    if r.status_code == 400 and "origin" in r.text.lower():
        pytest.skip("server CORS_ORIGINS does not list capacitor://localhost")
    assert r.status_code == 200, r.text[:200]
    assert "x-app-version" in r.headers.get("access-control-allow-headers", "").lower()


# ─── B3-07: persons ──────────────────────────────────────────────────

def test_persons_refuse_future_birth_dates(new_verified_user):
    u = new_verified_user(prefix="futperson")
    h = {"Authorization": f"Bearer {u['token']}"}
    for chart_type in ("human", "pet"):
        r = requests.post(f"{BASE_URL}/api/persons", headers=h,
                          json={"name": "X", "chart_type": chart_type, "birth_date": FUTURE})
        assert r.status_code == 422, (chart_type, r.status_code, r.text[:200])


# ─── B3-04 codes, names ──────────────────────────────────────────────

def test_wrong_verify_code_has_a_code():
    email = f"r4v_{uuid.uuid4().hex[:8]}@example.com"
    reg = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "Round", "email": email, "password": "round4pass1"}).json()
    assert reg["success"]
    wrong = "000000" if reg.get("dev_code") != "000000" else "111111"
    r = requests.post(f"{BASE_URL}/api/auth/verify-email", json={"email": email, "code": wrong})
    assert r.status_code == 200 and r.json()["success"] is False and r.json()["code"] == "invalid_code"
    again = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "Round", "email": email, "password": "round4pass1"})
    assert again.status_code == 200


def test_email_registered_and_reset_code_have_codes(new_verified_user):
    u = new_verified_user(prefix="r4codes")
    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "Round", "email": u["email"], "password": "round4pass1"})
    assert r.status_code == 200 and r.json()["code"] == "email_registered"
    requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": u["email"]})
    r = requests.post(f"{BASE_URL}/api/auth/reset-password",
                      json={"email": u["email"], "code": "000000", "new_password": "newpassword9"})
    assert r.status_code == 200 and r.json()["success"] is False and r.json()["code"] == "invalid_code"


def test_digits_only_first_name_is_refused():
    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "1234", "email": f"r4n_{uuid.uuid4().hex[:8]}@example.com", "password": "round4pass1"})
    assert r.status_code == 422 and r.json()["code"] == "invalid_name"
