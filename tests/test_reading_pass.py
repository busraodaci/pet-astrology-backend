"""
Access control for the compute endpoints (reading passes, see reading_pass.py).

Every request here sets X-Reading-Pass explicitly, so conftest's automatic
pass minting stays out of the way.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests

from conftest import BASE_URL, mint_reading_pass, register_and_verify

NATAL_BODY = {
    "birth_date": "1990-06-15", "birth_time": "14:30",
    "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3,
}
SYNASTRY_BODY = {
    "person1": {**NATAL_BODY, "name": "A"},
    "person2": {"birth_date": "1988-02-03", "birth_time": "09:00",
                "latitude": 40.0, "longitude": 29.0, "timezone_offset": 3, "name": "B"},
}

# (path, body) for every gated endpoint
GATED = [
    ("/api/astrology/natal-chart", NATAL_BODY),
    ("/api/astrology/natal-interpretations", {"natal": {}, "subject_kind": "human"}),
    ("/api/astrology/transit-chart", {"natal": {}}),
    ("/api/astrology/synastry", SYNASTRY_BODY),
    ("/api/astrology/sabian-symbols", {"natal": {}}),
    ("/api/astrology/life-cycles", {"birth_date": "1990-06-15"}),
    ("/api/astrology/egyptian-decans", {"natal": {}}),
    ("/api/astrology/mayan-tzolkin", {"birth_date": "1990-06-15"}),
    ("/api/astrology/pet/chart", {}),
    ("/api/astrology/pet/synastry", {}),
    ("/api/oracle/draw", {"spread": "single"}),
]


def _post(path, body, reading_pass):
    return requests.post(f"{BASE_URL}{path}", headers={"X-Reading-Pass": reading_pass}, json=body)


@pytest.fixture  # fresh user per test: the Free plan has only 2 credits a day
def user_token():
    email = f"pass_{uuid.uuid4().hex[:8]}@example.com"
    data = register_and_verify(email, "passtest123", "Pass", "Tests")
    assert data.get("success"), data
    return data["token"]


@pytest.mark.parametrize("path,body", GATED, ids=[g[0] for g in GATED])
def test_gated_endpoint_refuses_without_pass(path, body):
    r = _post(path, body, "")
    assert r.status_code == 402, (path, r.status_code, r.text[:200])
    data = r.json()
    assert data["success"] is False
    assert data["code"] == "reading_pass_required"
    assert data["error"]


@pytest.mark.parametrize("path,body", GATED, ids=[g[0] for g in GATED])
def test_gated_endpoint_refuses_forged_pass(path, body):
    r = _post(path, body, "forged-" + uuid.uuid4().hex)
    assert r.status_code == 402
    assert r.json()["code"] == "reading_pass_invalid"


def test_valid_pass_computes_reading(user_token):
    p = mint_reading_pass(user_token, "natal")
    r = _post("/api/astrology/natal-chart", NATAL_BODY, p)
    assert r.status_code == 200
    assert r.json()["success"] is True


def test_pass_only_unlocks_its_own_features(user_token):
    """A cheap reading's pass can't be used for a different reading type."""
    transit_pass = mint_reading_pass(user_token, "transit")
    # transit readings legitimately build a natal chart first
    assert _post("/api/astrology/natal-chart", NATAL_BODY, transit_pass).status_code == 200
    # ...but the same pass can't open a synastry reading
    r = _post("/api/astrology/synastry", SYNASTRY_BODY, transit_pass)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_invalid"

    oracle_pass = mint_reading_pass(user_token, "oracle_quick")
    r = _post("/api/astrology/natal-chart", NATAL_BODY, oracle_pass)
    assert r.status_code == 402


def test_pass_has_a_use_limit(user_token):
    p = mint_reading_pass(user_token, "natal")
    for _ in range(20):
        assert _post("/api/astrology/natal-chart", NATAL_BODY, p).status_code == 200
    r = _post("/api/astrology/natal-chart", NATAL_BODY, p)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_invalid"


def test_expired_pass_is_refused(user_token):
    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "pastrology_test")
    try:
        from pymongo import MongoClient
        client = MongoClient(mongo_url, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
    except Exception:
        pytest.skip("no direct MongoDB access to fast-forward the pass expiry")

    p = mint_reading_pass(user_token, "natal")
    res = client[db_name].reading_passes.update_one(
        {"token": p},
        {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)}},
    )
    if res.matched_count != 1:
        pytest.skip(f"pass not found in {db_name}: set DB_NAME to the server's database")
    r = _post("/api/astrology/natal-chart", NATAL_BODY, p)
    assert r.status_code == 402 and r.json()["code"] == "reading_pass_invalid"


def test_free_endpoints_need_no_pass():
    assert requests.get(f"{BASE_URL}/api/astrology/pet/breeds/dog").status_code == 200
    r = requests.post(f"{BASE_URL}/api/astrology/timezone",
                      json={"latitude": 41.01, "longitude": 28.97, "date": "1990-06-15"})
    assert r.status_code == 200
    r = requests.post(f"{BASE_URL}/api/astrology/pet/quick-compatibility",
                      json={"pet_type": "cat", "owner_sun_sign": "Gemini", "pet_breed": "Siamese"})
    assert r.status_code == 200 and r.json()["success"] is True


# ─── Round 3 (B3-01, B3-03, B3-09, future birth dates) ───────────────

def test_invalid_body_does_not_bind_or_spend_the_pass(user_token, mongo_db):
    """B3-01: a 422 must leave the pass untouched, so the corrected request
    with the same pass works (no reading_pass_subject_mismatch)."""
    p = mint_reading_pass(user_token, "natal")
    bad = _post("/api/astrology/natal-chart", {**NATAL_BODY, "latitude": 123}, p)
    assert bad.status_code == 422, bad.text[:200]
    doc = mongo_db.reading_passes.find_one({"token": p})
    assert doc["uses"] == 0 and not doc.get("subjects")
    good = _post("/api/astrology/natal-chart", NATAL_BODY, p)
    assert good.status_code == 200 and good.json()["success"] is True, good.text[:200]


def test_invalid_pet_body_does_not_bind_the_pass(user_token, mongo_db):
    p = mint_reading_pass(user_token, "pet_synastry")
    r = _post("/api/astrology/pet/chart", {"pet_type": "cat"}, p)   # breed etc. missing
    assert r.status_code == 422
    assert mongo_db.reading_passes.find_one({"token": p})["uses"] == 0


def test_validation_error_does_not_echo_the_input():
    """B3-03: 422 detail keeps loc/msg/type, never the posted values."""
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": "not-an-email", "password": "Secret-Pw-123"})
    assert r.status_code == 422
    data = r.json()
    assert data["success"] is False and data["code"] == "invalid_input" and data["error"]
    assert "Secret-Pw-123" not in r.text and "not-an-email" not in r.text
    for d in data["detail"]:
        assert set(d) <= {"type", "loc", "msg"}


def test_natal_chart_refuses_future_birth_dates(user_token):
    p = mint_reading_pass(user_token, "natal")
    r = _post("/api/astrology/natal-chart", {**NATAL_BODY, "birth_date": "2099-01-01"}, p)
    assert r.status_code == 422 and r.json()["code"] == "invalid_input"
    # Today is accepted, even where it is already tomorrow (UTC+14) — same pass:
    # the refused request bound nothing.
    today = (datetime.now(timezone.utc) + timedelta(hours=14)).date().isoformat()
    r = _post("/api/astrology/natal-chart", {**NATAL_BODY, "birth_date": today}, p)
    assert r.status_code == 200, r.text[:200]


def test_mayan_tzolkin_does_not_echo_names(user_token):
    p = mint_reading_pass(user_token, "galactic")
    r = _post("/api/astrology/mayan-tzolkin", {
        "birth_date": "1990-06-15", "name": "Zeynep Secretname",
        "companion_birth_date": "2020-03-01", "companion_name": "Pamukcuk"}, p)
    assert r.status_code == 200 and r.json()["success"] is True
    assert "Secretname" not in r.text and "Pamukcuk" not in r.text
