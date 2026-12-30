"""Round-2 doctrine / calculation / text fixes on the human side
(astro_calculator, chart_analyzer, natal_interpreter, synastry_i18n,
aspect_interpretations)."""
import inspect
import re
from datetime import datetime, timedelta

import pytest

import aspect_interpretations as ai
import astro_calculator as ac
import chart_analyzer as ca
import natal_interpreter as ni
import synastry_i18n as si
from i18n import set_lang, _lang_var

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")
CHALLENGE = re.compile(r"challeng|zorlayıc|挑战|непрост|напряжённ", re.I)
HEALTH = re.compile(r"\billness|disease|chronic|depress|addict|substance|dangerous|"
                    r"hastalı|depresyon|süregen|болезн|депресс|хроническ|疾病|抑郁|成瘾|慢性", re.I)
PET_WORDS = re.compile(r"\bpet|evcil|питом|宠物|mazlíč|पालतू", re.I)


def _in(lang, fn, *a, **k):
    tok = set_lang(lang)
    try:
        return fn(*a, **k)
    finally:
        _lang_var.reset(tok)


def _diana(time="19:45"):
    return ac.calculate_natal_chart(datetime(1961, 7, 1), time, 52 + 50 / 60, 0.5, 1)


def _charles(time="21:14"):
    return ac.calculate_natal_chart(datetime(1948, 11, 14), time, 51.5, -0.12, 0)


