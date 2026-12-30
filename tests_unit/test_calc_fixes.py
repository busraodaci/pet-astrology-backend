"""Calculation fixes of 2026-12-29: Dreamspell kin, chart shapes, polar houses,
aspect phase, Node axis, Chiron, pet data honesty, text bugs."""
from datetime import date, datetime

import pytest

import aspect_interpretations as ai
import astro_calculator as ac
import egyptian_decans as ed
import mayan_calculator as mc
import natal_interpreter as ni
import natal_shape
import pet_model as pm
import pet_synastry as ps
import sabian
import swisseph as swe
import transit_calculator as tc
import transit_interpretations as ti
from i18n import set_lang, _lang_var, lower


def _in(lang, fn, *a, **kw):
    tok = set_lang(lang)
    try:
        return fn(*a, **kw)
    finally:
        _lang_var.reset(tok)


# ─── B. Dreamspell ───────────────────────────────────────────────────
@pytest.mark.parametrize("d,kin,tone,seal", [
    ("1987-07-26", 34, 8, 14),     # White Galactic Wizard
    ("1939-01-24", 11, 11, 11),    # Blue Spectral Monkey (José Argüelles)
    ("2012-12-21", 207, 12, 7),    # Blue Crystal Hand
    ("2013-07-26", 164, 8, 4),     # Yellow Galactic Seed
])
def test_dreamspell_known_kins(d, kin, tone, seal):
    sig = mc.galactic_signature(d)
    assert sig["kin"] == kin
    assert sig["tone"]["number"] == tone and sig["solar_seal"]["number"] == seal


def test_dreamspell_skips_29_february():
    assert mc.kin_from_date("2000-02-29") == mc.kin_from_date("2000-02-28")
    assert mc.kin_from_date("2000-03-01") == mc.kin_from_date("2000-02-28") % 260 + 1
    assert mc.kin_from_date("1988-02-29") == mc.kin_from_date("1988-02-28")


def test_dreamspell_every_26_july_advances_105():
    for y in range(1950, 2040):
        assert mc.kin_from_date(date(y + 1, 7, 26)) == (mc.kin_from_date(date(y, 7, 26)) - 1 + 105) % 260 + 1


def test_kin_from_date_accepts_strings_and_datetimes():
    assert mc.kin_from_date("1987-07-26T10:00:00Z") == mc.kin_from_date(datetime(1987, 7, 26, 23)) == 34


# ─── C. Natal payload shapes ─────────────────────────────────────────
def _real_chart(lat=41.01, lon=28.97):
    """Exactly what /astrology/natal-chart returns under `chart`."""
    return ac.calculate_natal_chart(datetime(1990, 6, 15), "14:30", lat, lon, 3)


def test_ascendant_read_from_houses_shape():
    chart = _real_chart()
    assert "ascendant" not in chart and "ascendant" in chart["houses"]
    asc = chart["houses"]["ascendant"]["longitude"]
    assert natal_shape.point_longitude(chart, "Ascendant") == pytest.approx(asc % 360)
    assert natal_shape.point_longitude(chart, "Midheaven") == pytest.approx(chart["houses"]["midheaven"]["longitude"] % 360)
    dec = ed.decan_reading(chart)
    assert dec["ascendant"] is not None
    points = [s["point"] for s in sabian.reading_for_natal(chart)["symbols"]]
    assert "Ascendant" in points and "Midheaven" in points


def test_other_shapes():
    chart = _real_chart()
    asc = chart["houses"]["ascendant"]
    flat = {"planets": chart["planets"], "ascendant": asc}
    in_planets = {"planets": {**chart["planets"], "Ascendant": asc}}
    frontend = {"planets": {k.lower().replace(" ", "_"): v for k, v in chart["planets"].items()},
                "ascendantData": asc}
    as_list = {"planets": [{"name": k, **v} for k, v in chart["planets"].items()], "ascendant": asc}
    for shape in (flat, in_planets, frontend, as_list):
        assert natal_shape.point_longitude(shape, "Ascendant") == pytest.approx(asc["longitude"] % 360)
        assert natal_shape.point_longitude(shape, "Sun") == pytest.approx(chart["planets"]["Sun"]["longitude"] % 360)
        assert ed.decan_reading(shape)["ascendant"] is not None


