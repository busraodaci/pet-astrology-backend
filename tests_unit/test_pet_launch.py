"""Pet side for launch: breeds + search, contradictions, explainability,
approximate dates + gotcha day, daily card. No server needed."""
import asyncio
import json
import math
import os
import random
from datetime import date, datetime, timedelta

import pytest

import pet_daily
import pet_i18n as pi
import pet_model as pm
import pet_synastry as ps
import scoring
from i18n import _lang_var, set_lang
from test_content_policy import hits_in

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["en", "tr", "ru", "zh", "cs", "hi"]


def in_lang(lang, fn, *a, **kw):
    tok = set_lang(lang)
    try:
        return fn(*a, **kw)
    finally:
        _lang_var.reset(tok)


# ─── 1. Breeds ───────────────────────────────────────────────────────
NEW_DOGS = ["Dalmatian", "Kangal (Anatolian Shepherd)", "Maltese", "Cane Corso", "Bichon Frise",
            "Toy / Miniature Poodle", "Belgian Malinois", "Shetland Sheepdog", "Vizsla", "Weimaraner",
            "Samoyed", "Basset Hound", "Newfoundland", "Papillon"]
NEW_CATS = ["Aegean Cat", "Anatolian Cat", "Siberian", "British Longhair", "Egyptian Mau", "Korat", "Ocicat"]


def test_new_breeds_present_with_valid_ratings():
    for name in NEW_DOGS:
        assert name in ps.DOG_BREEDS, name
    for name in NEW_CATS:
        assert name in ps.CAT_BREEDS, name
    d = ps.DOG_BREEDS["Dalmatian"]
    assert d["energy_level"] == 5 and d["social_with_strangers"] >= 4 and d["trainability"] >= 4
    for table in (ps.CAT_BREEDS, ps.DOG_BREEDS):
        for name, b in table.items():
            for k in ("energy_level", "independence", "affection", "playfulness", "vocalization",
                      "intelligence", "grooming_needs", "social_with_strangers", "adaptability"):
                assert 1 <= b[k] <= 5, (name, k)
            assert b["element_affinity"] in ("Fire", "Earth", "Air", "Water")
            assert len(b["compatible_signs"]) == 4 and len(b["challenging_signs"]) == 3


@pytest.mark.parametrize("kind", ["cat", "dog"])
def test_every_breed_has_names_and_overlays_in_every_language(kind):
    table = ps.get_breeds_for_pet_type(kind)
    assert set(pi.BREED_NAMES[kind]) == set(table)
    fname = "CAT_BREEDS" if kind == "cat" else "DOG_BREEDS"
    for lang in ("tr", "ru", "zh", "cs", "hi"):
        ov = json.load(open(os.path.join(HERE, "locales", lang, f"pet_synastry.{fname}.json"), encoding="utf-8"))
        for name, b in table.items():
            assert ov[name]["description"].strip() and len(ov[name]["traits"]) == len(b["traits"]), (lang, name)
            assert pi.breed_name(lang, kind, name).strip()


@pytest.mark.parametrize("kind,q,expected", [
    ("dog", "melez", "Mixed Breed Dog"), ("dog", "sokak köpeği", "Street Dog / Stray"),
    ("cat", "sokak kedisi", "Unknown / Stray"), ("cat", "tekir", "Tekir (Tabby)"),
    ("dog", "kangal", "Kangal (Anatolian Shepherd)"), ("dog", "дворняжка", "Mixed Breed Dog"),
    ("dog", "метис", "Mixed Breed Dog"), ("dog", "中华田园犬", "Mixed Breed Dog"), ("cat", "混血", "Mixed Breed"),
    ("dog", "DALMAÇYALI", "Dalmatian"), ("dog", "dalmacyali", "Dalmatian"), ("dog", "Далматин", "Dalmatian"),
    ("dog", "斑点狗", "Dalmatian"), ("cat", "Van kedisi", "Turkish Van"), ("dog", "maltız", "Maltese"),
])
def test_alias_resolution(kind, q, expected):
    assert ps.resolve_breed(kind, q) == expected
    assert ps.search_breeds(kind, q, 3)[0] == expected


