"""
Readings in every supported language — pure Python, no server needed.

Renders each reading builder in en/tr/ru/zh and checks: nothing crashes,
translated output differs from English, no `{placeholder}` leaks, English
stays the source, and the app's glossary copy matches the server's.
"""
import json
import os
import re
from datetime import datetime

import pytest

from i18n import set_lang, _lang_var, parse_lang
from astro_calculator import calculate_natal_chart

LANGS = ["en", "tr", "ru", "zh", "cs", "hi"]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # backend/
LEAK = re.compile(r"\{[a-z_]+\}")


@pytest.fixture(scope="module")
def chart():
    return calculate_natal_chart(birth_date=datetime(1990, 6, 15), birth_time="14:30",
                                 latitude=41.01, longitude=28.97, timezone_offset=3)


def _texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _texts(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _texts(v)


def _render(lang, fn):
    tok = set_lang(lang)
    try:
        return fn()
    finally:
        _lang_var.reset(tok)


def _builders(chart):
    from natal_interpreter import interpret_natal
    from sabian import reading_for_natal
    from egyptian_decans import decan_reading
    from mayan_calculator import galactic_signature
    import transit_interpretations as ti
    return {
        "natal": lambda: interpret_natal(chart),
        "natal_pet": lambda: interpret_natal(chart, subject_kind="pet"),
        "sabian": lambda: reading_for_natal(chart),
        "decans": lambda: decan_reading(chart),
        "mayan": lambda: galactic_signature("1990-06-15"),
        "transit": lambda: [ti.get_transit_interpretation("Mars", "Square", "Venus"),
                            ti.get_transit_interpretation("Saturn", "Conjunction", "Moon")],
    }


@pytest.mark.parametrize("name", ["natal", "natal_pet", "sabian", "decans", "mayan", "transit"])
def test_reading_renders_in_every_language(chart, name):
    fn = _builders(chart)[name]
    en = " ".join(_texts(_render("en", fn)))
    for lang in LANGS[1:]:
        out = " ".join(_texts(_render(lang, fn)))
        assert out and out != en, f"{name}/{lang} identical to English"
        assert not LEAK.search(out), f"{name}/{lang} leaks placeholder: {LEAK.search(out).group()}"


def test_chinese_natal_has_no_english_prose(chart):
    from natal_interpreter import interpret_natal
    r = _render("zh", lambda: interpret_natal(chart))
    for p in r["placements"]:
        for text in (p["synthesis"], p["sign_text"]["text"]):
            assert not re.search(r"[A-Za-z]{4,} [A-Za-z]{4,}", text), text


def test_english_is_unchanged_by_translations(chart):
    from planet_in_sign import interpret_planet_in_sign, INTERPRETATIONS
    r = _render("en", lambda: interpret_planet_in_sign("Sun", "Aries"))
    assert r["text"] == INTERPRETATIONS["Sun"]["Aries"]["text"]


def test_russian_headline_gender_agreement():
    from mayan_i18n import ru_headline
    assert ru_headline("Магнитный", "Синяя Ночь") == "Синяя Магнитная Ночь"
    assert ru_headline("Обертонный", "Белое Зеркало") == "Белое Обертонное Зеркало"
    assert ru_headline("Космический", "Красный Дракон") == "Красный Космический Дракон"


@pytest.mark.parametrize("header,lang", [
    (None, "en"), ("tr", "tr"), ("tr-TR,tr;q=0.9", "tr"), ("ru-RU", "ru"),
    ("zh-Hans-CN", "zh"), ("de-DE, en", "en"), ("fr", "en"),
])
def test_accept_language_parsing(header, lang):
    assert parse_lang(header) == lang


def test_frontend_glossary_matches_backend():
    a = json.load(open(os.path.join(HERE, "locales", "names.json"), encoding="utf-8"))
    b = json.load(open(os.path.join(HERE, "..", "frontend", "src", "i18n", "names.json"), encoding="utf-8"))
    assert a == b, "copy backend/locales/names.json to frontend/src/i18n/names.json"
