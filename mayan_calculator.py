"""
Mayan Tzolkin (Galactic Signature) calculator.

Given a Gregorian birth date, returns:
    - kin       (1..260)  — the 260-day signature
    - tone      (1..13)   — Galactic Tone qualifier
    - day_sign  (1..20)   — Solar Seal archetype
    - chromatic_family    — Dreamspell EARTH family (polar…gateway, 4 seals; legacy key)
    - earth_family        — Dreamspell COLOUR family (Red…Yellow, 5 seals; legacy key)
    - families            — both, correctly named and labelled
    - oracle              — guide, analog, antipode, occult
    - rich semantics for each (from mayan_data.py)

The count is the Dreamspell (Law of Time, José & Lloydine Argüelles) count,
which is what every text in this app describes (tones, seals, castles,
wave spells, the oracle): 26 July 1987 = Kin 34 White Galactic Wizard, and
29 February is not counted (it carries the same kin as 28 February), so
every 26 July advances by 105 kins. This differs from the classic Maya
day count (GMT correlation, JD 584283), which never skips a day and so
drifts from Dreamspell by one kin per leap year; the app used GMT by
mistake before 2026-12-29, giving a different kin for every date.

Pure Python — no external dependencies, no network, no AI.
"""

from datetime import date, datetime
from functools import lru_cache
from typing import Dict, Optional, Union

from i18n import current_lang
import mayan_i18n as mi
from mayan_data import (
    chromatic_family, earth_family, get_solar_seal, get_tone,
    GALACTIC_TONES, SOLAR_SEALS, CHROMATIC_FAMILIES, EARTH_FAMILIES,
    CASTLE_MEANINGS, CHROMATIC_MEANINGS, EARTH_FAMILY_VOICES,
)

import calendar

# Dreamspell anchor: 26 July 1987 (Harmonic Convergence year) = Kin 34.
DREAMSPELL_ANCHOR = date(1987, 7, 26)
DREAMSPELL_ANCHOR_KIN = 34


def _leap_days_after(a: date, b: date) -> int:
    """Number of 29 Februaries d with a < d <= b (a <= b)."""
    n = 0
    for y in range(a.year, b.year + 1):
        if calendar.isleap(y) and a < date(y, 2, 29) <= b:
            n += 1
    return n


def _to_date(birth: Union[date, datetime, str]) -> date:
    if isinstance(birth, str):
        # accept "YYYY-MM-DD" and ISO datetimes
        birth = datetime.fromisoformat(birth.replace("Z", "+00:00"))
    if isinstance(birth, datetime):
        birth = birth.date()
    if not isinstance(birth, date):
        raise TypeError(f"Unsupported birth type: {type(birth)}")
    return birth


def kin_from_date(birth: Union[date, datetime, str]) -> int:
    """Dreamspell Kin (1..260) for a calendar date.

    Counts days from the anchor (26 Jul 1987 = Kin 34) without 29 February:
    29 Feb gets the same kin as 28 Feb, and 1 March the next one."""
    d = _to_date(birth)
    if d.month == 2 and d.day == 29:
        d = date(d.year, 2, 28)
    a = DREAMSPELL_ANCHOR
    if d >= a:
        offset = (d - a).days - _leap_days_after(a, d)
    else:
        offset = -((a - d).days - _leap_days_after(d, a))
    return (DREAMSPELL_ANCHOR_KIN - 1 + offset) % 260 + 1


def kin_to_signature(kin: int) -> Dict:
    """Decompose a Kin (1..260) into (tone, day_sign) and attach metadata."""
    if not 1 <= kin <= 260:
        raise ValueError(f"kin must be 1..260, got {kin}")

    tone_num = ((kin - 1) % 13) + 1
    seal_num = ((kin - 1) % 20) + 1

    lang = current_lang()
    if lang != "en":
        tb = mi.tables(lang)
        tone, seal = tb["tones"][tone_num - 1], tb["seals"][seal_num - 1]
    else:
        tone = get_tone(tone_num)
        seal = get_solar_seal(seal_num)

    return {
        "kin": kin,
        "tone": tone,
        "solar_seal": seal,
        "chromatic_family": chromatic_family(seal_num),
        "earth_family": earth_family(seal_num),
        "headline": mi.headline(lang, tone, seal),
        "maya_form": f"{tone_num} {seal['maya']}",
        "core_question": tone["question"],
    }