def test_typo_gets_a_suggestion_not_a_silent_drop():
    assert ps.resolve_breed("dog", "dalmatain") == ""
    assert ps.search_breeds("dog", "dalmatain", 3)[0] == "Dalmatian"
    assert ps.search_breeds("dog", "zzzz qqq") == []


def test_breed_list_has_display_names_and_aliases():
    rows = in_lang("tr", ps.get_available_breeds, "dog")
    dal = next(r for r in rows if r["name"] == "Dalmatian")
    assert dal["display_name"] == "Dalmaçyalı" and "dalmaçyalı" in dal["aliases"]
    assert dal["temperament_element"] == dal["element_affinity"]


# ─── 4. Explanation adds up ──────────────────────────────────────────
def _random_inputs(rng):
    kind = rng.choice(["cat", "dog"])
    breed = rng.choice(sorted(ps.get_breeds_for_pet_type(kind)))
    prec = rng.choice(["exact", "exact", "month", "season", "year", "unknown"])
    y, m = rng.randint(2008, 2025), rng.randint(1, 12)
    d = rng.randint(1, 28)
    birth = {"exact": f"{y}-{m:02d}-{d:02d}", "month": f"{y}-{m:02d}", "season": f"{y}-{m:02d}",
             "year": f"{y}", "unknown": None}[prec]
    return kind, breed, prec, birth


def test_explanation_adds_up_on_random_inputs():
    rng = random.Random(7)
    for _ in range(150):
        kind, breed, prec, birth = _random_inputs(rng)
        inputs = ps.pet_compatibility_inputs(
            pet_type=kind, breed=breed, owner_sun=rng.choice(pm.SIGNS), owner_birth_date="1990-06-15",
            pet_birth_date=birth, pet_birth_precision=prec)
        r = pm.compatibility(**inputs)
        e = r["explanation"]
        assert abs(sum(c["weight"] for c in e["components"]) - 100) < 0.05
        assert abs(sum(c["contribution"] for c in e["components"]) - e["weighted_average"]) <= 0.06
        adj = e["stretch"]["centre"] + (e["weighted_average"] - e["stretch"]["centre"]) * e["certainty"]["share"]
        assert abs(adj - e["stretch"]["input"]) <= 0.01
        raw = 50 + 50 * math.tanh((e["stretch"]["input"] - e["stretch"]["centre"]) / e["stretch"]["scale"])
        if "cap" in e["stretch"]:                     # breed only (F7): raw = min(raw, raw_max)
            raw = min(raw, e["stretch"]["cap"]["raw_max"])
        assert abs(raw - e["stretch"]["raw_score"]) <= 0.06
        assert e["display"]["score"] == r["score"] == scoring.display(e["stretch"]["raw_score"])
        assert e["band"]["key"] == r["band"] == scoring.band(r["score"])


# ─── 5. Approximate dates + gotcha day ───────────────────────────────
def test_precision_variants():
    ex = ps.calculate_pet_chart("dog", "Dalmatian", birth_date="2021-04-12", birth_date_precision="exact")
    old = ps.calculate_pet_chart("dog", "Dalmatian", 4, 2021, 12)
    assert ex["sun_signs"] == old["sun_signs"] == ["Aries"] and ex["planets"].keys() == old["planets"].keys()
    mo = ps.calculate_pet_chart("dog", "Dalmatian", birth_date="2021-05", birth_date_precision="month")
    assert mo["sun_signs"] == ["Taurus", "Gemini"] and "Sun" not in mo["planets"] and "Jupiter" in mo["planets"]
    se = ps.calculate_pet_chart("dog", "Dalmatian", birth_date="2021-04", birth_date_precision="season")
    assert se["birth_season"] == "spring" and se["sun_signs"] == ["Pisces", "Aries", "Taurus", "Gemini"]
    assert set(se["planets"]) == {"Saturn", "Uranus", "Neptune", "Pluto"}
    yr = ps.calculate_pet_chart("cat", "Korat", birth_date="2020", birth_date_precision="year")
    assert yr["sun_sign"] is None and yr["sun_signs"] == [] and not yr["planets"]
    assert [c["animal"] for c in yr["chinese_zodiac"]["signs"]] == ["Pig", "Rat"]
    un = ps.calculate_pet_chart("cat", "Korat", birth_date_precision="unknown")
    assert un["sun_signs"] == [] and un["chinese_zodiac"]["signs"] == [] and un["month_influence"] is None
    assert [n["key"] for n in un["certainty"]] == ["unknown", "add_gotcha", "no_time"]
    keys = [n["key"] for n in se["certainty"]]
    assert "season" in keys and "sun_several" in keys and "moon_unknown" in keys


