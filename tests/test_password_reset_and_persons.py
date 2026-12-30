"""
Forgot / reset password, name validation, and server-side person timezones.
Runs on the functional test server (see conftest.py): email off so the
reset code comes back as dev_code.
"""

import uuid

import pytest
import requests

from conftest import BASE_URL


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _forgot(email):
    return requests.post(f"{BASE_URL}/api/auth/forgot-password", json={"email": email}).json()


def _reset(email, code, new_password):
    return requests.post(f"{BASE_URL}/api/auth/reset-password",
                         json={"email": email, "code": code, "new_password": new_password})


# ─── Password reset ──────────────────────────────────────────────────

def test_full_password_reset_flow(new_verified_user):
    u = new_verified_user(prefix="reset", password="oldpassword1")

    r = _forgot(u["email"])
    assert r["success"] is True and r["dev_code"]

    res = _reset(u["email"], r["dev_code"], "brandnewpass2").json()
    assert res["success"] is True and res["token"]

    # new token works, the token from before the reset is revoked
    assert requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(res["token"])).status_code == 200
    assert requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(u["token"])).status_code == 401

    login = lambda pw: requests.post(f"{BASE_URL}/api/auth/login",
                                     json={"email": u["email"], "password": pw}).json()
    assert login("brandnewpass2")["success"] is True
    assert login("oldpassword1")["success"] is False

    # the code is single-use
    again = _reset(u["email"], r["dev_code"], "anotherpass3").json()
    assert again["success"] is False


def test_forgot_password_does_not_reveal_unknown_emails():
    r = _forgot(f"nobody_{uuid.uuid4().hex[:8]}@example.com")
    assert r["success"] is True
    assert "dev_code" not in r          # nothing was sent
    assert "If an account exists" in r["message"]


def test_wrong_codes_are_rejected_and_capped(new_verified_user):
    u = new_verified_user(prefix="wrongreset")
    real = _forgot(u["email"])["dev_code"]
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(6):
        assert _reset(u["email"], wrong, "brandnewpass2").json()["success"] is False
    # after 6 wrong tries even the right code is refused until a new one is requested
    capped = _reset(u["email"], real, "brandnewpass2").json()
    assert capped["success"] is False and capped.get("requires_resend") is True


def test_reset_requires_strong_new_password(new_verified_user):
    u = new_verified_user(prefix="weakreset")
    code = _forgot(u["email"])["dev_code"]
    assert _reset(u["email"], code, "short").status_code == 422


def test_reset_also_verifies_an_unverified_account():
    email = f"unver_reset_{uuid.uuid4().hex[:8]}@example.com"
    requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "Un", "last_name": "Verified", "email": email, "password": "originalpass1"})
    code = _forgot(email)["dev_code"]
    res = _reset(email, code, "brandnewpass2").json()
    assert res["success"] is True and res["user"]["is_verified"] is True


# ─── Name validation (names are put into the emails we send) ─────────

@pytest.mark.parametrize("bad", ["<a href=x>hi</a>", "www.evil.com", "visit evil.com", "http://x", "a@b"])
def test_register_rejects_links_and_markup_in_names(bad):
    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": bad, "last_name": "Test",
        "email": f"badname_{uuid.uuid4().hex[:8]}@example.com", "password": "strongpass123"}).json()
    assert r["success"] is False and "Names" in r["error"]


@pytest.mark.parametrize("good", ["Ayşe Gül", "Mary-Jane", "O'Brien", "St. John"])
def test_register_accepts_normal_names(good):
    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": good, "last_name": "Test",
        "email": f"goodname_{uuid.uuid4().hex[:8]}@example.com", "password": "strongpass123"}).json()
    assert r["success"] is True


# ─── Server-side timezone for persons ────────────────────────────────

ISTANBUL = {"birth_lat": 41.01, "birth_lon": 28.97, "birth_location_name": "Istanbul, Turkey"}


def test_person_saved_without_timezone_gets_one(new_verified_user):
    u = new_verified_user(prefix="tz")
    p = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "No TZ", "birth_date": "1990-06-15", "birth_time": "14:30", **ISTANBUL}).json()
    assert p["person"]["timezone"] == "UTC+3"
    assert p["person"]["timezone_offset"] == 3


def test_timezone_follows_historical_rules(new_verified_user):
    u = new_verified_user(prefix="tzhist")
    p = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "1975", "birth_date": "1975-01-15", "birth_time": "10:00", **ISTANBUL}).json()
    assert p["person"]["timezone"] == "UTC+2"     # Turkey was UTC+2 in winter 1975


def test_changing_birth_date_recomputes_timezone(new_verified_user):
    u = new_verified_user(prefix="tzupd")
    pid = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "Mover", "birth_date": "1990-06-15", "birth_time": "14:30", **ISTANBUL}).json()["person"]["id"]
    upd = requests.put(f"{BASE_URL}/api/persons/{pid}", headers=_auth(u["token"]),
                       json={"birth_date": "1975-01-15"}).json()
    assert upd["person"]["timezone"] == "UTC+2"


def test_explicit_timezone_is_respected(new_verified_user):
    u = new_verified_user(prefix="tzman")
    p = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "Manual", "birth_date": "1990-06-15", "birth_time": "14:30",
        "timezone": "UTC+4", "timezone_offset": 4, **ISTANBUL}).json()
    assert p["person"]["timezone"] == "UTC+4"


def test_existing_person_without_timezone_is_healed_on_read(new_verified_user, mongo_db):
    u = new_verified_user(prefix="tzheal")
    pid = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "Old Record", "birth_date": "1990-06-15", "birth_time": "14:30", **ISTANBUL}).json()["person"]["id"]
    # simulate a record saved before this fix
    mongo_db.persons.update_one({"id": pid}, {"$set": {"timezone": None, "timezone_offset": None}})

    listed = requests.get(f"{BASE_URL}/api/persons", headers=_auth(u["token"])).json()["persons"]
    assert next(p for p in listed if p["id"] == pid)["timezone"] == "UTC+3"
    assert mongo_db.persons.find_one({"id": pid})["timezone"] == "UTC+3"   # persisted


def test_person_without_location_keeps_no_timezone(new_verified_user):
    u = new_verified_user(prefix="tznoloc")
    p = requests.post(f"{BASE_URL}/api/persons", headers=_auth(u["token"]), json={
        "name": "Nowhere", "birth_date": "1990-06-15"}).json()
    assert p["person"]["timezone"] is None
