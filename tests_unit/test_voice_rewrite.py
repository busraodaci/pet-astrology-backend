"""Voice rewrite (docs/content/VOICE_AND_STORY_GUIDE.md): natal story tables,
pet result tables, pet ↔ owner aspect templates. No names, no persona,
no "ADVICE:" capitals, every language complete."""
import re

import natal_story as ns
import pet_i18n as pi
import synastry_i18n as si
from test_content_policy import hits_in

LANGS = ("en", "tr", "ru", "zh", "cs", "hi")
ELS = ("Fire", "Earth", "Air", "Water")


def _shape(o):
    if isinstance(o, dict):
        return {k: _shape(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_shape(v) for v in o]
    return type(o).__name__


def test_natal_story_same_tree_in_every_language():
    en = _shape(ns.STORY["en"])
    for lang in LANGS[1:]:
        assert _shape(ns.STORY[lang]) == en, lang


def test_natal_story_placeholders_match():
    rx = re.compile(r"\{[a-z_]+\}")
    for key, tpl in ns.STORY["en"]["tpl"].items():
        want = set(rx.findall(tpl)) - {"{nth}", "{n}", "{sign}", "{sign_in}"}
        for lang in LANGS[1:]:
            got = set(rx.findall(ns.STORY[lang]["tpl"][key])) - {"{nth}", "{n}", "{sign}", "{sign_in}"}
            assert got == want, (lang, key)


def test_texts_have_no_names_and_pass_policy():
    texts = list(ns.all_texts())
    texts += [v for row in pi.ARCHETYPE.values() for part in row for v in part.values()]
    texts += [row[l] for k, row in pi.TXT.items() if k.startswith("sun_pair_") for l in LANGS]
    for t in texts:
        assert "{name" not in t and not hits_in(t), t
        assert not re.search(r"\b(anger|fight|aggress\w*|ADVICE|TAVSİYE|СОВЕТ)\b", t), t


def test_ru_pet_lines_gender_safe():
    """RU pet lines never use a past tense or a pronoun for the pet's sex."""
    S = ns.STORY["ru"]
    lines = [x for row in S["pet"].values() for pair in row.values() for x in pair]
    lines += list(S["pet_image"].values()) + list(S["pet_gloss"].values())
    for t in lines:
        assert not re.search(r"\b(она|её|ей)\b", t), t
        assert not re.search(r"[а-я]{2,}[аеиоуыя](ла|лась)\b", re.sub(r"\b(сначала|игла|мгла|стрела|правила)\b", "", t, flags=re.I)), t


def test_sun_pairs_and_archetypes_cover_every_cell():
    for a in ELS:
        for b in ELS:
            assert all(pi.TXT[f"sun_pair_{a}|{b}"][l] for l in LANGS)
            assert f"{a}|{b}" in pi.ARCHETYPE
            for lang in LANGS:
                arc = pi.archetype(lang, a, b)
                assert arc and "{" not in arc["text"]
    assert pi.archetype("en", "Air")["key"] == "Air|Air"


def test_pet_owner_aspect_templates_no_caps_advice():
    for lang in LANGS:
        for tpl in si.PET_TEMPLATES[lang].values():
            assert not re.search(r"ADVICE|TAVSİYE|СОВЕТ|建议", tpl), tpl
        for pair in si.PET_PAIRS[lang].values():
            assert not hits_in(" ".join(pair.values()))
            assert not re.search(r"treat|ödül mama|лакомств|零食", " ".join(pair.values()), re.I)
