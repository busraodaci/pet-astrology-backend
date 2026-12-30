"""
Whole responses in Czech and Hindi: natal, pet synastry, human synastry,
pet daily card, oracle, Mayan, Sabian, decans, transits, life cycles.
Every user-facing string must be in the language — no English sentence left
(proper nouns, MC, Kin numbers and breed ids in `name` fields are fine).

English detector
  hi: three Latin words in a row.
  cs: two different English function words in one string (Czech shares the
      alphabet, so letters alone tell nothing).
"""
import re
from datetime import date, datetime

import pytest

from i18n import set_lang, _lang_var

LANGS = ("cs", "hi")

# Keys whose values are ids / codes, not prose.
ID_KEYS = {
    "name", "id", "key", "point", "planet", "sign", "aspect", "element", "modality", "kind", "type",
    "planet1", "planet2", "person1_planet", "person2_planet", "owner_planet", "pet_planet", "nature",
    "band", "relationship_type", "pet_type", "breed", "breed_id", "position", "spread", "mode", "basis",
    "transit_planet", "natal_planet", "phase", "event", "date", "code", "colour", "color",
    "chromatic_family", "earth_family", "castle", "wave_seal_id", "source_url", "url", "tradition_url",
    "family_key", "tone_key", "seal_key", "slug", "animal", "season", "lang", "quality", "category",
    "aspect_type", "sign1", "sign2", "house_system", "glyph", "symbol_id", "maya", "maya_form", "drawn_for_day",
    "applying", "status", "egyptian_name", "timing", "theme_key", "domain_key", "precision", "method",
}
EN_WORDS = {"the", "and", "your", "you", "with", "is", "are", "of", "for", "this", "that", "will",
            "can", "from", "into", "when", "what", "their", "they", "its", "it's", "an", "be", "has",
            "have", "more", "about", "today"}
LATIN_RUN = re.compile(r"\b[A-Za-z][a-z']+(?:[\s,–—-]+[A-Za-z][a-z']+){2,}")
# Proper nouns allowed inside Hindi text (source titles, Dreamspell terms, breed ids in parentheses).
HI_ALLOWED = re.compile(r"The Gods of the Egyptians|Gods of the Egyptians|Marc Edmund Jones|Elsie Wheeler|"
                        r"E\. A\. Wallis Budge|Wallis Budge|Dreamspell|José Argüelles|Jose Arguelles|"
                        r"Swiss Ephemeris|Dane Rudhyar|An Astrological Mandala|"
                        r"\([A-Z][a-z]+(?:-[a-z]+)+\)")   # Budge transliterations, e.g. (Themes-en-khentet)


def _render(lang, fn):
    tok = set_lang(lang)
    try:
        return fn()
    finally:
        _lang_var.reset(tok)


def _strings(o, key=None):
    if isinstance(o, str):
        if key not in ID_KEYS:
            yield key, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _strings(v, k)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _strings(v, key)


def english_leftovers(lang, obj):
    bad = []
    for key, s in _strings(obj):
        if len(s) < 12 or s.startswith(("http", "/")):
            continue
        if lang == "hi":
            t = HI_ALLOWED.sub("", s)
            m = LATIN_RUN.search(t)
            if m and len(m.group(0)) > 14:
                bad.append((key, s[:120]))
        else:
            words = {w.lower() for w in re.findall(r"[A-Za-z']+", s)}
            if len(words & EN_WORDS) >= 2:
                bad.append((key, s[:120]))
    return bad


LEAK = re.compile(r"\{[A-Za-z_]+\}")


def check(lang, obj):
    bad = english_leftovers(lang, obj)
    assert not bad, f"{lang}: {len(bad)} English strings, e.g.\n" + "\n".join(map(str, bad[:15]))
    texts = [s for _, s in _strings(obj)]
    leak = [s for s in texts if LEAK.search(s)]
    assert not leak, leak[:5]
    if lang == "hi":
        dd = [s for s in texts if "।।" in s or ".।" in s or "।." in s]
        assert not dd, dd[:5]
    if lang == "cs":
        rq = [s for s in texts if re.search(r"[«»]", s)]
        assert not rq, rq[:5]