def _texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _texts(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _texts(v)


# ─── fixed charts ─────────────────────────────────────────────────────
def test_diana_chart():
    c = _diana()
    p, h = c["planets"], c["houses"]
    assert (p["Sun"]["sign"], p["Sun"]["degree"]) == ("Cancer", 9)
    assert (p["Moon"]["sign"], p["Moon"]["degree"]) == ("Aquarius", 25)
    assert (h["ascendant"]["sign"], h["ascendant"]["degree"]) == ("Sagittarius", 18)
    assert (h["midheaven"]["sign"], h["midheaven"]["degree"]) == ("Libra", 23)
    assert c["time_known"] is True and c["time_standard"] == "standard"


def test_einstein_uses_longitude_lmt():
    # 1879-03-14 11:30 LMT Ulm 48N24 10E00 (Astro-Databank AA): Asc 11°38' Cancer,
    # MC 12°51' Pisces. The client sends the tz-database LMT of Berlin (+0:53).
    c = ac.calculate_natal_chart(datetime(1879, 3, 14), "11:30", 48.4, 10.0, 53.47 / 60)
    assert c["time_standard"] == "LMT"
    assert c["timezone_offset_used"] == pytest.approx(10 / 15, abs=1e-4)
    asc, mc = c["houses"]["ascendant"], c["houses"]["midheaven"]
    assert asc["sign"] == "Cancer" and abs(asc["degree"] + asc["minutes"] / 60 - (11 + 38 / 60)) < 0.1
    assert mc["sign"] == "Pisces" and abs(mc["degree"] + mc["minutes"] / 60 - (12 + 51 / 60)) < 0.1
    assert c["planets"]["Sun"]["sign"] == "Pisces" and c["planets"]["Sun"]["degree"] == 23
    assert c["planets"]["Moon"]["sign"] == "Sagittarius"


def test_modern_birth_keeps_given_offset():
    c = ac.calculate_natal_chart(datetime(1990, 6, 15), "14:30", 41.0, 29.0, 3)
    assert c["time_standard"] == "standard" and c["timezone_offset_used"] == 3


def test_south_node_moves_with_north_node():
    for d in (datetime(1961, 7, 1), datetime(1990, 3, 3), datetime(2005, 9, 9)):
        p = ac.calculate_natal_chart(d, "12:00", 50, 10, 1)["planets"]
        assert p["South Node"]["retrograde"] == p["North Node"]["retrograde"]
        assert p["South Node"]["speed"] == p["North Node"]["speed"]
        assert p["South Node"]["speed_formatted"] == p["North Node"]["speed_formatted"]


def test_no_rounding_into_next_sign():
    assert ac.decimal_to_dm(29 + 59.6 / 60) == (29, 59)
    assert ac.decimal_to_dm(12 + 59.6 / 60) == (13, 0)
    assert ac.decimal_to_dms(29.999999, limit=30) == (29, 59, 59)


# ─── unknown birth time ───────────────────────────────────────────────
def _moon_edge_day():
    d = datetime(2001, 1, 1)
    for _ in range(60):
        c = ac.calculate_natal_chart(d, None, 50, 10, 1)
        if c["moon_uncertain"]:
            return c
        d += timedelta(days=1)
    raise AssertionError("no Moon near a sign edge in 60 days")


@pytest.mark.parametrize("t", [None, ""])
def test_unknown_time_chart(t):
    c = _diana(t)
    assert c["time_known"] is False
    assert c["houses"] is None and c["ascendant_sign"] is None and c["house_system"] is None
    assert all("house" not in v for v in c["planets"].values())
    assert all(a.get("uncertain") for a in c["aspects"] if "Moon" in (a["planet1"], a["planet2"]))
    assert c["time_note"]


def test_uncertain_moon_flag_and_note_in_4_languages():
    c = _moon_edge_day()
    assert c["planets"]["Moon"]["uncertain"] is True
    for lang in LANGS:
        r = _in(lang, ni.interpret_natal, c)
        moon = next(p for p in r["placements"] if p["point"] == "Moon")
        assert moon["uncertain"] is True and r["moon_note"]
        assert r["time_known"] is False and r["time_note"]
        assert not r["stelliums"]["house_stelliums"]
        assert all("Moon" not in (a["planet1"], a["planet2"])
                   for a in r["partile_aspects"] + r["tight_aspects"])
        assert r["chart_ruler"] is None
        assert not [p for p in r["placements"] if p["point"] in ("Ascendant", "Midheaven")]
        assert all(p["house"] is None and p["house_text"] is None for p in r["placements"])


# ─── natal readings: angles + chart ruler ─────────────────────────────
@pytest.mark.parametrize("lang", LANGS)
def test_ascendant_mc_readings_and_chart_ruler(lang):
    r = _in(lang, ni.interpret_natal, _diana())
    pts = {p["point"]: p for p in r["placements"]}
    assert pts["Ascendant"]["sign"] == "Sagittarius" and pts["Ascendant"]["sign_text"]["text"]
    assert pts["Midheaven"]["sign"] == "Libra" and pts["Midheaven"]["sign_text"]["text"]
    assert pts["Ascendant"]["house"] is None
    ru = r["chart_ruler"]
    assert ru["planet"] == "Jupiter" and ru["sign"] == "Aquarius" and ru["house"] == 2
    assert r["headlines"][0] == ru["text"]
    if lang != "en":   # translated, not the English fallback
        assert "Chart ruler" not in ru["text"]
        assert pts["Ascendant"]["sign_text"]["text"] != ac.__name__


def test_time_known_false_argument_wins():
    r = ni.interpret_natal(_diana(), time_known=False)
    assert r["chart_ruler"] is None and r["time_known"] is False


# ─── chart analyzer doctrine ──────────────────────────────────────────
def _chart(**signs):
    return {"planets": {p: {"sign": s} for p, s in signs.items()}}


def test_mutual_reception_needs_two_signs():
    assert ca.detect_mutual_receptions(_chart(Mars="Scorpio", Pluto="Scorpio")) == []
    assert ca.detect_mutual_receptions(_chart(Venus="Aries", Mars="Libra"))[0]["pair"] == ["Mars", "Venus"]


def test_reception_wording_tr():
    r = _in("tr", ca.detect_mutual_receptions, _chart(Venus="Aries", Mars="Libra"))
    assert "Karşılıklı kabul (resepsiyon)" in r[0]["note"]


def test_stelliums_ignore_nodes_and_outer_planets():
    st = ca.detect_stelliums(_chart(Uranus="Capricorn", Neptune="Capricorn", **{
        "North Node": "Capricorn", "South Node": "Cancer"}, Sun="Capricorn", Mercury="Capricorn"))
    assert st["sign_stelliums"] == []
    st = ca.detect_stelliums(_chart(Sun="Leo", Moon="Leo", Mercury="Leo", Pluto="Leo"))
    assert st["sign_stelliums"][0]["planets"] == ["Sun", "Moon", "Mercury"]
    assert st["sign_stelliums"][0]["with"] == ["Pluto"]
    chart = {"planets": {p: {"sign": "Leo", "house": 5} for p in ("Sun", "Moon", "Venus")}}
    assert ca.detect_stelliums(chart, time_known=False)["house_stelliums"] == []
    assert ca.detect_stelliums(chart)["house_stelliums"][0]["house"] == 5


def test_partile_headlines_majors_only_and_no_node_duplicates():
    chart = {"planets": {"Sun": {"sign": "Leo"}, "Moon": {"sign": "Aries"}},
             "aspects": [
                 {"planet1": "Sun", "planet2": "Moon", "aspect": "Semisquare", "orb": 0.2},
                 {"planet1": "Sun", "planet2": "North Node", "aspect": "Sextile", "orb": 0.3},
                 {"planet1": "Sun", "planet2": "South Node", "aspect": "Trine", "orb": 0.3},
             ]}
    a = ca.analyze_chart(chart)
    assert [(x["planet2"]) for x in a["partile_aspects"]] == ["Moon", "North Node"]
    heads = " ".join(a["headlines"])
    assert "semisquare" not in heads.lower() and "North Node" in heads and "South Node" not in heads


@pytest.mark.parametrize("lang", LANGS)
def test_mercury_pisces_detriment_and_fall(lang):
    d = _in(lang, ca.dignity_status, "Mercury", "Pisces")
    assert d["status"] == "detriment" and d["also"] == ["fall"] and d["strength"] == -6
    assert d["label"] and d["note"]


# ─── synastry ─────────────────────────────────────────────────────────
def test_synastry_aspect_rules():
    s = ac.calculate_synastry(_diana(), _charles(), "romantic")
    asp = s["synastry_aspects"]
    names = {a["person1_planet"] for a in asp} | {a["person2_planet"] for a in asp}
    assert "South Node" not in names
    assert {a["aspect"] for a in asp} <= set(ac.SYNASTRY_MAJORS)
    for a in asp:
        lim = 7 if {"Sun", "Moon"} & {a["person1_planet"], a["person2_planet"]} else 6
        assert a["orb"] <= lim
        assert not ({a["person1_planet"], a["person2_planet"]} <= ac.GENERATIONAL)
    assert s["angles_included"] is True
    assert {"Ascendant", "Midheaven"} & names
    s2 = ac.calculate_synastry(_diana(None), _charles(), "romantic")
    names2 = {a["person1_planet"] for a in s2["synastry_aspects"]} | \
             {a["person2_planet"] for a in s2["synastry_aspects"]}
    assert s2["angles_included"] is False and not ({"Ascendant", "Midheaven"} & names2)
    assert all(a.get("uncertain") for a in s2["synastry_aspects"] if a["person1_planet"] == "Moon")
    minors = ac.calculate_synastry(_diana(), _charles(), include_minor_aspects=True)
    assert all(a["orb"] <= 2 for a in minors["synastry_aspects"] if a["aspect"] in ac.SYNASTRY_MINORS)


def test_binding_conjunctions_not_scored_as_best():
    w = lambda p1, p2: ac.synastry_aspect_weight(
        {"person1_planet": p1, "person2_planet": p2, "aspect": "Conjunction", "orb": 0})
    assert w("Saturn", "Sun") < w("Venus", "Sun") / 3
    assert abs(w("Pluto", "Moon")) < 1.0
    assert w("Saturn", "Mars") < 0
    assert "Astro.com" not in inspect.getsource(ac)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("rtype", ["romantic", "friendship", "family", "work"])
def test_human_synastry_has_no_pet_wording(lang, rtype):
    s = _in(lang, ac.calculate_synastry, _diana(), _charles(), rtype)
    assert s["relationship_type"] == rtype
    texts = list(_texts([s["synastry_aspects"], s["recommendations"]]))
    assert texts and not [t for t in texts if PET_WORDS.search(t)]
    assert not [t for t in texts if CHALLENGE.search(t) or HEALTH.search(t)]
    assert s["recommendations"]["training_tips"] == []
    a = s["synastry_aspects"][0]
    assert a["aspect_interpretation"]["title"] and a["aspect_interpretation"]["meaning"]


@pytest.mark.parametrize("lang", LANGS)
def test_pet_owner_synastry_keeps_pet_wording(lang):
    s = _in(lang, ac.calculate_synastry, _diana(), _charles(), "pet_owner")
    texts = " ".join(a["interpretation"] for a in s["synastry_aspects"])
    assert PET_WORDS.search(texts) and s["recommendations"]["training_tips"]
    assert not CHALLENGE.search(texts)


def test_romantic_and_friendship_texts_differ():
    r = ac.calculate_synastry(_diana(), _charles(), "romantic")["synastry_aspects"][0]
    f = ac.calculate_synastry(_diana(), _charles(), "friendship")["synastry_aspects"][0]
    assert r["interpretation"] != f["interpretation"]


def test_synastry_text_is_not_the_natal_library():
    s = ac.calculate_synastry(_diana(), _charles(), "romantic")
    for a in s["synastry_aspects"]:
        natal = ai.interpret(a["person1_planet"], a["aspect"], a["person2_planet"])
        assert a["aspect_interpretation"]["meaning"] != natal["meaning"]
        assert "their" in a["aspect_interpretation"]["meaning"]


def test_annotate_keeps_synastry_field_and_reads_two_people():
    a = [{"person1_planet": "Sun", "person2_planet": "Moon", "aspect": "Trine", "orb": 1}]
    ai.annotate_aspect_list(a, field="aspect_interpretation")
    assert "their Moon" in a[0]["aspect_interpretation"]["meaning"]
    pre = [{"person1_planet": "Sun", "person2_planet": "Moon", "aspect": "Trine",
            "aspect_interpretation": {"title": "x", "meaning": "y", "keywords": []}}]
    ai.annotate_aspect_list(pre, field="aspect_interpretation")
    assert pre[0]["aspect_interpretation"]["meaning"] == "y"


def test_same_element_only_when_suns_certain():
    c1, c2 = _diana(), _charles()
    c2["planets"]["Sun"]["sign"] = "Pisces"            # Cancer + Pisces = water
    recs = ac.calculate_synastry(c1, c2, "romantic")["recommendations"]["strengths"]
    assert any("Water" in r for r in recs)
    c2["planets"]["Sun"]["uncertain"] = True
    recs = ac.calculate_synastry(c1, c2, "romantic")["recommendations"]["strengths"]
    assert not any("Water" in r for r in recs)


def test_relationship_type_aliases():
    assert si.normalize_type("Love") == "romantic"
    assert si.normalize_type("colleague") == "work"
    assert si.normalize_type("pet") == "pet_owner"
    assert si.normalize_type("whatever") == "general"


# ─── generic aspect text ──────────────────────────────────────────────
POINTS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
          "Neptune", "Pluto", "North Node", "South Node", "Ascendant", "Midheaven"]