# ─── Oracle relationships ────────────────────────────────────────────
# Dreamspell "fifth-force oracle" (Argüelles, Dreamspell 1990; 13 Moon
# calendar): around every kin (the destiny) stand four partners.
#   • Guide    — same tone and same colour; the seal follows the tone class:
#                tones 1, 6, 11 → own seal · 2, 7, 12 → seal +12 ·
#                3, 8, 13 → seal +4 · 4, 9 → seal −4 · 5, 10 → seal +8
#                (all offsets ≡ 0 mod 4, so the colour never changes)
#   • Analog   — same tone; seals sum to 19 (mod 20, Sun = 20 ≡ 0):
#                Dragon–Mirror, Wind–Earth, Night–Warrior, Seed–Eagle,
#                Serpent–Wizard, World-Bridger–Skywalker, Hand–Human,
#                Star–Monkey, Moon–Dog, Storm–Sun
#   • Antipode — same tone, seal +10 (kin + 130)
#   • Occult   — tones sum to 14 and seals sum to 21 (kin 261 − kin)
# Examples: Kin 207 Blue Crystal Hand → analog Kin 12, guide Kin 259 Blue
# Crystal Storm; Kin 11 → analog Yellow Spectral Star (Kin 128).

_GUIDE_OFFSET = {1: 0, 6: 0, 11: 0, 2: 12, 7: 12, 12: 12, 3: 4, 8: 4, 13: 4,
                 4: 16, 9: 16, 5: 8, 10: 8}


def _tone_seal(kin: int):
    return ((kin - 1) % 13) + 1, ((kin - 1) % 20) + 1


def find_kin(tone_number: int, seal_number: int) -> int:
    """The unique kin (1..260) with this tone × seal (Chinese remainder:
    40 ≡ 1 mod 13, 0 mod 20; 221 ≡ 0 mod 13, 1 mod 20)."""
    if not (1 <= tone_number <= 13 and 1 <= seal_number <= 20):
        raise ValueError(f"no kin matches tone={tone_number} seal={seal_number}")
    return (40 * (tone_number - 1) + 221 * (seal_number - 1)) % 260 + 1


def antipode_of(kin: int) -> int:
    """Antipode — same tone, seal +10 (130 days away): the strengthening partner."""
    return ((kin - 1 + 130) % 260) + 1


def occult_of(kin: int) -> int:
    """Occult (hidden) — tones sum to 14, seals sum to 21 (261 − kin)."""
    return 261 - kin


def analog_of(kin: int) -> int:
    """Analog (support) — same tone, seals summing to 19 (mod 20)."""
    tone_num, seal_num = _tone_seal(kin)
    analog_seal = (19 - seal_num) % 20 or 20
    return find_kin(tone_num, analog_seal)


def guide_of(kin: int) -> int:
    """Guide — same tone and colour, seal offset by tone class."""
    tone_num, seal_num = _tone_seal(kin)
    guide_seal = (seal_num - 1 + _GUIDE_OFFSET[tone_num]) % 20 + 1
    return find_kin(tone_num, guide_seal)


@lru_cache(maxsize=None)
def _slim_signature_cached(kin: int, lang: str) -> Dict:
    sig = kin_to_signature(kin)
    return {
        "kin": sig["kin"],
        "headline": sig["headline"],
        "maya_form": sig["maya_form"],
        "tone_number": sig["tone"]["number"],
        "tone_name": sig["tone"]["name"],
        "seal_number": sig["solar_seal"]["number"],
        "seal_name": sig["solar_seal"]["name"],
        "seal_colour": sig["solar_seal"]["colour"],
        "seal_essence": sig["solar_seal"]["essence"],
    }


def _slim_signature(kin: int) -> Dict:
    """A compact signature dict (no recursion) for oracle partners
    (pure function of kin + language: cached; callers copy it)."""
    return dict(_slim_signature_cached(kin, current_lang()))


# role values are style keys for the app (MayanTzolkin ROLE_BADGE); the
# displayed words are `label` and `gift`.
_PARTNERS = (("guide", guide_of, "guide"), ("analog", analog_of, "supporter"),
             ("antipode", antipode_of, "challenger"), ("occult", occult_of, "hidden"))


def oracle_for(kin: int) -> Dict:
    """The four oracle partners (guide, analog, antipode, occult) with label
    and gift text in the request language."""
    t = mi.oracle_text(current_lang())
    return {key: {**_slim_signature(fn(kin)), "role": role,
                  "label": t["label_" + key], "gift": t["gift_" + key]}
            for key, fn, role in _PARTNERS}


