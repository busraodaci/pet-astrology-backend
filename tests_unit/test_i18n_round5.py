"""
Czech / Hindi consistency fixes:
• Hindi synastry is "सिनेस्ट्री" everywhere (never "कुंडली मिलान", which
  means Vedic matchmaking) — server texts, names.json, UI strings.
• No "(MC) (…)" double brackets in natal / transit / synastry, any language.
• Breed search keeps Devanagari vowel signs and viramas.
• Indian breeds with full data, names and aliases; desi / indie → Indie.
• Hindi reading overlays never put the reader ("आप") as the subject of a
  gendered verb form.
• Czech email greeting has no nominative name.
"""
import glob
import json
import os
import re
from datetime import datetime

import pytest

import pet_i18n as pi
import pet_synastry as ps
from i18n import _lang_var, set_lang

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT = os.path.join(HERE, "..", "frontend", "src")
LANGS = ["en", "tr", "ru", "zh", "cs", "hi"]


def _strs(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strs(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _strs(v)


def _render(lang, fn):
    tok = set_lang(lang)
    try:
        return fn()
    finally:
        _lang_var.reset(tok)


# ─── Hindi synastry term ─────────────────────────────────────────────
VEDIC_MATCH = re.compile(r"कुंडली[\s-]*मिलान")


def test_no_vedic_matchmaking_term_anywhere():
    files = (glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "locales", "**", "*.json"), recursive=True)
             + glob.glob(os.path.join(FRONT, "i18n", "**", "*.js*"), recursive=True))
    bad = [f for f in files if VEDIC_MATCH.search(open(f, encoding="utf-8").read())]
    assert not bad, bad


def test_hindi_synastry_glossary():
    names = json.load(open(os.path.join(HERE, "locales", "names.json"), encoding="utf-8"))
    assert names["hi"]["terms"]["synastry"] == "सिनेस्ट्री"
    assert "सिनेस्ट्री" in names["hi"]["terms"]["pet_synastry"]


# ─── MC: no double brackets ──────────────────────────────────────────
DOUBLE = re.compile(r"[)）]\s*[(（]")


@pytest.fixture(scope="module")
def charts():
    from astro_calculator import calculate_natal_chart
    rows = [(1990, 6, 15, "14:30", 50.08, 14.42, 2), (1987, 11, 3, "06:10", 28.61, 77.21, 5.5),
            (1968, 8, 8, "18:45", 40.7, -74.0, -4)]
    return [calculate_natal_chart(birth_date=datetime(y, m, d), birth_time=t, latitude=la, longitude=lo,
                                  timezone_offset=tz) for y, m, d, t, la, lo, tz in rows]


def test_short_mc_form_in_names():
    import natal_i18n as nl
    for lang in LANGS:
        assert "(" not in nl.planet(lang, "Midheaven") and "（" not in nl.planet(lang, "Midheaven")
        assert nl.planet(lang, "Moon") == nl.planet_label(lang, "Moon")


@pytest.mark.parametrize("lang", LANGS)
def test_no_double_brackets(lang, charts):
    import server
    from natal_interpreter import interpret_natal
    from chart_analyzer import analyze_chart
    from transit_calculator import calculate_transit_chart
    from transit_interpretations import annotate_aspects

    def run():
        out = []
        for c in charts:
            out += [interpret_natal(c), interpret_natal(c, subject_kind="pet"), analyze_chart(c)]
            for dt in (datetime(2026, 12, 30, 12), datetime(2027, 9, 1, 12)):
                t = calculate_transit_chart(natal_chart=c, target_date=dt)
                annotate_aspects(t["aspects"])
                out.append(t)
        req = server.SynastryRequest(
            person1_birth_date="1990-06-15", person1_birth_time="14:30", person1_latitude=50.08,
            person1_longitude=14.42, person1_timezone_offset=2,
            person2_birth_date="1968-08-08", person2_birth_time="18:45", person2_latitude=40.7,
            person2_longitude=-74.0, person2_timezone_offset=-4, relationship_type="romantic")
        out.append(server._synastry_sync(req))
        return out
    texts = list(_strs(_render(lang, run)))
    bad = [s for s in texts if DOUBLE.search(s)]
    assert not bad, bad[:5]
    import natal_i18n as nl
    mc = nl.planet(lang, "Midheaven")
    assert any(mc in s for s in texts), "MC never mentioned — the check would be empty"


# ─── Hindi breed search ──────────────────────────────────────────────
def test_norm_text_keeps_devanagari_signs():
    assert ps.norm_text("लैब्राडोर") == "लैब्राडोर"
    assert ps.norm_text("डालमेशियन") == "डालमेशियन"
    assert ps.norm_text("Dalmaçyalı") == "dalmacyali" and ps.norm_text("Ёлка") == "елка"


@pytest.mark.parametrize("q,expected", [("लैब", "Labrador Retriever"), ("डालमे", "Dalmatian"),
                                        ("लैब्राडोर", "Labrador Retriever"), ("बीगल", "Beagle")])
