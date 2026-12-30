"""Round 3 content fixes: daily phase text, pet aspect labels / certainty,
lifestyle wording, TR Dreamspell tone, EN typography, daily `short`, "%"."""
import asyncio
import os
import re
import sys
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import pet_daily
import pet_i18n as pi
import pet_synastry as ps
from i18n import set_lang

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")


@pytest.fixture(autouse=True)
def _reset_lang():
    yield
    set_lang("en")


# 1 ── daily card phase ────────────────────────────────────────────────
def test_every_phase_key_has_text_in_four_languages():
    assert set(pet_daily.PHASE) == {"new", "first_quarter", "full", "last_quarter"}
    for pool in pet_daily.PHASE.values():
        assert pool and all(all((e.get(l) or "").strip() for l in LANGS) for e in pool)


def test_phase_text_never_null():
    bd = ps.get_breeds_for_pet_type("cat")["Persian"]
    seen = set()
    for i in range(45):
        d = date(2026, 12, 1) + timedelta(days=i)
        for lang in LANGS:
            c = pet_daily.card(pet_type="cat", breed="Persian", breed_data=bd, sun_signs=["Leo"],
                               day=d, tz_offset=3, lang=lang, key="k")
            assert c["phase"]["text"], (d, lang, c["phase"])
            assert isinstance(c["phase"]["show"], bool)
            seen.add(c["phase"]["key"])
    assert "last_quarter" in seen


# 2 ── pet synastry ────────────────────────────────────────────────────
def _syn(lang="en", **pet):
    set_lang(lang)
    return ps.calculate_complete_pet_synastry(
        "dog", datetime(1990, 10, 5), "14:00", 41.0, 29.0, 3.0, "Labrador Retriever", **pet)


EXACT = dict(pet_birth_date="2021-05-10", pet_birth_date_precision="exact")
MONTH = dict(pet_birth_month=5, pet_birth_year=2021)


def test_aspect_nature_labels():
    want = {"Conjunction": "blend", "Trine": "flow", "Sextile": "flow", "Square": "growth", "Opposition": "growth"}
    natures = set()
    for pet in (EXACT, MONTH):
        for lang in LANGS:
            for a in _syn(lang, **pet)["synastry"]["synastry_aspects"]:
                assert a["nature"] == want[a["aspect"]]
                assert a["kind"] == ("flow" if a["aspect"] in ps.FLOW_ASPECTS else "growth")
                assert a["nature_label"] == pi.TXT["nature_" + a["nature"]][lang]
                assert a["scored"] is False and a["certain"] is True
                natures.add(a["nature"])
    assert {"flow", "growth"} <= natures       # not every contact is "Flow"


@pytest.mark.parametrize("pet", [EXACT, MONTH])
def test_aspects_hold_over_the_whole_birth_window(pet):
    r = _syn(**pet)
    orbs = {"Conjunction": (0, 10), "Sextile": (60, 6), "Square": (90, 8), "Trine": (120, 8), "Opposition": (180, 10)}
    owner = r["owner_chart"]["planets"]
    for a in r["synastry"]["synastry_aspects"]:
        win = r["pet_chart"]["planets"][a["pet_planet"]]["longitude_window"]
        target, orb = orbs[a["aspect"]]
        for lon in win:
            d = abs(owner[a["owner_planet"]]["longitude"] - lon) % 360
            d = 360 - d if d > 180 else d
            assert abs(d - target) <= orb, a
    notes = " ".join(r["synastry"]["aspects_notes"])
    assert "whole possible birth window" in notes


def test_month_only_pet_has_no_fast_pet_points():
    r = _syn(**MONTH)
    assert all(a["pet_planet"] in ps.SLOW_BODIES for a in r["synastry"]["synastry_aspects"])


def test_en_plural_subject_agreement():
    for pet in (EXACT, MONTH):
        for a in _syn(**pet)["synastry"]["synastry_aspects"]:
            m = re.match(r"Your (.+?) (forms?) ", a["meaning"])
            assert m, a["meaning"]
            assert m.group(2) == ("form" if " and " in m.group(1) else "forms"), a["meaning"]


