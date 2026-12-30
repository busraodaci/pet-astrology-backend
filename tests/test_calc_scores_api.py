"""
API checks for the 2026-12-29 calculation fixes: one 60–100 harmony index on
every compatibility endpoint, Dreamspell kins, chart shapes, polar houses,
pet input validation, breed names with '/'.
"""
import os

import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
LANGS = ("en", "tr", "ru", "zh")
BANDS = {"soulmates", "natural", "growing", "learning"}

OWNER = {"birth_date": "1990-06-15", "birth_time": "14:30", "latitude": 41.01,
         "longitude": 28.97, "timezone_offset": 3}


def post(path, body, lang="en"):
    return requests.post(f"{BASE_URL}/api{path}", json=body, headers={"Accept-Language": lang})


def _pet_synastry(pet, lang="en"):
    return post("/astrology/pet/synastry", {"owner": OWNER, "pet": pet}, lang)


@pytest.mark.parametrize("pet", [
    {"pet_type": "dog", "breed": "Golden Retriever", "birth_month": 4, "birth_year": 2021, "birth_day": 12},
    {"pet_type": "cat", "breed": "Persian", "birth_month": 5, "birth_year": 2021},
    {"pet_type": "cat", "breed": "Siamese", "birth_month": 12, "birth_year": 2015, "birth_day": 31},
])
def test_pet_synastry_harmony_index_same_in_every_language(pet):
    results = []
    for lang in LANGS:
        r = _pet_synastry(pet, lang)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["success"], d
        assert 60 <= d["compatibility_score"] <= 100
        assert d["band"] in BANDS and d["score_scale"] == "harmony-v2"
        assert 0 <= d["raw_score"] <= 100
        s = d["synastry"]
        assert s["compatibility_score"] == d["compatibility_score"]
        assert s["level"] in ("excellent", "good", "moderate")
        assert s["aspects_scored"] is False
        results.append((d["compatibility_score"], d["raw_score"], d["band"], s["level"]))
    assert len(set(results)) == 1


def test_quick_equals_full_with_same_data():
    full = _pet_synastry({"pet_type": "dog", "breed": "Golden Retriever",
                          "birth_month": 4, "birth_year": 2021, "birth_day": 12}).json()
    oc = full["owner_chart"]
    quick = post("/astrology/pet/quick-compatibility", {
        "pet_type": "dog", "owner_sun_sign": oc["sun_sign"], "owner_moon_sign": oc["moon_sign"],
        "owner_birth_date": OWNER["birth_date"], "pet_breed": "Golden Retriever",
        "pet_birth_month": 4, "pet_birth_year": 2021, "pet_birth_day": 12}).json()
    c = quick["compatibility"]
    assert c["score"] == full["compatibility_score"] and c["band"] == full["band"]
    assert c["raw_score"] == full["raw_score"]
    assert set(c["used"]) == set(full["synastry"]["score_breakdown"])


def test_quick_with_fewer_inputs_says_what_was_used():
    c = post("/astrology/pet/quick-compatibility", {
        "pet_type": "cat", "owner_sun_sign": "Leo", "pet_breed": "Persian"}).json()["compatibility"]
    assert c["used"] == ["sun_element", "lifestyle"] or c["used"] == ["lifestyle"]
    assert 60 <= c["score"] <= 100 and c["band"] in BANDS
    assert c["level"] in ("Excellent", "Good", "Moderate")
    # year only → Chinese zodiac part is used
    c2 = post("/astrology/pet/quick-compatibility", {
        "pet_type": "cat", "owner_sun_sign": "Leo", "pet_breed": "Persian",
        "pet_birth_year": 2020, "owner_birth_date": "1990-06-15"}).json()["compatibility"]
    assert "chinese" in c2["used"]