def families_of(seal_number: int) -> Dict:
    """Earth family + colour family with localized labels."""
    lang = current_lang()
    ek, ck = chromatic_family(seal_number), earth_family(seal_number)
    chrom = (mi.tables(lang)["chromatic"] if lang != "en" else CHROMATIC_MEANINGS).get(ek, {})
    return {
        "earth": {"key": ek, "label": chrom.get("name", ek), "function": chrom.get("function", ""),
                  "seals": list(CHROMATIC_FAMILIES.get(ek, []))},
        "colour": {"key": ck.lower(), "label": mi.colour_family_label(lang, ck),
                   "seals": list(EARTH_FAMILIES.get(ck, []))},
    }


# ─── Wave Spell (the 13-day wavespell containing your kin) ───────────

def wave_spell_of(kin: int) -> Dict:
    """
    The 13-day wave that contains this kin. The wave is named for its first
    kin's seal (e.g. 'Red Dragon Wavespell', 'Blue Hand Wavespell').
    """
    wave_index = (kin - 1) // 13              # 0..19
    wave_start_kin = wave_index * 13 + 1       # 1, 14, 27, 40, ...
    wave_seal_number = ((wave_start_kin - 1) % 20) + 1
    wave_seal = get_solar_seal(wave_seal_number)
    position_in_wave = ((kin - 1) % 13) + 1
    lang = current_lang()
    if lang != "en":
        t = mi.T[lang]
        ws = mi.tables(lang)["seals"][wave_seal_number - 1]
        return {
            "wave_index": wave_index + 1, "wave_name": mi.wave_name(lang, wave_seal_number),
            "wave_seal": ws, "start_kin": wave_start_kin, "end_kin": wave_start_kin + 12,
            "your_position": position_in_wave,
            "theme": t["wave_theme"].format(wave=mi.wave_name(lang, wave_seal_number), seal=ws["name"],
                                            pos=position_in_wave, essence=ws["essence"]),
        }
    return {
        "wave_index": wave_index + 1,           # 1..20
        "wave_name": f"{wave_seal['name']} Wavespell",
        "wave_seal": wave_seal,
        "start_kin": wave_start_kin,
        "end_kin": wave_start_kin + 12,
        "your_position": position_in_wave,       # 1..13 (== your tone)
        "theme": (
            f"You are seated in position {position_in_wave} of the "
            f"{wave_seal['name']} Wavespell — a 13-day initiation arc led by "
            f"the {wave_seal['essence']} of {wave_seal['name']}."
        ),
    }


# ─── Personal narrative ───────────────────────────────────────────────
# A weaving of all the data into a flowing 3-part reading. No AI — pure
# template substitution that adapts to whatever signature you carry.

def _strip_to(action: str) -> str:
    """tone['action']/seal['action'] are stored as 'to X' for verb-phrase use.
    When we need just the verb root, strip the leading 'to '."""
    s = (action or "").strip()
    return s[3:] if s.lower().startswith("to ") else s


def _ing_form(verb_root: str) -> str:
    """Crude English '-ing' form. Good enough for the small verb set we use."""
    v = verb_root.strip()
    if not v:
        return v
    # 'be' → 'being' (we don't use it but be safe)
    if v.endswith("ie"):
        return v[:-2] + "ying"
    if v.endswith("e") and v not in ("see", "agree"):
        return v[:-1] + "ing"
    if len(v) >= 3 and v[-1] in "bcdfghjklmnpqrstvwxz" and v[-2] in "aeiou" and v[-3] not in "aeiou":
        # CVC pattern → double final consonant ("plan" → "planning")
        return v + v[-1] + "ing"
    return v + "ing"


def _a_or_an(word: str) -> str:
    """Return 'a' or 'an' depending on the next word's first sound."""
    if not word:
        return "a"
    return "an" if word[0].lower() in "aeiou" else "a"


# Dreamspell lists each tone's / seal's power as a verb or a noun
# (Argüelles: "Unify", "Birth"). The English paragraphs say "from a place of
# <power>", which needs a noun: one fitting noun per power word.
POWER_NOUN_EN = {
    "unify": "unity", "stabilise": "stability", "activate": "activation",
    "measure": "measure", "command": "command", "balance": "balance",
    "inspire": "inspiration", "harmonise": "harmony", "realise": "realisation",
    "perfect": "perfection", "release": "release", "dedicate": "dedication",
    "transcend": "transcendence", "communicate": "communication",
    "equalise": "equality", "purify": "purity", "create": "creation",
    "ascend": "ascension",
}


