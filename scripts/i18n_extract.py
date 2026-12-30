"""
Dump the translatable text of each reading table to locales/en/<module>.<TABLE>.json
(the skeleton translators work from) and check other languages against it.

    python scripts/i18n_extract.py            # write English skeletons
    python scripts/i18n_extract.py --check    # report missing / extra / placeholder issues
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib
from locales import _skey, _DIR

# module → tables. Fields listed in WORD_FIELDS keep single words (display
# tags); every other single-word string is an identifier the code relies on.
TABLES = {
    "aspect_interpretations": ["ASPECT_TEXTURE", "ASPECTS"],
    "planet_in_house": ["HOUSE_THEMES", "INTERPRETATIONS"],
    "planet_in_sign": ["INTERPRETATIONS"],
    "sabian_meanings": ["MEANINGS"],
    "sabian_data": ["SABIAN_SYMBOLS"],
    "pet_synastry": ["CAT_BREEDS", "DOG_BREEDS", "BIRTH_MONTH_INFLUENCES"],
    "egyptian_data": ["DECANS"],
    "mayan_data": ["GALACTIC_TONES", "SOLAR_SEALS", "CASTLE_MEANINGS", "CHROMATIC_MEANINGS", "EARTH_FAMILY_VOICES"],
    "oracle_deck": ["POSITION_LENSES", "SPREADS"],
    "transit_interpretations": ["GENERIC_TRANSIT_THEMES", "GENERIC_ASPECT_TEXTURE", "BESPOKE_INTERPRETATIONS"],
    "natal_interpreter": ["_HOUSE_AREA"],
    "chart_analyzer": ["_HOUSE_KEYWORDS"],
    "pet_lens": ["PET_HOUSE_AREA"],
    "pet_compatibility": ["PET_COMPATIBILITY_MATRIX"],
    "planet_voices": ["PLANET_VOICES"],
    "life_cycles": ["SATURN_PHASES", "JUPITER_PHASE", "NODAL_PHASE"],
}
WORD_FIELDS = {"keywords", "keyword", "traits", "essence", "power", "direction", "function", "title", "label", "name"}
NEVER_FIELDS = {"sign", "ruling_planet", "element_affinity", "compatible_signs", "challenging_signs",
                "needs", "dislikes", "egyptian_name", "maya", "colour", "color", "tense", "key", "id",
                "ideal_cat_breeds", "ideal_dog_breeds", "sun_sign_range", "planet", "aspect", "element",
                "modality", "nature", "tone", "glyph"}
# Fragment tables whose translations live in per-language code templates
# (natal_i18n.py, transit_interpretations._I18N) instead of JSON overlays.
CODE_TEMPLATED = {
    "aspect_interpretations.ASPECT_TEXTURE", "planet_in_house.HOUSE_THEMES",
    "transit_interpretations.GENERIC_TRANSIT_THEMES", "transit_interpretations.GENERIC_ASPECT_TEXTURE",
    "natal_interpreter._HOUSE_AREA", "chart_analyzer._HOUSE_KEYWORDS",
    "pet_lens.PET_HOUSE_AREA", "planet_voices.PLANET_VOICES",
}
PLACEHOLDER = re.compile(r"\{[^{}]*\}")


def text_of(o, field=None):
    """Translatable skeleton of o, or None if it holds no display text."""
    if field in NEVER_FIELDS:
        return None
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            t = text_of(v, k if isinstance(k, str) else field)
            if t is not None:
                out[_skey(k)] = t
        return out or None
    if isinstance(o, (list, tuple)):
        items = [text_of(v, field) for v in o]
        return items if any(i is not None for i in items) else None
    if isinstance(o, str):
        s = o.strip()
        if not re.search(r"[A-Za-z]", s):
            return None
        if " " in s or field in WORD_FIELDS:
            return o
    return None


def leaves(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o


def main():
    check = "--check" in sys.argv
    total = 0
    for mod, tabs in TABLES.items():
        m = importlib.import_module(mod)
        for t in tabs:
            sk = text_of(getattr(m, t))
            name = f"{mod}.{t}.json"
            en = dict(leaves(sk))
            total += sum(len(v.split()) for v in en.values())
            if not check:
                os.makedirs(os.path.join(_DIR, "en"), exist_ok=True)
                with open(os.path.join(_DIR, "en", name), "w", encoding="utf-8") as f:
                    json.dump(sk, f, ensure_ascii=False, indent=1)
                continue
            if f"{mod}.{t}" in CODE_TEMPLATED:
                continue
            for lang in ("tr", "ru", "zh", "cs", "hi"):
                p = os.path.join(_DIR, lang, name)
                if not os.path.exists(p):
                    print(f"{lang} {name}: MISSING FILE"); continue
                tr = dict(leaves(json.load(open(p, encoding="utf-8"))))
                miss = [k for k in en if not (tr.get(k) or "").strip()]
                extra = [k for k in tr if k not in en]
                ph = [k for k in en if k in tr and sorted(PLACEHOLDER.findall(en[k])) != sorted(PLACEHOLDER.findall(tr[k]))]
                same = [k for k in en if tr.get(k) == en[k] and " " in en[k]]
                status = "ok" if not (miss or extra or ph) else "PROBLEMS"
                print(f"{lang} {name}: {status} missing={len(miss)} extra={len(extra)} placeholder={len(ph)} untranslated={len(same)}")
                for k in (miss + extra + ph)[:5]: print("    ", k)
    if not check:
        print("English skeleton words:", total)


if __name__ == "__main__":
    main()
