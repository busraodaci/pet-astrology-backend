"""Round 3 backend fixes that need no server (B3-02, B3-08, B3-10, B3-11)."""

import importlib
import uuid

import pytest


def _prod_env(monkeypatch, **extra):
    base = {"APP_ENV": "production", "JWT_SECRET": "x" * 40, "MONGO_URL": "mongodb://h",
            "DB_NAME": "d", "CORS_ORIGINS": "capacitor://localhost", "RESEND_API_KEY": "re_x",
            "RATE_LIMITS_ENABLED": "true", "SOURCE_URL": "https://github.com/o/r"}
    base.update(extra)
    for k, v in base.items():
        if v is None:
            monkeypatch.delenv(k, raising=False)
        else:
            monkeypatch.setenv(k, v)
    import security
    return importlib.reload(security)


@pytest.mark.parametrize("url", [None, "", "http://github.com/o/r",
                                 "https://example.invalid/pet-astrology-backend"])
def test_production_needs_a_real_source_url(monkeypatch, url):
    security = _prod_env(monkeypatch, SOURCE_URL=url)
    with pytest.raises(security.ConfigError, match="SOURCE_URL"):
        security.validate_production_config()


def test_production_config_ok_with_source_url(monkeypatch):
    _prod_env(monkeypatch).validate_production_config()


@pytest.fixture(autouse=True)
def _restore_security(monkeypatch):
    yield
    monkeypatch.undo()
    import security
    importlib.reload(security)


def test_rate_limit_key_is_keyed(monkeypatch):
    import hashlib
    security = _prod_env(monkeypatch, APP_ENV="development", RATE_LIMIT_KEY="k1")
    h1 = security._hash_key("a@b.co")
    assert h1 != hashlib.sha256(b"a@b.co").hexdigest()[:32]       # not a plain hash
    assert h1 == security._hash_key(" A@B.co ")                    # normalised
    security = _prod_env(monkeypatch, APP_ENV="development", RATE_LIMIT_KEY="k2")
    assert security._hash_key("a@b.co") != h1


def test_pet_hash_includes_timezone_offset():
    from reading_pass import subjects_pet_chart
    pet = {"pet_type": "cat", "breed": "Siamese", "birth_date": "2020-03-01",
           "latitude": 41.0, "longitude": 29.0}
    assert subjects_pet_chart({**pet, "timezone_offset": 3}) != subjects_pet_chart({**pet, "timezone_offset": -5})
    assert subjects_pet_chart(pet) == subjects_pet_chart({**pet, "timezone_offset": 0})


@pytest.mark.parametrize("v,stored", [("1.0", "1.0"), ("1.2.3", "1.2.3"), ("1.0(2)", "1.0(2)"),
                                      ("1.0 (3)", "1.0(3)"), ("ios", "ios"), ("web", "web"),
                                      ("unknown", "unknown")])
def test_app_version_allowed(v, stored):
    from analytics import EventIn
    assert EventIn(event="pet_added", install_id=str(uuid.uuid4()), app_version=v).app_version == stored


@pytest.mark.parametrize("v", ["1.2.3.4", "1.0-beta", "a@b.co", "12345.1", "1.0(2)x", "", "v1.0"])
def test_app_version_refused(v):
    from analytics import EventIn
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        EventIn(event="pet_added", install_id=str(uuid.uuid4()), app_version=v)
