"""One harmony-index scale (scoring.py) for every compatibility score."""
import random
from datetime import datetime, timedelta

import pytest

import astro_calculator as ac
import mayan_calculator as mc
import pet_model as pm
import pet_synastry as ps
import scoring
from i18n import set_lang, _lang_var


def test_display_endpoints_and_rounding():
    assert scoring.display(0) == 60 and scoring.display(100) == 100
    assert scoring.display(50) == 80
    assert scoring.display(-20) == 60 and scoring.display(250) == 100   # clamped
    assert scoring.display(None) == 60 and scoring.display(float("nan")) == 60
    assert scoring.display(73.75) == 90 and scoring.display(73.7) == 89


def test_display_is_monotonic():
    prev = 0
    for i in range(0, 10001):
        d = scoring.display(i / 100)
        assert 60 <= d <= 100 and d >= prev
        prev = d


@pytest.mark.parametrize("d,b", [(100, "soulmates"), (90, "soulmates"), (89, "natural"),
                                 (80, "natural"), (79, "growing"), (70, "growing"),
                                 (69, "learning"), (60, "learning")])
def test_bands(d, b):
    assert scoring.band(d) == b


def test_no_challenging_band_anywhere():
    for raw in range(0, 101):
        h = scoring.harmony(raw)
        assert h["band"] in scoring.BANDS and h["level"] in ("excellent", "good", "moderate")
        assert h["score_scale"] == "harmony-v2"


# ─── pets ────────────────────────────────────────────────────────────
def _rand_pet_inputs(rng):
    pet_type = rng.choice(["cat", "dog"])
    breed = rng.choice(list(ps.get_breeds_for_pet_type(pet_type)))
    year = rng.randint(2005, 2025)
    month = rng.randint(1, 12)
    day = rng.choice([None, rng.randint(1, 28)])
    owner_sun = rng.choice(pm.SIGNS)
    owner_moon = rng.choice(pm.SIGNS)
    owner_bd = f"{rng.randint(1950, 2005)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    return dict(pet_type=pet_type, breed=breed, owner_sun=owner_sun, owner_moon=owner_moon,
                owner_birth_date=owner_bd, pet_birth_year=year, pet_birth_month=month,
                pet_birth_day=day)


def test_pet_scores_in_range_and_consistent():
    rng = random.Random(7)
    for _ in range(300):
        r = pm.compatibility(**ps.pet_compatibility_inputs(**_rand_pet_inputs(rng)))
        assert 60 <= r["score"] <= 100
        assert r["score"] == scoring.display(r["raw_score"])
        assert r["band"] == scoring.band(r["score"])
        assert 0 <= r["raw_score"] <= 100


@pytest.mark.parametrize("lang", ["tr", "ru", "zh", "cs", "hi"])
def test_pet_score_identical_across_languages(lang):
    rng = random.Random(11)
    for _ in range(40):
        kw = _rand_pet_inputs(rng)
        en = pm.compatibility(**ps.pet_compatibility_inputs(**kw))
        tok = set_lang(lang)
        try:
            other = pm.compatibility(**ps.pet_compatibility_inputs(**kw))
        finally:
            _lang_var.reset(tok)
        assert other == en


def _full(day=12, month=4, lang="en"):
    tok = set_lang(lang)
    try:
        return ps.calculate_complete_pet_synastry(
            pet_type="dog", owner_birth_date=datetime(1990, 6, 15), owner_birth_time="14:30",
            owner_latitude=41.01, owner_longitude=28.97, owner_timezone_offset=3,
            pet_breed="Golden Retriever", pet_birth_month=month, pet_birth_year=2021,
            pet_birth_day=day)
    finally:
        _lang_var.reset(tok)


@pytest.mark.parametrize("day", [12, None])
def test_quick_equals_full_with_same_data(day):
    full = _full(day=day)
    owner = full["owner_chart"]
    quick = pm.compatibility(**ps.pet_compatibility_inputs(
        pet_type="dog", breed="Golden Retriever", owner_sun=owner["sun_sign"],
        owner_moon=owner["moon_sign"], owner_birth_date="1990-06-15",
        pet_birth_year=2021, pet_birth_month=4, pet_birth_day=day))
    syn = full["synastry"]
    assert quick["score"] == syn["compatibility_score"]
    assert quick["raw_score"] == syn["raw_score"]
    assert quick["band"] == syn["band"] and quick["level"] == syn["level"]
    assert quick["components"] == syn["score_breakdown"]