def power_noun_en(word: str) -> str:
    return POWER_NOUN_EN.get((word or "").lower(), word)


def _ordinal(n: int) -> str:
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def build_narrative(sig: Dict, oracle: Dict, wave: Dict) -> Dict:
    lang = current_lang()
    if lang != "en":
        return _narrative_i18n(lang, sig, oracle, wave)
    tone = sig["tone"]
    seal = sig["solar_seal"]
    tone_verb = _strip_to(tone["action"])
    seal_verb = _strip_to(seal["action"])
    castle_info = CASTLE_MEANINGS.get(sig["castle"], {})
    chrom_info = CHROMATIC_MEANINGS.get(sig["chromatic_family"], {})
    family_voice = EARTH_FAMILY_VOICES.get(sig["earth_family"], "")

    intro = (
        f"You are Kin {sig['kin']} of 260 — {sig['headline']}, written in the "
        f"Maya tongue as {sig['maya_form']}. This is your Galactic Signature: "
        f"the precise note the cosmos was sounding the day you arrived."
    )

    tone_para = (
        f"Your Galactic Tone is {tone['name']} — the {_ordinal(tone['number'])} tone of "
        f"the wave, carrying the essence of {tone['essence']}. {tone['theme']} "
        f"This tone asks one defining question of you: “{tone['question']}” "
        f"To live this tone consciously is {tone['action']} from a place "
        f"of {power_noun_en(tone['power'])}."
    )

    seal_para = (
        f"Your Solar Seal is the {seal['name']} ({seal['maya']}). "
        f"{seal['theme']} The {seal['name']} carries the essence of "
        f"{seal['essence']}; your gift is {seal['action']} from the place "
        f"of {power_noun_en(seal['power'])}. As a {seal['colour'].capitalize()}-coloured seal, "
        f"you belong to {family_voice}."
    )

    chrom_function = chrom_info.get("function", "")
    chrom_theme = (chrom_info.get("theme", "") or "").rstrip(".。।").rstrip()
    family_para = (
        f"You belong to the {chrom_info.get('name', '')}: you are {_a_or_an(chrom_function)} "
        f"{chrom_function} of the galactic spectrum. {chrom_theme}. "
        f"You enter the Tzolkin through the {castle_info.get('name','')}, the "
        f"chamber of {castle_info.get('function','')}. {castle_info.get('theme','')}"
    )

    wave_para = (
        f"Zooming in on the 13-day window of your birth: you are step "
        f"{wave['your_position']} of the {wave['wave_name']}. "
        f"This wavespell unfolds the {wave['wave_seal']['essence']} of the "
        f"{wave['wave_seal']['name']}, and your position within it is the "
        f"{tone['name']} expression of that arc."
    )

    oracle_para = (
        f"Your oracle is a cross of resonance around your own kin. Your Guide is "
        f"{oracle['guide']['headline']} (Kin {oracle['guide']['kin']}) — the "
        f"higher power that leads your choices. Your supporting Analog is "
        f"{oracle['analog']['headline']} (Kin {oracle['analog']['kin']}) — "
        f"the energy where things move easily for you. Your strengthening "
        f"Antipode is {oracle['antipode']['headline']} (Kin "
        f"{oracle['antipode']['kin']}) — the friction that brings your wholeness. "
        f"Your hidden Occult gift is {oracle['occult']['headline']} (Kin "
        f"{oracle['occult']['kin']}) — the unconscious treasure you carry, "
        f"often visible to others before you see it yourself."
    )

    light = (
        f"The light you came here to share lives in this convergence: "
        f"{tone['essence'].capitalize()} expressed through {seal['essence']}. "
        f"Where the {tone['name']} tone calls you {tone['action']}, the "
        f"{seal['name']} seal gives you the medium — to {seal_verb}. "
        f"This is your particular doorway into the larger question your "
        f"signature is alive to answer."
    )

    return {
        "intro": intro,
        "tone_paragraph": tone_para,
        "seal_paragraph": seal_para,
        "family_paragraph": family_para,
        "wave_paragraph": wave_para,
        "oracle_paragraph": oracle_para,
        "light_paragraph": light,
    }