def test_old_requests_infer_precision():
    assert ps.normalize_birth(birth_year=2021, birth_month=4, birth_day=12)["precision"] == "exact"
    assert ps.normalize_birth(birth_year=2021, birth_month=4)["precision"] == "month"
    assert ps.normalize_birth(birth_month=4)["precision"] == "month"          # quick check, no year
    assert ps.normalize_birth(birth_year=2021)["precision"] == "year"
    assert ps.normalize_birth()["precision"] == "unknown"


def test_southern_hemisphere_and_winter_window():
    w = ps.normalize_birth(birth_year=2021, season="winter")
    assert (w["start"], w["end"]) == (date(2020, 12, 1), date(2021, 2, 28))
    s = ps.normalize_birth(birth_year=2021, birth_month=7, precision="season", latitude=-33.9)
    assert s["season"] == "winter" and s["start"] == date(2021, 6, 1)


@pytest.mark.parametrize("kw,key", [
    ({"precision": "sometime"}, "err_precision"), ({"precision": "exact", "birth_date": "2021-04"}, "err_need"),
    ({"precision": "season", "birth_year": 2021, "season": "monsoon"}, "err_season"),
    ({"birth_date": "12/04/2021"}, "err_date_format"),
    ({"birth_date": "2999-01-01"}, "err_year"),
])
def test_birth_errors_are_localized(kw, key):
    with pytest.raises(ps.PetInputError) as ei:
        ps.normalize_birth(**kw)
    assert ei.value.key == key
    texts = {lang: ei.value.message(lang) for lang in LANGS}
    assert len(set(texts.values())) == len(LANGS) and all("{" not in t for t in texts.values())


def test_gotcha_day_chart():
    for lang in LANGS:
        c = in_lang(lang, ps.calculate_pet_chart, "cat", "Anatolian Cat", birth_date_precision="unknown",
                    adoption_date="2023-07-25")
        g = c["gotcha_day"]
        assert g["sun_sign"] == "Leo" and g["counts_in_score"] is False and g["anniversary"] == "07-25"
        assert g["title"] and g["text"] and g["note"] and "{" not in g["text"]
        assert not hits_in(g["text"] + g["note"])
    with pytest.raises(ps.PetInputError) as ei:
        ps.calculate_pet_chart("cat", "Korat", birth_date="2022-01-01", adoption_date="2999-01-01")
    assert ei.value.key == "err_adoption_future"
    with pytest.raises(ps.PetInputError) as ei:
        ps.calculate_pet_chart("cat", "Korat", birth_date="2022-05-01", adoption_date="2021-01-01")
    assert ei.value.key == "err_adoption_before"


def _syn(lang="en", owner_time="14:30", **pet):
    pet.setdefault("pet_type", "dog")
    pet.setdefault("pet_breed", "Dalmatian")
    return in_lang(lang, ps.calculate_complete_pet_synastry, owner_birth_date=datetime(1990, 6, 15),
                   owner_birth_time=owner_time, owner_latitude=41.01, owner_longitude=28.97,
                   owner_timezone_offset=3, **pet)


