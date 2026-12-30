"""R2-06 / R2-17 / R2-21 / Sabian source fixes: Egyptian decans, Sabian
symbols, life cycles, oracle texts."""
import re
from datetime import date

import pytest
import swisseph as swe

from i18n import set_lang, _lang_var
import egyptian_data
from egyptian_decans import decan_reading
from sabian import reading_for_natal
from sabian_data import SABIAN_SYMBOLS
import life_cycles as lc

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")
BANNED = re.compile(r"challeng|zorlay|挑战|непрост|напряжённ|\billness|\bdisease|chronic ill|"
                    r"dangerous|hastalı|болезн|疾病|deaths|ölümleri|смертях", re.I)


@pytest.fixture
def lang():
    tokens = []

    def _set(code):
        tokens.append(set_lang(code))
    yield _set
    for t in reversed(tokens):
        _lang_var.reset(t)


def _chart(moon_lon, time_known=None):
    c = {
        "planets": {
            "Sun": {"sign": "Cancer", "longitude": 99.6},
            "Moon": {"sign": "Aquarius", "longitude": moon_lon},
            "Mercury": {"sign": "Cancer", "longitude": 93.2},
        },
        "houses": {"ascendant": {"sign": "Sagittarius", "longitude": 258.4},
                   "midheaven": {"sign": "Libra", "longitude": 199.1}},
    }
    if time_known is not None:
        c["time_known"] = time_known
    return c


# ─── Egyptian decans ────────────────────────────────────────────────

def test_decan_names_unique_and_sopdet_once():
    names = [d["egyptian_name"] for d in egyptian_data.DECANS]
    assert len(names) == 36 and len(set(names)) == 36
    assert sum("sopdet" in n.lower() or "septet" in n.lower() or "sothis" in n.lower()
               for n in names) == 1
    # Sopdet / Sirius opens Cancer (Hellenistic correspondence)
    assert "Sopdet" in egyptian_data.DECANS[9]["egyptian_name"]


def test_chaldean_rulers():
    exp = {1: "Mars", 2: "Sun", 3: "Venus", 4: "Mercury", 5: "Moon", 6: "Saturn",
           10: "Venus", 13: "Saturn", 34: "Saturn", 35: "Jupiter", 36: "Mars"}
    for n, r in exp.items():
        assert egyptian_data.chaldean_ruler_for_decan(n) == r


@pytest.mark.parametrize("code", LANGS)
def test_egyptian_time_known_variants(lang, code):
    lang(code)
    full = decan_reading(_chart(315.0))
    assert full["ascendant"] and full["moon"] and full["note"] is None
    # unknown time, Moon mid-sign → Sun + Moon, no Ascendant
    r = decan_reading(_chart(315.0), time_known=False)
    assert r["ascendant"] is None and r["moon"] and r["omitted"] == ["ascendant"]
    assert r["note"] and r["narrative"]["ascendant"] == ""
    # chart flag alone is honoured; Moon near the sign edge → omitted
    r = decan_reading(_chart(301.5, time_known=False))
    assert r["moon"] is None and r["moon_uncertain"] is True
    assert r["omitted"] == ["ascendant", "moon"]
    assert r["narrative"]["intro"] and r["narrative"]["moon"] == ""
    for v in list(r["narrative"].values()) + [r["note"]]:
        assert not BANNED.search(v or "")


# ─── Sabian ─────────────────────────────────────────────────────────

def test_sabian_indian_capitalised_and_own_wording():
    # Wording is now the app's own (see test_sabian_originality.py).
    syms = [s["symbol"] for s in SABIAN_SYMBOLS]
    assert not any(re.search(r"\bindian", s) for s in syms)
    assert "horn of plenty" in SABIAN_SYMBOLS[23]["symbol"]
    assert "rooster" in SABIAN_SYMBOLS[251]["symbol"]


