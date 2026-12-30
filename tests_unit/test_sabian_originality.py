"""Sabian symbols: the app's own wording (owner decision, 2026-12).

The original Sabian wording (Jones/Wheeler 1925 cards, Jones 1953,
Rudhyar 1973) is treated as copyrighted. The image lines must be our own
short summaries: 360 entries, ≤ 12 words, and no 4-word sequence shared with
the previous (Rudhyar-based) wording, frozen as hashes in
sabian_prev_4grams.txt. Readings carry localized `sources` attribution.
"""
import hashlib
import os
import re

import pytest

from i18n import _lang_var, set_lang
from locales import localized
from sabian_data import SABIAN_SYMBOLS
from sabian_meanings import MEANINGS

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ("en", "tr", "ru", "zh", "cs", "hi")


def _norm(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("’", "'").replace("'", ""))


def _h(gram):
    return hashlib.blake2b(" ".join(gram).encode(), digest_size=6).hexdigest()


PREV = {l.strip() for l in open(os.path.join(HERE, "sabian_prev_4grams.txt"), encoding="utf-8")
        if l.strip() and not l.startswith("#")}


def test_frozen_hash_list_loaded():
    assert len(PREV) > 1500


def test_360_short_entries_in_order():
    assert len(SABIAN_SYMBOLS) == 360 and len(MEANINGS) == 360
    signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
             "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    for i, e in enumerate(SABIAN_SYMBOLS):
        assert (e["sign"], e["degree"]) == (signs[i // 30], i % 30 + 1)
        assert 1 <= len(e["symbol"].split()) <= 12, e


def test_no_four_word_overlap_with_previous_wording():
    hits = []
    for i, e in enumerate(SABIAN_SYMBOLS, 1):
        t = _norm(e["symbol"])
        hits += [(i, " ".join(t[j:j + 4])) for j in range(len(t) - 3) if _h(t[j:j + 4]) in PREV]
    assert not hits, hits


def test_no_attribution_claims_old_wording():
    import sabian
    src = open(sabian.__file__, encoding="utf-8").read()
    assert "Rudhyar's 1973 wording" not in src and "Rudhyar" not in src


def test_translations_are_complete():
    for lang in LANGS[1:]:
        tab = localized(SABIAN_SYMBOLS, "sabian_data", "SABIAN_SYMBOLS", lang)
        assert len(tab) == 360 and all(e["symbol"] and e["symbol"] != SABIAN_SYMBOLS[i]["symbol"]
                                       for i, e in enumerate(tab))


def _chart():
    return {"planets": {"Sun": {"longitude": 99.6}, "Moon": {"longitude": 200.2}},
            "houses": {"ascendant": 15.0, "midheaven": 280.0}}


@pytest.mark.parametrize("lang", LANGS)
def test_sources_present_in_every_language(lang):
    from sabian import reading_for_natal
    from egyptian_decans import decan_reading
    tok = set_lang(lang)
    try:
        s = reading_for_natal(_chart())["sources"]
        d = decan_reading(_chart())["sources"]
    finally:
        _lang_var.reset(tok)
    assert set(s) == {"tradition", "note"} and all(s.values())
    assert "1925" in s["tradition"] and any(n in s["tradition"] for n in ("Jones", "Джонс", "琼斯"))
    assert set(d) == {"decan_names", "rulers"} and all(d.values())
    assert "1904" in d["decan_names"] and any(n in d["decan_names"] for n in ("Budge", "Бадж", "巴奇"))
    if lang != "en":
        from sabian import _SOURCES as S
        from egyptian_decans import _SOURCES as E
        assert s != S["en"] and d != E["en"]
