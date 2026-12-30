"""Dreamspell oracle partners, families and owner wording rules (R2-16)."""
import json
import re

import pytest

import mayan_calculator as mc
import mayan_data as md
from i18n import set_lang, _lang_var


@pytest.fixture
def lang():
    tokens = []

    def _set(code):
        tokens.append(set_lang(code))
    yield _set
    for t in reversed(tokens):
        _lang_var.reset(t)


# (kin) → (guide, analog, antipode, occult), Dreamspell oracle (Argüelles).
PUBLISHED = {
    207: (259, 12, 77, 54),     # Blue Crystal Hand: Blue Crystal Storm, Yellow Crystal Human,
                                # Red Crystal Earth, White Lunar Wizard
    11: (11, 128, 141, 250),    # Blue Spectral Monkey: itself, Yellow Spectral Star,
                                # Red Spectral Dragon, White Electric Dog
    34: (138, 125, 164, 227),   # White Galactic Wizard: White Galactic Mirror, Red Galactic
                                # Serpent, Yellow Galactic Seed, Blue Rhythmic Hand
    164: (8, 255, 34, 97),      # Yellow Galactic Seed: Yellow Galactic Star, Blue Galactic
                                # Eagle, White Galactic Wizard, Red Rhythmic Earth
    1: (1, 118, 131, 260),      # Red Magnetic Dragon: itself, White Magnetic Mirror,
                                # Blue Magnetic Monkey, Yellow Cosmic Sun
}


def _ts(k):
    return ((k - 1) % 13) + 1, ((k - 1) % 20) + 1


@pytest.mark.parametrize("kin", sorted(PUBLISHED))
def test_partner_sets(kin):
    g, a, b, o = PUBLISHED[kin]
    assert (mc.guide_of(kin), mc.analog_of(kin), mc.antipode_of(kin), mc.occult_of(kin)) == (g, a, b, o)


def test_named_examples():
    assert mc.analog_of(207) == 12
    tone, seal = _ts(mc.analog_of(11))
    assert tone == 11 and md.SOLAR_SEALS[seal - 1]["name"] == "Yellow Star"


@pytest.mark.parametrize("kin", range(1, 261))
def test_partner_rules_every_kin(kin):
    t, s = _ts(kin)
    for p in (mc.guide_of(kin), mc.analog_of(kin), mc.antipode_of(kin)):
        assert _ts(p)[0] == t                      # same tone
    gs, as_, bs = _ts(mc.guide_of(kin))[1], _ts(mc.analog_of(kin))[1], _ts(mc.antipode_of(kin))[1]
    assert (s + as_) % 20 == 19                    # analog: seals sum to 19 (Sun = 20 ≡ 0)
    assert (bs - s) % 20 == 10                     # antipode: seal + 10
    assert gs % 4 == s % 4                         # guide keeps the colour
    if t in (1, 6, 11):
        assert gs == s
    ot, os_ = _ts(mc.occult_of(kin))
    assert ot + t == 14 and os_ + s == 21          # occult


def test_find_kin_closed_form():
    for k in range(1, 261):
        assert mc.find_kin(*_ts(k)) == k
    with pytest.raises(ValueError):
        mc.find_kin(14, 1)


def test_earth_and_colour_families():
    assert md.CHROMATIC_FAMILIES == {
        "polar": [20, 5, 10, 15], "cardinal": [1, 6, 11, 16], "core": [2, 7, 12, 17],
        "signal": [3, 8, 13, 18], "gateway": [4, 9, 14, 19]}
    assert md.EARTH_FAMILIES == {
        "Red": [1, 5, 9, 13, 17], "White": [2, 6, 10, 14, 18],
        "Blue": [3, 7, 11, 15, 19], "Yellow": [4, 8, 12, 16, 20]}
    for n in range(1, 21):
        assert md.earth_family(n).lower() == md.SOLAR_SEALS[n - 1]["colour"]
    assert md.chromatic_family(20) == "polar" and md.chromatic_family(1) == "cardinal"


@pytest.mark.parametrize("code", ["en", "tr", "ru", "zh", "cs", "hi"])
def test_signature_fields(lang, code):
    lang(code)
    sig = mc.galactic_signature("1987-07-26")          # Kin 34
    assert sig["kin"] == 34
    assert set(sig["oracle"]) == {"guide", "analog", "antipode", "occult"}
    assert sig["oracle"]["guide"]["kin"] == 138
    for p in sig["oracle"].values():
        assert p["label"] and p["gift"]
    assert "138" in sig["narrative"]["oracle_paragraph"]
    fam = sig["families"]
    assert fam["earth"]["key"] == "gateway" and fam["earth"]["seals"] == [4, 9, 14, 19]
    assert fam["colour"]["key"] == "white" and fam["earth"]["label"] and fam["colour"]["label"]
    assert sig["chromatic_family"] == "gateway" and sig["earth_family"] == "White"


BANNED = re.compile(r"challeng|zorlay|zorlu|挑战|непрост|напряж|вызов", re.I)
# Non-text style keys (MayanTzolkin ROLE_BADGE) are not user-facing.
_STYLE_KEYS = {"role"}


def _texts(obj, key=None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in _STYLE_KEYS:
                yield from _texts(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from _texts(v, key)
    elif isinstance(obj, str):
        yield obj


@pytest.mark.parametrize("code", ["en", "tr", "ru", "zh", "cs", "hi"])
def test_no_challenge_words(lang, code):
    lang(code)
    for kin_date in ("1987-07-26", "1961-07-01", "2000-02-29", "1990-01-15"):
        sig = mc.galactic_signature(kin_date)
        for s in _texts(sig):
            assert not BANNED.search(s), (code, s)
    # every tone and seal, all languages
    for k in range(1, 261, 7):
        for s in _texts(mc.kin_to_signature(k)):
            assert not BANNED.search(s), (code, s)


def test_locale_files_clean():
    import os
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales")
    for code in ("en", "tr", "ru", "zh", "cs", "hi"):
        for f in os.listdir(os.path.join(d, code)):
            if f.startswith("mayan_data."):
                txt = open(os.path.join(d, code, f), encoding="utf-8").read()
                assert not BANNED.search(txt), (code, f, BANNED.search(txt).group())