@pytest.fixture(scope="module")
def charts():
    from astro_calculator import calculate_natal_chart
    a = calculate_natal_chart(birth_date=datetime(1990, 6, 15), birth_time="14:30",
                              latitude=50.08, longitude=14.42, timezone_offset=2)
    b = calculate_natal_chart(birth_date=datetime(1987, 11, 3), birth_time="06:10",
                              latitude=28.61, longitude=77.21, timezone_offset=5.5)
    return a, b


@pytest.mark.parametrize("lang", LANGS)
def test_natal_response(lang, charts):
    from natal_interpreter import interpret_natal
    from chart_analyzer import analyze_chart
    for c in charts:
        check(lang, _render(lang, lambda: interpret_natal(c)))
        check(lang, _render(lang, lambda: interpret_natal(c, subject_kind="pet")))
        check(lang, _render(lang, lambda: analyze_chart(c)))


@pytest.mark.parametrize("lang", LANGS)
def test_side_readings(lang, charts):
    from sabian import reading_for_natal
    from egyptian_decans import decan_reading
    from mayan_calculator import galactic_signature
    from life_cycles import life_cycles
    for c in charts:
        check(lang, _render(lang, lambda: reading_for_natal(c)))
        check(lang, _render(lang, lambda: decan_reading(c)))
    for d in ("1990-06-15", "1987-11-03", "2001-02-28"):
        check(lang, _render(lang, lambda: galactic_signature(d)))
    check(lang, _render(lang, lambda: life_cycles("1990-06-15", today=date(2026, 12, 30),
                                                   birth_time="14:30", timezone_offset=2)))


@pytest.mark.parametrize("lang", LANGS)
def test_transit_response(lang, charts):
    from transit_calculator import calculate_transit_chart
    from transit_interpretations import annotate_aspects

    def run():
        t = calculate_transit_chart(natal_chart=charts[0], target_date=datetime(2026, 12, 30, 12))
        annotate_aspects(t["aspects"])
        return t
    check(lang, _render(lang, run))


@pytest.mark.parametrize("lang", LANGS)
def test_synastry_response(lang):
    import server
    req = server.SynastryRequest(
        person1_birth_date="1990-06-15", person1_birth_time="14:30", person1_latitude=50.08,
        person1_longitude=14.42, person1_timezone_offset=2,
        person2_birth_date="1987-11-03", person2_birth_time="06:10", person2_latitude=28.61,
        person2_longitude=77.21, person2_timezone_offset=5.5, relationship_type="romantic")
    r = _render(lang, lambda: server._synastry_sync(req))
    check(lang, r["synastry"])


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("kind,breed", [("cat", "Persian"), ("dog", "Dalmatian"), ("dog", "Mixed Breed Dog")])
def test_pet_synastry_response(lang, kind, breed):
    import pet_synastry as ps
    r = _render(lang, lambda: ps.calculate_complete_pet_synastry(
        kind, datetime(1990, 6, 15), "14:30", 50.08, 14.42, 2, breed,
        pet_birth_month=4, pet_birth_year=2021, pet_birth_day=12, pet_adoption_date="2021-07-01"))
    check(lang, r)
    score = r.get("compatibility_score") or r.get("score") or (r.get("harmony") or {}).get("score")
    if isinstance(score, (int, float)):
        assert 60 <= score <= 100


@pytest.mark.parametrize("lang", LANGS)
def test_pet_daily_response(lang):
    import pet_daily
    import pet_synastry as ps
    for kind, breed in (("cat", "Persian"), ("dog", "Dalmatian")):
        data = ps.get_breeds_for_pet_type(kind)[breed]
        for d in range(1, 30, 4):
            c = pet_daily.card(pet_type=kind, breed=breed, breed_data=data, sun_signs=["Aries"],
                               day=date(2026, 12, d), lang=lang, key=f"k{d}")
            check(lang, c)


@pytest.mark.parametrize("lang", LANGS)
def test_oracle_response(lang):
    import oracle_deck as od
    import oracle_i18n as oi
    for spread in ("single", "three_card", "compass", "mirror"):
        r = _render(lang, lambda: od.draw(question="", spread=spread, anchor_kin=42, deep=True,
                                          mode="stateless"))
        check(lang, r)
    card = _render(lang, lambda: od._card(77, "card", oi.T[lang]["daily_meaning"], deep=True))
    check(lang, card)
    check(lang, oi.daily_short(lang, {"headline": card["headline"], "tone": card["tone"],
                                      "solar_seal": card["solar_seal"]}))
