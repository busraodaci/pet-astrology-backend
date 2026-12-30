"""Round 3 findings (docs/reviews/ROUND3_FINDINGS.md): astrologer N2–N5, N7,
R2-02, R2-20, Lunar New Year 2034, the P2 wording items and D5/D8/D10."""
import re
from datetime import date, datetime, timedelta

import pytest

from i18n import _lang_var, set_lang
from locales import localized

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
         "Sagittarius", "Capricorn", "Aquarius", "Pisces"]


@pytest.fixture
def lang():
    tokens = []

    def _set(code):
        tokens.append(set_lang(code))
    yield _set
    for t in reversed(tokens):
        _lang_var.reset(t)


# ── N2: South Node texts ─────────────────────────────────────────────
@pytest.mark.parametrize("code", LANGS)
def test_south_node_has_written_sign_and_house_texts(code, lang):
    import planet_in_house as ph
    import planet_in_sign as ps
    lang(code)
    north_sign = localized(ps.INTERPRETATIONS, "planet_in_sign", "INTERPRETATIONS", code)["North Node"]
    for s in SIGNS:
        e = ps.interpret_planet_in_sign("South Node", s)
        assert "tandem" not in e["text"] and "takes on the qualities" not in e["text"]
        assert "планет" not in e["text"] and "планет" not in e["title"]
        assert e["text"] != north_sign[s]["text"] and len(e["keywords"]) >= 2
    for h in range(1, 13):
        e = ph.interpret_planet_in_house("South Node", h)
        assert "tandem" not in e["text"] and "планет" not in e["text"]
        assert not re.search(r"\b(1th|2th|3th|11st|12nd|13rd)\b", e["title"] + " ".join(e["keywords"]))


def test_south_node_pairs_with_the_opposite_north_node():
    import planet_in_house as ph
    import planet_in_sign as ps
    from natal_story import ordinal_en
    for i, s in enumerate(SIGNS):
        assert f"North Node in {SIGNS[(i + 6) % 12]}" in ps.INTERPRETATIONS["South Node"][s]["text"]
    for h in range(1, 13):
        assert f"North Node in the {ordinal_en((h + 5) % 12 + 1)} house" in ph.INTERPRETATIONS["South Node"][h]["text"]


def test_fallbacks_have_correct_ordinals_and_no_house_hint(lang):
    import planet_in_house as ph
    import planet_in_sign as ps
    lang("en")
    assert ph.interpret_planet_in_house("Vesta", 2)["keywords"][1] == "2nd house"
    assert ph.interpret_planet_in_house("Vesta", 11)["keywords"][1] == "11th house"
    assert "house" not in ps.interpret_planet_in_sign("Vesta", "Leo")["text"]
    for code in ("tr", "ru", "zh", "cs", "hi"):
        lang(code)
        t = ps.interpret_planet_in_sign("Vesta", "Leo")["text"]
        assert "планет" not in t and "ev yerleşim" not in t and "宫位" not in t


def test_natal_without_time_has_no_house_wording_for_nodes(lang):
    import astro_calculator as ac
    import natal_interpreter as ni
    ch = ac.calculate_natal_chart(datetime(1990, 5, 17), None, 41, 29, 3)
    for code in LANGS:
        lang(code)
        sn = next(p for p in ni.interpret_natal(ch, time_known=False)["placements"] if p["point"] == "South Node")
        assert sn["house"] is None and sn["house_text"] is None
        assert "tandem" not in sn["sign_text"]["text"]


# ── N3 / N11 are in test_pet_launch.py (ingress window, phase buckets) ──

# ── N4: Sabian Gemini 12 / Libra 28 ──────────────────────────────────
def test_sabian_gemini_12_and_libra_28_images():
    from sabian_data import SABIAN_SYMBOLS
    from sabian_meanings import MEANINGS
    g12, l28 = SABIAN_SYMBOLS[71], SABIAN_SYMBOLS[207]
    assert (g12["sign"], g12["degree"], l28["sign"], l28["degree"]) == ("Gemini", 12, "Libra", 28)
    assert "girl" in g12["symbol"] and "upside down" not in g12["symbol"]
    assert MEANINGS[71]["keyword"] == "SELF-ASSERTION"
    assert "Light" in l28["symbol"] and "gloomy" not in l28["symbol"]
    assert MEANINGS[207]["keyword"] == "BRIGHTENING"
    for code in ("tr", "ru", "zh", "cs", "hi"):
        sym = localized(SABIAN_SYMBOLS, "sabian_data", "SABIAN_SYMBOLS", code)
        mean = localized(MEANINGS, "sabian_meanings", "MEANINGS", code)
        for i in (71, 207):
            assert sym[i]["symbol"] != SABIAN_SYMBOLS[i]["symbol"]
            assert mean[i]["keyword"] != MEANINGS[i]["keyword"]