# ─── Daily practice / affirmation ─────────────────────────────────────

def daily_practice(sig: Dict) -> Dict:
    lang = current_lang()
    if lang != "en":
        t, tone, seal = mi.T[lang], sig["tone"], sig["solar_seal"]
        return {
            "affirmation": t["affirmation"].format(headline=sig["headline"], seal_essence=seal["essence"],
                                                   tone_action=tone["action"], tone_essence=tone["essence"],
                                                   seal_action=seal["action"]),
            "morning": t["morning"].format(question=tone["question"]),
            "midday": t["midday"].format(seal=seal["name"], essence=seal["essence"]),
            "evening": t["evening"].format(tone=tone["name"], tone_action=tone["action"]),
        }
    tone = sig["tone"]
    seal = sig["solar_seal"]
    tone_verb = _strip_to(tone["action"])
    seal_verb = _strip_to(seal["action"])
    return {
        "affirmation": (
            f"I am the {tone['name']} {seal['name']}. "
            f"Today I {tone_verb} through {seal['essence']}, "
            f"and I {seal_verb} with {tone['essence']}."
        ),
        "morning": (
            f"Begin with the question of your tone: “{tone['question']}” "
            f"Sit with it for three breaths before reaching for your phone."
        ),
        "midday": (
            f"Notice where the {seal['essence']} of the {seal['name']} is alive "
            f"around you — in conversations, in weather, in your own hands."
        ),
        "evening": (
            f"Reflect: did I express the {tone['name']} tone today? "
            f"Where was I {_ing_form(tone_verb)}? Where did I forget to?"
        ),
    }


