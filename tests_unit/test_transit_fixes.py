"""Transit fixes (R2-03, R2-06, R2-07, R2-22, R2-24)."""
import json
import os
import re
from datetime import datetime

import pytest

import astro_calculator as ac
import transit_calculator as tc
import transit_interpretations as ti
from i18n import set_lang, _lang_var

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")
WHEN = datetime(2026, 12, 29, 12)
BANNED = re.compile(r"challeng|zorlay|挑战|непрост|напряжённ", re.I)
HEALTH = re.compile(r"therap|depress|\billness|disease|diagnos|terapi|depresyon|hastal|терапи|депресс|болезн|治疗|抑郁|疾病", re.I)


def _in(lang, fn, *a, **kw):
    tok = set_lang(lang)
    try:
        return fn(*a, **kw)
    finally:
        _lang_var.reset(tok)


@pytest.fixture(scope="module")
def diana():
    # Diana, 1961-07-01 19:45 BST (UTC+1), Sandringham 52N50 0E30
    return ac.calculate_natal_chart(datetime(1961, 7, 1), "19:45", 52 + 50 / 60, 0.5, 1)


def _chart(natal, lang="en", **kw):
    def run():
        t = tc.calculate_transit_chart(natal, WHEN, **kw)
        ti.annotate_aspects(t["aspects"])
        return t
    return _in(lang, run)


def test_slow_planet_to_personal_point_ranks_first():
    tp = {"Pluto": {"longitude": 100.0, "speed": 0.01, "retrograde": False},
          "Mercury": {"longitude": 200.0, "speed": 1.2, "retrograde": False},
          "Saturn": {"longitude": 300.0, "speed": 0.05, "retrograde": False}}
    natal = {"Sun": {"longitude": 100.5}, "Mars": {"longitude": 200.5},
             "Venus": {"longitude": 300.5}}
    res = tc.calculate_inter_aspects(tp, natal)
    order = [(a["transit_planet"], a["natal_planet"]) for a in res]
    assert order.index(("Pluto", "Sun")) < order.index(("Mercury", "Mars"))
    assert order.index(("Saturn", "Venus")) < order.index(("Mercury", "Mars"))
    assert all(a["phase"] in ("applying", "separating") for a in res)


def test_windows_and_multi_pass(diana):
    t = _chart(diana)
    slow = [a for a in t["aspects"] if a["transit_planet"] in tc._WINDOW_SAMPLING]
    assert slow
    for a in slow:
        w = a["window"]
        assert w is not None
        dates = [d for d in [w["start"], *w["exact"], w["end"]] if d]
        assert dates == sorted(dates)
        assert w["start"] <= WHEN.date().isoformat() <= w["end"]
        assert (w["closest"] is None) == bool(w["exact"])
    # Neptune square natal Mercury: three exact hits (direct, retrograde, direct)
    nep = next(a for a in slow if (a["transit_planet"], a["natal_planet"]) == ("Neptune", "Mercury"))
    assert nep["window"]["passes"] == 3
    fast = [a for a in t["aspects"] if a["transit_planet"] in ("Moon", "Mercury", "Sun")]
    assert all(a["window"] is None for a in fast)


def test_window_exact_dates_are_real_hits(diana):
    import swisseph as swe
    t = _chart(diana)
    for a in t["aspects"]:
        w = a.get("window")
        if not w or not w["exact"]:
            continue
        natal = tc._natal_points(diana, True)[a["natal_planet"]]["longitude"]
        ang = tc.TRANSIT_ASPECTS[a["aspect"]][0]
        for d in w["exact"]:
            y, m, dd = map(int, d.split("-"))
            best = min(abs(tc._wrap(tc._lon(a["transit_planet"], swe.julday(y, m, dd, h)) - (natal + s * ang)))
                       for h in (0, 12, 24) for s in (1, -1))
            assert best < 0.2, (a["transit_planet"], a["natal_planet"], d, best)


@pytest.mark.parametrize("lang", LANGS)
def test_unknown_time_has_no_houses_angles_or_moon(diana, lang):
    for natal, kw in (({**diana}, {"time_known": False}), ({**diana, "time_known": False}, {})):
        t = _chart(natal, lang, **kw)
        assert t["time_known"] is False and t["notes"]
        for a in t["aspects"]:
            assert a["natal_planet"] not in ("Ascendant", "Midheaven", "Moon")
            assert a["natal_house"] is None and a["natal_context"]["house"] is None
            body = a["interpretation"]["body"]
            assert not re.search(r"House \d|\d\. ev|\d-м доме|第\d+宫", body), body