# ── N5: Egyptian intro + articles ────────────────────────────────────
@pytest.mark.parametrize("code,marker", [("en", "In this reading, built on the 36 Egyptian decans"),
                                         ("tr", "36 Mısır dekanı üzerine kurulu bu okumada"),
                                         ("ru", "В этом прочтении, построенном на 36 египетских деканах"),
                                         ("zh", "这份解读以三十六个埃及十度区间为基础")])
def test_egyptian_intro_is_framed_as_this_reading(code, marker, lang):
    import egyptian_decans as ed
    lang(code)
    sun, moon, asc = (ed.decan_for_longitude(x) for x in (99.6, 200.2, 15.0))
    for decans in ({"sun": sun, "moon": moon, "ascendant": asc}, {"sun": sun, "moon": moon}, {"sun": sun}):
        intro = ed.face_combination_narrative(decans)["intro"]
        assert intro.startswith(marker), intro
        assert "Egyptian astrology" not in intro and "Mısır astrolojisinde" not in intro


def test_egyptian_ruled_by_the_lights(lang):
    import egyptian_decans as ed
    lang("en")
    seen = set()
    for n in range(36):
        d = ed.decan_for_longitude(n * 10 + 5)
        p = ed._slot_paragraph("sun", d)
        if d["ruler"] in ("Sun", "Moon"):
            assert f"ruled by the {d['ruler']}." in p
            seen.add(d["ruler"])
        else:
            assert f"ruled by {d['ruler']}." in p
    assert seen == {"Sun", "Moon"}


# ── R2-02: synastry strengths per relationship type ──────────────────
def test_synastry_strengths_depend_on_relationship_type():
    import synastry_i18n as si
    aspects = [{"person1_planet": "Venus", "person2_planet": "Sun", "aspect": "Trine"},
               {"person1_planet": "Moon", "person2_planet": "Moon", "aspect": "Trine"},
               {"person1_planet": "Mercury", "person2_planet": "Mars", "aspect": "Sextile"}]
    for code in LANGS:
        out = {rt: tuple(si.recommendations(code, rt, aspects, {}, {})["strengths"])
               for rt in ("romantic", "friendship", "family", "work", "general")}
        assert len(set(out.values())) == 5, (code, out)
        assert all(out.values())
        for rt, d in si.REC_BY_TYPE[code].items():
            assert set(d) == set(si.REC_BY_TYPE["en"][rt])
    assert not any("ffection" in s for s in si.recommendations("en", "work", aspects, {}, {})["strengths"])


# ── R2-20: pet energy tiers, no aspect claims, N7 grammar ────────────
def test_pet_energy_four_is_never_balanced_and_no_aspect_claims(lang):
    import pet_synastry as ps
    lang("en")
    assert [ps.energy_tier(e) for e in (1, 2, 3, 4, 5)] == ["calm", "calm", "balanced", "active", "active"]
    breed = {"energy_level": 4, "independence": 3, "affection": 3, "intelligence": 3,
             "grooming_needs": 2, "social_with_strangers": 3}
    dyn = ps._generate_dynamics("Earth", None, breed, "dog", [], "Fire")
    assert not any("Balanced energy" in s for s in dyn["natural_strengths"])
    assert "energetic" in dyn["activity_harmony"]
    flow = [{"aspect": "Trine"}] * 4 + [{"aspect": "Square"}] * 3
    rec = ps._generate_pet_recommendations("dog", breed, "Earth", flow)
    text = " ".join(rec["strengths_to_leverage"] + rec["challenges_to_address"])
    assert "planetary harmony" not in text and "aspects are growth points" not in text
    assert ps.ASPECTS_SCORED is False


def test_pet_aspect_meaning_verb_agreement(lang):
    import pet_synastry as ps
    lang("en")
    assert "vitality form a" in ps._generate_aspect_interpretation("Sun", "Moon", "Trine", "cat", 5)["meaning"]
    assert "style forms a" in ps._generate_aspect_interpretation("Mercury", "Moon", "Trine", "cat", 5)["meaning"]


