"""Round 4 backend fixes that need no server (F1–F7, N1, B3-07, breed search, names)."""

import time
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from i18n import set_lang

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")


# F1 ── every pass-gated route commits only after success ─────────────
def test_every_gated_route_is_a_pass_route():
    import server
    from reading_pass import PassRoute
    from pet_synastry_routes import pet_synastry_router
    gated = []
    for router in (server.api_router, pet_synastry_router):
        for r in router.routes:
            deps = [d.dependency for d in getattr(r, "dependencies", [])]
            if any(getattr(d, "__qualname__", "").startswith("require_reading_pass") for d in deps):
                gated.append(r.path)
                assert isinstance(r, PassRoute), r.path
    assert len(gated) >= 11, gated


class _FakePasses:
    def __init__(self, doc):
        self.doc = doc

    async def find_one(self, q, proj=None):
        return dict(self.doc) if q.get("token") == self.doc["token"] else None

    async def find_one_and_update(self, filt, update, projection=None):
        for k, v in (update.get("$set") or {}).items():
            self.doc.setdefault("subjects", {})[k.split(".", 1)[1]] = v
        self.doc["uses"] += (update.get("$inc") or {}).get("uses", 0)
        return dict(self.doc)


def _req(doc):
    db = SimpleNamespace(reading_passes=_FakePasses(doc))
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(db=db)), headers={}, scope={})


def _pass_doc():
    return {"token": "t", "user_id": "u", "feature": "natal", "uses": 0, "max_uses": 20,
            "subjects": {}, "expires_at": datetime.now(timezone.utc) + timedelta(minutes=5)}


def test_check_pass_writes_nothing_commit_binds_and_spends():
    import asyncio
    import reading_pass as rp
    doc = _pass_doc()
    req = _req(doc)
    asyncio.run(rp.check_pass(req, "t", [("birth", "h1")], ("natal",), spend=True))
    assert doc["uses"] == 0 and doc["subjects"] == {}
    asyncio.run(rp.commit_pass(req, "t", [("birth", "h1")], ("natal",), spend=True))
    assert doc["uses"] == 1 and doc["subjects"] == {"birth": "h1"}
    with pytest.raises(rp.ReadingPassError) as e:
        asyncio.run(rp.check_pass(req, "t", [("birth", "h2")], ("natal",), spend=True))
    assert e.value.code == "reading_pass_subject_mismatch"


# N1 ── pet natal never carries the human sign / house tables ─────────
def test_pet_natal_has_no_human_sign_or_house_text():
    from natal_interpreter import interpret_natal
    from astro_calculator import calculate_natal_chart
    chart = calculate_natal_chart(birth_date=datetime(2021, 4, 2), birth_time=None,
                                  latitude=41.0, longitude=29.0, timezone_offset=3)
    for lang in LANGS:
        set_lang(lang)
        pet = interpret_natal(chart, subject_kind="pet", time_known=False)
        assert pet["placements"]
        for p in pet["placements"]:
            assert p["sign_text"] is None and p["house_text"] is None
            assert p["synthesis"]
        human = interpret_natal(chart, subject_kind="human", time_known=False)
        assert all(p["sign_text"] for p in human["placements"] if p["point"] == "Sun")
    set_lang("en")


# F2 ── legacy password-less delete rule ───────────────────────────────
class _Headers(dict):
    def get(self, k, default=None):
        return super().get(k.lower(), default)


def _hreq(token=None, version=None):
    h = _Headers()
    if token:
        h["authorization"] = f"Bearer {token}"
    if version is not None:
        h["x-app-version"] = version
    return SimpleNamespace(headers=h)


def test_legacy_delete_rule(monkeypatch):
    import auth_routes as ar
    fresh = ar.create_token("u1")
    assert ar._legacy_passwordless_delete_ok(_hreq(fresh)) is True
    # Any current build (header present) must send the password.
    assert ar._legacy_passwordless_delete_ok(_hreq(fresh, "1.0")) is False
    assert ar._legacy_passwordless_delete_ok(_hreq(None)) is False
    # A stale token (signed in long ago) is not enough.
    real = time.time
    monkeypatch.setattr(ar.time, "time", lambda: real() - ar.LEGACY_DELETE_FRESH_S - 60)
    old = ar.create_token("u1")
    monkeypatch.setattr(ar.time, "time", real)
    assert ar._legacy_passwordless_delete_ok(_hreq(old)) is False
    # The exception switches itself off after the removal date.
    monkeypatch.setattr(ar, "LEGACY_DELETE_UNTIL", datetime.now(timezone.utc) - timedelta(days=1))
    assert ar._legacy_passwordless_delete_ok(_hreq(fresh)) is False