def test_full_synastry_fields():
    s = _full()["synastry"]
    assert 60 <= s["compatibility_score"] <= 100
    assert s["band"] == scoring.band(s["compatibility_score"])
    assert s["score_scale"] == "harmony-v2" and s["aspects_scored"] is False
    assert all(a["scored"] is False for a in s["synastry_aspects"])
    # summary never calls a match 'challenging'
    assert "Challenging" not in s["summary"]


# ─── humans ──────────────────────────────────────────────────────────
def _rand_chart(rng):
    d = datetime(1950, 1, 1) + timedelta(days=rng.randrange(0, 60 * 365))
    t = f"{rng.randrange(24):02d}:{rng.randrange(60):02d}"
    lat, lon = rng.uniform(-45, 62), rng.uniform(-125, 150)
    return ac.calculate_natal_chart(d, t, lat, lon, round(lon / 15))


def test_human_synastry_in_range_and_identical_across_languages():
    rng = random.Random(3)
    for _ in range(25):
        c1, c2 = _rand_chart(rng), _rand_chart(rng)
        en = ac.calculate_synastry(c1, c2, "romantic")
        assert 60 <= en["compatibility_score"] <= 100
        assert en["compatibility_score"] == scoring.display(en["raw_score"])
        assert en["band"] == scoring.band(en["compatibility_score"])
        for lang in ("tr", "ru", "zh", "cs", "hi"):
            tok = set_lang(lang)
            try:
                o = ac.calculate_synastry(c1, c2, "romantic")
            finally:
                _lang_var.reset(tok)
            assert (o["compatibility_score"], o["raw_score"], o["band"]) == \
                   (en["compatibility_score"], en["raw_score"], en["band"])


def test_human_raw_score_monotonic_in_total():
    asp = lambda kind, orb: [{"person1_planet": "Sun", "person2_planet": "Moon",
                              "aspect": kind, "orb": orb}]
    trines = [ac.synastry_raw_score(asp("Trine", o)) for o in (7, 5, 3, 1, 0)]
    assert trines == sorted(trines)
    squares = [ac.synastry_raw_score(asp("Square", o)) for o in (7, 5, 3, 1, 0)]
    assert squares == sorted(squares, reverse=True)
    # the raw scale now reaches both ends (the old map stopped at 20..80)
    many_good = [{"person1_planet": p, "person2_planet": q, "aspect": "Trine", "orb": 0}
                 for p in ("Sun", "Moon", "Venus") for q in ("Sun", "Moon", "Venus", "Mars")]
    many_bad = [dict(a, aspect="Square") for a in many_good]
    assert ac.synastry_raw_score(many_good) > 90
    assert ac.synastry_raw_score(many_bad) < 10


def test_human_band_distribution_on_random_pairs():
    """200 random pairs (the full 2,000-pair calibration is in the report):
    every band occurs and none dominates."""
    rng = random.Random(20261229)
    counts = {b: 0 for b in scoring.BANDS}
    for _ in range(200):
        s = ac.calculate_synastry(_rand_chart(rng), _rand_chart(rng))
        counts[s["band"]] += 1
    for b, n in counts.items():
        assert 0.05 <= n / 200 <= 0.55, counts


# ─── Mayan resonance ─────────────────────────────────────────────────
def test_mayan_resonance_on_harmony_scale():
    rng = random.Random(5)
    for _ in range(100):
        a = mc.galactic_signature(f"{rng.randint(1950, 2024)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}")
        b = mc.galactic_signature(f"{rng.randint(1950, 2024)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}")
        r = mc.signature_resonance(a, b)
        assert 60 <= r["score"] <= 100 and r["score"] == scoring.display(r["raw_score"])
    same = mc.galactic_signature("1990-01-01")
    assert mc.signature_resonance(same, same)["band"] == "soulmates"