@pytest.mark.parametrize("code", LANGS)
def test_sabian_time_known_variants(lang, code):
    lang(code)
    full = reading_for_natal(_chart(315.0))
    pts = [s["point"] for s in full["symbols"]]
    assert "Ascendant" in pts and "Midheaven" in pts and full["note"] is None
    r = reading_for_natal(_chart(315.0), time_known=False)
    pts = {s["point"]: s for s in r["symbols"]}
    assert "Ascendant" not in pts and "Midheaven" not in pts
    assert pts["Moon"]["uncertain"] is True and pts["Sun"]["uncertain"] is False
    assert set(r["omitted"]) == {"Ascendant", "Midheaven"} and r["note"]
    assert [s["point"] for s in r["core_triplet"]] == ["Sun", "Moon"]
    r = reading_for_natal(_chart(329.0, time_known=False))
    assert "Moon" not in [s["point"] for s in r["symbols"]] and "Moon" in r["omitted"]
    assert not BANNED.search(r["note"])


def test_sabian_degree_rule():
    r = reading_for_natal(_chart(315.0), points=["Sun"])
    assert r["symbols"][0]["number"] == 100   # 99.6° → Cancer 10 → symbol 100


# ─── Life cycles ────────────────────────────────────────────────────

def _sat_lon(day: str, tz=1.0):
    y, m, d = map(int, day.split("-"))
    return swe.calc_ut(swe.julday(y, m, d, 12 - tz), swe.SATURN, swe.FLG_MOSEPH)[0][0]


def test_diana_saturn_return_from_ephemeris():
    r = lc.life_cycles("1961-07-01", today=date(2026, 12, 29),
                       birth_time="19:45", timezone_offset=1.0)
    assert r["method"] == "ephemeris" and r["time_known"] is True
    natal = swe.calc_ut(swe.julday(1961, 7, 1, 18.75), swe.SATURN, swe.FLG_MOSEPH)[0][0]
    events = r["past"] + r["upcoming"]
    ret = [e for e in events if e["kind"] == "saturn_return"]
    assert ret[0]["date"].startswith(("1990", "1991"))
    for e in ret[:2]:
        for p in e["passes"]:
            diff = abs((_sat_lon(p["date"]) - natal + 180) % 360 - 180)
            assert diff < 0.2, (p, diff)
    # the 2nd return (2020) is a classic three-pass return: D, R, D
    second = ret[1]
    assert second["pass_count"] == 3
    assert [p["retrograde"] for p in second["passes"]] == [False, True, False]
    assert second["date"] == second["passes"][0]["date"]
    # events are in time order and ordered phases per cycle
    dates = [e["date"] for e in events]
    assert dates == sorted(dates)


def test_life_cycles_default_call_and_cache():
    a = lc.life_cycles("1961-07-01")           # the server's current call
    b = lc.life_cycles("1961-07-01")
    assert a["time_known"] is False and a == b
    a["past"][0]["label"] = "mutated"
    assert lc.life_cycles("1961-07-01")["past"][0]["label"] != "mutated"
    kinds = {e["kind"] for e in a["past"] + a["upcoming"]}
    assert kinds == {"saturn_return", "saturn_phase", "jupiter_return", "nodal_return"}


@pytest.mark.parametrize("code", LANGS)
def test_life_cycles_texts_clean(lang, code):
    lang(code)
    r = lc.life_cycles("1990-03-14")
    for e in r["past"] + r["upcoming"]:
        assert e["label"] and e["voice"]
        assert not BANNED.search(e["label"] + e["voice"] + e["tone"])


# ─── Texts: no challenge / health / fatalistic wording ──────────────

@pytest.mark.parametrize("code", ("tr", "ru", "zh", "cs", "hi"))
def test_overlays_clean(code):
    import json, os
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), "locales", code)
    for name in os.listdir(base):
        if name.split(".")[0] in ("egyptian_data", "sabian_data", "sabian_meanings",
                                  "oracle_deck", "life_cycles"):
            text = open(os.path.join(base, name), encoding="utf-8").read()
            assert not BANNED.search(text), name


def test_english_sources_clean():
    import json
    import sabian_meanings, oracle_deck
    blob = json.dumps([egyptian_data.DECANS, sabian_meanings.MEANINGS,
                       oracle_deck.POSITION_LENSES, lc.SATURN_PHASES,
                       lc.JUPITER_PHASE, lc.NODAL_PHASE])
    assert not BANNED.search(blob)
    assert "sickness" not in blob and "dying, die" not in blob