# F3 ── strengths need a personal point on the OTHER side ─────────────
def _asp(p1, p2, aspect="Trine", orb=1.0):
    return {"person1_planet": p1, "person2_planet": p2, "aspect": aspect, "orb": orb}


def test_strengths_need_the_other_planet_personal():
    import synastry_i18n as si
    set_lang("en")
    r = si.REC["en"] | si.REC_BY_TYPE["en"].get("romantic", {})
    chart = {"planets": {}}
    assert r["venus"] not in si.recommendations("en", "romantic", [_asp("Venus", "Neptune")], chart, chart)["strengths"]
    assert r["venus"] in si.recommendations("en", "romantic", [_asp("Venus", "Mars")], chart, chart)["strengths"]
    assert r["venus"] in si.recommendations("en", "romantic", [_asp("Moon", "Venus")], chart, chart)["strengths"]
    # Wide contacts don't name a strength (TALKING_POINT_ORB).
    wide = _asp("Venus", "Mars", orb=si.TALKING_POINT_ORB + 0.5)
    assert r["venus"] not in si.recommendations("en", "romantic", [wide], chart, chart)["strengths"]


# F4 ── untimed pairs have their own curve; explanation adds up ───────
def test_untimed_synastry_uses_its_own_curve():
    import math
    import astro_calculator as ac
    timed = ac.calculate_natal_chart(birth_date=datetime(1990, 6, 15), birth_time="14:30",
                                     latitude=41, longitude=29, timezone_offset=3)
    untimed = ac.calculate_natal_chart(birth_date=datetime(1988, 2, 3), birth_time=None,
                                       latitude=40, longitude=29, timezone_offset=3)
    syn = ac.calculate_synastry(timed, untimed, "romantic")
    st = syn["explanation"]["stretch"]
    assert (st["centre"], st["scale"]) == (ac.SYNASTRY_CENTER_UNTIMED, ac.SYNASTRY_SCALE_UNTIMED)
    raw = round(50 + 50 * math.tanh((st["input"] - st["centre"]) / st["scale"]), 1)
    assert abs(raw - syn["raw_score"]) <= 0.15
    assert untimed.get("time_note")            # the time note stays
    both = ac.calculate_synastry(timed, timed, "romantic")["explanation"]["stretch"]
    assert (both["centre"], both["scale"]) == (ac.SYNASTRY_CENTER, ac.SYNASTRY_SCALE)


# F5 ── SOURCE_URL ─────────────────────────────────────────────────────
@pytest.mark.parametrize("url,ok", [
    ("https://github.com/o/r", True),
    ("https://gitlab.com/group/sub/repo", True),
    ("https://github.com/<owner>/<public-repo>", False),
    ("https://", False),
    ("https://github.com", False),
    ("https://github.com/", False),
    ("https://localhost/x", False),
    ("https://example.invalid/pet-astrology-backend", False),
    ("http://github.com/o/r", False),
])
def test_source_url_check(url, ok):
    import security
    assert security._valid_source_url(url) is ok


# F6 ── pet aspect orbs = human synastry orbs, no outer–outer ─────────
def test_pet_aspects_use_synastry_orbs():
    from pet_synastry import _compute_inter_aspects
    owner = {"Venus": {"longitude": 0.0}, "Sun": {"longitude": 100.0},
             "Pluto": {"longitude": 200.0}}
    pet = {"Mars": {"longitude": 64.5},     # sextile at 4.5° (no light): out
           "Moon": {"longitude": 164.5},    # Sun–Moon sextile at 4.5°: in (5° with a light)
           "Neptune": {"longitude": 201.0}}  # Pluto–Neptune conjunction: generational, out
    got = {(a["owner_planet"], a["pet_planet"], a["aspect"]) for a in _compute_inter_aspects(owner, pet)}
    assert ("Sun", "Moon", "Sextile") in got
    assert ("Venus", "Mars", "Sextile") not in got
    assert not any(o == "Pluto" and p == "Neptune" for o, p, _ in got)