def test_no_lifestyle_from_sun_and_no_clocks():
    all_text = []
    for lang in LANGS:
        for pet in (EXACT, MONTH):
            syn = _syn(lang, **pet)["synastry"]
            all_text += [str(syn["dynamics"]), str(syn["breed_compatibility"]),
                         str(syn["recommendations"]), syn["sign_compatibility"]["description"]]
            assert set(syn["score_breakdown_text"]) == {"lifestyle"}
            all_text.append(syn["score_breakdown_text"]["lifestyle"])
    joined = " ".join(all_text)
    assert "different clocks" not in joined and "farklı saatlere" not in joined and "разные часы" not in joined
    assert "Sun likes to move" not in joined and "Güneşin hareket" not in joined
    assert "lifestyle (" not in joined
    for k in ("life_calm", "life_balanced", "life_active"):
        for lang in LANGS:
            t = pi.TXT[k][lang]
            assert not re.search(r"Sun|Güneş|Солнц|太阳", t), t
    assert "different rhythms" in pi.TXT["rel_growth"]["en"]


# 3 ── Turkish ────────────────────────────────────────────────────────
def test_tr_lunar_tone_is_turkish():
    import mayan_i18n as mi
    assert mi.DS["tr"]["tones"][1] == "Aysal"
    set_lang("tr")
    from oracle_deck import _card
    lunar = _card(236, "card", "x", deep=True)     # kin 236: tone 2 (Lunar)
    assert lunar["tone"]["number"] == 2
    assert "Lunar" not in str(lunar) and "Aysal" in lunar["headline"]


def test_tr_no_semicolon_before_conjunction():
    sys.path.insert(0, os.path.join(HERE, "tests_unit"))
    import test_content_policy as cp
    rx = re.compile(r";\s+(ve|ama|fakat|ancak|çünkü|veya|ya da|oysa|yani)\b")
    # Turkish texts only: the same conjunctions exist in Czech ('ve', 'ale'…).
    tr = [(src, t) for src, t in cp.locale_texts() if os.sep + 'tr' + os.sep in os.sep + src]
    bad = [(src, t) for src, t in [*tr, *cp.python_texts()] if rx.search(t)]
    assert not bad, bad


# 4 ── EN oracle / daily typography ────────────────────────────────────
def test_en_oracle_typography():
    set_lang("en")
    from oracle_deck import _card
    rx = re.compile(r'"|(?<=\S) — (?!(?:Magnetic|Lunar|Electric|Self|Overtone|Rhythmic|Resonant|Galactic|'
                    r'Solar|Planetary|Spectral|Crystal|Cosmic|Kin|Maya)\b)[A-Z]')
    for kin in range(1, 261, 7):
        c = _card(kin, "card", "Today's energy", deep=True)
        for t in [c["short_reading"], c["medium_reading"], *c["narrative"].values()]:
            assert not rx.search(t), t
    for t in pet_daily.all_texts():
        assert '"' not in t, t


# 5 ── server docstring ───────────────────────────────────────────────
def test_egyptian_docstring_neutral():
    with open(os.path.join(HERE, "server.py"), encoding="utf-8") as f:
        assert "what the gods saw" not in f.read()


# 6 ── home daily energy `short` ───────────────────────────────────────
def test_oracle_daily_short_field():
    import server
    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(db=None)))
    for lang in LANGS:
        set_lang(lang)
        r = asyncio.run(server.oracle_daily_route(req, user_id="u1", anchor_kin=5, x_timezone=None))
        assert r["success"] and r["short"] == r["card"]["short"]
        s = r["short"]
        assert r["card"]["headline"] in s
        for old in ("medium_reading", "short_reading", "narrative"):   # installed builds
            assert old in r["card"]
        assert len(re.findall(r"[.?!。？！](?:[”»]|\s|$)", s)) <= 2, s
        assert not re.search(r"deck answers|Deste, sorulana|Колода отвечает|牌组会回应", s)


# 7 ── no "%" / "/100" in user texts ──────────────────────────────────
def test_no_percent_or_per_hundred_in_user_texts():
    sys.path.insert(0, os.path.join(HERE, "tests_unit"))
    import test_content_policy as cp
    rx = re.compile(r"\d\s?%|%\s?\d|%\s?\{|\}\s?%|/\s?100\b|из 100|满分")
    bad = [(src, t[:80]) for src, t in [*cp.locale_texts(), *cp.english_table_texts(), *cp.python_texts()]
           if rx.search(t) and "<" not in t]
    assert not bad, bad