# ── Lunar New Year 2034 (leap 11th month of 2033) ────────────────────
def test_chinese_year_across_the_2033_leap_month():
    import pet_model as pm
    assert pm.chinese_year(date(2034, 1, 25))["year"] == 2033
    assert pm.chinese_year(date(2034, 2, 18))["year"] == 2033
    assert pm.chinese_year(date(2034, 2, 19))["year"] == 2034


# ── P2 wording ───────────────────────────────────────────────────────
def test_galactic_power_words_fit_the_template(lang):
    import mayan_calculator as mc
    import mayan_data as md
    lang("en")
    seals = md.SOLAR_SEALS.values() if isinstance(md.SOLAR_SEALS, dict) else md.SOLAR_SEALS
    verbs = {"unify", "stabilise", "activate", "inspire", "harmonise", "realise", "perfect",
             "dedicate", "transcend", "communicate", "equalise", "purify", "create", "ascend"}
    for e in list(md.GALACTIC_TONES) + list(seals):
        assert mc.power_noun_en(e["power"]) not in verbs, e["power"]
    for k in range(0, 260, 7):
        n = mc.galactic_signature(date(1990, 1, 1) + timedelta(days=k))["narrative"]
        assert "place of realise" not in n["tone_paragraph"]
        assert not re.search(r"\b(1th|2th|3th|11st|12nd|13rd)\b", n["tone_paragraph"])


def test_dominates_only_with_a_personal_planet_and_stellium_lists_outers(lang):
    import chart_analyzer as ca
    ch = {"planets": {"Sun": {"sign": "Capricorn", "house": 10}, "Mercury": {"sign": "Capricorn", "house": 10},
                      "Venus": {"sign": "Capricorn", "house": 10}, "Uranus": {"sign": "Capricorn", "house": 10},
                      "Neptune": {"sign": "Capricorn", "house": 10}},
          "aspects": [{"planet1": "Uranus", "planet2": "Neptune", "aspect": "Conjunction", "orb": 0.4},
                      {"planet1": "Sun", "planet2": "Pluto", "aspect": "Square", "orb": 0.6}]}
    for code, outer, uranus in (("en", "(with Uranus, Neptune)", "Partile Uranus"),
                                ("tr", "(Uranüs, Neptün eşliğinde)", "Tam açı: Uranüs"),
                                ("ru", "(а также Уран, Нептун)", "Точный аспект: Уран"),
                                ("zh", "（另有天王星、海王星）", "精确相位：天王星")):
        lang(code)
        r = ca.analyze_chart(ch)
        hl = " ".join(r["headlines"])
        assert hl.count(outer) == 2, hl
        assert uranus not in hl
        assert len(r["partile_aspects"]) == 2
    lang("en")
    assert any(h.startswith("Partile Sun square Pluto") for h in ca.analyze_chart(ch)["headlines"])


def test_natal_opposition_texture_is_inner():
    import aspect_interpretations as ai
    import natal_i18n as nl
    assert "other person" not in ai.ASPECT_TEXTURE["Opposition"]
    assert "другого человека" not in nl.ASPECT_TEXTURE["ru"]["Opposition"]
    assert "karşındaki insan" not in nl.ASPECT_TEXTURE["tr"]["Opposition"]
    assert "另一个人" not in nl.ASPECT_TEXTURE["zh"]["Opposition"]


def test_node_phase_follows_the_window():
    import transit_calculator as tc
    w = {"start": "2026-01-01", "exact": ["2026-03-01"], "end": "2026-05-01", "passes": 1, "closest": None}
    assert tc.window_phase(w, "2026-02-01", "separating") == "applying"
    assert tc.window_phase(w, "2026-04-01", "applying") == "separating"
    assert tc.window_phase({**w, "exact": [], "closest": "2026-03-01"}, "2026-02-01", "applying") is None
    assert tc.window_phase(None, "2026-02-01", "applying") == "applying"


def test_synastry_sextile_orb_is_tighter():
    import astro_calculator as ac
    assert ac.synastry_orb_limit("Moon", "Moon", "Sextile") == 5.0
    assert ac.synastry_orb_limit("Venus", "Mars", "Sextile") == 4.0
    assert ac.synastry_orb_limit("Moon", "Moon", "Trine") == 7.0
    assert ac.synastry_orb_limit("Venus", "Mars", "Square") == 6.0


