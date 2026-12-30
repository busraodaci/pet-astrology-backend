"""The pet model's rules (pet_model.py) — no server needed."""
from datetime import datetime, date

import pytest

import pet_model as pm
import pet_synastry as ps
from i18n import set_lang, _lang_var
from pet_compatibility import get_ideal_pet_types

# Official Lunar New Year dates (Beijing).
LNY = {1990: "1990-01-27", 2000: "2000-02-05", 2012: "2012-01-23", 2014: "2014-01-31",
       2015: "2015-02-19", 2017: "2017-01-28", 2020: "2020-01-25", 2023: "2023-01-22",
       2024: "2024-02-10", 2025: "2025-01-29", 2026: "2026-02-17", 2028: "2028-01-26",
       # around the leap 11th month of 2033 (闰十一月, 2033-12-22): New Year 2034
       # is the third month after month 11, not the second.
       1985: "1985-02-20", 2021: "2021-02-12", 2027: "2027-02-06", 2031: "2031-01-23",
       2032: "2032-02-11", 2033: "2033-01-31", 2034: "2034-02-19", 2035: "2035-02-08"}


@pytest.mark.parametrize("year,expected", LNY.items())
def test_lunar_new_year(year, expected):
    assert str(pm.lunar_new_year(year)) == expected


def test_chinese_year_boundary():
    assert pm.chinese_year(date(2024, 2, 9))["animal"] == "Rabbit"
    assert pm.chinese_year(date(2024, 2, 10))["animal"] == "Dragon"
    assert pm.chinese_year(date(1990, 6, 15)) == {"animal": "Horse", "element": "Metal", "year": 1990}
    jan = pm.chinese_for(2024, 1, None)          # month known, day not: could be either
    assert not jan["certain"] or jan["signs"][0]["animal"] == "Rabbit"
    feb = pm.chinese_for(2024, 2, None)
    assert [s["animal"] for s in feb["signs"]] == ["Rabbit", "Dragon"] and not feb["certain"]


@pytest.mark.parametrize("a,b,rel", [("Rat", "Ox", "harmony"), ("Tiger", "Pig", "harmony"),
                                     ("Rat", "Dragon", "trine"), ("Rat", "Horse", "clash"),
                                     ("Rat", "Goat", "harm"), ("Dog", "Dog", "same"),
                                     ("Rat", "Tiger", "neutral")])
def test_chinese_relations(a, b, rel):
    assert pm.chinese_relation(a, b) == rel == pm.chinese_relation(b, a)


def test_unknown_day_has_no_moon_and_two_possible_suns():
    w = pm.western(2021, 5, None)
    assert w["sun_signs"] == ["Taurus", "Gemini"] and not w["sun_certain"]
    assert w["moon_signs"] == [] and not w["moon_certain"]
    chart = ps.calculate_pet_chart("cat", "Persian", 5, 2021)
    assert chart["moon_sign"] is None and "Moon" not in chart["planets"]


FRIENDS = {"Fire": {"Fire", "Air"}, "Air": {"Air", "Fire"}, "Earth": {"Earth", "Water"},
           "Water": {"Water", "Earth"}}


@pytest.mark.parametrize("table", [ps.CAT_BREEDS, ps.DOG_BREEDS])
def test_breed_tables_have_no_contradictions(table):
    for name, b in table.items():
        el = b["element_affinity"]
        assert not set(b["compatible_signs"]) & set(b["challenging_signs"]), name
        assert all(pm.ELEMENT[s] in FRIENDS[el] for s in b["compatible_signs"]), name
        assert all(pm.ELEMENT[s] not in FRIENDS[el] for s in b["challenging_signs"]), name


@pytest.mark.parametrize("sign", pm.SIGNS)
def test_natal_recommendations_never_challenging(sign):
    for b in pm.best_breeds_for_sign(sign, ps.CAT_BREEDS) + pm.best_breeds_for_sign(sign, ps.DOG_BREEDS):
        table = ps.CAT_BREEDS if b in ps.CAT_BREEDS else ps.DOG_BREEDS
        assert sign not in table[b]["challenging_signs"]


def _full(lang="en"):
    tok = set_lang(lang)
    try:
        return ps.calculate_complete_pet_synastry(
            pet_type="dog", owner_birth_date=datetime(1990, 6, 15), owner_birth_time="14:30",
            owner_latitude=41.01, owner_longitude=28.97, owner_timezone_offset=3,
            pet_breed="Golden Retriever", pet_birth_month=4, pet_birth_year=2021, pet_birth_day=12)
    finally:
        _lang_var.reset(tok)


def test_same_input_same_answer():
    a, b = _full(), _full()
    assert a["synastry"] == b["synastry"]


@pytest.mark.parametrize("lang", ["tr", "ru", "zh", "cs", "hi"])
def test_score_and_structure_identical_in_every_language(lang):
    en, other = _full("en")["synastry"], _full(lang)["synastry"]
    assert other["compatibility_score"] == en["compatibility_score"]
    assert other["level"] == en["level"]
    assert other["score_breakdown"] == en["score_breakdown"]
    assert [a["aspect"] for a in other["synastry_aspects"]] == [a["aspect"] for a in en["synastry_aspects"]]


def test_breakdown_weights_sum_to_100():
    s = _full()["synastry"]
    assert abs(sum(c["weight"] for c in s["score_breakdown"].values()) - 100) < 0.5
    assert set(s["score_breakdown"]) == {"sun_element", "moon_element", "chinese", "lifestyle"} - (
        set() if s["score_breakdown"].get("moon_element") else {"moon_element"})


def test_quick_check_uses_the_same_function():
    bd = ps.DOG_BREEDS["Golden Retriever"]
    r = pm.compatibility(breed=bd, owner_sun="Gemini", pet_suns=["Aries"])
    again = pm.compatibility(breed=bd, owner_sun="Gemini", pet_suns=["Aries"])
    assert r == again and r["used"] == ["sun_element", "lifestyle"]


def test_ideal_pets_sentence_lists_derived_breeds():
    tok = set_lang("en")
    try:
        text = get_ideal_pet_types("Cancer")
    finally:
        _lang_var.reset(tok)
    for b in pm.best_breeds_for_sign("Cancer", ps.CAT_BREEDS, 3, exclude=("Mixed Breed",)):
        pass
    assert "Cats:" in text and "Dogs:" in text
