"""
Shared fixtures for the backend API tests.

These tests hit a running server at REACT_APP_BACKEND_URL. Run that server with
email sending disabled and a throwaway database, so registration returns the
verification code in `dev_code` instead of emailing it:

    RESEND_API_KEY= DB_NAME=pastrology_test FREE_MODE=true \
        venv/bin/uvicorn server:app --port 8001
    REACT_APP_BACKEND_URL=http://localhost:8001 venv/bin/python -m pytest tests

test_e2e_flow.py also has a metered branch: run it against a second server
started with FREE_MODE=false to cover the Free plan's credit limits.

On a server with rate limits on, run tests/test_security.py in its own pytest
run: together with the other suites it signs up more than the 20 accounts per
IP per hour that the server allows (each run starts with fresh counters).
"""

import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

EXISTING_USER_EMAIL = "test@example.com"
EXISTING_USER_PASSWORD = "test12345"


def register_and_verify(email, password, first_name="Test", last_name="User"):
    """Register an account and complete email verification. Returns the verify response."""
    reg = requests.post(f"{BASE_URL}/api/auth/register", json={
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "password": password,
    }).json()
    if not reg.get("success"):
        return reg
    code = reg.get("dev_code")
    if not code:
        pytest.fail(
            "Register response has no dev_code: start the test server with "
            "RESEND_API_KEY empty so verification codes are returned instead of emailed."
        )
    return requests.post(f"{BASE_URL}/api/auth/verify-email", json={
        "email": email,
        "code": code,
    }).json()


@pytest.fixture
def new_verified_user():
    """Factory: creates a fresh verified user, returns {'email', 'password', 'token', 'user'}."""
    def _make(prefix="user", password="testpass123", first_name="Test", last_name="User"):
        email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
        data = register_and_verify(email, password, first_name, last_name)
        assert data.get("success"), data
        return {"email": email, "password": password, "token": data["token"], "user": data["user"]}
    return _make


@pytest.fixture(scope="session", autouse=True)
def fresh_rate_limits():
    """Rate-limit counters from an earlier run would make this run flaky."""
    db_name = os.environ.get("DB_NAME", "pastrology_test")
    if db_name == "pastrology":
        return
    try:
        from pymongo import MongoClient
        MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"),
                    serverSelectionTimeoutMS=2000)[db_name].rate_limits.delete_many({})
    except Exception:
        pass


# Compute endpoints that need an X-Reading-Pass, and the credit feature used to
# mint one for them (see reading_pass.py on the server).
PASS_FEATURE_BY_PATH = {
    "/api/astrology/natal-chart": "natal",
    "/api/astrology/natal-interpretations": "natal",
    "/api/astrology/transit-chart": "transit",
    "/api/astrology/synastry": "synastry",
    "/api/astrology/sabian-symbols": "life_map",
    "/api/astrology/life-cycles": "life_map",
    "/api/astrology/egyptian-decans": "egyptian",
    "/api/astrology/mayan-tzolkin": "galactic",
    "/api/astrology/pet/chart": "pet_synastry",
    "/api/astrology/pet/synastry": "pet_synastry",
    "/api/oracle/draw": "oracle_spread",
}


def mint_reading_pass(token, feature, subject_key=None):
    r = requests.post(
        f"{BASE_URL}/api/credits/consume",
        headers={"Authorization": f"Bearer {token}"},
        json={"feature": feature, "subject_key": subject_key or uuid.uuid4().hex},
    ).json()
    return r.get("reading_pass")


@pytest.fixture(scope="session", autouse=True)
def auto_reading_pass():
    """Calculation tests check astrology output, not access control. For them,
    mint a fresh pass for every compute request automatically.

    A request that sets X-Reading-Pass itself (even to "") is left alone, so the
    access-control and end-to-end tests exercise the real flow. Needs the server
    in FREE_MODE=true so minting passes never runs out of credits.
    """
    calc_user = register_and_verify(
        f"calc_{uuid.uuid4().hex[:8]}@example.com", "calcpass123", "Calc", "Tests")
    token = calc_user.get("token")
    real_post = requests.post

    def post(url, *args, **kwargs):
        path = url[len(BASE_URL):] if url.startswith(BASE_URL) else url
        feature = PASS_FEATURE_BY_PATH.get(path.split("?")[0])
        headers = dict(kwargs.pop("headers", None) or {})
        if feature and "X-Reading-Pass" not in headers:
            if not token:
                pytest.fail("could not create the calculation test user")
            reading_pass = mint_reading_pass(token, feature)
            if not reading_pass:
                pytest.fail("could not mint a reading pass: run the test server with FREE_MODE=true")
            headers["X-Reading-Pass"] = reading_pass
        return real_post(url, *args, headers=headers, **kwargs)

    mp = pytest.MonkeyPatch()
    mp.setattr(requests, "post", post)
    yield
    mp.undo()


@pytest.fixture(scope="session", autouse=True)
def existing_user():
    """Make sure the shared test@example.com account exists and is verified."""
    login = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": EXISTING_USER_EMAIL,
        "password": EXISTING_USER_PASSWORD,
    }).json()
    if not login.get("success"):
        register_and_verify(EXISTING_USER_EMAIL, EXISTING_USER_PASSWORD, "Lena", "Kumluca")


@pytest.fixture(scope="session")
def mongo_db():
    """Direct access to the test server's database (same MONGO_URL / DB_NAME).
    Skips the test when it isn't reachable."""
    try:
        from pymongo import MongoClient
        client = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"),
                             serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
    except Exception:
        pytest.skip("no direct MongoDB access")
    db_name = os.environ.get("DB_NAME", "pastrology_test")
    if db_name == "pastrology":
        pytest.skip("refusing to touch the main 'pastrology' database from tests")
    return client[db_name]