# F7 ── breed-only ≤ 85, explanation adds up, flag ─────────────────────
def test_breed_only_capped_and_flagged():
    import pet_model as pm
    import scoring
    from pet_synastry import CAT_BREEDS, DOG_BREEDS
    top = 0
    for table in (CAT_BREEDS, DOG_BREEDS):
        for b in table.values():
            for s in pm.SIGNS:
                r = pm.compatibility(breed=b, owner_sun=s, pet_suns=[])
                assert r["breed_only"] is True
                e = r["explanation"]
                assert e["stretch"]["cap"]["raw_max"] == pm.BREED_ONLY_RAW_CAP
                assert e["stretch"]["raw_score"] == r["raw_score"] == min(
                    e["stretch"]["cap"]["uncapped"], pm.BREED_ONLY_RAW_CAP)
                assert scoring.display(r["raw_score"]) == r["score"] == e["display"]["score"]
                top = max(top, r["score"])
    assert top <= 85
    full = pm.compatibility(breed=next(iter(DOG_BREEDS.values())), owner_sun="Leo", pet_suns=["Aries"])
    assert full["breed_only"] is False and "cap" not in full["explanation"]["stretch"]


# B3-07 ── shared birth-date validator ─────────────────────────────────
def test_future_dates_refused_everywhere():
    import server
    from pydantic import ValidationError
    from pet_synastry_routes import OwnerData
    from persons_routes import PersonCreate
    future = (date.today() + timedelta(days=3)).isoformat()
    ok = "1990-06-15"
    person = dict(latitude=1, longitude=1, timezone_offset=0)
    cases = [
        (server.SynastryRequest, dict(person1_birth_date=ok, person1_latitude=1, person1_longitude=1,
                                      person1_timezone_offset=0, person2_birth_date=future,
                                      person2_latitude=1, person2_longitude=1, person2_timezone_offset=0)),
        (server.SynastryRequest, dict(person1_birth_date=future, person1_latitude=1, person1_longitude=1,
                                      person1_timezone_offset=0, person2_birth_date=ok,
                                      person2_latitude=1, person2_longitude=1, person2_timezone_offset=0)),
        (server.LifeCyclesRequest, dict(birth_date=future)),
        (server.MayanTzolkinRequest, dict(birth_date=future)),
        (server.MayanTzolkinRequest, dict(birth_date=ok, companion_birth_date=future)),
        (server.MayanTzolkinRequest, dict(birth_date="1990-02-31")),
        (OwnerData, dict(birth_date=future, **person)),
        (OwnerData, dict(birth_date="1990-02-31", **person)),
        (PersonCreate, dict(name="x", birth_date=future)),
        (PersonCreate, dict(name="x", chart_type="pet", birth_date=future)),
    ]
    for model, body in cases:
        with pytest.raises(ValidationError):
            model.model_validate(body)
    today = (datetime.now(timezone.utc) + timedelta(hours=14)).date().isoformat()
    server.LifeCyclesRequest.model_validate({"birth_date": today})
    OwnerData.model_validate(dict(birth_date=today, **person))
    PersonCreate.model_validate(dict(name="x", birth_date=today))


# Coordinator (a) ── breed aliases and one-typo search ───────────────
@pytest.mark.parametrize("q", ["dalmatyalı", "dalmatyali", "Dalmaçyalı", "dalmacyali", "далматинец", "斑点狗"])
def test_dalmatian_spellings(q):
    from pet_synastry import resolve_breed, search_breeds
    assert resolve_breed("dog", q) == "Dalmatian"
    assert search_breeds("dog", q, 3)[0] == "Dalmatian"


def test_one_typo_suggestions():
    from pet_synastry import search_breeds
    assert search_breeds("dog", "huskey", 3)[0] == "Siberian Husky"
    assert search_breeds("cat", "ragdool", 3)[0] == "Ragdoll"


# Coordinator (b) ── a name needs a letter ─────────────────────────────
@pytest.mark.parametrize("name,ok", [("1234", False), ("--", False), ("Zeynep", True),
                                     ("Анна", True), ("李", True), ("Ali 2", True)])
def test_name_needs_a_letter(name, ok):
    import auth_routes as ar
    assert (ar._invalid_name(name) is None) is ok