def test_gotcha_day_never_changes_the_score():
    a = _syn(pet_birth_date="2021-04-12")
    b = _syn(pet_birth_date="2021-04-12", pet_adoption_date="2021-07-01")
    assert a["synastry"]["compatibility_score"] == b["synastry"]["compatibility_score"]
    assert b["synastry"]["gotcha_day"]["sun_sign"] == "Cancer" and a["synastry"]["gotcha_day"] is None


def test_owner_without_birth_time():
    s = _syn(owner_time=None, pet_birth_date="2021-04-12")["synastry"]
    assert "owner_no_time" in [n["key"] for n in s["certainty"]]
    assert not any(a["owner_planet"] in ("North Node", "South Node", "Ascendant") for a in s["synastry_aspects"])


# ─── 2/3. No contradictions on 200 random pets ───────────────────────
def _all_text(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _all_text(v)
    elif isinstance(o, list):
        for v in o:
            yield from _all_text(v)


def test_no_contradictions_in_200_random_results():
    rng = random.Random(20261229)
    shared = {lang: pi.T.get(lang, {}).get("str_5", "Shared {el} element").split("{")[0] for lang in LANGS}
    shared["en"] = "Shared "
    for i in range(200):
        kind, breed, prec, birth = _random_inputs(rng)
        lang = LANGS[i % 4]
        r = _syn(lang, pet_type=kind, pet_breed=breed, pet_birth_date=birth, pet_birth_date_precision=prec)
        s, chart = r["synastry"], r["pet_chart"]
        suns = chart["sun_signs"]
        ec, sc = s["element_compatibility"], s["sign_compatibility"]
        # element: Sun vs temperament never mixed; "same/shared" only with a certain Sun sign
        assert ec["temperament_element"] == chart["temperament_element"] == ps.get_breeds_for_pet_type(kind)[breed]["element_affinity"]
        assert ec["pet_elements"] == [pm.ELEMENT[x] for x in suns]
        if len(suns) != 1:
            assert ec["pet_element"] is None and sc["pet_sun"] is None
            assert not any(x.startswith(shared[lang]) for x in s["dynamics"]["natural_strengths"])
            assert s["dynamics"]["primary_bond_basis"] == "temperament"
        # the pet's own possible Sun signs are never 'growth owner signs'
        assert not set(suns) & set(chart["growth_signs"])
        # summary from the same band as the score
        assert s["band"] == scoring.band(s["compatibility_score"])
        assert s["summary"] == in_lang(lang, ps._generate_summary, s["compatibility_score"], kind)
        assert sc["description"] == pi.say(lang, "rel_" + sc["relation"], sign=pi.sign_name(lang, sc["owner_sun"]))
        # one energy source
        assert chart["adjusted_energy"] == chart["energy_level"] == ps.get_breeds_for_pet_type(kind)[breed]["energy_level"]
        # aspect wording follows the aspect type
        for a in s["synastry_aspects"]:
            assert a["kind"] == ("flow" if a["aspect"] in ("Conjunction", "Trine", "Sextile") else "growth")
        # traits stable and unique
        assert len(chart["combined_traits"]) == len(set(chart["combined_traits"]))
        # tone policy on everything the user reads
        bad = [t for t in _all_text({"s": s, "c": {k: chart[k] for k in ("temperament_text", "certainty",
                                                                        "month_influence", "gotcha_day")}})
               if hits_in(t)]
        assert not bad, bad
        assert not [t for t in _all_text(s) if "{" in t and "}" in t]


def test_combined_traits_order_is_deterministic():
    a = ps.calculate_pet_chart("cat", "Siamese", 3, 2022)["combined_traits"]
    assert a == list(dict.fromkeys(ps.CAT_BREEDS["Siamese"]["traits"] + ps.BIRTH_MONTH_INFLUENCES[3]["traits"]))


def test_sextile_never_gets_growth_wording():
    for lang in LANGS:
        en_flow = in_lang(lang, ps._generate_aspect_interpretation, "Venus", "Moon", "Sextile", "cat", 0.1)
        en_flow2 = in_lang(lang, ps._generate_aspect_interpretation, "Venus", "Moon", "Trine", "cat", 9)
        assert en_flow["pet_behavior"] == en_flow2["pet_behavior"]


# ─── 6. Daily card ───────────────────────────────────────────────────
def _card(lang="en", day=date(2026, 12, 29), sun=("Aries",), breed="Dalmatian", kind="dog", key="k"):
    return pet_daily.card(pet_type=kind, breed=breed, breed_data=ps.get_breeds_for_pet_type(kind)[breed],
                          sun_signs=list(sun), day=day, tz_offset=1, lang=lang, key=key)


def test_daily_card_is_deterministic_and_language_independent():
    a, b = _card(), _card()
    assert a == b
    cards = {lang: _card(lang) for lang in LANGS}
    assert len({c["mood"]["key"] for c in cards.values()}) == 1
    assert len({c["action"]["key"] for c in cards.values()}) == 1
    assert len({c["line"] for c in cards.values()}) == len(LANGS)
    for c in cards.values():
        assert "{" not in c["line"] + c["action"]["text"] + c["why"] + c["sky"] + c["notice"]["text"]
        assert c["line"].startswith(c["sky"]) and c["line"].endswith(c["notice"]["text"])
        assert c["phase"]["key"] in pet_daily.PHASE
        assert not hits_in(c["line"] + c["action"]["text"] + c["why"] + c["note"])


def test_daily_card_varies_over_days_and_pets():
    from datetime import timedelta
    moods, actions = set(), set()
    for kind, breed, sun in (("dog", "Dalmatian", ("Aries",)), ("cat", "Persian", ()), ("dog", "Basset Hound", ("Cancer", "Leo"))):
        for i in range(60):
            c = _card(day=date(2026, 1, 1) + timedelta(days=i), sun=sun, breed=breed, kind=kind)
            moods.add(c["mood"]["key"])
            actions.add(c["action"]["key"])
    assert len(moods) >= 5 and len(actions) >= 25


def test_daily_pools_have_full_variety():
    for mood in pet_daily.MOODS:
        assert len(pet_daily.ACTIONS[mood]) == 8
        for sp in ("cat", "dog"):
            pool = pet_daily.NOTICE[mood][sp]
            assert len(pool) == 5 and all(set(e) == set(LANGS) for e in pool)
            assert len({e["en"] for e in pool}) == 5
        for e in pet_daily.ACTIONS[mood]:
            for sp in (("cat", "dog") if "cat" in e else (None,)):
                texts = e[sp] if sp else e
                assert set(texts) == set(LANGS) and len(set(texts.values())) == len(LANGS)


def test_daily_sky_and_phase_pools():
    assert set(pet_daily.SKY) == set(ps.SIGNS)
    for sign, pool in pet_daily.SKY.items():
        assert len(pool) == 2 and all(set(e) == set(LANGS) for e in pool)
    for ph, pool in pet_daily.PHASE.items():
        assert len(pool) == 3 and all(set(e) == set(LANGS) for e in pool)
    assert set(pet_daily.CALLBACKS) == {"liked", "disliked", "same_mood", "first_card"}


def test_daily_sky_line_is_true_to_the_moon():
    from datetime import timedelta
    for i in range(40):
        d = date(2026, 3, 1) + timedelta(days=i)
        c = _card(day=d)
        m = c["moon"]
        part = pet_daily.ingress_part(pet_daily.ingress_hour(d, 1)) if len(m["signs_today"]) > 1 else None
        if part:
            assert c["sky"] == pet_daily.SKY_CHANGE[part]["en"].format(a=m["signs_today"][0], b=m["signs_today"][-1])
        else:
            assert m["sign"] in c["sky"]
        assert c["moon"]["phase"] == pet_daily.phase_key(d, 1)
        shown = d.timetuple().tm_yday % 3 == 0 or \
            pet_daily.phase_key(d, 1) != pet_daily.phase_key(d - timedelta(days=1), 1)
        assert c["phase"]["show"] == shown
        assert c["phase"]["text"] in [e["en"] for e in pet_daily.PHASE[c["phase"]["key"]]]


def test_daily_route_contract():
    from pet_daily_routes import DailyRequest, daily_card, pet_daily_router
    assert pet_daily_router.prefix == "/pet"
    req = DailyRequest(pet={"pet_type": "dog", "breed": "dalmaçyalı", "birth_date": "2021-04-12",
                            "birth_date_precision": "exact", "adoption_date": "2021-07-01"},
                       date="2026-12-29", tz_offset=1)
    r = in_lang("tr", lambda: asyncio.run(daily_card(req)))
    assert r["success"] and r["breed"] == "Dalmatian" and r["breed_display_name"] == "Dalmaçyalı"
    assert r["mood"]["key"] in pet_daily.MOODS and r["action"]["minutes"] == 2
    bad = DailyRequest(pet={"pet_type": "dog", "breed": "dalmatain"}, date="2026-12-29")
    resp = in_lang("ru", lambda: asyncio.run(daily_card(bad)))
    body = json.loads(resp.body)
    assert resp.status_code == 422 and body["suggestions"][0]["name"] == "Dalmatian"
    assert body["mixed_breed"]["display_name"] == "Метис"
    resp = asyncio.run(daily_card(DailyRequest(pet={"pet_type": "fish", "breed": "x"})))
    assert resp.status_code == 422


# ── Round 3 N3 / N11: Moon ingress wording and phase buckets ─────────
def test_daily_ingress_only_in_waking_hours_with_time_of_day():
    """N3: 'Moon changes sign' only for local 08:00–22:00 ingresses, worded
    morning / afternoon / evening; a night ingress uses the noon sign line."""
    import swisseph as swe
    import pet_model as pm
    seen = set()
    for i in range(120):
        d = date(2026, 1, 1) + timedelta(days=i)
        h = pet_daily.ingress_hour(d, 3)
        signs = pm._day_signs(d, swe.MOON, 3)
        assert (h is None) == (len(signs) == 1)
        if h is not None:   # the bisected hour really is the sign boundary (±1 min)
            jd0 = pm._jd(d, -3)
            assert pm._sign(pm._lon(jd0 + (h - 1 / 60) / 24, swe.MOON)) == signs[0]
            assert pm._sign(pm._lon(jd0 + (h + 1 / 60) / 24, swe.MOON)) == signs[1]
        part = pet_daily.ingress_part(h)
        sky = pet_daily.sky_line(pet_daily.moon_today(d, 3), "en", "k", d)
        if part:
            seen.add(part)
            assert sky.startswith("The Moon moves from")
            assert {"morning": "this morning", "afternoon": "this afternoon", "evening": "this evening"}[part] in sky
        else:
            assert "moves from" not in sky
            assert pet_daily.moon_today(d, 3)["sign"] in sky
        if h is not None and not (8 <= h < 22):
            seen.add("night")
    assert seen == {"morning", "afternoon", "evening", "night"}
    assert [pet_daily.ingress_part(x) for x in (7.99, 8, 11.99, 12, 16.99, 17, 21.99, 22, None)] == \
        [None, "morning", "morning", "afternoon", "afternoon", "evening", "evening", None, None]
    for part, by_lang in pet_daily.SKY_CHANGE.items():
        assert set(by_lang) == set(LANGS)


def test_phase_buckets_centred_and_narrow():
    """N11: new / full are ±22.5° around 0° / 180°."""
    import swisseph as swe
    import pet_model as pm
    counts = {}
    for i in range(365):
        d = date(2026, 1, 1) + timedelta(days=i)
        jd = pm._jd(d, 12)
        e = (pm._lon(jd, swe.MOON) - pm._lon(jd, swe.SUN)) % 360
        k = pet_daily.phase_key(d, 0)
        counts[k] = counts.get(k, 0) + 1
        if k == "new":
            assert e < 22.5 or e >= 337.5
        if k == "full":
            assert 157.5 <= e < 202.5
    # about 3–4 days per lunation each for new and full
    assert 40 <= counts["new"] <= 50 and 40 <= counts["full"] <= 50