@pytest.mark.parametrize("lang", LANGS)
def test_generic_aspect_template_reads_for_every_pair(lang):
    bad = ("are easy doorway", "adds unique dimension", "with the medium of", "are fused as one")
    for i, p1 in enumerate(POINTS):
        for p2 in POINTS[i + 1:]:
            for asp in ac.ASPECTS:
                r = _in(lang, ai.interpret, p1, asp, p2)
                assert r["title"] and r["meaning"] and "{" not in r["meaning"]
                assert not any(b in r["meaning"] for b in bad)
                assert not CHALLENGE.search(r["meaning"]) and not HEALTH.search(r["meaning"])


def test_bespoke_keys_are_canonical():
    for k in ai.ASPECTS:
        assert k[1] in ac.ASPECTS and k[0] <= k[2], k
    assert ai.lookup("Sun", "Conjunction", "Mars")["title"] == "Sun conjunction Mars"


# ─── source tables: owner rules ───────────────────────────────────────
def test_no_challenge_or_health_words_in_my_tables():
    import json, os
    import planet_in_sign, planet_in_house
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    blobs = list(_texts([planet_in_sign.INTERPRETATIONS, planet_in_house.INTERPRETATIONS,
                         ai.ASPECTS, ai.ASPECT_TEXTURE, si.TYPE_LINES, si.PAIR_LINES,
                         si.PAIR_PRED, si.REC, si.PRACTICES, si.PET_TEMPLATES]))
    for lang in ("tr", "ru", "zh", "cs", "hi"):
        for f in ("aspect_interpretations.ASPECTS", "planet_in_sign.INTERPRETATIONS",
                  "planet_in_house.INTERPRETATIONS"):
            with open(os.path.join(here, "locales", lang, f + ".json"), encoding="utf-8") as fh:
                blobs += list(_texts(json.load(fh)))
    assert not [b for b in blobs if CHALLENGE.search(b)]
    assert not [b for b in blobs if HEALTH.search(b)]


def test_zh_semisquare_name():
    import natal_i18n as nl
    assert nl.aspect("zh", "Semisquare") == "半四分相"
