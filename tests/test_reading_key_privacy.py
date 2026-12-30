"""
GAP-45: the server never stores what the client sends as a reading key
(names, birth data, Oracle questions — old builds), nor the Oracle question
of a free quick card. It stores only keyed hashes. Old builds that send raw
keys keep working (same reading re-opens free on a metered plan).

Runs against either test server (see conftest.py); needs direct Mongo access
(same MONGO_URL / DB_NAME as the server). The metered tests skip on a
FREE_MODE=true server.
"""

import json
import uuid

import pytest
import requests

from conftest import BASE_URL, register_and_verify

NATAL = {"birth_date": "1990-06-15", "birth_time": "14:30",
         "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3}
PET = {"pet_type": "cat", "breed": "Siamese", "birth_month": 5, "birth_year": 2020, "birth_day": 12}
OWNER = dict(NATAL)

# What an old build (TestFlight build 2) sends as subject_key.
RAW_NATAL = "Zeynepmarker|1990-06-15|14:30|41.01|28.97|Europe/Istanbul"
RAW_PET = "Mırnavmarker|cat|Siamese|2020-05-12"
QUESTION = "Will Pragueunique bring luck?"
RAW_ORACLE = f"three_card:{QUESTION.lower()}"
# What a current build sends: k1.<sha256>.
HASHED_CLIENT = "k1." + "ab" * 32

MARKERS = ("Zeynepmarker", "Mırnavmarker", "pragueunique", "Pragueunique", "1990-06-15|14:30")


def _user(prefix):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    data = register_and_verify(email, "hashpass123", "Hash", "Test")
    assert data.get("success"), data
    return {"token": data["token"], "id": data["user"]["id"]}


def _auth(t):
    return {"Authorization": f"Bearer {t}"}


def _consume(u, feature, key):
    r = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(u["token"]),
                      json={"feature": feature, "subject_key": key})
    assert r.status_code == 200, r.text
    return r.json()


def _post(path, body, p):
    return requests.post(f"{BASE_URL}{path}", headers={"X-Reading-Pass": p}, json=body)


def _dump(mongo_db, user_id):
    rows = {
        "daily_usage": list(mongo_db.daily_usage.find({"user_id": user_id}, {"_id": 0})),
        "reading_passes": list(mongo_db.reading_passes.find({"user_id": user_id}, {"_id": 0})),
        "oracle_quick_cards": list(mongo_db.oracle_quick_cards.find(
            {"_id": {"$regex": f"^oracle_quick:{user_id}:"}})),
    }
    return json.dumps(rows, default=str, ensure_ascii=False)


def test_no_raw_key_in_mongo_after_natal_pet_oracle(mongo_db):
    u = _user("gap45")
    c = _consume(u, "natal", RAW_NATAL)
    assert c["allowed"]
    assert _post("/api/astrology/natal-chart", NATAL, c["reading_pass"]).status_code == 200
    c = _consume(u, "pet_synastry", RAW_PET)
    assert c["allowed"]
    assert _post("/api/astrology/pet/chart", PET, c["reading_pass"]).status_code == 200
    c = _consume(u, "oracle_spread", RAW_ORACLE)
    if c["allowed"]:
        r = _post("/api/oracle/draw", {"spread": "three_card", "question": QUESTION,
                                       "mode": "stateless"}, c["reading_pass"])
        assert r.status_code == 200 and r.json()["question"] == QUESTION
    c = _consume(u, "oracle_quick", HASHED_CLIENT)
    assert c["allowed"]
    r = _post("/api/oracle/draw", {"spread": "single", "mode": "random", "question": QUESTION},
              c["reading_pass"]).json()
    assert r["success"]

    blob = _dump(mongo_db, u["id"])
    for m in MARKERS + (HASHED_CLIENT,):
        assert m not in blob, m
    row = mongo_db.daily_usage.find_one({"user_id": u["id"]})
    assert row["keys"] and all(k.split(":", 1)[1].startswith("h1.") for k in row["keys"])
    for p in mongo_db.reading_passes.find({"user_id": u["id"]}):
        assert p["subject_key"].startswith("h1.")
    for q in mongo_db.oracle_quick_cards.find({"_id": {"$regex": f"^oracle_quick:{u['id']}:"}}):
        assert "question" not in q["result"]


def test_raw_key_old_client_reopens_free(mongo_db):
    """Old builds: the same raw key re-opens today's reading without a charge."""
    u = _user("gap45old")
    if requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(u["token"])).json()["credits"]["unlimited"]:
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    a = _consume(u, "natal", RAW_NATAL)
    assert a["allowed"] and a["charged"] is True
    b = _consume(u, "natal", RAW_NATAL)
    assert b["allowed"] and b["charged"] is False and b["reason"] == "already_unlocked"
    assert b["credits"]["used"] == 1
    # The re-open pass is still bound to the paid chart.
    assert _post("/api/astrology/natal-chart", NATAL, a["reading_pass"]).status_code == 200
    other = {**NATAL, "birth_date": "1985-01-20"}
    assert _post("/api/astrology/natal-chart", other, b["reading_pass"]).status_code == 402
    assert "Zeynepmarker" not in _dump(mongo_db, u["id"])


def test_hashed_key_new_client_reopens_free(mongo_db):
    u = _user("gap45new")
    if requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(u["token"])).json()["credits"]["unlimited"]:
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    a = _consume(u, "natal", HASHED_CLIENT)
    b = _consume(u, "natal", HASHED_CLIENT)
    assert a["charged"] is True and b["charged"] is False and b["reason"] == "already_unlocked"
    c = _consume(u, "natal", "k1." + "cd" * 32)
    assert c["charged"] is True


def test_free_quick_card_reopen_keeps_card_and_echoes_question(mongo_db):
    u = _user("gap45q")
    if requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(u["token"])).json()["credits"]["unlimited"]:
        pytest.skip("needs the Free plan (server with FREE_MODE=false)")
    seen = set()
    for _ in range(3):
        c = _consume(u, "oracle_quick", "daily-quick")
        r = _post("/api/oracle/draw", {"spread": "single", "mode": "random", "question": QUESTION},
                  c["reading_pass"]).json()
        assert r["success"] and r["question"] == QUESTION
        seen.add(tuple(card["kin"] for card in r["cards"]))
    assert len(seen) == 1
    q = mongo_db.oracle_quick_cards.find_one({"_id": {"$regex": f"^oracle_quick:{u['id']}:"}})
    assert q and "question" not in q["result"]