def test_known_time_includes_angles(diana):
    t = _chart(diana, include_minor_aspects=True)
    assert t["time_known"] is True and not t["notes"]
    pts = tc._natal_points(diana, True)
    assert "Ascendant" in pts and "Midheaven" in pts


def test_node_axis_listed_once(diana):
    t = _chart(diana, include_minor_aspects=True)
    seen = {}
    for a in t["aspects"]:
        if a["natal_planet"] in ("North Node", "South Node"):
            assert a["transit_planet"] not in seen, a
            seen[a["transit_planet"]] = a
        assert {a["transit_planet"], a["natal_planet"]} != {"North Node", "South Node"}
    assert "South Node" not in {a["transit_planet"] for a in t["aspects"]}


@pytest.mark.parametrize("lang", LANGS)
def test_no_challenge_or_health_words(diana, lang):
    t = _chart(diana, lang, include_minor_aspects=True)
    texts = [t["notes"], [a["nature_label"] for a in t["aspects"]],
             [a["interpretation"] for a in t["aspects"]]]
    blob = json.dumps(texts, ensure_ascii=False)
    assert not BANNED.search(blob), BANNED.search(blob)
    assert not HEALTH.search(blob), HEALTH.search(blob)
    assert t["summary"]["growth_points"] == t["summary"]["challenging"]
    labels = {a["nature"]: a["nature_label"] for a in t["aspects"]}
    if "challenging" in labels:
        assert labels["challenging"] == tc.NATURE_LABEL[lang]["challenging"]
    # the source tables too (bespoke + generic, every language)
    for name in os.listdir(os.path.join(os.path.dirname(ti.__file__), "locales", lang)):
        if name.startswith("transit_interpretations."):
            s = open(os.path.join(os.path.dirname(ti.__file__), "locales", lang, name), encoding="utf-8").read()
            assert not BANNED.search(s) and not HEALTH.search(s), name
    src = json.dumps([ti.BESPOKE_INTERPRETATIONS.__repr__(), ti._I18N, ti._EN,
                      ti.GENERIC_TRANSIT_THEMES, ti.GENERIC_ASPECT_TEXTURE, tc.NO_TIME_NOTE],
                     ensure_ascii=False)
    assert not BANNED.search(src) and not HEALTH.search(src)
    assert "pet" not in json.dumps(ti.BESPOKE_INTERPRETATIONS.__repr__()).lower()


def test_no_natal_library_text_reused(diana):
    import aspect_interpretations as ai
    t = _chart(diana, include_minor_aspects=True)
    for a in t["aspects"]:
        assert "aspect_meaning" not in a
        assert set(a["natal_context"]) == {"sign", "house", "dignity"}
        natal = ai.interpret(a["transit_planet"], a["aspect"], a["natal_planet"])["meaning"]
        assert natal not in a["interpretation"]["body"]


@pytest.mark.parametrize("lang", LANGS)
def test_generic_template_grammar_every_pair(lang):
    for tp in ti.TRANSIT_PLANETS:
        for asp in ti.ASPECTS:
            for np_ in ti.NATAL_POINTS:
                for sign, house, phase in ((None, None, None), ("Leo", 10, "applying")):
                    c = _in(lang, ti._generic_interpretation, tp, asp, np_, sign, house, phase)
                    body = c["body"]
                    assert "{" not in body and "  " not in body and "()" not in body
                    assert " ." not in body and ": ." not in body and "：。" not in body
                    if lang == "en":
                        assert not re.search(r"\ba [aeiou]", body.lower()), body
                        assert "are easy" not in body and "with the medium" not in body
                    if lang == "zh":
                        assert not re.search(r"[A-Za-z]{4,}", body), body
                    if lang == "ru":
                        assert "(а)" not in body
                    if lang == "cs":
                        assert "/a " not in body and "(a)" not in body, body
                    if lang == "hi":
                        assert "।।" not in body and ".।" not in body, body
                    assert body.rstrip()[-1] in ".。।", body
