"""
End-to-end user journey against a running server:

    register -> verify email -> login -> profile -> add person
    -> natal chart -> credits (consume, re-open, out of credits, ad bonus)
    -> delete account

Works in both monetization modes. Run once against a server with FREE_MODE=true
(everyone unlimited) and once with FREE_MODE=false (Free plan: 2 credits/day + 1 ad bonus).
"""

import os
import uuid

import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
TZ = {"X-Timezone": "Europe/Istanbul"}


def _auth(token):
    return {"Authorization": f"Bearer {token}", **TZ}


def _consume(token, feature, key):
    r = requests.post(f"{BASE_URL}/api/credits/consume", headers=_auth(token),
                      json={"feature": feature, "subject_key": key})
    assert r.status_code == 200, r.text
    return r.json()


def test_full_user_journey():
    email = f"e2e_{uuid.uuid4().hex[:8]}@example.com"
    password = "journey123"

    # 1) Register -> no token until verified
    reg = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": "Lena", "last_name": "Kumluca",
        "email": email, "password": password,
    }).json()
    assert reg["success"] and reg["requires_verification"]
    assert "token" not in reg

    # 2) Login before verifying is blocked
    blocked = requests.post(f"{BASE_URL}/api/auth/login",
                            json={"email": email, "password": password}).json()
    assert blocked["success"] is False and blocked["requires_verification"] is True

    # Resend inside the 30s cooldown is refused, so the code from register stays valid
    cooldown = requests.post(f"{BASE_URL}/api/auth/resend-code", json={"email": email}).json()
    assert cooldown["success"] is False and "cooldown_seconds" in cooldown

    # 3) Verify with the code from register
    code = reg.get("dev_code")
    assert code, "no dev_code returned: run the server with RESEND_API_KEY empty"
    ver = requests.post(f"{BASE_URL}/api/auth/verify-email",
                        json={"email": email, "code": code}).json()
    assert ver["success"], ver

    # 4) Login works now
    login = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": email, "password": password}).json()
    assert login["success"], login
    token = login["token"]

    # 5) Profile
    prof = requests.get(f"{BASE_URL}/api/auth/profile", headers=_auth(token)).json()
    assert prof["user"]["email"] == email and prof["user"]["first_name"] == "Lena"

    # 6) Add a person
    person = requests.post(f"{BASE_URL}/api/persons", headers=_auth(token), json={
        "name": "Lena Kumluca", "chart_type": "human",
        "birth_date": "1990-06-15", "birth_time": "14:30",
        "birth_lat": 41.01, "birth_lon": 28.97,
        "birth_location_name": "Istanbul, Turkey",
        "timezone": "UTC+3", "timezone_offset": 3,
    }).json()
    assert person["success"], person
    person_id = person["person"]["id"]
    listed = requests.get(f"{BASE_URL}/api/persons", headers=_auth(token)).json()
    assert any(p["id"] == person_id for p in listed["persons"])

    # 7) Credits: spend one for the natal chart, then compute it
    today = requests.get(f"{BASE_URL}/api/credits/today", headers=_auth(token)).json()
    assert today["success"]
    credits = today["credits"]

    natal_body = {
        "birth_date": "1990-06-15", "birth_time": "14:30",
        "latitude": 41.01, "longitude": 28.97, "timezone_offset": 3,
    }
    # Without a pass the server refuses to compute the reading
    refused = requests.post(f"{BASE_URL}/api/astrology/natal-chart",
                            headers={"X-Reading-Pass": ""}, json=natal_body)
    assert refused.status_code == 402
    assert refused.json()["code"] == "reading_pass_required"

    first = _consume(token, "natal", person_id)
    assert first["allowed"] is True and first["reading_pass"]

    chart = requests.post(f"{BASE_URL}/api/astrology/natal-chart",
                          headers={"X-Reading-Pass": first["reading_pass"]},
                          json=natal_body).json()
    assert chart["success"], chart
    assert chart["chart"]["planets"]["Sun"]["sign"] == "Gemini"

    # Same pass also unlocks the interpretations of that reading
    interp = requests.post(f"{BASE_URL}/api/astrology/natal-interpretations",
                           headers={"X-Reading-Pass": first["reading_pass"]},
                           json={"natal": chart["chart"], "subject_kind": "human"}).json()
    assert interp["success"], interp

    # 8) Re-opening the same reading today is free and gives a new pass
    again = _consume(token, "natal", person_id)
    assert again["allowed"] is True and again["charged"] is False
    assert again["reason"] == "already_unlocked"
    assert again["reading_pass"] and again["reading_pass"] != first["reading_pass"]

    # Unknown features are rejected
    bad = _consume(token, "not_a_feature", "x")
    assert bad["allowed"] is False

    if credits["unlimited"]:
        # FREE_MODE / premium: never charged
        assert first["charged"] is False and first["reason"] == "unlimited"
        for i in range(5):
            assert _consume(token, "transit", f"t{i}")["allowed"] is True
    else:
        # Free plan: 2/day, then out, then +1 from the rewarded ad, then out again
        assert credits["plan_id"] == "free" and credits["daily_credits"] == 2
        assert first["charged"] is True and first["credits"]["remaining"] == 1

        second = _consume(token, "transit", "t1")
        assert second["allowed"] and second["charged"]
        assert second["credits"]["remaining"] == 0

        out = _consume(token, "synastry", "s1")
        assert out["allowed"] is False and out["reason"] == "out_of_credits"
        assert "reading_pass" not in out

        # Free daily Oracle card still works with 0 credits
        oracle = _consume(token, "oracle_quick", "o1")
        assert oracle["allowed"] and oracle["charged"] is False
        assert oracle["reason"] == "free_daily_oracle"

        ad = requests.post(f"{BASE_URL}/api/credits/ad-reward", headers=_auth(token)).json()
        assert ad["success"] and ad["credits"]["remaining"] == 1
        ad2 = requests.post(f"{BASE_URL}/api/credits/ad-reward", headers=_auth(token)).json()
        assert ad2["success"] is False  # once per day

        third = _consume(token, "synastry", "s1")
        assert third["allowed"] and third["charged"]
        assert _consume(token, "synastry", "s2")["allowed"] is False

    # 9) Delete the account; login fails afterwards
    # Deleting needs the current password (a session alone isn't enough)
    # (current build: X-App-Version set; legacy builds see test_round4_api.py)
    no_pw = requests.delete(f"{BASE_URL}/api/auth/account",
                            headers={**_auth(token), "X-App-Version": "1.0"}).json()
    assert no_pw["success"] is False and no_pw["code"] == "password_required"
    d = requests.delete(f"{BASE_URL}/api/auth/account", headers=_auth(token),
                        json={"password": password}).json()
    assert d["success"]
    gone = requests.post(f"{BASE_URL}/api/auth/login",
                         json={"email": email, "password": password}).json()
    assert gone["success"] is False
