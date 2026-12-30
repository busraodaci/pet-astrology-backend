"""
Czech (cs) and Hindi (hi): every per-language table that has the other
languages also has these two, and they are real translations.

• Completeness: any dict (at any depth, in any module global) holding "ru"
  and "zh" keys must hold "cs" and "hi" too, with the same placeholders as
  English.
• Accept-Language maps cs / cs-CZ / hi / hi-IN.
"""
import importlib
import re
import string

import pytest

from i18n import parse_lang, SUPPORTED

MODULES = [
    "api_messages", "aspect_interpretations", "astro_calculator", "chart_analyzer", "egyptian_decans",
    "email_service", "life_cycles", "mayan_i18n", "natal_i18n", "natal_story", "oracle_i18n", "pet_daily",
    "pet_i18n", "sabian", "synastry_i18n", "transit_calculator", "transit_interpretations",
]
NEW = ("cs", "hi")
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
CZECH = re.compile(r"[áčďéěíňóřšťúůýž]", re.IGNORECASE)


def _fields(s):
    try:
        return {f for _, f, _, _ in string.Formatter().parse(s) if f}
    except ValueError:
        return None


def _walk(o, path, seen, out):
    if id(o) in seen:
        return
    seen.add(id(o))
    if isinstance(o, dict):
        keys = set(o.keys())
        if {"ru", "zh"} <= keys or {"ru", "tr"} <= keys:
            out.append((path, o))
        for k, v in o.items():
            _walk(v, f"{path}/{k}", seen, out)
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            _walk(v, f"{path}[{i}]", seen, out)


def lang_tables():
    out = []
    for name in MODULES:
        m = importlib.import_module(name)
        seen = set()
        for g, v in vars(m).items():
            if g.startswith("__") or callable(v) or type(v).__name__ == "module":
                continue
            _walk(v, f"{name}.{g}", seen, out)
    return out


def test_supported_has_cs_hi():
    assert "cs" in SUPPORTED and "hi" in SUPPORTED


@pytest.mark.parametrize("header,lang", [
    ("cs", "cs"), ("cs-CZ", "cs"), ("cs-CZ,cs;q=0.9,en;q=0.8", "cs"), ("cz", "cs"),
    ("hi", "hi"), ("hi-IN", "hi"), ("hi-IN,hi;q=0.9,en-IN;q=0.8", "hi"), ("sk-SK, cs", "cs"),
    ("de, hi-IN;q=0.5", "hi"),
])
def test_accept_language_cs_hi(header, lang):
    assert parse_lang(header) == lang


def test_every_language_table_has_cs_and_hi():
    missing = [f"{p} → {l}" for p, d in lang_tables() for l in NEW if l not in d]
    assert not missing, f"{len(missing)} tables without cs/hi:\n" + "\n".join(missing[:80])


def _leaves(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _leaves(v, f"{path}/{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _leaves(v, f"{path}[{i}]")


def test_cs_hi_placeholders_match_russian():
    """Same {fields} as the Russian sibling (Russian is the closest inflected model).
    Czech/Hindi may use extra pet case keys, so only missing fields fail."""
    bad = []
    for p, d in lang_tables():
        ref = dict(_leaves(d.get("ru")))
        for l in NEW:
            if l not in d:
                continue
            for sub, text in _leaves(d[l]):
                r = ref.get(sub)
                if r is None:
                    continue
                fr, fl = _fields(r), _fields(text)
                if fr is None or fl is None:
                    continue
                gone = {f for f in fr - fl if f not in _OPTIONAL}
                if (p, l, sub) in _NAMELESS_OK:
                    gone -= {"name"}
                if gone:
                    bad.append(f"{p}/{l}{sub}: missing {sorted(gone)}")
    assert not bad, "\n".join(bad[:80])


# Czech email greeting is "Ahoj!" on purpose: the name would need the vocative.
_NAMELESS_OK = {("email_service._COMMON", "cs", "/hi_html"), ("email_service._COMMON", "cs", "/hi_text")}

# Case/gender helper keys that Russian uses but cs/hi may phrase differently.
_OPTIONAL = {"pet_gen", "Pet_gen", "this_gen", "This_dat", "bare_ins", "el_gen", "bare", "pet", "Pet", "plural"}


def test_hindi_is_devanagari_and_czech_is_czech():
    bad = []
    for p, d in lang_tables():
        for sub, text in _leaves(d.get("hi")):
            if len(text) > 25 and not DEVANAGARI.search(text):
                bad.append(f"{p}/hi{sub}: {text[:60]!r}")
        cs = " ".join(t for _, t in _leaves(d.get("cs")))
        if len(cs) > 200 and not CZECH.search(cs):
            bad.append(f"{p}/cs: no Czech letters")
    assert not bad, "\n".join(bad[:80])


def test_no_ascii_quotes_or_double_danda():
    bad = []
    for p, d in lang_tables():
        for l in NEW:
            for sub, text in _leaves(d.get(l)):
                if "।।" in text or "। ।" in text or ".।" in text or "।." in text:
                    bad.append(f"{p}/{l}{sub}: {text[:60]!r}")
                if l == "cs" and re.search(r"[«»]", text):
                    bad.append(f"{p}/cs{sub}: Russian quotes {text[:60]!r}")
    assert not bad, "\n".join(bad[:80])


def test_ordinals_and_locatives():
    import natal_i18n as nl
    assert nl.house_in("hi", 4) == "चौथे भाव में"
    assert nl.house_in("hi", 1) == "पहले भाव में"
    assert nl.house_ordinal("hi", 10, oblique=False) == "दसवाँ"
    assert nl.house_in("cs", 10) == "v 10. domě"
    assert nl.sign_in("cs", "Leo") == "ve Lvu" and nl.sign_in("cs", "Aries") == "v Beranu"
    assert nl.sign_in("hi", "Leo") == "सिंह राशि में"
    assert nl.house_label("cs", 4) == "4. dům" and nl.house_label("hi", 4) == "भाव 4"


def test_full_stop_helpers():
    from i18n import strip_stop, end_sentence, full_stop
    assert strip_stop("शांत समय।") == "शांत समय" and strip_stop("Klid.") == "Klid"
    assert end_sentence("hi", "शांत समय") == "शांत समय।" and end_sentence("hi", "शांत समय।") == "शांत समय।"
    assert full_stop("cs") == "."


def test_mayan_family_paragraph_no_double_danda():
    from i18n import set_lang, _lang_var
    from mayan_calculator import galactic_signature
    for d in ("1990-06-15", "1987-11-03", "2001-02-28", "1975-09-09"):
        tok = set_lang("hi")
        try:
            r = galactic_signature(d)
        finally:
            _lang_var.reset(tok)
        text = " ".join(t for _, t in _leaves(r))
        assert "।।" not in text and "। ।" not in text and ".।" not in text


def test_pet_dates_in_cs_hi():
    from datetime import date
    import pet_i18n as pi
    assert pi.date_text("cs", date(2023, 4, 12)) == "12. dubna 2023"
    assert pi.date_text("hi", date(2023, 4, 12)) == "12 अप्रैल 2023"