def test_hindi_breed_search(q, expected):
    assert ps.search_breeds("dog", q, 3)[0] == expected


def test_hindi_search_no_bengal_noise():
    assert "Bengal" not in ps.search_breeds("cat", "लैब", 5)
    assert "Bengal" not in ps.search_breeds("dog", "लैब", 5)
    assert ps.search_breeds("cat", "बंगाल", 1) == ["Bengal"]


# ─── Indian breeds ───────────────────────────────────────────────────
INDIAN = ["Indian Spitz", "Indian Pariah Dog (Indie)", "Rajapalayam", "Mudhol Hound"]


def test_indian_breeds_full_data():
    ref = set(ps.DOG_BREEDS["Kangal (Anatolian Shepherd)"])
    for b in INDIAN:
        d = ps.DOG_BREEDS[b]
        assert set(d) == ref, (b, ref ^ set(d))
        assert d["element_affinity"] in ("Fire", "Earth", "Air", "Water")
        for lang in ("tr", "ru", "zh", "cs", "hi"):
            assert pi.breed_name(lang, "dog", b).strip()
            ov = json.load(open(os.path.join(HERE, "locales", lang, "pet_synastry.DOG_BREEDS.json"), encoding="utf-8"))
            assert ov[b]["description"].strip() and len(ov[b]["traits"]) == len(d["traits"])


@pytest.mark.parametrize("q,expected", [
    ("desi", "Indian Pariah Dog (Indie)"), ("indie", "Indian Pariah Dog (Indie)"),
    ("देसी कुत्ता", "Indian Pariah Dog (Indie)"), ("indian pariah", "Indian Pariah Dog (Indie)"),
    ("इंडी", "Indian Pariah Dog (Indie)"), ("indian spitz", "Indian Spitz"), ("स्पिट्ज़", "Indian Spitz"),
    ("rajapalayam", "Rajapalayam"), ("राजपालयम", "Rajapalayam"), ("mudhol", "Mudhol Hound"),
    ("मुधोल", "Mudhol Hound"), ("caravan hound", "Mudhol Hound"), ("Индийский шпиц", "Indian Spitz"),
    ("आवारा", "Street Dog / Stray"), ("street dog", "Street Dog / Stray"),
])
def test_indian_breed_aliases(q, expected):
    assert ps.resolve_breed("dog", q) == expected
    assert ps.search_breeds("dog", q, 3)[0] == expected


@pytest.mark.parametrize("lang", LANGS)
def test_indian_breed_pet_synastry_runs(lang):
    for b in INDIAN:
        r = _render(lang, lambda: ps.calculate_complete_pet_synastry(
            "dog", datetime(1990, 6, 15), "14:30", 28.61, 77.21, 5.5, b,
            pet_birth_month=4, pet_birth_year=2021, pet_birth_day=12))
        assert r["synastry"]


# ─── Hindi: gender-neutral address ───────────────────────────────────
CLAUSE = re.compile(r"[।!?;:,—–()“”\"]")
YOU = re.compile(r"(?:^|\s)आप(?:\s|$)")
GV = re.compile(r"(?:ते|ती|ता)(?:\s+(?:रहते|रहती|जाते|जाती|सकते|सकती|पाते|पाती|लगते|लगती|चुके|चुकी|आते|आती|देते|देती|लेते|लेती))?\s+(?:हैं|थे|थीं|हो)(?:\s|$)"
                r"|(?:रहे|रही|गए|गई|गयी|चुके|चुकी|हुए|हुई|लगे|लगी|बैठे|बैठी|वाले|वाली|पड़ते|पड़ती)\s+(?:हैं|थे|थीं|हो)(?:\s|$)"
                r"|[ेो]ंगे(?:\s|$)|[ेो]ंगी(?:\s|$)|ोगे(?:\s|$)|ोगी(?:\s|$)"
                r"|(?:सकते|सकती|पाते|पाती|चाहते|चाहती)(?:\s|$)")


def test_hindi_overlays_gender_neutral():
    bad = []
    for f in sorted(glob.glob(os.path.join(HERE, "locales", "hi", "*.json"))):
        for s in _strs(json.load(open(f, encoding="utf-8"))):
            bad += [(os.path.basename(f), c.strip()) for c in CLAUSE.split(s) if YOU.search(c) and GV.search(c)]
    assert not bad, f"{len(bad)} gendered reader clauses, e.g. {bad[:8]}"


# ─── Czech email greeting ────────────────────────────────────────────
def test_czech_email_greeting_without_name():
    import email_service as es
    assert es._COMMON["cs"]["hi_html"] == "Ahoj!" and es._COMMON["cs"]["hi_text"] == "Ahoj!"
    for lang in ("en", "tr", "ru", "zh", "hi"):
        assert "{name}" in es._COMMON[lang]["hi_html"]
    n = es.build_email_changed_notice("new@example.com", "Petr", lang="cs")
    assert "Ahoj!" in n["text"] and "Petr" not in n["text"] and "Petr" not in n["html"]