def galactic_signature(
    birth: Union[date, datetime, str],
    name: Optional[str] = None,
) -> Dict:
    """
    Top-level entry point.

    Returns:
        {
          'name':              optional caller-supplied label,
          'birth_date':        ISO YYYY-MM-DD,
          'kin':               int 1..260,
          'tone':              {number, name, essence, ...},
          'solar_seal':        {number, name, maya, colour, ...},
          'chromatic_family':  'polar' | 'cardinal' | 'core' | 'signal' | 'gateway'
                               (the Dreamspell EARTH family — legacy key name),
          'earth_family':      'Red' | 'White' | 'Blue' | 'Yellow'
                               (the Dreamspell COLOUR family — legacy key name),
          'families':          {'earth': {key, label, function, seals},
                                'colour': {key, label, seals}},
          'oracle':            {'guide'|'analog'|'antipode'|'occult':
                                {kin, headline, …, role, label, gift}},
          'headline':          "Cosmic Dog",  -- short label
          'maya_form':         "13 Oc",       -- traditional script form
          'core_question':     question of the tone,
          'wave_position':     1..13          -- where in the 13-day wave
                                                 the kin sits (== tone),
          'castle':            1..5           -- which 52-day castle of the year
        }
    """
    if isinstance(birth, str):
        d_obj = datetime.fromisoformat(birth.replace("Z", "+00:00")).date()
    elif isinstance(birth, datetime):
        d_obj = birth.date()
    else:
        d_obj = birth

    kin = kin_from_date(d_obj)
    sig = kin_to_signature(kin)

    sig["name"] = name
    sig["birth_date"] = d_obj.isoformat()
    sig["wave_position"] = sig["tone"]["number"]
    # 5 castles of 52 kins each (Red Eastern, White Northern, Blue Western,
    # Yellow Southern, Green Central) — Argüelles' "Castles of Time"
    sig["castle"] = ((kin - 1) // 52) + 1
    sig["castle_name"] = (
        ["Red Eastern", "White Northern", "Blue Western",
         "Yellow Southern", "Green Central"][sig["castle"] - 1]
    )

    # Castle, chromatic and earth-family long-form meanings
    lang = current_lang()
    tb = mi.tables(lang) if lang != "en" else {
        "castles": CASTLE_MEANINGS, "chromatic": CHROMATIC_MEANINGS, "family": EARTH_FAMILY_VOICES}
    castle_info = tb["castles"].get(sig["castle"], {})
    sig["castle_meaning"] = castle_info
    sig["chromatic_meaning"] = tb["chromatic"].get(sig["chromatic_family"], {})
    sig["earth_family_voice"] = tb["family"].get(sig["earth_family"], "")
    sig["families"] = families_of(sig["solar_seal"]["number"])

    # Oracle, wave spell, narrative, daily practice
    sig["oracle"] = oracle_for(kin)
    sig["wave_spell"] = wave_spell_of(kin)
    sig["narrative"] = build_narrative(sig, sig["oracle"], sig["wave_spell"])
    sig["daily_practice"] = daily_practice(sig)

    return sig


# ─── Pet ↔ Owner resonance scoring ───────────────────────────────────
# Used later when we extend the feature to include pet birth dates.
# Two charts are most resonant when they share a tone, day sign, or
# chromatic family.

def signature_resonance(sig_a: Dict, sig_b: Dict) -> Dict:
    """
    Score how attuned two galactic signatures are.
    Returns the harmony index (60..100), the raw points (0..100) and the
    matched layers.
    """
    score = 0
    matches = []

    if sig_a["tone"]["number"] == sig_b["tone"]["number"]:
        score += 35
        matches.append("same_tone")
    if sig_a["solar_seal"]["number"] == sig_b["solar_seal"]["number"]:
        score += 35
        matches.append("same_solar_seal")
    if sig_a["chromatic_family"] == sig_b["chromatic_family"]:
        score += 15
        matches.append("same_chromatic_family")
    if sig_a["earth_family"] == sig_b["earth_family"]:
        score += 10
        matches.append("same_earth_family")
    # Antipodes: signs 10 apart — opposing but complementary
    diff = abs(sig_a["solar_seal"]["number"] - sig_b["solar_seal"]["number"])
    if diff == 10:
        score += 5
        matches.append("antipode_seals")

    # Shown on the same harmony index as every other compatibility number
    # (scoring.py): `score` 60–100 + `band`; `raw_score` is the 0–100 points
    # sum above (most pairs share no layer and have raw 0 → score 60).
    import scoring
    h = scoring.harmony(min(score, 100))
    return {
        "score": h["score"],
        "raw_score": h["raw_score"],
        "band": h["band"],
        "score_scale": h["score_scale"],
        "matches": matches,
    }


def _narrative_i18n(lang: str, sig: Dict, oracle: Dict, wave: Dict) -> Dict:
    t, tb = mi.T[lang], mi.tables(lang)
    tone, seal = sig["tone"], sig["solar_seal"]
    castle = tb["castles"].get(sig["castle"], {})
    chrom = tb["chromatic"].get(sig["chromatic_family"], {})
    family = tb["family"].get(sig["earth_family"], "")
    sep = "" if lang == "zh" else " "
    return {
        "intro": t["intro"].format(kin=sig["kin"], headline=sig["headline"], maya=sig["maya_form"]),
        "tone_paragraph": t["tone"].format(tone=tone["name"], n=tone["number"], essence=tone["essence"],
                                           theme=tone["theme"], question=tone["question"],
                                           power=tone["power"], action=tone["action"]),
        "seal_paragraph": t["seal"].format(seal=seal["name"], maya=seal["maya"], theme=seal["theme"],
                                           essence=seal["essence"], power=seal["power"], action=seal["action"],
                                           colour=mi.COLOUR[lang].get(seal["colour"], ""), family=family),
        "family_paragraph": t["family"].format(family_name=chrom.get("name", ""),
                                               function=chrom.get("function", ""),
                                               chrom_theme=(chrom.get("theme", "") or "").rstrip(".。।").rstrip(),
                                               castle_name=castle.get("name", ""),
                                               castle_function=castle.get("function", ""),
                                               castle_theme=castle.get("theme", "")),
        "wave_paragraph": t["wave"].format(wave_name=wave["wave_name"], pos=wave["your_position"],
                                           wave_seal=wave["wave_seal"]["name"],
                                           essence=wave["wave_seal"]["essence"], tone=tone["name"]),
        "oracle_paragraph": t["oracle"].format(g=oracle["guide"]["headline"], gk=oracle["guide"]["kin"],
                                               a=oracle["analog"]["headline"], ak=oracle["analog"]["kin"],
                                               b=oracle["antipode"]["headline"], bk=oracle["antipode"]["kin"],
                                               c=oracle["occult"]["headline"], ck=oracle["occult"]["kin"]),
        "light_paragraph": t["light"].format(tone_essence=tone["essence"], seal_essence=seal["essence"],
                                             tone=tone["name"], tone_action=tone["action"],
                                             seal=seal["name"], seal_action=seal["action"]),
    }