@pytest.mark.parametrize("pet,status", [
    ({"birth_month": 13, "birth_year": 2020}, 422),
    ({"birth_month": 2, "birth_year": 2021, "birth_day": 30}, 422),
    ({"birth_month": 5, "birth_year": 1800}, 422),
])
@pytest.mark.parametrize("lang", LANGS)
def test_pet_birth_validation_is_localized_422(pet, status, lang):
    r = post("/astrology/pet/chart", {"pet_type": "cat", "breed": "Persian", **pet}, lang)
    assert r.status_code == status
    d = r.json()
    assert d["success"] is False and d["error"]


def test_pet_chart_returns_model_fields():
    d = post("/astrology/pet/chart", {"pet_type": "cat", "breed": "Persian",
                                      "birth_month": 5, "birth_year": 2021}).json()
    c = d["chart"]
    for k in ("sun_signs", "sun_certain", "moon_certain", "chinese_zodiac", "breed_element"):
        assert k in c
    assert c["sun_signs"] == ["Taurus", "Gemini"] and c["moon_certain"] is False
    assert "Moon" not in c["planets"] and "Sun" not in c["planets"]


@pytest.mark.parametrize("pet_type,name", [("cat", "Unknown / Stray"), ("dog", "Street Dog / Stray"),
                                           ("cat", "Persian")])
def test_breed_names_with_slash(pet_type, name):
    from urllib.parse import quote
    for path in (quote(name), quote(name, safe="")):     # '/' raw or %2F-encoded
        r = requests.get(f"{BASE_URL}/api/astrology/pet/breeds/{pet_type}/{path}")
        assert r.status_code == 200, (path, r.status_code)
        d = r.json()
        assert d["success"] and d["breed"]["name"] == name


def test_human_synastry_score_fields():
    body = {"person1_birth_date": "1990-06-15", "person1_birth_time": "14:30",
            "person1_latitude": 41.01, "person1_longitude": 28.97, "person1_timezone_offset": 3,
            "person2_birth_date": "1988-02-29", "person2_birth_time": "08:00",
            "person2_latitude": 55.75, "person2_longitude": 37.62, "person2_timezone_offset": 3,
            "relationship_type": "romantic"}
    out = set()
    for lang in LANGS:
        s = post("/astrology/synastry", body, lang).json()["synastry"]
        assert 60 <= s["compatibility_score"] <= 100 and s["band"] in BANDS
        out.add((s["compatibility_score"], s["raw_score"], s["band"]))
    assert len(out) == 1


def test_mayan_dreamspell_and_resonance():
    d = post("/astrology/mayan-tzolkin", {"birth_date": "1987-07-26",
                                          "companion_birth_date": "2013-07-26"}).json()["tzolkin"]
    assert d["primary"]["kin"] == 34 and d["companion"]["kin"] == 164
    assert 60 <= d["resonance"]["score"] <= 100 and d["resonance"]["band"] in BANDS


def _natal(lat=41.01, lon=28.97):
    return post("/astrology/natal-chart", {"birth_date": "1990-06-15", "birth_time": "14:30",
                                           "latitude": lat, "longitude": lon,
                                           "timezone_offset": 3}).json()["chart"]


def test_real_natal_shape_gives_ascendant_everywhere():
    chart = _natal()
    assert "Chiron" not in chart["planets"]
    assert not any({a["planet1"], a["planet2"]} == {"North Node", "South Node"} for a in chart["aspects"])
    assert all(a.get("phase") in ("applying", "separating") for a in chart["aspects"])
    dec = post("/astrology/egyptian-decans", {"natal": chart}).json()["decans"]
    assert dec["ascendant"] is not None
    sab = post("/astrology/sabian-symbols", {"natal": chart}).json()["sabian"]
    assert "Ascendant" in [s["point"] for s in sab["symbols"]]


@pytest.mark.parametrize("lat,lon", [(68.97, 33.08), (69.65, 18.96), (78.22, 15.65)])
def test_polar_natal_chart_uses_porphyry(lat, lon):
    chart = _natal(lat, lon)
    assert chart["house_system"] == "Porphyry" and chart["house_system_note"]
    for lang in LANGS:
        r = post("/astrology/natal-interpretations", {"natal": chart}, lang).json()
        assert r["success"] and r["natal"]["house_system_note"]