def test_frontend_aspect_shape_is_canonicalised():
    chart = _real_chart()
    fe = {"planets": {k.lower().replace(" ", "_"): v for k, v in chart["planets"].items()},
          "aspects": [{"planets": [a["planet1"].lower().replace(" ", "_"), a["planet2"].lower().replace(" ", "_")],
                       "type": a["aspect"].lower(), "orb": a["orb"]} for a in chart["aspects"]]
          + [{"planets": ["north_node", "south_node"], "type": "opposition", "orb": 0}]}
    norm = natal_shape.aspects(fe)
    assert all(a["aspect"] in natal_shape.ASPECT_NAMES for a in norm)
    assert not any({a["planet1"], a["planet2"]} == {"North Node", "South Node"} for a in norm)
    for lang in ("en", "tr", "ru", "zh", "cs", "hi"):
        r = _in(lang, ni.interpret_natal, fe)
        for a in r["tight_aspects"] + r["partile_aspects"]:
            meaning = a["interpretation"]["meaning"]
            assert " : ." not in meaning and "): ." not in meaning and "：。" not in meaning
            if lang != "en":
                # (the Turkish glossary itself uses "Quincunx")
                if not (lang == "tr" and a["aspect"] == "Quincunx"):
                    assert a["aspect"].lower() not in a["interpretation"]["title"].lower()
        assert not any("North Node" in h and "South Node" in h for h in r["headlines"])


def test_transits_accept_lowercase_planets_and_skip_node_cross_pairs():
    chart = _real_chart()
    fe = {"planets": {k.lower().replace(" ", "_"): v for k, v in chart["planets"].items()}}
    t = tc.calculate_transit_chart(fe, datetime(2026, 12, 29, 12))
    assert t["aspects"]
    assert not any({a["transit_planet"], a["natal_planet"]} == {"North Node", "South Node"} for a in t["aspects"])


# ─── E. Polar latitudes ──────────────────────────────────────────────
@pytest.mark.parametrize("lat,lon", [(68.97, 33.08), (69.65, 18.96), (78.22, 15.65)])
def test_polar_charts_fall_back_to_porphyry(lat, lon):
    chart = ac.calculate_natal_chart(datetime(1990, 1, 1), "12:00", lat, lon, 1)
    assert chart["house_system"] == "Porphyry"
    assert len(chart["houses"]["houses"]) == 12
    for lang in ("en", "tr", "ru", "zh", "cs", "hi"):
        note = _in(lang, ac.house_system_note, chart["house_system"])
        assert note and "Porph" in note or "Порфир" in note or "波菲力" in note
        r = _in(lang, ni.interpret_natal, chart)
        assert r["house_system"] == "Porphyry" and r["headlines"][0] == note


def test_normal_latitude_keeps_placidus():
    chart = _real_chart()
    assert chart["house_system"] == "Placidus" and chart["house_system_note"] is None
    assert ni.interpret_natal(chart)["house_system_note"] is None


# ─── G/H. Chiron, Node axis, applying ────────────────────────────────
def test_no_chiron_and_no_node_axis_aspect():
    chart = _real_chart()
    assert "Chiron" not in ac.PLANETS and "Chiron" not in chart["planets"]
    assert not any({a["planet1"], a["planet2"]} == {"North Node", "South Node"} for a in chart["aspects"])


def test_applying_matches_numeric_derivative():
    """Applying ⇔ the orb is smaller a little later (positions recomputed)."""
    checked = 0
    for y in (1975, 1990, 2005):
        bd = datetime(y, 3, 10)
        chart = ac.calculate_natal_chart(bd, "08:15", 52.5, 13.4, 1)
        jd = ac.calculate_julian_day(bd.replace(hour=8, minute=15), 1)
        later = {}
        for name, pid in ac.PLANETS.items():
            later[name] = swe.calc_ut(jd + 0.01, pid, swe.FLG_MOSEPH)[0][0]
        later["South Node"] = (later["North Node"] + 180) % 360
        for a in chart["aspects"]:
            ang0 = abs(chart["planets"][a["planet1"]]["longitude"] - chart["planets"][a["planet2"]]["longitude"])
            ang0 = min(ang0, 360 - ang0)
            ang1 = abs(later[a["planet1"]] - later[a["planet2"]])
            ang1 = min(ang1, 360 - ang1)
            orb0, orb1 = abs(ang0 - a["angle"]), abs(ang1 - a["angle"])
            if abs(orb1 - orb0) < 1e-6:
                continue
            assert a["applying"] == (orb1 < orb0), a
            assert a["phase"] == ("applying" if a["applying"] else "separating")
            checked += 1
    assert checked > 20


# ─── D. Pet data honesty ─────────────────────────────────────────────
def test_pet_without_day_has_only_slow_planets_and_unscored_aspects():
    chart = ps.calculate_pet_chart("cat", "Persian", 5, 2021)
    assert set(chart["planets"]) == set(ps.SLOW_BODIES)
    full = ps.calculate_complete_pet_synastry(
        pet_type="cat", owner_birth_date=datetime(1990, 6, 15), owner_birth_time="14:30",
        owner_latitude=41.0, owner_longitude=29.0, owner_timezone_offset=3,
        pet_breed="Persian", pet_birth_month=5, pet_birth_year=2021)
    s = full["synastry"]
    assert s["aspects_basis"] == "slow_planets_only" and s["aspects_scored"] is False
    assert all(a["pet_planet"] in ps.SLOW_BODIES for a in s["synastry_aspects"])
    # Taurus/Gemini both possible → element compatibility averaged like the score
    assert s["sign_compatibility"]["pet_suns"] == ["Taurus", "Gemini"]
    owner_el = s["element_compatibility"]["owner_element"]
    exp = (pm.element_harmony(owner_el, "Earth") + pm.element_harmony(owner_el, "Air")) / 200
    assert s["element_compatibility"]["compatibility"] == round(exp, 2)