def test_small_wording_fixes():
    import natal_story as ns
    import pet_i18n
    import planet_in_house as ph
    assert "scandal" not in ph.INTERPRETATIONS["Neptune"][10]["text"]
    for code in ("tr", "ru", "zh", "cs", "hi"):
        t = localized(ph.INTERPRETATIONS, "planet_in_house", "INTERPRETATIONS", code)["Neptune"][10]["text"]
        assert "skandal" not in t and "скандал" not in t and "丑闻" not in t
    assert ns.STORY["ru"]["room"][5] == "в игровой комнате"
    src = open(pet_i18n.__file__, encoding="utf-8").read()
    assert "hep yakınlarında" not in src and "hep yakınında" in src


# ── D5: breed-only pets are pulled toward the middle ─────────────────
def test_breed_only_scores_stay_in_the_middle():
    import pet_model as pm
    import pet_synastry as ps
    breeds = {**ps.get_breeds_for_pet_type("dog"), **ps.get_breeds_for_pet_type("cat")}
    scores = []
    for b in breeds.values():
        for s in pm.SIGNS:
            r = pm.compatibility(breed=b, owner_sun=s, pet_suns=[])
            assert r["breed_only"] and r["explanation"]["certainty"]["basis"] == "breed_only"
            scores.append(r["score"])
    assert 60 <= min(scores) and max(scores) <= 90
    full = pm.compatibility(breed=next(iter(breeds.values())), owner_sun="Leo", pet_suns=["Aries"],
                            owner_chinese={"animal": "Horse", "element": "Metal", "year": 1990},
                            pet_chinese=[{"animal": "Dog", "element": "Earth", "year": 2018}])
    assert full["explanation"]["certainty"]["share"] == 1 and not full["breed_only"]
    assert full["explanation"]["stretch"]["input"] == full["weighted_score"]
    notes = ps.score_basis_notes(r, "dog", "tr")
    assert notes and notes[0]["key"] == "breed_only"
    assert ps.score_basis_notes(full, "dog", "en") == []


# ── D8: shelf / window-seat action is for cats only ──────────────────
def test_viewpoint_action_is_species_specific():
    import pet_daily as pd
    for entries in pd.ACTIONS.values():
        for e in entries:
            if "en" in e:
                assert "shelf" not in e["en"], e["en"]
            elif "dog" in e:
                assert "shelf" not in e["dog"]["en"] and "window seat" not in e["dog"]["en"]
                assert set(e["dog"]) == set(LANGS) and set(e["cat"]) == set(LANGS)


# ── D10: Sabian wording + no test/challenge wording ──────────────────
def test_no_test_or_challenge_wording_in_backend_texts():
    import json
    import os
    from sabian_data import SABIAN_SYMBOLS
    assert "Muse weighs" not in SABIAN_SYMBOLS[118]["symbol"] and "twins" in SABIAN_SYMBOLS[118]["symbol"]
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales")
    bad = re.compile(r"испытани|ИСПЫТАНИ|挑战")
    for code in ("ru", "zh"):
        for fn in os.listdir(os.path.join(base, code)):
            txt = open(os.path.join(base, code, fn), encoding="utf-8").read()
            assert not bad.search(txt), (code, fn, bad.search(txt).group(0))
    import life_cycles as lc
    for tags in lc.TONE_TAGS.values():
        assert not any(bad.search(v) or "sınav" in v or "考验" in v for v in tags.values())
    assert not any("test" in p["tone"] for p in lc.SATURN_PHASES.values())


# ── Persona: Sabian paragraph doesn't repeat the meaning; soft dignity words ──
@pytest.mark.parametrize("code", LANGS)
def test_sabian_placement_does_not_repeat_the_meaning(code, lang):
    from sabian import reading_for_natal
    lang(code)
    r = reading_for_natal({"planets": {"Sun": {"longitude": 99.6}, "Moon": {"longitude": 200.2}},
                           "houses": {"ascendant": 15.0, "midheaven": 280.0}})
    assert r["symbols"]
    for s in r["symbols"]:
        if s.get("meaning") and s.get("placement_interpretation"):
            assert s["meaning"] not in s["placement_interpretation"]


def test_dignity_labels_are_plain():
    import natal_i18n as nl
    import natal_story as ns
    assert "zarar" not in nl.T["tr"]["detr_label"] + nl.T["tr"]["detr_fall_label"]
    assert "изгнан" not in nl.T["ru"]["detr_label"] + nl.T["ru"]["detr_fall_label"] + ns.STORY["ru"]["dignity"]["detr"]
    assert "落陷" not in nl.T["zh"]["detr_label"] + nl.T["zh"]["detr_fall_label"] + ns.STORY["zh"]["dignity"]["detr"]