def test_pet_moon_aspects_only_when_moon_certain():
    for day in range(1, 29):
        chart = ps.calculate_pet_chart("dog", "Beagle", 3, 2022, day)
        assert ("Moon" in chart["planets"]) == chart["moon_certain"]
        assert chart["planets"]["Sun"]["sign"] == chart["sun_sign"] == pm.western(2022, 3, day)["sun_signs"][0]


def test_sun_sign_from_ephemeris_not_table():
    # 2020-03-20: the Sun entered Aries at 03:50 UT, a fixed table says Pisces
    assert ps.calculate_sun_sign(3, 20, 2020) == pm.western(2020, 3, 20)["sun_signs"][0]


@pytest.mark.parametrize("m,y,d,key", [(13, 2020, None, "err_month"), (0, 2020, None, "err_month"),
                                       (2, 2021, 29, "err_day"), (4, 2020, 31, "err_day"),
                                       (5, 1900, None, "err_year"), (5, 2999, None, "err_year")])
def test_pet_birth_validation(m, y, d, key):
    with pytest.raises(ps.PetInputError) as ei:
        ps.calculate_pet_chart("cat", "Persian", m, y, d)
    assert ei.value.key == key
    for lang in ("tr", "ru", "zh", "cs", "hi"):
        assert ei.value.message(lang) != ei.value.en


def test_pet_birth_in_future_rejected():
    with pytest.raises(ps.PetInputError):
        ps.validate_pet_birth(12, 2026, 31, today=date(2026, 12, 29))
    ps.validate_pet_birth(2, 2024, 29, today=date(2026, 12, 29))   # leap day ok


def test_missing_owner_sun_is_an_error_not_aries():
    pet = ps.calculate_pet_chart("cat", "Persian", 5, 2021, 3)
    with pytest.raises(ValueError):
        ps.calculate_pet_owner_synastry({"planets": {}}, pet)


# ─── F. Text bugs ────────────────────────────────────────────────────
def test_english_synthesis_reads_with_any_keyword():
    r = ni.interpret_natal(_real_chart())
    for p in r["placements"]:
        t = p["synthesis"]
        assert "medium of" not in t and "experience " + "seeker" not in t
        # natal_story voice: placement + image, then a question and a noticing
        assert t.startswith(f"Your {p['point']} (") and f" is in {p['sign']}" in t
        assert "keynote" not in t and "Underneath" not in t


def test_pet_synthesis_speaks_about_the_pet():
    chart = _real_chart()
    expect = {"tr": "Evcil dostunun", "ru": "твоего питомца", "zh": "你家宠物的", "cs": "tvého mazlíčka", "hi": "आपके पालतू"}
    for lang, marker in expect.items():
        r = _in(lang, ni.interpret_natal, chart, subject_kind="pet", time_known=False)
        assert all(marker in p["synthesis"] for p in r["placements"])
    r = ni.interpret_natal(chart, subject_kind="pet", time_known=False)
    for p in r["placements"]:
        t = p["synthesis"]
        assert t.startswith("Your pet's ") and "Tonight, try" in t
        assert not any(w in t.lower() for w in ("anger", "fight", "career", "your courage"))


def test_pet_moon_uncertainty_uses_minutes():
    assert ni.moon_near_sign_edge({"degree": 6, "minutes": 20})
    assert not ni.moon_near_sign_edge({"degree": 6, "minutes": 40})
    assert ni.moon_near_sign_edge({"degree": 23, "minutes": 40})
    assert not ni.moon_near_sign_edge({"degree": 23, "minutes": 20})
    assert ni.moon_near_sign_edge({"longitude": 36.0})


@pytest.mark.parametrize("lang", ["en", "tr", "ru", "zh", "cs", "hi"])
def test_transit_text_never_has_empty_lens(lang):
    for np_ in ("Sun", "North Node", "South Node", "Unknown"):
        body = _in(lang, ti._generic_interpretation, "Saturn", "Square", np_)["body"]
        assert "notice ." not in body and ": ." not in body and "：。" not in body


def test_pet_aspect_english_grammar():
    for asp in ("Conjunction", "Trine", "Sextile", "Square", "Opposition"):
        m = ps._generate_aspect_interpretation("Sun", "Moon", asp, "cat", 5)["meaning"]
        assert " a opportunity" not in m and "creates supportive" not in m
        assert " form a" in m and " forms a" not in m   # N7: plural subject


def test_turkish_lower():
    assert lower("tr", "IŞIK İNSAN") == "ışık insan"
    assert lower("en", "IRIS") == "iris"
    assert ai.interpret("Sun", "square", "Moon")["title"] == "Sun square Moon"
